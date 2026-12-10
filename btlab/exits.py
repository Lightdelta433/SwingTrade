"""Çıkış motoru (günlük mumlar). Giriş: sinyal mumundan sonraki açılış.

Her mumda sıra: (1) önceki kapanışta verilmiş kapanış-esaslı çıkış (MA kesişimi, ters sinyal) → açılışta, (2) süre
stopu (açılışta), (3) yapısal stop güncellemesi (yalnız TAMAMLANMIŞ mumlarla), (4) stop (önce; açılış stopun ötesindeyse
açılıştan = gap), (5) hedef(ler), (6) mum sonu güncellemeleri — trailing, break-even, ters sinyal — bir SONRAKİ mumdan
itibaren geçerli. Aynı mumda stop ve hedef → stop (temkinli; günlük mumda sıra bilinmez).

Strateji varsayılanları (Pulse botu v5.14 ile aynı, süre sınırı yok):
  donchian2  stop = son n_exit tamamlanmış günün dibi (sadece yukarı), hedef yok
  ichimoku   stop = tamamlanmış mumların Kijun'u (sadece lehte), hedef yok
  donch_atr  stop = giriş − stop_k × ATR, trailing = kapanış − trail_k × ATR, ters sinyalde çevir (Poluri 2026)
  crypto_trend  yalnız kapanışa göre: kapanış < kanal orta noktası (N günlük en yüksek + en düşük kapanış ÷ 2, yalnız
             yukarı) → sonraki açılışta çık; gün içi stop yok (Zarattini, Pagani & Barbon 2025)
  diğerleri  TP1'de %40 satış + stop girişe, kalan TP2'de; TP1'den sonra en yüksek − 2 × ATR trailing
Seçenekler (config.EXIT_SPEC): stop (ATR / % / swing / yok), hedef (R / ATR / % / kısmi / yok), trailing (chandelier,
kapanış − k·ATR, %, SuperTrend, Parabolic SAR, hareketli ortalama, Donchian kanalı), trailing başlangıcı, break-even,
süre stopu, ters sinyal."""
import numpy as np
import pandas as pd

PART1 = 0.40
TRAIL_K = 2.0


def _ok(x):
    return x is not None and x == x and bool(np.isfinite(x))


def simulate(G, i, sg, sd, tp1, tp2, ex, last=None, opp=None, trace=None):
    """→ (parts, xi, stop0, sd) veya None (geçersiz plan) · parts = [(j, fiyat, oran, neden, gap, stop_seviyesi|None)]
    last: son kullanılabilir mum (geliştirme dönemi sonu) — açık pozisyon orada kapanışta kapanır ("End").
    opp(j): j. kapanışta ters sinyal var mı (ters sinyal çıkışı için).
    trace (dict, isteğe bağlı — yalnız grafik için): hedefler ve her mumda geçerli stop seviyesi buraya yazılır."""
    key, P = G.key, getattr(G, "P", {}) or {}
    o, h, l, c, n, dates = G.o, G.h, G.l, G.c, G.n, G.dates
    ei = i + 1
    lng = sg["long"]
    sgn = 1.0 if lng else -1.0
    better = max if lng else min
    entry = float(o[ei])
    a = G.atr_at(i)

    def atr_at(nn, j):
        v = G.atr_n(nn)[j]
        return v if _ok(v) and v > 0 else a

    # ---- ilk stop
    smode = ex.get("stop", "strategy")
    if smode == "strategy":
        stop = float(sg["stop"]) if sg.get("stop") is not None else entry - sgn * sd
    elif smode == "atr":
        sd = float(ex["stop_atr_k"]) * atr_at(ex["stop_atr_n"], i)
        stop = entry - sgn * sd
    elif smode == "pct":
        sd = float(ex["stop_pct"]) / 100.0 * entry
        stop = entry - sgn * sd
    elif smode == "swing":
        k0 = max(0, i - int(ex["stop_swing_n"]) + 1)
        stop = float(np.nanmin(l[k0:i + 1])) if lng else float(np.nanmax(h[k0:i + 1]))
        d_ = (entry - stop) * sgn
        if not d_ > 0:
            return None                          # açılış swing seviyesinin ötesinde → plan geçersiz
        sd = d_
    else:                                        # stop yok (R yine stratejinin risk mesafesiyle ölçülür)
        stop = -np.inf if lng else np.inf
    if not sd > 0:
        sd = 2.0 * a

    # ---- hedefler
    tmode = ex.get("target", "strategy")
    frac1, full = PART1, None
    if tmode == "none":
        tp1 = tp2 = None
    elif tmode == "r":
        full, tp1, tp2 = entry + sgn * float(ex["tgt_r"]) * sd, None, None
    elif tmode == "atr":
        full, tp1, tp2 = entry + sgn * float(ex["tgt_atr_k"]) * atr_at(ex["tgt_atr_n"], i), None, None
    elif tmode == "pct":
        full, tp1, tp2 = entry * (1 + sgn * float(ex["tgt_pct"]) / 100.0), None, None
    elif tmode == "partial":
        tp1 = entry + sgn * float(ex["part_r"]) * sd
        frac1 = float(ex["part_pct"]) / 100.0
        tp2 = entry + sgn * float(ex["part_r2"]) * sd if float(ex["part_r2"]) > 0 else None

    # ---- trailing
    trmode = ex.get("trail", "strategy")
    struct = trmode == "strategy"
    tk, tn, tstart = float(ex.get("trail_k", 3.0)), int(ex.get("trail_n", 14)), ex.get("trail_start", "now")
    if struct and key == "donch_atr":
        trmode, tk, tn, tstart = "atr_close", float(P.get("trail_k", 2.5)), int(P.get("atr_n", 14)), "now"
        struct = False
    be = ex.get("breakeven", "strategy")
    rv = ex.get("reverse", "strategy")
    rev = rv == "on" or (rv == "strategy" and key == "donch_atr" and int(P.get("reverse", 1)) == 1)
    days = int(ex.get("time") or 0)
    t_end = dates[ei] + pd.Timedelta(days=days) if days > 0 else None
    nx = int(P.get("n_exit", 20)) if key == "donchian2" else 20
    kij = G.ichi["kij"] if key == "ichimoku" and getattr(G, "ichi", None) is not None else None
    ma_s = G.ma(ex.get("ma_kind", "ema"), ex.get("ma_n", 20)) if trmode == "ma" else None

    stop0 = stop
    cstop = None                                 # kapanış esaslı stop (Crypto trend ensemble)
    if key == "crypto_trend" and smode == "strategy" and getattr(G, "t_mid", None) is not None:
        cstop = stop
        stop = -np.inf if lng else np.inf
    if trace is not None:
        trace.update({"tp1": tp1, "tp2": tp2, "full": full, "stops": []})
    qty, done1, be_done, hh, ll = 1.0, False, False, entry, entry
    trail_on = tstart == "now"
    psar = None
    pending = None
    parts = []
    end_j = n - 1 if last is None else max(ei, min(n - 1, int(last)))

    for j in range(ei, end_j + 1):
        if pending is not None:                  # karar önceki kapanışta → bu açılışta çık
            parts.append((j, o[j], qty, pending, False, None))
            return parts, j, stop0, sd
        if t_end is not None and dates[j] >= t_end:
            parts.append((j, o[j], qty, "Time", False, None))
            return parts, j, stop0, sd
        if struct and key == "donchian2":
            seg_l, seg_h = l[max(0, j - nx):j], h[max(0, j - nx):j]
            if len(seg_l):
                ch = float(np.nanmin(seg_l)) if lng else float(np.nanmax(seg_h))
                if ch == ch:
                    stop = better(stop, ch)
        if struct and kij is not None and j > ei:
            kj = kij[j - 1]
            if kj == kj:
                stop = better(stop, kj)
        if trace is not None:
            trace["stops"].append((j, stop if cstop is None else cstop))
        # stop
        if (l[j] <= stop) if lng else (h[j] >= stop):
            gap = bool(o[j] < stop) if lng else bool(o[j] > stop)
            px = min(o[j], stop) if lng else max(o[j], stop)
            if (stop - entry) * sgn > 1e-12:
                why = "Trail"
            elif be_done and abs(stop - entry) <= 1e-12:
                why = "BE"
            else:
                why = "TrailLoss" if stop != stop0 else "SL"
            parts.append((j, px, qty, why, gap, stop))
            return parts, j, stop0, sd
        # hedefler
        if lng:
            reach = (lambda lv: h[j] >= lv)
            fill = (lambda lv: max(o[j], lv))
        else:
            reach = (lambda lv: l[j] <= lv)
            fill = (lambda lv: min(o[j], lv))
        if full is not None and reach(full):
            parts.append((j, fill(full), qty, "Target", False, None))
            return parts, j, stop0, sd
        if tp1 is not None and not done1 and reach(tp1):
            q1 = qty * frac1
            parts.append((j, fill(tp1), q1, "TP1", False, None))
            qty -= q1
            done1 = True
            if be in ("strategy", "tp1"):
                stop = better(stop, entry)
                be_done = True
        if tp2 is not None and reach(tp2):
            parts.append((j, fill(tp2), qty, "TP2", False, None))
            return parts, j, stop0, sd
        # mum sonu güncellemeleri (bir sonraki mumdan geçerli)
        hh, ll = max(hh, h[j]), min(ll, l[j])
        mfe_r = ((hh - entry) if lng else (entry - ll)) / sd if sd > 0 else 0.0
        if not trail_on and ((tstart == "r" and mfe_r >= float(ex.get("trail_after_r", 1.0))) or
                             (tstart == "tp1" and done1)):
            trail_on = True
        if be == "r" and not be_done and mfe_r >= float(ex.get("be_r", 1.0)):
            stop = better(stop, entry)
            be_done = True
        if struct and key not in ("donchian2", "ichimoku") and done1 and a > 0:
            stop = better(stop, (hh - TRAIL_K * a) if lng else (ll + TRAIL_K * a))
        if trail_on and not struct:
            lvl = None
            if trmode == "chandelier":
                an = atr_at(tn, j)
                lvl = hh - tk * an if lng else ll + tk * an
            elif trmode == "atr_close":
                lvl = c[j] - sgn * tk * atr_at(tn, j)
            elif trmode == "pct":
                pp = float(ex["trail_pct"]) / 100.0
                lvl = hh * (1 - pp) if lng else ll * (1 + pp)
            elif trmode == "supertrend":
                lvl = (h[j] + l[j]) / 2.0 - sgn * float(ex["st_k"]) * atr_at(ex["st_n"], j)
            elif trmode == "channel":
                k0 = max(0, j - int(ex["ch_n"]) + 1)
                lvl = float(np.nanmin(l[k0:j + 1])) if lng else float(np.nanmax(h[k0:j + 1]))
            elif trmode == "psar":
                step, amax = float(ex["psar_step"]), float(ex["psar_max"])
                pl, ph = min(l[j], l[j - 1]), max(h[j], h[j - 1])
                if psar is None:
                    psar = {"sar": pl if lng else ph, "ep": hh if lng else ll, "af": step}
                else:
                    x_ = h[j] if lng else l[j]
                    if (x_ - psar["ep"]) * sgn > 0:
                        psar["ep"], psar["af"] = x_, min(psar["af"] + step, amax)
                    psar["sar"] += psar["af"] * (psar["ep"] - psar["sar"])
                    psar["sar"] = min(psar["sar"], pl) if lng else max(psar["sar"], ph)
                lvl = psar["sar"]
            elif trmode == "ma":
                m = ma_s[j]
                if m == m and ((lng and c[j] < m) or (not lng and c[j] > m)):
                    pending = "MA"
            if lvl is not None and _ok(lvl):
                stop = better(stop, lvl)
        if cstop is not None:
            if struct:                           # orta nokta yalnız yukarı taşınır
                m_ = G.t_mid[j]
                if m_ == m_:
                    cstop = better(cstop, float(m_))
            if pending is None and j < end_j and ((c[j] < cstop) if lng else (c[j] > cstop)):
                pending = "TrendStop"
        if pending is None and rev and opp is not None and j < end_j and opp(j):
            pending = "Reverse"
    parts.append((end_j, c[end_j], qty, "Open" if end_j == n - 1 else "End", False, None))
    return parts, end_j, stop0, sd


WHY_TEXT = {
    "SL": "Stop-loss", "BE": "Break-even stop", "Trail": "Trailing stop", "TP1": "TP1", "TP2": "TP2",
    "Target": "Take-profit", "Time": "Time stop", "Open": "Still open — valued at the last close",
    "End": "End of the development period — closed at the close (hold-out starts next day)",
    "Reverse": "Opposite signal — closed at the next open",
    "TrendStop": "Close below the trailing channel midpoint — closed at the next open",
}


def _g(x):
    try:
        return f"{float(x):g}"
    except (TypeError, ValueError):
        return str(x)


def _trail_name(key, ex, P):
    tm = ex.get("trail", "strategy")
    if tm == "strategy":
        if key == "donchian2":
            return "Channel stop (exit-channel low)"
        if key == "ichimoku":
            return "Kijun stop"
        if key == "donch_atr":
            return f"Trailing stop close − {_g(P.get('trail_k', 2.5))} × ATR({int(P.get('atr_n', 14))})"
        if key == "crypto_trend":
            return f"Channel-midpoint stop ({int(P.get('n', 20))} days, on the close)"
        return "Trailing stop 2 × ATR (after TP1)"
    return {"chandelier": f"Chandelier stop {_g(ex.get('trail_k'))} × ATR({ex.get('trail_n')})",
            "atr_close": f"Trailing stop close − {_g(ex.get('trail_k'))} × ATR({ex.get('trail_n')})",
            "pct": f"Trailing stop {_g(ex.get('trail_pct'))} % below the high",
            "supertrend": f"SuperTrend stop ({ex.get('st_n')}, {_g(ex.get('st_k'))})",
            "psar": f"Parabolic SAR ({_g(ex.get('psar_step'))}, {_g(ex.get('psar_max'))})",
            "channel": f"Channel stop ({ex.get('ch_n')}-bar low)",
            "none": "Stop"}.get(tm, "Trailing stop")


def why_text(key, why, ex, P=None, long_=True):
    P = P or {}
    if why == "Trail":
        return _trail_name(key, ex, P) + " — stop in profit"
    if why == "TrailLoss":
        return _trail_name(key, ex, P) + " — raised stop, still a loss"
    if why == "SL":
        sm = ex.get("stop", "strategy")
        if sm == "strategy":
            return {"donchian2": "Stop-loss (exit-channel low)", "ichimoku": "Stop-loss (Kijun)",
                    "donch_atr": f"Stop-loss {_g(P.get('stop_k', 2))} × ATR({int(P.get('atr_n', 14))})"}.get(key, "Stop-loss")
        if sm == "atr":
            return f"Stop-loss {_g(ex.get('stop_atr_k'))} × ATR({ex.get('stop_atr_n')})"
        if sm == "pct":
            return f"Stop-loss {_g(ex.get('stop_pct'))} %"
        if sm == "swing":
            return f"Stop-loss at the {ex.get('stop_swing_n')}-bar swing {'low' if long_ else 'high'}"
        return "Stop-loss"
    if why == "Target":
        tm = ex.get("target")
        return {"r": f"Take-profit {_g(ex.get('tgt_r'))} R", "atr": f"Take-profit {_g(ex.get('tgt_atr_k'))} × ATR",
                "pct": f"Take-profit {_g(ex.get('tgt_pct'))} %"}.get(tm, "Take-profit")
    if why in ("TP1", "TP2") and ex.get("target") == "partial":
        return f"{why} {_g(ex.get('part_r') if why == 'TP1' else ex.get('part_r2'))} R"
    if why == "Time":
        return f"Time stop ({ex.get('time')} days)"
    if why == "MA":
        return (f"Close {'below' if long_ else 'above'} the {str(ex.get('ma_kind', 'ema')).upper()}{ex.get('ma_n')} "
                "— exit at the next open")
    return WHY_TEXT.get(why, why)
