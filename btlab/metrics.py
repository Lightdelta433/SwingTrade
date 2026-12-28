"""Kennzahlen.

Portföy modeli ("her sinyal işlem görür", pozisyon sınırı yok, kaldıraç yok): her sinyale aynı sermaye payı (slot) ayrılır.
Günlük portföy getirisi = açık pozisyonların günlük P/L toplamı / açık pozisyonlara ayrılmış sermaye (gün başı değeri).
Hiç pozisyon yoksa getiri 0 (nakit). Böylece 140 eşzamanlı sinyal kaldıraç gerektirmez — sermaye eşit dağılır.
Volatiliteye göre küçültme açıksa slotun yalnız bir kısmı yatırılır, kalanı nakit kalır (getiriyi düşürür, riski de).
Total Return / CAGR / Max Drawdown / Sharpe / Sortino bu getiri serisinden; Win Rate / Profit Factor / süre işlemlerden.
Long ve Short aynı yöntemle ayrı ayrı.

v1.7: "fixed" = fester Betrag je Trade (amount von capital, Gewinne werden nicht in größere Positionen gesteckt),
"pct" = fester Prozentsatz des aktuellen Kontos je Trade (Zinseszins). Beide über risk_returns: ein Konto, Bargeld-
grenze max_gross, Reihenfolge gleicher Tage nach rank, nicht genommene Signale zählen nicht in Win rate / PF.

İkinci model (sizing.model = "risk", Pulse botu gibi): her işleme girişte hesabın risk_pct %'si stopa kadar risk edilir
(ağırlık = risk_pct / stop mesafesi %, en fazla max_pos %, toplam açık pozisyon en fazla max_gross %). Hesap tek bir
özsermaye serisidir; kalan para nakit. İsteğe bağlı drawdown kontrolü (Grossman & Zhou 1993 fikri): strateji
özsermayesi zirvesinin dd_max % altına yaklaştıkça yeni pozisyonlar küçülür (çarpan = max(taban, 1 − düşüş / dd_max)),
yalnız dünkü özsermaye ile (geleceğe bakmaz)."""
import math

import numpy as np
import pandas as pd

EULER = 0.5772156649015329


def norm_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def norm_ppf(p):
    """Acklam yaklaşımı (scipy gerekmez)."""
    if p <= 0.0:
        return -float("inf")
    if p >= 1.0:
        return float("inf")
    a = (-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02,
         -3.066479806614716e+01, 2.506628277459239e+00)
    b = (-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01,
         -1.328068155288572e+01)
    c = (-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549732539343734e+00,
         4.374664141464968e+00, 2.938163982698783e+00)
    d = (7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00)
    lo, hi = 0.02425, 1 - 0.02425
    if p < lo:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / \
            ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    if p > hi:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / \
            ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    q = p - 0.5
    r = q * q
    return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / \
        (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1)


def _live(o_t, t):
    """v1.6: gün içi — aynı gün içinde önce kapanmış pozisyon yeni girişte sermaye tutmaz (aynı sembolde işlemler
    sırayla gelir; günlük takvimde aynı güne düşseler de üst üste binmezler)."""
    xe, eb = o_t.get("_xend"), t.get("_ebar")
    return xe is None or eb is None or xe > eb


def _gross(open_, wt, tr):
    """Brüt ağırlık: günlük işlemler toplanır; gün içi işlemlerde sembol başına en büyüğü (sıralı işlemler)."""
    tot, mx = 0.0, {}
    for o in open_:
        t = tr(o)
        if t.get("_ebar") is None:
            tot += wt(o)
        else:
            kk = (t["ticker"], t.get("_sub"))            # v2.7: 4H und 1D laufen parallel → addieren
            mx[kk] = max(mx.get(kk, 0.0), wt(o))
    return tot + sum(mx.values())


def daily_book(trades, cal):
    """İşlemler → günlük P/L ve ayrılmış sermaye (gün başı) — all / long / short."""
    pos = {d: k for k, d in enumerate(cal)}
    n = len(cal)
    book = {f"{w}_{s}": np.zeros(n) for w in ("pnl", "base") for s in ("long", "short")}
    ibase = {}                          # v1.6: gün içi — (sembol, yön, gün) başına en büyük ayrılmış sermaye
    for t in trades:
        s = "long" if t["side"] == "Long" else "short"
        pnl, base = book["pnl_" + s], book["base_" + s]
        sgn = 1.0 if s == "long" else -1.0
        q = t["qty"]
        frac_inv = max(1e-9, t.get("invest_frac", 1.0))
        prev = t["entry_price"]
        exits = {}
        for (d, px, fr) in t["_parts"]:
            exits.setdefault(d, []).append((px, fr))
        costs = {}
        for d, amt in t["_costs"]:
            costs[d] = costs.get(d, 0.0) + amt
        remaining = float(t.get("_held0", 1.0))      # v1.6: kademeli giriş — aşama 1'de yalnız bu pay alınır
        reserved = remaining < 1.0 - 1e-9              # kalan pay eklenene kadar slotun tamamı ayrılmış (nakit bekler)
        for d, close in t["_path"]:
            k = pos.get(d)
            day_base = q * (1.0 if reserved else remaining) * prev / frac_inv
            p_ = -costs.get(d, 0.0)
            for px, fr in exits.get(d, ()):
                p_ += sgn * q * fr * (px - prev)
                remaining -= fr                         # fr < 0 = ekleme (aşama 2)
                if fr < 0:
                    reserved = False
            if remaining > 1e-9:
                p_ += sgn * q * remaining * (close - prev)
            prev = close
            if k is not None:
                pnl[k] += p_
                if t.get("_ebar") is None:
                    base[k] += day_base
                else:
                    kk = (t["ticker"], s, k)
                    ibase[kk] = max(ibase.get(kk, 0.0), day_base)
            if remaining <= 1e-9:
                break
    for (_tk, s, k), b in ibase.items():
        book["base_" + s][k] += b
    df = pd.DataFrame(book, index=cal)
    df["pnl_all"] = df["pnl_long"] + df["pnl_short"]
    df["base_all"] = df["base_long"] + df["base_short"]
    return df


def _unit_path(t):
    """İşlemin günlük P/L'i, girişteki 1 $ nominal başına (maliyetler dahil) → {tarih: getiri}."""
    q, e = t["qty"], t["entry_price"]
    base = q * e
    if base <= 0:
        return {}
    sgn = 1.0 if t["side"] == "Long" else -1.0
    exits = {}
    for (d, px, fr) in t["_parts"]:
        exits.setdefault(d, []).append((px, fr))
    costs = {}
    for d, amt in t["_costs"]:
        costs[d] = costs.get(d, 0.0) + amt
    out, prev, remaining = {}, e, float(t.get("_held0", 1.0))
    for d, close in t["_path"]:
        p_ = -costs.get(d, 0.0)
        for px, fr in exits.get(d, ()):
            p_ += sgn * q * fr * (px - prev)
            remaining -= fr
        if remaining > 1e-9:
            p_ += sgn * q * remaining * (close - prev)
        prev = close
        out[d] = out.get(d, 0.0) + p_ / base
        if remaining <= 1e-9:
            break
    return out


def _val_path(t):
    """v3.3: Wert der Position am Tagesende je 1 $ Einstieg — nur wenn die Stückzahl unterwegs wächst (nq_trend)."""
    ex_, out, left = {}, {}, float(t.get("_held0", 1.0))
    for (d, _px, fr) in t["_parts"]:
        ex_[d] = ex_.get(d, 0.0) + fr
    for d, close in t["_path"]:
        left -= ex_.get(d, 0.0)
        out[d] = max(0.0, left) * close / t["entry_price"]
    return out


def _num(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return v if v == v else None


def rank_day(group, how):
    """Aynı gün gelen sinyallerin sırası (hesapta yer azsa ilk gelen alır). alpha = eski davranış (A–Z);
    momentum / volume / mom_vol = sinyal günü kapanışına kadarki veriyle (geleceğe bakmaz). Eksik değer sona."""
    g = sorted(group, key=lambda x: x["ticker"])
    if how == "ord":                 # v3.3: dip_limit — Platz auf der Liste des Vorabends
        return sorted(g, key=lambda x: x.get("_ord") or 0)
    if how == "alpha" or len(g) < 2:
        return g
    mom = [_num(t.get("mom_63")) for t in g]
    vol = [_num(t.get("rel_vol")) for t in g]

    def ranks(vals):        # 0 = en güçlü; eksik değerler en sona
        order = sorted(range(len(vals)), key=lambda j: (vals[j] is None, -(vals[j] or 0.0)))
        r = [0.0] * len(vals)
        for pos, j in enumerate(order):
            r[j] = float(pos)
        return r
    if how == "momentum":
        key = ranks(mom)
    elif how == "volume":
        key = ranks(vol)
    else:
        rm, rv = ranks(mom), ranks(vol)
        key = [(rm[j] + rv[j]) / 2.0 for j in range(len(g))]
    return [g[j] for j in sorted(range(len(g)), key=lambda j: (key[j], j))]


def risk_returns(trades, cal, sz, taken=None):
    """Risk tabanlı hesap (Pulse botu gibi) → (günlük getiri Serisi, brüt pozisyon % Serisi).
    taken (set) verilirse hesabın gerçekten açtığı işlemlerin id()'leri oraya yazılır — yer kalmadığı için alınmayan
    sinyaller Win rate / Profit factor'a girmesin (v1.4 düzeltmesi).
    v1.4: heat = toplam açık risk sınırı (% hesap, girişteki stop mesafesiyle; 0 = kapalı), min_stop_atr = boyutlamada
    en küçük stop mesafesi (× ATR; çok yakın stop pozisyonu şişirmesin), rank = aynı gün sinyallerinin sırası."""
    model = sz.get("model", "risk")
    fixed_w = float(sz.get("amount", 10000.0)) / max(1.0, float(sz.get("capital", 100000.0)))   # v1.7
    pct_w = float(sz.get("pos_pct", 10.0)) / 100.0                                              # v1.7
    risk = float(sz.get("risk_pct", 1.0)) / 100.0
    max_pos = float(sz.get("max_pos", 10.0)) / 100.0
    max_gross = float(sz.get("max_gross", 100.0)) / 100.0
    ddc = sz.get("dd_ctrl", "off") == "on"
    dd_max = max(1e-6, float(sz.get("dd_max", 30.0)) / 100.0)
    floor = float(sz.get("dd_floor", 25.0)) / 100.0
    heat = float(sz.get("heat", 0.0) or 0.0) / 100.0
    min_atr = float(sz.get("min_stop_atr", 0.0) or 0.0)
    how = sz.get("rank", "alpha") or "alpha"
    by_day = {}
    for t in trades:
        by_day.setdefault(t["_entry_ts"], []).append(t)
    by_day = {d: rank_day(g, how) for d, g in by_day.items()}
    eq, peak = 1.0, 1.0
    open_ = []                      # [D (dolar), {tarih: getiri}, son gün, güncel değer, girişteki risk $]
    rets, gross = np.zeros(len(cal)), np.zeros(len(cal))
    for k, d in enumerate(cal):
        for t in by_day.get(d, ()):
            ep = t["entry_price"]
            sd_pct = t.get("_sd", 0.0) / ep if ep else 0.0
            if min_atr > 0 and ep and (t.get("_atr") or 0) > 0:
                sd_pct = max(sd_pct, min_atr * t["_atr"] / ep)
            if model == "fixed":        # v1.7: fester Dollarbetrag je Trade (Anteil am heutigen Konto), kein Zinseszins
                w = fixed_w / eq if eq > 0 else 0.0
            elif model == "pct":        # v1.7: fester Prozentsatz des heutigen Kontos (Zinseszins)
                w = pct_w
            else:
                w = min(max_pos, risk / sd_pct) if sd_pct > 0 else max_pos
            w *= t.get("invest_frac", 1.0)
            if ddc and model == "risk":
                w *= max(floor, 1.0 - (1.0 - eq / peak) / dd_max)
            live = [o for o in open_ if _live(o[5], t)]
            used = sum(o[3] for o in live) / eq if eq > 0 else 1.0
            w = max(0.0, min(w, max_gross - used))
            if heat > 0 and sd_pct > 0 and eq > 0:
                room = heat - sum(o[4] for o in live) / eq
                w = max(0.0, min(w, room / sd_pct))
            if w > 1e-6:
                open_.append([w * eq, _unit_path(t), t["_exit_ts"], w * eq, w * eq * sd_pct, t, _val_path(t) if t.get("_rz") else None])
                if taken is not None:
                    taken.add(id(t))
        pnl = 0.0
        for o in open_:
            r_ = o[1].get(d, 0.0)
            pnl += o[0] * r_
            o[3] = o[3] + o[0] * r_ if o[6] is None else o[0] * o[6].get(d, o[3] / o[0])
        new_eq = eq + pnl
        rets[k] = pnl / eq if eq > 0 else 0.0
        gone = (lambda o: o[5].get("_ord") is not None and o[5]["_exit_ts"] == d and o[5]["_planned"])      # v3.3: zur Eröffnung verkauft
        gross[k] = _gross([o for o in open_ if not gone(o)], lambda o: abs(o[3]), lambda o: o[5]) / \
            max(1e-9, new_eq if how == "ord" else eq) * 100.0 if eq > 0 else 0.0
        eq = max(new_eq, 1e-9)
        peak = max(peak, eq)
        open_ = [o for o in open_ if o[2] > d]
    return pd.Series(rets, index=cal), pd.Series(gross, index=cal)


def _ret_path(t):
    """Pozisyonun günlük getirisi (gün başında tutulan 1 $ başına, maliyetler dahil) ve gün başında tutulan oran
    → {tarih: (getiri, oran)}. Kısmi çıkışlar oranı düşürür."""
    q, e = t["qty"], t["entry_price"]
    if q * e <= 0:
        return {}
    sgn = 1.0 if t["side"] == "Long" else -1.0
    exits, costs = {}, {}
    for (d, px, fr) in t["_parts"]:
        exits.setdefault(d, []).append((px, fr))
    for d, amt in t["_costs"]:
        costs[d] = costs.get(d, 0.0) + amt
    out, prev, held = {}, e, float(t.get("_held0", 1.0))
    for d, close in t["_path"]:
        base = q * held * prev
        p_ = -costs.get(d, 0.0)
        h0 = held
        for px, fr in exits.get(d, ()):
            p_ += sgn * q * fr * (px - prev)
            held -= fr
        if held > 1e-9:
            p_ += sgn * q * held * (close - prev)
        out[d] = (p_ / base if base > 0 else 0.0, h0)
        prev = close
        if held <= 1e-9:
            break
    return out


def vol_returns(trades, cal, sz, taken=None):
    """v1.5 — Volatilite hedefi (Zarattini, Pagani & Barbon 2025): her alt pozisyon = min(vt_lev, hedef ÷ gerçekleşen vola)
    ÷ slot sayısı (sembol × alt model). 'daily': her gün dünkü kapanışın volasıyla hedefe çekilir, değişim vt_band %'den
    küçükse atlanır (maliyet tasarrufu); yeniden boyutlama maliyeti = |Δ ağırlık| × tek yön maliyet. Toplam ağırlık en
    fazla vt_gross %. 'entry': ağırlık yalnız girişte belirlenir, sonra fiyatla birlikte kayar. → (getiri, brüt %)"""
    tgt = float(sz.get("vt_target", 25.0)) / 100.0
    lev = float(sz.get("vt_lev", 2.0))
    cap = float(sz.get("vt_gross", 200.0)) / 100.0
    band = float(sz.get("vt_band", 20.0)) / 100.0
    daily = sz.get("vt_resize", "daily") == "daily"
    slots = max(1, int(sz.get("_slots", 1) or 1))
    rate = float(sz.get("_rate", 0.0) or 0.0)
    how = sz.get("rank", "alpha") or "alpha"

    def w_for(t, d):
        v = (t.get("_sig") or {}).get(d)
        if v is None:
            v = t.get("vol_entry")
        if not v or v != v or v <= 0:
            return 0.0
        return min(lev, tgt / (float(v) / 100.0)) / slots * float(t.get("invest_frac", 1.0))

    by_day = {}
    for t in trades:
        by_day.setdefault(t["_entry_ts"], []).append(t)
    by_day = {d: rank_day(g, how) for d, g in by_day.items()}
    open_ = []                       # [işlem, getiri yolu, çıkış günü, güncel ağırlık]
    rets, gross = np.zeros(len(cal)), np.zeros(len(cal))
    for k, d in enumerate(cal):
        cost = 0.0
        if daily:                    # açık pozisyonlar: dünkü volaya göre hedef, bant dışındaysa yeniden boyutla
            for o in open_:
                w_new = w_for(o[0], d)
                if o[3] > 0 and w_new > 0 and abs(w_new / o[3] - 1.0) > band:
                    cost += abs(w_new - o[3]) * rate
                    o[3] = w_new
        for t in by_day.get(d, ()):
            w = w_for(t, d)
            used = sum(o[3] for o in open_ if _live(o[0], t))
            w = max(0.0, min(w, cap - used))
            if w > 1e-6:
                open_.append([t, _ret_path(t), t["_exit_ts"], w])
                if taken is not None:
                    taken.add(id(t))
        tot = _gross(open_, lambda o: o[3], lambda o: o[0])
        if tot > cap > 0:            # toplam sınır aşıldıysa hepsi orantılı küçülür
            cost += (tot - cap) * rate
            for o in open_:
                o[3] *= cap / tot
        r_p = -cost
        for o in open_:
            r_i, frac = o[1].get(d, (0.0, 0.0))
            r_p += o[3] * frac * r_i
        for o in open_:              # ağırlıklar fiyatla kayar (bir sonraki yeniden boyutlamaya kadar)
            r_i, frac = o[1].get(d, (0.0, 0.0))
            o[3] = o[3] * (1.0 + r_i) / (1.0 + r_p) if (1.0 + r_p) > 0 else o[3]
        rets[k] = r_p
        gross[k] = _gross(open_, lambda o: o[3], lambda o: o[0]) * 100.0
        open_ = [o for o in open_ if o[2] > d]
    return pd.Series(rets, index=cal), pd.Series(gross, index=cal)


def plan_returns(trades, cal, sz, taken=None):
    """v3.3 — nq_trend: die Regel führt ein eigenes Konto (own.nq_plan). Jeder Trade trägt seinen Gewinn in Anteilen dieses Kontos
    bei: Stücke × Kursänderung − Kosten, geteilt durch das Konto vom Vortag. → (Tagesrendite, investiert in %)"""
    rets, gross = pd.Series(0.0, index=cal), pd.Series(0.0, index=cal)
    for t in trades:
        base, eq = t["_plan"]
        up, val = _unit_path(t), _val_path(t)
        for d, x in up.items():
            if d in rets.index:
                rets[d] += x * base / eq[d][0]
                gross[d] += val.get(d, 0.0) * base / eq[d][1] * 100.0
        if taken is not None:
            taken.add(id(t))
    return rets, gross


def side_returns(trades, cal, sz):
    """Seçilen modele göre all / long / short günlük getiriler + (risk modelinde) brüt pozisyon % + hesabın gerçekten
    açtığı işlemler {yön: [işlem]} (eşit modelde her sinyal açılır → bütün işlemler)."""
    sides = {s: [t for t in trades if s == "all" or t["side"].lower() == s] for s in ("all", "long", "short")}
    model = (sz or {}).get("model", "equal")
    if model == "equal" and (sz or {}).get("_acct"):       # v2.7: Cloud breakout — echtes Konto: jeder Trade kauft seinen Anteil
        model = "pct"                                      # und hält ihn. Vorher zählte am Tag eines Wechsels Kapital doppelt
        sz = dict(sz, model="pct", pos_pct=100.0 / max(1, int(sz.get("_slots", 1))), max_gross=float(sz["_acct"]))
    if model in ("risk", "vol", "fixed", "pct", "plan"):   # v1.7: fixed / pct laufen über risk_returns (eigene Größe)
        fn = vol_returns if model == "vol" else plan_returns if model == "plan" else risk_returns
        out, gross, taken = {}, None, {}
        for s in ("all", "long", "short"):
            ids = set()
            out[s], g = fn(sides[s], cal, sz, ids)
            taken[s] = [t for t in sides[s] if id(t) in ids]
            if s == "all":
                gross = g
        return out, gross, taken
    book = daily_book(trades, cal)
    return {s: returns(book, s) for s in ("all", "long", "short")}, None, sides


def returns(book, side):
    b = book["base_" + side]
    return (book["pnl_" + side] / b.where(b > 0)).fillna(0.0)


def kpis(trades, r, ann=252):
    """Tek bir yön (veya hepsi): r = günlük portföy getirisi (yukarıdaki model)."""
    n = len(trades)
    out = {"trades": n}
    if len(r) < 2:
        return out
    eq = (1.0 + r).cumprod()
    days = max(1, (r.index[-1] - r.index[0]).days)
    end_eq = float(eq.iloc[-1])
    out["total_return"] = (end_eq - 1.0) * 100.0
    out["cagr"] = (end_eq ** (365.25 / days) - 1.0) * 100.0 if end_eq > 0 else -100.0
    out["max_drawdown"] = float(((eq / eq.cummax()) - 1.0).min() * 100.0)
    sd = float(r.std(ddof=1))
    dsd = float(np.sqrt((r[r < 0] ** 2).sum() / max(1, len(r) - 1)))
    mu = float(r.mean())
    out["sharpe"] = mu / sd * math.sqrt(ann) if sd > 0 else 0.0
    out["sortino"] = mu / dsd * math.sqrt(ann) if dsd > 0 else 0.0
    out["sr_period"] = mu / sd if sd > 0 else 0.0
    out["periods"] = int(len(r))
    out["skew"] = float(r.skew()) if len(r) > 2 else 0.0
    out["kurt"] = float(r.kurt() + 3.0) if len(r) > 3 else 3.0
    out["invested_days"] = float((r != 0).mean() * 100.0)
    if n:
        p = np.array([t["pnl"] for t in trades])
        gw, gl = p[p > 0].sum(), -p[p < 0].sum()
        out["win_rate"] = float((p > 0).mean() * 100.0)
        out["profit_factor"] = float(gw / gl) if gl > 0 else float("inf")
        out["avg_days"] = float(np.mean([t["days"] for t in trades]))
        out["avg_r"] = float(np.mean([t["r_mult"] for t in trades]))
        out["pnl"] = float(p.sum())
        out["avg_trade_pct"] = float(np.mean([t["pnl_pct"] for t in trades]))
    return out


def exposure(trades, cal):
    """Aynı anda açık pozisyon sayısı (en fazla / ortalama) ve en az bir pozisyonun açık olduğu günlerin payı.
    v1.6: gün içi işlemler sembol başına bir kez sayılır (aynı gündeki sıralı işlemler üst üste binmez)."""
    pos = {d: k for k, d in enumerate(cal)}
    cnt = np.zeros(len(cal))
    seen = set()
    for t in trades:
        for d, _c in t["_path"]:
            if t.get("_ord") is not None and t["_planned"] and d == t["_exit_ts"]:      # v3.3: am Morgen verkauft
                continue
            k = pos.get(d)
            if k is not None:
                if t.get("_ebar") is not None:
                    if (t["ticker"], t.get("_sub"), k) in seen:
                        continue
                    seen.add((t["ticker"], t.get("_sub"), k))
                cnt[k] += 1
    return ({"max_open": int(cnt.max()) if len(cnt) else 0, "avg_open": float(cnt.mean()) if len(cnt) else 0.0,
             "days_invested": float((cnt > 0).mean() * 100.0) if len(cnt) else 0.0}, pd.Series(cnt, index=cal))


def deflated_sharpe(sr, T, skew, kurt, n_trials=1, var_sr=0.0):
    """Bailey & López de Prado (2014). sr: dönem başına Sharpe (yıllık değil), T: dönem sayısı, kurt: normal = 3.
    n_trials ≤ 1 veya var_sr = 0 → PSR (eşik 0). Döner: olasılık 0…1 (gerçek Sharpe > beklenen en iyi şans eseri)."""
    if T is None or T < 3:
        return float("nan")
    sr0 = 0.0
    if n_trials and n_trials > 1 and var_sr and var_sr > 0:
        sr0 = math.sqrt(var_sr) * ((1 - EULER) * norm_ppf(1 - 1.0 / n_trials)
                                   + EULER * norm_ppf(1 - 1.0 / (n_trials * math.e)))
    den = 1.0 - skew * sr + (kurt - 1.0) / 4.0 * sr * sr
    if den <= 0:
        return float("nan")
    z = (sr - sr0) * math.sqrt(T - 1) / math.sqrt(den)
    return norm_cdf(z)
