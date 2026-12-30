"""Backtest Lab v1.8 — Strategien aus den Studien des Besitzers (nur im Lab; engine.py und die Pulse-Bots bleiben unverändert).

  vix_etn     Zarattini, Mele & Aziz (2025): VIX-ETNs nach erwarteter Volatilitätsprämie (eVRP = VIX − 10-Tage-SPY-Vola)
              und VIX-Terminstruktur (VIX < VIX3M = Contango). Zustandswechsel / Größenänderung → Ausstieg zur nächsten
              Eröffnung, neue Größe am selben Open (RESUME).
  orb_retest  Pineda (2026): erster Ausbruch aus der Opening Range (9:30 New York), Mindestlauf, Retest des Niveaus
              innerhalb eines Zeitfensters → Einstieg zur nächsten Kerze; Stop andere OR-Seite, Ziel = Extrem vor dem
              Retest, Zeit- und Sitzungsende-Ausstieg. Gün içi mumlar (UTC, Yahoo).
  vp_macd     Wang et al. (2026): MACD auf P* = Σ(C·V·σ·r) ÷ ΣV der letzten N Tage, Einstieg wenn MACD λ × Signal
              von unten kreuzt, Ausstieg klassisch (MACD unter Signal).
  kama        Mariani (2025): Residuum Preis − KAMA als z-Score; Mean Reversion mit festem oder dynamischem Schwellwert
              (C ÷ (1 − e^(−κH)) + R, κ aus AR(1)); wahlweise Trendmodus (Schluss über / unter KAMA).
  bb_open     v3.4, Idee des Besitzers (30.12.2026): beide Bollinger-Bänder öffnen sich („<") und der Schluss liegt außerhalb eines Bands
              → in diese Richtung; Ausstieg beim Schluss außerhalb des Gegenbands (oder jenseits der Mittellinie), Stop 2 × ATR.

Alle Signale fallen am Schluss der Kerze i und werden zur Eröffnung von i + 1 gehandelt; jede Berechnung nutzt nur Daten
bis i (geprüft mit checks.lookahead_signals). Ausstiege der Strategie laufen über close_exit(j, long, i) (Schluss j →
nächste Eröffnung) — nur solange Exits → Trailing stop auf "Strategy default" steht; ein gewählter Stop gilt zusätzlich."""
import math

import numpy as np
import pandas as pd

from . import strategies as stg
from .data import TF_SEC

KEYS = ("vix_etn", "orb_retest", "vp_macd", "kama", "bb_open")
VIX_LONG = ("VIXY", "VXX", "UVXY", "VXZ", "VIXM")      # Long-Vola-ETNs / ETFs
VIX_INV = ("SVXY", "SVIX")                              # inverse (Short-Vola)
VIX_SYMS = {"vixy": ["VIXY"], "vxx": ["VXX"], "svxy_vixy": ["SVXY", "VIXY"], "svix_vxx": ["SVIX", "VXX"]}
RESUME = ("Signal", "Resize", "Cross", "Z")             # kapanış esaslı: aynı kapanıştaki yeni sinyal aynı açılışta girer
WHY = {"Signal": "Signal changed — closed at the next open",
       "Resize": "Target size changed — closed and reopened at the new size at the next open",
       "Cross": "Crossed back — closed at the next open",
       "Z": "z-score back at the exit level — closed at the next open",
       "Session": "Session close (16:00 New York) — closed at the candle's close"}
NY = "America/New_York"


def vix_symbols(P):
    return list(VIX_SYMS.get(str((P or {}).get("pair", "vixy")), VIX_SYMS["vixy"]))


def vix_ctx(data):
    """sim / chartdata: Tagesschlüsse für eVRP und Terminstruktur (Index-Daten, keine ETN-Daten)."""
    g = (lambda s: data[s]["Close"].astype(float) if data.get(s) is not None else None)
    v, v3, spy = g("^VIX"), g("^VIX3M"), g("SPY")
    tag = "vx-" + "-".join(f"{len(x)}:{float(x.iloc[-1]):.4f}" if x is not None and len(x) else "0"
                           for x in (v, v3, spy))
    return {"vix": v, "vix3m": v3, "spy": spy}, tag


def params(key, p):
    """strat_params für die v1.8-Strategien (Typen fixieren)."""
    ints = {"vix_etn": ("evrp_n",), "orb_retest": ("or_min", "window", "fast_max", "confirm", "hold_min"),
            "vp_macd": ("vp_n", "fast", "slow", "sig"), "kama": ("er_n", "fast", "slow", "z_n", "h", "k_n"),
            "bb_open": ("bb_n",)}[key]
    out = {}
    for k_, v in (p or {}).items():
        if isinstance(v, str) and k_ not in ints:
            out[k_] = v
        else:
            out[k_] = int(v) if k_ in ints else float(v)
    return out


def _ema(x, n):
    return pd.Series(x).ewm(span=int(n), adjust=False).mean().to_numpy(float)


class PaperGen(stg._Base):
    def __init__(self, df, key, P, direction="both", sym="", ctx=None):
        self._arrays(df)
        self.key, self.P, self.sym = key, P, sym
        self.side_long = direction in ("both", "long")
        self.can_short = key in ("vix_etn", "orb_retest", "kama", "bb_open")
        self.side_short = direction in ("both", "short") and self.can_short
        self.ichi = None
        self.sess_last = None
        getattr(self, "_prep_" + key)(ctx or {})

    def at(self, i):
        sg = getattr(self, "_at_" + self.key)(i)
        if not sg or (sg["long"] and not self.side_long) or (not sg["long"] and not self.side_short):
            return None
        return sg

    def plan(self, sg, px):
        if self.key == "orb_retest":
            return self._plan_orb(sg, px)
        if self.key == "bb_open":
            return ((px - sg["stop"]) if sg["long"] else (sg["stop"] - px)), None, None
        return float(sg["risk"]), None, None          # Nominal-R = 2 × ATR (kein Stop der Strategie)

    def _nominal(self, i, sg):
        sg.update(stop=None, nostop=True, risk=2.0 * self.atr_at(i), tp1=None, tp2=None)
        return sg

    # ------------------------------------------------------------------ VIX ETN (Zarattini, Mele & Aziz 2025)
    def _prep_vix_etn(self, ctx):
        P, n = self.P, self.n
        idx = pd.DatetimeIndex(self.dates).normalize()

        def al(s):
            if s is None:
                return np.full(n, np.nan)
            s = s.copy()
            s.index = pd.DatetimeIndex(s.index).normalize()
            s = s[~s.index.duplicated(keep="last")]
            return s.reindex(s.index.union(idx)).ffill(limit=3).reindex(idx).to_numpy(float)

        spy = ctx.get("spy")
        rv = None
        if spy is not None:
            rv = spy.pct_change().rolling(int(P.get("evrp_n", 10)), min_periods=int(P.get("evrp_n", 10))).std(ddof=1)
            rv = rv * math.sqrt(252.0) * 100.0
        self.v_vix, self.v_v3, self.v_rv = al(ctx.get("vix")), al(ctx.get("vix3m")), al(rv)
        self.v_evrp = self.v_vix - self.v_rv
        rule = str(P.get("rule", "boc"))
        s0 = float(P.get("size_pct", 20.0)) / 100.0
        side, size = np.zeros(n), np.zeros(n)
        for i in range(n):
            vx, v3, ev = self.v_vix[i], self.v_v3[i], self.v_evrp[i]
            if rule == "passive":
                side[i], size[i] = -1, s0
                continue
            if not (vx == vx and ev == ev):
                continue
            if rule == "evrp":
                if ev > 0:
                    side[i], size[i] = -1, s0
                continue
            if not v3 == v3:
                continue
            s_ = min(1.0, vx / float(P.get("vix_div", 100.0))) if rule == "sized" else s0
            if vx < v3:                                   # Contango
                side[i], size[i] = -1, (s_ if ev > 0 else 0.5 * s_)
            elif vx > v3 and ev <= 0:                      # Backwardation + keine Prämie → Long-Vola
                side[i], size[i] = 1, s_
        role = "inv" if self.sym in VIX_INV else ("long" if self.sym in VIX_LONG else None)
        pair = str(P.get("pair", "vixy")) in ("svxy_vixy", "svix_vxx")
        want = np.zeros(n)                                 # +1 long / −1 short dieses Symbols
        if role == "inv":
            want[side < 0] = 1
        elif role == "long":
            want[side > 0] = 1
            if not pair:
                want[side < 0] = -1
        self.v_side, self.v_size, self.v_want = side, size, want

    def _vix_txt(self, i):
        f = (lambda x: f"{x:.1f}" if x == x else "n/a")
        ts = ("contango" if self.v_vix[i] < self.v_v3[i] else "backwardation") if self.v_v3[i] == self.v_v3[i] else "n/a"
        return f"VIX {f(self.v_vix[i])} · VIX3M {f(self.v_v3[i])} ({ts}) · eVRP {f(self.v_evrp[i])}"

    def _at_vix_etn(self, i):
        w = self.v_want[i]
        if w == 0 or not self.v_size[i] > 0:
            return None
        sv = "short volatility" if self.v_side[i] < 0 else "long volatility"
        return self._nominal(i, {"long": w > 0, "size": float(self.v_size[i]), "kind": sv.capitalize(),
                                 "reason": f"{sv.capitalize()} {self.v_size[i] * 100:.0f} % · {self._vix_txt(i)}"})

    # ------------------------------------------------------------------ ORB retest (Pineda 2026)
    def _prep_orb_retest(self, ctx):
        P, n = self.P, self.n
        ny = pd.DatetimeIndex(self.dates).tz_localize("UTC").tz_convert(NY)
        mins = (ny.hour * 60 + ny.minute).to_numpy(int)
        day = np.asarray(ny.normalize().tz_localize(None).values)
        bar = max(1, int(round(TF_SEC.get(str(P.get("tf", "5m")), 300) / 60)))
        rth = (mins >= 570) & (mins < 960)
        last = rth & (mins + bar >= 960)
        nxt = np.r_[day[1:] != day[:-1], True]
        self.sess_last = rth & (last | nxt)
        self.o_sig = {}
        self.or_hi_a, self.or_lo_a = np.full(n, np.nan), np.full(n, np.nan)     # nur für die Grafik
        or_end = 570 + int(math.ceil(int(P.get("or_min", 15)) / bar)) * bar
        mexc, tol = float(P.get("min_exc", 0.2)) / 100.0, float(P.get("tol", 0.05)) / 100.0
        win, fmax, mmx = int(P.get("window", 120)), int(P.get("fast_max", 0)), float(P.get("max_mfe", 0.0)) / 100.0
        conf = int(P.get("confirm", 0)) == 1
        o, h, l, c = self.o, self.h, self.l, self.c
        ks = np.flatnonzero(rth)
        if not len(ks):
            return
        cuts = np.flatnonzero(day[ks][1:] != day[ks][:-1]) + 1
        for grp in np.split(ks, cuts):
            if mins[grp[0]] != 570:                        # Tag ohne Eröffnungskerze → übersprungen
                continue
            orb = grp[mins[grp] < or_end]
            rest = grp[mins[grp] >= or_end]
            if not len(orb) or len(rest) < 2 or mins[orb[-1]] + bar != or_end:
                continue
            hi, lo = float(h[orb].max()), float(l[orb].min())
            self.or_hi_a[rest], self.or_lo_a[rest] = hi, lo
            b = None
            for j in rest:
                up, dn = h[j] > hi, l[j] < lo
                if up or dn:
                    b = (j, up and not dn) if up != dn else None
                    break
            if b is None:
                continue
            jb, lng = b
            lvl = hi if lng else lo
            ext = h[jb] if lng else l[jb]
            for j in rest[rest > jb]:
                el = int(mins[j] - mins[jb])
                if el > win:
                    break
                exc = (ext / lvl - 1.0) if lng else (1.0 - ext / lvl)
                touch = (l[j] <= lvl * (1 + tol)) if lng else (h[j] >= lvl * (1 - tol))
                if exc >= mexc - 1e-12 and touch:
                    ok = (fmax <= 0 or el <= fmax) and (mmx <= 0 or exc <= mmx + 1e-12) and \
                         (not conf or ((c[j] > lvl) if lng else (c[j] < lvl))) and not self.sess_last[j]
                    if ok:
                        self.o_sig[int(j)] = {"long": bool(lng), "lvl": float(lvl), "ext": float(ext), "or_hi": hi,
                                              "or_lo": lo, "el": el, "exc": float(exc * 100), "jb": int(jb)}
                    break
                ext = max(ext, h[j]) if lng else min(ext, l[j])

    def _at_orb_retest(self, i):
        s = self.o_sig.get(int(i))
        if not s:
            return None
        P, lng = self.P, s["long"]
        stop = (s["or_lo"] if lng else s["or_hi"]) if P.get("stop", "or") == "or" else \
            s["lvl"] * (1 - float(P.get("stop_pct", 0.2)) / 100.0 if lng else 1 + float(P.get("stop_pct", 0.2)) / 100.0)
        hm = int(P.get("hold_min", 60))
        side = "above" if lng else "below"
        return {"long": lng, "stop": float(stop), "tp1": None, "tp2": None, "ext": s["ext"], "lvl": s["lvl"],
                "hold_min": hm,
                "kind": "OR retest (long)" if lng else "OR retest (short)",
                "reason": (f"First break {side} the opening range ({s['or_lo']:.2f}–{s['or_hi']:.2f}), run "
                           f"{s['exc']:.2f} % to {s['ext']:.2f}, retest of {s['lvl']:.2f} after {s['el']} min")}

    def _plan_orb(self, sg, px):
        lng = sg["long"]
        sd = (px - sg["stop"]) if lng else (sg["stop"] - px)
        if not (sd > 0 and px > 0):
            return 0.0, None, None
        tg = str(self.P.get("target", "mfe"))
        full = None
        if tg == "mfe":
            full = sg["ext"]
            if (px >= full) if lng else (px <= full):     # Ziel schon an der Eröffnung erreicht → kein Trade
                return 0.0, None, None
        elif tg == "r":
            full = px + (1 if lng else -1) * float(self.P.get("tgt_r", 1.5)) * sd
        sg["full"] = full
        return sd, None, None

    # ------------------------------------------------------------------ VP-MACD (Wang et al. 2026)
    def _prep_vp_macd(self, ctx):
        P = self.P
        c, o, h, l, v = self.c, self.o, self.h, self.l, self.v
        if str(P.get("price", "vp")) == "vp":
            N = int(P.get("vp_n", 20))
            rng = h - l
            sig_ = pd.Series(rng).rolling(N, min_periods=N).std(ddof=1).to_numpy(float) / np.where(c > 0, c, np.nan)
            with np.errstate(divide="ignore", invalid="ignore"):
                r = np.where(rng > 0, np.abs(c - o) / rng, 0.0)
            x = pd.Series(c * v * sig_ * r)
            vs = pd.Series(v).rolling(N, min_periods=N).sum()
            ps = (x.rolling(N, min_periods=N).sum() / vs.where(vs > 0)).shift(1)   # i = t−N … t−1 (heute nicht)
            px = ps.to_numpy(float)
        else:
            px = c.astype(float)
        s = pd.Series(px)
        m = (s.ewm(span=int(P.get("fast", 12)), adjust=False).mean() -
             s.ewm(span=int(P.get("slow", 26)), adjust=False).mean())
        m = m.where(s.notna())
        self.m_line = m.to_numpy(float)
        self.m_sig = m.ewm(span=int(P.get("sig", 9)), adjust=False).mean().where(m.notna()).to_numpy(float)
        self.m_px = px

    def _at_vp_macd(self, i):
        if i < 1:
            return None
        m0, m1, s0, s1 = self.m_line[i - 1], self.m_line[i], self.m_sig[i - 1], self.m_sig[i]
        lam = float(self.P.get("lam", 0.9))
        if not (m0 == m0 and m1 == m1 and s0 == s0 and s1 == s1):
            return None
        if m0 <= lam * s0 and m1 > lam * s1:
            nm = "VP-MACD" if self.P.get("price", "vp") == "vp" else "MACD"
            return self._nominal(i, {"long": True, "kind": f"{nm} × λ cross",
                                     "reason": (f"{nm} {m1:.4g} crosses above λ {lam:g} × signal {s1:.4g} "
                                                f"({self.P.get('fast', 12)}/{self.P.get('slow', 26)}/{self.P.get('sig', 9)})")})
        return None

    # ------------------------------------------------------------------ KAMA (Mariani 2025)
    def _prep_kama(self, ctx):
        P, c, n = self.P, self.c, self.n
        en_ = int(P.get("er_n", 10))
        f_ = 2.0 / (int(P.get("fast", 2)) + 1.0)
        s_ = 2.0 / (int(P.get("slow", 30)) + 1.0)
        cs = pd.Series(c)
        chg = (cs - cs.shift(en_)).abs()
        vol = cs.diff().abs().rolling(en_, min_periods=en_).sum()
        er = (chg / vol.where(vol > 0)).fillna(0.0).to_numpy(float)
        sc = (er * (f_ - s_) + s_) ** 2
        k = np.full(n, np.nan)
        if n > en_:
            k[en_] = c[en_]
            for i in range(en_ + 1, n):
                k[i] = k[i - 1] + sc[i] * (c[i] - k[i - 1])
        self.k_line = k
        eps = pd.Series(c - k)
        w = int(P.get("z_n", 20))
        sd = eps.rolling(w, min_periods=w).std(ddof=0)
        self.k_z = (eps / sd.where(sd > 0)).to_numpy(float)
        thr = np.full(n, float(P.get("z_in", 2.0)))
        if str(P.get("thr", "fixed")) == "dynamic":
            kn = int(P.get("k_n", 100))
            e1 = eps.shift(1)
            cov = (eps * e1).rolling(kn, min_periods=kn).mean() - eps.rolling(kn, min_periods=kn).mean() * \
                e1.rolling(kn, min_periods=kn).mean()
            var = e1.rolling(kn, min_periods=kn).var(ddof=0)
            phi = (cov / var.where(var > 0)).clip(1e-4, 0.9999)
            kap = -np.log(phi)
            thr = (float(P.get("c_z", 0.25)) / (1.0 - np.exp(-kap * int(P.get("h", 10)))) +
                   float(P.get("r_z", 1.5))).to_numpy(float)
        self.k_thr = thr

    def _at_kama(self, i):
        if i < 1:
            return None
        P, c, k = self.P, self.c, self.k_line
        if str(P.get("mode", "revert")) == "trend":
            if not (k[i] == k[i] and k[i - 1] == k[i - 1]):
                return None
            if c[i] > k[i] and c[i - 1] <= k[i - 1]:
                return self._nominal(i, {"long": True, "kind": "Close above KAMA",
                                         "reason": f"Close {c[i]:.2f} crosses above KAMA {k[i]:.2f}"})
            if c[i] < k[i] and c[i - 1] >= k[i - 1]:
                return self._nominal(i, {"long": False, "kind": "Close below KAMA",
                                         "reason": f"Close {c[i]:.2f} crosses below KAMA {k[i]:.2f}"})
            return None
        z0, z1, t0, t1 = self.k_z[i - 1], self.k_z[i], self.k_thr[i - 1], self.k_thr[i]
        if not (z0 == z0 and z1 == z1 and t0 == t0 and t1 == t1):
            return None
        if z1 <= -t1 and z0 > -t0:
            return self._nominal(i, {"long": True, "kind": "z-score low",
                                     "reason": f"z {z1:.2f} ≤ −{t1:.2f} (close {c[i]:.2f}, KAMA {k[i]:.2f})"})
        if z1 >= t1 and z0 < t0:
            return self._nominal(i, {"long": False, "kind": "z-score high",
                                     "reason": f"z {z1:.2f} ≥ +{t1:.2f} (close {c[i]:.2f}, KAMA {k[i]:.2f})"})
        return None

    # ------------------------------------------------------------------ Bollinger: Bänder öffnen sich + Schluss außerhalb (v3.4)
    def _prep_bb_open(self, ctx):
        P, c = self.P, pd.Series(self.c)
        n, k = int(P.get("bb_n", 20)), float(P.get("bb_k", 2.0))
        mid, sd = c.rolling(n, min_periods=n).mean(), c.rolling(n, min_periods=n).std(ddof=0)
        self.b_mid, self.b_up, self.b_lo = (x.to_numpy(float) for x in (mid, mid + k * sd, mid - k * sd))
        self.b_open = np.r_[False, (np.diff(self.b_up) > 0) & (np.diff(self.b_lo) < 0)]
        d = c.diff()
        u, w = (x.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean() for x in (d.clip(lower=0), -d.clip(upper=0)))
        self.b_rsi = (100.0 - 100.0 / (1.0 + u / w.where(w > 0))).fillna(100.0).to_numpy(float)

    def _at_bb_open(self, i):
        P, c, up, lo = self.P, self.c[i], self.b_up[i], self.b_lo[i]
        if not up == up or (str(P.get("opening", "on")) == "on" and not self.b_open[i]) or lo <= c <= up:
            return None
        lng, need = c > up, float(P.get("rsi_min", 0.0))
        if need > 0 and ((self.b_rsi[i] < need) if lng else (self.b_rsi[i] > 100.0 - need)):
            return None
        stop = c + (-1.0 if lng else 1.0) * float(P.get("stop_k", 2.0)) * self.atr_at(i)
        side = "above the upper" if lng else "below the lower"
        return {"long": bool(lng), "stop": float(stop), "tp1": None, "tp2": None, "kind": "Bands open (long)" if lng else "Bands open (short)",
                "reason": f"Bands opening, close {c:,.4g} {side} band {(up if lng else lo):,.4g}"}

    # ------------------------------------------------------------------ Ausstiege der Strategie (Schluss j → nächstes Open)
    def close_exit(self, j, lng, i, sg):
        key = self.key
        if key == "vix_etn":
            w = self.v_want[j]
            if w != (1 if lng else -1) or not self.v_size[j] > 0:
                return "Signal"
            if abs(self.v_size[j] - float(sg.get("size", self.v_size[i]))) * 100.0 > float(self.P.get("rebal", 2.0)) + 1e-9:
                return "Resize"
            return None
        if key == "vp_macd":
            m0, m1, s0, s1 = self.m_line[j - 1], self.m_line[j], self.m_sig[j - 1], self.m_sig[j]
            return "Cross" if (m0 >= s0 and m1 < s1) else None
        if key == "bb_open":
            mid = str(self.P.get("exit", "opp")) == "mid"
            z = self.b_mid[j] if mid else (self.b_lo[j] if lng else self.b_up[j])
            return "Cross" if z == z and ((self.c[j] < z) if lng else (self.c[j] > z)) else None
        if key == "kama":
            if str(self.P.get("mode", "revert")) == "trend":
                k_ = self.k_line[j]
                return "Cross" if k_ == k_ and ((self.c[j] < k_) if lng else (self.c[j] > k_)) else None
            z, zo = self.k_z[j], float(self.P.get("z_out", 0.0))
            return "Z" if z == z and ((z >= zo) if lng else (z <= -zo)) else None
        return None
