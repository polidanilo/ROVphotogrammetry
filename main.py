"""
Fase 1 (acquisizione) - Punto di ingresso sul campo.

Avvia la registrazione della telemetria UDP del ROV, mostra a schermo
profondita' e temperatura una volta al secondo e segnala l'assenza di
pacchetti validi per piu' di 5 secondi. Si termina con CTRL+C.
"""

import argparse
import logging
import time
from datetime import datetime, timezone

from rov_telemetry import ROVTelemetryRecorder

logging.basicConfig(level=logging.INFO, format="[%(asctime)s] %(message)s", datefmt="%H:%M:%S")
logger = logging.getLogger("Main")

SOGLIA_INATTIVITA_S = 5.0


def main():
    parser = argparse.ArgumentParser(description="Registrazione della telemetria del ROV.")
    parser.add_argument("--csv", default="./data/output_mission/telemetria.csv",
                        help="Percorso base del CSV (data e ora di avvio vengono aggiunte al nome).")
    parser.add_argument("--porta", type=int, default=8500, help="Porta UDP (default: 8500).")
    args = parser.parse_args()

    print("=======================================================")
    print(" CHASING GLADIUS MINI S - REGISTRAZIONE TELEMETRIA")
    print("=======================================================")

    recorder = ROVTelemetryRecorder(host="0.0.0.0", port=args.porta, csv_path=args.csv)
    recorder.start()
    logger.info(f"Ascolto UDP sulla porta {args.porta}. Registrazione su: {recorder.csv_path}")
    logger.info("Premere CTRL+C per terminare.\n")

    t_inizio = time.time()
    try:
        while True:
            if recorder.error:
                logger.error(f"Thread di ricezione fermo: {recorder.error}")

            status = recorder.last_status
            if status:
                eta = (datetime.now(timezone.utc) - status.timestamp).total_seconds()
                if eta > SOGLIA_INATTIVITA_S:
                    logger.warning(f"Telemetria assente: ultimo pacchetto ricevuto {eta:.0f} s fa.")
                else:
                    logger.info(f"Record {recorder.n_validi:6d} | Prof: {status.depth:.2f} m "
                                f"| Temp: {status.temperature:.1f} C")
            elif time.time() - t_inizio > SOGLIA_INATTIVITA_S:
                logger.warning("Nessun pacchetto ricevuto dall'avvio.")
            else:
                logger.info("In attesa del ROV...")

            time.sleep(1.0)

    except KeyboardInterrupt:
        print("\n=======================================================")
        logger.info("Interruzione richiesta dall'operatore (CTRL+C).")
    finally:
        recorder.stop()
        logger.info(f"Sessione terminata: {recorder.n_validi} record in {recorder.csv_path}")


if __name__ == "__main__":
    main()
