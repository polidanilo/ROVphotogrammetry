"""
Modulo per l'estrazione e la temporizzazione dei fotogrammi dai flussi video.
Gestisce il recupero del timestamp iniziale tramite ffprobe ed esegue il campionamento
sincronizzato dei frame per la pipeline fotogrammetrica.
"""

import json
import os
import subprocess
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import List, Dict
import cv2


def get_video_start_time(video_path: str) -> datetime:
    """
    Estrae il timestamp di creazione iniziale ('creation_time') dai metadati del video
    utilizzando ffprobe. Se il metadato non è presente o il comando fallisce,
    richiede l'inserimento manuale all'utente tramite interfaccia a riga di comando.

    Args:
        video_path (str): Percorso del file video.

    Returns:
        datetime: Oggetto datetime normalizzato in UTC che rappresenta il tempo zero del video.

    Raises:
        FileNotFoundError: Se il file video non esiste.
    """
    path = Path(video_path)
    if not path.exists():
        raise FileNotFoundError(f"File video non trovato al percorso: {video_path}")

    # Comando per interrogare ffprobe ed ottenere i tag del formato e degli stream in JSON
    cmd = [
        "ffprobe", 
        "-v", "quiet", 
        "-print_format", "json", 
        "-show_entries", "format_tags=creation_time:stream_tags=creation_time", 
        str(path)
    ]

    try:
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
        data = json.loads(result.stdout)
        
        creation_time_str = None
        
        # Cerca nei metadati generali del contenitore (format)
        if "format" in data and "tags" in data["format"]:
            creation_time_str = data["format"]["tags"].get("creation_time")
        
        # In subordine, cerca nei metadati dei singoli stream video
        if not creation_time_str and "streams" in data:
            for stream in data["streams"]:
                if "tags" in stream:
                    creation_time_str = stream["tags"].get("creation_time")
                    if creation_time_str:
                        break

        if creation_time_str:
            # Python 3.11 gestisce la specifica ISO 8601 con suffisso 'Z' nativamente
            # Sostituiamo 'Z' con un offset esplicito (+00:00) per compatibilità estesa
            clean_time_str = creation_time_str.replace("Z", "+00:00")
            dt = datetime.fromisoformat(clean_time_str)
            return dt.astimezone(timezone.utc)

    except (subprocess.SubprocessError, json.JSONDecodeError, ValueError):
        # Fallback non bloccante in caso di problemi di esecuzione o parsing
        pass

    # Fallback manuale via terminale se ffprobe non rileva il metadato
    print(f"\n[AVVISO] Impossibile recuperare il metadato 'creation_time' per: {path.name}")
    while True:
        user_input = input("Inserisci manualmente la data e ora di inizio (Formato richiesto YYYY-MM-DD HH:MM:SS): ").strip()
        try:
            dt = datetime.strptime(user_input, "%Y-%m-%d %H:%M:%S")
            return dt.replace(tzinfo=timezone.utc)
        except ValueError:
            print("[ERRORE] Formato inserito non valido. Riprova.")


def extract_frames(
    video_path: str, 
    output_dir: str, 
    interval_seconds: float, 
    camera_id: str, 
    start_time: datetime
) -> List[Dict]:
    """
    Campiona ed estrae i fotogrammi dal file video ad intervalli regolari di tempo.
    Salva ogni frame estratto come immagine JPEG associando il rispettivo timestamp calcolato.

    Args:
        video_path (str): Percorso del file video sorgente.
        output_dir (str): Cartella di destinazione dove memorizzare i fotogrammi.
        interval_seconds (float): Intervallo di campionamento espresso in secondi (es. 1.0 = 1Hz).
        camera_id (str): Identificativo univoco della telecamera (es. 'insta_nadir_left', 'rov_main').
        start_time (datetime): Timestamp assoluto associato all'inizio del video (tempo zero).

    Returns:
        List[Dict]: Lista di dizionari contenente le informazioni di ciascun frame estratto:
            - 'frame_path': str (percorso assoluto o relativo dell'immagine salvata)
            - 'timestamp': datetime (data e ora esatta del fotogramma in UTC)
            - 'frame_number': int (indice numerico del frame all'interno del video originario)
            - 'camera_id': str (ID della sorgente ottica)

    Raises:
        FileNotFoundError: Se la cartella di output o il file video non esistono.
        ValueError: Se il file video risulta corrotto, illeggibile o privo di framerate valido.
    """
    video_p = Path(video_path)
    out_p = Path(output_dir)

    if not video_p.exists():
        raise FileNotFoundError(f"File video sorgente non trovato: {video_path}")
    if not out_p.exists():
        raise FileNotFoundError(f"La cartella di output specificata non esiste: {output_dir}")

    cap = cv2.VideoCapture(str(video_p))
    if not cap.isOpened():
        raise ValueError(f"Impossibile aprire il file video. Struttura corrotta o codec non supportato: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    if fps <= 0 or total_frames <= 0:
        cap.release()
        raise ValueError(f"Proprietà video non valide rilevate da OpenCV (FPS: {fps}, Total Frames: {total_frames}).")

    extracted_records = []
    
    # Calcolo dello step espresso in numero di frame per ottimizzare lo scorrimento
    frame_step = int(fps * interval_seconds)
    if frame_step <= 0:
        frame_step = 1  # Fallback a cattura sequenziale se l'intervallo è più rapido del singolo frame

    # Forziamo l'allineamento UTC del tempo di partenza se non specificato
    base_time = start_time.astimezone(timezone.utc) if start_time.tzinfo else start_time.replace(tzinfo=timezone.utc)

    for frame_number in range(0, total_frames, frame_step):
        # Spostamento diretto dell'indice del lettore al frame desiderato (ottimizzazione seek)
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
        ret, frame = cap.read()
        if not ret:
            # Interruzione se la lettura fallisce prematuramente o finisce lo stream
            break

        # Calcolo analitico del timestamp del frame basato sull'indice e sul framerate effettivo
        seconds_offset = frame_number / fps
        frame_timestamp = base_time + timedelta(seconds=seconds_offset)

        # Generazione del nome del file sicuro. I due punti ':' tipici della stringa ISO 
        # vengono sostituiti con dei trattini '-' per garantire la compatibilità cross-platform su filesystem Windows/WSL
        timestamp_iso_safe = frame_timestamp.isoformat().replace(":", "-")
        filename = f"{camera_id}_{timestamp_iso_safe}.jpg"
        frame_path = out_p / filename

        # Scrittura su disco del file JPEG
        success = cv2.imwrite(str(frame_path), frame)
        if not success:
            cap.release()
            raise IOError(f"Fallito il salvataggio su disco del fotogramma: {frame_path}")

        extracted_records.append({
            "frame_path": str(frame_path),
            "timestamp": frame_timestamp,
            "frame_number": frame_number,
            "camera_id": camera_id
        })

    cap.release()
    return extracted_records