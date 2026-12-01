"""
Fase 2 (post-elaborazione) - Stima dello sfasamento (offset) dell'orologio
della camera rispetto all'UTC.

Ogni misura associa una foto di calibrazione (che inquadra lo schermo di un
telefono sincronizzato) all'ora UTC letta sullo schermo:

    offset = orario EXIF - ora reale        (orario corretto = EXIF - offset)

Con piu' misure distribuite nella sessione il programma calcola media,
deviazione standard e deriva (variazione dell'offset nel tempo).
"""

import argparse
from datetime import datetime, timedelta, timezone

import numpy as np
import piexif


def get_exif_datetime(img_path: str) -> datetime:
    """Orario di scatto EXIF, interpretato come UTC."""
    exif_dict = piexif.load(img_path)
    raw = exif_dict["Exif"].get(piexif.ExifIFD.DateTimeOriginal) or \
          exif_dict["0th"].get(piexif.ImageIFD.DateTime)
    if raw is None:
        raise ValueError(f"Nessun orario EXIF nel file: {img_path}")
    testo = raw.decode() if isinstance(raw, bytes) else raw
    return datetime.strptime(testo, "%Y:%m:%d %H:%M:%S").replace(tzinfo=timezone.utc)


def parse_ora_reale(valore: str, riferimento: datetime) -> datetime:
    """Ora reale in UTC: 'HH:MM:SS' (la data e' ricavata da quella EXIF) oppure
    'AAAA-MM-GG HH:MM:SS'."""
    valore = valore.strip()
    if len(valore) <= 8:
        h, m, s = map(int, valore.split(":"))
        dt = riferimento.replace(hour=h, minute=m, second=s, microsecond=0)
        # Se l'orologio della camera e' a cavallo della mezzanotte rispetto
        # all'UTC, la data presa dall'EXIF puo' essere sbagliata di un giorno.
        scarto = (riferimento - dt).total_seconds()
        if scarto > 43200:
            dt += timedelta(days=1)
        elif scarto < -43200:
            dt -= timedelta(days=1)
        return dt
    return datetime.strptime(valore, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)


def main():
    parser = argparse.ArgumentParser(description="Offset dell'orologio della camera rispetto all'UTC.")
    parser.add_argument("--misura", action="append", required=True, metavar="FOTO=ORA_UTC",
                        help="Foto e ora reale UTC letta nella foto, es. IMG_01.jpg=14:30:05 "
                             "(ripetere per piu' misure; con data: \"IMG_01.jpg=2026-09-05 14:30:05\").")
    args = parser.parse_args()

    tempi_exif, offset = [], []
    print("\n[CALIBRAZIONE OROLOGIO CAMERA]")
    for voce in args.misura:
        if "=" not in voce:
            parser.error(f"Formato non valido: '{voce}'. Usa FOTO=ORA_UTC.")
        foto, ora = voce.rsplit("=", 1)
        t_exif = get_exif_datetime(foto)
        t_reale = parse_ora_reale(ora, t_exif)
        o = (t_exif - t_reale).total_seconds()
        tempi_exif.append(t_exif.timestamp())
        offset.append(o)
        print(f"  {foto}: EXIF {t_exif:%H:%M:%S} | reale {t_reale:%H:%M:%S} UTC | offset {o:+.0f} s")

    media = float(np.mean(offset))
    print("-" * 50)
    print(f"Misure:               {len(offset)}")
    print(f"Offset medio:         {media:+.1f} s  (l'orologio e' "
          f"{'AVANTI' if media > 0 else 'INDIETRO' if media < 0 else 'allineato'})")
    if len(offset) > 1:
        print(f"Deviazione standard:  {np.std(offset, ddof=1):.2f} s")
        ore = (np.array(tempi_exif) - tempi_exif[0]) / 3600.0
        if ore.max() > 0:
            deriva = round(float(np.polyfit(ore, offset, 1)[0]), 2) + 0.0  # evita "-0.00"
            print(f"Deriva:               {deriva:+.2f} s/ora (misurata, non corretta)")
    print("\nParametro per data_fusion.py:")
    print(f"  --offset nome_camera={media:+.1f}")


if __name__ == "__main__":
    main()
