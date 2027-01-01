"""Kurspaket für das Universum "Top 20 coins" (btlab/coins.py) → coins.npz + coins.json. Aufruf:
  python tools/make_coin_pack.py crypto_1d.pkl.gz AUSGABEORDNER      (Archiv vom Branch btlab-crypto)"""
import json
import os
import sys

import numpy as np
import pandas as pd

TOP, WIN = 20, 30
# Stablecoins, Gold- und Fiat-Token: keine Coins im Sinn der Strategie
SKIP = {x + "USDT" for x in ("USDC", "BUSD", "TUSD", "USDP", "PAX", "FDUSD", "DAI", "UST", "USTC", "EUR", "GBP", "AUD", "USD1", "USDE", "USDS", "USDSB",
                             "XUSD", "BFUSD", "PAXG", "RLUSD", "EURI", "AEUR", "XAUT", "U")}


def main(src, out):
    al = pd.read_pickle(src, compression="gzip")
    al = {k: v for k, v in al.items() if k not in SKIP and not k.endswith(("UPUSDT", "DOWNUSDT", "BULLUSDT", "BEARUSDT")) and len(v) > 130}
    q = pd.DataFrame({k: v["QuoteVolume"].rolling(WIN).mean() for k, v in al.items()}).sort_index()
    q = q.reindex(pd.date_range(q.index[0], q.index[-1], freq="D"))
    top = q.rank(axis=1, ascending=False, method="first") <= TOP
    cal, mem, xs, ds, syms, a = q.index, {}, [], [], [], 0
    for k in q.columns[top.any()]:
        m = np.r_[False, top[k].to_numpy(), False].astype(int)
        st, en = np.flatnonzero(np.diff(m) == 1), np.flatnonzero(np.diff(m) == -1)
        s = k[:-4] + "-USD"
        mem[s] = [[str(cal[i].date()), str((cal[j - 1] + pd.Timedelta(days=1)).date())] for i, j in zip(st, en)]
        v = al[k].dropna()
        x = np.c_[v[["Open", "High", "Low", "Close"]].to_numpy(float), (v["QuoteVolume"] / v["Close"]).to_numpy(float)]
        x[:, 1], x[:, 2] = x[:, [0, 1, 3]].max(1), x[:, [0, 2, 3]].min(1)
        xs.append(x.astype("float32"))
        ds.append(cal.get_indexer(v.index).astype("int16"))
        syms.append([s, a, len(x)])
        a += len(x)
    os.makedirs(out, exist_ok=True)
    np.savez_compressed(os.path.join(out, "coins.npz"), x=np.vstack(xs), d=np.concatenate(ds))
    with open(os.path.join(out, "coins.json"), "w", encoding="utf-8") as fh:
        json.dump({"asof": str(cal[-1].date()), "top": TOP, "win": WIN, "cal": [int(z) for z in cal.to_numpy("datetime64[D]").astype("int64")],
                   "syms": syms, "members": mem}, fh)
    print(len(syms), "coins", a, "rows")


if __name__ == "__main__":
    main(*sys.argv[1:3])
