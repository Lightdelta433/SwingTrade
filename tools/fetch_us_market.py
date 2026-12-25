"""Backtest Lab v2.2 — Kurse des ganzen US-Aktienmarkts für das Universum "us_all" (btlab/usmarket.py).

Läuft in der GitHub Action .github/workflows/btlab-us.yml und schreibt us_meta.json + us_00.npz … (Branch "btlab-us"):
  Liste   Nasdaq Trader (alle an NYSE, Nasdaq, NYSE American notierten Stammaktien und ADRs) + alle S&P-500- und
          Nasdaq-100-Mitglieder der letzten Jahre laut Wikipedia (soweit Yahoo sie noch kennt)
  Kurse   Yahoo täglich, auto_adjust=False (wie die App); im Paket bleibt, wer je ≥ 5 Mio. $ Tagesumsatz (20 Tage) hatte
Dazu SPY, QQQ, IWM, ^VIX, ^VIX3M aus demselben Abruf.

Aufruf: python tools/fetch_us_market.py OUT_DIR [JAHRE] [--only SYM,SYM,…]"""
import os
import sys
import time

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from btlab import data as D              # noqa: E402
from btlab import universe as U          # noqa: E402
from btlab import usmarket as M          # noqa: E402

EXTRA = ["SPY", "QQQ", "IWM", "^VIX", "^VIX3M"]


def main():
    arg = [a for a in sys.argv[1:] if not a.startswith("--")]
    only = next((a.split("=", 1)[1].split(",") for a in sys.argv if a.startswith("--only=")), None)
    out, years = arg[0] if arg else "out", int(arg[1]) if len(arg) > 1 else 12
    end = pd.Timestamp.today().normalize()
    start = end - pd.DateOffset(years=years)
    listed = M.parse_traded(U._get(M.LIST_URL))
    names = {s: (nm, ex) for s, nm, ex in listed}
    print(f"Listed common stocks and ADRs: {len(listed)}", flush=True)
    if len(listed) < 3000:
        sys.exit("The Nasdaq Trader list looks incomplete — stopped")
    old = set()
    for k in ("sp500", "ndx100"):
        try:
            mem = U.reconstruct(U.parse_constituents(U._get(U.WIKI[k][0])), U.parse_changes(U._get(U.WIKI[k][1])))
            old |= {t for t, iv in mem.items() if any(b is None or b > start for _, b in iv)}
        except Exception as ex:
            print(f"  {k}: member list failed ({type(ex).__name__}: {str(ex)[:80]})", flush=True)
    want = only or sorted(set(names) | old)
    print(f"plus former index members: {len(old - set(names))} → {len(want)} symbols", flush=True)
    src, data, t0 = D.YahooSource(chunk=100), {}, time.time()
    todo = EXTRA + [t for t in want if t not in EXTRA]
    for rnd, (size, pause) in enumerate(((100, 1.0), (40, 3.0), (10, 2.0))):
        left = [t for t in todo if t not in data]
        if not left:
            break
        print(f"round {rnd + 1}: {len(left)} symbols", flush=True)
        src.chunk, empty = size, 0
        for k in range(0, len(left), size):
            got = src.load(left[k:k + size], start, end)
            for t, df in got.items():
                data[t] = M.scrub(df).astype("float32") if t not in EXTRA else df.astype("float32")
            empty = 0 if got else empty + 1
            if k // size % 10 == 0:
                print(f"  {k + size} / {len(left)}: {len(data)} loaded, {time.time() - t0:.0f} s", flush=True)
            if empty >= 4:                       # Yahoo sperrt gerade → warten statt weiter anfragen
                print("  Yahoo does not answer — waiting 90 s", flush=True)
                time.sleep(90)
                empty = 0
            time.sleep(pause)
        if rnd and len([t for t in todo if t not in data]) > len(left) * 0.97:
            break                                # der Rest existiert bei Yahoo nicht
    if "SPY" not in data or "QQQ" not in data or (not only and len(data) < 2500):
        sys.exit(f"Only {len(data)} symbols — Yahoo did not answer properly, nothing published")
    miss = sorted(t for t in want if t not in data)
    keep = {t: df for t, df in data.items() if t in EXTRA or (len(df) > 60 and M.liquid(df))}
    last = data["SPY"].index[-1]
    info = {"asof": str(last.date()), "built": time.strftime("%Y-%m-%dT%H%MZ", time.gmtime()), "start": str(start.date()),
            "listed": len(listed), "asked": len(want), "priced": len(data), "missing": len(miss),
            "missing_former": sorted((old - set(names)) & set(miss)), "min_dv": M.MIN_DV,
            "names": {t: names[t][0][:60] for t in keep if t in names}, "exch": {t: names[t][1] for t in keep if t in names}}
    meta = M.write_pack(out, keep, info)
    size = sum(os.path.getsize(os.path.join(out, p["file"])) for p in meta["parts"]) / 1e6
    print(f"done: {len(keep)} liquid stocks of {len(data)} with prices, {meta['rows']} rows, {len(meta['parts'])} files, "
          f"{size:.0f} MB, {len(miss)} without prices, as of {info['asof']}", flush=True)
    if max(os.path.getsize(os.path.join(out, p["file"])) for p in meta["parts"]) > 95e6:
        sys.exit("A part is larger than GitHub allows")


if __name__ == "__main__":
    main()
