import csv, os, numpy as np
from datetime import datetime
rows = list(csv.DictReader(open("master_missione.csv", encoding="utf-8")))
t = np.array([datetime.fromisoformat(r["timestamp"]).timestamp() for r in rows])
o = np.argsort(t); t = t[o]; rows = [rows[i] for i in o]
dt = np.diff(t)
print("foto:", len(rows), "|", rows[0]["timestamp"], "->", rows[-1]["timestamp"], f"({t[-1]-t[0]:.0f} s)")
print("intervallo scatti (s): mediano %.2f min %.2f max %.2f" % (np.median(dt), dt.min(), dt.max()))
d = np.array([float(r["depth"]) for r in rows])
print("profondita ROV (m): media %.2f min %.2f max %.2f" % (d.mean(), d.min(), d.max()))
lat = np.array([float(r["lat"]) for r in rows]); lon = np.array([float(r["lon"]) for r in rows])
y = (lat - lat.mean()) * 111320.0
x = (lon - lon.mean()) * 111320.0 * np.cos(np.radians(lat.mean()))
D = np.hypot(x[:, None] - x[None, :], y[:, None] - y[None, :])
print("posizioni GPX: dev.std E %.2f m, N %.2f m; distanza max tra due foto %.2f m" % (x.std(), y.std(), D.max()))
presenti = {r["frame_path"] for r in rows}
print("foto scartate:", sorted(f for f in os.listdir("OriginalMeter")
      if f.lower().endswith((".jpg", ".jpeg")) and f not in presenti))