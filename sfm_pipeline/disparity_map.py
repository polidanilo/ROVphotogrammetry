"""
Modulo per il calcolo della disparità stereoscopica e della mappa di profondità.
Abilita la misurazione metrica non invasiva di organismi marini e substrati sommersi.
"""

import os
import json
from pathlib import Path
from typing import Tuple, Dict, Any, Optional
import cv2
import numpy as np


def load_stereo_params(path: str) -> Dict[str, Any]:
    """
    Carica i parametri di calibrazione stereoscopica precedentemente estratti.

    Args:
        path (str): Percorso del file stereo_params.json.

    Returns:
        Dict: Parametri geometrici e matrici intrinseche/estrinseche.
    """
    if not os.path.exists(path):
        raise FileNotFoundError(f"File parametri stereo non trovato al percorso: {path}")
    
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def rectify_stereo_pair(
    left_img: np.ndarray, 
    right_img: np.ndarray, 
    stereo_params: Dict[str, Any]
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Applica la rettifica epipolare alla coppia stereo. Allinea i piani immagine
    in modo che i punti corrispondenti si trovino sulla stessa riga orizzontale.

    Args:
        left_img (np.ndarray): Immagine fotocamera sinistra (BGR).
        right_img (np.ndarray): Immagine fotocamera destra (BGR).
        stereo_params (Dict): Parametri di calibrazione caricati.

    Returns:
        Tuple[np.ndarray, np.ndarray]: Coppia di immagini rettificate.
    """
    # Estrazione matrici dal file di configurazione
    mtx_l = np.array(stereo_params["mtx_left"])
    dist_l = np.array(stereo_params["dist_left"])
    mtx_r = np.array(stereo_params["mtx_right"])
    dist_r = np.array(stereo_params["dist_right"])
    R = np.array(stereo_params["R"])
    T = np.array(stereo_params["T"])
    
    w = stereo_params["image_width"]
    h = stereo_params["image_height"]

    # Calcolo delle matrici di rotazione e proiezione di rettifica
    R1, R2, P1, P2, Q, _, _ = cv2.stereoRectify(
        mtx_l, dist_l, mtx_r, dist_r, (w, h), R, T, flags=cv2.CALIB_ZERO_DISPARITY, alpha=0
    )

    # Generazione delle mappe di rimappatura per la fotocamera sinistra
    map1_l, map2_l = cv2.initUndistortRectifyMap(mtx_l, dist_l, R1, P1, (w, h), cv2.CV_16SC2)
    # Generazione delle mappe di rimappatura per la fotocamera destra
    map1_r, map2_r = cv2.initUndistortRectifyMap(mtx_r, dist_r, R2, P2, (w, h), cv2.CV_16SC2)

    # Applicazione geometrica della rettifica tramite interpolazione lineare
    rect_l = cv2.remap(left_img, map1_l, map2_l, cv2.INTER_LINEAR)
    rect_r = cv2.remap(right_img, map1_r, map2_r, cv2.INTER_LINEAR)

    return rect_l, rect_r


def compute_disparity(
    left_rect: np.ndarray, 
    right_rect: np.ndarray, 
    num_disparities: int = 96, 
    block_size: int = 11
) -> np.ndarray:
    """
    Calcola la mappa di disparità utilizzando l'algoritmo Semi-Global Block Matching (SGBM).

    Args:
        left_rect (np.ndarray): Immagine sinistra rettificata (BGR o grigio).
        right_rect (np.ndarray): Immagine destra rettificata (BGR o grigio).
        num_disparities (int): Range di ricerca della disparità (deve essere divisibile per 16).
        block_size (int): Dimensione della finestra di match lineare (dispari, >= 3).

    Returns:
        np.ndarray: Mappa di disparità float32 normalizzata in pixel.
    """
    gray_l = cv2.cvtColor(left_rect, cv2.COLOR_BGR2GRAY)
    gray_r = cv2.cvtColor(right_rect, cv2.COLOR_BGR2GRAY)

    # Bilanciamento dei parametri energetici P1 e P2 basato sul numero di canali
    # Controllano la penalizzazione dei cambi di profondità fluidi o netti
    p1 = 8 * 1 * block_size ** 2
    p2 = 32 * 1 * block_size ** 2

    stereo = cv2.StereoSGBM_create(
        minDisparity=0,
        numDisparities=num_disparities,
        blockSize=block_size,
        P1=p1,
        P2=p2,
        disp12MaxDiff=1,
        uniquenessRatio=10,
        speckleWindowSize=100,
        speckleRange=32,
        mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY
    )

    # Il calcolo nativo restituisce valori in formato 16-bit fixed point (moltiplicati per 16)
    disparity_16s = stereo.compute(gray_l, gray_r)
    
    # Conversione in float32 reale dividendo per il fattore di scala interno di OpenCV
    disparity_map = disparity_16s.astype(np.float32) / 16.0
    
    return disparity_map


def disparity_to_depth(disparity_map: np.ndarray, baseline_cm: float, focal_length_px: float) -> np.ndarray:
    """
    Trasforma algebricamente la mappa di disparità in coordinate metriche di profondità.
    Formula: Z = (b * f) / d

    Args:
        disparity_map (np.ndarray): Mappa di disparità in pixel (float32).
        baseline_cm (float): Distanza tra i centri ottici delle lenti in cm.
        focal_length_px (float): Lunghezza focale della fotocamera espressa in pixel (fx).

    Returns:
        np.ndarray: Mappa di profondità metrica espressa in centimetri.
    """
    depth_map = np.zeros_like(disparity_map)

    # Identificazione delle zone di disparità valide per evitare divisioni per zero o valori negativi
    # OpenCV assegna valori negativi o inferiori a zero ai pixel in cui il matching è fallito
    valid_mask = disparity_map > 0.1

    # Applicazione della proporzione geometrica triangolare
    depth_map[valid_mask] = (baseline_cm * focal_length_px) / disparity_map[valid_mask]
    
    # Assegnazione di un valore nullo o di clipping alle aree prive di corrispondenza ottica
    depth_map[~valid_mask] = 0.0
    
    return depth_map


def measure_object(depth_map: np.ndarray, x1: int, y1: int, x2: int, y2: int) -> float:
    """
    Estrae la distanza media stimata (profondità) all'interno di una bounding box.
    Consente il campionamento volumetrico e la stima dimensionale della fauna marina.

    Args:
        depth_map (np.ndarray): Mappa delle profondità metriche (cm).
        x1, y1: Coordinate del vertice in alto a sinistra della ROI.
        x2, y2: Coordinate del vertice in basso a destra della ROI.

    Returns:
        float: Distanza media in centimetri dall'obiettivo.
    """
    # Estrazione della regione di interesse (Region of Interest)
    roi = depth_map[y1:y2, x1:x2]
    
    # Escludiamo dal calcolo statistico i pixel non validi (valore 0.0)
    valid_depths = roi[roi > 0.0]
    
    if len(valid_depths) == 0:
        return 0.0
        
    # Calcolo della media robusta priva di out-of-bounds
    return float(np.mean(valid_depths))


def _generate_synthetic_stereo_pair(img_w=640, img_h=480) -> Tuple[np.ndarray, np.ndarray]:
    """Genera una coppia stereo sintetica geometrica con parallasse controllata per i test."""
    left = np.zeros((img_h, img_w, 3), dtype=np.uint8)
    right = np.zeros((img_h, img_w, 3), dtype=np.uint8)
    
    # Riempimento sfondo con pattern per facilitare il block matching
    for y in range(0, img_h, 20):
        for x in range(0, img_w, 20):
            if (x // 20 + y // 20) % 2 == 0:
                cv2.rectangle(left, (x, y), (x+20, y+20), (40, 40, 40), -1)
                cv2.rectangle(right, (x, y), (x+20, y+20), (40, 40, 40), -1)

    # Disegno di un oggetto circolare "vicino" (Maggiore disparità, es. 32 pixel di sfasamento)
    cv2.circle(left, (320, 240), 60, (0, 0, 255), -1)
    cv2.circle(right, (320 - 32, 240), 60, (0, 0, 255), -1)
    
    # Inserimento trama interna all'oggetto per l'algoritmo di texture matching
    cv2.circle(left, (320, 240), 20, (0, 255, 255), -1)
    cv2.circle(right, (320 - 32, 240), 20, (0, 255, 255), -1)

    return left, right


# ==========================================
# RUNNER SCRIPT INTERNO (MAIN)
# ==========================================
if __name__ == "__main__":
    print("--- Avvio Pipeline Analitica Mappa di Disparità ---")

    # Percorsi di configurazione
    raw_dir = Path("./data/raw")
    output_dir = Path("./data/output")
    output_dir.mkdir(parents=True, exist_ok=True)

    left_path = raw_dir / "left_test.jpg"
    right_path = raw_dir / "right_test.jpg"
    params_path = "./data/calibration/stereo_params.json"

    # Caricamento delle immagini o generazione dei mock geometrici 3D
    if left_path.exists() and right_path.exists():
        print("[DATA] Caricamento coppia stereo reale da cartella data/raw...")
        img_L = cv2.imread(str(left_path))
        img_R = cv2.imread(str(right_path))
    else:
        print("[MOCK] File di test non rilevati. Generazione di una coppia di forme geometriche sintetiche...")
        img_L, img_R = _generate_synthetic_stereo_pair()

    # Creazione parametri di calibrazione di ripiego se il JSON non è ancora stato generato
    if os.path.exists(params_path):
        stereo_config = load_stereo_params(params_path)
    else:
        print("[AVVISO] stereo_params.json assente. Caricamento configurazione ottica di fallback (Baseline: 12.5cm).")
        stereo_config = {
            "image_width": img_L.shape[1],
            "image_height": img_L.shape[0],
            "mtx_left": [[700.0, 0.0, img_L.shape[1]/2], [0.0, 700.0, img_L.shape[0]/2], [0.0, 0.0, 1.0]],
            "dist_left": [0.0, 0.0, 0.0, 0.0],
            "mtx_right": [[700.0, 0.0, img_R.shape[1]/2], [0.0, 700.0, img_R.shape[0]/2], [0.0, 0.0, 1.0]],
            "dist_right": [0.0, 0.0, 0.0, 0.0],
            "R": [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
            "T": [[-12.5], [0.0], [0.0]]  # Traslazione di 12.5 cm su asse X
        }

    # 1. Esecuzione della rettifica epipolare delle linee
    print("[PROCESSING] Rettifica geometrica dei piani sensore...")
    rectified_L, rectified_R = rectify_stereo_pair(img_L, img_R, stereo_config)

    # 2. Estrazione della disparità locale via SGBM
    print("[PROCESSING] Esecuzione Semi-Global Block Matching (OpenCV SGBM)...")
    disp_map = compute_disparity(rectified_L, rectified_R, num_disparities=64, block_size=9)

    # 3. Trasformazione metrica in mappa delle profondità (in centimetri)
    base_line = abs(stereo_config["T"][0][0])
    focal_len = stereo_config["mtx_left"][0][0]
    
    print(f"[PROCESSING] Calcolo mappa metrico-batimetrica (Baseline: {base_line} cm, Focale: {focal_len} px)...")
    z_map = disparity_to_depth(disp_map, baseline_cm=base_line, focal_length_px=focal_len)

    # 4. Simulazione di una misura biologica al centro della ROI (es. Diametro di una Gorgonia o Conchiglia)
    roi_distance = measure_object(z_map, 260, 180, 380, 300)
    print(f"\n[RISULTATO METRICO] Distanza stimata dell'oggetto centrale calcolata: {roi_distance:.2f} cm")

    # 5. Normalizzazione e colorazione della mappa per l'output visivo finale
    disp_vis = cv2.normalize(disp_map, None, alpha=0, beta=255, norm_type=cv2.NORM_MINMAX, dtype=cv2.CV_8U)
    depth_colored = cv2.applyColorMap(disp_vis, cv2.COLORMAP_JET)

    # Mascheramento dei pixel non validi per mantenere pulito lo sfondo del grafico
    depth_colored[disp_map <= 0] = 0

    out_file = output_dir / "depth_map_test.jpg"
    cv2.imwrite(str(out_file), depth_colored)
    print(f"[SUCCESS] Salvataggio mappa di profondità termografica completato in: {out_file.resolve()}")