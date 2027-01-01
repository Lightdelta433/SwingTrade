"""Kontroller — her çalıştırmada otomatik.

1. Lookahead testi (sinyaller): örnek tickerlarda veri belirli günlerde KESİLİR, strateji kesilmiş veriyle yeniden
   hesaplanır. Kesimden önceki her gün için karar (yön, stop, hedefler) tam veriyle aynı olmalı. Fark = gelecek veri
   kullanılmış → çalıştırma 'FAILED' olarak işaretlenir (gün ve alan gösterilir).
2. Lookahead testi (rejim filtreleri): aynı yöntem endeks serileriyle.
3. Yürütme: giriş sinyalden sonra, giriş fiyatı = o günün açılışı, çıkış fiyatı mumun içinde (veya gap → açılış).
4. Veri: sıralı tarih, tekrar yok, gelecekte tarih yok, aşırı sıçramalar (düzeltilmemiş bölünme şüphesi).
5. Örneklem: yön başına en az 30 işlem."""
import numpy as np
import pandas as pd

from . import filters as flt
from . import strategies as stg

FIELDS = ("long", "stop", "tp1", "tp2")


def _same(a, b):
    if a is None or b is None:
        return a is None and b is None
    for k in FIELDS:
        x, y = a.get(k), b.get(k)
        if isinstance(x, (int, float)) and isinstance(y, (int, float)):
            if not (abs(float(x) - float(y)) <= 1e-6 * max(1.0, abs(float(x)))):
                return False
        elif x != y:
            return False
    return True


def lookahead_signals(key, data, params_for, direction, ctx, i_from_for, picks, n_cut=2, window=120, unit="days"):
    """picks: test edilecek tickerlar. Döner: {'ok', 'tested', 'mismatch': [..], 'text'}"""
    tested, bad = 0, []
    for sym in picks:
        df = data.get(sym)
        if df is None or len(df) < 260:
            continue
        P0 = params_for(sym)
        i0 = i_from_for(df)
        span = len(df) - 1 - i0
        if span < 60:
            continue
        for P in stg.variants(key, P0):          # v1.5: ensemble'ın her alt modeli ayrı test edilir
            full = stg.make(key, df, sym, P, direction, ctx, i0)
            for frac in ((0.55, 0.85) if n_cut >= 2 else (0.7,)):
                cut = i0 + int(span * frac)
                part = stg.make(key, df.iloc[:cut + 1], sym, P, direction, ctx, i0)
                for i in range(max(i0, cut - window), cut + 1):
                    tested += 1
                    a, b = full.at(i), part.at(i)
                    if not _same(a, b):
                        bad.append({"ticker": sym, "date": str(df.index[i].date()), "cut": str(df.index[cut].date()),
                                    "full": _brief(a), "cut_data": _brief(b)})
                        break
    ok = not bad
    return {"ok": ok, "tested": tested, "mismatch": bad[:5],
            "text": (f"Signals identical with truncated data on {tested} test {unit}" if ok else
                     f"LOOKAHEAD: {len(bad)} signal(s) change when future bars are removed")}


def _brief(s):
    if not s:
        return None
    return {k: (round(float(s[k]), 4) if isinstance(s.get(k), (int, float)) and not isinstance(s.get(k), bool)
                else s.get(k)) for k in FIELDS}


def lookahead_market(build, idx_df, n_cut=3):
    """build(kesik_idx_df) → filters.Market. Rejim serileri kesimden önce aynı mı?"""
    m_full = build(idx_df)
    bad, tested = [], 0
    n = len(idx_df)
    for frac in (0.5, 0.75, 0.95)[:n_cut]:
        cut = int(n * frac)
        if cut < 260:
            continue
        m_cut = build(idx_df.iloc[:cut + 1])
        for d in idx_df.index[max(0, cut - 250):cut + 1]:
            tested += 1
            a, b = m_full.state(d), m_cut.state(d)
            keys = ("trend", "trend_band", "trend_f", "band_f", "vol", "panic", "chop")
            diffs = [k for k in keys if a[k] != b[k]]
            for k in ("vix_ratio", "vix_rank", "term", "er_f", "evrp"):  # sayısal filtre değerleri (v1.7: eVRP)
                x, y = a[k], b[k]
                if (x == x) != (y == y) or (x == x and abs(x - y) > 1e-9 * max(1.0, abs(x))):
                    diffs.append(k)
            if a["breadth"] != b["breadth"] and m_full.breadth is not None and m_cut.breadth is not None:
                diffs.append("breadth")
            if diffs:
                bad.append({"date": str(d.date()), "fields": diffs})
                break
    ok = not bad
    return {"ok": ok, "tested": tested, "mismatch": bad[:5],
            "text": (f"Regime filters identical with truncated data on {tested} test days" if ok else
                     "LOOKAHEAD in the regime filters")}


def _entry_bad(t, o, h, lo=None):
    """Einstieg = Eröffnung; bei einer Stop-Order (v3.1) die Order selbst oder die höhere Eröffnung, und nur wenn das Hoch sie erreicht."""
    if t.get("_lim") is not None and t.get("side") == "Short":     # v3.5
        return abs(max(o, t["_lim"]) - t["entry_price"]) > 1e-6 * max(1.0, o) or h < t["_lim"]
    if t.get("_lim") is not None:                # v3.3: Limit-Order oder die tiefere Eröffnung
        return abs(min(o, t["_lim"]) - t["entry_price"]) > 1e-6 * max(1.0, o) or (lo is not None and lo > t["_lim"])
    g = t.get("_trig")
    want = o if g is None else max(o, g)
    return abs(want - t["entry_price"]) > 1e-6 * max(1.0, o) or (g is not None and h < g)


def execution(trades, data):
    bad = []
    for t in trades:
        df = data[t["ticker"]]
        if t.get("_ebar") is not None:          # v1.6: gün içi — mum zaman damgalarıyla
            eb, sb = t["_ebar"], t["_sbar"]
            if not eb > sb:
                bad.append(f"{t['ticker']} {eb}: entry not after the signal candle")
                continue
            o = float(df.at[eb, "Open"])
            if _entry_bad(t, o, float(df.at[eb, "High"])):
                bad.append(f"{t['ticker']} {eb}: entry price is not the candle open")
            for (b, px, _f) in t["_xbars"]:
                lo, hi = float(df.at[b, "Low"]), float(df.at[b, "High"])
                if b < eb:
                    bad.append(f"{t['ticker']} {b}: exit before entry")
                if not (lo - 1e-6 * hi <= px <= hi + 1e-6 * hi):
                    bad.append(f"{t['ticker']} {b}: fill {px:.4f} outside the candle's range")
            if len(bad) > 20:
                break
            continue
        ed, xd = pd.Timestamp(t["entry_date"]), pd.Timestamp(t["exit_date"])
        if not ed > pd.Timestamp(t["signal_date"]):
            bad.append(f"{t['ticker']} {t['entry_date']}: entry not after the signal")
            continue
        o = float(df.at[ed, "Open"])
        if _entry_bad(t, o, float(df.at[ed, "High"]), float(df.at[ed, "Low"])):
            bad.append(f"{t['ticker']} {t['entry_date']}: entry price is not the open")
        if xd < ed:
            bad.append(f"{t['ticker']}: exit before entry")
        for (d, px, _f) in t["_parts"]:
            lo, hi = float(df.at[d, "Low"]), float(df.at[d, "High"])
            if not (lo - 1e-6 * hi <= px <= hi + 1e-6 * hi):
                bad.append(f"{t['ticker']} {d.date()}: exit price {px:.4f} outside the day's range")
        if len(bad) > 20:
            break
    return {"ok": not bad, "issues": bad[:10],
            "text": (("Entries at the limit order (or the open below it)" if any(t.get("_lim") is not None for t in trades) else
                      "Entries at the next open" if not any(t.get("_trig") is not None for t in trades) else
                      "Entries at the stop order (or the open above it)") + ", exits inside the candle's range" if not bad
                     else f"{len(bad)} execution issue(s)")}


def data_quality(data, end):
    issues, jumps = [], 0
    today = pd.Timestamp.today().normalize() + pd.Timedelta(days=1)
    for t, df in data.items():
        if not df.index.is_monotonic_increasing or df.index.has_duplicates:
            issues.append(f"{t}: dates not sorted / duplicated")
        if len(df) and df.index[-1] > today:
            issues.append(f"{t}: dates in the future")
        r = df["Close"].pct_change().abs()
        jumps += int((r > 0.6).sum())
    return {"ok": not issues, "issues": issues[:10], "jumps": jumps,
            "text": (f"Data sorted, no future dates · {jumps} day(s) with moves > 60 % (check for unadjusted splits)"
                     if not issues else f"{len(issues)} data issue(s)")}


def sample_size(trades):
    n_l = sum(1 for t in trades if t["side"] == "Long")
    n_s = sum(1 for t in trades if t["side"] == "Short")
    warn = [f"only {n} {s} trades — too few for reliable figures" for s, n in (("long", n_l), ("short", n_s)) if 0 < n < 30]
    return {"ok": not warn, "issues": warn, "text": "Enough trades per side (≥ 30)" if not warn else "; ".join(warn)}


def market_builder(vix_df, closes, crypto, qqq_df, p=None, vix3m_df=None):
    def build(idx_df):
        cut = idx_df.index[-1]
        v = vix_df[vix_df.index <= cut] if vix_df is not None else None
        cl = closes[closes.index <= cut] if closes is not None else None
        q = qqq_df[qqq_df.index <= cut] if qqq_df is not None else None
        v3 = vix3m_df[vix3m_df.index <= cut] if vix3m_df is not None else None
        return flt.Market(idx_df, v, cl, crypto, q, p=p, vix3m_df=v3)
    return build
