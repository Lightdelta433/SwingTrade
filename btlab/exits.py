"""Çıkış motoru (günlük mumlar). Giriş: sinyal mumundan sonraki açılış. Her mumda sıra: süre stopu (açılışta) → yapısal
stop güncellemesi (yalnız TAMAMLANMIŞ mumlarla) → stop (önce; açılış stopun ötesindeyse açılıştan dolar = gap) → hedef(ler)
→ trailing güncellemesi (bir sonraki mumdan itibaren geçerli).

Strateji varsayılanları (Pulse botu v5.14 ile aynı, süre sınırı yok):
  donchian2  stop = son n_exit tamamlanmış günün dibi (sadece yukarı), hedef yok
  ichimoku   stop = tamamlanmış mumların Kijun'u (sadece lehte), hedef yok
  diğerleri  TP1'de %40 satış + stop girişe, kalan TP2'de; TP1'den sonra en yüksek − 2 × ATR trailing
Değişiklikler (ex): stop (atrK / pctK), target (rX = tüm pozisyon X R'de / none), trail (atrK girişten / none), time (gün)."""
import numpy as np
import pandas as pd

PART1 = 0.40
TRAIL_K = 2.0


def simulate(G, i, sg, sd, tp1, tp2, ex, last=None):
    """→ (parts, xi, stop0, sd) · parts = [(j, fiyat, oran, neden, gap, stop_seviyesi|None)]
    last: son kullanılabilir mum (geliştirme dönemi sonu). Pozisyon orada hâlâ açıksa o günün kapanışında kapanır
    ("End") — böylece geliştirme dönemindeki hiçbir işlem kilitli hold-out verisine bakmaz."""
    key = G.key
    o, h, l, c, n, dates = G.o, G.h, G.l, G.c, G.n, G.dates
    ei = i + 1
    lng = sg["long"]
    entry = o[ei]
    a = G.atr_at(i)
    stop = float(sg["stop"])
    smode, tmode, trmode = ex.get("stop", "strategy"), ex.get("target", "strategy"), ex.get("trail", "strategy")
    if smode != "strategy":
        dist = float(smode[3:]) * a if smode.startswith("atr") else float(smode[3:]) / 100.0 * entry
        stop = entry - dist if lng else entry + dist
        sd = dist
    full = None
    if tmode == "none":
        tp1 = tp2 = None
    elif tmode.startswith("r"):
        full = entry + float(tmode[1:]) * sd if lng else entry - float(tmode[1:]) * sd
        tp1 = tp2 = None
    struct = trmode == "strategy"
    k_tr = float(trmode[3:]) if trmode.startswith("atr") else None
    days = int(ex.get("time") or 0)
    t_end = dates[ei] + pd.Timedelta(days=days) if days > 0 else None
    nx = int(G.P.get("n_exit", 20)) if key == "donchian2" else 20
    kij = G.ichi["kij"] if key == "ichimoku" and getattr(G, "ichi", None) is not None else None
    stop0 = stop
    qty, done1, hi, lo = 1.0, False, entry, entry
    parts = []
    end_j = n - 1 if last is None else max(ei, min(n - 1, int(last)))
    for j in range(ei, end_j + 1):
        if t_end is not None and dates[j] >= t_end:
            parts.append((j, o[j], qty, "Time", False, None))
            return parts, j, stop0, sd
        if struct and key == "donchian2":
            seg_l, seg_h = l[max(0, j - nx):j], h[max(0, j - nx):j]
            if len(seg_l):
                ch = float(np.nanmin(seg_l)) if lng else float(np.nanmax(seg_h))
                if ch == ch:
                    stop = max(stop, ch) if lng else min(stop, ch)
        if struct and kij is not None and j > ei:
            kj = kij[j - 1]
            if kj == kj:
                stop = max(stop, kj) if lng else min(stop, kj)
        if lng:
            if l[j] <= stop:
                why = "Trail" if stop > entry else ("BE" if done1 else "SL")
                parts.append((j, min(o[j], stop), qty, why, bool(o[j] < stop), stop))
                return parts, j, stop0, sd
            if full is not None and h[j] >= full:
                parts.append((j, max(o[j], full), qty, "Target", False, None))
                return parts, j, stop0, sd
            if tp1 is not None and not done1 and h[j] >= tp1:
                q1 = qty * PART1
                parts.append((j, max(o[j], tp1), q1, "TP1", False, None))
                qty -= q1
                done1 = True
                stop = max(stop, entry)
            if tp2 is not None and h[j] >= tp2:
                parts.append((j, max(o[j], tp2), qty, "TP2", False, None))
                return parts, j, stop0, sd
            hi = max(hi, h[j])
            if struct and key not in ("donchian2", "ichimoku") and done1 and a > 0:
                stop = max(stop, hi - TRAIL_K * a)
            if k_tr and a > 0:
                stop = max(stop, hi - k_tr * a)
        else:
            if h[j] >= stop:
                why = "Trail" if stop < entry else ("BE" if done1 else "SL")
                parts.append((j, max(o[j], stop), qty, why, bool(o[j] > stop), stop))
                return parts, j, stop0, sd
            if full is not None and l[j] <= full:
                parts.append((j, min(o[j], full), qty, "Target", False, None))
                return parts, j, stop0, sd
            if tp1 is not None and not done1 and l[j] <= tp1:
                q1 = qty * PART1
                parts.append((j, min(o[j], tp1), q1, "TP1", False, None))
                qty -= q1
                done1 = True
                stop = min(stop, entry)
            if tp2 is not None and l[j] <= tp2:
                parts.append((j, min(o[j], tp2), qty, "TP2", False, None))
                return parts, j, stop0, sd
            lo = min(lo, l[j])
            if struct and key not in ("donchian2", "ichimoku") and done1 and a > 0:
                stop = min(stop, lo + TRAIL_K * a)
            if k_tr and a > 0:
                stop = min(stop, lo + k_tr * a)
    parts.append((end_j, c[end_j], qty, "Open" if end_j == n - 1 else "End", False, None))
    return parts, end_j, stop0, sd


WHY_TEXT = {
    "SL": "Stop-loss", "BE": "Break-even stop (after TP1)", "Trail": "Trailing stop", "TP1": "TP1", "TP2": "TP2",
    "Target": "Take-profit", "Time": "Time stop", "Open": "Still open — valued at the last close",
    "End": "End of the development period — closed at the close (hold-out starts next day)",
}


def why_text(key, why, ex):
    if why == "Trail" and ex.get("trail", "strategy") == "strategy":
        if key == "donchian2":
            return "Channel stop (exit-channel low, stop in profit)"
        if key == "ichimoku":
            return "Kijun stop (stop in profit)"
        return "Trailing stop 2 × ATR (after TP1)"
    if why == "Trail":
        return f"Trailing stop {ex['trail'][3:]} × ATR"
    if why == "SL" and ex.get("stop", "strategy") == "strategy":
        return {"donchian2": "Stop-loss (exit-channel low)", "ichimoku": "Stop-loss (Kijun)"}.get(key, "Stop-loss")
    if why == "SL":
        s = ex["stop"]
        return f"Stop-loss {s[3:]} × ATR" if s.startswith("atr") else f"Stop-loss {s[3:]} %"
    if why == "Target":
        return f"Take-profit {ex['target'][1:]} R"
    if why == "Time":
        return f"Time stop ({ex.get('time')} days)"
    return WHY_TEXT.get(why, why)
