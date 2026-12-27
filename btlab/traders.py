"""Backtest Lab v2.0 — Strategien zweier Trader aus den Video-Notizen des Besitzers, je Trader getrennt (nur im Lab).

  Qullamaggie (qm_…)                                     Martin Luk (ml_…)
  qm_breakout   enge Basis nach starkem Anstieg          ml_pullback   Rücklauf an die steigende 9 / 21 EMA
  qm_ep         Kurslücke auf hohem Volumen (EP)         ml_bounce     Gap nach unten im Aufwärtstrend (Index / Sektor)
  qm_bounce     erste grüne Kerze nach Absturz           ml_parabolic  Klimax weit über der 9-Wochen-EMA
  qm_parabolic  erster Rücksetzer nach Steilanstieg      ml_pullshort  Gap in den Widerstand einer fallenden EMA
  qm_lostmo     Seitwärtsphase verliert den 20-Tage      ml_fakeout    neue Basis nach Klimax verliert die 9 EMA

Ablauf je Aktie und Tag — immer nur mit Daten, die dann bekannt sind:
  1. Scan am Vorabend (Tag e): Preis, Dollar-Volumen, ADR, Trend Intensity, Wachstums-Rang im ganzen Universum
  2. Marktfilter am Vorabend (Nasdaq 10 / 20 Tage) und Setup am Vorabend (Basis, EMA-Lage, Überdehnung …)
  3. Auslöser am Tag i = e + 1: Tageskerzen → Schluss von i, Kauf zur Eröffnung von i + 1; kleinere Kerzen (Parameter
     "tf") → Schluss der ersten passenden Kerze des Tages, Kauf zur Eröffnung der nächsten Kerze
     (4 Stunden: nur zwei Kerzen je Tag, ein Signal der zweiten kauft am nächsten Morgen)
Rang: scan_ctx rechnet je Tag nur die Schwelle "beste X %" über alle Aktien des Universums (Mitgliedschaft an diesem
Tag) aus; sie wird im Lauf gespeichert (pack / unpack), damit der Trade-Chart eine Aktie allein nachrechnen kann.
Zahlen ohne Quelle in den Notizen stehen in den Hilfetexten (config.py) als "suggestion"."""
import base64
import zlib

import numpy as np
import pandas as pd

from . import bases, strategies as stg

QM = ("qm_breakout", "qm_ep", "qm_bounce", "qm_parabolic", "qm_lostmo")
ML = ("ml_pullback", "ml_bounce", "ml_parabolic", "ml_pullshort", "ml_fakeout")
KEYS = QM + ML
SHORT = ("qm_parabolic", "qm_lostmo", "ml_parabolic", "ml_pullshort", "ml_fakeout")
EVENING = ("qm_breakout", "qm_parabolic", "qm_lostmo", "ml_pullback", "ml_pullshort", "ml_fakeout")   # Setup am Vorabend
WARM = 700                                 # Kalendertage vor dem Start (1 Jahr Rückblick + 126 Tage Anstieg)
NY = "America/New_York"
TFS = ("1d", "4h", "1h", "30m", "15m", "5m")
WINS = {"any": (22, 66, 126), "all": (22, 66, 126), "1m": (22,), "3m": (66,), "6m": (126,)}
FORM_OLD = ("any", "one", "triangle", "contract", "flag")      # lockere Definitionen aus v2.3
LVL_TXT = {"top": "the base top", "body": "the top of the candle bodies", "tested": "the tested resistance", "pivot": "the pivot",
           "line": "the formation line"}
FORM_TXT = {"triangle": "triangle", "contract": "contraction", "flag": "flag"}
MIN_RANK = 10                              # weniger Aktien → ein Rang ist bedeutungslos
MA_NAME = {"sma10": "10-day SMA", "sma20": "20-day SMA", "sma50": "50-day SMA", "ema9": "9-day EMA",
           "ema21": "21-day EMA", "ema50": "50-day EMA", "wema9": "9-week EMA"}


def params(key, p):
    out = {}
    for k_, v in (p or {}).items():
        out[k_] = v if isinstance(v, (str, int)) and not isinstance(v, bool) else float(v)
    out["tf"] = out.get("tf") if out.get("tf") in TFS else "1d"
    return out


# ---------------------------------------------------------------- Scan: Rang im Universum + Marktfilter
def market_code(df):
    """Nasdaq (QQQ), Schluss je Tag: 2 = 10-Tage über 20-Tage und beide steigen, 0 = darunter und beide fallen, sonst 1."""
    if df is None or not len(df):
        return None
    c = df["Close"].astype(float)
    a, b = c.rolling(10, min_periods=10).mean(), c.rolling(20, min_periods=20).mean()
    ua, ub = a - a.shift(5), b - b.shift(5)
    s = pd.Series(1.0, index=c.index)
    s[(a > b) & (ua > 0) & (ub > 0)] = 2.0
    s[(a < b) & (ua < 0) & (ub < 0)] = 0.0
    return s.where(ub.notna())


def market_50(*dfs):
    """v3.0: True, wenn alle Indizes (QQQ und SPY; Krypto: Bitcoin) über ihrem 50-Tage-EMA schließen."""
    out = None
    for df in dfs:
        if df is None or not len(df):
            continue
        c = df["Close"].astype(float).dropna()
        ok = (c > c.ewm(span=50, adjust=False).mean()).where(np.arange(len(c)) >= 49).astype(float)
        out = ok if out is None else out.reindex(out.index.union(ok.index)).ffill(limit=5) * ok.reindex(
            out.index.union(ok.index)).ffill(limit=5)
    return out


def growth(c, l, n):
    """Kurswachstum wie in seinem Scan: Schluss ÷ tiefstes Tief der letzten n Tage."""
    return c / pd.Series(l).rolling(n, min_periods=n).min().to_numpy(float)


def _thr_market(data, have, P, n, q, cal):
    """v2.2 (ganzer US-Markt): Rang-Schwelle je Tag unter den Aktien, die an diesem Tag Preis und Dollar-Umsatz des Scans
    erfüllen. Matrix in float32 (Tage × Aktien), damit mehrere tausend Aktien in den Speicher der App passen."""
    m = np.full((len(cal), len(have)), np.nan, "float32")
    days = cal.to_numpy()
    lo, dv = float(P.get("px_min", 0) or 0), float(P.get("dv_min", 0) or 0) * 1e6
    for k, t in enumerate(have):
        df = data[t]
        c = df["Close"].to_numpy(float)
        if len(c) < n:
            continue
        with np.errstate(divide="ignore", invalid="ignore"):
            g = growth(c, df["Low"].to_numpy(float), n)
            ok = (c >= lo) & (Daily.roll(c * df["Volume"].to_numpy(float), 20, "mean") >= dv)
        d = df.index.to_numpy()
        i = np.minimum(np.searchsorted(days, d), len(days) - 1)
        hit = days[i] == d                                               # Tage, die der Index nicht kennt → weg
        m[i[hit], k] = np.where(ok, g, np.nan)[hit]
    cnt = np.isfinite(m).sum(axis=1)
    m.sort(axis=1)                                                       # NaN ans Ende
    pos = q * np.maximum(cnt - 1, 0)
    a = np.floor(pos).astype(int)
    b = np.minimum(a + 1, np.maximum(cnt - 1, 0))
    r = np.arange(len(cal))
    x, y = m[r, a].astype(float), m[r, b].astype(float)
    return pd.Series(np.where(cnt >= MIN_RANK, x + (y - x) * (pos - a), np.nan), index=cal).astype("float32")


def scan_ctx(data, have, members, P, mkt_df, weak=False, liq=False, spy_df=None):
    """→ {"mkt": Series, "thr": {n: Series float32} | None, "tag": str}. thr = Wachstum, ab dem eine Aktie an diesem Tag
    zu den besten (weak: schlechtesten) rank_top % gehört. Nur Schlusskurse bis zu diesem Tag."""
    out = {"mkt": market_code(mkt_df), "mkt50": market_50(mkt_df, spy_df), "thr": None, "tag": "", "weak": weak}
    x = float(P.get("rank_top", 0) or 0)
    if x > 0 and len(have) >= MIN_RANK:
        thr = {}
        for n in WINS.get(str(P.get("rank_win", "any")), WINS["any"]):
            if liq:
                thr[n] = _thr_market(data, have, P, n, x / 100.0 if weak else 1.0 - x / 100.0, mkt_df.index)
                continue
            cols = {}
            for t in have:
                df = data[t]
                g = pd.Series(growth(df["Close"].to_numpy(float), df["Low"].to_numpy(float), n), index=df.index)
                if members is not None:
                    ok = np.zeros(len(g), bool)
                    for a, b in members.get(t, ()):
                        ok |= np.asarray((g.index >= a) if a is not None else np.ones(len(g), bool)) & \
                            np.asarray((g.index < b) if b is not None else np.ones(len(g), bool))
                    g = g.where(ok)
                cols[t] = g
            m = pd.DataFrame(cols).sort_index()
            q = m.quantile(x / 100.0 if weak else 1.0 - x / 100.0, axis=1)
            thr[n] = q.where(m.notna().sum(axis=1) >= MIN_RANK).astype("float32")
        out["thr"] = thr
        v = np.concatenate([np.nan_to_num(s.to_numpy("float32")) for s in thr.values()])
        out["tag"] = f"r{x:g}-{zlib.crc32(v.tobytes()):x}"
    mk = out["mkt"]
    if mk is not None:
        out["tag"] += f"-m{len(mk)}-{int(np.nansum(mk.to_numpy(float)))}"
    return out


def pack(scan, end):
    """Schwellen bis zum Ende der Entwicklungsphase kompakt für run.json (danach bleibt der Hold-out verschlossen)."""
    thr = (scan or {}).get("thr")
    if not thr:
        return None
    df = pd.DataFrame(thr)
    df = df[df.index <= end]
    days = ((df.index - pd.Timestamp("1970-01-01")) // pd.Timedelta(days=1)).to_numpy("int32")
    b = (lambda a: base64.b64encode(zlib.compress(a.tobytes(), 9)).decode("ascii"))
    return {"n": [int(k) for k in df.columns], "days": b(days), "thr": b(df.to_numpy("float32")), "weak": scan["weak"]}


def unpack(d, mkt_df, spy_df=None):
    out = {"mkt": market_code(mkt_df), "mkt50": market_50(mkt_df, spy_df), "thr": None, "tag": "chart", "weak": bool((d or {}).get("weak"))}
    if d:
        r = (lambda s, t: np.frombuffer(zlib.decompress(base64.b64decode(s)), dtype=t))
        idx = pd.Timestamp("1970-01-01") + pd.to_timedelta(r(d["days"], "int32"), unit="D")
        a = r(d["thr"], "float32").reshape(len(idx), len(d["n"]))
        out["thr"] = {int(n): pd.Series(a[:, k], index=pd.DatetimeIndex(idx)) for k, n in enumerate(d["n"])}
    return out


# ---------------------------------------------------------------- kleinere Kerzen
def load_intraday(isrc, tickers, start, end, tf, progress=None):
    """Wie IntradaySource.load; 4 Stunden für Aktien aus 1-Stunden-Kerzen ab 9:30 New York (9:30–13:30, 13:30–16:00)."""
    if tf != "4h":
        return isrc.load(tickers, start, end, tf, progress)
    raw = isrc.load(tickers, start, end, "1h", progress)
    return {t: (_four(df, str(t).endswith("-USD"))) for t, df in raw.items()}


def _four(df, crypto):
    if crypto:
        g = df.index.floor("4h")
    else:
        ny = df.index.tz_localize("UTC").tz_convert(NY)
        mins = ny.hour * 60 + ny.minute
        keep = (mins >= 570) & (mins < 960)
        df, ny, mins = df[keep], ny[keep], mins[keep]
        g = pd.DatetimeIndex((ny.normalize() + pd.to_timedelta(570 + (mins - 570) // 240 * 240, unit="min"))
                             .tz_convert("UTC").tz_localize(None))
    return df.groupby(g).agg({"Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum"})


# ---------------------------------------------------------------- Tageswerte einer Aktie
def _prev(a, k=1):
    return np.r_[np.full(k, np.nan), a[:-k]] if len(a) > k else np.full(len(a), np.nan)


class Daily:
    def __init__(self, df):
        self.idx = df.index
        self.n = len(df)
        self.o, self.h, self.l, self.c = (df[k].to_numpy(float) for k in ("Open", "High", "Low", "Close"))
        self.v = pd.to_numeric(df["Volume"], errors="coerce").fillna(0.0).to_numpy(float)
        self._m = {}
        with np.errstate(divide="ignore", invalid="ignore"):
            self.adr = 100.0 * (self.roll(self.h / self.l, 20, "mean") - 1.0)
        self.dv = self.roll(self.c * self.v, 20, "mean")
        self.av50 = self.roll(self.v, 50, "mean")
        self.ti = 100.0 * self.roll(self.c, 7, "mean") / self.roll(self.c, 65, "mean")

    @staticmethod
    def roll(a, n, how):
        return getattr(pd.Series(a).rolling(int(n), min_periods=int(n)), how)().to_numpy(float)

    def ma(self, k):
        if k not in self._m:
            if k == "wema9":
                self._m[k] = self._weekly(9)
            elif k.startswith("ema"):
                n = int(k[3:])
                self._m[k] = pd.Series(self.c).ewm(span=n, adjust=False, min_periods=n).mean().to_numpy(float)
            else:
                self._m[k] = self.roll(self.c, int(k[3:]), "mean")
        return self._m[k]

    def _weekly(self, n):
        """Wochen-EMA, wie sie an jedem Tag im Chart steht: fertige Wochen + laufende Woche mit dem heutigen Schluss."""
        wk = self.idx.to_period("W").asi8
        a, base, cur, out, seen = 2.0 / (n + 1.0), None, None, np.full(self.n, np.nan), 0
        for i in range(self.n):
            if i and wk[i] != wk[i - 1]:
                base, seen = cur, seen + 1
            cur = self.c[i] if base is None else a * self.c[i] + (1 - a) * base
            if seen >= n:
                out[i] = cur
        return out

    def rising(self, k, days=5):
        m = self.ma(k)
        return m > _prev(m, days)


# ---------------------------------------------------------------- Generator
class TraderGen(stg._Base):
    def __init__(self, df, key, P, direction="both", sym="", ctx=None):
        self._arrays(df)
        self.key, self.P, self.sym = key, P, sym
        self.lng = key not in SHORT
        self.can_short = not self.lng
        self.side_long = self.lng and direction in ("both", "long")
        self.side_short = (not self.lng) and direction in ("both", "short")
        self.ichi = self.sess_last = None
        self.tf = str(P.get("tf", "1d"))
        self.crypto = str(sym).endswith("-USD")
        ctx = ctx or {}
        self.sig, self._sc, self._ic = {}, {}, {}
        if self.tf == "1d":
            self.F = Daily(df)
            self.dk = np.arange(self.n)
            self.ek = self.dk - 1
            self.eod = np.ones(self.n, bool)
            self.nxt_ok = None
        else:
            self._sessions((ctx.get("daily") or {}).get(sym))
        self._masks(ctx.get("scan") or {})
        self._day_daily() if self.tf == "1d" else self._day_intra()
        self._slim()

    def _slim(self):
        """Nach dem Signalbau nur behalten, was Ausstieg, Trichter und Chart brauchen (bis zu 630 Aktien im Speicher)."""
        f = self.F
        self.valid = np.isfinite(f.adr)
        f._m = {}
        self._ic = {}
        if self.tf == "1d":
            f.o, f.h, f.l, f.c, f.v = self.o, self.h, self.l, self.c, self.v
        f.adr = f.adr.astype("float32")
        f.dv = f.ti = None

    # ------------------------------------------------------------------ Sitzungen (kleinere Kerzen)
    def _sessions(self, dfd):
        """dk = Tageszeile des Tages, ek = letzte fertige Tageszeile davor, eod = letzte Kerze der Sitzung.
        Tageskurse werden auf das gekürzt, was mit der letzten Kerze bekannt ist (Lookahead-Test)."""
        ts = pd.DatetimeIndex(self.dates)
        loc = ts if self.crypto else ts.tz_localize("UTC").tz_convert(NY).tz_localize(None)
        self.mins = (loc.hour * 60 + loc.minute).to_numpy(int)
        day = loc.normalize()
        self.op, self.cl = (0, 1440) if self.crypto else (570, 960)
        self.bar = max(1, int(round(stg_sec(self.tf) / 60)))
        rth = (self.mins >= self.op) & (self.mins < self.cl)
        d64 = day.to_numpy("datetime64[D]")
        full = self.mins + self.bar >= self.cl
        self.eod = rth & (full | np.r_[d64[1:] != d64[:-1], False])
        if dfd is None or not len(dfd):
            dfd = pd.DataFrame({k: pd.Series(dtype=float) for k in ("Open", "High", "Low", "Close", "Volume")},
                               index=pd.DatetimeIndex([]))
        lim = day[-1] if self.eod[-1] else day[-1] - pd.Timedelta(days=1)
        self.F = Daily(dfd[dfd.index <= lim])
        di = self.F.idx.to_numpy("datetime64[D]")
        pos = np.searchsorted(di, d64)
        hit = (pos < len(di)) & (np.r_[di, np.datetime64("2262-01-01")][np.minimum(pos, len(di))] == d64)
        self.dk = np.where(hit, pos, -1)
        self.ek = pos - 1
        ks = np.flatnonzero(rth)
        cuts = np.flatnonzero(d64[ks][1:] != d64[ks][:-1]) + 1 if len(ks) else []
        self.groups = [g for g in np.split(ks, cuts) if len(g)] if len(ks) else []

    # ------------------------------------------------------------------ Scan + Markt + Vorfilter am Vorabend
    def _masks(self, scan):
        P, f = self.P, self.F
        g = (lambda k, d=0.0: float(P.get(k, d) or 0.0))
        with np.errstate(divide="ignore", invalid="ignore"):
            m1 = (f.c >= g("px_min")) & (f.dv >= g("dv_min") * 1e6) & (f.adr >= g("adr_min"))
            m2 = m1.copy()
            if g("ti_min") > 0:
                m2 &= f.ti >= g("ti_min")
            thr = scan.get("thr")
            if g("rank_top") > 0 and thr:
                hits = []
                for n in WINS.get(str(P.get("rank_win", "any")), WINS["any"]):
                    if n not in thr:
                        continue
                    t = thr[n].reindex(f.idx).to_numpy(float)
                    gr = growth(f.c, f.l, n)
                    hits.append((gr <= t) if scan.get("weak") else (gr >= t))
                if hits:
                    m2 &= np.logical_and.reduce(hits) if P.get("rank_win") == "all" else np.logical_or.reduce(hits)
            self.half = np.zeros(f.n, bool)
            mode, mk = str(P.get("mkt", "off")), scan.get("mkt")
            m3 = m2.copy()
            if mode == "ema50":                                  # v3.0: SPY und QQQ über dem 50-Tage-EMA
                mk = scan.get("mkt50")
                if mk is not None and len(mk) and f.n:
                    m3 &= mk.reindex(mk.index.union(f.idx)).ffill(limit=5).reindex(f.idx).to_numpy(float) > 0
            elif mode != "off" and mk is not None and len(mk) and f.n:
                code = mk.reindex(mk.index.union(f.idx)).ffill(limit=5).reindex(f.idx).to_numpy(float)
                m3 &= (code >= 2) if mode == "up" else (code >= 1)
                self.half = (mode == "half") & (code == 1)
            pre = m3 & np.asarray(getattr(self, "_pre_" + self.key)(), bool)
        self.steps = [("Price, dollar volume, ADR", m1), ("Growth rank, Trend Intensity", m2), ("Market filter", m3)]
        self.pre = pre

    def _set(self, e):
        """Setup am Vorabend e → dict oder None (zwischengespeichert)."""
        if e not in self._sc:
            fn = getattr(self, "_setup_" + self.key, None)
            self._sc[e] = ({} if fn is None else fn(e)) if (0 <= e < self.F.n and self.pre[e]) else None
        return self._sc[e]

    def funnel(self, d0, d1, member=None):
        """Tage × Aktien je Scan-Stufe im Zeitraum d0 … d1 → Liste (Name, Anzahl)."""
        f = self.F
        w = np.asarray((f.idx >= d0) & (f.idx <= d1))
        if member is not None:
            w &= member
        out = [("Stocks in the universe", int((w & self.valid).sum()))]
        out += [(nm, int((m & w).sum())) for nm, m in self.steps]
        if self.key in EVENING:
            out.append(("Setup ready (watchlist)", sum(1 for e in np.flatnonzero(self.pre & w) if self._set(int(e)) is not None)))
        return out

    def funnel_days(self, member=None):
        """v2.2: wie funnel, aber je Tag → {Name: Zeilen der Tage}; so muss der Generator nicht im Speicher bleiben."""
        w = self.valid if member is None else self.valid & member
        m0 = np.ones(self.F.n, bool) if member is None else member
        out = {"Stocks in the universe": np.flatnonzero(w)}
        out.update({nm: np.flatnonzero(m & m0) for nm, m in self.steps})
        if self.key in EVENING:
            out["Setup ready (watchlist)"] = np.asarray([e for e in np.flatnonzero(self.pre & m0) if self._set(int(e)) is not None], int)
        return out

    def days_needed(self):                                       # vor _slim aufgerufen und danach gespeichert
        if getattr(self, "_days", None) is None:
            self._days = self._days_needed()
        return self._days

    def _days_needed(self):
        """Tage, an denen der Auslöser laut Tageskerze überhaupt möglich war (nur zur Auswahl der Downloads)."""
        with np.errstate(divide="ignore", invalid="ignore"):
            need = np.asarray(getattr(self, "_need_" + self.key)(), bool)
        ks = np.flatnonzero(need[1:] & self.pre[:-1]) + 1
        return [int(i) for i in ks if self._set(int(i) - 1) is not None]

    # ------------------------------------------------------------------ Signale sammeln
    def _confirm(self, j, lvl, cn):
        """v2.6: ab der Ausbruchskerze j auf cn grüne Kerzen warten, die über dem Basis-Hoch schließen. Rote Kerzen darüber zählen
        nicht, brechen aber nichts ab; ein Schluss zurück in der Basis beendet das Warten. → Kerze der letzten Bestätigung oder None."""
        got = 0
        for m in range(j + 1, min(j + max(cn, int(self.P.get("conf_wait", 1) or 1)), self.n - 1) + 1):
            if not self.c[m] > lvl:
                return None
            got += self.c[m] > self.o[m]
            if got >= cn:
                return m
        return None

    def _orders(self):
        """v3.1: Einstieg per Stop-Order über dem Niveau. Die Order steht am Schluss der Kerze b fest (Setup des Vorabends) und gilt für
        die nächste Kerze; mit kleinen Kerzen bis zur ersten, die sie erreicht, höchstens bis zum Ende der Sitzung."""
        k, done = float(self.P.get("trig_adr", 0) or 0), None
        for b in range(self.n):
            if self.tf == "1d":
                e = b
            elif self.mins[b] < self.op or self.mins[b] >= self.cl:
                continue
            else:
                e = int(self.dk[b]) if self.eod[b] else int(self.ek[b])
            if e < 0 or not (e < self.F.n and self.pre[e]):
                continue
            s = self._set(e)
            if s is None:
                continue
            t = s["lvl"] * (1.0 + k * self.F.adr[e] / 100.0)
            if self.tf != "1d" and not self.eod[b]:
                if done == e or self.h[b] >= t:
                    done = e
                    continue
            self._add(b, e, s, ("Breakout", f"Buy stop {t:.2f} above {self._bo_txt(s)[12:]}"), self.l[b], self.h[b], t)

    def _day_daily(self):
        if self.key == "qm_breakout" and str(self.P.get("ent", "close")) == "stop":
            return self._orders()
        for i in self.days_needed():
            s = self._set(i - 1)
            t = getattr(self, "_trig_" + self.key)(i, s)
            cn = int(self.P.get("conf_n", 0) or 0) if t else 0
            if cn > 0:                                           # v2.3: Bestätigung — Signal erst am letzten Bestätigungstag
                j = self._confirm(i, s["lvl"], cn)
                if j is None:
                    continue
                self._add(j, i - 1, s, (t[0], t[1] + f" · confirmed by {cn} green day{'s' if cn > 1 else ''} above the top"),
                          self.l[i:j + 1].min(), self.h[i:j + 1].max())
                if j in self.sig:
                    self.sig[j].update(conf=cn, bk=int(i))       # bk = Ausbruchskerze (Chart)
            elif t:
                self._add(i, i - 1, s, t, self.l[i], self.h[i])

    def _slot_vol(self):
        """v2.5.1: Volumen des Tages bis zu dieser Kerze ÷ Schnitt der letzten 20 Sitzungen bis zur selben Uhrzeit (≥ 10 nötig, sonst
        NaN). Yahoos Stundenkerzen enthalten nur 85–95 % des Tagesvolumens, und morgens wird mehr gehandelt als mittags."""
        out, last = np.full(self.n, np.nan), {}
        for grp in self.groups:
            cv = np.cumsum(self.v[grp])
            if self.mins[grp[0]] != self.op or not cv[-1] > 0:
                continue
            for q, j in enumerate(grp):
                b = last.setdefault(int(self.mins[j]), [])
                if len(b) >= 10:
                    out[j] = cv[q] / max(1e-9, float(np.mean(b)))
                b.append(float(cv[q]))
                if len(b) > 20:
                    b.pop(0)
        return out

    def _day_intra(self):
        if self.key == "qm_breakout" and str(self.P.get("ent", "close")) == "stop":
            return self._orders()
        cn = int(self.P.get("conf_n", 0) or 0) if self.key == "qm_breakout" else 0
        sv = self._slot_vol() if self.key == "qm_breakout" and float(self.P.get("vol_x", 0) or 0) > 0 else None
        for grp in self.groups:
            e = int(self.ek[grp[0]])
            if self.mins[grp[0]] != self.op or e < 0:          # Tag ohne Eröffnungskerze → übersprungen
                continue
            s = self._set(e)
            if s is None:
                continue
            f, o0 = self.F, self.o[grp[0]]
            if not self._open_ok(e, o0):
                continue
            hi, lo = np.maximum.accumulate(self.h[grp]), np.minimum.accumulate(self.l[grp])
            tp = (self.h[grp] + self.l[grp] + self.c[grp]) / 3.0 * self.v[grp]
            cv = np.cumsum(self.v[grp])
            vw = np.cumsum(tp) / np.where(cv > 0, cv, np.nan)
            om = int(self.P.get("or_min", 0) or 0)
            nb = max(1, int(np.ceil(om / self.bar))) if om > 0 else 0
            for q, j in enumerate(grp):
                if q < nb or (self.eod[j] and self.tf != "4h" and cn <= 0):      # Kauf in der nächsten Kerze derselben Sitzung
                    continue                                     # (mit Bestätigung darf sie am nächsten Tag kommen)
                x = {"q": q, "j": int(j), "o0": o0, "hi": hi[q], "lo": lo[q], "vw": vw[q],
                     "orh": hi[nb - 1] if nb else np.nan, "orl": lo[nb - 1] if nb else np.nan,
                     "vx": cv[q] / max(1e-9, (self.mins[j] + self.bar - self.op) / (self.cl - self.op)) / f.av50[e]
                     if f.av50[e] > 0 else np.nan}
                if sv is not None and sv[j] == sv[j]:
                    x["vx"] = float(sv[j])
                t = getattr(self, "_itrig_" + self.key)(int(j), e, s, x)
                if not t:
                    continue
                if cn <= 0:
                    self._add(int(j), e, s, t, lo[q], hi[q])
                    break
                k = self._confirm(int(j), s["lvl"], cn)          # v2.5: Bestätigung auch mit kleinen Kerzen
                if k is not None:
                    self._add(k, e, s, (t[0], t[1] + f" · confirmed by {cn} green candle{'s' if cn > 1 else ''} above the top"),
                              min(lo[q], self.l[j:k + 1].min()), max(hi[q], self.h[j:k + 1].max()))
                    if k in self.sig:
                        self.sig[k].update(conf=cn, bk=int(j))
                    break                                        # sonst: spätere Kerze desselben Tages darf neu ausbrechen

    def _add(self, i, e, s, t, day_lo, day_hi, trig=None):
        P, f, lng = self.P, self.F, self.lng
        px, adr = self.c[i] if trig is None else trig, f.adr[e]
        mode = str(P.get("stop", "day"))
        k = i if self.tf == "1d" else e                          # Tageswerte, die am Signal bekannt sind
        stop, risk = None, float(P.get("stop_k", 1.0)) * adr / 100.0 * px
        if mode == "day":
            stop = float(day_lo if lng else day_hi)
        elif mode == "candle":
            stop = float(self.l[i] if lng else self.h[i])
        elif mode == "base":
            stop = float(s.get("lo", day_lo) if lng else s.get("hi", day_hi))
        tg = str(P.get("tgt_ma", "none"))
        if tg != "none":                                         # Ziel schon erreicht → kein Trade
            m = f.ma(tg)[k]
            if not (m == m and ((px < m) if lng else (px > m))):
                return
        kind, why = t
        self.sig[int(i)] = {"long": lng, "stop": stop, "risk": risk, "adr": float(adr), "lvl": s.get("lvl"), "e": int(e),
                            "size": 0.5 if self.half[e] else 1.0, "kind": kind,
                            "reason": why + self._scan_txt(e) + (" · half size (mixed market)" if self.half[e] else "")}
        if trig is not None:
            self.sig[int(i)]["trig"] = float(trig)

    def _scan_txt(self, e):
        f = self.F
        return (f" · evening scan {f.idx[e].date()}: ADR {f.adr[e]:.1f} %, ${f.dv[e] / 1e6:,.0f}M a day, 3-month growth "
                f"{(growth_at(f, e, 66) - 1) * 100:+.0f} %")

    def at(self, i):
        sg = self.sig.get(int(i))
        if not sg or not (self.side_long if sg["long"] else self.side_short):
            return None
        return dict(sg, tp1=None, tp2=None)

    def plan(self, sg, px):
        sgn = 1.0 if sg["long"] else -1.0
        sd = float(sg["risk"]) if sg["stop"] is None else (px - sg["stop"]) * sgn
        adr = sg["adr"] / 100.0 * px
        if not (sd > 0 and px > 0 and adr > 0):
            return 0.0, None, None
        if sg.get("conf") and not (px - sg["lvl"]) * sgn > 0:    # v2.3: bestätigt, aber Eröffnung wieder in der Basis
            return 0.0, None, None
        k = float(self.P.get("stop_adr", 0) or 0)                # v2.1: Mindestabstand in Tagesspannen
        if k > 0 and sg["stop"] is not None and sd < k * adr:
            sd = k * adr
            sg["stop"] = px - sgn * sd
        k = float(self.P.get("tgt_adr", 0) or 0)
        if k > 0:
            sg["full"] = px + sgn * k * adr
        mx, ch = float(self.P.get("stop_max", 0) or 0), float(self.P.get("chase", 0) or 0)
        if mx > 0 and sd > mx * adr + 1e-12:
            return 0.0, None, None
        if ch > 0 and sg.get("lvl") and (px - sg["lvl"]) * sgn > ch * adr:
            return 0.0, None, None
        return sd, None, None

    # ------------------------------------------------------------------ Geometrie: Hoch → Seitwärtsphase
    def _geom(self, e, bmin, bmax, move_n, move_min, depth_max):
        """p = Tag des Hochs in den letzten bmax Tagen, q = tiefster Tag der move_n Tage davor (Anstieg)."""
        h, l = self.F.h, self.F.l
        lo = e - int(bmax)
        if lo < 1:
            return None
        p = lo + int(np.argmax(h[lo:e + 1]))
        top = float(h[p])
        if str(self.P.get("sweep", "off")) == "on" and p > lo:   # v3.0: Docht über das alte Hoch ohne Schluss darüber = kein neuer Beginn
            c, k = self.F.c, p
            for j in range(p - 1, lo - 1, -1):
                if h[j] >= top - 0.5 * self.F.adr[e] / 100.0 * c[e] and not c[j + 1:e + 1].max() > h[j]:
                    k = j
            p = k
        n = e - p
        if n < int(bmin) or p == lo:                             # Hoch am Rand → Basis länger als erlaubt
            return None
        q0 = max(0, p - int(move_n))
        q = q0 + int(np.argmin(l[q0:p + 1]))
        mv = (h[p] / l[q] - 1.0) * 100.0
        blo = float(np.min(l[p + 1:e + 1]))
        dp = (1.0 - blo / top) * 100.0
        if mv < float(move_min) or dp > float(depth_max):
            return None
        return {"lvl": top, "lo": blo, "hi": top, "p": p, "q": q, "n": n, "move": mv, "depth": dp}

    def _near(self, keys, lim):
        f = self.F
        if not lim > 0:
            return np.ones(f.n, bool)
        d = np.min([np.abs(f.c / f.ma(k) - 1.0) * 100.0 / f.adr for k in keys], axis=0)
        return d <= lim

    def _tight(self, lim):
        f = self.F
        return np.ones(f.n, bool) if not lim > 0 else \
            100.0 * (f.roll(f.h, 5, "max") - f.roll(f.l, 5, "min")) / f.c / f.adr <= lim

    def _open_ok(self, e, o0):
        """Bedingung an die Eröffnung des Tages (Gap) — am Beginn der Sitzung bekannt."""
        P, c = self.P, self.F.c[e]
        if self.key == "qm_ep":
            hh = self._outhi()[e]
            return o0 >= c * (1 + float(P["gap_min"]) / 100.0) and (not hh == hh or o0 > hh)
        if self.key == "ml_bounce":
            return o0 <= c * (1 - float(P["gap_min"]) / 100.0)
        if self.key in ("ml_parabolic", "ml_pullshort") and str(P.get("gap_up", "on")) == "on":
            return o0 > c
        return True

    # ================================================================== Qullamaggie
    # ---- Breakout
    def _pre_qm_breakout(self):
        P = self.P
        ks = ("sma10", "sma20", "sma50") if str(P.get("near_ma")) == "102050" else ("sma10", "sma20")
        ok = self.F.rising("sma20") & self._near(ks, float(P["near_max"])) & self._tight(float(P["tight_max"]))
        if str(P.get("gc", "off")) == "on":                      # v3.0: 50-Tage- über 200-Tage-Durchschnitt
            ok = ok & (self.F.ma("sma50") > self.F.ma("sma200"))
        if str(P.get("tr21", "off")) != "off":                   # v3.1: über dem steigenden 21-Tage-EMA
            ok = ok & (self.F.c > self.F.ma("ema21")) & self.F.rising("ema21")
        k = {"sma": "sma50", "ema": "ema50"}.get(str(P.get("tr50", "off")))
        if k:                                                    # v3.1: 50-Tage-Durchschnitt als Boden (Rest in _base_ok)
            ok = ok & (self.F.c > self.F.ma(k)) & self.F.rising(k)
        return ok

    def _setup_qm_breakout(self, e):
        P = self.P
        s = self._geom(e, P["base_min"], P["base_max"], P["move_n"], P["move_min"], P["depth_max"])
        if s and str(P.get("hl", "off")) == "on":
            b = self.F.l[s["p"] + 1:e + 1]
            k = len(b) // 2
            if not b[k:].min() > b[:k].min():
                return None
        if s and not self._base_ok(e, s):                        # v3.0
            return None
        fm = str(P.get("form", "any"))
        if s and fm not in FORM_OLD:                             # v3.0: echte Formationen aus Swing-Hochs und -Tiefs
            f = self.F
            got, _ = bases.patterns(f.h, f.l, f.c, s["p"], e, f.adr[e] / 100.0 * f.c[e])
            if not (any(k in bases.REAL for k in got) if fm == "real" else fm in got):
                return None
            s["form"] = " / ".join(bases.NAMES[k] for k in got)
        elif s and fm != "any":                                  # v2.3
            got = self._forms(s, e)
            if not (got if fm == "one" else fm in got):
                return None
            s["form"] = " / ".join(FORM_TXT[k] for k in got)
        return s

    def _base_ok(self, e, s):
        """v3.0: Vix Fix, höhere Tiefs, Volumen und Squeeze der Basis; Ausbruchsniveau (s["lvl"]) nach Wahl."""
        P, f, p = self.P, self.F, s["p"]
        w = slice(p + 1, e + 1)
        vf = str(P.get("vixfix", "off"))
        if vf != "off":
            hit = bool(self._ind("vf", lambda: bases.vix_fix(f.l, f.c))[w].any())
            if hit == (vf == "none"):
                return False
        sq = str(P.get("squeeze", "off"))
        if sq == "on" and not self._ind("sq", lambda: bases.squeeze(f.h, f.l, f.c))[max(p + 1, e - 9):e + 1].any():
            return False
        x = float(P.get("dry_x", 0) or 0)
        if x > 0 and not f.v[max(p + 1, e - 4):e + 1].mean() <= x * f.av50[e]:
            return False
        if str(P.get("swing", "off")) == "hl":
            lo = bases.pivots(f.h, f.l, p, e)[1]
            if len(lo) < 2 or not f.l[lo[-1]] > f.l[lo[-2]]:
                return False
        w1 = slice(p + 1, e + 1)                                 # v3.1: Trend, Kontraktion, Divergenz
        if str(P.get("tr21", "off")) == "hold" and not (f.c[w1] >= f.ma("ema21")[w1]).all():
            return False
        k = {"sma": "sma50", "ema": "ema50"}.get(str(P.get("tr50", "off")))
        if k and not (f.c[w1] >= f.ma(k)[w1]).all():
            return False
        x, y = float(P.get("atr_avg", 0) or 0), float(P.get("atr_rng", 0) or 0)
        if x > 0 or y > 0:
            r1, r2 = self._ind("as", lambda: bases.atr_state(f.h, f.l, f.c))
            if (x > 0 and not r1[e] <= x) or (y > 0 and not r2[e] <= y):
                return False
        dv = str(P.get("div", "off"))
        if dv != "off":
            t = bases.divergence(f.h, f.l, f.c, p, e, self._ind("os", lambda: bases.oscillators(f.h, f.l, f.c)), dv,
                                 str(P.get("div_kind", "both")))
            if not t:
                return False
            s["div"] = t
        by = str(P.get("lvl_by", "top"))
        if by != "top":
            v = bases.level(by, f.o, f.h, f.l, f.c, p, e, f.adr[e] / 100.0 * f.c[e])
            if v is None or not f.c[e] <= v:                     # nur der erste Schluss über dem Niveau ist der Ausbruch
                return False
            s["lvl"] = v
        return True

    def _ind(self, k, fn):
        if k not in self._ic:
            self._ic[k] = fn()
        return self._ic[k]

    def _candle_ok(self, j, e, s):
        """v3.0: Ausbruchskerze j (Kerzen der gewählten Größe) — Körper in ATR, Momentum; Formationslinie vorher gebrochen."""
        P, f = self.P, self.F
        x = float(P.get("body_atr", 0) or 0)
        if x > 0 and not self.c[j] - self.o[j] >= x * self.av[j - 1]:
            return False
        x = float(P.get("tr_atr", 0) or 0)                       # v3.1: weite Kerze (True Range), Schluss über dem Band
        if x > 0 and not max(self.h[j], self.c[j - 1]) - min(self.l[j], self.c[j - 1]) >= x * self.av[j - 1]:
            return False
        z = str(P.get("zone", "off"))
        if z != "off":
            zz = self._ind("zn", lambda: bases.zone(self.h, self.l, self.c))
            if not all(bool(zz[k][j]) for k in (("bb", "kc") if z == "both" else (z,))):
                return False
        m = str(P.get("mom", "off"))
        if m != "off":
            mm = self._ind("mm", lambda: bases.momentum(self.h, self.l, self.c))
            if not all(bool(mm[k][j]) for k in (("macd", "rsi60", "wt") if m == "all" else (m,))):
                return False
        if str(P.get("line1", "off")) == "on":
            if "line1" not in s:
                s["line1"] = bases.line_first(f.h, f.l, f.c, s["p"], e, f.adr)
            return s["line1"]
        return True

    def _brk_txt(self, j, s, adr, vx):
        """v3.0: Kennzahlen der Ausbruchskerze für Trade-Liste und Chart."""
        a = self.av[j - 1]
        return (f" · breakout candle {self.dates[j]:%Y-%m-%d}{'' if self.tf == '1d' else self.dates[j].strftime(' %H:%M UTC')}: closes "
                f"{(self.c[j] / s['lvl'] - 1) * 100 / adr:.1f} × ADR above {LVL_TXT[str(self.P.get('lvl_by', 'top'))]}"
                + (f", body {(self.c[j] - self.o[j]) / a:.1f} × ATR" if a > 0 else "") + (f", volume {vx:.1f}×" if vx == vx else ""))

    def _forms(self, s, e):
        """v2.3: Formationen der Basis (Tag nach dem Hoch … e) → Liste aus triangle / contract / flag."""
        f, a, out = self.F, s["p"] + 1, []
        h, l = f.h[a:e + 1], f.l[a:e + 1]
        k = len(h) // 2
        if k < 2:
            return out
        near = s["lvl"] * (1.0 - 0.5 * f.adr[e] / 100.0) if f.adr[e] == f.adr[e] else s["lvl"]
        if h[k:].max() - l[k:].min() <= 0.7 * (h[:k].max() - l[:k].min()):
            out.append("contract")
            if l[k:].min() > l[:k].min() and int((h >= near).sum()) >= 2:
                out.append("triangle")                           # v2.5: ein Dreieck muss auch enger werden
        if s["lvl"] - s["lo"] <= (s["lvl"] - f.l[s["q"]]) / 3.0:
            out.append("flag")
        return out

    def _solid(self, o, h, l, c, prev, lvl, adr):
        """v2.3: Filter gegen Fehlausbrüche an der Ausbruchskerze (alles an ihrem Schluss bekannt)."""
        P = self.P
        if str(P.get("green", "off")) == "on" and not (c > o and c > prev):
            return False
        x = float(P.get("bo_pos", 0) or 0)
        if x > 0 and not (h > l and (c - l) / (h - l) >= x):
            return False
        x = float(P.get("brk_adr", 0) or 0)
        return not (x > 0 and not c >= lvl * (1.0 + x * adr / 100.0))

    def _need_qm_breakout(self):
        return self.F.h > (_prev(self.F.h) if str(self.P.get("lvl_by", "top")) == "top" else _prev(self.F.c))

    def _bo_txt(self, s):
        nm = LVL_TXT[str(self.P.get("lvl_by", "top"))]
        return (f"close above {nm} {s['lvl']:.2f} (+{s['move']:.0f} % before, {s['n']} days sideways, "
                f"{s['depth']:.0f} % deep{', ' + s['form'] if s.get('form') else ''}{', ' + s['div'] if s.get('div') else ''})")

    def _trig_qm_breakout(self, i, s):
        f, P = self.F, self.P
        if not f.c[i] > s["lvl"]:
            return None
        av = f.av50[i - 1] if str(P.get("vol_n", "50")) == "50" else self._ind("v20", lambda: f.roll(f.v, 20, "mean"))[i - 1]
        if float(P["vol_x"]) > 0 and not f.v[i] >= float(P["vol_x"]) * av:
            return None
        if float(P["rng_adr"]) > 0 and not (f.h[i] / f.l[i] - 1) * 100 >= float(P["rng_adr"]) * f.adr[i - 1]:
            return None
        if not self._solid(f.o[i], f.h[i], f.l[i], f.c[i], f.c[i - 1], s["lvl"], f.adr[i - 1]) or not self._candle_ok(i, i - 1, s):
            return None
        vx = f.v[i] / av if av > 0 else np.nan
        return "Breakout", "Daily " + self._bo_txt(s) + self._brk_txt(i, s, f.adr[i - 1], vx)

    def _itrig_qm_breakout(self, j, e, s, x):
        f, P = self.F, self.P
        if not self.c[j] > s["lvl"] or (x["orh"] == x["orh"] and not self.c[j] > x["orh"]):
            return None
        if float(P["vol_x"]) > 0 and not x["vx"] >= float(P["vol_x"]):
            return None
        if float(P["rng_adr"]) > 0 and not (x["hi"] / x["lo"] - 1) * 100 >= float(P["rng_adr"]) * f.adr[e]:
            return None
        if not self._solid(self.o[j], self.h[j], self.l[j], self.c[j], self.c[j - 1], s["lvl"], f.adr[e]) or not self._candle_ok(j, e, s):
            return None
        return "Breakout", f"{stg.TF_NAME[self.tf].capitalize()} " + self._bo_txt(s) + self._brk_txt(j, s, f.adr[e], x["vx"])

    # ---- Kurslücke (EP)
    def _outhi(self):
        n = int(self.P.get("out_n", 0) or 0)
        return self.F.roll(self.F.h, n, "max") if n > 0 else np.full(self.F.n, np.nan)

    def _gapup(self):
        f = self.F
        return f.o / _prev(f.c) - 1.0 >= float(self.P["gap_min"]) / 100.0

    def _pre_qm_ep(self):
        f, P = self.F, self.P
        ok = np.ones(f.n, bool)
        if float(P["prior_max"]) > 0:
            ok &= (growth(f.c, f.l, 126) - 1) * 100 <= float(P["prior_max"])
        if int(P["gap_prior"]) > 0:
            k = pd.Series(self._gapup().astype(float)).rolling(252, min_periods=1).sum().to_numpy(float)
            ok &= k < int(P["gap_prior"])
        return ok

    def _need_qm_ep(self):
        hh = _prev(self._outhi())
        return self._gapup() & (np.isnan(hh) | (self.F.o > hh))

    def _trig_qm_ep(self, i, s):
        f, P = self.F, self.P
        rg = f.h[i] - f.l[i]
        if float(P["vol_x"]) > 0 and not f.v[i] >= float(P["vol_x"]) * f.av50[i - 1]:
            return None
        if not (rg > 0 and (f.c[i] - f.l[i]) / rg >= float(P["close_pos"])):
            return None
        return "Earnings gap (EP)", self._ep_txt(f.o[i], i - 1, f.v[i] / f.av50[i - 1] if f.av50[i - 1] > 0 else 0.0)

    def _ep_txt(self, o0, e, vx):
        return f"Gap {(o0 / self.F.c[e] - 1) * 100:+.1f} % on {vx:.1f}× the average volume"

    def _itrig_qm_ep(self, j, e, s, x):
        if x["orh"] == x["orh"] and not self.c[j] > x["orh"]:
            return None
        if float(self.P["vol_x"]) > 0 and not x["vx"] >= float(self.P["vol_x"]):
            return None
        return "Earnings gap (EP)", self._ep_txt(x["o0"], e, x["vx"]) + f", close above the opening range {x['orh']:.2f}"

    # ---- Absturz-Erholung
    def _pre_qm_bounce(self):
        return self.F.c < self.F.o                               # Vortag noch rot → "erste grüne Kerze"

    def _drop(self, e, low):
        n = int(self.P["drop_n"])
        hi = float(np.max(self.F.h[max(0, e - n + 1):e + 1]))
        return (1.0 - min(low, self.F.l[e]) / hi) * 100.0

    def _need_qm_bounce(self):
        f = self.F
        hi = _prev(f.roll(f.h, int(self.P["drop_n"]), "max"))
        return (1.0 - np.minimum(f.l, _prev(f.l)) / hi) * 100.0 >= float(self.P["drop_min"])

    def _trig_qm_bounce(self, i, s):
        f = self.F
        d = self._drop(i - 1, f.l[i])
        if not (f.c[i] > f.o[i] and d >= float(self.P["drop_min"])):
            return None
        return "Washout bounce", f"First green day after −{d:.0f} % within {int(self.P['drop_n'])} days"

    def _itrig_qm_bounce(self, j, e, s, x):
        d = self._drop(e, x["lo"])
        if not (self.c[j] > self.o[j] and d >= float(self.P["drop_min"])):
            return None
        return "Washout bounce", f"First green {stg.TF_NAME[self.tf]} candle after −{d:.0f} %"

    # ---- parabolischer Short
    def _pre_qm_parabolic(self):
        f, P = self.F, self.P
        up = f.c > _prev(f.c)
        ok = (growth(f.c, f.l, int(P["run_n"])) - 1) * 100 >= float(P["run_min"])
        for k in range(int(P["up_days"])):
            ok &= np.r_[np.zeros(k, bool), up[:f.n - k]] if k else up
        return ok

    def _setup_qm_parabolic(self, e):
        n = int(self.P["run_n"])
        return {"hi": float(np.max(self.F.h[max(0, e - n + 1):e + 1])), "run": (growth_at(self.F, e, n) - 1) * 100}

    def _need_qm_parabolic(self):
        return self.F.l < self.F.o

    def _trig_qm_parabolic(self, i, s):
        f = self.F
        if not (f.c[i] < f.c[i - 1] and f.c[i] < f.o[i]):
            return None
        return "Parabolic short", (f"First red day after +{s['run']:.0f} % in {int(self.P['run_n'])} days and at least "
                                   f"{int(self.P['up_days'])} higher closes in a row")

    def _itrig_qm_parabolic(self, j, e, s, x):
        if not self.c[j] < x["orl"]:
            return None
        return "Parabolic short", f"Break of the opening-range low {x['orl']:.2f} after +{s['run']:.0f} % in " \
                                  f"{int(self.P['run_n'])} days"

    # ---- Momentum verloren
    def _pre_qm_lostmo(self):
        return self.F.rising("sma20") & (self.F.c >= self.F.ma("sma20"))

    def _setup_qm_lostmo(self, e):
        P = self.P
        return self._geom(e, P["base_min"], P["base_max"], P["move_n"], P["move_min"], P["depth_max"])

    def _need_qm_lostmo(self):
        return self.F.l < np.fmax(self.F.ma("sma20"), _prev(self.F.ma("sma20")))

    def _lm_txt(self, s, m):
        return f"loses the rising 20-day average {m:.2f} after +{s['move']:.0f} % and {s['n']} days sideways"

    def _trig_qm_lostmo(self, i, s):
        m = self.F.ma("sma20")[i]
        return ("Lost momentum", "Close " + self._lm_txt(s, m)) if self.F.c[i] < m else None

    def _itrig_qm_lostmo(self, j, e, s, x):
        m = self.F.ma("sma20")[e]
        return ("Lost momentum", "Candle " + self._lm_txt(s, m)) if self.c[j] < m else None

    # ================================================================== Martin Luk
    # ---- Pullback long
    def _pull_keys(self):
        k = str(self.P.get("pull_ma", "any"))
        return ("ema9", "ema21") if k == "any" else (k,)

    def _pre_ml_pullback(self):
        f, P = self.F, self.P
        a, b, d = f.ma("ema9"), f.ma("ema21"), f.ma("ema50")
        ok = (a > b) & (b > d) & f.rising("ema21")
        if float(P["clu_max"]) > 0:
            ok &= 100.0 * (np.maximum(np.maximum(a, b), d) - np.minimum(np.minimum(a, b), d)) / f.c / f.adr \
                <= float(P["clu_max"])
        if float(P["lb_max"]) > 0:                               # große Basis: Spanne des Jahres vor den letzten 20 Tagen
            hh, ll = _prev(f.roll(f.h, 250, "max"), 20), _prev(f.roll(f.l, 250, "min"), 20)
            ok &= (hh / ll - 1.0) * 100.0 <= float(P["lb_max"])
        return ok & np.logical_or.reduce([f.c > f.ma(k) for k in self._pull_keys()])

    def _need_ml_pullback(self):
        f = self.F
        return np.logical_or.reduce([(f.l < np.fmax(f.ma(k), _prev(f.ma(k)))) & (f.h > np.fmin(f.ma(k), _prev(f.ma(k))))
                                     for k in self._pull_keys()])

    def _trig_ml_pullback(self, i, s):
        f = self.F
        for k in self._pull_keys():
            m = f.ma(k)[i]
            if f.c[i - 1] > f.ma(k)[i - 1] and f.l[i] < m < f.c[i]:
                return f"Pullback to the {k[3:]} EMA", f"Undercut and reclaim of the rising {MA_NAME[k]} {m:.2f}"
        return None

    def _itrig_ml_pullback(self, j, e, s, x):
        f = self.F
        if x["q"] < 1 or not self.c[j] > self.h[j - 1]:          # Ausbruch über die vorige Kerze
            return None
        for k in self._pull_keys():
            m = f.ma(k)[e]
            if f.c[e] > m and x["lo"] < m < self.c[j]:
                return (f"Pullback to the {k[3:]} EMA",
                        f"Undercut and reclaim of the rising {MA_NAME[k]} {m:.2f}, {stg.TF_NAME[self.tf]} breakout")
        return None

    # ---- Bounce nach Gap nach unten
    def _pre_ml_bounce(self):
        n = int(self.P["trend_n"])
        return self.F.c > self.F.roll(self.F.c, n, "mean") if n > 0 else np.ones(self.F.n, bool)

    def _need_ml_bounce(self):
        f = self.F
        return f.o / _prev(f.c) - 1.0 <= -float(self.P["gap_min"]) / 100.0

    def _trig_ml_bounce(self, i, s):
        f = self.F
        if not f.c[i] > f.o[i] or (str(self.P["reclaim"]) == "on" and not f.c[i] > f.l[i - 1]):
            return None
        return "Gap-down bounce", f"Gap {(f.o[i] / f.c[i - 1] - 1) * 100:+.1f} % and a close above the open"

    def _itrig_ml_bounce(self, j, e, s, x):
        if x["q"] < 1 or not self.c[j] > self.h[j - 1] or \
                (str(self.P["reclaim"]) == "on" and not self.c[j] > self.F.l[e]):
            return None
        return "Gap-down bounce", (f"Gap {(x['o0'] / self.F.c[e] - 1) * 100:+.1f} %, {stg.TF_NAME[self.tf]} candle closes above "
                                   "the high of the candle before")

    # ---- Klimax-Short
    def _pre_ml_parabolic(self):
        n = int(self.P["trend_n"])
        return self.F.c > self.F.roll(self.F.c, n, "mean") if n > 0 else np.ones(self.F.n, bool)

    def _ext(self, hi, e):
        m = self.F.ma("wema9")[e]
        return (hi / m - 1.0) * 100.0 / self.F.adr[e] if m == m and self.F.adr[e] > 0 else 0.0

    def _need_ml_parabolic(self):
        f = self.F
        ok = (f.h / _prev(f.ma("wema9")) - 1.0) * 100.0 / _prev(f.adr) >= float(self.P["ext_min"])
        return ok & (f.o > _prev(f.c)) if str(self.P.get("gap_up", "on")) == "on" else ok

    def _trig_ml_parabolic(self, i, s):
        f = self.F
        if not (f.c[i] < f.o[i] and (str(self.P.get("gap_up", "on")) == "on" or f.c[i] < f.c[i - 1])):
            return None
        return "Climax short", f"High {self._ext(f.h[i], i - 1):.1f} × ADR above the 9-week EMA, day closes below its open"

    def _itrig_ml_parabolic(self, j, e, s, x):
        x_ = self._ext(x["hi"], e)
        if x["q"] < 1 or x_ < float(self.P["ext_min"]) or not (self.c[j] < x["vw"] and self.c[j] < self.l[j - 1]):
            return None
        return "Climax short", f"{x_:.1f} × ADR above the 9-week EMA, close below the VWAP {x['vw']:.2f} and the candle before"

    # ---- Pullback short
    def _pre_ml_pullshort(self):
        f = self.F
        return (f.c < f.ma("ema50")) & (f.ma("ema9") < f.ma("ema21")) & (f.ma("ema9") < _prev(f.ma("ema9"), 5))

    def _need_ml_pullshort(self):
        f = self.F
        ok = f.h >= _prev(f.ma(str(self.P["res_ma"])))
        return ok & (f.o > _prev(f.c)) if str(self.P.get("gap_up", "on")) == "on" else ok

    def _trig_ml_pullshort(self, i, s):
        f, k = self.F, str(self.P["res_ma"])
        m = f.ma(k)[i - 1]
        if not (f.c[i] < m and f.c[i] < f.o[i]):
            return None
        return "Pullback short", f"Rally into the {MA_NAME[k]} {m:.2f} rejected, close below it and below the open"

    def _itrig_ml_pullshort(self, j, e, s, x):
        k = str(self.P["res_ma"])
        m = self.F.ma(k)[e]
        if not (x["hi"] >= m and self.c[j] < m and self.c[j] < x["orl"]):
            return None
        return "Pullback short", f"Rally into the {MA_NAME[k]} {m:.2f} rejected, break of the opening-range low {x['orl']:.2f}"

    # ---- Fakeout-Short
    def _pre_ml_fakeout(self):
        f = self.F
        return (f.c >= f.ma("ema9")) & (f.c > f.ma("ema21")) & (f.c > f.ma("ema50"))

    def _setup_ml_fakeout(self, e):
        """Hoch der letzten 252 Tage (mind. 10 Tage her), davor +run_min %, danach −drop_min %, jetzt wieder nahe am Hoch."""
        f, P = self.F, self.P
        a = max(0, e - 251)
        if e - 10 <= a:
            return None
        p = a + int(np.argmax(f.h[a:e - 9]))
        q0 = max(0, p - 126)
        run = (f.h[p] / np.min(f.l[q0:p + 1]) - 1.0) * 100.0
        lo = float(np.min(f.l[p:e + 1]))
        drop, rec = (1.0 - lo / f.h[p]) * 100.0, float(np.max(f.h[e - 9:e + 1]))
        if run < float(P["run_min"]) or drop < float(P["drop_min"]) or rec < f.h[p] * (1 - float(P["near_pk"]) / 100.0):
            return None
        return {"hi": rec, "p": p, "run": run, "drop": drop, "pk": float(f.h[p])}

    def _need_ml_fakeout(self):
        return self.F.l < np.fmax(self.F.ma("ema9"), _prev(self.F.ma("ema9")))

    def _fk_txt(self, s, m):
        return (f"loses the 9-day EMA {m:.2f}; earlier +{s['run']:.0f} % run to {s['pk']:.2f}, then −{s['drop']:.0f} % and back "
                "near the high")

    def _trig_ml_fakeout(self, i, s):
        m = self.F.ma("ema9")[i]
        return ("Fakeout short", "Close " + self._fk_txt(s, m)) if self.F.c[i] < m else None

    def _itrig_ml_fakeout(self, j, e, s, x):
        m = self.F.ma("ema9")[e]
        return ("Fakeout short", "Candle " + self._fk_txt(s, m)) if self.c[j] < m else None

    # ------------------------------------------------------------------ Ausstiege (Entscheidung am Schluss j)
    def _held(self, j, i):
        """Handelstage seit dem Einstieg (Einstiegstag = 1)."""
        a, b = self.dk[min(i + 1, self.n - 1)], self.dk[j]
        return int(b - a) + 1 if a >= 0 and b >= 0 else 0

    def close_exit(self, j, lng, i, sg):
        if not self.eod[j] or self.dk[j] < 0:                    # Tagesregeln nur am Ende der Sitzung
            return None
        f, k, P = self.F, int(self.dk[j]), self.P
        if k >= f.n:
            return None
        md = int(P.get("max_days", 0) or 0)
        if md > 0 and self._held(j, i) >= md:
            return "MaxDays"
        tr, tg, c = str(P.get("x_ma", "none")), str(P.get("tgt_ma", "none")), f.c[k]
        fn = max(int(P.get("fake_n", 0) or 0), 0 if sg.get("trig") is None else 1)      # v3.1: Stop-Order nur mit Schluss darüber
        if fn > 0 and sg.get("lvl") and self._held(j, i) <= fn and ((c < sg["lvl"]) if lng else (c > sg["lvl"])):
            return "Fakeout"                                     # v2.3: zurück in der Basis
        if lng and str(P.get("top", "off")) != "off":
            nm = self._topped(k, i, sg)                          # v2.4: Topbildung
            if nm:
                return nm
        if tr != "none":
            m = f.ma(tr)[k]
            if m == m:
                out = c < m if lng else c > m
                if not out:
                    sg["_arm"] = True                            # erst scharf, wenn der Kurs einmal auf der richtigen Seite war
                elif sg.get("_arm") or self._armed(i, tr, lng):
                    return "Rule"
        if tg != "none":
            m = f.ma(tg)[k]
            if m == m and ((c >= m) if lng else (c <= m)):
                return "Rule"
        return None

    def _topped(self, k, i, sg):
        """v2.4: Topbildung seit dem Einstieg, bis zum Schluss von Tag k: N Tage am selben Niveau oder
        Schwung-Tops. Schwünge aus Hoch / Tief: ein Schwung dreht, wenn der
        Kurs top_sw × ADR dagegen läuft (rote Kerze: erst Hoch, dann Tief; grüne umgekehrt). → Name der Formation oder None.
        Zustand in sg (je Trade neu): dir, ext = laufendes Extrem, hi / lo = fertige Schwunghochs / -tiefs."""
        f, a = self.F, int(self.dk[min(i + 1, self.n - 1)])
        if a < 0 or k < a:
            return None
        px = float(self.o[min(i + 1, self.n - 1)])
        u = sg["adr"] / 100.0 * px                               # 1 ADR in Kurspunkten
        sw = float(self.P.get("top_sw", 0.75) or 0.75) * u       # Schwunggröße
        z = sg.get("_zz")
        if z is None or z["a"] != a or z["k"] >= k:              # neuer Durchlauf desselben Signals: von vorn
            z = sg["_zz"] = {"a": a, "k": a - 1, "dir": 1, "ext": -np.inf, "hi": [], "lo": []}
        for d in range(z["k"] + 1, k + 1):
            for up in ((True, False) if f.c[d] < f.o[d] else (False, True)):
                x = float(f.h[d] if up else f.l[d])
                if z["dir"] > 0:
                    if up:
                        z["ext"] = max(z["ext"], x)
                    elif z["ext"] - x >= sw:
                        z["hi"].append(z["ext"])
                        z["dir"], z["ext"] = -1, x
                elif not up:
                    z["ext"] = min(z["ext"], x)
                elif x - z["ext"] >= sw:
                    z["lo"].append(z["ext"])
                    z["dir"], z["ext"] = 1, x
            z["k"] = d
        want, neck_on = str(self.P.get("top")), str(self.P.get("top_sig")) == "neck"
        if want in ("level", "any"):                             # an N Tagen am selben Niveau abgeprallt
            h = f.h[a:k + 1]
            top = float(h.max())
            t = np.flatnonzero(h >= top - 0.5 * u)
            if len(t) >= int(self.P.get("top_days", 3) or 3) and top - px >= float(self.P.get("top_adr", 0) or 0) * u:
                ref = float(f.l[a + t[0]:k].min()) if k > a + t[0] else -np.inf
                if (f.c[k] < ref) if neck_on else (f.c[k] < f.o[k]):
                    return "LevelTop"
            if want == "level":
                return None
        hi, lo = z["hi"], z["lo"]
        if z["dir"] > 0 or len(hi) < 2 or max(hi[-3:]) - px < float(self.P.get("top_adr", 0) or 0) * u:
            return None                                          # letztes Hoch noch nicht bestätigt / kein Anstieg davor
        nm = None
        neck = lo[len(hi) - 2]                                   # Tief zwischen den letzten beiden Hochs
        if want in ("double", "any") and abs(hi[-1] - hi[-2]) <= 0.5 * u and hi[-1] <= max(hi) and hi[-2] >= max(hi) - 0.5 * u:
            nm = "TripleTop" if len(hi) > 2 and abs(hi[-3] - hi[-2]) <= 0.5 * u else "DoubleTop"
        elif want in ("hs", "any") and len(hi) > 2 and hi[-2] >= max(hi) and min(hi[-2] - hi[-1], hi[-2] - hi[-3]) > 0.5 * u \
                and abs(hi[-1] - hi[-3]) <= u:
            nm = "HeadShoulders"
        if nm is None:
            return None
        ok = f.c[k] < neck if neck_on else f.c[k] < f.o[k]
        return nm if ok else None

    def _armed(self, i, tr, lng):
        k = int(self.dk[i]) if self.tf == "1d" else int(self.ek[i])
        m = self.F.ma(tr)[k] if k >= 0 else np.nan
        return m == m and ((self.F.c[k] > m) if lng else (self.F.c[k] < m))

    def part_exit(self, j, lng, i, sg, entry, sd):
        """→ Anteil, der zur nächsten Eröffnung verkauft wird (einmal je Trade), sonst None."""
        P, sgn = self.P, 1.0 if lng else -1.0
        mode = str(P.get("part", "off"))
        if mode == "off":
            return None
        ok = False
        if mode == "r":
            ok = (self.c[j] - entry) * sgn >= float(P["part_r"]) * sd
        elif mode == "adr":                                      # v2.1
            ok = (self.c[j] - entry) * sgn >= float(P.get("part_adr", 3.0)) * sg["adr"] / 100.0 * entry
        elif self.eod[j] and 0 <= self.dk[j] < self.F.n:
            if mode == "days":
                ok = self._held(j, i) >= int(P["part_n"]) and (self.c[j] - entry) * sgn > 0
            else:
                m = self.F.ma(str(P["part_ma"]))[int(self.dk[j])]
                ok = m == m and ((self.F.c[self.dk[j]] >= m) if lng else (self.F.c[self.dk[j]] <= m))
        return float(P["part_pct"]) / 100.0 if ok else None

    # ------------------------------------------------------------------ Trade-Chart
    def chart_lines(self):
        """[(id, name, Werte je Kerze, Farbe)] — Durchschnitte, die diese Strategie benutzt (auf kleineren Kerzen: der Wert
        des Vorabends)."""
        want = {"qm_breakout": ["sma10", "sma20"], "qm_ep": [], "qm_bounce": [], "qm_parabolic": [], "qm_lostmo": ["sma20"],
                "ml_pullback": ["ema9", "ema21", "ema50"], "ml_bounce": [], "ml_parabolic": ["wema9"],
                "ml_pullshort": ["ema9", "ema50"], "ml_fakeout": ["ema9", "ema21", "ema50"]}[self.key]
        P = self.P
        for k in (str(P.get(x, "none")) for x in ("x_ma", "tgt_ma", "res_ma")):
            if k != "none" and k not in want:
                want.append(k)
        if str(P.get("part", "off")) == "ma" and str(P.get("part_ma")) not in want:
            want.append(str(P.get("part_ma")))
        if str(P.get("near_ma")) == "102050" and "sma50" not in want:
            want.append("sma50")
        col = {"sma10": "#4FC3F7", "sma20": "#F5B544", "sma50": "#FF8A65", "ema9": "#4FC3F7", "ema21": "#F5B544",
               "ema50": "#FF8A65", "wema9": "#A78BFA"}
        out = []
        for k in want:
            m = self.F.ma(k)
            if self.tf != "1d":
                m = np.where(self.ek >= 0, np.r_[m, np.nan][np.minimum(np.maximum(self.ek, 0), len(m))], np.nan)
            out.append((k, MA_NAME[k], m, col[k]))
        return out

    def chart_base(self, i):
        """Basis / Anstieg des Signals i als Kerzenindizes → (q, p, e, tief, hoch, Kurs bei q) oder None. v2.1: auch auf
        kleineren Kerzen (q / p = erste Kerze des Tages; q = None, wenn der Anstieg vor der ersten Kerze liegt)."""
        if self.key not in ("qm_breakout", "qm_lostmo"):
            return None
        e = (self.sig.get(int(i)) or {}).get("e", i - 1 if self.tf == "1d" else int(self.ek[i]))     # v2.3: mit Bestätigung früher
        s = self._set(int(e))
        if not s:
            return None
        if self.tf == "1d":
            return s["q"], s["p"], int(e), s["lo"], s["hi"], float(self.l[s["q"]])
        first = (lambda k: int(np.searchsorted(self.dk, k)) if (self.dk == k).any() else None)
        q, p = first(s["q"]), first(s["p"])
        return q, (p if p is not None else 0), i, s["lo"], s["hi"], float(self.F.l[s["q"]])


def chart_form(G, i):
    """v3.0: Ausbruchskerze, Niveau und Formationslinien des Signals i → {bk, lvl, p, up, dn, name} (nur Breakout)."""
    sg = G.sig.get(int(i)) if G.key == "qm_breakout" else None
    s = G._set(int(sg["e"])) if sg else None
    if not s:
        return None
    f, e = G.F, int(sg["e"])
    bk = i if sg.get("trig") is None else min(int(i) + 1, G.n - 1)
    out = {"bk": int(sg.get("bk", bk)), "lvl": float(s["lvl"]), "p": s["p"], "e": e, "ln": None}
    if G.tf == "1d":
        ln = bases.lines(f.h, f.l, f.c, s["p"], e, f.adr[e] / 100.0 * f.c[e])
        if ln:
            y = (lambda ab, x: float(ab[1] + ab[0] * x))
            out["ln"] = [(y(ln[k], s["p"]), y(ln[k], e + 1)) for k in ("up", "dn")]
            out["name"] = bases.NAMES[ln["name"]]
    return out


def growth_at(f, e, n):
    lo = np.min(f.l[max(0, e - n + 1):e + 1]) if e >= 0 else np.nan
    return f.c[e] / lo if lo > 0 else np.nan


def stg_sec(tf):
    from .data import TF_SEC
    return TF_SEC.get(tf, 86400)


def why(key, P, long_=True):
    """Text für den Ausstiegsgrund "Rule"."""
    P = P or {}
    tr, tg = str(P.get("x_ma", "none")), str(P.get("tgt_ma", "none"))
    if tr != "none":
        return f"Close {'below' if long_ else 'above'} the {MA_NAME.get(tr, tr)} — closed at the next open"
    return f"Target reached: close {'at or above' if long_ else 'at or below'} the {MA_NAME.get(tg, tg)} — closed at the next open"


SRC = "Sources: your video notes and qullamaggie.com. Values marked 'suggestion' in the help texts are not from the traders."
NOTES = {
    "qm_breakout": "Qullamaggie: a strong stock moves up, rests in a tight base on its rising 10 / 20-day average and closes "
                   "above the top of the base. Stop: low of the breakout day. Exit: first close below the 20-day average. "
                   "He enters during the day (opening-range high); daily candles enter at the next open. Built in since v3.1: the "
                   "breakout level is the highest high of the base, the Bollinger Bands (20, 2) were inside the Keltner Channel (20, "
                   "1.5 × ATR) on at least one of the last 10 days of the base, and the wait for the green confirmation candle ends "
                   "after 5 candles.",
    "qm_ep": "Qullamaggie, episodic pivot: gap of 10 % or more on very high volume, out of a quiet stock. The lab has no "
             "earnings dates, so every gap with these numbers counts, also takeovers and other news.",
    "qm_bounce": "Qullamaggie, parabolic long: after a crash of 40–60 % in a few days, buy the first green candle. Rare in "
                 "large caps — mostly March 2020.",
    "qm_parabolic": "Qullamaggie, parabolic short: large caps up 50–100 % (small caps 300 % and more) in a few days or weeks "
                    "with 3–5 higher closes in a row, then the first weakness. The lab has no borrow costs and no list of "
                    "stocks that can be shorted.",
    "qm_lostmo": "Qullamaggie: a former runner goes sideways for about a month and then loses its rising 20-day average. "
                 "Target: the 50-day average.",
    "ml_pullback": "Martin Luk's main long setup: 9 / 21 / 50 EMA close together and in order, price dips below the rising 9 "
                   "or 21 EMA and takes it back. He buys the 15-minute breakout with the stop at the low of that candle; "
                   "daily candles use the day's low. Exit: close below the 9 EMA.",
    "ml_bounce": "Martin Luk: an index or sector ETF in an uptrend gaps down hard into support and turns. Use the universe "
                 "'Sector ETFs' or 'Index ETFs'. 'Support' itself is judged by eye and is not coded. Target: 21 EMA.",
    "ml_parabolic": "Martin Luk: after a long uptrend the price is about 10 × ADR above its 9-week EMA and a gap up fails. "
                    "He uses 1-minute candles, which the lab does not have. Covers after 2–3 days.",
    "ml_pullshort": "Martin Luk: a weak stock below its 50 EMA gaps up into the falling 21 EMA and is rejected. Stop: high of "
                    "the day. Covers after 2–3 days.",
    "ml_fakeout": "Martin Luk: after a parabolic run and a deep drop, a new base near the old high looks bullish but loses the "
                  "9 EMA. Covers after 2–3 days or at the 21 EMA.",
}
