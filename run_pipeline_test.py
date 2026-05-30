import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
import pandas as pd

# Import dei moduli sviluppati
from data_fusion.gpx_parser import GPXTrack
from data_fusion.frame_extractor import get_video_start_time, extract_frames
from data_fusion.sync_engine import SyncEngine
from data_fusion.rov_telemetry import ROVStatus

class MockROVRecorder:
    """
    Simula il comportamento del ROVTelemetryRecorder per i test terrestri.
    Ritorna sempre un oggetto ROVStatus valido per evitare il salto dei frame.
    """
    def get_status_at(self, target_time: datetime) -> ROVStatus:
        return ROVStatus(
            timestamp=target_time,
            pitch=0.0,
            roll=0.0,
            yaw=0.0,
            depth=0.0,  # Quota zero per test terrestre
            lat=0.0,    # Inutilizzato nella fusione (ha priorità il GPX)
            lon=0.0,    # Inutilizzato nella fusione (ha priorità il GPX)
            temperature=22.5,
            gyro_x=0.0,
            gyro_y=0.0,
            gyro_z=0.0,
            battery_remain=100
        )

def main():
    print("=== AVVIO INTEGRAWN PIPELINE TEST ===")
    
    # 1. Definizione dei percorsi
    video_path = "data/raw/test_bici.mp4"
    gpx_path = "data/raw/test_bici.gpx"
    output_frames_dir = "data/extracted_frames"
    output_csv_path = "data/master_bici.csv"
    
# 2. Estrazione del tempo zero del video (Metadati o Manuale)
    print("\n[Fase 1] Analisi dei metadati video con ffprobe...")
    try:
        video_start_time = get_video_start_time(video_path)
        print(f"-> Tempo di inizio video rilevato da ffprobe (UTC): {video_start_time.isoformat()}")
    except Exception as e:
        print(f"[ERRORE] Impossibile analizzare il video: {e}")
        return

    # 3. Estrazione dei frame dal video (Intervallo: 1 frame al secondo)
    print("\n[Fase 2] Estrazione dei fotogrammi con OpenCV (1Hz)...")
    try:
        # CORREZIONE PER IL TEST: Allineiamo il tempo all'interno del range GPX (19:14 - 19:29)
        # Impostiamo l'avvio fittizio alle 19:20:00 UTC
        fake_start_time = datetime.fromisoformat("2026-05-27T19:20:00+00:00")
        print(f"-> [MOCK ALLINEAMENTO] Forzatura tempo iniziale del video a: {fake_start_time.isoformat()}")

        frames_list = extract_frames(
            video_path=video_path,
            output_dir=output_frames_dir,
            interval_seconds=1.0,
            camera_id="smartphone_bici",
            start_time=fake_start_time  # Passiamo il timestamp corretto per il test
        )
        print(f"-> Estratti con successo {len(frames_list)} frame nella cartella '{output_frames_dir}'")
    except Exception as e:
        print(f"[ERRORE] Fallimento durante l'estrazione frame: {e}")
        return

    # 4. Caricamento e parsing del file GPX
    print("\n[Fase 3] Parsing del file GPX di 14 minuti...")
    try:
        gpx_track = GPXTrack(gpx_path)
        print(f"-> Tracciato caricato correttamente. Rilevati {len(gpx_track.points)} punti GPS.")
    except Exception as e:
        print(f"[ERRORE] Fallimento nel parsing del file GPX: {e}")
        return

# 5. Configurazione del dataset multicamera per il SyncEngine
    camera_dataset = {
        "smartphone_bici": frames_list
    }
    mock_recorder = MockROVRecorder()

    # ---- STRUMENTAZIONE DIAGNOSTICA INSERITA QUI ----
    print("\n=== ISPEZIONE DIAGNOSTICA FINESTRE TEMPORALI ===")
    gpx_start = gpx_track.points[0]["timestamp"]
    gpx_end = gpx_track.points[-1]["timestamp"]
    video_start = frames_list[0]["timestamp"]
    video_end = frames_list[-1]["timestamp"]

    print(f"Inizio Traccia GPX: {gpx_start.isoformat()}")
    print(f"Fine Traccia GPX:   {gpx_end.isoformat()}")
    print(f"Inizio Frame Video: {video_start.isoformat()}")
    print(f"Fine Frame Video:   {video_end.isoformat()}")

    # Controllo analitico di copertura
    if video_start < gpx_start or video_end > gpx_end:
        print("[DIAGNOSTICA] Stato: OUT OF BOUNDS. I frame del video cadono fuori dall'intervallo GPX.")
    else:
        print("[DIAGNOSTICA] Stato: OVERLAP PRESENTE. I tempi coincidono correttamente.")
    # ------------------------------------------------

    # 6. Esecuzione della Fusione Spazio-Temporale
    print("\n[Fase 4] Inizializzazione SyncEngine...")
    engine = SyncEngine(
        gpx_track=gpx_track,
        rov_recorder=mock_recorder,
        camera_frame_lists=camera_dataset
    )
    
    print("\n[Fase 5] Elaborazione degli offset e generazione del CSV Master...")
    # Forza temporaneamente gli offset a zero per bypassare il controllo del flash mancante
    engine.camera_offsets = {"smartphone_bici": timedelta(0)}
    
    # Eseguiamo una fusione di test manuale per vedere cosa viene scartato
    test_fused = []
    for frame in frames_list:
        ts = frame["timestamp"]
        pos = gpx_track.get_position(ts)
        if pos is None:
            print(f"  -> Frame al secondo {ts.strftime('%H:%M:%S')} scartato: nessuna coordinata GPS corrispondente.")
    
    engine.save_csv(output_csv_path)
   
    # 7. Verifica dei risultati stampando il Dataframe finale
    if os.path.exists(output_csv_path):
        print("\n=== PIPELINE COMPLETATA CON SUCCESSO ===")
        df = pd.read_csv(output_csv_path)
        print(f"Righe totali sincronizzate ed esportate: {len(df)}")
        if len(df) == 0:
            print("[AVVISO] Il CSV è vuoto. Il timestamp del video di 10 secondi non si sovrappone alla finestra temporale dei 14 minuti del GPX o il flash non è stato rilevato.")
        else:
            print("\nPrime 5 righe del file CSV master generato:")
            print(df[["camera_id", "timestamp", "lat", "lon", "depth"]].head())
    else:
        print("\n[ERRORE] Non è stato possibile generare il file CSV master.")

if __name__ == "__main__":
    main()