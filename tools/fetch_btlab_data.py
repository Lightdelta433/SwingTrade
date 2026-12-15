"""Backtest Lab v1.7 — Kursdaten für Läufe ohne Yahoo-Zugang (Claudes Sandbox, Cowork-VM auf dem PC des Besitzers).

Läuft nur in der GitHub Action .github/workflows/btlab-data.yml (dort sind Yahoo und Wikipedia erreichbar) und schreibt:
  market.pkl.gz   {Symbol: DataFrame Open/High/Low/Close/Volume} — Yahoo täglich, auto_adjust=False (wie die App)
  universe.json   S&P 500: aktuelle Liste + Änderungstabelle von Wikipedia (point-in-time-Mitgliedschaft im Lab)
Enthalten: alle S&P-500-Mitglieder der letzten N Jahre (+ Aufwärmphase), die Pulse-175-Liste und SPY, QQQ, IWM, ^VIX,
^VIX3M. Der Branch "btlab-data" wird nur von der Action geschrieben (ein Commit, Force-Push) — main bleibt unberührt.

Aufruf: python tools/fetch_btlab_data.py OUT_DIR [JAHRE]"""
import gzip
import json
import os
import pickle
import sys

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from btlab import data as D          # noqa: E402
from btlab import universe as U      # noqa: E402

EXTRA = ["SPY", "QQQ", "IWM", "^VIX", "^VIX3M"]


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "out"
    years = int(sys.argv[2]) if len(sys.argv) > 2 else 12
    os.makedirs(out, exist_ok=True)
    end = pd.Timestamp.today().normalize()
    start = end - pd.DateOffset(years=years) - pd.Timedelta(days=460)
    cur = U.parse_constituents(U._get(U.WIKI["sp500"][0]))
    chg = U.parse_changes(U._get(U.WIKI["sp500"][1]))
    mem = U.reconstruct(cur, chg)
    tick = sorted(t for t, iv in mem.items() if any((a is None or a <= end) and (b is None or b > start) for a, b in iv))
    allt = list(dict.fromkeys(EXTRA + tick + list(U.PULSE175)))
    print(f"S&P 500: {len(cur)} current, {len(chg)} changes, {len(tick)} members since {start.date()}; "
          f"{len(allt)} symbols to load", flush=True)
    src = D.YahooSource(chunk=60)
    data = src.load(allt, start, end, progress=lambda f, s: print(f"  {s}", flush=True))
    miss = [t for t in allt if t not in data]
    for t in miss[:]:                     # zweiter Versuch einzeln (Yahoo verliert in großen Paketen manchmal Symbole)
        d = src.load([t], start, end)
        if t in d:
            data[t] = d[t]
            miss.remove(t)
    for t, df in data.items():
        data[t] = df.astype("float32")
    with gzip.open(os.path.join(out, "market.pkl.gz"), "wb", compresslevel=6) as fh:
        pickle.dump(data, fh, protocol=4)
    uni = {"asof": str(end.date()), "start": str(start.date()), "symbols": len(data), "missing": miss,
           "sp500": {"cur": cur, "chg": [[str(d.date()), a, r] for d, a, r in chg]}}
    with open(os.path.join(out, "universe.json"), "w", encoding="utf-8") as fh:
        json.dump(uni, fh)
    print(f"done: {len(data)} symbols, {len(miss)} missing ({', '.join(miss[:30])})", flush=True)
    if "SPY" not in data or "^VIX" not in data:
        sys.exit("SPY or ^VIX missing — Yahoo did not answer")


if __name__ == "__main__":
    main()
