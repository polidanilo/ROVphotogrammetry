"""
Modulo per la calibrazione stereoscopica delle fotocamere.
Estrazione dei corner della scacchiera, stima delle matrici intrinseche
ed estrinseche, validazione dell'errore RMS e calcolo della baseline geometrica.
"""

import os
import glob
import json
import math
from pathlib import Path
from typing import Tuple, Dict, Any

import cv2
import numpy as np


def calibrate_stereo(
    image_dir: str, 
    board_size: Tuple[int, int] = (9, 6), 
    square_size_cm: float = 2.5, 
    output_path: str = "./data/calibration/stereo_params.json"
) -> Optional[Dict[str, Any]]:
    """
    Esegue la calibrazione stereoscopica trovando i corner della scacchiera
    nelle coppie di immagini sinistra/destra.

    Args:
        image_dir (str): Cartella contenente le immagini 'left_*.jpg' e 'right_*.jpg'.
        board_size (Tuple[int, int]): Numero di angoli interni della scacchiera (colonne, righe).
        square_size_cm (float): Dimensione del lato del singolo quadrato in cm.
        output_path (str): Percorso dove salvare i parametri JSON risultanti.

    Returns:
        Dict: Dizionario dei parametri di calibrazione, o None se fallisce.
    """
    left_images = sorted(glob.glob(os.path.join(image_dir, "left_*.jpg")))
    right_images = sorted(glob.glob(os.path.join(image_dir, "right_*.jpg")))

    if not left_images or len(left_images) != len(right_images):
        print("[ERRORE] Numero di immagini non valido o coppie non bilanciate.")
        return None

    # Preparazione dei punti oggetto 3D (0,0,0), (1,0,0), (2,0,0) ...
    objp = np.zeros((board_size[0] * board_size[1], 3), np.float32)
    objp[:, :2] = np.mgrid[0:board_size[0], 0:board_size[1]].T.reshape(-1, 2)
    objp *= square_size_cm

    objpoints = []  # Punti 3D nel mondo reale
    imgpoints_left = []  # Punti 2D piano immagine SX
    imgpoints_right = [] # Punti 2D piano immagine DX

    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
    img_shape = None

    print(f"[CALIBRAZIONE] Ricerca corner (Scacchiera {board_size}) su {len(left_images)} coppie...")

    for left_img_path, right_img_path in zip(left_images, right_images):
        img_l = cv2.imread(left_img_path)
        img_r = cv2.imread(right_img_path)

        gray_l = cv2.cvtColor(img_l, cv2.COLOR_BGR2GRAY)
        gray_r = cv2.cvtColor(img_r, cv2.COLOR_BGR2GRAY)

        if img_shape is None:
            img_shape = gray_l.shape[::-1]

        # Trova i corner interni della scacchiera
        ret_l, corners_l = cv2.findChessboardCorners(gray_l, board_size, None)
        ret_r, corners_r = cv2.findChessboardCorners(gray_r, board_size, None)

        if ret_l and ret_r:
            objpoints.append(objp)
            
            # Affinamento subpixel per maggiore precisione
            corners2_l = cv2.cornerSubPix(gray_l, corners_l, (11, 11), (-1, -1), criteria)
            corners2_r = cv2.cornerSubPix(gray_r, corners_r, (11, 11), (-1, -1), criteria)
            
            imgpoints_left.append(corners2_l)
            imgpoints_right.append(corners2_r)

    valid_pairs = len(objpoints)
    print(f"[CALIBRAZIONE] Corner validi trovati in {valid_pairs}/{len(left_images)} coppie.")

    if valid_pairs < 5:
        print("[ERRORE] Troppe poche coppie valide per una calibrazione robusta.")
        return None

    # Eseguiamo la calibrazione singola preliminare per stabilità
    ret_l, mtx_l, dist_l, _, _ = cv2.calibrateCamera(objpoints, imgpoints_left, img_shape, None, None)
    ret_r, mtx_r, dist_r, _, _ = cv2.calibrateCamera(objpoints, imgpoints_right, img_shape, None, None)

    # Calibrazione Stereoscopica
    flags = cv2.CALIB_FIX_INTRINSIC
    ret_stereo, mtx_l, dist_l, mtx_r, dist_r, R, T, E, F = cv2.stereoCalibrate(
        objpoints, imgpoints_left, imgpoints_right,
        mtx_l, dist_l, mtx_r, dist_r, img_shape,
        criteria=criteria, flags=flags
    )

    params = {
        "rms": ret_stereo,
        "image_width": img_shape[0],
        "image_height": img_shape[1],
        "mtx_left": mtx_l.tolist(),
        "dist_left": dist_l.tolist(),
        "mtx_right": mtx_r.tolist(),
        "dist_right": dist_r.tolist(),
        "R": R.tolist(),
        "T": T.tolist(),
        "E": E.tolist(),
        "F": F.tolist()
    }

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w') as f:
        json.dump(params, f, indent=4)

    print(f"[SUCCESS] Calibrazione completata. RMS: {ret_stereo:.4f}")
    print(f"[SUCCESS] Parametri salvati in: {output_path}")

    return params


def undistort_pair(left_img: np.ndarray, right_img: np.ndarray, params_path: str) -> Tuple[np.ndarray, np.ndarray]:
    """
    Applica la matrice intrinseca e i coefficienti di distorsione per appiattire (undistort)
    le immagini di input in base alla calibrazione caricata dal JSON.
    """
    with open(params_path, 'r') as f:
        params = json.load(f)

    mtx_l = np.array(params["mtx_left"])
    dist_l = np.array(params["dist_left"])
    mtx_r = np.array(params["mtx_right"])
    dist_r = np.array(params["dist_right"])

    undistorted_l = cv2.undistort(left_img, mtx_l, dist_l, None, mtx_l)
    undistorted_r = cv2.undistort(right_img, mtx_r, dist_r, None, mtx_r)

    return undistorted_l, undistorted_r


def validate_calibration(params_path: str):
    """
    Analizza i parametri del file di calibrazione e stampa un report ingegneristico,
    valutando l'errore RMS e calcolando analiticamente FOV e Baseline spaziale.
    """
    if not os.path.exists(params_path):
        print(f"[ERRORE] File di calibrazione non trovato: {params_path}")
        return

    with open(params_path, 'r') as f:
        params = json.load(f)

    print("\n" + "="*40)
    print("   REPORT VALIDAZIONE CALIBRAZIONE")
    print("="*40)

    # Valutazione RMS
    rms = params["rms"]
    if rms < 0.3:
        giudizio = "OTTIMO (Altamente preciso per fotogrammetria)"
    elif 0.3 <= rms <= 0.8:
        giudizio = "ACCETTABILE (Utilizzabile per stime bionomiche)"
    else:
        giudizio = "CRITICO (Consigliato ripetere l'acquisizione della scacchiera)"
    
    print(f"RMS Reprojection Error : {rms:.4f} px -> {giudizio}")

    # Stima Baseline dalla norma del vettore di Traslazione T
    T = np.array(params["T"])
    baseline_cm = np.linalg.norm(T)
    print(f"Baseline Stereo Stimata: {baseline_cm:.2f} cm")

    # Stima Field of View (FOV) della camera Sinistra
    # Formula matematica: FOV = 2 * arctan(dimensione / (2 * lunghezza_focale))
    w = params["image_width"]
    h = params["image_height"]
    mtx_l = np.array(params["mtx_left"])
    fx = mtx_l[0, 0]
    fy = mtx_l[1, 1]

    fov_h = math.degrees(2 * math.atan(w / (2 * fx)))
    fov_v = math.degrees(2 * math.atan(h / (2 * fy)))
    print(f"FOV Orizzontale Stimato: {fov_h:.1f}°")
    print(f"FOV Verticale Stimato  : {fov_v:.1f}°")
    print("="*40 + "\n")


def generate_synthetic_checkerboards(output_dir: str, board_size=(9, 6), num_pairs=20):
    """
    Generatore 3D di coppie di scacchiere sintetiche. Simula la geometria proiettiva 
    di due telecamere fisiche posizionate a 12.5 cm di distanza (Baseline) 
    che inquadrano una scacchiera con orientamenti casuali (Test-Driven).
    """
    os.makedirs(output_dir, exist_ok=True)
    
    img_w, img_h = 800, 600
    sq_sz = 2.5
    grid_w, grid_h = board_size[0] + 1, board_size[1] + 1
    
    # 1. Coordinate 3D della scacchiera sul piano Z=0
    objp = np.zeros((grid_h * grid_w, 3), np.float32)
    objp[:, :2] = np.mgrid[0:grid_w, 0:grid_h].T.reshape(-1, 2) * sq_sz
    
    # Matrice intrinseca simulata (FOV circa 60°)
    K = np.array([[700, 0, img_w/2], [0, 700, img_h/2], [0, 0, 1]], dtype=np.float32)
    dist = np.zeros(4, dtype=np.float32)
    
    # Matrice estrinsica tra le due camere (Traslazione pura su asse X per la baseline)
    R_stereo = np.eye(3, dtype=np.float32)
    T_stereo = np.array([-12.5, 0, 0], dtype=np.float32) # Baseline 12.5cm

    print(f"[MOCK] Generazione di {num_pairs} coppie sintetiche 3D in corso...")

    for i in range(num_pairs):
        # Generazione assetto casuale fotocamera sinistra rispetto alla scacchiera
        rvecL = np.random.uniform(-0.4, 0.4, 3).astype(np.float32)
        tvecL = np.array([-(grid_w*sq_sz)/2, -(grid_h*sq_sz)/2, 35.0]) + np.random.uniform(-3, 3, 3)
        tvecL = tvecL.astype(np.float32)

        # Calcolo assetto fotocamera destra
        RL, _ = cv2.Rodrigues(rvecL)
        RR = R_stereo @ RL
        tR = R_stereo @ tvecL + T_stereo
        rvecR, _ = cv2.Rodrigues(RR)

        # Disegno delle immagini
        for cam_name, rvec, tvec in [("left", rvecL, tvecL), ("right", rvecR, tR)]:
            img = np.full((img_h, img_w, 3), 255, dtype=np.uint8)
            imgpts, _ = cv2.projectPoints(objp, rvec, tvec, K, dist)
            imgpts = np.int32(imgpts).reshape(grid_h, grid_w, 2)

            # Riempi i quadrati alternati di nero per creare il pattern ottico
            for r in range(grid_h - 1):
                for c in range(grid_w - 1):
                    if (r + c) % 2 == 0:
                        pts = np.array([imgpts[r, c], imgpts[r, c+1], imgpts[r+1, c+1], imgpts[r+1, c]])
                        cv2.fillConvexPoly(img, pts, (0, 0, 0))

            file_path = os.path.join(output_dir, f"{cam_name}_{i:02d}.jpg")
            cv2.imwrite(file_path, img)


# ==========================================
# ESECUZIONE MAIN
# ==========================================
if __name__ == "__main__":
    calib_dir = "./data/calibration"
    json_out = os.path.join(calib_dir, "stereo_params.json")
    
    os.makedirs(calib_dir, exist_ok=True)
    left_files = glob.glob(os.path.join(calib_dir, "left_*.jpg"))
    
    # Condizione di fallback: se mancano le immagini, genera il mock dataset
    if len(left_files) < 5:
        print("[AVVISO] Immagini di calibrazione non sufficienti trovate.")
        generate_synthetic_checkerboards(calib_dir, num_pairs=20)
    
    # Esegue la calibrazione stereo ed estrae i vettori
    params = calibrate_stereo(calib_dir, board_size=(9, 6), square_size_cm=2.5, output_path=json_out)
    
    # Legge il file JSON salvato e giudica matematicamente i risultati
    if params:
        validate_calibration(json_out)