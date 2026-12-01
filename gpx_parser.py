"""
Fase 2 (post-elaborazione) - Lettura di una traccia GPX e interpolazione
lineare della posizione a un istante qualsiasi.
"""

import os
from datetime import datetime, timezone
from typing import Dict, List, Optional

import gpxpy


def load_gpx(path: str) -> List[Dict]:
    """Carica un GPX e restituisce i punti con orario, in ordine cronologico.
    Ogni punto e' un dizionario: timestamp (UTC), lat, lon, elevation (m)."""
    if not os.path.exists(path):
        raise FileNotFoundError(f"File GPX non trovato: {path}")

    try:
        with open(path, "r", encoding="utf-8") as f:
            gpx = gpxpy.parse(f)
    except Exception as e:
        raise ValueError(f"Impossibile interpretare il file GPX: {e}")

    points = []
    # Struttura GPX: piu' tracce, ciascuna con piu' segmenti (un nuovo segmento
    # inizia se il GPS perde il segnale), ciascuno con una sequenza di punti.
    for track in gpx.tracks:
        for segment in track.segments:
            for p in segment.points:
                if p.time is None:
                    continue
                t = p.time.replace(tzinfo=timezone.utc) if p.time.tzinfo is None \
                    else p.time.astimezone(timezone.utc)
                points.append({
                    "timestamp": t,
                    "lat": float(p.latitude),
                    "lon": float(p.longitude),
                    "elevation": float(p.elevation) if p.elevation is not None else 0.0,
                })

    # La ricerca binaria richiede l'ordine cronologico.
    points.sort(key=lambda x: x["timestamp"])

    if not points:
        raise ValueError(f"Il file GPX '{path}' non contiene punti con orario.")
    return points


def interpolate_position(points: List[Dict], target_time: datetime,
                         max_gap_s: float = 10.0) -> Optional[Dict]:
    """Interpola linearmente latitudine, longitudine e quota tra i due punti
    adiacenti a target_time. Restituisce None se l'istante e' fuori dalla
    traccia o cade in un buco piu' lungo di max_gap_s secondi.

    L'interpolazione tratta lat/lon come coordinate piane: approssimazione
    valida per distanze di pochi metri, non su scala chilometrica."""
    if not points:
        return None

    target_time = target_time.replace(tzinfo=timezone.utc) if target_time.tzinfo is None \
        else target_time.astimezone(timezone.utc)

    if target_time < points[0]["timestamp"] or target_time > points[-1]["timestamp"]:
        return None

    # Ricerca binaria del punto precedente o uguale.
    low, high = 0, len(points) - 1
    while low <= high:
        mid = (low + high) // 2
        t_mid = points[mid]["timestamp"]
        if t_mid == target_time:
            return {"timestamp": target_time, "lat": points[mid]["lat"],
                    "lon": points[mid]["lon"], "elevation": points[mid]["elevation"]}
        elif t_mid < target_time:
            low = mid + 1
        else:
            high = mid - 1

    # Ora points[high] precede il target e points[low] lo segue.
    p1, p2 = points[high], points[low]
    t1, t2 = p1["timestamp"].timestamp(), p2["timestamp"].timestamp()

    if t2 - t1 > max_gap_s:
        return None

    f = (target_time.timestamp() - t1) / (t2 - t1)
    return {
        "timestamp": target_time,
        "lat": p1["lat"] + f * (p2["lat"] - p1["lat"]),
        "lon": p1["lon"] + f * (p2["lon"] - p1["lon"]),
        "elevation": p1["elevation"] + f * (p2["elevation"] - p1["elevation"]),
    }


class GPXTrack:
    """Carica la traccia una sola volta; get_position() la interroga in memoria."""

    def __init__(self, gpx_path: str, max_gap_s: float = 10.0):
        self.gpx_path = gpx_path
        self.max_gap_s = max_gap_s
        self.points = load_gpx(gpx_path)

    def get_position(self, timestamp: datetime) -> Optional[Dict]:
        return interpolate_position(self.points, timestamp, self.max_gap_s)
