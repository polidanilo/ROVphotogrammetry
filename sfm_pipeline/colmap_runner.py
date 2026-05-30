"""
Modulo per l'esecuzione automatizzata della pipeline Structure from Motion (SfM) con COLMAP.
Gestisce l'iniezione dei metadati spaziali EXIF (GPS-Aided Photogrammetry)
e orchestra i processi di ricostruzione 3D sparsa e densa.
"""

import os
import subprocess
import shutil
import csv
from pathlib import Path
from typing import List, Optional, Tuple
import datetime

import piexif

try:
    from utils.logger import get_logger
except ImportError:
    import logging
    def get_logger(name):
        logger = logging.getLogger(name)
        if not logger.hasHandlers():
            logging.basicConfig(level=logging.INFO, format="[%(asctime)s] [%(levelname)s] %(message)s")
        return logger

logger = get_logger("ColmapRunner")


def check_colmap_installation() -> bool:
    """
    Verifica la presenza dell'eseguibile COLMAP nel PATH di sistema.
    
    Returns:
        bool: True se installato e accessibile, False altrimenti.
    """
    try:
        result = subprocess.run(["colmap", "help"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if result.returncode == 0:
            logger.info("Verifica sistema: Eseguibile COLMAP rilevato correttamente.")
            return True
    except FileNotFoundError:
        pass
    
    logger.error("COLMAP non è installato o non è presente nel PATH di sistema.")
    logger.error("Per installarlo su Ubuntu/WSL Debian, eseguire il seguente comando:")
    logger.error("  sudo apt update && sudo apt install colmap")
    return False


def _to_deg_min_sec(decimal_degree: float) -> Tuple[Tuple[int, int], Tuple[int, int], Tuple[int, int]]:
    """
    Converte coordinate decimali (float) nel formato razionale GMS (Gradi, Minuti, Secondi) 
    richiesto dalle specifiche EXIF v2.3.
    """
    is_positive = decimal_degree >= 0
    abs_dd = abs(decimal_degree)
    
    degrees = int(abs_dd)
    minutes_float = (abs_dd - degrees) * 60
    minutes = int(minutes_float)
    seconds_float = (minutes_float - minutes) * 60
    seconds = int(seconds_float * 10000)  # Moltiplicatore per preservare precisione
    
    # Formato razionale di piexif: (numeratore, denominatore)
    return ((degrees, 1), (minutes, 1), (seconds, 10000))


def inject_gps_exif(images_dir: str, csv_path: str) -> int:
    """
    Legge il CSV di data fusion e sovrascrive i tag EXIF GPS delle immagini.
    Questo abilita il posizionamento spaziale ottimizzato durante la SfM.

    Args:
        images_dir (str): Cartella contenente i fotogrammi estratti.
        csv_path (str): Percorso del file master_telemetry.csv.

    Returns:
        int: Numero di immagini aggiornate con successo.
    """
    if not os.path.exists(csv_path):
        logger.error(f"File CSV non trovato al percorso: {csv_path}")
        return 0

    success_count = 0
    img_dir_path = Path(images_dir)

    with open(csv_path, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            img_rel_path = row.get("frame_path", "")
            if not img_rel_path:
                continue
                
            # Il path nel CSV potrebbe essere relativo alla root. Estraiamo il nome.
            img_filename = os.path.basename(img_rel_path)
            full_img_path = img_dir_path / img_filename

            if not full_img_path.exists():
                logger.warning(f"Immagine non trovata, skip georeferenziazione: {full_img_path}")
                continue

            try:
                lat = float(row["lat"])
                lon = float(row["lon"])
                ele = float(row["elevation"])
                
                # Inizializza dizionario EXIF esistente o vuoto
                try:
                    exif_dict = piexif.load(str(full_img_path))
                except piexif.InvalidImageDataError:
                    exif_dict = {"0th": {}, "Exif": {}, "GPS": {}, "1st": {}, "thumbnail": None}

                # Costruzione tag EXIF GPS standardizzati
                lat_deg = _to_deg_min_sec(lat)
                lon_deg = _to_deg_min_sec(lon)
                lat_ref = b'N' if lat >= 0 else b'S'
                lon_ref = b'E' if lon >= 0 else b'W'

                exif_dict["GPS"][piexif.GPSIFD.GPSLatitudeRef] = lat_ref
                exif_dict["GPS"][piexif.GPSIFD.GPSLatitude] = lat_deg
                exif_dict["GPS"][piexif.GPSIFD.GPSLongitudeRef] = lon_ref
                exif_dict["GPS"][piexif.GPSIFD.GPSLongitude] = lon_deg
                
                # Altitudine (Elevazione)
                ele_rational = (int(abs(ele) * 100), 100)
                exif_dict["GPS"][piexif.GPSIFD.GPSAltitudeRef] = 0 if ele >= 0 else 1
                exif_dict["GPS"][piexif.GPSIFD.GPSAltitude] = ele_rational

                # Scrittura metadati
                exif_bytes = piexif.dump(exif_dict)
                piexif.insert(exif_bytes, str(full_img_path))
                success_count += 1

            except (KeyError, ValueError) as e:
                logger.error(f"Dati telemetrici non validi per {img_filename}: {e}")
            except Exception as e:
                logger.error(f"Errore scrittura EXIF per {img_filename}: {e}")

    logger.info(f"Georeferenziazione EXIF completata: {success_count} immagini aggiornate.")
    return success_count


class ColmapRunner:
    """
    Orchestratore della pipeline Structure from Motion.
    Gestisce il database SQLite, l'estrazione delle feature, il match geometrico
    e la triangolazione tridimensionale (Bundle Adjustment).
    """

    def __init__(self, images_dir: str, workspace_dir: str = "./data/sfm_output", dry_run: bool = True):
        self.images_dir = Path(images_dir).resolve()
        self.workspace_dir = Path(workspace_dir).resolve()
        self.dry_run = dry_run

        self.db_path = self.workspace_dir / "database.db"
        self.sparse_dir = self.workspace_dir / "sparse"
        self.dense_dir = self.workspace_dir / "dense"

        if not self.dry_run:
            self.workspace_dir.mkdir(parents=True, exist_ok=True)
            self.sparse_dir.mkdir(parents=True, exist_ok=True)
            self.dense_dir.mkdir(parents=True, exist_ok=True)

    def _run_cmd(self, command: List[str], step_name: str):
        """Esegue un comando di sistema bloccante o lo simula (dry-run)."""
        logger.info(f"=== Avvio Fase: {step_name} ===")
        cmd_str = " ".join(command)
        
        if self.dry_run:
            logger.info(f"[DRY-RUN] Comando simulato: {cmd_str}")
            return True

        logger.info(f"Esecuzione in corso: {cmd_str}")
        start_t = datetime.datetime.now()
        try:
            result = subprocess.run(command, check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            logger.debug(result.stdout)
            delta = datetime.datetime.now() - start_t
            logger.info(f"[SUCCESSO] {step_name} completato in {delta.total_seconds():.1f}s")
            return True
        except subprocess.CalledProcessError as e:
            logger.error(f"[FALLIMENTO] {step_name} terminato con errore (Code {e.returncode}).")
            logger.error(f"Dettaglio output: {e.stdout}")
            return False

    def run_pipeline(self, use_gpu: bool = False):
        """
        Esegue la sequenza canonica di elaborazione fotogrammetrica sparsa.
        """
        if not self.dry_run and not check_colmap_installation():
            return

        logger.info(f"Inizio SfM Pipeline. Workspace: {self.workspace_dir}")
        gpu_flag = "1" if use_gpu else "0"

        # 1. Feature Extraction
        cmd_extract = [
            "colmap", "feature_extractor",
            "--database_path", str(self.db_path),
            "--image_path", str(self.images_dir),
            "--SiftExtraction.use_gpu", gpu_flag
        ]
        if not self._run_cmd(cmd_extract, "Estrazione Feature (SIFT)"): return

        # 2. Feature Matching (Spaziale, sfrutta i dati GPS se presenti)
        cmd_match = [
            "colmap", "spatial_matcher",
            "--database_path", str(self.db_path),
            "--SiftMatching.use_gpu", gpu_flag,
            "--SpatialMatching.is_gps", "1"
        ]
        if not self._run_cmd(cmd_match, "Match Geospaziale (Spatial Matcher)"): return

        # 3. Sparse Reconstruction (Triangolazione e Bundle Adjustment)
        cmd_mapper = [
            "colmap", "mapper",
            "--database_path", str(self.db_path),
            "--image_path", str(self.images_dir),
            "--output_path", str(self.sparse_dir)
        ]
        if not self._run_cmd(cmd_mapper, "Ricostruzione Sparsa 3D (Mapper)"): return

        logger.info("Pipeline SfM primaria terminata con successo.")

    def export_to_ply(self, input_model_dir: Optional[str] = None, output_filename: str = "sparse_cloud.ply"):
        """
        Converte il formato binario nativo di COLMAP in una Nuvola di Punti (Point Cloud) 
        aperta (.ply), importabile in QGIS o Blender.
        """
        if not input_model_dir:
            input_model_dir = self.sparse_dir / "0"  # Default al primo modello generato

        input_path = Path(input_model_dir)
        out_ply_path = self.workspace_dir / output_filename

        if not self.dry_run and not input_path.exists():
            logger.error(f"Modello sorgente non trovato per esportazione: {input_path}")
            return False

        cmd_export = [
            "colmap", "model_converter",
            "--input_path", str(input_path),
            "--output_path", str(out_ply_path),
            "--output_type", "PLY"
        ]
        
        return self._run_cmd(cmd_export, "Esportazione Point Cloud (.ply)")


# ==========================================
# ESECUZIONE MAIN (TEST)
# ==========================================
if __name__ == "__main__":
    print("--- Test del Modulo COLMAP SfM Pipeline ---")
    
    frames_path = "./data/extracted_frames"
    csv_master_path = "./data/master_bici.csv"
    
    # Test Modulo EXIF
    if os.path.exists(csv_master_path) and os.path.exists(frames_path):
        print(f"\n[TEST 1] Iniezione EXIF GPS nelle immagini in {frames_path}...")
        inject_gps_exif(frames_path, csv_master_path)
    else:
        print("\n[AVVISO] Test EXIF saltato: file CSV o cartella frame non trovati.")

    # Test Orchestratore Pipeline (Dry Run = True)
    print("\n[TEST 2] Simulazione Esecuzione C++ COLMAP Pipeline...")
    sfm_runner = ColmapRunner(images_dir=frames_path, workspace_dir="./data/sfm_output", dry_run=True)
    sfm_runner.run_pipeline(use_gpu=False)
    sfm_runner.export_to_ply()