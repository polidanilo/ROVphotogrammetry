"""
Modulo per il parsing di file GPX e l'interpolazione spaziale delle coordinate GPS.
Progettato per la sincronizzazione spazio-temporale della boa di superficie.
"""

import os
from datetime import datetime, timezone
from typing import List, Dict, Optional
import gpxpy


def load_gpx(path: str) -> List[Dict]:
    """
    Carica un file GPX e ne estrae i punti traccia ordinati cronologicamente.

    Args:
        path (str): Percorso del file .gpx da caricare.

    Returns:
        List[Dict]: Una lista di dizionari, ognuno contenente:
            - 'timestamp': datetime (oggetti integrati con timezone UTC)
            - 'lat': float (latitudine)
            - 'lon': float (longitudine)
            - 'elevation': float (elevazione/quota in metri)

    Raises:
        FileNotFoundError: Se il file non esiste al percorso specificato.
        ValueError: Se il file è malformato, non è un XML valido o non contiene punti.
    """
    if not os.path.exists(path):
        raise FileNotFoundError(f"File GPX non trovato al percorso selezionato: {path}")

    try:
        with open(path, 'r', encoding='utf-8') as gpx_file:
            gpx = gpxpy.parse(gpx_file)
    except Exception as e:
        raise ValueError(f"Impossibile interpretare il file GPX. Struttura malformata o corrotta: {e}")

    points = []

    for track in gpx.tracks:
        for segment in track.segments:
            for point in segment.points:
                if point.time is None:
                    continue
                
                # Normalizzazione del timestamp in UTC (timezone-aware)
                if point.time.tzinfo is None:
                    dt_utc = point.time.replace(tzinfo=timezone.utc)
                else:
                    dt_utc = point.time.astimezone(timezone.utc)

                points.append({
                    "timestamp": dt_utc,
                    "lat": float(point.latitude),
                    "lon": float(point.longitude),
                    "elevation": float(point.elevation) if point.elevation is not None else 0.0
                })

    # Ordinamento cronologico di sicurezza per garantire la validità della ricerca binaria
    points.sort(key=lambda x: x["timestamp"])

    if not points:
        raise ValueError(f"Il file GPX '{path}' non contiene punti traccia validi provvisti di timestamp.")

    return points


def interpolate_position(points: List[Dict], target_time: datetime) -> Optional[Dict]:
    """
    Interpola linearmente latitudine, longitudine ed elevazione tra i due punti
    cronologicamente più vicini al timestamp target.

    Args:
        points (List[Dict]): Lista di dizionari di punti traccia, pre-ordinati.
        target_time (datetime): Il timestamp di cui calcolare la posizione coerente.

    Returns:
        Optional[Dict]: Dizionario con i dati geospaziali interpolati al target_time,
        oppure None se il timestamp si trova al di fuori dei limiti della traccia.
    """
    if not points:
        return None

    # Normalizzazione del target_time in UTC aware per garantire omogeneità nel confronto
    if target_time.tzinfo is None:
        target_time = target_time.replace(tzinfo=timezone.utc)
    else:
        target_time = target_time.astimezone(timezone.utc)

    # Controllo dei limiti esterni della traccia (Out of bounds)
    if target_time < points[0]["timestamp"] or target_time > points[-1]["timestamp"]:
        return None

    # Ricerca binaria (O(log n)) del punto immediatamente precedente o uguale
    low = 0
    high = len(points) - 1

    while low <= high:
        mid = (low + high) // 2
        mid_time = points[mid]["timestamp"]

        if mid_time == target_time:
            return {
                "timestamp": target_time,
                "lat": points[mid]["lat"],
                "lon": points[mid]["lon"],
                "elevation": points[mid]["elevation"]
            }
        elif mid_time < target_time:
            low = mid + 1
        else:
            high = mid - 1

    # Al termine del ciclo, 'high' rappresenta l'indice immediatamente precedente 
    # e 'low' l'indice immediatamente successivo al target
    p1 = points[high]
    p2 = points[low]

    # Calcolo dei delta temporali in secondi (epoch)
    t1 = p1["timestamp"].timestamp()
    t2 = p2["timestamp"].timestamp()
    t_target = target_time.timestamp()

    # Coefficiente di interpolazione lineare (compreso tra 0.0 e 1.0)
    factor = (t_target - t1) / (t2 - t1)

    # Interpolazione lineare spaziale
    interp_lat = p1["lat"] + factor * (p2["lat"] - p1["lat"])
    interp_lon = p1["lon"] + factor * (p2["lon"] - p1["lon"])
    interp_ele = p1["elevation"] + factor * (p2["elevation"] - p1["elevation"])

    return {
        "timestamp": target_time,
        "lat": interp_lat,
        "lon": interp_lon,
        "elevation": interp_ele
    }


class GPXTrack:
    """
    Classe ad alto livello che incapsula il parsing e le interrogazioni geometriche
    sulle coordinate campionate della traccia GPX.
    """

    def __init__(self, gpx_path: str):
        """
        Inizializza l'oggetto caricando ed eseguendo la validazione della traccia.

        Args:
            gpx_path (str): Percorso del file .gpx della boa.
        """
        self.gpx_path = gpx_path
        self.points = load_gpx(gpx_path)

    def get_position(self, timestamp: datetime) -> Optional[Dict]:
        """
        Esegue l'interrogazione temporale restituendo il punto geometrico stimato.

        Args:
            timestamp (datetime): Timestamp del frame o dell'evento da georeferenziare.

        Returns:
            Optional[Dict]: Coordinate interpolate (lat, lon, elevation, timestamp)
            o None se l'istante temporale è fuori copertura.
        """
        return interpolate_position(self.points, timestamp)