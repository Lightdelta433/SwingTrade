"""Piyasa rejimi ve giriş filtreleri — HEPSİ yalnız geçmiş veriyle (o günün kapanışına kadar). checks.py bu serileri
kesilmiş veriyle yeniden hesaplayıp karşılaştırır (lookahead testi).

Market.state(tarih) → analiz etiketleri (trend, vol, chop, breadth — sabit tanımlar) + filtre değerleri (trend_f,
band_f, vix_ratio, vix_rank, term, panic, er_f — kullanıcının sayılarıyla)."""
import numpy as np
import pandas as pd

from .data import realized_vol

VOL_EQ = (20.0, 30.0)          # VIX eşikleri
VOL_CRYPTO = (50.0, 80.0)      # BTC 30 günlük gerçekleşen vola (yıllık %)
ER_CUT = (0.10, 0.25)          # Kaufman efficiency ratio (100 gün)
EVRP_N = 10                    # v1.7: eVRP-Fenster (Tage)
REGIME_VIX_CAP = 30.0          # v1.7: darüber höchstens halbe Größe (Bloch 2025)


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
    """Piyasa serileri. Analiz etiketleri sabit tanımlarla (SMA200, VIX 20 / 30, ER 100) — çalıştırmalar karşılaştırılabilir
    kalsın; filtreler kullanıcının sayılarıyla (p = cfg['filters']) ayrı serilerden çalışır."""

    def __init__(self, idx_df, vix_df=None, closes=None, crypto=False, qqq_df=None, p=None, vix3m_df=None):
        from .config import DEFAULTS
        p = dict(DEFAULTS["filters"], **(p or {}))
        self.p = p
        c = idx_df["Close"]
        self.crypto = crypto
        self.close = c
        self.sma200 = c.rolling(200, min_periods=200).mean()
        self.bull = (c > self.sma200).where(self.sma200.notna())
        self.bull_band = hysteresis(c, self.sma200)
        tn = int(p["trend_n"])
        sma_f = self.sma200 if tn == 200 else c.rolling(tn, min_periods=tn).mean()
        self.f_bull = (c > sma_f).where(sma_f.notna())
        self.f_band = self.bull_band if (tn, float(p["trend_band"]), int(p["trend_confirm"])) == (200, 2.0, 3) else \
            hysteresis(c, sma_f, float(p["trend_band"]) / 100.0, int(p["trend_confirm"]))
        if crypto or vix_df is None:
            self.vol = realized_vol(c, 30, 365)
            self.cuts = VOL_CRYPTO
            self.vol_name = "BTC 30-day realized volatility" if crypto else "Index 30-day realized volatility"
        else:
            self.vol = vix_df["Close"].reindex(c.index).ffill()
            self.cuts = VOL_EQ
            self.vol_name = "VIX"
        vn = int(p["vix_ma_n"])
        self.vix_ratio = self.vol / self.vol.rolling(vn, min_periods=vn).mean()
        rn = int(p["vix_rank_n"])
        self.vix_rank = self.vol.rolling(rn, min_periods=max(20, rn // 2)).rank(pct=True) * 100.0
        self.term = None
        if vix3m_df is not None and not crypto and vix_df is not None:
            self.term = self.vol / vix3m_df["Close"].reindex(c.index).ffill()
        self.evrp = None                # v1.7: erwartete Vola-Prämie = VIX − 10-Tage-Vola des Index (Zarattini 2025)
        if not crypto and vix_df is not None:
            self.evrp = self.vol - realized_vol(c, EVRP_N, 252)
        ps = int(p["panic_sma"])
        sma_p = self.sma200 if ps == 200 else c.rolling(ps, min_periods=ps).mean()
        lvl = float(p["panic_rv"] if crypto else p["panic_vix"])
        lo_n = c.rolling(int(p["panic_n"]), min_periods=int(p["panic_n"])).min()
        self.panic = (c < sma_p) & (self.vol > lvl) & (c >= lo_n * (1 + float(p["panic_rebound"]) / 100.0))
        self.er = self._er(c, 100)
        cn = int(p["chop_n"])
        self.er_f = self.er if cn == 100 else self._er(c, cn)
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

    @staticmethod
    def _er(c, n):
        ch = c.diff(n).abs()
        noise = c.diff().abs().rolling(n, min_periods=n).sum()
        return (ch / noise).replace([np.inf, -np.inf], np.nan)

    def _at(self, s, d):
        if s is None or not len(s) or d < s.index[0]:
            return np.nan
        v = s.asof(d)
        return v

    def state(self, date):
        d = pd.Timestamp(date)
        b = self._at(self.bull, d)
        bb = self._at(self.bull_band, d)
        fb = self._at(self.f_bull, d)
        fbb = self._at(self.f_band, d)
        v = self._at(self.vol, d)
        er = self._at(self.er, d)
        erf = self._at(self.er_f, d)
        br = self._at(self.breadth, d) if self.breadth is not None else np.nan
        pn = self._at(self.panic, d)
        num = (lambda x: float(x) if x == x else np.nan)
        lab = (lambda x: "n/a" if x != x else ("Bull" if x >= 0.5 else "Bear"))
        return {
            "trend": lab(b), "trend_band": lab(bb), "trend_f": lab(fb), "band_f": lab(fbb),
            "vix": num(v),
            "vol": "n/a" if v != v else ("calm" if v < self.cuts[0] else ("elevated" if v <= self.cuts[1] else "stress")),
            "vix_ratio": num(self._at(self.vix_ratio, d)), "vix_rank": num(self._at(self.vix_rank, d)),
            "term": num(self._at(self.term, d)) if self.term is not None else np.nan,
            "evrp": num(self._at(self.evrp, d)) if self.evrp is not None else np.nan,
            "panic": bool(pn) if pn == pn else False,
            "er": num(er), "er_f": num(erf),
            "chop": "n/a" if er != er else ("choppy" if er < ER_CUT[0] else ("normal" if er < ER_CUT[1] else "trending")),
            "breadth_pct": num(br),
            "breadth": "n/a" if br != br else ("broad" if br > 60 else ("weak" if br < 40 else "mixed")),
        }


def allow(f, long_, ms, stock=None, gap_atr=None, crypto=False):
    """Giriş serbest mi? → (bool, engelleyen filtre, verisi olmayan filtreler). ms = Market.state(sinyal günü).
    VIX türü filtreler veri yoksa engellemez (sayılır ve uyarı olarak gösterilir); trend filtresi veri yoksa engeller."""
    nd = []
    stock = stock or {}
    for side_key, want in (("trend_long", True), ("trend_short", False)):
        mode = f.get(side_key, "off")
        if mode == "off" or long_ != want:
            continue
        lab = ms["trend_f"] if mode == "sma" else ms["band_f"]
        if lab == "n/a" or (want and lab != "Bull") or (not want and lab != "Bear"):
            return False, side_key, nd
    vm = f.get("vol", "off")
    if vm != "off":
        v = ms["vix"]
        lo = float(f["rv_lo"] if crypto else f["vix_lo"])
        hi = float(f["rv_hi"] if crypto else f["vix_hi"])
        if v != v:
            nd.append("vol")
        elif (vm == "below" and not v < hi) or (vm == "above" and not v >= lo) or \
                (vm == "between" and not (lo <= v < hi)):
            return False, "vol", nd
    for key, val, cut in (("vix_rel", ms["vix_ratio"], f.get("vix_ratio")), ("vix_rank", ms["vix_rank"], f.get("vix_rank_cut"))):
        mode = f.get(key, "off")
        if mode == "off":
            continue
        if val != val:
            nd.append(key)
        elif (mode == "below" and not val < float(cut)) or (mode == "above" and not val >= float(cut)):
            return False, key, nd
    tm = f.get("vix_term", "off")
    if tm != "off" and not crypto:
        t = ms["term"]
        if t != t:
            nd.append("vix_term")
        elif (tm == "contango" and not t < float(f["term_ratio"])) or (tm == "backwardation" and not t >= float(f["term_ratio"])):
            return False, "vix_term", nd
    if f.get("panic", "off") == "on" and not long_ and ms["panic"]:
        return False, "panic", nd
    if f.get("breadth", "off") == "on" and ms["breadth"] != "n/a":
        cut = float(f["breadth_cut"])
        if (long_ and not ms["breadth_pct"] > cut) or (not long_ and not ms["breadth_pct"] < cut):
            return False, "breadth", nd
    if f.get("chop", "off") == "on" and ms["er_f"] == ms["er_f"] and ms["er_f"] < float(f["chop_cut"]):
        return False, "chop", nd
    if f.get("stock_trend", "off") != "off" and stock.get("above") is not None:
        if (long_ and not stock["above"]) or (not long_ and stock["above"]):
            return False, "stock_trend", nd
    am = f.get("atr_regime", "off")
    if am != "off":
        r = stock.get("atr_ratio")
        if r is None or r != r:
            nd.append("atr_regime")
        elif (am == "above" and not r >= float(f["atr_ratio"])) or (am == "below" and not r < float(f["atr_ratio"])):
            return False, "atr_regime", nd
    if f.get("gap", "off") == "on" and gap_atr is not None and abs(gap_atr) > float(f["gap_atr"]):
        return False, "gap", nd
    return True, "", nd


def vol_scale(ms, crypto=False, target=None):
    """Volatiliteye göre pozisyon küçültme: × min(1, hedef / VIX) (kripto: hedef / gerçekleşen vola)."""
    v = ms.get("vix")
    if v != v or not v:
        return 1.0
    t = float(target) if target else (50.0 if crypto else 20.0)
    return float(min(1.0, t / v))


def regime_size(ms, long_, crypto=False):
    """v1.7 — Pulse-Regel 2026/27 (Short Term v5.58, aus Zarattini/Mele/Aziz 2025 und Panchal 2026):
    VIX ≥ VIX3M (Backwardation) → keine neuen Longs (0) · eVRP ≤ 0 → ½ · sonst 1 · VIX > 30 → höchstens ½ ·
    Shorts immer ½. Ohne Daten (kein VIX3M und kein eVRP) → 1. Krypto → 1 (keine VIX-Struktur)."""
    if crypto:
        return 1.0
    t, e, v = ms.get("term", np.nan), ms.get("evrp", np.nan), ms.get("vix", np.nan)
    m = 1.0
    if t == t and t >= 1.0:
        m = 0.0
    elif e == e and e <= 0:
        m = 0.5
    if v == v and v > REGIME_VIX_CAP:
        m = min(m, 0.5)
    if not long_:
        m = 0.5
    return float(m)
