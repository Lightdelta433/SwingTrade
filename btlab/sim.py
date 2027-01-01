"""Bir backtest çalıştırması: evren → veri → sinyal → filtre → çıkış → işlemler → kennzahlen → rejim → kontroller
→ kayıt.

Lookahead kilidi (kennzahlen'e kadar): karar i. mumun kapanışında yalnız 0…i verisiyle; giriş i+1 açılışında; stop / hedef
mum içinde (açılış stopun ötesindeyse açılıştan = gap). Filtreler de yalnız sinyal gününe kadarki veriyle. Her çalıştırma
checks.py ile bunu kesilmiş veriyle doğrular.

Her sinyal işlem görür (pozisyon sayısı sınırı yok); aynı sembolde açık pozisyon varken yeni sinyal yok sayılır.

Hold-out kilidi: geliştirme dönemi işlemleri en geç dönemin son kapanışında kapanır; eğri, rejim tabloları, ex-post fazlar
ve sinyal sayıları yalnız geliştirme verisiyle hesaplanır. Hold-out sonuçları ayrı ("holdout") döner ve ayrı dosyada
(holdout.json.gz) saklanır — kullanıcı açana kadar ne arayüzde ne run.json / ledger'da görünür."""
import sys
import time

import numpy as np
import pandas as pd

from . import BTLAB_VERSION
from . import checks as chk
from . import config as C
from . import earnings as ern
from . import exits as ext
from . import filters as flt
from . import metrics as mt
from . import regime as rg
from . import strategies as stg
from . import universe as unv
from .data import TF_LABEL, TF_SEC, IntradaySource, calendar, fingerprint

SUB_NAME = {"cloud": "Cloud", "donch": "Donchian"}      # v3.3: trend_duo
WARMUP_DAYS = 460          # SMA200, 250 günlük kanal, Pattern breakout'un 252 mumluk penceresi
_GEN_CACHE = {}            # sinyal motoru önbelleği: yalnız filtre / çıkış değişirse sinyaller yeniden hesaplanmaz
_GEN_MAX = 1500
_GEN_ROWS = 2_200_000     # v2.2: ~105 Bytes je Zeile → höchstens rund 230 MB (volle 1500 haben die Cloud-App neu gestartet)
BIG = 1200                 # v2.2: ab so vielen Aktien Signale nicht im Speicher halten
_GEN_BIG = 2               # v1.6: gün içi generator'lar büyük (15 dk × 10 yıl ≈ 350 bin mum) — en fazla 2 tanesi önbellekte


def _gen_key(key, df, sym, P, direction, i0, ctx_tag):
    import json
    return (key, json.dumps(P, sort_keys=True, default=str), direction, sym, str(df.index[0].date()),
            str(df.index[-1].date()), len(df), round(float(df["Close"].iloc[-1]), 6), int(i0), ctx_tag)


def _make_one(a):
    """v1.7: Prozess-Worker — ein Generator (für _prewarm)."""
    key, df, sym, P, direction, ctx, i0 = a
    try:
        return stg.make(key, df, sym, P, direction, ctx, i0)
    except Exception:
        return None


def _prewarm(key, cfg, data, have, start, ctx, ctx_tag, workers, prog=None, budget=None):
    """v1.7: fehlende Generatoren parallel bauen (ProcessPool) und in _GEN_CACHE legen — Ergebnis identisch mit dem
    seriellen Weg (gleicher Schlüssel, gleiche Funktion). Pattern-breakout-Kandidaten landen zusätzlich im
    Kandidaten-Cache, damit spätere Läufe mit anderen Regeln sie wiederverwenden."""
    from concurrent.futures import ProcessPoolExecutor
    jobs, keys = [], []
    for sym in have:
        df = data[sym]
        i0 = int(df.index.searchsorted(start))
        if i0 >= len(df) - 1:
            continue
        P = stg.strat_params(key, sym, cfg["params"])
        for Pv in stg.variants(key, P):
            gk = _gen_key(key, df, sym, Pv, cfg["direction"], i0, ctx_tag)
            if gk in _GEN_CACHE:
                continue
            if key == "ai":
                ck = (sym, str(df.index[0].date()), str(df.index[-1].date()), len(df),
                      round(float(df["Close"].iloc[-1]), 6), int(i0), getattr(stg.en, "ENGINE_VERSION", ""))
                if ck in stg._AI_CANDS:
                    continue
                hit = stg.disk_get("ai", ck)
                if hit is not None:
                    stg._AI_CANDS[ck] = hit
                    continue
            else:
                g0 = stg.disk_get("gen", gk)
                if g0 is not None:
                    _GEN_CACHE[gk] = g0
                    continue
            jobs.append((key, df, sym, Pv, cfg["direction"], ctx, i0))
            keys.append(gk)
    if not jobs:
        return 0
    import time as _t
    from concurrent.futures import as_completed
    t0, done = _t.time(), 0
    ex = ProcessPoolExecutor(max_workers=workers)
    try:
        futs = {ex.submit(_make_one, j): gk for j, gk in zip(jobs, keys)}
        for f in as_completed(futs):
            gk = futs[f]
            done += 1
            try:
                g = f.result()
            except Exception:
                g = None
            if g is not None:
                if len(_GEN_CACHE) >= _GEN_MAX:
                    _GEN_CACHE.pop(next(iter(_GEN_CACHE)))
                _GEN_CACHE[gk] = g
                if key == "ai" and getattr(g, "cands", None) is not None:
                    df = g.df
                    ck = (g.sym, str(df.index[0].date()), str(df.index[-1].date()), len(df),
                          round(float(df["Close"].iloc[-1]), 6), int(gk[8]), getattr(stg.en, "ENGINE_VERSION", ""))
                    stg._AI_CANDS[ck] = g.cands
                    stg.disk_put("ai", ck, g.cands)
                elif key != "ai":
                    stg.disk_put("gen", gk, g)
            if prog and done % 25 == 0:
                prog(done / len(jobs))
            if budget is not None and _t.time() - t0 > budget:
                break
    finally:
        ex.shutdown(wait=True, cancel_futures=True)
    return len(jobs) - done


def _gen(key, df, sym, P, direction, ctx, i0, ctx_tag, keep=True):
    """Aynı strateji + parametre + veri → aynı sinyaller (önbellekten). Anahtar veriyi de içerir (tarih aralığı, son kapanış)."""
    if not keep:
        return stg.make(key, df, sym, P, direction, ctx, i0)
    k = _gen_key(key, df, sym, P, direction, i0, ctx_tag)
    g = _GEN_CACHE.get(k)
    if g is None and key != "ai":                # v1.7: Festplatten-Cache (Pattern breakout cached seine Kandidaten)
        g = stg.disk_get("gen", k)
    if g is None:
        g = stg.make(key, df, sym, P, direction, ctx, i0)
        if key != "ai":
            stg.disk_put("gen", k, g)
        big = [kk for kk, gg in _GEN_CACHE.items() if gg.n > 20000]
        if g.n > 20000 and len(big) >= _GEN_BIG:
            _GEN_CACHE.pop(big[0])
        if len(_GEN_CACHE) >= _GEN_MAX:
            _GEN_CACHE.pop(next(iter(_GEN_CACHE)))
        rows = sum(gg.n for gg in _GEN_CACHE.values() if gg.n <= 20000) + g.n
        while rows > _GEN_ROWS and _GEN_CACHE and g.n <= 20000:       # älteste zuerst (Läufe mit anderen Einstellungen)
            rows -= _GEN_CACHE.pop(next(iter(_GEN_CACHE))).n
        _GEN_CACHE[k] = g
    return g


def warm_bars(key, P):
    """v1.6: gün içi verinin ısınma payı (mum): bulut = Senkou B + Kijun kaydırması, SMA200 / ATR için 250 mum daha."""
    if key == "cloud_bo":
        n = int(P.get("senkou", 52)) + int(P.get("lag", 26))
        if P.get("obos", "off") != "off" and P.get("obos_by") in ("macd", "any"):      # v2.8: MACD-Rang über 250 Kerzen
            n += 200
        return max(n + 250, (n + 210) * 6) if P.get("mix") else n + 250        # v2.7: Tageswolke + SMA200 aus 4h-Kerzen
    if key in stg.TRADERS:               # v2.0: Scan und Setup kommen aus Tageskerzen, hier zählt nur der laufende Tag
        return 30
    if key == "orb_retest":              # v1.8: nur der laufende Tag zählt; ATR / SMA200 brauchen ein paar Tage
        return 300
    return 460


def warm_days(key):
    """v1.9: Aufwärmphase in Kalendertagen — das Allzeithoch braucht mehr Historie."""
    from . import own, public, traders
    return traders.WARM if key in traders.KEYS else own.WARM.get(key) or public.WARM.get(key, WARMUP_DAYS)


def mday(ts):
    """Gün içi sinyalin piyasa günü: bir önceki günlük kapanış (rejim / endeks üyeliği / vola — geleceğe bakmaz)."""
    return pd.Timestamp(ts).normalize() - pd.Timedelta(days=1)


def _sig_daily(dfd, n, ann):
    """Günlük gerçekleşen vola (% p.a.), tarih D'de = D−1 kapanışında bilinen değer (gün içi işlemler için)."""
    v = pd.Series(_realized_vol(dfd, n, ann) * 100.0, index=dfd.index).shift(1)
    return v.where(v > 0)


def _noop(*_a, **_k):
    pass


def run(cfg, source, store=None, parent=None, progress=None, source_tag="app", fetch_universe=True, run_checks=True,
        intraday=None, workers=1, prewarm_only=False, budget=None, earnings=None):
    t_start = time.time()
    prog = progress or _noop
    cfg = C.normalize(cfg)
    key = cfg["strategy"]
    if cfg["universe"] == "us_all":                              # v2.2: eigenes Kurspaket (Aktien + Index, gleicher Stand)
        if key not in stg.TRADERS + ("dip_limit",):
            raise ValueError("The whole US market works only with the Qullamaggie and Martin Luk strategies and the strong-stock "
                             "dip — they filter by price and dollar volume every day")
        from . import usmarket as um
        source = um.PackSource(lambda f, s: prog(0.02 * f, s))
    if cfg["universe"] == "crypto20":                            # v3.5: Top 20 Coins je Tag, eigenes Kurspaket
        from . import coins
        source = coins.CoinSource()
    end = pd.Timestamp(source.last_date()).normalize()
    start = end - pd.DateOffset(years=int(cfg["years"]))
    prog(0.02, "Universe")
    uni = unv.resolve(cfg["universe"], start, end, cfg["tickers"], fetch=fetch_universe)
    if key == "vix_etn":                 # v1.8: die ETNs wählt die Strategie (Parameter "Instrument")
        from . import paper as pap
        uni = dict(uni, tickers=pap.vix_symbols(cfg["params"]), members=None, pit=False, index="SPY", key="vix_etn",
                   name="VIX ETNs (" + ", ".join(pap.vix_symbols(cfg["params"])) + ")", source="Yahoo (ETN prices)",
                   survivorship="Listed ETNs — VXX / SVIX start late, SVXY changed from −1× to −0.5× in Feb 2018.")
        uni["n"] = len(uni["tickers"])
    own_ex = []
    if key == "nq_trend":                # v3.3: der ETF ersetzt das Universum
        from . import own
        sy_ = own.nq_symbols(cfg["params"])
        uni = dict(uni, tickers=sy_, members=None, pit=False, index="QQQ", key="nq_trend", name=" + ".join(sy_), n=len(sy_),
                   source="Yahoo (ETF prices)", survivorship="Listed ETFs — TQQQ exists since February 2010.")
        own_ex = own.nq_under(cfg["params"])
    tickers = list(uni.get("tickers") or [])
    crypto = bool(tickers) and all(t.endswith("-USD") for t in tickers)
    idx_sym = "BTC-USD" if crypto else uni["index"]
    fl = cfg["filters"]
    trd_on = key in stg.TRADERS                                 # v2.0: Qullamaggie / Martin Luk (Scan am Vorabend)
    need3m = (fl["vix_term"] != "off" or cfg["sizing"].get("volscale") == "regime" or key == "vix_etn") and not crypto
    extra = [idx_sym] + ([] if crypto else ["^VIX", "SPY"]) + (["QQQ"] if key == "ai" or trd_on else []) + \
        (["^VIX3M"] if need3m else []) + own_ex
    warm = start - pd.Timedelta(days=warm_days(key))
    tf = stg.timeframe(key, cfg["params"])                       # v1.6: Cloud breakout gün içi mumlarla
    prog(0.05, f"Prices for {len(tickers)} symbols")
    data = source.load(list(dict.fromkeys(tickers + extra)), warm, end,
                       progress=lambda f, s: prog(0.05 + (0.35 if tf == "1d" else 0.2) * f, s))
    idx_df = data.get(idx_sym) if data.get(idx_sym) is not None else data.get("SPY")
    if idx_df is None:
        raise RuntimeError(f"No price data for the market index {idx_sym}")
    vix_df = None if crypto else data.get("^VIX")
    qqq_df = data.get("QQQ") if key == "ai" else None
    n_bars = getattr(data, "bars", None) or (lambda t: len(data[t]))
    have = [t for t in tickers if t in data and n_bars(t) > 60]
    big = len(have) > BIG
    intra, isrc, no_intra = None, None, []
    have_all, scan, funnel = list(have), None, {}
    members = uni.get("members")
    if trd_on and have:
        from . import traders as trd
        prog(0.24 if tf != "1d" else 0.40, f"Scan: growth rank of {len(have)} stocks for every day")
        scan = trd.scan_ctx(data, have, members, cfg["params"], idx_df if crypto else data.get("QQQ"),
                            weak=key == "ml_pullshort", liq=bool(uni.get("liq")), spy_df=None if crypto else data.get("SPY"))
    if trd_on and tf != "1d" and have:                           # nur Aktien laden, die im Scan ein Setup hatten
        isrc = intraday if intraday is not None else IntradaySource()
        intra, no_intra, start, funnel = _trader_candles(trd, key, cfg, data, have, scan, isrc, start, end, tf, crypto,
                                                         members, prog)
        have = [t for t in have if t in intra]
        if not have:
            raise RuntimeError(f"No {TF_LABEL[tf]} candles from {', '.join(no_intra[:6])} — no data source answered" if no_intra
                               else f"No stock had a setup while {TF_LABEL[tf]} candles exist (since {start.date()}) — use "
                               "1-day candles, 1-hour candles or looser scan and market rules")
    elif tf != "1d" and have:
        if cfg["params"].get("tf") == "4h1d" and key == "cloud_bo" and not crypto:
            raise ValueError("Timeframe 'Both' (1 day + 4 hours) works only with crypto (24-hour days). Choose the universe Bitcoin or "
                             "Crypto majors, or pick one candle size")
        isrc = intraday if intraday is not None else IntradaySource()
        wb = warm_bars(key, stg.strat_params(key, have[0], cfg["params"]))
        iwarm = (start - pd.Timedelta(seconds=TF_SEC[tf] * wb * 1.2)).normalize()
        prog(0.25, f"{TF_LABEL[tf].capitalize()} candles for {len(have)} symbol(s)")
        intra = isrc.load(have, iwarm, end, tf, progress=lambda f, s: prog(0.25 + 0.15 * f, s))
        no_intra = [t for t in have if t not in intra or len(intra[t]) < wb + 50]
        have = [t for t in have if t not in no_intra]
        if not have:
            raise RuntimeError(f"No {TF_LABEL[tf]} candles for {', '.join(no_intra[:6])} — no data source answered")
    closes = None
    if len(have_all) >= 20 and (trd_on or len(have) >= 20):
        cl_ = have_all if trd_on else have
        cl_ = cl_[::max(1, len(cl_) // 600)] if big else cl_       # v2.2: Marktbreite aus jeder k-ten Aktie (alphabetisch)
        closes = pd.DataFrame({t: data[t]["Close"] for t in cl_}).reindex(idx_df.index).ffill(limit=5)
    vix3m_df = data.get("^VIX3M") if need3m else None
    market = flt.Market(idx_df, vix_df, closes, crypto, qqq_df if key == "ai" else None, p=fl, vix3m_df=vix3m_df)
    ctx = {"ai_regime": market.ai_regime}
    span = end - start
    vx_tag = ""
    if scan is not None:                 # v2.0
        ctx.update(scan=scan, daily=data if intra is not None else None)
        vx_tag = scan["tag"]
    if key == "vix_etn":                 # v1.8: VIX / VIX3M / SPY für eVRP und Terminstruktur
        from . import paper as pap
        vxc, vx_tag = pap.vix_ctx(data)
        ctx.update(vxc)
    if key == "nq_trend":                # v3.3: Index- und ETF-Kurse für Ziel- und Stückzahlen
        from . import own
        nqc, vx_tag = own.nq_ctx(data, cfg["params"])
        ctx.update(nqc)
    if key == "dip_limit":               # v3.3: Rangliste jedes Abends über alle Aktien
        from . import own
        ctx["dip"] = own.dip_ctx(data, have, members, stg.strat_params(key, "", cfg["params"]),
                                 lambda f: prog(0.30 + 0.10 * f, f"Evening ranking of {len(have)} stocks"))
        vx_tag = ctx["dip"]["tag"]
    lim_orders = key == "dip_limit"
    if key == "fib_pull":                # v3.5: Limit-Orders jedes Abends nach Momentum
        from . import fib
        Pf = stg.strat_params(key, "", cfg["params"])
        if fib.is_limit(Pf):
            lim_orders = True
            ctx["fib"] = fib.fib_ctx(data, have, members, Pf, cfg["direction"],
                                     lambda f: prog(0.30 + 0.10 * f, f"Evening ranking of {len(have)} symbols"))
            vx_tag = ctx["fib"]["tag"]
    cal = pd.DatetimeIndex([]) if big else calendar({s_: data[s_] for s_ in have}, start, end)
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
    ctx_tag = ("" if market.ai_regime is None else f"{len(market.ai_regime)}-{int(market.ai_regime.sum())}") + vx_tag
    blocked, h_blocked, nodata, n_eval = {}, {}, {}, 0
    trades = []
    n_sig, h_sig = 0, 0
    failed = []
    t_sig = time.time()
    vol_model = cfg["sizing"].get("model") == "vol"            # v1.5: volatilite hedefi için günlük gerçekleşen vola
    vt_n, ann_v = int(cfg["sizing"].get("vt_n", 90)), (365 if crypto else 252)
    regime_sz = cfg["sizing"].get("volscale") == "regime"       # v1.7: Pulse-Regel 2026/27
    er_on = ern.active(cfg) and not crypto                     # v2.1: Bilanztermine nur laden, wenn eine Regel sie braucht
    er_in = int(fl.get("earn_in") or 0)
    er_src = (earnings if earnings is not None else ern.default_source(start)) if er_on else None
    er_dates, er_miss = {}, []
    if (int(workers or 1) > 1 or prewarm_only) and intra is None:   # v1.7: Signale parallel vorberechnen (nur CLI)
        left = _prewarm(key, cfg, data, have, start, ctx, ctx_tag, max(1, int(workers or 1)),
                        lambda f: prog(0.40 + 0.30 * f, f"Signals (parallel) {int(f * 100)} %"), budget)
        if prewarm_only:
            return {"prewarm_left": int(left or 0), "symbols": len(have)}
    for k, sym in enumerate(have):
        if k % 10 == 0:
            prog(0.40 + 0.40 * k / max(1, len(have)), f"Signals {k} / {len(have)} ({C.strat_label(key)})")
        df = data[sym] if intra is None else intra[sym]
        P = stg.strat_params(key, sym, cfg["params"])
        i0 = int(df.index.searchsorted(start))
        if i0 >= len(df) - 1:
            continue
        cap = int(df.index.searchsorted(hold_start)) - 1       # son geliştirme mumu
        tfi = None
        if intra is not None:                                  # v1.6: gün içi → günlük vola / sıralama girdileri
            tfi = {"tf": tf, "sec": TF_SEC[tf], "dfd": data[sym],
                   "sig": _sig_daily(data[sym], vt_n, ann_v) if vol_model else None}
            sig = None
        else:
            sig = _realized_vol(df, vt_n, ann_v) if vol_model else None
        for Pv in stg.variants(key, P):                        # v1.5: ensemble = her lookback ayrı alt pozisyon
            try:
                G = _gen(key, df, sym, Pv, cfg["direction"], ctx, i0, ctx_tag, keep=not big)
            except Exception as ex_:
                failed.append(f"{sym}: {type(ex_).__name__}: {ex_}")
                continue
            if er_on:                                          # v2.1
                if sym not in er_dates and sym not in er_miss and (not trd_on or G.sig):
                    prog(0.40 + 0.40 * k / max(1, len(have)), f"Earnings dates {sym} ({k} / {len(have)})")
                    rep = er_src.dates(sym)
                    if rep:
                        er_dates[sym] = rep
                    else:
                        er_miss.append(sym)
                ern.attach(G, er_dates.get(sym))
            if trd_on and intra is None:                       # v2.0: wie viele Aktien bleiben je Scan-Stufe übrig
                for nm, k_ in G.funnel(start, dev_end, _member_mask(members, sym, G.F.idx)):
                    funnel[nm] = funnel.get(nm, 0) + k_
            i = i0
            while i < G.n - 1:
                sg = G.at(i)
                px = ext.fill_px(G, i, sg) if sg else None
                if px is None:                               # kein Signal, oder die Stop-Order wurde nicht erreicht (v3.1)
                    i += 1
                    continue
                is_dev = i + 1 <= cap
                bl = blocked if is_dev else h_blocked
                if is_dev:
                    n_sig += 1
                else:
                    h_sig += 1
                d = df.index[i] if intra is None else mday(df.index[i])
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
                if ok and regime_sz and flt.regime_size(ms, sg["long"], crypto) <= 0:
                    ok, why = False, "vol_regime"                # VIX ≥ VIX3M → keine neuen Longs
                if is_dev:
                    n_eval += 1
                    for k_ in nd:
                        nodata[k_] = nodata.get(k_, 0) + 1
                if not ok:
                    bl[why] = bl.get(why, 0) + 1
                    i += 1
                    continue
                if er_in > 0 and er_on:                          # v2.1: kein Kauf kurz vor den Zahlen
                    dt_ = ern.days_to(G, i + 1)
                    if dt_ is not None and dt_ < er_in:
                        bl["earn_in"] = bl.get("earn_in", 0) + 1
                        i += 1
                        continue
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
                            xp_dev if is_dev else xp_all, crypto, market, sig, tfi)
                tr["period"] = "dev" if is_dev else "holdout"
                trades.append(tr)
                # ters sinyal / kapanış esaslı bulut çıkışı: aynı kapanıştaki yeni sinyal aynı açılışta girer
                if getattr(G, "overlap", False):             # v3.3: jeder Abend zählt — das Konto entscheidet (own.take_orders)
                    i += 1
                    continue
                i = (xi - 1) if parts[-1][3] in ext.RESUME else max(xi, i + 1)
    if len(failed) > max(3, len(have) // 2):                     # v3.2.1: Programmfehler zeigen statt still 0 Signale
        raise RuntimeError(f"The rules could not be computed for {len(failed)} of {len(have)} symbols — {failed[0][:200]}")
    t_sig = time.time() - t_sig
    prog(0.82, "Equity curve and figures")
    if lim_orders:                                               # v3.3: nur Orders, die das Konto an dem Abend aufgeben konnte
        from . import own
        ns_ = int(cfg["params"].get("slots", 5))               # v3.5: auch fib_pull
        n_fill = sum(1 for t in trades if t["period"] == "dev")
        trades = own.take_orders([t for t in trades if t["period"] == "dev"], ns_) + \
            own.take_orders([t for t in trades if t["period"] == "holdout"], ns_)
        n_sig, h_sig = (sum(1 for t in trades if t["period"] == p_) for p_ in ("dev", "holdout"))
        blocked["no_free_place"] = n_fill - n_sig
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
        checks = _checks(cfg, key, data if intra is None else intra, have, trades, ctx, start, idx_df, vix_df, closes,
                         crypto, qqq_df, vix3m_df)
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
        "run_id": rid, "created": created, "source": source_tag,
        "btlab_version": getattr(sys.modules.get("btlab"), "BTLAB_VERSION", BTLAB_VERSION),      # nach Hot-Reload aktuell
        "engine_version": getattr(stg.en, "ENGINE_VERSION", ""), "cfg": cfg, "summary": C.summary(cfg),
        "parent": parent["run_id"] if parent is not None else "", "change": change, "n_changes": n_changes,
        "universe": {k: v for k, v in uni.items() if k not in ("members", "tickers")},
        "tickers_used": have, "tickers_missing": [t for t in tickers if t not in have][:400],
        "period": {"start": str(cal[0].date()) if len(cal) else str(start.date()), "end": str(end.date()),
                   "dev_end": str(dev_end.date()),
                   "holdout_start": str(hold_start.date()) if cfg["holdout"] else "", "holdout_pct": cfg["holdout"]},
        "data": {"source": source.name if intra is None else f"{source.name} + {isrc.label()} {tf}",
                 "fingerprint": data.tag() if hasattr(data, "tag") else fingerprint(data), "symbols": len(data), "timeframe": tf,
                 "prices": ("Yahoo daily candles, auto_adjust=False (split-adjusted close, like Pulse)" if intra is None
                            else f"{TF_LABEL[tf]} candles from {isrc.label()} for signals, entries and exits (UTC, "
                                 "time = candle open); Yahoo daily candles for the market regime, volatility and the "
                                 "calendar"),
                 "intraday_fingerprint": fingerprint(intra) if intra else "",
                 "intraday_sources": dict(getattr(isrc, "used", {}) or {}) if intra is not None else {}},
        "metrics": {"dev": res_dev}, "holdout_viewed": False, "holdout_sealed": hold_out is not None,
        "signals": n_sig, "blocked": blocked, "regime": reg, "suggestions": sugg, "checks": checks,
        "warnings": _warnings(nodata, n_eval, cfg, crypto) + _intra_warn(tf, isrc, intra, no_intra, start)
        + (_trader_warn(cfg, scan, intra, start) if trd_on else []) + _earn_warn(er_on, er_dates, er_miss),
        "earnings": {"dates": {t: ern.encode(v) for t, v in er_dates.items()}, "missing": er_miss,
                     "source": sorted(set(getattr(er_src, "used", {}).values()))} if er_on else None,
        "scan": _scan_rec(scan, funnel, cal_dev, n_sig - blocked.get("not_in_index", 0), dev_end) if trd_on else None,
        "timing": {"total_s": round(time.time() - t_start, 1), "signals_s": round(t_sig, 1)},
    }
    rec["verdict"] = verdict(rec, parent)
    out = {"rec": rec, "trades": trades_frame(dev), "equity": equity, "holdout": hold_out}
    if store is not None:
        store.save_run(out)
    prog(1.0, "Done")
    return out


def _member_mask(members, sym, idx):
    """v2.0: Indexmitglied an jedem Tag? None = alle Tage zählen."""
    if members is None:
        return None
    w = np.zeros(len(idx), bool)
    for a, b in members.get(sym, ()):
        w |= np.asarray((idx >= a) if a is not None else np.ones(len(idx), bool)) & \
            np.asarray((idx < b) if b is not None else np.ones(len(idx), bool))
    return w


def _trader_candles(trd, key, cfg, data, have, scan, isrc, start, end, tf, crypto, members, prog):
    """v2.0: kleinere Kerzen für die Trader-Strategien — zuerst Scan und Setup auf Tageskerzen, dann nur die Aktien
    laden, bei denen der Auslöser im verfügbaren Zeitraum möglich war. Der Testzeitraum beginnt mit der ersten Kerze
    (Yahoo: 5–30 Minuten rund 60 Tage, 1 / 4 Stunden rund 2 Jahre) → (intra, fehlend, start, Scan-Zählung)."""
    from .data import YH_DAYS
    s0 = start if crypto else max(start, end - pd.Timedelta(days=YH_DAYS.get(tf, 59)))
    want, days = [], {}                                        # v2.2: Trichter je Tag statt aller Generatoren im Speicher
    for k, t in enumerate(have):
        if k % 25 == 0:
            prog(0.25, f"Scan {k} / {len(have)}")
        P = dict(stg.strat_params(key, t, cfg["params"]), tf="1d")
        try:
            G = stg.make(key, data[t], t, P, cfg["direction"], {"scan": scan}, 0)
        except Exception:
            continue
        mk = _member_mask(members, t, G.F.idx)
        d_ = G.F.idx.to_numpy("datetime64[D]").astype("int64")
        for nm, ix in G.funnel_days(mk).items():
            np.add.at(days.setdefault(nm, np.zeros(40000, "int32")), d_[ix], 1)
        if any(G.F.idx[i] >= s0 and (mk is None or mk[i - 1]) for i in G.days_needed()):
            want.append(t)
    prog(0.27, f"{TF_LABEL[tf].capitalize()} candles for {len(want)} stocks with a setup")
    raw = trd.load_intraday(isrc, want, s0 - pd.Timedelta(days=4), end, tf,
                            lambda f, s_: prog(0.27 + 0.13 * f, s_)) if want else {}
    intra = {t: df for t, df in raw.items() if df is not None and len(df) > 20}
    missing = [t for t in want if t not in intra]
    if intra:
        start = max(start, min(df.index[0] for df in intra.values()).normalize())
    else:
        start = s0
    hold = float(cfg["holdout"] or 0) / 100.0
    dev_end = end - (end - start) * hold if hold else end
    a_, b_ = (int(pd.Timestamp(x).to_datetime64().astype("datetime64[D]").astype("int64")) for x in (start, dev_end))
    funnel = {nm: int(v[a_:b_ + 1].sum()) for nm, v in days.items()}
    return intra, missing, start, funnel


def _trader_warn(cfg, scan, intra, start):
    out = []
    if float(cfg["params"].get("rank_top", 0) or 0) > 0 and not (scan or {}).get("thr"):
        out.append("Growth rank not used: a ranking needs at least 10 stocks in the universe")
    if intra is not None:
        out.append(f"Test period starts on {start.date()} — earlier small candles are not available, so the lookback "
                   "setting is shortened")
    return out


def _scan_rec(scan, funnel, cal_dev, n_sig, dev_end):
    """v2.0: Scan-Trichter (Aktien je Tag, nur Entwicklungsphase) + Rang-Schwellen für den Trade-Chart."""
    from . import traders as trd
    n = max(1, len(cal_dev))
    yrs = max(1e-9, (cal_dev[-1] - cal_dev[0]).days / 365.25) if len(cal_dev) > 1 else 1.0
    return {"steps": [{"step": nm, "per_day": round(v / n, 2)} for nm, v in funnel.items()], "signals": int(n_sig),
            "signals_per_year": round(n_sig / yrs, 1), "rank_used": bool((scan or {}).get("thr")),
            "thr": trd.pack(scan, dev_end)}


def _earn_warn(on, dates, missing):
    """v2.1: Aktien ohne Bilanztermine — dort greifen die Regeln nicht."""
    if not on or not missing:
        return []
    if not dates:
        return ["No earnings dates — neither the SEC nor Yahoo answered, so the earnings rules had no effect in this run"]
    return [f"No earnings dates for {len(missing)} of {len(missing) + len(dates)} stocks ({', '.join(missing[:6])}"
            f"{' …' if len(missing) > 6 else ''}) — the earnings rules had no effect there"]


def _intra_warn(tf, isrc, intra, missing, start):
    """v1.6: gün içi veri uyarıları — eksik semboller, Yahoo'nun kısa geçmişi, geç başlayan veri."""
    if intra is None:
        return []
    out = []
    if missing:
        out.append(f"No {TF_LABEL[tf]} candles for {', '.join(missing[:8])} — left out of this run")
    yh = sorted(t for t, s_ in (getattr(isrc, "used", {}) or {}).items() if s_ == "Yahoo")
    st_ = [t for t in yh if not str(t).endswith("-USD")]
    if st_:                                      # v2.0: Aktien gibt es nur bei Yahoo
        out.append(f"Stock candles ({TF_LABEL[tf]}) come only from Yahoo — about 60 days of 5 / 15 / 30-minute and about "
                   "2 years of 1-hour candles")
        yh = [t for t in yh if t not in st_]
    if yh:
        out.append(f"{', '.join(yh[:6])}: {TF_LABEL[tf]} candles only from Yahoo (Bitstamp and Binance did not answer) "
                   "— Yahoo keeps about 60 days of 15 / 30-minute and about 2 years of 1-hour candles")
    late = [f"{t} from {df.index[0].date()}" for t, df in intra.items() if df.index[0] > start + pd.Timedelta(days=7)]
    if late:
        out.append("Shorter history: " + ", ".join(late[:6]))
    return out


def _realized_vol(df, n, ann):
    """Kapanış i'de bilinen yıllık gerçekleşen volatilite (son n günlük log getirilerin std'si) — geleceğe bakmaz."""
    lr = np.log(df["Close"].astype(float)).diff()
    return (lr.rolling(int(n), min_periods=max(5, int(n) // 2)).std() * np.sqrt(ann)).to_numpy(float)


def _sizing_run(cfg, key, have):
    """Portföy modeli için ayarlar + çalıştırmaya ait sabitler: _slots = sembol sayısı × alt model sayısı (ensemble: 9),
    _rate = tek yön maliyet oranı (vol modelinde yeniden boyutlama maliyeti için)."""
    n_models = len(stg.variants(key, stg.strat_params(key, have[0], cfg["params"]))) if have and key != "cloud_bo" else 1
    rate = (float(cfg["costs"]["comm"]) + float(cfg["costs"]["slip"])) / 100.0
    out = dict(cfg["sizing"], _slots=max(1, len(have)) * max(1, n_models), _rate=rate)
    if key == "cloud_bo":                        # v2.7: siehe metrics.side_returns; über 100 % nur, wenn die Größen es so wollen
        p = cfg["params"]
        out["_acct"] = max(100.0, float(p["size_1d"]) + float(p["size_4h"])) if p.get("tf") == "4h1d" else 100.0
    if key == "trend_duo":                       # v3.3: ein Slot je Coin, die Teilgrößen stehen im Trade
        out.update(_slots=max(1, len(have)), _acct=100.0)
    if key == "dip_limit" or (key == "fib_pull" and cfg["params"].get("entry", "limit") == "limit"):
        out["rank"] = "ord"
        if out.get("model") == "equal":
            out.update(model="pct", pos_pct=100.0 / max(1, int(cfg["params"].get("slots", 5))), max_gross=100.0)
    if key == "nq_trend" and out.get("model") == "equal":      # die Regel bestimmt die Größe selbst (metrics.plan_returns)
        out["model"] = "plan"
    return out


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
    return _rank_cv(G.c, G.v, i, lng)


def _rank_cv(c, v, i, lng):
    mom = None
    if i >= 63 and c[i - 63] > 0 and c[i] == c[i]:
        mom = (c[i] / c[i - 63] - 1.0) * 100.0 * (1.0 if lng else -1.0)
    rv = None
    if i >= 20:
        m = float(np.nanmean(v[i - 20:i]))
        if m > 0 and v[i] == v[i]:
            rv = float(v[i] / m)
    return mom, rv


def _when(ts, intr):
    return ts.strftime("%Y-%m-%d %H:%M") if intr else str(ts.date())


def _trade(cfg, G, sym, i, sg, parts, xi, stop0, sd, ms, above, gap_atr, xp_lab, crypto, market, sig=None, tfi=None):
    d = G.dates
    seq = tfi is not None or G.key in ("cloud_bo", "nq_trend", "dip_limit", "fib_pull")  # v2.7: auch mit Tageskerzen — Wechsel Long → Short am selben Open
    intr = tfi is not None                       # v1.6: gün içi mumlar — metrikler için her şey güne çevrilir
    day = (lambda x: x.normalize()) if intr else (lambda x: x)
    lng = sg["long"]
    sgn = 1.0 if lng else -1.0
    ei = i + 1
    entry, trig, lim = float(ext.fill_px(G, i, sg)), sg.get("trig"), sg.get("lim")
    nrz, sub_ = 0, G.P.get("sub") if isinstance(getattr(G, "P", None), dict) else None
    sz = cfg["sizing"]
    qty = float(sz["amount"]) / entry
    inv = flt.vol_scale(ms, crypto, sz["vs_target_rv"] if crypto else sz["vs_target"]) if sz["volscale"] == "on" else 1.0
    if sz["volscale"] == "regime":               # v1.7: ×1 / ×½ (eVRP ≤ 0, VIX > 30, Shorts)
        inv = flt.regime_size(ms, lng, crypto)
    # v1.6: aşama 1 açık değilken kırılım yalnız kalan payı açar · v1.8: VIX ETN — Größe aus der Regel
    inv *= float(sg.get("part", 1.0)) * float(sg.get("size", 1.0))
    held0 = float(sg.get("held0", 1.0))          # v1.6: aşama 1 → girişte pozisyonun yalnız bu payı alınır
    qty *= inv
    rate = (cfg["costs"]["comm"] + cfg["costs"]["slip"]) / 100.0
    costs = [(day(d[ei]), rate * qty * held0 * entry)]
    gross, xp_sum, q_sum, extra = 0.0, 0.0, 0.0, 0.0
    notional = qty * held0 * entry
    pp, txt, xb = [], [], []
    gap_exit, stop_exit = False, False
    for (j, px, q, why, gap, lvl) in parts:
        gross += sgn * qty * q * (px - entry)
        costs.append((day(d[j]), rate * qty * abs(q) * px))
        pp.append((day(d[j]), float(px), float(q)))
        xb.append((d[j], float(px), float(q)))
        if why in ("Trim", "AddTo"):             # v3.3: nq_trend — Größe geändert, im Text nur gezählt
            nrz += 1
            if q < 0:
                notional += qty * -q * px
            else:
                xp_sum += q * px
                q_sum += q
            continue
        if q < 0:                                # ekleme (aşama 2)
            notional += qty * -q * px
            txt.append(f"Stage 2: +{-q * 100:.0f} % added @ {px:.2f} ({_when(d[j], intr)})")
            continue
        xp_sum += q * px
        q_sum += q
        w = ext.why_text(G.key, why, cfg["exits"], G.P, lng)
        if why in ("TP1", "Part") and len(parts) > 1:
            txt.append(f"{w} {q * 100:.0f} % @ {px:.2f} ({_when(d[j], intr)})")
        else:
            txt.append(w + (" — gap through the stop, filled at the open" if gap else ""))
        if why in ("SL", "BE", "Trail", "TrailLoss", "TrendStop", "CloudExit", "CloudFail"):
            stop_exit = True
            if gap and lvl is not None:
                gap_exit = True
                extra += sgn * qty * q * (px - lvl)
    if nrz:
        txt.insert(0, f"Size changed {nrz} times")
    cost = sum(c_ for _, c_ in costs)
    pnl = gross - cost
    last = parts[-1]
    at_open = last[4] or last[3] in ("Time", "MA", "Reverse", "TrendStop", "CloudExit", "CloudFail", "Hold") + ext.RESUME
    if intr:
        b0, b1 = d[xi].strftime("%H:%M"), (d[xi] + pd.Timedelta(seconds=tfi["sec"])).strftime("%H:%M")
        xt = (f"{b0}–{b1} UTC (at the close)" if last[3] in ("Open", "End", "Session", "Earnings") else
              f"{b0} UTC (open)" if at_open else f"{b0}–{b1} UTC (inside the candle)")
        et = d[ei].strftime("%H:%M UTC (open)" if trig is None or entry > trig else "%H:%M UTC (stop order)")
    else:
        if last[3] in ("Open", "End", "Earnings"):
            xt = "23:59 UTC (close)" if crypto else "16:00 (close)"
        elif at_open:
            xt = "00:00 UTC (open)" if crypto else "09:30 (open)"
        else:
            xt = "intraday"
        et = "intraday (stop order)" if trig is not None and entry <= trig else "00:00 UTC (open)" if crypto else "09:30 (open)"
        if lim is not None and (entry >= lim - 1e-12 if lng else entry <= lim + 1e-12):      # v3.3
            et = "intraday (limit order)"
    hi = float(np.nanmax(G.h[ei:xi + 1]))
    lo = float(np.nanmin(G.l[ei:xi + 1]))
    mfe = (hi / entry - 1) * 100 if lng else (1 - lo / entry) * 100
    mae = (lo / entry - 1) * 100 if lng else (1 - hi / entry) * 100
    dm = mday(d[i]) if intr else d[i]
    xl = xp_lab.asof(dm) if len(xp_lab) and dm >= xp_lab.index[0] else "Bull"
    if intr:                                     # sıralama girdileri günlük veriden (bir önceki gün kapanışı)
        dfd = tfi["dfd"]
        kd = int(dfd.index.searchsorted(day(d[i]))) - 1
        mom, rv = _rank_cv(dfd["Close"].to_numpy(float), pd.to_numeric(dfd["Volume"], errors="coerce").fillna(0.0)
                           .to_numpy(float), kd, lng) if kd >= 0 else (None, None)
    else:
        mom, rv = _rank_inputs(G, i, lng)
    xe_ = d[xi]                                  # v3.3: ein Verkauf zur Eröffnung macht das Geld am selben Tag frei, ein Stop nicht
    if G.key in ("nq_trend", "dip_limit", "fib_pull") and last[3] not in ext.RESUME:
        xe_ = d[xi] + pd.Timedelta(hours=12)
    try:
        atr_i = float(G.atr_at(i))
    except Exception:
        atr_i = 0.0
    if intr:
        path = {}
        for j in range(ei, xi + 1):              # günlük değerleme: her günün (işlem içindeki) son kapanışı
            path[day(d[j])] = float(G.c[j])
        path = list(path.items())
        sgd = tfi.get("sig")
        v_ = (lambda dd: None if sgd is None or dd not in sgd.index or sgd[dd] != sgd[dd] else round(float(sgd[dd]), 2))
        vol_e, sig_map = v_(day(d[i])), ({dd: v_(dd) for dd, _ in path} if sgd is not None else None)
        days = round((d[xi] - d[ei]).total_seconds() / 86400.0, 2)
    else:
        path = [(d[j], float(G.c[j])) for j in range(ei, xi + 1)]
        vol_e = _vol_at(sig, i)
        sig_map = None if sig is None else {d[j]: _vol_at(sig, j - 1) for j in range(ei, xi + 1)}
        days = int((d[xi] - d[ei]).days)
    return {
        "ticker": sym, "side": "Long" if lng else "Short",
        "setup": (sg.get("kind") or "") + (" · " + SUB_NAME[sub_] if sub_ in SUB_NAME else ""),
        "signal_date": _when(d[i], intr),
        "entry_date": str(d[ei].date()), "entry_time": et,
        "entry_price": entry, "entry_reason": sg.get("reason") or "",
        "stop": float(stop0), "exit_date": str(d[xi].date()), "exit_time": xt,
        "exit_price": xp_sum / q_sum if q_sum else float(G.c[xi]), "exit_reason": " → ".join(txt),
        "qty": float(qty), "notional": float(notional), "pnl": float(pnl),
        "pnl_pct": float(pnl / notional * 100) if notional else 0.0, "r_mult": float(pnl / (qty * sd)) if sd > 0 else 0.0,
        "days": days, "bars": int(xi - ei + 1), "mae_pct": float(mae), "mfe_pct": float(mfe),
        "reg_trend": ms["trend"], "reg_expost": xl, "reg_vol": ms["vol"], "vix": ms["vix"],
        "reg_breadth": ms["breadth"], "reg_chop": ms["chop"],
        "reg_stock": "n/a" if above is None else ("above" if above else "below"),
        "gap_entry_atr": float(gap_atr), "reg_gap_entry": "big (> 1 ATR)" if abs(gap_atr) > 1.0 else "small",
        "gap_exit": gap_exit, "costs": float(cost), "invest_frac": float(inv),
        "mom_63": None if mom is None else round(float(mom), 2), "rel_vol": None if rv is None else round(rv, 2),
        "taken": True, "_atr": atr_i if atr_i == atr_i else 0.0,
        "vol_entry": vol_e, "_sig": sig_map, "_held0": held0,
        "_entry_ts": day(d[ei]), "_exit_ts": day(d[xi]), "_parts": pp, "_costs": costs, "_stop_exit": stop_exit,
        "_lim": lim, "_ord": sg.get("ord"), "_ahead": sg.get("ahead") or (), "_rz": nrz > 0,
        "_planned": last[3] in ext.RESUME,
        "_plan": (float(G.u[ei] * entry), {d[j]: (float(G.eqp[j - 1]), float(G.eqp[j])) for j in range(ei, xi + 1)})
        if G.key == "nq_trend" else None, "_trig": trig, "_sd": float(sd), "_gap_extra": float(extra), "_path": path,
        "_ebar": d[ei] if seq else None, "_sbar": d[i] if seq else None, "_xbars": xb if seq else None,
        "_xend": xe_ if seq else None, "_sub": sub_,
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
            window=60 if key == "ai" else 120, unit="days" if stg.timeframe(key, cfg["params"]) == "1d" else "candles")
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
