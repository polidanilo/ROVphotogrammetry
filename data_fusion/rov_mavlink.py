"""
Modulo per il monitoraggio e la simulazione degli heartbeat MAVLink del ROV.
Consente di verificare lo stato di connessione e l'attivazione dei motori (Arm/Disarm)
interfacciandosi con la scheda di controllo di bordo tramite la libreria pymavlink.
"""

import threading
import time
from datetime import datetime, timezone, timedelta
from typing import Optional
from pymavlink import mavutil


class ROVMavlinkMonitor:
    """
    Monitor per il flusso dati MAVLink proveniente dal ROV.
    Ascolta i pacchetti UDP in background gestendo la thread-safety e i timeout.
    """

    def __init__(self):
        self.master: Optional[mavutil.mavlink_connection] = None
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        
        # Stati interni protetti da lock
        self._last_heartbeat_time: Optional[datetime] = None
        self._base_mode: int = 0
        self._system_status: int = 0

    def connect(self, host: str = "192.168.1.88", port: int = 14550):
        """
        Inizializza la connessione di rete UDP MAVLink.
        Per ascoltare i pacchetti inviati dal ROV o dal simulatore, 
        viene configurato un endpoint di ricezione ('udpin').
        """
        connection_string = f"udpin:{host}:{port}"
        try:
            self.master = mavutil.mavlink_connection(connection_string)
            print(f"[MAVLINK] In ascolto sulla porta UDP: {host}:{port}")
        except Exception as e:
            print(f"[MAVLINK ERRORE] Impossibile avviare la connessione {connection_string}: {e}")
            raise

    def start(self):
        """Avvia il thread demone per la ricezione asincrona dei messaggi MAVLink."""
        if self._running or self.master is None:
            return

        self._running = True
        self._thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._thread.start()
        print("[MAVLINK] Thread di monitoraggio avviato.")

    def _listen_loop(self):
        """Loop di ricezione continuo. Filtra e processa i messaggi HEARTBEAT."""
        while self._running:
            try:
                # Ricezione del messaggio bloccante con timeout per consentire lo shutdown pulito
                msg = self.master.recv_match(type="HEARTBEAT", blocking=True, timeout=0.5)
                if msg:
                    with self._lock:
                        self._last_heartbeat_time = datetime.now(timezone.utc)
                        self._base_mode = msg.base_mode
                        self._system_status = msg.system_status
            except Exception as e:
                print(f"[MAVLINK WARNING] Errore durante la ricezione del pacchetto: {e}")
                time.sleep(0.1)

    def stop(self):
        """Termina il thread di ascolto e chiude le risorse di rete."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=2.0)
        if self.master:
            # Chiude il socket interno di pymavlink
            self.master.close()
            self.master = None
        print("[MAVLINK] Monitoraggio arrestato e socket rilasciato.")

    def is_connected(self) -> bool:
        """
        Ritorna True se è stato ricevuto un pacchetto Heartbeat negli ultimi 3 secondi.
        """
        with self._lock:
            if self._last_heartbeat_time is None:
                return False
            elapsed = (datetime.now(timezone.utc) - self._last_heartbeat_time).total_seconds()
            return elapsed <= 3.0

    def is_armed(self) -> bool:
        """
        Verifica se i motori del ROV sono armati analizzando il bitmask base_mode.
        """
        with self._lock:
            # Controllo bit a bit usando la costante nativa MAVLink
            return bool(self._base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED)

    @property
    def last_heartbeat(self) -> Optional[datetime]:
        """Ritorna l'oggetto datetime dell'ultimo heartbeat valido ricevuto (UTC)."""
        with self._lock:
            return self._last_heartbeat_time


def wait_for_connection(monitor: ROVMavlinkMonitor, timeout: float = 10.0) -> bool:
    """
    Blocca l'esecuzione del codice finché il ROV non risponde fornendo un heartbeat
    o fino al raggiungimento del timeout stabilito.

    Args:
        monitor (ROVMavlinkMonitor): Istanza del monitor attivo.
        timeout (float): Tempo massimo di attesa espresso in secondi.

    Returns:
        bool: True se la connessione è stabilita, False se scatta il timeout.
    """
    print(f"[MAVLINK] Attesa heartbeat del ROV (Timeout max: {timeout}s)...")
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        if monitor.is_connected():
            print("[MAVLINK] ROV connesso ed operativo.")
            return True
        time.sleep(0.2)
        
    print("[MAVLINK] Timeout connessione fallito. Nessun heartbeat ricevuto.")
    return False


class ROVMavlinkSimulator:
    """
    Simulatore MAVLink software per test locali.
    Genera e trasmette pacchetti HEARTBEAT a frequenza 1Hz verso un target specifico.
    """

    def __init__(self, target_host: str = "127.0.0.1", target_port: int = 14550):
        self.target_host = target_host
        self.target_port = target_port
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self.master: Optional[mavutil.mavlink_connection] = None

    def start(self):
        """Avvia la trasmissione ciclica in background dell'heartbeat simulato."""
        if self._running:
            return
        
        # Configurazione dell'endpoint di trasmissione ('udpout')
        connection_string = f"udpout:{self.target_host}:{self.target_port}"
        self.master = mavutil.mavlink_connection(connection_string, source_system=1, source_component=1)
        
        self._running = True
        self._thread = threading.Thread(target=self._simulation_loop, daemon=True)
        self._thread.start()
        print(f"[SIM_MAVLINK] Simulatore avviato. Invio dati verso {self.target_host}:{self.target_port}")

    def _simulation_loop(self):
        while self._running and self.master:
            try:
                # Generazione dei flag: Motori spenti (Disarmed = 0) e Stato Attivo
                base_mode = 0  # Non armato
                system_status = mavutil.mavlink.MAV_STATE_ACTIVE
                
                # Invio del pacchetto standard secondo lo schema MAVLink comune
                self.master.mav.heartbeat_send(
                    type=mavutil.mavlink.MAV_TYPE_SUBMARINE,        # Identifica il mezzo come ROV/Sottomarino
                    autopilot=mavutil.mavlink.MAV_AUTOPILOT_INVALID, # Nessun autopilot commerciale specifico
                    base_mode=base_mode,
                    custom_mode=0,
                    system_status=system_status
                )
            except Exception as e:
                print(f"[SIM_MAVLINK ERRORE] Fallimento invio pacchetto: {e}")
                
            time.sleep(1.0)  # Frequenza standard MAVLink di 1Hz

    def stop(self):
        """Interrompe la simulazione e rilascia i canali di rete."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=2.0)
        if self.master:
            self.master.close()
            self.master = None
        print("[SIM_MAVLINK] Simulatore arrestato.")


# ==========================================
# TESTING E VERIFICA FUNZIONALE (MAIN)
# ==========================================
if __name__ == "__main__":
    print("--- Avvio Test di Stabilità del Sistema MAVLink ---")
    
    # 1. Istanziamo e attiviamo il simulatore locale che punta a localhost
    simulator = ROVMavlinkSimulator(target_host="127.0.0.1", target_port=14550)
    simulator.start()
    
    # 2. Istanziamo il monitor configurandolo per ascoltare sullo stesso indirizzo
    monitor = ROVMavlinkMonitor()
    monitor.connect(host="127.0.0.1", port=14550)
    monitor.start()
    
    # 3. Chiamata alla funzione bloccante di validazione handshaking
    connection_success = wait_for_connection(monitor, timeout=5.0)
    
    if connection_success:
        print("\n[TEST] Analisi dello stato telemetrico per 10 secondi...")
        for secondo in range(1, 11):
            time.sleep(1.0)
            connesso = "SI" if monitor.is_connected() else "NO"
            armato = "SI (ATTENZIONE ELICHE ATTIVE)" if monitor.is_armed() else "NO (SICURA INSERITA)"
            ts_ultimo = monitor.last_heartbeat.strftime("%H:%M:%S") if monitor.last_heartbeat else "N/A"
            
            print(f" Secondo {secondo:02d} | Connesso: {connesso} | Armato: {armato} | Ultimo Update: {ts_ultimo}")
            
    # 4. Routine di spegnimento pulito e rimozione dei lock
    print("\n[SHUTDOWN] Spegnimento dei moduli in corso...")
    monitor.stop()
    simulator.stop()
    print("--- Test MAVLink Completato con Successo ---")