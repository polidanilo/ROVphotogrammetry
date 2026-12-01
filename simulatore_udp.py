"""
Script di supporto alla validazione di R2 (senza ROV).

Invia a main.py pacchetti UDP simulati in quattro fasi: normale, silenzio,
disturbi (pacchetti troncati, di altro tipo, rumore, validi), normale.
Al termine confronta i pacchetti validi inviati con le righe del CSV piu'
recente. Uso: avviare prima main.py, poi questo script.
"""

import argparse
import glob
import json
import os
import random
import socket
import struct
import time


def pacchetto(payload: dict, tipo=0x01, famiglia=0x03, tronca=False) -> bytes:
    corpo = json.dumps(payload).encode()
    testa = struct.pack("<BB2sIB3s", famiglia, 1, b"\0\0", len(corpo), tipo, b"\0\0\0")
    d = testa + corpo
    return d[:-20] if tronca else d


def stato(t: float) -> dict:
    return {"pitch": 0.1, "roll": 0.05, "yaw": (t % 6.28) - 3.14, "depth": -1.0,
            "lat": 0, "lon": 0, "temperature": 22.5,
            "batteries": [{"id": 1, "remain": 90}], "imu": {"gx": 0, "gy": 0, "gz": 0}}


def main():
    ap = argparse.ArgumentParser(description="Simulatore di telemetria UDP.")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--porta", type=int, default=8500)
    ap.add_argument("--csv", default="./data/output_mission/telemetria_*.csv",
                    help="Modello del nome del CSV da confrontare (si usa il piu' recente).")
    ap.add_argument("--seme", type=int, default=1, help="Seme del generatore casuale.")
    a = ap.parse_args()

    random.seed(a.seme)
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    dest = (a.host, a.porta)
    validi = 0
    t0 = time.time()

    # Il silenzio deve durare piu' di 5 s per far scattare l'avviso di inattivita'.
    for nome, durata in [("normale", 10), ("silenzio", 8), ("disturbi", 5), ("normale", 10)]:
        print(f"Fase: {nome} ({durata} s)")
        fine = time.time() + durata
        while time.time() < fine:
            t = time.time() - t0
            if nome == "normale":
                s.sendto(pacchetto(stato(t)), dest)
                validi += 1
            elif nome == "disturbi":
                c = random.choice(["tronco", "altro", "rumore", "valido"])
                if c == "tronco":
                    s.sendto(pacchetto(stato(t), tronca=True), dest)
                elif c == "altro":
                    s.sendto(pacchetto(stato(t), tipo=0x02), dest)
                elif c == "rumore":
                    s.sendto(random.randbytes(40), dest)
                else:
                    s.sendto(pacchetto(stato(t)), dest)
                    validi += 1
            time.sleep(0.1)

    print(f"\nPacchetti validi inviati: {validi}")
    time.sleep(1.5)
    file_csv = sorted(glob.glob(a.csv), key=os.path.getmtime)
    if not file_csv:
        print("CSV non trovato: confronta a mano con `wc -l` (righe - 1).")
        return
    with open(file_csv[-1], encoding="utf-8") as f:
        righe = sum(1 for _ in f) - 1
    print(f"Righe nel CSV ({file_csv[-1]}): {righe}")
    print("ESITO: " + ("OK, coincidono." if righe == validi else f"DIFFERENZA di {righe - validi}."))


if __name__ == "__main__":
    main()
