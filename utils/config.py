"""
Modulo di configurazione globale per il progetto rov-photogrammetry.
Gestisce il caricamento delle variabili d'ambiente dal file .env e la loro validazione.
"""

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv


@dataclass
class Config:
    """
    Infrastruttura dati per i parametri operativi del sistema ROV-Boa.
    Tutti i tipi sono fortemente tipizzati per prevenire eccezioni a runtime.
    """
    rov_udp_port: int
    rov_rtsp_url: str
    rov_http_api_base: str
    baseline_stereo_cm: float
    data_dir: Path


def get_config() -> Config:
    """
    Esegue il parsing delle variabili d'ambiente definite nel file .env.
    Inizializza l'oggetto Config applicando i valori di default dove omesso.

    Returns:
        Config: Istanza immutabile dei parametri di configurazione del sistema.
    """
    # Carica le variabili dal file .env nella radice del progetto
    load_dotenv()

    # Lettura parametri con gestione dei valori di default (concorrenti con .env.example)
    udp_port = int(os.getenv("ROV_UDP_PORT", 8500))
    rtsp_url = os.getenv("ROV_RTSP_URL", "rtsp://admin:admin@192.168.1.88:8554/stream/0/0")
    http_api = os.getenv("ROV_HTTP_API_BASE", "http://192.168.1.88:80")
    baseline = float(os.getenv("BASELINE_STEREO_CM", 12.5))
    
    # Gestione dinamica della cartella dati
    data_path_str = os.getenv("DATA_DIR", "./data")
    data_dir = Path(data_path_str).resolve()

    # Creazione della directory dei dati se non presente sul filesystem
    data_dir.mkdir(parents=True, exist_ok=True)

    return Config(
        rov_udp_port=udp_port,
        rov_rtsp_url=rtsp_url,
        rov_http_api_base=http_api,
        baseline_stereo_cm=baseline,
        data_dir=data_dir
    )