"""
Fase 2 (post-elaborazione) - Lettura del CSV di telemetria e interpolazione
dello stato del ROV a un istante qualsiasi.
"""

import csv
from dataclasses import replace
from datetime import datetime, timezone
from typing import List, Optional

import numpy as np

from rov_telemetry import ROVStatus


def _lerp_angle(a0: float, a1: float, f: float) -> float:
    """Interpola due angoli in radianti lungo l'arco piu' breve; il risultato
    e' riportato in (-pi, pi]. Evita il salto di fase (es. da +179 a -179 gradi)."""
    d = np.arctan2(np.sin(a1 - a0), np.cos(a1 - a0))
    return float(np.arctan2(np.sin(a0 + f * d), np.cos(a0 + f * d)))


def _valore(riga: dict, chiave: str) -> float:
    """Legge un campo numerico; se manca o e' vuoto vale 0."""
    v = riga.get(chiave)
    return float(v) if v not in (None, "") else 0.0


class TelemetryCSVReader:
    def __init__(self, csv_path: str, max_gap_s: float = 2.0):
        """Carica il CSV in memoria, in ordine cronologico. max_gap_s e' la
        distanza massima tra due record adiacenti oltre la quale non si
        interpola (es. caduta del Wi-Fi)."""
        self.max_gap_s = max_gap_s
        self.records: List[ROVStatus] = []

        with open(csv_path, "r", encoding="utf-8") as f:
            for riga in csv.DictReader(f):
                ts = datetime.fromisoformat(riga["timestamp"])
                if ts.tzinfo is None:
                    ts = ts.replace(tzinfo=timezone.utc)
                self.records.append(ROVStatus(
                    timestamp=ts,
                    pitch=float(riga["pitch"]),
                    roll=float(riga["roll"]),
                    yaw=float(riga["yaw"]),
                    depth=float(riga["depth"]),
                    lat=_valore(riga, "lat"),
                    lon=_valore(riga, "lon"),
                    temperature=_valore(riga, "temperature"),
                    gyro_x=_valore(riga, "gyro_x"),
                    gyro_y=_valore(riga, "gyro_y"),
                    gyro_z=_valore(riga, "gyro_z"),
                    battery_pct=int(_valore(riga, "battery_pct")),
                ))

        self.records.sort(key=lambda r: r.timestamp)
        # Array dei tempi costruito una volta sola, per la ricerca binaria.
        self._t = np.array([r.timestamp.timestamp() for r in self.records])

    def get_status_at(self, target_time: datetime) -> Optional[ROVStatus]:
        """Stato interpolato a target_time, oppure None se l'istante e' fuori
        dal CSV o cade in un buco piu' lungo di max_gap_s."""
        if not self.records:
            return None

        target_time = target_time.replace(tzinfo=timezone.utc) if target_time.tzinfo is None \
            else target_time.astimezone(timezone.utc)
        t = target_time.timestamp()

        if t < self._t[0] or t > self._t[-1]:
            return None

        # Indice del primo record con tempo >= t (ricerca binaria).
        idx = int(np.searchsorted(self._t, t))
        if idx == 0:
            return replace(self.records[0], timestamp=target_time)

        r1, r2 = self.records[idx - 1], self.records[idx]
        t1, t2 = self._t[idx - 1], self._t[idx]
        if t2 - t1 > self.max_gap_s:
            return None

        f = (t - t1) / (t2 - t1) if t2 != t1 else 0.0

        return ROVStatus(
            timestamp=target_time,
            pitch=_lerp_angle(r1.pitch, r2.pitch, f),
            roll=_lerp_angle(r1.roll, r2.roll, f),
            yaw=_lerp_angle(r1.yaw, r2.yaw, f),
            depth=r1.depth + f * (r2.depth - r1.depth),
            lat=r1.lat + f * (r2.lat - r1.lat),
            lon=r1.lon + f * (r2.lon - r1.lon),
            temperature=r1.temperature + f * (r2.temperature - r1.temperature),
            gyro_x=r1.gyro_x + f * (r2.gyro_x - r1.gyro_x),
            gyro_y=r1.gyro_y + f * (r2.gyro_y - r1.gyro_y),
            gyro_z=r1.gyro_z + f * (r2.gyro_z - r1.gyro_z),
            battery_pct=int(r1.battery_pct + f * (r2.battery_pct - r1.battery_pct)),
        )
