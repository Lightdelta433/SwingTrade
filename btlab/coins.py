"""Backtest Lab v3.5 — Universum "Top 20 coins": die 20 Coins mit dem größten Binance-Spot-Umsatz der letzten 30 Tage, für jeden Tag neu
bestimmt (auch später gestrichene Coins sind dabei; Stablecoins und Hebel-Token nicht). Kurse: ein Paket auf dem Branch "btlab-coins"
(coins.npz + coins.json, aus dem Archiv data.binance.vision); Tests / CLI: BTLAB_COINS = Ordner."""
import io
import json
import os
import threading

import numpy as np
import pandas as pd

URL = "https://raw.githubusercontent.com/Lightdelta433/SwingTrade/btlab-coins/"
COLS = ("Open", "High", "Low", "Close", "Volume")
TOP = 20
_LOCK = globals().get("_LOCK") or threading.Lock()
_HIT = globals().get("_HIT") or {}


def _read(name):
    loc = os.environ.get("BTLAB_COINS")
    if loc:
        with open(os.path.join(loc, name), "rb") as fh:
            return fh.read()
    import requests
    r = requests.get(URL + name, timeout=90)
    r.raise_for_status()
    return r.content


def pack():
    """→ {"meta", "cal", "px": {Symbol: (Zeilen, Tage)}} — einmal je Prozess geladen."""
    with _LOCK:
        if "p" not in _HIT:
            try:
                meta = json.loads(_read("coins.json").decode("utf-8"))
                with np.load(io.BytesIO(_read("coins.npz")), allow_pickle=False) as z:
                    x, d = z["x"], z["d"]
            except Exception as ex:
                raise RuntimeError(f"The coin price file on GitHub did not answer ({type(ex).__name__}) — try again later or use Crypto majors") from ex
            cal = pd.DatetimeIndex(np.asarray(meta["cal"], "int64").astype("datetime64[D]").astype("datetime64[ns]"))
            _HIT["p"] = {"meta": meta, "cal": cal, "px": {s: (x[a:a + n], d[a:a + n]) for s, a, n in meta["syms"]}}
        return _HIT["p"]


def members():
    """{Symbol: [(von, bis ausschließlich), …]} — Tage, an denen der Coin zu den 20 größten gehörte."""
    return {s: [(pd.Timestamp(a), pd.Timestamp(b)) for a, b in iv] for s, iv in pack()["meta"]["members"].items()}


class CoinSource:
    name = "coin-pack"

    def __init__(self):
        self.p = pack()

    def load(self, tickers, start, end, progress=None):
        out, a, b = {}, pd.Timestamp(start), pd.Timestamp(end)
        for t in dict.fromkeys(tickers):
            if t in self.p["px"]:
                x, d = self.p["px"][t]
                ix = self.p["cal"][np.asarray(d, "int64")]
                m = np.asarray((ix >= a) & (ix <= b))
                if m.any():
                    out[t] = pd.DataFrame(np.asarray(x[m], float), index=ix[m], columns=list(COLS))
        if progress:
            progress(1.0, f"Prices for {len(out)} coins (Binance archive, {self.p['meta'].get('asof')})")
        return out

    def last_date(self):
        return self.p["cal"][-1]
