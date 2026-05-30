"""
Modulo per il ripristino ottico e la correzione cromatica di immagini subacquee.
Implementa algoritmi di dehazing, bilanciamento del bianco e recupero selettivo
dello spettro rosso per ottimizzare l'allineamento fotogrammetrico SfM.
"""

import os
from pathlib import Path
from typing import Dict, Optional
import cv2
import numpy as np


def white_balance_gray_world(img: np.ndarray) -> np.ndarray:
    """
    Applica il bilanciamento del bianco basato sull'ipotesi Gray World.
    Assume che la media dei canali RGB in una scena naturale tenda a un grigio neutro.

    Args:
        img (np.ndarray): Immagine di input in formato BGR (uint8).

    Returns:
        np.ndarray: Immagine bilanciata cromatocamente (uint8).
    """
    b, g, r = cv2.split(img)
    mean_b = np.mean(b)
    mean_g = np.mean(g)
    mean_r = np.mean(r)

    if mean_b == 0 or mean_g == 0 or mean_r == 0:
        return img.copy()

    # Calcolo della media globale della luminanza
    mean_gray = (mean_b + mean_g + mean_r) / 3.0

    # Calcolo dei coefficienti di scala per ciascun canale
    k_b = mean_gray / mean_b
    k_g = mean_gray / mean_g
    k_r = mean_gray / mean_r

    # Applicazione dei fattori di scala e clamping di sicurezza a [0, 255]
    b_balanced = np.clip(b * k_b, 0, 255).astype(np.uint8)
    g_balanced = np.clip(g * k_g, 0, 255).astype(np.uint8)
    r_balanced = np.clip(r * k_r, 0, 255).astype(np.uint8)

    return cv2.merge([b_balanced, g_balanced, r_balanced])


def boost_red_channel(img: np.ndarray, target_ratio: float = 1.2) -> np.ndarray:
    """
    Amplifica in modo selettivo il canale rosso per compensare l'assorbimento
    esponenziale della luce rossa nella colonna d'acqua.

    Args:
        img (np.ndarray): Immagine BGR (uint8).
        target_ratio (float): Rapporto desiderato tra la media del rosso e quella del verde.

    Returns:
        np.ndarray: Immagine con canale rosso equalizzato.
    """
    b, g, r = cv2.split(img)
    mean_g = np.mean(g)
    mean_r = np.mean(r)

    if mean_r == 0 or mean_g == 0:
        return img.copy()

    # Calcolo del guadagno necessario per raggiungere il rapporto target rispetto al verde
    scale_factor = (mean_g * target_ratio) / mean_r

    # Evitiamo compressioni cromatiche se il rosso è già sufficiente
    if scale_factor > 1.0:
        r_boosted = np.clip(r * scale_factor, 0, 255).astype(np.uint8)
        return cv2.merge([b, g, r_boosted])
    
    return img.copy()


def dehaze_dark_channel(img: np.ndarray, patch_size: int = 15) -> np.ndarray:
    """
    Implementazione ottimizzata e semplificata del Dark Channel Prior (He et al. 2009)
    per la stima e rimozione della sfuocatura/nebbia causata dallo scattering subacqueo.

    Args:
        img (np.ndarray): Immagine BGR normalizzata o uint8.
        patch_size (int): Dimensione della finestra locale per l'operazione di erosione.

    Returns:
        np.ndarray: Immagine ripristinata priva di effetto nebbia (uint8).
    """
    img_norm = img.astype(np.float32) / 255.0
    
    # 1. Estrazione del Dark Channel locale (minimo sui canali e spaziale)
    min_channel = np.min(img_norm, axis=2)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (patch_size, patch_size))
    dark_channel = cv2.erode(min_channel, kernel)

    # 2. Stima della luce atmosferica sottomarina (A)
    # Isoliamo il top 0.1% dei pixel più densi nel canale oscuro
    num_pixels = dark_channel.size
    num_brightest = max(1, int(num_pixels * 0.001))
    indices = np.argpartition(dark_channel.flatten(), -num_brightest)[-num_brightest:]
    
    # Valore medio della luce di fondo calcolato sui pixel corrispondenti dell'immagine originale
    img_flat = img_norm.reshape(-1, 3)
    atmospheric_light = np.mean(img_flat[indices], axis=0)

    # 3. Stima della mappa di trasmissione ottica t(x)
    omega = 0.95  # Fattore di conservazione della nebbia naturale per mantenere il fotorealismo
    img_backscatter_normalized = np.empty_like(img_norm)
    for c in range(3):
        img_backscatter_normalized[:, :, c] = img_norm[:, :, c] / max(atmospheric_light[c], 0.001)

    min_channel_normalized = np.min(img_backscatter_normalized, axis=2)
    transmission = 1.0 - omega * cv2.erode(min_channel_normalized, kernel)
    
    # Limitiamo la trasmissione a un valore minimo t0 per evitare divisioni per zero o rumore estremo
    transmission = np.maximum(transmission, 0.1)

    # 4. Ricostruzione della radianza della scena originale
    corrected_radiance = np.empty_like(img_norm)
    for c in range(3):
        corrected_radiance[:, :, c] = (img_norm[:, :, c] - atmospheric_light[c]) / transmission + atmospheric_light[c]

    return np.clip(corrected_radiance * 255.0, 0, 255).astype(np.uint8)


def apply_clahe(img: np.ndarray, clip_limit: float = 2.0) -> np.ndarray:
    """
    Migliora il contrasto locale mappando l'immagine nello spazio colore percettivo LAB
    e applicando l'algoritmo CLAHE esclusivamente sul canale della luminanza (L).

    Args:
        img (np.ndarray): Immagine BGR (uint8).
        clip_limit (float): Soglia di contrasto per il clipping dell'istogramma locale.

    Returns:
        np.ndarray: Immagine ottimizzata in formato BGR.
    """
    # Conversione in LAB per isolare l'informazione cromatica da quella di contrasto
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)

    # Configurazione del blocco CLAHE con una griglia standard 8x8
    clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=(8, 8))
    cl = clahe.apply(l)

    # Ricombinazione e riconversione nello spazio di visualizzazione BGR
    lab_merged = cv2.merge([cl, a, b])
    return cv2.cvtColor(lab_merged, cv2.COLOR_LAB2BGR)


def correct_underwater(img: np.ndarray, config: Optional[Dict[str, bool]] = None) -> np.ndarray:
    """
    Pipeline di elaborazione sequenziale integrata per il ripristino ottico completo.

    Args:
        img (np.ndarray): Matrice d'immagine originaria (BGR uint8).
        config (Dict[str, bool]): Configurazione per abilitare/disabilitare i singoli moduli.

    Returns:
        np.ndarray: Matrice d'immagine corretta e bilanciata.
    """
    if config is None:
        config = {
            "white_balance": True,
            "boost_red": True,
            "dehaze": True,
            "clahe": True
        }

    out = img.copy()

    if config.get("white_balance", True):
        out = white_balance_gray_world(out)
        
    if config.get("boost_red", True):
        out = boost_red_channel(out, target_ratio=1.2)
        
    if config.get("dehaze", True):
        out = dehaze_dark_channel(out, patch_size=15)
        
    if config.get("clahe", True):
        out = apply_clahe(out, clip_limit=2.0)

    return out


def save_comparison(original: np.ndarray, corrected: np.ndarray, output_path: str):
    """
    Affianca orizzontalmente l'immagine nativa e quella corretta, salvando il risultato
    in un unico file JPEG per l'ispezione visiva di controllo.

    Args:
        original (np.ndarray): Immagine pre-elaborazione.
        corrected (np.ndarray): Immagine post-elaborazione.
        output_path (str): Percorso di scrittura del file risultante.
    """
    comparison = np.hstack((original, corrected))
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    cv2.imwrite(output_path, comparison)


# ==========================================
# SCRIPT DI ESECUZIONE MASSIUVA (MAIN)
# ==========================================
if __name__ == "__main__":
    print("--- Avvio Pipeline di Correzione Ottica Sottomarina ---")
    
    # Definizione delle directory di lavoro secondo lo schema del progetto
    raw_dir = Path("./data/raw")
    preprocessed_dir = Path("./data/preprocessed")

    # Creazione delle cartelle di destinazione se mancanti
    preprocessed_dir.mkdir(parents=True, exist_ok=True)

    # Estrazione di tutte le immagini supportate all'interno della cartella sorgente
    valid_extensions = {".jpg", ".jpeg", ".png", ".bmp"}
    image_paths = [p for p in raw_dir.iterdir() if p.suffix.lower() in valid_extensions]

    if not image_paths:
        print(f"[INFO] Nessuna immagine rilevata in '{raw_dir.resolve()}'. Inserisci i file grafici per avviare il batch.")
    else:
        print(f"[PROCESSING] Rilevate {len(image_paths)} immagini. Avvio elaborazione sequenziale...")
        
        for img_path in image_paths:
            print(f"  -> Elaborazione del file: {img_path.name}")
            
            # Caricamento immagine nativa
            original_img = cv2.imread(str(img_path))
            if original_img is None:
                print(f"     [ERRORE] File corrotto o illeggibile: {img_path.name}")
                continue

            # Esecuzione della pipeline di correzione ottica sottomarina
            corrected_img = correct_underwater(original_img)

            # Salvataggio del file corretto isolato
            clean_output_path = preprocessed_dir / f"clean_{img_path.name}"
            cv2.imwrite(str(clean_output_path), corrected_img)

            # Generazione e salvataggio dell'affiancamento diagnostico (Confronto)
            comparison_output_path = preprocessed_dir / f"compare_{img_path.name}"
            save_comparison(original_img, corrected_img, str(comparison_output_path))

        print(f"\n[COMPLETATO] Batch concluso. I file elaborati si trovano in: {preprocessed_dir.resolve()}")