"""
PULSE — Gestaltung (v6.0, Besitzer: „lebendiger, cleaner, Trading-Terminal-Niveau, alle Daten bleiben“)

Dieses Modul enthält nur Aussehen, keine Daten: das Stylesheet (CSS) und kleine HTML-Bausteine, die app.py mit den
vorhandenen Werten füllt. Bewegung (GSAP, Lenis, Text- und Karten-Effekte) steckt in pulse_fx.js.

Leitidee
- Schwarzer Grund, eine lebendige Linie: Jede Seite beginnt mit ihrem Namen in großer Schrift direkt auf einer echten
  Kurslinie (nie erfundene Werte — ohne echte Reihe erscheint nur der Pulse-Herzschlag).
- Zwei Schriften: Archivo (breit, technisch, Ziffern gleich breit) für Oberfläche und Zahlen, Bodoni Moda für
  Firmennamen und Zitate.
- In jeder Box steht oben die Bezeichnung, darunter der Zusatz und der Wert immer auf der Unterkante der Box.
- Farben: Mint = lebendig (Marke, aktive Seite, Hauptknopf), Gold = Zitate, Blau = Auswahl / Datenreihe,
  Grün / Rot nur für Gewinn / Verlust.
Farben der Themes kommen aus theme_css() in app.py (--acc, --panel …); Hex-Werte hier stehen in app.LMAP, damit das weiße
Theme sie umrechnen kann.
"""
import html
import math
import threading
import time

UI_VERSION = "6.0"
SANS = "'Archivo Variable','Archivo Fallback','Helvetica Neue',Arial,sans-serif"
SERIF = "'Bodoni Moda Variable','Bodoni 72','Didot','Playfair Display',Georgia,serif"
PLOT_FONT = "Archivo Variable, Archivo Fallback, Helvetica Neue, Arial, sans-serif"
# Theme „Night“ (Standard) und Akzentfarben — app.py übernimmt sie in THEMES / RINGS
NIGHT = {"bg": "#000000", "panel": "#090B0E", "panel2": "#0E1216", "border": "#1C2229", "dot": "#10E39A", "grad": None}
NIGHT_RING = ("#10E39A", "#D9B877", "#10E39A", "#D9B877")
PULSE_PATH = "M7 15.4 H11.2 L13 10.2 L16 20 L18.4 13.4 L20 15.4 H23"
LOGO_SVG = ('<svg class="plogo" width="30" height="30" viewBox="0 0 30 30" fill="none" aria-hidden="true">'
            '<circle cx="15" cy="15" r="13.6" stroke="#10E39A" stroke-opacity=".38" stroke-width="1.2"></circle>'
            f'<path d="{PULSE_PATH}" stroke="#10E39A" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"></path>'
            f'<path class="plogo-r" pathLength="100" d="{PULSE_PATH}" stroke="#E9FFF6" stroke-width="2.2" '
            'stroke-linecap="round" stroke-linejoin="round"></path></svg>')


def _e(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def _nums(seq):
    out = []
    for v in (seq if seq is not None else []):
        try:
            f = float(v)
        except (TypeError, ValueError):
            continue
        if math.isfinite(f):
            out.append(f)
    return out


# ----------------------------------------------------------------------------------------------------------------------
# Seitenkopf: Name der Seite groß auf der echten Kurslinie
# ----------------------------------------------------------------------------------------------------------------------
_W, _H = 1000.0, 240.0      # Zeichenfläche der Kopf-Linie; oben bleibt Platz für Kurs + Beschriftung (_geo)


def _geo(small):
    """(oberer Rand, Höhe der Linie) in Einheiten der Zeichenfläche — die Linie kommt dem Kurs oben rechts nie zu nah."""
    return (86.0, 116.0) if small else (70.0, 122.0)


def _thin(xs, ys, n):
    """Reihe gleichmäßig auf höchstens n Punkte ausdünnen (erster und letzter Punkt bleiben)."""
    m = len(ys)
    if m <= n:
        return xs, ys
    ix = sorted({round(i * (m - 1) / (n - 1)) for i in range(n)})
    return ([xs[i] for i in ix] if xs else xs), [ys[i] for i in ix]


def _lab(x):
    try:
        return f"{x:%d %b %Y}" if hasattr(x, "strftime") else str(x)
    except Exception:
        return str(x)


def split_title(title):
    """Titel als Wort- / Buchstaben-Spans für die Schrift-Animation; Leerzeichen bleiben Umbruchstellen."""
    out, i = [], 0
    for w in str(title).split():
        cs = ""
        for c in w:
            cs += f'<span class="pc" style="--i:{i}">{_e(c)}</span>'
            i += 1
        out.append(f'<span class="pw">{cs}</span>')
    return " ".join(out)


def hero(title, desc_html="", xs=None, ys=None, label="", small=False, dec=2, since="since the start"):
    """Seitenkopf. ys = echte Kursreihe (oder None → Pulse-Herzschlag), xs = Zeitpunkte dazu, label = was die Linie zeigt.
    Die Veränderung gilt immer vom ersten Punkt der Linie an; since sagt im Fadenkreuz, was dieser Punkt ist."""
    vals = _nums(ys)
    if ys is not None and len(vals) != len(list(ys)):     # Lücken in der Reihe → Zeitpunkte passen nicht mehr sicher
        xs = None
    xl = list(xs) if xs is not None else []
    xl, vals = _thin(xl, vals, 150)
    n_ = max(4, len(str(title)))
    cls = "ph" + (" ph-sm" if small else "")
    head = (f'<div class="ph-c"><div class="ph-t" style="--n:{n_}" role="heading" aria-level="1" aria-label="{_e(title)}">'
            f'{split_title(title)}</div>' + (f'<div class="ph-d">{desc_html}</div>' if desc_html else "") + '</div>')
    if len(vals) >= 8:
        lo, hi = min(vals), max(vals)
        rng = (hi - lo) or 1.0
        n = len(vals)
        top, span = _geo(small)
        pts = [(i * _W / (n - 1), top + (1 - (v - lo) / rng) * span) for i, v in enumerate(vals)]
        d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
        chg = (vals[-1] / vals[0] - 1) * 100 if vals[0] else 0.0
        svg = (f'<svg class="ph-s" viewBox="0 0 {_W:.0f} {_H:.0f}" preserveAspectRatio="none" aria-hidden="true">'
               f'<path class="ph-a" d="{d} L{_W:.0f} {_H:.0f} L0 {_H:.0f} Z"></path>'
               f'<path class="ph-l" pathLength="1" d="{d}"></path>'
               f'<path class="ph-r" pathLength="100" d="{d}"></path></svg>')
        ld = ",".join(_e(_lab(x).replace(",", " ")) for x in xl) if len(xl) == n else ""
        data = (f' data-v="{",".join(f"{v:.6g}" for v in vals)}" data-x="{ld}" data-dec="{int(dec)}" '
                f'data-geo="{top:.0f},{span:.0f}" data-since="{_e(since)}"')
        side = (f'<div class="ph-k"><span>{_e(label)}</span><b>{vals[-1]:,.{int(dec)}f}</b>'
                f'<i class="{"up" if chg >= 0 else "dn"}">{"+" if chg >= 0 else "−"}{abs(chg):.2f}%</i></div>'
                '<div class="ph-cx" aria-hidden="true"><i></i></div>'
                '<div class="ph-tip" aria-hidden="true"><b>–</b><span>–</span></div>')
        return f'<div class="{cls}{"" if chg >= 0 else " ph-dn"}"{data}>{svg}{side}{head}</div>'
    # ohne echte Reihe: ruhiger Herzschlag (Markenzeichen, erkennbar kein Chart)
    beat = "M0 150 H560 l14 -10 l12 10 h34 l10 14 l18 -112 l22 148 l14 -66 l12 16 h46 l16 -14 l16 14 H1000"
    svg = (f'<svg class="ph-s ph-beat" viewBox="0 0 {_W:.0f} {_H:.0f}" preserveAspectRatio="none" aria-hidden="true">'
           f'<path class="ph-l" pathLength="1" d="{beat}"></path><path class="ph-r" pathLength="100" d="{beat}"></path></svg>')
    return f'<div class="{cls}">{svg}{head}</div>'


# ----------------------------------------------------------------------------------------------------------------------
# Laufband mit echten Kursen (Watchlist + Indizes)
# ----------------------------------------------------------------------------------------------------------------------
_TAPE = globals().get("_TAPE", {"t": 0.0, "q": {}, "run": False})
_TAPE_LK = globals().get("_TAPE_LK", threading.Lock())


def tape_quotes(fetch, syms, ttl=55, wait=0.7):
    """Kurse fürs Laufband, ohne die Seite aufzuhalten: liefert sofort den letzten Stand; ist er älter als ttl, holt ein
    Hintergrund-Thread neue Kurse (fetch(list) → {symbol: quote}). Nur echte Kurse (src == "real")."""
    syms = [s for s in dict.fromkeys(syms) if s][:24]
    q = _TAPE["q"]
    stale = time.time() - _TAPE["t"] > ttl or any(s not in q for s in syms)
    if syms and stale:
        with _TAPE_LK:
            go, _TAPE["run"] = not _TAPE["run"], True
        if go:
            def work():
                try:
                    new = fetch(list(syms)) or {}
                    _TAPE["q"] = {**_TAPE["q"], **{k: v for k, v in new.items() if (v or {}).get("src") == "real"}}
                    _TAPE["t"] = time.time()
                except Exception:
                    _TAPE["t"] = time.time() - ttl + 15       # Fehler: frühestens in 15 s wieder
                finally:
                    _TAPE["run"] = False
            th = threading.Thread(target=work, daemon=True)
            th.start()
            if not q:
                th.join(wait)
    return [_TAPE["q"][s] for s in syms if s in _TAPE["q"]]


def _px(v):
    a = abs(v)
    return f"{v:,.0f}" if a >= 10000 else f"{v:,.2f}" if a >= 1 else f"{v:,.4f}"


def tape_html(quotes, href):
    """Endlos laufendes Kursband; zwei gleiche Hälften, die zweite ist nur Optik (aria-hidden)."""
    items = ""
    for q in quotes:
        try:
            last, c = float(q["last"]), float(q["change_pct"])
        except (KeyError, TypeError, ValueError):
            continue
        if not (math.isfinite(last) and math.isfinite(c)):
            continue
        t = str(q["ticker"])
        show = t.replace("-USD", "").replace("=X", "").replace("^", "")
        items += (f'<a class="tp" target="_self" href="{href(t)}"><b>{_e(show)}</b><span>{_px(last)}</span>'
                  f'<i class="{"up" if c >= 0 else "dn"}">{"+" if c >= 0 else "−"}{abs(c):.2f}%</i></a>')
    n = items.count('class="tp"')
    if n < 4:
        return '<div class="tape tape-0"></div>'
    half = items * (2 if n < 9 else 1)
    dur = n * (2 if n < 9 else 1) * 4.2
    return (f'<div class="tape" style="--dur:{dur:.0f}s"><div class="tape-in"><div class="tape-h">{half}</div>'
            f'<div class="tape-h" aria-hidden="true">{half}</div></div></div>')


# ----------------------------------------------------------------------------------------------------------------------
# Index- und Kurskarten: Name oben, Tageslinie über die ganze Breite, Kurs auf der Unterkante
# ----------------------------------------------------------------------------------------------------------------------
def spark(series, color, w=300, h=84):
    s = _nums(series)
    _, s = _thin([], s, 70)
    if len(s) < 2:
        return '<svg class="ix-s" viewBox="0 0 300 84" aria-hidden="true"></svg>'
    lo, hi = min(s), max(s)
    rng = (hi - lo) or 1.0
    pts = " L".join(f"{i * w / (len(s) - 1):.1f} {5 + (1 - (v - lo) / rng) * (h - 12):.1f}" for i, v in enumerate(s))
    return (f'<svg class="ix-s" viewBox="0 0 {w} {h}" preserveAspectRatio="none" aria-hidden="true">'
            f'<path d="M{pts} L{w} {h} L0 {h} Z" fill="{color}" fill-opacity=".10"></path>'
            f'<path class="ix-l" pathLength="1" d="M{pts}" fill="none" stroke="{color}" stroke-width="2" '
            f'stroke-linejoin="round" stroke-linecap="round" vector-effect="non-scaling-stroke"></path></svg>')


def index_card(href, name, code, value, change, color, series, on=False, title="", small=False):
    t_ = f' title="{_e(title)}"' if title else ""
    return (f'<a class="plain" target="_self" href="{href}"{t_}><div class="idx ix{" ix-sm" if small else ""}{" on" if on else ""}">'
            f'<div class="ix-h"><b>{_e(name)}</b><span>{_e(code)}</span></div>{spark(series, color)}'
            f'<div class="ix-f"><span class="ix-v">{value}</span><span class="ix-c" style="color:{color}">{change}</span></div>'
            f'</div></a>')


# ----------------------------------------------------------------------------------------------------------------------
# Fear & Greed: 0–100 als Pulskamm — der Ausschlag sitzt genau auf dem heutigen Wert, die Vergleichswerte sind markiert
# ----------------------------------------------------------------------------------------------------------------------
_FG_ZONES = ((25, "#F87171", "Extreme fear"), (45, "#F0883E", "Fear"), (55, "#D9C441", "Neutral"), (75, "#56B06A", "Greed"),
             (101, "#34D399", "Extreme greed"))
_FG_SHORT = {"previous close": "Prev. close", "1 week ago": "1 week", "1 month ago": "1 month", "1 year ago": "1 year"}


def _fg_col(v):
    return next(c for lim, c, _ in _FG_ZONES if v < lim)


def sentiment_html(fg, chip=""):
    v = max(0.0, min(100.0, float(fg["value"])))
    hist = [h for h in fg.get("history") or [] if h.get("value") is not None]
    bars = ""
    for i in range(101):
        hgt = 13 + 87 * math.exp(-((i - v) ** 2) / 9.0)
        for h in hist:
            hgt = max(hgt, 13 + 24 * math.exp(-((i - float(h["value"])) ** 2) / 1.6))
        near = max(0.0, 1 - abs(i - v) / 16)
        bars += (f'<i style="--h:{hgt:.0f}%;--d:{abs(i - v) * 9:.0f}ms;background:{_fg_col(i)};opacity:{.34 + .66 * near:.2f}"></i>')
    # Beschriftung der Vergleichswerte: nebeneinanderliegende rutschen eine Zeile tiefer, nichts überlappt
    marks, rows = "", []
    for h in sorted(hist, key=lambda x: float(x["value"])):
        x = float(h["value"])
        lvl = next((k for k, last in enumerate(rows) if x - last >= 11), len(rows))
        if lvl == len(rows):
            rows.append(x)
        else:
            rows[lvl] = x
        side = " l" if x < 6 else " r" if x > 94 else ""
        marks += (f'<span class="fgx-mk{side}" style="left:{x:.1f}%;--lv:{lvl}">'
                  f'{_e(_FG_SHORT.get(str(h["when"]).lower(), h["when"]))}</span>')
    zones, prev = "", 0
    for lim, c, nm in _FG_ZONES:
        lim = min(lim, 100)
        on = prev <= v < lim or (lim == 100 and v >= prev)
        zones += f'<span class="{"on" if on else ""}" style="flex:{lim - prev};--zc:{c}">{nm}</span>'
        prev = lim
    tiles = "".join(
        f'<div class="tile"><span class="k">{_e(h["when"])}</span><span class="s">{_e(h["label"])}</span>'
        f'<span class="v" style="color:{_fg_col(float(h["value"]))}">{_e(h["value"])}</span></div>' for h in hist)
    c = _fg_col(v)
    return (f'<div class="fgx"><div class="sec-head"><h3>Fear &amp; Greed Index</h3>'
            f'<span style="margin-left:auto">{chip}</span></div>'
            f'<div class="muted">Which emotion is driving the market right now?</div>'
            f'<div class="fgx-m"><div class="fgx-n" style="--zc:{c}"><b>{_e(fg["value"])}</b><span>{_e(fg["label"])}</span></div>'
            f'<div class="fgx-r"><div class="fgx-comb">{bars}</div><div class="fgx-mks" style="--rows:{max(1, len(rows))}">{marks}</div>'
            f'<div class="fgx-z">{zones}</div></div></div>'
            f'<div class="fgx-hh">History</div><div class="fgx-h" style="--k:{max(1, len(hist))}">{tiles}</div></div>')


# ----------------------------------------------------------------------------------------------------------------------
# Stylesheet
# ----------------------------------------------------------------------------------------------------------------------
_CDN = "https://cdn.jsdelivr.net/npm/@fontsource-variable/"
_LAT = ("U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,"
        "U+2193,U+2212,U+2215,U+FEFF,U+FFFD")
_EXT = ("U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,"
        "U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF")


def _face(fam, file, rng, sty="normal", wgt="100 900", extra=""):
    return (f"@font-face{{font-family:'{fam}';font-style:{sty};font-weight:{wgt};{extra}font-display:swap;"
            f"src:url({_CDN}{file}) format('woff2');unicode-range:{rng}}}\n")


# Schriften schon ab der Anmeldeseite; „Archivo Fallback“ hat dieselben Maße → beim Laden springt keine Zeile
FONT_CSS = (
    _face("Archivo Variable", "archivo@5.3.1/files/archivo-latin-standard-normal.woff2", _LAT, extra="font-stretch:62% 125%;")
    + _face("Archivo Variable", "archivo@5.3.1/files/archivo-latin-ext-standard-normal.woff2", _EXT, extra="font-stretch:62% 125%;")
    + _face("Bodoni Moda Variable", "bodoni-moda@5.3.1/files/bodoni-moda-latin-standard-normal.woff2", _LAT, wgt="400 900")
    + _face("Bodoni Moda Variable", "bodoni-moda@5.3.1/files/bodoni-moda-latin-ext-standard-normal.woff2", _EXT, wgt="400 900")
    + _face("Bodoni Moda Variable", "bodoni-moda@5.3.1/files/bodoni-moda-latin-standard-italic.woff2", _LAT, "italic", "400 900")
    + "@font-face{font-family:'Archivo Fallback';src:local('Helvetica Neue'),local('Arial');ascent-override:88%;"
      "descent-override:21%;line-gap-override:0%;size-adjust:101%}\n")

CSS = """<style>
%FONTS%:root{--ink:#ECEEF1;--ink2:#C4CAD4;--mute:#8D96A5;--hair:#1C1F25;--hair2:#2A2F37;--gold:#D9B877;--rad:16px;
 --sans:%SANS%;--serif:%SERIF%;--out:cubic-bezier(.16,1,.3,1)}
@property --pa{syntax:"<angle>";inherits:false;initial-value:0deg}

/* ---------- Schrift ---------- */
.stApp,.stApp [data-testid="stMarkdownContainer"],.stApp button,.stApp input,.stApp textarea,.stApp label,
[data-testid="stPopoverBody"],[data-testid="stPopoverBody"] button,[data-testid="stPopoverBody"] input,[role="listbox"],
[role="option"],[data-testid="stToast"]{font-family:var(--sans)}
.stApp [data-testid="stIconMaterial"],[data-testid="stPopoverBody"] [data-testid="stIconMaterial"]{
 font-family:"Material Symbols Rounded"}
.stApp :is(.mono,.r,.gsc,.gv,.crit,.stepno,.sec-no,.wlr .px,.qfin td,.ptab td,.jt td,.mixrow .mv,.mixrow .ms,.mixrow .my,
 .tile .v,.kpi .v,.ks-v,.planrow .v,.funnel b,.ck-score b,.gletter,.earn-i,.heat span,.tmi b,.tmi em,.fb-n b,.fb-c,.rk-kv b,.rk-px b,
 .rk-row b,.cb-big,.cb-pct,.picks a,.hy-d .hy-s,.etag2,.pos-ext,.sb-g,.sb-chip,.sb-m b,.sb-num,.an-pt>b,.an-t b,.an-t i,.an-chip,
 .an-tab td b,.an-n,.an-dn,.an-dp,.an-d3,.an-sub,table.pos td,a.eco .et){font-family:var(--sans);font-variant-numeric:tabular-nums}
.stApp .sb-lv .sb-z{font-family:var(--sans);font-variant-numeric:tabular-nums}

/* ---------- Überschriften ---------- */
.page-title{font-family:var(--sans);font-stretch:116%;font-weight:760;font-size:clamp(34px,4.4vw,60px);line-height:1;
 letter-spacing:-.03em;margin:6px 0 10px;background:none;-webkit-text-fill-color:currentColor;color:var(--ink)}
/* Titel links, Status-Zeichen rechts in derselben Zeile, Erklärung darunter über die ganze Breite */
.sec-head{gap:4px 12px;margin:4px 0 10px;flex-wrap:wrap;align-items:baseline}
/* Streamlit packt h3 in stHeadingWithActionElements → das Flex-Kind ist die Hülle */
.sec-head>h3,.sec-head>[data-testid="stHeadingWithActionElements"]{order:1;flex:1 1 0;min-width:min(100%,170px);width:auto}
.sec-head>.sec-no{order:0}.sec-head>span:is([style*="margin-left:auto"],[style*="margin-left: auto"]){order:2;flex:none;max-width:60%}
.sec-head>.muted:not([style*="margin-left:auto"]):not([style*="margin-left: auto"]){order:3;flex:1 0 100%;margin-left:0!important}
.sec-head h3{font-family:var(--sans);font-stretch:112%;font-weight:680;font-size:clamp(20px,1.75vw,26px);line-height:1.15;
 letter-spacing:-.018em;color:var(--ink);padding:0}
.panel-title{font-family:var(--sans);font-stretch:110%;font-weight:670;font-size:19px;line-height:1.2;letter-spacing:-.012em;
 color:var(--ink)}
.panel-title::before{content:none}
.sec-no{background:none;padding:0;font-size:15px;font-weight:600;letter-spacing:0;color:var(--mute)}
.kicker{letter-spacing:0;text-transform:none;font-size:14px;font-weight:560;color:var(--mute)}
.muted{font-size:13.5px;line-height:1.45}.small{font-size:12.5px}
.stApp .sb-eb{letter-spacing:0;font:560 13px var(--sans);color:var(--mute)}
.stApp .sb-h{font-stretch:108%;font-size:18px;letter-spacing:-.01em}
.hdr-line{background:var(--hair);margin:4px 0 0}

/* ---------- Seitenkopf ---------- */
.ph{--lc:var(--acc);position:relative;container-type:inline-size;height:clamp(200px,19.5vw,276px);margin:0 0 6px;overflow:hidden;
 touch-action:pan-y;user-select:none;-webkit-user-select:none}
.ph.ph-dn{--lc:#F87171}
.ph.ph-sm{height:clamp(164px,14vw,196px)}
.ph-s{position:absolute;inset:0;width:100%;height:100%;display:block;
 -webkit-mask-image:linear-gradient(90deg,rgba(0,0,0,.10) 0,rgba(0,0,0,.20) 42%,#000 72%);
 mask-image:linear-gradient(90deg,rgba(0,0,0,.10) 0,rgba(0,0,0,.20) 42%,#000 72%)}
.ph-s path{fill:none;stroke:var(--lc);vector-effect:non-scaling-stroke;stroke-linejoin:round;stroke-linecap:round}
.ph-s .ph-a{fill:color-mix(in srgb,var(--lc) 9%,transparent);stroke:none;animation:phfade 1.1s .7s both}
.ph-s .ph-l{stroke-width:2.2;stroke-dasharray:1;animation:phdraw 1.7s .1s cubic-bezier(.5,0,.1,1) both}
.ph-s .ph-r{stroke:color-mix(in srgb,var(--lc) 25%,var(--ink));stroke-width:3;stroke-dasharray:5 95;stroke-dashoffset:5;
 opacity:0;animation:phrun 7s 2s linear infinite}
.ph-c{position:absolute;left:0;right:0;bottom:16px;z-index:2;pointer-events:none}
.ph-t{font-stretch:118%;font-weight:780;letter-spacing:-.035em;line-height:.96;color:var(--ink);
 font-size:clamp(44px,calc(74cqi / (var(--n) * .66)),108px);margin-left:-.045em}
.ph-sm .ph-t{font-size:clamp(40px,calc(64cqi / (var(--n) * .66)),78px)}
.pw{display:inline-block;white-space:nowrap}.pc{display:inline-block}
.ph-d{margin-top:18px;max-width:58ch;font-size:15px;line-height:1.45;color:var(--ink2)}
.ph-d b{color:var(--ink)}
.ph-k{position:absolute;right:0;top:12px;z-index:2;display:grid;grid-template-columns:auto auto;gap:2px 12px;align-items:baseline;
 justify-items:end;pointer-events:none;transition:opacity .2s ease}
.ph-k span{grid-column:1/-1;font-size:12.5px;color:var(--mute)}
.ph-k b{line-height:1.2;font-size:24px;font-weight:640;letter-spacing:-.02em;color:var(--ink);font-variant-numeric:tabular-nums}
.ph-k i{font-style:normal;font-weight:640;font-size:15px;font-variant-numeric:tabular-nums}
.up{color:#34D399}.dn{color:#F87171}
.ph-cx,.ph-tip{position:absolute;left:0;top:0;z-index:3;opacity:0;pointer-events:none;transition:opacity .18s ease;will-change:transform}
.ph-cx{width:1px;height:100%;background:linear-gradient(180deg,transparent,color-mix(in srgb,var(--lc) 70%,transparent) 30%,transparent)}
.ph-cx i{position:absolute;left:-6px;top:-6px;width:13px;height:13px;border-radius:50%;background:var(--lc);
 box-shadow:0 0 0 5px color-mix(in srgb,var(--lc) 22%,transparent),0 0 26px 4px color-mix(in srgb,var(--lc) 60%,transparent)}
.ph-tip{display:flex;flex-direction:column;white-space:nowrap;padding:7px 11px;border-radius:10px;background:var(--panel);
 border:1px solid var(--hair2)}
.ph-tip b{font-size:16px;font-weight:660;color:var(--ink);font-variant-numeric:tabular-nums}
.ph-tip span{font-size:12px;color:var(--mute)}
.ph[data-hot] .ph-cx,.ph[data-hot] .ph-tip{opacity:1}
.ph[data-hot] .ph-k{opacity:.25}
@keyframes phdraw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}
@keyframes phfade{from{opacity:0}to{opacity:1}}
@keyframes phrun{0%{stroke-dashoffset:5;opacity:0}8%{opacity:.95}62%{opacity:.95}70%,100%{stroke-dashoffset:-95;opacity:0}}
@media (max-width:760px){.ph{height:236px}.ph.ph-sm{height:190px}.ph-d{font-size:14px;margin-top:9px}.ph-k b{font-size:19px}}

/* ---------- Laufband ---------- */
.tape{position:relative;height:34px;overflow:hidden;margin:-4px 0 2px;
 -webkit-mask-image:linear-gradient(90deg,transparent,#000 5%,#000 95%,transparent);
 mask-image:linear-gradient(90deg,transparent,#000 5%,#000 95%,transparent)}
.tape-in{display:flex;width:max-content;height:100%;animation:tape var(--dur,60s) linear infinite}
.tape-h{display:flex;flex:none}
a.tp{display:inline-flex;align-items:center;gap:8px;padding:0 17px;font-size:13px;text-decoration:none!important;color:var(--ink2)!important;
 font-variant-numeric:tabular-nums;white-space:nowrap}
.tp b{font-weight:680;color:var(--ink)}.tp i{font-style:normal;font-weight:600}
a.tp:hover b{color:var(--acc)}
@media (hover:hover){.tape:hover .tape-in{animation-play-state:paused}}
@keyframes tape{to{transform:translate3d(-50%,0,0)}}

/* ---------- Platz: schmaleres Menü und Seitenränder (Streamlit 1.68 kennt aria-expanded am Menü nicht mehr → 300 px) ---------- */
.stApp [data-testid="stMainBlockContainer"]{padding-left:clamp(14px,2.8vw,60px);padding-right:clamp(14px,2.8vw,60px)}
@media (min-width:769px){.stApp section[data-testid="stSidebar"][data-collapsed="false"]{width:244px!important;min-width:244px!important;
 max-width:244px!important}}

/* ---------- Karten: pulse_fx.js markiert jeden umrandeten Bereich mit data-pcard ---------- */
.stApp [data-pcard]{position:relative;border-radius:var(--rad)!important;border-color:var(--border)!important;background-color:var(--panel)}
.stApp [data-pcard="in"]{background-color:var(--panel2);border-radius:12px!important}
[data-pcard="top"]{padding:18px 20px!important}
[data-pcard="top"]::before,.ix::before{content:"";position:absolute;inset:-1px;border-radius:inherit;padding:1px;pointer-events:none;
 background:radial-gradient(300px circle at var(--mx,-400px) var(--my,-400px),color-mix(in srgb,var(--acc) 85%,var(--ink)),
 color-mix(in srgb,var(--acc) 26%,transparent) 42%,transparent 72%);opacity:var(--lit,0);transition:opacity .35s ease;
 -webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;
 mask:linear-gradient(#000 0 0) content-box exclude,linear-gradient(#000 0 0)}
@media (max-width:760px){[data-pcard="top"]{padding:14px!important}}
.opp,.idx,.feat,.kpi,.critbar,.wll,.sb-card,.sb-hero,.ks-t,.ks-rg,.an-card,.strat-box,.eday{border:1px solid var(--border)!important;
 border-radius:var(--rad);background:var(--panel)!important;box-shadow:none}
.tile,.card,.nwi,.ks-t,.an-t,.sent-tiles .tile{border:1px solid var(--border);background:var(--panel2)!important}
.stApp .sb-hero{background:radial-gradient(760px 260px at 0% 0%,var(--bc2,transparent),transparent 72%),var(--panel)!important}
.tile:hover,.card:hover{border-color:var(--hair2)}
@media (hover:hover) and (pointer:fine) and (prefers-reduced-motion:no-preference){
 :is(.kpi,.tile,.an-card,.idx,.feat,.opp,.eday,.strat-box,.ck-score,.ltq-box,.regime):hover{transform:none;box-shadow:none}}

/* ---------- Boxen: Bezeichnung oben, Zusatz darunter, Wert auf der Unterkante ---------- */
.tile{container-type:inline-size;min-height:104px;padding:12px 14px 11px!important;border-radius:12px;gap:3px;overflow:hidden;
 justify-content:flex-start!important;box-sizing:border-box}
.tile>*{order:2}
.tile>.k{order:1;font-size:13px;font-weight:540;line-height:1.25;color:var(--mute)}
.tile>.s{font-size:12.5px;color:var(--ink2)}
/* Schriftgröße = Boxbreite ÷ längste Zahl der Reihe (--n setzt pulse_fx.js je Raster): in einer Reihe gleich groß, nie gekappt */
.tile>.v{order:3;margin-top:auto;padding-top:8px;font-size:clamp(15px,calc(98cqi / (var(--n,12) * .58)),30px)!important;font-weight:640;line-height:1.04;
 letter-spacing:-.025em;overflow-wrap:anywhere}
.stApp :is(.tile>.v,.ks-t>.ks-v)[data-long]{font-size:clamp(14px,calc(98cqi / 9),19px)!important;line-height:1.14;letter-spacing:-.012em}
.demo-tiles .tile{min-height:118px}
.demo-tiles .tile>.k{display:flex;flex-direction:column;gap:3px}
.demo-tiles .tile .k i{font-size:12px;color:var(--ink2)}
.demo-tiles .tile>.v{overflow-wrap:normal}
.srstrip{grid-template-columns:repeat(auto-fit,minmax(138px,1fr))}
.srstrip .tile>.mono,.gapgrid .tile>.mono{font-size:12.5px!important}
.qtiles .tile{min-height:84px}
.kpi{container-type:inline-size;min-height:158px;padding:16px 18px 14px;gap:4px;overflow:hidden}
.kpi .l{font-size:14.5px;font-weight:560;color:var(--ink2)}
.kpi .s{order:2;font-size:12.5px;line-height:1.35}
.kpi .v{order:3;margin-top:auto;font-size:clamp(20px,calc(96cqi / (var(--n,9) * .6)),46px);font-weight:660;font-stretch:108%;line-height:1;letter-spacing:-.035em}
.ks-t{container-type:inline-size;display:flex;flex-direction:column;min-height:92px;padding:12px 14px 11px}
.ks-t .ks-k{font-size:13px;font-weight:540}
.ks-t .ks-v{margin-top:auto;padding-top:8px;font-size:clamp(15px,calc(98cqi / (var(--n,12) * .58)),26px);font-weight:640;line-height:1.08;letter-spacing:-.022em}
.an-tiles{align-items:stretch}
.an-t{display:flex;flex-direction:column;min-height:78px}
.an-t span{letter-spacing:0;text-transform:none;font-size:12px;font-weight:540}
.an-t i{order:2}.an-t b{order:3;margin-top:auto;font-size:17px;font-weight:660;letter-spacing:-.02em}
.funnel div{display:flex;flex-direction:column;min-height:76px;font-size:12.5px;border-radius:12px;color:var(--mute)}
.funnel b{order:2;margin-top:auto;font-size:22px;font-weight:660;letter-spacing:-.02em}
.heat{min-height:96px;border-radius:12px}.heat b{font-size:14px;font-weight:600}.heat span{font-size:22px;font-weight:660;letter-spacing:-.02em}
.cgrid .heat{min-height:74px}.cgrid .heat span{font-size:16px}
.bp-k div{justify-content:flex-end}.bp-k b{font-size:17px;font-weight:660}
.stApp .sb-g4>.sb-card,.stApp .sb-g5>.sb-card{display:flex;flex-direction:column}

/* Indexkarten */
.idx.ix{container-type:inline-size;position:relative;display:flex;flex-direction:column;height:188px;padding:0;overflow:visible;box-sizing:border-box}
.ix-h{display:flex;justify-content:space-between;align-items:baseline;gap:7px;padding:14px clamp(10px,7cqi,16px) 0}
.ix-h b{font-size:clamp(13px,8.2cqi,15.5px);font-weight:620;color:var(--ink);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ix-h span{font-size:clamp(11.5px,7cqi,12.5px);color:var(--mute);flex:none}
.ix-s{flex:1 1 0;min-height:0;width:100%;display:block;margin-top:6px}
.ix-f{display:flex;align-items:baseline;justify-content:space-between;flex-wrap:wrap;gap:4px 8px;
 padding:9px clamp(10px,7cqi,16px) 13px;font-variant-numeric:tabular-nums}
.ix-v{font-size:clamp(18px,14.2cqi,34px);font-weight:660;font-stretch:106%;letter-spacing:-.035em;line-height:1;color:var(--ink)}
.ix-c{font-size:clamp(12.5px,7cqi,15px);font-weight:640;line-height:1}
.idx.ix.on{border-color:color-mix(in srgb,var(--acc) 60%,var(--border))!important}
.idx.ix:hover{border-color:var(--hair2)!important}
.ix.ix-sm{height:154px}.ix-sm .ix-h{padding-top:11px}.ix-sm .ix-h b{font-size:clamp(12.5px,9cqi,13.5px)}
.ix-sm .ix-f{padding-top:7px;padding-bottom:11px}.ix-sm .ix-v{font-size:clamp(17px,13.6cqi,24px)}.ix-sm .ix-c{font-size:12.5px}
.ix-l{stroke-dasharray:1;animation:phdraw 1.3s .15s cubic-bezier(.5,0,.1,1) both}

/* Kurszeilen in den Karten-Köpfen: größer und ruhiger */
.grade{container-type:inline-size;gap:clamp(11px,5cqi,16px);margin:8px 0 4px}
.gletter{width:clamp(56px,28cqi,76px);height:clamp(56px,28cqi,76px);border-radius:14px;font-size:clamp(33px,17cqi,46px);font-weight:760;font-stretch:112%}
.gact{overflow-wrap:normal;font-size:clamp(16.5px,8.6cqi,23px);font-weight:670;font-stretch:108%}
.gsc{font-size:13px}.grow{padding:6px 0}.grow .gn{font-size:13px;width:auto;flex:1 1 92px;min-width:0}.grow .gb{flex:1.1 1 48px}.grow .gv{font-size:13px;color:var(--ink2)}
.gb i,.gscale i{transition:width .5s var(--out),left .5s var(--out)}
.stApp .gtext{font-size:14px;line-height:1.62}
.planrow{padding:9px 0;font-size:13.5px}.planrow .v{font-size:14.5px}
.stat-row{font-size:14px}.vrow{font-size:13.5px}
.demo-eq{white-space:nowrap;font-size:clamp(24px,1.9vw,36px);font-weight:700;font-stretch:108%;letter-spacing:-.035em;line-height:1.05}
.demo-kv{font-size:13.5px}
.ltq-kick{letter-spacing:0;text-transform:none;font-size:14px;font-weight:600}
.ltq-txt,.lt-quote>div:first-child,.vq-in .vq-t{font-family:var(--serif);font-style:italic;font-size:21px;line-height:1.36;color:var(--ink)}
.ltq-box.big .ltq-txt,.ltq-box.up .ltq-txt{font-size:26px;line-height:1.32}
.vq-in .vq-t{font-size:17px}
.ltq-tags span{letter-spacing:0;text-transform:none;font-size:12.5px;font-weight:600}
.vname{font-family:var(--serif);font-weight:640;letter-spacing:-.015em;font-variation-settings:"opsz" 24}
.stApp .sb-name{font-variation-settings:"opsz" 24;font-family:var(--serif);font-weight:640;font-size:clamp(40px,4.6vw,68px)}
.stApp .sb-price{font-size:46px;font-weight:680;font-stretch:106%;letter-spacing:-.04em}.stApp .sb-stat{font-weight:660}
.vhero{background:radial-gradient(120% 130% at 0% 100%,color-mix(in srgb,var(--bc) 16%,transparent),transparent 62%),var(--panel2);
 border:1px solid var(--border);justify-content:flex-end}
.vsub{letter-spacing:0;text-transform:none;font-size:14px;font-weight:540}
.vsub b{font-family:var(--sans);letter-spacing:0}

/* ---------- Fear & Greed ---------- */
.fgx-m{display:grid;grid-template-columns:minmax(150px,auto) minmax(0,1fr);gap:18px 44px;align-items:end;margin:14px 0 6px}
.fgx-n{display:flex;flex-direction:column;gap:6px;padding-bottom:2px}
.fgx-n b{font-size:clamp(92px,11vw,168px);line-height:.78;font-weight:760;font-stretch:112%;letter-spacing:-.06em;color:var(--ink);
 font-variant-numeric:tabular-nums}
.fgx-n span{margin-top:14px;font-size:24px;font-weight:670;font-stretch:108%;letter-spacing:-.015em;color:var(--zc)}
.fgx-comb{display:flex;align-items:flex-end;gap:clamp(1px,.24vw,4px);height:clamp(130px,14vw,200px)}
.fgx-comb i{flex:1 1 0;min-width:1px;height:var(--h);border-radius:2px 2px 0 0;transform-origin:50% 100%;
 animation:fgup .7s var(--d) var(--out) both}
.fgx-mks{position:relative;height:calc(8px + var(--rows) * 19px);margin-top:4px;border-top:1px solid var(--hair2)}
.fgx-mk{position:absolute;top:calc(6px + var(--lv) * 19px);transform:translateX(-50%);font-size:12px;line-height:17px;color:var(--ink2);
 white-space:nowrap}
.fgx-mk::before{content:"";position:absolute;left:50%;top:calc(-6px - var(--lv) * 19px);width:1px;height:calc(5px + var(--lv) * 19px);
 background:var(--hair2)}
.fgx-mk.l{transform:none}.fgx-mk.l::before{left:0}.fgx-mk.r{transform:translateX(-100%)}.fgx-mk.r::before{left:100%}
.fgx-z{display:flex;gap:3px;margin-top:6px}
.fgx-z span{min-width:0;padding-top:7px;border-top:3px solid color-mix(in srgb,var(--zc) 32%,transparent);font-size:12.5px;color:var(--mute);
 white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.fgx-z span.on{border-top-color:var(--zc);color:var(--ink);font-weight:640}
.fgx-hh{margin:20px 0 9px;font-size:19px;font-weight:670;font-stretch:110%;letter-spacing:-.012em;color:var(--ink)}
.fgx-h{display:grid;grid-template-columns:repeat(auto-fit,minmax(max(136px,calc((100% - (var(--k) - 1) * 10px) / var(--k))),1fr));gap:10px}
.fgx-h .tile{min-height:122px}.fgx-h .tile>.v{font-size:clamp(34px,22cqi,54px)!important;font-stretch:108%}
.st-key-lt_short .kpigrid{grid-template-columns:repeat(3,minmax(0,1fr))}
.st-key-lt_short{container-type:inline-size}
@container (max-width:410px){.st-key-lt_short .kpigrid{grid-template-columns:repeat(2,minmax(0,1fr))}}
.fgx-q{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:12px;margin-top:2px}
.fgx-q .lt-quote,.lt-quote{margin-top:0!important;padding:16px 18px!important;justify-content:flex-end;gap:8px;min-height:104px;
 background:var(--panel2)!important;border-left:0!important;border-radius:12px!important;box-shadow:inset 0 2px 0 -1px var(--gold)}
@keyframes fgup{from{transform:scaleY(0)}to{transform:scaleY(1)}}
@media (max-width:820px){.fgx-m{grid-template-columns:1fr}.fgx-n b{font-size:104px}.fgx-z span:not(.on){font-size:11px}}

/* ---------- Bedienelemente ---------- */
.stApp :is([data-testid="stTextInputRootElement"],[data-testid="stNumberInputContainer"]){min-height:44px;border-radius:12px!important}
.stApp :is([data-testid="stBaseButton-secondary"],[data-testid="stPopoverButton"],[data-testid="stPopover"] button){background:var(--panel2);border:1px solid var(--border)!important;
 border-radius:12px!important;min-height:44px;font-weight:580}
.stApp :is([data-testid="stBaseButton-secondary"],[data-testid="stPopoverButton"],[data-testid="stPopover"] button):hover{
 border-color:color-mix(in srgb,var(--acc) 70%,var(--border))!important;box-shadow:0 0 24px -6px color-mix(in srgb,var(--acc) 55%,transparent)!important}
.stApp [data-testid="stBaseButton-primary"]{position:relative;min-height:46px;border-radius:12px!important;border:0!important;
 background:var(--acc)!important;color:#0A0B0D!important;font-weight:680!important;font-stretch:106%;
 box-shadow:0 10px 34px -12px color-mix(in srgb,var(--acc) 75%,transparent)!important;transition:box-shadow .25s ease,transform .25s var(--out)!important}
.stApp [data-testid="stBaseButton-primary"] p{font-weight:680;color:inherit}
.stApp [data-testid="stBaseButton-primary"]::before{content:"";position:absolute;inset:-2px;border-radius:14px;padding:2px;pointer-events:none;
 background:conic-gradient(from var(--pa),transparent 0 70%,color-mix(in srgb,var(--acc) 40%,#FFFFFF) 88%,transparent 100%);
 -webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;
 mask:linear-gradient(#000 0 0) content-box exclude,linear-gradient(#000 0 0)}
.stApp [data-testid="stBaseButton-primary"]:hover{filter:none;box-shadow:0 12px 44px -8px var(--acc)!important}
.stApp [data-testid="stBaseButton-primary"]:active{transform:scale(.975)}
.stApp :is(button[data-variant],[data-testid^="stBaseButton-segmented_control"],[data-testid^="stBaseButton-pills"]){min-height:38px;
 background:transparent;border-color:var(--border);color:var(--ink2);font-weight:560;transition:color .2s ease,background-color .2s ease}
.stApp button[data-variant]:hover{color:var(--ink);background:var(--panel2)}
.stApp :is(button[data-variant][aria-checked="true"],button[data-variant][aria-pressed="true"],
 [data-testid="stBaseButton-segmented_controlActive"],[data-testid="stBaseButton-pillsActive"]){background:#ECEEF1!important;
 border-color:#ECEEF1!important;color:#0A0B0D!important;font-weight:640}
.stApp :is(button[data-variant][aria-checked="true"],button[data-variant][aria-pressed="true"],
 [data-testid="stBaseButton-segmented_controlActive"],[data-testid="stBaseButton-pillsActive"]) :is(p,span){color:#0A0B0D!important}
.stApp :is(button,a,input,[tabindex]):focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.crit,.stApp .sb-chip{border-radius:10px;font-size:13px;font-weight:600;padding:7px 12px;background:var(--panel2);border-color:var(--border)}
[data-testid="stMarkdownContainer"] a.crit{color:var(--ink2)}
.chip{font-size:12px;background:var(--panel2);border:1px solid var(--border)}
[data-testid="stExpander"] details{border-radius:12px!important;border-color:var(--border)!important;background:transparent}
[data-testid="stExpander"] summary{font-weight:560}
a.lnk,.sr-act{color:var(--ink);text-decoration:underline;text-decoration-color:color-mix(in srgb,var(--acc) 60%,transparent);
 text-underline-offset:3px;text-decoration-thickness:1.5px}
a.lnk:hover,.sr-act:hover{color:var(--acc)}
.srcchip{font-weight:600;font-size:12px}

/* Telefon: Karten untereinander, kleine Karten zu zweit (vorher quetschten sich zwei Spalten auf 390 px) */
@media (max-width:640px){
 [data-testid="stMain"] [data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"] :is([data-pcard],.sb-card,.feat,.vright)){flex-wrap:wrap}
 [data-testid="stMain"] [data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"] :is([data-pcard],.sb-card,.feat,.vright))>
  [data-testid="stColumn"]{flex:1 1 100%!important;width:100%!important;min-width:100%!important}
 [data-testid="stMain"] [data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"] :is(.idx,.kpi)){flex-wrap:wrap}
 [data-testid="stMain"] [data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"] :is(.idx,.kpi))>[data-testid="stColumn"]{
  flex:1 1 calc(50% - 8px)!important;width:auto!important;min-width:calc(50% - 8px)!important}
 .idx.ix{height:158px}.demo-tiles .tile{min-height:104px}}

/* ---------- Seitenmenü ---------- */
section[data-testid="stSidebar"]{background:var(--bgx,#000000)!important;border-right:1px solid var(--hair)}
.stApp [data-testid="stSidebarUserContent"]{padding:0 12px 18px}
a.side-brand{font-stretch:118%;font-weight:780;font-size:24px;letter-spacing:-.035em;gap:11px;border-bottom:0;padding-bottom:10px}
.plogo-r{stroke-dasharray:18 82;stroke-dashoffset:18;animation:plogo 2.6s linear infinite}
@keyframes plogo{0%{stroke-dashoffset:18}60%,100%{stroke-dashoffset:-100}}
.side-grp{font-size:12.5px;letter-spacing:0;color:var(--mute);margin:18px 10px 6px}
.navbar.side{gap:1px}
.navbar.side a{position:relative;padding:10px 12px;border-radius:10px;font-size:15px;font-weight:540;color:var(--ink2);border:0}
.navbar.side a:hover{background:var(--panel2);color:var(--ink)}
.navbar.side a.active{background:var(--panel2);box-shadow:none;color:var(--ink);font-weight:660}
.navbar.side a::before{content:"";position:absolute;left:0;top:50%;width:3px;height:20px;margin-top:-10px;border-radius:3px;background:var(--acc);
 transform:scaleY(0);transition:transform .45s var(--out)}
.navbar.side a.active::before{transform:scaleY(1);box-shadow:0 0 16px 1px var(--acc)}
a.side-card,div.side-card,.stApp .ai-card{border:1px solid var(--border);border-radius:14px;background:var(--panel);padding:13px 14px}
a.side-card{min-height:112px}a.side-card:hover{border-color:var(--hair2)}
.stApp .side-card .sc-k,.side-card .sc-sub,.side-card .sc-b{font-size:12.5px}
a.side-card b{margin-top:auto;font-size:25px;font-weight:680;letter-spacing:-.035em;line-height:1.05}
div.side-card b{font-size:18px;font-weight:660;letter-spacing:-.02em}
.stApp .ai-card{padding-bottom:12px;margin-bottom:10px}
.stApp .ai-card b{font-size:15px;font-weight:660}.stApp .ai-card span{font-size:12.5px}

/* ---------- Tabellen und Listen ---------- */
.ptab th,.jt th,table.pos th,.an-tab th,.opp-head,.boxlbl,.an-h>span:first-child{letter-spacing:0;text-transform:none;font-size:12.5px;font-weight:560;
 color:var(--mute)}
.ptab td,.jt td,table.pos td{font-size:13.5px;font-weight:540}
.nw b{font-size:15px;font-weight:600;line-height:1.36}
.feat .ftitle{font-size:clamp(20px,2vw,28px);font-weight:680;font-stretch:106%;letter-spacing:-.018em;line-height:1.16}
.feat.sm .ftitle{font-size:18px}
.topk{letter-spacing:0;text-transform:none;font-size:12px;background:var(--acc)}
.stApp :is(h1,h2,h3,h4){font-family:var(--sans)}
.pfoot:not(.pfoot-entry) h4{letter-spacing:0;text-transform:none;font-size:14px;font-weight:640}
.strat-pick-l,.ck-grp,.sltp-lbl,.mng-s,.cb-st,.ipw-s,.eslot-h,.earn-k,.stApp .sb-eyb{letter-spacing:0;text-transform:none;font-size:12.5px}

/* ---------- Sauberer Start: nichts zuckt, neue Inhalte blenden nur ein ---------- */
[data-stale="true"],.stale-element{opacity:1!important}
@media (prefers-reduced-motion:no-preference){
 .stApp [data-testid="stBaseButton-primary"]::before{animation:pbeam 5s linear infinite}
 [data-testid="stHorizontalBlock"]{animation:none}}
@keyframes pbeam{to{--pa:360deg}}
@media (prefers-reduced-motion:reduce){
 .ph-s path,.ix-l,.tape-in,.plogo-r,.fgx-comb i{animation:none!important}.ph-s .ph-l,.ix-l{stroke-dasharray:none}.ph-s .ph-r{opacity:0}
 .tape{overflow-x:auto}}

/* ---------- Einstieg: Anmeldung und Ladebild (Karte, Hintergrund und Größe bleiben, nur die Schrift ist präsenter) ---------- */
.stApp .entry-head{gap:8px}
.stApp div.entry-head h1{font-family:var(--sans);font-size:40px;font-stretch:120%;font-weight:800;letter-spacing:-.045em;
 text-transform:none;padding:0 0 3px;margin:-3px 0 -5px}
.stApp .entry-head p{font-family:var(--sans);font-size:15px}
.stApp .p-load{background:#000000;gap:34px;font-family:var(--sans)}
.stApp .p-load h1{font-family:var(--sans);font-size:clamp(68px,10vw,136px);font-stretch:120%;font-weight:800;letter-spacing:-.05em;
 text-transform:none;line-height:.9}
.stApp .p-load p{letter-spacing:0!important;text-transform:none!important;font-size:15px!important}
.stApp .p-load .ring{display:none}
@media (prefers-reduced-motion:no-preference){
 .stApp div.entry-head h1{animation:ehin 1.1s var(--out) both,ewm 7s 1.1s ease-in-out infinite}
 .stApp .p-load h1{animation:ehin 1.2s var(--out) both}}
@keyframes ehin{from{font-stretch:62%;font-weight:200;opacity:0}to{opacity:1}}
</style>""".replace("%FONTS%", FONT_CSS).replace("%SANS%", SANS).replace("%SERIF%", SERIF)
