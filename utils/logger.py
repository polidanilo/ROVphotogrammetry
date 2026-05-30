"""
Infrastruttura di logging centralizzata per la pipeline fotogrammetrica.
Configura i formati di output sia per l'ispezione a console che per lo storage su file.
"""

import logging
import sys
from pathlib import Path


def get_logger(name: str) -> logging.Logger:
    """
    Inizializza o recupera un logger tracciabile configurato secondo le specifiche del framework.
    Il formato applicato è: [TIMESTAMP] [MODULO] [LEVEL] messaggio

    Args:
        name (str): Nome del modulo chiamante (solitamente passato tramite __name__).

    Returns:
        logging.Logger: Istanza del logger configurata con doppio handler.
    """
    logger = logging.getLogger(name)
    
    # Impedisce la duplicazione dei messaggi se il logger è già stato inizializzato
    if logger.hasHandlers():
        return logger

    logger.setLevel(logging.DEBUG)

    # Definizione del formato stringa personalizzato richiesto
    log_format = "[%(asctime)s] [%(name)s] [%(levelname)s] %(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"
    formatter = logging.Formatter(log_format, datefmt=date_format)

    # 1. Configurazione Handler per Console (StreamHandler)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)  # A console mostra solo INFO, WARNING e ERROR
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # 2. Configurazione Handler per File (FileHandler)
    # Individuazione della cartella logs dinamica rispetto alla radice del progetto
    log_dir = Path(__file__).resolve().parent.parent / "data" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file_path = log_dir / "pipeline.log"

    file_handler = logging.FileHandler(str(log_file_path), encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)  # Su file scrive tutto, incluso il DEBUG dettagliato
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger