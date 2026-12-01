# velocita_gpx.py
import gpxpy, numpy as np
from datetime import datetime
GPX = "traccia.gpx"
t0 = datetime.fromisoformat("2026-10-31T15:22:12+00:00")
t1 = datetime.fromisoformat("2026-10-31T15:25:45+00:00")
pts = [p for tr in gpxpy.parse(open(GPX, encoding="utf-8")).tracks
       for s in tr.segments for p in s.points if t0 <= p.time <= t1]
lat = np.radians([p.latitude for p in pts]); lon = np.radians([p.longitude for p in pts])
t = np.array([p.time.timestamp() for p in pts])
x = 6371000*(lon-lon[0])*np.cos(lat[0]); y = 6371000*(lat-lat[0])
v = np.hypot(np.diff(x), np.diff(y))/np.diff(t)
print(len(pts), "punti | v mediana", np.median(v), "p95", np.percentile(v, 95), "max", v.max(), "m/s")