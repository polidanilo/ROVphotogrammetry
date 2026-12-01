"""
Script di supporto alla validazione (capitolo 4): statistiche su telemetria e
traccia GPX e stime per il bilancio d'errore. Usa le stesse funzioni di
interpolazione della post-elaborazione.

Esempio:
  python valida_telemetria.py --telemetria tele.csv --gpx traccia.gpx \
         --master master_missione.csv --cavo 8.0
"""

import argparse
import csv
from datetime import datetime, timezone

import numpy as np

from telemetry_csv_reader import TelemetryCSVReader, _lerp_angle

ANGOLI = ("pitch", "roll", "yaw")


def arco(d):
    """Differenza angolare riportata in (-pi, pi]."""
    return np.arctan2(np.sin(d), np.cos(d))


def haversine(lat1, lon1, lat2, lon2):
    R = 6371000.0
    p1, p2 = np.radians(lat1), np.radians(lat2)
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(np.radians(lon2 - lon1) / 2) ** 2
    return 2 * R * np.arcsin(np.sqrt(a))


def telemetria(path, passo, cavo):
    # Ordine di scrittura nel file (prima di qualsiasi riordino): R3.
    with open(path, encoding="utf-8") as f:
        tempi_file = np.array([datetime.fromisoformat(r["timestamp"]).timestamp()
                               for r in csv.DictReader(f)])
    lettore = TelemetryCSVReader(path)
    rec = lettore.records
    t = lettore._t
    dt = np.diff(t)

    print("== TELEMETRIA (R1, R3) ==")
    print(f"Record: {len(rec)}  durata: {t[-1]-t[0]:.1f} s")
    print(f"Frequenza media: {(len(rec)-1)/(t[-1]-t[0]):.2f} Hz")
    print(f"Intervallo medio: {dt.mean()*1000:.0f} ms   massimo: {dt.max()*1000:.0f} ms")
    print(f"Intervalli > 0,5 s: {int((dt > 0.5).sum())}")
    print(f"Ordine cronologico nel file: {'OK' if (np.diff(tempi_file) >= 0).all() else 'NON ORDINATO'}")

    depth = np.array([r.depth for r in rec])
    ang = {k: np.array([getattr(r, k) for r in rec]) for k in ANGOLI}

    # Leave-one-out: si tiene un campione ogni `passo` e si ricalcolano quelli
    # intermedi per interpolazione; scarto rispetto al valore misurato.
    print(f"\n== ERRORE DI INTERPOLAZIONE (1 campione ogni {passo}, circa {dt.mean()*passo:.1f} s) ==")
    err_d, err_a = [], {k: [] for k in ANGOLI}
    for i0 in range(0, len(rec) - passo, passo):
        i1 = i0 + passo
        if t[i1] - t[i0] > 2 * passo * np.median(dt):
            continue  # finestra con un buco nella telemetria: non significativa
        for i in range(i0 + 1, i1):
            f = (t[i] - t[i0]) / (t[i1] - t[i0])
            err_d.append(depth[i0] + f * (depth[i1] - depth[i0]) - depth[i])
            for k in ANGOLI:
                err_a[k].append(arco(_lerp_angle(ang[k][i0], ang[k][i1], f) - ang[k][i]))
    if err_d:
        print(f"Profondita': scarto quadratico medio {np.sqrt(np.mean(np.square(err_d)))*100:.2f} cm")
        for k in ANGOLI:
            print(f"{k:6s}: scarto quadratico medio {np.degrees(np.sqrt(np.mean(np.square(err_a[k])))):.2f} deg")
    else:
        print("Dati insufficienti.")

    # Variazione in ~1 s: stima dell'errore di sincronizzazione di 1 s.
    n1 = max(1, int(round(1.0 / dt.mean())))
    print("\n== VARIAZIONE IN 1 s (errore di sincronizzazione di 1 s) ==")
    vd = np.abs(depth[n1:] - depth[:-n1]) * 100
    print(f"Profondita': mediana {np.median(vd):.1f} cm   95 percentile {np.percentile(vd, 95):.1f} cm")
    for k in ANGOLI:
        va = np.degrees(np.abs(arco(ang[k][n1:] - ang[k][:-n1])))
        print(f"{k:6s}: mediana {np.median(va):.1f} deg   95 percentile {np.percentile(va, 95):.1f} deg")

    # Salto di fase: intervalli tra campioni adiacenti a cavallo di +-180 gradi.
    print("\n== SALTO DI FASE ==")
    for k in ANGOLI:
        salti = np.abs(np.diff(ang[k])) > np.pi
        print(f"{k:6s}: {int(salti.sum())} intervalli tra campioni adiacenti a cavallo del salto")

    if cavo is not None:
        d = np.abs(depth)
        if cavo < d.max():
            print(f"\n[AVVISO] cavo L={cavo} m piu' corto della profondita' massima {d.max():.2f} m")
        else:
            sc = np.sqrt(np.maximum(cavo**2 - d**2, 0))
            print(f"\n== SCOSTAMENTO GALLEGGIANTE-ROV (L={cavo} m, cavo teso) ==")
            print(f"Massimo teorico sqrt(L^2-d^2): mediano {np.median(sc):.2f} m  "
                  f"minimo {sc.min():.2f} m  massimo {sc.max():.2f} m")
    return lettore


def master(path_master, lettore):
    """Foto che, senza la normalizzazione del salto di fase, avrebbero avuto
    un errore angolare superiore a 10 gradi."""
    print("\n== FOTO E SALTO DI FASE ==")
    with open(path_master, encoding="utf-8") as f:
        righe = list(csv.DictReader(f))
    t = lettore._t
    rec = lettore.records
    soglia = np.radians(10)
    conteggio = {k: 0 for k in ANGOLI}
    massimo = {k: 0.0 for k in ANGOLI}
    for r in righe:
        ts = datetime.fromisoformat(r["timestamp"]).timestamp()
        # Il CSV unificato ha orari UTC; la telemetria usa l'orologio del portatile.
        ts += ARGS.offset_portatile
        i = int(np.searchsorted(t, ts))
        if i == 0 or i >= len(t):
            continue
        f = (ts - t[i-1]) / (t[i] - t[i-1]) if t[i] != t[i-1] else 0.0
        for k in ANGOLI:
            a0, a1 = getattr(rec[i-1], k), getattr(rec[i], k)
            ingenuo = a0 + f * (a1 - a0)
            corretto = _lerp_angle(a0, a1, f)
            e = abs(arco(ingenuo - corretto))
            massimo[k] = max(massimo[k], float(np.degrees(e)))
            if e > soglia:
                conteggio[k] += 1
    print(f"Foto nel CSV unificato: {len(righe)}")
    for k in ANGOLI:
        print(f"{k:6s}: {conteggio[k]} foto con errore > 10 deg senza normalizzazione "
              f"(massimo {massimo[k]:.1f} deg)")


def gpx_stats(path):
    import gpxpy
    with open(path, encoding="utf-8") as f:
        g = gpxpy.parse(f)
    p = [q for tr in g.tracks for sg in tr.segments for q in sg.points if q.time is not None]
    tt = np.array([q.time.timestamp() for q in p])
    dts = np.diff(tt)
    lat = np.array([q.latitude for q in p])
    lon = np.array([q.longitude for q in p])
    v = haversine(lat[:-1], lon[:-1], lat[1:], lon[1:]) / dts
    print("\n== TRACCIA GPX ==")
    print(f"{len(p)} punti, intervallo medio {dts.mean():.1f} s, massimo {dts.max():.1f} s")
    print(f"Velocita' orizzontale: mediana {np.median(v):.2f} m/s, 95 percentile {np.percentile(v, 95):.2f} m/s")
    print(f"=> errore di sincronizzazione di 1 s sulla posizione: mediano {np.median(v):.2f} m, "
          f"95 percentile {np.percentile(v, 95):.2f} m")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Statistiche di validazione su telemetria, GPX e foto.")
    ap.add_argument("--telemetria", required=True)
    ap.add_argument("--gpx")
    ap.add_argument("--master", help="CSV unificato di data_fusion.py")
    ap.add_argument("--cavo", type=float, help="lunghezza L del cavo srotolato (m)")
    ap.add_argument("--passo", type=int, default=10, help="un campione ogni N per il leave-one-out")
    ap.add_argument("--offset-portatile", type=float, default=0.0,
                    help="lo stesso valore passato a data_fusion.py")
    ARGS = ap.parse_args()

    lett = telemetria(ARGS.telemetria, ARGS.passo, ARGS.cavo)
    if ARGS.master:
        master(ARGS.master, lett)
    if ARGS.gpx:
        gpx_stats(ARGS.gpx)
