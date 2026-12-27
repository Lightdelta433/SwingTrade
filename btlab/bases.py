"""Backtest Lab v3.0 — Struktur der Basis für den Qullamaggie-Breakout: Swing-Hochs / -Tiefs, Chartformationen, Ausbruchsniveau,
Vix Fix, Bollinger-Squeeze und Momentum der Ausbruchskerze. Alles nur mit Kerzen bis zum Vorabend e bzw. bis zur Ausbruchskerze.

Swing-Hoch: höher als die k Kerzen links und rechts (k = 2, in Basen unter 12 Tagen 1) — bekannt erst k Kerzen später.
Formationslinien: Ausgleichsgerade durch die Swing-Hochs (oben, mit dem Hoch der Basis) und durch die Swing-Tiefs (unten)."""
import numpy as np
import pandas as pd

REAL = ("bull_flag", "pennant", "tri_sym", "tri_asc", "tri_desc", "wedge", "rectangle", "dbl_bottom", "tpl_bottom", "inv_hs",
        "cup_handle", "contract2")
NAMES = {"bull_flag": "bull flag", "pennant": "pennant", "tri_sym": "symmetrical triangle", "tri_asc": "ascending triangle",
         "tri_desc": "descending triangle", "wedge": "falling wedge", "rectangle": "rectangle", "megaphone": "megaphone",
         "dbl_bottom": "double bottom", "tpl_bottom": "triple bottom", "inv_hs": "inverse head and shoulders",
         "cup_handle": "cup and handle", "contract2": "contraction"}
_LINES = {(0, 1): "tri_asc", (-1, 0): "tri_desc", (-1, 1): "tri_sym", (-1, -1): "wedge"}


def pivots(h, l, p, e):
    """Swing-Hochs (erstes = Hoch der Basis p) und Swing-Tiefs in p … e; bei gleichen Kursen zählt der erste Tag."""
    k = 2 if e - p >= 12 else 1
    hi, lo = [p], []
    for j in range(p + 1, e - k + 1):
        a = max(p, j - k)
        if h[j] > h[a:j].max() and h[j] >= h[j + 1:j + k + 1].max():
            hi.append(j)
        if l[j] < l[a:j].min() and l[j] <= l[j + 1:j + k + 1].min():
            lo.append(j)
    return hi, lo


def _fit(ix, y):
    x = np.asarray(ix, float)
    yy = y[ix]
    d = x - x.mean()
    b = float((d * (yy - yy.mean())).sum() / (d * d).sum())
    return b, float(yy.mean() - b * x.mean())


def lines(h, l, c, p, e, adr, pv=None):
    """Zwei Linien um die Basis → {name, up(x), dn(x), fall} oder None. adr = Tagesspanne in Kurseinheiten."""
    hi, lo = pv or pivots(h, l, p, e)
    if len(hi) < 2 or len(lo) < 2 or lo[-1] - lo[0] < 2 or hi[-1] - hi[0] < 3:
        return None
    (bu, au), (bl, al) = _fit(hi, h), _fit(lo, l)
    w0, w1 = (au + bu * p) - (al + bl * p), (au + bu * e) - (al + bl * e)
    if w0 <= 0 or w1 <= -0.2 * adr:
        return None
    if max(abs(h[j] - au - bu * j) for j in hi) > 0.8 * adr or max(abs(l[j] - al - bl * j) for j in lo) > 0.8 * adr:
        return None
    x = np.arange(p + 1, e + 1)
    cc = c[p + 1:e + 1]
    if (cc > au + bu * x + 0.8 * adr).any() or (cc < al + bl * x - 0.8 * adr).any():
        return None
    n = e - p
    su, sl, r = bu * n / w0, bl * n / w0, w1 / w0
    sg = (lambda s: 0 if abs(s) <= 0.22 else (1 if s > 0 else -1))
    if r <= 0.7:
        nm = _LINES.get((sg(su), sg(sl)))
        nm = "pennant" if nm == "tri_sym" and n <= 15 else nm
    elif r <= 1.5:
        nm = {(0, 0): "rectangle", (-1, -1): "bull_flag"}.get((sg(su), sg(sl)))
    else:
        nm = "megaphone"
    return {"name": nm, "up": (bu, au), "dn": (bl, al), "fall": su <= -0.1} if nm else None


def patterns(h, l, c, p, e, adr):
    """Alle Formationen der Basis am Abend e → (Liste der Namen, Linien oder None)."""
    pv = pivots(h, l, p, e)
    lo = pv[1]
    ln = lines(h, l, c, p, e, adr, pv)
    out = [ln["name"]] if ln else []
    n, top = e - p, h[p]
    if len(lo) >= 2:
        a, b = lo[-2:]
        mid, low = h[a:b + 1].max(), min(l[a], l[b])
        if b - a >= 4 and abs(l[a] - l[b]) <= 0.5 * adr and mid - low >= 1.5 * adr and low <= l[p + 1:e + 1].min() + 0.5 * adr:
            out.append("dbl_bottom")
    if len(lo) >= 3:
        a, b, d = lo[-3:]
        if d - a >= 6 and l[b] <= min(l[a], l[d]) - 0.5 * adr and abs(l[a] - l[d]) <= adr:
            out.append("inv_hs")
        if d - a >= 6 and max(l[a], l[b], l[d]) - min(l[a], l[b], l[d]) <= 0.6 * adr:
            out.append("tpl_bottom")
    if n >= 15:
        q = p + 1 + int(np.argmin(l[p + 1:e + 1]))
        dep = top - l[q]
        if 0.2 <= (q - p) / n <= 0.8 and dep >= 2 * adr and q < e:
            m = q + 1 + int(np.argmax(h[q + 1:e + 1]))
            low = l[m:e + 1].min()
            if h[m] >= top - 0.35 * dep and e - m >= 2 and top - 0.55 * dep <= low < h[m] - 0.4 * adr:
                y = c[p:m + 1]
                x = np.linspace(-1, 1, len(y))
                z = np.polyfit(x, y, 2)
                rs = 1 - ((y - np.polyval(z, x)) ** 2).sum() / max(1e-12, ((y - y.mean()) ** 2).sum())
                if z[0] > 0 and rs >= 0.55:
                    out.append("cup_handle")
    k = n // 2
    if k >= 2:
        a, b = slice(p + 1, p + 1 + k), slice(p + 1 + k, e + 1)
        if h[b].max() - l[b].min() <= 0.7 * (h[a].max() - l[a].min()):
            out.append("contract2")
    return out, ln


def level(kind, o, h, l, c, p, e, adr):
    """Ausbruchsniveau am Abend e: top / body / tested / pivot / line → Kurs oder None (nicht vorhanden)."""
    top = float(h[p])
    if kind == "top":
        return top
    if kind == "body":                                           # Dochte zählen nicht: höchster Kerzenkörper um das Hoch
        return float(max(o[p], c[max(0, p - 1):min(e, p + 1) + 1].max()))
    if kind == "line":
        ln = lines(h, l, c, p, e, adr)
        return float(ln["up"][1] + ln["up"][0] * (e + 1)) if ln and ln["fall"] else None
    hi, _ = pivots(h, l, p, e)
    if kind == "tested":                                         # höchstes Niveau mit ≥ 2 Swing-Hochs innerhalb 0,5 × ADR
        for x in sorted(hi, key=lambda j: -h[j]):
            g = [j for j in hi if 0 <= h[x] - h[j] <= 0.5 * adr]
            if len(g) >= 2 and max(g) - min(g) >= 3:
                return float(h[x])
        return None
    q = p + 1 + int(np.argmin(l[p + 1:e + 1]))                   # pivot: letztes Swing-Hoch nach dem Tief, obere Hälfte der Basis
    r = [j for j in hi if j > q]
    return float(h[r[-1]]) if r and h[r[-1]] < top and h[r[-1]] >= l[q] + 0.5 * (top - l[q]) else None


def line_first(h, l, c, p, e, adr_pct):
    """Wurde eine fallende obere Formationslinie vor (oder mit) dem Ausbruch gebrochen? Geprüft je Abend der Basis."""
    for x in range(p + 4, e + 1):
        ln = lines(h, l, c, p, x, adr_pct[x] / 100.0 * c[x])
        if not ln or not ln["fall"]:
            continue
        u = ln["up"][1] + ln["up"][0] * (x + 1)
        if c[x] <= u and (x == e or c[x + 1] > u):               # x == e: der Schluss über dem Basis-Hoch bricht auch diese Linie
            return True
    return False


def _roll(a, n, how):
    return getattr(pd.Series(a).rolling(n, min_periods=n), how)().to_numpy(float)


def vix_fix(l, c):
    """Williams Vix Fix (22, Bollinger 20 / 2, 85 % des 50-Tage-Hochs) → True an Tagen mit Panik-Signal (grüner Balken)."""
    hc = _roll(c, 22, "max")
    with np.errstate(divide="ignore", invalid="ignore"):
        w = (hc - l) / hc * 100.0
        up = _roll(w, 20, "mean") + 2.0 * pd.Series(w).rolling(20, min_periods=20).std(ddof=0).to_numpy(float)
        return (w >= up) | (w >= 0.85 * _roll(w, 50, "max"))


def squeeze(h, l, c):
    """TTM Squeeze: Bollinger-Bänder (20, 2) liegen innerhalb des Keltner-Kanals (20, 1,5 × ATR)."""
    pc = np.r_[c[:1], c[:-1]]
    tr = np.maximum(h, pc) - np.minimum(l, pc)
    return 2.0 * pd.Series(c).rolling(20, min_periods=20).std(ddof=0).to_numpy(float) < 1.5 * _roll(tr, 20, "mean")


def atr14(h, l, c):
    """Wilder-ATR(14) wie TradingView und wie in der Engine."""
    pc = np.r_[c[:1], c[:-1]]
    return pd.Series(np.maximum(h, pc) - np.minimum(l, pc)).ewm(alpha=1 / 14, adjust=False, min_periods=14).mean().to_numpy(float)


def atr_state(h, l, c):
    """v3.1: ATR 14 ÷ ihr 50-Tage-Schnitt und Lage der ATR 14 in ihrer 60-Tage-Spanne (0 = engster Wert, 1 = weitester)."""
    a = atr14(h, l, c)
    lo, hi = _roll(a, 60, "min"), _roll(a, 60, "max")
    with np.errstate(divide="ignore", invalid="ignore"):
        return a / _roll(a, 50, "mean"), (a - lo) / (hi - lo)


def zone(h, l, c):
    """v3.1: Schluss über dem oberen Bollinger- (20, 2) / Keltner-Band (20, 1,5 × ATR) derselben Kerze → {bb, kc}."""
    pc = np.r_[c[:1], c[:-1]]
    m, s = _roll(c, 20, "mean"), pd.Series(c).rolling(20, min_periods=20).std(ddof=0).to_numpy(float)
    with np.errstate(invalid="ignore"):
        return {"bb": c > m + 2.0 * s, "kc": c > m + 1.5 * _roll(np.maximum(h, pc) - np.minimum(l, pc), 20, "mean")}


def oscillators(h, l, c):
    """v3.1: Werte für die Divergenz-Suche → {rsi, macd (Histogramm), wt}."""
    m = momentum(h, l, c)
    return {"rsi": m["_rsi"], "macd": m["_hist"], "wt": m["_wt"]}


def divergence(h, l, c, p, e, osc, by="any", kind="both"):
    """v3.1: positive Divergenz zwischen zwei aufeinanderfolgenden bestätigten Swing-Tiefs der Basis. regular = Kurs tieferes Tief,
    Indikator höheres Tief · hidden = Kurs höheres Tief, Indikator tieferes Tief. → Text oder None."""
    lo = pivots(h, l, p, e)[1]
    for a, b in zip(lo[-2::-1], lo[:0:-1]):
        for k in (("rsi", "macd", "wt") if by == "any" else (by,)):
            x, y = osc[k][a], osc[k][b]
            if kind != "hidden" and l[b] < l[a] and y > x:
                return f"regular {k.upper()} divergence"
            if kind != "regular" and l[b] > l[a] and y < x:
                return f"hidden {k.upper()} divergence"
    return None


def momentum(h, l, c):
    """→ {macd: Histogramm > 0, rsi60: RSI 14 ≥ 60, wt: WaveTrend 1 über 2} je Kerze, dazu die Rohwerte (_hist, _rsi, _wt)."""
    import engine as en
    s = pd.Series(c)
    ew = (lambda n: s.ewm(span=n, adjust=False, min_periods=n).mean())
    m = ew(12) - ew(26)
    hist = (m - m.ewm(span=9, adjust=False, min_periods=9).mean()).to_numpy(float)
    d = np.diff(c, prepend=np.nan)
    wl = (lambda a: pd.Series(a).ewm(alpha=1 / 14, adjust=False, min_periods=14).mean().to_numpy(float))
    u, w = wl(np.where(d > 0, d, 0.0)), wl(np.where(d < 0, -d, 0.0))
    with np.errstate(divide="ignore", invalid="ignore"):
        rsi = np.where(w > 0, 100.0 - 100.0 / (1.0 + u / np.where(w > 0, w, 1.0)), np.where(u > 0, 100.0, np.nan))
        a, b = en.wavetrend(pd.DataFrame({"High": h, "Low": l, "Close": c}))
        return {"macd": hist > 0, "rsi60": rsi >= 60.0, "wt": a.to_numpy(float) > b.to_numpy(float), "_hist": hist, "_rsi": rsi,
                "_wt": a.to_numpy(float)}
