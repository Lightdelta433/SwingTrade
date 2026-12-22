"""Backtest Lab v1.9 — öffentlich getestete Strategien (SSRN, Bücher, Blogs / YouTube), nur im Lab.

  rsi2          Connors & Alvarez (2008), RSI(2): Schluss > SMA200 und RSI(2) < 10 → kaufen; Schluss > SMA5 → verkaufen
  double7       Connors & Alvarez, Double 7: Schluss > SMA200 und 7-Tage-Schlusstief → kaufen; 7-Tage-Schlusshoch → verkaufen
  ibs           Internal Bar Strength (Pagonidis 2013; Quantified Strategies): IBS = (Schluss − Tief) ÷ (Hoch − Tief);
                Regel "band": Schluss < 10-Tage-Hoch − 2.5 × Ø(Hoch − Tief, 25) und IBS < 0.3, raus über dem Vortageshoch;
                Regel "plain": IBS < 0.2, raus bei IBS > 0.8
  turn_month    McConnell & Xu (2008, SSRN 917884): letzter Handelstag des Monats bis zum 3. Handelstag des neuen Monats
  sector_trend  Zarattini & Antonacci (2024), "A Century of Profitable Industry Trends": Ausbruch über das niedrigere der
                20-Tage-Bänder (Donchian / Keltner auf Schlusskursen), Trailing-Stop = höheres der 40-Tage-Unterbänder
  ath_trend     Zarattini, Pagani & Wilcox (2025, SSRN 5084316): Schluss auf Allzeithoch → kaufen; Trailing-Stop
                Allzeithoch − 10 × ATR(42), nur aufwärts, auf Schlusskursbasis

Signal am Schluss von Kerze i, Handel zur Eröffnung von i + 1 (viele Quellen handeln am Schluss selbst). Jede Berechnung
nutzt nur Daten bis i; turn_month nutzt den im Voraus bekannten Börsenkalender, nicht die Kurse."""
import numpy as np
import pandas as pd

from . import strategies as stg

KEYS = ("rsi2", "double7", "ibs", "turn_month", "sector_trend", "ath_trend")
WARM = {"ath_trend": 1830}                 # Kalendertage vor dem Start: "Allzeithoch" braucht lange Historie
INTS = ("rsi_n", "trend_n", "exit_n", "n", "hi_n", "rng_n", "d_in", "d_out", "n_up", "n_dn", "atr_n")


def params(key, p):
    out = {}
    for k_, v in (p or {}).items():
        out[k_] = int(v) if k_ in INTS else (v if isinstance(v, str) else float(v))
    return out


# ---------------------------------------------------------------- Börsenkalender (NYSE-Regelfeiertage)
def _holidays(y0, y1):
    from pandas.tseries.holiday import (AbstractHolidayCalendar, GoodFriday, Holiday, USLaborDay, USMartinLutherKingJr,
                                        USMemorialDay, USPresidentsDay, USThanksgivingDay, nearest_workday,
                                        sunday_to_monday)

    class _NYSE(AbstractHolidayCalendar):
        rules = [Holiday("NewYear", month=1, day=1, observance=sunday_to_monday), USMartinLutherKingJr, USPresidentsDay,
                 GoodFriday, USMemorialDay,
                 Holiday("Juneteenth", month=6, day=19, start_date="2022-01-01", observance=nearest_workday),
                 Holiday("July4", month=7, day=4, observance=nearest_workday), USLaborDay, USThanksgivingDay,
                 Holiday("Christmas", month=12, day=25, observance=nearest_workday)]
    return _NYSE().holidays(f"{y0}-01-01", f"{y1}-12-31")


def month_pos(dates, crypto=False):
    """Je Datum: (Handelstag im Monat ab 1, verbleibende Handelstage im Monat nach diesem Tag) aus dem Kalender."""
    d = pd.DatetimeIndex(dates).normalize()
    a, b = d[0].replace(day=1), d[-1] + pd.offsets.MonthEnd(1)
    days = pd.date_range(a, b, freq="D")
    if not crypto:
        days = days[(days.dayofweek < 5) & ~days.isin(_holidays(a.year, b.year))]
    days = days.union(d)                                       # reale Handelstage gelten immer
    s = pd.Series(1, index=days)
    g = s.groupby([days.year, days.month])
    nth = g.cumsum()
    left = g.transform("sum") - nth
    return nth.reindex(d).to_numpy(int), left.reindex(d).to_numpy(int)


class PubGen(stg._Base):
    def __init__(self, df, key, P, direction="both", sym=""):
        self._arrays(df)
        self.key, self.P, self.sym = key, P, sym
        self.can_short = key == "rsi2"
        self.side_long = direction in ("both", "long")
        self.side_short = direction in ("both", "short") and self.can_short
        self.ichi = None
        self.sess_last = None
        self.trail = None                                      # Stop-Niveau je Tag (Trendstrategien)
        getattr(self, "_prep_" + key)()

    def _sma(self, n):
        return pd.Series(self.c).rolling(int(n), min_periods=int(n)).mean().to_numpy(float)

    def _up(self, i):
        return self.t_ma is None or (self.t_ma[i] == self.t_ma[i] and self.c[i] > self.t_ma[i])

    def at(self, i):
        if i < 1:
            return None
        sg = getattr(self, "_at_" + self.key)(i)
        if not sg or (sg["long"] and not self.side_long) or (not sg["long"] and not self.side_short):
            return None
        sg.setdefault("risk", 2.0 * self.atr_at(i))            # ohne Stop: Nominal-R = 2 × ATR
        sg.update(stop=None, nostop=True, tp1=None, tp2=None)
        return sg

    def plan(self, sg, px):
        return float(sg["risk"]), None, None

    # ------------------------------------------------------------------ RSI(2)
    def _prep_rsi2(self):
        P = self.P
        n = int(P.get("trend_n", 200))
        self.t_ma = self._sma(n) if n > 0 else None
        self.x_ma = self._sma(P.get("exit_n", 5))
        self.r = stg.en.rsi(self.df["Close"].astype(float), int(P.get("rsi_n", 2))).to_numpy(float)

    def _at_rsi2(self, i):
        r, P = self.r[i], self.P
        if r != r:
            return None
        nm = f"RSI({P.get('rsi_n', 2)}) {r:.1f}"
        if r < float(P.get("buy", 10.0)) and self._up(i):
            return {"long": True, "kind": "RSI(2) oversold", "reason": f"{nm} below {float(P.get('buy', 10)):g}, close above "
                                                                      f"the {P.get('trend_n', 200)}-day average"}
        if self.t_ma is not None and r > float(P.get("sell", 90.0)) and self.c[i] < self.t_ma[i]:
            return {"long": False, "kind": "RSI(2) overbought", "reason": f"{nm} above {float(P.get('sell', 90)):g}, close "
                                                                         f"below the {P.get('trend_n', 200)}-day average"}
        return None

    # ------------------------------------------------------------------ Double 7
    def _prep_double7(self):
        n = int(self.P.get("trend_n", 200))
        self.t_ma = self._sma(n) if n > 0 else None
        s, k = pd.Series(self.c), int(self.P.get("n", 7))
        self.lo_n = s.rolling(k, min_periods=k).min().to_numpy(float)
        self.hi_n = s.rolling(k, min_periods=k).max().to_numpy(float)

    def _at_double7(self, i):
        if self.lo_n[i] == self.lo_n[i] and self.c[i] <= self.lo_n[i] and self._up(i):
            return {"long": True, "kind": "N-day low in an uptrend",
                    "reason": f"Lowest close of {self.P.get('n', 7)} days ({self.c[i]:.2f}), above the "
                              f"{self.P.get('trend_n', 200)}-day average"}
        return None

    # ------------------------------------------------------------------ IBS
    def _prep_ibs(self):
        P = self.P
        n = int(P.get("trend_n", 0))
        self.t_ma = self._sma(n) if n > 0 else None
        rg = self.h - self.l
        with np.errstate(divide="ignore", invalid="ignore"):
            self.ib = np.where(rg > 0, (self.c - self.l) / rg, np.nan)
        a, b = int(P.get("rng_n", 25)), int(P.get("hi_n", 10))
        self.band = (pd.Series(self.h).rolling(b, min_periods=b).max() - float(P.get("k", 2.5)) *
                     pd.Series(rg).rolling(a, min_periods=a).mean()).to_numpy(float)

    def _at_ibs(self, i):
        x, P = self.ib[i], self.P
        if not (x == x and self._up(i)):
            return None
        if P.get("rule", "band") == "plain":
            if x < float(P.get("ibs_in", 0.2)):
                return {"long": True, "kind": "IBS low", "reason": f"IBS {x:.2f} below {float(P.get('ibs_in', 0.2)):g}"}
            return None
        if self.band[i] == self.band[i] and self.c[i] < self.band[i] and x < float(P.get("ibs_band", 0.3)):
            return {"long": True, "kind": "Below the range band",
                    "reason": f"Close {self.c[i]:.2f} below the band {self.band[i]:.2f}, IBS {x:.2f}"}
        return None

    # ------------------------------------------------------------------ Monatswechsel
    def _prep_turn_month(self):
        self.nth, self.left = month_pos(self.dates, str(self.sym).endswith("-USD"))
        d = pd.DatetimeIndex(self.dates)
        self.mon = (d.year * 12 + d.month).to_numpy(int)

    def _at_turn_month(self, i):
        k = int(self.P.get("d_in", 1))
        if self.left[i] == k:
            return {"long": True, "kind": "Turn of the month",
                    "reason": f"Next session is {'the last' if k == 1 else f'number {k} from the end'} of the month"}
        return None

    # ------------------------------------------------------------------ Sektor-Trend (Schlusskurs-Bänder)
    def _prep_sector_trend(self):
        P, s = self.P, pd.Series(self.c)
        nu, nd, k = int(P.get("n_up", 20)), int(P.get("n_dn", 40)), float(P.get("k", 2.0)) * 1.4
        ch = s.diff().abs()

        def ema(n):
            return s.ewm(span=n, adjust=False, min_periods=n).mean()
        self.b_up = np.minimum(s.rolling(nu, min_periods=nu).max(),
                               ema(nu) + k * ch.rolling(nu, min_periods=nu).mean()).to_numpy(float)
        self.b_dn = np.maximum(s.rolling(nd, min_periods=nd).min(),
                               ema(nd) - k * ch.rolling(nd, min_periods=nd).mean()).to_numpy(float)
        self.trail = self.b_dn

    def _at_sector_trend(self, i):
        u, lo = self.b_up[i - 1], self.b_dn[i]
        if u == u and lo == lo and self.c[i] >= u and self.c[i] > lo:
            return {"long": True, "risk": float(self.c[i] - lo), "kind": "Channel breakout",
                    "reason": f"Close {self.c[i]:.2f} at or above yesterday's upper band {u:.2f}; stop {lo:.2f}"}
        return None

    # ------------------------------------------------------------------ Allzeithoch + ATR-Stop
    def _prep_ath_trend(self):
        P, s = self.P, pd.Series(self.c)
        self.ath = s.cummax().to_numpy(float)
        self.trail = self.ath - float(P.get("k", 10.0)) * self.atr_n(int(P.get("atr_n", 42)))
        self.min_i = 252                                       # vorher ist ein "Allzeithoch" bedeutungslos

    def _at_ath_trend(self, i):
        t = self.trail[i]
        if i < self.min_i or t != t or self.c[i] < self.ath[i] or not self.c[i] >= float(self.P.get("min_px", 10.0)):
            return None
        t = max(t, 0.05 * self.c[i])                           # sehr volatile Aktie: Stop nie unter 0
        return {"long": True, "risk": float(self.c[i] - t), "kind": "All-time high",
                "reason": f"Highest close of the loaded history ({self.c[i]:.2f}); stop {t:.2f}"}

    # ------------------------------------------------------------------ Ausstiege (Schluss j → nächste Eröffnung)
    def stop_at(self, j, i):
        """Trailing-Stop, der am Schluss j gilt: höchstes Stop-Niveau seit dem Signaltag i (nur aufwärts)."""
        if self.trail is None or j < i:
            return None
        v = float(np.nanmax(self.trail[i:j + 1]))
        return v if v > 0 else None

    def close_exit(self, j, lng, i, sg):
        k, c = self.key, self.c
        if k == "rsi2":
            m = self.x_ma[j]
            return "Rule" if m == m and ((c[j] > m) if lng else (c[j] < m)) else None
        if k == "double7":
            return "Rule" if c[j] >= self.hi_n[j] else None
        if k == "ibs":
            if self.P.get("rule", "band") == "plain":
                return "Rule" if self.ib[j] > float(self.P.get("ibs_out", 0.8)) else None
            return "Rule" if c[j] > self.h[j - 1] else None
        if k == "turn_month":
            return "Rule" if self.mon[j] > self.mon[min(i + 1, self.n - 1)] and self.nth[j] >= int(self.P.get("d_out", 3)) \
                else None
        s = self.stop_at(j if k == "ath_trend" else j - 1, i)  # Sektor: Stop aus den Bändern bis gestern
        if s is None:
            return None
        return "Rule" if (c[j] < s if k == "ath_trend" else c[j] <= s) else None


def why(key, P, long_=True):
    P = P or {}
    end = " — closed at the next open"
    if key == "rsi2":
        return f"Close {'above' if long_ else 'below'} the {P.get('exit_n', 5)}-day average" + end
    if key == "double7":
        return f"Highest close of {P.get('n', 7)} days" + end
    if key == "ibs":
        return (f"IBS above {float(P.get('ibs_out', 0.8)):g}" if P.get("rule") == "plain" else
                "Close above yesterday's high") + end
    if key == "turn_month":
        return f"Trading day {P.get('d_out', 3)} of the new month" + end
    if key == "sector_trend":
        return "Close at or below the trailing lower band" + end
    return f"Close below the trailing stop (high − {float(P.get('k', 10)):g} × ATR{P.get('atr_n', 42)})" + end


# Hinweise für das Formular (backtest_app.py)
NOTES = {
    "rsi2": "Connors & Alvarez (2008), RSI(2): buy a short, sharp pullback in an uptrend and sell the bounce. Many small "
            "wins, few large losses, no stop. Published tests buy at the signal close; here at the next open. Good "
            "markets: index ETFs. Set Costs to about 0.02 % per side for SPY / QQQ.",
    "double7": "Connors & Alvarez, Double 7: in an uptrend buy the lowest close of 7 days, sell the highest close of 7 days. "
               "StrategyQuant (Sept 2026) reports 333 SPY trades since 1993, profit factor 2.35 — without any costs.",
    "ibs": "Internal Bar Strength = where the close sits in the day's range. 'Band' waits for a close far below the 10-day "
           "high; 'Plain' buys every weak close (more trades, more costs). Works on index ETFs, not on Bitcoin.",
    "turn_month": "McConnell & Xu (2008): from 1926 to 2005 almost the whole US stock premium came from the last trading day "
                  "of the month plus the first three of the next. 12 trades a year; the exchange calendar is known in advance.",
    "sector_trend": "Zarattini & Antonacci (2024): long-only channel breakout per sector with a trailing band stop. Use the "
                    "universe 'Sector ETFs'. The paper sizes by 14-day volatility with up to 200 % exposure: Position size "
                    "→ 'Volatility target per position'. Sources differ on the Keltner width; here 2 × 1.4 × average move.",
    "ath_trend": "Zarattini, Pagani & Wilcox (2025): buy new all-time highs, trail with high − 10 × ATR(42). Fewer than 7 % "
                 "of the trades make the profit, so it needs many stocks (S&P 500) and patience. 'All-time' here means the "
                 "highest close of the loaded history (up to 5 years before the start).",
}
