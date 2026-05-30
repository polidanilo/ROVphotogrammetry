"""
Modulo per l'acquisizione, decodifica e simulazione della telemetria UDP 
proveniente dal ROV Chasing Gladius Mini S sulla porta 8500.
Conforme alle specifiche di georeferenziazione accoppiata per rilievi fotogrammetrici.
"""

import socket
import struct
import json
import threading
import time
import csv
from dataclasses import dataclass, fields
from datetime import datetime, timezone
from typing import List, Optional
import numpy as np


@dataclass
class ROVStatus:
    """
    Rappresentazione normalizzata dello stato telemetrico del ROV.
    Tutti i campi sono convertiti in unità di misura standard ed ingegneristiche.
    """
    timestamp: datetime   # Timestamp UTC dell'acquisizione
    pitch: float          # Beccheggio in radianti [-pi, +pi]
    roll: float           # Rollio in radianti [-pi, +pi]
    yaw: float            # Imbardata in radianti [-pi, +pi]
    depth: float          # Profondità in metri
    lat: float            # Latitudine in gradi decimali
    lon: float            # Longitudine in gradi decimali
    temperature: float    # Temperatura in °C
    gyro_x: float         # Velocità angolare asse X in deg/s
    gyro_y: float         # Velocità angolare asse Y in deg/s
    gyro_z: float         # Velocità angolare asse Z in deg/s
    battery_pct: int      # Autonomia residua percentuale complessiva [%]


def parse_packet(data: bytes) -> Optional[ROVStatus]:
    """
    Esegue il parsing del pacchetto binario UDP proprietario proveniente dal ROV.

    Struttura dell'header (12 byte):
    - byte 0: Id (0x03 = status data)
    - byte 1: Version
    - byte 2-3: Reserve1
    - byte 4-7: Len (uint32 little-endian) lunghezza payload
    - byte 8: T (0x01 = ROV status)
    - byte 9-11: Reserve2
    - byte 12+: Payload (JSON)
    """
    if len(data) < 12:
        return None

    packet_id = data[0]
    payload_len = struct.unpack("<I", data[4:8])[0]
    packet_type = data[8]

    # Validazione dei marker del protocollo Chasing
    if packet_id != 0x03 or packet_type != 0x01:
        return None

    if len(data) < 12 + payload_len:
        return None  # Pacchetto troncato

    try:
        payload_bytes = data[12 : 12 + payload_len]
        payload_json = json.loads(payload_bytes.decode("utf-8"))

        # Estrazione e conversione delle unità IMU (da 0.1°/s a deg/s)
        imu_data = payload_json.get("imu", {"gx": 0, "gy": 0, "gz": 0})
        gyro_x = imu_data.get("gx", 0) * 0.1
        gyro_y = imu_data.get("gy", 0) * 0.1 
        gyro_z = imu_data.get("gz", 0) * 0.1

        # Gestione array batterie (estrazione stato percentuale dell'accumulatore)
        batteries = payload_json.get("batteries", [])
        bat_pct = batteries[0].get("remain", 0) if batteries else 0

        return ROVStatus(
            timestamp=datetime.now(timezone.utc),
            pitch=float(payload_json.get("pitch", 0.0)),
            roll=float(payload_json.get("roll", 0.0)),
            yaw=float(payload_json.get("yaw", 0.0)),
            depth=float(payload_json.get("depth", 0.0)),
            lat=float(payload_json.get("lat", 0)) / 1e7,
            lon=float(payload_json.get("lon", 0)) / 1e7,
            temperature=float(payload_json.get("temperature", 0.0)),
            gyro_x=gyro_x,
            gyro_y=gyro_y,
            gyro_z=gyro_z,
            battery_pct=int(bat_pct),
        )
    except (json.JSONDecodeError, KeyError, ValueError, struct.error):
        return None


class ROVTelemetryRecorder:
    """
    Gestore asincrono per l'ascolto dei pacchetti di telemetria UDP,
    la loro storicizzazione e l'interrogazione spazio-temporale sincrona.
    """

    def __init__(self, host: str = "0.0.0.0", port: int = 8500):
        self.host = host
        self.port = port
        self.records: List[ROVStatus] = []
        self._lock = threading.Lock()
        self._running = False
        self._socket: Optional[socket.socket] = None
        self._thread: Optional[threading.Thread] = None

    def start(self):
        """Avvia il thread demone per l'ascolto dei pacchetti UDP broadcast."""
        if self._running:
            return

        self._running = True
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._socket.bind((self.host, self.port))
        self._socket.settimeout(1.0)

        self._thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._thread.start()

    def _listen_loop(self):
        while self._running:
            try:
                data, _ = self._socket.recvfrom(4096)
                status = parse_packet(data)
                if status:
                    with self._lock:
                        self.records.append(status)
            except socket.timeout:
                continue
            except Exception:
                break

    def stop(self):
        """Interrompe l'ascolto e chiude i socket di rete aperti."""
        self._running = False
        if self._thread:
            self._thread.join()
        if self._socket:
            self._socket.close()

    @property
    def last_status(self) -> Optional[ROVStatus]:
        """
        Ritorna l'ultimo stato di telemetria valido memorizzato nel buffer delle registrazioni.
        Garantisce thread-safety nell'accesso concorrente.
        """
        with self._lock:
            return self.records[-1] if self.records else None

    def get_status_at(self, target_time: datetime) -> Optional[ROVStatus]:
        """
        Interpola linearmente i parametri di telemetria del ROV calcolando lo stato
        esatto nell'istante temporale richiesto.
        """
        with self._lock:
            if not self.records:
                return None

            if target_time.tzinfo is None:
                target_time = target_time.replace(tzinfo=timezone.utc)
            else:
                target_time = target_time.astimezone(timezone.utc)

            if target_time < self.records[0].timestamp or target_time > self.records[-1].timestamp:
                return None

            timestamps = np.array([r.timestamp.timestamp() for r in self.records])
            t_target = target_time.timestamp()

            idx = np.searchsorted(timestamps, t_target)
            if idx == 0:
                return self.records[0]
            if idx == len(timestamps) and timestamps[-1] == t_target:
                return self.records[-1]

            r1 = self.records[idx - 1]
            r2 = self.records[idx]

            t1, t2 = timestamps[idx - 1], timestamps[idx]
            factor = (t_target - t1) / (t2 - t1) if t2 != t1 else 0.0

            def lerp(v1: float, v2: float) -> float:
                return v1 + factor * (v2 - v1)

            def lerp_angle(a1: float, a2: float) -> float:
                return a1 + factor * np.arctan2(np.sin(a2 - a1), np.cos(a2 - a1))

            return ROVStatus(
                timestamp=target_time,
                pitch=lerp_angle(r1.pitch, r2.pitch),
                roll=lerp_angle(r1.roll, r2.roll),
                yaw=lerp_angle(r1.yaw, r2.yaw),
                depth=lerp(r1.depth, r2.depth),
                lat=lerp(r1.lat, r2.lat),
                lon=lerp(r1.lon, r2.lon),
                temperature=lerp(r1.temperature, r2.temperature),
                gyro_x=lerp(r1.gyro_x, r2.gyro_x),
                gyro_y=lerp(r1.gyro_y, r2.gyro_y),
                gyro_z=lerp(r1.gyro_z, r2.gyro_z),
                battery_pct=int(lerp(r1.battery_pct, r2.battery_pct)),
            )

    def save_to_csv(self, path: str):
        """Esporta l'intero dataset dei campioni accumulati in memoria in un file CSV."""
        with self._lock:
            if not self.records:
                return

            with open(path, mode="w", newline="", encoding="utf-8") as csv_file:
                field_names = [f.name for f in fields(ROVStatus)]
                writer = csv.DictWriter(csv_file, fieldnames=field_names)
                writer.writeheader()
                for record in self.records:
                    row = {f.name: getattr(record, f.name) for f in fields(ROVStatus)}
                    row["timestamp"] = record.timestamp.isoformat()
                    writer.writerow(row)


class ROVTelemetrySimulator:
    """
    Simulatore software ad alta fedeltà. Genera uno stream di telemetria UDP 
    coerente e conforme alle specifiche del firmware Chasing a frequenza 10Hz.
    Simula una discesa controllata da 0 a 3m in 30 secondi nella laguna di Venezia.
    """

    def __init__(self, target_host: str = "127.0.0.1", target_port: int = 8500):
        self.target_host = target_host
        self.target_port = target_port
        self._running = False
        self._thread: Optional[threading.Thread] = None

    def start(self):
        """Avvia la routine di simulazione ciclica della navigazione subacquea."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._simulation_loop, daemon=True)
        self._thread.start()

    def _simulation_loop(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        
        # Centratura geografica richiesta: Area Venezia (45.4, 12.3)
        lat_base = 45.4000000  
        lon_base = 12.3000000  
        step_count = 0
        max_steps_descent = 300  # 30 secondi a 10Hz (10 step al secondo)

        while self._running:
            step_count += 1
            
            # Simulazione oscillazioni idrodinamiche e variazione prua
            pitch = 0.04 * np.sin(step_count * 0.1)
            roll = 0.02 * np.cos(step_count * 0.15)
            yaw = (step_count * 0.005) % (2 * np.pi)
            
            # Profilo batimetrico richiesto: discesa lineare da 0m a 3m in 30 secondi (300 step)
            if step_count <= max_steps_descent:
                depth = (step_count / max_steps_descent) * 3.0
            else:
                # Mantenimento della quota operativa a 3 metri con micro-oscillazioni della corrente
                depth = 3.0 + 0.03 * np.sin(step_count * 0.05)

            # Spostamento lento simulato (deriva spaziale planare)
            lat_base += 0.0000001
            lon_base += 0.00000015

            payload_dict = {
                "pitch": pitch,
                "roll": roll,
                "yaw": yaw,
                "depth": depth,
                "lat": int(lat_base * 1e7),
                "lon": int(lon_base * 1e7),
                "temperature": 19.2 + 0.1 * np.sin(step_count * 0.01),
                "batteries": [{"remain": 95}],
                "imu": {
                    "gx": int(np.random.normal(0, 4)),
                    "gy": int(np.random.normal(0, 4)),
                    "gz": int(np.random.normal(0, 8))
                }
            }

            payload_bytes = json.dumps(payload_dict).encode("utf-8")
            payload_len = len(payload_bytes)

            header = struct.pack(
                "<BB2sIB3s",
                0x03,                # Id status data
                0x01,                # Protocol Version
                b"\x00\x00",         # Reserve 1
                payload_len,         # Lunghezza payload
                0x01,                # T type status
                b"\x00\x00\x00",     # Reserve 2
            )

            packet = header + payload_bytes

            try:
                sock.sendto(packet, (self.target_host, self.target_port))
            except Exception:
                pass

            time.sleep(0.1)  # Clock a 10Hz

        sock.close()

    def stop(self):
        """Termina il ciclo di simulazione e unisce i thread."""
        self._running = False
        if self._thread:
            self._thread.join()