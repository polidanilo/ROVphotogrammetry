"""
Fase 2 (post-elaborazione) - Fusione dei dati.

Per ogni fotografia: legge l'orario EXIF, lo riporta all'UTC sottraendo lo
sfasamento della camera, interroga la traccia GPX (posizione orizzontale del
galleggiante) e il CSV di telemetria (profondita', assetto, temperatura) e
scrive una riga nel CSV unificato. La quota associata alla foto e' la
profondita' del ROV (negativa sott'acqua); la quota GPS del telefono e'
conservata nella colonna gpx_elevation ma non viene usata.
"""

import argparse
import csv
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import piexif

from gpx_parser import GPXTrack
from telemetry_csv_reader import TelemetryCSVReader


def get_exif_datetime(img_path: Path):
    """Orario di scatto EXIF interpretato come UTC; None se assente o illeggibile."""
    try:
        exif_dict = piexif.load(str(img_path))
    except Exception:
        return None
    raw = exif_dict["Exif"].get(piexif.ExifIFD.DateTimeOriginal) or \
          exif_dict["0th"].get(piexif.ImageIFD.DateTime)
    if raw is None:
        return None
    testo = raw.decode() if isinstance(raw, bytes) else raw
    try:
        return datetime.strptime(testo, "%Y:%m:%d %H:%M:%S").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def parse_coppie(voci: list, opzione: str, tipo):
    """Converte voci 'nome=valore' in un dizionario {nome: tipo(valore)}."""
    risultato = {}
    for voce in voci or []:
        if "=" not in voce:
            print(f"[ERRORE] Formato non valido per {opzione}: '{voce}'. Usa nome=valore.")
            sys.exit(1)
        nome, valore = voce.split("=", 1)
        risultato[nome] = tipo(valore)
    return risultato


def main():
    parser = argparse.ArgumentParser(description="Fusione di foto, traccia GPX e telemetria del ROV.")
    parser.add_argument("--camera", action="append", required=True,
                        help="nome_camera=cartella_foto (es. insta=./foto)")
    parser.add_argument("--offset", action="append", default=[],
                        help="nome_camera=secondi: sfasamento dell'orologio della camera rispetto "
                             "all'UTC, da calcola_offset.py (default 0)")
    parser.add_argument("--offset-portatile", type=float, default=0.0,
                        help="sfasamento in secondi dell'orologio del portatile rispetto all'UTC "
                             "(portatile - UTC); default 0")
    parser.add_argument("--gpx", required=True, help="file .gpx del galleggiante")
    parser.add_argument("--telemetria", required=True, help="CSV di telemetria (fase 1)")
    parser.add_argument("--output-csv", default="./master_missione.csv")
    parser.add_argument("--valid-extensions", default=".jpg,.jpeg")
    parser.add_argument("--gap-gpx", type=float, default=10.0,
                        help="buco massimo (s) tra due punti GPX oltre il quale non si interpola")
    parser.add_argument("--gap-telemetria", type=float, default=2.0,
                        help="buco massimo (s) tra due record di telemetria oltre il quale non si interpola")
    args = parser.parse_args()

    cameras = {n: Path(p) for n, p in parse_coppie(args.camera, "--camera", str).items()}
    offsets = parse_coppie(args.offset, "--offset", float)
    estensioni = tuple(e.strip().lower() for e in args.valid_extensions.split(","))

    for nome in offsets:
        if nome not in cameras:
            print(f"[AVVISO] --offset si riferisce a una camera non dichiarata: '{nome}'")

    print(f"[INFO] Camere: {list(cameras)}")
    for nome in cameras:
        print(f"       {nome}: offset camera = {offsets.get(nome, 0.0):+.1f} s")
    print(f"       offset portatile = {args.offset_portatile:+.1f} s")

    print("\n[1/4] Caricamento traccia GPX...")
    gpx = GPXTrack(args.gpx, max_gap_s=args.gap_gpx)
    print(f"      {len(gpx.points)} punti GPS.")

    print("[2/4] Caricamento telemetria...")
    telemetria = TelemetryCSVReader(args.telemetria, max_gap_s=args.gap_telemetria)
    print(f"      {len(telemetria.records)} record.")

    print("[3/4] Fusione spazio-temporale...")
    righe = []
    stats = {"foto": 0, "fuse": 0, "no_exif": 0, "no_gps": 0, "no_telemetria": 0}

    for camera_id, cartella in cameras.items():
        if not cartella.exists():
            print(f"[ERRORE] Cartella inesistente per la camera '{camera_id}': {cartella}")
            sys.exit(1)

        offset_camera = offsets.get(camera_id, 0.0)
        foto = sorted(p for p in cartella.iterdir() if p.suffix.lower() in estensioni)
        if not foto:
            print(f"[AVVISO] Nessuna foto valida per '{camera_id}'")
            continue

        for percorso in foto:
            stats["foto"] += 1
            t_exif = get_exif_datetime(percorso)
            if t_exif is None:
                stats["no_exif"] += 1
                continue

            # Orario UTC reale dello scatto.
            t_utc = t_exif - timedelta(seconds=offset_camera)

            gps = gpx.get_position(t_utc)
            # La telemetria e' timbrata con l'orologio del portatile: a un
            # istante UTC t corrisponde l'orario t + offset_portatile.
            rov = telemetria.get_status_at(t_utc + timedelta(seconds=args.offset_portatile))

            if gps is None:
                stats["no_gps"] += 1
                continue
            if rov is None:
                stats["no_telemetria"] += 1
                continue

            righe.append({
                "frame_path": percorso.name,
                "camera_id": camera_id,
                "timestamp": t_utc.isoformat(),
                "lat": gps["lat"],
                "lon": gps["lon"],
                "elevation": rov.depth,           # quota = profondita' del ROV
                "depth": rov.depth,
                "pitch": rov.pitch,
                "roll": rov.roll,
                "yaw": rov.yaw,
                "temperature": rov.temperature,
                "gpx_elevation": gps["elevation"],  # quota GPS del telefono (non scritta)
            })
            stats["fuse"] += 1

    perc = 100.0 * stats["fuse"] / stats["foto"] if stats["foto"] else 0.0
    print(f"\n      Foto elaborate:             {stats['foto']}")
    print(f"      Associate a dati validi:    {stats['fuse']} ({perc:.1f}%)")
    print(f"      Scartate, senza EXIF:       {stats['no_exif']}")
    print(f"      Scartate, fuori dal GPX:    {stats['no_gps']}")
    print(f"      Scartate, senza telemetria: {stats['no_telemetria']}")

    if not righe:
        print("\n[ERRORE] Nessun dato generato: controlla che i file si sovrappongano nel tempo.")
        sys.exit(1)

    with open(args.output_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(righe[0].keys()))
        w.writeheader()
        w.writerows(righe)

    print(f"\n[4/4] CSV unificato scritto in: {args.output_csv}")
    print("Passo successivo: exif_writer.py (su una copia delle foto), poi Metashape.")


if __name__ == "__main__":
    main()
