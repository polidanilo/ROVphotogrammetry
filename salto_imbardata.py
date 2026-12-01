# salto_imbardata.py  (adatta i nomi delle colonne e il formato dei tempi ai tuoi CSV)
import csv, numpy as np
from datetime import datetime
TEL = "telemetria.csv"; FUS = "master_missione.csv"
COL_T, COL_YAW, COL_FOTO_T = "timestamp", "yaw", "timestamp"
ts = lambda s: datetime.fromisoformat(s).timestamp()
tel = list(csv.DictReader(open(TEL, encoding="utf-8")))
t = np.array([ts(r[COL_T]) for r in tel]); yaw = np.array([float(r[COL_YAW]) for r in tel])
n, err = 0, []
for r in csv.DictReader(open(FUS, encoding="utf-8")):
    tf = ts(r[COL_FOTO_T]); i = np.searchsorted(t, tf)
    if i == 0 or i >= len(t): continue
    y0, y1 = yaw[i-1], yaw[i]
    if abs(y1-y0) > np.pi:
        a = (tf-t[i-1])/(t[i]-t[i-1])
        naive = y0 + a*(y1-y0)
        proper = y0 + a*np.arctan2(np.sin(y1-y0), np.cos(y1-y0))
        err.append(np.degrees(abs(np.arctan2(np.sin(naive-proper), np.cos(naive-proper))))); n += 1
print("foto in un salto:", n, "| errore max senza normalizzazione:", max(err, default=0), "gradi")