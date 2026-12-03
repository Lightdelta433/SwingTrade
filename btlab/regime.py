"""Rejim analizi (kennzahlen'den SONRA — kullanıcının notu: lookahead kilidi kennzahlen'e kadar geçerli).
İki tür etiket:
  kausal     sinyal günü kapanışına kadar bilinen (filters.Market) → filtre olarak kullanılabilir
  ex post    sonradan tarihleme (tepe → dip ≥ %15) → SADECE analiz; hiçbir sinyale girmez
Ayrıca: her ex-post ayı fazında SMA200'ün ne kadar geç tepki verdiği (tespit gecikmesi) ve tek değişiklikli öneriler."""
import numpy as np
import pandas as pd

DIMS = {   # boyut: (başlık, etiket sırası)
    "trend": ("Trend (index vs. SMA200, known at the signal)", ("Bull", "Bear")),
    "expost": ("Bull / bear phase (ex post, hindsight — analysis only)", ("Bull", "Bear")),
    "vol": ("Volatility", ("calm", "elevated", "stress")),
    "breadth": ("Market breadth (% of universe above SMA200)", ("broad", "mixed", "weak")),
    "chop": ("Sideways / trend (index efficiency ratio, 100 days)", ("choppy", "normal", "trending")),
    "stock": ("Stock vs. its own SMA200", ("above", "below")),
    "gap_entry": ("Opening gap at entry", ("small", "big (> 1 ATR)")),
}


def expost_phases(close, th=0.15):
    """Tepe → dip düşüşü ≥ th olan ayı fazları [(tepe, dip, düşüş %)] ve günlük etiket (Bull/Bear). Hindsight!"""
    close = close.dropna()
    lab = pd.Series("Bull", index=close.index)
    if len(close) < 3:
        return [], lab
    px = close.to_numpy()
    peak_i = trough_i = 0
    state = "bull"
    phases = []
    for i in range(1, len(px)):
        if state == "bull":
            if px[i] > px[peak_i]:
                peak_i = i
            elif px[i] <= px[peak_i] * (1 - th):
                state, trough_i = "bear", i
        else:
            if px[i] < px[trough_i]:
                trough_i = i
            elif px[i] >= px[trough_i] * (1 + th):
                phases.append((peak_i, trough_i))
                state, peak_i = "bull", i
    if state == "bear":
        phases.append((peak_i, trough_i))
    out = []
    for a, b in phases:
        lab.iloc[a:b + 1] = "Bear"
        out.append((close.index[a], close.index[b], (px[b] / px[a] - 1) * 100.0))
    return out, lab


def detection_lag(phases, close, bull):
    """Her faz için: SMA200 ayıyı tepeden kaç gün sonra, boğayı dipten kaç gün sonra gösterdi?"""
    rows = []
    for pk, tr, dd in phases:
        after_pk = bull[bull.index >= pk]
        dn = after_pk[after_pk == 0]
        after_tr = bull[bull.index >= tr]
        up = after_tr[after_tr == 1]
        rows.append({"peak": str(pk.date()), "trough": str(tr.date()), "drawdown_pct": round(dd, 1),
                     "bear_seen_after_days": int((dn.index[0] - pk).days) if len(dn) else None,
                     "bull_seen_after_days": int((up.index[0] - tr).days) if len(up) else None})
    return rows


def _pf(x):
    w, l_ = x[x > 0].sum(), -x[x < 0].sum()
    return float(w / l_) if l_ > 0 else (float("inf") if w > 0 else 0.0)


def matrix(trades, dim):
    """{side: [{label, n, win, pf, pnl, avg_pct, loss_share}]}
    loss_share = bu etiketin o yönün (Long / Short) tüm kayıplarındaki payı."""
    out = {}
    order = DIMS[dim][1]
    for side in ("Long", "Short"):
        tt = [t for t in trades if t["side"] == side]
        if not tt:
            continue
        loss_tot = -sum(t["pnl"] for t in tt if t["pnl"] < 0)
        rows = []
        for lab in order:
            g = [t for t in tt if t.get("reg_" + dim) == lab]
            if not g:
                rows.append({"label": lab, "n": 0})
                continue
            p = np.array([t["pnl"] for t in g])
            rows.append({"label": lab, "n": len(g), "win": float((p > 0).mean() * 100), "pf": _pf(p),
                         "pnl": float(p.sum()), "avg_pct": float(np.mean([t["pnl_pct"] for t in g])),
                         "loss_share": float(-p[p < 0].sum() / loss_tot * 100) if loss_tot > 0 else 0.0})
        out[side] = rows
    return out


def gap_stats(trades):
    out = {}
    for side in ("Long", "Short"):
        tt = [t for t in trades if t["side"] == side]
        if not tt:
            continue
        stops = [t for t in tt if t["_stop_exit"]]
        gaps = [t for t in stops if t["gap_exit"]]
        loss_tot = -sum(t["pnl"] for t in tt if t["pnl"] < 0)
        extra = sum(t["_gap_extra"] for t in gaps)
        out[side] = {"stop_exits": len(stops), "gap_exits": len(gaps),
                     "gap_share_pct": len(gaps) / len(stops) * 100 if stops else 0.0,
                     "gap_extra_loss": float(extra),
                     "gap_extra_share_of_losses": float(-extra / loss_tot * 100) if loss_tot > 0 and extra < 0 else 0.0}
    return out


def _row(mx, side, lab):
    for r in mx.get(side, []):
        if r["label"] == lab:
            return r
    return {"n": 0}


def suggestions(trades, mats, gaps, cfg, crypto=False):
    """Kurallı öneriler — her biri TEK bir ayar değişikliği (change).
    Sıra: tahmini etki (kaldırılan kayıp) büyükten küçüğe.
    Tavsiye değil, test edilecek hipotez; her zaman tek tek denenmeli."""
    f, out = cfg["filters"], []
    vname = "volatility" if crypto else "VIX"

    def add(side, text, change, impact, caution=""):
        out.append({"side": side, "text": text, "change": change, "impact": float(impact), "caution": caution})

    for side in ("Long", "Short"):
        tr = mats.get("trend", {})
        bull, bear = _row(tr, side, "Bull"), _row(tr, side, "Bear")
        xb = _row(mats.get("expost", {}), side, "Bear")
        if side == "Short" and bull.get("n", 0) >= 20 and bull.get("pf", 9) < 0.9 and f["trend_short"] == "off":
            add(side, f"Shorts in bull markets lose (PF {bull['pf']:.2f}, {bull['n']} trades, P/L {bull['pnl']:,.0f} $). "
                      "Test: shorts only while the index is below its SMA200.",
                {"filters.trend_short": "sma"}, -min(0.0, bull["pnl"]))
        if side == "Long" and bear.get("n", 0) >= 20 and bear.get("pf", 9) < 0.9 and f["trend_long"] == "off":
            add(side, f"Longs while the index is below its SMA200 lose (PF {bear['pf']:.2f}, {bear['n']} trades). "
                      "Test: longs only above the SMA200.",
                {"filters.trend_long": "sma"}, -min(0.0, bear["pnl"]))
        if side == "Long" and xb.get("n", 0) >= 10 and xb.get("pf", 9) < 0.8 and bear.get("pf", 0) >= 1.0 \
                and cfg["sizing"]["volscale"] == "off":
            add(side, f"Longs lose in true bear phases (ex post PF {xb['pf']:.2f}), but an SMA200 lock would also remove "
                      f"early-recovery trades (PF {bear['pf']:.2f} below the SMA200). Test smaller positions in high "
                      f"{vname} instead of a hard filter.",
                {"sizing.volscale": "on"}, -min(0.0, xb.get("pnl", 0.0)) * 0.5,
                "The SMA200 recognises a new bull market late — a hard filter would cut the best trades.")
        vm = mats.get("vol", {})
        stress, calm = _row(vm, side, "stress"), _row(vm, side, "calm")
        if side == "Short" and stress.get("n", 0) >= 15 and stress.get("pf", 9) < 0.8 and f["panic"] == "off":
            add(side, f"Shorts lose in stress phases ({vname} high: PF {stress['pf']:.2f}, {stress['n']} trades) — "
                      "typical short squeezes when the market rebounds. Test: no new shorts in panic phases.",
                {"filters.panic": "on"}, -min(0.0, stress["pnl"]))
        if side == "Long" and calm.get("n", 0) >= 30 and calm.get("pf", 9) < 1.05:
            el = [r for r in vm.get(side, []) if r["label"] in ("elevated", "stress") and r.get("n", 0)]
            pf_el = (sum(r["pnl"] for r in el if r["pnl"] > 0) / max(1e-9, -sum(r["pnl"] for r in el if r["pnl"] < 0))
                     if el else 0)
            if pf_el > 1.5 and f["vol"] == "off":
                add(side, f"Longs barely earn in calm markets (PF {calm['pf']:.2f}, {calm['n']} trades) but do well when "
                          f"{vname} is higher. Test: entries only at {vname} ≥ {50 if crypto else 20}.",
                    {"filters.vol": "above"}, -min(0.0, calm["pnl"]),
                    "Based on few market episodes — check that the effect holds in other years.")
        hi_rows = [r for r in vm.get(side, []) if r["label"] in ("elevated", "stress") and r.get("n", 0)]
        n_hi = sum(r["n"] for r in hi_rows)
        g_hi = sum(r["pnl"] for r in hi_rows if r["pnl"] > 0)
        l_hi = -sum(r["pnl"] for r in hi_rows if r["pnl"] < 0)
        pf_hi = g_hi / l_hi if l_hi > 0 else 9.0
        if n_hi >= 20 and pf_hi < 0.9 and calm.get("n", 0) >= 20 and calm.get("pf", 0) >= 1.3 and f["vol"] == "off":
            lvl, key = (50.0, "filters.rv_hi") if crypto else (20.0, "filters.vix_hi")
            add(side, f"{side}s earn in calm markets (PF {calm['pf']:.2f}, {calm['n']} trades) but lose when {vname} is "
                      f"elevated or high (PF {pf_hi:.2f}, {n_hi} trades). Test: entries only while {vname} is below "
                      f"{lvl:g}.",
                {"filters.vol": "below", key: lvl}, l_hi - g_hi if l_hi > g_hi else l_hi * 0.3,
                "Applies to both sides — check the other side's figures too, and confirm in the hold-out test.")
        ch = _row(mats.get("chop", {}), side, "choppy")
        if ch.get("n", 0) >= 30 and ch.get("pf", 9) < 0.85 and f["chop"] == "off":
            add(side, f"{side}s lose in sideways markets (PF {ch['pf']:.2f}, {ch['n']} trades). "
                      "Test: no entries when the index efficiency ratio is below 0.10.",
                {"filters.chop": "on"}, -min(0.0, ch["pnl"]),
                "Studies find chop indicators unreliable — check neighbouring settings before trusting it.")
        wk = _row(mats.get("breadth", {}), side, "weak" if side == "Long" else "broad")
        if wk.get("n", 0) >= 20 and wk.get("pf", 9) < 0.8 and f["breadth"] == "off":
            add(side, f"{side}s lose when market breadth works against them (PF {wk['pf']:.2f}, {wk['n']} trades). "
                      "Test the breadth filter.", {"filters.breadth": "on"}, -min(0.0, wk["pnl"]))
        stk = _row(mats.get("stock", {}), side, "below" if side == "Long" else "above")
        if stk.get("n", 0) >= 20 and stk.get("pf", 9) < 0.85 and f["stock_trend"] == "off":
            add(side, f"{side}s against the stock's own SMA200 lose (PF {stk['pf']:.2f}, {stk['n']} trades). "
                      "Test the stock-trend filter.", {"filters.stock_trend": "sma"}, -min(0.0, stk["pnl"]))
        bg = _row(mats.get("gap_entry", {}), side, "big (> 1 ATR)")
        if bg.get("n", 0) >= 15 and bg.get("pf", 9) < 0.85 and f["gap"] == "off":
            add(side, f"Entries after a big opening gap lose (PF {bg['pf']:.2f}, {bg['n']} trades). "
                      "Test the entry gap filter.", {"filters.gap": "on"}, -min(0.0, bg["pnl"]))
        losers = []
        for t in trades:
            if t["side"] != side or t["pnl"] >= 0:
                continue
            risk = abs(t["entry_price"] - t["stop"]) if np.isfinite(t["stop"]) else 0.0
            if risk > 0:
                losers.append((t["mfe_pct"] / 100.0 * t["entry_price"] / risk, t["pnl"]))
        gave = [x for x in losers if x[0] >= 1.0]
        if len(losers) >= 30 and len(gave) / len(losers) >= 0.25 and cfg["exits"].get("breakeven") in ("strategy", "off"):
            add(side, f"{len(gave)} of {len(losers)} losing {side.lower()}s were at least 1 R in profit before they "
                      "turned. Test: move the stop to break-even after 1 R.",
                {"exits.breakeven": "r"}, -sum(p_ for _, p_ in gave) * 0.5,
                "Break-even stops also cut trades that dip and recover — compare the profit factor, not only the win rate.")
        g = gaps.get(side, {})
        if g.get("gap_extra_share_of_losses", 0) > 15:
            add(side, f"Overnight gaps through the stop cost {-g['gap_extra_loss']:,.0f} $ beyond the stop "
                      f"({g['gap_extra_share_of_losses']:.0f} % of all {side.lower()} losses). A stop cannot prevent this; "
                      "test smaller positions in high volatility.",
                {"sizing.volscale": "on"}, -g["gap_extra_loss"] * 0.3)
    out.sort(key=lambda s: -s["impact"])
    seen, uniq = set(), []
    for s in out:
        k = tuple(sorted(s["change"].items()))
        if k not in seen:
            seen.add(k)
            uniq.append(s)
    return uniq[:8]


def bull_bear_table(mats):
    """Kullanıcının istediği özet: Bull / Bear ayrı, Long / Short ayrı (kausal ve ex post)."""
    rows = []
    for dim, name in (("trend", "known at the signal (SMA200)"), ("expost", "ex post (hindsight)")):
        for side in ("Long", "Short"):
            for lab in ("Bull", "Bear"):
                r = _row(mats.get(dim, {}), side, lab)
                if r.get("n"):
                    rows.append({"phase": f"{lab} · {name}", "side": side, "trades": r["n"], "win_rate": r["win"],
                                 "profit_factor": r["pf"], "pnl": r["pnl"], "loss_share": r["loss_share"]})
    return rows
