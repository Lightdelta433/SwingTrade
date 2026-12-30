import time, pandas as pd, dip_watch as W
now = pd.Timestamp("2026-12-30 15:59", tz="America/New_York")
t = time.time(); b = W.minutes(["TNGX", "AMLX", "ABSI", "MBX"], now); print("Sekunden", round(time.time() - t, 1))
for s, l in (("TNGX", 23.85), ("AMLX", 30.68), ("ABSI", 7.16), ("MBX", 63.52)):
    d = b[s]; o = now.normalize() + pd.Timedelta(hours=4)
    print(s, len(d), d.index[0], d.index[-1], "Tief", round(d.Low.min(), 3), d.Low.idxmin().strftime("%H:%M"), W.touched(d, l, o))
d = b["TNGX"]; x = d[(d.index >= now.normalize() + pd.Timedelta(hours=12, minutes=4)) & (d.index <= now.normalize() + pd.Timedelta(hours=12, minutes=24))]; print(x.round(3).to_string())
