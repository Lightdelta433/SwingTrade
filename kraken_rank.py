"""
========================================================================
 KRAKEN-PAPIERKONTO "STRONG / WEAK"  (kraken_rank.py)  —  v1.0
========================================================================
Zweite Krypto-Regel neben Ichimoku (30.12.2026): jeden Tag die 20 meistgehandelten
Coins, für die es ein Kraken-Perpetual gibt, nach der Nähe zum 30-, 60- und 90-Tage-Hoch
ordnen → die 4 stärksten long, die 4 schwächsten short. Jede Auswahl läuft 7 Tage,
jeden Tag wird ein Siebtel erneuert; Hälfte long, Hälfte short, kein Hebel, kein Stop.

Rangliste aus den Binance-Spotkerzen (wie im Test), Kurse und Funding von Kraken. Nur öffentliche
Daten, keine Orders. Jeder fertige Tag (Auswahl, Kurse, Funding) wird in einer Datei festgehalten
(Branch "bot-paper"), damit spätere Delistings die Vergangenheit nicht ändern.
"""
import json
import os
import time

import numpy as np
import pandas as pd

BINANCE = "https://data-api.binance.vision"
TOP, K, HOLD, LOOK, MIN_AGE = 20, 4, 7, (30, 60, 90), 90
COST = 0.0015                           # je Seite, wie die anderen Kraken-Konten (0,10 % Gebühr + 0,05 % Ausführung)
NAMES = {"XBT": "BTC", "XDG": "DOGE"}   # Kraken → Binance
SKIP = {"USDC", "USDT", "FDUSD", "TUSD", "USDP", "DAI", "USD1", "USDE", "RLUSD", "BUSD", "PYUSD", "EUR", "GBP", "AUD", "EURI", "PAXG", "XAUT",
        "WBTC", "WBETH", "BNSOL"}       # Stablecoins, Währungen, Gold, verpackte Coins


def _json(url, **params):
    import requests
    last = ""
    for k in range(4):
        try:
            r = requests.get(url, params=params, timeout=40, headers={"User-Agent": "pulse-paper-bot"})
            if r.status_code == 200:
                return r.json()
            last = f"HTTP {r.status_code}"
            if r.status_code in (403, 404, 451):
                break
        except Exception as ex:
            last = type(ex).__name__
        time.sleep(3 * (k + 1))
    raise RuntimeError(f"Binance did not answer: {last}")


def contracts(get):
    """Handelbare Kraken-Perpetuals {Coin: Kontrakt}."""
    out = {}
    for x in get("/derivatives/api/v3/instruments").get("instruments", []):
        s = str(x.get("symbol", ""))
        if s.startswith("PF_") and s.endswith("USD") and x.get("tradeable", True):
            c = s[3:-3]
            out[NAMES.get(c, c)] = s
    return {c: s for c, s in out.items() if c not in SKIP}


def binance(coins, n=140):
    """Tageskerzen {Coin: DataFrame High, Close, QV}; die laufende Kerze von heute fehlt."""
    from concurrent.futures import ThreadPoolExecutor
    info = _json(BINANCE + "/api/v3/exchangeInfo", permissions="SPOT")
    have = {x["baseAsset"] for x in info["symbols"] if x["quoteAsset"] == "USDT" and x["status"] == "TRADING"}
    today = pd.Timestamp.now(tz="UTC").tz_localize(None).normalize()

    def one(c):
        j = _json(BINANCE + "/api/v3/klines", symbol=c + "USDT", interval="1d", limit=min(1000, n))
        df = pd.DataFrame([[float(x[2]), float(x[4]), float(x[7])] for x in j], columns=["High", "Close", "QV"],
                          index=pd.DatetimeIndex([pd.Timestamp(int(x[0]), unit="ms") for x in j]))
        return c, df[df.index < today]

    with ThreadPoolExecutor(6) as ex:
        return dict(ex.map(one, sorted(set(coins) & have)))


def choose(bars, day):
    """Auswahl zum Schluss von day, nur mit Daten bis day → (long, short), stärkster bzw. schwächster zuerst."""
    day, rows = pd.Timestamp(day), {}
    for c, df in bars.items():
        d = df[df.index <= day]
        if len(d) < MIN_AGE or d.index[-1] != day:
            continue
        rows[c] = [d["QV"].iloc[-30:].sum()] + [d["Close"].iloc[-1] / d["High"].iloc[-n:].max() for n in LOOK]
    t = pd.DataFrame.from_dict(rows, orient="index").sort_index()
    if len(t) < TOP:
        raise RuntimeError(f"Only {len(t)} coins with data on {day.date()}")
    t = t.sort_values(0, ascending=False, kind="stable").head(TOP)
    s = sum(t[i + 1].rank(pct=True) for i in range(len(LOOK))).sort_values(kind="stable")
    return list(s.index[-K:][::-1]), list(s.index[:K])


def advance(state, bars, prices, funds, start, last):
    """Fehlende fertige Tage bis last anhängen. prices(c) / funds(c): Kraken-Schlusskurse / Funding je Tag."""
    days = state.setdefault("days", {})
    for d in pd.date_range(pd.Timestamp(start) - pd.Timedelta(days=1), last):
        key = str(d.date())
        if key in days:
            continue
        old = [days[k] for k in sorted(days) if k < key][-HOLD:]
        known = {c for c in bars if d in prices(c).index}                    # Kontrakt muss an dem Tag schon gehandelt worden sein
        lo, sh = choose({c: bars[c] for c in known}, d)
        held = sorted({c for x in old + [{"L": lo, "S": sh}] for c in x["L"] + x["S"]})
        px, fd = {}, {}
        for c in held:
            p = prices(c)
            px[c] = float(p[d]) if d in p.index else (old[-1]["px"].get(c) if old else None)
            fd[c] = float(funds(c).get(d, 0.0))
        days[key] = {"L": lo, "S": sh, "px": px, "f": fd}
    return state


def weights(days, keys, i):
    """Zielgewichte nach dem Schluss von keys[i]: Mittel der letzten 7 Auswahlen (Anlauf: ein Siebtel je Tag)."""
    w = {}
    for k in keys[max(0, i - HOLD + 1):i + 1]:
        for side, s in (("L", 1.0), ("S", -1.0)):
            for c in days[k][side]:
                w[c] = w.get(c, 0.0) + s * 0.5 / K / HOLD
    return {c: x for c, x in w.items() if abs(x) > 1e-12}


class Book:
    """Der Strong/Weak-Teil eines Kontos. step(d, eq) → Gewinn des Tages, in derselben Einheit wie eq."""

    def __init__(self, state, share=1.0, live=None):
        self.days = dict(state["days"])
        if live:                                                              # laufender Tag, nur zur Anzeige
            self.days.update(live)
        self.keys, self.share = sorted(self.days), share
        self.val, self.pos, self.done, self.paid = {}, {}, [], 0.0

    def step(self, d, eq):
        key = str(pd.Timestamp(d).date())
        if key not in self.days or self.keys.index(key) == 0:
            return 0.0
        i = self.keys.index(key)
        a, b = self.days[self.keys[i - 1]], self.days[key]
        tgt, pnl = weights(self.days, self.keys, i - 1), 0.0
        for c in sorted(set(tgt) | set(self.val)):                            # Umschichtung zum Schluss des Vortags
            new, old = tgt.get(c, 0.0) * self.share * eq, self.val.get(c, 0.0)
            fee = abs(new - old) * COST
            pnl -= fee
            o = self.pos.get(c)
            if o:
                o["pl"] -= fee
                if new == 0 or new * old < 0:
                    self.done.append(self.pos.pop(c))
                    o = None
            if new and not o:
                self.pos[c] = {"side": "Long" if new > 0 else "Short", "since": key, "entry": a["px"][c], "pl": 0.0 if old else -fee}
            self.val[c] = new
        self.val = {c: v for c, v in self.val.items() if v}
        for c, v in self.val.items():
            p0, p1 = a["px"].get(c), b["px"].get(c)
            r = p1 / p0 - 1.0 if p0 and p1 else 0.0
            f = -v * float(b["f"].get(c, 0.0))
            self.val[c] = v * (1.0 + r)
            self.pos[c]["pl"] += v * r + f
            self.pos[c]["last"] = p1
            self.paid += f
            pnl += v * r + f
        return pnl


def read(path):
    if path and os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    return {"days": {}}


def write(state, path):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(state, fh, separators=(",", ":"), sort_keys=True)


def build(kb, start, state, look_back=False):
    """Alles laden → (state, laufender Tag). kb = kraken_bot (get, candles, funding)."""
    con = contracts(kb.get)
    today = pd.Timestamp.now(tz="UTC").tz_localize(None).normalize()
    first = pd.Timestamp(start) - pd.Timedelta(days=1)
    bars = binance(con, int((today - first).days) + 100)
    old = {c: x["px"][c] for k, x in sorted(state["days"].items())[-HOLD:] for c in x["px"]}
    # nur Coins, die für die Top 20 überhaupt in Frage kommen: an mindestens einem Tag unter den 45 größten
    qv = pd.DataFrame({c: b["QV"] for c, b in bars.items()}).rolling(30, min_periods=30).sum()
    big = qv[qv.index >= first - pd.Timedelta(days=1)].rank(axis=1, ascending=False).min() <= 45
    cand = [c for c in bars if big.get(c, False)]
    data, fund = {}, {}

    def kr(c):
        if c not in data:
            try:
                data[c] = kb.candles(con[c], first - pd.Timedelta(days=5))["Close"] if c in con else pd.Series(dtype=float)
            except kb.BotError:
                data[c] = pd.Series(dtype=float)
        return data[c]

    def fu(c):
        if c not in fund:
            fund[c] = kb.funding(con[c], first) if c in con else pd.Series(dtype=float)
        return fund[c]

    use = {}
    for c in cand:                                                            # gleicher Name, anderer Coin? Kurse müssen passen
        k = kr(c)
        both = k.index.intersection(bars[c].index)
        if len(both) and abs(k[both[-1]] / bars[c]["Close"][both[-1]] - 1.0) < 0.05:
            use[c] = bars[c]
        else:
            print(f"left out: {c} (price on Kraken and Binance does not match)")
    last = min(today - pd.Timedelta(days=1), bars["BTC"].index[-1])
    if last >= first:
        advance(state, use, kr, fu, start, last)
    live = None
    if state["days"] and last >= first:
        now = state["days"][str(last.date())]
        held = {c for k in sorted(state["days"])[-HOLD:] for c in state["days"][k]["L"] + state["days"][k]["S"]}
        px = {c: float(kr(c).iloc[-1]) if len(kr(c)) else now["px"].get(c) or old.get(c) for c in held}
        live = {str(today.date()): {"L": [], "S": [], "px": px, "f": {c: float(fu(c).get(today, 0.0)) for c in held}}}
    return state, live
