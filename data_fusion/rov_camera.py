"""
Modulo per l'interfacciamento con la telecamera principale del ROV Chasing.
Gestisce lo stream video RTSP, il controllo luci via HTTP API, lo scatto di foto
e la routine di sincronizzazione ottica (Flash Sync).
"""

import os
import json
import time
import threading
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Tuple, Optional, List, Dict

import cv2
import numpy as np
import requests

# Configurazione logger locale
logger = logging.getLogger("ROVCamera")
if not logger.hasHandlers():
    logging.basicConfig(level=logging.INFO, format="[%(asctime)s] [%(name)s] [%(levelname)s] %(message)s")


class ROVCamera:
    """
    Gestore della telecamera del ROV. Combina l'acquisizione continua dello
    stream RTSP con i comandi di controllo HTTP (foto e luci).
    """

    def __init__(
        self, 
        rtsp_url: str = "rtsp://admin:admin@192.168.1.88:8554/stream/0/0",
        http_api_base: str = "http://192.168.1.88:80"
    ):
        self.rtsp_url = rtsp_url
        self.http_api_base = http_api_base.rstrip('/')
        
        # Stato video
        self._cap: Optional[cv2.VideoCapture] = None
        self._current_frame: Optional[np.ndarray] = None
        self._current_frame_time: Optional[datetime] = None
        
        # Threading e registrazione
        self._running = False
        self._lock = threading.Lock()
        self._capture_thread: Optional[threading.Thread] = None
        
        self._video_writer: Optional[cv2.VideoWriter] = None
        self._is_recording = False
        self._recording_output_path = ""

        # Sessione HTTP per mantenere vive le connessioni TCP e ridurre la latenza
        self._session = requests.Session()

        self._start_stream()

    def _start_stream(self):
        """Inizializza la connessione RTSP e avvia il thread di estrazione frame."""
        if self._running:
            return

        self._cap = cv2.VideoCapture(self.rtsp_url)
        # Riduzione del buffer per forzare il real-time
        self._cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        if not self._cap.isOpened():
            logger.error(f"Impossibile connettersi allo stream RTSP: {self.rtsp_url}")
            return

        self._running = True
        self._capture_thread = threading.Thread(target=self._update_frame_loop, daemon=True)
        self._capture_thread.start()
        logger.info("Connessione RTSP stabilita. Thread di acquisizione avviato.")

    def _update_frame_loop(self):
        """Thread daemon che svuota costantemente il buffer RTSP."""
        while self._running and self._cap and self._cap.isOpened():
            ret, frame = self._cap.read()
            if ret:
                now = datetime.now(timezone.utc)
                with self._lock:
                    self._current_frame = frame
                    self._current_frame_time = now
                    
                    # Se la registrazione è attiva, scrivi il frame nel file .mp4
                    if self._is_recording and self._video_writer:
                        self._video_writer.write(frame)
            else:
                logger.warning("Frame perso dallo stream RTSP. Tentativo di riconnessione...")
                time.sleep(0.1)

    def is_connected(self) -> bool:
        """Verifica se lo stream video è attualmente attivo."""
        return self._running and self._cap is not None and self._cap.isOpened()

    def capture_frame(self) -> Tuple[Optional[np.ndarray], Optional[datetime]]:
        """Restituisce il frame più recente e il suo timestamp esatto."""
        with self._lock:
            if self._current_frame is not None:
                return self._current_frame.copy(), self._current_frame_time
            return None, None

    def start_recording(self, output_path: str):
        """Avvia la registrazione del flusso video su disco e salva il sidecar JSON."""
        with self._lock:
            if self._is_recording:
                logger.warning("Registrazione già in corso.")
                return
            
            if self._current_frame is None:
                logger.error("Nessun frame disponibile. Impossibile avviare la registrazione.")
                return

            os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
            
            # Setup del VideoWriter basato sulle dimensioni del frame corrente
            h, w = self._current_frame.shape[:2]
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            fps = 30.0  # Frequenza target approssimativa
            
            self._video_writer = cv2.VideoWriter(output_path, fourcc, fps, (w, h))
            self._is_recording = True
            self._recording_output_path = output_path
            
            # Creazione del file JSON sidecar per i metadati temporali
            start_ts = datetime.now(timezone.utc)
            sidecar_path = str(Path(output_path).with_suffix('.json'))
            try:
                with open(sidecar_path, 'w', encoding='utf-8') as f:
                    json.dump({"start_timestamp": start_ts.isoformat()}, f, indent=4)
            except IOError as e:
                logger.error(f"Errore nel salvataggio del sidecar JSON: {e}")

            logger.info(f"Registrazione avviata: {output_path} (Start: {start_ts.isoformat()})")

    def stop_recording(self):
        """Interrompe la registrazione e chiude il file in modo sicuro."""
        with self._lock:
            if not self._is_recording:
                return
            
            self._is_recording = False
            if self._video_writer:
                self._video_writer.release()
                self._video_writer = None
            
            logger.info(f"Registrazione fermata: {self._recording_output_path}")

    def set_lights(self, brightness: int) -> bool:
        """
        Imposta la luminosità delle luci LED del ROV.
        
        Args:
            brightness (int): Valore da 0 (spento) a 100 (massima potenza).
        """
        brightness = max(0, min(100, brightness))
        # Nota: L'endpoint esatto per le luci dipenderà dalla revisione dell'API Chasing.
        # Spesso è integrato nei parametri generali o ha una rotta dedicata.
        url = f"{self.http_api_base}/v1/lights" 
        payload = {"brightness": brightness}
        
        try:
            resp = self._session.post(url, json=payload, timeout=3.0)
            resp.raise_for_status()
            return True
        except requests.RequestException as e:
            logger.error(f"Errore comando luci ({brightness}%): {e}")
            return False

    def flash_sync(self) -> List[Dict[str, str]]:
        """
        Esegue 3 lampeggi rapidi delle luci a LED per generare un marker
        visivo su tutte le telecamere (interne ed esterne).
        
        Returns:
            List[Dict]: Storico esatto dei timestamp in cui la luce è stata accesa.
        """
        logger.info("Avvio sequenza di FLASH SYNC ottico...")
        sync_timestamps = []

        for i in range(3):
            # Accensione e registrazione del tempo esatto
            self.set_lights(100)
            flash_time = datetime.now(timezone.utc)
            sync_timestamps.append({
                "flash_index": i + 1,
                "timestamp": flash_time.isoformat()
            })
            logger.info(f"Flash {i+1} ON -> {flash_time.strftime('%H:%M:%S.%f')}")
            
            time.sleep(0.5)
            
            # Spegnimento
            self.set_lights(0)
            time.sleep(0.5)

        logger.info("Sequenza Flash Sync completata.")
        return sync_timestamps

    def trigger_photo(self, output_dir: str = "./data/raw") -> Optional[str]:
        """
        Invia il comando di scatto, identifica il nuovo file generato e lo scarica.
        """
        os.makedirs(output_dir, exist_ok=True)
        
        try:
            # 1. Recupero lista file prima dello scatto
            resp_before = self._session.get(f"{self.http_api_base}/v1/medias", timeout=5.0)
            resp_before.raise_for_status()
            files_before = set(resp_before.json().get("files", []))

            # 2. Comando di scatto fotografico
            logger.info("Invio comando scatto foto...")
            resp_capture = self._session.post(f"{self.http_api_base}/v1/capture", timeout=5.0)
            resp_capture.raise_for_status()
            capture_ts = datetime.now(timezone.utc)

            # 3. Attesa elaborazione file interno
            time.sleep(1.0)

            # 4. Recupero lista file aggiornata
            resp_after = self._session.get(f"{self.http_api_base}/v1/medias", timeout=5.0)
            resp_after.raise_for_status()
            files_after = set(resp_after.json().get("files", []))

            # Differenza insiemistica per trovare il nuovo file
            new_files = files_after - files_before
            if not new_files:
                logger.error("Nessun nuovo file multimediale rilevato sul ROV dopo lo scatto.")
                return None

            new_filename = new_files.pop()
            
            # 5. Download del file
            logger.info(f"Scaricamento del file: {new_filename}")
            download_url = f"{self.http_api_base}/v1/medias/{new_filename}/download"
            resp_dl = self._session.get(download_url, stream=True, timeout=10.0)
            resp_dl.raise_for_status()

            # Costruzione nome file locale basato su timestamp
            safe_ts = capture_ts.strftime("%Y%m%d_%H%M%S")
            local_ext = Path(new_filename).suffix
            local_filename = f"rov_photo_{safe_ts}{local_ext}"
            local_path = os.path.join(output_dir, local_filename)

            with open(local_path, 'wb') as f:
                for chunk in resp_dl.iter_content(chunk_size=8192):
                    f.write(chunk)

            logger.info(f"Foto salvata con successo: {local_path}")
            return local_path

        except requests.RequestException as e:
            logger.error(f"Errore HTTP durante trigger_photo: {e}")
            return None

    def release(self):
        """Spegne il modulo, chiudendo flussi e thread."""
        self._running = False
        self.stop_recording()
        if self._capture_thread:
            self._capture_thread.join(timeout=2.0)
        if self._cap:
            self._cap.release()
        self._session.close()


class ROVCameraSimulator(ROVCamera):
    """
    Simulatore software della telecamera del ROV per test in locale.
    Eredita l'interfaccia base ma sovrascrive i metodi di I/O per evitare
    chiamate di rete reali.
    """

    def __init__(self, fps: float = 30.0):
        self._sim_fps = fps
        self._running = False
        self._lock = threading.Lock()
        
        self._current_frame = None
        self._current_frame_time = None
        self._is_recording = False
        self._video_writer = None
        self._capture_thread = None
        
        self._start_stream()

    def _start_stream(self):
        if self._running:
            return
        self._running = True
        self._capture_thread = threading.Thread(target=self._simulation_loop, daemon=True)
        self._capture_thread.start()
        logger.info("[SIMULATORE] Flusso video sintetico avviato.")

    def _simulation_loop(self):
        frame_delay = 1.0 / self._sim_fps
        width, height = 640, 480
        
        # Colore base acqua (blu-verde)
        base_color = np.array([120, 80, 20], dtype=np.uint8)

        while self._running:
            start_time = time.perf_counter()
            now = datetime.now(timezone.utc)
            
            # Generazione frame sintetico (rumore + colore acqua)
            noise = np.random.randint(-15, 15, (height, width, 3), dtype=np.int16)
            frame = np.clip(np.full((height, width, 3), base_color) + noise, 0, 255).astype(np.uint8)
            
            # Sovrimpressione Testo (Timestamp simulato)
            text = f"SIMULATOR RTSP | {now.strftime('%H:%M:%S.%f')[:-3]}"
            cv2.putText(frame, text, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            with self._lock:
                self._current_frame = frame
                self._current_frame_time = now
                if self._is_recording and self._video_writer:
                    self._video_writer.write(frame)
                    
            elapsed = time.perf_counter() - start_time
            sleep_time = max(0.0, frame_delay - elapsed)
            time.sleep(sleep_time)

    def set_lights(self, brightness: int) -> bool:
        brightness = max(0, min(100, brightness))
        logger.info(f"[SIMULATORE] Luci impostate a: {brightness}%")
        return True

    def trigger_photo(self, output_dir: str = "./data/raw") -> Optional[str]:
        logger.info("[SIMULATORE] Trigger scatto inviato...")
        time.sleep(1.0)
        
        os.makedirs(output_dir, exist_ok=True)
        now = datetime.now(timezone.utc)
        safe_ts = now.strftime("%Y%m%d_%H%M%S")
        local_path = os.path.join(output_dir, f"sim_photo_{safe_ts}.jpg")
        
        frame, _ = self.capture_frame()
        if frame is not None:
            cv2.imwrite(local_path, frame)
            logger.info(f"[SIMULATORE] Foto fittizia salvata: {local_path}")
            return local_path
        return None

    def is_connected(self) -> bool:
        return self._running