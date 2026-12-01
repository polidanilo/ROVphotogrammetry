"""
Fase 1 (acquisizione) - Ricezione, decodifica e registrazione della telemetria
UDP (porta 8500) del ROV Chasing Gladius Mini S.

Ogni pacchetto valido viene scritto subito su una riga del CSV. L'istante
registrato e' quello di ricezione sul computer (orologio di sistema, in UTC),
non quello di campionamento a bordo del ROV.
"""

import csv
import json
import logging
import os
import socket
import struct
import threading
from dataclasses import dataclass, fields
from datetime import datetime, timezone
from typing import Optional

logger = logging.getLogger("ROVTelemetry")

LUNGHEZZA_INTESTAZIONE = 12
FAMIGLIA_STATO = 0x03   # byte 0: famiglia "dati di stato"
TIPO_STATO_ROV = 0x01   # byte 8: tipo "stato del ROV"


@dataclass
class ROVStatus:
    """Stato del ROV; gli angoli sono in radianti, la profondita' in metri
    (negativa sott'acqua)."""
    timestamp: datetime
    pitch: float
    roll: float
    yaw: float
    depth: float
    lat: float
    lon: float
    temperature: float
    gyro_x: float
    gyro_y: float
    gyro_z: float
    battery_pct: int


def parse_packet(data: bytes) -> Optional[ROVStatus]:
    """Decodifica un datagramma; restituisce None se non e' un pacchetto di
    stato valido (troppo corto, altra famiglia/tipo, troncato, JSON errato)."""
    if len(data) < LUNGHEZZA_INTESTAZIONE:
        return None

    famiglia = data[0]
    lunghezza_payload = struct.unpack("<I", data[4:8])[0]
    tipo = data[8]

    if famiglia != FAMIGLIA_STATO or tipo != TIPO_STATO_ROV:
        return None

    if len(data) < LUNGHEZZA_INTESTAZIONE + lunghezza_payload:
        logger.warning("Pacchetto UDP troncato: scartato.")
        return None

    try:
        corpo = data[LUNGHEZZA_INTESTAZIONE:LUNGHEZZA_INTESTAZIONE + lunghezza_payload]
        payload = json.loads(corpo.decode("utf-8", errors="ignore").rstrip("\x00"))

        imu = payload.get("imu", {"gx": 0, "gy": 0, "gz": 0})
        batterie = payload.get("batteries", [])
        carica = batterie[0].get("remain", 0) if batterie else 0

        return ROVStatus(
            timestamp=datetime.now(timezone.utc),
            pitch=float(payload.get("pitch", 0.0)),
            roll=float(payload.get("roll", 0.0)),
            yaw=float(payload.get("yaw", 0.0)),
            depth=float(payload.get("depth", 0.0)),
            # Il ROV non ha GPS: questi campi arrivano sempre a 0.
            lat=float(payload.get("lat", 0)) / 1e7,
            lon=float(payload.get("lon", 0)) / 1e7,
            temperature=float(payload.get("temperature", 0.0)),
            gyro_x=imu.get("gx", 0) * 0.1,
            gyro_y=imu.get("gy", 0) * 0.1,
            gyro_z=imu.get("gz", 0) * 0.1,
            battery_pct=int(carica),
        )
    except Exception as e:
        logger.error(f"Errore di decodifica del payload: {e}")
        return None


class ROVTelemetryRecorder:
    """Riceve la telemetria in un thread in background e la scrive su CSV.

    Il nome del file riceve la data e l'ora di avvio, cosi' una nuova sessione
    non sovrascrive la precedente. Un errore del socket o della scrittura su
    disco ferma il thread e viene riportato nell'attributo `error`."""

    def __init__(self, host: str = "0.0.0.0", port: int = 8500,
                 csv_path: str = "./data/output_mission/telemetria.csv"):
        self.host = host
        self.port = port
        self.csv_path = csv_path
        self.error: Optional[str] = None
        self.n_validi = 0
        self._last: Optional[ROVStatus] = None
        self._lock = threading.Lock()
        self._running = False
        self._socket: Optional[socket.socket] = None
        self._thread: Optional[threading.Thread] = None
        self._csv_file = None
        self._csv_writer = None

    def start(self):
        if self._running:
            return

        # Prima il socket: se la porta e' occupata non resta nessun file aperto.
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._socket.bind(("" if self.host == "0.0.0.0" else self.host, self.port))
        self._socket.settimeout(1.0)

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base, ext = os.path.splitext(self.csv_path)
        self.csv_path = f"{base}_{stamp}{ext}"
        os.makedirs(os.path.dirname(self.csv_path) or ".", exist_ok=True)

        self._csv_file = open(self.csv_path, mode="w", newline="", encoding="utf-8")
        self._csv_writer = csv.DictWriter(
            self._csv_file, fieldnames=[f.name for f in fields(ROVStatus)])
        self._csv_writer.writeheader()
        self._csv_file.flush()

        self._running = True
        self._thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._thread.start()

    def _listen_loop(self):
        while self._running:
            try:
                data, _ = self._socket.recvfrom(4096)
            except socket.timeout:
                continue  # nessun dato nel tempo massimo di attesa: riprende l'ascolto
            except OSError as e:
                if self._running:
                    self.error = f"socket: {e}"
                    logger.error(f"Errore del socket: {e}")
                break

            status = parse_packet(data)
            if status is None:
                continue

            try:
                with self._lock:
                    riga = {f.name: getattr(status, f.name) for f in fields(ROVStatus)}
                    riga["timestamp"] = status.timestamp.isoformat()
                    self._csv_writer.writerow(riga)
                    self._csv_file.flush()  # svuota il buffer verso il sistema operativo
                    self._last = status
                    self.n_validi += 1
            except Exception as e:
                self.error = f"scrittura CSV: {e}"
                logger.error(f"Errore di scrittura: {e}")
                break

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=2.0)
        if self._socket:
            self._socket.close()
        if self._csv_file:
            self._csv_file.close()

    @property
    def last_status(self) -> Optional[ROVStatus]:
        with self._lock:
            return self._last
