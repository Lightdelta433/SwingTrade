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
  cloud_bo   (v1.6) aşama 1: giriş tarafında buluttan dışarı kapanış → sonraki açılışta çık ("CloudFail"); öbür yandan
             kapanış → kalan pay sonraki açılışta eklenir ("Add", parts içinde negatif oran). Ana çıkış P["exit"]:
             kijun (kapanış Kijun'un ötesinde; Kijun işlem tarafındayken yalnız lehte taşınır), kijun_stop (mum içi stop),
             inside (buluta geri kapanış), far (bulutun öbür yanına kapanış) — kapanış esaslılar sonraki açılışta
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


def fill_px(G, i, sg):
    """v3.1: Einstiegskurs in Kerze i + 1 — Eröffnung, oder bei einer Stop-Order (sg["trig"]) die Order bzw. bei einer Kurslücke die
    Eröffnung darüber. None = Order nicht erreicht. Die Order steht am Schluss von i fest."""
    px, t, lim = float(G.o[i + 1]), sg.get("trig"), sg.get("lim")
    if lim is not None and not sg["long"]:       # v3.5: Verkaufs-Limit über dem Kurs (Short)
        return px if px >= lim else (float(lim) if G.h[i + 1] > lim * (1 + 1e-4) else None)
    if lim is not None:                          # v3.3: Limit-Order — gefüllt nur, wenn der Kurs darunter handelt
        return px if px <= lim else (float(lim) if G.l[i + 1] < lim * (1 - 1e-4) else None)
    if t is None:
        return px
    return px if px >= t else (float(t) if G.h[i + 1] >= t else None)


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
    entry = float(o[ei]) if sg.get("trig") is None and sg.get("lim") is None else float(fill_px(G, i, sg))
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
    k_min = float(ex.get("stop_min_atr") or 0.0)  # v1.7 Stop-Run-Schutz: Strateji-Stop mindestens k × ATR weg
    if smode == "strategy" and k_min > 0 and a > 0 and key not in ("crypto_trend", "cloud_bo") and np.isfinite(stop):
        if (entry - stop) * sgn < k_min * a:
            stop = entry - sgn * k_min * a
        sd = max(sd, (entry - stop) * sgn)

    # ---- hedefler
    tmode = ex.get("target", "strategy")
    frac1, full = float(sg.get("part1") or PART1), None        # v3.5: fib_pull verkauft die Hälfte
    if tmode == "none":
        tp1 = tp2 = None
    elif tmode == "r":
        full, tp1, tp2 = entry + sgn * float(ex["tgt_r"]) * sd, None, None
    elif tmode == "atr":
        full, tp1, tp2 = entry + sgn * float(ex["tgt_atr_k"]) * atr_at(ex["tgt_atr_n"], i), None, None
    elif tmode == "pct":
        full, tp1, tp2 = entry * (1 + sgn * float(ex["tgt_pct"]) / 100.0), None, None
    elif tmode == "partial":
        u_ = {"atr": atr_at(14, i), "pct": entry / 100.0}.get(str(ex.get("part_unit", "r")), sd)      # v2.8: R, ATR oder %
        tp1 = entry + sgn * float(ex["part_r"]) * u_
        frac1 = float(ex["part_pct"]) / 100.0
        tp2 = entry + sgn * float(ex["part_r2"]) * u_ if float(ex["part_r2"]) > 0 else None

    if tmode == "strategy" and sg.get("full") is not None:     # v1.8: ORB-Ziel (aus plan)
        full = float(sg["full"])

    # ---- trailing
    trmode = ex.get("trail", "strategy")
    struct = trmode == "strategy"
    ch_n = int(ex.get("ch_n") or 20)
    rz = getattr(G, "resize", None)              # v3.3: nq_trend — Größe ändert sich in der laufenden Position
    tk, tn, tstart = float(ex.get("trail_k", 3.0)), int(ex.get("trail_n", 14)), ex.get("trail_start", "now")
    if struct and key == "donch_atr":
        trmode, tk, tn, tstart = "atr_close", float(P.get("trail_k", 2.5)), int(P.get("atr_n", 14)), "now"
        if P.get("trail_ch"):                    # v3.3: trend_duo — Kanal-Stop
            trmode, ch_n = "channel", int(P["trail_ch"])
        struct = False
    be = ex.get("breakeven", "strategy")
    rv = ex.get("reverse", "strategy")
    rev = rv == "on" or (rv == "strategy" and key == "donch_atr" and int(P.get("reverse", 1)) == 1)
    days = int(ex.get("time") or 0)
    t_end = dates[ei] + pd.Timedelta(days=days) if days > 0 else None
    t_tp1 = ex.get("time_mode", "always") == "no_tp1"
    nx = int(P.get("n_exit", 20)) if key == "donchian2" else 20
    kij = G.ichi["kij"] if key == "ichimoku" and getattr(G, "ichi", None) is not None else None
    ma_s = G.ma(ex.get("ma_kind", "ema"), ex.get("ma_n", 20)) if trmode == "ma" else None

    lk_r, lk_b = float(ex.get("lock_r") or 0.0), float(ex.get("lock_back") or 50.0) / 100.0   # v2.1: Gewinn sichern
    er_mode = str(ex.get("earn", "hold"))        # v2.1: hold | flat | cushion
    er_last = getattr(G, "earn_last", None) if er_mode != "hold" else None
    er_r = float(ex.get("earn_r") or 0.0)

    stop0 = stop
    cstop = None                                 # kapanış esaslı stop (Crypto trend ensemble)
    if key == "crypto_trend" and smode == "strategy" and getattr(G, "t_mid", None) is not None:
        cstop = stop
        stop = -np.inf if lng else np.inf
    if sg.get("nostop") and smode == "strategy":  # v1.8: Studien-Strategien ohne Stop (R = Nominal 2 × ATR)
        stop = -np.inf if lng else np.inf
    cx = getattr(G, "close_exit", None)          # v1.8: kapanış esaslı strateji çıkışı (Schluss j → nächstes Open)
    hm_ = int(sg.get("hold_min") or 0)           # v1.8: ORB — Haltedauer ab Einstieg (Kerzenbeginn ≥ → Open)
    t_hold = dates[ei] + pd.Timedelta(minutes=hm_) if hm_ > 0 else None
    sess = getattr(G, "sess_last", None)         # v1.8: ORB — Sitzungsende (16:00 New York) → Schlusskurs
    pe = getattr(G, "part_exit", None) if tmode == "strategy" else None     # v2.0: Teilverkauf (Schluss j → nächstes Open)
    p_frac = None
    cl = None                                    # v1.6: Cloud breakout — aşama 1 / ekleme / bulut çıkışları
    ce = getattr(G, "eod_only", None)      # v2.7: Tageswolke auf 4h-Kerzen → Schluss = Tagesschluss
    if key == "cloud_bo" and getattr(G, "cl_lo", None) is not None:
        st1 = int(sg.get("stage", 2)) == 1
        cl = {"st1": st1, "add": (1.0 - float(sg.get("held0", 1.0))) if st1 else 0.0, "run": 1, "add_at": None,
              "mode": str(P.get("exit", "kijun")), "min": int(P.get("min_in", 1)),
              "lvl": None if st1 else G.cloud_level(i, lng),
              "cs": smode == "strategy" and str(P.get("stop_line", "off")) != "off",      # v1.6.1: bulut stopu
              "trail": str(P.get("stop_trail", "on")) == "on"}
        if smode == "strategy" and (st1 or cl["mode"] != "kijun_stop"):
            stop = -np.inf if lng else np.inf     # kapanış esaslı: mum içi stop yok
            if cl["cs"]:
                stop = float(sg["stop"])          # bulut çizgisinin % X ötesinde stop emri
    if trace is not None:
        trace.update({"tp1": tp1, "tp2": tp2, "full": full, "stops": []})
    qty, done1, be_done, hh, ll = 1.0, False, False, entry, entry
    if cl is not None:
        qty = float(sg.get("held0", 1.0))
    trail_on = tstart == "now"
    psar = None
    pending = None
    parts = []
    end_j = n - 1 if last is None else max(ei, min(n - 1, int(last)))

    for j in range(ei, end_j + 1):
        if pending is not None:                  # karar önceki kapanışta → bu açılışta çık
            parts.append((j, o[j], qty, pending, False, None))
            return parts, j, stop0, sd
        if p_frac is not None:                   # v2.0: Teilverkauf am letzten Schluss entschieden
            parts.append((j, o[j], qty * p_frac, "Part", False, None))
            qty, p_frac, pe = qty * (1.0 - p_frac), None, None
            if be == "tp1" or (be == "strategy" and str(P.get("part_be", "off")) == "on"):
                if (o[j] - entry) * sgn > 0:     # nur im Gewinn, sonst läge der Stop schon über dem Kurs
                    stop = better(stop, entry)
                    be_done = True
        if cl is not None and cl["add_at"] == j:   # aşama 2: kırılım kapanışından sonraki açılışta kalan pay
            parts.append((j, o[j], -cl["add"], "Add", False, None))
            qty += cl["add"]
        if rz is not None and j > ei:
            f_ = rz(j, i)
            if abs(f_) > 1e-9:
                parts.append((j, o[j], f_, "Trim" if f_ > 0 else "AddTo", False, None))
                qty -= f_
        if t_end is not None and dates[j] >= t_end and not (t_tp1 and done1):     # v1.7: no_tp1 = nur ohne TP1
            parts.append((j, o[j], qty, "Time", False, None))
            return parts, j, stop0, sd
        if t_hold is not None and dates[j] >= t_hold:
            parts.append((j, o[j], qty, "Hold", False, None))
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
        if cl is not None and struct and smode == "strategy" and not cl["st1"] and cl["mode"] == "kijun_stop" and j > ei \
                and (ce is None or ce[j - 1]):
            kj = G.ichi["kij"][j - 1]                # yalnız Kijun işlem tarafındayken, yalnız lehte
            if kj == kj and ((kj < c[j - 1]) if lng else (kj > c[j - 1])):
                stop = better(stop, kj)
        if cl is not None and cl["cs"] and cl["trail"] and j > ei:   # bulut çizgisiyle, yalnız lehte
            lv = G.cloud_stop(j - 1, lng, 1 if cl["st1"] else 2)
            if lv == lv:
                stop = better(stop, lv)
        if trace is not None:
            lv_ = stop if cstop is None else cstop
            if lv_ is not None and not np.isfinite(lv_):     # v1.8: kein Stop → keine Linie
                lv_ = None
            if lv_ is None and struct and getattr(G, "stop_at", None) is not None:   # v1.9: Trailing-Niveau (Schlusskurs)
                lv_ = G.stop_at(j - 1, i)
            if cl is not None and struct:
                lv_ = _cloud_shown(G, cl, j, lng, stop)
            trace["stops"].append((j, lv_))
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
        if j == ei and key == "fib_pull" and sg.get("lim") is not None:      # v3.5: Hoch evtl. vor der Füllung → Ziel erst ab dem Folgetag
            reach = (lambda lv: False)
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
        if sess is not None and sess[j]:
            parts.append((j, c[j], qty, "Session", False, None))
            return parts, j, stop0, sd
        if er_last is not None and er_last[j] and j < end_j:      # v2.1: letzte Kerze vor den Zahlen → zum Schluss raus
            if er_mode == "flat" or (c[j] - entry) * sgn < er_r * sd:
                parts.append((j, c[j], qty, "Earnings", False, None))
                return parts, j, stop0, sd
        # mum sonu güncellemeleri (bir sonraki mumdan geçerli)
        hh, ll = max(hh, h[j]), min(ll, l[j])
        mfe_r = ((hh - entry) if lng else (entry - ll)) / sd if sd > 0 else 0.0
        if not trail_on and ((tstart == "r" and mfe_r >= float(ex.get("trail_after_r", 1.0))) or
                             (tstart == "tp1" and done1)):
            trail_on = True
        if lk_r > 0 and mfe_r >= lk_r - 1e-9:                     # v2.1: gesicherter Gewinn, nur zugunsten
            stop = better(stop, (entry + (1 - lk_b) * (hh - entry)) if lng else (entry - (1 - lk_b) * (entry - ll)))
        if be == "r" and not be_done and mfe_r >= float(ex.get("be_r", 1.0)):
            stop = better(stop, entry)
            be_done = True
        if struct and key not in ("donchian2", "ichimoku", "cloud_bo", "fib_pull") and done1 and a > 0:     # v2.8: Wolke führt den Rest selbst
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
                k0 = max(0, j - ch_n + 1)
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
        if cx is not None and struct and pending is None and j < end_j:
            pending = cx(j, lng, i, sg) or None
        if pe is not None and pending is None and j < end_j:
            p_frac = pe(j, lng, i, sg, entry, sd)
        if cl is not None and pending is None and j < end_j and (ce is None or ce[j]):
            lo_j, hi_j = G.cl_lo[j], G.cl_hi[j]
            if lo_j == lo_j and hi_j == hi_j:
                if cl["st1"]:
                    if lo_j <= c[j] <= hi_j:
                        cl["run"] += 1
                    elif (c[j] < lo_j) if lng else (c[j] > hi_j):
                        pending = "CloudFail"        # giriş tarafına geri döndü → aşama 1 kapanır
                    else:                            # öbür yandan çıktı → aşama 2
                        cl["st1"] = False
                        if cl["run"] >= cl["min"] and cl["add"] > 0:
                            cl["add_at"] = j + 1
                        lv0 = G.cloud_level(j, lng)
                        cl["lvl"] = lv0
                        if struct and smode == "strategy" and cl["mode"] == "kijun_stop" and not cl["cs"]:
                            stop = better(stop, lv0)
                        if cl["cs"]:                 # stop kırılan kenara geçer (yalnız lehte)
                            lv = G.cloud_stop(j, lng, 2)
                            if lv == lv:
                                stop = better(stop, lv)
                elif struct:
                    m_, ref = cl["mode"], None
                    if m_ == "kijun":
                        kj = G.ichi["kij"][j]
                        if kj == kj and ((kj < c[j]) if lng else (kj > c[j])):
                            cl["lvl"] = better(cl["lvl"], float(kj))
                        ref = cl["lvl"]
                    elif m_ == "inside":
                        ref = hi_j if lng else lo_j
                    elif m_ == "far":
                        ref = lo_j if lng else hi_j
                    if ref is not None and ((c[j] < ref) if lng else (c[j] > ref)):
                        pending = "CloudExit"
        if pending is None and rev and opp is not None and j < end_j and opp(j):
            pending = "Reverse"
    parts.append((end_j, c[end_j], qty, "Open" if end_j == n - 1 else "End", False, None))
    return parts, end_j, stop0, sd


def _cloud_shown(G, cl, j, lng, stop):
    """Grafik için j. mumda geçerli çıkış seviyesi (Cloud breakout): kapanış seviyesi ile stop emrinden yakın olanı."""
    lo, hi = G.cl_lo[j], G.cl_hi[j]
    m_ = cl["mode"]
    if cl["st1"]:
        lv = lo if lng else hi
    elif m_ == "kijun":
        lv = cl["lvl"]
    elif m_ == "inside":
        lv = hi if lng else lo
    elif m_ == "far":
        lv = lo if lng else hi
    else:
        lv = None
    if m_ == "kijun_stop" and not cl["st1"]:
        return stop
    if cl.get("cs") and _ok(stop):
        if lv is None or not _ok(lv):
            return stop
        return max(lv, stop) if lng else min(lv, stop)
    return lv if lv is not None else stop


def _cloud_stop_name(P):
    pct = _g(P.get("stop_pct", 1.0))
    side = "broken cloud edge" if P.get("stop_line") == "near" else "far side of the cloud"
    return f"Cloud stop {pct} % beyond the {side}"


CLOUD_WHY = {"kijun": "Close {} the Kijun (trailing) — closed at the next open",
             "inside": "Close back inside the cloud — closed at the next open",
             "far": "Close through the far side of the cloud — closed at the next open"}

WHY_TEXT = {
    "SL": "Stop-loss", "BE": "Break-even stop", "Trail": "Trailing stop", "TP1": "TP1", "TP2": "TP2",
    "Target": "Take-profit", "Time": "Time stop", "Open": "Still open — valued at the last close",
    "End": "End of the development period — closed at the close (hold-out starts next day)",
    "Reverse": "Opposite signal — closed at the next open",
    "TrendStop": "Close below the trailing channel midpoint — closed at the next open",
    "CloudFail": "Stage 1 failed — close back out of the cloud on the entry side, closed at the next open",
    "CloudExit": "Cloud exit — closed at the next open",
    "Momentum": "Momentum turned — closed at the next open",      # v2.8
    "Add": "Stage 2 — the rest added at the next open after the breakout close",
    # v1.8
    "Signal": "Signal changed — closed at the next open",
    "Resize": "Target size changed — closed and reopened at the new size at the next open",
    "Cross": "Crossed back — closed at the next open",
    "Z": "z-score back at the exit level — closed at the next open",
    # v2.0
    "Part": "Partial sale at the open",
    # v3.3 (own.py)
    "Bounce": "Close above the previous day's high — sold at the next open",
    "Flat": "Target size 0 % — closed at the next open",
    "Trim": "Size down", "AddTo": "Size up",
    "MaxDays": "Maximum holding time reached — closed at the next open",
    "Earnings": "Sold before the earnings report — at the close of the last candle before it",
    "Session": "Session close (16:00 New York) — closed at the candle's close",
}
# kapanış esaslı çıkış: aynı kapanıştaki yeni sinyal aynı açılışta girer (v1.8: + Signal / Resize / Cross / Z)
RESUME = ("Reverse", "Momentum", "CloudFail", "CloudExit", "Signal", "Resize", "Cross", "Z", "Rule",
          "Bounce", "Flat",      # v3.3
          "MaxDays", "Fakeout", "LevelTop", "DoubleTop", "TripleTop", "HeadShoulders")  # v2.3: + Fakeout · v2.4: + Topbildung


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
            if P.get("trail_ch"):
                return f"Channel stop ({int(P['trail_ch'])}-day low / high)"
            return f"Trailing stop close − {_g(P.get('trail_k', 2.5))} × ATR({int(P.get('atr_n', 14))})"
        if key == "crypto_trend":
            return f"Channel-midpoint stop ({int(P.get('n', 20))} days, on the close)"
        if key == "cloud_bo":
            nm = _cloud_stop_name(P) if P.get("stop_line", "off") != "off" else ""
            if P.get("exit") == "kijun_stop":
                return (nm + " / Kijun stop") if nm else "Kijun stop"
            return nm or "Stop"
        return "Trailing stop 2 × ATR (after TP1)"
    return {"chandelier": f"Chandelier stop {_g(ex.get('trail_k'))} × ATR({ex.get('trail_n')})",
            "atr_close": f"Trailing stop close − {_g(ex.get('trail_k'))} × ATR({ex.get('trail_n')})",
            "pct": f"Trailing stop {_g(ex.get('trail_pct'))} % below the high",
            "supertrend": f"SuperTrend stop ({ex.get('st_n')}, {_g(ex.get('st_k'))})",
            "psar": f"Parabolic SAR ({_g(ex.get('psar_step'))}, {_g(ex.get('psar_max'))})",
            "channel": f"Channel stop ({ex.get('ch_n')}-bar low)",
            "none": "Stop"}.get(tm, "Trailing stop")


TOPS = {"LevelTop": "Turned down from the same level on several days: top",       # v2.4
        "DoubleTop": "Double top", "TripleTop": "Triple top", "HeadShoulders": "Head and shoulders"}


def why_text(key, why, ex, P=None, long_=True):
    P = P or {}
    if why == "Trail":
        return _trail_name(key, ex, P) + " — stop in profit"
    if why == "TrailLoss":
        return _trail_name(key, ex, P) + " — raised stop, still a loss"
    if why == "SL":
        sm = ex.get("stop", "strategy")
        if sm == "strategy":
            if key == "cloud_bo":
                return ("Stop-loss — " + _cloud_stop_name(P)) if P.get("stop_line", "off") != "off" \
                    else "Stop-loss (Kijun or cloud edge)"
            return {"donchian2": "Stop-loss (exit-channel low)", "ichimoku": "Stop-loss (Kijun)",
                    "dip_limit": f"Emergency stop {_g(P.get('stop_atr', 4))} × ATR below the entry",
                    "fib_pull": "Stop-loss below the " + {"618": "61.8 % level", "786": "78.6 % level"}.get(str(P.get("stop", "618")), "low"),
                    "donch_atr": f"Stop-loss {_g(P.get('stop_k', 2))} × ATR({int(P.get('atr_n', 14))})",
                    "orb_retest": ("Stop-loss — other side of the opening range" if P.get("stop", "or") == "or"
                                   else f"Stop-loss {_g(P.get('stop_pct'))} % beyond the level")}.get(key, "Stop-loss")
        if sm == "atr":
            return f"Stop-loss {_g(ex.get('stop_atr_k'))} × ATR({ex.get('stop_atr_n')})"
        if sm == "pct":
            return f"Stop-loss {_g(ex.get('stop_pct'))} %"
        if sm == "swing":
            return f"Stop-loss at the {ex.get('stop_swing_n')}-bar swing {'low' if long_ else 'high'}"
        return "Stop-loss"
    if why == "Target" and key == "orb_retest" and ex.get("target", "strategy") == "strategy":
        return ("Take-profit at the pre-retest extreme" if P.get("target", "mfe") == "mfe"
                else f"Take-profit {_g(P.get('tgt_r'))} R")
    if why == "Target":
        tm = ex.get("target")
        return {"r": f"Take-profit {_g(ex.get('tgt_r'))} R", "atr": f"Take-profit {_g(ex.get('tgt_atr_k'))} × ATR",
                "pct": f"Take-profit {_g(ex.get('tgt_pct'))} %"}.get(tm, "Take-profit")
    if why in ("TP1", "TP2") and ex.get("target") == "partial":
        return (f"{why} {_g(ex.get('part_r') if why == 'TP1' else ex.get('part_r2'))} "
                + {"atr": "ATR", "pct": "%"}.get(str(ex.get("part_unit", "r")), "R"))
    if why == "Time":
        return f"Time stop ({ex.get('time')} days{', TP1 not reached' if ex.get('time_mode') == 'no_tp1' else ''})"
    if why == "CloudExit" and key == "cloud_bo":
        return CLOUD_WHY.get(P.get("exit", "kijun"), WHY_TEXT["CloudExit"]).format("below" if long_ else "above")
    if why == "Hold":                            # v1.8: ORB-Haltedauer
        return f"Hold time {int(P.get('hold_min', 60))} min over — closed at the next candle's open"
    if why == "Cross" and key == "vp_macd":
        return "MACD crossed below the signal line — closed at the next open"
    if why == "Bounce" and not long_:            # v3.5: fib_pull Short
        return "Close below the previous day's low — closed at the next open"
    if why == "Cross" and key == "bb_open":
        return "Close beyond the exit band — closed at the next open"
    if why == "Cross" and key == "kama":
        return f"Close back {'below' if long_ else 'above'} KAMA — closed at the next open"
    if why == "Rule":                            # v1.9: public.py
        from . import public, traders
        return traders.why(key, P, long_) if key in traders.KEYS else public.why(key, P, long_)
    if why in TOPS:                              # v2.4: traders.py
        return f"{TOPS[why]} formed — closed at the next open"
    if why == "Fakeout":
        return f"Fake breakout: close back {'below' if long_ else 'above'} the base top — closed at the next open"
    if why == "MaxDays":                         # v2.0: traders.py
        return f"Held {int(P.get('max_days', 0))} trading days — closed at the next open"
    if why == "MA":
        return (f"Close {'below' if long_ else 'above'} the {str(ex.get('ma_kind', 'ema')).upper()}{ex.get('ma_n')} "
                "— exit at the next open")
    return WHY_TEXT.get(why, why)
