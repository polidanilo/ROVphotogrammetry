# ROVphotogrammetry

![Python](https://img.shields.io/badge/python-3.13-blue)
![License](https://img.shields.io/badge/license-MIT-green)

A modular Python software architecture that extends a low-cost, closed-architecture commercial Remotely Operated Vehicle (**Chasing Gladius Mini S**) for underwater photogrammetry and coastal marine monitoring.

The pipeline captures the ROV's real-time UDP telemetry, synchronizes it with high-resolution imagery from an external action camera (**Insta360 Ace Pro 2**) and with the GPS log of a towed surface float, and writes latitude, longitude and depth into the EXIF metadata of copies of the photos, ready to be imported into Structure-from-Motion (SfM) software such as **Agisoft Metashape**.

> **Academic context.** Developed for a B.Sc. thesis in Computer Science, *"Architetture software per l'acquisizione dati da veicoli subacquei a supporto della fotogrammetria e del monitoraggio marino"*, by **Danilo Poli** (advisor: Carlo Giannelli; co-advisor: Dr. Simone Modugno), as part of an internship within the European projects **LIFE NatuReef** and **Interreg Biopressadria**.

---

## The problem

Low-cost ROVs have no underwater positioning (GPS does not work underwater, and acoustic systems such as USBL or DVL are expensive). The Chasing Gladius Mini S is also a closed platform, with no official SDK and no ports for additional sensors. This creates three bottlenecks:

1. **Unreferenced images.** Without spatial metadata, 3D reconstructions have neither geographic coordinates nor metric scale.
2. **Locked telemetry.** The manufacturer's app shows live sensor data but cannot export it.
3. **Asynchronous clocks.** The laptop recording telemetry, the external camera and the surface GPS logger each run on their own clock, and all must be aligned to a single UTC timeline.

## How it works

The system is split into two decoupled phases, to keep the computational load minimal during fieldwork and defer interpolation and file handling to post-processing.

```text
PHASE 1 - Field acquisition (at sea)
  ROV --[UDP :8500]--> main.py + rov_telemetry.py --> telemetria_<YYYYMMDD_HHMMSS>.csv

PHASE 2 - Post-processing (on shore)
  Calibration photo ------------------------------> calcola_offset.py --> camera offset (s)
  GPX + telemetry CSV + camera offset + photos ---> data_fusion.py    --> master_missione.csv
  master_missione.csv + original photos ----------> exif_writer.py    --> geotagged copies --> Metashape
```

- **Horizontal position:** a smartphone logging a GPX track inside a towed float, connected to the ROV by a short tether.
- **Vertical position:** the ROV's depth sensor (negative metres underwater), written to EXIF with the *below sea level* reference flag.

## Repository layout

```text
ROVphotogrammetry/
├── main.py                  # Phase 1: field entry point
├── rov_telemetry.py         # Phase 1: UDP receiver and CSV recorder
├── calcola_offset.py        # Phase 2: camera clock offset
├── gpx_parser.py            # Phase 2: GPX reading and interpolation
├── telemetry_csv_reader.py  # Phase 2: telemetry reading and interpolation
├── data_fusion.py           # Phase 2: photo / GPX / telemetry fusion
├── exif_writer.py           # Phase 2: EXIF GPS writer
├── simulatore_udp.py        # Validation: UDP traffic simulator
├── valida_telemetria.py     # Validation: telemetry / GPX / photo statistics
├── statistiche_foto.py      # Validation: statistics on the merged CSV
├── velocita_gpx.py          # Validation: float speed from the GPX track
├── salto_imbardata.py       # Validation: yaw wrap-around analysis
├── requirements.txt
├── LICENSE
└── README.md
```

All scripts live in the repository root because they import each other (for example `data_fusion.py` imports `gpx_parser` and `telemetry_csv_reader`, which in turn imports `rov_telemetry`).

### Core pipeline

| Module | Phase | Role |
|---|---|---|
| `rov_telemetry.py` | 1 | Receives UDP datagrams in a background thread, validates the header, decodes the JSON payload and flushes each record to CSV. |
| `main.py` | 1 | Field entry point: starts the recorder, shows depth, temperature and record count every second, warns if no valid packet arrives for more than 5 s. |
| `calcola_offset.py` | 2 | Estimates the offset between the camera clock and UTC from calibration photos (mean, standard deviation and drift when several samples are given). |
| `gpx_parser.py` | 2 | Reads the surface GPX track and linearly interpolates position, with a configurable gap threshold. |
| `telemetry_csv_reader.py` | 2 | Reads the telemetry CSV and interpolates the ROV state; attitude angles use shortest-arc interpolation. |
| `data_fusion.py` | 2 | Aligns photo timestamps, GPX and telemetry on a UTC timeline and writes the merged mission CSV. |
| `exif_writer.py` | 2 | Writes GPS coordinates and depth into the EXIF of **copies** of the photos; originals are never modified. |

### Validation scripts

| Script | Purpose |
|---|---|
| `simulatore_udp.py` | Sends simulated UDP traffic (normal, silence, malformed packets) and compares valid packets sent with CSV rows (requirement R2). |
| `valida_telemetria.py` | Sampling statistics, interpolation error (decimation test), sensitivity to a 1 s sync error, phase-wrap events, float-to-ROV radial offset. |
| `statistiche_foto.py` | Shooting intervals, depth distribution and spatial dispersion of GPX positions at the photos. |
| `velocita_gpx.py` | Horizontal speed of the surface float from the GPX track. |
| `salto_imbardata.py` | Photos falling in a ±180° yaw wrap-around interval and the error avoided by shortest-arc interpolation. |

> `statistiche_foto.py`, `velocita_gpx.py` and `salto_imbardata.py` are one-off analysis scripts with file names, folders and time windows hard-coded at the top (for example `traccia.gpx`, `master_missione.csv`, `OriginalMeter`). Edit those lines before running them on other data.

## Requirements and installation

- Python 3.13
- External packages: `numpy`, `gpxpy`, `piexif`
- Everything else comes from the standard library

```bash
git clone https://github.com/polidanilo/ROVphotogrammetry.git
cd ROVphotogrammetry
pip install -r requirements.txt
```

## Usage

### Phase 1: field telemetry acquisition

Connect the laptop to the ROV controller's Wi-Fi network, then run:

```bash
python main.py --csv ./data/output_mission/telemetria.csv --porta 8500
```

The start date and time are appended to the file name (`telemetria_YYYYMMDD_HHMMSS.csv`), so a new session never overwrites the previous one. Stop with `CTRL+C`.

> **Timing.** The recorded timestamp is the moment of **reception on the laptop** (system clock, UTC), not the onboard sampling time, so it includes transmission latency and any offset of the laptop clock. Synchronize the laptop clock before the dive.

### Phase 2: post-processing

**1. Camera clock offset.** Before the dive, photograph the screen of a phone showing synchronized UTC time, then run:

```bash
python calcola_offset.py --misura "IMG_0001.jpg=15:13:48"
```

The reference time must be entered in **UTC** (`HH:MM:SS` or `YYYY-MM-DD HH:MM:SS`). Repeat `--misura` for several photos spread over the session to also get the standard deviation and the drift. The script prints the value to pass to the next step.

**2. Fuse telemetry, GPX and photos.**

```bash
python data_fusion.py \
  --camera insta=./foto \
  --offset insta=7388 \
  --gpx traccia.gpx \
  --telemetria ./data/output_mission/telemetria_20261031_150000.csv \
  --output-csv master_missione.csv
```

| Option | Description |
|---|---|
| `--camera name=folder` | Photo folder of a camera (repeatable) |
| `--offset name=seconds` | Camera clock offset from UTC, `t_EXIF − t_UTC` (default 0) |
| `--offset-portatile` | Laptop clock offset from UTC, `t_laptop − t_UTC` (default 0) |
| `--gpx` | GPX track of the surface float |
| `--telemetria` | Telemetry CSV from Phase 1 |
| `--gap-gpx`, `--gap-telemetria` | Maximum gap in seconds beyond which no interpolation is done (default 10 and 2) |
| `--valid-extensions` | Accepted image extensions (default `.jpg,.jpeg`) |

A photo is discarded if it has no EXIF time, falls outside the GPX track or the telemetry, or falls inside a gap longer than the threshold. A summary of processed, matched and discarded photos (by cause) is printed at the end.

**3. Write the EXIF geotags.**

```bash
python exif_writer.py --images ./foto --csv master_missione.csv --out ./foto_geotag
```

Geotagged copies are written to `--out`, which must differ from the folder of the originals. Attitude angles (pitch, roll, yaw) stay in `master_missione.csv`: standard EXIF has no fields for them, and the ROV attitude equals the camera attitude only after a mounting calibration, which was not performed.

**4. Import into Metashape.** Load the photos from `--out`: the EXIF coordinates are used as a priori camera references.

### Validation

```bash
python valida_telemetria.py --telemetria tele.csv --gpx traccia.gpx \
       --master master_missione.csv --cavo 0.75

# Fault-tolerance test (start main.py in another terminal first)
python simulatore_udp.py
```

## Validation results

Field survey in Kostrena (Croatia), 31 October 2026: shallow, clear water, about 14.5 minutes of recording, with an 84 cm folding ruler on the seabed as independent scale reference.

| Metric | Result |
|---|---|
| Telemetry capture | 7,918 records in 14 min 30 s, 9.10 Hz mean (24 gaps > 0.5 s, longest 5.3 s) |
| Data fusion | 41 / 41 survey photos matched (100%) |
| Fault tolerance (simulated) | 202 / 202 valid packets logged; inactivity warning after 5 s |
| Interpolation error (RMS, 0.22 s window) | 0.57 cm depth, 0.60°–0.99° attitude |
| Sensitivity to a 1 s sync error | median 4.0 cm depth, 2.6°–3.0° attitude, 0.11 m horizontal position |
| Metashape import | 41 / 41 photos with imported a priori coordinates |
| Camera position error | 0.80 m horizontal, 0.06 m vertical |
| Reprojection error | 5.8 px (unchanged by the metadata) |
| Scale error on the 84 cm target | −53.9% (38.7 cm measured) |

The full spatial error budget is in Table 4.1 of the thesis.

## Data formats

**ROV UDP packets (port 8500).** 12-byte header (message family `0x03`, little-endian payload length at bytes 4–7, message type `0x01` at byte 8) followed by a JSON payload, as documented in Chasing Innovation's technical note *"How to obtain real-time status data of ROV"*. Other packet types on the same port are discarded.

**Telemetry CSV.** `timestamp, pitch, roll, yaw, depth, lat, lon, temperature, gyro_x, gyro_y, gyro_z, battery_pct`. Angles in radians, depth in metres (negative underwater). `lat` and `lon` are always 0, since the vehicle has no GPS receiver.

**Merged CSV.** `frame_path, camera_id, timestamp, lat, lon, elevation, depth, pitch, roll, yaw, temperature, gpx_elevation`. `elevation` is the ROV depth; the smartphone altitude is kept in `gpx_elevation` and not used.

## Known limitations

- **Scale on small areas.** Horizontal coordinates come from a smartphone GPS (about 5 m accuracy) on a float, with a maximum theoretical radial offset of √(L² − d²) from the ROV. On a footprint of about 1 m², the geotags alone cannot give a reliable metric scale: a physical reference is still needed.
- **Single campaign.** One shallow, clear-water survey with one ROV and one camera; results are indicative and not generalizable.
- **Clock calibration.** Camera offset from a single pre-dive photo (about ±1 s, drift not measured); laptop offset assumed zero.
- **Reprojection error.** About 5.8 px, probably due to unmodelled flat-port refraction and non-consecutive photo selection.
- **Fault tolerance.** Verified by local simulation, not with real Wi-Fi dropouts. A socket or disk error stops the receiver thread, with no automatic socket reopening.
- **Attitude not in EXIF.** The camera-to-vehicle mounting calibration was not performed.

## Future work

- Aligning the Metashape camera trajectory to the surface GPX track after reconstruction.
- Better localization: visual odometry, an RTK-GNSS receiver on the float, or an external acoustic buoy network (TDoA).
- Camera mounting calibration to write vehicle attitude into image metadata, moving from a Digital Model towards a Digital Shadow of the monitored coastal environment.

## Version note

The validation data were recorded with an earlier revision of `rov_telemetry.py` and `main.py`, which lacked the timestamped CSV file name, the correct no-packet warning and the reporting of receiver-thread errors. The CSV format and content are identical, and the post-processing included here was applied to all data.

## Citation

```bibtex
@thesis{Poli2026ROV,
  author = {Poli, Danilo},
  title  = {Architetture software per l'acquisizione dati da veicoli subacquei a supporto della fotogrammetria e del monitoraggio marino},
  type   = {B.Sc. thesis in Computer Science},
  year   = {2026}
}
```

## License

Released under the [MIT License](LICENSE).
