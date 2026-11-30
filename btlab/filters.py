"""Piyasa rejimi ve giriş filtreleri — HEPSİ yalnız geçmiş veriyle (o günün kapanışına kadar). checks.py bu serileri
kesilmiş veriyle yeniden hesaplayıp karşılaştırır (lookahead testi).

Market.state(tarih) → {'trend': 'Bull'|'Bear', 'trend_band': ..., 'vol': 'calm'|'elevated'|'stress', 'vix': ..,
'panic': bool, 'breadth': 'broad'|'mixed'|'weak'|'n/a', 'breadth_pct': .., 'chop': 'choppy'|'normal'|'trending',
'er': .., 'ai_regime': bool}"""
import numpy as np
import pandas as pd

from .data import realized_vol

VOL_EQ = (20.0, 30.0)          # VIX eşikleri
VOL_CRYPTO = (50.0, 80.0)      # BTC 30 günlük gerçekleşen vola (yıllık %)
ER_CUT = (0.10, 0.25)          # Kaufman efficiency ratio (100 gün)


def hysteresis(close, sma, band=0.02, confirm=3):
    """SMA200 + %2 bant + 3 gün onay: Bull ancak 3 gün üst üste SMA×1.02 üstü, Bear 3 gün SMA×0.98 altı; arada eski hal."""
    up = (close > sma * (1 + band)).astype(int).rolling(confirm, min_periods=confirm).sum() >= confirm
    dn = (close < sma * (1 - band)).astype(int).rolling(confirm, min_periods=confirm).sum() >= confirm
    out, state = [], np.nan
    for u, d, s in zip(up.to_numpy(), dn.to_numpy(), sma.to_numpy()):
        if s != s:
            out.append(np.nan)
            continue
        if u:
            state = 1.0
        elif d:
            state = 0.0
        out.append(state)
    return pd.Series(out, index=close.index)


class Market:
    def __init__(self, idx_df, vix_df=None, closes=None, crypto=False, qqq_df=None):
        c = idx_df["Close"]
        self.crypto = crypto
        self.close = c
        self.sma200 = c.rolling(200, min_periods=200).mean()
        self.bull = (c > self.sma200).where(self.sma200.notna())
        self.bull_band = hysteresis(c, self.sma200)
        if crypto or vix_df is None:
            self.vol = realized_vol(c, 30, 365)
            self.cuts = VOL_CRYPTO
            self.vol_name = "BTC 30-day realized volatility" if crypto else "Index 30-day realized volatility"
        else:
            self.vol = vix_df["Close"].reindex(c.index).ffill()
            self.cuts = VOL_EQ
            self.vol_name = "VIX"
        lo10 = c.rolling(10, min_periods=10).min()
        self.panic = (c < self.sma200) & (self.vol > self.cuts[1]) & (c >= lo10 * 1.05)
        ch = c.diff(100).abs()
        noise = c.diff().abs().rolling(100, min_periods=100).sum()
        self.er = (ch / noise).replace([np.inf, -np.inf], np.nan)
        self.breadth = None
        if closes is not None and closes.shape[1] >= 20:
            sm = closes.rolling(200, min_periods=200).mean()
            valid = sm.notna()
            above = (closes > sm) & valid
            cnt = valid.sum(axis=1)
            self.breadth = (above.sum(axis=1) / cnt.where(cnt >= 20) * 100.0).reindex(c.index)
        self.ai_regime = None
        if qqq_df is not None:          # Pattern breakout'un kendi kuralı: SPY ve QQQ EMA50 üstünde
            r = c > c.ewm(span=50, adjust=False).mean()
            q = qqq_df["Close"]
            r &= (q > q.ewm(span=50, adjust=False).mean()).reindex(c.index).fillna(False)
            self.ai_regime = r

    def _at(self, s, d):
        if s is None or not len(s) or d < s.index[0]:
            return np.nan
        v = s.asof(d)
        return v

    def state(self, date):
        d = pd.Timestamp(date)
        b = self._at(self.bull, d)
        bb = self._at(self.bull_band, d)
        v = self._at(self.vol, d)
        er = self._at(self.er, d)
        br = self._at(self.breadth, d) if self.breadth is not None else np.nan
        pn = self._at(self.panic, d)
        return {
            "trend": "n/a" if b != b else ("Bull" if b else "Bear"),
            "trend_band": "n/a" if bb != bb else ("Bull" if bb >= 0.5 else "Bear"),
            "vix": float(v) if v == v else np.nan,
            "vol": "n/a" if v != v else ("calm" if v < self.cuts[0] else ("elevated" if v <= self.cuts[1] else "stress")),
            "panic": bool(pn) if pn == pn else False,
            "er": float(er) if er == er else np.nan,
            "chop": "n/a" if er != er else ("choppy" if er < ER_CUT[0] else ("normal" if er < ER_CUT[1] else "trending")),
            "breadth_pct": float(br) if br == br else np.nan,
            "breadth": "n/a" if br != br else ("broad" if br > 60 else ("weak" if br < 40 else "mixed")),
        }


def allow(f, long_, ms, stock_above, gap_atr):
    """Giriş serbest mi? → (bool, engelleyen filtre adı). ms = Market.state(sinyal günü)."""
    for side_key, want in (("trend_long", True), ("trend_short", False)):
        mode = f.get(side_key, "off")
        if mode == "off" or long_ != want:
            continue
        lab = ms["trend"] if mode == "sma200" else ms["trend_band"]
        if lab == "n/a" or (want and lab != "Bull") or (not want and lab != "Bear"):
            return False, side_key
    vm = f.get("vol", "off")
    if vm != "off" and ms["vol"] != "n/a":
        if (vm == "calm" and ms["vol"] != "calm") or (vm == "elevated" and ms["vol"] == "calm") or \
                (vm == "no_stress" and ms["vol"] == "stress"):
            return False, "vol"
    if f.get("panic", "off") == "on" and not long_ and ms["panic"]:
        return False, "panic"
    if f.get("breadth", "off") == "on" and ms["breadth"] != "n/a":
        if (long_ and not ms["breadth_pct"] > 50) or (not long_ and not ms["breadth_pct"] < 50):
            return False, "breadth"
    if f.get("chop", "off") == "er" and ms["chop"] == "choppy":
        return False, "chop"
    if f.get("stock_trend", "off") == "sma200" and stock_above is not None:
        if (long_ and not stock_above) or (not long_ and stock_above):
            return False, "stock_trend"
    if f.get("gap", "off") == "atr1" and gap_atr is not None and abs(gap_atr) > 1.0:
        return False, "gap"
    return True, ""


def vol_scale(ms, crypto=False):
    """Volatiliteye göre pozisyon küçültme: × min(1, 20 / VIX) (kripto: × min(1, 50 / vola))."""
    v = ms.get("vix")
    if v != v or not v:
        return 1.0
    return float(min(1.0, (50.0 if crypto else 20.0) / v))
