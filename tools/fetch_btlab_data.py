"""Backtest Lab v1.7 — Kursdaten für Läufe ohne Yahoo-Zugang (Claudes Sandbox, Cowork-VM auf dem PC des Besitzers).

Läuft nur in der GitHub Action .github/workflows/btlab-data.yml (dort sind Yahoo und Wikipedia erreichbar) und schreibt:
  market.pkl.gz   {Symbol: DataFrame Open/High/Low/Close/Volume} — Yahoo täglich, auto_adjust=False (wie die App)
  universe.json   S&P 500: aktuelle Liste + Änderungstabelle von Wikipedia (point-in-time-Mitgliedschaft im Lab)
  intraday.pkl.gz v1.8: {"SYM@tf": DataFrame} — Yahoo-Intraday (5 / 15 / 30 Min. ≈ 60 Tage, 1 Std. ≈ 2 Jahre) für
                  INTRA (ORB-Retest, Pineda 2026); Zeitstempel = Kerzenbeginn in UTC wie data.clean_intraday
Enthalten: alle S&P-500-Mitglieder der letzten N Jahre (+ Aufwärmphase), die Pulse-175-Liste und SPY, QQQ, IWM, ^VIX,
^VIX3M, v1.8 dazu DIA, die VIX-ETNs/ETFs (VIXY, SVXY, VXX, UVXY, SVIX, VXZ) und Krypto (BTC, ETH, SOL, XRP, BNB).
Der Branch "btlab-data" wird nur von der Action geschrieben (ein Commit, Force-Push) — main bleibt unberührt.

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

EXTRA = ["SPY", "QQQ", "IWM", "^VIX", "^VIX3M",
         "DIA", "VIXY", "SVXY", "VXX", "UVXY", "SVIX", "VXZ",          # v1.8: Index-ETFs + VIX-ETNs (VIX-ETN-Strategie)
         "BTC-USD", "ETH-USD", "SOL-USD", "XRP-USD", "BNB-USD"]        # v1.8: Krypto (KAMA-Studie: Bitcoin)
LONG = ["SPY", "QQQ", "DIA", "IWM", "^VIX", "^VIX3M"] + list(U.SECTORS)      # v1.9: volle Historie (2000–02, 2008)
INTRA = ["QQQ", "SPY", "DIA"]                                       # v1.8: ORB-Retest
INTRA_TF = ("5m", "15m", "30m", "1h")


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
    lng = src.load(LONG, pd.Timestamp("1993-01-01"), end)      # v1.9: ETFs / VIX ab Auflage
    data.update({t: df for t, df in lng.items() if len(df) > len(data.get(t, ()))})
    for t, df in data.items():
        data[t] = df.astype("float32")
    with gzip.open(os.path.join(out, "market.pkl.gz"), "wb", compresslevel=6) as fh:
        pickle.dump(data, fh, protocol=4)
    uni = {"asof": str(end.date()), "start": str(start.date()), "symbols": len(data), "missing": miss,
           "sp500": {"cur": cur, "chg": [[str(d.date()), a, r] for d, a, r in chg]}}
    with open(os.path.join(out, "universe.json"), "w", encoding="utf-8") as fh:
        json.dump(uni, fh)
    intra, isrc = {}, D.IntradaySource()
    for t in INTRA:
        for tf in INTRA_TF:
            try:
                df = isrc._yahoo(t, start, end + pd.Timedelta(days=1), tf)
            except Exception as ex:
                print(f"  intraday {t}@{tf}: {type(ex).__name__}", flush=True)
                df = None
            df = D.clean_intraday(df)
            if df is not None:
                intra[f"{t}@{tf}"] = df.astype("float32")
                print(f"  intraday {t}@{tf}: {len(df)} candles {df.index[0]} → {df.index[-1]}", flush=True)
    with gzip.open(os.path.join(out, "intraday.pkl.gz"), "wb", compresslevel=6) as fh:
        pickle.dump(intra, fh, protocol=4)
    print(f"done: {len(data)} symbols, {len(miss)} missing ({', '.join(miss[:30])})", flush=True)
    if "SPY" not in data or "^VIX" not in data:
        sys.exit("SPY or ^VIX missing — Yahoo did not answer")


if __name__ == "__main__":
    main()
