"""Backtest Lab v3.3 — Strategien aus der eigenen Suche für den Besitzer (Dez. 2026, nur im Lab).

  dip_limit  Rücksetzer in den stärksten Aktien mit Limit-Order: am Abend die Aktien mit der besten 12-Monats-Rendite
             (beste X % aller liquiden Aktien des Tages), hoher ADR, RSI(2) unter X → höchstens so viele Limit-Orders
             X × ATR unter dem Schluss, wie Plätze frei sind (niedrigster RSI zuerst). Verkauf zur Eröffnung nach dem ersten
             Schluss über dem Vortageshoch, spätestens nach N Tagen; Not-Stop k × ATR.
  nq_trend   3x-Nasdaq-ETF: Trendteil (QQQ über SMA200, Größe = Zielvola ÷ (3 × 20-Tage-Vola)) und Dip-Teil (IBS-Band),
             gewichtet = der größere der beiden; dazu wahlweise Dips in S&P 500 / Russell 2000 / Halbleitern mit freiem Geld.
  trend_duo  Cloud breakout und Donchian ATR in einem Konto, je Coin eine Netto-Position: jede Regel führt ihren Anteil.

Alles wird am Schluss von Tag i entschieden und am Tag i + 1 gehandelt. Die Rangliste (dip_limit) kennt nur Daten bis zum
Abend; wer an diesem Abend vor einer Aktie stand, steht in sg["ahead"] — das Konto vergibt damit nur die freien Plätze."""
import numpy as np
import pandas as pd

from . import strategies as stg

KEYS = ("dip_limit", "nq_trend", "trend_duo")
WARM = {"dip_limit": 700, "nq_trend": 700, "trend_duo": 460}
RESUME = ("Bounce", "Flat")
WHY = {"Bounce": "Close above the previous day's high — sold at the next open",
       "Flat": "Target size 0 % — closed at the next open",
       "Trim": "Size down", "AddTo": "Size up"}
POOL_DV = 10.0                      # Mio. $: Vergleichsgruppe der Rangliste (wie der Wachstums-Rang der Trader-Strategien)

NOTES = {
    "dip_limit": "Found in the search of 28 Dec 2026 (daily candles, whole US market). In the evening the scan takes the stocks "
                 "with the best 12-month return that fell hard for a day or two, and places limit orders below the close. The "
                 "edge comes from the limit: buying the same stocks at the next open earns nothing. Orders are never more than "
                 "the free places, so the account can always pay for all of them. A limit counts as filled only when the price "
                 "trades below it. Picked from about 3,700 tested variants; nearly all neighbours earned money too, but 2016 (not used in "
                 "the search) lost 27 %, and stocks that were delisted later are missing. Use Universe 'Whole US market' and 'Position size' = Equal (= 100 % ÷ places).",
    "nq_trend": "Trades a leveraged index ETF, the universe above is ignored. Trend part: QQQ above its 200-day average, size = "
                "target volatility ÷ the ETF's volatility, in steps of 10 %. Dip part: QQQ closes far below its 10-day high near "
                "the day's low → buy, sell after the first close above the previous day's high. The larger of the two sizes "
                "counts. Every size change is an order; the trade log shows a position from its first buy to its last sale. "
                "There is no stop-loss: stops were tested and cost return. Set the sizing model to 'Equal' — the rule sets the "
                "size itself.",
    "trend_duo": "Cloud breakout (Leading Span A / B) and Donchian breakout with ATR regime in one account. Each rule manages its "
                 "own share of the coin; both together are one net position, so it also works at brokers that net positions "
                 "(IBKR futures, Kraken). In the tests the two rules were never long and short in the same coin at once. Use "
                 "Position size → 'Risk-based' (2 % risk, 25 % per position).",
}

ETFS = {"3x": {"QQQ": "TQQQ", "SPY": "UPRO", "IWM": "TNA", "SMH": "SOXL"},
        "2x": {"QQQ": "QLD", "SPY": "SSO", "IWM": "UWM", "SMH": "USD"},
        "1x": {"QQQ": "QQQ", "SPY": "SPY", "IWM": "IWM", "SMH": "SMH"}}
EXTRA = {"off": (), "spy_iwm": (("SPY", "rsi2"), ("IWM", "rsi2")), "smh": (("SMH", "ibs"),),
         "all": (("SMH", "ibs"), ("SPY", "rsi2"), ("IWM", "rsi2"))}


def params(key, p):
    out = {}
    for k_, v in (p or {}).items():
        out[k_] = v if isinstance(v, (str, int)) and not isinstance(v, bool) else float(v)
    if key == "trend_duo":
        d = dict(cloud_params(out), sub="cloud", size=float(out.get("share", 50.0)) / 100.0)
        e = dict(donch_params(out), sub="donch", size=1.0 - float(out.get("share", 50.0)) / 100.0)
        return {"_subs": [d, e], "share": float(out.get("share", 50.0))}
    return out


def cloud_params(p):
    return stg.strat_params("cloud_bo", "", {"tf": "1d", "mode": "any", "min_in": 0, "exit": "far", "stop_line": "near",
                                             "stop_trail": "on", "stop_pct": p.get("stop_pct", 1.5), "conf_n": p.get("conf_n", 1),
                                             "brk_min": p.get("brk_min", 1.5), "macd": p.get("macd", "zero")})


def donch_params(p):
    d = stg.strat_params("donch_atr", "", {"n_entry": p.get("n_entry", 55), "ema_n": p.get("ema_n", 50), "atr_n": 14,
                                           "atr_avg_n": 50, "atr_ratio": p.get("atr_ratio", 0.8), "stop_k": p.get("stop_k", 2.0),
                                           "trail_k": 2.5, "reverse": 1})
    d["trail_ch"] = int(p.get("trail_ch", 20))          # Kanal-Stop statt Schluss − k × ATR
    return d


def make(key, df, sym, P, direction, ctx, i_from=0):
    if key == "dip_limit":
        return DipGen(df, P, direction, sym, ctx)
    if key == "nq_trend":
        return NqGen(df, P, direction, sym, ctx, i_from)
    P = P["_subs"][0] if "_subs" in P else P             # Grafik ohne Teilmodell: Wolke
    return DuoGen(df, "cloud_bo" if P.get("sub") == "cloud" else "donch_atr", P, direction, sym)


class DuoGen(stg.Gen):
    """Eine der beiden Regeln mit ihrem Anteil an der Position des Coins."""

    def at(self, i):
        sg = super().at(i)
        if sg:
            sg["size"] = float(self.P["size"])
            sg["kind"] = str(sg.get("kind") or "").replace(" · CLOUD", "")
        return sg


# ================================================================ dip_limit
def _wilder(a, n):
    return pd.Series(a).ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean().to_numpy(float)


def rsi(c, n):
    d = pd.Series(c).diff()
    up = d.clip(lower=0).ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()
    return (100 - 100 / (1 + up / dn.replace(0, np.nan))).to_numpy(float)


def dip_values(df, P):
    """Tageswerte einer Aktie, alle nur aus Kursen bis zu diesem Schluss."""
    c, h, l = (df[k].to_numpy(float) for k in ("Close", "High", "Low"))
    v = pd.to_numeric(df["Volume"], errors="coerce").fillna(0.0).to_numpy(float)
    n = len(c)
    m = int(P.get("mom_n", 252))
    mom = np.full(n, np.nan)
    if n > m:
        mom[m:] = c[m:] / c[:-m] - 1.0
    roll = (lambda a, k: pd.Series(a).rolling(k, min_periods=k).mean().to_numpy(float))
    with np.errstate(divide="ignore", invalid="ignore"):
        adr = (roll(h / l, 20) - 1.0) * 100.0
    sm = int(P.get("trend_n", 200))
    return {"c": c, "dv": roll(c * v, 20) / 1e6, "adr": adr, "mom": mom, "rsi": rsi(c, int(P.get("rsi_n", 2))),
            "sma": roll(c, sm) if sm > 0 else None}


def dip_mask(x, P):
    m = (x["dv"] >= float(P.get("min_dv", 20.0))) & (x["c"] >= float(P.get("min_px", 5.0))) & \
        (x["adr"] >= float(P.get("min_adr", 4.0))) & (x["rsi"] < float(P.get("rsi_max", 10.0)))
    if x["sma"] is not None:
        m &= x["c"] > x["sma"]
    return m


def dip_ctx(data, have, members, P, progress=None):
    """Rangliste für jeden Abend → {"ord": {Symbol: {Tag: (Platz, (Symbole davor …))}}, "tag", "n"}. Vergleichsgruppe des
    12-Monats-Rangs: Aktien ab 1 $ und 10 Mio. $ Umsatz (Index-Universum: Mitglieder dieses Tages)."""
    D, M, cand = [], [], []
    top = 1.0 - float(P.get("rank_top", 5.0)) / 100.0
    for k, t in enumerate(have):
        if progress and k % 200 == 0:
            progress(k / max(1, len(have)))
        df = data[t]
        if len(df) < 260:
            continue
        x = dip_values(df, P)
        day = df.index.to_numpy("datetime64[D]").astype("int64")
        pool = (x["c"] >= 1.0) & (x["dv"] >= POOL_DV) & np.isfinite(x["mom"])
        if members is not None:
            w = np.zeros(len(day), bool)
            for a, b in members.get(t, ()):
                w |= np.asarray((df.index >= a) if a is not None else np.ones(len(day), bool)) & \
                    np.asarray((df.index < b) if b is not None else np.ones(len(day), bool))
            pool &= w
        i = np.flatnonzero(pool)
        if not len(i):
            continue
        D.append(day[i].astype("int32"))
        M.append(x["mom"][i].astype("float32"))
        j = np.flatnonzero(pool & dip_mask(x, P))
        if len(j):
            cand.append(pd.DataFrame({"d": day[j], "s": k, "m": x["mom"][j].astype("float32"), "r": x["rsi"][j]}))
    out = {"ord": {}, "tag": "dip0", "n": 0}
    if not cand:
        return out
    d, m = np.concatenate(D), np.concatenate(M)
    o = np.lexsort((m, d))
    d, m = d[o], m[o]
    u, st, ct = np.unique(d, return_index=True, return_counts=True)
    kth = st + np.maximum(np.ceil(top * ct - 1e-9).astype(int) - 1, 0)        # Rang ÷ Anzahl ≥ top
    thr = dict(zip(u.tolist(), m[np.minimum(kth, st + ct - 1)].tolist()))
    C = pd.concat(cand, ignore_index=True)
    C = C[C["m"] >= C["d"].map(thr)].sort_values(["d", "r", "s"], kind="stable")
    keep = 2 * int(P.get("slots", 5))
    C["o"] = C.groupby("d").cumcount() + 1
    out["n"] = int(len(C))
    C = C[C["o"] <= keep]
    ord_ = {}
    for dd, g in C.groupby("d", sort=False):
        nm = [have[s] for s in g["s"]]
        for q, t in enumerate(nm):
            ord_.setdefault(t, {})[int(dd)] = (q + 1, tuple(nm[:q]))
    out["ord"] = ord_
    out["tag"] = f"dip{len(C)}-{int(C['d'].sum() % 1000003)}-{int((C['s'] * C['o']).sum() % 1000003)}"
    return out


class DipGen(stg._Base):
    key, can_short, side_short, ichi, overlap = "dip_limit", False, False, None, True

    def __init__(self, df, P, direction="long", sym="", ctx=None):
        self._arrays(df)
        self.P, self.sym, self.side_long = P, sym, direction in ("both", "long")
        x = dip_values(df, P)
        self.r2, self.sm, self.adr_, self.mom = x["rsi"], x["sma"], x["adr"], x["mom"]
        ok = dip_mask(x, P)
        day = df.index.to_numpy("datetime64[D]").astype("int64")
        o = ((ctx or {}).get("dip") or {}).get("ord", {}).get(sym) or {}
        self.sig = {}
        for i in np.flatnonzero(ok):
            z = o.get(int(day[i]))
            if z is not None:
                self.sig[int(i)] = z
        self.k_lim, self.k_stop = float(P.get("lim_atr", 0.75)), float(P.get("stop_atr", 4.0))

    def at(self, i):
        z = self.sig.get(int(i))
        if z is None or not self.side_long:
            return None
        a = self.atr_at(i)
        lim = float(self.c[i] - self.k_lim * a)
        if not lim > 0:
            return None
        out = {"long": True, "stop": None, "tp1": None, "tp2": None, "risk": self.k_stop * a if self.k_stop > 0 else 2.0 * a,
               "nostop": self.k_stop <= 0, "ord": z[0], "ahead": z[1], "kind": f"Dip · order {z[0]}",
               "reason": f"12-month return {self.mom[i] * 100:+.0f} % (top {float(self.P.get('rank_top', 5)):g} %) · RSI(2) {self.r2[i]:.1f} · "
                         f"ADR {self.adr_[i]:.1f} % · place {z[0]} that evening"}
        if self.k_lim > 0:
            out["lim"] = lim
            out["reason"] += f" · limit {lim:.2f} = close {self.c[i]:.2f} − {self.k_lim:g} × ATR"
        return out

    def plan(self, sg, px):
        return float(sg["risk"]), None, None

    def close_exit(self, j, lng, i, sg):
        x = str(self.P.get("exit", "prev_high"))
        if x == "prev_high" and self.c[j] > self.h[j - 1]:
            return "Bounce"
        if x == "sma5" and self.c[j] > self.ma("sma", 5)[j]:
            return "Bounce"
        n = int(self.P.get("max_days", 10))
        return "MaxDays" if n > 0 and j - i >= n else None

    def chart_lines(self):
        return [("dl", f"Limit for the next day (close − {self.k_lim:g} × ATR)", self.c - self.k_lim * self.av, "#4FC3F7")] + \
            ([("dm", f"{int(self.P.get('trend_n', 200))}-day average", self.sm, "#F5B544")] if self.sm is not None else [])


# ================================================================ nq_trend
def nq_symbols(P):
    m = ETFS[str((P or {}).get("etf", "3x"))]
    return [m["QQQ"]] + [m[b] for b, _ in EXTRA.get(str((P or {}).get("extra", "off")), ())]


def nq_under(P):
    return ["QQQ"] + [b for b, _ in EXTRA.get(str((P or {}).get("extra", "off")), ())]


def nq_ctx(data, P):
    fr = {s: data[s] for s in dict.fromkeys(nq_under(P) + nq_symbols(P)) if data.get(s) is not None}
    tag = "nq-" + "-".join(f"{len(d)}:{float(d['Close'].iloc[-1]):.4f}" for d in fr.values())
    return {"nq": fr}, tag


def _state(en, ex):
    out, on = np.zeros(len(en)), False
    for i in range(len(en)):
        if on and ex[i]:
            on = False
        elif not on and en[i]:
            on = True
        out[i] = on
    return out


def _dip(df, rule, P):
    o, h, l, c = (df[k].to_numpy(float) for k in ("Open", "High", "Low", "Close"))
    s = pd.Series(c)
    if rule == "rsi2":                                     # Connors: RSI(2) < 10 im Aufwärtstrend, raus über der 5-Tage-Linie
        m = s.rolling(200, min_periods=200).mean().to_numpy(float)
        return _state((rsi(c, 2) < 10.0) & (c > m), c > s.rolling(5, min_periods=5).mean().to_numpy(float))
    band = pd.Series(h).rolling(int(P.get("dip_hi", 10))).max() - float(P.get("dip_k", 2.5)) * \
        pd.Series(h - l).rolling(int(P.get("dip_rg", 25))).mean()
    with np.errstate(divide="ignore", invalid="ignore"):
        ib = np.where(h > l, (c - l) / np.where(h > l, h - l, 1.0), 0.5)
    hp = np.r_[np.nan, h[:-1]]
    return _state((c < band.to_numpy(float)) & (ib < float(P.get("dip_ibs", 0.3))), c > hp)


def nq_plan(fr, P, end=None):
    """Zielgrößen am Schluss i und gehaltene Stücke nach der Eröffnung i, für jedes Teil (Symbol, "trend" | "dip").
    Ein gemeinsames Konto: alle Teile zusammen höchstens 100 %; Größe ändert sich nur, wenn sich das Ziel ändert."""
    kind = str(P.get("etf", "3x"))
    lev = float(kind[0])
    m = ETFS[kind]
    cut = (lambda d: d if end is None else d[d.index <= end])
    main = cut(fr[m["QQQ"]])
    idx = main.index
    al = (lambda s: s.reindex(s.index.union(idx)).ffill(limit=3).reindex(idx).to_numpy(float))
    q = cut(fr["QQQ"])

    def size(df, tv):
        v = df["Close"].astype(float).pct_change().rolling(int(P.get("vol_n", 20))).std() * 252 ** 0.5
        st_ = float(P.get("step", 10.0)) / 100.0
        w = (tv / 100.0 / (lev * v)).clip(upper=1.0)
        return ((w / st_).round() * st_).clip(upper=1.0)

    c = q["Close"].astype(float)
    n_ = int(P.get("sma_n", 200))
    tr = (size(q, float(P.get("trend_vol", 30.0))) * (c > c.rolling(n_, min_periods=n_).mean())).fillna(0.0)
    if str(P.get("trend", "on")) != "on":
        tr = tr * 0.0
    dp = pd.Series(_dip(q, "ibs", P), index=q.index) * size(q, float(P.get("dip_vol", 45.0))).fillna(0.0) \
        if str(P.get("dip", "on")) == "on" else tr * 0.0
    T = {(m["QQQ"], "trend"): al(tr), (m["QQQ"], "dip"): al((dp - tr).clip(lower=0.0))}
    for b, rule in EXTRA.get(str(P.get("extra", "off")), ()):
        if fr.get(b) is None or fr.get(m[b]) is None:
            continue
        d = cut(fr[b])
        T[(m[b], "dip")] = al(pd.Series(_dip(d, rule, P), index=d.index) * size(d, float(P.get("dip_vol", 45.0))).fillna(0.0))
    keys = list(T)
    W = np.nan_to_num(np.column_stack([T[k] for k in keys]))
    over = np.cumsum(W, axis=1) - 1.0                      # Reihenfolge: Nasdaq zuerst, Zusatz-Dips nur mit freiem Geld
    W = np.where(over > 0, np.maximum(W - np.maximum(over, 0.0), 0.0), W)
    st_ = float(P.get("step", 10.0)) / 100.0
    W = np.round(np.floor(W / st_ + 1e-9) * st_, 6)
    O = np.column_stack([al(cut(fr[k[0]])["Open"].astype(float)) for k in keys])
    C = np.column_stack([al(cut(fr[k[0]])["Close"].astype(float)) for k in keys])
    n = len(idx)
    U, E = np.zeros((n, len(keys))), np.ones(n)
    u, last = np.zeros(len(keys)), np.zeros(len(keys))
    cash = 1.0
    for i in range(1, n):
        o = np.where(np.isfinite(O[i]) & (O[i] > 0), O[i], np.nan)
        ch = np.abs(W[i - 1] - last) > 1e-9
        ch &= np.isfinite(o)
        if ch.any():
            eo = cash + np.nansum(np.where(u > 0, u * np.nan_to_num(o, nan=0.0), 0.0))
            zs = np.flatnonzero(ch)                        # erst verkaufen, dann kaufen — Käufe nur mit vorhandenem Geld
            for z in sorted(zs, key=lambda q_: W[i - 1][q_] * eo - u[q_] * o[q_]):
                nu = min(W[i - 1][z] * eo / o[z], u[z] + max(0.0, cash) / o[z])
                cash -= (nu - u[z]) * o[z]
                u[z] = nu
                last[z] = W[i - 1][z]
        U[i] = u
        E[i] = cash + np.nansum(np.where(u > 0, u * np.nan_to_num(C[i], nan=0.0), 0.0))
    return {"idx": idx, "W": {k: W[:, z] for z, k in enumerate(keys)}, "U": {k: U[:, z] for z, k in enumerate(keys)}, "E": E}


class NqGen(stg._Base):
    key, can_short, side_short, ichi = "nq_trend", False, False, None

    def __init__(self, df, P, direction="long", sym="", ctx=None, i_from=0):
        self._arrays(df)
        self.P, self.sym, self.side_long, self.i_from = P, sym, direction in ("both", "long"), int(i_from or 0)
        fr = (ctx or {}).get("nq") or {}
        self.sub = str(P.get("sub", "trend"))
        pl = nq_plan(fr, P, df.index[-1])
        k = (sym, self.sub)
        z = np.zeros(self.n)
        g = (lambda d: pd.Series(d[k], index=pl["idx"]).reindex(df.index).fillna(0.0).to_numpy(float) if k in d else z)
        self.w, self.u = g(pl["W"]), g(pl["U"])
        self.eqp = pd.Series(pl["E"], index=pl["idx"]).reindex(df.index).ffill().fillna(1.0).to_numpy(float)
        und = {v: b for b, v in ETFS[str(P.get("etf", "3x"))].items()}.get(sym, sym)
        d = fr.get(und)
        self.und, self.uc, self.um = und, None, None
        if d is not None:
            d = d[d.index <= df.index[-1]]
            c, n_ = d["Close"].astype(float), int(P.get("sma_n", 200))
            self.uc = c.reindex(df.index).to_numpy(float)
            self.um = c.rolling(n_, min_periods=n_).mean().reindex(df.index).to_numpy(float)

    def at(self, i):
        if not self.side_long or not self.w[i] > 0 or (i > 0 and self.w[i - 1] > 0 and i != self.i_from):
            return None                                    # i_from: am Beginn des Tests steigt das Konto in die laufende Größe ein
        nm = "Trend" if self.sub == "trend" else "Dip"
        x = f"{self.und} {self.uc[i]:.2f} vs {int(self.P.get('sma_n', 200))}-day average {self.um[i]:.2f}" if self.uc is not None else ""
        return {"long": True, "stop": None, "nostop": True, "tp1": None, "tp2": None, "risk": 2.0 * self.atr_at(i),
                "size": float(self.w[i]), "kind": f"{nm} · {self.und}",
                "reason": f"{nm} part, target size {self.w[i] * 100:.0f} % · {x}"}

    def plan(self, sg, px):
        return float(sg["risk"]), None, None

    def close_exit(self, j, lng, i, sg):
        return "Flat" if not self.w[j] > 0 else None

    def resize(self, j, i):
        """Anteil (an den Stücken des Einstiegs), der zur Eröffnung j verkauft (+) oder gekauft (−) wird."""
        u0 = self.u[i + 1]
        return (self.u[j - 1] - self.u[j]) / u0 if u0 > 0 and j > i + 1 and self.u[j] > 0 else 0.0

    def chart_lines(self):
        return []


def take_orders(trades, slots):
    """dip_limit: welche der möglichen Käufe das Konto wirklich als Order aufgibt. Am Abend sind so viele Plätze frei, wie nach
    den schon beschlossenen Verkäufen (nächste Eröffnung) übrig bleiben; jede Order reserviert einen Platz, gleich ob sie
    gefüllt wird. Reihenfolge = Platz auf der Liste; schon gehaltene Aktien bekommen keine zweite Order."""
    by = {}
    for t in trades:
        by.setdefault(t["_entry_ts"], []).append(t)
    out, open_ = [], {}
    for d in sorted(by):
        for k, t in list(open_.items()):
            if t["_exit_ts"] < d or (t["_exit_ts"] == d and t.get("_planned")):
                del open_[k]
        free = int(slots) - len(open_)
        held = set(open_)
        for t in sorted(by[d], key=lambda x: x["_ord"]):
            if t["ticker"] in held or sum(1 for a in t["_ahead"] if a not in held) >= free:
                continue
            open_[t["ticker"]] = t
            out.append(t)
    return out
