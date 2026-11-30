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
ICHI_PRESETS = {"9/26/52": (9, 26, 52), "10/30/60": (10, 30, 60), "20/60/120": (20, 60, 120)}


def strat_params(key, sym, cfg_params):
    """engine parametreleri + arayüzde seçilen değerler."""
    p = dict(cfg_params or {})
    if key == "ichimoku":
        pre = p.pop("preset", "market")
        if pre == "market":
            P = (en.ichi_market_params(sym, en.ICHI_BOT_BTC, en.ICHI_BOT_MODE) if sym == "BTC-USD"
                 else en.strat_params("ichimoku", {}))
        else:
            t_, k_, s_ = ICHI_PRESETS[pre]
            P = en.strat_params("ichimoku", {"tenkan": t_, "kijun": k_, "senkou": s_})
        P = dict(P)
        P.update({"bounce": int(p.get("bounce", P.get("bounce", 1))), "max_atr": float(p.get("max_atr", P["max_atr"])),
                  "mode": 0})
        return P
    if key == "ai":
        return {"min_rr": float(p.get("min_rr", 1.5))}
    return dict(en.strat_params(key, p))


def make(key, df, sym, P, direction="both", ctx=None, i_from=0):
    if key == "ai":
        return AIGen(df, sym, P, ctx, i_from)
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


class Gen(_Base):
    def __init__(self, df, key, P, direction="both", sym=""):
        self._arrays(df)
        self.key, self.P, self.sym = key, P, sym
        self.side_long = direction in ("both", "long")
        self.side_short = direction in ("both", "short") and key in ("donchian2", "ichimoku", "divergence")
        if key == "ichimoku":
            self.rule_l, self.rule_s = en._ichi_rule_masks(df, P)
            self.ichi = en.ichimoku_series(df, P["tenkan"], P["kijun"], P["senkou"])
            self.ages_l = en.ichi_kumo_ages(self.ichi, False)
            self.ages_s = en.ichi_kumo_ages(self.ichi, True)
        else:
            self.ichi = None
        self.s = en.donchian_series(df, P["n_trend"], P["n_entry"], P["n_exit"]) if key == "donchian2" else None
        self.wts = en.wavetrend_series(df, P) if key == "wavetrend" else None
        self.dctx = en.div_context(df, P) if key == "divergence" else None
        if self.dctx is not None:
            self.d_bull, self.d_bear, self.d_det = en.div_scan(self.dctx, P, int(P["prd"]) + 7, self.n - 1)

    def at(self, i):
        key, P, c, h, l, v = self.key, self.P, self.c, self.h, self.l, self.v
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

    def plan(self, sg, px):
        return plan(sg, px, self.P)


class AIGen(_Base):
    """Pattern breakout (Pulse AI botu): aday günlerde en.ai_evaluate son 252 mum üzerinde (botun period='1y' gibi),
    en.bot_signal_ai kararı; strateji kuralı olarak piyasa filtresi (SPY ve QQQ EMA50 üstünde) ve min. R/R."""
    key = "ai"

    def __init__(self, df, sym, P, ctx, i_from=0):
        self._arrays(df)
        self.sym, self.P = sym, P
        self.mkt = ctx.get("ai_regime") if ctx else None
        self.cfg = en.bot_cfg({"need_c15": False, "regime": True, "min_rr": 1.0, "max_chase": 1.0})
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
            self.cands[i] = {"stop": float(s["stop"]), "tp1": float(s["tp1"]), "tp2": float(s["tp2"]),
                             "atr": float(s.get("atr") or 0.0), "name": b.get("name") or "Pattern",
                             "state": b.get("state") or "", "rr1": float((r.get("plan") or {}).get("rr1") or 0.0),
                             "score": r.get("score")}

    def at(self, i):
        cd = self.cands.get(i)
        if not cd or cd["rr1"] < float(self.P.get("min_rr", 1.5)):
            return None
        if self.mkt is not None and not asof_true(self.mkt, self.dates[i]):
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
