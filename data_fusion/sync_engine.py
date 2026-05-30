"""
Modulo SyncEngine per la fusione spazio-temporale dei dati.
Esegue l'allineamento temporale multicamera tramite marker visivo (flash)
e genera il file CSV master interpolando la traccia GPX e la telemetria del ROV.
"""

import os
import csv
from datetime import datetime, timezone, timedelta
from pathlib import Path
import time
from typing import List, Dict, Optional, Tuple
import cv2
import numpy as np

# Import moduli interni del package data_fusion
try:
    from data_fusion.gpx_parser import GPXTrack
    from data_fusion.rov_telemetry import ROVTelemetryRecorder, ROVTelemetrySimulator
except ImportError:
    # Fallback per esecuzione diretta dello script come main senza installazione formale
    from gpx_parser import GPXTrack
    from rov_telemetry import ROVTelemetryRecorder, ROVTelemetrySimulator


def detect_flash_frame(frames: List[Dict]) -> Optional[datetime]:
    """
    Scansiona i frame estratti da una telecamera per identificare un aumento repentino
    della luminosità media causato da un flash o dall'accensione improvvisa dei LED del ROV.

    Soglia di attivazione: incremento della luminosità > 40% rispetto alla media mobile
    dei 3 frame immediatamente precedenti.

    Args:
        frames (List[Dict]): Lista di dizionari dei frame generati da frame_extractor.

    Returns:
        Optional[datetime]: Il timestamp stimato del fotogramma del flash, o None se non rilevato.
    """
    if len(frames) < 4:
        return None

    brightness_history: List[float] = []

    for i, frame_meta in enumerate(frames):
        img_path = frame_meta["frame_path"]
        
        if not os.path.exists(img_path):
            continue

        # Caricamento in scala di grigi per calcolare rapidamente la luminosità media del sensore
        img = cv2.imread(img_path, cv2.IMREAD_GRAYSCALE)
        if img is None:
            continue

        current_brightness = float(np.mean(img))

        # Verifica della condizione di flash a partire dal quarto frame accumulato
        if len(brightness_history) >= 3:
            rolling_avg = sum(brightness_history[-3:]) / 3.0
            
            # Controllo del salto di luminosità del 40% (fattore 1.4)
            if rolling_avg > 0 and current_brightness > (1.4 * rolling_avg):
                return frame_meta["timestamp"]

        brightness_history.append(current_brightness)

    return None


class SyncEngine:
    """
    Motore di sincronizzazione multi-sorgente. Allinea le timeline locali delle action cam
    e fonde i dati di navigazione (superficie e subacquei) in un unico record temporale.
    """

    def __init__(self, gpx_track: GPXTrack, rov_recorder: ROVTelemetryRecorder, camera_frame_lists: Dict[str, List[Dict]]):
        """
        Inizializza il motore di sincronizzazione.

        Args:
            gpx_track (GPXTrack): Istanza della traccia GPS della boa caricata.
            rov_recorder (ROVTelemetryRecorder): Istanza del registratore/log telemetria del ROV.
            camera_frame_lists (Dict[str, List[Dict]]): Dizionario avente come chiavi gli ID delle camere
                                                         e come valori le rispettive liste di metadati dei frame.
        """
        self.gpx_track = gpx_track
        self.rov_recorder = rov_recorder
        self.camera_frame_lists = camera_frame_lists
        self.camera_offsets: Dict[str, timedelta] = {}
        self.reference_camera_id: Optional[str] = None

    def align_cameras(self):
        """
        Trova il fotogramma di flash in ogni telecamera e calcola l'offset temporale
        di ciascuna rispetta alla prima telecamera inserita nel set di dati (scelta come riferimento).
        """
        if not self.camera_frame_lists:
            return

        camera_ids = list(self.camera_frame_lists.keys())
        self.reference_camera_id = camera_ids[0]
        
        # Rilevamento del flash nella camera di riferimento
        ref_frames = self.camera_frame_lists[self.reference_camera_id]
        ref_flash_ts = detect_flash_frame(ref_frames)

        if not ref_flash_ts:
            print(f"[INFO] Flash non rilevato sulla camera di riferimento '{self.reference_camera_id}'. Offset impostati a zero.")
            for cid in camera_ids:
                self.camera_offsets[cid] = timedelta(0)
            return

        self.camera_offsets[self.reference_camera_id] = timedelta(0)
        print(f"[SYNC] Flash camera di riferimento ({self.reference_camera_id}): {ref_flash_ts.isoformat()}")

        # Calcolo degli scostamenti differenziali per le altre sorgenti ottiche
        for cid in camera_ids[1:]:
            cam_frames = self.camera_frame_lists[cid]
            cam_flash_ts = detect_flash_frame(cam_frames)

            if cam_flash_ts:
                # L'offset esprime quanto la camera 'cid' sia in anticipo o ritardo rispetto alla reference
                offset = cam_flash_ts - ref_flash_ts
                self.camera_offsets[cid] = offset
                print(f"[SYNC] Allineata camera '{cid}' | Offset: {offset.total_seconds()}s")
            else:
                print(f"[AVVISO] Flash non trovato nella camera '{cid}'. Timeline non corretta.")
                self.camera_offsets[cid] = timedelta(0)

    def fuse(self) -> List[Dict]:
        """
        Esegue la fusione geospaziale e telemetrica correggendo il tempo locale di ogni fotogramma.

        Returns:
            List[Dict]: Dataset compatto pronto per l'esportazione o l'elaborazione SfM.
        """
        # Assicura che l'allineamento degli offset sia stato eseguito
        if not self.camera_offsets:
            self.align_cameras()

        fused_dataset = []

        for cid, frames in self.camera_frame_lists.items():
            offset = self.camera_offsets.get(cid, timedelta(0))

            for frame in frames:
                # Applica l'offset per convertire il tempo locale della camera in tempo assoluto di sistema
                synchronized_ts = frame["timestamp"] - offset

                # Interrogazione spaziale basata su tempo corretto
                gps_pos = self.gpx_track.get_position(synchronized_ts)
                rov_status = self.rov_recorder.get_status_at(synchronized_ts)

                # Se l'istante cade fuori dalle registrazioni dei sensori esterni, saltiamo il frame
                if not gps_pos or not rov_status:
                    continue

                fused_record = {
                    "frame_path": frame["frame_path"],
                    "camera_id": cid,
                    "timestamp": synchronized_ts.isoformat(),
                    "lat": gps_pos["lat"],
                    "lon": gps_pos["lon"],
                    "elevation": gps_pos["elevation"],
                    "depth": rov_status.depth,
                    "pitch": rov_status.pitch,
                    "roll": rov_status.roll,
                    "yaw": rov_status.yaw,
                    "temperature": rov_status.temperature
                }
                fused_dataset.append(fused_record)

        return fused_dataset

    def save_csv(self, path: str):
        """Genera ed esporta il file CSV master consolidato."""
        dataset = self.fuse()
        if not dataset:
            print("[ERRORE] Impossibile salvare il CSV: nessun record generato dalla fusione dei dati.")
            return

        fields = list(dataset[0].keys())
        with open(path, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(dataset)
        print(f"[SUCCESS] CSV Master generato correttamente al percorso: {path}")


# ==========================================
# SCRIPT DI VERIFICA ED ESECUZIONE (MAIN)
# ==========================================
if __name__ == "__main__":
    import shutil
    print("--- Avvio Ambiente di Test Integrato per SyncEngine ---")

    # 1. Definizione directory temporanee per i test
    test_dir = Path("./data/test_sync")
    test_dir.mkdir(parents=True, exist_ok=True)

    # 2. Generazione di un file GPX simulato coerente
    dummy_gpx_path = test_dir / "test_boa.gpx"
    now_utc = datetime.now(timezone.utc)
    
    gpx_content = f"""<?xml version="1.0" encoding="UTF-8"?>
    <gpx version="1.1" creator="MockGPSLogger" xmlns="http://www.topografix.com/GPX/1/1">
      <trk><trkseg>
        <trkpt lat="44.78450" lon="12.26810"><ele>0.0</ele><time>{(now_utc - timedelta(seconds=10)).isoformat()}</time></trkpt>
        <trkpt lat="44.78452" lon="12.26813"><ele>0.0</ele><time>{now_utc.isoformat()}</time></trkpt>
        <trkpt lat="44.78454" lon="12.26816"><ele>0.0</ele><time>{(now_utc + timedelta(seconds=10)).isoformat()}</time></trkpt>
      </trkseg></trk>
    </gpx>"""
    dummy_gpx_path.write_text(gpx_content, encoding="utf-8")

    # 3. Avvio del Simulatore Telemetria ROV (10Hz su porta 8500)
    simulator = ROVTelemetrySimulator(target_host="127.0.0.1", target_port=8500)
    recorder = ROVTelemetryRecorder(host="0.0.0.0", port=8500)
    
    print("[MOCK] Attivazione socket di rete e generazione flussi...")
    recorder.start()
    simulator.start()
    time.sleep(2.0)  # Accumula dati telemetrici reali generati dal loop locale

    # 4. Generazione immagini fittizie per simulare 2 camere con un flash indotto
    # Camera 1 (Reference) ha il flash al frame indice 2. Camera 2 ha il flash sfasato al frame 1.
    mock_frames_cam1 = []
    mock_frames_cam2 = []

    for i in range(5):
        ts_frame = now_utc + timedelta(seconds=i)
        
        # Crea immagini a matrice singola (grigio)
        # Il flash corrisponde a un riempimento bianco (valore 255), altrimenti nero (valore 30)
        val_cam1 = 255 if i == 2 else 30
        val_cam2 = 255 if i == 1 else 30 # Sfasata in anticipo di 1 secondo
        
        p1 = test_dir / f"cam1_f{i}.jpg"
        p2 = test_dir / f"cam2_f{i}.jpg"
        
        cv2.imwrite(str(p1), np.full((100, 100), val_cam1, dtype=np.uint8))
        cv2.imwrite(str(p2), np.full((100, 100), val_cam2, dtype=np.uint8))

        mock_frames_cam1.append({"frame_path": str(p1), "timestamp": ts_frame})
        mock_frames_cam2.append({"frame_path": str(p2), "timestamp": ts_frame})

    camera_dataset = {
        "insta_nadir_L": mock_frames_cam1,
        "insta_nadir_R": mock_frames_cam2
    }

    # 5. Esecuzione della Pipeline di Fusione
    print("[MOCK] Inizializzazione moduli e analisi fotometrica...")
    gpx_obj = GPXTrack(str(dummy_gpx_path))
    engine = SyncEngine(gpx_obj, recorder, camera_dataset)
    
    master_csv_path = test_dir / "master_telemetry.csv"
    engine.save_csv(str(master_csv_path))

    # 6. Spegnimento dei thread asincroni
    simulator.stop()
    recorder.stop()

    # 7. Lettura e stampa di controllo delle prime righe generate
    print("\n--- Visualizzazione Primi 5 Record del CSV Master ---")
    if master_csv_path.exists():
        with open(master_csv_path, mode="r") as f:
            reader = csv.reader(f)
            for idx, row in enumerate(reader):
                if idx >= 6:
                    break
                print(", ".join(row))

    # Pulizia finale della directory temporanea di test
    shutil.rmtree(test_dir, ignore_errors=True)
    print("\n--- Test Completato con Successo ---")