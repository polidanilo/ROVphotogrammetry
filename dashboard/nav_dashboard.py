"""
Modulo Dashboard di Navigazione Asincrona per ROV.
Fornisce una visualizzazione in tempo reale (telemetria, mappa, assetto, status)
leggendo i dati dal buffer del ROVTelemetryRecorder.
"""

import matplotlib
matplotlib.use('WebAgg')  # Forza l'uso dell'interfaccia grafica

import os
import time
import threading
from datetime import datetime, timezone
from pathlib import Path
import math

import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.animation import FuncAnimation

# Tentativo di importazione per permettere l'esecuzione stand-alone o come modulo
try:
    from data_fusion.rov_telemetry import ROVTelemetryRecorder, ROVTelemetrySimulator
except ImportError:
    import sys
    sys.path.append(str(Path(__file__).resolve().parent.parent))
    from data_fusion.rov_telemetry import ROVTelemetryRecorder, ROVTelemetrySimulator


class NavDashboard:
    """
    Dashboard live multi-pannello basato su Matplotlib.
    Legge asincronamente dalla memoria condivisa del Recorder UDP.
    """

    def __init__(self, recorder: ROVTelemetryRecorder, output_dir: str = "./data/output"):
        self.recorder = recorder
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.last_save_time = time.time()
        self._running = False
        self._thread = None
        
        # Variabili interne per gli assi (popolate durante start)
        self.fig = None
        self.ax_map = None
        self.ax_depth = None
        self.ax_att = None
        self.ax_text = None
        self.ax_status = None
        self.status_text_obj = None
        self.panel_text_obj = None

    def start(self):
        """
        Lancia la GUI della dashboard in un thread separato per non bloccare
        l'esecuzione del main script.
        """
        if self._running:
            return
        
        self._running = True
        self._thread = threading.Thread(target=self._run_dashboard, daemon=True)
        self._thread.start()
        print("[DASHBOARD] Thread interfaccia grafica avviato.")

    def _run_dashboard(self):
        """Routine principale che inizializza e avvia il loop di Matplotlib."""
        # Impostazione layout con GridSpec (3 righe: 2 principali, 1 per lo status bar)
        self.fig = plt.figure(figsize=(12, 8))
        self.fig.canvas.manager.set_window_title("ROV Navigation Dashboard")
        
        gs = gridspec.GridSpec(3, 2, height_ratios=[4, 4, 0.8])
        
        self.ax_map = self.fig.add_subplot(gs[0, 0])
        self.ax_depth = self.fig.add_subplot(gs[0, 1])
        self.ax_att = self.fig.add_subplot(gs[1, 0])
        self.ax_text = self.fig.add_subplot(gs[1, 1])
        self.ax_status = self.fig.add_subplot(gs[2, :])
        
        # Setup asse di testo e barra di stato (rimozione griglie/bordi)
        self.ax_text.axis('off')
        self.panel_text_obj = self.ax_text.text(0.1, 0.9, "In attesa di dati...", 
                                                fontsize=12, va='top', ha='left', family='monospace')
        
        self.ax_status.axis('off')
        self.status_text_obj = self.ax_status.text(0.5, 0.5, "INIZIALIZZAZIONE", 
                                                   fontsize=16, weight='bold', va='center', ha='center', color='gray')

        # Funzione di animazione a 500ms (2Hz)
        self.ani = FuncAnimation(self.fig, self._update, interval=500, cache_frame_data=False)
        
        # plt.show() nel thread background manterrà viva l'interfaccia
        plt.tight_layout()
        try:
            plt.show()
        except Exception as e:
            print(f"[DASHBOARD ERRORE] Chiusura inattesa GUI: {e}")
        finally:
            self._running = False

    def _update(self, frame):
        """Callback di aggiornamento dei grafici chiamato ciclicamente da FuncAnimation."""
        if not self._running:
            return

        # Estrazione sicura dei dati recenti (ultimi 300 pacchetti = 30 secondi a 10Hz)
        with self.recorder._lock:
            records = self.recorder.records[-300:]
            last_record = self.recorder.records[-1] if self.recorder.records else None

        now_utc = datetime.now(timezone.utc)

        # -----------------------------------------------------------
        # 1. AGGIORNAMENTO BARRA DI STATO (Connessione)
        # -----------------------------------------------------------
        if last_record:
            dt_seconds = (now_utc - last_record.timestamp).total_seconds()
            if dt_seconds <= 3.0:
                self.status_text_obj.set_text(f"ROV CONNESSO (Delay: {dt_seconds:.1f}s)")
                self.status_text_obj.set_color("green")
            else:
                self.status_text_obj.set_text(f"ROV DISCONNESSO (Ultimo dato: {dt_seconds:.1f}s fa)")
                self.status_text_obj.set_color("red")
        else:
            self.status_text_obj.set_text("ROV DISCONNESSO (Nessun dato)")
            self.status_text_obj.set_color("red")
            return  # Nessun dato da disegnare

        # Estrazione array per i plot
        lats = [r.lat for r in records]
        lons = [r.lon for r in records]
        depths = [r.depth for r in records]
        
        # Conversione dei timestamp in secondi relativi all'istante corrente
        t_vals = [(r.timestamp - now_utc).total_seconds() for r in records]
        
        # Conversione radianti in gradi per i gauge di assetto
        pitches = [math.degrees(r.pitch) for r in records]
        rolls = [math.degrees(r.roll) for r in records]
        yaws = [math.degrees(r.yaw) for r in records]

        # -----------------------------------------------------------
        # 2. PLOT TOP-LEFT: Mappa 2D (Track GPX / Lat-Lon)
        # -----------------------------------------------------------
        self.ax_map.clear()
        self.ax_map.set_title("ROV Track 2D (Lat/Lon)")
        self.ax_map.plot(lons, lats, color='blue', linewidth=2, label="Traiettoria")
        self.ax_map.plot(lons[-1], lats[-1], marker='o', color='red', markersize=8, label="Posizione Attuale")
        
        # Disabilita notazione scientifica sugli assi per chiarezza GPS
        self.ax_map.ticklabel_format(useOffset=False, style='plain')
        self.ax_map.grid(True, linestyle='--', alpha=0.6)

        # -----------------------------------------------------------
        # 3. PLOT TOP-RIGHT: Profilo Batimetrico (Y invertita)
        # -----------------------------------------------------------
        self.ax_depth.clear()
        self.ax_depth.set_title("Profilo di Profondità")
        self.ax_depth.plot(t_vals, depths, color='darkcyan', linewidth=2)
        self.ax_depth.set_ylabel("Profondità (m)")
        self.ax_depth.set_xlabel("Tempo (s)")
        
        # Inversione asse Y in tempo reale
        current_max_depth = max(depths) if depths else 5.0
        self.ax_depth.set_ylim(max(5.0, current_max_depth + 1.0), -0.5)
        self.ax_depth.grid(True, linestyle='--', alpha=0.6)

        # -----------------------------------------------------------
        # 4. PLOT BOTTOM-LEFT: Assetto ROV (Pitch, Roll, Yaw)
        # -----------------------------------------------------------
        self.ax_att.clear()
        self.ax_att.set_title("Assetto ROV (Gradi)")
        self.ax_att.plot(t_vals, pitches, color='green', label='Pitch')
        self.ax_att.plot(t_vals, rolls, color='orange', label='Roll')
        self.ax_att.plot(t_vals, yaws, color='purple', label='Yaw', alpha=0.5)
        self.ax_att.set_xlabel("Tempo (s)")
        self.ax_att.set_ylabel("Gradi (°)")
        self.ax_att.legend(loc='upper left', fontsize=8)
        self.ax_att.grid(True, linestyle='--', alpha=0.6)

        # -----------------------------------------------------------
        # 5. PLOT BOTTOM-RIGHT: Pannello Testuale Live
        # -----------------------------------------------------------
        panel_str = (
            f"DATI TELEMETRIA LIVE\n"
            f"{'-'*30}\n"
            f"Profondità:  {last_record.depth:6.2f} m\n"
            f"Temperatura: {last_record.temperature:6.1f} °C\n"
            f"Batteria:    {last_record.battery_pct:6d} %\n"
            f"Latitudine:  {last_record.lat:10.7f}°\n"
            f"Longitudine: {last_record.lon:10.7f}°\n"
            f"\n"
            f"ASSETTO (Gradi)\n"
            f"{'-'*30}\n"
            f"Pitch:       {math.degrees(last_record.pitch):6.1f}°\n"
            f"Roll:        {math.degrees(last_record.roll):6.1f}°\n"
            f"Yaw:         {math.degrees(last_record.yaw):6.1f}°\n"
            f"IMU Gx/Gy/Gz:{last_record.gyro_x:4.0f} / {last_record.gyro_y:4.0f} / {last_record.gyro_z:4.0f}\n"
        )
        self.panel_text_obj.set_text(panel_str)

        # -----------------------------------------------------------
        # 6. LOGICA DI AUTOSALVATAGGIO (Ogni 60 secondi)
        # -----------------------------------------------------------
        now_ts = time.time()
        if now_ts - self.last_save_time >= 60.0:
            filename = f"dashboard_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            filepath = self.output_dir / filename
            self.fig.savefig(str(filepath), dpi=100)
            print(f"[DASHBOARD] Screenshot salvato in automatico: {filepath}")
            self.last_save_time = now_ts


# ==========================================
# SCRIPT DI AVVIO E TEST INTEGRATO
# ==========================================
if __name__ == "__main__":
    print("--- Test Interfaccia Dashboard ROV ---")
    
    # 1. Avvio Simulatore in background (genera pacchetti su 127.0.0.1:8500)
    sim = ROVTelemetrySimulator()
    sim.start()
    
    # 2. Avvio Recorder in background (ascolta su 0.0.0.0:8500)
    rec = ROVTelemetryRecorder()
    rec.start()
    
    print("[INIT] Accumulo buffer iniziale (2 secondi)...")
    time.sleep(2)
    
    # 3. Avvio Dashboard nell'ambiente principale
    dash = NavDashboard(recorder=rec)
    
    try:
        # Per ambienti script standard o terminali WSL lanciamo il dashboard.
        # N.B. Il metodo run_dashboard esegue plt.show() bloccando l'uscita 
        # fino a chiusura della finestra, mantenendo vivo il processo.
        dash._run_dashboard()
        
    except KeyboardInterrupt:
        print("\n[INFO] Uscita richiesta dall'utente.")
    finally:
        print("Spegnimento processi...")
        sim.stop()
        rec.stop()
        print("Test completato.")