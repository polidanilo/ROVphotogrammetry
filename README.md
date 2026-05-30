# rov-photogrammetry

Sistema integrato low-cost per rilievi speditivi fotogrammetrici e monitoraggio bionomico degli ambienti marini. Sviluppato come progetto software per la tesi triennale in Informatica.

The core pipeline processes offline multicamera data aligned with surface GPS signals and ROV physical telemetry, compiling everything into a centralized spatial-temporal master log.

## Architettura del Sistema

- **Telemetria UDP**: Parser binario e JSON dei pacchetti trasmessi dal ROV sulla porta `8500`.
- **Tracciamento GPX**: Parsing ed interpolazione temporale delle coordinate acquisite dalla boa di superficie.
- **Sincronizzazione Multicamera**: Allineamento temporale dei frame video (Insta360 e camera nativa del ROV) tramite timestamp e marker visivi (flash/LED reset).
- **Esportazione**: Generazione di un CSV master contenente `timestamp, lat, lon, depth, pitch, roll, yaw` per ciascun frame per l'elaborazione SfM (Structure from Motion) e Gaussian Splatting.

## Requisiti

- Python 3.11
- Ambiente di esecuzione consigliato: WSL (Debian/Ubuntu)

## Installazione rapida

1. Clonare il repository:
   ```bash
   git clone <repository_url>
   cd rov-photogrammetry