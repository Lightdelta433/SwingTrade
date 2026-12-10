"""Bir backtest çalıştırması: evren → veri → sinyal → filtre → çıkış → işlemler → kennzahlen → rejim → kontroller
→ kayıt.

Lookahead kilidi (kennzahlen'e kadar): karar i. mumun kapanışında yalnız 0…i verisiyle; giriş i+1 açılışında; stop / hedef
mum içinde (açılış stopun ötesindeyse açılıştan = gap). Filtreler de yalnız sinyal gününe kadarki veriyle. Her çalıştırma
checks.py ile bunu kesilmiş veriyle doğrular.

Her sinyal işlem görür (pozisyon sayısı sınırı yok); aynı sembolde açık pozisyon varken yeni sinyal yok sayılır.

Hold-out kilidi: geliştirme dönemi işlemleri en geç dönemin son kapanışında kapanır; eğri, rejim tabloları, ex-post fazlar
ve sinyal sayıları yalnız geliştirme verisiyle hesaplanır. Hold-out sonuçları ayrı ("holdout") döner ve ayrı dosyada
(holdout.json.gz) saklanır — kullanıcı açana kadar ne arayüzde ne run.json / ledger'da görünür."""
import time

import numpy as np
import pandas as pd

from . import BTLAB_VERSION
from . import checks as chk
from . import config as C
from . import exits as ext
from . import filters as flt
from . import metrics as mt
from . import regime as rg
from . import strategies as stg
from . import universe as unv
from .data import calendar, fingerprint

WARMUP_DAYS = 460          # SMA200, 250 günlük kanal, Pattern breakout'un 252 mumluk penceresi
_GEN_CACHE = {}            # sinyal motoru önbelleği: yalnız filtre / çıkış değişirse sinyaller yeniden hesaplanmaz
_GEN_MAX = 1500


def _gen(key, df, sym, P, direction, ctx, i0, ctx_tag):
    """Aynı strateji + parametre + veri → aynı sinyaller (önbellekten). Anahtar veriyi de içerir (tarih aralığı, son kapanış)."""
    import json
    k = (key, json.dumps(P, sort_keys=True, default=str), direction, sym, str(df.index[0].date()),
         str(df.index[-1].date()), len(df), round(float(df["Close"].iloc[-1]), 6), int(i0), ctx_tag)
    g = _GEN_CACHE.get(k)
    if g is None:
        g = stg.make(key, df, sym, P, direction, ctx, i0)
        if len(_GEN_CACHE) >= _GEN_MAX:
            _GEN_CACHE.pop(next(iter(_GEN_CACHE)))
        _GEN_CACHE[k] = g
    return g


def _noop(*_a, **_k):
    pass


def run(cfg, source, store=None, parent=None, progress=None, source_tag="app", fetch_universe=True, run_checks=True):
    t_start = time.time()
    prog = progress or _noop
    cfg = C.normalize(cfg)
    key = cfg["strategy"]
    end = pd.Timestamp(source.last_date()).normalize()
    start = end - pd.DateOffset(years=int(cfg["years"]))
    prog(0.02, "Universe")
    uni = unv.resolve(cfg["universe"], start, end, cfg["tickers"], fetch=fetch_universe)
    tickers = list(uni.get("tickers") or [])
    crypto = bool(tickers) and all(t.endswith("-USD") for t in tickers)
    idx_sym = "BTC-USD" if crypto else uni["index"]
    fl = cfg["filters"]
    extra = [idx_sym] + ([] if crypto else ["^VIX", "SPY"]) + (["QQQ"] if key == "ai" else []) + \
        (["^VIX3M"] if fl["vix_term"] != "off" and not crypto else [])
    warm = start - pd.Timedelta(days=WARMUP_DAYS)
    prog(0.05, f"Prices for {len(tickers)} symbols")
    data = source.load(list(dict.fromkeys(tickers + extra)), warm, end,
                       progress=lambda f, s: prog(0.05 + 0.35 * f, s))
    idx_df = data.get(idx_sym) if data.get(idx_sym) is not None else data.get("SPY")
    if idx_df is None:
        raise RuntimeError(f"No price data for the market index {idx_sym}")
    vix_df = None if crypto else data.get("^VIX")
    qqq_df = data.get("QQQ") if key == "ai" else None
    have = [t for t in tickers if t in data and len(data[t]) > 60]
    closes = None
    if len(have) >= 20:
        closes = pd.DataFrame({t: data[t]["Close"] for t in have}).reindex(idx_df.index).ffill(limit=5)
    vix3m_df = data.get("^VIX3M") if fl["vix_term"] != "off" and not crypto else None
    market = flt.Market(idx_df, vix_df, closes, crypto, qqq_df if key == "ai" else None, p=fl, vix3m_df=vix3m_df)
    ctx = {"ai_regime": market.ai_regime}
    span = end - start
    cal = calendar({s_: data[s_] for s_ in have}, start, end)
    if not len(cal):
        cal = idx_df.index[(idx_df.index >= start) & (idx_df.index <= end)]
    hold_start = end + pd.Timedelta(days=1)
    if cfg["holdout"]:
        hs = cal[cal >= end - span * (cfg["holdout"] / 100.0)]
        hold_start = hs[0] if len(hs) else hold_start
    cal_dev = cal[cal < hold_start]
    dev_end = cal_dev[-1] if len(cal_dev) else end
    ic = idx_df["Close"]
    phases, xp_all = rg.expost_phases(ic[ic.index >= warm])
    phases_dev, xp_dev = (phases, xp_all) if not cfg["holdout"] else \
        rg.expost_phases(ic[(ic.index >= warm) & (ic.index <= dev_end)])
    members = uni.get("members")
    ctx_tag = "" if market.ai_regime is None else f"{len(market.ai_regime)}-{int(market.ai_regime.sum())}"
    blocked, h_blocked, nodata, n_eval = {}, {}, {}, 0
    trades = []
    n_sig, h_sig = 0, 0
    t_sig = time.time()
    vol_model = cfg["sizing"].get("model") == "vol"            # v1.5: volatilite hedefi için günlük gerçekleşen vola
    vt_n, ann_v = int(cfg["sizing"].get("vt_n", 90)), (365 if crypto else 252)
    for k, sym in enumerate(have):
        if k % 10 == 0:
            prog(0.40 + 0.40 * k / max(1, len(have)), f"Signals {k} / {len(have)} ({C.strat_label(key)})")
        df = data[sym]
        P = stg.strat_params(key, sym, cfg["params"])
        i0 = int(df.index.searchsorted(start))
        if i0 >= len(df) - 1:
            continue
        cap = int(df.index.searchsorted(hold_start)) - 1       # son geliştirme mumu
        sig = _realized_vol(df, vt_n, ann_v) if vol_model else None
        for Pv in stg.variants(key, P):                        # v1.5: ensemble = her lookback ayrı alt pozisyon
            try:
                G = _gen(key, df, sym, Pv, cfg["direction"], ctx, i0, ctx_tag)
            except Exception:
                continue
            i = i0
            while i < G.n - 1:
                sg = G.at(i)
                if not sg:
                    i += 1
                    continue
                is_dev = i + 1 <= cap
                bl = blocked if is_dev else h_blocked
                if is_dev:
                    n_sig += 1
                else:
                    h_sig += 1
                d = df.index[i]
                if members is not None and not unv.is_member(members, sym, d):
                    bl["not_in_index"] = bl.get("not_in_index", 0) + 1
                    i += 1
                    continue
                ms = market.state(d)
                sm = G.sma200[i]
                above = (G.c[i] > sm) if sm == sm else None
                a_i = G.atr_at(i)
                gap_atr = (G.o[i + 1] - G.c[i]) / a_i if a_i > 0 else 0.0
                stock = {"above": None, "atr_ratio": None}
                if fl["stock_trend"] != "off":
                    m_ = G.ma(fl["stock_trend"], fl["stock_n"])[i]
                    stock["above"] = bool(G.c[i] > m_) if m_ == m_ else None
                if fl["atr_regime"] != "off":
                    av_ = G.atr_avg(fl["atr_n"], fl["atr_avg_n"])[i]
                    stock["atr_ratio"] = float(G.atr_n(fl["atr_n"])[i] / av_) if av_ == av_ and av_ > 0 else None
                ok, why, nd = flt.allow(fl, sg["long"], ms, stock, gap_atr, crypto)
                if is_dev:
                    n_eval += 1
                    for k_ in nd:
                        nodata[k_] = nodata.get(k_, 0) + 1
                if not ok:
                    bl[why] = bl.get(why, 0) + 1
                    i += 1
                    continue
                px = G.o[i + 1]
                sd, tp1, tp2 = G.plan(sg, px)
                if sd <= 0:
                    bl["plan"] = bl.get("plan", 0) + 1
                    i += 1
                    continue
                sim_ = ext.simulate(G, i, sg, sd, tp1, tp2, cfg["exits"], last=cap if is_dev else None,
                                    opp=(lambda j, _l=sg["long"]: G.opposite(j, _l)))
                if sim_ is None:
                    bl["plan"] = bl.get("plan", 0) + 1
                    i += 1
                    continue
                parts, xi, stop0, sd2 = sim_
                tr = _trade(cfg, G, sym, i, sg, parts, xi, stop0, sd2, ms, above, gap_atr,
                            xp_dev if is_dev else xp_all, crypto, market, sig)
                tr["period"] = "dev" if is_dev else "holdout"
                trades.append(tr)
                i = (xi - 1) if parts[-1][3] == "Reverse" else max(xi, i + 1)   # ters sinyal: aynı açılışta yeni giriş
    t_sig = time.time() - t_sig
    prog(0.82, "Equity curve and figures")
    dev = [t for t in trades if t["period"] == "dev"]
    hold = [t for t in trades if t["period"] == "holdout"]
    ann = 365 if crypto else 252
    cal_dev = cal_dev if len(cal_dev) else cal
    sz_run = _sizing_run(cfg, key, have)
    rets, gross, took = mt.side_returns(dev, cal_dev, sz_run)
    res_dev = _side_kpis(dev, took, rets, ann)
    _mark_taken(dev, took["all"])
    res_dev["exposure"], open_cnt = mt.exposure(took["all"], cal_dev)   # v1.4: yalnız hesabın açtığı pozisyonlar
    if gross is not None:
        res_dev["exposure"].update(avg_gross=float(gross.mean()), max_gross=float(gross.max()))
    res_dev["pnl_per_trade_amount"] = float(cfg["sizing"]["amount"])
    hold_out = None
    if cfg["holdout"]:
        hold_out = {"start": str(hold_start.date()), "end": str(end.date()), "signals": h_sig, "blocked": h_blocked,
                    "metrics": None, "trades": trades_frame(hold), "equity": None}
        cal_h = cal[cal >= hold_start]
        if hold and len(cal_h):
            rh, _g, took_h = mt.side_returns(hold, cal_h, sz_run)
            hm = _side_kpis(hold, took_h, rh, ann)
            _mark_taken(hold, took_h["all"])
            hm["exposure"], _ = mt.exposure(took_h["all"], cal_h)
            hm["pnl_per_trade_amount"] = float(cfg["sizing"]["amount"])
            hold_out["metrics"] = hm
            hold_out["equity"] = pd.DataFrame({s: (1 + rh[s]).cumprod() * 100.0
                                               for s in ("all", "long", "short")}).round(3)
    equity = pd.DataFrame({s: (1 + rets[s]).cumprod() * 100.0 for s in ("all", "long", "short")})
    equity["drawdown"] = ((equity["all"] / equity["all"].cummax()) - 1.0) * 100.0
    equity["open_positions"] = open_cnt.reindex(equity.index).fillna(0).astype(int)
    equity = equity.round(3)
    # DSR — denemeler: aynı strateji + evren için kayıtlı çalıştırmalar (bu dahil)
    n_trials, var_sr = 1, 0.0
    if store is not None:
        try:
            led = store.ledger()
            same = led[(led["strategy"] == key) & (led["universe"] == cfg["universe"])]
            srs = list(pd.to_numeric(same.get("sr_period", pd.Series(dtype=float)), errors="coerce").dropna())
            srs.append(res_dev["all"].get("sr_period", 0.0))
            n_trials = len(srs)
            var_sr = float(np.var(srs, ddof=1)) if len(srs) > 1 else 0.0
        except Exception:
            pass
    a = res_dev["all"]
    res_dev["dsr"] = mt.deflated_sharpe(a.get("sr_period", 0.0), a.get("periods", 0), a.get("skew", 0.0),
                                        a.get("kurt", 3.0), n_trials, var_sr)
    res_dev["n_trials"] = n_trials
    prog(0.88, "Regime analysis")
    mats = {dim: rg.matrix(dev, dim) for dim in rg.DIMS}
    gaps = rg.gap_stats(dev)
    sugg = rg.suggestions(dev, mats, gaps, cfg, crypto)
    lag = rg.detection_lag([p for p in phases_dev if p[1] >= start], ic[ic.index <= dev_end],
                           market.bull[market.bull.index <= dev_end])
    reg = {"matrices": mats, "gaps": gaps, "bull_bear": rg.bull_bear_table(mats), "phases": lag,
           "vol_name": market.vol_name, "index": idx_sym}
    checks = {}
    if run_checks:
        prog(0.92, "Lookahead test")
        checks = _checks(cfg, key, data, have, trades, ctx, start, idx_df, vix_df, closes, crypto, qqq_df, vix3m_df)
    checks["holdout_seal"] = _seal(dev, equity, hold_start, dev_end, bool(cfg["holdout"]))
    if "lookahead_ok" in checks:
        checks["lookahead_ok"] = bool(checks["lookahead_ok"]) and bool(checks["holdout_seal"]["ok"])
    prog(0.97, "Saving")
    created = pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d %H:%M UTC")
    rid = pd.Timestamp.now(tz="UTC").strftime("%Y%m%d-%H%M%S") + f"-{key}-{C.cfg_hash(cfg)}"
    change, n_changes = [], 0
    if parent is not None:
        dd = C.diff(parent["cfg"], cfg)
        n_changes = len(C.primary(parent["cfg"], cfg, dd))
        change = [{"key": k, "old": o, "new": n, "text": C.describe(k, o, n, cfg["strategy"])} for k, o, n in dd]
    rec = {
        "run_id": rid, "created": created, "source": source_tag, "btlab_version": BTLAB_VERSION,
        "engine_version": getattr(stg.en, "ENGINE_VERSION", ""), "cfg": cfg, "summary": C.summary(cfg),
        "parent": parent["run_id"] if parent is not None else "", "change": change, "n_changes": n_changes,
        "universe": {k: v for k, v in uni.items() if k not in ("members", "tickers")},
        "tickers_used": have, "tickers_missing": [t for t in tickers if t not in have][:400],
        "period": {"start": str(cal[0].date()) if len(cal) else str(start.date()), "end": str(end.date()),
                   "dev_end": str(dev_end.date()),
                   "holdout_start": str(hold_start.date()) if cfg["holdout"] else "", "holdout_pct": cfg["holdout"]},
        "data": {"source": source.name, "fingerprint": fingerprint(data), "symbols": len(data),
                 "prices": "Yahoo daily candles, auto_adjust=False (split-adjusted close, like Pulse)"},
        "metrics": {"dev": res_dev}, "holdout_viewed": False, "holdout_sealed": hold_out is not None,
        "signals": n_sig, "blocked": blocked, "regime": reg, "suggestions": sugg, "checks": checks,
        "warnings": _warnings(nodata, n_eval, cfg, crypto),
        "timing": {"total_s": round(time.time() - t_start, 1), "signals_s": round(t_sig, 1)},
    }
    rec["verdict"] = verdict(rec, parent)
    out = {"rec": rec, "trades": trades_frame(dev), "equity": equity, "holdout": hold_out}
    if store is not None:
        store.save_run(out)
    prog(1.0, "Done")
    return out


def _realized_vol(df, n, ann):
    """Kapanış i'de bilinen yıllık gerçekleşen volatilite (son n günlük log getirilerin std'si) — geleceğe bakmaz."""
    lr = np.log(df["Close"].astype(float)).diff()
    return (lr.rolling(int(n), min_periods=max(5, int(n) // 2)).std() * np.sqrt(ann)).to_numpy(float)


def _sizing_run(cfg, key, have):
    """Portföy modeli için ayarlar + çalıştırmaya ait sabitler: _slots = sembol sayısı × alt model sayısı (ensemble: 9),
    _rate = tek yön maliyet oranı (vol modelinde yeniden boyutlama maliyeti için)."""
    n_models = len(stg.variants(key, stg.strat_params(key, have[0], cfg["params"]))) if have else 1
    rate = (float(cfg["costs"]["comm"]) + float(cfg["costs"]["slip"])) / 100.0
    return dict(cfg["sizing"], _slots=max(1, len(have)) * max(1, n_models), _rate=rate)


def _side_kpis(trades, took, rets, ann):
    """all / long / short Kennzahlen. v1.4: Win rate, Profit factor, R, P/L ve işlem sayısı yalnız hesabın gerçekten açtığı
    işlemlerden (risk modelinde yer kalmadığı için alınmayan sinyaller artık sayılmaz); 'skipped' = alınmayan sinyaller."""
    out = {}
    for s in ("all", "long", "short"):
        sig = [t for t in trades if s == "all" or t["side"].lower() == s]
        out[s] = mt.kpis(took[s], rets[s], ann)
        out[s]["signals"] = len(sig)
        out[s]["skipped"] = len(sig) - len(took[s])
    return out


def _mark_taken(trades, took_all):
    ids = {id(t) for t in took_all}
    for t in trades:
        t["taken"] = id(t) in ids


def _vol_at(sig, j):
    if sig is None or j < 0 or j >= len(sig):
        return None
    v = float(sig[j])
    return round(v * 100.0, 2) if v == v and v > 0 else None      # % p.a.


def _rank_inputs(G, i, lng):
    """Sıralama girdileri, yalnız sinyal günü kapanışına kadarki veriyle: 63 günlük momentum (işlem yönünde, %) ve
    göreli hacim (sinyal günü hacmi ÷ önceki 20 günün ortalaması)."""
    c, v = G.c, G.v
    mom = None
    if i >= 63 and c[i - 63] > 0 and c[i] == c[i]:
        mom = (c[i] / c[i - 63] - 1.0) * 100.0 * (1.0 if lng else -1.0)
    rv = None
    if i >= 20:
        m = float(np.nanmean(v[i - 20:i]))
        if m > 0 and v[i] == v[i]:
            rv = float(v[i] / m)
    return mom, rv


def _trade(cfg, G, sym, i, sg, parts, xi, stop0, sd, ms, above, gap_atr, xp_lab, crypto, market, sig=None):
    d = G.dates
    lng = sg["long"]
    sgn = 1.0 if lng else -1.0
    ei = i + 1
    entry = float(G.o[ei])
    sz = cfg["sizing"]
    qty = float(sz["amount"]) / entry
    inv = flt.vol_scale(ms, crypto, sz["vs_target_rv"] if crypto else sz["vs_target"]) if sz["volscale"] == "on" else 1.0
    qty *= inv
    rate = (cfg["costs"]["comm"] + cfg["costs"]["slip"]) / 100.0
    costs = [(d[ei], rate * qty * entry)]
    gross, xp_sum, q_sum, extra = 0.0, 0.0, 0.0, 0.0
    pp, txt = [], []
    gap_exit, stop_exit = False, False
    for (j, px, q, why, gap, lvl) in parts:
        gross += sgn * qty * q * (px - entry)
        costs.append((d[j], rate * qty * q * px))
        xp_sum += q * px
        q_sum += q
        pp.append((d[j], float(px), float(q)))
        w = ext.why_text(G.key, why, cfg["exits"], G.P, lng)
        if why in ("TP1",) and len(parts) > 1:
            txt.append(f"{w} {q * 100:.0f} % @ {px:.2f} ({d[j].date()})")
        else:
            txt.append(w + (" — gap through the stop, filled at the open" if gap else ""))
        if why in ("SL", "BE", "Trail", "TrailLoss", "TrendStop"):
            stop_exit = True
            if gap and lvl is not None:
                gap_exit = True
                extra += sgn * qty * q * (px - lvl)
    cost = sum(c_ for _, c_ in costs)
    pnl = gross - cost
    notional = qty * entry
    last = parts[-1]
    if last[3] in ("Open", "End"):
        xt = "23:59 UTC (close)" if crypto else "16:00 (close)"
    elif last[4] or last[3] in ("Time", "MA", "Reverse", "TrendStop"):
        xt = "00:00 UTC (open)" if crypto else "09:30 (open)"
    else:
        xt = "intraday"
    hi = float(np.nanmax(G.h[ei:xi + 1]))
    lo = float(np.nanmin(G.l[ei:xi + 1]))
    mfe = (hi / entry - 1) * 100 if lng else (1 - lo / entry) * 100
    mae = (lo / entry - 1) * 100 if lng else (1 - hi / entry) * 100
    xl = xp_lab.asof(d[i]) if len(xp_lab) and d[i] >= xp_lab.index[0] else "Bull"
    mom, rv = _rank_inputs(G, i, lng)
    try:
        atr_i = float(G.atr_at(i))
    except Exception:
        atr_i = 0.0
    return {
        "ticker": sym, "side": "Long" if lng else "Short", "setup": sg.get("kind") or "",
        "signal_date": str(d[i].date()),
        "entry_date": str(d[ei].date()), "entry_time": "00:00 UTC (open)" if crypto else "09:30 (open)",
        "entry_price": entry, "entry_reason": sg.get("reason") or "",
        "stop": float(stop0), "exit_date": str(d[xi].date()), "exit_time": xt,
        "exit_price": xp_sum / q_sum if q_sum else float(G.c[xi]), "exit_reason": " → ".join(txt),
        "qty": float(qty), "notional": float(notional), "pnl": float(pnl),
        "pnl_pct": float(pnl / notional * 100) if notional else 0.0, "r_mult": float(pnl / (qty * sd)) if sd > 0 else 0.0,
        "days": int((d[xi] - d[ei]).days), "bars": int(xi - ei + 1), "mae_pct": float(mae), "mfe_pct": float(mfe),
        "reg_trend": ms["trend"], "reg_expost": xl, "reg_vol": ms["vol"], "vix": ms["vix"],
        "reg_breadth": ms["breadth"], "reg_chop": ms["chop"],
        "reg_stock": "n/a" if above is None else ("above" if above else "below"),
        "gap_entry_atr": float(gap_atr), "reg_gap_entry": "big (> 1 ATR)" if abs(gap_atr) > 1.0 else "small",
        "gap_exit": gap_exit, "costs": float(cost), "invest_frac": float(inv),
        "mom_63": None if mom is None else round(float(mom), 2), "rel_vol": None if rv is None else round(rv, 2),
        "taken": True, "_atr": atr_i if atr_i == atr_i else 0.0,
        "vol_entry": _vol_at(sig, i),
        "_sig": None if sig is None else {d[j]: _vol_at(sig, j - 1) for j in range(ei, xi + 1)},
        "_entry_ts": d[ei], "_exit_ts": d[xi], "_parts": pp, "_costs": costs, "_stop_exit": stop_exit, "_sd": float(sd),
        "_gap_extra": float(extra), "_path": [(d[j], float(G.c[j])) for j in range(ei, xi + 1)],
    }


TRADE_COLS = ["ticker", "side", "setup", "entry_date", "entry_time", "entry_price", "entry_reason", "exit_date",
              "exit_time", "exit_price", "exit_reason", "qty", "notional", "pnl", "pnl_pct", "r_mult", "days", "bars",
              "stop", "signal_date", "mae_pct", "mfe_pct", "period", "reg_trend", "reg_expost", "reg_vol", "vix",
              "reg_breadth", "reg_chop", "reg_stock", "gap_entry_atr", "gap_exit", "costs",
              "taken", "mom_63", "rel_vol", "vol_entry"]     # v1.4: taken = hesap bu sinyali açtı mı (risk modelinde yer yoksa False)


def trades_frame(trades):
    if not trades:
        return pd.DataFrame(columns=TRADE_COLS)
    df = pd.DataFrame([{k: t.get(k) for k in TRADE_COLS} for t in trades])
    return df.sort_values(["entry_date", "ticker"]).reset_index(drop=True)


def _checks(cfg, key, data, have, trades, ctx, start, idx_df, vix_df, closes, crypto, qqq_df, vix3m_df=None):
    by = {}
    for t in trades:
        by[t["ticker"]] = by.get(t["ticker"], 0) + 1
    picks = [s for s, _ in sorted(by.items(), key=lambda z: -z[1])][: (1 if key == "ai" else 3)]
    rest = [s for s in have if s not in picks]
    if rest:
        picks.append(rest[len(rest) // 2])
    out = {}
    try:
        out["lookahead_signals"] = chk.lookahead_signals(
            key, data, lambda s: stg.strat_params(key, s, cfg["params"]), cfg["direction"], ctx,
            lambda df: int(df.index.searchsorted(start)), picks[: (2 if key == "ai" else 4)],
            window=60 if key == "ai" else 120)
    except Exception as ex:
        out["lookahead_signals"] = {"ok": False, "text": f"Lookahead test failed to run ({type(ex).__name__}: {ex})"}
    try:
        out["lookahead_filters"] = chk.lookahead_market(
            chk.market_builder(vix_df, closes, crypto, qqq_df, cfg["filters"], vix3m_df), idx_df)
    except Exception as ex:
        out["lookahead_filters"] = {"ok": False, "text": f"Filter test failed to run ({type(ex).__name__}: {ex})"}
    out["execution"] = chk.execution(trades, data)
    out["data"] = chk.data_quality(data, None)
    out["sample"] = chk.sample_size([t for t in trades if t["period"] == "dev"])
    out["lookahead_ok"] = bool(out["lookahead_signals"].get("ok")) and bool(out["lookahead_filters"].get("ok")) \
        and bool(out["execution"].get("ok"))
    return out


def _warnings(nodata, n_eval, cfg, crypto):
    """Veri olmadığı için çoğu sinyalde çalışamayan filtreler (ör. VIX3M eksik) — sonuç bu filtreyi test etmiş sayılmaz."""
    out = []
    for k, v in nodata.items():
        share = 100.0 * v / max(1, n_eval)
        if share >= 5:
            f = C.field("filters", k)
            out.append(f"{f['label'] if f else k}: no data for {share:.0f} % of the signals — the filter did not act there"
                       + (" (VIX3M prices missing)" if k == "vix_term" else ""))
    return out


def _seal(dev, equity, hold_start, dev_end, has_hold):
    """Hold-out mührü: hiçbir geliştirme işlemi ve eğri noktası hold-out başlangıcına dokunmamalı."""
    if not has_hold:
        return {"ok": True, "text": "No hold-out period — the whole period is used for development"}
    late = [t for t in dev if t["_exit_ts"] >= hold_start or t["_entry_ts"] >= hold_start]
    eq_late = int((equity.index >= hold_start).sum()) if len(equity) else 0
    ok = not late and eq_late == 0
    txt = (f"Hold-out sealed: no development trade or curve point uses data after {dev_end.date()}" if ok else
           f"Hold-out NOT sealed: {len(late)} trade(s) / {eq_late} curve point(s) after {dev_end.date()}")
    return {"ok": ok, "text": txt}


def verdict(rec, parent):
    """Ebeveynle (tek değişiklik) kıyas: 'better' / 'worse' / 'mixed' / 'baseline' / 'not comparable'."""
    if parent is None:
        return "baseline"
    if rec.get("n_changes", 0) != 1:
        return "not comparable (more than one change)"
    if any(c_["key"] in C.SCOPE_KEYS for c_ in rec.get("change", [])):
        return "not comparable (different period or universe)"
    a = rec["metrics"]["dev"]["all"]
    b = (parent.get("metrics") or {}).get("dev", {}).get("all", {})
    if not a.get("trades") or not b.get("trades"):
        return "mixed"
    s_up = a.get("sharpe", 0) > b.get("sharpe", 0) + 0.05
    s_dn = a.get("sharpe", 0) < b.get("sharpe", 0) - 0.05
    pf_up = a.get("profit_factor", 0) > b.get("profit_factor", 0)
    dd_ok = a.get("max_drawdown", 0) >= b.get("max_drawdown", 0) - 2.0
    if s_up and pf_up and dd_ok:
        return "better"
    if s_dn and not pf_up:
        return "worse"
    return "mixed"
