"""
Modulo di utilità per la gestione delle operazioni di File I/O del progetto.
Fornisce funzioni helper per la creazione di directory, gestione sicura di file JSON,
scansione di immagini e manipolazione dei percorsi sul filesystem.
"""

import os
import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Union


def ensure_dir(path: Union[str, Path]) -> Path:
    """
    Verifica l'esistenza di una directory e, nel caso non sia presente,
    la crea ricorsivamente lungo il percorso specificato.

    Args:
        path (Union[str, Path]): Il percorso della cartella da verificare/creare.

    Returns:
        Path: Oggetto Path della directory validata.
    """
    path_obj = Path(path)
    path_obj.mkdir(parents=True, exist_ok=True)
    return path_obj


def save_json(data: Dict[str, Any], path: Union[str, Path]) -> None:
    """
    Salva un dizionario Python in un file JSON strutturato e indentato,
    garantendo la corretta codifica dei caratteri speciali tramite UTF-8.

    Args:
        data (Dict[str, Any]): Il dizionario da serializzare.
        path (Union[str, Path]): Il percorso del file di destinazione.
    """
    path_obj = Path(path)
    ensure_dir(path_obj.parent)
    
    with open(path_obj, mode="w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


def load_json(path: Union[str, Path]) -> Dict[str, Any]:
    """
    Carica un file JSON restituendo il rispettivo dizionario Python.
    Gestisce l'assenza del file sollevando un'eccezione esplicita.

    Args:
        path (Union[str, Path]): Il percorso del file JSON da leggere.

    Returns:
        Dict[str, Any]: Il dizionario contenente i dati letti.

    Raises:
        FileNotFoundError: Se il file non esiste al percorso indicato.
    """
    path_obj = Path(path)
    if not path_obj.exists():
        raise FileNotFoundError(f"[ERRORE I/O] Impossibile caricare il file. Percorso inesistente: {path_obj.resolve()}")
        
    with open(path_obj, mode="r", encoding="utf-8") as f:
        return json.load(f)


def list_images(folder: Union[str, Path], extensions: List[str] = ['.jpg', '.jpeg', '.png']) -> List[Path]:
    """
    Scansiona una cartella e restituisce una lista ordinata alfabeticamente 
    dei percorsi assoluti delle sole immagini che corrispondono alle estensioni indicate.
    L'ispezione è case-insensitive per supportare i formati nativi delle action cam (es. .JPG).

    Args:
        folder (Union[str, Path]): La cartella da scansionare.
        extensions (List[str]): Lista delle estensioni ammesse (es. ['.jpg', '.png']).

    Returns:
        List[Path]: Lista ordinata di oggetti Path.
    """
    folder_path = Path(folder)
    if not folder_path.exists() or not folder_path.is_dir():
        return []

    found_images = []
    # Scansione per ciascuna estensione inserita nel filtro
    for ext in extensions:
        lower_ext = ext.lower()
        upper_ext = ext.upper()
        
        # Intercettazione sia di estensioni minuscole che maiuscole
        found_images.extend(folder_path.glob(f"*{lower_ext}"))
        found_images.extend(folder_path.glob(f"*{upper_ext}"))

    # Rimozione di eventuali duplicati e ordinamento deterministico
    return sorted(list(set(found_images)))


def timestamp_filename(prefix: str, extension: str) -> str:
    """
    Genera una stringa di nome file univoca basata sul tempo corrente nel formato:
    prefix_YYYYMMDD_HHMMSS.extension

    Args:
        prefix (str): Prefisso descrittivo iniziale (es. 'report' o 'master_log').
        extension (str): Estensione finale del file (es. 'csv' o '.json').

    Returns:
        str: Il nome del file formattato.
    """
    now_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    clean_ext = extension.lstrip('.')
    return f"{prefix}_{now_str}.{clean_ext}"


def copy_with_structure(src: Union[str, Path], dst_root: Union[str, Path]) -> Path:
    """
    Copia un file all'interno di una cartella di destinazione radice, preservando
    la struttura gerarchica relativa delle directory rispetto alla cartella di lavoro attuale (CWD).
    Utile per archiviare dataset mantenendo la separazione tra le diverse telecamere.

    Args:
        src (Union[str, Path]): Percorso del file sorgente da copiare.
        dst_root (Union[str, Path]): Cartella radice di destinazione del backup.

    Returns:
        Path: Il percorso assoluto del nuovo file copiato.
    """
    src_path = Path(src).resolve()
    dst_root_path = Path(dst_root).resolve()

    try:
        # Tenta di isolare la struttura delle cartelle relativa alla cartella di esecuzione principale
        relative_structure = src_path.relative_to(Path.cwd())
        dest_target_path = dst_root_path / relative_structure
    except ValueError:
        # Fallback di sicurezza: se il file si trova al di fuori dell'albero di esecuzione, 
        # viene copiato direttamente mantenendo solo il nome del file
        dest_target_path = dst_root_path / src_path.name

    # Assicura la creazione dell'intera catena di sotto-cartelle di destinazione
    dest_target_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_path, dest_target_path)
    
    return dest_target_path


# ==========================================
# SEZIONE DI VERIFICA COMPONENTE (MAIN)
# ==========================================
if __name__ == "__main__":
    print("--- Avvio Test Funzioni Helper utils/file_io.py ---")
    
    test_workspace = Path("./data/test_io")
    ensure_dir(test_workspace)
    print(f"[TEST 1] Cartella temporanea creata/verificata: {test_workspace}")

    # Test Serializzazione JSON
    mock_data = {"progetto": "rov-photogrammetry", "stato": "funzionante", "versione": 1.0}
    json_filepath = test_workspace / "config_test.json"
    save_json(mock_data, json_filepath)
    print(f"[TEST 2] File JSON scritto correttamente in: {json_filepath}")

    # Test Lettura JSON
    loaded_data = load_json(json_filepath)
    print(f"[TEST 3] JSON caricato con successo. Validazione campo 'progetto': {loaded_data.get('progetto')}")

    # Test Generazione Nome File con Timestamp
    ts_name = timestamp_filename("rilievo_posidonia", "csv")
    print(f"[TEST 4] Stringa nome file generata: {ts_name}")

    # Test Scansione File Grafici
    dummy_img_path = test_workspace / "left_01.JPG"
    with open(dummy_img_path, "w") as f:
        f.write("MOCK_IMAGE_DATA")
    
    images_list = list_images(test_workspace)
    print(f"[TEST 5] Immagini individuate nella cartella (Case-Insensitive): {[p.name for p in images_list]}")

    # Pulizia controllata dell'ambiente di test
    shutil.rmtree(test_workspace, ignore_errors=True)
    print("--- Test File I/O Completato con Successo ---")