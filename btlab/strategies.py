"""Sinyaller — Pulse ile birebir aynı kurallar (engine.py). Gen.at(i): i. mumun KAPANIŞINDA, yalnız 0…i verisiyle
verilen karar → dict veya None. Giriş her zaman bir sonraki mumun açılışında (sim.py).

Dict alanları: long, stop, tp1, tp2 (strateji hedefleri; 'div' / 'r' = girişte hesaplanır), reason (okunur gerekçe),
kind (kurulum adı)."""
import os
import sys

import numpy as np
import pandas as pd

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
import engine as en  # noqa: E402

AI_WIN = 252
PUBLIC = ("rsi2", "double7", "ibs", "turn_month", "sector_trend", "ath_trend")     # v1.9: btlab/public.py
TRADERS = ("qm_breakout", "qm_ep", "qm_bounce", "qm_parabolic", "qm_lostmo",       # v2.0: btlab/traders.py
           "ml_pullback", "ml_bounce", "ml_parabolic", "ml_pullshort", "ml_fakeout")
ICHI_PRESETS = {"9/26/52": (9, 26, 52), "10/30/60": (10, 30, 60), "20/60/120": (20, 60, 120)}


CT_LOOKBACKS = (5, 10, 20, 30, 60, 90, 150, 250, 360)     # Zarattini, Pagani & Barbon (2025)


TF_NAME = {"5m": "5-min", "15m": "15-min", "30m": "30-min", "1h": "1-hour", "4h": "4-hour", "1d": "daily"}


def timeframe(key, cfg_params):
    """v1.6: mum aralığı — yalnız Cloud breakout gün içi mumlarla çalışabilir, diğerleri günlük."""
    if key == "cloud_bo":
        tf = str((cfg_params or {}).get("tf", "4h"))
        return tf if tf in TF_NAME else "4h"              # auch "4h1d" (v2.7): Raster = 4-Stunden-Kerzen
    if key == "orb_retest":           # v1.8: Opening-Range-Retest nur gün içi
        tf = str((cfg_params or {}).get("tf", "5m"))
        return tf if tf in ("5m", "15m", "30m", "1h") else "5m"
    if key in TRADERS:                # v2.0: Scan / Setup täglich, Einstieg wahlweise auf kleineren Kerzen
        tf = str((cfg_params or {}).get("tf", "1d"))
        return tf if tf in TF_NAME else "1d"
    return "1d"


def variants(key, P):
    """Bir sembol için alt modeller: Crypto trend ensemble = 9 lookback, her biri ayrı alt pozisyon; diğerleri [P]."""
    if key == "crypto_trend":
        lb = str(P.get("lookbacks", "paper"))
        ns = CT_LOOKBACKS if lb == "paper" else (int(lb),)
        return [dict(P, n=int(k)) for k in ns]
    if key == "cloud_bo" and P.get("mix"):       # v2.7: 4-Stunden- und Tageswolke nebeneinander, je eigene Position
        return [dict(P, sub="4h", size=P["size_4h"]), dict(P, sub="1d", tf="1d", size=P["size_1d"])]
    return [P]


def strat_params(key, sym, cfg_params):
    """engine parametreleri + arayüzde girilen değerler."""
    p = dict(cfg_params or {})
    if key == "cloud_bo":             # yalnız lab'de: Senkou A / B bulutu, mum sayıları seçilen aralıkta
        mix = {"mix": True, "size_1d": float(p.get("size_1d", 70.0)) / 100.0, "size_4h": float(p.get("size_4h", 30.0)) / 100.0} \
            if str(p.get("tf")) == "4h1d" else {}
        return {**mix, "tf": timeframe(key, p), "mode": str(p.get("mode", "any")), "min_in": int(p.get("min_in", 1)),
                "stage1": int(p.get("stage1", 0)), "exit": str(p.get("exit", "kijun")), "tenkan": int(p.get("tenkan", 9)),
                "kijun": int(p.get("kijun", 26)), "senkou": int(p.get("senkou", 52)), "lag": int(p.get("lag", 26)),
                "stop_line": str(p.get("stop_line", "near")), "stop_pct": float(p.get("stop_pct", 1.0)),
                "stop_trail": str(p.get("stop_trail", "on"))}
    if key in ("vix_etn", "orb_retest", "vp_macd", "kama"):     # v1.8: Studien-Strategien (btlab/paper.py)
        from . import paper
        return paper.params(key, p)
    if key in PUBLIC:                 # v1.9: öffentlich getestete Strategien (btlab/public.py)
        from . import public
        return public.params(key, p)
    if key in TRADERS:                # v2.0: Qullamaggie / Martin Luk (btlab/traders.py)
        from . import traders
        return traders.params(key, p)
    if key == "crypto_trend":         # yalnız lab'de; n = tek generator için (ensemble'da variants() n'i değiştirir)
        lb = str(p.get("lookbacks", "paper"))
        return {"lookbacks": lb, "n": 20 if lb == "paper" else int(lb)}
    if key == "donch_atr":            # yalnız lab'de (engine'de yok)
        return {k: (int(v) if k in ("n_entry", "ema_n", "atr_n", "atr_avg_n", "reverse") else float(v)) for k, v in p.items()}
    if key == "ichimoku":
        pre = p.pop("preset", "market")
        tk = {k: p.pop(k) for k in ("tenkan", "kijun", "senkou") if k in p}
        if pre == "market":
            P = (en.ichi_market_params(sym, getattr(en, "ICHI_BOT_BTC", "btc1030"), getattr(en, "ICHI_BOT_MODE", 0))
                 if sym == "BTC-USD" else en.strat_params("ichimoku", {}))
        elif pre == "custom":
            P = en.strat_params("ichimoku", tk)
        else:
            t_, k_, s_ = ICHI_PRESETS[pre]
            P = en.strat_params("ichimoku", {"tenkan": t_, "kijun": k_, "senkou": s_})
        P = dict(P)
        P.update({"bounce": int(p.get("bounce", P.get("bounce", 1))), "max_atr": float(p.get("max_atr", P["max_atr"])),
                  "mode": 0})
        if float(p.get("adx_min", 0) or 0) > 0:
            P["adx_min"] = float(p["adx_min"])
        return P
    if key == "ai":
        return {"min_rr": float(p.get("min_rr", 1.5)), "buf_atr": float(p.get("buf_atr", 0.0) or 0.0),
                "chase_atr": float(p.get("chase_atr", 0.0) or 0.0), "close_pos": float(p.get("close_pos", 0.0) or 0.0)}
    return dict(en.strat_params(key, p))


def make(key, df, sym, P, direction="both", ctx=None, i_from=0):
    if key == "ai":
        return AIGen(df, sym, P, ctx, i_from)
    if key in ("vix_etn", "orb_retest", "vp_macd", "kama"):
        from . import paper
        return paper.PaperGen(df, key, P, direction, sym, ctx)
    if key in PUBLIC:
        from . import public
        return public.PubGen(df, key, P, direction, sym)
    if key in TRADERS:
        from . import traders
        return traders.TraderGen(df, key, P, direction, sym, ctx)
    if key == "cloud_bo" and P.get("sub") == "1d":
        return CloudDay(df, key, P, direction, sym)
    return Gen(df, key, P, direction, sym)


class _Base:
    def _arrays(self, df):
        self.df = df
        self.n = len(df)
        self.dates = df.index
        self.o, self.h, self.l, self.c = (df[k].to_numpy(dtype=float) for k in ("Open", "High", "Low", "Close"))
        self.v = pd.to_numeric(df["Volume"], errors="coerce").fillna(0.0).to_numpy(float)
        self.av = en.atr(df, 14).to_numpy(dtype=float)
        self.sma200 = df["Close"].rolling(200, min_periods=200).mean().to_numpy(float)

    def atr_at(self, i):
        a = self.av[i]
        return a if a == a and a > 0 else self.c[i] * 0.02

    # ---- çıkış / filtre yardımcıları (hepsi geçmişe bakar, önbellekli)
    def atr_n(self, n):
        """Wilder ATR(n) (RMA) — TradingView ta.atr ile aynı."""
        cache = self.__dict__.setdefault("_atr_c", {})
        n = int(n)
        if n not in cache:
            cache[n] = self.av if n == 14 else en.atr(self.df, n).to_numpy(dtype=float)
        return cache[n]

    def atr_avg(self, n, m):
        cache = self.__dict__.setdefault("_atra_c", {})
        k = (int(n), int(m))
        if k not in cache:
            cache[k] = pd.Series(self.atr_n(n)).rolling(int(m), min_periods=int(m)).mean().to_numpy(float)
        return cache[k]

    def ma(self, kind, n):
        cache = self.__dict__.setdefault("_ma_c", {})
        k = (kind, int(n))
        if k not in cache:
            c = self.df["Close"].astype(float)
            s = c.ewm(span=int(n), adjust=False).mean() if kind == "ema" else c.rolling(int(n), min_periods=int(n)).mean()
            cache[k] = s.to_numpy(float)
        return cache[k]

    def opposite(self, j, long_):
        """j. kapanışta ters yönde (ham) sinyal var mı? — 'Opposite signal' çıkışı için. Yön ayarından bağımsız."""
        if getattr(self, "key", "") == "ai":
            return False
        sl, ss = self.side_long, self.side_short
        self.side_long, self.side_short = (not long_), (long_ and self.can_short)
        try:
            s_ = self.at(j)
        finally:
            self.side_long, self.side_short = sl, ss
        return bool(s_) and s_["long"] != long_


class Gen(_Base):
    def __init__(self, df, key, P, direction="both", sym=""):
        self._arrays(df)
        self.key, self.P, self.sym = key, P, sym
        self.side_long = direction in ("both", "long")
        self.can_short = key in ("donchian2", "ichimoku", "divergence", "donch_atr", "cloud_bo")
        self.side_short = direction in ("both", "short") and self.can_short
        if key == "donch_atr":           # Poluri (2026): kanal kırılımı + EMA trendi + ATR rejimi
            H, L = df["High"].astype(float), df["Low"].astype(float)
            ne = int(P["n_entry"])
            self.d_hi = H.rolling(ne, min_periods=ne).max().shift(1).to_numpy(float)
            self.d_lo = L.rolling(ne, min_periods=ne).min().shift(1).to_numpy(float)
            en_ = int(P["ema_n"])
            self.d_ema = df["Close"].astype(float).ewm(span=en_, adjust=False).mean().to_numpy(float) if en_ > 0 else None
            self.d_atr = self.atr_n(P["atr_n"])
            self.d_avg = self.atr_avg(P["atr_n"], P["atr_avg_n"]) if int(P["atr_avg_n"]) > 0 else None
        if key == "crypto_trend":        # N günlük kapanış kanalı; orta nokta = trailing stop (Zarattini 2025)
            n_ = int(P.get("n", 20))
            cl = df["Close"].astype(float)
            self.t_hi = cl.rolling(n_, min_periods=n_).max().to_numpy(float)
            self.t_lo = cl.rolling(n_, min_periods=n_).min().to_numpy(float)
            self.t_mid = (self.t_hi + self.t_lo) / 2.0
        if key == "ichimoku":
            self.rule_l, self.rule_s = en._ichi_rule_masks(df, P)
            self.ichi = en.ichimoku_series(df, P["tenkan"], P["kijun"], P["senkou"])
            self.ages_l = en.ichi_kumo_ages(self.ichi, False)
            self.ages_s = en.ichi_kumo_ages(self.ichi, True)
        elif key == "cloud_bo":
            self.ichi = ichimoku_tv(df, P["tenkan"], P["kijun"], P["senkou"], P.get("lag", 26))
            self._cloud_prep()
        else:
            self.ichi = None
        self.s = en.donchian_series(df, P["n_trend"], P["n_entry"], P["n_exit"]) if key == "donchian2" else None
        self.wts = en.wavetrend_series(df, P) if key == "wavetrend" else None
        self.dctx = en.div_context(df, P) if key == "divergence" else None
        if self.dctx is not None:
            self.d_bull, self.d_bear, self.d_det = en.div_scan(self.dctx, P, int(P["prd"]) + 7, self.n - 1)

    def at(self, i):
        key, P, c, h, l, v = self.key, self.P, self.c, self.h, self.l, self.v
        if key == "donch_atr":
            return self._donch_atr(i)
        if key == "crypto_trend":
            return self._ctrend(i)
        if key == "cloud_bo":
            sg = self._cloud(i)
            if sg and P.get("sub"):                       # v2.7: Größe und Name der Teilposition
                sg["size"], sg["kind"] = float(P.get("size", 1.0)), f"{sg['kind']} · {P['sub'].upper()}"
            return sg
        if key == "donchian2":
            s, nx = self.s, P["n_exit"]
            if self.side_long and s["dir"][i] == 1 and s["hi_e"][i] == s["hi_e"][i] and c[i] > s["hi_e"][i]:
                return {"long": True, "stop": float(np.nanmin(l[max(0, i - nx + 1):i + 1])), "tp1": None, "tp2": None,
                        "kind": "Channel breakout",
                        "reason": (f"Close {c[i]:.2f} above the {P['n_entry']}-day high {s['hi_e'][i]:.2f} · "
                                   f"{P['n_trend']}-day trend up")}
            if self.side_short and s["dir"][i] == -1 and s["lo_e"][i] == s["lo_e"][i] and c[i] < s["lo_e"][i]:
                return {"long": False, "stop": float(np.nanmax(h[max(0, i - nx + 1):i + 1])), "tp1": None, "tp2": None,
                        "kind": "Channel breakdown",
                        "reason": (f"Close {c[i]:.2f} below the {P['n_entry']}-day low {s['lo_e'][i]:.2f} · "
                                   f"{P['n_trend']}-day trend down")}
            return None
        if key == "ichimoku":
            ichi, a = self.ichi, self.atr_at(i)
            kij = ichi["kij"][i]
            if not en._ok(kij):
                return None
            tag = f"{P['tenkan']}/{P['kijun']}/{P['senkou']}"
            if self.side_long and self.rule_l[i]:
                fresh = en.ichi_fresh_trigger(ichi, self.ages_l, self.rule_l, self.av, P, i)
                bnc = bool(P["bounce"]) and en._ichi_trend_ok(ichi, i) and en._ichi_bounce(ichi, i)
                if (fresh or bnc) and (c[i] - kij) <= float(P["max_atr"]) * a:
                    return {"long": True, "stop": float(kij - 0.25 * a), "tp1": None, "tp2": None,
                            "kind": "Kumo breakout" if fresh else "Kijun bounce",
                            "reason": (f"Close {c[i]:.2f} above the cloud, Tenkan above Kijun ({tag})" if fresh else
                                       f"Pullback to the Kijun {kij:.2f} in a running uptrend, close back above Tenkan ({tag})")}
            if self.side_short and self.rule_s[i]:
                fresh = en.ichi_fresh_trigger(ichi, self.ages_s, self.rule_s, self.av, P, i, True)
                bnc = bool(P["bounce"]) and en._ichi_trend_ok(ichi, i, True) and en._ichi_bounce(ichi, i, True)
                if (fresh or bnc) and (kij - c[i]) <= float(P["max_atr"]) * a:
                    return {"long": False, "stop": float(kij + 0.25 * a), "tp1": None, "tp2": None,
                            "kind": "Kumo breakdown" if fresh else "Kijun bounce (short)",
                            "reason": (f"Close {c[i]:.2f} below the cloud, Tenkan below Kijun ({tag})" if fresh else
                                       f"Rally to the Kijun {kij:.2f} in a running downtrend, close back below Tenkan ({tag})")}
            return None
        if key == "wavetrend":
            w = self.wts
            if not (self.side_long and en._wt_sig_at(w, i, P)):
                return None
            a = self.atr_at(i)
            mid_, up_ = w["mid"][i], w["up"][i]
            if not (en._ok(mid_) and en._ok(up_)):
                return None
            lo0 = float(np.nanmin(l[max(0, i - 4):i + 1]))
            vr = (w["v"][i] / w["vavg"][i]) if en._ok(w["vavg"][i]) and w["vavg"][i] > 0 else float("nan")
            return {"long": True, "stop": float(lo0 - 0.25 * a), "tp1": float(mid_), "tp2": float(up_),
                    "kind": "WaveTrend cross",
                    "reason": (f"WaveTrend crosses up from oversold (wt1 {w['wt1'][i]:.0f}, level −{P['os']}) · "
                               f"volume {vr:.1f}× average · targets: mid band {mid_:.2f}, upper band {up_:.2f}")}
        if key == "divergence":
            sg = en.div_signal_at(i, self.dctx, P, self.d_bull, self.d_bear, self.d_det)
            if not sg:
                return None
            side, hits = sg
            if (side > 0 and not self.side_long) or (side < 0 and not self.side_short):
                return None
            pk = en.div_pack(i, side, hits, self.dctx, self.av)
            inds = [x["ind"] for x in hits]
            return {"long": side > 0, "stop": pk["stop"], "tp1": "div", "tp2": None, "neck": pk["neck"],
                    "atr": pk["atr"], "kind": "Bullish divergence" if side > 0 else "Bearish divergence",
                    "reason": (f"{'Bullish' if side > 0 else 'Bearish'} divergence on {len(inds)} indicators "
                               f"({', '.join(inds[:6])}{' …' if len(inds) > 6 else ''})")}
        # flag
        if not self.side_long:
            return None
        g = en._flag_at(h, l, c, v, i - 1, P)
        if not g or not (c[i] > g["base_hi"]):
            return None
        base = v[max(0, i - 20):i]
        m = float(base.mean()) if len(base) else 0.0
        if not (m > 0 and v[i] / m >= float(P["vol_x"])):
            return None
        a = self.atr_at(i)
        return {"long": True, "stop": float(g["base_lo"] - 0.1 * a), "tp1": "r", "tp2": float(g["base_hi"] + g["pole_h"]),
                "kind": "Bull flag",
                "reason": (f"Breakout above the flag high {g['base_hi']:.2f} after a +{g['adv']:.0f} % pole · "
                           f"volume {v[i] / m:.1f}× the 20-day average")}

    def _ctrend(self, i):
        """Kapanış N günün en yüksek kapanışına eşit (yeni N günlük kapanış zirvesi) → long. İlk stop = kanal orta noktası."""
        hi, mid, c = self.t_hi[i], self.t_mid[i], self.c[i]
        n_ = int(self.P.get("n", 20))
        if not self.side_long or not (hi == hi and mid == mid) or c < hi - 1e-12 * max(1.0, abs(hi)):
            return None
        return {"long": True, "stop": float(mid), "tp1": None, "tp2": None, "kind": f"N={n_}",
                "reason": (f"Close {c:.2f} at a new {n_}-day closing high · trailing stop starts at the channel "
                           f"midpoint {mid:.2f}")}

    # ---- v1.6: Cloud breakout (sahibin stratejisi)
    def _cloud_prep(self):
        """Bulut (spa / spb bugüne kaydırılmış, geleceğe bakmaz) → her mum için: pos = +1 üstünde, −1 altında, 0 içinde,
        9 bulut yok; run = içerideki kesintisiz kapanış sayısı; frm = içeri girmeden önceki taraf (+1 / −1, 9 bilinmiyor)."""
        a_, b_, c = self.ichi["spa"], self.ichi["spb"], self.c
        ok = np.isfinite(a_) & np.isfinite(b_)
        self.cl_lo = np.where(ok, np.minimum(a_, b_), np.nan)
        self.cl_hi = np.where(ok, np.maximum(a_, b_), np.nan)
        pos = np.full(self.n, 9, dtype=np.int8)
        with np.errstate(invalid="ignore"):
            pos[ok & (c > self.cl_hi)] = 1
            pos[ok & (c < self.cl_lo)] = -1
            pos[ok & (c >= self.cl_lo) & (c <= self.cl_hi)] = 0
        run = np.zeros(self.n, dtype=np.int32)
        frm = np.full(self.n, 9, dtype=np.int8)
        r, f = 0, 9
        for j in range(self.n):
            if pos[j] == 0:
                if r == 0:
                    f = int(pos[j - 1]) if j > 0 and pos[j - 1] in (1, -1) else 9
                r += 1
                run[j], frm[j] = r, f
            else:
                r = 0
        self.cl_pos, self.cl_run, self.cl_from = pos, run, frm

    def cloud_level(self, j, long_):
        """Ana çıkışın j. kapanıştaki seviyesi (boyutlama için 0.25 ATR tampon): Kijun (işlem tarafındaysa, yoksa bulutun
        uzak kenarı) / bulutun yakın kenarı ('inside') / uzak kenarı ('far')."""
        mode = self.P.get("exit", "kijun")
        lo, hi, a = self.cl_lo[j], self.cl_hi[j], self.atr_at(j)
        if mode in ("kijun", "kijun_stop"):
            k = self.ichi["kij"][j]
            if long_:
                return float(k - 0.25 * a) if k == k and k < self.c[j] else float(lo - 0.25 * a)
            return float(k + 0.25 * a) if k == k and k > self.c[j] else float(hi + 0.25 * a)
        if mode == "inside":
            return float(hi - 0.25 * a) if long_ else float(lo + 0.25 * a)
        return float(lo - 0.25 * a) if long_ else float(hi + 0.25 * a)

    def cloud_stop(self, j, long_, stage=2):
        """v1.6.1 — sahibin stopu: bulut çizgisinin % X ötesi. Aşama 1: giriş tarafındaki kenar (long: bulutun altı);
        kırılım: 'near' = kırılan kenar (long: bulutun üstü), 'far' = bulutun öbür yanı. NaN = kapalı / bulut yok."""
        line = self.P.get("stop_line", "near")
        if line == "off" or j < 0:
            return np.nan
        p = float(self.P.get("stop_pct", 1.0)) / 100.0
        lo, hi = self.cl_lo[j], self.cl_hi[j]
        if long_:
            return float((lo if stage == 1 or line == "far" else hi) * (1.0 - p))
        return float((hi if stage == 1 or line == "far" else lo) * (1.0 + p))

    def _cloud(self, i):
        if i < 1:
            return None
        P, c = self.P, self.c[i]
        p, pp = int(self.cl_pos[i]), int(self.cl_pos[i - 1])
        f = int(P.get("stage1", 0))
        lo, hi = self.cl_lo[i], self.cl_hi[i]
        tag = f"{tv_tag(P)} · {TF_NAME.get(P.get('tf'), P.get('tf'))} candles"
        if p == 0 and pp in (1, -1):                      # aşama 1: buluta girdi → öbür yana geçiş beklentisi
            lng = pp == -1
            if f <= 0 or (lng and not self.side_long) or (not lng and not self.side_short):
                return None
            a = self.atr_at(i)
            stop = self.cloud_stop(i, lng, 1)                  # v1.6.1: bulut stopu, kapalıysa kenar ∓ 0.25 ATR
            if stop != stop:
                stop = lo - 0.25 * a if lng else hi + 0.25 * a
            return {"long": lng, "stop": float(stop), "tp1": None, "tp2": None, "stage": 1, "held0": f / 100.0,
                    "part": 1.0, "kind": "Stage 1 · into the cloud",
                    "reason": (f"Close {c:.2f} came back into the cloud from {'below' if lng else 'above'} "
                               f"({lo:.2f}–{hi:.2f}) · {f} % now, the rest after a close {'above' if lng else 'below'} "
                               f"the cloud ({tag})")}
        jump = p in (1, -1) and pp == -p and int(P.get("min_in", 1)) <= 0      # v2.7: Kerze springt durch die ganze Wolke
        if jump or (p in (1, -1) and pp == 0 and self.cl_run[i - 1] >= int(P.get("min_in", 1))):
            lng = p == 1
            frm = pp if jump else int(self.cl_from[i - 1])
            if P.get("mode") == "through" and frm != -p:
                return None
            if (lng and not self.side_long) or (not lng and not self.side_short):
                return None
            how = " · through" if frm == -p else (" · rejection" if frm == p else "")
            part = (100 - f) / 100.0 if f > 0 else 1.0
            n_in = int(self.cl_run[i - 1])
            stop = self.cloud_stop(i, lng, 2)
            if stop != stop:
                stop = self.cloud_level(i, lng)
            return {"long": lng, "stop": float(stop), "tp1": None, "tp2": None, "stage": 2, "held0": 1.0,
                    "part": part, "kind": ("Breakout" if lng else "Breakdown") + how,
                    "reason": (f"Close {c:.2f} {'above' if lng else 'below'} the cloud ({lo:.2f}–{hi:.2f}) "
                               + ("in one candle" if jump else f"after {n_in} close{'s' if n_in != 1 else ''} inside")
                               + (", entered from " + ("below" if frm == -1 else "above") if frm in (1, -1) else "")
                               + (f" · {100 - f} % (stage 1 was not open)" if f > 0 else "") + f" ({tag})")}
        return None

    def _donch_atr(self, i):
        P, c = self.P, self.c
        a = self.d_atr[i]
        if not (a == a and a > 0):
            return None
        avg = self.d_avg[i] if self.d_avg is not None else np.nan
        if self.d_avg is not None and not (avg == avg and a >= float(P["atr_ratio"]) * avg):
            return None
        ema = self.d_ema[i] if self.d_ema is not None else np.nan
        tag = (f" · ATR{int(P['atr_n'])} {a:.2f} ≥ {float(P['atr_ratio']):g} × its {int(P['atr_avg_n'])}-day average {avg:.2f}"
               if self.d_avg is not None else "")
        n_ = int(P["n_entry"])
        risk = float(P["stop_k"]) * a
        hi, lo = self.d_hi[i], self.d_lo[i]
        if self.side_long and hi == hi and c[i] > hi and (self.d_ema is None or c[i] > ema):
            return {"long": True, "stop": None, "risk": risk, "tp1": None, "tp2": None, "kind": f"{n_}-day breakout",
                    "reason": (f"Close {c[i]:.2f} above the {n_}-day high {hi:.2f}"
                               + (f" · above EMA{int(P['ema_n'])} {ema:.2f}" if self.d_ema is not None else "") + tag)}
        if self.side_short and lo == lo and c[i] < lo and (self.d_ema is None or c[i] < ema):
            return {"long": False, "stop": None, "risk": risk, "tp1": None, "tp2": None, "kind": f"{n_}-day breakdown",
                    "reason": (f"Close {c[i]:.2f} below the {n_}-day low {lo:.2f}"
                               + (f" · below EMA{int(P['ema_n'])} {ema:.2f}" if self.d_ema is not None else "") + tag)}
        return None

    def plan(self, sg, px):
        if sg.get("risk"):                       # risk = k × ATR (stop girişten hesaplanır)
            return float(sg["risk"]), None, None
        return plan(sg, px, self.P)


class CloudDay(Gen):
    """v2.7: Tageswolke auf 4-Stunden-Kerzen (Krypto, UTC-Tage). Signale und Schlusskurs-Regeln kommen aus Tageskerzen, die aus
    den 4-Stunden-Kerzen gebaut werden, und gelten erst mit der letzten Kerze des Tages (20:00–24:00). Ein- und Ausstiege laufen
    auf den 4-Stunden-Kerzen, damit beide Positionen auf demselben Raster liegen. dc[j] = letzter fertiger Tag am Schluss von j."""

    def __init__(self, df, key, P, direction="both", sym=""):
        self._arrays(df)
        self.key, self.P, self.sym, self.s, self.wts, self.dctx, self.can_short = key, P, sym, None, None, None, True
        self.side_long, self.side_short = direction in ("both", "long"), direction in ("both", "short")
        nd = df.index.normalize()
        self.eod_only = np.asarray(df.index.hour >= 20)
        days = df.groupby(nd).agg({"Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum"})
        if len(days) and not self.eod_only[-1]:
            days = days.iloc[:-1]                                # laufender Tag: noch keine Tageskerze
        self.day = Gen(days, key, P, direction, sym)
        dk = pd.DatetimeIndex(days.index).searchsorted(nd)
        self.dc = np.where(self.eod_only, dk, dk - 1)
        g = self.day
        self.ichi = {k: self._map(g.ichi[k]) for k in ("ten", "kij", "spa", "spb")}
        self.cl_lo, self.cl_hi, self.sma200 = self._map(g.cl_lo), self._map(g.cl_hi), self._map(g.sma200)
        on = np.minimum(dk, len(days) - 1)                       # nur für den Chart: Wolke des laufenden Tages (25 Tage alt)
        self.show_a, self.show_b = g.ichi["spa"][on], g.ichi["spb"][on]

    def _map(self, a):
        a = np.asarray(a, float)
        return np.where(self.dc >= 0, a[np.maximum(self.dc, 0)], np.nan)

    def at(self, i):
        if not self.eod_only[i] or self.dc[i] < 1:
            return None
        self.day.side_long, self.day.side_short = self.side_long, self.side_short
        return self.day.at(int(self.dc[i]))

    def atr_at(self, i):
        return self.day.atr_at(int(self.dc[i])) if self.dc[i] >= 0 else super().atr_at(i)

    def atr_n(self, n):
        return self._map(self.day.atr_n(n))

    def atr_avg(self, n, m):
        return self._map(self.day.atr_avg(n, m))

    def ma(self, kind, n):
        return self._map(self.day.ma(kind, n))

    def cloud_level(self, j, long_):
        return self.day.cloud_level(int(self.dc[j]), long_) if self.dc[j] >= 0 else np.nan

    def cloud_stop(self, j, long_, stage=2):
        return self.day.cloud_stop(int(self.dc[j]), long_, stage) if j >= 0 and self.dc[j] >= 0 else np.nan


_AI_CANDS = {}           # v1.7: (sembol, veri, pencere, engine sürümü) → Pattern breakout adayları
_AI_MAX = 3000


def _disk_path(kind, key):
    import hashlib
    d = os.environ.get("BTLAB_CACHE_DIR") or ""
    if not d:
        return None
    h = hashlib.sha1(repr(key).encode("utf-8")).hexdigest()[:20]
    return os.path.join(d, f"{kind}_{h}.pkl")


def disk_get(kind, key):
    """v1.7: optionaler Festplatten-Cache für Signale (nur wenn BTLAB_CACHE_DIR gesetzt ist) — für Rechner, auf denen
    ein Prozess nur kurz laufen darf (Cowork-VM: 3 Minuten je Aufruf). Schlüssel enthält Daten-Fingerabdruck und
    engine-Version; ein Treffer ist also dasselbe Ergebnis wie neu gerechnet."""
    import pickle
    p = _disk_path(kind, key)
    if not p or not os.path.exists(p):
        return None
    try:
        with open(p, "rb") as fh:
            k2, val = pickle.load(fh)
        return val if k2 == key else None
    except Exception:
        return None


def disk_put(kind, key, val):
    import pickle
    p = _disk_path(kind, key)
    if not p:
        return
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tmp = p + ".tmp"
        with open(tmp, "wb") as fh:
            pickle.dump((key, val), fh, protocol=4)
        os.replace(tmp, p)
    except Exception:
        pass


class AIGen(_Base):
    """Pattern breakout (Pulse AI botu): aday günlerde en.ai_evaluate son 252 mum üzerinde (botun period='1y' gibi),
    en.bot_signal_ai kararı; strateji kuralı olarak piyasa filtresi (SPY ve QQQ EMA50 üstünde) ve min. R/R."""
    key = "ai"
    can_short = False
    side_long, side_short = True, False

    def __init__(self, df, sym, P, ctx, i_from=0):
        self._arrays(df)
        self.sym, self.P = sym, P
        self.mkt = ctx.get("ai_regime") if ctx else None
        self.cfg = en.bot_cfg({"need_c15": False, "regime": True, "min_rr": 1.0, "max_chase": 1.0})
        # v1.7: Kandidaten hängen nur von Daten + Fenster ab (nicht von min_rr / Puffer / Chase / Schlusskerze) →
        # zwischengespeichert, eine Parameteränderung rechnet die teuren en.ai_evaluate-Aufrufe nicht neu
        ck = (sym, str(df.index[0].date()), str(df.index[-1].date()), len(df), round(float(df["Close"].iloc[-1]), 6),
              int(i_from), getattr(en, "ENGINE_VERSION", ""))
        hit = _AI_CANDS.get(ck)
        if hit is None:
            hit = disk_get("ai", ck)                  # v1.7: Festplatten-Cache (BTLAB_CACHE_DIR), z. B. Cowork-VM
            if hit is not None:
                _AI_CANDS[ck] = hit
        if hit is not None:
            self.cands = hit
            return
        c = df["Close"]
        flag = ((c > c.shift(1) * 1.0001) & (c >= 3.0) & (c > c.ewm(span=21, adjust=False).mean())
                & (c > c.ewm(span=50, adjust=False).mean())).to_numpy(bool)
        self.cands = {}
        for i in range(max(AI_WIN, i_from), self.n):
            if not flag[i]:
                continue
            try:
                r = en.ai_evaluate(sym, df.iloc[i - AI_WIN + 1:i + 1], side="long")
                s, _why = en.bot_signal_ai(r, self.cfg, True, False)
            except Exception:
                s = None
            if not s:
                continue
            b = r.get("best") or {}
            lv = b.get("level")
            self.cands[i] = {"stop": float(s["stop"]), "tp1": float(s["tp1"]), "tp2": float(s["tp2"]),
                             "atr": float(s.get("atr") or 0.0), "name": b.get("name") or "Pattern",
                             "state": b.get("state") or "", "rr1": float((r.get("plan") or {}).get("rr1") or 0.0),
                             "score": r.get("score"), "level": float(lv) if lv is not None else None,
                             "bars_since": int(b.get("bars_since") or 0)}
        if len(_AI_CANDS) >= _AI_MAX:
            _AI_CANDS.pop(next(iter(_AI_CANDS)))
        _AI_CANDS[ck] = self.cands
        disk_put("ai", ck, self.cands)

    def _rules26(self, i, cd):
        """v1.7 — Pulse-Regeln 2026/27 (nur frische Ausbrüche; Retests unberührt). Nur Daten bis zum Kapanış i."""
        buf, chase, cpos = (float(self.P.get(k, 0.0) or 0.0) for k in ("buf_atr", "chase_atr", "close_pos"))
        if cd.get("state") != "breakout" or not (buf > 0 or chase > 0 or cpos > 0):
            return True
        a, lv = cd.get("atr") or 0.0, cd.get("level")
        if a > 0 and lv is not None:
            ext = (self.c[i] - lv) / a
            if buf > 0 and ext < buf:
                return False
            if chase > 0 and ext > chase:
                return False
        if cpos > 0 and int(cd.get("bars_since") or 0) == 0:
            rng = self.h[i] - self.l[i]
            if rng > 0 and (self.c[i] - self.l[i]) / rng < cpos:
                return False
        return True

    def at(self, i):
        cd = self.cands.get(i)
        if not cd or cd["rr1"] < float(self.P.get("min_rr", 1.5)):
            return None
        if self.mkt is not None and not asof_true(self.mkt, self.dates[i]):
            return None
        if not self._rules26(i, cd):
            return None
        return {"long": True, "stop": cd["stop"], "tp1": cd["tp1"], "tp2": cd["tp2"], "atr": cd["atr"],
                "kind": cd["name"], "ai": True,
                "reason": (f"{cd['name']}{' (' + cd['state'] + ')' if cd['state'] else ''} · reward/risk "
                           f"{cd['rr1']:.1f} · score {cd['score']} · SPY and QQQ above EMA50")}

    def atr_at(self, i):
        cd = self.cands.get(i)
        return cd["atr"] if cd and cd["atr"] > 0 else super().atr_at(i)

    def plan(self, sg, px):
        if not (px > sg["stop"] and px < sg["tp1"]):
            return 0.0, None, None
        return px - sg["stop"], sg["tp1"], sg["tp2"]


def ichimoku_tv(df, tenkan=9, kijun=26, senkou=52, lag=26):
    """v1.6.1 — TradingView'ın yerleşik Ichimoku'su gibi: bulut (Senkou A / B) 'Lagging Span' − 1 mum ileri çizilir
    (26 → 25; engine.ichimoku_series Kijun kadar kaydırır). Bugünün bulut değeri = lag − 1 mum önce hesaplanan değer —
    geleceğe bakmaz. 'chikou' yalnız grafik için (kapanış lag − 1 mum geri), sinyallerde kullanılmaz."""
    H, L, C = df["High"].astype(float), df["Low"].astype(float), df["Close"].astype(float)

    def mid(n):
        n = max(1, int(n))
        return (H.rolling(n, min_periods=n).max() + L.rolling(n, min_periods=n).min()) / 2
    d = max(0, int(lag) - 1)
    ten, kij = mid(tenkan), mid(kijun)
    return {"ten": ten.to_numpy(float), "kij": kij.to_numpy(float), "spa": ((ten + kij) / 2).shift(d).to_numpy(float),
            "spb": mid(senkou).shift(d).to_numpy(float), "chikou": C.shift(-d).to_numpy(float), "disp": d}


def tv_tag(P):
    return f"{P['tenkan']}/{P['kijun']}/{P['senkou']}/{P.get('lag', 26)}"


def asof_true(series, date):
    """Tarih itibarıyla son bilinen değer True mu? (seri başlamadan önce → False)"""
    if series is None or not len(series) or pd.Timestamp(date) < series.index[0]:
        return False
    v = series.asof(pd.Timestamp(date))
    return bool(v) if v == v else False


def plan(sg, px, P):
    """Giriş fiyatı px (sonraki açılış) → (risk mesafesi sd, tp1, tp2) — en.backtest_strategy ile aynı. sd = 0 → işlem yok."""
    sd = (px - sg["stop"]) if sg["long"] else (sg["stop"] - px)
    tp1 = tp2 = None
    if not (sd > 0 and px > 0):
        return 0.0, None, None
    if sg["tp1"] == "div":
        if sd > float(P["risk_atr"]) * float(sg["atr"]):
            return 0.0, None, None
        tp1, tp2, _r = en.div_targets(1 if sg["long"] else -1, px, sg["stop"], sg["neck"], P)
    elif sg["tp1"] == "r":
        tp1 = px + float(P["tp1_r"]) * sd
        tp2 = sg["tp2"]
        if tp2 is not None:
            tp2 = max(tp2, px + (float(P["tp1_r"]) + 1.5) * sd)
    elif sg["tp1"] is not None:
        tp1 = max(float(sg["tp1"]), px + 0.6 * sd)
        tp2 = max(float(sg["tp2"]), tp1 + 0.8 * sd) if sg["tp2"] is not None else None
    else:
        tp2 = sg["tp2"]
    return sd, tp1, tp2
