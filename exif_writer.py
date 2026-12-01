"""
Fase 2 (post-elaborazione) - Scrittura delle coordinate nei metadati EXIF.

Legge il CSV unificato prodotto da data_fusion.py e, per ogni riga, scrive
latitudine, longitudine e quota (profondita' del ROV, negativa sott'acqua)
nei campi GPS EXIF di una COPIA della fotografia, nella cartella --out.
Le foto originali non vengono modificate; l'assetto resta solo nel CSV.
"""

import argparse
import csv
import os
from pathlib import Path
from typing import Dict, Tuple

import piexif

SCALA_SECONDI = 10000  # i secondi sono scritti come intero / 10.000


def _to_deg_min_sec(gradi_decimali: float) -> Tuple[Tuple[int, int], Tuple[int, int], Tuple[int, int]]:
    """Gradi decimali -> ((gradi,1),(primi,1),(secondi*10000,10000)).
    Si lavora su interi, cosi' l'arrotondamento dei secondi non genera
    mai 60 secondi o 60 primi."""
    totale = round(abs(gradi_decimali) * 3600 * SCALA_SECONDI)
    gradi, resto = divmod(totale, 3600 * SCALA_SECONDI)
    primi, secondi = divmod(resto, 60 * SCALA_SECONDI)
    return ((gradi, 1), (primi, 1), (secondi, SCALA_SECONDI))


def scrivi_gps_exif(cartella_foto: str, csv_path: str, cartella_out: str) -> Dict[str, int]:
    """Scrive i campi GPS nelle copie delle foto elencate nel CSV."""
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"CSV mancante: {csv_path}")

    origine = Path(cartella_foto).resolve()
    destinazione = Path(cartella_out).resolve()
    if origine == destinazione:
        raise ValueError("--out deve essere diversa dalla cartella delle foto originali.")
    destinazione.mkdir(parents=True, exist_ok=True)

    aggiornate = saltate = 0

    with open(csv_path, "r", encoding="utf-8") as f:
        for riga in csv.DictReader(f):
            nome = os.path.basename(riga.get("frame_path", ""))
            if not nome:
                saltate += 1
                continue

            sorgente = origine / nome
            if not sorgente.exists():
                print(f"[AVVISO] Foto non trovata, saltata: {nome}")
                saltate += 1
                continue

            try:
                lat = float(riga["lat"])
                lon = float(riga["lon"])
                quota = float(riga.get("elevation", 0.0))

                try:
                    exif_dict = piexif.load(str(sorgente))
                except (piexif.InvalidImageDataError, ValueError):
                    exif_dict = {"0th": {}, "Exif": {}, "GPS": {}, "1st": {}, "thumbnail": None}

                gps = exif_dict["GPS"]
                gps[piexif.GPSIFD.GPSLatitudeRef] = b"N" if lat >= 0 else b"S"
                gps[piexif.GPSIFD.GPSLatitude] = _to_deg_min_sec(lat)
                gps[piexif.GPSIFD.GPSLongitudeRef] = b"E" if lon >= 0 else b"W"
                gps[piexif.GPSIFD.GPSLongitude] = _to_deg_min_sec(lon)
                # Quota: valore assoluto in centimetri/100; riferimento 0 = sopra
                # il livello del mare, 1 = sotto (profondita' negativa).
                gps[piexif.GPSIFD.GPSAltitudeRef] = 0 if quota >= 0 else 1
                gps[piexif.GPSIFD.GPSAltitude] = (round(abs(quota) * 100), 100)

                exif_bytes = piexif.dump(exif_dict)
                piexif.insert(exif_bytes, str(sorgente), str(destinazione / nome))
                aggiornate += 1

            except (KeyError, ValueError) as e:
                print(f"[ERRORE DATI] Riga non valida per {nome}: {e}")
                saltate += 1
            except Exception as e:
                print(f"[ERRORE I/O] Scrittura fallita per {nome}: {e}")
                saltate += 1

    print(f"\n[REPORT] {aggiornate} foto scritte in {destinazione}, {saltate} saltate.")
    return {"aggiornate": aggiornate, "saltate": saltate}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrive le coordinate EXIF su una copia delle foto.")
    parser.add_argument("--images", required=True, help="Cartella delle foto originali.")
    parser.add_argument("--csv", required=True, help="CSV unificato (lat, lon, elevation).")
    parser.add_argument("--out", required=True, help="Cartella di destinazione delle copie georeferenziate.")
    a = parser.parse_args()
    scrivi_gps_exif(a.images, a.csv, a.out)
