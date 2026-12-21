"""
========================================================================
 PULSE — PİYASA PANELİ  (app.py)  —  v3
========================================================================
Bu sürüm şu dosyalardan oluşur ve hepsi birlikte yüklenmelidir:
    app.py       → arayüz
    mock_data.py → veri (gerçek veri öncelikli, etiketli mock fallback)
    engine.py    → indikatörler, filtre motoru, tarayıcı, backtest
    chart.py     → grafik bileşeni (pulse_chart/index.html)
    backend.py   → kalıcı depo (GitHub), e-posta, push bildirimleri, arka plan izleyici

Bölümler: Piyasalar · Long Term · Short Term · Backtest · Forex & Haberler

Gezinme: zengin satırlar/kartlar query-param linkleriyle tıklanır
(?sec=..&sym=..). Link tıklaması sayfayı yeniden yüklediği için kullanıcı
verisi (izleme listesi, filtre, backtest ayarları, işlem günlüğü) URL'deki
`sid` anahtarıyla sunucu tarafında saklanır ve geri yüklenir.
========================================================================
"""

import base64
import copy
import hashlib
import hmac
import html
import inspect
import json
import math
import os
import re
import secrets
import time
import unicodedata
from urllib.parse import urlencode

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components
from plotly.subplots import make_subplots

st.set_page_config(page_title="Pulse — Market Dashboard", layout="wide", initial_sidebar_state="expanded")

APP_VERSION = "5.67"
import mock_data as md  # noqa: E402

_missing = []
try:
    import engine as en  # noqa: E402
except ModuleNotFoundError:
    en = None
    _missing.append("engine.py")
try:
    import chart as ch  # noqa: E402
except ModuleNotFoundError:
    ch = None
    _missing.append("chart.py")
try:
    import backend as bk  # noqa: E402
except ModuleNotFoundError:
    bk = None
    _missing.append("backend.py")
try:
    import macro as mc  # noqa: E402   (v5.9 — Global Macro; yoksa yalnızca o bölüm uyarı gösterir)
except ModuleNotFoundError:
    mc = None
try:
    import econ as ec  # noqa: E402   (v5.21 — Macro & Economic Data; yoksa yalnızca o bölüm uyarı gösterir)
except Exception:
    ec = None
try:
    import ai_help as ai  # noqa: E402   (v5.59 — Pulse AI asistanı; yoksa sol menüde düğme görünmez)
except Exception:
    ai = None
if _missing:
    st.error("**" + ", ".join(_missing) + " not found.** This version consists of these files: `app.py`, "
             "`mock_data.py`, `engine.py`, `chart.py`, `backend.py` and `pulse_chart/index.html`. Upload the missing files "
             "to the same folder as app.py on GitHub and click **Reboot app** in Streamlit.")
    st.stop()

def _mod_versions():
    return {"app.py": APP_VERSION, "mock_data.py": getattr(md, "DATA_VERSION", "old"),
            "engine.py": getattr(en, "ENGINE_VERSION", "old"), "chart.py": getattr(ch, "CHART_VERSION", "old"),
            "backend.py": getattr(bk, "BACKEND_VERSION", "old")}


@st.cache_resource(show_spinner=False)
def _reload_lock():
    import threading
    return threading.Lock()


def _stale_opt():
    """v5.21: macro / econ (optional, eigene Hintergrund-Threads; Zustand über globals().get → reload-sicher)."""
    return [m for m, k in ((mc, "MACRO_VERSION"), (ec, "ECON_VERSION"), (ai, "AI_VERSION"))
            if m is not None and getattr(m, k, "") != APP_VERSION]


_vers = _mod_versions()
if set(_vers.values()) != {APP_VERSION} or _stale_opt():
    # v5.19: Nach einem GitHub-Update lädt Streamlit nur app.py neu — die übrigen Module stecken noch alt im
    #   Speicher. Statt „Reboot app“ zu verlangen, lädt die App sie hier selbst neu (einmal pro Server, mit Sperre).
    #   backend behält dabei Datenspeicher, Monitor und Aufträge (siehe backend: globals().get); vorher wird gesichert.
    #   v5.21: auch macro und econ (Reihenfolge: macro vor econ, econ nutzt macro).
    import importlib
    with _reload_lock():
        try:
            if set(_mod_versions().values()) != {APP_VERSION} or _stale_opt():
                if bk is not None and hasattr(bk, "kv_flush"):
                    try:
                        bk.kv_flush()
                    except Exception:
                        pass
                for _m, _vk in ((md, "DATA_VERSION"), (en, "ENGINE_VERSION"), (ch, "CHART_VERSION"),
                                (bk, "BACKEND_VERSION"), (mc, "MACRO_VERSION"), (ec, "ECON_VERSION"),
                                (ai, "AI_VERSION")):     # v5.59: ai_help (Zustand über globals().get)
                    if _m is not None and getattr(_m, _vk, "") != APP_VERSION:
                        importlib.reload(_m)
        except Exception:
            pass
    _vers = _mod_versions()
if set(_vers.values()) != {APP_VERSION}:
    st.error("**File versions do not match** — " +
             " · ".join(f"{k} v{v}" for k, v in _vers.items()) +
             ". Upload the latest version of all of them to GitHub and click **Reboot app**.")
    st.stop()
_uiv = ch.frontend_version()
if _uiv is not None and _uiv != getattr(ch, "UI_VERSION", _uiv):
    st.warning(f"**pulse_chart/index.html is outdated** (v{_uiv}, this release needs v{ch.UI_VERSION}). The chart "
               "keeps working, but the clean chart header, pattern lines, order blocks and volume markers come "
               "from the new file — upload `pulse_chart/index.html` to GitHub and click **Reboot app**.")


# ======================================================================
# Ayarlar (Streamlit Secrets / ortam değişkenleri) → backend + veri katmanı
# ======================================================================
def _sec(name):
    """Secrets'taki bir anahtar ya da bölüm (yoksa None). Secrets dosyası hiç yoksa da hata vermez."""
    try:
        sec = st.secrets
        v = sec.get(name) if hasattr(sec, "get") else None
    except Exception:
        return None
    try:
        return dict(v) if hasattr(v, "keys") else v
    except Exception:
        return None


def _boot_config():
    env = os.environ.get
    store = dict(_sec("pulse_store") or {})
    store.setdefault("repo", env("PULSE_STORE_REPO"))
    store.setdefault("token", env("PULSE_STORE_TOKEN"))
    mail = dict(_sec("pulse_mail") or {})
    mail.setdefault("user", env("PULSE_MAIL_USER"))
    mail.setdefault("app_password", env("PULSE_MAIL_APP_PASSWORD"))
    push = dict(_sec("pulse_push") or {})
    url = _sec("PULSE_URL") or (_sec("pulse_app") or {}).get("url") or env("PULSE_URL") or ""
    if not url:                      # adres verilmediyse tarayıcının geldiği adresten
        try:
            host = (st.context.headers or {}).get("Host") or ""
            if host and not host.startswith(("localhost", "127.", "0.0.0.0")):
                url = "https://" + host
        except Exception:
            url = ""
    bk.configure({"store": store, "mail": mail, "push": push, "app_url": url})
    uw = _sec("UNUSUAL_WHALES_TOKEN") or _sec("UW_TOKEN") or (_sec("unusual_whales") or {}).get("token")
    for k, v in (("FINNHUB_API_KEY", _sec("FINNHUB_API_KEY")), ("UNUSUAL_WHALES_TOKEN", uw),
                 ("X_BEARER_TOKEN", _sec("X_BEARER_TOKEN") or _sec("TWITTER_BEARER_TOKEN")),
                 ("REDDIT_CLIENT_ID", _sec("REDDIT_CLIENT_ID")), ("REDDIT_CLIENT_SECRET", _sec("REDDIT_CLIENT_SECRET")),
                 # v4.2: haber tarayıcısı ve X için web araması (isteğe bağlı, ücretsiz katmanlar yeterli)
                 ("ALPHAVANTAGE_API_KEY", _sec("ALPHAVANTAGE_API_KEY")), ("BRAVE_SEARCH_KEY", _sec("BRAVE_SEARCH_KEY")),
                 # v5.28: SEC EDGAR beyan edilmiş User-Agent ("Ad iletişim@alan") — sahibin kendi secret'ı, loglanmaz
                 ("SEC_USER_AGENT", _sec("SEC_USER_AGENT")),
                 # v5.59: Pulse AI — ücretsiz anahtarlar (Gemini → Groq → OpenRouter), loglanmaz
                 ("GEMINI_API_KEY", _sec("GEMINI_API_KEY")), ("GROQ_API_KEY", _sec("GROQ_API_KEY")),
                 ("OPENROUTER_API_KEY", _sec("OPENROUTER_API_KEY")), ("GEMINI_MODEL", _sec("GEMINI_MODEL")),
                 ("GROQ_MODEL", _sec("GROQ_MODEL")), ("OPENROUTER_MODEL", _sec("OPENROUTER_MODEL")),
                 # v5.67: Stock Brief — X über xAI Grok (x_search), sahibin kendi anahtarı, loglanmaz
                 ("XAI_API_KEY", _sec("XAI_API_KEY")), ("XAI_MODEL", _sec("XAI_MODEL")),
                 ("XAI_DAILY_MAX", _sec("XAI_DAILY_MAX"))):
        if v and not os.environ.get(k):
            os.environ[k] = str(v)


_boot_config()


@st.cache_resource(show_spinner=False)
def _monitor_boot():
    """Arka plan izleyicisi sunucu başına bir kez başlar (fiyat alarmı, bilanço, takvim bildirimleri)."""
    return bk.start_monitor(md)


_monitor_boot()

# ======================================================================
# Tasarım sabitleri
# ======================================================================
BG, PANEL, PANEL2, BORDER, LINE = "#0A0B0D", "#111317", "#0C0D10", "#22262D", "#1C1F25"
TXT, MUT, SOFT, DIM = "#ECEEF1", "#8D96A5", "#C4CAD4", "#A3ABB8"
UP, DOWN, NEU, WARN, ACCENT, VIOLET = "#34D399", "#F87171", "#C4CAD4", "#F5B544", "#5B8CFF", "#C4B5FD"
UP_BG, DOWN_BG, NEU_BG = "rgba(52,211,153,.12)", "rgba(248,113,113,.12)", "rgba(141,150,165,.14)"
WARN_BG, ACC_BG = "rgba(245,181,68,.13)", "rgba(91,140,255,.14)"
SETUP_STYLE = {"Pullback": ("#9DB8FF", "rgba(91,140,255,.14)"), "Breakout": ("#6EE7B7", "rgba(52,211,153,.12)"),
               "Support bounce": ("#FCD34D", "rgba(245,181,68,.13)"), "Momentum": ("#D8B4FE", "rgba(167,139,250,.14)")}
TONE = {"good": (UP, "#0F1A15", "#1F4D3A", "#0A0B0D"), "warn": (WARN, "#1A160E", "#4D3D1F", "#0A0B0D"),
        "bad": (DOWN, "#1A0F10", "#4D1F24", "#ECEEF1")}

SECTIONS = ["Markets", "Stock Brief", "Valuation", "Long Term", "Short Term", "Demo", "Backtest", "Forex & News"]
# v4.3: sol yan menü — gruplar ve simgeler (v5.67: Stock Brief = „Search a stock“)
NAV_GROUPS = [("Main Menu", ["Markets", "Stock Brief", "Valuation", "Long Term"]),
              ("Trading", ["Short Term", "Demo", "Backtest"]),
              ("Other", ["Forex & News"])]
_IC = ('<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
       'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">%s</svg>')
NAV_ICON = {
    "Markets": _IC % '<path d="M3 3v18h18"/><path d="M7 15l4-5 3 3 5-7"/>',
    "Stock Brief": _IC % '<circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5L21 21"/><path d="M7.5 12l2-2.5 1.8 1.6 2.2-3"/>',
    "Valuation": _IC % '<path d="M12 3v18"/><path d="M5 7h14"/><path d="M5 7l-3 7a3.5 3.5 0 0 0 6 0z"/>'
                       '<path d="M19 7l-3 7a3.5 3.5 0 0 0 6 0z"/>',
    "Long Term": _IC % '<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
    "Short Term": _IC % '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
    "Demo": _IC % '<rect x="3" y="6" width="18" height="13" rx="3"/><path d="M3 10h18"/><path d="M16 15h2"/>',
    "Backtest": _IC % '<path d="M9 3h6"/><path d="M10 3v6l-5 9a2 2 0 0 0 2 3h10a2 2 0 0 0 2-3l-5-9V3"/>'
                      '<path d="M7.5 15h9"/>',
    "Forex & News": _IC % '<circle cx="12" cy="12" r="9"/><path d="M3 12h18"/>'
                          '<path d="M12 3a14 14 0 0 1 0 18a14 14 0 0 1 0-18"/>',
}
# Mum aralıkları tek yerde tanımlı: chart.py (küçükten büyüğe sıralı)
TF_LIST = ch.INTERVAL_ORDER
TF_DEF = ch.DEFAULT_INTERVAL
LB_LIST = ch.LOOKBACK_ORDER
LB_DEF = ch.DEFAULT_LOOKBACK
TF_NAME = {k: v["name"] for k, v in ch.INTERVALS.items()}
TF_LABEL = {k: v["short"] for k, v in ch.INTERVALS.items()}
TF_ADJ = {k: v.get("adj", v["name"].lower()) for k, v in ch.INTERVALS.items()}
MONTHS_TR = ["January", "February", "March", "April", "May", "June", "July", "August",
             "September", "October", "November", "December"]
CUR = {"USD": "$", "TRY": "₺", "EUR": "€", "GBP": "£", "JPY": "¥"}
CHART_CFG = {"displayModeBar": True, "displaylogo": False, "modeBarButtonsToRemove": ["select2d", "lasso2d"]}
LOGO_SVG = ('<svg width="30" height="30" viewBox="0 0 30 30" aria-hidden="true"><rect width="30" height="30" '
            'rx="9" fill="#5B8CFF"></rect><path d="M7 18.5l5-5.5 4 4 7-8" fill="none" stroke="#0A0B0D" '
            'stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"></path></svg>')

# ======================================================================
# Streamlit sürüm uyumluluğu (use_container_width → width="stretch")
# ======================================================================
_WK = {}


def _wkw(fn):
    name = getattr(fn, "__qualname__", None) or getattr(fn, "__name__", str(id(fn)))
    if name not in _WK:
        try:
            ps = inspect.signature(fn).parameters
            p = ps.get("width")
            _WK[name] = p is not None and (isinstance(p.default, str) or "use_container_width" not in ps)
        except (TypeError, ValueError):
            _WK[name] = False
    return {"width": "stretch"} if _WK[name] else {"use_container_width": True}


def _light_fig(fig):
    try:
        fig.update_layout(template="plotly_white", font=dict(color="#2E3440"),
                          hoverlabel=dict(bgcolor="#FFFFFF", bordercolor="#D9DDE3", font=dict(color="#14171C")))
        fig.update_xaxes(gridcolor="#E9ECF0", zerolinecolor="#D5D9E0", linecolor="#D5D9E0")
        fig.update_yaxes(gridcolor="#E9ECF0", zerolinecolor="#D5D9E0", linecolor="#D5D9E0")
    except Exception:
        pass
    return fig


_HAS_SELECT = "on_select" in str(inspect.signature(st.plotly_chart))


def _time_x(fig):
    """v5.35: Hat das Diagramm eine Zeitachse? (Datum / Timestamp / 'YYYY-MM…'-Text als x)"""
    import datetime as _dtm
    for tr_ in fig.data:
        x = getattr(tr_, "x", None)
        try:
            if x is None or len(x) < 6:
                continue
            v = x[0]
        except TypeError:
            continue
        if isinstance(v, (pd.Timestamp, _dtm.date, np.datetime64)):
            return True
        if isinstance(v, str) and len(v) >= 7 and v[:4].isdigit() and v[4] == "-":
            return True
    return False


def _smooth_pan(fig, select=False):
    """v5.35 (Owner): kein Springen mehr beim Ziehen. Plotly-Standard war Box-Zoom — auf dem iPad zoomte jeder
    Wisch auf ein Rechteck und die Achsen sprangen. Zeitreihen: waagerecht verschieben (dragmode „pan“), Y-Achse fest
    (kein hartes Auto-Rescaling beim Verschieben); Doppeltipp setzt zurück. Andere Diagramme: kein Zoom-Sprung
    (Achsen fest; anklickbare Diagramme behalten ihren dragmode, damit die Punktauswahl unverändert funktioniert)."""
    try:
        if _time_x(fig):
            if fig.layout.dragmode in (None, "zoom"):
                fig.update_layout(dragmode="pan")
            fig.update_yaxes(fixedrange=True)
        else:
            if not select and fig.layout.dragmode in (None, "zoom"):
                fig.update_layout(dragmode=False)
            fig.update_xaxes(fixedrange=True)
            fig.update_yaxes(fixedrange=True)
    except Exception:
        pass
    return fig


def _no_overlap(fig):
    """v5.66 (Besitzer: auf Valuation darf sich keine Schrift überlagern oder berühren) — für alle Charts mit Key
    „v_…“: Balken-Beschriftungen „outside“ bekommen Platz nach oben / unten, werden nicht abgeschnitten und bei zu
    wenig Platz ausgeblendet statt überlagert; eine waagerechte Legende über dem Plot wandert unter den Plot;
    Beschriftungen (Annotationen) bekommen einen Hintergrund, damit Linien sie nicht berühren."""
    try:
        lay = fig.layout
        bars = [t for t in fig.data if getattr(t, "type", "") == "bar" and getattr(t, "textposition", None) == "outside"
                and t.text is not None and getattr(t, "orientation", None) != "h"]
        if bars:
            fig.update_traces(cliponaxis=False, textfont_size=10, selector=dict(type="bar"))
            fig.update_layout(uniformtext=dict(minsize=8, mode="hide"))
            if lay.yaxis.range is None:
                ys = []
                for t in fig.data:
                    if getattr(t, "type", "") == "bar" and getattr(t, "yaxis", None) in (None, "y") and t.y is not None:
                        ys += [float(v) for v in t.y if v is not None and en._ok(v)]
                if ys:
                    hi, lo = max(ys + [0.0]), min(ys + [0.0])
                    span = (hi - lo) or abs(hi) or 1.0
                    fig.update_layout(yaxis=dict(range=[lo - (0.16 * span if lo < 0 else 0.0), hi + 0.18 * span]))
        lg = lay.legend
        shown = [t for t in fig.data if t.showlegend is not False and t.name]
        if lay.showlegend is not False and len(shown) >= 2 and (lg.orientation == "h") and \
                (lg.y is None or lg.y >= 0.98):
            mb = (lay.margin.b if lay.margin and lay.margin.b is not None else 30)
            fig.update_layout(legend=dict(y=-0.14, yanchor="top", x=0, xanchor="left"), margin=dict(b=mb + 34))
        bg = "rgba(255,255,255,.85)" if LIGHT else "rgba(10,11,13,.82)"
        for a in (lay.annotations or ()):
            if a.bgcolor is None:
                a.bgcolor = bg
    except Exception:
        pass
    return fig


def plot(fig, config=None, key=None, select=False):
    """Plotly grafiği. select=True: tıklanan noktayı döndürür (Streamlit ≥ 1.35)."""
    if LIGHT:
        fig = _light_fig(fig)
    if key and str(key).startswith("v_"):
        fig = _no_overlap(fig)
    fig = _smooth_pan(fig, select)
    kw = {}
    if select and _HAS_SELECT:
        kw = {"on_select": "rerun", "selection_mode": "points"}
    cfg = config if config is not None else {"displayModeBar": False, "doubleClick": "reset", "scrollZoom": False}
    ev = st.plotly_chart(fig, config=cfg, key=key, **_wkw(st.plotly_chart), **kw)
    return ev if select else None


def picked_x(ev, key):
    """Grafikte yeni tıklanan noktanın x değeri (aynı seçim tekrar gelirse None)."""
    try:
        pts = (ev or {}).get("selection", {}).get("points") or []
    except AttributeError:
        try:
            pts = ev.selection.points
        except Exception:
            pts = []
    x = str(pts[0].get("x")) if pts else None
    last = ss.get("_pick_" + key)
    ss["_pick_" + key] = x
    return x if (x and x != last) else None


def table(df, **kw):
    st.dataframe(df, hide_index=True, **_wkw(st.dataframe), **kw)


def button(label, key, primary=False, **kw):
    return st.button(label, key=key, type="primary" if primary else "secondary", **_wkw(st.button), **kw)


def toggle(label, key, help=None, on_change=None, args=None):
    """st.toggle eski Streamlit sürümlerinde yok — checkbox'a düşer."""
    fn = getattr(st, "toggle", None) or st.checkbox
    kw = {"on_change": on_change, "args": tuple(args or ())} if on_change else {}
    return fn(label, key=key, help=help, **kw)


LIGHT = False
# Beyaz tema: koyu paletteki her renk açık karşılığına çevrilir (HTML, CSS, Plotly, grafik bileşeni)
LMAP = {
    # zeminler
    "#0A0B0D": "#F4F5F7", "#0C0D10": "#F3F5F8", "#111317": "#FFFFFF", "#13161C": "#EEF1F5", "#141820": "#EDF0F5",
    "#151922": "#E8EEFB", "#16191E": "#EEF0F3", "#171A1F": "#EEF0F3", "#1A1D23": "#E9ECF0", "#1B2130": "#E3EAF8",
    "#15181D": "#F0F2F5", "#0F1A15": "#E8F7F0", "#1A160E": "#FBF4E6", "#1A0F10": "#FDECEC", "#0E0F12": "#F6F7F9",
    # kenarlar
    "#1C1F25": "#E6E8EC", "#22262D": "#E1E4EA", "#2A2F37": "#D9DDE3", "#3A404A": "#C5CAD2", "#4A515C": "#B4BAC4",
    "#1F4D3A": "#A7DCC4", "#4D3D1F": "#EBCF95", "#4D1F24": "#F0B4B8", "#2F3B52": "#BFCDEB",
    # metin
    "#ECEEF1": "#14171C", "#C4CAD4": "#2E3440", "#A3ABB8": "#4A5260", "#9AA4B2": "#56606E", "#8D96A5": "#5F6878",
    "#6B7383": "#6F7787", "#5A6372": "#7A8292", "#C3D4FF": "#1E4FD6", "#9DB8FF": "#2F5BD8",
    # vurgu renkleri (beyazda okunabilir tonlar)
    "#5B8CFF": "#3B6EF5", "#34D399": "#0B9466", "#F87171": "#DC2F3E", "#F5B544": "#B7791F", "#C4B5FD": "#7C5CDB",
    "#6EE7B7": "#10A37F", "#A3D977": "#5E9E2E", "#F08A6A": "#D9603B", "#FCD34D": "#B98A07", "#D8B4FE": "#8B5CF6",
}
_HEX6 = re.compile(r"#[0-9A-Fa-f]{6}\b")


def lmap(s):
    """Koyu paletteki hex renkleri beyaz tema karşılıklarıyla değiştirir."""
    return _HEX6.sub(lambda m: LMAP.get(m.group(0).upper(), m.group(0)), s) if LIGHT else s


def H(s):
    # Her zaman <div> ile başlat → Markdown bunu HTML bloğu olarak geçirir
    # (aksi halde metindeki $, *, _ karakterleri biçimlendirmeye dönüşebilir).
    head = s.lstrip()[:6]
    s = s if head.startswith(("<div", "<style")) else f"<div>{s}</div>"
    st.markdown(lmap(s), unsafe_allow_html=True)
    cap = st.session_state.get("_ai_cap")
    if cap is not None and not head.startswith("<style"):
        _ai_cap_add(cap, s)


# v5.60: Pulse AI liest mit — jeder Karten-Text der Seite (ohne CSS / Skript / SVG) landet in ss["_ai_seen"];
# _ai_screen() wählt daraus die Karten, die zur Frage passen.
_AI_STRIP = re.compile(r"<(style|script|svg)\b.*?</\1\s*>", re.S | re.I)
_AI_TAGS = re.compile(r"<[^>]+>")
_AI_WS = re.compile(r"\s+")


def _ai_cap_add(cap, s):
    try:
        if cap.get("n", 0) > 80000:
            return
        t = _AI_WS.sub(" ", html.unescape(_AI_TAGS.sub(" ", _AI_STRIP.sub(" ", s)))).strip()
        if len(t) >= 12:
            cap["parts"].append(t[:2500])
            cap["n"] = cap.get("n", 0) + len(t)
    except Exception:
        pass


# ======================================================================
# Kalıcı durum (link tıklamalarında kaybolmasın) + query param
# ======================================================================
ss = st.session_state


@st.cache_resource(show_spinner=False)
def _store():
    return {}


STORE = _store()
# v5.8 — uyumsuzluk ayarları: parametre → (widget soneki, varsayılan). Tahta "w_dv", backtest "bt_v" öneki kullanır.
DIV_W = {"prd": ("prd", 5), "src": ("src", 0), "kinds": ("kinds", 2), "min_n": ("min", 3), "maxpp": ("maxpp", 10),
         "maxbars": ("maxbars", 100), "inds": ("inds", list(en.DIV_IND_KEYS)), "trend": ("trend", False),
         "risk_atr": ("risk", 3.0), "tp1_r": ("tp1", 1.5), "tp2_r": ("tp2", 3.0), "rsi_n": ("rsi", 14),
         "macd_f": ("mf", 12), "macd_s": ("ms", 26), "macd_sig": ("msig", 9), "stoch_n": ("stn", 14),
         "stoch_sm": ("stsm", 3), "cci_n": ("cci", 10), "mom_n": ("mom", 10), "cmf_n": ("cmf", 21),
         "mfi_n": ("mfi", 14), "willr_n": ("wr", 14), "wt_n1": ("wt1", 10), "wt_n2": ("wt2", 21)}
V58_WIDGETS = ([f"w_dv_{s_}" for s_, _ in DIV_W.values()] + [f"bt_v_{s_}" for s_, _ in DIV_W.values()] +
               ["w_pl_uni", "w_pl_groups", "w_pl_custom", "w_pl_yrs", "w_pl_win", "w_pl_entry", "w_pl_exit",
                "w_pl_stop", "w_pl_days", "w_pl_comm", "w_pl_show", "w_pl_mint", "w_pl_sel",
                "w_ro_uni", "w_ro_custom", "w_ro_top", "w_ro_buf", "w_ro_w1", "w_ro_w3", "w_ro_w6", "w_ro_w12",
                "w_ro_yrs", "w_ro_comm", "w_ro_abs", "w_ro_mkt", "w_ro_skip", "w_ro_vol"])
# v5.9 — Global Macro: seçili gösterge sekmesi, G20 / dünya, en yüksek / en düşük (hesapta saklanır)
MC_TABS = ("gdp", "infl", "rate", "unemp", "debt", "prod")
V59_WIDGETS = ["w_mc_tab", "w_mc_scope", "w_mc_order"]
# v5.12 — Formular „New bot“: Strategie, Max. size of strategy, Richtung, Filter, Rotations-Anteil
V512_WIDGETS = ["bot_strat", "bot_alloc", "bot_aidir", "bot_c15", "bot_reg", "bot_ralloc"]
# v5.13 — Long Term: Symbol im Short-Interest-Modul
V513_WIDGETS = ["w_si_sym"]
# v5.14 — Marke: gespeicherte Pair-Lab-Werte einmal auf die neuen Standardwerte (|z| 2,5 · Fenster 120) gehoben
V514_WIDGETS = ["pl_v514"]
# Widget anahtarları (kullanıcı ayarları) — sayfa değişse de korunur
WIDGET_KEYS = ["flt_logic", "flt_min", "flt_name", "acct", "w_risk", "w_tf", "w_fxtf", "w_lb", "w_fxlb", "w_fxc",
               "w_calday",
               "w_aimode", "w_strat", "w_aiauto", "w_savedflt", "w_theme", "flt_import_txt",
               "w_calimp", "w_nc", "w_mov", "w_mov_ses", "w_mov_reg", "w_mov_cap", "w_mov_rv", "w_setup", "w_sort", "w_bttf", "bt_inst", "bt_custom", "bt_pick",
               "bt_yrs", "bt_ind1", "bt_p1", "bt_op1", "bt_v1", "bt_logic", "bt_c2on", "bt_src2", "bt_p2",
               "bt_op2", "bt_dir", "bt_slMode", "bt_slV", "bt_tpMode", "bt_tpV", "bt_maxBars", "bt_cap",
               "bt_risk", "bt_comm", "bt_xmin", "bt_strat", "bt_d_trend", "bt_d_entry", "bt_d_exit", "bt_f_adv",
               "bt_f_pole", "bt_f_min", "bt_f_max", "bt_f_depth", "bt_f_vol", "bt_f_tp1", "bt_cf_weekly",
               "bt_cf_adx", "bt_cf_regime", "bt_i_ten", "bt_i_kij", "bt_i_sen", "bt_i_atr", "bt_i_bounce",
               "bt_i_preset", "bt_ichi_cmp", "bt_i_mode", "bt_i_wk", "bt_i_adx", "w_ichi_mode", "w_ichi_btc", "bt_w_n1", "bt_w_n2", "bt_w_os", "bt_w_vol", "bt_w_h", "bt_w_mult",
               "bt_w_win"] + V58_WIDGETS + V59_WIDGETS + V512_WIDGETS + V513_WIDGETS + V514_WIDGETS
PERSIST = ["watchlist", "journal", "journal_closed", "flt_rows", "flt_ver", "flt_lastN", "bt_extra",
           "bt_extra_ver", "bt_ran", "bt_saved",
           "draws", "alerts", "ch_cfg", "ch_type", "ch_rev", "ch_n", "tf_pending",
           "theme", "notes", "notes_seen", "notes_gone", "ai_auto", "saved_filters", "flt_pending",
           "vp_cfg", "peer_ovr", "vtype_ovr", "auth", "cal_ccy", "notify", "notes_last", "st_ov",
           "_prof_sig", "_prof_loaded", "pl_ran", "ro_ran", "pl_usable_txt"] + WIDGET_KEYS
# Hesaba bağlı, kalıcı saklanan ayarlar (giriş yapılan her cihazda aynı; arka plan bildirimleri de bunları okur)
PROFILE_KEYS = ["watchlist", "alerts", "draws", "saved_filters", "theme", "vp_cfg", "peer_ovr", "vtype_ovr",
                "cal_ccy", "ch_cfg", "ch_type", "acct", "notify", "bt_saved", "st_ov",
                # v5.8 — kullanılan her şey hesaba: işlem günlüğü, filtre satırları, backtest, Pair Lab / rotasyon
                "journal", "journal_closed", "flt_rows", "bt_extra", "bt_ran", "pl_ran", "ro_ran"]
# v5.8 — widget ayarları da profilde ('ui'); geçici / başka yerde saklananlar hariç
UI_SKIP = {"flt_import_txt", "acct", "w_theme", "bt_custom", "bt_pick"}


def _qp(key, default=None):
    try:
        v = st.query_params.get(key)
    except Exception:
        v = None
    if isinstance(v, list):
        v = v[-1] if v else None
    return v if v not in (None, "") else default


SID = re.sub(r"[^A-Za-z0-9_\-]", "", _qp("sid", "") or "")[:24]
if not SID:
    SID = secrets.token_urlsafe(6)
    try:
        st.query_params["sid"] = SID
    except Exception:
        pass
if not ss.get("_restored"):
    for k, v in (STORE.get(SID) or {}).items():
        if k not in ss:
            ss[k] = copy.deepcopy(v)
    ss["_restored"] = True


def _pl_v514():
    """v5.14: gespeicherte Pair-Lab-Werte mit den alten Standardwerten (Fenster 60, |z| 2,0) einmal auf die neuen
    heben (120 / 2,5 — Backtest 2008–2026). Eigene Werte bleiben; die Marke pl_v514 wird mit dem Profil gespeichert."""
    if ss.get("pl_v514"):
        return
    try:
        if int(ss.get("w_pl_win", 120)) == 60:
            ss["w_pl_win"] = 120
        if abs(float(ss.get("w_pl_entry", 2.5)) - 2.0) < 1e-9:
            ss["w_pl_entry"] = 2.5
    except (TypeError, ValueError):
        pass
    ss["pl_v514"] = True


_pl_v514()


def _profile_of_session():
    """Oturumdaki hesap ayarlarının JSON'a birebir çevrilebilen kısmı + imzası."""
    prof = {}
    for k in PROFILE_KEYS:
        if k not in ss:
            continue
        try:
            back = json.loads(json.dumps(ss[k]))
        except (TypeError, ValueError):
            continue
        if back == ss[k]:
            prof[k] = back
    ui = {}
    for k in WIDGET_KEYS:                  # v5.8: ekrandaki her ayar (strateji, süreler, backtest, Pair Lab …)
        if k in UI_SKIP or k not in ss:
            continue
        try:
            back = json.loads(json.dumps(ss[k]))
        except (TypeError, ValueError):
            continue
        if back == ss[k]:
            ui[k] = back
    if ui:
        prof["ui"] = ui
    try:
        prof["last"] = {"sec": SEC, "sym": ACTIVE}      # v5.8: kaldığın yerden aç
    except NameError:
        pass
    return prof, hashlib.md5(json.dumps(prof, sort_keys=True).encode("utf-8")).hexdigest()


def _profile_load(email):
    """Girişte: hesabın kayıtlı ayarları oturuma yüklenir (izleme listesi, alarmlar, bildirimler …)."""
    try:        # v5.12: war der Server bei Sitzungsbeginn leer? (vor dem ersten automatischen Speichern merken)
        ss["_srv_blank0"] = bool(bk.server_blank(email))
    except Exception:
        ss["_srv_blank0"] = False
    prof = bk.profile_get(email)
    if prof and not prof.get("gen"):     # v5.12: Datenlinie vergeben (für die Browser-Sicherung)
        try:
            bk.profile_put(email, prof)
        except Exception:
            pass
    for k in PROFILE_KEYS:
        if k in prof:
            ss[k] = copy.deepcopy(prof[k])
    for k, v in (prof.get("ui") or {}).items():       # v5.8: ekran ayarları
        if k in WIDGET_KEYS and k not in UI_SKIP:
            ss[k] = copy.deepcopy(v)
    if not (prof.get("ui") or {}).get("pl_v514"):      # v5.14: gespeicherte Pair-Lab-Werte einmal anheben
        ss.pop("pl_v514", None)
        _pl_v514()
    last = prof.get("last") or {}
    try:
        if _qp("sec") is None and last.get("sec") in SECTIONS and last.get("sec") != SEC:
            st.query_params["sec"] = last["sec"]
            if last.get("sym"):
                st.query_params["sym"] = _SYM_RE.sub("", str(last["sym"])).upper()[:24]
            ss["_reopen"] = True
    except Exception:
        pass
    if "theme" in prof:
        ss.pop("w_theme", None)
    for k in [k for k in ss.keys() if str(k).startswith("calccy_")]:
        del ss[k]
    for k in [k for k in ss.keys() if str(k).startswith("ntf_")]:
        del ss[k]                       # bildirim kutucukları kayıtlı ayarlardan yeniden kurulur
    ss["_prof_loaded"] = True
    ss["_prof_sig"] = _profile_of_session()[1] if prof else None


def _save_state():
    try:
        STORE[SID] = {k: copy.deepcopy(ss[k]) for k in PERSIST if k in ss}
        if len(STORE) > 800:
            for k in list(STORE)[:200]:
                STORE.pop(k, None)
    except Exception:
        pass
    try:
        a = ss.get("auth")
        if isinstance(a, dict) and a.get("user"):
            prof, sig = _profile_of_session()
            if sig != ss.get("_prof_sig"):
                bk.profile_put(a["user"], prof)
                ss["_prof_sig"] = sig
            bk.kv_flush_async()
    except Exception:
        pass


BT_WIDGETS = {"bt_inst": "AAPL", "bt_custom": "", "bt_yrs": 3, "bt_ind1": "RSI", "bt_p1": 14, "bt_op1": "lt",
              "bt_v1": 30.0, "bt_logic": "and", "bt_c2on": True, "bt_src2": "sma", "bt_p2": 200,
              "bt_op2": "above", "bt_dir": "long", "bt_slMode": "atr", "bt_slV": 2.0, "bt_tpMode": "rr",
              "bt_tpV": 2.0, "bt_maxBars": 0, "bt_cap": 10000.0, "bt_risk": 1.0, "bt_comm": 0.1, "bt_xmin": 0,
              # v4.9: hazır stratejiler
              "bt_strat": "custom", "bt_d_trend": 120, "bt_d_entry": 20, "bt_d_exit": 20, "bt_f_adv": 30.0,
              "bt_f_pole": 40, "bt_f_min": 5, "bt_f_max": 15, "bt_f_depth": 25.0, "bt_f_vol": 1.5, "bt_f_tp1": 2.0,
              "bt_cf_weekly": False, "bt_cf_adx": False, "bt_cf_regime": False,
              # v5.1: Ichimoku + WaveTrend
              "bt_i_ten": 9, "bt_i_kij": 26, "bt_i_sen": 52, "bt_i_atr": 2.0, "bt_i_bounce": True,
              "bt_i_preset": "gold", "bt_ichi_cmp": False,
              # v5.3: Ichimoku modu + piyasa kuralları (stratejinin kendi ayarı)
              "bt_i_mode": "classic", "bt_i_wk": True, "bt_i_adx": 0.0,
              "bt_w_n1": 10, "bt_w_n2": 21, "bt_w_os": 53, "bt_w_vol": 1.2, "bt_w_h": 8.0, "bt_w_mult": 2.5,
              "bt_w_win": 120,
              # v5.8: çoklu indikatör uyumsuzluğu
              **{f"bt_v_{s_}": d_ for s_, d_ in DIV_W.values()}}
BT_SP_KEYS = {"donchian2": {"n_trend": "bt_d_trend", "n_entry": "bt_d_entry", "n_exit": "bt_d_exit"},
              "flag": {"min_adv": "bt_f_adv", "pole_max": "bt_f_pole", "flag_min": "bt_f_min", "flag_max": "bt_f_max",
                       "max_depth": "bt_f_depth", "vol_x": "bt_f_vol", "tp1_r": "bt_f_tp1"},
              "ichimoku": {"tenkan": "bt_i_ten", "kijun": "bt_i_kij", "senkou": "bt_i_sen", "max_atr": "bt_i_atr",
                           "bounce": "bt_i_bounce", "wk_cloud": "bt_i_wk", "adx_min": "bt_i_adx"},
              "wavetrend": {"n1": "bt_w_n1", "n2": "bt_w_n2", "os": "bt_w_os", "vol_x": "bt_w_vol",
                            "nw_h": "bt_w_h", "nw_mult": "bt_w_mult", "nw_win": "bt_w_win"},
              "divergence": {a_: f"bt_v_{s_}" for a_, (s_, _d) in DIV_W.items()}}
BT_STRAT_NAME = {"custom": "🧪 Custom rules — build it from indicators", "donchian2": "📈 Double Donchian (120 / 20)",
                 "flag": "🚩 Flag after a strong advance",
                 "ichimoku": "☁️ Ichimoku — gold, silver, oil, Bitcoin · long + short",
                 "wavetrend": "🌊 WaveTrend cross + volume + NW envelope",
                 "divergence": "🔀 Divergence for many indicators · long + short"}
for _k, _v in {"watchlist": list(md.DEFAULT_WATCHLIST), "journal": None, "journal_closed": [],
               "flt_rows": copy.deepcopy(en.DEFAULT_FILTER), "flt_logic": "AND",
               "flt_min": len(en.DEFAULT_FILTER) - 1, "flt_lastN": len(en.DEFAULT_FILTER),
               "flt_name": "Trend pullback", "flt_ver": 0,
               "flt_edit": False, "bt_extra": [], "bt_extra_ver": 0, "bt_ran": None, "bt_saved": [],
               "acct": 100000.0, "draws": {}, "alerts": {}, "ch_cfg": copy.deepcopy(ch.DEFAULT_CFG),
               "ch_type": "candles", "ch_rev": 1, "ch_n": None, "tf_pending": None, "ch_tfkey": "w_tf",
               "w_stlb": "6M", "w_sttf": "1d",
               "theme": "gece", "notes": [], "notes_seen": 0, "notes_gone": [], "ai_auto": False,
               "saved_filters": [], "flt_pending": None, "vp_cfg": {}, "peer_ovr": {}, "vtype_ovr": {},
               "ai_nonce": 0, "w_aiauto": False, "notify": dict(bk.NOTIFY_DEFAULT), "notes_last": 0, "st_ov": {},
               "w_mc_tab": "gdp", "w_mc_scope": "g20", "w_mc_order": "desc",
               **BT_WIDGETS}.items():
    ss.setdefault(_k, copy.deepcopy(_v))
# Streamlit, o çalıştırmada çizilmeyen widget'ın değerini siler (ör. filtre editörü kapalıyken).
# Değeri kendine yeniden atamak bu temizliği engeller → ayarlar kaybolmaz.
for _k in WIDGET_KEYS:
    if _k in ss:
        ss[_k] = ss[_k]

LIGHT = ss.get("theme") == "beyaz"
if LIGHT:
    BG, PANEL, PANEL2, BORDER, LINE = (LMAP.get(x, x) for x in (BG, PANEL, PANEL2, BORDER, LINE))
    TXT, MUT, SOFT, DIM = (LMAP.get(x, x) for x in (TXT, MUT, SOFT, DIM))
    UP, DOWN, NEU, WARN, ACCENT, VIOLET = (LMAP.get(x, x) for x in (UP, DOWN, NEU, WARN, ACCENT, VIOLET))
    UP_BG, DOWN_BG, NEU_BG = "rgba(11,148,102,.12)", "rgba(220,47,62,.10)", "rgba(95,104,120,.12)"
    WARN_BG, ACC_BG = "rgba(183,121,31,.12)", "rgba(59,110,245,.10)"
    SETUP_STYLE = {k: (LMAP.get(a, a), b) for k, (a, b) in SETUP_STYLE.items()}
    TONE = {k: tuple(LMAP.get(x, x) for x in v[:3]) + ("#FFFFFF",) for k, v in TONE.items()}

_SYM_RE = re.compile(r"[^A-Za-z0-9.^=\-]")
SEC = _qp("sec", "Markets")
# eski (Türkçe) bağlantılar çalışmaya devam etsin
LEGACY_SEC = {"Piyasalar": "Markets", "De\u011fer Analizi": "Valuation", "Forex & Haberler": "Forex & News"}
SEC = LEGACY_SEC.get(SEC, SEC)
SEC = SEC if SEC in SECTIONS else "Markets"
ACTIVE = _SYM_RE.sub("", _qp("sym", "SPY")).upper()[:24] or "SPY"
FX = _qp("fx", "EUR/USD")
FX = FX if FX in md.fx_pairs() else "EUR/USD"
OPP = _SYM_RE.sub("", _qp("opp", "") or "").upper()[:24] or None
AIP = _SYM_RE.sub("", _qp("aip", "") or "").upper()[:24] or None
SECTOR = _qp("sector")
SECTOR = SECTOR if md.sector_by_etf(SECTOR or "") else None


def link(**kw):
    p = {"sid": SID, "sec": SEC, "sym": ACTIVE, "fx": FX, "opp": OPP, "aip": AIP, "sector": SECTOR}
    p.update(kw)
    return "?" + urlencode({k: v for k, v in p.items() if v not in (None, "")})


def _consume(key):
    v = _qp(key)
    if v is not None:
        try:
            del st.query_params[key]
        except Exception:
            pass
    return v


# Link tıklaması sayfayı yeniden yükler ve en üste döner. `f=<bölüm>` parametresi
# taşıyan linklerde sayfa yüklendikten sonra o bölüme kaydırılır (yalnızca bir kez).
FOCUS = _consume("f")
_SCROLL_JS = """<script>
(function(){var n=0,done=0;var t=setInterval(function(){try{
var el=window.parent.document.querySelector('.pa-%s');
if(el){el.scrollIntoView({behavior:'smooth',block:'start'});done++;if(done>2){clearInterval(t);}}
}catch(e){clearInterval(t);} if(++n>40){clearInterval(t);}},250);})();
</script>"""


def anchor(name):
    H(f'<div class="pulse-anchor pa-{name}"></div>')
    if FOCUS == name:
        # v5.49: Seitenwechsel ohne Reload — Zeitstempel erzwingt bei gleichem Ziel ein neues iframe (Skript läuft erneut)
        components.html(_SCROLL_JS % name + f"<!-- {time.time():.3f} -->", height=0)


# v4.8: sıralama yardımcıları (link aksiyonlarından önce tanımlı olmalı)
def reorder_merge(current, new_order):
    """Bileşenden gelen sıra → geçerli liste. Bu arada eklenen / silinen semboller korunur:
    bilinmeyenler atılır, sırada olmayan yeni semboller sona eklenir."""
    cur = list(current)
    seen, out = set(), []
    for s_ in new_order or []:
        if s_ in cur and s_ not in seen:
            out.append(s_)
            seen.add(s_)
    return out + [s_ for s_ in cur if s_ not in seen]


def apply_move(current, new_order, moved=None):
    """v5.2: TAM splice taşıma — kayıtlı listede YALNIZCA taşınan sembol yer değiştirir, diğer herkes göreli
    sırasını korur (takas yok). Bileşenin gönderdiği yeni sıradaki komşusuna göre konumlanır: hemen ardından
    gelen sembolün önüne (yoksa öncekinin arkasına) girer. Kayıtlı liste ekrandakiyle aynıysa sonuç birebir
    `list.splice(from, 1)` + `list.splice(to, 0, moved)` olur; bu arada başka yerden sembol eklenmiş / silinmişse
    bile geri kalan sıra karışmaz. `moved` yoksa (eski bileşen) tam sıra birleştirilir."""
    cur = list(current)
    new = [s_ for s_ in (new_order or []) if s_ in cur]
    if not moved or moved not in cur or moved not in new:
        return reorder_merge(cur, new_order)
    rest = [s_ for s_ in cur if s_ != moved]
    k = new.index(moved)
    after = next((s_ for s_ in new[k + 1:] if s_ in rest), None)
    if after is not None:
        rest.insert(rest.index(after), moved)
    else:
        before = next((s_ for s_ in reversed(new[:k]) if s_ in rest), None)
        rest.insert(rest.index(before) + 1 if before is not None else len(rest), moved)
    return rest


def move_item(lst, sym, d):
    """sym'i d (−1 yukarı, +1 aşağı) kadar kaydırır; yeni liste (aynı splice kuralı: çıkar → hedefe ekle)."""
    lst = list(lst)
    if sym not in lst:
        return lst
    i = lst.index(sym)
    j = max(0, min(len(lst) - 1, i + int(d)))
    if i != j:
        lst.insert(j, lst.pop(i))
    return lst



# ---- tek seferlik link aksiyonları ----
_a = _consume("add_wl")
if _a:
    _a = _SYM_RE.sub("", _a).upper()[:24]
    if _a and _a not in ss.watchlist:
        ss.watchlist.append(_a)
        st.toast(f"{_a} added to the watchlist")
for _k, _d in (("wl_up", -1), ("wl_dn", 1)):          # v4.8: ↑ / ↓ (bileşen yoksa)
    _a = _consume(_k)
    if _a and _a in ss.watchlist:
        ss.watchlist = move_item(ss.watchlist, _a, _d)
_a = _consume("add_flt")
if _a in en.INDICATORS:
    ss.flt_rows.append(en.suggested_condition(_a))
    ss.flt_ver += 1
    ss.flt_edit = True
    ss["w_aimode"] = "My Filter"      # kendi filtresine geçsin
    ss["_last_w_aimode"] = "My Filter"
    st.toast(f"“{_a}” added to the filter — you can edit its value")
_a = _consume("add_bt")
if _a in en.INDICATORS:
    ss.bt_extra.append(en.suggested_condition(_a))
    ss.bt_extra_ver += 1
    ss["bt_show_extra"] = True
    st.toast(f"“{_a}” added to the backtest conditions")
if _consume("bt_from_flt"):
    ss.bt_extra = [dict(r) for r in en.normalize_conds(ss.flt_rows) if r["Active"]]
    ss.bt_extra_ver += 1
    ss.bt_ind1, ss.bt_c2on = en.IND1_OFF, False
    _n = len(ss.bt_extra)
    _k = int(ss.get("flt_min") or _n)
    ss.bt_xmin = 1 if ss.get("flt_logic") == "OR" else (_k if 0 < _k < _n else 0)  # Short Term ile aynı mantık
    ss["bt_show_extra"] = True
    ss.bt_ran = None  # yeni kurallarla otomatik çalıştır
    st.toast("Short Term filter loaded as the backtest entry condition")
_a = _consume("close_tr")
if _a is not None and ss.journal:
    try:
        i = int(_a)
        tr_ = ss.journal.pop(i)
        q = md.get_quote(tr_["t"])
        tr_["exit"], tr_["closed"] = q["last"], pd.Timestamp.today().strftime("%Y-%m-%d")
        ss.journal_closed.append(tr_)
        st.toast(f"{tr_['t']} trade closed")
    except (ValueError, IndexError):
        pass


# ======================================================================
# Biçim yardımcıları
# ======================================================================
def safe_url(u):
    u = str(u or "").strip()
    return u if u.lower().startswith(("http://", "https://")) else ""


def esc(s):
    # Satır sonları HTML bloğunu bölmesin diye boşluğa çevrilir
    return re.sub(r"\s*[\r\n]+\s*", " ", html.escape(str(s if s is not None else "")))


def tr(x, dec=2):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return "—"
    if x != x or x in (float("inf"), float("-inf")):
        return "—"
    return f"{x:,.{dec}f}"


def pct(x, dec=2):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return "—"
    if x != x:
        return "—"
    return ("+" if x >= 0 else "−") + tr(abs(x), dec) + "%"


def chg(x, dec=2):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return "—"
    return ("+" if x >= 0 else "−") + tr(abs(x), dec)


EXT_META = {"pre": ("\u2600\ufe0f", "Pre-market", "#F5B544"), "post": ("\U0001F319", "After-hours", "#8B9CF8")}


def ext_html(q, label=False, size=12):
    """v5.27: seans dışı ayrı satır YOK (23 saatlik işlem) — fiyat zaten tek canlı kurs (md.live_merge). Eski
    çağrılar için boş döner."""
    return ""


def ext_text(q, sym=""):
    """v5.27: ayrı ☀️ / 🌙 metni yok — boş."""
    return ""


def ext_row(q):
    """v5.27: sıralanabilir listede ayrı seans dışı satırı yok — None."""
    return None


def px_when(sym, d):
    """v5.27 — ana fiyatın etiketi: tek canlı kurs. Seans dışı son işlem birleştirildiyse 'Live · 13:12' (Almanya
    saati), ABD normal seansında 'Today', ABD kapalı ve seans dışı işlem yoksa 'Last price'."""
    d = d or {}
    if d.get("live"):
        return "Live" + (f' · {d["live_at"]}' if d.get("live_at") else "")
    try:
        if md.ext_eligible(sym, d.get("quote_type")) and not md.us_regular_open():
            return "Last price"
    except Exception:
        pass
    return "Today"


def pdec(sym, v):
    try:
        v = abs(float(v))
    except (TypeError, ValueError):
        return 2
    if sym.endswith("=X"):
        return 3 if v >= 20 else 4
    return 0 if v >= 10000 else 2


def money(x, cur="USD", dec=2):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return "—"
    return ("−" if x < 0 else "") + CUR.get((cur or "").upper(), "") + tr(abs(x), dec)


def big(x, cur="USD"):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return "—"
    if x != x:
        return "—"
    for d, s in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(x) >= d:
            return CUR.get((cur or "").upper(), "") + tr(x / d) + s
    return money(x, cur)


def col(x):
    try:
        return UP if float(x) >= 0 else DOWN
    except (TypeError, ValueError):
        return SOFT


def _av_ini(tt, name=None, n=2):
    src = tt if not (name and tt[:1].isdigit()) else str(name)
    return re.sub(r"[^A-Z0-9]", "", src.upper().replace("=X", "").replace("-USD", "").replace("^", ""))[:n] or "•"


def avatar(t, size=34, name=None):
    """v5.29: logo yalnızca var olduğu biliniyorsa / henüz denenmediyse <img>; bilinen eksikte (Safari'de kırık resim
    '?' kutusu olurdu) şık baş harf rozeti — sembolün ilk 2–3 harfi, renk geçişli yuvarlak rozet."""
    tt = str(t or "?")
    hue = sum(ord(c) for c in tt) % 360
    logo = md.logo_url(tt)
    stt = md.logo_state(tt) if logo else ""
    if logo and stt is None:
        md.logo_check([tt], wait=0)          # arka planda dener; sonraki çizimde karar belli
    if logo and stt != "":
        ini = _av_ini(tt, name)
        fs = max(9, int(size * 0.33))
        # Logo yüklenemezse img::after baş harfleri gösterir (kırık resim simgesi görünmez)
        return (f'<span class="av" style="width:{size}px;height:{size}px;font-size:{fs}px;background:#F1F2F4;'
                f'color:hsl({hue},55%,32%);--avfg:hsl({hue},55%,32%)">{ini}<img src="{logo}" alt="{ini}" '
                f'loading="lazy"></span>')
    ini = _av_ini(tt, name, 3 if size >= 30 else 2)
    fs = max(8, int(size * (0.33 if len(ini) <= 2 else 0.27)))
    # v5.30: ohne Ring / Umrandung (Owner: Clean-Design) — nur Farbverlauf + Kürzel
    return (f'<span class="av avb" style="width:{size}px;height:{size}px;font-size:{fs}px;'
            f'background:linear-gradient(140deg,hsl({hue},48%,30%),hsl({(hue + 38) % 360},52%,15%));'
            f'color:hsl({hue},85%,88%)">{ini}</span>')


def svg_spark(series, color, w=84, h=30):
    try:
        s = [float(v) for v in series if v == v][-60:]
    except (TypeError, ValueError):
        return ""
    if len(s) < 2:
        return ""
    lo, hi = min(s), max(s)
    rng = (hi - lo) or 1
    pts = " ".join(f"{i * w / (len(s) - 1):.1f},{h - 2 - (v - lo) / rng * (h - 4):.1f}" for i, v in enumerate(s))
    return (f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" preserveAspectRatio="none" aria-hidden="true">'
            f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="1.6" stroke-linejoin="round" '
            f'stroke-linecap="round"/></svg>')


def src_chip(src):
    if src == "real":     # v5.48: Live-Punkt pulsiert (CSS .lvdot)
        return '<span class="srcchip live"><i class="lvdot"></i>live data</span>'
    if src == "mock":
        return '<span class="srcchip mock">sample data</span>'
    return '<span class="srcchip none">no data</span>'


def badge(text, fg, bg):
    return f'<span class="badge" style="color:{fg};background:{bg}">{esc(text)}</span>'


def seg(label, options, key, default, fmt=None, on_change=None, disabled=False):
    """Tasarımdaki segment buton grubu (sayfa yenilemeden çalışır).
    Seçili seçeneğe tekrar tıklamak seçimi boşaltmasın diye son değer korunur."""
    options = list(options)
    last = ss.get("_last_" + key)
    if ss.get(key) not in options:
        ss[key] = last if last in options else default

    def _cb():
        if ss.get(key) not in options:
            ss[key] = ss.get("_last_" + key) if ss.get("_last_" + key) in options else default
        if on_change:
            on_change()

    if hasattr(st, "segmented_control"):
        v = st.segmented_control(label, options, key=key, format_func=fmt or str, label_visibility="collapsed",
                                 on_change=_cb, disabled=disabled)
    else:
        v = st.radio(label, options, key=key, format_func=fmt or str, horizontal=True,
                     label_visibility="collapsed", on_change=_cb, disabled=disabled)
    v = v if v in options else default
    ss["_last_" + key] = v
    return v


def step_head(n, title, right=""):
    H(f'<div class="step"><span class="stepno">{n}</span><b>{esc(title)}</b>'
      f'<span class="muted" style="margin-left:auto">{esc(right)}</span></div>')


# ======================================================================
# Stil
# ======================================================================
H("""
<style>
.block-container{padding-top:3.2rem;padding-bottom:3rem;max-width:1520px}
header[data-testid="stHeader"]{background:transparent}
.pulse-anchor{height:0;scroll-margin-top:72px}
div[data-testid="stElementContainer"]:has(iframe[height="0"]),
.element-container:has(iframe[height="0"]){display:none}
.hdr{display:flex;align-items:center;gap:22px;flex-wrap:wrap}
.brand{display:flex;align-items:center;gap:10px;font-weight:800;font-size:19px;letter-spacing:-.02em}
.navbar{display:flex;gap:4px;flex-wrap:wrap}
.navbar a{padding:9px 13px;border-radius:10px;text-decoration:none;font-size:14px;font-weight:600;color:#A3ABB8}
.navbar a.active{background:#171A1F;color:#ECEEF1;font-weight:700}
.navbar a:hover{color:#ECEEF1}
.hdr-icons{display:flex;gap:8px;justify-content:flex-end}
.hbtn{width:40px;height:40px;border-radius:12px;border:1px solid #22262D;background:#111317;display:inline-flex;
 align-items:center;justify-content:center;font-size:14px;font-weight:800;color:#ECEEF1}
.hdr-line{border-bottom:1px solid #1C1F25;margin:6px 0 14px 0}
.page-title{font-size:30px;font-weight:800;letter-spacing:-.025em;margin:2px 0 4px 0}
.kicker{font-size:12px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:#5B8CFF}
.muted{color:#8D96A5;font-size:13px}
.small{font-size:12px}
.mono{font-family:ui-monospace,"IBM Plex Mono",Menlo,Consolas,monospace}
.dot-live{display:inline-block;width:8px;height:8px;border-radius:50%;background:#34D399;margin-right:6px}
.chip{font-size:11px;color:#8D96A5;background:#1A1D23;border-radius:6px;padding:3px 7px}
.badge{font-size:11px;font-weight:700;border-radius:6px;padding:2px 8px;white-space:nowrap}
.pill{font-size:12px;font-weight:700;border-radius:999px;padding:4px 10px;white-space:nowrap}
.srcchip{font-size:11px;font-weight:700;border-radius:999px;padding:3px 9px;white-space:nowrap}
.srcchip.live{color:#34D399;background:rgba(52,211,153,.10)}
.srcchip.mock{color:#F5B544;background:rgba(245,181,68,.12);border:1px dashed rgba(245,181,68,.5)}
.srcchip.none{color:#F87171;background:rgba(248,113,113,.12)}
.panel-title{font-size:16px;font-weight:700}
.sec-head{display:flex;align-items:center;gap:10px;margin:4px 0 10px 0}
.sec-head h3{margin:0;font-size:18px;font-weight:800}
.sec-no{color:#5B8CFF;font-size:11px;font-weight:800;letter-spacing:.1em;font-family:ui-monospace,monospace}
a.plain{text-decoration:none;color:inherit;display:block}
a.lnk{color:#5B8CFF;text-decoration:none;font-weight:700}
.av{position:relative;flex:none;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;
 font-weight:800;overflow:hidden}
.av img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;padding:3px;box-sizing:border-box;
 background:inherit;color:transparent;border-radius:50%}
.av img::after{content:attr(alt);position:absolute;inset:0;display:flex;align-items:center;justify-content:center;
 background:#F1F2F4;color:var(--avfg,#334);font-weight:800;border-radius:50%}
.av.avb{letter-spacing:-.02em;font-family:"JetBrains Mono",ui-monospace,monospace;font-weight:700}
/* v5.29 — Analyst Ratings & Expectations: Karten im dunklen Glas-Look */
.an-wrap{container-type:inline-size}
.an-grid{display:grid;gap:12px;margin-top:10px}
.an-grid.an-g1{grid-template-columns:repeat(3,minmax(0,1fr))}
.an-grid.an-g2{grid-template-columns:minmax(0,1fr)}
@container (max-width:980px){
 .an-grid.an-g1{grid-template-columns:repeat(2,minmax(0,1fr))}
 .an-grid.an-g1>.an-chg{grid-column:1/-1}
 .an-chg .an-list{display:grid;grid-template-columns:1fr 1fr;column-gap:22px}
 .an-chg .an-list>.an-ci:nth-child(2){border-top:0}
 .an-grid.an-g2{grid-template-columns:1fr}}
@container (max-width:620px){
 .an-grid.an-g1{grid-template-columns:1fr}
 .an-chg .an-list{display:block}
 .an-chg .an-list>.an-ci:nth-child(2){border-top:1px solid rgba(255,255,255,.06);padding-top:8px}}
.an-card{position:relative;min-width:0;padding:14px 16px 13px 16px;border-radius:14px;
 background:linear-gradient(180deg,rgba(255,255,255,.045),rgba(255,255,255,.012));border:1px solid rgba(255,255,255,.075);
 box-shadow:0 10px 30px -18px rgba(0,0,0,.8),inset 0 1px 0 rgba(255,255,255,.04);backdrop-filter:blur(10px);
 -webkit-backdrop-filter:blur(10px)}
.an-h{display:flex;justify-content:space-between;align-items:baseline;gap:8px;margin-bottom:10px}
.an-h>span:first-child{font-size:10.5px;font-weight:800;letter-spacing:.09em;text-transform:uppercase;color:#A3ABB8}
.an-m{font-size:11.5px;color:#8D96A5}
.an-x{color:#6B7380}
.an-gw{display:flex;flex-direction:column;align-items:center;text-align:center;margin:-4px 0 10px 0}
.an-gauge{width:100%;max-width:230px;height:auto;display:block}
.an-gl{font-size:9.5px;fill:#6B7380;font-family:inherit}
.an-big{font-size:21px;font-weight:800;letter-spacing:-.01em;margin-top:2px;line-height:1.15}
.an-dist{display:flex;flex-direction:column;gap:7px}
.an-dr{display:grid;grid-template-columns:86px minmax(40px,1fr) 30px 36px 30px;align-items:center;gap:8px;font-size:12px}
.an-dl{display:flex;align-items:center;gap:7px;color:#C4CAD4;white-space:nowrap}
.an-dl i{width:8px;height:8px;border-radius:50%;flex:none}
.an-db{height:8px;border-radius:6px;background:rgba(255,255,255,.06);overflow:hidden}
.an-db b{display:block;height:100%;border-radius:6px;min-width:2px}
.an-dn{font-family:"JetBrains Mono",ui-monospace,monospace;font-weight:700;text-align:right;color:#ECEEF1}
.an-dp,.an-d3{font-family:"JetBrains Mono",ui-monospace,monospace;font-size:11px;text-align:right;color:#8D96A5}
.an-foot{font-size:10.5px;color:#6B7380;margin-top:9px}
.an-chip{display:inline-block;padding:2px 7px;border-radius:999px;font-family:"JetBrains Mono",ui-monospace,monospace;
 font-size:11px;font-weight:700;white-space:nowrap}
.an-chip.lg{font-size:12px;padding:3px 9px}
.an-pt{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.an-pt>b{font-family:"JetBrains Mono",ui-monospace,monospace;font-size:26px;font-weight:800;letter-spacing:-.02em}
.an-rng{position:relative;height:8px;border-radius:6px;background:rgba(255,255,255,.06);margin:38px 4px 14px 4px}
.an-rf{position:absolute;top:0;bottom:0;border-radius:6px;background:linear-gradient(90deg,#DC2626,#D97706 45%,#10B981)}
.an-pm{position:absolute;top:50%;width:12px;height:12px;margin:-6px 0 0 -6px;border-radius:50%;
 border:2px solid #0A0B0D;box-shadow:0 0 0 1px rgba(255,255,255,.25)}
.an-pm.now{background:#ECEEF1}
.an-pm.avg{background:#5B8CFF}
.an-pm em{position:absolute;bottom:15px;left:50%;transform:translateX(-50%);font-style:normal;font-size:10.5px;
 font-weight:700;white-space:nowrap;padding:2px 6px;border-radius:6px;background:rgba(10,11,13,.85);
 border:1px solid rgba(255,255,255,.08);color:#ECEEF1}
.an-pm.avg em{bottom:auto;top:15px;color:#9DB8FF}
.an-pm.l em{left:-4px;transform:none}
.an-pm.r em{left:auto;right:-4px;transform:none}
.an-t i{display:block;font-style:normal;font-family:"JetBrains Mono",ui-monospace,monospace;font-size:10.5px;
 font-weight:700;margin-top:2px}
.an-tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(64px,1fr));gap:8px;margin-top:26px}
.an-t{padding:8px 9px;border-radius:10px;background:rgba(255,255,255,.035);border:1px solid rgba(255,255,255,.06)}
.an-t span{display:block;font-size:10px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#8D96A5}
.an-t b{font-family:"JetBrains Mono",ui-monospace,monospace;font-size:13px}
.an-ci{display:flex;justify-content:space-between;align-items:flex-start;gap:10px;padding:8px 0;
 border-top:1px solid rgba(255,255,255,.06)}
/* v5.45 (Besitzer): Latest rating changes — 8 Einträge, alle gleich hoch (Text wird gekürzt statt umzubrechen) */
.an-chg .an-ci{height:58px;box-sizing:border-box;overflow:hidden;align-items:center}
.an-chg .an-cl span,.an-chg .an-g{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:100%}
/* v5.45 — Buffett-Zitat mittig vor dem Forward-P/E-Vergleich */
.qmid{display:flex;justify-content:center;margin:26px 0 18px}
.qmid>*{width:min(100%,720px);margin:0 !important}
/* v5.51 — Buffett-Zitat ruhig in der Karte „<Aktie> and S&P 500“ (dünne Goldkante, kein eigener Block) */
.vq-in{margin:14px 0 2px;padding:4px 0 4px 12px;border-left:2px solid rgba(217,184,119,.75);display:flex;
 flex-direction:column;gap:5px}
.vq-in .vq-t{font-size:13px;line-height:1.5;font-style:italic;color:#C9CED6}
.vq-in .vq-by{font-size:11.5px;color:#D9B877;letter-spacing:.02em}
.an-list>.an-ci:first-child{border-top:0}
.an-cl{min-width:0;display:flex;flex-direction:column;gap:2px}
.an-cl b{font-size:13px;color:#ECEEF1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.an-cl span{font-size:11px;color:#8D96A5}
.an-cr{display:flex;flex-direction:column;align-items:flex-end;gap:3px;text-align:right;flex:none;max-width:55%}
.an-badge{font-size:10px;font-weight:800;letter-spacing:.05em;text-transform:uppercase;padding:2px 7px;border-radius:6px}
.an-g{font-size:11.5px;color:#C4CAD4}
.an-tw{overflow-x:auto;max-width:100%}
.an-tab{width:100%;border-collapse:separate;border-spacing:0;font-size:12.5px}
.an-tab th{font-size:10px;font-weight:800;letter-spacing:.07em;text-transform:uppercase;color:#8D96A5;text-align:right;
 padding:0 10px 8px 10px;border-bottom:1px solid rgba(255,255,255,.08);white-space:nowrap}
.an-tab th:first-child,.an-tab td:first-child{text-align:left;padding-left:2px}
.an-tab td{padding:10px;text-align:right;border-bottom:1px solid rgba(255,255,255,.05);vertical-align:top;white-space:nowrap}
.an-tab tr:last-child td{border-bottom:0}
.an-tab tbody tr:hover td{background:rgba(255,255,255,.025)}
.an-tab td b{font-family:"JetBrains Mono",ui-monospace,monospace;font-size:13px}
.an-pn{font-weight:700;color:#ECEEF1}
.an-n{color:#8D96A5;font-family:"JetBrains Mono",ui-monospace,monospace}
.an-sub{display:block;font-size:10.5px;color:#6B7380;margin-top:3px;font-family:"JetBrains Mono",ui-monospace,monospace}
.an-rv{padding:9px 0;border-top:1px solid rgba(255,255,255,.06)}
.an-h+.an-rv{border-top:0;padding-top:0}
.an-rh{display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:12.5px}
.an-rm{display:flex;justify-content:space-between;align-items:baseline;gap:8px;margin-top:4px;flex-wrap:wrap}
.an-rm .mono{font-size:13px;font-weight:700}
.an-ud{display:flex;gap:3px;height:6px;margin-top:7px;border-radius:4px;overflow:hidden;background:rgba(255,255,255,.05)}
.an-ud .u{background:linear-gradient(90deg,#10B981,#4ADE80)}
.an-ud .d{background:linear-gradient(90deg,#F87171,#DC2626)}
.an-um{font-size:11px;color:#8D96A5;margin-top:5px}
.stat-row{display:flex;justify-content:space-between;align-items:center;gap:10px;padding:9px 2px;
 border-top:1px solid #1C1F25;font-size:13px}
.stat-row .lbl{color:#C4CAD4;flex:1}
.ind-row{align-items:flex-start}
.ind-row .lbl{min-width:0}
.ind-row .ind-note{display:block;font-size:11px;color:#8D96A5;margin-top:2px;line-height:1.35}
.ind-row .mono,.ind-row .badge{margin-top:1px}
.desc{color:#C4CAD4;font-size:13px;line-height:1.55;margin-top:8px}
/* endeks kartı */
.idx{background:#111317;border:1px solid #22262D;border-radius:14px;padding:13px 15px}
.idx:hover{border-color:#3A404A}
/* izleme listesi (kompakt, sabit yükseklik + kaydırma) */
.wll{max-height:292px;overflow-y:auto;margin:0 -4px;padding-right:2px}
.wlr{display:flex;align-items:center;gap:9px;padding:5px 6px;border-top:1px solid #1C1F25;border-radius:7px}
.wlr:hover{background:#141820}
.wlr .nm{flex:1;min-width:0;line-height:1.25}
.wlr .nm b{font-size:12.5px}
.wlr .nm div{color:#8D96A5;font-size:11px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.wlr .px{text-align:right;font-family:ui-monospace,monospace;line-height:1.25}
.tmap{position:relative;width:100%;border-radius:10px;overflow:hidden;background:#0C0D10}
.tmb{position:absolute;box-sizing:border-box;border:2px solid #0A0B0D;display:flex;align-items:center;
 justify-content:center;text-align:center;color:#fff !important;text-decoration:none !important;overflow:hidden;
 transition:filter .12s}
.tmb:hover{filter:brightness(1.25);z-index:2;outline:2px solid #FFFFFFAA;outline-offset:-2px}
.tmi{display:flex;flex-direction:column;align-items:center;gap:1px;padding:2px;line-height:1.15;min-width:0}
.tmi b{font-family:ui-monospace,monospace;font-weight:800;color:#fff}
.tmi i{font-style:normal;font-size:10.5px;opacity:.82;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;
 max-width:100%}
.tmi em{font-style:normal;font-family:ui-monospace,monospace;font-weight:600;color:#fff;opacity:.95}
.qfin td,.qfin th{text-align:right;white-space:nowrap}
.qfin td:first-child,.qfin th:first-child{text-align:left}
.qfin tr.qsub td{color:#8D96A5;font-size:11.5px}
.qfin tr.qsub td:first-child{padding-left:14px}
.qfin td.qexp{font-style:italic;background:rgba(91,140,255,.05)}
.qfin td.fytot{border-left:1px solid #22262D;color:#C4CAD4}
.ratebar{display:flex;height:10px;border-radius:5px;overflow:hidden;margin:6px 0 6px 0;background:#16191E}
.ratebar i{display:block;height:100%}
.ptrange{position:relative;height:16px;margin:6px 4px 8px 4px;background:#16191E;border-radius:8px}
.ptrange .rng{position:absolute;top:5px;height:6px;background:#5B8CFF55;border-radius:3px}
.ptrange .mk{position:absolute;top:1px;width:3px;height:14px;margin-left:-1px;border-radius:2px}
.ptrange .mk.mean{background:#5B8CFF}
.ptrange .mk.now{background:#ECEEF1}
.ptab tr.qsel td{background:#151922}
.ptab tr.qsel td:first-child{box-shadow:inset 3px 0 0 #5B8CFF}
.dtab-wrap{overflow-x:auto;margin-top:8px}
.dtab td{padding:7px 8px;font-size:12px}
.dtab td.lbl{color:#C4CAD4;font-weight:600;font-family:inherit}
.dtab td.qsel,.dtab th.qsel{background:#151922}
.dtab tr:last-child td{border-top:1px solid #2A2F38;border-bottom:0;font-size:13px}
.qtab tr.qtot td{border-top:1px solid #2A2F37;color:#C4CAD4}
.qtiles{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}
.qtiles .tile{padding:7px 9px}
.cal-act{display:inline-block;padding:1px 6px;border-radius:6px;font-weight:700}
.cal-row.done{background:rgba(255,255,255,.012)}
.mixhead,.mixrow{display:grid;grid-template-columns:minmax(110px,1.6fr) 2fr 78px 52px 62px;gap:10px;align-items:center;
 padding:6px 2px;font-size:12.5px}
.mixhead{color:#8D96A5;font-size:11px;border-bottom:1px solid #1C1F25;padding-top:8px}
.mixrow{border-bottom:1px solid #16191E}
.mixrow .ml{color:#C4CAD4;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mixrow .mb{height:10px;background:#16191E;border-radius:5px;overflow:hidden}
.mixrow .mb i{display:block;height:100%;background:#5B8CFF;border-radius:5px}
.mixrow .mv,.mixrow .ms,.mixrow .my,.mixhead .mv,.mixhead .ms,.mixhead .my{text-align:right;
 font-family:ui-monospace,monospace}
.kpigrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px;margin-top:8px}
.kpitile .k{white-space:normal;line-height:1.3}
.srstrip{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px;padding-bottom:4px}
.srstrip .tile{padding:9px 10px;line-height:1.3}
.gapgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:8px;padding-bottom:4px}
.gapgrid .tile{padding:8px 10px;line-height:1.3;border-top-left-radius:4px;border-bottom-left-radius:4px}
.srcap{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
/* A–Z notu */
.grade{display:flex;align-items:center;gap:14px;margin:4px 0 2px 0}
.gletter{width:64px;height:64px;border-radius:16px;display:flex;align-items:center;justify-content:center;
 font-size:34px;font-weight:800;letter-spacing:-.03em;flex:none;font-family:ui-monospace,monospace}
.gact{font-size:19px;font-weight:800;letter-spacing:-.02em;line-height:1.2}
.gsc{font-family:ui-monospace,monospace;font-size:12px;color:#8D96A5;margin-top:2px}
.gscale{height:8px;border-radius:999px;position:relative;margin:12px 0 3px 0;
 background:linear-gradient(90deg,#34D399 0%,#A3D977 26%,#F5B544 52%,#F08A6A 74%,#F87171 100%)}
.gscale i{position:absolute;top:-4px;width:4px;height:16px;border-radius:2px;background:#ECEEF1;
 box-shadow:0 0 0 2px #0A0B0D;transform:translateX(-2px)}
.gax{display:flex;justify-content:space-between;font-size:10.5px;color:#6B7383;margin-bottom:8px}
.grow{display:flex;align-items:center;gap:9px;padding:4px 0;font-size:12px}
.grow .gn{color:#C4CAD4;width:134px;flex:none;line-height:1.22;font-size:11.5px}
.grow .gw{color:#6B7383;font-size:10.5px;width:26px;flex:none;text-align:right}
.grow .gb{flex:1;height:6px;border-radius:999px;background:#1A1D23;overflow:hidden;min-width:20px}
.grow .gb i{display:block;height:6px;border-radius:999px}
.grow .gv{width:26px;text-align:right;font-family:ui-monospace,monospace;color:#8D96A5;flex:none}
.gtext{font-size:12.5px;line-height:1.68;color:#C4CAD4;margin-top:11px;padding-top:11px;
 border-top:1px solid #1C1F25}
/* v4.5 — fırsat kartı: kural metni ile "Why this opportunity is listed" arasında net boşluk */
.gtext.plan-rule{margin:12px 0 4px 0}
[data-testid="stMarkdownContainer"]:has(.plan-rule){margin-bottom:10px !important}
[class*="st-key-aiwhy_"]{width:100%;margin:2px 0 12px 0}
[class*="st-key-aiwhy_"] [data-testid="stExpander"],
[class*="st-key-aiwhy_"] [data-testid="stExpander"] details{width:100%;margin:0 !important}
[class*="st-key-aiwhy_"] [data-testid="stExpander"] summary{padding-top:9px;padding-bottom:9px}
[class*="st-key-aiwhy_"] .greason{margin:2px 0 4px 0}
.gtext b{color:#ECEEF1}
/* değer analizi */
.vgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px}
/* v5.56 (Besitzer): Kennzahlen-Kacheln reichen bis unten in die Box, oben steht der Firmenname in Markenfarbe */
.st-key-vhead [data-testid="stHorizontalBlock"]{align-items:stretch}
.st-key-vhead [data-testid="stColumn"]{display:flex;flex-direction:column}
.st-key-vhead [data-testid="stColumn"]>[data-testid="stVerticalBlock"]{flex:1 1 auto}
.st-key-vhead [data-testid="stElementContainer"]:has(.vright){flex:1 1 auto;min-height:0}
.st-key-vhead [data-testid="stElementContainer"]:has(.vright) [data-testid="stMarkdown"],
.st-key-vhead [data-testid="stElementContainer"]:has(.vright) [data-testid="stMarkdownContainer"]{height:100%;margin-bottom:0 !important}
/* v5.57 (Besitzer): Kacheln sitzen am unteren Rand (margin-top:auto; pulse_fx.js setzt die Höhe von .vright auf die
   Zeilenhöhe), darüber füllt die Bühne .vhero den freien Platz: Aurora, Punktraster, Lichtstrahl, großer Name */
.vright{display:flex;flex-direction:column;height:100%;gap:12px;--bc:#ECEEF1}
.vright .vgrid{margin-top:auto;opacity:0;animation:vsafe .01s 2.4s forwards}
.vhero{position:relative;flex:1 1 auto;min-height:170px;display:flex;flex-direction:column;justify-content:center;gap:12px;
 padding:22px 24px;border-radius:16px;overflow:hidden;isolation:isolate;
 background:linear-gradient(155deg,color-mix(in srgb,var(--bc) 10%,#07080b) 0%,#07080b 72%);
 border:1px solid color-mix(in srgb,var(--bc) 28%,transparent);
 box-shadow:inset 0 1px 0 rgba(255,255,255,.05),0 0 40px -18px color-mix(in srgb,var(--bc) 60%,transparent)}
.vhero::before{content:"";position:absolute;inset:0;z-index:-1;pointer-events:none;
 background:radial-gradient(260px circle at var(--mx,-999px) var(--my,-999px),color-mix(in srgb,var(--bc) 20%,transparent),transparent 70%)}
.vaur{position:absolute;inset:-35%;z-index:-3;pointer-events:none}
.vaur i{position:absolute;width:62%;height:62%;border-radius:50%;opacity:.6;
 background:radial-gradient(circle closest-side,color-mix(in srgb,var(--bc) 42%,transparent),transparent)}
.vaur i:nth-child(1){left:8%;top:12%}
.vaur i:nth-child(2){left:44%;top:30%;opacity:.42}
.vaur i:nth-child(3){left:22%;top:46%;opacity:.5;background:radial-gradient(circle closest-side,rgba(255,255,255,.09),transparent)}
.vdots{position:absolute;inset:0;z-index:-2;pointer-events:none;opacity:.55;
 background-image:radial-gradient(rgba(255,255,255,.17) 1px,transparent 1.3px);background-size:18px 18px;
 -webkit-mask-image:radial-gradient(ellipse at 72% 38%,#000 0%,transparent 70%);mask-image:radial-gradient(ellipse at 72% 38%,#000 0%,transparent 70%)}
.vbeam{position:absolute;left:0;right:0;top:0;height:1px;overflow:hidden;pointer-events:none}
.vbeam::after{content:"";position:absolute;top:0;left:-40%;width:40%;height:100%;
 background:linear-gradient(90deg,transparent,var(--bc),#fff,var(--bc),transparent)}
.vwave{position:absolute;left:0;bottom:0;width:200%;height:38%;z-index:-1;pointer-events:none;color:var(--bc);opacity:.55}
.vsub{display:flex;align-items:center;gap:10px;flex-wrap:wrap;font-size:11px;font-weight:600;letter-spacing:.24em;
 text-transform:uppercase;color:color-mix(in srgb,var(--bc) 55%,#ECEEF1)}
.vsub b{font-family:"SF Mono",ui-monospace,monospace;letter-spacing:.12em;padding:3px 9px;border-radius:999px;
 color:#0A0B0D;background:var(--bc);box-shadow:0 0 18px color-mix(in srgb,var(--bc) 55%,transparent)}
.vsub i{font-style:normal;opacity:.75}
.vname{font-family:"Didot","Bodoni 72","Playfair Display","Bodoni MT","Palatino Linotype",Georgia,serif;
 font-size:var(--fs,clamp(36px,5.2vw,78px));font-weight:700;line-height:1;letter-spacing:-.006em;color:var(--bc);
 perspective:700px;overflow-wrap:normal;word-break:keep-all;margin:0}
.vname .vw{display:inline-block;white-space:nowrap;opacity:0;animation:vsafe .01s 2.4s forwards}
.vname .vc{display:inline-block;color:var(--bc);transform-origin:50% 100%;will-change:auto;
 text-shadow:0 0 18px color-mix(in srgb,var(--bc) 55%,transparent),0 0 46px color-mix(in srgb,var(--bc) 28%,transparent)}
@keyframes vsafe{to{opacity:1}}
@keyframes vcin{from{opacity:0;transform:translate3d(0,85%,0) rotateX(-78deg);filter:blur(12px)}
 to{opacity:1;transform:none;filter:blur(0)}}
@keyframes vshine{0%,76%,100%{color:var(--bc);text-shadow:0 0 18px color-mix(in srgb,var(--bc) 55%,transparent),
 0 0 46px color-mix(in srgb,var(--bc) 28%,transparent)}
 84%{color:#FFFFFF;text-shadow:0 0 14px rgba(255,255,255,.75),0 0 40px var(--bc),0 0 80px color-mix(in srgb,var(--bc) 50%,transparent)}}
@keyframes vaur{0%{transform:translate3d(0,0,0) scale(1)}50%{transform:translate3d(12%,-8%,0) scale(1.16)}
 100%{transform:translate3d(-10%,7%,0) scale(.9)}}
@keyframes vbeam{0%{transform:translateX(0)}55%,100%{transform:translateX(350%)}}
@keyframes vwave{to{transform:translate3d(-50%,0,0)}}
@media (prefers-reduced-motion:no-preference){
 .vaur i{animation:vaur 17s ease-in-out infinite alternate}
 .vaur i:nth-child(2){animation-duration:23s;animation-delay:-7s}
 .vaur i:nth-child(3){animation-duration:29s;animation-delay:-13s}
 .vbeam::after{animation:vbeam 5.5s cubic-bezier(.6,0,.4,1) infinite}
 .vwave{animation:vwave 22s linear infinite}
 .vname .vc{animation:vshine 7s ease-in-out infinite;animation-delay:calc(2.6s + var(--i,0) * 90ms)}}
@media (prefers-reduced-motion:reduce){.vname .vw,.vright .vgrid{opacity:1;animation:none}}
@media (max-width:900px){.vhero{min-height:140px;padding:18px}}
.ptab{width:100%;border-collapse:collapse;font-size:12.5px}
.ptab th{font-size:10.5px;text-transform:uppercase;letter-spacing:.06em;color:#8D96A5;font-weight:700;
 padding:9px 8px;text-align:right;border-bottom:1px solid #22262D;white-space:nowrap}
.ptab th:first-child{text-align:left}
.ptab td{padding:10px 8px;text-align:right;border-bottom:1px solid #1A1D23;font-family:ui-monospace,monospace;
 font-weight:600;white-space:nowrap}
.ptab td:first-child{text-align:left;font-family:inherit}
.ptab tr.me td{background:#151922}
.ptab tr.med td{color:#8D96A5;font-weight:600;border-bottom:0}
.ptab tr.med td:first-child{color:#C4CAD4}
.vrow{display:flex;align-items:center;gap:9px;padding:6px 0;font-size:12.5px;border-top:1px solid #1C1F25}
.vrow .ic{width:19px;height:19px;flex:none;border-radius:50%;display:flex;align-items:center;
 justify-content:center;font-size:11px;font-weight:800}
.vrow .t{flex:1;color:#C4CAD4}
.vrow .n{color:#8D96A5;font-size:11.5px}
.mbar{display:grid;grid-template-columns:repeat(12,1fr);gap:4px;align-items:end;height:92px;margin-top:6px}
.mbar div{border-radius:4px 4px 0 0;position:relative}
.mlab{display:grid;grid-template-columns:repeat(12,1fr);gap:4px;font-size:10px;color:#6B7383;
 text-align:center;margin-top:4px}
.greason{font-size:11.5px;color:#8D96A5;line-height:1.6;padding:3px 0 3px 10px;border-left:2px solid #22262D}
/* ısı haritası */
.heatgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px}
.heat{min-height:78px;height:100%;border-radius:12px;padding:10px 12px;box-sizing:border-box;display:flex;
 flex-direction:column;justify-content:space-between;gap:6px;border:2px solid transparent}
.heat b{font-size:13px;color:#fff;line-height:1.25}
.heat span{font-weight:700;color:#fff;font-size:15px;font-family:ui-monospace,monospace}
.heat.sel{border-color:#ECEEF1}
.heatgrid a.plain,.cgrid a.plain{height:100%}
.cgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(124px,1fr));gap:6px}
.cgrid .heat{min-height:60px;padding:8px 10px;gap:4px}
.cgrid .heat b{font-size:12px}.cgrid .heat span{font-size:13px}
.cgrid .heat b span{display:block;font-size:10.5px;font-weight:600;opacity:.8;white-space:nowrap;overflow:hidden;
 text-overflow:ellipsis;font-family:inherit}
/* satır listeleri */
.row{display:flex;align-items:center;gap:12px;padding:10px 0;border-top:1px solid #1C1F25}
.nw{display:flex;gap:12px;padding:11px 6px;border-top:1px solid #1C1F25;text-decoration:none;
 align-items:flex-start;border-radius:10px}
.nw:hover{background:#13161C}
.nw b{font-size:13.5px;font-weight:700;line-height:1.35;display:block;color:#ECEEF1}
.nw:hover b{color:#C3D4FF}
.nw a{color:#ECEEF1;text-decoration:none}.nw a:hover{color:#C3D4FF}
.nwb{flex:1;min-width:0}
.nwm{display:block;margin-top:4px}
.nwi{width:64px;height:46px;flex:none;border-radius:8px;border:1px solid #1C1F25;background:#0C0D10;
 background-size:cover;background-position:center;display:flex;align-items:center;justify-content:center;
 font-size:11px;font-weight:800;color:#5A6372;overflow:hidden}
.nwspark{position:relative;width:84px;flex:none;display:flex;align-items:center;border-radius:10px;padding:4px;
 background:#0C0D10;overflow:hidden}
.nwspark.hasimg{height:56px}
.nwspark img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;border-radius:10px}
.nwx{color:#5A6372;font-size:13px;flex:none;align-self:center;padding-left:2px}
.nw:hover .nwx{color:#9DB8FF}
/* arama */
.sr-row{display:flex;align-items:center;gap:12px;padding:9px 4px;border-top:1px solid #1C1F25}
.sr-row .sr-main{display:flex;align-items:center;gap:12px;flex:1;min-width:0}
.sr-act{font-size:12px;font-weight:700;color:#5B8CFF;text-decoration:none;white-space:nowrap;margin-left:8px}
/* short term */
.critbar{background:#111317;border:1px solid #22262D;border-radius:18px;padding:14px 18px;display:flex;
 flex-wrap:wrap;align-items:center;gap:12px 16px}
.crit{font-family:ui-monospace,monospace;font-size:12px;padding:6px 10px;border-radius:8px;background:#0C0D10;
 border:1px solid #22262D;color:#C4CAD4}
.ficon{width:36px;height:36px;border-radius:10px;background:#0C0D10;border:1px solid #22262D;display:flex;
 align-items:center;justify-content:center}
.btlink{display:inline-flex;align-items:center;gap:6px;height:40px;padding:0 14px;border-radius:12px;
 border:1px solid #5B8CFF;color:#5B8CFF;text-decoration:none;font-size:14px;font-weight:700;margin-left:auto}
.kpi{padding:16px 18px;border-radius:14px;border:1px solid #22262D;background:#111317;display:flex;
 flex-direction:column;gap:6px;height:100%;box-sizing:border-box}
.kpi .l{font-size:12.5px;font-weight:700;color:#C4CAD4}
.kpi .v{font-family:ui-monospace,monospace;font-size:24px;font-weight:600;letter-spacing:-.02em}
.kpi .s{font-size:12px;color:#8D96A5}
.regime{padding:16px 18px;border-radius:14px;display:flex;flex-direction:column;gap:10px;height:100%;
 box-sizing:border-box}
.opp{background:#111317;border:1px solid #22262D;border-radius:18px;overflow:hidden}
.opp-scroll{overflow-x:auto}
.opp-grid{display:grid;align-items:center;gap:0 12px;min-width:820px;padding:0 14px;box-sizing:border-box;
 grid-template-columns:minmax(0,2.2fr) minmax(0,1.3fr) 86px minmax(0,1.5fr) 74px 74px 46px 104px}
.opp-grid>span{min-width:0;overflow:hidden}
.opp-grid .r{white-space:nowrap;text-align:right;justify-self:stretch}
.ai-grid{grid-template-columns:minmax(0,2.3fr) minmax(0,2fr) 88px 78px 92px 76px 48px 104px;min-width:900px}
.cellsym{display:flex;align-items:center;gap:11px;min-width:0}
.cellsym .nm{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:11.5px;color:#8D96A5;
 margin-top:2px}
.cellstk{display:flex;flex-direction:column;align-items:flex-start;gap:4px;min-width:0}
.cellstk .sub{max-width:100%;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:11.5px;
 color:#8D96A5}
.cellscore{display:flex;align-items:center;gap:8px;white-space:nowrap}
.cellscore .scorebar{margin-right:0}
a.opp-row,a.opp-row:hover,a.opp-row:visited,a.opp-row:active{text-decoration:none!important;color:#ECEEF1!important}
a.opp-row *{text-decoration:none!important}
.aist{font-size:10.5px;font-weight:800;border-radius:5px;padding:2px 7px;white-space:nowrap}
/* v5.0 \u2014 seans öncesi / sonrası kotasyonlar */
.extq{display:inline-flex;align-items:baseline;gap:6px;white-space:nowrap;font-weight:600;line-height:1.35}
.extq .exti{font-size:.92em;font-family:"Segoe UI Emoji","Noto Color Emoji",sans-serif}
.extq .extl{color:#8D96A5;font-weight:600;font-size:.92em}
.extq b{font-weight:700}
.extrow{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap}
/* v4.9 — hazır stratejiler: kural adımları + teyit listesi */
.strat-pick-l{font-size:10.5px;font-weight:700;letter-spacing:.07em;text-transform:uppercase;color:#8D96A5}
.strat-box{background:var(--panel2);border:1px solid var(--border);border-radius:16px;padding:14px 16px;
 margin:0 0 16px 0;box-sizing:border-box;width:100%}
.strat-hd{display:flex;align-items:flex-start;gap:12px;margin-bottom:12px}
.strat-hd b{font-size:14.5px}
.strat-hd .small{line-height:1.5;margin-top:2px}
.strat-ic{flex:none;width:38px;height:38px;border-radius:12px;display:grid;place-items:center;font-size:19px;
 background:color-mix(in srgb,var(--acc) 16%,transparent);border:1px solid color-mix(in srgb,var(--acc) 40%,transparent)}
.strat-steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px}
.strat-step{display:flex;gap:10px;align-items:flex-start;padding:10px 12px;border-radius:12px;min-width:0;
 background:color-mix(in srgb,var(--c) 8%,transparent);border:1px solid color-mix(in srgb,var(--c) 34%,transparent);
 border-left:4px solid var(--c)}
.strat-step .n{flex:none;width:20px;height:20px;border-radius:50%;display:grid;place-items:center;font-size:11px;
 font-weight:800;color:#0A0B0D;background:var(--c)}
.strat-step b{display:block;font-size:12.5px;margin-bottom:3px}
.strat-step span{font-size:12px;line-height:1.5}
.strat-step div{min-width:0;overflow-wrap:anywhere;font-size:12px;line-height:1.5}
.strat-step div span{color:#8D96A5}
.ck-top{display:flex;align-items:center;gap:12px;margin:2px 0 10px 0}
.ck-score{flex:none;display:flex;align-items:baseline;gap:2px;padding:6px 11px;border-radius:12px;
 background:color-mix(in srgb,var(--c) 12%,transparent);border:1px solid color-mix(in srgb,var(--c) 42%,transparent)}
.ck-score b{font-family:ui-monospace,monospace;font-size:20px;font-weight:800;color:var(--c);line-height:1.1}
.ck-score span{font-size:11px;color:#8D96A5}
.ck-lab{display:flex;justify-content:space-between;align-items:baseline;gap:8px;flex-wrap:wrap;font-size:12.5px}
.ck-lab span{font-size:11.5px;color:#8D96A5}
.ck-bar{height:6px;border-radius:4px;background:var(--border);margin-top:7px;overflow:hidden}
.ck-bar i{display:block;height:6px;border-radius:4px}
.ck-grp{font-size:10.5px;font-weight:700;letter-spacing:.07em;text-transform:uppercase;color:#8D96A5;
 margin:12px 0 4px 0}
table.cmp tr.sel td{background:color-mix(in srgb,var(--acc) 9%,transparent);font-weight:700}
.ck-row{display:flex;align-items:flex-start;gap:8px;padding:6px 0;border-top:1px solid var(--border);font-size:12px;
 line-height:1.45}
.ck-ic{flex:none;width:17px;height:17px;border-radius:50%;border:1.5px solid;display:grid;place-items:center;
 font-size:10px;font-weight:800;line-height:1;margin-top:1px}
.ck-n{flex:1 1 46%;min-width:0;font-weight:600;overflow-wrap:anywhere}
.ck-v{flex:1 1 54%;min-width:0;text-align:right;overflow-wrap:anywhere}
[class*="st-key-aick_"]{margin-top:4px}
.funnel{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:8px;margin:6px 0 16px 0;width:100%}
/* v4.6 — rejim uyarısı: rozetlerin altında, alttaki kutulardan 16 px uzakta */
.regime-warn{display:flex;align-items:flex-start;gap:10px;margin:4px 0 16px 0;padding:12px 16px;border-radius:14px;
 font-size:13px;line-height:1.55;color:#F5D48A;background:rgba(245,181,68,.10);border:1px solid rgba(245,181,68,.40);
 box-sizing:border-box;width:100%;overflow-wrap:break-word}
.mvchip{display:inline-block;margin-left:6px;padding:0 5px;border-radius:5px;font-size:9.5px;font-weight:700;
 letter-spacing:.3px;color:#9AA3B2;background:rgba(154,163,178,.14);vertical-align:2px}
.mvsub{font-size:10.5px;margin-top:3px;display:flex;gap:7px;justify-content:flex-end;flex-wrap:wrap;white-space:nowrap}
.mvlist{max-height:640px;overflow-y:auto;padding-right:2px}
.etag2{margin-right:5px;padding:0 4px;border-radius:4px;font-size:8.5px;font-weight:800;letter-spacing:.3px;
 color:#A78BFA;background:rgba(167,139,250,.15);line-height:13px;display:inline-block;vertical-align:1px}
.etag2.mega{color:#22D3EE;background:rgba(34,211,238,.13)}
.estar{margin-left:3px;color:#F5B544;font-size:10px}
.sidechip{display:inline-block;margin-left:5px;padding:0 5px;border-radius:5px;font-size:9.5px;font-weight:800;
 letter-spacing:.3px;color:#F87171;background:rgba(248,113,113,.14);vertical-align:1px}
.regime-warn .rw-ic{flex:none;font-size:15px;line-height:1.35;color:#F5B544}
.funnel div{background:#0C0D10;border:1px solid #22262D;border-radius:12px;padding:9px 13px;font-size:12px;
 min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
@media (max-width:900px){.funnel{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media (max-width:520px){.funnel{grid-template-columns:repeat(2,minmax(0,1fr))}}
.ai-tags{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-top:10px}
.ai-tag{font-size:12px;font-weight:700;color:#ECEEF1;border-radius:8px;padding:4px 10px;
 background:color-mix(in srgb,var(--acc) 14%,transparent);border:1px solid color-mix(in srgb,var(--acc) 38%,transparent)}
.funnel b{display:block;font-family:ui-monospace,monospace;font-size:15px;font-weight:700;color:#ECEEF1}
.plan{display:grid;grid-template-columns:repeat(2,1fr);gap:8px;margin:8px 0}
.planrow{display:flex;align-items:center;gap:8px;padding:7px 0;border-top:1px solid #1C1F25;font-size:12.5px}
.planrow .l{color:#8D96A5;flex:1}
.planrow .v{font-family:ui-monospace,monospace;font-weight:600}
.opp-head{font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:#8D96A5;padding-top:12px;
 padding-bottom:10px}
.opp-row{border-top:1px solid #1A1D23;padding-top:8px;padding-bottom:8px;font-size:13px;color:#ECEEF1;
 text-decoration:none}
.opp-row:hover{background:#141820}
.opp-row.sel{background:#151922;box-shadow:inset 3px 0 0 #5B8CFF}
.r{text-align:right;font-family:ui-monospace,monospace}
.scorebar{width:52px;height:6px;border-radius:3px;background:#22262D;overflow:hidden;display:inline-block;
 vertical-align:middle;margin-right:8px}
.opp-foot{border-top:1px solid #1C1F25;padding:12px 18px;display:flex;flex-wrap:wrap;gap:16px;font-size:12px;
 color:#8D96A5}
.tile{background:#0C0D10;border-radius:12px;padding:10px 12px;display:flex;flex-direction:column;gap:2px}
.tile .k{font-size:11px;color:#8D96A5}
.tile .v{font-family:ui-monospace,monospace;font-size:14.5px;font-weight:600}
.chk{display:flex;align-items:center;gap:10px;padding:8px 0;border-top:1px solid #1C1F25;font-size:13px}
.chk .ic{width:20px;height:20px;flex:none;border-radius:50%;display:flex;align-items:center;justify-content:center;
 font-size:11px;font-weight:900}
.jt{width:100%;border-collapse:collapse;font-size:13px;min-width:760px}
.jt th{font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:#8D96A5;font-weight:600;
 padding:10px 7px;text-align:right;white-space:nowrap}
.jt td{padding:10px 7px;border-top:1px solid #1A1D23;text-align:right;font-family:ui-monospace,monospace;
 white-space:nowrap}
.jt th:first-child,.jt td:first-child{text-align:left;padding-left:18px}
.prog{position:relative;width:130px;height:6px;border-radius:3px;
 background:linear-gradient(90deg,rgba(248,113,113,.35),rgba(52,211,153,.35));display:inline-block}
.prog span{position:absolute;top:-4px;width:14px;height:14px;border-radius:50%;background:#ECEEF1;
 border:3px solid #111317;box-sizing:border-box}
/* backtest */
.step{display:flex;align-items:center;gap:10px;margin:2px 0 8px 0}
.stepno{width:24px;height:24px;border-radius:50%;background:#1A1D23;display:inline-flex;align-items:center;
 justify-content:center;font-family:ui-monospace,monospace;font-size:12px;font-weight:600;color:#5B8CFF}
.step b{font-size:14px;font-weight:800}
.boxlbl{font-size:11px;font-weight:700;color:#8D96A5;text-transform:uppercase;letter-spacing:.06em}
.legend{display:flex;flex-wrap:wrap;gap:14px;font-size:12px;color:#C4CAD4;align-items:center}
.legend i{display:inline-block;width:14px;height:3px;border-radius:2px;margin-right:6px;vertical-align:middle}
.tt-wrap{max-height:460px;overflow:auto}
/* takvim */
.cal-row{display:flex;align-items:center;gap:12px;padding:10px 6px;border-top:1px solid #1C1F25;font-size:13px}
.cal-row.next{background:#141820}
.dots{display:flex;gap:3px;width:40px;flex:none}
.dots i{width:9px;height:4px;border-radius:2px;display:block}
/* haber */
.feat{background:#111317;border:1px solid #22262D;border-radius:16px;overflow:hidden}
.feat .img{height:210px;background:#0C0D10;display:flex;align-items:center;justify-content:center;color:#3A404A;
 font-size:12px;overflow:hidden;position:relative}
.feat .img img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;color:transparent}
.feat .img img::after{content:"";position:absolute;inset:0;background:#0C0D10}
.feat a{color:#ECEEF1;text-decoration:none}
/* v5.18 — Top-Meldungen: 3–4 große Karten untereinander (erste mit großem Bild, weitere etwas kompakter) */
.toplist{display:flex;flex-direction:column;gap:12px}
.feat .fbody{padding:16px 18px}
.feat .ftitle{font-size:20px;line-height:1.3;display:block}
.feat .fsum{margin-top:8px;line-height:1.55;display:-webkit-box;-webkit-line-clamp:5;-webkit-box-orient:vertical;
 overflow:hidden}
.feat.sm .img{height:150px}
.feat.sm .fbody{padding:14px 16px}
.feat.sm .ftitle{font-size:17px}
.feat.sm .fsum{-webkit-line-clamp:3;font-size:13px}
.topk{font-size:10.5px;font-weight:800;letter-spacing:.09em;text-transform:uppercase;color:#0A0B0D;background:#5B8CFF;
 border-radius:6px;padding:2px 8px}
/* segment kontrol renkleri (tasarım: mavi aktif pill) */
[data-testid="stBaseButton-segmented_controlActive"]{background:#5B8CFF!important;color:#0A0B0D!important;
 border-color:#5B8CFF!important}
[data-testid="stBaseButton-segmented_control"]{background:#0C0D10;color:#A3ABB8;border-color:#22262D}
/* v4.2 — quarter drill-down (valuation page) */
.fd-head{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap}
.fd-cat{font-size:20px;font-weight:800;letter-spacing:-.01em}
.fd-fy{font-size:15px;font-weight:700;color:#5B8CFF}
.fd-tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:8px;margin-top:6px}
.fdtab td,.fdtab th{padding:8px 10px}
.fdtab th{font-size:12.5px}
.fdtab tr.qsub td{font-size:11.5px;color:#8D96A5;padding-top:3px;padding-bottom:3px}
.fdtab tr.qsub td:first-child{padding-left:22px}
[class*="st-key-fd_close_"] button{white-space:nowrap}
/* v4.1 — compact earnings strip (sits directly under the chart) */
.earn-wrap{display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));gap:6px;margin:6px 0 0 0}
.earn-box{background:#0C0D10;border:1px solid #22262D;border-radius:9px;padding:6px 9px;font-size:11.5px;
 line-height:1.35;min-width:0;display:flex;flex-direction:column;gap:1px}
.earn-top{display:flex;justify-content:space-between;align-items:center;gap:8px}
.earn-k{font-size:9.5px;font-weight:800;letter-spacing:.09em;color:#8D96A5}
.earn-cd{font-size:11px;font-weight:800;color:#C4CAD4}
.earn-date{font-size:13px;font-weight:800;letter-spacing:-.01em}
.earn-date-sm{font-size:11.5px;font-weight:600;color:#A3ABB8}
.earn-sub{font-size:10.5px;color:#8D96A5;font-weight:500}
.earn-none{font-size:11px;color:#8D96A5}
.earn-f{display:flex;flex-wrap:wrap;gap:2px 14px;margin-top:2px;padding-top:3px;border-top:1px solid #1C1F25}
.earn-i{font-size:11.5px;font-family:ui-monospace,monospace;white-space:nowrap;cursor:help}
.earn-i i{font-style:normal;font-family:inherit;color:#8D96A5;margin-right:4px;font-size:10.5px}
.earn-v{font-size:11px;font-weight:900;letter-spacing:.07em;border:1px solid;border-radius:6px;padding:0 8px}
.earn-src{font-size:10px;margin:2px 0 0 2px}
.earn-hot{border:1.5px solid #F87171;background:rgba(248,113,113,.09)}
.earn-hot,.earn-hot *{color:#F87171 !important}
.earn-hot .earn-cd{background:#F87171;color:#0A0B0D !important;border-radius:5px;padding:0 7px;font-size:11px}
.earn-hot .earn-f{border-top-color:rgba(248,113,113,.28)}
/* v4.0 — weekly earnings calendar */
.ecal-wrap{overflow-x:auto;margin-top:8px}
.ecal{display:grid;grid-template-columns:repeat(5,minmax(186px,1fr));gap:8px;min-width:900px}
.eday{background:#0C0D10;border:1px solid #1C1F25;border-radius:12px;overflow:hidden;min-width:0}
.eday.etoday{border-color:#5B8CFF;box-shadow:inset 0 2px 0 #5B8CFF}
.eday.epast{opacity:.82}
.eday-h{display:flex;align-items:baseline;gap:7px;padding:8px 10px;border-bottom:1px solid #1C1F25;font-size:13px}
.eday-h span{color:#8D96A5;font-size:12px}
.eday-h .etag{background:#5B8CFF;color:#0A0B0D;font-weight:800;font-size:10px;border-radius:5px;padding:1px 6px}
.eday-h .ecount{margin-left:auto;font-size:10.5px}
.eslots{display:grid;grid-template-columns:1fr 1fr}
.eslot{padding:6px 6px 8px 6px;min-width:0}
.eslot+.eslot{border-left:1px solid #1C1F25}
.eslot-h{font-size:10px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;color:#8D96A5;
 padding:2px 2px 6px 2px;white-space:nowrap}
.esun{color:#F5B544}.emoon{color:#C4B5FD}
a.eco{display:flex;flex-direction:column;gap:0;padding:3px 4px;border-radius:8px;text-decoration:none;
 color:#ECEEF1;border:1px solid transparent;min-width:0;line-height:1.3}
a.eco+a.eco{margin-top:2px}
a.eco:hover{background:#171A1F;border-color:#2A2F38}
a.eco .ecotop{display:flex;align-items:center;gap:6px;min-width:0}
a.eco .et{font-family:ui-monospace,monospace;font-size:12px;font-weight:700;overflow:hidden;text-overflow:ellipsis}
a.eco .esub{font-size:10px;color:#8D96A5;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
a.eco .eres{margin-left:auto;font-size:11px;flex:none}
.enone{color:#3A404A;font-size:12px;padding:4px}
.emore summary{cursor:pointer;font-size:11px;color:#5B8CFF;font-weight:700;padding:4px;list-style:none}
.emore summary::-webkit-details-marker{display:none}
.etbd{border-top:1px solid #1C1F25;padding:6px 8px;font-size:11px;display:flex;flex-wrap:wrap;gap:2px 4px;align-items:center}
.etbd a.eco{padding:1px 3px;flex-direction:row;align-items:center;gap:4px}
.etbd a.eco+a.eco{margin-top:0}
.etbd .av,.etbd .esub{display:none}
/* v4.0 — Short Term flow + sentiment */
.flow-r{display:flex;align-items:center;gap:8px;flex-wrap:wrap;padding:5px 0;border-top:1px solid #1C1F25;font-size:12.5px}
.flow-r .aist{flex:none}
.ovsw{display:inline-block;width:9px;height:9px;border-radius:2px;margin:0 1px -1px 0;vertical-align:baseline}
.ovkey{font-weight:800}
.sent-bar{position:relative;height:8px;border-radius:6px;margin:12px 0 4px 0;
 background:linear-gradient(90deg,#F87171 0%,#3A404A 50%,#3DDC97 100%)}
.sent-mid{position:absolute;left:50%;top:-3px;width:1px;height:14px;background:#8D96A5}
.sent-dot{position:absolute;top:-5px;width:18px;height:18px;border-radius:50%;margin-left:-9px;border:3px solid #0A0B0D}
.sent-tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:6px;margin-top:8px}
a.sent-post{display:flex;align-items:baseline;gap:7px;padding:4px 0;border-top:1px solid #1C1F25;font-size:12px;
 color:#C4CAD4;text-decoration:none}
a.sent-post:hover .sp-t{text-decoration:underline}
a.sent-post .sp-t{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
/* v4.2 — sentiment overall + hype */
.mp-sub{display:flex;align-items:center;gap:8px;padding:2px 0}
.mp-sub .mp-k{font-size:12px;font-weight:700;min-width:74px}
.mp-sub .mp-bar{flex:1;min-width:60px}
.mp-sub .mp-bar .sent-bar{margin:6px 0}
.mp-sub .sent-dot{width:12px;height:12px;top:-3px;margin-left:-6px;border-width:2px}
.hype-meter{position:relative;display:grid;grid-template-columns:22fr 20fr 20fr 18fr 20fr;gap:3px;height:10px;
 margin:12px 0 4px 0}
.hype-meter span{border-radius:3px}
.hype-meter i{position:absolute;top:-5px;width:4px;height:20px;margin-left:-2px;border-radius:2px;background:#ECEEF1;
 box-shadow:0 0 0 2px #0A0B0D}
.hy-d{display:flex;gap:8px;align-items:baseline;font-size:12px;padding:3px 0;border-top:1px solid #1C1F25}
.hy-d .hy-s{font-family:ui-monospace,monospace;font-weight:800;min-width:24px;text-align:right}
.hype-banner{display:flex;gap:10px;align-items:center;padding:9px 13px;margin:2px 0 8px 0;border-radius:10px;
 border:1px solid var(--hc);background:linear-gradient(90deg,color-mix(in srgb,var(--hc) 22%,transparent),transparent);
 font-size:13px;color:#ECEEF1}
.hype-banner .hb-ic{font-size:18px}
.hype-banner.viral{animation:hypeglow 1.6s ease-in-out infinite}
@keyframes hypeglow{0%,100%{box-shadow:0 0 0 0 color-mix(in srgb,var(--hc) 0%,transparent)}
 50%{box-shadow:0 0 18px 2px color-mix(in srgb,var(--hc) 55%,transparent)}}
.hype-pulse{animation:hypeblink 1.4s ease-in-out infinite}
@keyframes hypeblink{0%,100%{opacity:1}50%{opacity:.55}}
@media (prefers-reduced-motion:reduce){.hype-banner.viral,.hype-pulse{animation:none}}
.ntypes{display:flex;flex-wrap:wrap;gap:5px;margin:6px 0 2px 0}
.ntypes span{font-size:10.5px;font-weight:700;border:1px solid;border-radius:20px;padding:1px 7px}
.ntag{flex:none;font-size:9.5px;font-weight:800;text-transform:uppercase;letter-spacing:.3px;min-width:44px}
/* v4.0 — footer / Impressum */
.pfoot{margin-top:26px;border-top:1px solid #1C1F25;padding:16px 2px 6px 2px;display:grid;
 grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px 28px;font-size:12px;line-height:1.55;color:#8D96A5}
.pfoot h4{margin:0 0 4px 0;font-size:12px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;color:#C4CAD4}
.pfoot a{color:#5B8CFF;text-decoration:none}
.pfoot .pf-copy{grid-column:1/-1;border-top:1px solid #1C1F25;padding-top:8px;font-size:11px}
/* v4.0 — compact layout: smaller vertical gaps between boxes (most visible on laptops) */
.block-container{padding-top:2.4rem !important;padding-bottom:1.6rem !important}
[data-testid="stHorizontalBlock"]{gap:.75rem !important}
[data-testid="stExpander"] details{margin:0}
[data-testid="stPlotlyChart"]{margin-bottom:0}
/* v4.6 — üst üste binmeyi kökten önle: Streamlit her markdown kutusuna negatif alt boşluk verir (paragraf
   boşluğunu telafi için). HTML bloklarında paragraf yok → sonraki öğe yukarı çekilir ve sıkı aralıkla içeri girer.
   Kutu boşluğu sıfır + son paragrafın boşluğu sıfır = öğeler arası mesafe her yerde tam olarak blok aralığı. */
[data-testid="stMarkdownContainer"],[data-testid="stCaptionContainer"]{margin-bottom:0 !important}
[data-testid="stMarkdownContainer"]>p:last-child,[data-testid="stMarkdownContainer"]>div:last-child>p:last-child,
[data-testid="stCaptionContainer"]>p:last-child{margin-bottom:0 !important}
[data-testid="stMarkdownContainer"]{overflow-wrap:break-word}
[data-testid="stColumn"],[data-testid="column"]{min-width:0}
[data-testid="stVerticalBlock"]{gap:.75rem !important}
[data-testid="stCaptionContainer"]{margin-top:2px}
.sec-head{margin:2px 0 6px 0}
.page-title{font-size:26px;margin:0 0 2px 0}
.hdr-line{margin:4px 0 8px 0}
/* boxes that share a row end at the same height (no holes under the shorter one) */
[data-testid="stColumn"]{display:flex;flex-direction:column}
[data-testid="stColumn"]>[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stColumn"]>[data-testid="stVerticalBlockBorderWrapper"]>div{flex:1 1 auto;display:flex;flex-direction:column}
[data-testid="stColumn"]>[data-testid="stVerticalBlockBorderWrapper"]>div>[data-testid="stVerticalBlock"]{flex:1 1 auto}
[data-testid="stColumn"]>[data-testid="stVerticalBlockBorderWrapper"]>div>[data-testid="stVerticalBlock"]>[data-testid="stVerticalBlockBorderWrapper"]:last-child{flex:1 1 auto}
[data-testid="stColumn"]>[data-testid="stVerticalBlock"]{flex:1 1 auto}
[data-testid="stColumn"]>[data-testid="stVerticalBlock"]>[data-testid="stLayoutWrapper"]:last-child{flex:1 1 auto;display:flex;flex-direction:column}
[data-testid="stColumn"]>[data-testid="stVerticalBlock"]>[data-testid="stLayoutWrapper"]:last-child>[data-testid="stVerticalBlock"]{flex:1 1 auto}
@media (max-height:900px),(max-width:1600px){
 .block-container{padding-top:1.9rem !important}
 [data-testid="stVerticalBlock"]{gap:.65rem !important}
 .page-title{font-size:23px}
 .tile{padding:8px 10px}
}
/* ============ v4.3 — design refresh: colourful rings, rounder cards, side menu ============ */
:root{--acc:#5B8CFF;--acc2:#A78BFA;--panel:#111317;--panel2:#0C0D10;--border:#22262D;
 --ring:linear-gradient(135deg,rgba(91,140,255,.55),rgba(167,139,250,.30) 38%,rgba(34,211,238,.26) 68%,rgba(61,220,151,.45))}
.block-container{max-width:1640px}
/* cards: gradient ring + soft depth */
div[data-testid="stVerticalBlockBorderWrapper"]{border:1px solid transparent !important;border-radius:20px !important;
 background:linear-gradient(var(--panel),var(--panel)) padding-box,var(--ring) border-box !important;
 box-shadow:0 1px 0 rgba(255,255,255,.035) inset,0 18px 40px -28px rgba(0,0,0,.75);transition:box-shadow .25s ease}
div[data-testid="stVerticalBlockBorderWrapper"]:hover{box-shadow:0 1px 0 rgba(255,255,255,.05) inset,
 0 18px 44px -26px color-mix(in srgb,var(--acc) 55%,transparent)}
div[data-testid="stVerticalBlockBorderWrapper"] div[data-testid="stVerticalBlockBorderWrapper"]{border-radius:16px !important;
 background:var(--panel2) !important;border:1px solid color-mix(in srgb,var(--acc) 22%,var(--border)) !important;box-shadow:none}
.opp,.idx,.feat,.kpi,.critbar,.wll{border:1px solid transparent !important;border-radius:18px;
 background:linear-gradient(var(--panel),var(--panel)) padding-box,var(--ring) border-box !important}
.tile,.card,.nwi{border:1px solid color-mix(in srgb,var(--acc) 20%,var(--border));border-radius:14px}
.tile:hover,.card:hover,.nwi:hover{border-color:color-mix(in srgb,var(--acc) 55%,var(--border))}
.regime{border-radius:18px !important}
/* headings */
.page-title{background:linear-gradient(92deg,#ECEEF1 0%,color-mix(in srgb,var(--acc) 70%,#ECEEF1) 55%,color-mix(in srgb,var(--acc2) 75%,#ECEEF1) 100%);
 -webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;color:transparent;display:inline-block}
.panel-title{display:inline-flex;align-items:center;gap:8px}
.panel-title::before{content:"";width:4px;height:15px;border-radius:3px;flex:none;
 background:linear-gradient(180deg,var(--acc),var(--acc2))}
.sec-no{color:var(--acc);background:color-mix(in srgb,var(--acc) 14%,transparent);border-radius:7px;padding:3px 7px}
.hdr-line{border:0;height:1px;background:linear-gradient(90deg,transparent,color-mix(in srgb,var(--acc) 60%,transparent),
 color-mix(in srgb,var(--acc2) 45%,transparent),transparent)}
.dot-live{box-shadow:0 0 0 3px color-mix(in srgb,var(--acc) 22%,transparent)}
/* controls */
[data-testid="stBaseButton-secondary"],[data-testid="stBaseButton-primary"],[data-testid="stPopover"] button,
[data-testid="stDownloadButton"] button{border-radius:12px !important;transition:all .15s ease}
[data-testid="stBaseButton-secondary"]{border-color:color-mix(in srgb,var(--acc) 26%,var(--border)) !important}
[data-testid="stBaseButton-secondary"]:hover{border-color:var(--acc) !important;color:#ECEEF1 !important;
 box-shadow:0 0 0 3px color-mix(in srgb,var(--acc) 16%,transparent)}
[data-testid="stBaseButton-primary"]{border:0 !important;color:#0A0B0D !important;font-weight:700 !important;
 background:linear-gradient(135deg,var(--acc),var(--acc2)) !important}
[data-testid="stBaseButton-primary"]:hover{filter:brightness(1.08);box-shadow:0 8px 22px -10px var(--acc)}
[data-baseweb="input"],[data-baseweb="base-input"],[data-baseweb="select"]>div,[data-baseweb="textarea"],
[data-testid="stNumberInputContainer"]{border-radius:12px !important}
/* v5.12: Auswahlmenüs = reine Klick-Menüs (kein Textcursor, kein Tippen) — außer „Company“ (neue Ticker) */
[data-baseweb="select"]>div,[data-baseweb="select"] input{cursor:pointer !important}
[data-baseweb="select"] input{caret-color:transparent !important;user-select:none}
.st-key-rc_pick [data-baseweb="select"] input{caret-color:auto !important;cursor:text !important;user-select:auto}
[data-baseweb="input"]:focus-within,[data-baseweb="select"]>div:focus-within,[data-testid="stNumberInputContainer"]:focus-within{
 border-color:var(--acc) !important;box-shadow:0 0 0 3px color-mix(in srgb,var(--acc) 18%,transparent)}
[data-testid="stBaseButton-segmented_control"],[data-testid="stBaseButton-segmented_controlActive"]{border-radius:999px !important}
[data-testid="stBaseButton-segmented_controlActive"]{background:linear-gradient(135deg,color-mix(in srgb,var(--acc) 30%,var(--panel2)),
 color-mix(in srgb,var(--acc2) 26%,var(--panel2))) !important;border-color:var(--acc) !important;color:#ECEEF1 !important}
[data-testid="stExpander"] details{border-radius:16px !important;border-color:color-mix(in srgb,var(--acc) 24%,var(--border)) !important;
 overflow:hidden}
[data-testid="stExpander"] summary:hover{color:var(--acc)}
[data-testid="stPopoverBody"],[data-baseweb="popover"]>div{border-radius:16px !important}
.badge,.chip{border-radius:8px}
::-webkit-scrollbar{width:10px;height:10px}
::-webkit-scrollbar-thumb{background:color-mix(in srgb,var(--acc) 28%,#2A2F37);border-radius:8px;border:2px solid transparent;
 background-clip:padding-box}
::-webkit-scrollbar-track{background:transparent}
/* side menu */
section[data-testid="stSidebar"]{background:linear-gradient(180deg,var(--panel) 0%,var(--panel2) 100%) !important;
 border-right:1px solid color-mix(in srgb,var(--acc) 26%,var(--border))}
section[data-testid="stSidebar"][aria-expanded="true"]{width:236px !important;min-width:236px !important;max-width:236px !important}
[data-testid="stSidebarHeader"]{height:2.4rem;padding:.35rem .6rem 0 .6rem}
[data-testid="stSidebarUserContent"]{padding:0 12px 18px 12px}
a.side-brand{display:flex;align-items:center;gap:10px;font-weight:800;font-size:20px;letter-spacing:-.02em;color:#ECEEF1;
 text-decoration:none;padding:0 6px 14px 6px;margin-bottom:6px;border-bottom:1px dashed color-mix(in srgb,var(--acc) 30%,var(--border))}
.side-grp{font-size:11px;color:#6B7383;margin:16px 8px 6px 8px;letter-spacing:.03em}
.navbar.side{flex-direction:column;flex-wrap:nowrap;gap:3px}
.navbar.side a{display:flex;align-items:center;gap:11px;padding:9px 11px;border-radius:12px;font-size:14px;font-weight:600;
 color:#A3ABB8;border:1px solid transparent;transition:all .15s ease}
.navbar.side a svg{flex:none;opacity:.85}
.navbar.side a:hover{color:#ECEEF1;background:color-mix(in srgb,var(--acc) 9%,transparent)}
.navbar.side a.active{color:#ECEEF1;font-weight:700;
 background:linear-gradient(color-mix(in srgb,var(--acc) 12%,var(--panel2)),color-mix(in srgb,var(--acc) 12%,var(--panel2))) padding-box,
 var(--ring) border-box;box-shadow:0 10px 22px -16px var(--acc)}
.navbar.side a.active svg{color:var(--acc);opacity:1}
a.side-card,div.side-card{display:flex;flex-direction:column;gap:2px;margin:20px 2px 0 2px;padding:12px 13px;border-radius:16px;
 text-decoration:none;color:#ECEEF1;border:1px solid transparent;min-height:92px;box-sizing:border-box;
 background:linear-gradient(var(--panel2),var(--panel2)) padding-box,var(--ring) border-box}
div.side-card.ib{margin-top:14px;margin-bottom:0}   /* v5.64: gleicher Abstand wie zur AI-Karte darunter (.ai-card 14px) */
.side-card .sc-k{font-size:11px;color:#8D96A5}
.side-card b{font-size:18px}
.side-card .sc-sub{font-size:11.5px;color:#8D96A5;line-height:1.35}
.side-card .sc-b{font-size:11.5px;color:#8D96A5;display:flex;align-items:center;gap:6px;margin-top:4px}
.side-card .sc-b i{width:7px;height:7px;border-radius:50%;background:#4A515C;display:inline-block;flex:none}
.side-card .sc-b i.on{background:#3DDC97;box-shadow:0 0 0 3px rgba(61,220,151,.2)}
.side-card .sc-b i.warn{background:#F5B544;box-shadow:0 0 0 3px rgba(245,181,68,.2)}
.hdr.top{display:none;margin-bottom:6px}
@media (max-width:820px){.hdr.top{display:flex}}
/* bots + demo */
.bchip{font-size:11px;font-weight:700;border-radius:999px;padding:3px 10px;color:var(--c);
 background:color-mix(in srgb,var(--c) 14%,transparent);border:1px solid color-mix(in srgb,var(--c) 40%,transparent);white-space:nowrap}
table.bt{min-width:560px}
table.bt td{vertical-align:middle}
.jt.dvb,.jt.dvg{min-width:0}
.jt.dvb td{padding-left:6px;padding-right:6px}
.jt.dvg td{white-space:normal}
.jt.pl{min-width:980px}
table.bt td:first-child{white-space:normal;font-family:"Source Sans 3","Source Sans Pro",system-ui,sans-serif;font-size:14px}
table.bt .bsub{font-family:"Source Sans 3","Source Sans Pro",system-ui,sans-serif}
.bsub{display:block;font-size:11px;color:#8D96A5;font-weight:500;font-family:inherit}
.bnote{max-width:300px;white-space:normal;line-height:1.35}
.bot-ic{width:32px;height:32px;border-radius:50%;flex:none;display:inline-flex;align-items:center;justify-content:center;
 font-size:15px;background:color-mix(in srgb,var(--c) 22%,transparent);border:1px solid color-mix(in srgb,var(--c) 55%,transparent)}
.bstat{font-size:11.5px;font-weight:800;border-radius:8px;padding:4px 10px;font-family:inherit}
.bstat.on{color:#3DDC97;background:rgba(61,220,151,.13);border:1px solid rgba(61,220,151,.35)}
.bstat.off{color:#F87171;background:rgba(248,113,113,.12);border:1px solid rgba(248,113,113,.32)}
.blog{display:flex;gap:9px;align-items:baseline;font-size:12px;padding:4px 0;border-top:1px solid #1C1F25;flex-wrap:wrap}
.bp-k{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:4px 0}
.bp-k div{display:flex;flex-direction:column;gap:1px}
.bp-k b{font-size:14px}
.alloc{display:flex;align-items:center;gap:16px;flex-wrap:wrap;margin-top:8px}
.al-ring{width:148px;height:148px;border-radius:50%;flex:none;display:flex;align-items:center;justify-content:center;
 box-shadow:0 0 30px -10px var(--acc)}
.al-hole{width:104px;height:104px;border-radius:50%;background:var(--panel);display:flex;flex-direction:column;
 align-items:center;justify-content:center;gap:1px}
.al-hole b{font-size:15px}
.al-leg{flex:1 1 150px;min-width:150px;display:flex;flex-direction:column;gap:4px}
.al-r{display:flex;align-items:center;gap:7px;font-size:12px}
.al-d{width:9px;height:9px;border-radius:3px;flex:none}
.al-n{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:600}
.al-p{font-size:11px;min-width:30px;text-align:right}
.demo-tiles{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-bottom:6px}
.demo-tiles .tile{min-width:0;min-height:64px;justify-content:center;box-sizing:border-box}
.demo-tiles .tile .k{display:flex;align-items:baseline;justify-content:space-between;gap:6px;white-space:nowrap}
.demo-tiles .tile .k i{font-style:normal;font-size:10.5px;color:#6B7383;overflow:hidden;text-overflow:ellipsis}
.demo-tiles .tile .v{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
@media (max-width:640px){.demo-tiles{grid-template-columns:repeat(2,minmax(0,1fr))}}
.demo-eq{font-size:26px;font-weight:800;letter-spacing:-.02em;margin-top:6px}
.demo-kv{display:flex;justify-content:space-between;font-size:12.5px;padding:5px 0;border-top:1px solid #1C1F25;color:#8D96A5}
.demo-kv b{color:#ECEEF1}
.hd{padding-bottom:4px}
[data-testid="stMarkdownContainer"]:has(.hd){margin-bottom:0 !important}
.set-lab{font-size:12px;font-weight:600;color:#8D96A5;padding:8px 0 6px 0;line-height:1.35}
.picks{display:flex;flex-wrap:wrap;gap:6px;align-items:center;font-size:11.5px;margin:2px 0 6px 0}
.picks a{font-weight:700;font-family:ui-monospace,monospace;color:#A3ABB8;text-decoration:none;border-radius:999px;
 padding:3px 10px;border:1px solid color-mix(in srgb,var(--acc) 22%,var(--border))}
.picks a:hover,.picks a.on{color:#ECEEF1;border-color:var(--acc);background:color-mix(in srgb,var(--acc) 14%,transparent)}
.oquote{display:flex;flex-wrap:wrap;gap:8px 22px;align-items:center;font-size:12.5px;color:#8D96A5;border-radius:12px;
 padding:9px 12px;background:var(--panel2);border:1px solid color-mix(in srgb,var(--acc) 22%,var(--border))}
.oquote b{color:#ECEEF1}
table.pos{width:100%;min-width:560px;border-collapse:separate;border-spacing:0;font-size:13px}
table.pos th{font-size:10.5px;letter-spacing:.07em;text-transform:uppercase;color:#6B7383;font-weight:700;
 text-align:right;padding:8px 7px;border-bottom:1px solid #22262D;white-space:nowrap}
table.pos td{padding:13px 7px;border-bottom:1px solid #1A1D23;text-align:right;white-space:nowrap;
 font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-variant-numeric:tabular-nums;color:#ECEEF1;vertical-align:middle}
table.pos .l{text-align:left}
table.pos td.dim{color:#8D96A5}
table.pos tbody tr:hover td{background:color-mix(in srgb,var(--acc) 6%,transparent)}
table.pos tfoot td{border-bottom:0;border-top:1px solid #22262D;font-weight:700;color:#8D96A5;padding-top:11px}
table.pos tfoot td:not(.l){color:#ECEEF1}
.pos-sym{display:flex;align-items:center;gap:11px;font-family:"Source Sans 3","Source Sans Pro",system-ui,sans-serif}
.pos-sym b{display:block;font-size:14px;line-height:1.2}
.pos-sym i{display:block;font-style:normal;font-size:11px;color:#8D96A5;line-height:1.25}
.pos-by{font-family:"Source Sans 3","Source Sans Pro",system-ui,sans-serif;font-size:12px;color:#A3ABB8;border-radius:999px;
 padding:3px 10px;border:1px solid #2A2F37}
.pos-by.bot{color:var(--acc);border-color:color-mix(in srgb,var(--acc) 45%,transparent);
 background:color-mix(in srgb,var(--acc) 10%,transparent)}
.pos-pl{font-weight:700}
.pos-pct{display:inline-block;margin-left:7px;font-size:11px;font-weight:700;border-radius:6px;padding:2px 6px;
 text-align:center}
.pos-n{font-size:11px;font-weight:700;color:#8D96A5;border:1px solid #2A2F37;border-radius:999px;padding:1px 8px}
table.pos .act{width:1%;padding-left:12px;padding-right:2px;border-left:1px solid #1A1D23}
table.pos th.act{border-left:0}
a.ghost{font-family:"Source Sans 3","Source Sans Pro",system-ui,sans-serif;font-size:11.5px;font-weight:700;color:#8D96A5;
 border:1px solid #2A2F37;border-radius:8px;padding:5px 9px;text-decoration:none;transition:all .15s ease;white-space:nowrap}
a.ghost:hover{color:#F87171;border-color:rgba(248,113,113,.5);background:rgba(248,113,113,.08)}
/* v4.6 — Demo ve bot bölümü: öğeler arasında belirgin, ölçülü boşluk */
.st-key-pg_demo,.st-key-pg_bots,.st-key-pg_demo [data-testid="stVerticalBlock"],
.st-key-pg_bots [data-testid="stVerticalBlock"]{gap:1.05rem !important}
.st-key-pg_demo [data-testid="stHorizontalBlock"],.st-key-pg_bots [data-testid="stHorizontalBlock"]{gap:1rem !important}
.st-key-pg_demo [data-testid="stVerticalBlockBorderWrapper"]>div,
.st-key-pg_bots [data-testid="stVerticalBlockBorderWrapper"]>div{padding-top:4px;padding-bottom:6px}
.st-key-pg_demo [data-testid="stWidgetLabel"],.st-key-pg_bots [data-testid="stWidgetLabel"]{margin-bottom:6px !important}
.st-key-pg_demo .set-lab{padding:2px 0 0 0}
.st-key-pg_demo .demo-eq{margin:10px 0 6px 0}
.st-key-pg_demo .demo-kv{padding:9px 0}
.st-key-pg_demo .demo-tiles{gap:12px;margin-bottom:2px}
.st-key-pg_demo .picks{gap:8px;margin:2px 0}
.st-key-pg_demo .oquote{padding:11px 14px}
.st-key-pg_demo table.pos td{padding-top:15px;padding-bottom:15px}
.st-key-pg_demo table.jt td,.st-key-pg_bots table.jt td{padding-top:11px;padding-bottom:11px}
.st-key-pg_demo .demo-warn{margin:4px 0}
.st-key-pg_demo [role="radiogroup"]{gap:8px 10px !important}
.st-key-pg_demo .hd,.st-key-pg_bots .hd{padding-bottom:2px}
.st-key-pg_bots .bp-k{margin:6px 0 8px 0}
.st-key-pg_bots .blog{padding:7px 0}
.st-key-pg_bots .alloc{margin-top:12px}
/* v5.4 — sol sütun: pozisyon hesaplayıcı + risk & maruziyet + devre kesici */
.st-key-pg_demo .st-key-demo_left{gap:16px !important}
.st-key-rc_px [data-testid="stNumberInputStepUp"],.st-key-rc_px [data-testid="stNumberInputStepDown"]{display:none}
.st-key-rc_px [data-testid="stNumberInputContainer"] input{padding-right:10px}
.rk-sub{font-size:11.5px;line-height:1.45;color:#8D96A5;padding-bottom:2px}
.rk-chip{font-size:11px;font-weight:700;font-family:ui-monospace,monospace;color:var(--acc);border-radius:999px;
 padding:1px 9px;border:1px solid color-mix(in srgb,var(--acc) 45%,transparent);
 background:color-mix(in srgb,var(--acc) 10%,transparent);max-width:55%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.rk-lab{font-size:11.5px;font-weight:600;color:#8D96A5;padding:2px 0 0 0}
.rk-out{border-radius:12px;padding:8px 12px;background:var(--panel2);
 border:1px solid color-mix(in srgb,var(--acc) 22%,var(--border))}
.rk-out+.rk-out{margin-top:12px}
.rk-kv{display:flex;justify-content:space-between;align-items:baseline;gap:10px;font-size:12.5px;color:#8D96A5;padding:5px 0}
.rk-kv+.rk-kv{border-top:1px solid #1C1F25}
.rk-kv b{color:#ECEEF1;font-family:ui-monospace,monospace;font-variant-numeric:tabular-nums;text-align:right}
.rk-kv b.big{font-size:17px}
.rk-kv i{font-style:normal;font-size:11px;color:#6B7383}
.rk-note{font-size:11px;line-height:1.45;color:#8D96A5}
.rk-warn{font-size:11.5px;line-height:1.45;color:#F5B544}
.rk-bar{height:8px;border-radius:999px;background:#1C1F25;overflow:hidden;margin:6px 0 4px 0}
.rk-bar i{display:block;height:100%;border-radius:999px;transition:background-color .3s ease,width .3s ease}
.cb-st{transition:background-color .3s ease,color .3s ease}
.rk-warn.mid{display:block;width:100%;text-align:center;margin:0;padding:7px 2px 1px 2px;border-top:1px solid #1C1F25}
.rk-px{display:flex;align-items:baseline;justify-content:space-between;gap:8px;font-size:12px;color:#94A3B8;
 padding:1px 2px 2px 2px}
.rk-px b{font-family:ui-monospace,monospace;font-variant-numeric:tabular-nums;font-size:14px;color:#F8FAFC;
 font-weight:700}
.rk-px .nm{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:#C4CAD4}
.rk-px .st{color:#E2E8F0;font-family:ui-monospace,monospace}
.rk-row{display:flex;flex-wrap:wrap;justify-content:space-between;gap:2px 8px;font-size:11.5px;color:#8D96A5;
 min-width:0}
.rk-row b{font-family:ui-monospace,monospace;color:#ECEEF1}
.rk-hr{height:1px;background:#22262D;margin:2px 0}
.pos-ext{font-size:10.5px;font-family:ui-monospace,monospace;margin-top:1px}
.mkt-shut{display:flex;gap:10px;align-items:flex-start;border-radius:12px;padding:9px 12px;margin:2px 0 2px 0;
 border:1px solid color-mix(in srgb,#F5B544 38%,transparent);background:color-mix(in srgb,#F5B544 9%,transparent)}
.mkt-shut span{font-size:15px;line-height:1.2;flex:none}
.mkt-shut b{display:block;font-size:12.5px;color:#F5B544}
.mkt-shut div span{display:block;font-size:11.5px;line-height:1.45;color:#C4CAD4;margin-top:2px;font-size:11.5px}
.st-key-demo_pend table.pos td{vertical-align:middle}
.st-key-demo_pend .panel-title{white-space:nowrap}
.cb-head{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:4px 8px}
.cb-t{font-size:12.5px;font-weight:800;color:#ECEEF1;display:flex;align-items:center;gap:6px;white-space:nowrap}
.cb-st{font-size:10.5px;font-weight:800;letter-spacing:.05em;text-transform:uppercase;border-radius:999px;padding:2px 8px;
 white-space:nowrap}
.cb-big{display:block;min-width:0;font-family:ui-monospace,monospace;font-variant-numeric:tabular-nums}
.cb-big>b{display:block;font-size:16px;line-height:1.3;color:#ECEEF1;overflow-wrap:anywhere}
.cb-pct{display:flex;justify-content:space-between;gap:8px;min-width:0;margin-top:2px;font-size:11px;
 color:#8D96A5;font-family:ui-monospace,monospace;font-variant-numeric:tabular-nums}
.cb-pct span{white-space:nowrap}
.cb-pct b{display:inline;color:#C4CAD4;font-weight:600}
.breach{border-radius:12px;padding:10px 12px;border:1px solid rgba(248,113,113,.65);color:#FECACA;
 background:linear-gradient(135deg,rgba(248,113,113,.20),rgba(248,113,113,.08));box-shadow:0 0 0 3px rgba(248,113,113,.10)}
.breach b.bt{display:block;font-size:13px;font-weight:900;letter-spacing:.04em;color:#F87171}
.breach span{display:block;font-size:11.5px;line-height:1.5;color:#F3C2C2;margin-top:3px}
.breach.wide{display:flex;align-items:center;gap:12px;padding:12px 16px}
.breach.wide .bi{font-size:22px;line-height:1;flex:none}
/* v4.7 — hesaplar: seçim, çark menüsü, yeni hesap formu */
.acct-head{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
.acct-chip{font-size:11.5px;font-weight:700;color:var(--acc);border-radius:999px;padding:2px 10px;max-width:60%;
 overflow:hidden;text-overflow:ellipsis;white-space:nowrap;border:1px solid color-mix(in srgb,var(--acc) 45%,transparent);
 background:color-mix(in srgb,var(--acc) 10%,transparent)}
.acct-meta{display:flex;flex-wrap:wrap;gap:6px 12px;font-size:11.5px;color:#8D96A5;line-height:1.5;padding-top:2px}
.acct-meta span{white-space:nowrap}
.acct-form-t{font-size:13px;font-weight:700;color:#ECEEF1;padding:6px 0 0 0;border-top:1px solid #1C1F25;margin-top:4px}
/* v5.4 — çark: seçim kutusuyla birebir aynı kutu (yükseklik, kenarlık, yarıçap, iç boşluk 0); simge 17px
 (emoji yerine maske → tema rengini alır, kenara değip kırpılmaz); açılır ok gizli */
[class*="st-key-demo_accts"]{--acct-h:44px}
[class*="st-key-demo_accts"] [data-testid="stSelectbox"] div[data-baseweb="select"]>div{box-sizing:border-box;
 height:var(--acct-h);min-height:var(--acct-h);max-height:var(--acct-h)}
[class*="st-key-demo_accts"] [data-testid="stColumn"]:has([data-testid="stPopover"]){overflow:visible}
[class*="st-key-demo_accts"] [data-testid="stPopover"]{display:flex;justify-content:flex-end;align-items:stretch;
 height:var(--acct-h);min-height:var(--acct-h);margin:0 !important;padding:0 !important;line-height:0}
[class*="st-key-demo_accts"] [data-testid="stPopover"]>div{display:flex;height:var(--acct-h);margin:0 !important;
 padding:0 !important}
[class*="st-key-demo_accts"] [data-testid="stPopover"] button{box-sizing:border-box;width:var(--acct-h);
 min-width:var(--acct-h);max-width:var(--acct-h);height:var(--acct-h) !important;min-height:var(--acct-h) !important;
 max-height:var(--acct-h);padding:0 !important;margin:0 !important;display:inline-flex;align-items:center;
 justify-content:center;gap:0;line-height:1;border-width:1px;border-radius:12px !important;flex:none;
 overflow:hidden;color:#A3ABB8}
[class*="st-key-demo_accts"] [data-testid="stPopover"] button>*{display:none !important}
[class*="st-key-demo_accts"] [data-testid="stPopover"] button::before{content:"";display:block;flex:none;
 width:17px;height:17px;background-color:currentColor;
-webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 \
1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 \
0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 \
1-1-1.73V4a2 2 0 0 0-2-2z'/%3E%3Ccircle cx='12' cy='12' r='3'/%3E%3C/svg%3E") center/17px 17px no-repeat;
mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 \
1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 \
0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 \
1-1-1.73V4a2 2 0 0 0-2-2z'/%3E%3Ccircle cx='12' cy='12' r='3'/%3E%3C/svg%3E") center/17px 17px no-repeat}
[class*="st-key-demo_accts"] [data-testid="stPopover"] button:hover{color:#ECEEF1}
[data-testid="stPopoverBody"]{min-width:320px;max-width:380px;padding:16px 18px !important}
[data-testid="stPopoverBody"] [data-testid="stVerticalBlock"]{gap:.7rem !important}
.mng-t{font-size:14px;font-weight:800;color:#ECEEF1;line-height:1.35;overflow-wrap:anywhere}
.mng-s{font-size:11px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;color:#8D96A5;padding-top:2px}
.mng-s+.mng-d{margin-top:8px}
.mng-d{font-size:11.5px;line-height:1.5}
.mng-hr{height:1px;background:#22262D;margin:4px 0}
.sltp-note{line-height:1.45;padding-bottom:6px}
table.pos td.sltp{font-size:12px;line-height:1.35}
table.pos td.sltp span{display:block}
/* v4.8 — sıralama yedeği (bileşen yoksa) */
.fb-list{overflow-y:auto}
.fb-r{display:flex;align-items:center;gap:9px;padding:6px 6px;border-top:1px solid #1C1F25;border-radius:8px}
.fb-r.sel{background:#151922}
.fb-n{flex:1;min-width:0;line-height:1.25}
.fb-n b{display:block;font-family:ui-monospace,monospace;font-size:12.5px}
.fb-n i{display:block;font-style:normal;color:#8D96A5;font-size:11px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.fb-c{text-align:right;font-family:ui-monospace,monospace;font-size:12px;line-height:1.25;min-width:64px}
.fb-s{display:block;font-size:11px;font-weight:700}
.fb-ar{display:flex;gap:2px}
.fb-a{width:24px;height:24px;display:inline-flex;align-items:center;justify-content:center;border-radius:7px;color:#8D96A5;
 text-decoration:none;border:1px solid transparent}
.fb-a:hover{color:#ECEEF1;border-color:color-mix(in srgb,var(--acc) 45%,transparent)}
.fb-a.off{opacity:.25}
/* v4.8 — TP / SL anahtarları, sonuç satırı, eylem düğmeleri */
[class*="st-key-sltp_"]{border-radius:14px;padding:10px 12px 8px 12px;background:var(--panel2);
 border:1px solid color-mix(in srgb,var(--acc) 20%,var(--border));gap:.55rem !important}
[class*="st-key-sltp_tp_"]{border-color:rgba(61,220,151,.30)}
[class*="st-key-sltp_sl_"]{border-color:rgba(248,113,113,.30)}
.sltp-res{font-size:12.5px;line-height:1.45;padding-top:2px}
.sltp-res b{font-size:13px}
.sltp-warn{font-size:11.5px;line-height:1.45;color:#F5B544}
.sltp-note2{font-size:11.5px;line-height:1.45;color:#8D96A5}
.sltp-lbl{font-size:10.5px;font-weight:700;letter-spacing:.07em;text-transform:uppercase;color:#8D96A5;padding-top:4px}
table.pos .acts{display:flex;flex-direction:column;gap:5px;align-items:stretch}
table.pos .acts a.ghost{text-align:center;padding:4px 10px}
a.ghost.edit:hover{color:var(--acc);border-color:color-mix(in srgb,var(--acc) 55%,transparent);
 background:color-mix(in srgb,var(--acc) 10%,transparent)}
.demo-warn{font-size:12px;line-height:1.45;border-radius:12px;padding:9px 11px;margin:6px 0;color:#F5B544;
 background:rgba(245,181,68,.10);border:1px solid rgba(245,181,68,.35)}
/* v5.16 — Long Term: linke Spalte (Halbleiter + VIX) und rechte Spalte (Short Interest) enden auf gleicher Höhe */
.st-key-lt_row [data-testid="stColumn"],
.st-key-lt_row [data-testid="stColumn"] div:has(.st-key-lt_vix),
.st-key-lt_row [data-testid="stColumn"] div:has(.st-key-lt_short){display:flex;flex-direction:column;flex:1 1 auto}
.st-key-lt_vix,.st-key-lt_short{flex:1 1 auto}
/* v5.16 — VIX-Karte: dunkles Glas, feine 1px-Kante */
.st-key-lt_vix,[data-testid="stVerticalBlockBorderWrapper"]:has(> div > .st-key-lt_vix){
 background:linear-gradient(155deg,color-mix(in srgb,var(--panel,#111317) 70%,rgba(255,255,255,.07)),
 color-mix(in srgb,var(--panel,#111317) 45%,transparent)) !important;
 -webkit-backdrop-filter:blur(14px) saturate(130%);backdrop-filter:blur(14px) saturate(130%);
 border:1px solid color-mix(in srgb,var(--acc,#5B8CFF) 16%,var(--border,#22262D)) !important;
 box-shadow:inset 0 1px 0 rgba(255,255,255,.05),0 12px 32px rgba(0,0,0,.28)}
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > .st-key-lt_vix) .st-key-lt_vix{background:none !important;
 border:0 !important;box-shadow:none;-webkit-backdrop-filter:none;backdrop-filter:none}
/* v5.17 — Long Term oben: Fear & Greed und History gleich hoch, beide Zitate unten auf gleicher Höhe */
.lt-quote{min-height:86px;display:flex;flex-direction:column;justify-content:center;gap:3px}
.st-key-lt_fg_row [data-testid="stColumn"],
.st-key-lt_fg_row [data-testid="stColumn"] div:has(.st-key-lt_fg),
.st-key-lt_fg_row [data-testid="stColumn"] div:has(.st-key-lt_hist){display:flex;flex-direction:column;flex:1 1 auto}
.st-key-lt_fg,.st-key-lt_hist{flex:1 1 auto}
.st-key-lt_fg>:last-child,.st-key-lt_hist>:last-child{margin-top:auto}
.st-key-lt_fg>:last-child [data-testid="stMarkdownContainer"],.st-key-lt_hist>:last-child [data-testid="stMarkdownContainer"],
.st-key-lt_quote [data-testid="stMarkdownContainer"]{margin-bottom:0 !important}
/* v5.17 — Zitat-Karte unter Short Interest: gelbe Kante, Akzentlinie links, großes Anführungszeichen */
.st-key-lt_quote,[data-testid="stVerticalBlockBorderWrapper"]:has(> div > .st-key-lt_quote){
 background:radial-gradient(130% 160% at 0% 0%,rgba(245,181,68,.13),rgba(245,181,68,0) 58%),#111317 !important;
 border:1px solid rgba(245,181,68,.45) !important;box-shadow:inset 3px 0 0 #F5B544,0 10px 28px rgba(0,0,0,.25)}
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > .st-key-lt_quote) .st-key-lt_quote{background:none !important;
 border:0 !important;box-shadow:none}
.st-key-lt_quote,[data-testid="stLayoutWrapper"]:has(> .st-key-lt_quote),
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > .st-key-lt_quote){flex:0 0 auto !important}
.ltq{position:relative;padding:6px 4px 2px 10px;overflow:hidden}
.ltq-mark{position:absolute;right:6px;top:-22px;font:700 110px/1 Georgia,"Times New Roman",serif;color:#F5B544;
 opacity:.16;pointer-events:none}
.ltq-kick{font-size:11px;font-weight:800;letter-spacing:.1em;text-transform:uppercase;color:#F5B544;margin-bottom:6px}
.ltq-txt{position:relative;font-size:17px;line-height:1.5;font-style:italic;color:#E6E9EE}
.ltq-foot{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-top:12px}
.ltq-by{color:#F5B544;font-weight:700;font-size:13px}
.ltq-tags{margin-left:auto;display:flex;gap:6px}
.ltq-tags span{font-size:11px;font-weight:700;letter-spacing:.05em;text-transform:uppercase;color:#8D96A5;
 border:1px solid #2A2F37;border-radius:999px;padding:3px 9px}
.ltq-tags span.on{color:#0A0B0D;background:#F5B544;border-color:#F5B544}
.ltq-note{font-size:11.5px;line-height:1.45;color:#8D96A5;margin-top:10px;border-top:1px solid #22262D;padding-top:8px}
/* v5.31 — dieselbe Zitat-Karte als HTML-Box (Valuation → unter dem Piotroski F-Score) */
.ltq-box{margin-top:14px;padding:12px 14px 12px 10px;border-radius:10px;border:1px solid rgba(245,181,68,.45);
 background:radial-gradient(130% 160% at 0% 0%,rgba(245,181,68,.13),rgba(245,181,68,0) 58%),#111317;
 box-shadow:inset 3px 0 0 #F5B544,0 10px 28px rgba(0,0,0,.25)}
.ltq-box.big{min-height:210px;display:flex;flex-direction:column;justify-content:center;padding:22px 20px 20px 16px}
.ltq-box.big .ltq{padding:6px 6px 2px 10px}
.ltq-box.big .ltq-txt{font-size:20px;line-height:1.55}
.ltq-box.big .ltq-by{font-size:14px}
/* v5.55 — "Price is what you pay": etwas größer (Schrift 22 px, mehr Luft), bleibt im gelben Kasten (kein Überlauf) */
.ltq-box.up{padding:18px 18px 16px 14px}
.ltq-box.up .ltq{padding:4px 4px 2px 10px}
.ltq-box.up .ltq-kick{font-size:12px}
.ltq-box.up .ltq-txt{font-size:22px;line-height:1.5;overflow-wrap:anywhere}
.ltq-box.up .ltq-by{font-size:15px}
.ltq-box.up .ltq-tags span{font-size:12px;padding:4px 11px}
/* v5.18 — Forex & News: rechte News-Spalte so hoch wie die linke (Top-Meldungen), die Liste scrollt darin */
.st-key-fx_news_row [data-testid="stColumn"],
.st-key-fx_news_row [data-testid="stColumn"] div:has(.st-key-fx_news){display:flex;flex-direction:column;flex:1 1 auto}
.st-key-fx_news{flex:1 1 auto;min-height:0}
.st-key-fx_news>div:has(.st-key-fx_news_list){flex:1 1 0;min-height:460px;contain:size;display:flex;
 flex-direction:column}
.st-key-fx_news>div:has(.st-key-fx_news_list)>div:not(.st-key-fx_news_list){flex:1 1 0;min-height:0;display:flex;
 flex-direction:column}
.st-key-fx_news_list{flex:1 1 0;min-height:0;overflow-y:auto;overscroll-behavior:contain;padding-right:4px}
.st-key-fx_news_list [data-testid="stMarkdownContainer"],
[data-testid="stMarkdownContainer"]:has(> .toplist){margin-bottom:0 !important}
/* v5.20 — Forex Market: FX-Pairs-Karte so hoch wie die Chart-Karte links, die Liste scrollt darin */
[data-testid="stHorizontalBlock"]:has(.st-key-fx_pairs)>[data-testid="stColumn"],
[data-testid="stHorizontalBlock"]:has(.st-key-fx_pairs)>[data-testid="stColumn"] div:has(.st-key-fx_pairs){
 display:flex;flex-direction:column;flex:1 1 auto}
[data-testid="stHorizontalBlock"]:has(.st-key-fx_pairs)>[data-testid="stColumn"]>div{flex:1 1 auto}
.st-key-fx_pairs{flex:1 1 auto;min-height:0}
.st-key-fx_pairs>div:has(.st-key-fx_pairs_list){flex:1 1 0;min-height:360px;contain:size;display:flex;
 flex-direction:column}
.st-key-fx_pairs>div:has(.st-key-fx_pairs_list)>div:not(.st-key-fx_pairs_list){flex:1 1 0;min-height:0;display:flex;
 flex-direction:column}
.st-key-fx_pairs_list{flex:1 1 0;min-height:0;overflow-y:auto;overscroll-behavior:contain;padding-right:4px}
.st-key-fx_pairs_list [data-testid="stMarkdownContainer"]{margin-bottom:0 !important}
/* v5.21 — Markets: Watchlist News so hoch wie die linke Spalte (IPOs + Global Macro + Macro & Economic Data),
   die Schlagzeilen scrollen darin */
[data-testid="stHorizontalBlock"]:has(.st-key-mk_news)>[data-testid="stColumn"],
[data-testid="stHorizontalBlock"]:has(.st-key-mk_news)>[data-testid="stColumn"] div:has(.st-key-mk_news){
 display:flex;flex-direction:column;flex:1 1 auto}
[data-testid="stHorizontalBlock"]:has(.st-key-mk_news)>[data-testid="stColumn"]>div{flex:1 1 auto}
.st-key-mk_news{flex:1 1 auto;min-height:0}
.st-key-mk_news>div:has(.st-key-mk_news_list){flex:1 1 0;min-height:420px;contain:size;display:flex;
 flex-direction:column}
.st-key-mk_news>div:has(.st-key-mk_news_list)>div:not(.st-key-mk_news_list){flex:1 1 0;min-height:0;display:flex;
 flex-direction:column}
.st-key-mk_news_list{flex:1 1 0;min-height:0;overflow-y:auto;overscroll-behavior:contain;padding-right:4px}
.st-key-mk_news_list [data-testid="stMarkdownContainer"]{margin-bottom:0 !important}
/* v5.26 — Indicators-Kopfzeile als Klapp-Schalter (Markets, rechte Spalte) */
.st-key-ind_tog{margin-top:10px}
.st-key-ind_tog button{width:100%;justify-content:flex-start;gap:6px;min-height:0;padding:8px 10px;border-radius:10px;
 background:transparent;border:1px solid #22262D;box-shadow:none;color:inherit;cursor:pointer;user-select:none;
 -webkit-user-select:none;-webkit-tap-highlight-color:transparent;touch-action:manipulation}
.st-key-ind_tog button:hover{background:rgba(255,255,255,.035);border-color:#3A404A}
.st-key-ind_tog button:focus,.st-key-ind_tog button:focus-visible,.st-key-ind_tog button:active{outline:none;
 box-shadow:none}
.st-key-ind_tog button p{font-size:12px;margin:0;text-align:left;white-space:normal;line-height:1.35}
.st-key-ind_tog button [data-testid="stIconMaterial"]{font-size:18px;opacity:.8}
/* v5.36 — „Global Trading Clocks“: schlanke Glas-Leiste mit Pfeil (▾ zu, ▴ offen) über der Weltzeituhr */
.st-key-wc_tog button{width:100%;justify-content:flex-start;gap:8px;min-height:46px;padding:9px 14px;border-radius:14px;
 background:linear-gradient(180deg,rgba(255,255,255,.06),rgba(255,255,255,.02));border:1px solid rgba(255,255,255,.09);
 box-shadow:inset 0 1px 0 rgba(255,255,255,.06),0 8px 22px rgba(0,0,0,.25);backdrop-filter:blur(10px);
 -webkit-backdrop-filter:blur(10px);color:#E6E9EE;cursor:pointer;user-select:none;-webkit-user-select:none;
 -webkit-tap-highlight-color:transparent;touch-action:manipulation}
.st-key-wc_tog button:hover{border-color:rgba(255,255,255,.16);
 background:linear-gradient(180deg,rgba(255,255,255,.08),rgba(255,255,255,.03))}
.st-key-wc_tog button:focus,.st-key-wc_tog button:focus-visible,.st-key-wc_tog button:active{outline:none;
 box-shadow:inset 0 1px 0 rgba(255,255,255,.06)}
.st-key-wc_tog button p{font-size:13px;margin:0;text-align:center;white-space:normal;line-height:1.35}
.st-key-wc_tog button [data-testid="stIconMaterial"]{font-size:19px;color:#7FB0FF}
.st-key-wc_tog button::after{content:"▾";position:absolute;right:16px;top:50%;transform:translateY(-50%);
 font-size:15px;color:#9AA3B2}
.st-key-wc_open .st-key-wc_tog button::after{content:"▴"}
/* v5.38 — Leiste + Uhr: etwas höher, exakt mittig, sauberer Abstand zum Rand (nichts gequetscht) */
.st-key-wc_tog button{justify-content:center;position:relative;padding:10px 44px}
/* v5.42 — Leiste über die ganze Spaltenbreite (Text exakt mittig), gleicher Abstand zu Top Movers und Uhr /
   Earnings Calendar; Städtenamen in Gold passend zur Lünette */
.st-key-wc_open,.st-key-wc_closed{margin:0}
.st-key-wc_tog,.st-key-wc_tog [data-testid="stButton"]{width:100% !important}
.st-key-wc_tog button p span{color:#D9B877 !important;letter-spacing:.02em}
/* v5.44 — Session & Liquidity Radar: rechte Spalte so hoch wie die linke, Radar unten bündig neben der Uhr
   (scrollt normal mit — kein sticky) */
/* v5.48 (Besitzer) — mehr Leben ohne Ruckeln: nur transform / opacity animiert, Hover nur mit Maus, iPad = Touch-Feedback */
[data-stale="true"],.stale-element{opacity:.9 !important;filter:saturate(.85);transition:opacity .35s ease,filter .35s ease}
[data-testid="stSkeleton"]{border-radius:14px !important;background:linear-gradient(100deg,#0d1118 30%,#161d27 50%,
 #0d1118 70%) !important;background-size:220% 100% !important;animation:pskel 1.6s ease-in-out infinite}
@keyframes pskel{from{background-position:120% 0}to{background-position:-20% 0}}
.srcchip.live{display:inline-flex;align-items:center;gap:6px}
.lvdot{position:relative;width:7px;height:7px;border-radius:50%;background:#34D399;flex:none}
.lvdot::after{content:"";position:absolute;inset:0;border-radius:50%;background:#34D399;opacity:.6}
:is(.kpi,.tile,.an-card,.idx,.feat,.opp,.eday,.strat-box,.ck-score,.ltq-box,.regime,.heat,.ipw-r){
 transition:transform .22s cubic-bezier(.2,.7,.2,1),box-shadow .22s ease,border-color .22s ease}
@media (prefers-reduced-motion:no-preference){
 .lvdot::after{animation:plive 1.8s ease-out infinite}
 [data-testid="stHorizontalBlock"],[data-testid="stPlotlyChart"],[data-testid="stIFrame"],iframe[title^="pulse_"]{
  animation:pin .55s cubic-bezier(.2,.7,.2,1) both}
 :is(.kpi,.tile,.an-card,.idx,.feat,.opp,.eday,.strat-box,.ck-score):active{transform:scale(.985)}}
@media (hover:hover) and (pointer:fine) and (prefers-reduced-motion:no-preference){
 :is(.kpi,.tile,.an-card,.idx,.feat,.opp,.eday,.strat-box,.ck-score,.ltq-box,.regime):hover{transform:translateY(-2px);
  box-shadow:0 0 0 1px rgba(217,184,119,.22),0 10px 28px rgba(0,0,0,.38),0 0 22px rgba(217,184,119,.07)}}
@keyframes plive{0%{transform:scale(1);opacity:.6}100%{transform:scale(2.8);opacity:0}}
@keyframes pin{from{opacity:0}to{opacity:1}}
/* v5.49 (Besitzer) — Reiterwechsel ohne Reload: alter Inhalt unter dem Header weicht ruhig aus (nur Deckkraft), neue
   Elemente blenden ein; feine Mint-Linie oben statt grauer Blöcke. Header / Suche / Sidebar bleiben stehen. */
[data-testid="stMain"] [data-testid="stElementContainer"]{transition:opacity .28s ease}
body.pnav [data-testid="stElementContainer"]:has(.hdr-line)~[data-stale="true"],
body.pnav [data-testid="stElementContainer"]:has(.hdr-line)~* [data-stale="true"],
body.pnav [data-testid="stElementContainer"]:has(.hdr-line)~:not([data-testid="stElementContainer"]):not(:has([data-stale="false"])){
 opacity:0 !important;transition:opacity .16s ease !important;pointer-events:none}
body.pnav::before{content:"";position:fixed;z-index:1000002;top:0;left:0;right:0;height:2px;pointer-events:none;
 background:linear-gradient(90deg,rgba(16,227,154,0),rgba(16,227,154,.9) 50%,rgba(16,227,154,0));background-size:45% 100%;
 background-repeat:no-repeat;animation:pnbar 1.1s cubic-bezier(.45,0,.55,1) infinite}
@keyframes pnbar{from{background-position:-50% 0}to{background-position:150% 0}}
/* v5.51 — unsichtbarer Live-Kerzen-Bote unter dem Chart (nimmt keinen Platz ein) */
.st-key-ch_tail{position:absolute !important;width:1px !important;height:0 !important;overflow:hidden;pointer-events:none}
.navbar a,.stButton button,[data-testid="stBaseButton-secondary"],[data-testid="stBaseButton-segmented_control"]{
 transition:color .2s ease,background-color .2s ease,border-color .2s ease,box-shadow .2s ease}
@media (hover:hover) and (pointer:fine){
 .stButton button:hover,[data-testid="stBaseButton-segmented_control"]:hover{box-shadow:0 0 0 1px rgba(16,227,154,.18)}}
@media (prefers-reduced-motion:reduce){body.pnav::before{animation:none;background-position:50% 0}}
/* v5.44 — IPO & Catalyst Watch */
.ipw-s{font-size:10.5px;letter-spacing:.08em;text-transform:uppercase;color:#D9B877;margin:2px 0 4px}
.ipw-r{display:flex;align-items:center;gap:10px;padding:7px 0;border-bottom:1px solid rgba(255,255,255,.05);font-size:13px}
.ipw-r:last-child{border-bottom:0}.ipw-d{min-width:118px;color:#9AA3B2;font-size:12px}.ipw-e{flex:1;min-width:0}
/* v5.27 — kompakte Ticker-Suche oben in der Watchlist (normales Suchfeld, Tastatur erlaubt) */
.st-key-wl_add{margin:2px 0 4px 0}
.st-key-wl_add [data-baseweb="select"]>div,.st-key-wl_add [role="group"]{min-height:34px;border-radius:9px}
.st-key-wl_add input{font-size:12.5px}
</style>
""")


# ======================================================================
# Grafikler
# ======================================================================
def _layout(fig, height, legend=False, margin=None):
    fig.update_layout(template="plotly_dark", height=height, showlegend=legend,
                      margin=margin or dict(l=6, r=6, t=8, b=6), hovermode="x unified",
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0, font=dict(size=10)))
    fig.update_xaxes(gridcolor="#1A1D23", showspikes=False)
    fig.update_yaxes(gridcolor="#1A1D23", side="right")
    return fig


def _rangebreaks(idx, intraday=False):
    """Hafta sonu / tatil / seans dışı boşluklarını grafikten çıkarır (kripto gibi 7/24 verilerde dokunmaz)."""
    try:
        idx = pd.DatetimeIndex(idx)
        if len(idx) < 3:
            return []
        rb = []
        if not (idx.dayofweek >= 5).any():
            rb.append(dict(bounds=["sat", "mon"]))
            days = pd.bdate_range(idx[0].normalize(), idx[-1].normalize())
            missing = days.difference(pd.DatetimeIndex(idx.normalize().unique()))
            if 0 < len(missing) < 400:
                rb.append(dict(values=[d.strftime("%Y-%m-%d") for d in missing]))
        if intraday:
            hrs = idx.hour + idx.minute / 60.0
            step = float(pd.Series(idx).diff().dt.total_seconds().median() or 300) / 3600.0
            lo, hi = float(hrs.min()), float(hrs.max()) + step
            if hi - lo < 22:
                rb.append(dict(bounds=[round(hi, 4), round(lo, 4)], pattern="hour"))
        return rb
    except Exception:
        return []


chart_data = ch.chart_data   # tek kaynak: chart.py


# ----------------------------------------------------------------------
# Grafik bileşeni olayları (çizim, alarm, indikatör ayarı, grafik türü)
# ----------------------------------------------------------------------
def handle_chart_event(ev, nkey="ch_n"):
    if not isinstance(ev, dict):
        return
    n = ev.get("n")
    if n is None or n == ss.get(nkey):
        return
    ss[nkey] = n
    sym = _SYM_RE.sub("", str(ev.get("sym") or ACTIVE)).upper()[:24] or ACTIVE
    kind = ev.get("kind")
    if kind == "draws":
        d = ev.get("draws")
        ss.draws[sym] = d if isinstance(d, list) else []
    elif kind == "alerts":
        a = ev.get("alerts")
        ss.alerts[sym] = a if isinstance(a, list) else []
    elif kind == "type":
        ss.ch_type = ev.get("type") or "candles"
    elif kind == "cfg":
        ss.ch_cfg = ch.merge_cfg(ev.get("cfg"))
        st.rerun()   # indikatörler gerçek veriyle yeniden hesaplanacak
    elif kind == "interval":
        v = ev.get("interval")
        if v in ch.INTERVALS:
            # widget değeri yalnızca widget çizilmeden önce değiştirilebilir → beklemeye al
            ss.tf_pending = (ss.get("ch_tfkey") or "w_tf", v)
            st.rerun()


def apply_pending_tf(key):
    """Grafikten gelen aralık seçimini widget çizilmeden önce uygular."""
    p = ss.get("tf_pending")
    if p and p[0] == key:
        ss[key] = p[1]
        ss["_last_" + key] = p[1]
        ss.tf_pending = None


def render_big_chart(sym, tf, height=600, tf_key="w_tf", lb=None, ov_fn=None, comp_key="pulse_chart", fit=None):
    """TradingView tarzı grafik; dosya eksikse Plotly'ye düşer.
    ov_fn(payload) → katman (formasyon, order block, hacim işaretleri); yalnızca Short Term verir."""
    ss.ch_tfkey = tf_key
    if ch.missing_frontend():
        st.warning("`pulse_chart/index.html` is not uploaded — falling back to a simple chart. On GitHub, also upload "
                   "the **pulse_chart** folder with the **index.html** file inside it.")
        full, bars, intr = chart_data(sym, tf, lb)
        if not full.empty:
            plot(price_chart(full, bars, height - 60, intraday=intr), config=CHART_CFG, key="fallback_" + sym)
        return
    payload = ch.build_payload(sym, tf, json.dumps(ss.ch_cfg, sort_keys=True), ch.data_token(sym, tf, lb),
                               lb=lb)
    if not payload.get("ok"):
        H('<div class="muted">Could not load chart data for this symbol.</div>')
        return
    ov = None
    if ov_fn is not None:
        try:
            ov = ov_fn(payload)
        except Exception:
            ov = None          # katman hesaplanamazsa grafik yine çizilir
    fit = fit or {}
    ev = ch.render_chart(payload, ss.draws.get(sym, []), ss.alerts.get(sym, []),
                         ss.ch_type, height=height, rev=ss.ch_rev, key=comp_key, light=LIGHT, ov=ov,
                         fit=fit.get("fit", 0.0), hmax=fit.get("hmax", 0), pmin=fit.get("pmin", 0))
    handle_chart_event(ev, "ch_n" if comp_key == "pulse_chart" else "ch_n_" + comp_key)


def candle_label(tf, intraday):
    """Grafiğin altındaki açıklama: istenen aralık gerçekten çizilebildi mi?"""
    want = ch.norm_tf(tf)
    if ch.is_intraday(want) and not intraday:
        return "no intraday data · daily candles"
    return "%s candles" % TF_ADJ.get(want, "daily")


def price_chart(full, bars, height=430, rsi_panel=True, intraday=False):
    """Mum + SMA20/50 (+hacim, +RSI). Göstergeler tam geçmişten hesaplanıp kesilir."""
    s20, s50, rsi = en.sma(full["Close"], 20), en.sma(full["Close"], 50), en.rsi(full["Close"], 14)
    df = full.tail(bars)
    s20, s50, rsi = s20.loc[df.index], s50.loc[df.index], rsi.loc[df.index]
    has_vol = float(df["Volume"].sum()) > 0
    rows = 1 + has_vol + rsi_panel
    heights = {1: [1.0], 2: [0.78, 0.22], 3: [0.62, 0.16, 0.22]}[rows]
    fig = make_subplots(rows=rows, cols=1, shared_xaxes=True, row_heights=heights, vertical_spacing=0.03)
    fig.add_trace(go.Candlestick(x=df.index, open=df["Open"], high=df["High"], low=df["Low"], close=df["Close"],
                                 increasing_line_color=UP, decreasing_line_color=DOWN, name="Price"), 1, 1)
    fig.add_trace(go.Scatter(x=df.index, y=s20, mode="lines", line=dict(color=ACCENT, width=1.5), name="SMA 20"), 1, 1)
    fig.add_trace(go.Scatter(x=df.index, y=s50, mode="lines", line=dict(color=WARN, width=1.5), name="SMA 50"), 1, 1)
    last = float(df["Close"].iloc[-1])
    fig.add_hline(y=last, line=dict(color=col(last - float(df["Open"].iloc[0])), width=1, dash="dot"), row=1, col=1)
    r = 2
    if has_vol:
        fig.add_trace(go.Bar(x=df.index, y=df["Volume"], name="Volume", opacity=0.45,
                             marker_color=[UP if c >= o else DOWN for o, c in zip(df["Open"], df["Close"])]), r, 1)
        r += 1
    if rsi_panel:
        fig.add_trace(go.Scatter(x=df.index, y=rsi, mode="lines", line=dict(color=VIOLET, width=1.4),
                                 name="RSI 14"), r, 1)
        for y in (70, 30):
            fig.add_hline(y=y, line=dict(color="#3A404A", width=1, dash="dash"), row=r, col=1)
        fig.update_yaxes(range=[0, 100], row=r, col=1)
    fig.update_layout(xaxis_rangeslider_visible=False)
    rb = _rangebreaks(df.index, intraday)
    if rb:
        fig.update_xaxes(rangebreaks=rb)
    return _layout(fig, height)


def compute_tech(df):
    close = df["Close"]
    price = float(close.iloc[-1])
    rsi = en._last(en.rsi(close))
    line, sig, _ = en.macd(close)
    mv, sv = float(line.iloc[-1]), float(sig.iloc[-1])
    st_k = en._last(en.stoch_k(df))
    mom = price - float(close.iloc[-11]) if len(close) > 11 else 0.0
    s20, s50 = en._last(en.sma(close, 20)), en._last(en.sma(close, 50))

    def v(cond_buy, cond_sell):
        return 1 if cond_buy else -1 if cond_sell else 0
    sigs = [("RSI (14)", tr(rsi, 1), v(rsi == rsi and rsi < 30, rsi == rsi and rsi > 70)),
            ("MACD (12, 26, 9)", tr(mv), 1 if mv > sv else -1),
            ("Stochastic %K (14)", tr(st_k, 1), v(st_k == st_k and st_k < 20, st_k == st_k and st_k > 80)),
            ("Momentum (10)", chg(mom), 1 if mom > 0 else -1),
            ("SMA 20", tr(s20), v(s20 == s20 and price > s20, s20 == s20 and price <= s20)),
            ("SMA 50", tr(s50), v(s50 == s50 and price > s50, s50 == s50 and price <= s50))]
    score = sum(x for _, _, x in sigs)
    buy, sell = sum(1 for *_, x in sigs if x > 0), sum(1 for *_, x in sigs if x < 0)
    label = ("Strong Buy" if score >= 3 else "Buy" if score >= 1 else "Strong Sell" if score <= -3 else
             "Sell" if score <= -1 else "Neutral")
    return {"signals": sigs, "score": score, "buy": buy, "sell": sell, "neutral": len(sigs) - buy - sell,
            "label": label, "color": UP if score >= 1 else DOWN if score <= -1 else NEU}


def gauge(value, steps, height=150, number=False):
    fig = go.Figure(go.Indicator(
        mode="gauge+number" if number else "gauge", value=value,
        number={"font": {"size": 44, "color": TXT}},
        gauge={"axis": {"range": [0, 100], "visible": number, "tickvals": [0, 25, 50, 75, 100]},
               "bar": {"color": "rgba(0,0,0,0)"}, "borderwidth": 0, "steps": steps,
               "threshold": {"line": {"color": TXT, "width": 4}, "thickness": 0.92, "value": value}}))
    # v5.17: mit Skala mehr Rand, damit 0 / 50 / 100 nicht abgeschnitten werden — Höhe wächst um den Rand mit,
    # der Tacho selbst bleibt gleich groß
    mg = dict(l=36, r=36, t=30, b=14) if number else dict(l=18, r=18, t=6, b=0)
    fig.update_layout(height=height + (38 if number else 0), margin=mg, paper_bgcolor="rgba(0,0,0,0)",
                      font={"color": TXT})
    return fig


def pivots(df):
    rec = df.tail(5)
    Hh, Ll, C = float(rec["High"].max()), float(rec["Low"].min()), float(df["Close"].iloc[-1])
    P = (Hh + Ll + C) / 3
    return [("S2", P - (Hh - Ll), UP), ("S1", 2 * P - Hh, UP), ("P", P, NEU), ("R1", 2 * P - Ll, DOWN),
            ("R2", P + (Hh - Ll), DOWN)], C


# ======================================================================
# Üst bar + arama
# ======================================================================
SITE_INDEX = [
    ("Stock brief · search a stock", "Stock Brief", "What a company does, factor grades, moat, levels, momentum, news and X"),
    ("Factor grades · bull vs bear", "Stock Brief", "Valuation, growth, profitability, momentum and revisions A+ to F"),
    ("Value grade · fair value", "Valuation", "A–Z value grade and fair value for the coming years"),
    ("Valuation model · company type", "Valuation", "Cyclical, defensive, growth tech or capital intensive · CAPM"),
    ("Cycle position & timing", "Valuation", "Estimated next peak or trough for cyclical companies"),
    ("Multiples compared with peers", "Valuation", "P/E, PEG, EV/EBITDA and growth map"),
    ("Balance-sheet consistency · Piotroski · Altman Z", "Valuation", "Quality and bankruptcy-risk scores"),
    ("Cyclicality and seasonality", "Valuation", "Beta, behaviour in sell-offs, returns by month"),
    ("Discounted cash flow (DCF) · reverse DCF", "Valuation", "Growth priced in by the market"),
    ("Fear & Greed Index", "Long Term", "Market sentiment gauge (CNN)"),
    ("Cheap companies (PEG / Forward PE)", "Long Term", "Value screen"),
    ("Sector performance · company heat map", "Markets", "Click a sector → daily performance of its companies"),
    ("Technical summary · support & resistance", "Markets", "Indicators and pivot levels for the selected symbol"),
    ("Top movers (gainers / losers)", "Markets", "Today's biggest movers"),
    ("Upcoming IPOs", "Markets", "IPO calendar"),
    ("Swing opportunities · scan", "Short Term", "Stocks matching your filter"),
    ("Edit filter · criteria", "Short Term", "Change RSI, MACD, volume and other conditions"),
    ("Position size calculator", "Short Term", "Shares based on account and risk %"),
    ("My open trades · trade journal", "Short Term", "Tracked trades"),
    ("Strategy lab · backtest", "Backtest", "Combine indicators and test them on history"),
    ("Stop loss · take profit · equity curve", "Backtest", "Exit rules and results"),
    ("FX pairs · forex chart", "Forex & News", "FX pairs"),
    ("Economic calendar", "Forex & News", "Macro data releases"),
    ("Market news", "Forex & News", "Forex, central banks, commodities, Turkey"),
]


def render_search(q):
    ql = q.lower()
    syms = md.search_symbols(q)
    inds = en.find_indicators(q)
    pages = [x for x in SITE_INDEX if ql in x[0].lower() or ql in x[2].lower() or ql == x[1].lower()][:5]
    with st.container(border=True):
        H(f'<div class="muted">Results for “{esc(q)}”</div>')
        parts = []
        if syms:
            rows = ""
            for r in syms:
                t = r["ticker"]
                meta = " · ".join(x for x in [r.get("name"), r.get("type"), r.get("exchange"), r.get("sector")] if x)
                d = f'<div class="muted small" style="margin-top:2px">{esc(r["desc"])}</div>' if r.get("desc") else ""
                add = "" if t in ss.watchlist else \
                    f'<a class="sr-act" target="_self" href="{link(add_wl=t)}">☆ Add to watchlist</a>'
                rows += (f'<div class="sr-row"><a class="plain sr-main" target="_self" '
                         f'href="{link(sec="Markets", sym=t, opp=None)}">{avatar(t, 32)}<div style="min-width:0">'
                         f'<b class="mono">{esc(t)}</b><div class="muted small">{esc(meta)}</div>{d}</div></a>'
                         f'<a class="sr-act" target="_self" href="{link(sec="Markets", sym=t, opp=None)}">'
                         f'Open chart →</a>{add}</div>')
            parts.append(("sym", f'<div class="boxlbl" style="margin-top:10px">Symbols</div>{rows}'))
        if inds:
            rows = ""
            for n in inds:
                meta = en.INDICATORS[n]
                rows += (f'<div class="sr-row"><div class="sr-main"><span class="ficon">∿</span><div>'
                         f'<b>{esc(n)}</b> <span class="chip">{esc(meta["group"])}</span>'
                         f'<div class="muted small" style="margin-top:2px">{esc(meta["desc"])}</div></div></div>'
                         f'<a class="sr-act" target="_self" href="{link(sec="Short Term", add_flt=n)}">Add to filter</a>'
                         f'<a class="sr-act" target="_self" href="{link(sec="Backtest", add_bt=n)}">Add to backtest</a>'
                         f'</div>')
            parts.append(("ind", f'<div class="boxlbl" style="margin-top:10px">Indicators</div>{rows}'))
        # "rsi", "macd" gibi indikatör aramalarında indikatörler üstte
        if inds and (ql in en.ALIASES or any(n.lower().startswith(ql) for n in inds)):
            parts.sort(key=lambda p: p[0] != "ind")
        for _, chunk in parts:
            H(chunk)
        if pages:
            H('<div class="boxlbl" style="margin-top:10px">Pages &amp; settings</div>' + "".join(
                f'<div class="sr-row"><a class="plain sr-main" target="_self" href="{link(sec=p)}">'
                f'<span class="ficon">↗</span><div><b>{esc(t)}</b><div class="muted small">{esc(p)} · '
                f'{esc(dsc)}</div></div></a></div>' for t, p, dsc in pages))
        raw = _SYM_RE.sub("", q).upper()[:24]
        if raw and not any(r["ticker"] == raw for r in syms):
            H(f'<div class="sr-row"><a class="plain sr-main" target="_self" '
              f'href="{link(sec="Markets", sym=raw, opp=None)}"><span class="ficon">⌕</span><div>'
              f'<b class="mono">{esc(raw)}</b><div class="muted small">Open this symbol directly (Yahoo Finance '
              f'symbol, e.g. GARAN.IS, EURUSD=X, BTC-USD)</div></div></a></div>')
        if not (syms or inds or pages):
            H('<div class="muted" style="margin-top:6px">No results.</div>')


THEMES = {
    "gece": {"name": "Night", "bg": "#0A0B0D", "panel": "#111317", "panel2": "#0C0D10",
             "border": "#22262D", "grad": None, "dot": "#5B8CFF"},
    "uzay": {"name": "Space", "bg": "#07060F", "panel": "#131029", "panel2": "#0C0A1A",
             "border": "#2C2457", "dot": "#A78BFA",
             "grad": ("radial-gradient(1200px 620px at 12% -8%, rgba(124,58,237,.26), transparent 62%),"
                      "radial-gradient(900px 520px at 88% 6%, rgba(37,99,235,.20), transparent 60%),"
                      "radial-gradient(700px 400px at 55% 110%, rgba(14,165,233,.12), transparent 60%)")},
    "orman": {"name": "Forest", "bg": "#060D0A", "panel": "#0E1A14", "panel2": "#0A130F",
              "border": "#1F3C2F", "dot": "#34D399",
              "grad": ("radial-gradient(1100px 620px at 8% -6%, rgba(16,122,87,.26), transparent 62%),"
                       "radial-gradient(850px 480px at 92% 10%, rgba(132,204,22,.12), transparent 60%)")},
    "okyanus": {"name": "Ocean", "bg": "#050D14", "panel": "#0C1824", "panel2": "#08121A",
                "border": "#1C3448", "dot": "#22D3EE",
                "grad": ("radial-gradient(1150px 640px at 85% -8%, rgba(14,116,144,.28), transparent 62%),"
                         "radial-gradient(800px 460px at 10% 12%, rgba(37,99,235,.16), transparent 60%)")},
    "gunbatimi": {"name": "Sunset", "bg": "#100A0A", "panel": "#1B1113", "panel2": "#140D0F",
                  "border": "#3E2429", "dot": "#F5B544",
                  "grad": ("radial-gradient(1100px 600px at 18% -6%, rgba(234,88,12,.22), transparent 62%),"
                           "radial-gradient(820px 460px at 88% 14%, rgba(190,24,93,.16), transparent 60%)")},
    "beyaz": {"name": "White", "bg": "#F4F5F7", "panel": "#FFFFFF", "panel2": "#F3F5F8",
              "border": "#E1E4EA", "grad": None, "dot": "#3B6EF5", "light": True},
}
# Beyaz temada Streamlit'in kendi bileşenleri (koyu temel tema) açık renge çekilir
LIGHT_CSS = """
.stApp,[data-testid="stAppViewContainer"]{color:#14171C}
.regime-warn{color:#7A4E00 !important;background:#FFF6E0 !important;border-color:#F0C766 !important}
.regime-warn .rw-ic{color:#B7791F !important}
[data-testid="stMarkdownContainer"],[data-testid="stMarkdownContainer"] p,[data-testid="stCaptionContainer"],
[data-testid="stWidgetLabel"],[data-testid="stWidgetLabel"] p,label,.stRadio label,.stCheckbox label{color:#2E3440}
[data-testid="stCaptionContainer"]{color:#5F6878 !important}
[data-baseweb="select"]>div,[data-baseweb="input"],[data-baseweb="input"]>div,[data-baseweb="textarea"],
[data-baseweb="base-input"],input,textarea{background-color:#FFFFFF !important;color:#14171C !important;
 border-color:#D9DDE3 !important}
[data-baseweb="select"] svg,[data-baseweb="input"] svg{fill:#5F6878 !important;color:#5F6878 !important}
[data-baseweb="select"] span,[data-baseweb="select"] div{color:#14171C}
[data-baseweb="popover"] ul,[data-baseweb="popover"] [role="listbox"],[data-baseweb="menu"]{background:#FFFFFF !important}
[data-baseweb="popover"] li,[data-baseweb="popover"] [role="option"]{color:#14171C !important;background:#FFFFFF}
[data-baseweb="popover"] li:hover,[data-baseweb="popover"] [aria-selected="true"]{background:#EEF1F5 !important}
[data-testid="stPopoverBody"],[data-baseweb="popover"]>div{background:#FFFFFF !important;color:#14171C;
 border-color:#E1E4EA !important}
.stButton button,[data-testid="stBaseButton-secondary"],[data-testid="stPopover"] button,
[data-testid="stBaseButton-tertiary"]{background:#FFFFFF !important;color:#14171C !important;
 border:1px solid #D9DDE3 !important}
.stButton button:hover,[data-testid="stBaseButton-secondary"]:hover{border-color:#3B6EF5 !important;
 color:#3B6EF5 !important}
[data-testid="stBaseButton-primary"]{color:#FFFFFF !important}
[data-testid="stExpander"] details,[data-testid="stExpander"] summary{background:#FFFFFF !important;
 color:#14171C !important;border-color:#E1E4EA !important}
[data-testid="stExpander"] summary:hover{color:#3B6EF5 !important}
[data-testid="stExpander"] svg{fill:#5F6878 !important;color:#5F6878 !important}
[data-testid="stButtonGroup"] button,[data-testid="stBaseButton-segmented_control"],
[data-testid="stBaseButton-segmented_controlActive"]{background:#FFFFFF !important;color:#2E3440 !important;
 border-color:#D9DDE3 !important}
[data-testid="stBaseButton-segmented_controlActive"]{background:#E8EEFB !important;color:#1E4FD6 !important;
 border-color:#9FB7F5 !important}
[data-testid="stTabs"] button p{color:#2E3440}
[data-testid="stAlert"]{color:#14171C}
[data-testid="stToast"]{background:#FFFFFF !important;color:#14171C !important}
[data-testid="stSlider"] div{color:#2E3440}
[data-testid="stNumberInput"] button{background:#F3F5F8 !important;color:#2E3440 !important}
[data-testid="stDataFrame"],[data-testid="stDataFrameResizable"]{filter:invert(1) hue-rotate(180deg)}
[data-testid="stTable"] table,[data-testid="stTable"] td,[data-testid="stTable"] th{color:#14171C}
header[data-testid="stHeader"] *{color:#2E3440}
"""


RINGS = {"gece": ("#5B8CFF", "#A78BFA", "#22D3EE", "#3DDC97"), "uzay": ("#A78BFA", "#7C3AED", "#60A5FA", "#F472B6"),
         "orman": ("#34D399", "#A3E635", "#22D3EE", "#34D399"), "okyanus": ("#22D3EE", "#3B82F6", "#818CF8", "#2DD4BF"),
         "gunbatimi": ("#F5B544", "#FB7185", "#F472B6", "#FB923C"), "beyaz": ("#3B6EF5", "#8B5CF6", "#06B6D4", "#10B981")}
NIGHT_GRAD = ("radial-gradient(1100px 560px at 8% -10%, rgba(91,140,255,.13), transparent 62%),"
              "radial-gradient(900px 480px at 96% 0%, rgba(167,139,250,.10), transparent 60%),"
              "radial-gradient(800px 420px at 60% 112%, rgba(34,211,238,.06), transparent 60%)")


def theme_vars(key, t):
    """v4.3: renkli çerçeve (halka) ve vurgu renkleri — temaya göre."""
    r = RINGS.get(key) or RINGS["gece"]
    al = (.42, .24, .20, .34) if t.get("light") else (.58, .32, .28, .46)

    def a_(hexc, a):
        h = hexc.lstrip("#")
        return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{a})"
    ring = (f"linear-gradient(135deg,{a_(r[0], al[0])},{a_(r[1], al[1])} 38%,{a_(r[2], al[2])} 68%,"
            f"{a_(r[3], al[3])})")
    return (f':root{{--acc:{r[0]};--acc2:{r[1]};--panel:{t["panel"]};--panel2:{t["panel2"]};'
            f'--border:{t["border"]};--ring:{ring}}}')


def theme_css(key):
    t = THEMES.get(key) or THEMES["gece"]
    if key == "gece" and not t.get("grad"):
        t = dict(t, grad=NIGHT_GRAD)
    grad = (f"background-image:{t['grad']};background-attachment:fixed;background-repeat:no-repeat;"
            if t.get("grad") else "background-image:none;")
    return (
        "<style>"
        f'[data-testid="stAppViewContainer"],.stApp,body{{background-color:{t["bg"]};{grad}}}'
        '[data-testid="stMain"],[data-testid="stMainBlockContainer"],section.main{background:transparent}'
        + theme_vars(key, t) +
        f'.regime,.jt{{background:{t["panel"]};border-color:{t["border"]}}}'
        f'.tile,.card,.nwi,.funnel div{{background:{t["panel2"]}}}'
        f'.dot-live{{background:{t["dot"]}}}'
        + (LIGHT_CSS if t.get("light") else "") +
        "</style>")


def panel(label, key):
    """Başlıktaki açılır kutu: st.popover varsa onu, yoksa expander'ı kullanır."""
    p = getattr(st, "popover", None)
    return p(label) if p else st.expander(label)


def notes_body():
    n = ss.notes
    H(f'<div style="font-size:13px;font-weight:800;margin-bottom:4px">Notifications</div>'
      f'<div class="muted small">Triggered price alerts, earnings of your watchlist, economic data and fresh '
      f'breakouts from the AI scan.</div>')
    if not n:
        H('<div class="muted" style="padding:10px 0">No notifications yet.</div>')
    else:
        rows = ""
        for x in n[:20]:
            rows += (f'<a class="nw" target="_self" href="{link(sec=x.get("sec") or "Markets", sym=x["ticker"] or ACTIVE)}">'
                     f'<span class="nwb"><b>{esc(x["title"])}</b>'
                     f'<span class="muted small nwm">{esc(x["body"])} · {esc(x["at"])}</span></span>'
                     f'<span class="nwx">→</span></a>')
        H(rows)
    if button("Mark as read", key="btn_notes_seen"):
        ss.notes_seen = len(ss.notes)
        st.rerun()
    if button("Clear notifications", key="btn_notes_clear"):
        gone = list(ss.get("notes_gone") or [])
        gone += [f'{x["ticker"]}|{x["day"]}' for x in ss.notes]
        ss.notes_gone = list(dict.fromkeys(gone))[-300:]
        ss.notes, ss.notes_seen = [], 0
        st.rerun()
    notify_settings()


NTF_KEYS = {"on": "ntf_on", "price": "ntf_price", "earn_up": "ntf_eup", "earn_res": "ntf_eres", "macro": "ntf_macro",
            "macro_impact": "ntf_imp", "ai": "ntf_ai", "hype": "ntf_hype", "bot": "ntf_bot", "push": "ntf_push", "email": "ntf_email",
            "browser": "ntf_browser"}


def _notify_save(new):
    """Bildirim ayarlarını hesabın kalıcı profiline hemen yazar (yeniden başlatmayı ve cihaz değişimini aşar)."""
    user = (ss.get("auth") or {}).get("user")
    if not user:
        return
    try:
        prof = bk.profile_get(user) or {}
        prof["notify"] = dict(new)
        bk.profile_put(user, prof, sync=True)
        ss["_prof_sig"] = None          # sonraki _save_state tam profili de yazsın
        ss["_ntf_saved"] = pd.Timestamp.now(tz=md.TZ).strftime("%H:%M:%S")
    except Exception as ex:
        ss["_ntf_err"] = f"{type(ex).__name__}"


def notify_settings():
    """Cihaza bildirim: hangi olaylar, hangi kanallar (push · e-posta · tarayıcı)."""
    n = bk.notify_prefs({"notify": ss.get("notify")})
    for k, wk in NTF_KEYS.items():
        if wk not in ss:
            ss[wk] = n[k]
    with st.expander("Send to my device", expanded=False):
        st.checkbox("Notifications on", key="ntf_on")
        H('<div style="font-size:12px;font-weight:700;margin:6px 0 2px 0">What</div>')
        st.checkbox("Price alerts (set in any chart with the bell tool)", key="ntf_price")
        st.checkbox("Earnings ahead — watchlist companies, 5 days before and on the day", key="ntf_eup")
        st.checkbox("Earnings results — Beat / Miss with a short summary", key="ntf_eres")
        st.checkbox("Economic data when it is released (currencies chosen in the calendar)", key="ntf_macro")
        st.selectbox("Economic data importance", ["High", "Medium +"], key="ntf_imp")
        st.checkbox("Impulse levels — fresh breakouts found by the AI scan", key="ntf_ai")
        st.checkbox("Viral buzz — a watchlist company's hype indicator turns Viral", key="ntf_hype")
        st.checkbox("Demo trades — automatic bot buys / sells and triggered stop-loss / take-profit orders",
                    key="ntf_bot")
        H('<div style="font-size:12px;font-weight:700;margin:6px 0 2px 0">Where</div>')
        push = st.checkbox("Push to phone / computer (also when Pulse is closed)", key="ntf_push")
        topic = n.get("topic") or ""
        if push and not topic:
            topic = bk.new_topic()
        if push:
            H(f'<div class="muted small">1. Install the free <b>ntfy</b> app (iPhone / Android) or open '
              f'<span class="mono">{esc(bk.push_server().replace("https://", ""))}/app</span> on a computer.<br>'
              f'2. Subscribe to this topic — it is your private channel, keep it to yourself:</div>'
              f'<div class="mono" style="font-size:14px;font-weight:700;margin:4px 0 6px 0;user-select:all">'
              f'{esc(topic)}</div>')
        if bk.mail_ready():
            st.checkbox(f"Email to {(ss.get('auth') or {}).get('user', '')}", key="ntf_email")
        else:
            H('<div class="muted small">Email: not set up for this app yet (owner → Account).</div>')
        st.checkbox("Pop-up in this browser while Pulse is open", key="ntf_browser")
        if ss.get("ntf_browser"):
            st.button("Allow browser notifications", key="ntf_allow",
                      help="Your browser asks once for permission. On iPhone use the push app instead.")
        if button("Send a test notification", key="ntf_test"):
            cur = {k: ss.get(wk) for k, wk in NTF_KEYS.items()}
            cur["topic"] = topic
            used = bk.deliver((ss.get("auth") or {}).get("user"), cur, "test", "Pulse test notification",
                              "If you can read this, notifications reach this device.", tags=["bell"])
            ss["_ntf_msg"] = "Test sent via: " + ", ".join({"inbox": "this page", "push": "push", "email": "email"}[u]
                                                           for u in used)
        if ss.get("_ntf_msg"):
            H(f'<div class="gtext small">{esc(ss.pop("_ntf_msg"))}</div>')
        ms = bk.monitor_status()
        last = pd.Timestamp(ms["last"], unit="s", tz="UTC").tz_convert(md.TZ).strftime("%H:%M") if ms["last"] else "—"
        stt = bk.store_status()
        keep = ("saved to your account — they come back on every device and after a restart"
                if stt["mode"] == "github" and stt["ok"] else
                "saved to your account on this server — set up permanent storage (Account → Storage & email) so "
                "they also survive a restart")
        H(f'<div class="muted small" style="margin-top:6px">These settings are {keep}'
          f'{" · last saved " + ss["_ntf_saved"] if ss.get("_ntf_saved") else ""}.<br>Pulse checks every '
          f'{bk.TICK_SEC // 60} minutes on the server '
          f'({"running" if ms["running"] else "starts with the next page load"}, last check {last}). '
          + ('A 24/7 worker is running next to this app — bots, stops, limit orders and alerts keep going while the '
             'page is closed.</div>' if (ms.get("worker") or {}).get("alive") else
             'Streamlit puts the app to sleep after about 12 hours without a visit; nothing is checked while it '
             'sleeps — run <code>worker.py</code> on a PC / VPS for 24/7 operation (README → v5.8).</div>'))
    new = {k: ss.get(wk) for k, wk in NTF_KEYS.items()}
    new["topic"] = topic if new.get("push") else (n.get("topic") or "")
    if new != ss.get("notify"):
        ss.notify = new
        _notify_save(new)       # anında kaydet: arka plan izleyicisi ve sonraki açılış bunu okur


_NTF_JS = """<script>
(function(){
  var P = window.parent;
  if (!P.__pulseNtfHook) {
    P.__pulseNtfHook = true;
    P.document.addEventListener('click', function(e){
      if (e.target && e.target.closest && e.target.closest('.st-key-ntf_allow')) {
        try { if (P.Notification && P.Notification.permission !== 'granted') P.Notification.requestPermission(); }
        catch (err) {}
      }
    }, true);
  }
  var items = __ITEMS__;
  if (items.length && P.Notification && P.Notification.permission === 'granted') {
    items.forEach(function(it){
      try { new P.Notification(it.t, {body: it.b, tag: 'pulse-' + it.i}); } catch (err) {}
    });
  }
})();
</script>"""


def notify_pull():
    """Sunucunun bu hesap için ürettiği yeni bildirimleri sayfaya düşürür (zil listesi, toast, tarayıcı)."""
    user = (ss.get("auth") or {}).get("user")
    items = bk.inbox_since(user, ss.get("notes_last") or 0) if user else []
    fresh = []
    if items:
        ss.notes_last = items[-1]["id"]
        gone = set(ss.get("notes_gone") or [])
        now = time.time()
        for it in items:
            k = f'{it["sym"]}|n{it["id"]}'
            if k in gone:
                continue
            ss.notes.insert(0, {"ticker": it["sym"], "day": f'n{it["id"]}',
                                "sec": "Markets" if it["sym"] else "Forex & News",
                                "at": pd.Timestamp(it["ts"], unit="s", tz="UTC").tz_convert(md.TZ).strftime("%b %d %H:%M"),
                                "title": it["title"], "body": it["body"]})
            if now - it["ts"] < 900:
                fresh.append(it)
        del ss.notes[60:]
        for it in fresh[-3:]:
            st.toast(f'🔔 {it["title"]}')
    show = fresh[-3:] if (ss.get("notify") or {}).get("browser", True) else []
    js = json.dumps([{"t": it["title"], "b": it["body"], "i": it["id"]} for it in show]).replace("</", "<\\/")
    components.html(_NTF_JS.replace("__ITEMS__", js), height=0)


_frag0 = getattr(st, "fragment", None) or getattr(st, "experimental_fragment", None)
if _frag0 is not None:
    try:
        notify_live = _frag0(run_every=60)(notify_pull)        # sayfa açıkken dakikada bir bakar
    except TypeError:
        notify_live = notify_pull
else:
    notify_live = notify_pull


def _pulse_live_impl(sym, info):
    _pulse_section(sym, info)


if _frag0 is not None:
    try:
        pulse_live = _frag0(run_every=600)(_pulse_live_impl)
    except TypeError:
        pulse_live = _pulse_live_impl
else:
    pulse_live = _pulse_live_impl


# v5.51 (Besitzer: 1-Minuten-Kerzen sollen sich live und flüssig bewegen, auch rund um die New Yorker Eröffnung) —
#   ein 5-s-Fragment holt nur die letzten Kerzen (md.get_live_tail, 4 s gemeinsamer Cache) und reicht sie per
#   postMessage an das laufende Chart-iframe weiter. Das Chart selbst wird dabei nicht neu gesendet (kein Flackern,
#   Zoom / Verschiebung bleiben); es zieht die aktuelle Kerze weich nach und hängt neue Minuten an.
_TAIL_JS = """<script>(function(){try{var m=__MSG__,P=window.parent.document;
P.querySelectorAll('iframe').forEach(function(f){var s=(f.getAttribute('src')||'')+' '+(f.getAttribute('title')||'');
if(s.indexOf('pulse_chart')<0)return;try{f.contentWindow.postMessage(m,'*');}catch(e){}});}catch(e){}})();</script>"""


def _tail_open(sym):
    """Lohnt sich das Nachladen gerade? Krypto / FX / Futures immer; Auslandsbörsen immer (Cache begrenzt die Last);
    US-Werte und Indizes während der regulären Sitzung (1 Minute Vorlauf, 2 Minuten Nachlauf)."""
    s_ = str(sym).upper()
    if s_.endswith(("-USD", "-USDT", "-EUR", "=X", "=F")) or ("." in s_ and not s_.startswith("^")):
        return True
    try:
        now = pd.Timestamp.now(tz=md.ET)
        h_ = md.us_hours(now)
        m_ = now.hour * 60 + now.minute
        return bool(h_) and h_[0] - 1 <= m_ <= h_[1] + 2
    except Exception:
        return False


def _chart_tail_body(sym, tf):
    tfn = ch.norm_tf(tf)
    spec = ch.INTERVALS.get(tfn) or {}
    if not spec.get("src") or spec.get("agg") or not _tail_open(sym):
        return
    try:
        bars = md.get_live_tail(sym, spec["src"][1])
    except Exception:
        bars = []
    if bars:
        msg = json.dumps({"type": "pulse:tail", "sym": sym, "interval": tfn, "bars": bars}).replace("</", "<\\/")
        components.html(_TAIL_JS.replace("__MSG__", msg), height=0)


if _frag0 is not None:
    try:
        chart_tail_live = _frag0(run_every=3)(_chart_tail_body)   # v5.54: 3 s (Yahoo-Cache 4 s) → Kerze bewegt sich öfter
    except TypeError:
        chart_tail_live = None
else:
    chart_tail_live = None


def account_body():
    H(f'<div style="font-size:13px;font-weight:800">Account</div>'
      f'<div class="muted small">Local session · <span class="mono">{esc(SID)}</span></div>'
      f'<div class="muted small" style="margin-top:2px">Settings are kept for this browser session; '
      f'if you share the link it opens with the same settings.</div>')
    au = ss.get("auth") or {}
    H(f'<div class="muted small" style="margin-top:6px">Signed in as <b>{esc(au.get("user") or "")}</b> · your '
      f'watchlist, alerts and settings belong to this account and load on every device you sign in on · you are '
      f'signed out after {AUTH_IDLE // 60} minutes without activity</div>')
    if button("Sign out", key="btn_signout"):
        ss.auth = None
        ss["auth_mode"] = None
        st.rerun()
    if is_owner():
        users_admin()
    H('<div style="font-size:12px;font-weight:700;margin:12px 0 4px 0">Background theme</div>')
    names = [THEMES[k]["name"] for k in THEMES]
    cur = THEMES.get(ss.get("theme") or "gece", THEMES["gece"])["name"]
    picked = seg("Theme", names, "w_theme", cur)
    key = next((k for k, v in THEMES.items() if v["name"] == picked), "gece")
    if key != ss.get("theme"):
        ss.theme = key
        st.rerun()
    def _rgb(h):     # rgb() yazımı beyaz temadaki renk dönüşümünden etkilenmez → örnekler gerçek renginde
        h = h.lstrip("#")
        return "rgb(%d,%d,%d)" % (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    sw = "".join(f'<span title="{esc(v["name"])}" style="width:26px;height:26px;border-radius:8px;'
                 f'display:inline-block;border:2px solid {ACCENT if k == ss.theme else "transparent"};'
                 f'background:{_rgb(v["bg"])};box-shadow:inset 0 0 0 1px {_rgb(v["border"])}"></span>'
                 for k, v in THEMES.items())
    H(f'<div style="display:flex;gap:7px;margin-top:8px">{sw}</div>')
    H('<div style="font-size:12px;font-weight:700;margin:14px 0 4px 0">Data</div>')
    if button("Clear cache and reload", key="btn_cacheclear"):
        for fn in (md.get_market_snapshot, md.get_daily_batch, md.get_intraday_batch,
                   md.get_universe_history):
            try:
                fn.clear()
            except Exception:
                pass
        for fn in (run_ai_scan, run_scan, ch.build_payload, get_regime):
            try:
                fn.clear()
            except Exception:
                pass
        ss.ai_nonce = int(ss.get("ai_nonce", 0)) + 1
        st.toast("Cache cleared — reloading data")
        st.rerun()
    H('<div class="muted small" style="margin-top:8px">Prices from Yahoo Finance, scan universe from the Nasdaq '
      'screener, sentiment from CNN, calendar from ForexFactory.</div>')


def render_sidebar():
    """v4.3: bölümler solda alt alta (Main Menu · Trading · Other) + demo hesabının kısa özeti."""
    sb = getattr(st, "sidebar", None)
    if sb is None:
        return
    body = f'<a class="side-brand" target="_self" href="{link(sec="Markets")}">{LOGO_SVG}<span>Pulse</span></a>'
    for grp, items in NAV_GROUPS:
        body += f'<div class="side-grp">{esc(grp)}</div><nav class="navbar side">' + "".join(
            f'<a class="{"active" if s_ == SEC else ""}" target="_self" '
            f'href="{link(sec=s_, opp=None, aip=None, sector=None)}">{NAV_ICON.get(s_, "")}<span>{esc(s_)}</span></a>'
            for s_ in items) + '</nav>'
    try:
        acct = bk.demo_get(_me())
        eq = float((acct.get("eq") or [[0, acct["start"]]])[-1][1])
        ch_ = (eq / float(acct["start"]) - 1) * 100
        body += (f'<a class="side-card" target="_self" href="{link(sec="Demo")}"><span class="sc-k">Demo · '
                 f'{esc(acct.get("name") or "Account")}</span>'
                 f'<b class="mono">{money(eq, acct["ccy"], 0)}</b><span style="color:{col(ch_)};font-size:11.5px;'
                 f'font-weight:700">{pct(ch_)}</span></a>')   # v5.52 (Besitzer): "N bots running" entfernt
    except Exception:
        pass
    body += _ibkr_card()
    # v5.64 (Besitzer): IBKR-Kachel exakt mittig zwischen Demo und „Ask Pulse AI“ — die AI-Karte steht im selben
    #   Markdown-Block (vorher eigener Block + eigener Style-Block → zusätzliche Streamlit-Abstände darunter); beide
    #   Abstände sind jetzt dieselben 14 px aus CSS
    if ai is not None:
        body = _AI_SB_CSS + body + _AI_CARD
    with sb:
        H(body)
        render_ai_launcher(card=False)    # v5.59: Pulse AI — öffnet das Panel neben der Seitenleiste


def _ibkr_card():
    """v5.55 (Besitzer): zweite Kachel unter der Demo-Kachel — Status des verknüpften Interactive-Brokers-Kontos.
    Die Werte schreibt der Worker (broker.py, nur lesend, alle ~60 s) in "ibkr_status". Ohne Verbindung steht ein ehrlicher
    Status mit Grund statt Zahlen; veraltete Werte werden mit Uhrzeit als solche gekennzeichnet."""
    try:
        st_ = bk._local_read("ibkr_status") or {}
    except Exception:
        st_ = {}
    now_ = time.time()
    live_ = bool(st_.get("ok")) and now_ - float(st_.get("ts") or 0) < 180
    mode_ = "Live" if st_.get("live") else "Paper"
    ccy = st_.get("ccy") or "USD"
    net = st_.get("net")
    acc = str(st_.get("account") or "")
    acc_t = ("····" + acc[-3:]) if len(acc) >= 3 else ""
    if live_ and net is not None:
        upl = st_.get("upl")
        sub = ""
        if st_.get("avail") is not None:
            sub += f'Available {money(float(st_["avail"]), ccy, 0)}'
        if upl is not None:
            u_ = float(upl)
            sub += (" · " if sub else "") + f'<span style="color:{col(u_)};font-weight:700">' \
                                            f'{"+" if u_ >= 0 else ""}{money(u_, ccy, 0)} open</span>'
        dot, stat = "on", f"Connected · {mode_}" + (f" · {acc_t}" if acc_t else "")
        big = money(float(net), ccy, 0)
        sub_h = f'<span class="sc-sub">{sub}</span>' if sub else ""
    else:
        dot = "warn" if st_.get("ts") else ""
        if net is not None and st_.get("ok_ts"):
            t_ = pd.Timestamp(float(st_["ok_ts"]), unit="s", tz="UTC").tz_convert(md.TZ).strftime("%H:%M")
            big, sub_h = money(float(net), ccy, 0), f'<span class="sc-sub">Last known value · {t_}</span>'
        else:
            big = "Not linked"
            why = str(st_.get("err") or "").strip()
            sub_h = ('<span class="sc-sub">' + esc(why[:70] if why else "Bridge is off — start the worker with "
                                                    "PULSE_BROKER=ibkr") + '</span>')
        stat = "Offline" if st_.get("ts") else "Not connected"
    return (f'<div class="side-card ib"><span class="sc-k">Interactive Brokers</span><b class="mono">{big}</b>{sub_h}'
            f'<span class="sc-b"><i class="{dot}"></i>{esc(stat)}</span></div>')


def render_header():
    H(theme_css(ss.get("theme") or "gece"))
    render_sidebar()
    nav = "".join(f'<a class="{"active" if s == SEC else ""}" target="_self" '
                  f'href="{link(sec=s, opp=None, aip=None, sector=None)}">{esc(s)}</a>' for s in SECTIONS)
    # dar ekranda (yan menü kapalıyken) bölümler üstte de durur; geniş ekranda gizlidir
    H(f'<div class="hdr top"><div class="brand">{LOGO_SVG}<span>Pulse</span></div><nav class="navbar top">{nav}'
      f'</nav></div>')
    c2, c3 = st.columns([6.4, 1.6], vertical_alignment="center")
    with c2:
        q = st.text_input("Search", key="q", placeholder="🔍  Search symbol, FX pair, indicator…",
                          label_visibility="collapsed")
    with c3:
        n_new = max(0, len(ss.notes) - int(ss.get("notes_seen") or 0))
        p1, p2 = st.columns(2)
        with p1:
            with panel(f"🔔 {n_new}" if n_new else "🔔", "pop_notes"):
                notes_body()
        with p2:
            with panel("A", "pop_acct"):
                account_body()
    H('<div class="hdr-line"></div>')
    if q and q.strip():
        render_search(q.strip()[:60])


def health_panel():
    h = md.get_data_health()
    ok = lambda b: "✅" if b else "⚠️"
    label = "🟢 Live data" if h["yf_ok"] else "🟡 Price data is sample right now"
    with st.expander(f"🔎 Data sources — {label}", expanded=not h["yf_ok"]):
        H(f'<div class="small" style="line-height:1.9">{ok(h["yf_ok"])} Prices / charts / news (Yahoo): '
          f'{esc(h["yf_msg"])}<br>{ok(h["cnn_ok"])} Fear &amp; Greed (CNN)<br>{ok(h["cal_ok"])} Economic calendar '
          f'(ForexFactory)</div>')
        if not h["yfinance_installed"]:
            st.warning("The `yfinance>=0.2.54` line is missing from requirements.txt, or an old file is uploaded. "
                       "Upload the current requirements.txt and reboot.")
        elif not h["yf_ok"]:
            st.info("Yahoo is temporarily not responding (common for shared cloud IPs). Data is retried automatically "
                    "within 1–2 minutes; meanwhile sample data is shown, **clearly labelled**.")


# ======================================================================
# BÖLÜM: PİYASALAR
# ======================================================================
def range_controls(lb_key, tf_key):
    """Lookback (görünür dönem) ve mum aralığı — iki ayrı seçim."""
    apply_pending_tf(tf_key)
    if ss.get(tf_key) not in TF_LIST:
        ss[tf_key] = ch.norm_tf(ss.get(tf_key) or ss.get("_last_" + tf_key) or TF_DEF)
    c1, c2 = st.columns([3.3, 1], vertical_alignment="bottom")
    with c1:
        H('<div class="muted small" style="margin:12px 0 3px 0">Lookback period</div>')
        lb = seg("Lookback period", LB_LIST, lb_key, LB_DEF)
    with c2:
        tf = st.selectbox("Candle interval", TF_LIST, key=tf_key, format_func=lambda t: TF_NAME.get(t, t))
    ss["_last_" + tf_key] = tf
    return lb, tf


def period_stats(df, dec):
    """Lookback dönemi: açılış, yüksek, düşük, kapanış ve dönem getirisi."""
    if df is None or df.empty:
        return ""
    o, c = float(df["Open"].iloc[0]), float(df["Close"].iloc[-1])
    ch_ = (c / o - 1) * 100 if o else 0.0
    return (f'<span class="muted">Open <span class="mono" style="color:{TXT}">{tr(o, dec)}</span></span>'
            f'<span class="muted">High <span class="mono" style="color:{TXT}">{tr(df["High"].max(), dec)}</span></span>'
            f'<span class="muted">Low <span class="mono" style="color:{TXT}">{tr(df["Low"].min(), dec)}</span></span>'
            f'<span class="muted">Close <span class="mono" style="color:{TXT}">{tr(c, dec)}</span></span>'
            f'<span class="muted">Period <span class="mono" style="color:{col(ch_)};font-weight:600">'
            f'{pct(ch_)}</span></span>')


# ======================================================================
# v4.0 — Bilanço (earnings): şirket özetindeki kart + haftalık takvim
# ======================================================================
E_WHEN = {"bmo": "before the market opens", "amc": "after the market closes", "": "time of day not announced yet"}
E_NOSTOCK = ("ETF", "INDEX", "CURRENCY", "CRYPTOCURRENCY", "FUTURE", "MUTUALFUND")


def _eday(d):
    try:
        return pd.Timestamp(d).strftime("%a, %b %d, %Y")
    except Exception:
        return str(d)


def _est_snapshot(sym, date=None):
    """Açıklanmadan önce saklanan beklentiler (arka plan izleyicisi kaydeder)."""
    try:
        return ((bk.kv_get("state") or {}).get("earn_est") or {}).get(sym) or {}
    except Exception:
        return {}


def earnings_card(sym, d=None, cur="USD"):
    """Grafiğin hemen altındaki kompakt bilanço şeridi: sıradaki tarih + beklentiler (≤ 5 gün: kırmızı) ve
    son bilançonun beklentiyle karşılaştırması (Beat / Miss). Yalnızca kaynakların verdiği rakamlar."""
    qt = str((d or {}).get("quote_type") or "").upper()
    if any(c in sym for c in "=^") or sym.endswith("-USD") or qt in E_NOSTOCK:
        return
    if (d or {}).get("src") == "mock":
        H('<div class="earn-wrap"><div class="earn-box"><span class="earn-k">EARNINGS</span>'
          '<span class="earn-none">Live company data is not reachable right now, so no earnings date is shown '
          '(sample data is never used here).</span></div></div>')
        return
    info = md.get_earnings_info(sym)
    if info.get("src") != "real":
        H('<div class="earn-wrap"><div class="earn-box"><span class="earn-k">EARNINGS</span>'
          '<span class="earn-none">No earnings date available from Nasdaq or Yahoo Finance for this symbol '
          'right now.</span></div></div>')
        return
    nx, ls = info.get("next"), info.get("last")
    m = lambda x: big(x, cur)
    item = lambda k, v, tip="": (f'<span class="earn-i"{f" title={chr(34)}{esc(tip)}{chr(34)}" if tip else ""}>'
                                 f'<i>{k}</i>{v}</span>')
    box_n = ""
    if nx:
        days = nx.get("days")
        hot = days is not None and 0 <= days <= 5
        when = {"bmo": "before open", "amc": "after close", "": "time TBA"}.get(nx.get("when") or "", "")
        cd = ("" if days is None else "results due" if days < 0 else "TODAY" if days == 0
              else "TOMORROW" if days == 1 else f"in {days} days")
        est = []
        if en._ok(nx.get("eps_est")):
            tip = "Analyst consensus"
            if en._ok(nx.get("eps_low")) and en._ok(nx.get("eps_high")) and nx["eps_low"] != nx["eps_high"]:
                tip += f' · range {tr(nx["eps_low"], 2)} – {tr(nx["eps_high"], 2)}'
            if nx.get("n"):
                tip += f' · {nx["n"]} analysts'
            ya = nx.get("year_ago_eps")
            if en._ok(ya) and ya > 0:
                tip += f' · a year ago {tr(ya, 2)} ({pct((nx["eps_est"] / ya - 1) * 100, 0)})'
            est.append(item("EPS est", f'<b>{tr(nx["eps_est"], 2)}</b>', tip))
        if en._ok(nx.get("ni_est")):
            est.append(item("Net income est", f'<b>{m(nx["ni_est"])}</b>', "EPS estimate × diluted shares"))
        if en._ok(nx.get("rev_est")):
            est.append(item("Revenue est", f'<b>{m(nx["rev_est"])}</b>', "Analyst consensus"))
        row = "".join(est) or '<span class="earn-i"><i>no analyst estimates for this quarter</i></span>'
        conf = ("date confirmed" if nx.get("confirmed") else "date not confirmed yet")
        box_n = (f'<div class="earn-box{" earn-hot" if hot else ""}" title="{esc(conf)} · '
                 f'{esc(nx.get("source") or "")}"><div class="earn-top">'
                 f'<span class="earn-k">{"⚠ EARNINGS SOON" if hot else "NEXT EARNINGS"}</span>'
                 f'<span class="earn-cd">{esc(cd)}</span></div>'
                 f'<div class="earn-date">{esc(_eday(nx["date"]))} <span class="earn-sub">· {esc(when)} · '
                 f'{esc(conf)}</span></div><div class="earn-f">{row}</div></div>')
    else:
        box_n = ('<div class="earn-box"><span class="earn-k">NEXT EARNINGS</span>'
                 '<span class="earn-none">The company has not announced the next date yet.</span></div>')
    box_l = ""
    if ls:
        v = ls.get("verdict")
        vc = {"Beat": UP, "Miss": DOWN}.get(v, NEU)
        snap = _est_snapshot(sym)
        rev_est = ls.get("rev_est") or (snap.get("rev_est") if snap.get("date") == ls.get("date") else None)
        rows = []
        if en._ok(ls.get("eps")):
            s_ = f'<b>{tr(ls["eps"], 2)}</b>'
            tip = "Reported EPS"
            if en._ok(ls.get("eps_est")):
                s_ += f' <span class="muted">vs {tr(ls["eps_est"], 2)}</span>'
                tip += f' vs {tr(ls["eps_est"], 2)} expected'
                if en._ok(ls.get("surprise_pct")):
                    s_ += f' <b style="color:{vc}">{pct(ls["surprise_pct"], 1)}</b>'
            if en._ok(ls.get("eps_yoy")):
                tip += f' · {pct(ls["eps_yoy"], 0)} year over year'
            rows.append(item("EPS" + (" (GAAP)" if ls.get("gaap") else ""), s_, tip))
        if en._ok(ls.get("ni_adj")) and en._ok(ls.get("ni_est")):
            rows.append(item("Net income", f'<b>{m(ls["ni_adj"])}</b> <span class="muted">vs {m(ls["ni_est"])}</span>',
                             "EPS × diluted shares, against the same calculation on the estimate"))
        elif en._ok(ls.get("ni")):
            rows.append(item("Net income", f'<b>{m(ls["ni"])}</b>', "Reported (GAAP)"))
        if en._ok(ls.get("rev")):
            s_ = f'<b>{m(ls["rev"])}</b>'
            tip = "Reported revenue"
            if en._ok(rev_est) and rev_est:
                s_ += (f' <span class="muted">vs {m(rev_est)}</span> <b style="color:{col(ls["rev"] - rev_est)}">'
                       f'{pct((ls["rev"] / rev_est - 1) * 100, 1)}</b>')
                tip += f' vs {m(rev_est)} expected'
            if en._ok(ls.get("rev_yoy")):
                tip += f' · {pct(ls["rev_yoy"], 0)} year over year'
            rows.append(item("Revenue", s_, tip))
        if en._ok(ls.get("reaction_pct")):
            rows.append(item("Stock since", f'<b style="color:{col(ls["reaction_pct"])}">'
                                            f'{pct(ls["reaction_pct"], 1)}</b>', "Price change since the report"))
        rep = (f'reported {esc(_eday(ls["date"]))}' if ls.get("date") else "")
        per = f'quarter to {pd.Timestamp(ls["period_end"]).strftime("%b %Y")}' if not ls.get("fresh") else ""
        badge = (f'<span class="earn-v" style="color:{vc};background:{vc}22;border-color:{vc}66">{esc(v.upper())}</span>'
                 if v else '<span class="earn-sub">no estimate to compare</span>')
        box_l = (f'<div class="earn-box"><div class="earn-top"><span class="earn-k">LAST REPORT</span>{badge}</div>'
                 f'<div class="earn-date earn-date-sm">{esc(" · ".join(x for x in (per, rep) if x))}</div>'
                 f'<div class="earn-f">{"".join(rows)}</div></div>')
    H(f'<div class="earn-wrap">{box_n}{box_l}</div>')      # v4.4: kaynak satırı kaldırıldı


ECAL_TOP = 12


def _ecal_item(x, wl, past):
    """Takvim satırı: logo, sembol, şirket adı ve beklenen EPS (açıklandıysa sonuç ve Beat / Miss)."""
    name = x.get("name") or md.company_name(x["sym"])
    tip = [name]
    sub, mark = "", ""
    if x.get("eps_est") is not None:
        sub = f'EPS est {tr(x["eps_est"], 2)}'
        tip.append(f'EPS expected {tr(x["eps_est"], 2)}' + (f' ({x["n"]} analysts)' if x.get("n") else ""))
    if x.get("cap"):
        tip.append(f'market cap {big(x["cap"], "USD")}')
    if past and x.get("eps") is not None and x.get("eps_est"):
        v = md.earnings_verdict(x["eps"], x["eps_est"])
        c_ = UP if v == "Beat" else DOWN if v == "Miss" else MUT
        sp = x.get("surprise")
        if not en._ok(sp):
            sp = (x["eps"] / x["eps_est"] - 1) * 100 if x["eps_est"] else None
        tip.append(f'reported {tr(x["eps"], 2)} vs {tr(x["eps_est"], 2)} expected — {v}')
        sub = (f'<span style="color:{c_}">{tr(x["eps"], 2)}'
               + (f' ({pct(sp, 1)})' if en._ok(sp) else "") + '</span>')
        mark = f'<span class="eres" style="color:{c_}">{"▲" if v == "Beat" else "▼" if v == "Miss" else "•"}</span>'
    fc = md.earn_focus(x["sym"])               # v5.3: Magnificent 7 / Mega-Cap etiketi (alt satırda), ★ = izleme listesi
    tag = (f'<span class="etag2" title="Magnificent 7">M7</span>' if fc == "mag7" else
           f'<span class="etag2 mega" title="One of the 10 largest other US-listed companies">MEGA</span>' if fc == "mega"
           else "")
    star = '<span class="estar" title="on your watchlist">★</span>' if x["sym"] in (wl or ()) else ""
    return (f'<a class="eco" target="_self" title="{esc(" · ".join(tip))}" '
            f'href="{link(sec="Markets", sym=x["sym"], f="chart")}">'
            f'<span class="ecotop">{avatar(x["sym"], 20, name)}<span class="et">{esc(x["sym"])}</span>{star}{mark}</span>'
            f'<span class="esub">{tag}{sub or esc(name[:26])}</span></a>')


def _ecal_slot(rows, wl, past):
    if not rows:
        return '<div class="enone">—</div>'
    rows = sorted(rows, key=lambda x: -(x.get("cap") or 0))
    top, rest = rows[:ECAL_TOP], rows[ECAL_TOP:ECAL_TOP + 40]
    h = "".join(_ecal_item(x, wl, past) for x in top)
    if rest:
        h += (f'<details class="emore"><summary>+{len(rows) - ECAL_TOP} more</summary>'
              + "".join(_ecal_item(x, wl, past) for x in rest) + '</details>')
    return h


def render_earnings_week():
    """Markets: haftalık bilanço takvimi — 5 işlem günü, gün başına Before Open / After Close."""
    offs = list(range(-4, 5))
    base = md.earnings_week_start(0)

    def _lab(o):
        mon = base + pd.Timedelta(days=7 * o)
        fri = mon + pd.Timedelta(days=4)
        rng = f'{mon.strftime("%b %d")} – {fri.strftime("%b %d") if fri.month != mon.month else fri.strftime("%d")}'
        name = {0: "Current week", 1: "Next week", -1: "Last week"}.get(o) or \
            (f"In {o} weeks" if o > 0 else f"{-o} weeks ago")
        return f"{name} · {rng}"
    if ss.get("w_earnwk") not in offs:
        ss["w_earnwk"] = 0
    with st.container(border=True):
        c1, c2 = st.columns([3, 1.25], vertical_alignment="center")
        with c1:
            H(f'<div class="sec-head" style="margin:0"><h3>Earnings Calendar</h3><span class="muted small">'
              f'your {len(ss.watchlist)} watchlist companies + the Magnificent 7 + 10 more mega caps · click one for '
              f'its chart</span></div>')
        with c2:
            off = st.selectbox("Earnings week", offs, key="w_earnwk", format_func=_lab,
                               label_visibility="collapsed")
        monday = base + pd.Timedelta(days=7 * int(off or 0))
        wk = md.get_earnings_week(str(monday.date()))
        if wk["src"] != "real":
            H('<div class="muted" style="padding:14px 2px">The earnings calendar cannot be loaded right now (Nasdaq '
              'did not answer). It is retried automatically in a few minutes.</div>')
            return
        today = md.us_today()
        wl = set(ss.watchlist)
        # v4.1: izleme listesi · v5.3: + Magnificent 7 + 10 büyük şirket (her zaman)
        wk = {"src": wk["src"], "days": [
            {**day, **{slot: [x for x in day[slot] if x["sym"] in wl or md.earn_focus(x["sym"])]
                       for slot in ("bmo", "amc", "tbd")}}
            for day in wk["days"]]}
        n_all = sum(len(d[s_]) for d in wk["days"] for s_ in ("bmo", "amc", "tbd"))
        cols = ""
        for day in wk["days"]:
            dts = pd.Timestamp(day["date"])
            past = dts < today
            is_today = dts == today
            n = len(day["bmo"]) + len(day["amc"]) + len(day["tbd"])
            tbd = sorted(day["tbd"], key=lambda x: -(x.get("cap") or 0))
            tb = (f'<div class="etbd"><span class="muted">Time not announced:</span> '
                  + "".join(_ecal_item(x, wl, past) for x in tbd) + '</div>') if tbd else ""
            body = (f'<div class="eslots"><div class="eslot"><div class="eslot-h"><span class="esun">☀</span> Before '
                    f'Open</div>{_ecal_slot(day["bmo"], wl, past)}</div>'
                    f'<div class="eslot"><div class="eslot-h"><span class="emoon">☾</span> After Close</div>'
                    f'{_ecal_slot(day["amc"], wl, past)}</div></div>{tb}') if day["ok"] else \
                '<div class="muted small" style="padding:10px">not available</div>'
            cols += (f'<div class="eday{" etoday" if is_today else ""}{" epast" if past else ""}">'
                     f'<div class="eday-h"><b>{dts.strftime("%a")}</b><span>{dts.strftime("%b %d")}</span>'
                     f'{"<span class=etag>today</span>" if is_today else ""}'
                     f'<span class="ecount" title="companies reporting (watchlist + mega caps)">'
                     f'{n if n else "—"}</span></div>{body}</div>')
        if not n_all:
            H(f'<div class="muted" style="padding:14px 2px">Neither your {len(wl)} watchlist companies nor the '
              f'Magnificent 7 / mega caps report in this week. Use the week selector above to look ahead.</div>')
            return
        H(f'<div class="ecal-wrap"><div class="ecal">{cols}</div></div>'
          f'<div class="muted" style="font-size:10.5px;margin-top:6px">Source: Nasdaq earnings calendar · US trading '
          f'days · watchlist companies (★) + Magnificent 7 (M7: {", ".join(md.MAG7)}) + 10 mega caps (MEGA: '
          f'{", ".join(md.MEGA10)}) · ▲ beat / ▼ miss of the EPS consensus on days already reported · the current '
          f'week stays in view until Friday evening and switches on Saturday.</div>')


def _next_earn_txt(sym, d):
    """Key stats satırı: bilanço kartıyla aynı kaynaktan (rastgele / eski tarih gösterilmez)."""
    if d.get("src") == "mock" or any(c in sym for c in "=^") or sym.endswith("-USD"):
        return "—"
    try:
        nx = (md.get_earnings_info(sym) or {}).get("next")
    except Exception:
        nx = None
    return pd.Timestamp(nx["date"]).strftime("%b %d, %Y") if nx and nx.get("date") else "—"


CHART_H = 780        # Markets ana grafiği (v4.0: tam genişlik ve daha yüksek)


def render_chart_panel(sym):
    """Grafik paneli. Teknik özet ve destek/direnç için günlük geçmişi döndürür."""
    d = md.get_company_detail(sym)
    daily = md.get_history(sym)
    if d is None or daily.empty:
        H(f'<div class="panel-title">{esc(sym)}</div><div class="muted" style="margin:10px 0 16px 0">Could not load '
          f'data for this symbol. Check the Yahoo Finance symbol (e.g. <span class="mono">THYAO.IS</span> for BIST, '
          f'<span class="mono">EURUSD=X</span> for FX pairs) or try again in a few minutes.</div>')
        return None, TF_DEF, None
    cur = d.get("currency") or "USD"
    dec = pdec(sym, d["last"])
    d = md.live_detail(sym, d)       # v5.27: tek canlı kurs (23 saatlik işlem) — seans dışı son işlem fiyata birleşik
    h1, h2 = st.columns([2.6, 1.15], vertical_alignment="top")
    with h1:
        H(f'<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap">{avatar(sym, 30)}'
          f'<span class="panel-title">{esc(d["name"])}</span><span class="chip mono">{esc(sym)}</span>'
          f'{src_chip(d.get("src"))}</div>'
          f'<div style="display:flex;align-items:baseline;gap:12px;flex-wrap:wrap;margin-top:6px">'
          f'<span class="mono" style="font-size:32px;font-weight:600;letter-spacing:-.03em">{tr(d["last"], dec)}</span>'
          f'<span class="mono" style="color:{col(d["change_abs"])};font-weight:600;font-size:14px">'
          f'{chg(d["change_abs"], dec)} ({pct(d["change_pct"])})</span>'
          f'<span class="muted">{px_when(sym, d)} · {esc(cur)}</span></div>')
    with h2:
        in_wl = sym in ss.watchlist
        if button("★ Watching — remove from list" if in_wl else "☆ Add to watchlist", key="wl_toggle"):
            if in_wl:
                ss.watchlist.remove(sym)
            else:
                ss.watchlist.append(sym)
            st.rerun()
    lead = d.get("desc") or ""
    en_sum = d.get("summary_en") or ""
    if not lead and en_sum:
        lead = en_sum[:260] + ("…" if len(en_sum) > 260 else "")
    if not lead and d.get("sector"):
        lead = f'{d["name"]} is a company in the {d["sector"]} sector.'
    meta = " · ".join(x for x in [d.get("sector"), d.get("industry"), d.get("country")] if x)
    web = (f' · <a class="lnk" href="{esc(safe_url(d.get("website")))}" target="_blank">website ↗</a>'
           if safe_url(d.get("website")) else "")
    if lead:
        H(f'<div class="desc">{esc(lead)}</div>')
    if meta or web:
        H(f'<div class="muted small" style="margin-top:4px">{esc(meta)}{web}</div>')
    if en_sum and (d.get("desc") or len(en_sum) > 260):
        with st.expander("About the company — details"):
            H(f'<div class="desc" style="margin:0">{esc(en_sum)}</div>')
    anchor("chart")
    if SECTOR and md.sector_by_etf(SECTOR):
        H(f'<div class="small" style="margin:6px 0 -4px 0"><a class="lnk" target="_self" '
          f'href="{link(f="sectormap")}">↓ back to the {esc(md.sector_by_etf(SECTOR)[0])} heat map</a></div>')
    lb, tf = range_controls("w_lb", "w_tf")
    full, bars, intr = chart_data(sym, tf, lb)
    df = full.tail(bars)
    note = ch.lookback_note(full, tf, lb, bars, intr)
    if note:
        H(f'<div class="muted small" style="color:{WARN};margin:4px 0">{esc(note)}</div>')
    render_big_chart(sym, tf, height=CHART_H, tf_key="w_tf", lb=lb)
    if chart_tail_live is not None and ch.is_intraday(ch.norm_tf(tf)) and intr:     # v5.51: Live-Kerzen
        with st.container(key="ch_tail"):
            chart_tail_live(sym, tf)
    earnings_card(sym, d, cur)        # v4.1: grafiğin hemen altında, kompakt
    with st.expander("Chart controls · period statistics"):
        H(f'<div style="display:flex;flex-wrap:wrap;gap:6px 20px;font-size:12px;margin:2px 0 6px 0">'
          f'{period_stats(df, dec)}'
          f'<span class="muted">{esc(ch.LOOKBACKS[ch.norm_lb(lb)]["name"])} · {candle_label(tf, intr)}</span></div>'
          f'<div class="muted small">wheel / double-click: zoom in · right-click or ＋− buttons: zoom out · '
          f'drag: pan (also up / down) · ▲ ▼ · ↑ ↓ or Shift + wheel: scroll up / down · trackpad: two fingers · '
          f'click a drawing: colour · “Fullscreen” · the value legend (OHLC, averages) can be switched on in '
          f'the indicator menu.</div>')
    fired = ch.check_alerts(ss.alerts.get(sym, []), daily)
    for a in fired:
        st.toast(f"🔔 {sym}: {ch.alert_text(a)} — triggered")
    with st.expander("Key stats"):
        g = st.columns(4)
        items = [("Market cap", big(d["market_cap"], cur)), ("P/E", tr(d["pe"])), ("Fwd P/E", tr(d["fwd_pe"])),
                 ("EPS", tr(d["eps"])), ("Revenue (ttm)", big(d["revenue"], cur)), ("Net income", big(d["net_income"], cur)),
                 ("52W range", f'{tr(d["low_52w"], dec)} – {tr(d["high_52w"], dec)}'), ("Beta", tr(d["beta"])),
                 ("Dividends", f'{money(d["dividend"], cur)} ({tr(d["div_yield"])}%)' if d["dividend"] else "—"),
                 ("Analysts", d["analysts"]), ("Price target", money(d["price_target"], cur)),
                 ("Next earnings", _next_earn_txt(sym, d))]
        for i, (k, v) in enumerate(items):
            with g[i % 4]:
                H(f'<div class="stat-row"><span class="lbl">{esc(k)}</span><span class="mono">{esc(v)}</span></div>')
    return daily, tf, full


_BOLD = re.compile(r"\*\*(.+?)\*\*")
GRADE_TONE = {"bull": UP, "flat": NEU, "bear": DOWN}


def grade_color(score):
    """0–100 skoru yeşil→sarı→kırmızı bandına oturtur."""
    if score >= 72:
        return UP
    if score >= 58:
        return "#A3D977"
    if score >= 44:
        return WARN
    if score >= 30:
        return "#F08A6A"
    return DOWN


@st.cache_data(ttl=600, show_spinner=False)
def _grade_cached(sym, tf, token, _df):
    return en.grade(_df, tf_name=TF_ADJ.get(ch.norm_tf(tf), "daily"))


def _toggle_ind():
    """v5.26: Indicators-Block auf-/zuklappen (Markets, rechte Spalte)."""
    ss["ind_open"] = not bool(ss.get("ind_open", False))


def render_tech(df, tf="1A", sym=""):
    """Teknik Özet: A–Z notu, grup kırılımı, kural tabanlı yorum ve klasik gösterge listesi."""
    H(f'<div style="display:flex;justify-content:space-between;align-items:center;gap:8px">'
      f'<span class="panel-title">Technical Summary</span>'
      f'<span class="muted small srcap">{esc(TF_ADJ.get(ch.norm_tf(tf), "daily").capitalize())} candles</span></div>')
    g = None
    try:
        g = _grade_cached(sym, tf, ch.data_token(sym, tf) if sym else str(len(df)), df)
    except Exception:
        g = None
    if g:
        c = grade_color(g["score"])
        H(f'<div class="grade"><div class="gletter" style="color:{c};background:{c}1F;border:1px solid {c}55">'
          f'{g["letter"]}</div><div style="min-width:0">'
          f'<div class="gact" style="color:{GRADE_TONE.get(g["tone"], NEU)}">{esc(g["action"])}</div>'
          f'<div class="gsc">{tr(g["score"], 0)} / 100 · A strongest buy, Z strongest sell</div></div></div>'
          f'<div class="gscale"><i style="left:{100 - g["score"]:.1f}%"></i></div>'
          f'<div class="gax"><span>A · buy</span><span>M–N · neutral</span><span>Z · sell</span></div>')
        rows = ""
        for grp in g["groups"]:
            gc = grade_color(grp["score"])
            rows += (f'<div class="grow"><span class="gn">{esc(grp["name"])}</span>'
                     f'<span class="gw">{grp["weight"]}%</span>'
                     f'<span class="gb"><i style="width:{max(2, grp["score"]):.0f}%;background:{gc}"></i></span>'
                     f'<span class="gv">{tr(grp["score"], 0)}</span></div>')
        H(rows)
        _gtext = _BOLD.sub(r"<b>\1</b>", esc(g["text"]))  # Py3.11: kein Backslash im f-string-Ausdruck
        H(f'<div class="gtext">{_gtext}</div>')
        try:      # v5.59: Pulse AI — Note, Gruppen und Kurzfazit der Technical Summary
            _grp = ", ".join(f'{x_["name"]} {tr(x_["score"], 0)}/100' for x_ in g["groups"])
            ai_note("tech", f'Technical Summary for {sym} ({TF_ADJ.get(ch.norm_tf(tf), "daily")} candles, last close '
                            f'{tr(float(df["Close"].iloc[-1]))}): grade {g["letter"]} = {g["action"]}, '
                            f'score {tr(g["score"], 0)}/100 (A strongest buy … Z strongest sell); groups: {_grp}. '
                            f'Summary: {g["text"]}')
        except Exception:
            pass
        ai_explain(f'Explain the Technical Summary for {sym} in simple words: what does grade {g["letter"]} mean '
                   f'and what are the groups and indicators saying?', "aix_tech", "Explain this grade")
        with st.expander("Why this grade — what each group looked at"):
            for grp in g["groups"]:
                items = "".join(f"<div>• {esc(r)}</div>" for r in grp["reasons"]) or \
                    '<div class="muted">—</div>'
                H(f'<div style="margin-bottom:9px"><div style="font-size:12px;font-weight:700;color:{SOFT}">'
                  f'{esc(grp["name"])} <span class="muted">· {tr(grp["score"], 0)}/100 · '
                  f'{tr(grp["points"], 1)} pts contribution</span></div>'
                  f'<div class="greason">{items}</div></div>')
            if g["patterns"]:
                pr = "".join(f'<div>• {esc(p["name"])} — {esc(p.get("note") or "")} '
                             f'<span class="muted">(confidence {tr(p["conf"] * 100, 0)}%)</span></div>'
                             for p in g["patterns"])
                H(f'<div style="font-size:12px;font-weight:700;color:{SOFT}">Patterns found</div>'
                  f'<div class="greason">{pr}</div>')
            H('<div class="muted small" style="margin-top:8px">The grade is rule-based: each group is scored '
              'from real indicator values; weights are momentum 25%, pattern 20%, volume 20%, '
              'risk/reward 20%, trend 10%, volatility 5%. Not investment advice.</div>')
    else:
        H('<div class="muted" style="margin:8px 0">Not enough bars on this timeframe for a grade '
          '(at least 30 candles needed).</div>')
    try:
        t = en.indicator_board(df, ss.ch_cfg, ch.norm_tf(tf), ch.DEFAULT_CFG)
    except Exception:
        t = None
    if not t or not t["rows"]:
        H('<div class="muted small" style="margin:10px 0">Not enough bars to evaluate indicators.</div>')
        return
    try:      # v5.59: Pulse AI — dieselben Indikatorwerte wie in der Liste (auch wenn sie eingeklappt ist)
        ai_note("ind", f'Indicators for {sym} — overall {t["label"]} (buy {t["buy"]}, neutral {t["neutral"]}, sell '
                       f'{t["sell"]}): ' + "; ".join(
                           f'{r_["name"]} {r_["value"]} → {"Buy" if r_["sig"] > 0 else "Sell" if r_["sig"] < 0 else "Neutral"}'
                           for r_ in t["rows"][:14]))
    except Exception:
        pass
    n_chart = sum(1 for r in t["rows"] if r["src"] == "chart")
    n_auto = len(t["rows"]) - n_chart
    sub = (f'{n_chart} on your chart' + (f' + {n_auto} auto-picked for {en.TF_KIND_NAME[t["kind"]]}' if n_auto else ""))
    # v5.26: Indikatoren-Block ein-/ausklappbar (Standard: eingeklappt). Reiner Klick-Knopf (st.button: kein
    #   Eingabefeld, keine Bildschirmtastatur); eingeklappt zeigt die Watchlist darunter alle Werte ohne Scrollen.
    is_open = bool(ss.get("ind_open", False))
    tone = "green" if "Buy" in t["label"] else "red" if "Sell" in t["label"] else "gray"
    _lbl = t["label"].replace("[", "(").replace("]", ")")
    st.button(f'**Indicators** · {sub} · :{tone}[**{_lbl}**]', key="ind_tog", on_click=_toggle_ind,
              icon=":material/expand_more:" if is_open else ":material/chevron_right:")
    if not is_open:
        return
    tiles = "".join(f'<div class="tile" style="align-items:center"><span class="k">{k}</span>'
                    f'<span class="v" style="font-size:17px;color:{c}">{v}</span></div>'
                    for k, v, c in [("Sell", t["sell"], DOWN), ("Neutral", t["neutral"], NEU), ("Buy", t["buy"], UP)])
    H(f'<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:6px 0 4px 0">{tiles}</div>')
    rows = ""
    for r in t["rows"]:
        v = r["sig"]
        lab, fg, bg = ("Buy", UP, UP_BG) if v > 0 else ("Sell", DOWN, DOWN_BG) if v < 0 else ("Neutral", NEU, NEU_BG)
        tag = ('<span class="chip" style="font-size:9.5px;padding:0 5px;margin-left:5px">auto</span>'
               if r["src"] == "auto" else "")
        rows += (f'<div class="stat-row ind-row"><span class="lbl">{esc(r["name"])}{tag}'
                 f'<span class="ind-note">{esc(r["note"])}</span></span>'
                 f'<span class="mono" style="font-size:12px;white-space:nowrap">{esc(r["value"])}</span>'
                 f'<span class="badge" style="color:{fg};background:{bg};width:52px;text-align:center">'
                 f'{lab}</span></div>')
    H(rows)
    hint = ("Add indicators on the chart (Indicators button) and they are evaluated here with your settings."
            if t["auto"] else "Evaluating the indicators on your chart with your settings. Remove the extras "
            "to get the auto-picked set for this timeframe again.")
    H(f'<div class="muted small" style="margin:8px 0 4px 0">{esc(hint)}</div>')


SR_GAP_MAX = 12.0     # fiyata bundan uzak boşluklar gösterilmez (%)


def render_sr(df, sym):
    """En önemli 3–4 bölge: pivot (P), en yakın direnç (R1), en yakın destek (S1) ve fiyata en yakın
    kapanmamış boşluk. Uzak / ikincil seviyeler gösterilmez."""
    levels, price = pivots(df)
    dec = pdec(sym, price)
    name = {"P": "Pivot", "R1": "Resistance R1", "S1": "Support S1"}
    order = {"R1": 0, "P": 1, "S1": 2}
    keep = sorted([x for x in levels if x[0] in name], key=lambda x: order[x[0]])
    cells = "".join(f'<div class="tile"><span class="k" style="color:{fg};font-weight:800">{name[k]}</span>'
                    f'<span class="v">{tr(v, dec)}</span><span class="mono" style="font-size:11px;color:{MUT}">'
                    f'{pct((v / price - 1) * 100)}</span></div>' for k, v, fg in keep)
    try:
        gaps = en.price_gaps(df, lookback=260, max_n=8)
    except Exception:
        gaps = []
    gaps = sorted([g for g in gaps if abs(g["dist"]) <= SR_GAP_MAX], key=lambda g: abs(g["dist"]))[:1]
    for g in gaps:
        fg = DOWN if g["kind"] == "res" else UP
        role = "Gap · resistance" if g["kind"] == "res" else "Gap · support"
        when = pd.Timestamp(g["date"]).strftime("%b %d, %Y")
        cells += (f'<div class="tile gaptile" style="border-left:3px solid {fg}">'
                  f'<span class="k" style="color:{fg};font-weight:800">{role}</span>'
                  f'<span class="v">{tr(g["lo"], dec)} – {tr(g["hi"], dec)}</span>'
                  f'<span class="mono" style="font-size:11px;color:{MUT}">{pct(g["dist"], 1)} · open since {when}'
                  f'</span></div>')
    H(f'<div style="display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:8px">'
      f'<span class="panel-title">Support &amp; Resistance</span>'
      f'<span class="muted small srcap">the key zones only · classic pivots (daily) and the nearest unfilled gap '
      f'· last price {tr(price, dec)}</span></div>'
      f'<div class="srstrip">{cells}</div>')
    H('<div style="height:2px"></div>')


def news_link(it):
    """Haberin kendi sayfası; Yahoo bağlantı vermediyse sembolün haber akışı."""
    u = safe_url(it.get("link"))
    if u:
        return u
    t = _SYM_RE.sub("", str(it.get("ticker") or "")).upper()[:12]
    return f"https://finance.yahoo.com/quote/{t}/news/" if t else "https://finance.yahoo.com/topic/stock-market-news/"


def news_rows(items, left=None):
    """Tamamı tıklanabilir haber satırları — kaynağın sitesine yeni sekmede açılır."""
    out = ""
    for it in items:
        sc = {"Bullish": UP, "Bearish": DOWN}.get(it.get("sentiment"), MUT)
        thumb = safe_url(it.get("thumb"))
        if left is not None:
            img = left(it, sc)
        elif thumb:
            img = f'<span class="nwi" style="background-image:url(\'{esc(thumb)}\')"></span>'
        else:
            img = f'<span class="nwi">{esc((it.get("ticker") or it.get("pair") or "•")[:5])}</span>'
        meta = " · ".join(esc(x) for x in [it.get("ticker") or it.get("pair"), it.get("source"),
                                           it.get("when")] if x)
        out += (f'<a class="nw" href="{esc(news_link(it))}" target="_blank" rel="noopener">{img}'
                f'<span class="nwb"><b>{esc(it["title"])}</b>'
                f'<span class="muted small nwm"><span style="color:{sc}">●</span> {meta}</span></span>'
                f'<span class="nwx">↗</span></a>')
    return out



# ======================================================================
# v4.8 — izleme listelerinde özel sıralama (sürükle-bırak + ↑ / ↓), kalıcı
# ======================================================================
def av_parts(t, name=None):
    """avatar() ile aynı renkler / baş harfler — sıralanabilir liste bileşeni için."""
    tt = str(t or "?")
    src = tt if not (name and tt[:1].isdigit()) else str(name)
    ini = re.sub(r"[^A-Z0-9]", "", src.upper().replace("=X", "").replace("-USD", "").replace("^", ""))[:2] or "?"
    hue = sum(ord(c) for c in tt) % 360
    logo = md.logo_url(tt)
    if logo and md.logo_state(tt) == "":       # v5.29: bilinen eksik logo → rozet
        logo = ""
    elif logo and md.logo_state(tt) is None:
        md.logo_check([tt], wait=0)
    if logo:
        return {"ini": ini, "logo": logo, "avbg": "#F1F2F4", "avfg": f"hsl({hue},55%,32%)"}
    return {"ini": ini, "logo": "", "avbg": f"hsl({hue},32%,20%)", "avfg": f"hsl({hue},70%,80%)"}


def list_event(ev, key):
    """Bileşen son olayını her çalıştırmada yeniden döndürür → sayaçla yalnızca yeni olayı işle."""
    if not isinstance(ev, dict) or ev.get("key") not in (None, "", key):
        return None
    n = ev.get("n")
    if n is None or ss.get(f"_lev_{key}") == n:
        return None
    ss[f"_lev_{key}"] = n
    return ev


def _wl_set(new, moved=None):
    """Ana izleme listesini kaydet (profil + kalıcı depo). v5.2: taşıma, kayıtlı liste üzerinde tam splice
    olarak uygulanır (bu arada liste değiştiyse bile diğer semboller göreli sırasını korur)."""
    new = apply_move(ss.watchlist, new, moved) if moved else list(new)
    if new != list(ss.watchlist):
        ss.watchlist = list(new)
        _save_state()


def watch_list_ui(syms, key, *, rows_fn, cols, colw, title_col="", removable=False, clickable=False, max_h=320,
                  av=26, on_order, on_open=None, on_remove=None, empty=""):
    """Sıralanabilir liste + olay işleme. v5.0: bileşen uygulamaya gömülü (pulse_list klasörü yüklenmemişse
    çalışma anında yazılır) — sürükle-bırak satırın her yerinden, ↑ / ↓ sayfayı YENİDEN YÜKLEMEDEN kaydeder."""
    rows = rows_fn(syms)
    ev = ch.sortable_list(rows, key, cols=cols, colw=colw, title_col=title_col, removable=removable,
                          clickable=clickable, max_h=max_h, av=av, light=LIGHT, accent=None, empty=empty)
    ev = list_event(ev, key)
    if ev:
        t = ev.get("t")
        if t == "order" and isinstance(ev.get("order"), list):
            moved = ev.get("moved") if isinstance(ev.get("moved"), str) else None
            order_ = [str(x) for x in ev["order"]]
            on_order(apply_move(syms, order_, moved), moved)   # v5.2: tam splice · sessiz kayıt — rerun yok
            return
        if t == "open" and on_open and ev.get("id") in syms:
            on_open(ev["id"])
            return
        if t == "remove" and on_remove and ev.get("id") in syms:
            on_remove(ev["id"])
            return
    if ch.list_available():
        return
    # ---- çok eski Streamlit (bileşen API'si yok): sade liste, sıralama butonsuz
    if not rows:
        H(f'<div class="muted small" style="padding:8px 2px">{esc(empty)}</div>')
        return
    out = ""
    for r in rows:
        cells = "".join(f'<span class="fb-c"><span style="color:{c.get("c") or "inherit"}">{esc(c.get("v") or "")}</span>'
                        + (f'<span class="fb-s" style="color:{c.get("sc") or MUT}">{esc(c.get("s") or "")}</span>'
                           if c.get("s") is not None else "") + '</span>' for c in r["cells"])
        out += (f'<div class="fb-r{" sel" if r.get("sel") else ""}">{avatar(r["id"], av)}<span class="fb-n"><b>'
                f'{esc(r["title"])}</b><i>{esc(r.get("sub") or "")}</i></span>{cells}</div>')
    H(f'<div class="fb-list" style="max-height:{max_h}px">{out}</div>')


def _wl_resolve(v):
    """v5.27: arama kutusuna yazılan metin → Yahoo sembolü (yerel liste, sonra Yahoo araması; bulunamazsa None)."""
    raw = str(v or "").strip()
    t = _SYM_RE.sub("", raw).upper()[:24]
    if not raw:
        return None
    if t in md.KNOWN:
        return t
    try:
        hits = md.search_symbols(raw)
    except Exception:
        hits = []
    for h in hits:
        if str(h.get("ticker", "")).upper() == t:
            return h["ticker"]
    if hits:
        return hits[0]["ticker"]
    try:
        return t if t and md.get_quotes([t]).get(t, {}).get("src") == "real" else None
    except Exception:
        return None


def _wl_pick():
    """v5.27: arama kutusundan seçilen / yazılan sembolü tek dokunuşla izleme listesine ekler (kutu sonra boşalır)."""
    v = ss.get("wl_add")
    ss["wl_add"] = None
    if not v:
        return
    t = _wl_resolve(v)
    if not t:
        ss["_wl_msg"] = f"No symbol found for “{str(v)[:24]}”"
    elif t in ss.watchlist:
        ss["_wl_msg"] = f"{t} is already on the watchlist"
    else:
        _wl_set(list(ss.watchlist) + [t])
        ss["_wl_msg"] = f"{t} added to the watchlist"


def _wl_label(t):
    nm = (md.NAMES.get(t) or ("", ""))[0]
    return f"{t} · {nm}" if nm and nm != t else str(t)


def render_watchlist_compact():
    wl = list(ss.watchlist)
    q = md.get_ext_quotes(wl)          # v5.27: tek canlı kurs — ayrı ☀️ / 🌙 satırı yok
    add = "" if ACTIVE in wl else \
        f'<a class="lnk small" target="_self" href="{link(add_wl=ACTIVE)}">＋ add {esc(ACTIVE)}</a>'
    H(f'<div class="hd" style="display:flex;align-items:center;gap:8px;margin-bottom:4px;flex-wrap:wrap">'
      f'<span class="panel-title">Watchlist</span><span class="chip">{len(wl)}</span><span class="muted small">click → '
      f'chart · drag or ↑ ↓ to reorder · × removes</span><span style="margin-left:auto">{add}</span></div>')
    # v5.27: kompakt arama kutusu — her sembol aranabilir (yerel liste anında, bilinmeyen metin Enter → Yahoo araması);
    # normal klavye açılır (chart.NOKBD_KEYS'te DEĞİL)
    opts = [t for t in md.NAMES if t not in wl]
    kw = dict(index=None, key="wl_add", on_change=_wl_pick, format_func=_wl_label, label_visibility="collapsed",
              placeholder="+ Add ticker…")
    try:
        st.selectbox("Add ticker", opts, accept_new_options=True, **kw)
    except TypeError:                   # eski Streamlit: yalnızca listeden
        st.selectbox("Add ticker", opts, **kw)
    msg = ss.pop("_wl_msg", None)
    if msg:
        st.toast(msg)
    q_ = q

    def rows_fn(syms):
        out = []
        for t in syms:
            qq = q_.get(t)
            last, chp = (qq["last"], qq["change_pct"]) if qq else (float("nan"), float("nan"))
            out.append(dict(av_parts(t), id=t, title=t, sub=md.company_name(t) or "", sel=(t == ACTIVE),
                            cells=[{"v": tr(last, pdec(t, last)), "s": pct(chp),
                                    "sc": (col(chp) if chp == chp else MUT)}]))
        return out

    def on_open(t):
        # v5.30: Klick → sofort der volle Chart dieser Aktie (Seite springt zum Chart-Bereich, `f=chart`)
        st.query_params["sym"] = t
        st.query_params["f"] = "chart"
        st.rerun()

    def on_remove(t):                   # v5.27: × sağda, ↑ ↓ oklarının yanında — tek dokunuşla siler
        _wl_set([x for x in ss.watchlist if x != t])
        ss["_wl_msg"] = f"{t} removed from the watchlist"
        st.rerun()

    # v5.26: Indikatoren eingeklappt → Liste in voller Länge (alle Werte ohne Scrollen), sonst wie bisher 300 px
    max_h = 300 if ss.get("ind_open", False) else max(300, 62 * len(wl) + 24)
    watch_list_ui(wl, "wl_main", rows_fn=rows_fn, cols=[""], colw=["86px"], clickable=True, removable=True,
                  max_h=max_h, av=24, on_order=_wl_set, on_open=on_open, on_remove=on_remove,
                  empty="The list is empty — type a ticker in the field above to add it.")


def squarify(values, x, y, w, h):
    """Kare-yakın treemap yerleşimi (Bruls vd.). values büyükten küçüğe sıralı olmalı.
    Döner: [(x, y, w, h)] — values ile aynı sırada."""
    vals = [max(1e-9, float(v)) for v in values]
    tot = sum(vals)
    if not vals or tot <= 0 or w <= 0 or h <= 0:
        return []
    area = [v / tot * w * h for v in vals]
    out = []

    def worst(row, side):
        s_ = sum(row)
        return max(max(side * side * r / (s_ * s_), (s_ * s_) / (side * side * r)) for r in row)

    i = 0
    while i < len(area):
        side = min(w, h)
        row = [area[i]]
        j = i + 1
        while j < len(area) and worst(row + [area[j]], side) <= worst(row, side):
            row.append(area[j])
            j += 1
        s_ = sum(row)
        if w >= h:                      # dikey şerit (solda)
            cw = s_ / h
            cy = y
            for r in row:
                rh = r / cw
                out.append((x, cy, cw, rh))
                cy += rh
            x, w = x + cw, w - cw
        else:                           # yatay şerit (üstte)
            rh = s_ / w
            cx = x
            for r in row:
                rw = r / rh
                out.append((cx, y, rw, rh))
                cx += rw
            y, h = y + rh, h - rh
        i = j
    return out


def html_treemap(cons, height=560):
    """Tıklanabilir şirket ısı haritası: her kutu o şirketin grafiğini açar."""
    items = sorted([c for c in cons if (c.get("weight") or 0) > 0], key=lambda c: -c["weight"])
    if not items:
        return ""
    W, Hh = 100.0, 100.0
    rects = squarify([c["weight"] for c in items], 0, 0, W, Hh)
    boxes = ""
    for c, (x, y, w, h) in zip(items, rects):
        big_ = w * h
        fs = 15 if big_ > 260 else 13 if big_ > 120 else 11.5 if big_ > 45 else 10
        name = esc(c.get("name") or "") if big_ > 70 else ""
        boxes += (f'<a class="tmb" target="_self" href="{link(sec="Markets", sym=c["ticker"], f="chart")}" '
                  f'title="{esc(c["ticker"])} · {esc(c.get("name") or "")} · {pct(c["change_pct"])} — open chart" '
                  f'style="left:{x:.3f}%;top:{y:.3f}%;width:{w:.3f}%;height:{h:.3f}%;'
                  f'background:{heat_color(c["change_pct"], 3)}">'
                  f'<span class="tmi"><b style="font-size:{fs}px">{esc(c["ticker"])}</b>'
                  + (f'<i>{name}</i>' if name else "") +
                  f'<em style="font-size:{max(9.5, fs - 3):.1f}px">{pct(c["change_pct"])}</em></span></a>')
    return f'<div class="tmap" style="height:{int(height)}px">{boxes}</div>'


def heat_color(ch, scale=2.5):
    a = min(1.0, 0.28 + abs(ch) / scale * 0.7)
    return f'rgba({"16,122,87" if ch >= 0 else "185,45,55"},{a:.2f})'


def render_sector_block():
    anchor("sector")
    secs = md.get_sector_performance()
    srcs = {s["src"] for s in secs}
    H(f'<div class="sec-head"><h3>Sector Performance</h3><span class="muted">Today · click a sector → '
      f'company heat map</span><span style="margin-left:auto">'
      f'{src_chip("real" if srcs == {"real"} else "none" if srcs == {"none"} else "mock")}</span></div>')
    tiles = "".join(f'<a class="plain" target="_self" '
                    f'href="{link(sector=None if SECTOR == s["etf"] else s["etf"], f="sector" if SECTOR == s["etf"] else "sectormap")}">'
                    f'<div class="heat{" sel" if SECTOR == s["etf"] else ""}" style="background:{heat_color(s["change_pct"])}">'
                    f'<b>{esc(s["name"])} <span style="font-size:11px;opacity:.7;font-family:inherit">{s["etf"]}</span>'
                    f'</b><span>{pct(s["change_pct"])}</span></div></a>' for s in secs)
    H(f'<div class="heatgrid">{tiles}</div>')
    if SECTOR:
        H(f'<div class="muted small" style="margin-top:10px">The company heat map opened full-width below '
          f'— <a class="lnk" target="_self" href="{link(sector=None, f="sector")}">✕ close</a></div>')


def render_sector_map():
    """Seçili sektörün şirket ısı haritası — sayfanın tamamını kaplar."""
    if not SECTOR:
        return
    anchor("sectormap")
    sec = md.sector_by_etf(SECTOR)
    if not sec:
        return
    cons = md.get_sector_constituents(SECTOR)
    up = sum(1 for c in cons if c["change_pct"] >= 0)
    with st.container(border=True):
        H(f'<div class="sec-head" style="flex-wrap:wrap"><h3>{esc(sec[0])} · company heat map</h3>'
          f'<span class="muted">{SECTOR} constituents · box size ≈ ETF weight · {up} up / '
          f'{len(cons) - up} down · click a box → its chart opens</span>'
          f'<a class="lnk small" style="margin-left:auto" target="_self" '
          f'href="{link(sector=None, f="sector")}">✕ Close</a></div>')
        if cons:
            H(html_treemap(cons, height=520))
            cells = "".join(f'<a class="plain" target="_self" href="{link(sec="Markets", sym=c["ticker"], f="chart")}">'
                            f'<div class="heat" style="background:{heat_color(c["change_pct"], 3)}"><b>{esc(c["ticker"])}'
                            f' <span style="font-size:10px;opacity:.75;font-family:inherit">{esc(c["name"])}</span></b>'
                            f'<span>{pct(c["change_pct"])}</span></div></a>'
                            for c in sorted(cons, key=lambda c: -c["change_pct"]))
            H(f'<div class="muted small" style="margin:10px 0 6px 0">Sorted by today\'s performance — '
              f'click a company → its chart opens</div><div class="cgrid">{cells}</div>')
        else:
            H('<div class="muted">Could not load constituent data for this sector.</div>')


MV_REG_LABEL = {"all": "All markets", "US": "US · NYSE / NASDAQ", "EU": "Europe"}
MV_CAP_LABEL = {"all": "All sizes", "small": "Small cap < $2B", "mid": "Mid cap $2–10B", "large": "Large cap > $10B"}
MV_RVOL = {0.0: "Any volume", 1.5: "RVOL ≥ 1.5×", 3.0: "RVOL ≥ 3×", 5.0: "RVOL ≥ 5×"}


def _mv_cap_txt(v):
    if not v:
        return ""
    return f"${v / 1e12:.1f}T" if v >= 1e12 else f"${v / 1e9:.1f}B" if v >= 1e9 else f"${v / 1e6:.0f}M"


_IPO_SKIP = re.compile(r"\b(ETFs?|ETNs?|Funds?|Trusts?|Notes?|Structured|Portfolio|Index|Bonds?|Units?|Warrants?|"
                       r"Acquisition Corp(oration)?|Acquisition Co|Blank Check|SPAC|Income Shares|Preferred)\b", re.I)


def _ipo_clean(df, n=8):
    """v5.45 (Besitzer): nur echte Unternehmens-IPOs — ETFs, Fonds, Trusts, Notes, strukturierte Produkte, SPACs und
    Zeilen ohne Börse / Symbol raus; höchstens 8; leere Preis- / Aktienfelder leer statt „—“ / nan (ganz leere
    Spalten fallen weg)."""
    if df is None or not len(df):
        return df
    src = df.attrs.get("src")

    def _bad(v):
        return v is None or (isinstance(v, float) and v != v) or str(v).strip().lower() in ("", "nan", "none", "—", "-",
                                                                                              "n/a")
    keep = []
    for _, r in df.iterrows():
        name = str(r.get("Company") or "")
        if _bad(r.get("Company")) or _bad(r.get("Symbol")) or _bad(r.get("Exchange")) or _IPO_SKIP.search(name):
            continue
        keep.append(r)
    out = pd.DataFrame(keep[:n]).reset_index(drop=True) if keep else df.iloc[0:0].copy()
    for c in ("Price Range", "Shares (M)"):
        if c in out.columns:
            out[c] = ["" if _bad(v) else v for v in out[c]]
            if len(out) and all(v == "" for v in out[c]):
                out = out.drop(columns=c)
    out.attrs["src"] = src
    return out


def _ipo_watch():
    """v5.44 — IPO & Catalyst Watch: ohne bestätigte IPO-Termine nur echte Fakten — nächste wichtige US-/EU-Termine
    aus dem Wirtschaftskalender (High impact). Nie Beispieldaten."""
    try:
        cal = [r for r in md.get_calendar_rows("Week", "High", ["USD", "EUR"])
               if r.get("src") == "real" and r.get("state") == "upcoming"][:5]
    except Exception:
        cal = []
    rows = "".join(f'<div class="ipw-r"><span class="ipw-d mono">{esc(r["day_label"])} {esc(r.get("time") or "")}</span>'
                   f'<span class="chip mono">{esc(r["cur"])}</span><span class="ipw-e">{esc(r["event"])}</span></div>'
                   for r in cal)
    H('<div class="sec-head"><h3>IPO &amp; Catalyst Watch</h3></div>'
      '<div class="muted small" style="margin:-2px 0 8px">No IPO dates confirmed by Nasdaq or Yahoo for the next 45 days '
      '— checked every hour; confirmed listings appear here automatically.</div>'
      + (f'<div class="ipw-s">Next market-moving events</div><div class="ipw">{rows}</div>' if rows else ""))


def render_movers():
    """v5.3: Top Movers — tüm işlem gören evren (small / mid / large cap, NYSE / NASDAQ + Avrupa).
    v5.27 (23 saatlik işlem): seans seçimi yok — her satır TEK canlı kurs ve önceki resmî kapanışa göre yüzde
    (md.mv_live); mutlak büyüklüğe, eşitlikte göreli hacme göre sıralı."""
    h1, h2 = st.columns([1.0, 1.4], vertical_alignment="center")
    with h1:
        H('<span class="panel-title">Top Movers</span>')
    with h2:
        tab = seg("List", ["Gainers", "Losers", "Volume"], "w_mov", "Gainers")   # v5.44: + Volume (rel. Hacim)
    f1, f2, f3 = st.columns(3)
    with f1:
        reg = st.selectbox("Market", list(MV_REG_LABEL), key="w_mov_reg", format_func=MV_REG_LABEL.get,
                           label_visibility="collapsed")
    with f2:
        cap = st.selectbox("Size", list(MV_CAP_LABEL), key="w_mov_cap", format_func=MV_CAP_LABEL.get,
                           label_visibility="collapsed")
    with f3:
        rv = st.selectbox("Relative volume", list(MV_RVOL), key="w_mov_rv", format_func=MV_RVOL.get,
                          label_visibility="collapsed",
                          help="Today's volume ÷ 3-month average volume (Yahoo screener volume).")
    if tab == "Volume":     # v5.44: en yüksek göreli hacim — kazananlar + kaybedenler birlikte (aynı tarama, ek istek yok)
        res = md.get_movers("up", "live", reg, cap, rv, 15)
        res2 = md.get_movers("down", "live", reg, cap, rv, 15)
        seen_, both_ = set(), []
        for q_ in res["rows"] + res2["rows"]:
            if q_["ticker"] not in seen_:
                seen_.add(q_["ticker"])
                both_.append(q_)
        res = dict(res, rows=sorted(both_, key=lambda q_: -(q_.get("rvol") or 0))[:15])
    else:
        res = md.get_movers("up" if tab == "Gainers" else "down", "live", reg, cap, rv, 15)
    items = res["rows"]
    if not items:
        H('<div class="muted" style="padding:12px 2px">No stock matches these settings right now.</div>')
    md.logo_check([q["ticker"] for q in items], wait=2.0)   # v5.29: logo var mı — yoksa rozet, nie "?"
    rows = ""
    for q in items:
        v = q["value"]
        c = col(v)
        bg = UP_BG if v >= 0 else DOWN_BG
        sub = []
        if q.get("rvol"):
            sub.append(f'<span class="muted">{tr(q["rvol"], 1)}× vol</span>')
        chips = ""
        if q.get("region") == "EU":
            chips += '<span class="mvchip">EU</span>'
        if q.get("cap") and q["cap"] < 2e9:
            chips += '<span class="mvchip">small</span>'
        if q["last"] < 1:
            chips += f'<span class="mvchip" style="color:{WARN}">penny</span>'
        px_show = q.get("live_px")
        rows += (f'<a class="plain" target="_self" href="{link(sym=q["ticker"])}"><div class="row">'
                 f'{avatar(q["ticker"], 34, q.get("name"))}<div style="flex:1;min-width:0"><b class="mono" '
                 f'style="font-size:13px">{esc(q["ticker"])}</b>{chips}<div class="muted small" style="white-space:'
                 f'nowrap;overflow:hidden;text-overflow:ellipsis">{esc(q["name"])}'
                 f'{(" · " + _mv_cap_txt(q.get("cap"))) if q.get("cap") else ""}</div></div>'
                 f'<div style="text-align:right"><div class="mono" style="font-size:13px">'
                 f'{tr(px_show or q["last"], pdec(q["ticker"], px_show or q["last"]))}</div>'
                 f'<span class="badge mono" style="color:{c};background:{bg}">{pct(v)}</span>'
                 + (f'<div class="mvsub">{" · ".join(sub)}</div>' if sub else "") + '</div></div></a>')
    H(f'<div class="mvlist">{rows}</div>')
    H(f'<div class="muted" style="font-size:10.5px;margin-top:8px;line-height:1.5">{src_chip(res["src"])} '
      f'{res["n_pool"]} stocks screened (Yahoo: day gainers / losers, most active, small-cap gainers, aggressive '
      f'small caps, growth tech, most shorted + US and European movers without a size limit + trending) · live price '
      f'vs the previous close, sorted by the largest absolute move and relative volume · updated {res["at"]} · '
      f'refreshes every 90 s</div>')


if _frag0 is not None:          # v5.3: Top Movers sayfa açıkken 90 sn'de bir tazelenir (yalnızca bu panel)
    try:
        movers_live = _frag0(run_every=90)(render_movers)
    except TypeError:
        movers_live = render_movers
else:
    movers_live = render_movers


# ======================================================================
# v5.36 — Global Trading Clocks (Markets, linke Spalte direkt unter den Top Movers)
#   Mechanische 4-in-1-Weltzeituhr (chart.world_clock): Zeiger laufen im Browser, Streamlit liefert nur die
#   Index-Tagesänderungen — als Fragment alle 60 s, die Uhr lädt dabei nicht neu. Eigener Klapp-Schalter.
# ======================================================================
WC_SYMS = ("^FTSE", "^N225", "^GSPC", "^GDAXI")   # v5.38: genau ein Index je Börse (Nasdaq entfernt)


def _toggle_wc():
    """v5.36: Weltzeituhr auf-/zuklappen — eigener Zustand, unabhängig von Indicators / Why this grade."""
    ss["show_world_clock"] = not bool(ss.get("show_world_clock", True))


def _world_clock_body():
    """v5.36: echte Index-Tagesänderungen (Yahoo, letzter Kurs vs. Vortagesschluss) an die Uhr; fehlende → n/a."""
    try:
        qs = md.get_quotes(list(WC_SYMS))
    except Exception:
        qs = {}
    data = {t: {"chg": q["change_pct"]} for t, q in qs.items()
            if q.get("src") == "real" and q.get("change_pct") is not None}
    ch.world_clock(data, key="world_clock")


if _frag0 is not None:
    try:
        world_clock_live = _frag0(run_every=60)(_world_clock_body)
    except TypeError:
        world_clock_live = _world_clock_body
else:
    world_clock_live = _world_clock_body


def render_world_clock_block():
    """v5.36: Glas-Leiste „Global Trading Clocks“ (▾ zu / ▴ offen, reiner Klick-Knopf: keine Tastatur) + Uhr."""
    show = bool(ss.get("show_world_clock", True))
    with st.container(key="wc_open" if show else "wc_closed"):
        st.button("**Global Trading Clocks** :gray[· London · Tokyo · New York · Frankfurt]", key="wc_tog",
                  on_click=_toggle_wc, icon=":material/public:")
    if show:
        world_clock_live()


# ======================================================================
# v5.9 — Global Macro Overview (Markets · Upcoming IPOs'un altı, Watchlist News'in solu)
#   6 gösterge sekmesi + dünya ısı haritası + lejant + Top 10 (G20 / dünya) + ülke profili — hepsi tek bileşende,
#   sekme / ülke tıklaması sayfayı yenilemez. Seçilen sekme / kapsam hesapta saklanır (her cihazda aynı açılır).
# ======================================================================
MC_SRC_TIP = ("Latest monthly / quarterly prints from the OECD (GDP growth, inflation, unemployment, industrial "
              "production) and central-bank policy rates from the BIS. Where these are missing: IMF World Economic "
              "Outlook (annual — current-year estimate; debt = last completed year) or World Bank annual data "
              "(production: industry value added). Countries without data stay grey — Pulse never estimates values.")


def _macro_fallback(data):
    """Bileşen yüklenemezse: aynı veriyle gösterge seçimi + Top 10 listesi."""
    names = {i["k"]: i["name"] for i in mc.INDICATORS}
    k = seg("Indicator", MC_TABS, "w_mc_tab_fb", ss.get("w_mc_tab", "gdp"), fmt=lambda x: names.get(x, x))
    ss["w_mc_tab"] = k
    rows = mc.top(data, k, scope=ss.get("w_mc_scope", "g20"), n=10, order=ss.get("w_mc_order", "desc"))
    srcs = data.get("src") or {}
    out = ""
    for r in rows:
        out += (f'<div style="display:flex;gap:8px;align-items:center;padding:6px 4px;border-top:1px solid {LINE}">'
                f'<span class="mono muted" style="width:20px;text-align:right">{r["rank"]}</span>'
                f'<span>{mc.flag_emoji(r["a2"])}</span><b style="flex:1">{esc(r["n"])}</b>'
                f'<span class="muted small">{esc(r["p"])} · {esc(srcs.get(r["s"], r["s"]))}</span>'
                f'<span class="mono" style="width:84px;text-align:right;font-weight:700">{mc.fmt_pct(r["v"])}</span></div>')
    H(f'<div class="muted small" style="margin:6px 0 4px 0">Top 10 · G20 · highest first (interactive map '
      f'unavailable in this browser)</div>{out or "<div class=muted>No values yet.</div>"}')


def _macro_section():
    H(f'<div class="sec-head"><h3>Global Macro Overview</h3><span class="muted small">GDP · inflation · rates · '
      f'unemployment · debt · production — click a country for its profile</span>'
      f'<span class="muted small" title="{esc(MC_SRC_TIP)}" style="cursor:help;margin-left:auto">ⓘ sources</span>'
      f'</div>')
    if mc is None:
        H('<div class="muted">The Global Macro module needs <code>macro.py</code> — upload it next to app.py on GitHub '
          'and click <b>Reboot app</b>.</div>')
        return
    if getattr(mc, "MACRO_VERSION", "old") != APP_VERSION:
        H(f'<div class="muted small" style="color:{WARN}">macro.py v{esc(getattr(mc, "MACRO_VERSION", "old"))} is '
          f'outdated — upload the macro.py of v{APP_VERSION}.</div>')
    with st.spinner("Loading global macro data (OECD · IMF · BIS · World Bank)…"):
        try:
            data = mc.get_macro(wait=12)
        except Exception:           # veri katmanında beklenmedik hata → sayfanın geri kalanı etkilenmesin
            data = None
    if not data:
        H('<div class="muted">The macro data sources (OECD, IMF, BIS, World Bank) are not reachable right now. Pulse '
          'keeps retrying in the background — reload the page in a minute.</div>')
        return
    tab = ss.get("w_mc_tab") if ss.get("w_mc_tab") in MC_TABS else "gdp"
    scope = ss.get("w_mc_scope") if ss.get("w_mc_scope") in ("g20", "all") else "g20"
    order = ss.get("w_mc_order") if ss.get("w_mc_order") in ("desc", "asc") else "desc"
    if not ch.macro_available():
        _macro_fallback(data)
        return
    ev = ch.macro_map(data, key="mc_map", tab=tab, scope=scope, order=order, light=LIGHT)
    if isinstance(ev, dict) and ev.get("t") == "state" and ev.get("n") != ss.get("_mc_n"):
        ss["_mc_n"] = ev.get("n")
        if ev.get("tab") in MC_TABS:
            ss["w_mc_tab"] = ev["tab"]
        if ev.get("scope") in ("g20", "all"):
            ss["w_mc_scope"] = ev["scope"]
        if ev.get("order") in ("desc", "asc"):
            ss["w_mc_order"] = ev["order"]
        _save_state()               # bölüm kendi kendine yenilendiğinde de seçim hesaba yazılsın


ECON_H = 640                         # v5.21: Macro & Economic Data bileşeninin yüksekliği (px)


def _econ_section():
    """v5.21: Macro & Economic Data — Global Macro haritasının hemen altında, aynı çerçevede. Konu / grafik / zaman
    aralığı seçimi tamamen bileşenin içinde (düğmeler, açılır liste yok) → sayfa yeniden çalışmaz."""
    if ec is None or not hasattr(ch, "econ_html"):
        H('<div class="muted small" style="margin-top:10px">The Macro &amp; Economic Data module needs '
          '<code>econ.py</code> next to app.py on GitHub.</div>')
        return
    if hasattr(ec, "set_keys"):         # v5.24: kostenloser BEA-API-Schlüssel aus den Streamlit-Secrets (Einkommen/Konsum)
        try:
            ec.set_keys(bea=st.secrets.get("BEA_API_KEY", ""))
        except Exception:               # keine secrets.toml → ohne Schlüssel (nur dieser eine Chart bleibt leer)
            pass
    with st.spinner("Loading macro & economic data (OECD · BLS · BEA · World Bank · ECB)…"):
        try:
            ec.get_econ(wait=4, macro=_econ_mp())   # ilk açılışta yenilemeyi başlatır (en çok 4 sn bekler)
        except Exception:
            pass
    if econ_poll is not None and ec.is_loading():
        econ_poll()                 # v5.21b: veriler gelirken bölüm 6 sn'de bir kendini yeniler
    else:
        _econ_render()


def _econ_mp():
    try:
        return mc.get_macro(wait=0) if mc is not None else None
    except Exception:
        return None


def _econ_render():
    try:
        data = ec.get_econ(wait=0, macro=_econ_mp())
    except Exception:               # veri katmanında beklenmedik hata → yalnızca tanımlar (grafikler 'loading')
        data = None
    if not data:
        data = ec.meta()
    html = ch.econ_html({"c": _lt_colors(), "light": LIGHT, "d": data, "h": ECON_H})
    if hasattr(st, "iframe"):           # neuere Streamlit-Versionen: st.iframe ersetzt components.html
        try:
            st.iframe(html, height=ECON_H)
            return
        except Exception:
            pass
    components.html(html, height=ECON_H)


def _econ_poll_impl():
    """Nachladen: zeigt den aktuellen Stand; sind alle Quellen fertig, einmal die ganze Seite neu (Nachladen endet)."""
    _econ_render()
    if ec is not None and not ec.is_loading():
        st.rerun()


econ_poll = None
if _frag0 is not None:
    try:
        econ_poll = _frag0(run_every=6)(_econ_poll_impl)
    except TypeError:
        econ_poll = None


if _frag0 is not None:              # sekme değişimi yalnızca bu bölümü yeniden çalıştırır (sayfanın tamamını değil)
    try:
        macro_live = _frag0(_macro_section)
    except TypeError:
        macro_live = _macro_section
else:
    macro_live = _macro_section


def render_piyasalar():
    now = pd.Timestamp.now(tz=md.TZ)
    H(f'<div class="page-title">Markets</div><div class="muted" style="margin-bottom:8px"><span class="dot-live">'
      f'</span>{md.tr_date_label(now)} {now.year} · click a card, row or sector</div>')
    health_panel()
    cols = st.columns(4)
    idxs = md.get_index_summary()
    extq = md.get_ext_quotes([i["ticker"] for i in idxs if i.get("src") == "real"])
    for c_, idx in zip(cols, idxs):
        lq = extq.get(idx["ticker"]) or {}
        if lq.get("live") and lq.get("last"):          # v5.27: tek canlı kurs (seans dışı son işlem birleşik)
            idx = dict(idx, last=lq["last"], change_pct=lq.get("change_pct", idx["change_pct"]))
        cc = col(idx["change_pct"])
        act =f"border-color:{ACCENT};background:#151922;" if ACTIVE == idx["ticker"] else ""
        with c_:
            H(f'<a class="plain" target="_self" href="{link(sym=idx["ticker"])}"><div class="idx" style="{act}">'
              f'<div style="display:flex;justify-content:space-between;align-items:baseline"><b style="font-size:13px">'
              f'{idx["subtitle"]}</b><span class="chip mono">{idx["ticker"]}</span></div>'
              f'<div style="display:flex;justify-content:space-between;align-items:flex-end;margin-top:10px"><div>'
              f'<div class="mono" style="font-size:18px;font-weight:600">{tr(idx["last"])}</div>'
              f'<div class="mono" style="font-size:12px;font-weight:600;color:{cc}">{pct(idx["change_pct"])}</div>'
              f'</div>{svg_spark(idx["series"], cc, w=150, h=46)}</div></div></a>')
    try:      # v5.59: Pulse AI sieht dieselben Index-Karten
        ai_note("idx", "Index cards: " + ", ".join(
            f'{i_["subtitle"]} ({i_["ticker"]}) {tr(i_["last"])} {pct(i_["change_pct"])}'
            + (" [sample data]" if i_.get("src") != "real" else "") for i_ in idxs))
    except Exception:
        pass
    H("<div style='height:6px'></div>")
    with st.container(border=True):                     # grafik tam genişlikte
        daily, tf_sel, tf_df = render_chart_panel(ACTIVE)
    left, right = st.columns([2.15, 1], gap="medium")
    with left:
        if daily is not None:
            with st.container(border=True):
                render_sr(daily, ACTIVE)
        with st.container(border=True):
            render_sector_block()
        with st.container(border=True):
            movers_live()
    with right:     # v5.43 (Besitzer): scrollt wieder normal mit der Seite — kein sticky
        if daily is not None:
            with st.container(border=True):
                render_tech(tf_df if tf_df is not None and len(tf_df) >= 30 else daily,
                            tf_sel if tf_df is not None and len(tf_df) >= 30 else "1A", ACTIVE)
        with st.container(border=True):
            render_watchlist_compact()
    # v5.45 (Besitzer): Uhr + „Global Session“ in einer eigenen Zeile — beide beginnen exakt auf derselben Höhe
    wl, wr = st.columns([2.15, 1], gap="medium")
    with wl:
        render_world_clock_block()
    if bool(ss.get("show_world_clock", True)):
        with wr, st.container(key="mk_radar"):
            ch.session_radar()
    render_earnings_week()     # tam genişlik: 5 gün × (Before Open · After Close)
    render_sector_map()        # tam genişlik — dar sütunun altında sıkışmasın
    c1, c2 = st.columns([2.15, 1], gap="medium")
    with c1:
        with st.container(border=True):
            ipo = _ipo_clean(md.get_upcoming_ipos())
            if len(ipo) and ipo.attrs.get("src") == "real":
                H('<div class="sec-head"><h3>Upcoming IPOs</h3><span class="muted small" style="margin-left:auto">'
                  'next 45 days · Nasdaq / Yahoo</span></div>')
                table(ipo)
            else:
                _ipo_watch()        # v5.44: keine Beispiel-IPOs — echte Termine oder sauberer „IPO & Catalyst Watch“
        with st.container(border=True):     # v5.9: IPO tablosunun hemen altı, News sütununun solu
            macro_live()
            _econ_section()                 # v5.21: hemen haritanın altında, aynı çerçevede
    with c2:
        with st.container(border=True, key="mk_news"):  # v5.21: so hoch wie die linke Spalte (CSS), Liste scrollt
            news = md.get_watchlist_news(ss.watchlist)
            H(f'<div class="sec-head"><h3>Watchlist News</h3>'
              f'<span class="muted small">click a headline → source website</span>'
              f'<span style="margin-left:auto">{src_chip(news[0]["src"] if news else "none")}</span></div>')
            with st.container(key="mk_news_list"):
                H(news_rows(news[:40]) or '<div class="muted">No news found.</div>')   # v5.53: fitNews() kürzt


# ======================================================================
# BÖLÜM: DEĞER ANALİZİ
# ======================================================================
def _fill_self_vals(vals, sym, d, f, r, an, basis, band, px):
    """v5.10: seçili hissenin çarpan satırında eksik kalan alanları kendi verisinden tamamla (fiyat, TTM / ileri
    EPS, FAVÖK, net borç). Hesaplananlar 'calc', eğilim tahmini 'est' olarak işaretlenir."""
    v = dict(vals.get(sym) or {"ticker": sym, "name": d.get("name") or sym, "src": "none"})
    v["calc"], v["est"] = list(v.get("calc") or []), list(v.get("est") or [])     # önbellekteki listeye dokunma
    try:
        inp = en.core_inputs(f, r, an, d, basis, band, px)
    except Exception:
        vals[sym] = v
        return
    price, eps, fe = inp["price"], inp["eps_ttm"], inp["eps_fwd"]
    kind = "est" if inp["fwd_est"] else "calc"

    def put(k, x, kd="calc"):
        """Boş alanı doldur; eğilim tahminiyle dolmuş alanı, elde gerçek girdi varsa (ör. analist EPS) değiştir."""
        if not en._ok(x):
            return
        if en._ok(v.get(k)) and not (k in v["est"] and kd != "est"):
            return
        for lst in (v["est"], v["calc"]):
            if k in lst:
                lst.remove(k)
        v[k] = float(x)
        v[("est" if kd == "est" else "calc")].append(k)
    mc = d.get("market_cap") if d.get("src") != "mock" else float("nan")
    if not en._ok(mc) and en._ok(price) and en._ok(inp["shares"]):
        mc = price * inp["shares"]
    put("market_cap", mc)
    if en._ok(price) and en._ok(eps) and eps > 0:
        put("pe", price / eps)
    if en._ok(price) and en._ok(fe) and fe > 0:
        put("fwd_pe", price / fe, kind)
    if en._ok(fe) and en._ok(eps) and eps > 0:
        put("growth", (fe / eps - 1) * 100, kind)
    if en._ok(v.get("fwd_pe")) and en._ok(v.get("growth")) and v["growth"] > 0:
        put("peg", v["fwd_pe"] / v["growth"], "est" if ("fwd_pe" in v["est"] or "growth" in v["est"]) else "calc")
    if en._ok(mc) and en._ok(inp["ebitda"]) and inp["ebitda"] > 0:
        put("ev_ebitda", (mc + inp["net_debt"]) / inp["ebitda"])
    nm = en._last_ok(f["net_m"]) if f else float("nan")
    if not en._ok(nm):
        ni, rv = en._bitem(basis, "ni_ttm"), en._bitem(basis, "rev_ttm")
        nm = ni / rv * 100 if (en._ok(ni) and en._ok(rv) and rv > 0) else float("nan")
    put("net_margin", nm)
    put("rev_growth", inp["g_rev"])
    rv_ = en._bitem(basis, "rev_ttm")                  # v5.44: P/S und ROE für die eigene Zeile
    if not en._ok(rv_) and f:
        rv_ = en._last_ok(f.get("revenue") or [])
    if en._ok(mc) and en._ok(rv_) and rv_ > 0:
        put("ps", mc / rv_)
    if f:
        put("roe", en._last_ok(f.get("roe") or []))
    if (v["calc"] or v["est"]) and v.get("src") == "none":
        v["src"] = "calc"
    vals[sym] = v


@st.cache_data(ttl=1800, show_spinner="Fetching financial statements…")
def value_bundle(sym, token, peer_ovr=()):
    """Değer analizi için gereken her şey tek yerde — hepsi gerçek veriden."""
    d = md.get_company_detail(sym)
    if not d:
        return None
    stm = md.get_statements(sym)
    f = en.financials(stm)
    px = md.get_history(sym)
    bench = md.get_history("SPY")
    an = md.get_analyst(sym)
    peers = [p for p in peer_ovr if p != sym] if peer_ovr else md.get_peers(sym, 5)
    peer_src = "Your list" if peer_ovr else md.peer_source(sym)
    vals = md.get_valuations([sym] + peers)
    r = en.fin_ratios(f, d) if f else {}
    pe_now = d.get("pe")
    if not en._ok(pe_now) and f and en._ok(f["eps"][-1]) and f["eps"][-1] > 0:
        pe_now = d["last"] / f["eps"][-1]
    band = en.pe_band(px, f, pe_now) if f else None
    try:                                    # v5.10: SEC son 12 ay (yedek girdiler için; önbellekli)
        basis = md.get_latest_basis(sym)
    except Exception:
        basis = {}
    _fill_self_vals(vals, sym, d, f, r, an, basis, band, px)
    fsc = en.piotroski(f) if f else None
    zsc = en.altman_z(f, d.get("market_cap")) if f else None
    cons = en.consistency(f) if f else None
    cyc = en.cyclicality(px, bench, f)
    try:                                    # v5.62: junge Aktien → kurze Historie / S&P-500-Monate füllen die Lücken
        sea = en.seasonality_full(px, bench)
    except Exception:
        sea = en.seasonality(px)
    pm = {}
    pv = [vals[p] for p in peers if p in vals]
    for k in ("pe", "fwd_pe", "ev_ebitda", "peg", "growth", "net_margin", "ev_sales", "rev_growth", "ps", "roe"):
        xs = [v[k] for v in pv if en._ok(v.get(k)) and v[k] > -1e6]
        pm[k] = float(np.median(xs)) if xs else float("nan")
    grade = en.value_grade(r, pm, band, fsc, zsc, cons, cyc, an, d) if f else None
    # şirket tipi + CAPM
    cls = en.classify_company(d, f, r, an, cyc, md.peer_group(sym))
    rf, rf_src = md.get_risk_free()
    cp = en.capm(d.get("beta") if en._ok(d.get("beta")) else (cyc or {}).get("beta"), rf)
    wc = en.wacc_calc(cp["ke"], d.get("market_cap"), (f["debt"][-1] if f else None),
                      (f["interest"][-1] if f else None), rf)
    px_long = md.get_history_max(sym)
    timing = en.cycle_timing(px_long, f, an)
    # v5.32: Verlauf der Dividendenrendite nur aus echten Kursen (Fallback-Beispielkurse würden ihn verfälschen);
    # v5.33: md.get_yield_px fällt auf die Monatsbalken der Yahoo-Chart-API zurück
    divst = en.dividend_stats(md.get_dividends(sym), md.get_yield_px(sym))
    wk = None
    if px_long is not None and len(px_long) > 60:
        c_ = px_long["Close"].astype(float)
        try:
            c_.index = c_.index.tz_localize(None)
        except (TypeError, AttributeError):
            pass
        wk = c_.resample("W-FRI").last().dropna()
    tnx = md.get_history("^TNX")
    tnx_w = None
    if tnx is not None and len(tnx) > 60 and tnx.attrs.get("src") == "real":
        t_ = tnx["Close"].astype(float)
        try:
            t_.index = t_.index.tz_localize(None)
        except (TypeError, AttributeError):
            pass
        t_ = t_.resample("W-FRI").last().dropna()
        tnx_w = t_ / 10.0 if float(t_.median()) > 20 else t_
    # model varsayılanları (kullanıcı değer patikası panelinden değiştirebilir)
    is_cyc = cls["type"] == "cyclical" or md.is_cyclical_industry(sym) or \
        bool(cyc and cyc.get("label") in ("Cyclical", "Highly cyclical"))
    # v3.8: varsayılan büyüme YoY — son analist yılının büyümesi, yoksa son raporlanan yılın EPS büyümesi
    est_ = an.get("fy") or []
    yoy_an = ((est_[-1]["avg"] / est_[-2]["avg"] - 1) * 100
              if len(est_) >= 2 and en._ok(est_[-2].get("avg")) and est_[-2]["avg"] > 0 else None)
    yoy_rep = None
    if f and len(f["eps"]) >= 2 and en._ok(f["eps"][-1]) and en._ok(f["eps"][-2]) and f["eps"][-2] > 0:
        yoy_rep = (f["eps"][-1] / f["eps"][-2] - 1) * 100
    cap_hi = 30.0 if is_cyc else 50.0
    g_lt = next((max(-5.0, min(cap_hi, x)) for x in (yoy_an, yoy_rep, an.get("growth_5y")) if en._ok(x)), 8.0)
    drop_hist = en.hist_eps_drop(f["eps"]) if f else None
    # sürücü modeli için ciro büyümesi (YoY): son analist ciro yılı, yoksa son raporlanan yıl
    rv_ = [e for e in (an.get("rev_fy") or []) if en._ok(e.get("avg"))]
    g_rev = None
    if len(rv_) >= 2 and rv_[-2]["avg"] > 0:
        g_rev = (rv_[-1]["avg"] / rv_[-2]["avg"] - 1) * 100
    elif f and len(f["revenue"]) >= 2 and en._ok(f["revenue"][-1]) and en._ok(f["revenue"][-2]) and f["revenue"][-2] > 0:
        g_rev = (f["revenue"][-1] / f["revenue"][-2] - 1) * 100
    g_rev = max(-5.0, min(cap_hi, g_rev)) if en._ok(g_rev) else 6.0
    # v5.63 (Besitzer: AMZN zeigte „No reported EPS“): EPS des letzten Geschäftsjahres über eine Kette von Quellen —
    #   Yahoo-Analyst (yearAgoEps), Yahoo-Kurs-Info, Jahresabschluss (letzter gültiger Wert bzw. Nettogewinn ÷ Aktien),
    #   SEC 10-K (letzter Jahreszeitraum), Summe der letzten 4 gemeldeten Quartale, Kurs ÷ KGV. Nur echte Zahlen.
    eps_last = _eps_last_chain(sym, d, an, f, vals, basis)
    dcfv = rdcf = None
    wacc = round(wc["wacc"], 2)
    if f and en._ok(f["fcf"][-1]) and en._ok(f["shares"][-1]) and f["fcf"][-1] > 0:
        nd_ = f["net_debt"][-1] if en._ok(f["net_debt"][-1]) else 0.0
        # v5.65 (Besitzer: DCF realistischer): Start-Cashflow normalisiert (Einmal-Spitzen gedämpft), Wachstum in die
        #   Nähe des Umsatzwachstums gezogen, Obergrenzen / Diskontsatz-Untergrenze in en.dcf
        fcf0_, norm_ = en.dcf_start_fcf(f["fcf"])
        g_dcf = g_lt
        if en._ok(g_rev) and en._ok(g_lt) and g_lt > g_rev + 10:
            g_dcf = (g_lt + g_rev) / 2.0          # Gewinnwachstum weit über Umsatzwachstum hält nicht 10 Jahre
        dcfv = en.dcf(fcf0_, f["shares"][-1], g_dcf, 10, wacc, 2.5, nd_)
        if dcfv:
            dcfv.update({"fcf0": fcf0_, "normalized": norm_, "g_in": g_dcf})
        rdcf = en.reverse_dcf(d["last"], f["fcf"][-1], f["shares"][-1], 10, wacc, 2.5, nd_)
    return {"d": d, "f": f, "r": r, "an": an, "peers": peers, "peer_src": peer_src, "vals": vals, "pm": pm,
            "band": band, "fsc": fsc, "zsc": zsc, "cons": cons, "cyc": cyc, "sea": sea, "grade": grade,
            "cls": cls, "rf": rf, "rf_src": rf_src, "capm": cp, "wacc": wc, "timing": timing, "divst": divst,
            "wk": wk, "tnx_w": tnx_w,
            "dcf": dcfv, "rdcf": rdcf, "g_lt": g_lt, "is_cyc": is_cyc, "drop_hist": drop_hist,
            "g_yoy_rep": yoy_rep, "g_rev": g_rev,
            "dhist": en.driver_hist(f, an, wc, rf, basis=basis) if f else None, "basis": basis,
            "eps_last": eps_last, "stm_src": stm.get("src", "none"), "pe_now": pe_now,
            "px": px.tail(1300) if px is not None else None,
            "bench": bench.tail(1300) if bench is not None else None,
            "pe_ser": _pe_hist(sym, px, f)}


def _pe_hist(sym, px, f):
    """v5.64 (Besitzer: P/E-Historie auffüllen): Kurs ÷ TTM-EPS aus gemeldeten Quartalen (SEC + Yahoo), sonst
    Jahres-EPS (um SEC-Jahre verlängert), zuletzt die alte Kalenderjahr-Methode."""
    if px is None or len(px) < 60:
        return None
    pxt = px.tail(1300)
    try:
        sq_ = md.get_sec_quarterly(sym)
        fx_ = en.extend_annual(f, sq_, 10) if (f or sq_) else None
        fq_ = en.fiscal_quarters((fx_ or f or {}).get("dates") or [], sq_, md.get_yf_quarterly_fin(sym))
        s_ = en.pe_series_ttm(pxt, fq_, fx_ or f)
        if s_ is not None:
            return s_
    except Exception:
        pass
    try:
        return en.pe_series(pxt, f) if f else None
    except Exception:
        return None


def _eps_last_chain(sym, d, an, f, vals, basis):
    """v5.63: EPS des letzten abgeschlossenen Geschäftsjahres (oder TTM) aus der ersten Quelle, die eine Zahl hat."""
    an, d, f = an or {}, d or {}, f or {}

    def ok(x):
        return en._ok(x) and abs(float(x)) < 1e5
    for x in (an.get("eps_last_fy"), d.get("eps"), an.get("trailing_eps")):
        if ok(x):
            return float(x)
    eps_ = f.get("eps") or []
    if eps_ and ok(eps_[-1]):
        return float(eps_[-1])
    ni_, sh_ = (f.get("net_income") or [None])[-1:], (f.get("shares") or [None])[-1:]
    if ni_ and sh_ and en._ok(ni_[0]) and en._ok(sh_[0]) and sh_[0] > 0:
        return float(ni_[0]) / float(sh_[0])
    try:                                      # SEC: jüngster Jahreszeitraum (10-K / 20-F)
        ser = (md.get_sec_quarterly(sym) or {}).get("series") or {}
        ann = []
        for k, v in (ser.get("eps") or {}).items():
            a_, b_ = pd.Timestamp(k[0]), pd.Timestamp(k[1])
            if 340 <= (b_ - a_).days <= 380 and ok(v):
                ann.append((b_, float(v)))
        if ann and (pd.Timestamp.now() - max(ann)[0]).days < 600:
            return max(ann)[1]
    except Exception:
        pass
    try:                                      # Summe der letzten 4 gemeldeten Quartale (TTM)
        rows = [r for r in (md.get_quarterly(sym) or {}).get("q") or [] if ok(r.get("eps"))]
        rows.sort(key=lambda r: pd.Timestamp(r["end"]))
        if len(rows) >= 4 and (pd.Timestamp(rows[-1]["end"]) - pd.Timestamp(rows[-4]["end"])).days <= 300:
            return float(sum(r["eps"] for r in rows[-4:]))
    except Exception:
        pass
    v_ = (vals or {}).get(sym) or {}
    pe_ = next((x for x in (d.get("pe"), v_.get("pe")) if en._ok(x) and x > 0), None)
    if pe_ and en._ok(d.get("last")) and d["last"] > 0:
        return float(d["last"]) / float(pe_)
    b_ = (basis or {}).get("items") or {}
    ni, sh = (b_.get("ni_ttm") or {}), (b_.get("dil_shares") or b_.get("shares_out") or {})
    niv, shv = (ni.get("val") if isinstance(ni, dict) else ni), (sh.get("val") if isinstance(sh, dict) else sh)
    if en._ok(niv) and en._ok(shv) and shv > 0:
        return float(niv) / float(shv)
    return None


MULT_MODES = ["Today's market multiple", "Peers' forward P/E median", "Own P/E median", "Manual"]
GLT_MIN, GLT_MAX = -20.0, 150.0      # "Long-term growth" (YoY) aralığı — güçlü büyüme dönemleri için %100 üstü
PEAK_MAX = 4                         # kâr zirvesi FY0 … FY0+4 (ufuk FY0+5, zirveden sonra en az bir yıl görünsün)


def vp_state(b, sym):
    """Değer patikası ayarlarının şu anki hali (widget çizilmeden de okunabilir)."""
    an = b["an"]
    fy0 = an.get("fy0") or int(pd.Timestamp.now().year)
    est = an.get("fy") or []
    peak0 = int(np.argmax([e["avg"] for e in est])) if est else 0
    tm_ = b.get("timing") or {}
    et = tm_.get("earnings_turn") or {}
    if b["is_cyc"] and et.get("kind") == "peak" and et.get("fy"):
        peak0 = int(min(PEAK_MAX, max(0, et["fy"] - fy0)))      # döngü zamanlamasının kâr zirvesi tahmini
    dh = b.get("drop_hist")
    dhist = b.get("dhist")
    origin = {}
    if dhist:   # sürücü modeli: düşüş = şirketin raporladığı en büyük ciro düşüşü (yoksa kâr düşüşünün yarısı)
        rd = en.hist_rev_drop(dhist.get("rev_hist"))
        hy = dhist.get("hist_years") or []
        span = f'{hy[0]}–{hy[-1]}' if len(hy) >= 2 else "the reported years"
        if rd >= 5:
            drop0 = float(round(min(70.0, max(5.0, rd)) / 5) * 5)
            origin["drop"] = f"largest revenue decline the company reported ({span}): {rd:.0f}%"
        else:
            drop0 = float(round(min(60.0, max(10.0, (dh if en._ok(dh) else 40.0) * 0.5)) / 5) * 5)
            origin["drop"] = (f"no revenue decline in the reported years ({span}); set to half of the largest "
                              f"EPS decline — an assumption, adjust it")
        if not b["is_cyc"]:
            drop0 = max(drop0, 5.0)
    else:
        drop0 = float(round(min(80.0, max(30.0, dh if en._ok(dh) else 45.0)) / 5) * 5) if b["is_cyc"] else 45.0
    md_ = en.driver_margin_defaults(dhist, an, fy0) if dhist else {"last": 15.0, "peak": 25.0, "trough": 5.0}
    g_rev = b.get("g_rev") if en._ok(b.get("g_rev")) else 6.0
    if dhist:   # döngüselde uzun vade = raporlanan ciroların uzun dönem bileşik büyümesi (dip sonrası trend)
        cg = en.hist_cagr(dhist.get("rev_hist"))
        hy = dhist.get("hist_years") or []
        if b["is_cyc"] and en._ok(cg):
            glt0 = max(0.0, min(15.0, cg))
            origin["glt"] = (f"revenue growth per year the company actually reported over {hy[0]}–{hy[-1]}: "
                             f"{cg:.1f}%" if len(hy) >= 2 else f"reported revenue growth: {cg:.1f}%")
        else:
            glt0 = g_rev
            origin["glt"] = "revenue growth of the last analyst year (consensus); else the last reported year"
        ms_, my_ = dhist.get("op_m_hist") or [], dhist.get("op_m_years") or []
        if ms_ and len(my_) == len(ms_):
            i_hi, i_lo = int(np.argmax(ms_)), int(np.argmin(ms_))
            origin["mpk"] = f"highest operating margin reported: {ms_[i_hi]:.1f}% (FY{my_[i_hi]})"
            origin["mtr"] = f"lowest operating margin reported: {ms_[i_lo]:.1f}% (FY{my_[i_lo]})"
    else:
        glt0 = b["g_lt"]
    defaults = {"cyc": bool(b["is_cyc"]), "peak": int(min(PEAK_MAX, peak0)), "drop": drop0,
                "glt": float(round(glt0 if en._ok(glt0) else 6.0)),
                "mmode": MULT_MODES[0], "mult": float(round(b.get("pe_now") or 15.0, 1))
                if en._ok(b.get("pe_now")) else 15.0,
                "gup": float(round(min(40.0, max(g_rev, 5.0)))),
                "mtg": float(round(md_["last"], 1)), "mpk": float(round(md_["peak"], 1)),
                "mtr": float(round(md_["trough"], 1)),
                "shc": float(round(dhist["share_chg"], 1)) if dhist else 0.0,
                "cpx": float(round(dhist["capex_pct"], 1)) if dhist else 5.0,
                "lens": en.LENSES[0]}
    saved = dict(defaults)
    raw = dict((ss.get("vp_cfg") or {}).get(sym) or {})
    gov = {str(k): float(v) for k, v in (raw.pop("gov", None) or {}).items() if en._ok(v)}
    saved.update(raw)
    if saved.get("mmode") not in MULT_MODES:
        saved["mmode"] = MULT_MODES[0]
    if saved.get("lens") not in en.LENSES:
        saved["lens"] = en.LENSES[0]
    if saved.get("peak") not in range(0, PEAK_MAX + 1):
        saved["peak"] = defaults["peak"]
    saved.pop("win", None)
    for k, lo, hi in (("drop", 0.0, 90.0), ("glt", GLT_MIN, GLT_MAX), ("mult", 1.0, 80.0), ("gup", GLT_MIN, GLT_MAX),
                      ("mtg", -50.0, 80.0), ("mpk", -50.0, 80.0), ("mtr", -50.0, 80.0), ("shc", -10.0, 10.0),
                      ("cpx", 0.0, 80.0)):
        try:
            saved[k] = float(min(hi, max(lo, float(saved[k]))))
        except (TypeError, ValueError, KeyError):
            saved[k] = defaults[k]
    keys = {k: f"vp_{k}_{sym}" for k in defaults}
    cur = {k: (ss[wk] if wk in ss else saved[k]) for k, wk in keys.items()}
    return {"fy0": fy0, "keys": keys, "saved": saved, "cur": cur, "n_est": len(est), "dh": dh, "gov": gov,
            "defaults": defaults, "driver": bool(dhist), "origin": origin}


def vp_kwargs(b, st_):
    """Ayar sözlüğünden model argümanları (sürücü modeli; geçmiş tablo yoksa EPS tabanlı value_path)."""
    an, cur = b["an"], st_["cur"]
    mmode = cur["mmode"]
    tm = None
    if mmode == MULT_MODES[1]:
        tm = b["pm"].get("fwd_pe")
    elif mmode == MULT_MODES[2]:
        tm = (b.get("band") or {}).get("median")
    elif mmode == "Manual":
        tm = cur["mult"]
    tm = tm if en._ok(tm) and tm > 0 else None
    gy = b.get("g_yoy_rep")
    kw = {"cyclical": bool(cur["cyc"]), "peak_idx": int(cur["peak"]), "drop": float(cur["drop"]),
          "g_lt": float(cur["glt"]), "target_mult": tm, "fy0": st_["fy0"], "fy0_left": an.get("fy0_left", 0.5),
          "fy0_end": an.get("fy0_end"),
          "g_near": max(-20.0, min(100.0, gy)) if en._ok(gy) else None,
          "_mmode": mmode, "_n_est": st_["n_est"], "_driver": st_.get("driver", False)}
    if st_.get("driver"):
        dfl = st_.get("defaults") or {}

        def _chg(k):        # varsayılandan farklıysa ver, değilse model kendi hesaplasın
            v = cur.get(k)
            return float(v) if en._ok(v) and abs(float(v) - float(dfl.get(k, v))) > 1e-9 else None
        kw.update({"g_up": float(cur["gup"]), "m_target": _chg("mtg"), "m_peak": _chg("mpk"), "m_trough": _chg("mtr"),
                   "share_chg": float(cur["shc"]), "capex_pct": float(cur["cpx"]), "lens": cur["lens"],
                   "g_over": {int(k): v for k, v in (st_.get("gov") or {}).items()}})
    return kw


def build_path(b, kw, price=None):
    """Seçili modele göre değer patikası: sürücü modeli (tablolar varsa) ya da EPS modeli."""
    price = b["d"]["last"] if price is None else price
    k_ = _model_kwargs(kw)
    if kw.get("_driver") and b.get("dhist"):
        p = en.driver_path(price, b["dhist"], b["an"], years=5, **k_)
        if p:
            return p
    for k in ("g_up", "m_target", "m_peak", "m_trough", "share_chg", "capex_pct", "lens", "g_over"):
        k_.pop(k, None)
    return en.value_path(price, b["eps_last"], b["an"].get("fy") or [], years=5, **k_)


def _vg_changed(sym, fy, key):
    """Yıl yıl büyüme kutusu değişti: varsayılandan farklıysa elle girilen değer olarak sakla."""
    v = ss.get(key)
    dflt = ss.get(key + "_def")
    allc = dict(ss.get("vp_cfg") or {})
    c = dict(allc.get(sym) or {})
    gov = dict(c.get("gov") or {})
    if en._ok(v) and (dflt is None or abs(float(v) - float(dflt)) > 0.049):
        gov[str(fy)] = float(v)
    else:
        gov.pop(str(fy), None)
    c["gov"] = gov
    allc[sym] = c
    ss.vp_cfg = allc


def _vg_reset(sym):
    allc = dict(ss.get("vp_cfg") or {})
    c = dict(allc.get(sym) or {})
    c["gov"] = {}
    allc[sym] = c
    ss.vp_cfg = allc
    for k in [k for k in ss.keys() if str(k).startswith(f"vg_{sym}_")]:
        del ss[k]


def render_basis(dh, origin, cur, cyc):
    """Modelin başlangıç verileri: her rakamın değeri, dönemi ve resmî kaynağı."""
    fmt = {"money": lambda v: big(v, cur), "pct": lambda v: f"{tr(v, 1)}%", "num": lambda v: big(v, "")}
    rows = "".join(
        f'<tr><td class="lbl">{esc(r["label"])}</td><td>{fmt[r["fmt"]](r["val"]) if en._ok(r["val"]) else "—"}</td>'
        f'<td class="muted" style="text-align:left">{esc(r["as_of"])}</td>'
        f'<td class="muted" style="text-align:left">{esc(r["source"])}</td></tr>' for r in dh.get("basis") or [])
    src = {"sec": "the company's latest SEC filings (10-Q / 10-K)", "yahoo": "the company's latest reports via "
           "Yahoo Finance"}.get(dh.get("basis_src"), "the company's last annual report")
    # v5.65: steht jetzt im Model-Settings-Dropdown (Expander) — Expander dürfen nicht verschachtelt werden → Schalter
    if not st.toggle("Data basis — the reported company figures the model starts from", key="vbasis_show",
                     value=False):
        return
    with st.container():
        H(f'<div class="muted small">Starting values come from {src}. Nothing here is estimated or generated: if '
          f'a figure is not in the filings, the model falls back to the last annual report and says so.</div>'
          f'<div class="dtab-wrap"><table class="ptab dtab"><thead><tr><th></th><th>Value</th>'
          f'<th style="text-align:left">Period</th><th style="text-align:left">Source</th></tr></thead>'
          f'<tbody>{rows}</tbody></table></div>')
        names = [("glt", "Long-term growth"), ("drop", "Revenue drop after peak"), ("mpk", "Peak operating margin"),
                 ("mtr", "Trough operating margin")]
        o = "".join(f'<div class="flow-r"><span style="font-weight:700;min-width:170px">{n}</span>'
                    f'<span class="muted small">{esc(origin[k])}</span></div>' for k, n in names
                    if origin.get(k) and (cyc or k == "glt"))
        if o:
            H(f'<div style="font-size:12px;font-weight:700;margin:10px 0 2px 0">Where the default settings come from'
              f'</div>{o}')
        H('<div class="muted small" style="margin-top:8px">Future years: analyst consensus where it exists (marked '
          '“analyst” in the tables); the years after that follow the settings above — those are your assumptions, '
          'not company data.</div>')


G_SRC = {"analyst": "analyst estimate", "upswing": "upswing growth", "downturn": "post-peak decline",
         "recovery": "recovery (long-term growth)", "model": "long-term growth", "override": "your input"}


def value_cfg(b, sym):
    """Değer patikası ayarları — hisse başına saklanır."""
    st_ = vp_state(b, sym)
    fy0, keys, saved, dh = st_["fy0"], st_["keys"], st_["saved"], st_["dh"]
    for k, wk in keys.items():
        if wk not in ss:
            ss[wk] = saved[k]
    fy_opts = list(range(0, PEAK_MAX + 1))
    drv = st_.get("driver")
    # v5.65 (Besitzer): Model Settings als aufklappbares Dropdown direkt über dem Value Path (zu beim Öffnen)
    with st.expander("⚙  Model settings — cycle, growth, multiple and yearly revenue growth for the value path",
                     expanded=False):
        H('<div class="muted small">Defaults come from analyst '
          'estimates and the company\'s history; anything you change is saved for this stock. '
          + ('Revenue growth drives the model: revenue → operating margin → interest on net debt → tax → share '
             'count → EPS; capex sets free cash flow and net debt.' if drv else '') + '</div>')
        c = st.columns([1, 1, 1.3, 1.3, 1.6], gap="small")
        with c[0]:
            cyc = toggle("Cyclical mode", keys["cyc"], help="Earnings climb to a peak, then pull back.")
        with c[1]:
            st.selectbox("Earnings peak", fy_opts, key=keys["peak"], disabled=not cyc,
                         format_func=lambda i: f"FY{fy0 + i}",
                         help="The fiscal year in which earnings — and therefore the value path — peak.")
        with c[2]:
            st.slider("Revenue drop after peak" if drv else "Post-peak drop", 0.0, 90.0, step=5.0, key=keys["drop"],
                      disabled=not cyc, format="%.0f%%",
                      help=("Revenue decline from peak to trough over 2 years; margins shrink with it (operating "
                            "leverage), so EPS falls more. " if drv else "EPS loss from peak to trough (over 2 years). ")
                           + "EPS drop in the company's past cycles: " + (f"{tr(dh, 0)}%" if en._ok(dh) else "no data"))
        with c[3]:
            st.slider("Long-term growth (YoY)", GLT_MIN, GLT_MAX, step=1.0, key=keys["glt"], format="%.0f%%",
                      help=("Yearly revenue growth after the analyst years (cyclical: trend growth after the "
                            "trough). " if drv else "Year-over-year EPS growth after the analyst years. ")
                           + "Each year = previous year × (1 + growth). Up to 150%.")
        with c[4]:
            mmode = st.selectbox("Target multiple", MULT_MODES, key=keys["mmode"],
                                 help="Today's multiple: the stock keeps being priced the way the market prices it "
                                      "today. The others move the multiple to that value over 3 years.")
            if mmode == "Manual":
                st.number_input("P/E", 1.0, 80.0, step=0.5, key=keys["mult"])
        if drv:
            cur0 = {k: ss.get(wk) for k, wk in keys.items()}
            defs = en.driver_defaults(b["dhist"], b["an"], bool(cur0["cyc"]), int(cur0["peak"]), 5,
                                      float(cur0["glt"]), float(cur0["gup"]), float(cur0["drop"]), fy0)
            gov = st_["gov"]
            H('<div style="display:flex;justify-content:space-between;align-items:baseline;margin-top:10px">'
              '<span style="font-size:12px;font-weight:700">Revenue growth per year <span class="muted" '
              'style="font-weight:500">(YoY %, editable — defaults follow the settings above)</span></span></div>')
            gc = st.columns(len(defs) + 1, gap="small")
            for i, d in enumerate(defs):
                k = f"vg_{sym}_{d['fy']}"
                ov = gov.get(str(d["fy"]))
                g_def = float(round(min(400.0, max(-90.0, d["g"])), 1))
                if ov is None and (k not in ss or ss.get(k + "_def") != g_def):
                    ss[k] = g_def
                elif ov is not None and k not in ss:
                    ss[k] = float(min(400.0, max(-90.0, ov)))
                ss[k + "_def"] = g_def
                with gc[i]:
                    st.number_input(f"FY{d['fy']}", -90.0, 400.0, step=1.0, key=k, format="%.1f",
                                    on_change=_vg_changed, args=(sym, d["fy"], k),
                                    help=f"Default {tr(g_def, 1)}% — {G_SRC.get(d['src'], d['src'])}.")
                    src_ = "your input" if ov is not None else G_SRC.get(d["src"], d["src"])
                    H(f'<div class="muted" style="font-size:10.5px;margin-top:2px">{esc(src_)}</div>')
            with gc[-1]:
                H('<div style="height:26px"></div>')
                st.button("Reset", key=f"vg_reset_{sym}", on_click=_vg_reset, args=(sym,),
                          help="Back to the default growth for every year.")
            d2 = st.columns([1, 1, 1, 1, 1, 1.2], gap="small")
            with d2[0]:
                st.number_input("Upswing growth", GLT_MIN, GLT_MAX, step=1.0, key=keys["gup"], format="%.0f",
                                disabled=not cyc, help="Cyclical: yearly revenue growth from the last analyst year "
                                                       "up to the peak (%).")
            with d2[1]:
                if cyc:
                    st.number_input("Peak op. margin %", -50.0, 80.0, step=0.5, key=keys["mpk"], format="%.1f",
                                    help="Operating margin at the cycle peak (default: higher of the analyst-implied "
                                         "and the company's best margin).")
                else:
                    st.number_input("Target op. margin %", -50.0, 80.0, step=0.5, key=keys["mtg"], format="%.1f",
                                    help="Operating margin the company moves to over 3 years after the analyst years "
                                         "(default: the margin implied by the last analyst estimate).")
            with d2[2]:
                st.number_input("Trough op. margin %", -50.0, 80.0, step=0.5, key=keys["mtr"], format="%.1f",
                                disabled=not cyc, help="Cyclical: operating margin at the bottom of the cycle "
                                                       "(default: 40% of the company's median margin).")
            with d2[3]:
                st.number_input("Shares / yr %", -10.0, 10.0, step=0.1, key=keys["shc"], format="%.1f",
                                help="Yearly change in the share count: negative = buybacks, positive = dilution.")
            with d2[4]:
                st.number_input("Capex % revenue", 0.0, 80.0, step=0.5, key=keys["cpx"], format="%.1f",
                                help="Capital expenditure as % of revenue (default: last 3 years). Lower capex = "
                                     "more free cash flow = faster debt reduction.")
            with d2[5]:
                st.selectbox("Valuation lens", en.LENSES, key=keys["lens"],
                             help="P/E: EPS × multiple. EV/EBIT: (EBIT × multiple − net debt) / shares — debt and "
                                  "cash count directly. Blend: average of both.")
        if drv:
            render_basis(b["dhist"], st_.get("origin") or {}, b["d"].get("currency") or "USD", bool(cyc))
    cur = {k: ss.get(wk) for k, wk in keys.items()}
    allc = dict(ss.get("vp_cfg") or {})
    cur["gov"] = dict(((allc.get(sym) or {}).get("gov")) or {})
    allc[sym] = cur
    ss.vp_cfg = dict(list(allc.items())[-40:])
    st_["cur"] = cur
    st_["gov"] = {k: v for k, v in cur["gov"].items()}
    return vp_kwargs(b, st_)


def _model_kwargs(cfg):
    return {k: v for k, v in cfg.items() if not k.startswith("_")}


def fin_bar_chart(f, keys, names, colors, height=240, pct=False, sel=None):
    """Yıllık kalemler için çubuk grafiği. sel: vurgulanan yıl (çeyrek sonuçları açık)."""
    fig = go.Figure()
    yrs = [str(y) for y in f["years"]]
    for k, n, c in zip(keys, names, colors):
        vals = [v / 1e9 if not pct and en._ok(v) else v for v in f[k]]
        fig.add_trace(go.Bar(x=yrs, y=vals, name=n, marker_color=c,
                             hovertemplate="%{x}: %{y:.1f}" + ("%" if pct else " bn") + "<extra>" + n +
                                           " · click to open the four quarters</extra>"))
    if sel is not None and str(sel) in yrs:
        i = yrs.index(str(sel))
        fig.add_vrect(x0=i - 0.5, x1=i + 0.5, fillcolor=rgba(ACCENT, 0.10), line_width=0)
    fig.update_layout(barmode="group", legend=dict(orientation="h", y=1.18, x=0))
    fig.update_xaxes(type="category")       # "2025" sayı sanılmasın: vurgu kutusu kategori sırasına göre
    fig.update_yaxes(ticksuffix="%" if pct else " bn")
    return _layout(fig, height, legend=True, margin=dict(l=4, r=8, t=26, b=4))


def rgba(hexcol, a):
    """'#RRGGBB' → 'rgba(r,g,b,a)' (Plotly'nin her sürümü kabul eder)."""
    h = str(hexcol).lstrip("#")
    if len(h) != 6:
        return hexcol
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{a})"


def _clean(vals):
    return [float(v) if en._ok(v) else None for v in vals]


def bar_fig(cats, series, height=220, suffix="", barmode="group", hline=None, hl_label=None,
            legend=True, horizontal=False, text=False, dec=1):
    """Genel çubuk grafiği. series: [(ad, değerler, renk ya da renk listesi)]."""
    fig = go.Figure()
    for name, vals, color in series:
        v = _clean(vals)
        txt = [("" if x is None else tr(x, dec) + suffix) for x in v] if text else None
        kw = dict(name=name, marker_color=color,
                  hovertemplate=f"<b>%{{{'y' if horizontal else 'x'}}}</b><br>{name}: "
                                f"%{{{'x' if horizontal else 'y'}:.2f}}{suffix}<extra></extra>")
        if txt:
            kw.update(text=txt, textposition="outside")
        if horizontal:
            fig.add_trace(go.Bar(x=v, y=cats, orientation="h", **kw))
        else:
            fig.add_trace(go.Bar(x=cats, y=v, **kw))
    fig.update_layout(barmode=barmode)
    if hline is not None and en._ok(hline) and not horizontal:
        fig.add_hline(y=hline, line=dict(color=MUT, width=1, dash="dash"),
                      annotation_text=hl_label or "", annotation_position="top left",
                      annotation_font=dict(color=MUT, size=10))
    if suffix and not horizontal:
        fig.update_yaxes(ticksuffix=suffix)
    fig = _layout(fig, height, legend=legend and len(series) > 1, margin=dict(l=4, r=8, t=24, b=4))
    if horizontal:
        if suffix:
            fig.update_xaxes(ticksuffix=suffix)
        fig.update_yaxes(side="left")          # _layout ekseni sağa alıyor; kategori adları solda dursun
    return fig


def line_fig(series, height=240, suffix="", hlines=None, legend=True):
    """Genel çizgi grafiği. series: [(ad, x, y, renk, kesik?, dolgu?)]."""
    fig = go.Figure()
    for name, x, y, color, dash, fill in series:
        fig.add_trace(go.Scatter(x=list(x), y=_clean(y), mode="lines", name=name,
                                 line=dict(color=color, width=1.8 if not dash else 1.3,
                                           dash="dot" if dash else None),
                                 fill="tozeroy" if fill else None,
                                 fillcolor=rgba(color, 0.14) if fill else None,
                                 hovertemplate=f"{name}: %{{y:.2f}}{suffix}<extra></extra>"))
    for y, lab, c in (hlines or []):
        if en._ok(y):
            fig.add_hline(y=y, line=dict(color=c, width=1, dash="dash"), annotation_text=lab,
                          annotation_position="right", annotation_font=dict(color=c, size=10))
    if suffix:
        fig.update_yaxes(ticksuffix=suffix)
    return _layout(fig, height, legend=legend and len(series) > 1,
                   margin=dict(l=4, r=(70 if hlines else 8), t=24, b=4))


def eps_proj_fig(f, path, height=250):
    """Gerçekleşen EPS (çubuk) + mali yıl bazında senaryolar (analist yılları dolu nokta)."""
    fig = go.Figure()
    yrs = [f"FY{y}" for y in f["years"]]
    fig.add_trace(go.Bar(x=yrs, y=_clean(f["eps"]), name="Reported", marker_color="#4A515C",
                         hovertemplate="%{x}: %{y:.2f}<extra></extra>"))
    er = path["eps_rows"]
    fut = [r["label"] for r in er]
    last_y = yrs[-1] if yrs else None
    last_e = next((v for v in reversed(f["eps"]) if en._ok(v)), path["eps_last"])
    if last_y in fut:
        last_y = None
    for key, name, c, dash in (("bull", "Bull", "#6EE7B7", "dot"), ("base", "Base", ACCENT, None),
                               ("bear", "Bear", "#F0883E", "dot")):
        xs = ([last_y] if last_y else []) + fut
        ys = ([last_e] if last_y else []) + [r["eps"][key] for r in er]
        sym_ = (["circle"] if last_y else []) + ["circle" if r["src"] == "analyst" else "circle-open" for r in er]
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines+markers", name=name,
                                 line=dict(color=c, width=2 if key == "base" else 1.3, dash=dash),
                                 marker=dict(size=6, symbol=sym_),
                                 hovertemplate=f"{name} %{{x}}: %{{y:.2f}}<extra></extra>"))
    pk = path.get("peak_fy")
    cats = yrs + [x for x in fut if x not in yrs]
    if path.get("cyclical") and f"FY{pk}" in cats:
        fig.add_vline(x=cats.index(f"FY{pk}"), line=dict(color=WARN, width=1, dash="dot"),
                      annotation_text="earnings peak", annotation_position="top",
                      annotation_font=dict(color=WARN, size=10))
    return _layout(fig, height, legend=True, margin=dict(l=4, r=8, t=24, b=4))


def _scatter_pts(sym, vals, peers, gk, pk):
    pts = []
    for t in [sym] + list(peers):
        v = vals.get(t)
        if not v:
            continue
        g, p, m = v.get(gk), v.get(pk), v.get("market_cap")
        if en._ok(g) and en._ok(p) and p > 0:
            est_ = bool({gk, pk} & set(v.get("est") or []))
            pts.append((t, float(g), float(p), float(m) if en._ok(m) else 1e9, est_))
    return pts


def _label_slots(pts, sizes, xs, ys, height, plot_w=460.0):
    """v5.66 (Besitzer: keine überlappenden Schriften): für jeden Punkt die erste Beschriftungsposition (rechts,
    links, oben, unten, schräg), deren Textkasten weder einen anderen Kasten noch einen fremden Kreis berührt.
    Pixel werden aus denselben Achsenbereichen geschätzt wie die Logos in peer_scatter."""
    xr = (max(xs) - min(xs)) or 10.0
    yr = (max(ys) - min(ys)) or 10.0
    x_lo, x_hi = min(xs) - xr * 0.12, max(xs) + xr * 0.22
    y_lo, y_hi = min(ys) - yr * 0.16, max(ys) + yr * 0.16
    ph = max(120.0, height - 44.0)
    cx = [(x - x_lo) / (x_hi - x_lo) * plot_w for x in xs]
    cy = [(y_hi - y) / (y_hi - y_lo) * ph for y in ys]
    circles = [(cx[i], cy[i], sizes[i] / 2.0 + 2) for i in range(len(pts))]
    placed, out = [], []
    order = sorted(range(len(pts)), key=lambda i: -sizes[i])

    def box(i, pos):
        w, h = 7.2 * len(str(pts[i][0])) + 6, 15.0
        r = sizes[i] / 2.0 + 3
        x, y = cx[i], cy[i]
        return {"middle right": (x + r, y - h / 2, x + r + w, y + h / 2),
                "middle left": (x - r - w, y - h / 2, x - r, y + h / 2),
                "top center": (x - w / 2, y - r - h, x + w / 2, y - r),
                "bottom center": (x - w / 2, y + r, x + w / 2, y + r + h),
                "top right": (x + r * 0.7, y - r * 0.7 - h, x + r * 0.7 + w, y - r * 0.7),
                "bottom right": (x + r * 0.7, y + r * 0.7, x + r * 0.7 + w, y + r * 0.7 + h),
                "top left": (x - r * 0.7 - w, y - r * 0.7 - h, x - r * 0.7, y - r * 0.7),
                "bottom left": (x - r * 0.7 - w, y + r * 0.7, x - r * 0.7, y + r * 0.7 + h)}[pos]

    def hits(bx, i):
        for b2 in placed:
            if not (bx[2] + 2 < b2[0] or b2[2] + 2 < bx[0] or bx[3] + 1 < b2[1] or b2[3] + 1 < bx[1]):
                return True
        for j, (x, y, r) in enumerate(circles):
            if j == i:
                continue
            nx, ny = min(max(x, bx[0]), bx[2]), min(max(y, bx[1]), bx[3])
            if (nx - x) ** 2 + (ny - y) ** 2 < r * r:
                return True
        return bx[0] < 0 or bx[2] > plot_w + 36 or bx[1] < -4 or bx[3] > ph + 4
    res = {}
    for i in order:
        best = "middle right"
        for pos in ("middle right", "middle left", "top center", "bottom center", "top right", "bottom right",
                    "top left", "bottom left"):
            if not hits(box(i, pos), i):
                best = pos
                break
        placed.append(box(i, best))
        res[i] = best
    return [res[i] for i in range(len(pts))]


def peer_scatter(sym, vals, peers, height=300):
    """Büyüme / çarpan haritası — çizginin üstü büyümesine göre pahalı. v5.44: ileri EPS büyümesi × ileri F/K için
    yeterli değer yoksa yedek eksenler gelir büyümesi × P/S (aynı mantık). Dönüş: (fig, mod) ya da (None, None)."""
    mode, pts = "eps", _scatter_pts(sym, vals, peers, "growth", "fwd_pe")
    if len(pts) < 3:
        mode, pts = "sales", _scatter_pts(sym, vals, peers, "rev_growth", "ps")
    if len(pts) < 3:
        return None, None
    xs = [p[1] for p in pts]
    ys = [p[2] for p in pts]
    caps = [p[3] for p in pts]
    mx = max(caps) or 1.0
    # v5.65 (Besitzer): Firmenlogos in den Kreisen — Kreise etwas größer, helle Scheibe als Logo-Hintergrund; die
    #   eigene Firma bleibt blau (Logo auf Blau, weißer Rand)
    sizes = [24 + 30 * (c / mx) ** 0.5 for c in caps]
    cols = [ACCENT if p[0] == sym else "#E9ECF1" for p in pts]
    fig = go.Figure()
    sl, ic = en._fit(xs, ys)
    if abs(sl) > 1e-9:
        x0, x1 = min(xs) - 2, max(xs) + 3
        fig.add_trace(go.Scatter(x=[x0, x1], y=[sl * x0 + ic, sl * x1 + ic], mode="lines",
                                 line=dict(color=ACCENT, width=1.2, dash="dash"),
                                 hoverinfo="skip", showlegend=False))
    tpos = _label_slots(pts, sizes, xs, ys, height)           # v5.66: Tickerbeschriftungen ohne Überlappung
    fig.add_trace(go.Scatter(
        x=xs, y=ys, mode="markers+text", text=[p[0] for p in pts], textposition=tpos,
        textfont=dict(color=TXT, size=11),
        marker=dict(size=sizes, color=cols, opacity=[0.6 if p[4] else 0.97 for p in pts],
                    line=dict(width=[2.5 if p[0] == sym else 1 for p in pts],
                              color=["#FFFFFF" if p[0] == sym else "#2A2F37" for p in pts])),
        customdata=[[big(p[3], ""), "<br>≈ trend estimate (no analyst forecast)" if p[4] else ""] for p in pts],
        showlegend=False,
        hovertemplate="<b>%{text}</b><br>Growth %{x:.1f}%<br>" + ("Fwd P/E" if mode == "eps" else "P/S")
                      + " %{y:.1f}<br>Market cap %{customdata[0]}%{customdata[1]}<extra></extra>"))
    fig.update_xaxes(title="Fwd EPS growth" if mode == "eps" else "Revenue growth", ticksuffix="%")
    fig.update_yaxes(title="Fwd P/E" if mode == "eps" else "P/S", ticksuffix="x")
    # v5.65: Logos als Bilder in Datenkoordinaten — feste Achsenbereiche, Größe ≈ 70 % des Kreises (sizing "contain"
    #   hält das Seitenverhältnis); bekannt fehlende Logos (md.logo_state == "") bleiben weg, der Kreis bleibt
    mt, mb = 10, 34
    plot_h = max(120, height - mt - mb)
    xr = (max(xs) - min(xs)) or 10.0
    yr = (max(ys) - min(ys)) or 10.0
    x_lo, x_hi = min(xs) - xr * 0.12, max(xs) + xr * 0.22
    y_lo, y_hi = min(ys) - yr * 0.16, max(ys) + yr * 0.16
    fig.update_xaxes(range=[x_lo, x_hi])
    fig.update_yaxes(range=[y_lo, y_hi])
    plot_w = 460.0                                    # angenommene Plotbreite (iPad-Karte); "contain" begrenzt
    imgs = []
    for p, s_ in zip(pts, sizes):
        try:
            st_l = md.logo_state(p[0])
        except Exception:
            st_l = None
        url = (st_l or md.logo_url(p[0])) if st_l != "" else ""
        if not url:
            continue
        px_ = s_ * 0.7
        imgs.append(dict(source=url, xref="x", yref="y", x=p[1], y=p[2], xanchor="center", yanchor="middle",
                         sizex=px_ * (x_hi - x_lo) / plot_w, sizey=px_ * (y_hi - y_lo) / plot_h, sizing="contain",
                         layer="above", opacity=0.6 if p[4] else 1.0))
    if imgs:
        fig.update_layout(images=imgs)
    return _layout(fig, height, margin=dict(l=8, r=40, t=mt, b=mb)), mode


def fair_path_chart(path, px, price, qp=None, sel_fy=None, sel_q=None, height=320):
    """Geçmiş fiyat + mali yıl sonlarında değer (FY değeri = o yılın EPS'i × çarpan), çeyrek noktaları,
    seçili yıl / çeyrek vurgusu ve döngüselde kâr zirvesi çizgisi."""
    fig = go.Figure()
    if px is not None and len(px) > 20:
        h = px.tail(500)
        hx = h.index
        try:
            hx = hx.tz_localize(None)
        except (TypeError, AttributeError):
            pass
        fig.add_trace(go.Scatter(x=hx, y=h["Close"], mode="lines", name="Price",
                                 line=dict(color=SOFT, width=1.5)))
    x0 = px.index[-1] if (px is not None and len(px)) else pd.Timestamp.today()
    try:
        x0 = pd.Timestamp(x0).tz_localize(None)
    except (TypeError, AttributeError):
        x0 = pd.Timestamp(x0)
    rows = path["rows"]
    xs = [pd.Timestamp(r["end"]) for r in rows]
    allx = [x0] + xs
    labs = ["today"] + [r["label"] for r in rows]
    bear = [price] + [r["value"]["bear"] for r in rows]
    bull = [price] + [r["value"]["bull"] for r in rows]
    fig.add_trace(go.Scatter(x=allx, y=bull, mode="lines", line=dict(width=0), hoverinfo="skip",
                             showlegend=False))
    fig.add_trace(go.Scatter(x=allx, y=bear, mode="lines", line=dict(width=0), fill="tonexty",
                             fillcolor=rgba(ACCENT, 0.10), hoverinfo="skip", showlegend=False))
    # çeyrek noktaları (taban, TTM × çarpan) — bugünden sonrası
    if qp:
        qs = [q_ for q_ in qp["slots"] if q_.get("value") and q_["end"] > x0 and q_["fy"] >= path["fy0"]]
        if qs:
            fig.add_trace(go.Scatter(x=[q_["end"] for q_ in qs], y=[q_["value"]["base"] for q_ in qs],
                                     mode="lines+markers", name="Base · quarterly",
                                     line=dict(color=ACCENT, width=1, dash="dot"), marker=dict(size=4),
                                     customdata=[q_["label"] for q_ in qs],
                                     hovertemplate="%{customdata}: %{y:.2f}<extra></extra>"))
    for key, name, c, dash in (("bull", "Bull", "#6EE7B7", "dot"), ("base", "Base", ACCENT, None),
                               ("bear", "Bear", "#F0883E", "dot")):
        ys = [price] + [r["value"][key] for r in rows]
        fig.add_trace(go.Scatter(x=allx, y=ys, mode="lines+markers", name=name,
                                 line=dict(color=c, width=2.2 if key == "base" else 1.3, dash=dash),
                                 marker=dict(size=7 if key == "base" else 5), customdata=labs,
                                 hovertemplate=f"{name} %{{customdata}}: %{{y:.2f}}<extra></extra>"))
    if path.get("cyclical"):
        pr = next((r for r in rows if r["fy"] == path["peak_fy"]), None)
        if pr:
            # Plotly'de tarih + annotation_text birlikte hata verir → x'i epoch milisaniye olarak ver
            # v5.65 (Besitzer: nichts überlappt): Beschriftung im Plot oben rechts an der Linie, mit Hintergrund —
            #   die Legende steht jetzt unter dem Chart
            fig.add_vline(x=pd.Timestamp(pr["end"]).timestamp() * 1000, line=dict(color=WARN, width=1, dash="dot"))
            fig.add_annotation(x=pd.Timestamp(pr["end"]), y=1, yref="paper", yanchor="top", xanchor="left",
                               xshift=4, showarrow=False, text=f"earnings peak {pr['label']}",
                               font=dict(color=WARN, size=10), bgcolor="rgba(10,11,13,.85)")
    # seçili yıl / çeyrek
    if qp and sel_fy in (qp.get("fy_end") or {}):
        fe = pd.Timestamp(qp["fy_end"][sel_fy])
        fig.add_vrect(x0=fe - pd.DateOffset(years=1), x1=fe, fillcolor=rgba(ACCENT, 0.07), line_width=0)
        pt = None
        if sel_q:
            sq = next((q_ for q_ in qp["by_fy"][sel_fy] if q_["q"] == sel_q), None)
            if sq:
                y_ = (sq["value"] or {}).get("base") if not sq.get("past") else sq.get("price")
                if en._ok(y_):
                    pt = (sq["end"], y_, sq["label"])
        else:
            rr = next((r for r in rows if r["fy"] == sel_fy), None)
            if rr:
                pt = (pd.Timestamp(rr["end"]), rr["value"]["base"], rr["label"])
        if pt:
            fig.add_trace(go.Scatter(x=[pt[0]], y=[pt[1]], mode="markers", name=pt[2],
                                     marker=dict(size=14, symbol="diamond-open", color=WARN, line=dict(width=2)),
                                     showlegend=False, hovertemplate=f"{pt[2]}: %{{y:.2f}}<extra></extra>"))
            # v5.65: Label als Kästchen mit Pfeil nach oben versetzt — läuft nicht in Linien / Punkte hinein
            fig.add_annotation(x=pt[0], y=pt[1], text=f"{pt[2]} · {tr(pt[1], 1)}", showarrow=True, arrowhead=0,
                               arrowcolor=WARN, ax=0, ay=-30, font=dict(color=WARN, size=11),
                               bgcolor="rgba(10,11,13,.9)", bordercolor=rgba(WARN, 0.5), borderpad=3)
    fig.add_hline(y=price, line=dict(color=MUT, width=1, dash="dash"))
    fig.add_annotation(x=0, xref="paper", y=price, yanchor="bottom", xanchor="left", showarrow=False,
                       text=f"today {tr(price)}", font=dict(color=MUT, size=10), bgcolor="rgba(10,11,13,.8)")
    # v5.65 (Besitzer): Legende unter dem Chart, damit sie nicht mit „earnings peak“ / Titeln kollidiert
    fig = _layout(fig, height + 40, legend=True, margin=dict(l=4, r=10, t=14, b=66))
    # nach _layout! v5.66: etwas tiefer, damit die Legende die Jahreszahlen der x-Achse nicht berührt
    fig.update_layout(legend=dict(orientation="h", y=-0.17, yanchor="top", x=0, font=dict(size=11)))
    return fig


Q_COL = {"reported": "#8D96A5", "analyst": None, "model": None}


def quarter_bar_fig(qp, sel_fy, sel_q, height=230):
    """Seçili yıl + önceki yıl çeyrek EPS'leri; kaynak rengi, tahminlerde kötümser–iyimser aralığı, QoQ etiketi."""
    xs = [q_ for fy in (sel_fy - 1, sel_fy) for q_ in qp["by_fy"].get(fy, [])]
    fig = go.Figure()
    for src, name, colr in (("reported", "Reported", "#8D96A5"), ("analyst", "Analyst estimate", ACCENT),
                            ("model", "Model estimate", rgba(ACCENT, 0.38))):
        pts = [q_ for q_ in xs if q_["src"] == src]
        if not pts:
            continue
        base = [q_["eps"]["base"] for q_ in pts]
        err = dict(type="data", symmetric=False, color=MUT, thickness=1, width=3,
                   array=[max(0.0, q_["eps"]["bull"] - q_["eps"]["base"]) for q_ in pts],
                   arrayminus=[max(0.0, q_["eps"]["base"] - q_["eps"]["bear"]) for q_ in pts]) \
            if src != "reported" else None
        fig.add_trace(go.Bar(
            x=[f"{q_['fy'] % 100:02d} Q{q_['q']}" for q_ in pts], y=base, name=name,
            marker=dict(color=colr, line=dict(color=[WARN if (q_["fy"] == sel_fy and q_["q"] == sel_q)
                                                     else "rgba(0,0,0,0)" for q_ in pts], width=2)),
            error_y=err,
            text=[("" if q_.get("qoq") is None else pct(q_["qoq"], 0)) for q_ in pts], textposition="outside",
            textfont=dict(size=10), cliponaxis=False,
            hovertemplate="FY%{x}: %{y:.2f}<extra>" + name + "</extra>"))
    fig.update_layout(barmode="overlay", uniformtext=dict(minsize=9, mode="hide"))
    fig.update_xaxes(categoryorder="array", categoryarray=[f"{q_['fy'] % 100:02d} Q{q_['q']}" for q_ in xs])
    # v5.65 (Besitzer: keine überlappenden Zahlen): Platz über / unter den Balken für die QoQ-Beschriftung und die
    #   Fehlerbalken, Legende unter dem Chart (vorher oben über den Beschriftungen)
    tops = [max(q_["eps"]["base"], q_["eps"].get("bull", q_["eps"]["base"])) for q_ in xs if en._ok(q_["eps"]["base"])]
    lows = [min(q_["eps"]["base"], q_["eps"].get("bear", q_["eps"]["base"])) for q_ in xs if en._ok(q_["eps"]["base"])]
    if tops:
        hi_, lo_ = max(tops + [0.0]), min(lows + [0.0])
        pad_ = (hi_ - lo_) * 0.22 or 0.1
        fig.update_yaxes(range=[lo_ - (pad_ if lo_ < 0 else 0), hi_ + pad_])
    fig = _layout(fig, height + 34, legend=True, margin=dict(l=4, r=8, t=10, b=58))
    fig.update_layout(legend=dict(orientation="h", y=-0.22, yanchor="top", x=0, font=dict(size=10)))
    return fig


def _src_badge(q_):
    s_ = q_["src"]
    if s_ == "reported":
        return ('<span class="badge" style="color:#C4CAD4;background:#8D96A51F">reported'
                + (" · GAAP" if q_.get("gaap") else "") + '</span>')
    if s_ == "analyst":
        n_ = q_.get("n")
        return (f'<span class="badge" style="color:#9DB8FF;background:#5B8CFF1F">analyst'
                f'{" · " + str(n_) if n_ else ""}</span>')
    return '<span class="badge" style="color:#A3ABB8;background:#6B73831A">model</span>'


def render_quarters(b, path, qp, sym, dec, sel_fy, sel_q):
    """Çeyrek çeyrek: seçili mali yılın 4 çeyreği — raporlanan / analist / model, QoQ, YoY, TTM, değer."""
    fys = qp["fy_list"]
    rows = qp["by_fy"][sel_fy]
    fe = pd.Timestamp(qp["fy_end"][sel_fy])
    yr = next((r for r in path["rows"] if r["fy"] == sel_fy), None)
    # v5.65 (Besitzer: keine überlappenden Texte / Zahlen): Tabelle in voller Breite (auf dem iPad waagerecht
    #   scrollbar statt gequetscht), Chart und Erklärung darunter — vorher zwei enge Spalten nebeneinander
    c1, c2 = st.container(), st.container()
    with c1:
        trs = ""
        for q_ in rows:
            on = sel_q == q_["q"]
            e = q_["eps"]
            rng_ = ("" if q_["src"] == "reported" else
                    f'<div class="muted" style="font-size:10.5px">{tr(e["bear"], 2)} – {tr(e["bull"], 2)}</div>')
            val = q_.get("price") if q_.get("past") else (q_.get("value") or {}).get("base")
            vlab = "price" if q_.get("past") else "value"
            rev = q_.get("rev")
            trs += (f'<tr class="{"qsel" if on else ""}"><td><b>Q{q_["q"]}</b><div class="muted" '
                    f'style="font-size:10.5px">{q_["end"].strftime("%b %Y")}</div></td>'
                    f'<td><b>{tr(e["base"], 2)}</b>{rng_}</td>'
                    f'<td style="color:{col(q_["qoq"]) if q_.get("qoq") is not None else MUT}">'
                    f'{pct(q_["qoq"], 1) if q_.get("qoq") is not None else "—"}</td>'
                    f'<td style="color:{col(q_["yoy"]) if q_.get("yoy") is not None else MUT}">'
                    f'{pct(q_["yoy"], 1) if q_.get("yoy") is not None else "—"}</td>'
                    f'<td>{big(rev) if en._ok(rev) else "—"}</td>'
                    f'<td>{tr(q_["ttm"]["base"], 2) if q_.get("ttm") else "—"}</td>'
                    f'<td title="{vlab}">{tr(val, dec) if en._ok(val) else "—"}'
                    f'{"<span class=muted style=font-size:10px> px</span>" if q_.get("past") and en._ok(val) else ""}</td>'
                    f'<td>{_src_badge(q_)}</td></tr>')
        tot = sum(q_["eps"]["base"] for q_ in rows)
        fy_eps = yr["eps"]["base"] if yr else (path["eps_last"] if sel_fy == path["fy0"] - 1 else None)
        trs += (f'<tr class="qtot"><td><b>FY{sel_fy}</b></td><td><b>{tr(tot, 2)}</b></td>'
                f'<td></td><td style="color:{col(yr["eps_yoy"]) if yr and yr.get("eps_yoy") is not None else MUT}">'
                f'{pct(yr["eps_yoy"], 1) if yr and yr.get("eps_yoy") is not None else ""}</td><td></td>'
                f'<td>{tr(fy_eps, 2) if en._ok(fy_eps) else ""}</td>'
                f'<td>{tr(yr["value"]["base"], dec) if yr else ""}</td><td class="muted small">'
                f'{"Σ Q1–Q4 = FY" if yr else "reported year"}</td></tr>')
        H(f'<div style="overflow-x:auto;-webkit-overflow-scrolling:touch"><table class="ptab qtab" '
          f'style="min-width:660px;white-space:nowrap"><thead><tr><th>Quarter</th><th>EPS</th><th>QoQ</th><th>YoY</th>'
          f'<th>Revenue</th><th>TTM EPS</th><th>Value</th><th>Source</th></tr></thead><tbody>{trs}</tbody></table></div>')
        H(f'<div class="muted small" style="margin-top:6px">Fiscal year FY{sel_fy} ends {fe.strftime("%b %d, %Y")}. '
          f'QoQ = vs the previous quarter, YoY = vs the same quarter a year earlier. Value = TTM EPS (last four '
          f'quarters) × the multiple at that date — Q4 equals the fiscal-year value. Past quarters show the actual '
          f'share price ("px") instead.</div>')
    with c2:
        plot(quarter_bar_fig(qp, sel_fy, sel_q), key="v_qbars")
        q_ = next((x for x in rows if x["q"] == sel_q), None) if sel_q else None
        if q_ is None:
            srcs = [x["src"] for x in rows]
            parts = []
            for k_, nm in (("reported", "reported"), ("analyst", "analyst estimates"), ("model", "model estimates")):
                qs_ = [f"Q{x['q']}" for x in rows if x["src"] == k_]
                if qs_:
                    parts.append(f'{", ".join(qs_)}: {nm}')
            src_fy = (yr["src"] if yr else "reported")
            fy_txt = {"analyst": "analyst consensus for the full year", "model": "the model (YoY growth / cycle)",
                      "held": "the model — held at least at the prior year so the cycle peaks as you set it",
                      "post-peak": "the post-peak path (replaces the analyst estimate)",
                      "reported": "the reported year"}.get(src_fy, src_fy)
            H(f'<div class="gtext"><b>FY{sel_fy}</b> · {"; ".join(parts)}. The full-year EPS comes from '
              f'{esc(fy_txt)}; quarters that are not reported or covered by analysts are that total minus the known '
              f'quarters, split like the same quarters a year earlier (equal YoY growth for each).'
              + ('' if "model" not in srcs else ' <span class="muted">Pick a quarter for its details.</span>')
              + '</div>')
        else:
            e = q_["eps"]
            if q_["src"] == "reported":
                bits = [f'Reported EPS <b>{tr(e["base"], 2)}</b>']
                if en._ok(q_.get("est_then")):
                    bits.append(f'vs consensus {tr(q_["est_then"], 2)}')
                if en._ok(q_.get("surprise")):
                    bits.append(f'surprise <span style="color:{col(q_["surprise"])}">{pct(q_["surprise"], 1)}</span>')
                if en._ok(q_.get("rev")):
                    bits.append(f'revenue {big(q_["rev"])}')
                txt = " · ".join(bits) + (" (GAAP — adjusted EPS not available)" if q_.get("gaap") else "") + "."
            elif q_["src"] == "analyst":
                nd = qp.get("next_date")
                txt = (f'<b>Not reported yet — expectation.</b> Analyst consensus {tr(e["base"], 2)}'
                       f'{" from " + str(q_["n"]) + " analysts" if q_.get("n") else ""} (range {tr(e["bear"], 2)} – '
                       f'{tr(e["bull"], 2)})' + (f', revenue estimate {big(q_["rev"])}' if en._ok(q_.get("rev")) else "")
                       + (f'. Next report around {esc(nd)}' if nd else "") + '.')
            else:
                fy_e = yr["eps"]["base"] if yr else None
                sc_ = q_.get("scale")
                txt = (f'<b>Not reported yet — model expectation.</b> Analysts publish quarterly estimates only '
                       f'for the next two quarters. This one is derived from the FY{sel_fy} EPS '
                       f'({tr(fy_e, 2) if en._ok(fy_e) else "—"}, {esc((yr or {}).get("src", "model"))}) minus the '
                       f'reported / estimated quarters, split like the same quarter a year earlier'
                       + (f' (YoY {pct(sc_, 1)})' if sc_ is not None else "") +
                       f'. Bear – bull {tr(e["bear"], 2)} – {tr(e["bull"], 2)}.')
            val = q_.get("price") if q_.get("past") else (q_.get("value") or {}).get("base")
            up = (val / b["d"]["last"] - 1) * 100 if en._ok(val) and not q_.get("past") else None
            tiles = [("EPS", tr(e["base"], 2), TXT), ("QoQ", pct(q_["qoq"], 1) if q_.get("qoq") is not None else "—",
                                                       col(q_["qoq"]) if q_.get("qoq") is not None else MUT),
                     ("YoY", pct(q_["yoy"], 1) if q_.get("yoy") is not None else "—",
                      col(q_["yoy"]) if q_.get("yoy") is not None else MUT),
                     ("TTM EPS", tr(q_["ttm"]["base"], 2) if q_.get("ttm") else "—", TXT),
                     ("Price" if q_.get("past") else "Value", tr(val, dec) if en._ok(val) else "—", TXT),
                     ("vs today", pct(up) if up is not None else "—", col(up) if up is not None else MUT)]
            H(f'<div class="qtiles">' + "".join(f'<div class="tile"><span class="k">{k}</span>'
                                                 f'<span class="v" style="font-size:15px;color:{c_}">{v}</span></div>'
                                                 for k, v, c_ in tiles) + '</div>'
              f'<div class="gtext" style="margin-top:8px"><b>{q_["label"]}</b> (ends {q_["end"].strftime("%b %d, %Y")}) · '
              f'{txt}</div>')


def _cell(v, med, dec=1, lower_better=True, suffix="", mark="", why=""):
    """Medyana göre renklenen hücre (yazı + hafif zemin; ±%8 içi nötr). v5.10: negatif / sıfır medyanda mutlak fark;
    mark: '*' = Pulse hesapladı (Yahoo alanı eksik), '≈' = eğilimden tahmin (analist tahmini yok), '†' = yedek
    kaynak (v5.28). why: değer anlamsızsa nedeni ('loss', 'neg. growth' …) çizgi yerine küçük yazıyla."""
    if not en._ok(v):
        # v5.47 (Besitzer): ohne Grund (loss, neg. EBITDA …) bleibt die Zelle leer statt „n/a“
        why = "" if str(why).strip().lower() in ("n/a", "na", "—", "-", "none") else why     # v5.50
        return (f'<td style="color:{MUT};font-size:10.5px;white-space:nowrap" title="not meaningful / not reported">'
                f'{esc(why)}</td>')
    c, bg = TXT, "transparent"
    if en._ok(med):
        rel = (v / med - 1) if (med > 0 and v > 0) else (v - med) / max(abs(med), 1.0)
        good = (rel < -0.08) if lower_better else (rel > 0.08)
        bad = (rel > 0.08) if lower_better else (rel < -0.08)
        if good:
            c, bg = UP, UP_BG
        elif bad:
            c, bg = DOWN, DOWN_BG
    mk = f'<span style="color:{MUT};font-size:10px;margin-left:2px">{mark}</span>' if mark else ""
    return f'<td style="color:{c};background:{bg}">{tr(v, dec)}{suffix}{mk}</td>'


def _nm(v, k):
    """v5.28: boş çarpanın nedeni (md._val_alt)."""
    return ((v or {}).get("nm") or {}).get(k, "")


def _vmark(v, k):
    """Çarpan satırındaki alan için işaret: tahmin '≈', hesaplanan '*', Yahoo boş ''."""
    if k in (v.get("est") or []):
        return "≈"
    if k in (v.get("calc") or []):
        return "*"
    if k in (v.get("alt") or []):
        return "†"
    return ""


def render_value():
    H('<div class="page-title">Valuation</div><div class="muted" style="margin-bottom:10px">'
      'Financials, multiples, fair value for the coming years, peer comparison, cyclicality and balance-sheet consistency'
      '</div>')
    sym = ACTIVE
    chips = "".join(f'<a class="crit" target="_self" style="text-decoration:none;'
                    f'{"color:#ECEEF1;border-color:" + ACCENT if t == sym else ""}" '
                    f'href="{link(sym=t)}">{esc(t)}</a>' for t in ss.watchlist[:14])
    H(f'<div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:12px">'
      f'<span class="muted small">Your watchlist:</span>{chips}'
      f'<span class="muted small">· use the search above for any other symbol</span></div>')
    ovr = tuple((ss.get("peer_ovr") or {}).get(sym) or ())
    b = value_bundle(sym, md.tr_date_label(pd.Timestamp.now(tz=md.TZ)) + sym, ovr)
    if not b:
        H(f'<div class="muted">Could not load data for {esc(sym)}.</div>')
        return
    d, f, r = b["d"], b["f"], b["r"]
    render_value_head(b, sym)
    try:      # v5.59: Pulse AI — Kopf der Bewertung (Name, Kurs, Modelltyp, Wert-Note)
        g_ = b.get("grade") or {}
        _vt = en.VTYPES.get((b.get("cls") or {}).get("type"), "")
        _sect = " · ".join(x for x in [d.get("sector"), d.get("industry")] if x)
        _vg = (f'; value grade {g_["letter"]} = {g_["action"]}, {tr(g_["score"], 0)}/100 (A cheap … Z expensive); '
               f'groups: ' + ", ".join(f'{x_["name"]} {tr(x_["score"], 0)}' for x_ in g_.get("groups") or [])) if g_ else ""
        ai_note("val", f'Valuation of {d.get("name") or sym} ({sym}): price {tr(d.get("last"))} '
                       f'{d.get("currency") or ""}, {_sect}; valuation model: {_vt}' + _vg)
    except Exception:
        pass
    ai_explain(f"Explain the valuation of {sym} on this page in simple words: the value grade, the fair value and "
               f"what the main numbers mean.", "aix_val", "Explain this valuation")
    if d.get("src") == "mock":        # v4.0: örnek verilerle değerleme yapılmaz
        st.error("Live company data is not reachable right now (the data source did not answer). The valuation is "
                 "paused, because it is only calculated from real, current company figures — sample data is never "
                 "used here. Please try again in a few minutes.")
        return
    earnings_card(sym, d, d.get("currency") or "USD")
    if not f:
        st.warning("No financial statements came back for this symbol (ETFs, indices and FX pairs don't publish "
                   "statements; for stocks the source may be temporarily empty). "
                   "The sections below are limited to price data.")
    if f:
        render_value_fundamentals(b)
        render_value_model(b, sym)
    render_value_peers(b, sym)
    render_value_cycle(b)
    if f:
        render_value_quality(b)


_BRAND = {"NVDA": "#76B900", "AAPL": "#C7CCD1", "MSFT": "#00A4EF", "GOOGL": "#4285F4", "GOOG": "#4285F4",
          "AMZN": "#FF9900", "META": "#0A84FF", "TSLA": "#E8383D", "NFLX": "#E50914", "AMD": "#ED1C24",
          "INTC": "#2B8EF0", "ORCL": "#F44B3C", "CRM": "#00A1E0", "ADBE": "#FF3B30", "AVGO": "#E0243D",
          "QCOM": "#4A6CF7", "MU": "#2F7BD9", "TSM": "#E94B4B", "ASML": "#3AA0FF", "PLTR": "#B7BCC4",
          "JPM": "#6FA3D9", "BAC": "#E31837", "V": "#5B7CFA", "MA": "#F79E1B", "PYPL": "#3B9BEA", "SOFI": "#2FB6F2",
          "DIS": "#4F7BFF", "KO": "#F40009", "PEP": "#3D7FD9", "WMT": "#2E8BEA", "COST": "#E31837", "NKE": "#F2F2F2",
          "SBUX": "#2EA36B", "MCD": "#FFC72C", "UBER": "#E8E8E8", "SHOP": "#95BF47", "COIN": "#3B7BFF",
          "IREN": "#4FA3FF", "SMCI": "#52B7F2", "ARM": "#2EA8E0", "SNOW": "#29B5E8", "NOW": "#62D84E", "XOM": "#ED1B2D",
          "CVX": "#3B82C4", "JNJ": "#E8452C", "PFE": "#3E7BFA", "LLY": "#E4312B", "UNH": "#3FA2E0", "BRK.B": "#C9A24A",
          "MSTR": "#F7931A", "CRWV": "#6E7BFF", "NBIS": "#D6F35A", "HOOD": "#CCFF00", "RKLB": "#E8E8E8"}
# v5.57: Name, wenn die Datenquelle nur das Kürzel liefert
_NAME_FIX = {"MSTR": "Strategy", "CRWV": "CoreWeave", "NBIS": "Nebius", "IREN": "IREN", "HOOD": "Robinhood",
             "RKLB": "Rocket Lab", "SOFI": "SoFi"}


def _vwave_svg():
    """Ruhig laufende Kurslinie am unteren Rand der Namensbühne: zwei gleiche Perioden nebeneinander, CSS schiebt um
    50 % — nahtlos, nur transform."""
    pts = []
    for x in range(0, 801, 8):
        y = 34 - 11 * math.sin(2 * math.pi * x / 400) - 6 * math.sin(2 * math.pi * x * 3 / 400 + 1.1) \
            - 3 * math.sin(2 * math.pi * x * 7 / 400 + .4)
        pts.append(f"{x},{y:.1f}")
    line = "M" + " L".join(pts)
    return ('<svg class="vwave" viewBox="0 0 800 64" preserveAspectRatio="none" aria-hidden="true">'
            '<defs><linearGradient id="vwg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="currentColor" '
            'stop-opacity=".28"/><stop offset="1" stop-color="currentColor" stop-opacity="0"/></linearGradient></defs>'
            f'<path d="{line} L800,64 L0,64 Z" fill="url(#vwg)"/>'
            f'<path d="{line}" fill="none" stroke="currentColor" stroke-width="1.6" vector-effect="non-scaling-stroke"/>'
            '</svg>')


_VWAVE = _vwave_svg()


def _vname_html(nm):
    """Firmenname als Wörter / Buchstaben-Spans (.vw / .vc mit --i) für die Animation; Leerzeichen bleiben Umbruchstellen."""
    out, i = [], 0
    for w in str(nm or "").split():
        cs = ""
        for ch in w:
            cs += f'<span class="vc" style="--i:{i}">{esc(ch)}</span>'
            i += 1
        out.append(f'<span class="vw">{cs}</span>')
    return " ".join(out)


def _brand_color(sym):
    """Unternehmensfarbe für den Namen in der Valuation-Kopfkarte: bekannte Markenfarbe, sonst eine feste Farbe aus dem
    Kürzel (wie das Logo-Abzeichen). Dunkle Farben werden aufgehellt, damit sie auf Schwarz leuchten."""
    import colorsys
    t = str(sym or "?").upper()
    c = _BRAND.get(t) or _BRAND.get(t.split(".")[0])
    if c:
        r, g, b_ = (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
        h, lig, s = colorsys.rgb_to_hls(r, g, b_)
        lig = max(lig, 0.58)
    else:
        h, lig, s = (sum(ord(ch) for ch in t) % 360) / 360.0, 0.66, 0.62
    r, g, b_ = colorsys.hls_to_rgb(h, lig, s)
    return "#%02X%02X%02X" % (int(r * 255), int(g * 255), int(b_ * 255))


def _full_name(name, sym):
    """„NVIDIA Corporation“ → „NVIDIA“ (Rechtsform / Klassenzusatz weg), sonst der Name unverändert."""
    n = str(name or "").strip()
    for _ in range(3):
        n2 = re.sub(r"[,\s]+(Inc\.?|Incorporated|Corporation|Corp\.?|Company|Co\.?|Ltd\.?|Limited|PLC|N\.V\.|S\.A\.|AG|SE"
                    r"|Holdings?|Class [A-C]|Common Stock|Ordinary Shares)\s*$", "", n, flags=re.I)
        if n2 == n:
            break
        n = n2.strip(" ,.")
    return n or str(name or sym or "")


def render_value_head(b, sym):
    d, g = b["d"], b["grade"]
    d = md.live_detail(sym, d)       # v5.27: Markets başlığıyla aynı tek canlı kurs
    cur = d.get("currency") or "USD"
    dec = pdec(sym, d["last"])
    with st.container(border=True, key="vhead"):
        c1, c2 = st.columns([1.5, 2.2], gap="medium")
        with c1:
            H(f'<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap">{avatar(sym, 32)}'
              f'<span class="panel-title">{esc(d["name"])}</span><span class="chip mono">{esc(sym)}</span>'
              f'{src_chip(b["stm_src"])}</div>'
              f'<div style="display:flex;align-items:baseline;gap:11px;margin-top:6px">'
              f'<span class="mono" style="font-size:28px;font-weight:600">{tr(d["last"], dec)}</span>'
              f'<span class="mono" style="color:{col(d["change_abs"])};font-weight:600;font-size:13px">'
              f'{pct(d["change_pct"])}</span><span class="muted">{esc(cur)}</span></div>'
              + f'<div class="muted small" style="margin-top:4px">'
              f'{esc(" · ".join(x for x in [d.get("sector"), d.get("industry")] if x))}</div>')
            if g:
                c = grade_color(g["score"])
                H(f'<div class="grade" style="margin-top:12px"><div class="gletter" '
                  f'style="color:{c};background:{c}1F;border:1px solid {c}55">{g["letter"]}</div>'
                  f'<div style="min-width:0"><div class="gact" style="color:{GRADE_TONE.get(g["tone"], NEU)}">'
                  f'{esc(g["action"])}</div><div class="gsc">Value grade {tr(g["score"], 0)} / 100 · '
                  f'A cheap, Z expensive</div></div></div>'
                  f'<div class="gscale"><i style="left:{100 - g["score"]:.1f}%"></i></div>'
                  f'<div class="gax"><span>A · discounted</span><span>M–N · fair</span><span>Z · expensive</span>'
                  f'</div>')
                rows = ""
                for grp in g["groups"]:
                    gc = grade_color(grp["score"])
                    rows += (f'<div class="grow"><span class="gn">{esc(grp["name"])}</span>'
                             f'<span class="gw">{grp["weight"]}%</span><span class="gb">'
                             f'<i style="width:{max(2, grp["score"]):.0f}%;background:{gc}"></i></span>'
                             f'<span class="gv">{tr(grp["score"], 0)}</span></div>')
                H(rows)
                with st.expander("Why this value grade"):
                    for grp in g["groups"]:
                        items = "".join(f"<div>• {esc(x)}</div>" for x in grp["reasons"])
                        if not items:          # v5.49: Gruppe ohne Begründung nicht mit „—“ zeigen
                            continue
                        H(f'<div style="margin-bottom:8px"><div style="font-size:12px;font-weight:700;'
                          f'color:{SOFT}">{esc(grp["name"])} <span class="muted">· '
                          f'{tr(grp["score"], 0)}/100 · {tr(grp["points"], 1)} pts</span></div>'
                          f'<div class="greason">{items}</div></div>')
        with c2:
            an, r = b["an"], b["r"]
            # v5.45 (Besitzer): zuerst Unternehmensdaten (Kennzahlen-Rechnung), dann die Peer-Bewertung desselben
            #   Symbols (Yahoo / SEC); was danach fehlt oder nicht passt, wird ausgeblendet statt „—“ / „n/a“ / „—%“.
            sv = b["vals"].get(sym, {}) or {}
            fin_ = _is_fin(d, sym)

            def _p(*xs):
                return next((float(x) for x in xs if en._ok(x)), None)

            def _p1(x):
                return f'{tr(x, 1)}%'
            raw_ = [("Market cap", _p(d.get("market_cap"), sv.get("market_cap")), lambda x: big(x, cur)),
                    ("P/E", _p(b.get("pe_now"), sv.get("pe")), tr), ("Fwd P/E", _p(d.get("fwd_pe"), sv.get("fwd_pe")), tr),
                    ("EV/EBITDA", None if fin_ else _p(r.get("ev_ebitda"), sv.get("ev_ebitda")), tr),
                    ("PEG", _p(sv.get("peg")), tr), ("EPS (ttm)", _p(d.get("eps")), tr),
                    ("Revenue growth (CAGR)", _p(r.get("rev_cagr")), _p1), ("EPS growth (CAGR)", _p(r.get("eps_cagr")), _p1),
                    ("Net margin", _p(r.get("net_m"), sv.get("net_margin")), _p1),
                    ("Return on equity", _p(r.get("roe"), sv.get("roe")), _p1),
                    ("Free cash flow yield", None if fin_ else _p(r.get("fcf_yield")), _p1),
                    ("Debt / equity", None if fin_ else _p(r.get("debt_equity")), lambda x: tr(x, 2))]
            # v5.49: negative Multiples (Verlust, neg. EBITDA) sagen nichts aus → ausblenden
            tiles = [(k, f(v)) for k, v, f in raw_
                     if v is not None and (k not in ("P/E", "Fwd P/E", "EV/EBITDA", "PEG") or v > 0)]
            aeg = " · ".join(f'{e["label"]} {pct(e["growth"])}' for e in (an.get("fy") or [])[:2]
                             if en._ok(e.get("growth")))
            if aeg:
                tiles.insert(6, ("Analyst EPS growth", aeg))
            # v5.56 (Besitzer): oben der ausgeschriebene Firmenname in Markenfarbe, darunter die Kacheln gleichmäßig bis
            #   unten in die Box (CSS .vright / .vgrid streckt sie auf die Höhe der linken Spalte)
            tgt_ = ""
            if en._ok(an.get("target_mean")):
                up = (an["target_mean"] / d["last"] - 1) * 100
                tgt_ = (f'<div class="planrow"><span class="l">Analyst target'
                        f'{" · " + str(an["n"]) + " analysts" if an.get("n") else ""}</span>'
                        f'<span class="v">{tr(an["target_mean"], dec)} '
                        f'<span style="color:{col(up)}">({pct(up)})</span></span></div>')
            # v5.57 (Besitzer): Name groß auf eigener Bühne (.vhero), Buchstaben einzeln für die GSAP-Animation
            #   (pulse_fx.js); Kacheln darunter am unteren Rand der Box
            nm_ = _full_name(d.get("name"), sym)
            if nm_.upper() == str(sym).upper():
                nm_ = _NAME_FIX.get(str(sym).upper()) or _full_name((md.NAMES.get(sym) or ("",))[0], sym) or nm_
            sub_ = " · ".join(x for x in [d.get("sector"), d.get("industry")] if x)
            H(f'<div class="vright" style="--bc:{_brand_color(sym)}"><div class="vhero">'
              f'<div class="vaur"><i></i><i></i><i></i></div><div class="vdots"></div><div class="vbeam"></div>{_VWAVE}'
              f'<div class="vname" aria-label="{esc(nm_)}">{_vname_html(nm_)}</div>'
              f'<div class="vsub"><b>{esc(sym)}</b>{"<i>" + esc(sub_) + "</i>" if sub_ else ""}</div></div>'
              f'<div class="vgrid">' + "".join(
                  f'<div class="tile"><span class="k">{esc(k)}</span><span class="v">{v}</span></div>'
                  for k, v in tiles) + "</div>" + tgt_ + "</div>")


def _qv(v, kind, dec=2):
    if not en._ok(v):
        return ''                 # v5.49: leere Zelle statt „—“
    if kind == "bn":
        return big(v)
    if kind == "pct":
        return f'{tr(v, 1)}%'
    if kind == "chg":
        return f'<span style="color:{col(v)}">{pct(v, 1)}</span>'
    return tr(v, dec)


# ---------------------------------------------------------------- v4.1 çeyrek sonuçları (çok yıllı grafik)
QM = {"revenue": ("Revenue", ACCENT), "gross": ("Gross profit", "#6EE7B7"),
      "op_income": ("Operating income", WARN), "net_income": ("Net income", VIOLET),
      "ocf": ("Operating cash flow", "#38BDF8"), "fcf": ("Free cash flow", "#F472B6")}
QR = {"None": None, "EPS (diluted)": ("eps", 2, "", "EPS"), "Net margin": ("net_m", 1, "%", "Net margin"),
      "Operating margin": ("op_m", 1, "%", "Operating margin"),
      "Gross margin": ("gross_m", 1, "%", "Gross margin"),
      "Revenue YoY": ("revenue_yoy", 1, "%", "Revenue YoY")}
QSPAN = {"4 years": 4, "6 years": 6, "8 years": 8, "All": 99}


def quarter_rows(fq, n_years=99):
    """Tüm mali yılların çeyrekleri, eskiden yeniye: [(fy, q)] — grafiğin ekseni budur."""
    yrs = sorted(fq)[-int(n_years):]
    return [(fy, q) for fy in yrs for q in fq[fy]["quarters"]]


def quarters_fig(fq, metrics, right, sel_fy=None, n_years=99, height=430):
    """Birden çok mali yılın çeyrekleri yan yana: seçilen kalemler sütun, isteğe bağlı bir seri çizgi olarak.
    Henüz açıklanmamış çeyrekler soluk renkte (beklenti)."""
    xs = quarter_rows(fq, n_years)
    cats = [f"FY{fy % 100:02d} Q{q['q']}" for fy, q in xs]
    exp = [q["src"] != "reported" for _, q in xs]
    fig = go.Figure()
    src_txt = ["reported" if q["src"] == "reported" else "expected (analyst consensus)" if q["src"] == "expected"
               else "not reported yet" for _, q in xs]
    for key in metrics:
        name, c_ = QM[key]
        ys, cd = [], []
        for (fy, q), e in zip(xs, exp):
            v = q.get(key)
            v = abs(v) if (key == "capex" and en._ok(v)) else v
            ys.append(v / 1e9 if en._ok(v) else None)
            cd.append([f"FY{fy} Q{q['q']}", q["end"].strftime("%b %d, %Y"), src_txt[len(cd)],
                       pct(q.get(f"{key}_yoy"), 1) if en._ok(q.get(f"{key}_yoy")) else "—"])
        fig.add_trace(go.Bar(x=cats, y=ys, name=name, customdata=cd,
                             marker=dict(color=[c_ if not e else rgba(c_, 0.33) for e in exp]),
                             hovertemplate="<b>%{customdata[0]}</b> · %{customdata[1]}<br>" + name +
                                           ": %{y:.2f} bn<br>YoY %{customdata[3]} · %{customdata[2]}<extra></extra>"))
    rk = QR.get(right)
    if rk:
        k, dec, suf, nm = rk
        ys = [q.get(k) if en._ok(q.get(k)) else None for _, q in xs]
        if any(v is not None for v in ys):
            fig.add_trace(go.Scatter(x=cats, y=ys, name=nm, yaxis="y2", mode="lines+markers",
                                     line=dict(color=SOFT, width=2, dash="dot"), marker=dict(size=5, color=SOFT),
                                     hovertemplate=nm + ": %{y:." + str(dec) + "f}" + suf + "<extra></extra>"))
            fig.update_layout(yaxis2=dict(overlaying="y", side="right", showgrid=False, ticksuffix=suf,
                                          tickfont=dict(color=MUT, size=10), zeroline=False))
    fig.update_layout(barmode="group", bargap=0.22, bargroupgap=0.06,
                      legend=dict(orientation="h", y=1.1, x=0))
    fig.update_xaxes(type="category", categoryorder="array", categoryarray=cats, tickangle=-45)
    fig.update_yaxes(ticksuffix=" bn", zeroline=True, zerolinecolor=LINE)
    start, prev = 0, None
    for i, (fy, _) in enumerate(xs):                    # mali yıl sınırları + yıl etiketi
        if prev is not None and fy != prev:
            fig.add_vline(x=i - 0.5, line=dict(color=LINE, width=1))
            _fy_tag(fig, prev, start, i - 1, sel_fy)
            start = i
        prev = fy
    if prev is not None:
        _fy_tag(fig, prev, start, len(xs) - 1, sel_fy)
    if sel_fy is not None and any(fy == sel_fy for fy, _ in xs):
        idx = [i for i, (fy, _) in enumerate(xs) if fy == sel_fy]
        fig.add_vrect(x0=idx[0] - 0.5, x1=idx[-1] + 0.5, fillcolor=rgba(ACCENT, 0.07), line_width=0, layer="below")
    if any(exp):
        i0 = exp.index(True)
        fig.add_vline(x=i0 - 0.5, line=dict(color=MUT, width=1, dash="dot"))
    return _layout(fig, height, legend=True, margin=dict(l=4, r=8, t=34, b=4))


def _fy_tag(fig, fy, i0, i1, sel_fy):
    fig.add_annotation(x=(i0 + i1) / 2, y=1.0, yref="paper", showarrow=False, text=f"FY{fy}",
                       font=dict(size=10, color=ACCENT if fy == sel_fy else MUT), yanchor="bottom")


def render_fund_quarters(b, fq, fy_labels, k_y):
    """Fundamentals: tüm mali yılların çeyrek sonuçları tek bir büyük grafikte (tablo altta, açılır)."""
    with st.container(border=True):
        H('<div style="display:flex;justify-content:space-between;align-items:baseline;gap:10px;flex-wrap:wrap">'
          '<span class="panel-title">Quarterly Results</span><span class="muted small">every fiscal year side by '
          'side · click a bar to open that year\'s table · faded bars are not reported yet</span></div>')
        if not fq:
            H('<div class="muted">No quarterly statements available for this symbol.</div>')
            return
        if not any(q["src"] in ("reported", "expected") for y in fq.values() for q in y["quarters"]):
            H('<div class="muted" style="margin:8px 0">No quarterly figures for this company. Yahoo Finance only '
              'keeps the last ~5 quarters; older years come from SEC filings, which this company does not provide '
              'in machine-readable form.</div>')
            return
        sym = b["d"].get("ticker") or ACTIVE
        k_m, k_r, k_s = f"qm_{sym}", f"qr_{sym}", f"qs_{sym}"
        avail = [k for k in QM if any(en._ok(q.get(k)) for y in fq.values() for q in y["quarters"])]
        if k_m not in ss or not set(ss[k_m]) & set(avail):
            ss[k_m] = [k for k in ("revenue", "net_income") if k in avail] or avail[:1]
        c1, c2, c3 = st.columns([2.3, 1.1, 1], gap="small")
        with c1:
            mets = st.multiselect("Columns", avail, key=k_m, format_func=lambda k: QM[k][0],
                                  label_visibility="collapsed", placeholder="Pick what the bars show")
        with c2:
            right = st.selectbox("Line (right axis)", list(QR), key=k_r, label_visibility="collapsed")
        with c3:
            span = st.selectbox("Years", list(QSPAN), key=k_s, index=1, label_visibility="collapsed")
        sel = {v: k for k, v in fy_labels.items()}.get(ss.get(k_y), max(fq))
        ck = f"v_fqall_{sym}"
        x = picked_x(ss.get(ck), ck) if _HAS_SELECT else None
        if x and x.startswith("FY"):
            yy = 2000 + int(x[2:4])
            if yy in fy_labels:
                ss[k_y] = fy_labels[yy]
                sel = yy
        nq = len(quarter_rows(fq, QSPAN[span]))
        plot(quarters_fig(fq, mets or avail[:1], right, sel, QSPAN[span],
                          height=max(380, min(560, 300 + nq * 6))), key=ck, select=True)
        y = fq.get(sel) or fq[max(fq)]
        notes = [f'{nq} quarters shown']
        if y.get("src"):
            notes.append(f'source: {y["src"]}')
        if any(q.get("derived") for yv in fq.values() for q in yv["quarters"]):
            notes.append("Δ = derived (Q4 = full year minus Q1–Q3; cash flows from year-to-date figures)")
        notes.append("faded = analyst consensus for quarters not reported yet")
        H(f'<div class="muted small" style="margin-top:2px">{esc(" · ".join(notes))}</div>')
        rq = [q for yv in fq.values() for q in yv["quarters"] if q["src"] == "reported" and en._ok(q.get("revenue"))]
        if len(rq) >= 2:
            best = max(rq, key=lambda q: q["revenue"])
            last = max(rq, key=lambda q: q["end"])
            g = last.get("revenue_yoy")
            H(f'<div class="gtext">Strongest quarter by revenue so far: <b>Q{best["q"]} '
              f'{best["end"].strftime("%Y")}</b> ({big(best["revenue"])})'
              + (f'; the latest reported quarter grew <b>{pct(g, 1)}</b> year over year' if en._ok(g) else "")
              + '.</div>')
        with st.expander(f"Table — FY{sel} quarter by quarter"):
            _quarter_table(b, fq, fy_labels, k_y, sel)


def _quarter_table(b, fq, fy_labels, k_y, sel):
    """Seçili mali yılın ayrıntı tablosu (grafikte bir yıla tıklayınca ya da buradan seçilince)."""
    labs = list(fy_labels.values())
    seg("Fiscal year", labs, k_y, ss.get(k_y) or labs[-1])
    sel = {v: k for k, v in fy_labels.items()}.get(ss.get(k_y), sel)
    y = fq.get(sel)
    if not y:
        return
    qs = y["quarters"]
    if not any(q["src"] in ("reported", "expected") for q in qs):
        H(f'<div class="muted" style="margin:8px 0">No quarterly figures for FY{sel}.</div>')
        return
    fa = b["f"]
    fyi = fa["years"].index(sel) if sel in fa["years"] else None

    def annual(k):
        return fa[k][fyi] if fyi is not None and k in fa else None
    head = "".join(
        f'<th>Q{q["q"]}<div class="muted" style="font-size:10.5px;font-weight:400">{q["end"].strftime("%b %Y")}'
        f'{" · expected" if q["src"] == "expected" else " · no estimate" if q["src"] == "no estimate" else ""}'
        f'</div></th>' for q in qs) + f'<th>FY{sel}</th>'
    rows_def = [("Revenue", "revenue", "bn", "revenue"), ("  QoQ", "revenue_qoq", "chg", None),
                ("  YoY", "revenue_yoy", "chg", None), ("Gross profit", "gross", "bn", "gross"),
                ("  Gross margin", "gross_m", "pct", "gross_m"), ("Operating income", "op_income", "bn", "op_income"),
                ("  Operating margin", "op_m", "pct", "op_m"), ("Net income", "net_income", "bn", "net_income"),
                ("  Net margin", "net_m", "pct", "net_m"), ("EPS (diluted)", "eps", "eps", "eps"),
                ("  EPS YoY", "eps_yoy", "chg", None), ("Operating cash flow", "ocf", "bn", "ocf"),
                ("Capex", "capex", "bn", "capex"), ("Free cash flow", "fcf", "bn", "fcf")]
    body = ""
    for lab, k, kind, ak in rows_def:
        if not any(en._ok(q.get(k)) for q in qs) and not (ak and en._ok(annual(ak))):
            continue
        sub = lab.startswith("  ")
        cells = ""
        for q in qs:
            v = q.get(k)
            if k == "capex" and en._ok(v):
                v = abs(v)
            txt = _qv(v, kind)
            if q["src"] == "expected" and k == "eps" and q.get("eps_range") and en._ok(v):
                lo, hi = q["eps_range"]
                txt += (f'<div class="muted" style="font-size:10px">{tr(lo, 2)} – {tr(hi, 2)}'
                        f'{" · " + str(q["n"]) + " analysts" if q.get("n") else ""}</div>')
            der = " title=\"derived: full year minus the first three quarters (or year-to-date difference)\"" \
                if k in q.get("derived", []) else ""
            cls = "qexp" if q["src"] == "expected" else ""
            cells += f'<td class="{cls}"{der}>{txt}{"<sup class=muted>Δ</sup>" if der else ""}</td>'
        av = annual(ak) if ak else None
        if ak == "capex" and en._ok(av):
            av = abs(av)
        cells += f'<td class="fytot">{_qv(av, kind) if ak else ""}</td>'
        body += (f'<tr class="{"qsub" if sub else ""}"><td>{esc(lab.strip())}</td>{cells}</tr>')
    H(f'<div style="overflow-x:auto"><table class="ptab qfin"><thead><tr><th></th>{head}</tr></thead>'
      f'<tbody>{body}</tbody></table></div>'
      f'<div class="muted small" style="margin-top:6px">QoQ vs the previous quarter, YoY vs the same quarter a '
      f'year earlier · expected = analyst consensus for quarters not reported yet</div>')


def render_analyst_panel(sym, b):
    """Analist notları, hedef fiyatlar, tahminler, revizyonlar ve son not değişiklikleri."""
    try:
        ad = md.get_analyst_detail(sym)
    except Exception:
        ad = {"src": "none"}
    price = b["d"]["last"]
    if ad.get("src") != "real":       # v5.44 (Besitzer): ohne Daten wird das Panel ganz ausgeblendet
        return
    with st.container(border=True):
        H('<div style="display:flex;justify-content:space-between;align-items:baseline;gap:10px;flex-wrap:wrap">'
          '<span class="panel-title">Analyst Ratings & Expectations</span><span class="muted small">consensus of '
          'the analysts covering the stock · Yahoo Finance</span></div>')
        # v5.29: Redesign — gleiche Daten, neu angeordnet: Karten im Glas-Look (Konsens-Tacho + Verteilung,
        # Kursziele, letzte Rating-Änderungen · darunter Erwartungen und Schätzungsrevisionen)
        H(_an_cards(ad, price))


# v5.29 — Analyst Ratings & Expectations im Karten-Design (TradingView-Look, dunkles Glas)
_AN_PARTS = (("Strong Buy", "strongBuy", "#16A34A", "#4ADE80"), ("Buy", "buy", "#10B981", "#6EE7B7"),
             ("Hold", "hold", "#D97706", "#FBBF24"), ("Sell", "sell", "#DC2626", "#FCA5A5"),
             ("Strong Sell", "strongSell", "#991B1B", "#F87171"))
_AN_ACT = {"up": ("Upgrade", UP, UP_BG), "down": ("Downgrade", DOWN, DOWN_BG), "init": ("Initiated", ACCENT, ACC_BG),
           "main": ("Maintained", SOFT, NEU_BG), "reit": ("Reiterated", SOFT, NEU_BG)}


def _an_rating(v):
    """Konsens-Skala 1 (strong buy) … 5 (strong sell) → (Text, Farbe)."""
    for lim, nm, c in ((1.5, "Strong Buy", "#4ADE80"), (2.5, "Buy", UP), (3.5, "Hold", WARN), (4.5, "Sell", DOWN)):
        if v <= lim:
            return nm, c
    return "Strong Sell", "#F87171"


def _an_gauge(v):
    """Halbkreis-Tacho (links Strong Sell … rechts Strong Buy) mit Nadel bei v (1–5)."""
    import math
    cx, cy, r = 110, 104, 84

    def pt(a, rr):
        return cx + rr * math.cos(math.radians(a)), cy - rr * math.sin(math.radians(a))
    segs = ""
    cols = ("#991B1B", "#DC2626", "#D97706", "#10B981", "#16A34A")
    for i, c in enumerate(cols):
        a1, a2 = 180 - i * 36 - 1.5, 180 - (i + 1) * 36 + 1.5
        (x1, y1), (x2, y2) = pt(a1, r), pt(a2, r)
        segs += (f'<path d="M{x1:.1f},{y1:.1f} A{r},{r} 0 0 1 {x2:.1f},{y2:.1f}" stroke="{c}" stroke-width="13" '
                 f'fill="none" stroke-linecap="round" opacity=".92"/>')
    ang = 180 - (5 - max(1.0, min(5.0, v))) / 4 * 180
    nx, ny = pt(ang, r - 22)
    return (f'<svg class="an-gauge" viewBox="0 0 220 122" aria-hidden="true">{segs}'
            f'<line x1="{cx}" y1="{cy}" x2="{nx:.1f}" y2="{ny:.1f}" stroke="#ECEEF1" stroke-width="3.2" '
            f'stroke-linecap="round"/><circle cx="{cx}" cy="{cy}" r="6.5" fill="#ECEEF1"/>'
            f'<circle cx="{cx}" cy="{cy}" r="2.6" fill="#0A0B0D"/>'
            f'<text x="16" y="120" class="an-gl">Strong sell</text><text x="204" y="120" class="an-gl" '
            f'text-anchor="end">Strong buy</text></svg>')


def _an_chip(v, dec=1, suf="%"):
    if not en._ok(v):
        return '<span class="an-chip" style="color:#8D96A5">n/a</span>'
    c, bg = (UP, UP_BG) if v > 0 else (DOWN, DOWN_BG) if v < 0 else (SOFT, NEU_BG)
    return f'<span class="an-chip" style="color:{c};background:{bg}">{v:+.{dec}f}{suf}</span>'


def _an_cards(ad, price):
    """Gleiche Daten wie bisher (Verteilung + 3-Monats-Änderung, Konsens, Kursziele, Erwartungen, Revisionen,
    Rating-Änderungen), neu angeordnet in Karten. Nichts wird geschätzt; fehlende Teile lassen ihre Karte weg."""
    dec = 2
    cards_top, cards_bot = [], []
    # ---- Karte 1: Konsens (Tacho + Verteilung)
    dist = ad.get("dist") or {}
    tot = sum(dist.values()) if dist else 0
    if tot:
        d3 = ad.get("dist_3m") or {}
        rm = ad.get("rec_mean")
        v = rm if en._ok(rm) else sum(dist.get(k, 0) * w for (_n, k, _a, _b), w in zip(_AN_PARTS, (1, 2, 3, 4, 5))) / tot
        lab, lc = _an_rating(v)
        buyp = (dist.get("strongBuy", 0) + dist.get("buy", 0)) / tot * 100
        mx = max(dist.values()) or 1
        rows = ""
        for n, k, c1, c2 in _AN_PARTS:
            cnt = dist.get(k, 0)
            chg = (f'<span class="an-d3" style="color:{col(cnt - d3.get(k, 0))}">{cnt - d3.get(k, 0):+d}</span>'
                   if d3 else "")
            rows += (f'<div class="an-dr"><span class="an-dl"><i style="background:{c2}"></i>{n}</span>'
                     f'<span class="an-db"><b style="width:{cnt / mx * 100:.1f}%;min-width:{2 if cnt else 0}px;'
                     f'background:linear-gradient(90deg,{c1},{c2})"></b></span><span class="an-dn">{cnt}</span>'
                     f'<span class="an-dp">{cnt / tot * 100:.0f}%</span>{chg}</div>')
        cards_top.append(
            f'<div class="an-card"><div class="an-h"><span>Consensus</span><span class="an-m">{tot} analysts</span></div>'
            f'<div class="an-gw">{_an_gauge(v)}<div class="an-big" style="color:{lc}">{esc(ad.get("rec_key") or lab)}'
            f'</div><div class="an-m">{tr(buyp, 0)}% buy'
            + (f' · score {tr(rm, 2)} <span class="an-x">(1 = strong buy, 5 = sell)</span>' if en._ok(rm) else "")
            + f'</div></div><div class="an-dist">{rows}</div>'
            + ('<div class="an-foot">last column: change vs 3 months ago</div>' if d3 else "") + '</div>')
    # ---- Karte 2: Kursziele
    tg = ad.get("targets") or {}
    if en._ok(tg.get("low")) and en._ok(tg.get("high")) and tg["high"] > tg["low"]:
        lo, hi = min(tg["low"], price), max(tg["high"], price)
        span_ = (hi - lo) or 1

        def xp(x):
            return (x - lo) / span_ * 100
        mean = tg.get("mean") or tg.get("median")
        med = tg.get("median")
        up = (mean / price - 1) * 100 if en._ok(mean) and price else None
        def edge(x):                       # Beschriftung am Rand nicht aus der Karte schieben
            return " l" if xp(x) < 14 else " r" if xp(x) > 86 else ""
        mk = (f'<span class="an-pm now{edge(price)}" style="left:{xp(price):.1f}%"><em>Now {tr(price, dec)}</em></span>'
              + (f'<span class="an-pm avg{edge(mean)}" style="left:{xp(mean):.1f}%"><em>Mean {tr(mean, dec)}</em></span>'
                 if en._ok(mean) else ""))
        tiles = "".join(f'<div class="an-t"><span>{n}</span><b>{tr(x, dec) if en._ok(x) else "n/a"}</b>'
                        + (f'<i style="color:{col(x / price - 1)}">{pct((x / price - 1) * 100, 1)}</i>'
                           if en._ok(x) and price else "") + '</div>'
                        for n, x in (("Low", tg.get("low")), ("Median", med), ("Mean", mean), ("High", tg.get("high")))
                        if n != "Median" or en._ok(med))
        cards_top.append(
            f'<div class="an-card"><div class="an-h"><span>Price targets</span><span class="an-m">12 months</span></div>'
            f'<div class="an-pt"><b>{tr(mean, dec) if en._ok(mean) else "n/a"}</b>'
            + (f'<span class="an-chip lg" style="color:{col(up)};background:{UP_BG if up >= 0 else DOWN_BG}">'
               f'{pct(up)} {"upside" if up >= 0 else "downside"}</span>' if up is not None else "")
            + f'</div><div class="an-m" style="margin-top:2px">mean analyst target vs price {tr(price, dec)}</div>'
            f'<div class="an-rng"><span class="an-rf" style="left:{xp(tg["low"]):.1f}%;width:'
            f'{xp(tg["high"]) - xp(tg["low"]):.1f}%"></span>{mk}</div><div class="an-tiles">{tiles}</div>'
            f'<div class="an-foot">small numbers: distance from the current price</div></div>')
    # ---- Karte 3: letzte Rating-Änderungen
    ch_ = ad.get("changes") or []
    if ch_:
        items = ""
        for c in ch_[:8]:           # v5.45 (Besitzer): genau 8 (sofern Yahoo so viele meldet)
            act = str(c.get("action") or "").lower()
            an, ac, abg = _AN_ACT.get(act, (str(c.get("action") or "").title() or "Note", SOFT, NEU_BG))
            if act == "init" and "sell" in str(c.get("to") or "").lower():
                ac, abg = DOWN, DOWN_BG
            ptc = (UP if en._ok(c.get("pt")) and en._ok(c.get("pt_prev")) and c["pt_prev"] and c["pt"] > c["pt_prev"]
                   else DOWN if en._ok(c.get("pt")) and en._ok(c.get("pt_prev")) and c["pt_prev"] and c["pt"] < c["pt_prev"]
                   else SOFT)
            pt_ = (f'<span style="color:{ptc}">PT {tr(c["pt_prev"], 0) + " → " if en._ok(c.get("pt_prev")) and c["pt_prev"] else ""}'
                   f'{tr(c["pt"], 0)}</span>' if en._ok(c.get("pt")) and c["pt"] else "")
            grade = esc((c["from"] + " → ") if c.get("from") and c["from"] != c.get("to") else "") + esc(c.get("to") or "")
            items += (f'<div class="an-ci"><div class="an-cl"><b>{esc(c.get("firm") or "")}</b>'
                      f'<span>{esc(c.get("date") or "")}{" · " if pt_ else ""}{pt_}</span></div>'
                      f'<div class="an-cr"><span class="an-badge" style="color:{ac};background:{abg}">{an}</span>'
                      f'<span class="an-g">{grade}</span></div></div>')
        cards_top.append(f'<div class="an-card an-chg"><div class="an-h"><span>Latest rating changes</span>'
                         f'<span class="an-m">{len(ch_[:8])} most recent</span></div><div class="an-list">{items}</div>'
                         f'</div>')
    else:
        cards_top.append('<div class="an-card an-chg"><div class="an-h"><span>Latest rating changes</span></div>'
                         '<div class="an-m">No recent rating changes.</div></div>')
    # ---- Karte 4: Erwartungen (EPS / Umsatz)
    est = ad.get("est") or []
    if est:
        trs = ""
        for e in est:
            rng_ = (f'<span class="an-sub">{tr(e["eps_low"], 2)} – {tr(e["eps_high"], 2)}</span>'
                    if en._ok(e.get("eps_low")) and en._ok(e.get("eps_high")) else "")
            ya = (f'<span class="an-sub">year ago {tr(e["year_ago"], 2)}</span>' if en._ok(e.get("year_ago")) else "")
            trs += (f'<tr><td class="an-pn">{esc(e["name"])}</td>'
                    f'<td><b>{tr(e.get("eps"), 2) if en._ok(e.get("eps")) else "n/a"}</b>{rng_}</td>'
                    f'<td>{_an_chip(e.get("growth"))}{ya}</td>'
                    f'<td><b>{big(e["rev"]) if en._ok(e.get("rev")) else "n/a"}</b></td>'
                    f'<td>{_an_chip(e.get("rev_growth"))}</td>'
                    f'<td class="an-n">{int(e["n"]) if en._ok(e.get("n")) else "n/a"}</td></tr>')
        cards_bot.append(
            f'<div class="an-card an-wide"><div class="an-h"><span>Expectations</span><span class="an-m">analyst '
            f'consensus · EPS and revenue</span></div><div class="an-tw"><table class="an-tab"><thead><tr>'
            f'<th>Period</th><th>EPS est.</th><th>EPS YoY</th><th>Revenue est.</th><th>Rev. YoY</th><th>Analysts</th>'
            f'</tr></thead><tbody>{trs}</tbody></table></div></div>')
    # v5.31 (Owner): Karte „Estimate revisions“ entfernt — die Erwartungstabelle steht allein in voller Breite
    return (f'<div class="an-wrap"><div class="an-grid an-g1">{"".join(cards_top)}</div>'
            + (f'<div class="an-grid an-g2">{"".join(cards_bot)}</div>' if cards_bot else "") + '</div>')


# ---------------------------------------------------------------- v4.2 Fundamentals: çeyrek detayı (drill-down)
FD_CATS = {
    "inc": {"title": "Income Statement", "chart": "v_inc", "unit": "bn",
            "bars": [("revenue", "Revenue", ACCENT), ("gross", "Gross profit", "#6EE7B7"),
                     ("op_income", "Operating income", WARN), ("net_income", "Net income", VIOLET)],
            "rows": [("Revenue", "revenue", "bn", "revenue"), ("Gross profit", "gross", "bn", "gross"),
                     ("Operating income", "op_income", "bn", "op_income"),
                     ("Net income", "net_income", "bn", "net_income"), ("EPS (diluted)", "eps", "eps", "eps")]},
    "marg": {"title": "Margins", "chart": "v_marg", "unit": "%",
             "bars": [("gross_m", "Gross", "#6EE7B7"), ("op_m", "Operating", WARN), ("net_m", "Net", VIOLET),
                      ("fcf_m", "Free cash flow", ACCENT)],
             "rows": [("Gross margin", "gross_m", "pct", "gross_m"), ("Operating margin", "op_m", "pct", "op_m"),
                      ("Net margin", "net_m", "pct", "net_m"), ("Free-cash-flow margin", "fcf_m", "pct", "fcf_m")]},
    "cf": {"title": "Cash Flow", "chart": "v_cf", "unit": "bn",
           "bars": [("ocf", "Operating cash flow", ACCENT), ("capex", "Capital expenditure", DOWN),
                    ("fcf", "Free cash flow", "#6EE7B7")],
           "rows": [("Operating cash flow", "ocf", "bn", "ocf"), ("Capital expenditure", "capex", "bn", "capex"),
                    ("Free cash flow", "fcf", "bn", "fcf")]},
    "bs": {"title": "Balance Sheet", "chart": "v_bs", "unit": "bn",
           "bars": [("assets", "Total assets", "#4A515C"), ("equity", "Equity", "#6EE7B7"),
                    ("net_debt", "Net debt", DOWN)],
           "rows": [("Total assets", "assets", "bn", "assets"), ("Equity", "equity", "bn", "equity"),
                    ("Cash & short-term investments", "cash", "bn", "cash"), ("Debt", "debt", "bn", "debt"),
                    ("Net debt (− = net cash)", "net_debt", "bn", "net_debt")]},
}
FD_ORDER = ["inc", "marg", "cf", "bs"]
FD_STOCK = {"bs"}                         # bilanço: dönem sonu değeri (toplam değil)
FD_PTS = {"gross_m", "op_m", "net_m", "fcf_m"}
FD_ABS = {"net_debt"}                     # eksiye düşebilir: yüzde yerine fark


def _fd_key(sym):
    return f"fd_{sym}"


def _fd_close(sym):
    ss[_fd_key(sym)] = None
    for c in FD_CATS.values():          # eski seçim, kapanınca görünümü tekrar açmasın
        try:
            ss.pop(c["chart"], None)
        except Exception:
            pass
        ss["_pick_" + c["chart"]] = None


def _fd_year_cb(sym, lab2fy):
    v = ss.get(f"fd_y_{sym}")
    if v is None or v not in lab2fy:      # seçili yıla tekrar tıklandı → kapat
        _fd_close(sym)
        return
    d = dict(ss.get(_fd_key(sym)) or {})
    d["fy"] = lab2fy[v]
    ss[_fd_key(sym)] = d


def _fd_cat_cb(sym):
    d = dict(ss.get(_fd_key(sym)) or {})
    d["cat"] = ss.get(f"fd_c_{sym}") or d.get("cat") or "inc"
    ss[_fd_key(sym)] = d


def _fd_chg(v, key, unit_bn):
    """Değişim metni: marjlar puan, net borç mutlak, diğerleri yüzde."""
    if not en._ok(v):
        return "—"
    if key in FD_PTS:
        return f'<span style="color:{col(v)}">{v:+.1f} pts</span>'
    if key in FD_ABS:
        return f'<span style="color:{col(-v)}">{"+" if v >= 0 else "−"}{abs(v) / 1e9:,.2f} bn</span>'
    c_ = col(-v) if key == "capex" else col(v)
    return f'<span style="color:{c_}">{pct(v, 1)}</span>'


def fd_fig(cat, y, prev, height=460):
    """Seçili mali yılın Q1–Q4'ü: kategorinin kalemleri yan yana sütun; ilk kalem için geçen yılın aynı çeyreği."""
    spec = FD_CATS[cat]
    qs = y["quarters"]
    cats = [f'Q{q["q"]} · {q["end"].strftime("%b %Y")}' for q in qs]
    exp = [q["src"] != "reported" for q in qs]
    pct_ = spec["unit"] == "%"
    fig = go.Figure()
    for key, name, c_ in spec["bars"]:
        ys, txt = [], []
        for q in qs:
            v = q.get(key)
            if key == "capex" and en._ok(v):
                v = -abs(v)                         # yatırım harcaması: nakit çıkışı, aşağı sütun
            val = (v if pct_ else (v / 1e9 if en._ok(v) else None)) if en._ok(v) else None
            ys.append(val)
            txt.append("" if val is None else (f"{val:.1f}%" if pct_ else f"{val:,.2f}"))
        if not any(v is not None for v in ys):
            continue
        fig.add_trace(go.Bar(x=cats, y=ys, name=name, text=txt, textposition="outside",
                             textfont=dict(size=11, color=SOFT), cliponaxis=False,
                             marker=dict(color=[c_ if not e else rgba(c_, 0.33) for e in exp]),
                             hovertemplate="%{x}<br>" + name + ": %{y:,.2f}" + ("%" if pct_ else " bn") +
                                           "<extra></extra>"))
    k0, n0, _ = spec["bars"][0]
    if prev:
        py = []
        for q in prev["quarters"]:
            v = q.get(k0)
            py.append((v if pct_ else v / 1e9) if en._ok(v) else None)
        if any(v is not None for v in py):
            fig.add_trace(go.Scatter(x=cats, y=py, name=f"{n0} · same quarter a year earlier", mode="markers",
                                     marker=dict(symbol="diamond-open", size=11, color=MUT, line=dict(width=2)),
                                     hovertemplate="%{x}<br>a year earlier: %{y:,.2f}" + ("%" if pct_ else " bn") +
                                                   "<extra></extra>"))
    fig.update_layout(barmode="group", bargap=0.25, bargroupgap=0.08, legend=dict(orientation="h", y=1.12, x=0),
                      uniformtext=dict(minsize=9, mode="hide"))
    fig.update_xaxes(type="category")
    fig.update_yaxes(ticksuffix="%" if pct_ else " bn", zeroline=True, zerolinecolor=LINE)
    if any(exp):
        i0 = exp.index(True)
        fig.add_vrect(x0=i0 - 0.5, x1=len(qs) - 0.5, fillcolor=rgba(MUT, 0.06), line_width=0, layer="below")
        fig.add_annotation(x=(i0 + len(qs) - 1) / 2, y=1.0, yref="paper", yanchor="bottom", showarrow=False,
                           text="expected · not reported yet", font=dict(size=10, color=MUT))
    return _layout(fig, height, legend=True, margin=dict(l=6, r=10, t=44, b=6))


def render_fund_drill(b, fq, sym, drill, f=None):
    """Bir yıla tıklanınca 4 yıllık görünümün yerine: o yılın Q1–Q4'ü, yalnızca tıklanan kategori, tam genişlik."""
    cat = drill.get("cat") if drill.get("cat") in FD_CATS else "inc"
    fy = drill.get("fy")
    spec = FD_CATS[cat]
    f = f or b["f"]                          # v5.62: um SEC-Jahre verlängerte Jahreszahlen
    yrs_ok = [y for y in sorted(fq) if any(q["src"] in ("reported", "expected") for q in fq[y]["quarters"])]
    labs = {y: (f"FY{y} · in progress" if fq[y]["status"] == "in progress" else f"FY{y}") for y in yrs_ok}
    lab2fy = {v: k for k, v in labs.items()}
    with st.container(border=True, key=f"fd_box_{sym}") if "key" in str(inspect.signature(st.container)) \
            else st.container(border=True):
        h1, h2 = st.columns([3, 1.25], vertical_alignment="center")
        with h1:
            H(f'<div class="fd-head"><span class="fd-cat">{esc(spec["title"])}</span>'
              f'<span class="fd-fy">FY{fy} · quarter by quarter</span></div>'
              f'<div class="muted small">Replaces the yearly overview while open · click the highlighted year '
              f'again or “Close” to go back</div>')
        with h2:
            st.button("✕  Close · back to all years", key=f"fd_close_{sym}", on_click=_fd_close, args=(sym,),
                      **_wkw(st.button))
        ck = f"fd_c_{sym}"
        ss[ck] = cat
        yk = f"fd_y_{sym}"
        if labs:
            ss[yk] = labs.get(fy)
        c1, c2 = st.columns([1.35, 2], vertical_alignment="center")
        with c1:
            if hasattr(st, "segmented_control"):
                st.segmented_control("Category", FD_ORDER, key=ck, format_func=lambda k: FD_CATS[k]["title"],
                                     label_visibility="collapsed", on_change=_fd_cat_cb, args=(sym,))
            else:
                st.radio("Category", FD_ORDER, key=ck, format_func=lambda k: FD_CATS[k]["title"], horizontal=True,
                         label_visibility="collapsed", on_change=_fd_cat_cb, args=(sym,))
        with c2:
            if labs and hasattr(st, "segmented_control"):
                st.segmented_control("Fiscal year", list(labs.values()), key=yk, label_visibility="collapsed",
                                     on_change=_fd_year_cb, args=(sym, lab2fy))
            elif labs:
                st.radio("Fiscal year", list(labs.values()), key=yk, horizontal=True, label_visibility="collapsed",
                         on_change=_fd_year_cb, args=(sym, lab2fy))
        y = fq.get(fy)
        if not y or fy not in labs:
            H(f'<div class="muted" style="margin:14px 2px">No quarterly figures for FY{fy}. Yahoo Finance keeps only '
              f'the last ~5 quarters; older years come from SEC filings (10-Q / 10-K), which are '
              f'{"available for FY" + ", FY".join(str(v) for v in yrs_ok) if yrs_ok else "not available"} '
              f'for this company.</div>')
            return
        keys = [k for k, _, _ in spec["bars"]] + [r[1] for r in spec["rows"]]
        if not any(en._ok(q.get(k)) for q in y["quarters"] for k in keys):
            H(f'<div class="muted" style="margin:14px 2px">The quarterly filings for FY{fy} do not contain '
              f'{esc(spec["title"].lower())} figures in machine-readable form.</div>')
            return
        prev = fq.get(fy - 1)
        plot(fd_fig(cat, y, prev), key=f"fd_chart_{sym}")
        # ---- özet kutucukları: yıllık değer ve geçen yıla göre değişim
        fyi = f["years"].index(fy) if fy in f["years"] else None
        fyp = f["years"].index(fy - 1) if (fy - 1) in f["years"] else None
        tiles = ""
        for key, name, c_ in spec["bars"]:
            av = f[key][fyi] if (fyi is not None and key in f) else None
            pv = f[key][fyp] if (fyp is not None and key in f) else None
            if not en._ok(av) and cat in FD_STOCK:
                q4 = y["quarters"][-1]
                av = q4.get(key)
            if not en._ok(av):
                continue
            if key in FD_PTS:
                vtxt = f"{av:.1f}%"
                chg = (av - pv) if en._ok(pv) else None
            elif key in FD_ABS:
                vtxt = big(av)
                chg = (av - pv) if en._ok(pv) else None
            else:
                vtxt = big(abs(av) if key == "capex" else av)
                chg = (abs(av) / abs(pv) - 1) * 100 if (en._ok(pv) and pv) else None
            tiles += (f'<div class="tile"><span class="k" style="color:{c_}">{esc(name)}</span>'
                      f'<span class="v">{vtxt}</span><span class="mono" style="font-size:11px;color:{MUT}">'
                      f'{"year-end" if cat in FD_STOCK else "full year"} · '
                      f'{_fd_chg(chg, key, True) + " vs FY" + str(fy - 1) if en._ok(chg) else "no prior year"}'
                      f'</span></div>')
        if tiles:
            H(f'<div class="fd-tiles">{tiles}</div>')
        # ---- ayrıntı tablosu
        qs = y["quarters"]
        head = "".join(
            f'<th>Q{q["q"]}<div class="muted" style="font-size:10.5px;font-weight:400">{q["end"].strftime("%b %d, %Y")}'
            f'{" · expected" if q["src"] == "expected" else " · no estimate" if q["src"] == "no estimate" else ""}'
            f'</div></th>' for q in qs)
        head += (f'<th>FY{fy}<div class="muted" style="font-size:10.5px;font-weight:400">'
                 f'{"year-end, annual report" if cat in FD_STOCK else "annual report"}</div></th>'
                 f'<th>vs FY{fy - 1}</th>')
        body = ""
        for lab, k, kind, ak in spec["rows"]:
            if not any(en._ok(q.get(k)) for q in qs):
                continue
            cells = ""
            for q in qs:
                v = q.get(k)
                txt = _qv(abs(v) if (k == "capex" and en._ok(v)) else v, kind) if k not in FD_ABS else \
                    (big(v) if en._ok(v) else "—")
                der = k in q.get("derived", [])
                cls = "qexp" if q["src"] == "expected" else ""
                tip = ' title="derived: full year minus the first three quarters (or year-to-date difference)"' \
                    if der else ""
                cells += f'<td class="{cls}"{tip}>{txt}{"<sup class=muted>Δ</sup>" if der else ""}</td>'
            av = f[ak][fyi] if (fyi is not None and ak in f) else None
            pv = f[ak][fyp] if (fyp is not None and ak in f) else None
            if k in FD_PTS:
                atxt, chg = (f"{av:.1f}%" if en._ok(av) else "—"), ((av - pv) if (en._ok(av) and en._ok(pv)) else None)
            elif k in FD_ABS:
                atxt, chg = (big(av) if en._ok(av) else "—"), ((av - pv) if (en._ok(av) and en._ok(pv)) else None)
            else:
                a_ = abs(av) if (k == "capex" and en._ok(av)) else av
                p_ = abs(pv) if (k == "capex" and en._ok(pv)) else pv
                atxt = _qv(a_, kind)
                chg = (a_ / p_ - 1) * 100 if (en._ok(a_) and en._ok(p_) and p_ > 0) else None
            cells += f'<td class="fytot">{atxt}</td><td>{_fd_chg(chg, k, True)}</td>'
            body += f'<tr><td>{esc(lab)}</td>{cells}</tr>'
            # alt satırlar: QoQ ve YoY
            for nm, suf in (("vs previous quarter", "_qoq"), ("vs same quarter a year earlier", "_yoy")):
                vals = [q.get(k + suf) for q in qs]
                if not any(en._ok(v) for v in vals):
                    continue
                sub = "".join(f'<td class="{"qexp" if q["src"] == "expected" else ""}">{_fd_chg(v, k, True)}</td>'
                              for q, v in zip(qs, vals))
                body += f'<tr class="qsub"><td>{nm}</td>{sub}<td></td><td></td></tr>'
        H(f'<div style="overflow-x:auto;margin-top:8px"><table class="ptab qfin fdtab"><thead><tr><th></th>{head}'
          f'</tr></thead><tbody>{body}</tbody></table></div>')
        # ---- yorum
        k0, n0, _ = spec["bars"][0]
        rq = [q for q in qs if q["src"] == "reported" and en._ok(q.get(k0))]
        note = ""
        if len(rq) >= 2:
            best = max(rq, key=lambda q: q[k0])
            up = sum(1 for a_, b_ in zip(rq, rq[1:]) if b_[k0] > a_[k0])
            vtxt = f'{best[k0]:.1f}%' if k0 in FD_PTS else big(best[k0])
            note = (f'{esc(n0)} rose in <b>{up} of {len(rq) - 1}</b> quarter-to-quarter steps; the highest quarter '
                    f'was <b>Q{best["q"]}</b> ({vtxt}).')
            yy = best.get(k0 + "_yoy")
            if en._ok(yy):
                note += f' Against the same quarter a year earlier: {_fd_chg(yy, k0, True)}.'
        src = y.get("src") or ""
        H(f'<div class="gtext" style="margin-top:6px">{note}</div>' if note else "")
        H(f'<div class="muted small" style="margin-top:4px">Source: {esc(src)} · Δ = derived (Q4 = full year minus '
          f'Q1–Q3; cash flows from year-to-date figures) · faded / grey = analyst expectation, not reported yet · '
          f'margins compare in percentage points'
          + (' · balance-sheet values are as of each quarter end; debt = borrowings reported in the filing'
             if cat in FD_STOCK else '') + '</div>')


def render_value_fundamentals(b):
    f, r = b["f"], b["r"]
    sym = ACTIVE
    # v5.62 (Besitzer: mehr vergangene Jahre, z. B. IREN / CoreWeave): SEC-Jahre (10-K / 20-F, bis 10 Jahre) vor die
    #   ~4 Yahoo-Jahre setzen und Lücken füllen — nur für diese Ansicht, die Bewertung rechnet mit dem alten `f`
    try:
        secq_ = md.get_sec_quarterly(sym)
    except Exception:
        secq_ = {}
    try:
        f = en.extend_annual(f, secq_, 10) or f
    except Exception:
        pass
    H('<div class="sec-head" style="margin-top:18px"><span class="sec-no">01</span>'
      '<h3>Fundamentals</h3><span class="muted">Statements for the last ' + str(f["n"]) + ' years · click a year '
      'in a chart to open its four quarters</span></div>')
    # çeyrek sonuçları: seçili yıl (grafiğe tıklama ya da aşağıdaki seçici)
    try:
        fq = en.fiscal_quarters((b["f"] or f)["dates"], secq_, md.get_yf_quarterly_fin(sym),
                                (md.get_quarterly(sym) or {}).get("est"), cur_fy_end=(b.get("an") or {}).get("fy0_end"))
    except Exception:
        fq = {}
    k_y = f"fq_year_{sym}"
    fy_labels = {fy: (f"FY{fy} · in progress" if v["status"] == "in progress" else f"FY{fy}")
                 for fy, v in sorted(fq.items())}
    lab2fy = {v: k for k, v in fy_labels.items()}
    if fq and ss.get(k_y) not in lab2fy:
        rep_ = [fy for fy, v in fq.items() if any(q["src"] == "reported" for q in v["quarters"])
                and v["status"] == "reported"]
        ss[k_y] = fy_labels[max(rep_) if rep_ else max(fq)]
    dk = _fd_key(sym)
    for cat in FD_ORDER:                     # önceki çalıştırmadaki tıklama → o yılın çeyrek detayı
        ck = FD_CATS[cat]["chart"]
        x = picked_x(ss.get(ck), ck) if _HAS_SELECT else None
        if x and x.isdigit():
            ss[dk] = {"cat": cat, "fy": int(x)}
            if int(x) in fy_labels:
                ss[k_y] = fy_labels[int(x)]
    sel_fy = lab2fy.get(ss.get(k_y)) if fq else None
    drill = ss.get(dk)
    if isinstance(drill, dict) and drill.get("fy"):
        render_fund_drill(b, fq, sym, drill, f)  # 4 yıllık görünümün yerine
        _fund_rest(b, fq, fy_labels, k_y, f, r)
        return
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        with st.container(border=True):
            H('<div class="panel-title">Income Statement</div><div class="muted small">Billions, reporting '
              'currency</div>')
            plot(fin_bar_chart(f, ["revenue", "gross", "op_income", "net_income"],
                               ["Revenue", "Gross profit", "Operating income", "Net income"],
                               [ACCENT, "#6EE7B7", WARN, VIOLET], sel=sel_fy), key="v_inc", select=True)
    with c2:
        with st.container(border=True):
            H('<div class="panel-title">Margins</div><div class="muted small">As % of revenue</div>')
            plot(fin_bar_chart(f, ["gross_m", "op_m", "net_m", "fcf_m"],
                               ["Gross", "Operating", "Net", "Free cash flow"],
                               ["#6EE7B7", WARN, VIOLET, ACCENT], pct=True, sel=sel_fy), key="v_marg", select=True)
    c3, c4 = st.columns(2, gap="medium")
    with c3:
        with st.container(border=True):
            H('<div class="panel-title">Cash Flow</div><div class="muted small">Operating, investing and '
              'free cash flow</div>')
            plot(fin_bar_chart(f, ["ocf", "capex", "fcf"],
                               ["Operating cash flow", "Capital expenditure", "Free cash flow"],
                               [ACCENT, DOWN, "#6EE7B7"], sel=sel_fy), key="v_cf", select=True)
    with c4:
        with st.container(border=True):
            H('<div class="panel-title">Balance Sheet</div><div class="muted small">Assets, equity and net debt</div>')
            plot(fin_bar_chart(f, ["assets", "equity", "net_debt"],
                               ["Total assets", "Equity", "Net debt"],
                               ["#4A515C", "#6EE7B7", DOWN], sel=sel_fy), key="v_bs", select=True)
    _fund_rest(b, fq, fy_labels, k_y, f, r)


def _sc_chg(r):
    """v5.28: hisse adedi değişimi — son mali yıl, yoksa yıllık bileşik (ilk geçerli yıldan)."""
    return next((x for x in ((r or {}).get("share_chg_1y"), (r or {}).get("share_chg_yrs")) if en._ok(x)),
                float("nan"))


def _fund_rest(b, fq, fy_labels, k_y, f, r):
    """Fundamentals'ın 4 yıllık grafiklerden sonraki bölümü (drill-down açıkken de aynen kalır)."""
    render_fund_quarters(b, fq, fy_labels, k_y)
    yrs = [str(y) for y in f["years"]]
    c5, c6, c7 = st.columns(3, gap="medium")
    with c5:
        with st.container(border=True):
            H('<div class="panel-title">Growth Rates</div><div class="muted small">Year over year</div>')
            # v5.62: Wachstum aus den (um SEC-Jahre verlängerten) Jahreszahlen, damit Länge und Jahre passen
            rv_y = en.yoy(f["revenue"]) if len(f.get("revenue") or []) == len(yrs) else r["rev_yoy"]
            ep_y = en.yoy(f["eps"]) if len(f.get("eps") or []) == len(yrs) else r["eps_yoy"]
            plot(bar_fig(yrs[-len(rv_y) + 1:] if len(rv_y) > 1 else [], [("Revenue", rv_y[1:], ACCENT),
                                                                        ("EPS", ep_y[1:len(rv_y)], VIOLET)],
                         height=220, suffix="%", hline=0), key="v_growth")
    with c6:
        with st.container(border=True):
            H('<div class="panel-title">Debt and Cash</div><div class="muted small">Billions</div>')
            plot(bar_fig(yrs, [("Total debt", [v / 1e9 if en._ok(v) else None for v in f["debt"]], DOWN),
                               ("Cash", [v / 1e9 if en._ok(v) else None for v in f["cash"]], "#6EE7B7")],
                         height=220, suffix=" bn"), key="v_debt")
    with c7:
        with st.container(border=True):
            H('<div class="panel-title">Shareholder Returns</div><div class="muted small">Buybacks + dividends, '
              'billions</div>')
            try:                    # v5.52 (Besitzer): Lücken und neuere Jahre (2024–2026) aus SEC-Zahlen
                sh_y, sh_b, sh_d = en.sh_returns(f, b.get("basis"))
            except Exception:
                sh_y, sh_b, sh_d = [], [], []
            if not sh_y:            # keine SEC-Werte → wie bisher die Yahoo-Jahre
                sh_y = yrs
                sh_b = [abs(v) if en._ok(v) else None for v in f["buyback"]]
                sh_d = [abs(v) if en._ok(v) else None for v in f["dividends_paid"]]
            plot(bar_fig(sh_y, [("Buybacks", [v / 1e9 if en._ok(v) else None for v in sh_b], ACCENT),
                                ("Dividends", [v / 1e9 if en._ok(v) else None for v in sh_d], WARN)],
                         height=220, suffix=" bn", barmode="stack"), key="v_sh")
    with st.container(border=True):
        # v5.47 (Besitzer): fehlende Werte zuerst aus den Jahreszahlen nachrechnen, sonst Zeile ausblenden (kein „–“)
        fl = f or {}
        acc_ = r.get("accrual")
        if not en._ok(acc_):
            ocf_, ni_ = en._last_ok(fl.get("ocf") or []), en._last_ok(fl.get("net_income") or [])
            acc_ = ocf_ / ni_ if (en._ok(ocf_) and en._ok(ni_) and ni_ > 0) else None
        bb_ = r.get("buyback") if en._ok(r.get("buyback")) else en._last_ok(fl.get("buyback") or [])
        dv_ = r.get("dividends") if en._ok(r.get("dividends")) else en._last_ok(fl.get("dividends_paid") or [])
        fin_r = _is_fin(b["d"], ACTIVE)
        raw_ = [("Current ratio", None if fin_r else r.get("current_ratio"), lambda x: tr(x, 2),
                 "above 1.5 is comfortable"),
                ("Net debt / EBITDA", None if fin_r else r.get("net_debt_ebitda"), lambda x: tr(x, 2),
                 "above 3 is high leverage"),
                ("Interest coverage", None if fin_r else r.get("interest_cover"), lambda x: tr(x, 1),
                 "EBIT / interest expense"),
                ("Return on assets", r.get("roa"), lambda x: f'{tr(x, 1)}%', "above 10% shows strong asset efficiency"),
                ("Cash flow / net income", acc_, lambda x: tr(x, 2), "below 1 means weak earnings quality"),
                ("Share count change", _sc_chg(r), lambda x: f'{tr(x, 1)}%', "last fiscal year · negative = buybacks"),
                ("Buybacks (last year)", bb_, lambda x: big(abs(x), ""), "capital returned via share repurchases"),
                ("Dividends (last year)", dv_, lambda x: big(abs(x), ""), "cash distributions paid to shareholders")]
        rows = [(k, fn(v), n) for k, v, fn, n in raw_ if v is not None and en._ok(v)]
        H('<div class="panel-title">Ratios and quality</div>' + "".join(
            f'<div class="stat-row"><span class="lbl">{esc(k)}</span>'
            f'<span class="mono">{v}</span>'
            f'<span class="muted small" style="width:180px;text-align:right">{esc(n)}</span></div>'
            for k, v, n in rows))
    render_revenue_mix(ACTIVE)
    render_analyst_panel(ACTIVE, b)


def fmt_count(v):
    if not en._ok(v):
        return "—"
    a = abs(v)
    if a >= 1e9:
        return f"{v / 1e9:,.2f}B"
    if a >= 1e6:
        return f"{v / 1e6:,.2f}M"
    if a >= 1e4:
        return f"{v:,.0f}"
    return f"{v:,.0f}" if float(v).is_integer() else f"{v:,.2f}"


def _fy_label(end):
    try:
        return "FY" + pd.Timestamp(end).strftime("%y")
    except Exception:
        return str(end)


def render_revenue_mix(sym):
    """Gelir kırılımı (ürün/hizmet · segment · coğrafya) + abone/müşteri gibi operasyonel göstergeler — SEC XBRL."""
    try:
        rb = md.get_revenue_breakdown(sym)
    except Exception:
        rb = {"src": "none", "why": "SEC EDGAR could not be reached right now."}
    if rb.get("src") != "real":       # v5.47 (Besitzer): ohne SEC-Segmentdaten keine leere Karte
        return
    with st.container(border=True):
        rev = rb.get("rev") or {}
        src = ""
        if rb.get("src") == "real":
            fy = pd.Timestamp(rev["ends"][0]).strftime("%b %d, %Y") if rev.get("ends") else rb.get("report") or ""
            src = (f'SEC {esc(rb.get("form"))} · fiscal year ending {esc(fy)} · filed {esc(rb.get("filed"))} · '
                   + (f'daily mirror {esc(str(rb["mirror"])[:10])} · ' if rb.get("mirror") else "")
                   + f'<a class="lnk" href="{esc(safe_url(rb.get("url")))}" target="_blank">filing ↗</a>')
        H(f'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:10px;flex-wrap:wrap">'
          f'<span class="panel-title">Where the Revenue Comes From</span>'
          f'<span class="muted small">{src}</span></div>')
        if rb.get("src") != "real":
            why_ = rb.get("why") or "No segment data."
            hint_ = ""
            if "could not be reached" in why_:      # v5.28: neden + çözüm (Yahoo'da segment verisi yok)
                hint_ = (" Segment data exists only in SEC filings (Yahoo has none); Pulse retries every 10 minutes "
                         "and uses its daily SEC mirror as soon as it holds this company.")
            H(f'<div class="muted" style="margin:8px 0 4px 0">{esc(why_)} '
              f'Revenue by business line and operating metrics are read from SEC filings (XBRL).{esc(hint_)}</div>')
            return
        c1, c2 = st.columns([1.45, 1], gap="large")
        with c1:
            groups = rev.get("groups") or []
            cur = rev.get("currency") or "USD"
            if not groups:
                H('<div class="muted" style="margin-top:8px">This filing reports revenue only as one total — no '
                  'breakdown by product, segment or region is tagged.</div>')
            else:
                names = [g["name"] for g in groups]
                pick = seg("Breakdown", names, f"w_revmix_{sym}", names[0]) if len(names) > 1 else names[0]
                g = next((x for x in groups if x["name"] == pick), groups[0])
                ends = rev.get("ends") or []
                tot0 = (rev.get("total") or [None])[0]
                mx = max(r["values"][0] for r in g["rows"]) or 1
                rows = ""
                for r in g["rows"]:
                    v0 = r["values"][0]
                    yoy = r.get("yoy")
                    hist = " → ".join(f'{_fy_label(e)} {big(v, cur)}' for e, v in
                                      reversed(list(zip(ends, r["values"]))) if en._ok(v))
                    rows += (f'<div class="mixrow" title="{esc(hist)}"><span class="ml">{esc(r["label"])}</span>'
                             f'<span class="mb"><i style="width:{max(1.5, v0 / mx * 100):.1f}%"></i></span>'
                             f'<span class="mv">{big(v0, cur)}</span>'
                             f'<span class="ms">{tr(r["share"], 1) + "%" if en._ok(r.get("share")) else "—"}</span>'
                             f'<span class="my" style="color:{col(yoy) if en._ok(yoy) else MUT}">'
                             f'{pct(yoy, 1) if en._ok(yoy) else "—"}</span></div>')
                H(f'<div class="mixhead"><span class="ml">{esc(g["name"])}</span><span class="mb"></span>'
                  f'<span class="mv">{_fy_label(ends[0]) if ends else ""}</span><span class="ms">share</span>'
                  f'<span class="my">YoY</span></div>{rows}')
                notes = [f'Total revenue {big(tot0, cur)}' + (f' ({pct((tot0 / rev["total"][1] - 1) * 100, 1)} YoY)'
                                                               if len(rev.get("total") or []) > 1 and
                                                               en._ok(rev["total"][1]) and rev["total"][1] else "")]
                if g.get("overlap"):
                    notes.append("some lines overlap (a line can include another), so shares add up to more than 100%")
                notes.append("hover a line for its 3-year history")
                H(f'<div class="muted small" style="margin-top:6px">{esc(" · ".join(notes))}</div>')
                subs = [r for gg in groups for r in gg["rows"]
                        if re.search(r"subscri|recurring|membership|saas", r["label"], re.I)
                        and gg["key"] == "product"]
                if subs:
                    sv = max(subs, key=lambda r: r["values"][0])
                    H(f'<div class="gtext" style="margin-top:8px"><b>{esc(sv["label"])}</b> brings in '
                      f'<b>{tr(sv["share"], 0)}%</b> of revenue'
                      + (f', growing {pct(sv["yoy"], 1)} a year' if en._ok(sv.get("yoy")) else "")
                      + ' — the recurring part of the business.</div>')
        with c2:
            kp = rb.get("kpis") or []
            ks = rb.get("kpi_src") or {}
            H(f'<div style="font-size:12px;font-weight:700;color:{SOFT};margin-top:2px">Operating metrics '
              f'<span class="muted" style="font-weight:500">· customers, subscribers, members, backlog'
              + (f' · {esc(ks.get("form"))} filed {esc(ks.get("filed"))}' if ks else "") + '</span></div>')
            if kp:
                tiles = ""
                for k in kp:
                    val = big(k["value"], k.get("currency") or "USD") if k["kind"] == "money" else fmt_count(k["value"])
                    yoy = k.get("yoy")
                    per = {"i": "as of", "q": "quarter to", "y": "year to"}.get(k["period"], "period to")
                    when = pd.Timestamp(k["end"]).strftime("%b %Y") if k.get("end") else ""
                    tiles += (f'<div class="tile kpitile"><span class="k">{esc(k["label"])}</span>'
                              f'<span class="v">{val}</span><span class="muted small">{per} {when}'
                              + (f' · <span style="color:{col(yoy)}">{pct(yoy, 1)} YoY</span>' if en._ok(yoy) else "")
                              + '</span></div>')
                H(f'<div class="kpigrid">{tiles}</div>')
            else:
                H('<div class="muted small" style="margin-top:8px">No customer, subscriber or member counts are '
                  'tagged in this company\'s filings. Many companies publish them only in earnings releases and '
                  'investor presentations — see the filing link above.</div>')
# ======================================================================
# v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) · Short Interest (FINRA)
# ======================================================================
SI_SYM_RE = re.compile(r"^[A-Z]{1,5}([.-][A-Z]{1,2})?$")      # US-Aktien und ETFs (keine Indizes, Krypto, Devisen)


def _lt_colors():
    """Farben für die beiden Long-Term-Grafiken (dunkles bzw. helles Design)."""
    return {"txt": TXT, "mut": MUT, "soft": SOFT, "border": BORDER, "tipbg": PANEL, "acc": ACCENT, "accbg": ACC_BG,
            "grid": "#E9ECF0" if LIGHT else "#1A1D23", "zero": "#C5CBD3" if LIGHT else "#3A404A",
            "accsoft": "#3B6EF5" if LIGHT else "#9DB8FF",
            "eps": "#1B2A4A" if LIGHT else "#E8ECF2", "price": "#2F7FE0" if LIGHT else "#4DA3FF",
            "rec": "rgba(15,23,42,.07)" if LIGHT else "rgba(255,255,255,.07)",
            "recline": "rgba(15,23,42,.18)" if LIGHT else "rgba(255,255,255,.18)", "bgdot": BG,
            "bar": DOWN, "barhi": "#E5484D" if LIGHT else "#FF8A8A",
            "dot": "#111418" if LIGHT else "#FFFFFF", "dotring": "#FFFFFF" if LIGHT else "#111418",
            "line": "#E3E7EC" if LIGHT else LINE, "up": UP, "down": DOWN, "warn": WARN}


def _ms(ts):
    """Zeitpunkt → Millisekunden seit 1970 (UTC) für die Grafiken."""
    t_ = pd.Timestamp(ts)
    if t_.tzinfo is not None:
        t_ = t_.tz_convert("UTC").tz_localize(None)
    return int(t_.value // 1_000_000)


def _rnd(v, d=1):
    try:
        v = float(v)
        return round(v, d) if v == v else None
    except (TypeError, ValueError):
        return None


def render_lt_semis():
    """S&P 500 Semiconductors: Stock Price vs. Forward Earnings (YoY % Change)."""
    ref = en.semis_ref()
    px = md.get_semis_price()
    live = pd.Series(dtype=float)
    if px.attrs.get("src") == "real" and len(px):
        live = en.yoy_weekly(px["Close"])
    has_live = len(live) > 100
    data = {"c": _lt_colors(), "h": 300, "has_live": has_live, "peak": int(en.SEMIS_REF_PEAK),
            "ref": {"t": [_ms(d) for d in ref.index], "eps": [_rnd(v) for v in ref["eps"]],
                    "price": [_rnd(v) for v in ref["price"]], "clip": [bool(c) for c in ref["clip"]]},
            "live": {"t": [_ms(d) for d in live.index], "v": [_rnd(v) for v in live.values]},
            "rec": [[_ms(a), _ms(b)] for a, b in en.RECESSIONS]}
    chip = ('<span class="srcchip live">● live price · EPS from the chart</span>' if has_live else
            '<span class="srcchip mock">values from the source chart ≈</span>')
    last_live = (f' Live price line: PHLX Semiconductor index (^SOX) from Yahoo, weekly, last '
                 f'{live.index[-1].strftime("%d.%m.%Y")}: {pct(float(live.iloc[-1]), 1)}.' if has_live else
                 ' The live price line (PHLX Semiconductor index, Yahoo) is not available right now — both lines '
                 'come from the source chart.')
    H(f'<div class="sec-head"><h3>S&amp;P 500 Semiconductors: Stock Price vs. Forward Earnings</h3>'
      f'<span style="margin-left:auto">{chip}</span></div>'
      f'<div class="muted" style="margin:-6px 0 8px;line-height:1.45">Year-over-year % change · long-term comparison '
      f'since Jan 2005 between the stock price and the blended forward 12-month consensus EPS · gray = recessions</div>')
    components.html(ch.semis_html(data), height=340)
    H(f'<div class="muted small" style="margin-top:6px;line-height:1.5">{esc(en.SEMIS_SRC)}<br>'
      f'<span style="opacity:.85">Forward EPS: monthly values read from that chart (≈ ±3–5 percentage points, until '
      f'12 Nov 2026) — no free source publishes the consensus history.{esc(last_live)}</span></div>')


def _si_options():
    """Auswahl für Short Interest: bekannte ETFs + Aktien und ETFs aus der Watchlist + aktives Symbol."""
    out = list(md.SI_DEFAULT)
    for s_ in list(ss.get("watchlist") or []) + [ACTIVE]:
        s_ = str(s_ or "").upper()
        if SI_SYM_RE.match(s_) and s_ not in out:
            out.append(s_)
    return out


def _si_label(s_):
    nm = md.SI_NAMES.get(s_) or md.company_name(s_)
    return s_ if nm in ("", s_) else f"{s_} — {nm}"


def _si_fmt_sh(v):
    if v is None:
        return "—"
    a = abs(v)
    return (f"{v / 1e9:,.2f}B" if a >= 1e9 else f"{v / 1e6:,.2f}M" if a >= 1e6 else f"{v / 1e3:,.1f}K" if a >= 1e3
            else f"{v:,.0f}")


def si_data(sym):
    """Short-Interest-Tabelle für die Grafik: FINRA (bzw. gespeicherter Verlauf) + Kurse + Aktienzahl."""
    d = md.get_short_interest(sym)
    rows, counts, src = d.get("rows") or [], dict(d.get("counts") or {}), d.get("src")
    try:
        if src == "real":
            rows, cnt_s = bk.si_merge(sym, rows, d.get("cnt_now"))
            counts = {**cnt_s, **counts}
        elif src == "none":                       # FINRA und Yahoo gerade nicht erreichbar → gespeicherter Verlauf
            rows, cnt_s = bk.si_merge(sym, [], None, store=False)
            counts = cnt_s
            src = "real" if rows else "none"
    except Exception:
        pass
    try:                                          # v5.16: Split-Bereinigung + fehlende Stichtage 2021–heute schätzen
        rows, counts = en.si_split_adjust(rows, counts, d.get("splits"))
        if src != "mock":
            rows = en.si_fill(rows, md.si_schedule(rows), d.get("hist"), counts, d.get("cnt_now"),
                              md.SI_BASE.get(sym))
            if src == "none" and rows:
                src = "est"
    except Exception:
        pass
    cs = pd.Series({pd.Timestamp(k): v for k, v in counts.items() if v}) if counts else None
    df = en.si_frame(rows, d.get("close"), cs)
    return d, df, src


def render_lt_short():
    """Short Interest Overview: Short Interest ($) · Days to Cover · Short % of Float — seit 2021."""
    opts = _si_options()
    if ss.get("w_si_sym") not in opts:
        ss["w_si_sym"] = "QQQ"
    H('<div class="sec-head"><h3>Short Interest Overview</h3><span class="muted" style="margin-left:2px">'
      'stocks &amp; ETFs · twice a month since 2021</span></div>')
    sym = st.selectbox("Symbol", opts, key="w_si_sym", label_visibility="collapsed", format_func=_si_label)
    d, df, src = si_data(sym)
    k = en.si_kpis(df)
    if k:
        chg = k.get("chg_pct")
        cc = DOWN if (chg or 0) > 0 else (UP if (chg or 0) < 0 else MUT)
        cnt = d.get("float") or d.get("so")
        vol, avg = d.get("vol"), d.get("avg_vol")
        tiles = [("Current short interest", f'{_si_fmt_sh(k["shares"])} shares',
                  f'<span style="color:{cc}">{pct(chg, 2)}</span> vs. previous report' if chg is not None else ""),
                 ("Dollar volume sold short", big(k["dollar"]) if k.get("dollar") else "—",
                  f'at {tr(k["price"], 2)} on the record date' if k.get("price") else ""),
                 ("Short interest ratio", f'{tr(k["dtc"], 2)} days to cover' if k.get("dtc") is not None else "—",
                  f'avg. volume {_si_fmt_sh(k["adv"])}' if k.get("adv") else ""),
                 ("Short percent of float", ("≈ " if k.get("pct_est") else "") + f'{tr(k["pct"], 2)}%'
                  if k.get("pct") is not None else "—",
                  f'{"float" if d.get("float") else "shares out"} {_si_fmt_sh(cnt)}' if cnt else ""),
                 ("Last record date", k["date"].strftime("%b %d, %Y"),
                  f'previous {_si_fmt_sh(k["prev"])} shares' if k.get("prev") else ""),
                 ("Today's volume vs. average", f'{tr(100 * vol / avg, 0)}%' if (vol and avg) else "—",
                  f'{_si_fmt_sh(vol)} vs. {_si_fmt_sh(avg)}' if (vol and avg) else "")]
        H('<div class="kpigrid" style="margin:4px 0 10px">' + "".join(
            f'<div class="tile kpitile"><span class="k">{esc(a)}</span><span class="v">{esc(b)}</span>'
            f'<span class="muted small">{c_}</span></div>' for a, b, c_ in tiles) + '</div>')
    rows = [{"t": _ms(i), "sh": _rnd(r["shares"], 0), "dollar": _rnd(r["dollar"], 0), "dtc": _rnd(r["dtc"], 2),
             "pct": _rnd(r["pct"], 2), "e": 1 if r.get("est") else 0, "pe": 1 if r.get("pe") else 0}
            for i, r in df.iterrows()]
    unit = "usd" if any(r_["dollar"] for r_ in rows) else "shares"
    components.html(ch.si_html({"c": _lt_colors(), "sym": sym, "rows": rows, "unit": unit, "h": 330}), height=432)
    via = d.get("via")
    src_txt = {"FINRA": "FINRA consolidated short interest (exchange-listed + OTC, twice a month, published about 7 "
                        "business days after the record date)",
               "Yahoo": "Yahoo Finance (latest two reports — FINRA did not answer)",
               "sample": "sample data (no internet connection)"}.get(via, "saved history (FINRA did not answer)")
    n_est = sum(r_["e"] for r_ in rows)
    chip = src_chip(src)
    if src == "est":
        src_txt = "no report reachable right now (" + (d.get("err") or "no source answered") + ") — estimate only"
        chip = '<span class="srcchip mock">≈ estimate</span>'
    elif src == "none":
        src_txt = "no data: " + (d.get("err") or "no source answered")
    est_txt = ""
    if n_est:
        how = ("typical short-interest levels per period for " + sym if sym in md.SI_BASE else
               "trading volume and share count")
        est_txt = (f'<br><span style="color:{ACCENT}">Lighter bars ({n_est} of {len(rows)} dates) are ≈ estimates:</span> '
                   f'free FINRA / Yahoo feeds often return only the latest reports, so the missing dates since 2021 are '
                   f'modelled from {esc(how)} and scaled to join the latest real report. Real reports always replace '
                   f'them. Tap a year to see its 24 reports.')
    H(f'<div class="muted small" style="margin-top:6px;line-height:1.5">{chip} Source: {esc(src_txt)}.'
      f'{est_txt}<br>'
      f'<span style="opacity:.85">Dollar value = short shares × closing price on the record date (Yahoo) · days to '
      f'cover = short shares ÷ average daily volume (FINRA) · % of float = short shares ÷ float (ETFs: shares '
      f'outstanding) from the same period — the app remembers the share count every day.</span></div>')


def render_lt_vix():
    """v5.16: CBOE Volatility Index (VIX) — aktueller Wert, Veränderung, Zeitrahmen 1D … Max, Kennzahlen."""
    v = md.get_vix()
    chip = ('<span class="srcchip live">● live · Yahoo</span>' if v.get("src") == "real" else
            '<span class="srcchip mock">sample data</span>')
    H(f'<div class="sec-head"><h3>CBOE Volatility Index (VIX)</h3><span style="margin-left:auto">{chip}</span></div>'
      f'<div class="muted" style="margin:-6px 0 8px;line-height:1.45">INDEXCBOE: VIX · the market’s expected 30-day '
      f'swing of the S&amp;P 500 — rises when investors buy protection</div>')
    data = ch.vix_data(v, _lt_colors(), h=180)
    components.html(ch.vix_html(data), height=362)
    H('<div class="muted small" style="margin-top:4px;line-height:1.5">Timeframes switch without reloading the page · '
      'below 15 calm, 15–20 normal, 20–30 elevated, above 30 high fear · intraday times in Chicago time (CT).</div>')


def _quote_box(text, author):
    """v5.17: Zitat-Box im Stil der Fear-&-Greed-Box (gelbe Akzentlinie links, kursiv); feste Mindesthöhe, damit zwei
    Boxen nebeneinander gleich hoch sind."""
    return (f'<div class="lt-quote" style="background:#12171f;border-left:3px solid {WARN};border-radius:8px;'
            f'padding:12px 14px;margin-top:12px;color:#c9d1d9;font-style:italic"><div>“{esc(text)}”</div>'
            f'<div class="muted" style="font-style:normal">— {esc(author)}</div></div>')


def render_lt_quote():
    """v5.17: Zitat-Karte unter Short Interest — Buffett zitiert Munger: die drei Wege, wie Kluge pleitegehen."""
    H(f'<div class="ltq"><div class="ltq-mark">“</div><div class="ltq-kick">On risk</div>'
      f'<div class="ltq-txt">“{esc(md.LT_QUOTE_LEVERAGE)}”</div>'
      f'<div class="ltq-foot"><span class="ltq-by">— Warren Buffett</span><span class="ltq-tags">'
      f'<span class="on">Liquor</span><span class="on">Ladies</span><span class="on">Leverage</span></span></div>'
      f'<div class="ltq-note">CNBC, 2018 — and his punchline: “the first two he just added because they started with '
      f'L — it’s leverage.”</div></div>')


def render_longterm():
    H('<div class="page-title">Long Term</div><div class="muted" style="margin-bottom:12px">Sentiment, sector '
      'earnings, short interest, sectors and a value screen for long-term investing</div>')
    fg = md.get_fear_greed()
    try:      # v5.59: Pulse AI — Fear & Greed wie angezeigt
        ai_note("fg", f'Fear & Greed index now {fg["value"]} = {fg["label"]} (0 extreme fear … 100 extreme greed); '
                      f'history: ' + ", ".join(f'{h_["when"]} {h_["value"]} {h_["label"]}' for h_ in fg["history"]))
    except Exception:
        pass
    with st.container(key="lt_fg_row"):             # v5.17: beide Karten gleich hoch, Zitate auf gleicher Höhe
        l, r = st.columns([1.1, 1], gap="large")
        with l:
            with st.container(border=True, key="lt_fg"):
                H(f'<div class="sec-head"><h3>Fear &amp; Greed Index</h3><span style="margin-left:auto">'
                  f'{src_chip(fg["src"])}</span></div><div class="muted">Which emotion is driving the market right '
                  f'now?</div>')
                plot(gauge(fg["value"], [{"range": [0, 25], "color": DOWN}, {"range": [25, 45], "color": "#F0883E"},
                                         {"range": [45, 55], "color": "#D9C441"},
                                         {"range": [55, 75], "color": "#56B06A"},
                                         {"range": [75, 100], "color": UP}], 240, number=True), key="fg_gauge")
                H(f'<div style="text-align:center;font-size:17px;font-weight:700;margin-top:4px">'
                  f'{esc(fg["label"])}</div>')
                H(_quote_box(fg["quote"], fg["quote_author"]))
        with r:
            with st.container(border=True, key="lt_hist"):
                H('<div class="panel-title">History</div>')
                for h in fg["history"]:
                    hc = DOWN if h["value"] < 45 else ("#D9C441" if h["value"] < 55 else UP)
                    H(f'<div class="stat-row"><span class="lbl">{esc(h["when"])}<br><b style="color:{TXT}">'
                      f'{esc(h["label"])}</b></span><span class="mono" style="font-size:20px;font-weight:700;'
                      f'color:{hc}">{h["value"]}</span></div>')
                H(_quote_box(md.LT_QUOTE_RULE1, "Warren Buffett"))
    with st.container(key="lt_row"):                # v5.16: links Halbleiter + VIX, rechts Short Interest (gleich hoch)
        l2, r2 = st.columns([1, 1], gap="large")
        with l2:
            with st.container(border=True, key="lt_semis"):
                render_lt_semis()
            with st.container(border=True, key="lt_vix"):
                render_lt_vix()
        with r2:
            with st.container(border=True, key="lt_short"):
                render_lt_short()
            with st.container(border=True, key="lt_quote"):    # v5.17: Zitat-Karte als Abschluss der rechten Spalte
                render_lt_quote()
    with st.container(border=True):
        render_sector_block()
    render_sector_map()
    with st.container(border=True):
        vs = md.get_value_stocks()
        H(f'<div class="sec-head"><h3>Cheap Companies (PEG / Forward PE)</h3><span class="muted">Yahoo '
          f'“undervalued large caps” screen · sorted by forward PE, cheapest first</span>'
          f'<span style="margin-left:auto">{src_chip(vs.attrs.get("src"))}</span></div>')
        # v5.27: "Pre / post market" sütunu kaldırıldı (23 saatlik işlem — ayrı seans dışı fiyat yok)
        # v5.48 (Besitzer): fehlende Werte als leere Zelle statt „None“; ganz leere Spalten fallen weg
        vs2 = vs.copy()
        for c_, fm_ in (("PEG", "{:.2f}"), ("Forward PE", "{:.1f}"), ("Profit Margin %", "{:.1f}%"),
                        ("EPS Growth %", "{:+.1f}%")):
            if c_ in vs2.columns:
                vals_ = [fm_.format(float(x)) if en._ok(x) else "" for x in vs2[c_]]
                if any(vals_):
                    vs2[c_] = vals_
                else:
                    vs2 = vs2.drop(columns=c_)
        vs2 = vs2.rename(columns={"Profit Margin %": "Profit margin", "EPS Growth %": "EPS growth"})
        vs2.attrs = dict(vs.attrs)
        table(vs2)


# ======================================================================
# BÖLÜM: SHORT TERM (Swing & Kısa Vade)
# ======================================================================
@st.cache_data(ttl=900, show_spinner="Scanning the universe…")
def run_scan(conds_json, logic, min_match, fetched_key):
    U = md.get_universe_history()
    hist = U["hist"]
    spy = hist.get("SPY")
    emap = md.get_earnings_map()
    edays = md.earnings_days(emap["map"])
    if emap["src"] == "real":  # takvimde yoksa önümüzdeki 3 haftada bilançosu yok demektir
        edays = {t: edays.get(t, en.EARN_FAR) for t in hist}
    return en.scan(hist, json.loads(conds_json), logic, min_match,
                   spy["Close"] if spy is not None else None, edays, md.NAMES)


@st.cache_data(ttl=900, show_spinner=False)
def get_regime(fetched_key):
    hist = md.get_universe_history()["hist"]
    above = [float(df["Close"].iloc[-1]) > float(en.sma(df["Close"], 50).iloc[-1])
             for t, df in hist.items() if t != "SPY" and len(df) >= 50]
    vix = md.get_quotes(["^VIX"]).get("^VIX")
    smp = md.get_sector_month_perf()
    leader = max(smp, key=lambda s: s["change_pct"])["name"] if smp else None
    return en.market_regime(hist.get("SPY"), vix["last"] if vix else None,
                            100 * sum(above) / len(above) if above else None, leader)


def _flt_reset():
    ss.flt_rows = copy.deepcopy(en.DEFAULT_FILTER)
    ss.flt_min = len(en.DEFAULT_FILTER) - 1
    ss.flt_lastN = len(en.DEFAULT_FILTER)
    ss.flt_logic = "AND"
    ss.flt_name = "Trend pullback"
    ss.flt_ver += 1


def cond_editor(rows_key, ver_key, editor_prefix):
    """Ekle / çıkar / değiştir: herhangi bir indikatör, koşul ve eşik."""
    df_in = pd.DataFrame(ss[rows_key], columns=en.COND_COLS)
    edited = st.data_editor(
        df_in, key=f"{editor_prefix}_{ss[ver_key]}", num_rows="dynamic", hide_index=True,
        **_wkw(st.data_editor),
        column_config={
            "Active": st.column_config.CheckboxColumn("Active", default=True, width="small"),
            "Indicator": st.column_config.SelectboxColumn("Indicator", options=en.IND_NAMES, required=True,
                                                         default="RSI (14)", width="medium"),
            "Condition": st.column_config.SelectboxColumn("Condition", options=en.OPS, required=True, default=">",
                                                      width="small"),
            "Compare": st.column_config.SelectboxColumn("Compare", options=en.COMPARE_OPTIONS,
                                                            required=True, default=en.NUM, width="medium",
                                                            help="Number → uses the Value column; or another indicator"),
            "Value": st.column_config.NumberColumn("Value", default=0.0, step=0.1, format="%.2f", width="small"),
        })
    rows = edited.to_dict("records")
    clean = [{k: (None if (isinstance(v, float) and v != v) else v) for k, v in r.items()} for r in rows]
    if en.normalize_conds(clean) != en.normalize_conds(ss[rows_key]) or len(clean) != len(ss[rows_key]):
        ss[rows_key] = [r for r in clean if r.get("Indicator")]
        ss[ver_key] += 1
        st.rerun()


def render_filter_editor(n_active):
    with st.container(border=True):
        H('<div class="sec-head"><h3>Edit filter</h3><span class="muted">Add a row (+), delete one (select the row → '
          'trash can), change the indicator / condition / threshold — the scan updates instantly</span></div>')
        c1, c2, c3 = st.columns([2, 1.3, 1.2], vertical_alignment="bottom")
        with c1:
            st.text_input("Filter name", key="flt_name")
        with c2:
            st.caption("Logic")
            seg("Logic", ["AND", "OR"], "flt_logic", "AND",
                fmt=lambda x: "AND (all / at least N)" if x == "AND" else "OR (any)")
        with c3:
            mx = max(1, n_active)
            ss.flt_min = int(min(max(1, int(ss.flt_min or 1)), mx))
            st.number_input("Minimum matching conditions", min_value=1, max_value=mx, step=1, key="flt_min",
                            disabled=ss.flt_logic != "AND")
        cond_editor("flt_rows", "flt_ver", "flt_ed")
        b1, b2, _ = st.columns([1, 1, 3])
        with b1:
            button("Reset to default", key="flt_reset", on_click=_flt_reset)
        with b2:
            if button("Close", key="flt_close"):
                ss.flt_edit = False
                st.rerun()
        render_saved_filters()
        with st.expander("Indicator glossary"):
            H("".join(f'<div class="stat-row"><span style="width:190px;font-weight:700">{esc(n)}</span>'
                      f'<span class="lbl small">{esc(m["desc"])}</span><span class="chip">{esc(m["group"])}</span></div>'
                      for n, m in en.INDICATORS.items()))


# ---------------------------------------------------------------- kayıtlı filtreler
def flt_snapshot():
    return {"name": (ss.get("flt_name") or "My filter").strip()[:40] or "My filter",
            "rows": copy.deepcopy(en.normalize_conds(ss.flt_rows)),
            "logic": ss.get("flt_logic") or "AND",
            "min": int(ss.get("flt_min") or 1)}


def apply_pending_filter():
    """Kayıtlı filtre yüklemesi — widget'lar çizilmeden önce uygulanır."""
    f = ss.get("flt_pending")
    if not f:
        return
    ss.flt_pending = None
    rows = f.get("rows") or []
    if not isinstance(rows, list) or not rows:
        return
    ss.flt_rows = copy.deepcopy(rows)
    ss.flt_ver = int(ss.get("flt_ver") or 0) + 1
    n_act = sum(1 for r in rows if r.get("Active"))
    ss.flt_lastN = n_act
    for k, v in (("flt_name", str(f.get("name") or "My filter")[:40]),
                 ("flt_logic", f.get("logic") if f.get("logic") in ("AND", "OR") else "AND"),
                 ("flt_min", int(min(max(1, int(f.get("min") or 1)), max(1, n_act))))):
        ss[k] = v
        ss["_last_" + k] = v


def render_saved_filters():
    H('<div style="font-size:12px;font-weight:700;margin:14px 0 4px 0">My saved filters</div>')
    saved = ss.get("saved_filters") or []
    names = [f["name"] for f in saved]
    opts = ["—"] + names
    if ss.get("w_savedflt") not in opts:      # silinen filtre seçili kalmasın
        ss["w_savedflt"] = "—"
    s1, s2, s3 = st.columns([2, 1, 1], vertical_alignment="bottom")
    with s1:
        pick = st.selectbox("Saved filter", opts, key="w_savedflt", label_visibility="collapsed")
    with s2:
        if button("Load", key="flt_load", disabled=pick == "—"):
            f = next((x for x in saved if x["name"] == pick), None)
            if f:
                ss.flt_pending = copy.deepcopy(f)
                st.toast(f"“{pick}” loaded")
                st.rerun()
    with s3:
        if button("Delete", key="flt_del", disabled=pick == "—"):
            ss.saved_filters = [x for x in saved if x["name"] != pick]
            st.toast(f"“{pick}” deleted")
            st.rerun()
    v1, v2 = st.columns([1, 1])
    with v1:
        if button("💾 Save this filter", key="flt_save", primary=True):
            snap = flt_snapshot()
            ss.saved_filters = [x for x in saved if x["name"] != snap["name"]] + [snap]
            del ss.saved_filters[20:]
            st.toast(f"“{snap['name']}” saved")
            st.rerun()
    with v2:
        try:
            st.download_button("⬇ Download as JSON", key="flt_export",
                               data=json.dumps(ss.get("saved_filters") or [], ensure_ascii=False, indent=1),
                               file_name="pulse_filtreler.json", mime="application/json")
        except Exception:
            pass
    if names:
        H('<div class="muted small" style="margin-top:4px">' +
          " · ".join(esc(n) for n in names) + "</div>")
    with st.expander("Restore from JSON"):
        txt = st.text_area("Filter JSON", key="flt_import_txt", height=90,
                           placeholder='[{"name": "...", "rows": [...]}]', label_visibility="collapsed")
        if button("Import", key="flt_import"):
            try:
                data = json.loads(txt or "[]")
                ok = [x for x in data if isinstance(x, dict) and x.get("rows")]
                if not ok:
                    raise ValueError("empty")
                have = {x["name"] for x in ok}
                ss.saved_filters = [x for x in (ss.get("saved_filters") or [])
                                    if x["name"] not in have] + ok
                del ss.saved_filters[20:]
                st.toast(f"{len(ok)} filters imported")
                st.rerun()
            except Exception:
                st.warning("Could not read the JSON — paste the content of the downloaded file exactly as it is.")
        H('<div class="muted small">Filters are kept for the session; if the app restarts you can '
          'restore them with this JSON.</div>')


def _seed_journal(hist):
    out = []
    for t, ago in (("MRVL", 8), ("AMD", 5), ("CRWD", 3)):
        df = hist.get(t)
        if df is None or len(df) < 30:
            continue
        a = en._last(en.atr(df))
        entry = float(df["Close"].iloc[-ago - 1])
        out.append({"t": t, "dir": "LONG", "entry": entry, "stop": entry - 1.5 * a, "target": entry + 3 * a,
                    "atr": a, "date": df.index[-ago - 1].strftime("%Y-%m-%d"), "example": True})
    return out


def opp_chart(df, o):
    d = df.tail(60)
    fig = go.Figure(go.Candlestick(x=d.index, open=d["Open"], high=d["High"], low=d["Low"], close=d["Close"],
                                   increasing_line_color=UP, decreasing_line_color=DOWN, name=o["ticker"]))
    fig.add_hrect(y0=o["entry_lo"], y1=o["entry_hi"], fillcolor="rgba(91,140,255,.14)",
                  line=dict(color="rgba(91,140,255,.5)", width=1))
    for y, c_, lbl in ((o["target"], UP, "Target"), (o["stop"], DOWN, "Stop"), (o["mid"], ACCENT, "Entry")):
        fig.add_hline(y=y, line=dict(color=c_, width=1, dash="dash" if lbl != "Entry" else "dot"),
                      annotation_text=f"{lbl} {tr(y)}", annotation_position="right",
                      annotation_font=dict(color=c_, size=10))
    lo, hi = min(float(d["Low"].min()), o["stop"]), max(float(d["High"].max()), o["target"])
    fig.update_yaxes(range=[lo - (hi - lo) * 0.06, hi + (hi - lo) * 0.06])
    fig.update_layout(xaxis_rangeslider_visible=False)
    rb = _rangebreaks(d.index)
    if rb:
        fig.update_xaxes(rangebreaks=rb)
    return _layout(fig, 230, margin=dict(l=4, r=70, t=6, b=4))


# ======================================================================
# YAPAY ZEKA TRADE FIRSATLARI
# ======================================================================
# ======================================================================
# v4.0 — Short Term: büyük grafik (formasyon çizgileri, order block'lar, yüksek hacimli alım/satım,
#        Unusual Whales dark-pool seviyeleri) + kurumsal akış kutusu + topluluk duyarlılığı
# ======================================================================
ST_OV_DEF = {"patterns": True, "obs": True, "marks": True, "prints": True}
ST_CHART_H = 700
# v4.2: Short Term grafiği ekran yüksekliğine göre büyür (görünür alanın %84'ü), fiyat paneli en az 470 px;
# etiketler sığmazsa en fazla 1180 px'e kadar uzar
ST_CHART_FIT = {"fit": 0.84, "hmax": 1180, "pmin": 470}
PAT_COL = "#F5B544"
# v4.1: her katman kendi rengini kullanır — dikdörtgen formasyonu, order block'lar ve destek-direnç
# bantları kutu olarak çizildiği için birbirinden ayırt edilebilir olmalı.
PAT_COLS = {"rectangle": "#22D3EE", "res_breakout": "#22D3EE", "bull_flag": "#22D3EE", "bull_pennant": "#22D3EE",
            "hs_top": "#F472B6", "triangle_desc": "#F5B544"}   # diğerleri (üçgen …): PAT_COL
CANDLE_COL = {"bull": "#3DDC97", "bear": "#F87171"}           # v5.11: mum formasyonu işaretleri
OB_COL = {"bull": "#A78BFA", "bear": "#F472B6"}


def _pl(pts):
    return [[int(i), float(p)] for i, p in pts]


def _plf(pts):
    """Kesirli bar konumları (basamaklı kanal çizgileri için)."""
    return [[round(float(i), 2), float(p)] for i, p in pts]


def st_overlay(payload, sym, best=None, levels=None, strat=None, params=None):
    """Grafik katmanı ve özet. Hesaplar grafikte görünen barların kendisinden yapılır (aynı konumlar).
    Döner: (ov, info)  info = {'geo', 'obs', 'marks', 'uw', 'df'}"""
    bars = payload.get("bars") or []
    df = pd.DataFrame(bars, columns=["t", "Open", "High", "Low", "Close", "Volume"])
    show = {**ST_OV_DEF, **{k: bool(v) for k, v in (ss.get("st_ov") or {}).items() if k in ST_OV_DEF}}
    ov = {"show": show, "patterns": [], "obs": [], "marks": [], "prints": [], "levels": []}
    info = {"geo": None, "obs": [], "marks": [], "uw": None, "df": df}
    if len(df) < 30:
        return ov, info
    last = len(df) - 1
    daily = str(payload.get("interval") or "1d") == "1d"
    sgeo = []
    if strat in en.STRAT_PARAMS and daily:          # v4.9: hazır strateji — kanallar / direk + bayrak, parça parça etiketli
        try:
            sgeo = en.strategy_geometry(df, strat, params)
        except Exception:
            sgeo = []
        for g_ in sgeo:
            ov["patterns"].append({"label": g_.get("label"), "color": g_["color"],
                                   "at": _plf([g_["at"]])[0] if g_.get("at") else None,
                                   "lines": [{"pts": _plf(ln["pts"]), "dash": bool(ln.get("dash")), "w": ln.get("w", 2)}
                                             for ln in g_.get("lines") or []],
                                   "dots": _plf(g_.get("dots") or []),
                                   "fill": _plf(g_["fill"]) if g_.get("fill") else None,
                                   "soft": bool(g_.get("soft"))})
        info["sgeo"] = sgeo
        if sgeo:      # v5.1: strateji çizimi varken grafik sade kalsın — yalnızca en güçlü bantlar, canlı OB'ler
            ov["zones"] = [z for z in ov.get("zones") or [] if not z.get("weak")][:3]
            ov["obs"] = [o for o in ov.get("obs") or [] if o.get("end") is None][:2]
    geo = en.setup_geometry(df, (best or {}).get("key")) if (best and daily and strat not in en.STRAT_PARAMS) else None
    if geo:
        info["geo"] = geo
        info["pat_col"] = PAT_COLS.get(geo["key"], PAT_COL)
        ov["patterns"].append({"label": geo["label"], "color": info["pat_col"], "at": _pl([geo["at"]])[0],
                               "lines": [dict({"pts": _pl(ln["pts"]), "dash": bool(ln.get("dash")), "w": ln.get("w", 2)},
                                              **({"c": ln["c"]} if ln.get("c") else {}))
                                         for ln in geo["lines"]],
                               "dots": _pl(geo["dots"]), "fill": _pl(geo["fill"]) if geo.get("fill") else None})
    if daily:                     # v5.11: son 3 günlük mumdaki mum formasyonları (bonus) — nokta + etiket
        try:
            cds = en.candle_patterns(df.rename(columns=str), 3)
        except Exception:
            cds = []
        info["candles"] = cds
        for c_ in cds[:3]:
            i_ = int(c_["i"])
            if not 0 <= i_ < len(df):
                continue
            hi_, lo_ = float(df["High"].iloc[i_]), float(df["Low"].iloc[i_])
            y_ = lo_ if c_["kind"] == "bull" else hi_
            ov["patterns"].append({"label": "🕯 " + c_["name"], "color": CANDLE_COL[c_["kind"]], "at": [i_, y_],
                                   "lines": [], "dots": [[i_, y_]], "fill": None, "soft": True})
    x0 = max(0, last - 45)
    # v4.2: işlem planı (seviye / stop / hedefler) ayrı katman — etiketleri fiyat ekseninde, çakışmasız
    for lab, y, c_ in levels or []:
        if en._ok(y):
            ov["levels"].append({"label": lab, "price": float(y), "color": c_, "from": x0})
    obs = en.order_blocks(df)
    info["obs"] = obs
    for o in obs:
        nm = "Bullish order block" if o["kind"] == "bull" else "Bearish order block"
        ov["obs"].append({"kind": o["kind"], "start": o["i"], "lo": o["lo"], "hi": o["hi"], "end": o["end"],
                          "label": nm + (f' · volume {tr(o["vol_x"], 1)}×' if o.get("vol_x") else ""),
                          "short": ("Bull OB" if o["kind"] == "bull" else "Bear OB")
                                   + (f' {tr(o["vol_x"], 1)}×' if o.get("vol_x") else "")})
    marks = en.volume_spikes(df)
    info["marks"] = marks
    ov["marks"] = [{"i": m["i"], "side": m["side"], "label": f'{tr(m["ratio"], 1)}×'} for m in marks]
    if md.uw_token():
        uw = md.get_uw_darkpool(sym)
        info["uw"] = uw
        if uw.get("src") == "uw" and uw.get("levels"):
            top = max(lv["premium"] for lv in uw["levels"]) or 1.0
            for lv in uw["levels"][:5]:
                side = "buy" if lv["buy"] > lv["sell"] * 1.5 else "sell" if lv["sell"] > lv["buy"] * 1.5 else None
                ov["prints"].append({"price": lv["price"], "side": side, "w": lv["premium"] / top, "i": None,
                                     "label": f'Dark pool {big(lv["premium"], "USD")} @ {tr(lv["price"])}',
                                     "short": f'DP {big(lv["premium"], "USD")}'})
    return ov, info


def _bar_date(df, i):
    try:
        return pd.Timestamp(int(df["t"].iloc[int(i)]), unit="ms").strftime("%b %d")
    except Exception:
        return ""


def render_flow_box(sym, info):
    """Order block'lar + yüksek hacimli alım/satımlar + Unusual Whales dark pool özeti."""
    df = info.get("df")
    with st.container(border=True):
        H('<div class="panel-title">Order Blocks &amp; Institutional Activity</div><div class="muted small">'
          'Zones where a strong, high-volume move started, and the bars that traded far above normal volume.</div>')
        obs = info.get("obs") or []
        if obs:
            rows = ""
            for o in obs:
                c_ = OB_COL[o["kind"]]
                rows += (f'<div class="flow-r"><span class="aist" style="color:{c_};background:{c_}22">'
                         f'{"BULLISH OB" if o["kind"] == "bull" else "BEARISH OB"}</span>'
                         f'<span class="mono" style="font-weight:700">{tr(o["lo"])} – {tr(o["hi"])}</span>'
                         f'<span class="muted small">{pct(o["dist"], 1)} from price · since {_bar_date(df, o["i"])}'
                         f'{" · volume " + tr(o["vol_x"], 1) + "×" if o.get("vol_x") else ""}'
                         f' · move {tr(o["move_atr"], 1)} ATR'
                         f'{" · tested " + str(o["tests"]) + "×" if o["tests"] else " · untested"}</span></div>')
            H(f'<div style="margin-top:8px">{rows}</div>')
        else:
            H('<div class="muted small" style="margin-top:8px">No open order block near the price in this window.</div>')
        marks = info.get("marks") or []
        if marks:
            nb = sum(1 for m in marks if m["side"] == "buy")
            ns = len(marks) - nb
            tone = ("accumulation — more high-volume buying than selling" if nb > ns else
                    "distribution — more high-volume selling than buying" if ns > nb else "balanced")
            last5 = sorted(marks, key=lambda m: -m["i"])[:5]
            rows = "".join(
                f'<div class="flow-r"><span class="aist" style="color:{UP if m["side"] == "buy" else DOWN};'
                f'background:{UP_BG if m["side"] == "buy" else DOWN_BG}">{"BUY" if m["side"] == "buy" else "SELL"}'
                f'</span><span class="mono" style="font-weight:700">{tr(m["ratio"], 1)}× volume</span>'
                f'<span class="muted small">{_bar_date(df, m["i"])} · {pct(m["chg"], 1)} on the day · closed in the '
                f'{"upper" if m["side"] == "buy" else "lower"} part of the range</span></div>' for m in last5)
            H(f'<div style="font-size:12px;font-weight:700;margin:10px 0 2px 0">High-volume bars '
              f'<span class="muted" style="font-weight:500">· {nb} buying / {ns} selling → {tone}</span></div>{rows}')
        else:
            H('<div class="muted small" style="margin-top:8px">No bar with at least twice the average volume in '
              'this window.</div>')
        uw = info.get("uw")
        H('<div style="font-size:12px;font-weight:700;margin:10px 0 2px 0">Unusual Whales · dark pool</div>')
        if not md.uw_token():
            H('<div class="muted small">Not connected. Unusual Whales sells this data through a paid API — once you '
              'have a token, add <span class="mono">UNUSUAL_WHALES_TOKEN = "…"</span> to the app\'s Secrets and the '
              'large off-exchange prints appear here and as levels in the chart. Until then the markers above come '
              'from exchange volume only.</div>')
        elif not uw or uw.get("src") == "error":
            H(f'<div class="small" style="color:{WARN}">{esc((uw or {}).get("err") or md.uw_status()["err"] or "No answer from Unusual Whales")}.</div>')
        elif not uw.get("prints"):
            H('<div class="muted small">No large dark-pool prints in the last 5 trading days.</div>')
        else:
            buy = sum(d_["buy"] for d_ in uw["by_day"].values())
            sell = sum(d_["sell"] for d_ in uw["by_day"].values())
            lv = "".join(f'<div class="flow-r"><span class="mono" style="font-weight:700">{tr(x["price"])}</span>'
                         f'<span class="muted small">{big(x["premium"], "USD")} in {x["n"]} prints</span></div>'
                         for x in uw["levels"][:4])
            H(f'<div class="muted small">Last 5 trading days, prints ≥ $250k: <b style="color:{SOFT}">'
              f'{big(uw["total"], "USD")}</b> · at / above the ask <b style="color:{UP}">{big(buy, "USD")}</b> · '
              f'at / below the bid <b style="color:{DOWN}">{big(sell, "USD")}</b></div>{lv}')


SENT_COL = {"Bullish": UP, "Bearish": DOWN, "Neutral": NEU, "Not enough posts": MUT}
HYPE_COL = {"Extreme": DOWN, "Elevated": WARN, "Normal": ACCENT, "Low": MUT, "Unknown": MUT}


HYPE2_COL = {"Viral": "#FF4D6D", "High": "#FF8A3D", "Elevated": "#F5B544", "Normal": ACCENT, "Quiet": MUT,
             "Unknown": MUT}
NTYPE_COL = {"News": ACCENT, "Press release": "#A78BFA", "Blog / analysis": "#22D3EE", "Filing": "#F5B544"}
NEWS_NOTE = {"av": "not connected — a free Alpha Vantage key (ALPHAVANTAGE_API_KEY in Secrets) adds scored "
                   "news sentiment",
             "brave": "not connected — a Brave Search key (BRAVE_SEARCH_KEY in Secrets) adds web news search and "
                      "filters X posts when the X API is closed",
             "finnhub": "not connected — FINNHUB_API_KEY in Secrets adds Finnhub company news",
             "x_web": "not connected — with BRAVE_SEARCH_KEY in Secrets, X posts are found by web search when the "
                      "X API is closed"}


def _sbar(score, col, h=8):
    pos = max(0.0, min(100.0, (float(score or 0) + 100) / 2))
    return (f'<div class="sent-bar" style="height:{h}px"><span class="sent-mid"></span><span class="sent-dot" '
            f'style="left:{pos:.1f}%;background:{col}"></span></div>')


def render_market_pulse(sym):
    """v4.2: genel piyasa duyarlılığı (haber + topluluk → Bullish / Bearish / Neutral) ve ayrı hype göstergesi."""
    mp = md.get_market_pulse(sym)
    ov, hy, nw, so = mp["overall"], mp["hype"], mp["news"], mp["social"]
    lvl = hy.get("level") or "Unknown"
    hc = HYPE2_COL.get(lvl, MUT)
    if hy.get("viral") or lvl in ("Viral", "High"):
        top = " · ".join(d["text"] for d in (hy.get("drivers") or [])[:2])
        H(f'<div class="hype-banner{" viral" if lvl == "Viral" else ""}" style="--hc:{hc}">'
          f'<span class="hb-ic">{"🔥" if lvl == "Viral" else "⚡"}</span>'
          f'<span><b>{esc(lvl.upper())} BUZZ</b> — {esc(sym)} is drawing unusual attention right now'
          f'{": " + esc(top) if top else ""}</span></div>')
    with st.container(border=True, key=f"mpulse_{sym}"):
        c1, c2 = st.columns([1.15, 1], gap="medium")
        with c1:
            lab = ov.get("label") or "Not enough data"
            col = SENT_COL.get(lab, MUT)
            H(f'<div style="display:flex;justify-content:space-between;align-items:center;gap:8px">'
              f'<span class="panel-title">Market Sentiment</span>'
              f'<span class="earn-v" style="color:{col};background:{col}22;border-color:{col}66">{esc(lab.upper())}'
              f'</span></div><div class="muted small">News + community for {esc(sym)} in one score · rescanned '
              f'every 10 minutes · last scan {esc(mp.get("checked") or "—")}</div>')
            if mp.get("src") != "real":
                H('<div class="muted small" style="margin-top:8px">No news or community source answered right now. '
                  'Every source is retried automatically.</div>')
            else:
                sc = float(ov.get("score") or 0)
                H(_sbar(sc, col, 9)
                  + f'<div style="display:flex;justify-content:space-between;font-size:10.5px" class="muted">'
                    f'<span>Bearish −100</span><span style="color:{col};font-weight:800;font-size:15px">{sc:+.0f}'
                    f'</span><span>+100 Bullish</span></div>')
                rows = ""
                for nm, part, w, unit in (("News", nw, ov.get("w_news", 0), "articles"),
                                          ("Community", so, ov.get("w_social", 0), "posts")):
                    pl = part.get("label") or "—"
                    pc = SENT_COL.get(pl, MUT)
                    rows += (f'<div class="mp-sub"><span class="mp-k">{nm}</span>'
                             f'<span class="mp-bar">{_sbar(part.get("score", 0), pc, 6)}</span>'
                             f'<span class="mono" style="color:{pc};font-weight:800;min-width:34px;text-align:right">'
                             f'{float(part.get("score") or 0):+.0f}</span>'
                             f'<span class="muted" style="font-size:10.5px;min-width:118px">{int(part.get("n") or 0)} '
                             f'{unit} · weight {float(w or 0) * 100:.0f}%</span></div>')
                conf = ov.get("conf") or "Low"
                H(f'<div style="margin-top:6px">{rows}</div><div class="muted" style="font-size:10.5px;margin-top:4px">'
                  f'Confidence: <b>{esc(conf)}</b>'
                  + (" — news and community agree" if ov.get("agree") else
                     " — news and community point different ways" if ov.get("w_news") and ov.get("w_social")
                     else "") + '</div>')
        with c2:
            hs = hy.get("score")
            H(f'<div style="display:flex;justify-content:space-between;align-items:center;gap:8px">'
              f'<span class="panel-title">Hype</span>'
              f'<span class="earn-v{" hype-pulse" if lvl in ("Viral", "High") else ""}" style="color:{hc};'
              f'background:{hc}22;border-color:{hc}66">{esc(lvl.upper())}</span></div>'
              f'<div class="muted small">Excitement and viral spread — separate from bullish / bearish</div>')
            if hs is None:
                H('<div class="muted small" style="margin-top:8px">No attention data yet (Reddit rank, news flow, '
                  'X and StockTwits activity). Retried automatically.</div>')
            else:
                segs = "".join(f'<span style="background:{HYPE2_COL[k]};opacity:{1 if hs >= lo else .18}"></span>'
                               for k, lo in (("Quiet", 0), ("Normal", 22), ("Elevated", 42), ("High", 62),
                                             ("Viral", 80)))
                H(f'<div class="hype-meter">{segs}<i style="left:{max(0, min(100, hs)):.0f}%"></i></div>'
                  f'<div style="display:flex;justify-content:space-between;font-size:10.5px" class="muted">'
                  f'<span>quiet</span><span style="color:{hc};font-weight:800;font-size:15px">{int(hs)}/100</span>'
                  f'<span>viral</span></div>')
                H('<div style="margin-top:4px">' + "".join(
                    f'<div class="hy-d"><span class="hy-s" style="color:{HYPE2_COL["Viral"] if d["score"] >= 80 else HYPE2_COL["High"] if d["score"] >= 62 else HYPE2_COL["Elevated"] if d["score"] >= 42 else MUT}">'
                    f'{int(d["score"])}</span><span>{esc(d["text"])}</span></div>'
                    for d in (hy.get("drivers") or [])[:5]) + '</div>')
    return mp


def render_sentiment_box(sym, mp=None):
    """Haberler + topluluk ayrıntıları: canlı haber akışı (tür etiketiyle), topluluk sayıları, kaynak durumu."""
    mp = mp or md.get_market_pulse(sym)
    s, nw = mp["social"], mp["news"]
    with st.container(border=True):
        H(f'<div style="display:flex;justify-content:space-between;align-items:center;gap:8px">'
          f'<span class="panel-title">Live News &amp; Community</span>'
          f'<span class="muted small">{int(nw.get("n24") or 0)} articles in 24 h</span></div>')
        # ---- haber akışı
        items = [i for i in (nw.get("items") or []) if i.get("title")][:7]
        if items:
            tcount = nw.get("types") or {}
            H('<div class="ntypes">' + "".join(
                f'<span style="color:{NTYPE_COL[k]};border-color:{NTYPE_COL[k]}55">{esc(k)} {int(tcount.get(k, 0))}'
                f'</span>' for k in md.NEWS_TYPES if tcount.get(k)) + '</div>')
            H("".join(
                f'<a class="sent-post" target="_blank" rel="noopener" href="{esc(i["url"])}">'
                f'<span style="flex:none;width:11px;text-align:center;color:{UP if i["sent"] > 0 else DOWN if i["sent"] < 0 else MUT}">'
                f'{"▲" if i["sent"] > 0 else "▼" if i["sent"] < 0 else "•"}</span>'
                f'<span class="ntag" style="color:{NTYPE_COL.get(i["type"], MUT)}">{esc(i["type"].split(" ")[0])}</span>'
                f'<span class="sp-t">{esc(i["title"])}</span><span class="muted" style="flex:none;font-size:10.5px">'
                f'{esc(i["source"])[:22]} · {esc(i.get("age") or "")}</span></a>' for i in items))
        else:
            H('<div class="muted small" style="margin-top:6px">No fresh news found for this company in the last 7 '
              'days.</div>')
        # ---- topluluk
        hy = s.get("hype") or {}
        tiles = []
        if s.get("src") == "real":
            sl = s.get("label") or "Not enough posts"
            tiles.append(("Community", f'<span style="color:{SENT_COL.get(sl, MUT)}">{float(s.get("score") or 0):+.0f}'
                                       f'</span>', f'{s.get("bull", 0)} bull · {s.get("bear", 0)} bear'))
        if hy.get("mentions") is not None:
            ch_ = hy.get("change_pct")
            tiles.append(("Reddit mentions · 24h", tr(hy["mentions"], 0),
                          (pct(ch_, 0) + " vs the day before") if en._ok(ch_) else ""))
        if hy.get("rank") is not None:
            rp = hy.get("rank_prev")
            tiles.append(("Reddit rank", f'#{int(hy["rank"])}', (f'was #{int(rp)}' if en._ok(rp) else "") or ""))
        if hy.get("x_mentions") is not None:
            tiles.append(("X posts · 7d", tr(hy["x_mentions"], 0),
                          f'{tr(hy.get("x_last24h"), 0)} in 24h' if en._ok(hy.get("x_last24h")) else ""))
        if hy.get("watchers") is not None:
            tiles.append(("StockTwits watchers", big(hy["watchers"], ""), ""))
        if tiles:
            H('<div class="sent-tiles">' + "".join(
                f'<div class="tile"><span class="k">{k}</span><span class="v" style="font-size:15px">{v}</span>'
                f'<span class="muted" style="font-size:10.5px">{esc(sub)}</span></div>' for k, v, sub in tiles)
              + '</div>')
        top = [p for p in (s.get("top") or []) if p.get("url")][:3]
        if top:
            H('<div style="font-size:12px;font-weight:700;margin:8px 0 2px 0">Most discussed</div>' + "".join(
                f'<a class="sent-post" target="_blank" rel="noopener" href="{esc(p["url"])}">'
                f'<span style="color:{UP if p["sent"] > 0 else DOWN if p["sent"] < 0 else MUT}">'
                f'{"▲" if p["sent"] > 0 else "▼" if p["sent"] < 0 else "•"}</span>'
                f'<span class="sp-t">{esc(p["title"])}</span><span class="muted" style="flex:none;font-size:10.5px">'
                f'{esc(p["src"])}{" · r/" + esc(p["sub"]) if p.get("sub") else ""}</span></a>' for p in top))
        # ---- kaynaklar
        with st.expander("Sources & status", expanded=False):
            rows = ""
            for key, v in (nw.get("sources") or {}).items():
                if v.get("ok"):
                    rows += (f'<div class="flow-r"><span style="font-weight:700;min-width:120px">{esc(v["name"])}'
                             f'</span><span class="muted small">{int(v.get("n") or 0)} relevant articles</span></div>')
                else:
                    msg = v.get("err") or "no answer"
                    msg = NEWS_NOTE.get(key, msg) if msg == "not connected" else msg
                    rows += (f'<div class="flow-r"><span style="font-weight:700;min-width:120px">{esc(v["name"])}'
                             f'</span><span class="muted small">{esc(msg)}</span></div>')
            srcs = s.get("sources") or {}
            for key in ("reddit", "stocktwits", "x", "x_web", "fh_twitter", "fh_reddit"):
                v = srcs.get(key)
                if not v:
                    continue
                if v.get("ok"):
                    lc = SENT_COL.get(md.sentiment_label(v["score"], v["n"]), MUT)
                    unit = "posts" if v.get("kind") == "posts" else "mentions"
                    rows += (f'<div class="flow-r"><span style="font-weight:700;min-width:120px">{esc(v["name"])}</span>'
                             f'<span class="mono" style="color:{lc};font-weight:700">{v["score"]:+.0f}</span>'
                             f'<span class="muted small">{v["n"]} {unit} ({v.get("last24h", 0)} in 24h) · {v["bull"]} '
                             f'bullish / {v["bear"]} bearish</span></div>')
                else:
                    msg = v.get("err") or "no answer"
                    if msg == "not connected":
                        msg = {"x": "not connected — X has no free read access; with a paid X API key add "
                                    "X_BEARER_TOKEN to Secrets",
                               "fh_twitter": "not connected — a Finnhub key (FINNHUB_API_KEY in Secrets) also "
                                             "delivers X and Reddit sentiment without the X API"}.get(key, NEWS_NOTE.get(key, msg))
                    rows += (f'<div class="flow-r"><span style="font-weight:700;min-width:120px">{esc(v["name"])}</span>'
                             f'<span class="muted small">{esc(msg)}</span></div>')
            ag = []
            if (md.get_reddit_trending() or {}).get("src") == "real":
                ag.append("ApeWisdom (Reddit mention ranks)")
            if (md.get_wsb_top() or {}).get("src") == "real":
                ag.append("Tradestie (r/wallstreetbets top-50)")
            if (md.get_stocktwits_trending() or {}).get("src") == "real":
                ag.append("StockTwits trending list")
            H(rows + (f'<div class="muted small" style="margin-top:6px">Aggregators answering: {esc(", ".join(ag))}'
                      f'</div>' if ag else ""))
            H('<div class="muted" style="font-size:10.5px;margin-top:6px">News score: every headline is scored for '
              'phrases such as "beats estimates", "raises guidance", "downgrade", "cuts outlook", "probe" (Alpha '
              'Vantage articles add their own model score), weighted by freshness (half-life ≈ 1 day) and type — '
              'press releases count a little less because companies write them. 8-K filings are read by item '
              '(e.g. 2.05 restructuring, 4.02 restated financials). Community score: bullish minus bearish posts '
              'weighted by likes and comments. Overall = both, weighted by how much data each side has; ≥ +15 '
              'Bullish, ≤ −15 Bearish. Hype is separate: Reddit rank and mention growth, the WSB top-50, news flow '
              'versus its 7-day pace (Google News and the other feeds), and X / StockTwits message speed. A mood '
              'reading, not a trade signal.</div>')


def _pulse_section(sym, info):
    """Short Term: genel duyarlılık + hype (tam genişlik), altında kurumsal akış ve haber / topluluk."""
    mp = render_market_pulse(sym)
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        render_flow_box(sym, info)
    with c2:
        render_sentiment_box(sym, mp)


def strat_legend(key, params=None):
    """Grafiğin altındaki renk açıklaması — stratejinin kural adımlarıyla aynı renkler."""
    P = en.strat_params(key, params)
    sw = lambda c_: f'<span class="ovsw" style="background:{c_}"></span>'
    if key == "donchian2":
        return (f'{sw(en.C_TREND)} {P["n_trend"]}-day high = direction · {sw(en.C_ENTRY)} {P["n_entry"]}-day high = '
                f'buy trigger · {sw(en.C_STOP)} dashed {P["n_exit"]}-day low = trailing stop · {sw(en.C_ON)} shaded '
                f'= direction is on · green / red dots = simulated buys / sells of the rule · ')
    if key == "ichimoku":
        return (f'{sw("#8D96A5")} Kumo (cloud) · {sw("#5B8CFF")} Tenkan · {sw(en.C_ENTRY)} Kijun = stop & trail · '
                f'{sw(en.C_ON)} / {sw(en.C_STOP)} dots = fresh breakouts long / short · ')
    if key == "wavetrend":
        return (f'{sw("#8B9CF8")} Nadaraya-Watson envelope · {sw(en.C_ENTRY)} dashed mid-line = TP1 · {sw(en.C_ON)} '
                f'dots = WaveTrend cross at the band · {sw(en.C_STOP)} dashed = stop · ')
    if key == "divergence":
        return (f'{sw(en.C_ON)} / {sw(en.C_STOP)} lines = bullish / bearish divergence between two swings (dashed = '
                f'mostly hidden), the label lists the indicators · dot = signal candle · dashed levels = stop, TP1 '
                f'(neckline) and TP2 of the latest signal · ')
    return (f'{sw(en.C_POLE)} advance (flagpole) · {sw(en.C_FLAG)} flag box · {sw(en.C_ENTRY)} dashed base high = '
            f'buy trigger · {sw(en.C_STOP)} dashed = stop below the flag · ')


def render_st_focus(sym, name="", best=None, levels=None, chip="", back="ai", strat=None, params=None):
    """Seçili şirket: büyük grafik (katmanlarla) + kurumsal akış + topluluk duyarlılığı."""
    anchor("stchart")
    info = {"obs": [], "marks": [], "uw": None, "df": None}
    with st.container(border=True):
        h1, h2 = st.columns([2.2, 2.6], vertical_alignment="center")
        with h1:
            H(f'<div style="display:flex;align-items:center;gap:11px">{avatar(sym, 38)}'
              f'<div style="min-width:0"><a class="plain" target="_self" href="{link(sec="Markets", sym=sym)}">'
              f'<b style="font-size:18px">{esc(sym)}</b></a> {chip}'
              f'<div class="muted small">{esc(name or md.company_name(sym))} · '
              f'<a target="_self" href="{link(f=back)}" style="color:{ACCENT};'
              f'text-decoration:none">↑ back to the list</a></div></div></div>')
        with h2:
            cur = {**ST_OV_DEF, **(ss.get("st_ov") or {})}
            t = st.columns(4)
            new = {}
            for col_, (k, lab, hlp) in zip(t, (
                    ("patterns", "Pattern", "Draws the setup from the table — the pattern with its pivots, or the "
                                            "strategy's channels / flagpole and flag — plus the plan levels."),
                    ("obs", "Order blocks", "Last opposite candle before a strong, high-volume move — the zone "
                                            "stays until price closes through it."),
                    ("marks", "Volume buys / sells", "Bars with at least twice the 20-bar average volume: ▲ bought "
                                                     "(closed high), ▼ sold (closed low)."),
                    ("prints", "Dark pool", "Unusual Whales: price levels with the largest off-exchange prints "
                                            "(needs an API token)."))):
                with col_:
                    if f"w_stov_{k}" not in ss:
                        ss[f"w_stov_{k}"] = bool(cur.get(k, True))
                    new[k] = bool(st.checkbox(lab, key=f"w_stov_{k}", help=hlp))
            if new != ss.get("st_ov"):
                ss.st_ov = new
        lb, tf = range_controls("w_stlb", "w_sttf")

        def _ov(payload):
            ov, inf = st_overlay(payload, sym, best, levels, strat, params)
            info.update(inf)
            return ov
        render_big_chart(sym, tf, height=ST_CHART_H, tf_key="w_sttf", lb=lb, ov_fn=_ov, comp_key="pulse_chart_st",
                         fit=ST_CHART_FIT)
        g = info.get("geo")
        is_st = strat in en.STRAT_PARAMS
        H(f'<div class="muted small" style="margin-top:4px">'
          + ((f'<b style="color:{TXT}">{esc(en.strat_info(strat, params)["name"])}</b> is drawn on the chart: '
              + strat_legend(strat, params)) if is_st and info.get("sgeo") else
             (f'<b style="color:{info.get("pat_col", PAT_COL)}">{esc(g["label"])}</b> is drawn with its pivot '
              f'points. ' if g else
              (('The strategy is drawn on daily candles — switch the candle interval back to Daily to see it. '
                if is_st else
                'The pattern is drawn on daily candles — switch the candle interval back to Daily to see it. ')
               if best and tf != "1d" else "")))
          + f'<span class="ovkey" style="color:{UP}">▲</span>/<span class="ovkey" style="color:{DOWN}">▼</span> '
            f'bought / sold on ≥ 2× average volume · '
            f'<span class="ovsw" style="background:{OB_COL["bull"]}"></span>'
            f'<span class="ovsw" style="background:{OB_COL["bear"]}"></span> hatched boxes = order blocks · '
            f'<span class="ovsw" style="background:{PAT_COLS["rectangle"]}"></span> rectangle pattern · '
            f'<span class="ovsw" style="background:{PAT_COL}"></span> other patterns · '
            f'<span class="ovsw" style="background:{UP}"></span><span class="ovsw" style="background:{DOWN}"></span> '
            f'support / resistance zones · dotted lines = dark-pool levels (Unusual Whales) · '
            f'plan levels (Level / Stop / TP1 / TP2) are tagged on the price axis; labels that sit close together '
            f'are spread apart and linked to their level.</div>')
    pulse_live(sym, info)          # v4.2: sayfa açıkken 10 dakikada bir kendiliğinden yeniden taranır


AI_STATE_STYLE = {"breakout": (UP, UP_BG, "BREAKOUT"), "retest": (ACCENT, ACC_BG, "RETEST"),
                  "forming": (WARN, WARN_BG, "FORMING"), "armed": (WARN, WARN_BG, "ARMED"),
                  "running": (VIOLET, "rgba(167,139,250,.14)", "IN TREND"),
                  "cloud_in": ("#22D3EE", "rgba(34,211,238,.13)", "STAGE 1"),     # v5.3: kademeli Ichimoku
                  "aging": ("#FB923C", "rgba(251,146,60,.14)", "AGING"),          # v5.6: 4–10. mum
                  "late": (MUT, NEU_BG, "NO SIGNAL"),                             # v5.6: >10. mum
                  "watch": (MUT, NEU_BG, "WATCHING")}
# v5.6: Ichimoku tahtasında kırılım kademeleri kullanıcının diliyle — taze kırılım "STRONG · ARMED"; sinyal var ama
# piyasa kuralı / Kijun mesafesi engelliyorsa "ON HOLD" (diğer stratejilerdeki "ARMED" = tetik öncesi ile karışmasın)
ICHI_STATE_LABEL = {"breakout": "STRONG · ARMED", "armed": "ON HOLD", "retest": "KIJUN BOUNCE"}
ST_STATE_RANK = {"breakout": 0, "retest": 1, "cloud_in": 1, "forming": 2, "armed": 2, "aging": 3, "running": 3,
                 "late": 4, "watch": 5}


def state_style(b, strat=None):
    """Durum rozeti (renk, zemin, metin) — Ichimoku için kendi etiketleri."""
    stt = (b or {}).get("state")
    fg, bg, lab = AI_STATE_STYLE.get(stt, (MUT, NEU_BG, "—"))
    if (strat or (b or {}).get("key")) == "ichimoku" and stt in ICHI_STATE_LABEL:
        lab = ICHI_STATE_LABEL[stt]
    return fg, bg, lab
ICHI_MODE_LABEL = {"classic": "Kumo breakout + Kijun trail", "staged": "Staged Kumo entry (⅓ + ⅔)"}
STRAT_SEG = {"ai": "🤖 Pattern breakout", "donchian2": "📈 Double Donchian", "flag": "🚩 Flag after advance",
             "ichimoku": "☁️ Ichimoku", "wavetrend": "🌊 WaveTrend + NW", "divergence": "🔀 Divergence",
             "pairs": "⚖️ Pairs", "rotation": "🔄 Rotation"}
ST_PAGES = list(en.STRAT_KEYS) + ["pairs", "rotation"]          # v5.8: çift ve rotasyon kendi sayfalarıyla
CK_ICON = {"ok": ("✓", UP), "warn": ("~", WARN), "bad": ("✕", DOWN), "na": ("·", MUT)}
C15_STYLE = {"confirmed": (UP, UP_BG), "pending": (WARN, WARN_BG),
             "failed": (DOWN, DOWN_BG), "no data": (MUT, NEU_BG)}


# ======================================================================
# v5.58 — Backtest-Regeln 2026/27 (Auswertung von 11 Studien) · nur Scanner, Plan und Journal; Bots unverändert
# ======================================================================
BT26_TONE = {"calm": (UP, UP_BG), "caution": (WARN, WARN_BG), "stress": (DOWN, DOWN_BG), "na": (MUT, NEU_BG)}
BT26_VK = {"entry": (UP, "Entry"), "prov": (WARN, "Provisional"), "wait": ("#FB923C", "Wait"),
           "block": (DOWN, "Paused"), "hold": (VIOLET, "In trend"), "watch": (MUT, "Setup"), "none": (MUT, "")}
BT26_GOLD, BT26_MINT = "#D9B877", "#6EE7B7"
BT26_RULES = [
    ("Volatility gate", "VIX below VIX3M and above 10-day realized volatility (eVRP > 0) → full size · eVRP ≤ 0 → ½ "
                        "· VIX above VIX3M → no new longs · VIX above 30 → at most ½.",
     "Best rule family of 496 tested on SPY; cut the max drawdown from −32% to −15%.", "all stock strategies"),
    ("Fakeout buffer & chase guard", "Enter only 0.25–1.5 ATR beyond the pattern line, or on the retest of it — "
                                     "closer = fakeout risk, further = wait for the pullback. The breakout candle "
                                     "closes in the upper half of its range (shorts: lower half).",
     "ATR-buffered breakouts kept drawdowns lower; volume- and body-weighted signals gave fewer, cleaner entries.",
     "pattern breakout"),
    ("15-minute timing", "A break in the first hour counts most, after two hours less. A retest within 15 min that "
                         "holds is fine; a retest slower than 60 min waits for a new push.",
     "QQQ 2017–2024: 69% continuation after fast retests, 26% after slow ones.", "pattern breakout"),
    ("Daily candle", "While the US session runs, a fresh daily signal is provisional — final in the closing window "
                     "(last 30 min) or once the 15-minute chart confirms it.",
     "Same-bar fills inflated one backtest from 14× to 6,095× — decide on closed bars only.", "all stock strategies"),
    ("Stop & size", "Stop at least 1 ATR away (stop-run guard); risk 1% of the account × the volatility size; "
                    "shorts at half size.",
     "Long-short versions were clearly weaker than long-only; tight stops get run by noise.", "all stock strategies"),
    ("Time stop", "No TP1 within 10 trading days → exit at the close. Trend strategies (Double Donchian, "
                  "Ichimoku) keep trailing without a time limit.",
     "Confirmation plus a finite holding period helped pattern trades.", "strategies with targets"),
]
BT26_FIND = [
    ("Strengths", UP, [
        "Volatility state filters ranked #1 and #3 of 496 rules on SPY (VIX term structure: Sharpe 0.94).",
        "eVRP + VIX term structure lifted Sharpe from 0.48 to 0.87 and cut the max drawdown from −32% to −15%.",
        "Bull flags with a 0.5 ATR breakout buffer: Sharpe 1.45, max drawdown −7.6% (only 28 trades).",
        "Volume-price MACD on QQQ: win rate 61% → 81%, max drawdown −11.9% → −7.4%."]),
    ("Weaknesses", DOWN, [
        "None of 496 rules beat buy-and-hold out of sample after costs — timing improves the path, not the end value.",
        "Long-short is much weaker: EMA 20/50 Sharpe 0.63 long-only vs 0.15 long-short.",
        "Grid and Bayesian parameter tuning found no real edge after the reality check (data snooping).",
        "Removing the best 3 of 190 trades turned +117.7% into a loss; a 13-filter stack traded zero times."]),
    ("False signals", "#FB923C", [
        "QQQ breakout retests: 18.7% failed, 35.2% stayed undecided within 60 minutes.",
        "The further price ran before the retest, the lower the continuation (54.6% → 22.6%).",
        "Plain 50-bar range breakouts: Sharpe 0.11; Bollinger squeeze breakouts: −71.8% max drawdown.",
        "Donchian breakouts whipsaw in low-ATR phases; fakeouts and stop-runs are normal, not rare."]),
    ("Drawdowns", WARN, [
        "Same-bar fills showed an 18.9% max drawdown where the honest figure was 44.7%.",
        "The VIX contango filter still lost −30% and did not protect in the 2022 inflation bear.",
        "VIX-scaled sizing raised CAGR to 16.3% but the max drawdown back to −31% (2020 give-back).",
        "12 losers in a row at a 40.5% win rate — size by risk, never by conviction."]),
    ("Time & session", ACCENT, [
        "82% of QQQ opening-range breakouts came in the first 30 minutes of the session.",
        "Follow-through 0.71% for breaks before 10:00 ET vs 0.48% after 10:30 ET.",
        "Retest within 10 min → 69% continuation, after 60 min → 26% — in every regime 2017–2024.",
        "Signals 15 min before the close with fills at the close or the next open kept the tests honest."]),
]
BT26_DROP = ["Short-dated NDX straddle calendar — an options trade, not a stock-scanner rule",
             "KAMA z-score mean reversion — no edge after the reality check",
             "Weekly Heikin-Ashi state engine — 13–14 trades, one window only",
             "Per-symbol parameter tuning and stacking more filters",
             "Hour blacklists and day-of-week rules — not significant (p = 0.56)"]
BT26_SRC = ["Zarattini, Mele & Aziz (2025) · The Volatility Edge — VIX ETNs",
            "Panchal (2026) · 525 CMT Level 2 strategies on SPY / SPX",
            "Pineda (2026) · Anatomy of the retest in the QQQ opening-range breakout",
            "Kamat (2026) · Hour-aware adaptive risk management",
            "Chan & Lopes (2026) · Look-ahead bias has no deflator",
            "Poluri (2026) · Donchian breakout with ATR risk management",
            "Wang, Lin, Zhang, Zheng & Lin (2026) · Volume-price-adjusted MACD",
            "Mariani (2025) · KAMA with bootstrap and Bayesian optimization",
            "Abdulazeez (2026) · BRSE across weekly candle representations",
            "Rhoads (2026) · Short-dated NDX calendar spread system",
            "Bloch (2025) · A course on systematic trading with RMA"]
BT26_CSS = """<style>
.bt26{position:relative;background:linear-gradient(180deg,#14130f 0%,#111317 42%);border:1px solid #2a2619;
 border-radius:14px;padding:14px 16px 12px;margin:4px 0 14px 0;overflow:hidden}
.bt26:before{content:"";position:absolute;left:0;top:0;right:0;height:2px;
 background:linear-gradient(90deg,#D9B877,#6EE7B7 60%,transparent)}
.bt26-hd{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.bt26-k{font-size:11px;font-weight:800;letter-spacing:.09em;text-transform:uppercase;color:#D9B877}
.bt26-t{font-size:16px;font-weight:800;color:#ECEEF1}
.bt26-chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
.bt26-chip{display:flex;flex-direction:column;gap:2px;border-radius:10px;padding:7px 11px;min-width:150px;
 background:#0C0D10;border:1px solid #22262D;flex:1 1 180px}
.bt26-chip b{font-size:13px}
.bt26-chip span{font-size:11px;color:#8D96A5;line-height:1.35}
.bt26-ap{font-size:11.5px;color:#A3ABB8;margin-top:9px;line-height:1.5}
.bt26-ap b{color:#6EE7B7}
.bt26-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:10px;margin:4px 0 12px}
.bt26-tile{background:#0C0D10;border:1px solid #22262D;border-left:3px solid #D9B877;border-radius:10px;
 padding:10px 12px}
.bt26-tile .n{font-size:13px;font-weight:800;color:#ECEEF1}
.bt26-tile .r{font-size:12px;color:#C4CAD4;margin-top:4px;line-height:1.45}
.bt26-tile .e{font-size:11px;color:#8D96A5;margin-top:6px;line-height:1.4}
.bt26-tile .w{display:inline-block;font-size:10px;font-weight:700;color:#6EE7B7;background:rgba(52,211,153,.10);
 border-radius:999px;padding:2px 8px;margin-top:7px}
.bt26-f{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:10px;margin-bottom:12px}
.bt26-f > div{background:#0C0D10;border:1px solid #22262D;border-radius:10px;padding:10px 12px}
.bt26-f h4{margin:0 0 6px 0;font-size:12px;letter-spacing:.06em;text-transform:uppercase}
.bt26-f ul{margin:0;padding-left:16px}
.bt26-f li{font-size:12px;color:#C4CAD4;line-height:1.45;margin-bottom:4px}
.bt26-src{font-size:11px;color:#8D96A5;line-height:1.6}
.bt26-v{font-weight:700;white-space:nowrap}
.bt26-rows .ck-row{align-items:flex-start}
.bt26-note{font-size:11px;color:#8D96A5;line-height:1.4;margin:-2px 0 6px 30px}
</style>"""


@st.cache_data(ttl=600, show_spinner=False)
def bt26_context(token):
    """Volatilitätsregime (SPY, VIX, VIX3M) — eine Abfrage je 10 Minuten; Quelle für den Chip."""
    try:
        b = md.get_daily_batch(("SPY", "^VIX", "^VIX3M")) or {}
    except Exception:
        b = {}
    v = en.vol_regime(b.get("SPY"), b.get("^VIX"), b.get("^VIX3M"))
    srcs = [b[k].attrs.get("src", "real") for k in ("^VIX", "^VIX3M") if k in b]
    v["src"] = "none" if not srcs else ("real" if all(s_ == "real" for s_ in srcs) else "mock")
    return v


def bt26_session():
    """US-Sitzung jetzt (New York) mit Feiertagen / verkürzten Tagen aus dem Börsenkalender."""
    now = pd.Timestamp.now(tz="America/New_York")
    try:
        hrs = md.us_hours(now.tz_localize(None).normalize())
    except Exception:
        hrs = "auto"
    return en.session_state(now, hrs)


def bt26_counts(rows):
    n = {}
    for r in rows or []:
        k = (r.get("bt") or {}).get("vk")
        if k:
            n[k] = n.get(k, 0) + 1
    return n


def bt26_count_line(rows):
    """Eine Zeile unter dem Trichter: wie viele Treffer die Regeln als Einstieg, Warten … einstufen."""
    n = bt26_counts(rows)
    if not n:
        return ""
    parts = [(k, n.get(k, 0)) for k in ("entry", "prov", "wait", "block", "hold", "watch") if n.get(k)]
    lab = {"entry": "entry-ready", "prov": "provisional", "wait": "wait (thin / extended / slow retest)",
           "block": "paused by the volatility gate", "hold": "in trend", "watch": "setup forming"}
    return ('<div class="muted small" style="margin:-2px 0 8px 0">Backtest rules 2026/27: ' + " · ".join(
        f'<b style="color:{BT26_VK[k][0]}">{v}</b> {lab[k]}' for k, v in parts) + '</div>')


def bt26_tag(r):
    """Kurzes Urteil für die Tabellenzeile (hinter dem Formationsnamen)."""
    bt = r.get("bt") or {}
    vk = bt.get("vk")
    if not vk or vk in ("none", "watch"):
        return ""
    c_ = BT26_VK.get(vk, (MUT, ""))[0]
    return f' · <span class="bt26-v" style="color:{c_}">{esc(bt.get("verdict") or "")}</span>'


def bt26_detail_html(r):
    """Prüfzeilen der Backtest-Regeln im Detailpanel — Begründung sichtbar (iPad: kein Hover)."""
    bt = r.get("bt") or {}
    rows = bt.get("rows") or []
    if not rows:
        return ""
    c_ = BT26_VK.get(bt.get("vk"), (MUT, ""))[0]
    out = (f'<div class="ck-top"><div style="flex:1;min-width:0"><div class="ck-lab"><b style="color:{c_}">'
           f'{esc(bt.get("verdict") or "")}</b><span>size ×{tr(bt.get("size", 1.0), 1)}</span></div></div></div>'
           f'<div class="bt26-rows">')
    for x in rows:
        ic, cc = CK_ICON.get(x["state"], CK_ICON["na"])
        out += (f'<div class="ck-row"><span class="ck-ic" style="color:{cc};border-color:{cc}">{ic}</span>'
                f'<span class="ck-n">{esc(x["name"])}</span><span class="ck-v" style="color:'
                f'{SOFT if x["state"] != "na" else MUT}">{esc(x["value"])}</span></div>'
                + (f'<div class="bt26-note">{esc(x["note"])}</div>' if x.get("note") else ""))
    return out + '</div>'


def render_bt_lessons(strat):
    """Short Term: Live-Status der Backtest-Regeln (Volatilität, Sitzung, Tageskerze) + Regeln und Belege."""
    vr, se = bt26_context(ai_token()), bt26_session()
    fg, _bg = BT26_TONE.get(vr.get("state"), BT26_TONE["na"])
    if vr.get("state") == "na":
        v_main, v_sub = "Volatility rule off", vr.get("note") or ""
    else:
        bits = [f'VIX {tr(vr["vix"], 1)}']
        if vr.get("vix3m") is not None:
            bits.append(f'VIX3M {tr(vr["vix3m"], 1)} · {vr["ts"]}')
        if vr.get("evrp") is not None:
            bits.append(f'eVRP {"+" if vr["evrp"] >= 0 else "−"}{tr(abs(vr["evrp"]), 1)}')
        v_main = f'{vr["label"]} · long size ×{tr(vr["size"], 1)}'
        v_sub = " · ".join(bits)
    ph = se["phase"]
    s_col = {"drive": BT26_MINT, "mid": SOFT, "close": BT26_GOLD}.get(ph, MUT)
    s_sub = {"pre": "Daily candles are final — yesterday's close counts",
             "drive": "First hour — breaks carry the most follow-through",
             "mid": "Breaks later than two hours after the open carry less follow-through",
             "close": "Closing window — today's daily signals count",
             "after": "Session closed — today's daily candle is final",
             "closed": "No US session today — daily candles are final"}[ph]
    if se["open_bar"]:
        d_main, d_col, d_sub = "Daily candle open", WARN, "Fresh daily signals are provisional until the closing window"
    else:
        d_main, d_col, d_sub = "Daily candle final", BT26_MINT, "Daily signals count as they stand"
    if strat == "ai":
        ap = "<b>All rules</b> act on this list — gate, buffer, timing, stop, time stop."
    elif strat in ("donchian2", "flag", "wavetrend", "divergence"):
        ap = ("<b>Size, time stop and the daily-candle rule</b> act on this list — the strategy's own entry and "
              "stop stay as they are.")
    else:
        ap = "This board keeps its own rules — the volatility gate is for US stocks."
    src_ = "" if vr.get("src") == "real" else src_chip(vr.get("src") or "none")
    H(BT26_CSS + f'<div class="bt26"><div class="bt26-hd"><span class="bt26-k">Backtest review · 11 studies</span>'
      f'<span class="bt26-t">Rules 2026/27</span><span style="margin-left:auto">{src_}</span></div>'
      f'<div class="bt26-chips">'
      f'<div class="bt26-chip"><b style="color:{fg}">{esc(v_main)}</b><span>{esc(v_sub)}</span></div>'
      f'<div class="bt26-chip"><b style="color:{s_col}">New York {esc(se["et"])} · {esc(se["label"])}</b>'
      f'<span>{esc(s_sub)}</span></div>'
      f'<div class="bt26-chip"><b style="color:{d_col}">{esc(d_main)}</b><span>{esc(d_sub)}</span></div></div>'
      f'<div class="bt26-ap">{ap} Bots keep their own rules (v5.14 / v5.15) — nothing changes for them.</div></div>')
    with st.container(key="bt26_more"):
        with st.expander("Rules & evidence — what the 11 backtest studies showed", expanded=False):
            H('<div class="bt26-grid">' + "".join(
                f'<div class="bt26-tile"><div class="n">{i + 1} · {esc(t)}</div><div class="r">{esc(rl)}</div>'
                f'<div class="e">{esc(ev)}</div><span class="w">{esc(w)}</span></div>'
                for i, (t, rl, ev, w) in enumerate(BT26_RULES)) + '</div>'
              + '<div class="bt26-f">' + "".join(
                f'<div><h4 style="color:{c_}">{esc(t)}</h4><ul>' + "".join(f'<li>{esc(x)}</li>' for x in xs)
                + '</ul></div>' for t, c_, xs in BT26_FIND)
              + f'<div><h4 style="color:{MUT}">Dropped</h4><ul>'
              + "".join(f'<li>{esc(x)}</li>' for x in BT26_DROP) + '</ul></div></div>'
              + '<div class="bt26-src"><b style="color:#A3ABB8">Sources</b> · ' + " · ".join(esc(x) for x in BT26_SRC)
              + '. All figures are historical backtests from these studies — the rules are not yet tested on Pulse\'s '
                'own trade history.</div>')


# ---------------------------------------------------------------- YAPAY ZEKA TRADE FIRSATLARI (devamı): tarama + liste
def ai_token():
    """Önbellek anahtarı: 10 dakikalık pencere + elle yenileme sayacı."""
    now = pd.Timestamp.now(tz=md.TZ)
    return f'{now:%Y-%m-%d %H}:{now.minute // 10}|{ss.get("ai_nonce", 0)}'


@st.cache_data(ttl=600, show_spinner="Scanning the market — NASDAQ + NYSE…")
def run_ai_scan(token, cfg_json):
    """Üç aşamalı tarama. Ağır iş yalnızca eleme sonrası kalan sembollerde yapılır.
    v5.11: formasyonlar YALNIZCA Short Term listesinden (bayrak, flama, simetrik / alçalan üçgen, bant, direnç
    kırılımı, OBO) · iki havuz: long (günlük +, EMA21 / 50 üstü, boğa formasyonu) ve short (günlük −, iki EMA'nın da
    altı, ayı formasyonu) · işlem yönündeki mum formasyonları skora bonus."""
    cfg = json.loads(cfg_json)
    snap = md.get_market_snapshot()
    cand, steps = en.ai_prefilter(snap, cfg)
    cand_s, steps_s = en.ai_prefilter(snap, cfg, side="short")
    idx = md.get_daily_batch(("SPY", "QQQ"))
    regime = en.ai_regime(idx, int(cfg.get("regime_ema", 50)))
    n_pre = int(cfg.get("prelim", 60))
    prelim = [t for t in list(cand["ticker"].head(n_pre))] if len(cand) else []
    prelim_s = [t for t in (list(cand_s["ticker"].head(max(10, n_pre // 2))) if cand_s is not None and len(cand_s)
                            else []) if t not in prelim]
    daily = md.get_daily_batch(tuple(prelim + prelim_s)) if (prelim or prelim_s) else {}
    meta = {}
    for c_ in (cand_s, cand):
        if c_ is not None and len(c_):
            meta.update(c_.set_index("ticker").to_dict("index"))
    passed, ema_fail, passed_s, ema_ok_s = [], 0, [], 0
    for t in prelim:
        r = en.ai_evaluate(t, daily.get(t), meta=meta.get(t), cfg=cfg, side="long")
        if not r:
            continue
        if r["ema_ok"]:
            passed.append(r)
        else:
            ema_fail += 1
    for t in prelim_s:                 # short: yalnızca ayı formasyonu olanlar listelenir
        r = en.ai_evaluate(t, daily.get(t), meta=meta.get(t), cfg=cfg, side="short")
        if r and r["ema_ok"]:
            ema_ok_s += 1
            if r["best"]:
                passed_s.append(r)
    passed.sort(key=lambda r: -r["volume"])
    passed_s.sort(key=lambda r: -r["volume"])
    n_top = int(cfg.get("top", 20))
    top = passed[:n_top] + passed_s[:max(5, n_top // 2)]
    vreg, sess = bt26_context(token), bt26_session()        # v5.58: Backtest-Regeln 2026/27
    if top:
        i15 = md.get_intraday_batch(tuple(r["ticker"] for r in top))
        for r in top:
            b = r["best"]
            en.ai_apply_15m(r, en.confirm_15m(i15.get(r["ticker"]), b["level"], b["kind"]) if b else None)
            try:      # Kopie des Plans + Urteil; ai_evaluate / Bots bleiben unverändert
                en.bt26_apply(r, daily.get(r["ticker"]), i15.get(r["ticker"]), vreg, sess, strat="ai")
            except Exception:
                pass
    top.sort(key=lambda r: -r["score"])
    top = top[:n_top]
    spy = idx.get("SPY") if idx else None
    for r in top:
        r["summary"] = en.ai_summary(r)
        d = daily.get(r["ticker"])
        r["df"] = d.tail(120).copy() if d is not None else None   # ayrıntı grafiği için
        r["strat"] = "ai"
        try:      # v4.9: bağımsız teyitler (çoklu zaman dilimi, göstergeler, direnç) — AI skoru aynı kalır
            if r["best"] and d is not None:
                ok_ = bool(regime.get("dn")) if r.get("side") == "short" else bool(regime.get("ok"))
                r["checks"] = en.strat_checks("ai", d, r["best"], r["plan"], spy["Close"] if spy is not None else None,
                                              r.get("zones"), ok_, r.get("c15"))
                r["conf"] = en.checks_score(r["checks"])
        except Exception:
            pass
    return {"rows": top, "steps": steps, "regime": regime, "ema_fail": ema_fail,
            "prelim_n": len(prelim), "passed_n": len(passed),
            "short": {"pool": steps_s.get("degisim", 0), "prelim": len(prelim_s), "ema": ema_ok_s,
                      "pattern": len(passed_s), "shown": sum(1 for r in top if r.get("side") == "short")},
            "src": snap.attrs.get("src", "mock") if snap is not None else "none",
            "capless": bool(steps.get("capless")), "strat": "ai", "vreg": vreg, "sess": sess,
            "at": pd.Timestamp.now(tz=md.TZ).strftime("%H:%M")}


ST_PRELIM = 120      # hazır stratejilerde günlük verisi çekilen aday sayısı (kurulumlar seyrek olduğu için daha geniş)


@st.cache_data(ttl=600, show_spinner="Scanning the market — NASDAQ + NYSE…")
def run_strat_scan(token, key, cfg_json):
    """v4.9 / v5.3: hazır strateji taraması — FİLTRE YOK. Fiyat / günlük değişim / piyasa değeri ön filtresi, rejim
    kapısı ve 15 dakikalık teyit yalnızca 1. stratejide (AI). Burada: işlem tutarına göre en likit 150 hisse,
    stratejinin kendi kurulumu hepsinde aranır."""
    cfg = json.loads(cfg_json)
    snap = md.get_market_snapshot()
    cand, steps = en.strat_universe(snap)
    spy = (md.get_daily_batch(("SPY",)) or {}).get("SPY")
    bench = spy["Close"] if spy is not None else None
    prelim = list(cand["ticker"]) if cand is not None and len(cand) else []
    daily = md.get_daily_batch(tuple(prelim)) if prelim else {}
    meta = cand.set_index("ticker").to_dict("index") if cand is not None and len(cand) else {}
    found = []
    for t in prelim:
        r = en.strat_evaluate(key, t, daily.get(t), meta=meta.get(t), bench=bench, params=cfg.get("sp"),
                              tp1_part=float(cfg.get("tp1_part", 0.40)))
        if r:
            found.append(r)
    found.sort(key=lambda r: (ST_STATE_RANK.get(r["best"]["state"], 9), -r["score"]))
    top = found[:int(cfg.get("top", 20))]
    vreg, sess = bt26_context(token), bt26_session()        # v5.58: Größe, Zeit-Stop, vorläufige Tageskerze
    for r in top:
        r["summary"] = en.strat_summary(r)
        d = daily.get(r["ticker"])
        try:
            en.bt26_apply(r, d, None, vreg, sess, strat=key)
        except Exception:
            pass
        r["df"] = d.tail(120).copy() if d is not None else None
    return {"rows": top, "steps": steps, "regime": None, "ema_fail": len(prelim) - len(found),
            "prelim_n": len(prelim), "passed_n": len(found),
            "src": snap.attrs.get("src", "mock") if snap is not None else "none",
            "capless": False, "strat": key, "vreg": vreg, "sess": sess,
            "at": pd.Timestamp.now(tz=md.TZ).strftime("%H:%M")}


@st.cache_data(ttl=600, show_spinner="Checking gold, silver, crude oil and Bitcoin…")
def run_ichi_scan(token, mode, btc):
    """v5.3: Ichimoku yalnızca dört piyasada — altın, gümüş, ham petrol (WTI), Bitcoin; long + short, her piyasa
    kendi ön ayarıyla (haftalık bulut kuralı / ADX ≥ 20 / Bitcoin varyantı). Sinyal yoksa da piyasa listede kalır
    ve bulutun neresinde olduğu, neyi beklediği yazılır."""
    rows, srcs = [], []
    for sym, nm, _pk in en.ICHI_MARKETS:
        P = en.ichi_market_params(sym, btc, int(mode))
        df = md.get_history(sym)
        if df is None or df.empty or len(df) < 60:
            continue
        srcs.append(df.attrs.get("src", "real"))
        r = en.strat_evaluate("ichimoku", sym, df, meta={"name": nm}, params=P)
        if r is None:
            stt = en.ichi_status(df, P)
            px = float(df["Close"].iloc[-1])
            prev = float(df["Close"].iloc[-2]) if len(df) > 1 else px
            r = {"ticker": sym, "name": nm, "price": px, "chg": (px / prev - 1) * 100 if prev else 0.0,
                 "volume": float(df["Volume"].iloc[-1] or 0.0), "market_cap": None, "sector": "",
                 "best": {"key": "ichimoku", "state": "watch", "name": stt["name"], "note": stt["note"],
                          "level": float(stt["level"] or px), "kind": "bull", "side": None, "conf": 0.0},
                 "plan": None, "c15": None, "zones": [], "patterns": [], "strat": "ichimoku", "params": P,
                 "checks": [], "conf": None, "score": 0.0}
            r["summary"] = f'{nm}: {stt["name"]} — {stt["note"]}.'
        else:
            r["summary"] = en.strat_summary(r)
        r["volume"] = float(pd.to_numeric(df["Volume"], errors="coerce").fillna(0).iloc[-1])
        r["df"] = df.tail(160).copy()
        rows.append(r)
    rows.sort(key=lambda r: (ST_STATE_RANK.get(r["best"]["state"], 9), -r["score"]))
    return {"rows": rows, "steps": {}, "regime": None, "prelim_n": len(rows),
            "passed_n": sum(1 for r in rows if r["best"]["state"] != "watch"),
            "src": "real" if srcs and all(s_ == "real" for s_ in srcs) else (srcs[0] if srcs else "none"),
            "capless": False, "strat": "ichimoku", "ichi": True,
            "at": pd.Timestamp.now(tz=md.TZ).strftime("%H:%M")}


def ai_chart(df, r, height=250):
    """Fırsatın günlük grafiği + kırılım seviyesi, stop ve hedefler."""
    d = df.tail(90)
    fig = go.Figure(go.Candlestick(x=d.index, open=d["Open"], high=d["High"], low=d["Low"],
                                   close=d["Close"], increasing_line_color=UP, decreasing_line_color=DOWN,
                                   name=r["ticker"]))
    lines = []
    p, b = r.get("plan"), r.get("best")
    if b:
        lines.append((b["level"], ACCENT, "Level"))
    if p:
        lines += [(p["stop"], DOWN, "Stop"), (p["tp1"], UP, "TP1 · %%%d" % round(p["part1"] * 100)),
                  (p["tp2"], "#6EE7B7", "TP2 · rest")]
    for y, c_, lbl in lines:
        fig.add_hline(y=y, line=dict(color=c_, width=1, dash="dot" if lbl == "Level" else "dash"),
                      annotation_text=f"{lbl} {tr(y)}", annotation_position="right",
                      annotation_font=dict(color=c_, size=10))
    ys = [float(d["Low"].min()), float(d["High"].max())] + [y for y, _, _ in lines]
    lo, hi = min(ys), max(ys)
    fig.update_yaxes(range=[lo - (hi - lo) * 0.06, hi + (hi - lo) * 0.06])
    fig.update_layout(xaxis_rangeslider_visible=False)
    rb = _rangebreaks(d.index)
    if rb:
        fig.update_xaxes(rangebreaks=rb)
    return _layout(fig, height, margin=dict(l=4, r=96, t=6, b=4))


def push_notes(rows):
    """Taze ve teyitli kırılımları ("impulse levels") bildirim kutusuna düşürür (aynı gün bir kez);
    ayarlarda açıksa aynı bildirim telefona / e-postaya da gider."""
    day = pd.Timestamp.now(tz=md.TZ).strftime("%Y-%m-%d")
    have = {f'{n["ticker"]}|{n["day"]}' for n in ss.notes}
    gone = set(ss.get("notes_gone") or [])
    prefs = bk.notify_prefs({"notify": ss.get("notify")})
    send = prefs.get("on") and prefs.get("ai", True) and (prefs.get("push") or prefs.get("email"))
    user = (ss.get("auth") or {}).get("user")
    added = 0
    for r in rows:
        if r.get("strat") in en.STRAT_PARAMS:          # v5.3: hazır stratejilerde 15 dk şartı yok
            if not en.strat_fresh(r):
                continue
        elif not en.ai_fresh_breakout(r):
            continue
        if (r.get("bt") or {}).get("vk") in ("wait", "block"):      # v5.58: Backtest-Regeln — kein Alarm
            continue
        k = f'{r["ticker"]}|{day}'
        if k in have or k in gone:     # aynı gün tekrar düşmesin, silinenler geri gelmesin
            continue
        b, c = r["best"], r.get("c15") or {}
        sh_ = r.get("side") == "short" and r.get("strat") not in en.STRAT_PARAMS     # v5.11: Short-Signal
        title = f'{r["ticker"]} · {"SHORT · " if sh_ else ""}{b["name"]}'
        cnd_ = r.get("candle_pro") or []
        body = (f'{tr(r["price"])} — {b["note"]}' + ("" if r.get("strat") in en.STRAT_PARAMS
                                                       else f' · 15m {c.get("state", "—")}')
                + (f' · 🕯 {cnd_[0]["name"]}' if cnd_ else ""))
        ss.notes.insert(0, {"ticker": r["ticker"], "day": day,
                            "at": pd.Timestamp.now(tz=md.TZ).strftime("%H:%M"),
                            "title": title, "body": body, "level": b["level"], "score": r["score"]})
        added += 1
        if send and added <= 5:        # tek taramada bildirim yağmuru olmasın
            try:
                ch_ = {k2: v for k2, v in prefs.items() if k2 != "browser"}
                bk.deliver(user, {**ch_, "_inbox": False}, "ai", f"Impulse level · {title}", body,
                           sym=r["ticker"], tags=["zap"])
            except Exception:
                pass
    del ss.notes[40:]
    return added


def strat_steps_html(key, params=None):
    """Stratejinin kuralları adım adım — renkler grafikteki çizgilerle aynı."""
    info = en.strat_info(key, params)
    return (f'<div class="strat-box"><div class="strat-hd"><span class="strat-ic">{info["icon"]}</span><div>'
            f'<b>{esc(info["long"])}</b><div class="muted small">{esc(info["tagline"])}</div></div></div>'
            f'<div class="strat-steps">' + "".join(
                f'<div class="strat-step" style="--c:{c_}"><span class="n">{i + 1}</span><div><b>{esc(t)}</b>'
                f'<span>{esc(d)}</span></div></div>' for i, (t, d, c_) in enumerate(info["steps"]))
            + '</div></div>')


def conf_checks_html(checks, cs):
    """Teyit listesi: gruplar hâlinde ✓ / ~ / ✕ satırları + toplam skor çubuğu."""
    if not checks or not cs:
        return ""
    sc = float(cs["score"])
    col_ = UP if sc >= 75 else ACCENT if sc >= 60 else WARN if sc >= 45 else DOWN
    out = (f'<div class="ck-top"><div class="ck-score" style="--c:{col_}"><b>{tr(sc, 0)}</b><span>/100</span></div>'
           f'<div style="flex:1;min-width:0"><div class="ck-lab"><b style="color:{col_}">{esc(cs["label"])} '
           f'confirmation</b><span>{cs["ok"]} of {cs["n"]} checks agree</span></div><div class="ck-bar"><i '
           f'style="width:{sc:.0f}%;background:{col_}"></i></div></div></div>')
    for grp in en.CHECK_GROUPS:
        rows_ = [c for c in checks if c["grp"] == grp]
        if not rows_:
            continue
        out += f'<div class="ck-grp">{esc(grp)}</div>'
        for c in rows_:
            ic, cc = CK_ICON.get(c["state"], CK_ICON["na"])
            out += (f'<div class="ck-row" title="{esc(c.get("note") or "")}"><span class="ck-ic" style="color:{cc};'
                    f'border-color:{cc}">{ic}</span><span class="ck-n">{esc(c["name"])}</span><span class="ck-v" '
                    f'style="color:{SOFT if c["state"] != "na" else MUT}">{esc(c["value"])}</span></div>')
    return out + ('<div class="muted" style="font-size:10.5px;margin-top:8px;line-height:1.5">✓ supports the trade '
                  '· ~ neutral / partly · ✕ argues against it · hover a row for the reason. The score weighs every '
                  'check that could be calculated.</div>')


def render_ai_opps(strat="ai"):
    anchor("ai")
    cfg = en.ai_cfg({"tp1_part": 0.40})
    is_st = strat in en.STRAT_PARAMS
    is_ichi = strat == "ichimoku"
    sparams = None
    if is_ichi:            # v5.3: dört piyasa · mod (kırılım / kademeli) · Bitcoin varyantı
        c1_, c2_ = st.columns([1.7, 1], vertical_alignment="center")
        with c1_:
            imode = seg("Ichimoku mode", list(ICHI_MODE_LABEL), "w_ichi_mode", "classic", fmt=ICHI_MODE_LABEL.get)
        with c2_:
            ibtc = st.selectbox("Bitcoin variant", list(en.ICHI_BTC), key="w_ichi_btc", index=1,
                                format_func=lambda k_: en.ICHI_PRESETS[k_]["label"], label_visibility="collapsed",
                                help="Binance Academy: no single setting is best everywhere — compare the three "
                                     "variants in the Backtest tab.")
        sparams = {"mode": 1 if imode == "staged" else 0}
        res = run_ichi_scan(ai_token(), sparams["mode"], ibtc)
    elif is_st:
        if strat == "divergence":          # v5.8: ayarlar tahtanın üstünde; tarama, bot ve grafik aynı ayarı kullanır
            with st.expander("⚙️ Divergence settings — indicators, pivots, risk", expanded=False):
                sparams = div_settings_ui("w_dv")
            sparams = div_params("w_dv")
            cfg = dict(cfg, sp=sparams)
        res = run_strat_scan(ai_token(), strat, json.dumps(cfg, sort_keys=True))
    else:
        res = run_ai_scan(ai_token(), json.dumps(cfg, sort_keys=True))
    sinfo = en.strat_info(strat, sparams)
    rows, reg, steps = res["rows"], res["regime"], res["steps"]
    extq_all = md.get_ext_quotes([r["ticker"] for r in rows]) if rows else {}   # v5.27: tek canlı kurs (_live_pc)
    for r in rows:
        r["extq"] = extq_all.get(r["ticker"])
    new_n = push_notes(rows)
    if new_n:
        st.toast(f"🔔 {new_n} new breakout alerts")
        st.rerun()   # başlıktaki zil rozeti aynı anda güncellensin

    t1, t2 = st.columns([2.8, 1.6], vertical_alignment="center")
    with t1:
        H(f'<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap">'
          f'<span style="font-size:20px;font-weight:800">'
          f'{"🤖 AI Trade Opportunities" if not is_st else sinfo["icon"] + " " + esc(sinfo["name"])}</span>'
          f'{src_chip(res["src"])}</div>'
          + (f'<div class="muted small" style="margin-top:3px">Gold · Silver · Crude oil (WTI) · Bitcoin — long and '
             f'short · daily closes · last check {res["at"]} · {res["passed_n"]} of {len(rows)} markets with a setup'
             f' · the Ichimoku bot trades only Bitcoin</div>' if is_ichi else
             f'<div class="muted small" style="margin-top:3px">NASDAQ + NYSE scan · last scan {res["at"]} · '
             + (f'{res["prelim_n"]} most liquid stocks (by $ volume, no other filter) → {res["passed_n"]} with a '
                f'setup → best {len(rows)}' if is_st else
                f'top {res["prelim_n"]} candidates → {res["passed_n"]} pass the EMA gate → highest volume {len(rows)}')
             + '</div>'))
    with t2:
        c1, c2 = st.columns(2)
        with c1:
            ss.ai_auto = bool(toggle("Intraday refresh", "w_aiauto",
                                     "Re-runs the scan at a set interval while the page is open."))
        with c2:
            if button("↻ Rescan", key="btn_airescan", primary=True):
                ss.ai_nonce = int(ss.get("ai_nonce", 0)) + 1
                md.get_market_snapshot.clear()
                md.get_daily_batch.clear()
                md.get_intraday_batch.clear()
                st.rerun()

    if not is_st:      # ---- bölge (rejim) kapısı — v5.3: yalnızca 1. stratejide
        sp, qq = reg.get("SPY"), reg.get("QQQ")

        def _rchip(nm, v):
            if not v:
                return f'<span class="badge" style="color:{MUT};background:{NEU_BG}">{nm} —</span>'
            c_ = UP if v["ok"] else DOWN
            return (f'<span class="badge" style="color:{c_};background:{UP_BG if v["ok"] else DOWN_BG}">'
                    f'{nm} {"✓" if v["ok"] else "✕"} 50 EMA {pct(v["pct"]) if v["pct"] is not None else ""}</span>')
        ok, dn_ = bool(reg.get("ok")), bool(reg.get("dn"))
        H(f'<div class="critbar" style="margin-top:12px"><div style="display:flex;align-items:center;gap:8px;'
          f'flex-wrap:wrap"><span class="boxlbl">Regime filter</span>{_rchip("S&amp;P 500", sp)}{_rchip("Nasdaq", qq)}'
          f'</div><div class="muted small" style="flex:1 1 300px">Longs while both indices are above their 50-day EMA, '
          f'shorts (bearish patterns) while both are below.</div></div>')
        if not ok:      # v4.6: kendi HTML bandı — rozetlere ve alttaki kutulara asla binmez
            H('<div class="regime-warn"><span class="rw-ic">⚠</span><span>'
              + ('Both indices are below their 50-day EMA — the strategy looks for shorts; long setups below are shown '
                 'for information only.' if dn_ else
                 'The indices are mixed (one above, one below the 50-day EMA) — longs and shorts below are shown for '
                 'information only.') + '</span></div>')
        H(f'<div class="funnel"><div>Universe<b>{steps.get("evren", 0)}</b></div>'
          f'<div>Price ≥ $3<b>{steps.get("price", 0)}</b></div>'
          f'<div>Daily change +<b>{steps.get("degisim", 0)}</b></div>'
          f'<div>Market cap ≥ $300M<b>'
          f'{"—" if res["capless"] else steps.get("piyasa_degeri", 0)}</b></div>'
          f'<div>Above 21 &amp; 50 EMA<b>{res["passed_n"]}</b></div>'
          f'<div>Top {cfg["top"]} by volume<b>{len(rows)}</b></div></div>')
        sh_ = res.get("short") or {}
        H(f'<div class="muted small" style="margin:-4px 0 6px 0">Shorts: daily change − <b>{sh_.get("pool", 0)}</b> → '
          f'most liquid {sh_.get("prelim", 0)} → below 21 &amp; 50 EMA <b>{sh_.get("ema", 0)}</b> → with a bearish '
          f'pattern (descending triangle, range breakdown, head &amp; shoulders) <b>{sh_.get("pattern", 0)}</b> · '
          f'{sh_.get("shown", 0)} in the list. Patterns: only your Short Term set · a confirming candle adds a '
          f'bonus 🕯</div>')
        if res["capless"]:
            H('<div class="muted small">The Nasdaq screener did not respond — scanned a limited universe, '
              'the market-cap filter could not be applied.</div>')
        H(bt26_count_line(rows))         # v5.58
    elif not is_ichi:  # v5.3: hazır stratejilerde filtre yok — yalnızca evren ve stratejinin kendi kurulumu
        H(f'<div class="funnel" style="margin-top:12px"><div>Universe<b>{steps.get("evren", 0)}</b></div>'
          f'<div>Most liquid (by $ volume)<b>{steps.get("liquid", 0)}</b></div>'
          f'<div>{esc(sinfo["name"])} setup<b>{res["passed_n"]}</b></div>'
          f'<div>Best {cfg["top"]} shown<b>{len(rows)}</b></div></div>'
          f'<div class="muted small">No regime filter, price / market-cap filter or 15-minute confirmation here — '
          f'those belong to the pattern-breakout strategy only. The confirmation checks are shown as information.'
          f'</div>')
        H(bt26_count_line(rows))         # v5.58

    if is_st or strat == "ai":      # v4.9: kurallar adım adım · v5.11: formasyon kırılımında da (yalnızca senin formasyonların)
        H(strat_steps_html(strat, {"bt26": 1} if strat == "ai" else sparams))     # v5.58: Regeln 2026/27
    if not rows:
        H('<div class="muted" style="padding:18px 0">'
          + (f'No stock among today\'s {res["prelim_n"]} most liquid stocks shows a {esc(sinfo["name"])} setup '
             f'right now. These setups are rare — check again later or test the rule on any symbol in the Backtest '
             f'tab.' if is_st else 'No stocks match the filter today.') + '</div>')
        return

    sel = next((r for r in rows if r["ticker"] == AIP), rows[0])
    left, right = st.columns([2.25, 1], gap="medium")
    with left:
        head = (f'<div class="opp-grid ai-grid opp-head"><span>Symbol</span><span>{"Setup" if is_st else "Pattern"}</span>'
                f'<span class="r">Price</span><span class="r">Volume</span><span>{"Side" if is_st else "15 min"}</span>'
                '<span class="r">Stop</span><span class="r">R/R</span><span>Score</span></div>')
        body = ""
        trend = md.get_reddit_trending().get("map") or {}
        for r in rows:
            b, p, c = r["best"], r["plan"], r.get("c15") or {}
            hv = md.hype_level(trend[r["ticker"]]) if r["ticker"] in trend else ""
            hype = (f' <span title="Reddit hype: {hv}" style="font-size:11px">{"🔥🔥" if hv == "Extreme" else "🔥"}'
                    f'</span>' if hv in ("Extreme", "Elevated") else "")
            sfg, sbg, slab = state_style(b, r.get("strat"))
            cfg_, cbg = C15_STYLE.get(c.get("state"), (MUT, NEU_BG))
            sc = UP if r["score"] >= 70 else ACCENT if r["score"] >= 55 else WARN
            pre_ = ""
            if not is_st and b:                   # v5.11: yön rozeti + mum bonusu (🕯)
                pre_ = _side_chip({"side": r.get("side") or "long"}) + " "
            cnd_ = r.get("candle_pro") or []
            cico = (f' <span title="Candle bonus: {esc(", ".join(x["name"] for x in cnd_))}">🕯</span>'
                    if (cnd_ and b) else "")
            body += (f'<a class="opp-grid ai-grid opp-row{" sel" if r["ticker"] == sel["ticker"] else ""}" '
                     f'target="_self" href="{link(aip=r["ticker"], f="stchart")}">'
                     f'<span class="cellsym">{avatar(r["ticker"], 32)}'
                     f'<span style="min-width:0"><b style="font-size:13.5px">{esc(r["ticker"])}</b>{hype}'
                     f'<div class="nm" title="{esc(r["name"])}">{esc(r["name"])}</div></span></span>'
                     f'<span class="cellstk"><span>{pre_}<span class="aist" style="color:{sfg};background:{sbg}">'
                     f'{slab}</span></span><span class="sub" title="{esc((b or {}).get("name", "no pattern"))}'
                     f'{(" · " + esc((r.get("bt") or {}).get("verdict") or "")) if r.get("bt") else ""}">'
                     f'{esc((b or {}).get("name", "no pattern"))}{cico}{bt26_tag(r)}</span></span>'
                     f'<span class="r"><div style="font-weight:600">{tr(_live_pc(r)[0])}</div>'
                     f'<div style="font-size:11px;font-weight:600;color:{col(_live_pc(r)[1])}">{pct(_live_pc(r)[1])}'
                     f'</div></span>'
                     f'<span class="r" style="color:{SOFT}">{big(r["volume"], "")}</span>'
                     + (_side_cell(b) if is_st else
                        f'<span><span class="aist" style="color:{cfg_};background:{cbg}">'
                        f'{esc(c.get("state", "—"))}</span></span>') +
                     f'<span class="r" style="color:{DOWN}">{tr(p["stop"]) if p else "—"}</span>'
                     f'<span class="r" style="font-weight:700">'
                     f'{(tr(p["rr1"], 1) if p.get("rr1") is not None else "trail") if p else "—"}</span>'
                     f'<span class="cellscore"><span class="scorebar"><span style="display:block;height:6px;'
                     f'width:{r["score"]:.0f}%;background:{sc}"></span></span>'
                     f'<span class="mono" style="font-weight:600">{tr(r["score"], 0)}</span></span></a>')
        H(f'<div class="opp"><div class="opp-scroll">{head}{body}</div><div class="opp-foot">'
          + (f'<span>Score: 40 % setup quality + 60 % confirmation checks (weekly / daily trend, indicators, '
             f'patterns, room to the next level) — information only, no filter</span><span style="margin-left:auto">'
             f'Signals first, then setups waiting for the trigger</span></div></div>' if is_st else
             f'<span>Score: pattern strength + breakout state + 15-minute confirmation + R/R + trend + candle '
             f'bonus 🕯 + backtest rules 2026/27 (gate, buffer, timing)</span>'
             f'<span style="margin-left:auto">The top {cfg["top"]} stocks by volume are evaluated</span></div></div>'))
    with right:
        render_ai_detail(sel)
    b, p = sel.get("best"), sel.get("plan")
    lv = []
    if b:
        lv.append(("Level", b["level"], ACCENT))
    if p:
        lv += [("Stop", p["stop"], DOWN)]
        if p.get("tp1") is not None:
            lv += [("TP1", p["tp1"], UP), ("TP2", p["tp2"], "#6EE7B7")]
    sfg, sbg, slab = state_style(b, sel.get("strat"))
    render_st_focus(sel["ticker"], sel["name"], b, lv,
                    chip=(f'<span class="aist" style="color:{sfg};background:{sbg}">{slab}</span> <span class="muted '
                          f'small">{esc(b["name"])}</span>') if b else "",
                    strat=strat if is_st else None, params=sel.get("params"))
    if ss.get("ai_auto"):
        components.html(_AUTO_JS % 180, height=0)
        H('<div class="muted small" style="margin-top:8px">Intraday refresh is on — the page reloads every '
          '3 minutes and re-runs the scan.</div>')


# Sayfayı belirli aralıkla yenileyip taramayı tekrarlar (yalnızca sekme açıkken).
_AUTO_JS = """<script>
(function(){ setTimeout(function(){ try{ window.parent.location.reload(); }catch(e){} }, %d*1000); })();
</script>"""


def _live_pc(r):
    """v5.27: tarama satırının TEK canlı kursu (seans dışında son işlem, önceki kapanışa göre) → (fiyat, yüzde)."""
    lq = r.get("extq") or {}
    if lq.get("live") and lq.get("last"):
        return lq["last"], lq.get("change_pct", r.get("chg"))
    return r.get("price"), r.get("chg")


def _side_chip(b):
    """v5.3: yön rozeti (Ichimoku long / short, kademeli modda aşama payı)."""
    sd = (b or {}).get("side")
    if not sd:
        return f'<span class="aist" style="color:{MUT};background:{NEU_BG}">—</span>'
    stg = (f' · {"⅓" if int(b.get("stage") or 0) == 1 else "⅔"}' if b.get("stage") and
           b.get("state") in ("cloud_in", "breakout") else "")
    c_, bg_ = (DOWN, DOWN_BG) if sd == "short" else (UP, UP_BG)
    return f'<span class="aist" style="color:{c_};background:{bg_}">{sd.upper()}{stg}</span>'


def _side_cell(b):
    """Hazır stratejilerde tablonun 15 dk sütunu yerine yön."""
    return f'<span>{_side_chip(b)}</span>'


def render_ai_detail(r):
    """Seçili fırsatın grafiği, planı ve kural tabanlı açıklaması."""
    b, p, c = r["best"], r["plan"], r.get("c15") or {}
    with st.container(border=True):
        sfg, sbg, slab = state_style(b, r.get("strat"))
        H(f'<div style="display:flex;align-items:center;gap:11px">{avatar(r["ticker"], 38)}'
          f'<div style="flex:1;min-width:0"><a class="plain" target="_self" '
          f'href="{link(sec="Markets", sym=r["ticker"])}"><b style="font-size:17px">{esc(r["ticker"])}</b></a>'
          f'<div class="muted small">{esc(r["name"])}{" · " + esc(r["sector"]) if r["sector"] else ""}</div></div>'
          f'<span class="aist" style="color:{sfg};background:{sbg}">{slab}</span></div>')
        # v5.27: tek canlı kurs — seans dışında son işlem fiyatı (önceki kapanışa göre yüzde), ayrı satır yok
        lq = r.get("extq") or {}
        px_, ch_ = _live_pc(r)
        H(f'<div class="extrow" style="margin-top:9px"><span class="mono" style="font-size:19px;font-weight:700">'
          f'{tr(px_, pdec(r["ticker"], px_))}</span>'
          f'<span class="mono" style="font-size:12.5px;font-weight:600;color:{col(ch_)}">{pct(ch_)} '
          f'{"live" if lq.get("live") else "today"}</span></div>')
        # v4.4: ayrıntı satırları yok — yalnızca formasyon adı ve 15 dk durumu (rozet olarak)
        cfg_, cbg = C15_STYLE.get(c.get("state"), (MUT, NEU_BG))
        is_st_ = r.get("strat") in en.STRAT_PARAMS
        cnd_ = [en.candle_text(x) for x in (r.get("candle_pro") or [])[:2]] if b else []
        if b and not is_st_:                   # v5.11: 15 dakikalık mumlar da (işlem yönünde)
            cnd_ += [en.candle_text(x, "15-min") for x in en.candles_for(c.get("candles"), b.get("kind"))[:1]]
        H('<div class="ai-tags">'
          + (f'<span class="ai-tag">{esc(b["name"])}</span>' if b else "")
          + (_side_chip(b) if is_st_ and (b or {}).get("side") else "")
          + (_side_chip({"side": r.get("side") or "long"}) if (not is_st_ and b) else "")
          + ("" if is_st_ else
             f'<span class="aist" style="color:{cfg_};background:{cbg}">15m · {esc(c.get("state", "—"))}</span>')
          + "".join(f'<span class="aist" style="color:{ACCENT};background:{NEU_BG}" title="Candle bonus — a '
                    f'confirming candle in the trade\'s direction">🕯 {esc(x)}</span>' for x in cnd_)
          + '</div>')
        if b and b.get("state") == "watch":           # v5.3: Ichimoku piyasası sinyalsiz — ne beklendiği
            H(f'<div class="gtext plan-rule">{esc(b.get("note") or "")}</div>')
        if p:
            has_tp = p.get("tp1") is not None
            short_ = p.get("side") == "short"
            e_lab = ("Sell-stop (trigger)" if short_ else "Buy-stop (trigger)") if p.get("pending") else \
                ("Entry · short" if short_ else "Entry")
            if has_tp:
                tiles = [(e_lab, tr(p["entry"]), TXT), ("Stop", tr(p["stop"]), DOWN),
                         (f'TP1 · {round(p["part1"] * 100)}%', tr(p["tp1"]), UP),
                         (f'TP2 · rest {round(p["part2"] * 100)}%', tr(p["tp2"]), "#6EE7B7")]
            else:       # Donchian / Ichimoku: hedef yok — stop kanal / Kijun / bulutla birlikte ilerler
                stl = ("Stop · cloud edge" if int(p.get("stage") or 0) == 1 else
                       ("Stop · trails down" if short_ else "Stop · trails up"))
                tiles = [(e_lab, tr(p["entry"]), TXT), (stl, tr(p["stop"]), DOWN)]
                if p.get("stage"):
                    tiles.append(("Size", "⅓ · stage 1" if int(p["stage"]) == 1 else "⅔ · stage 2", ACCENT))
            H('<div class="plan">' + "".join(
                f'<div class="tile"><span class="k">{esc(k)}</span>'
                f'<span class="v" style="color:{c_}">{v}</span></div>' for k, v, c_ in tiles) + "</div>")
            H(f'<div class="planrow"><span class="l">Risk</span>'
              f'<span class="v" style="color:{DOWN}">−{tr(p["risk_pct"], 2)}%</span></div>'
              + (f'<div class="planrow"><span class="l">R/R · TP1 / TP2</span>'
                 f'<span class="v">1 : {tr(p["rr1"], 2)}  ·  1 : {tr(p["rr2"], 2)}</span></div>' if has_tp else
                 f'<div class="planrow"><span class="l">Target</span>'
                 f'<span class="v" style="font-size:12px">none — exit by the trailing stop</span></div>')
              + f'<div class="planrow"><span class="l">Stop based on</span>'
                f'<span class="v" style="font-size:12px">{esc(p["stop_src"])}</span></div>'
              + (f'<div class="planrow"><span class="l">TP1 based on</span>'
                 f'<span class="v" style="font-size:12px">{esc(p["tp1_src"])}</span></div>' if has_tp else "")
              + (f'<div class="planrow"><span class="l">Position size</span><span class="v" style="font-size:12px;'
                 f'color:{UP if p["size_x"] >= 1 else WARN if p["size_x"] > 0 else DOWN}">×{tr(p["size_x"], 1)} · risk '
                 f'{tr(p.get("risk_eff", 0), 2)}% of the account</span></div>' if p.get("size_x") is not None else "")
              + (f'<div class="planrow"><span class="l">Time stop</span><span class="v" style="font-size:12px">'
                 f'{p["time_stop"]} trading days · out at the close on {esc(p.get("ts_date") or "")} without TP1'
                 f'</span></div>' if p.get("time_stop") else ""))
            H(f'<div class="gtext plan-rule">{esc(p["rule"])}</div>')
        if r.get("bt") and (r["bt"].get("rows") or []):          # v5.58: Backtest-Regeln 2026/27
            with st.container(key=f'aibt_{r["ticker"]}'):
                with st.expander(f'Backtest rules 2026/27 · {r["bt"].get("verdict") or ""}',
                                 expanded=r["bt"].get("vk") in ("wait", "block", "prov")):
                    H(bt26_detail_html(r))
        if r.get("strat") == "divergence" and b and b.get("hits"):        # v5.8: indikatör indikatör
            H(div_breakdown_html(b, r.get("params")))
        # v4.9: bağımsız teyitler — çoklu zaman dilimi, göstergeler, formasyon / direnç, piyasa
        if r.get("checks") and r.get("conf"):
            cs_ = r["conf"]
            with st.container(key=f'aick_{r["ticker"]}'):
                with st.expander(f'Confirmation checks · {tr(cs_["score"], 0)}/100 · {cs_["ok"]} of {cs_["n"]} agree',
                                 expanded=r.get("strat") in en.STRAT_PARAMS):
                    H(conf_checks_html(r["checks"], cs_))
        # v4.4: aklama kendi satırında; açıldığında alttaki düğme aşağı kayar, metne binmez
        if r.get("summary"):
            with st.container(key=f'aiwhy_{r["ticker"]}'):
                with st.expander("Why this opportunity is listed"):
                    H(f'<div class="greason">{esc(r["summary"])}</div>')
        if p and button("Add to trade journal", key=f'aij_{r["ticker"]}', primary=True):
            if ss.journal is None:
                ss.journal = []
            sh_ = p.get("side") == "short"
            ss.journal.append({"t": r["ticker"], "dir": "SHORT" if sh_ else "LONG", "entry": p["entry"], "stop": p["stop"],
                               "target": p["tp1"] if p.get("tp1") is not None else
                               (p["entry"] - 3 * p["risk"] if sh_ else p["entry"] + 3 * p["risk"]),
                               "atr": p["atr"], "tstop": p.get("time_stop"),       # v5.58: Zeit-Stop
                               "date": pd.Timestamp.today().strftime("%Y-%m-%d"), "example": False})
            st.toast(f'{r["ticker"]} added to the trade journal')


AI_MODE = "🤖 AI Opportunities"


# ======================================================================
# v4.3 — Demo hesabı (kâğıt işlem) + otomatik işlem botları
# ======================================================================
ALLOC_COLS = ["#5B8CFF", "#A78BFA", "#22D3EE", "#3DDC97", "#F5B544", "#F472B6", "#FB923C", "#94A3B8"]
BOT_SRC_NAME = {"ai": "AI Opportunities filter", "filter": "My Filter", "donchian2": "Double Donchian",
                "flag": "Flag after a strong advance", "ichimoku": "Ichimoku Kumo breakout",
                "wavetrend": "WaveTrend + NW envelope", "divergence": "Divergence (many indicators)",
                "pairs": "Pairs trading", "rotation": "Momentum rotation"}
BOT_UNI_NAME = {"demo": "Demo watchlist", "scan": "Whole market scan", "ichi": "Bitcoin",
                "pairs": "Pair list", "rotation": "Monthly basket"}


def _me():
    a = ss.get("auth")
    return str(a.get("user") or "") if isinstance(a, dict) else ""


def toast_later(msg):
    """Bir sonraki çizimde gösterilecek bildirim (geri çağırmalar ve yeniden çalıştırmalar için)."""
    ss.setdefault("_pend_toast", []).append(str(msg))


def flush_toasts():
    for m_ in ss.pop("_pend_toast", None) or []:
        st.toast(m_)


def orders_check(gap=None):
    """v4.8: bekleyen SL / TP emirlerini canlı fiyatla kontrol et; tetiklenenleri bildir. Döner: olay sayısı."""
    if not _me():
        return 0
    try:
        evs = bk.orders_tick(md, only=_me(), **({"gap": gap} if gap is not None else {}))
    except Exception:
        return 0
    accts = {a["id"]: a for a in bk.demo_accounts(_me())}
    for e in evs:
        ccy = (accts.get(e["acc_id"]) or {}).get("ccy", "USD")
        toast_later(f'{"🎯" if e["pnl"] >= 0 else "🛑"} {e["reason"]}: {e["sym"]} {e["qty"]:g} @ {tr(e["price"])} '
                    f'({"+" if e["pnl"] >= 0 else "−"}{money(abs(e["pnl"]), ccy)}) · {e["account"]}')
    return len(evs)


def _demo_sig():
    """Etkin demo hesabının değişim imzası (işlem sayacı + pozisyon sayısı)."""
    try:
        a = bk.demo_get(_me())
        return [a.get("id"), int(a.get("seq") or 0), len(a.get("pos") or {})]
    except Exception:
        return None


def _orders_live_impl():
    """Demo sayfası açıkken 30 sn'de bir canlı kontrol; bir emir dolarsa tüm sayfa yenilenir (nakit, K/Z, geçmiş).
    Emir arka plandaki izleyici (ya da bot) tarafından kapatıldıysa da sayfa yenilenir ve bildirim gösterilir."""
    if orders_check(gap=25.0):
        st.rerun()
    old, now_ = ss.get("_demo_sig"), _demo_sig()
    if old and now_ and old != now_:
        if old[0] == now_[0]:
            a = bk.demo_get(_me())
            for t in a.get("trades") or []:
                if int(t.get("id") or 0) > old[1] and t.get("side") in ("sell", "cover") and t.get("reason") in bk.EXIT_WHY.values():
                    toast_later(f'{"🎯" if (t.get("pnl") or 0) >= 0 else "🛑"} {t["reason"]}: {t["sym"]} {t["qty"]:g} @ '
                                f'{tr(t["px"])} ({"+" if (t.get("pnl") or 0) >= 0 else "−"}'
                                f'{money(abs(t.get("pnl") or 0), a.get("ccy", "USD"))})')
        ss["_demo_sig"] = now_
        st.rerun()


if _frag0 is not None:
    try:
        orders_live = _frag0(run_every=30)(_orders_live_impl)
    except TypeError:
        orders_live = _orders_live_impl
else:
    orders_live = _orders_live_impl


def demo_state():
    """Demo hesabı + canlı fiyatlarla değeri. Döner: (hesap, değerleme, EURUSD)."""
    acct = bk.demo_get(_me())
    syms = sorted({p["sym"] for p in acct["pos"].values()})
    q = md.get_live_quotes(syms + ["EURUSD=X"]) if (syms or acct["ccy"] == "EUR") else {}
    e = q.get("EURUSD=X") or {}
    eurusd = float(e["last"]) if (e.get("src") == "real" and e.get("last")) else acct.get("fx")
    return acct, bk.demo_value(acct, q, eurusd), eurusd


def demo_resolve(text):
    """Serbest metin (ticker ya da şirket adı) → (sembol | None, fiyat kaydı). İzleme listesi şart değildir."""
    raw = (text or "").strip()
    if not raw:
        return None, {}
    hit = ss.get("_demo_res")
    if hit and hit[0] == raw.upper() and hit[1]:
        sym = hit[1]
    else:
        sym = None
        cand = _SYM_RE.sub("", raw).upper()[:24]
        if cand and (md.get_quotes([cand]).get(cand) or {}).get("src") == "real":
            sym = cand
        else:
            res = md.search_symbols(raw[:40])
            sym = res[0]["ticker"] if res else (cand if cand in md.KNOWN else None)
        ss["_demo_res"] = (raw.upper(), sym)
    return sym, ((md.get_live_quotes([sym]).get(sym) or {}) if sym else {})


def demo_order(sym, side, qty, owner="manual", stop=None, tp=None, mode="regular", ticket=False):
    """Elle verilen demo emri: yalnızca canlı fiyattan dolar. Alımda isteğe bağlı Stop-Loss / Take-Profit.
    v5.4: hesap devre kesiciyle kilitliyse emir biletinden hiçbir emir, başka yerden de alım / açığa satış yapılamaz
    (pozisyon tablosundaki "Sell all / Cover all" riski azalttığı için açık kalır). Döner: (ok, mesaj)."""
    sym = str(sym or "").upper().strip()
    if bk.guard_locked(bk.demo_get(_me())) and (ticket or side in ("buy", "short")):
        return False, ("ACCOUNT BREACHED – loss limit exceeded. The order ticket is locked until you raise or switch "
                       "off the limit, or reset the account.")
    inst = bk.inst_ccy(sym)
    if inst is None:
        return False, (f"{sym} cannot be traded in the demo account — only stocks, ETFs, crypto and the gold / "
                       f"silver / oil futures, quoted in USD or EUR.")
    q = md.get_live_quotes([sym, "EURUSD=X"])         # v4.8: son 1 dakikalık bar
    qs = q.get(sym) or {}
    acct = bk.demo_get(_me())
    e = q.get("EURUSD=X") or {}
    eurusd = float(e["last"]) if (e.get("src") == "real" and e.get("last")) else acct.get("fx")
    fxm = bk.fx_mult(acct["ccy"], inst, eurusd)
    if fxm is None:
        return False, "The EUR/USD rate is not available right now, so this order cannot be converted."
    # v5.6: enstrümanın borsası kapalıysa emir hemen dolmaz — açılışa vorgemerkt edilir
    if side in ("buy", "sell") and not bk.market_open(sym):
        ref = float(qs["last"]) if (qs.get("src") == "real" and qs.get("last")) else 0.0
        if not ref:                                   # seans dışında canlı bar yoksa son kapanış
            ref = float((md.get_quotes([sym]).get(sym) or {}).get("last") or 0)
        stop_, tp_ = (float(stop or 0), float(tp or 0)) if side == "buy" else (0.0, 0.0)
        return bk.demo_edit(_me(), lambda a: bk.pend_add(a, sym, side, qty, 0.0, stop_, tp_, mode, kind="open",
                                                         est=ref, fxm=fxm)[:2])
    if qs.get("src") != "real" or not qs.get("last"):
        return False, f"No live price for {sym} right now — demo orders are only filled at real prices."
    px = float(qs["last"])
    stop, tp = (float(stop or 0), float(tp or 0)) if side == "buy" else (0.0, 0.0)
    if stop and stop >= px:
        return False, f"The stop-loss ({tr(stop)}) must be below the current price ({tr(px)})."
    if tp and tp <= px:
        return False, f"The take-profit ({tr(tp)}) must be above the current price ({tr(px)})."
    trail = round(px - stop, 6) if (stop and str(mode).lower().startswith("trail")) else 0.0
    plan = ({"stop": stop, "tp1": 0.0, "tp2": tp, "atr": 0.0, "tp1_done": True, "checked": time.time(), "trail": trail}
            if (stop or tp) else None)

    def run(a):
        if eurusd:
            a["fx"] = eurusd
        ok, msg, _ = bk.demo_trade(a, sym, side, qty, px, fxm, owner,
                                   ("Manual order" + ((f" · trailing SL {tr(stop)}" if trail else f" · SL {tr(stop)}") if stop else "")
                                    + (f" · TP {tr(tp)}" if tp else ""))
                                   if owner == "manual" else "Closed by hand", plan=plan)
        return ok, msg
    ok, msg = bk.demo_edit(_me(), run)
    verb = {"buy": "Bought", "cover": "Covered", "short": "Sold short"}.get(side, "Sold")
    return ok, (msg or f"{verb} {float(qty):g} {sym} at {tr(px)}")


def demo_limit(sym, side, qty, limit, stop=0.0, tp=0.0, mode="regular"):
    """v5.5: bekleyen limit emri verir (hemen dolmaz — kurs seviyeye gelince). Döner: (ok, mesaj)."""
    sym = str(sym or "").upper().strip()
    if bk.guard_locked(bk.demo_get(_me())):
        return False, ("ACCOUNT BREACHED – loss limit exceeded. The order ticket is locked until you raise or switch "
                       "off the limit, or reset the account.")
    if bk.inst_ccy(sym) is None:
        return False, (f"{sym} cannot be traded in the demo account — only stocks, ETFs, crypto and the gold / "
                       f"silver / oil futures, quoted in USD or EUR.")
    return bk.demo_edit(_me(), lambda a: bk.pend_add(a, sym, side, qty, limit, stop, tp, mode)[:2])


def _log_col(text):
    """Bot günlüğü rengi: alış / açığa satış kapama yeşil, satış / açığa satış kırmızı."""
    t_ = str(text or "").replace("ADD (stage 2) ", "")
    return UP if t_.startswith(("BUY", "COVER")) else DOWN if t_.startswith(("SELL", "SHORT")) else MUT


def _demo_actions():
    """Tablolardaki linklerle gelen işlemler (izleme listesinden çıkar, pozisyonu kapat, botu durdur / sil)."""
    if not _me():
        return
    rb_ = _consume("bot_rot")                           # v5.8: rotasyon botunu bir sonraki turda yeniden dengele
    if rb_:
        def _rf(a):
            for b in a.get("bots") or []:
                if b["id"] == rb_ and b.get("src") == "rotation":
                    b["rot_force"] = True
                    return b
        b_ = bk.demo_edit(_me(), _rf)
        if b_:
            st.toast(f'{b_["name"]}: rebalancing at the next check (within 15 minutes, while the market is open)')
    rm, sell, tg, dl = _consume("demo_rm"), _consume("demo_sell"), _consume("bot_tg"), _consume("bot_del")
    ed = _consume("demo_edit")
    pc = _consume("demo_pcancel")                       # v5.5: bekleyen limit emrini iptal et
    if pc:
        ok_, msg_ = bk.pend_cancel(_me(), str(pc)[:12])
        st.toast(msg_ if ok_ else f"⚠️ {msg_}")
    if ed:
        ss["_demo_set"] = dict(ss.get("_demo_set") or {}, mo_pos=ed)
        ss["_mo_open"] = True
    pick = _consume("demo_pick")
    for k_, d_ in (("demo_up", -1), ("demo_dn", 1)):    # v4.8: ↑ / ↓ (bileşen yoksa)
        v_ = _consume(k_)
        if v_:
            bk.demo_edit(_me(), lambda a, v_=v_, d_=d_: a.__setitem__("watch", move_item(a.get("watch") or [], v_, d_)))
    if pick:
        ss["_demo_set"] = dict(ss.get("_demo_set") or {}, demo_osym=str(pick)[:24])
    if rm:
        bk.demo_edit(_me(), lambda a: a.__setitem__("watch", [s for s in a.get("watch") or [] if s != rm]))
        st.toast(f"{rm} removed from the demo watchlist")
    if sell:
        acct = bk.demo_get(_me())
        p = acct["pos"].get(sell)
        if p:
            ok, msg = demo_order(p["sym"], "cover" if p.get("side") == "short" else "sell", p["qty"], owner=p["owner"])
            st.toast(msg if ok else f"⚠️ {msg}")
    if tg:
        def run(a):
            for b in a.get("bots") or []:
                if b["id"] == tg:
                    if not b.get("on") and bk.guard_locked(a):      # v5.4: kilitli hesapta bot başlamaz
                        return dict(b, _blocked=True)
                    b["on"] = not b.get("on")
                    b.pop("guard_paused", None)
                    return b
        b = bk.demo_edit(_me(), run, sync=True)
        if b and b.get("_blocked"):
            st.toast(f'⚠️ ACCOUNT BREACHED — {b["name"]} stays paused until the loss limit is raised, switched off '
                     f'or the account is reset')
        elif b:
            st.toast(f'{b["name"]} is {"running" if b["on"] else "paused"}')
    if dl:
        def run2(a):
            held = any(p["owner"] == dl for p in a["pos"].values())
            kind = next((b.get("src") for b in a.get("bots") or [] if b["id"] == dl), None)
            a["bots"] = [b for b in a.get("bots") or [] if b["id"] != dl]
            return held, kind
        held, kind = bk.demo_edit(_me(), run2, sync=True)
        st.toast("Bot deleted" + ((" — its open legs stay without a stop; close them under “Open bot positions”"
                                   if kind in ("pairs", "rotation") else
                                   " — its open positions stay and keep their stop / targets") if held else ""))


def alloc_html(parts, total, cur, center_k="Equity"):
    """Halka grafik (CSS): [(etiket, değer)] → renkli halka + açıklama."""
    tot = sum(max(0.0, v) for _, v in parts) or 1.0
    segs, acc, legend = [], 0.0, ""
    for i, (lab, v) in enumerate(parts):
        c = ALLOC_COLS[i % len(ALLOC_COLS)]
        share = max(0.0, v) / tot * 100
        segs.append(f"{c} {acc:.2f}% {acc + share:.2f}%")
        acc += share
        legend += (f'<div class="al-r"><span class="al-d" style="background:{c}"></span><span class="al-n">{esc(lab)}'
                   f'</span><span class="mono al-v">{money(v, cur, 0)}</span><span class="muted al-p">{share:.0f}%'
                   f'</span></div>')
    return (f'<div class="alloc"><div class="al-ring" style="background:conic-gradient({", ".join(segs)})">'
            f'<div class="al-hole"><span class="muted" style="font-size:10.5px">{esc(center_k)}</span>'
            f'<b class="mono">{big(total, cur)}</b></div></div><div class="al-leg">{legend}</div></div>')


def bot_profit_fig(trades, cur, rng="All", height=210):
    """Botların günlük gerçekleşen sonucu (satışlar) — sütun grafik."""
    rows = [t for t in trades if t.get("owner") != "manual" and t.get("pnl") is not None]
    if not rows:
        return None, 0.0, 0
    d = pd.DataFrame({"ts": [pd.Timestamp(t["ts"], unit="s", tz="UTC").tz_convert(md.TZ).normalize() for t in rows],
                      "pnl": [float(t["pnl"]) for t in rows]})
    cut = {"1w": 7, "1m": 31}.get(rng)
    if cut:
        d = d[d["ts"] >= pd.Timestamp.now(tz=md.TZ).normalize() - pd.Timedelta(days=cut)]
    if d.empty:
        return None, 0.0, 0
    g = d.groupby("ts")["pnl"].sum()
    best = float(g.abs().max())
    cols = [(ACCENT if v >= 0 else DOWN) if abs(v) >= best * 0.6 else ("#3A4763" if v >= 0 else "#5A3038")
            for v in g.values]
    fig = go.Figure(go.Bar(x=[x.strftime("%d.%m") for x in g.index], y=[float(v) for v in g.values],
                           marker_color=cols, hovertemplate="%{x}: %{y:,.2f} " + cur + "<extra></extra>"))
    _layout(fig, height, margin=dict(l=4, r=4, t=6, b=4))
    fig.update_layout(bargap=0.35)
    fig.update_xaxes(showgrid=False, type="category")
    return fig, float(g.mean()), int(len(g))


def _bot_when(ts):
    try:
        return pd.Timestamp(float(ts), unit="s", tz="UTC").tz_convert(md.TZ).strftime("%H:%M")
    except Exception:
        return "—"


def _bots_body():
    """Short Term'deki bot bölümü: Active bots · Bot Profit · Asset allocation (demo hesabı üzerinden)."""
    try:
        bk.bots_tick(md, only=_me())          # sayfa açıkken de 15 dakikalık kontrol kaçmasın
    except Exception:
        pass
    orders_check()
    flush_toasts()
    acct, val, _eu = demo_state()
    cur = acct["ccy"]
    try:                                      # v5.4: devre kesici burada da canlı değerle denetlenir
        gs_, gnew_ = bk.guard_check(_me(), acct["id"], val)
        if gnew_:
            acct = bk.demo_get(_me())
    except Exception:
        gs_ = {"locked": False}
    bots = acct.get("bots") or []
    now = time.time()
    nxt = (int(now // bk.BOT_SLOT) + 1) * bk.BOT_SLOT + bk.BOT_LAG
    last = max([float((b.get("last") or {}).get("ts") or 0) for b in bots] or [0])
    main_, side_ = st.columns([2.2, 1], gap="medium")
    with main_:
        with st.container(border=True):
            running = sum(1 for b in bots if b.get("on"))
            mkt = bk.us_session_open(now)
            H(f'<div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">'
              f'<span class="panel-title">Active bots</span><span style="display:flex;gap:6px;flex-wrap:wrap">'
              f'<span class="bchip" style="--c:{UP if running else MUT}">{running} running</span>'
              f'<span class="bchip" style="--c:{UP if mkt else WARN}">US market {"open" if mkt else "closed"}</span>'
              f'<span class="bchip" style="--c:{ACCENT}">next check ≈ {_bot_when(nxt)}</span>{_worker_chip()}</span></div>'
              f'<div class="muted small">Bots buy and sell on their own in your demo account <a class="lnk" '
              f'target="_self" href="{link(sec="Demo")}">“{esc(acct.get("name") or "Account")}”</a> '
              f'({money(val["equity"], cur, 0)}) · switch accounts in the Demo tab · checked every 15 minutes'
              f'{" · last check " + _bot_when(last) if last else ""}</div>')
            H(storage_line_html())               # v5.12: wo die Bots + Einstellungen gespeichert sind
            if gs_.get("locked"):
                H(breach_html(gs_, cur))
            if bots:
                rows = ""
                for b in bots:
                    stt = bk.bot_stats(acct, b["id"], val)
                    lc = b.get("last") or {}
                    strat = ("Pattern breakout · long · market filter" if b["src"] == "ai" else BOT_SRC_NAME[b["src"]] if (
                        b["src"] in en.STRAT_PARAMS or b["src"] in ("pairs", "rotation"))
                             else f'Filter: {(b.get("flt") or {}).get("name", "—")}')
                    on = bool(b.get("on"))
                    note = lc.get("note") or ((str(lc.get("buys", 0)) + " bought, " + str(lc.get("sells", 0)) + " sold")
                                              if lc else "waiting for the first check")
                    rows += (
                        f'<tr><td><span style="display:flex;align-items:center;gap:10px"><span class="bot-ic" '
                        f'style="--c:{ALLOC_COLS[bots.index(b) % len(ALLOC_COLS)]}">🤖</span><span><b>{esc(b["name"])}'
                        f'</b><span class="bsub">{esc(strat)} · {esc(_bot_uni_txt(b))}</span>'
                        f'{_bot_extra_html(b)}'
                        f'<span class="bsub bnote">{("Last check " + _bot_when(lc.get("ts")) + " · " + str(int(lc.get("checked") or 0)) + " checked · ") if lc else ""}'
                        f'{esc(note)}</span></span></span></td><td><div>{money(stt["value"], cur, 0)}</div>'
                        f'<div class="bsub">{stt["open"]} open · {stt["closed"]} closed</div></td>'
                        f'<td style="color:{col(stt["pnl"])};font-weight:700"><div>{"+" if stt["pnl"] >= 0 else ""}'
                        f'{money(stt["pnl"], cur)}</div><div class="bsub">'
                        f'{("hit rate " + tr(stt["win"], 0) + "%") if stt["win"] is not None else "no closed trade"}'
                        f'</div></td><td style="color:{col(stt["avg_day"])}">{"+" if stt["avg_day"] >= 0 else ""}'
                        f'{money(stt["avg_day"], cur)}</td><td style="white-space:nowrap"><span class="bstat '
                        f'{"on" if on else "off"}">{"Active" if on else "Paused"}</span>'
                        + ('<div class="bsub" style="color:#F87171;margin-top:4px">by circuit breaker</div>'
                           if (not on and b.get("guard_paused")) else "")
                        + f'<div class="bsub" '
                        f'style="margin-top:6px"><a class="lnk" target="_self" href="{link(bot_tg=b["id"], f="bots")}">'
                        f'{"Pause" if on else "Resume"}</a> · <a class="lnk" style="color:{DOWN}" target="_self" '
                        f'href="{link(bot_del=b["id"], f="bots")}">Delete</a></div></td></tr>')
                H(f'<div style="overflow-x:auto;margin-top:8px"><table class="jt bt"><thead><tr><th>Bot · strategy</th>'
                  f'<th>Current value</th><th>Total P/L</th><th>Avg. daily</th><th>Status</th></tr></thead><tbody>'
                  f'{rows}</tbody></table></div>')
            else:
                H('<div class="muted" style="padding:12px 0 4px 0">No bot yet. Create one below — it trades the demo '
                  'account automatically with the AI filter, a ready-made strategy (Double Donchian, Flag after a '
                  'strong advance) or one of your own filters.</div>')
            render_bot_form(acct)
            brow = [r for r in val["rows"] if r["owner"] != "manual"]
            if brow:
                rows = "".join(
                    f'<tr><td><span style="display:flex;align-items:center;gap:9px">{avatar(r["sym"], 26)}<b>'
                    f'{esc(r["sym"])}</b></span></td><td style="text-align:left;font-family:inherit">{esc(r["bot"])}'
                    f'</td><td>{r["qty"]:g}{"<span class=sidechip>SHORT</span>" if r.get("side") == "short" else ""}'
                    f'</td><td style="color:{SOFT}">{tr(r["entry"])}</td>'
                    f'<td>{tr(r["last"])}</td>'
                    f'<td style="color:{DOWN}">{tr(r["stop"]) if r.get("stop") else "—"}</td><td style="color:{UP}">'
                    f'{("✓ " if r.get("tp1_done") else "") + tr(r["tp1"]) if r.get("tp1") else ("trail" if r.get("trail_n") or r.get("trail_kj") or r.get("trail_cloud") else "—")}</td>'
                    f'<td style="color:{col(r["pnl"])};font-weight:700">{"+" if r["pnl"] >= 0 else ""}'
                    f'{money(r["pnl"], cur)} <span class="bsub" style="display:inline">({pct(r["pnl_pct"], 1)})</span>'
                    f'</td><td><a class="lnk small" target="_self" href="{link(demo_sell=r["key"], f="bots")}">'
                    f'Close</a></td></tr>' for r in brow)
                H(f'<div style="font-size:12px;font-weight:700;margin:10px 0 2px 0">Open bot positions</div>'
                  f'<div style="overflow-x:auto"><table class="jt bt"><thead><tr><th>Symbol</th><th style="text-align:'
                  f'left">Bot</th><th>Qty</th><th>Entry</th><th>Last</th><th>Stop</th><th>TP1</th><th>P/L</th><th>'
                  f'</th></tr></thead><tbody>{rows}</tbody></table></div>')
            logs = list(reversed(acct.get("log") or []))[:8]
            if logs:
                H('<div style="font-size:12px;font-weight:700;margin:10px 0 2px 0">Bot activity</div>' + "".join(
                    f'<div class="blog"><span class="mono muted">{pd.Timestamp(l["ts"], unit="s", tz="UTC").tz_convert(md.TZ).strftime("%d.%m %H:%M")}'
                    f'</span><b>{esc(l["sym"])}</b><span style="color:{_log_col(l["text"])}">'
                    f'{esc(l["text"])}</span><span class="muted">{esc(l["bot"])}</span></div>' for l in logs))
    with side_:
        with st.container(border=True):
            H('<div class="hd"><span class="panel-title">Bot Profit</span></div>')
            rng = seg("Range", ["All", "1w", "1m"], "bot_rng", "All")
            fig, avg, nd = bot_profit_fig(acct.get("trades") or [], cur, rng)
            upl = sum(r["pnl"] for r in val["rows"] if r["owner"] != "manual")
            rpl = sum(t["pnl"] for t in acct.get("trades") or [] if t.get("owner") != "manual"
                      and t.get("pnl") is not None)
            H(f'<div class="bp-k"><div><span class="muted small">Avg. daily profit</span><b class="mono" '
              f'style="color:{col(avg)}">{"+" if avg >= 0 else ""}{money(avg, cur)}</b></div><div><span class="muted '
              f'small">Realised</span><b class="mono" style="color:{col(rpl)}">{"+" if rpl >= 0 else ""}'
              f'{money(rpl, cur)}</b></div><div><span class="muted small">Open P/L</span><b class="mono" '
              f'style="color:{col(upl)}">{"+" if upl >= 0 else ""}{money(upl, cur)}</b></div></div>')
            if fig is not None:
                plot(fig, key="bot_profit")
            else:
                H('<div class="muted small" style="padding:18px 0">No closed bot trade in this range yet — the '
                  'daily bars appear after the first sale.</div>')
        with st.container(border=True):
            H('<span class="panel-title">Asset allocation</span>')
            parts = [("Cash", val["cash"])]
            agg = {}
            for r in val["rows"]:
                agg[r["sym"]] = agg.get(r["sym"], 0.0) + r["value"]
            top = sorted(agg.items(), key=lambda x: -x[1])
            parts += top[:6]
            if len(top) > 6:
                parts.append(("Other", sum(v for _, v in top[6:])))
            H(alloc_html(parts, val["equity"], cur)
              + f'<div class="bp-k" style="margin-top:8px"><div><span class="muted small">Profit</span><b class="mono" '
                f'style="color:{col(val["total"])}">{"+" if val["total"] >= 0 else ""}{money(val["total"], cur)}</b>'
                f'</div><div><span class="muted small">Positions</span><b class="mono">{money(val["invested"], cur, 0)}'
                f'</b></div><div><span class="muted small">Cash</span><b class="mono">{money(val["cash"], cur, 0)}</b>'
                f'</div></div>')


if _frag0 is not None:
    try:
        bots_live = _frag0(run_every=120)(_bots_body)        # sayfa açıkken iki dakikada bir tazelenir
    except TypeError:
        bots_live = _bots_body
else:
    bots_live = _bots_body


def render_bots_section(hist=None):
    anchor("bots")
    H(f'<div class="sec-head" style="margin-top:14px"><span class="sec-no">AUTO</span><h3>Trading bots</h3>'
      f'<span class="muted small">automatic buying and selling in the demo account — paper money, live prices'
      f'</span></div>')
    with st.container(key="pg_bots"):
        bots_live()
    if hist is not None:
        with st.expander("Manual trade journal", expanded=False):
            render_journal(hist)


def render_demo():
    """Demo reiter — v4.6: tüm içerik tek bir anahtarlı kapta (daha ferah aralıklar yalnızca burada)."""
    orders_check()               # v4.8: sayfa açılırken bekleyen SL / TP emirleri canlı fiyatla kontrol edilir
    flush_toasts()
    ss["_demo_sig"] = _demo_sig()
    orders_live()
    with st.container(key="pg_demo"):
        _render_demo_body()


def px_step(px):
    """Fiyata göre +/− adımı ve gösterim biçimi."""
    px = float(px or 0)
    if px < 2:
        return 0.001, "%.4f"
    if px < 20:
        return 0.01, "%.2f"
    if px < 200:
        return 0.05, "%.2f"
    if px < 2000:
        return 0.5, "%.2f"
    return 5.0, "%.2f"


def result_line(qty, ref, target, fxm, cur, label="Result"):
    """'Result: +$X.XX (+y %)' — hedef / stop fiyatı tetiklenirse beklenen kâr / zarar (komisyonsuz)."""
    if not (qty and ref and target):
        return f'<div class="sltp-res muted">{label}: —</div>'
    v = float(qty) * (float(target) - float(ref)) * float(fxm or 1.0)
    c_ = UP if v >= 0 else DOWN
    return (f'<div class="sltp-res"><span class="muted">{label}:</span> <b class="mono" style="color:{c_}">'
            f'{"+" if v >= 0 else "−"}{money(abs(v), cur)}</b> <span class="muted">({pct((float(target) / float(ref) - 1) * 100)})'
            f'</span></div>')


def sltp_inputs(prefix, sym, ref, qty, last, fxm, cur, cur_orders=None, on_off=None, tkey=None):
    """İki ayrı anahtar (Take profit · Stop loss); açılınca +/− düğmeli fiyat alanı ve altında beklenen sonuç.
    Stop loss'ta Regular (sabit) / Trailing (iz süren). ref = sonuç için baz fiyat (yeni emirde fiyat, pozisyonda
    giriş), last = doğrulama ve varsayılanlar için son fiyat. Döner: (tp, sl, mode) — kapalı taraf 0."""
    k = f"{prefix}_{re.sub(r'[^A-Za-z0-9]', '_', sym)}"
    tk = tkey or k                           # anahtarlar / mod (emir biletinde sembol değişince açık kalır)
    co = cur_orders or {}
    base = float(last or ref or 0)
    step, fmt = px_step(base)
    dec = 4 if fmt == "%.4f" else 2
    if cur_orders is not None:               # pozisyonun emirleri başka yerde değiştiyse (iz süren stop, tetik) eşitle
        sig = (round(float(co.get("stop") or 0), 6), round(float(co.get("tp") or 0), 6), co.get("mode"))
        if ss.get(f"{k}_sig") != sig:
            ss[f"{k}_sig"] = sig
            ss[f"{tk}_tp_on"], ss[f"{tk}_sl_on"] = bool(co.get("tp")), bool(co.get("stop"))
            ss[f"{tk}_slm"] = "Trailing" if co.get("mode") == "trailing" else "Regular"
            if base > 0:
                ss[f"{k}_tp"] = round(float(co.get("tp") or base * 1.05), dec)
                ss[f"{k}_sl"] = round(float(co.get("stop") or base * 0.97), dec)
    # varsayılanlar yalnızca bir kez (oturum durumu) — widget'a ayrıca value verilmez
    ss.setdefault(f"{tk}_tp_on", bool(co.get("tp")))
    ss.setdefault(f"{tk}_sl_on", bool(co.get("stop")))
    ss.setdefault(f"{tk}_slm", "Trailing" if co.get("mode") == "trailing" else "Regular")
    if base > 0:
        ss.setdefault(f"{k}_tp", round(float(co.get("tp") or base * 1.05), dec))
        ss.setdefault(f"{k}_sl", round(float(co.get("stop") or base * 0.97), dec))
    c1, c2 = st.columns(2, gap="medium")
    tp = sl = 0.0
    with c1:
        with st.container(key=f"sltp_tp_{k}"):
            on = toggle("Take profit", f"{tk}_tp_on", on_change=on_off, args=("tp",) if on_off else ())
            if on and base > 0:
                tp = st.number_input("Take-profit price", min_value=0.0, step=step, format=fmt, key=f"{k}_tp",
                                     label_visibility="collapsed")
                H(result_line(qty, ref, tp, fxm, cur))
                if tp and tp <= base:
                    H(f'<div class="sltp-warn">Must be above the current price {tr(base)}.</div>')
            elif on:
                H('<div class="sltp-res muted">Needs a live price.</div>')
    with c2:
        with st.container(key=f"sltp_sl_{k}"):
            on = toggle("Stop loss", f"{tk}_sl_on", on_change=on_off, args=("sl",) if on_off else ())
            mode = "Regular"
            if on and base > 0:
                sl = st.number_input("Stop-loss price", min_value=0.0, step=step, format=fmt, key=f"{k}_sl",
                                     label_visibility="collapsed")
                H(result_line(qty, ref, sl, fxm, cur))
                # fiyat alanları iki sütunda aynı hizada kalsın → stop türü sonucun altında
                H('<div class="sltp-lbl">Stop type</div>')
                mode = seg("Stop type", ["Regular", "Trailing"], f"{tk}_slm", "Regular") or "Regular"
                if mode == "Trailing" and sl and sl < base:
                    H(f'<div class="sltp-note2">Trails {tr(base - sl, dec)} below the highest price since the order — '
                      f'it only moves up.</div>')
                if sl and sl >= base:
                    H(f'<div class="sltp-warn">Must be below the current price {tr(base)}.</div>')
            elif on:
                H('<div class="sltp-res muted">Needs a live price.</div>')
    return float(tp or 0), float(sl or 0), mode


def _next_tp(r):
    if r.get("tp1") and not r.get("tp1_done"):
        return tr(r["tp1"])
    return tr(r["tp2"]) if r.get("tp2") else "—"


def orders_editor(rows, cur):
    """v4.8: her açık pozisyon için SL / TP — anahtarla anında kapat, fiyatı +/− ile ayarla, Regular / Trailing."""
    if not rows:
        return
    keys = [r["key"] for r in rows]
    byk = {r["key"]: r for r in rows}
    if ss.get("mo_pos") not in keys:
        ss["mo_pos"] = keys[0]
    anchor("demo_orders")
    with st.expander("Stop loss / take profit for open positions", expanded=bool(ss.pop("_mo_open", False))):
        k = st.selectbox("Position", keys, key="mo_pos",
                         format_func=lambda x: f'{byk[x]["sym"]} · {byk[x]["qty"]:g} sh · '
                                               f'{"manual" if byk[x]["owner"] == "manual" else byk[x]["bot"]} · '
                                               f'last {tr(byk[x]["last"])}')
        r = byk[k]
        acct = bk.demo_get(_me())
        p = acct["pos"].get(k) or {}
        co = bk.pos_orders(p) if p else {}
        if r["owner"] != "manual" and not r.get("manual_orders"):
            H('<div class="muted small" style="padding-bottom:2px">This position belongs to a bot. Saving your own orders '
              'replaces the bot\'s exit plan (partial sale at TP1, ATR trailing) for it.</div>')

        def off(side, k=k):          # anahtar kapatılınca o emir hemen iptal edilir
            pre = f"pe_{re.sub(r'[^A-Za-z0-9]', '_', k)}"
            if ss.get(f"{pre}_{side}_on"):
                return
            ok, msg = (bk.demo_set_orders(_me(), k, tp=0) if side == "tp" else bk.demo_set_orders(_me(), k, stop=0))
            ss["_mo_open"] = True
            toast_later((("Take profit" if side == "tp" else "Stop loss") + f' cancelled for {byk[k]["sym"]}') if ok else msg)

        tp, sl, mode = sltp_inputs("pe", k, r["entry"], r["qty"], r["last"], r.get("fxm") or 1.0, cur, co, on_off=off)
        H('<div class="muted" style="font-size:11px">Result = profit / loss of the whole position against your entry '
          f'{tr(r["entry"])} if the order fills. Switching a toggle off cancels that order at once.</div>')
        if button("Save orders", key=f"mo_save_{k}", primary=True):
            pre = f"pe_{re.sub(r'[^A-Za-z0-9]', '_', k)}"
            ok, msg = bk.demo_set_orders(_me(), k, stop=sl if ss.get(f"{pre}_sl_on") else 0,
                                         tp=tp if ss.get(f"{pre}_tp_on") else 0, mode=mode.lower(),
                                         last=r["last"] if r.get("live") else None)
            if ok:
                ss["_mo_open"] = True
                st.toast(f'{r["sym"]}: {msg}')
                st.rerun()
            else:
                st.warning(msg)


def _acct_opt(a):
    return f'{a["name"]}  ·  {money(a["equity"], a["ccy"], 0)}'


def _demo_acc_cb():
    """Hesap seçimi değişti → etkin hesap değişir (sayfa yeni hesapla çizilir; hiçbir veri silinmez)."""
    v = ss.get("demo_acc")
    if v and v != "__new__":
        bk.demo_switch(_me(), v)


def render_demo_accounts(acct):
    """v4.7: hesap seçimi, yeni hesap ve çark menüsü (yeniden adlandır · sıfırla · sil)."""
    accts = bk.demo_accounts(_me())
    ids = [a["id"] for a in accts]
    by = {a["id"]: a for a in accts}
    if ss.get("demo_acc") not in ids + ["__new__"] or (ss.get("demo_acc") != "__new__" and ss.get("demo_acc") != acct["id"]):
        ss["demo_acc"] = acct["id"]
    with st.container(border=True, key="demo_accts"):
        H(f'<div class="hd acct-head"><span class="panel-title">Accounts</span><span class="pos-n">{len(accts)} / '
          f'{bk.DEMO_MAX_ACCTS}</span></div>')
        H('<div class="hd set-lab">Paper trading account</div>')
        c_sel, c_gear = st.columns([5, 1.25], gap="small", vertical_alignment="bottom")
        with c_sel:
            st.selectbox("Paper trading account", ids + ["__new__"], key="demo_acc", label_visibility="collapsed",
                         format_func=lambda i: "+  Create account…" if i == "__new__" else _acct_opt(by[i]),
                         on_change=_demo_acc_cb)
        with c_gear:
            with st.popover("⚙", help="Rename, reset or delete this account"):
                _demo_manage(acct, len(accts))
        if ss.get("demo_acc") == "__new__":
            _demo_create_form()
        else:
            a = by[acct["id"]]
            H(f'<div class="acct-meta"><span>{CUR[a["ccy"]]} {a["ccy"]}</span><span>started with '
              f'{money(a["start"], a["ccy"], 0)}</span><span>{a["positions"]} open</span>'
              f'<span>{a["bots"]} bot{"" if a["bots"] == 1 else "s"} running</span></div>')


def _demo_create_form():
    H('<div class="hd acct-form-t">New paper trading account</div>')
    name = st.text_input("Account name", key="demo_new_name", max_chars=bk.DEMO_NAME_MAX,
                         placeholder="e.g. FundedAccount, Swing-Depot, CFD EUR")
    H('<div class="hd set-lab">Account currency</div>')
    ccy = seg("Account currency", list(bk.DEMO_CCYS), "demo_new_ccy", "USD", fmt=lambda c: f"{CUR[c]}  {c}") or "USD"
    H('<div class="hd set-lab">Starting balance</div>')
    if ss.get("demo_new_start") not in bk.DEMO_STARTS:
        ss["demo_new_start"] = 25000
    start = st.radio("Starting balance", list(bk.DEMO_STARTS), key="demo_new_start", label_visibility="collapsed",
                     format_func=lambda v: f"{CUR.get(ccy, '')}{int(v):,}".replace(",", "."))
    # dar sütun: düğmeler alt alta (yan yana sığmayıp metin kırpılmasın)
    go_ = button("Create account", key="demo_new_go", primary=True)
    cancel = button("Cancel", key="demo_new_cancel")
    if cancel:
        ss["_demo_set"] = {"demo_acc": bk.demo_user(_me())["active"], "demo_new_name": ""}
        st.rerun()
    if go_:
        ok, msg, aid = bk.demo_create(_me(), name, int(start), ccy)
        if ok:
            ss["_demo_set"] = {"demo_acc": aid, "demo_new_name": ""}
            st.toast(f"{msg} — {money(start, ccy, 0)}")
            st.rerun()
        else:
            st.warning(msg)


def _demo_manage(acct, n_accts):
    """Çark menüsü: etkin hesabı yeniden adlandır, sıfırla ya da kalıcı olarak sil."""
    aid, nm, cur = acct["id"], acct.get("name") or "Account", acct["ccy"]
    H(f'<div class="hd mng-t">Manage “{esc(nm)}”</div>')
    # yeniden adlandır
    H('<div class="hd mng-s">Rename</div>')
    if ss.get(f"mng_name_{aid}") is None:
        ss[f"mng_name_{aid}"] = nm
    new_nm = st.text_input("Account name", key=f"mng_name_{aid}", max_chars=bk.DEMO_NAME_MAX,
                           label_visibility="collapsed")
    if button("Save name", key=f"mng_rename_{aid}"):
        ok, msg = bk.demo_rename(_me(), aid, new_nm)
        if ok:
            st.toast(msg)
            st.rerun()
        else:
            st.warning(msg)
    H('<div class="mng-hr"></div>')
    # sıfırla
    H('<div class="hd mng-s">Reset</div><div class="hd muted mng-d">Starts this account over: positions, orders and '
      'history are deleted; name, watchlist and bots (paused) stay. Other accounts are not touched.</div>')
    if ss.get(f"mng_ccy_{aid}") not in bk.DEMO_CCYS:
        ss[f"mng_ccy_{aid}"] = cur
    if ss.get(f"mng_start_{aid}") not in bk.DEMO_STARTS:
        ss[f"mng_start_{aid}"] = int(acct["start"])
    # menü bir sütunun içinde: Streamlit tek düzey iç içe sütuna izin verir → alanlar alt alta
    rc = st.selectbox("Currency", list(bk.DEMO_CCYS), key=f"mng_ccy_{aid}", format_func=lambda c: f"{CUR[c]}  {c}")
    rs = st.selectbox("Starting balance", list(bk.DEMO_STARTS), key=f"mng_start_{aid}",
                      format_func=lambda v: f"{CUR.get(rc, '')}{int(v):,}".replace(",", "."))
    sure_r = st.checkbox("Yes, reset this account", key=f"mng_rsure_{aid}")
    if button("Reset account", key=f"mng_reset_{aid}"):
        if sure_r:
            bk.demo_reset(_me(), int(rs), rc, acc_id=aid)
            ss["_demo_set"] = {f"mng_rsure_{aid}": False}
            st.toast(f"“{nm}” reset to {money(rs, rc, 0)}")
            st.rerun()
        else:
            st.warning("Tick the box first — a reset cannot be undone.")
    H('<div class="mng-hr"></div>')
    # sil
    H('<div class="hd mng-s" style="color:#F87171">Delete</div>')
    if n_accts <= 1:
        H('<div class="hd muted mng-d">This is your only account — it cannot be deleted. Create another one first, or '
          'reset this one.</div>')
    else:
        H(f'<div class="hd muted mng-d">Removes “{esc(nm)}” with all its positions, orders, history, watchlist and bots '
          f'for good.</div>')
        sure_d = st.checkbox(f"Yes, delete “{nm}” permanently", key=f"mng_dsure_{aid}")
        if button("Delete account", key=f"mng_delete_{aid}"):
            if sure_d:
                ok, msg = bk.demo_delete(_me(), aid)
                if ok:
                    ss["_demo_set"] = {"demo_acc": bk.demo_user(_me())["active"]}
                    st.toast(msg)
                    st.rerun()
                else:
                    st.warning(msg)
            else:
                st.warning("Tick the box first — deleting cannot be undone.")


# ---------------------------------------------------------------------------------------------------------------
# v5.4 — Demo sol sütun: pozisyon büyüklüğü hesaplayıcı, risk & maruziyet, Prop-Firm devre kesici
# ---------------------------------------------------------------------------------------------------------------
GUARD_PER_LABEL = {"week": "Weekly", "month": "Monthly"}
HP_DARK, HP_LIGHT = "#0E9F6E", UP          # v5.5: koyu yeşil (health 100–75) · açık yeşil (75–50)
# seviye → (rozet metni, renk, rozet zemini) — çubuk da aynı rengi alır
GUARD_LEVEL = {"off": ("Off", MUT, NEU_BG), "ok": ("Healthy", HP_DARK, "rgba(14,159,110,.15)"),
               "good": ("Good", HP_LIGHT, UP_BG), "warn": ("Warning", WARN, WARN_BG),
               "red": ("Critical", DOWN, DOWN_BG), "breach": ("Breached", "#0A0B0D", DOWN)}
RC_NONE = "— no company (manual) —"


def rc_resolve(pick):
    """Hesaplayıcıdaki seçim (ticker ya da şirket adı) → (sembol | None, canlı fiyat). Emir biletinden ayrı önbellek."""
    raw = (pick or "").strip()
    if not raw or raw == RC_NONE:
        return None, {}
    hit = ss.get("_rc_res")
    if hit and hit[0] == raw.upper():
        sym = hit[1]
    else:
        cand = _SYM_RE.sub("", raw).upper()[:24]
        if cand and (md.get_quotes([cand]).get(cand) or {}).get("src") == "real":
            sym = cand
        else:
            res = md.search_symbols(raw[:40])
            sym = res[0]["ticker"] if res else (cand if cand in md.KNOWN else None)
        ss["_rc_res"] = (raw.upper(), sym)
    return sym, ((md.get_live_quotes([sym]).get(sym) or {}) if sym else {})


def rc_options(acct, val, osym):
    """Açılır listedeki şirketler: emir bileti + açık pozisyonlar + demo izleme listesi (sırayla, tekrarsız)."""
    out = []
    for x in ([osym] if osym else []) + [r["sym"] for r in val["rows"]] + list(acct.get("watch") or []):
        if x and x not in out:
            out.append(x)
    return out


def _san(sym):
    return re.sub(r"[^A-Za-z0-9]", "_", str(sym or ""))


def _is_frac(sym):
    """Kripto kesirli adetle işlem görür (BTC-USD …)."""
    return str(sym or "").upper().endswith(("-USD", "-EUR"))


def risk_size(equity, cash, entry, stop, fxm, mode, pct_, amt, frac=False):
    """Pozisyon büyüklüğü = risk tutarı ÷ ((giriş − stop) × kur) — serbest nakitle sınırlı (long).
    mode: '%' (özsermayenin yüzdesi) | 'amt' (hesap para biriminde sabit tutar). Döner: dict (hata varsa 'err')."""
    entry, stop, fxm = float(entry or 0), float(stop or 0), float(fxm or 1.0)
    risk = float(equity or 0) * float(pct_ or 0) / 100.0 if mode == "%" else float(amt or 0)
    out = {"risk_target": risk, "qty": 0.0}
    if entry <= 0 or stop <= 0:
        return dict(out, err="Enter an entry price and a stop-loss price.")
    if stop >= entry:
        return dict(out, err="For a long trade the stop-loss must be below the entry price.")
    if risk <= 0:
        return dict(out, err="Set a risk above zero.")
    per = (entry - stop) * fxm

    def rnd(q):
        return (int(q * 10000 + 1e-9) / 10000.0) if frac else float(int(q + 1e-9))
    q_risk = rnd(risk / per)
    q_cash = rnd(max(0.0, float(cash or 0)) / (entry * fxm))
    q = min(q_risk, q_cash)
    return dict(out, qty=q, q_risk=q_risk, capped=q_risk > q_cash, value=q * entry * fxm, risk=q * per,
                dist=entry - stop, dist_pct=(entry - stop) / entry * 100.0)


def render_risk_calc(acct, val, cur, eurusd, osym, qs, locked):
    """Risk & Position Size Calculator. v5.5: şirket açılır listeden seçilir (ya da hiç seçilmez — tamamen elle),
    seçilince canlı kurs parlak yazıyla görünür ve giriş fiyatı ondan gelir."""
    with st.container(border=True, key="demo_rcalc"):
        H('<div class="hd acct-head"><span class="panel-title">Position size</span></div>'
          '<div class="hd rk-sub">How much to buy so that a hit stop costs no more than your risk per trade.</div>')
        opts = [RC_NONE] + rc_options(acct, val, osym)
        if ss.get("rc_osym") != osym:                 # emir biletindeki sembol değişti → seçim onu izler
            ss["rc_osym"] = osym
            ss["rc_pick"] = osym or ss.get("rc_pick") or RC_NONE
        if ss.get("rc_pick") and ss["rc_pick"] not in opts:
            opts = opts + [ss["rc_pick"]]
        ss.setdefault("rc_pick", RC_NONE)
        try:                                          # yeni Streamlit: listede olmayan ticker da yazılabilir
            pick = st.selectbox("Company", opts, key="rc_pick", accept_new_options=True,
                                help="Optional — pick a company to load its live price, or leave it on manual and "
                                     "type the entry and stop yourself.")
        except TypeError:
            pick = st.selectbox("Company", opts, key="rc_pick",
                                help="Optional — pick a company to load its live price, or leave it on manual and "
                                     "type the entry and stop yourself.")
        sym, sq = rc_resolve(pick)
        live = float(sq["last"]) if (sym and sq.get("src") == "real" and sq.get("last")) else None
        inst = bk.inst_ccy(sym) if sym else None
        fxm = (bk.fx_mult(cur, inst, eurusd) if inst else None) or 1.0
        k_ = f"demo_{_san(sym)}" if sym else None     # bilet stopu yalnız aynı sembolde devralınır
        tsl = (float(ss.get(f"{k_}_sl") or 0) if (k_ and sym == osym and ss.get("demo_new_sl_on")
                                                  and ss.get("demo_oside", "Buy") == "Buy") else 0.0)
        frac = _is_frac(sym)
        unit = "units" if frac else "sh"
        if sym and live:
            chp = sq.get("change_pct")
            cc = col(chp) if chp is not None else MUT
            nm = (md.company_name(sym) or "")[:26]
            H(f'<div class="rk-px"><span class="nm">{esc(sym)}{" · " + esc(nm) if nm else ""}</span>'
              f'<span><b>{tr(live, pdec(sym, live))}</b> <span class="st" style="color:{cc}">'
              f'{pct(chp) if chp is not None else ""}</span></span></div>')
        elif sym:
            H(f'<div class="rk-px"><span class="nm">{esc(sym)}</span><span class="st">no live price</span></div>')
        elif pick != RC_NONE:
            H(f'<div class="rk-px"><span class="nm">Nothing found for “{esc(str(pick)[:24])}”</span></div>')
        ss.setdefault("rc_sync", True)
        sync = toggle("Use live price as entry", "rc_sync",
                      help="On: the entry follows the live price of the company above, and the stop follows the order "
                           "ticket's stop-loss for the same symbol. Off: type both yourself.")
        base = live or float(ss.get("rc_entry") or 0) or 100.0
        step, fmt = px_step(base)
        dec = 4 if fmt == "%.4f" else 2
        if ss.get("rc_sym") != sym:                      # sembol değişti → stop yeni fiyata göre yeniden önerilir
            ss["rc_sym"] = sym
            if sync and live:
                ss["rc_entry"] = round(live, dec)
                ss["rc_stop"] = round(live * 0.97, dec)
        e_lock, s_lock = bool(sync and live), bool(sync and tsl > 0)
        if e_lock:
            ss["rc_entry"] = round(live, dec)
        if s_lock:
            ss["rc_stop"] = round(tsl, dec)
        if not ss.get("rc_entry"):
            ss["rc_entry"] = round(base, dec)
        if not ss.get("rc_stop"):
            ss["rc_stop"] = round(float(ss["rc_entry"]) * 0.97, dec)
        with st.container(key="rc_px"):              # giriş + stop yan yana (sütun daha kısa kalır)
            c_e, c_s = st.columns(2, gap="small")
            with c_e:
                entry = st.number_input("Entry price", min_value=0.0, step=step, format=fmt, key="rc_entry",
                                        disabled=e_lock, help="Live price of the order-ticket symbol" if e_lock else None)
            with c_s:
                stop = st.number_input("Stop loss", min_value=0.0, step=step, format=fmt, key="rc_stop",
                                       disabled=s_lock, help="Stop-loss from the order ticket" if s_lock else None)
        H('<div class="hd rk-lab">Max. risk per trade</div>')
        mode = seg("Risk as", ["%", "amt"], "rc_mode", "%",
                   fmt=lambda m: "% of equity" if m == "%" else f"Amount {CUR.get(cur, '')}") or "%"
        rp = ra = 0.0
        if mode == "%":
            if not ss.get("rc_pct"):
                ss["rc_pct"] = 1.0
            rp = st.number_input("Risk in % of equity", min_value=0.05, max_value=100.0, step=0.25, format="%.2f",
                                 key="rc_pct", label_visibility="collapsed")
        else:
            ka = f"rc_amt_{acct['id']}"
            if not ss.get(ka):
                ss[ka] = float(round(float(val["equity"]) * 0.01, 0))
            ra = st.number_input(f"Risk amount in {cur}", min_value=0.0, step=50.0, format="%.2f", key=ka,
                                 label_visibility="collapsed")
        r = risk_size(val["equity"], val.get("free", val["cash"]), entry, stop, fxm, mode, rp, ra, frac=frac)
        eqv = max(float(val["equity"]), 1e-9)
        if r.get("err"):
            H(f'<div class="rk-out"><div class="rk-kv"><span>Risk budget</span><b>{money(r["risk_target"], cur)}</b>'
              f'</div></div><div class="rk-note">{esc(r["err"])}</div>')
        else:
            H(f'<div class="rk-out">'
              f'<div class="rk-kv"><span>Position size</span><b class="big">{r["qty"]:,.{4 if frac else 0}f} {unit}</b></div>'
              f'<div class="rk-kv"><span>Position value</span><b>{money(r["value"], cur)}</b></div>'
              f'<div class="rk-kv"><span>Risk amount</span><b style="color:{DOWN}">{money(r["risk"], cur)}'
              f' <i>{tr(r["risk"] / eqv * 100, 2)}%</i></b></div>'
              f'<div class="rk-kv"><span>Stop distance</span><b>{tr(r["dist"], dec)} <i>{tr(r["dist_pct"], 2)}%</i></b>'
              f'</div></div>'
              + (f'<div class="rk-warn">Capped by your free cash — the risk alone would allow '
                 f'{r["q_risk"]:,.{4 if frac else 0}f} {unit}.</div>' if r.get("capped") else "")
              + (f'<div class="rk-note">Converted at EUR/USD {tr(eurusd, 4)}.</div>'
                 if (inst and inst != cur and eurusd) else ""))
        go_ = button("Use in order ticket →", key="rc_apply", primary=True,
                     disabled=bool(locked or not r.get("qty")))
        if go_ and r.get("qty") and not locked:
            upd = {"demo_oqty": float(r["qty"]), "demo_oside": "Buy"}
            if sym:
                upd.update({"demo_osym": sym, "demo_new_sl_on": True,
                            f"demo_{_san(sym)}_sl": round(float(stop), dec)})
                msg = f'Order ticket: buy {r["qty"]:g} {sym} · stop-loss {tr(stop, dec)}'
            else:
                msg = f'Order ticket: {r["qty"]:g} shares — choose a symbol there to add the stop-loss'
            ss["_demo_set"] = dict(ss.get("_demo_set") or {}, **upd)
            toast_later(msg)
            st.rerun()


def breach_html(gs, cur, wide=False):
    """ACCOUNT BREACHED bandı (risk panelinde ve emir biletinin üstünde)."""
    b = gs.get("breach") or {}
    when = pd.Timestamp(float(b.get("ts") or time.time()), unit="s", tz="UTC").tz_convert(md.TZ).strftime("%d.%m. %H:%M")
    per = GUARD_PER_LABEL.get(b.get("period") or gs.get("period"), "Weekly")
    body = (f'{per} loss {money(b.get("loss"), cur)} reached the limit {money(b.get("limit"), cur)} on {when}. '
            f'All bots of this account are paused and the order ticket is locked.'
            + (' Open positions keep their stop-loss / take-profit and can still be closed in the table below.'
               if wide else '')
            + ' To trade again: raise or switch off the limit, or reset the account.')
    if wide:
        return (f'<div class="breach wide"><span class="bi">🚨</span><div><b class="bt">ACCOUNT BREACHED – loss limit '
                f'exceeded</b><span>{body}</span></div></div>')
    return f'<div class="breach"><b class="bt">🚨 ACCOUNT BREACHED – loss limit exceeded</b><span>{body}</span></div>'


def _guard_keys(aid):
    return {"on": f"g_on_{aid}", "period": f"g_per_{aid}", "basis": f"g_bas_{aid}", "limit": f"g_lim_{aid}",
            "pct": f"g_pct_{aid}"}


def _guard_cb(aid, field):
    """Devre kesici ayarı değişti → hesaba yaz (canlı açık K/Z ile yeniden değerlendirilir)."""
    v = ss.get(_guard_keys(aid)[field])
    if v is None:
        return
    try:
        _, val_, _ = demo_state()
    except Exception:
        val_ = None
    ok, msg = bk.guard_set(_me(), aid, **{field: v, "val": val_})
    toast_later(msg if ok else f"⚠️ {msg}")


def pl_b(x, cur, dec=0):
    """v5.7: K/Z değeri — pozitif yeşil (+), negatif kırmızı (−), tam sıfır nötr. 1'in altındaki tutarlar kuruşlu."""
    try:
        v = float(x or 0)
    except (TypeError, ValueError):
        return f'<b style="color:{MUT}">—</b>'
    if abs(v) < 0.005:
        return f'<b style="color:{TXT}">{money(0, cur, dec)}</b>'
    d = dec if abs(v) >= 1 else 2
    return (f'<b style="color:{UP if v > 0 else DOWN}">{"+" if v > 0 else "−"}'
            f'{money(abs(v), cur, d)}</b>')


def render_risk_panel(acct, val, cur, gs):
    """Risk & Exposure: açık risk, alım gücü / kullanım ve Prop-Firm devre kesici (haftalık / aylık zarar limiti)."""
    aid = acct["id"]
    eq = float(val["equity"])
    eqd = max(eq, 1e-9)
    orisk = bk.demo_open_risk(val)
    res = float(val.get("reserved") or 0)
    free = float(val.get("free", val["cash"]))
    util = min(100.0, max(0.0, (float(val["invested"]) + res) / eqd * 100.0)) if eq > 0 else 0.0
    ucol = UP if util < 60 else WARN if util < 85 else DOWN
    with st.container(border=True, key="demo_rpanel"):
        H(f'<div class="hd acct-head"><span class="panel-title">Risk &amp; exposure</span>'
          f'<span class="pos-n">{len(val["rows"])} open</span></div>')
        if gs["locked"]:
            H(breach_html(gs, cur))
            sure = st.checkbox("Yes, delete positions and history", key=f"g_rsure_{aid}")
            if button("Account reset / start over", key=f"g_reset_{aid}", primary=True):
                if sure:
                    bk.demo_reset(_me(), int(acct["start"]), acct["ccy"], acc_id=aid)
                    ss["_demo_set"] = dict(ss.get("_demo_set") or {}, **{f"g_rsure_{aid}": False})
                    toast_later(f'“{acct.get("name") or "Account"}” started over with {money(acct["start"], cur, 0)} '
                                f'— circuit breaker re-armed, bots stay paused')
                    st.rerun()
                else:
                    st.warning("Tick the box first — a reset cannot be undone.")
        naked = ""
        if orisk["naked"]:                      # v5.5: uyarı kutunun içinde, değerin altında ortalanmış
            naked = (f'<div class="rk-warn mid">{orisk["naked"]} position{"" if orisk["naked"] == 1 else "s"} without '
                     f'a stop-loss ({money(orisk["naked_val"], cur, 0)} unprotected: '
                     f'{esc(", ".join(orisk["naked_syms"][:4]))}{"…" if orisk["naked"] > 4 else ""}).</div>')
        H(f'<div class="rk-out">'
          f'<div class="rk-kv"><span>Open risk</span><b class="big" style="color:{DOWN if orisk["risk"] > 0 else TXT}">'
          f'{money(orisk["risk"], cur)}</b></div>'
          f'<div class="rk-row"><span><b>{tr(orisk["risk"] / eqd * 100, 2)}%</b> of equity</span>'
          f'<span>if every stop is hit</span></div>' + naked + '</div>' 
          + f'<div class="rk-out">'
            f'<div class="rk-kv"><span>Buying power</span><b class="big">{money(free, cur)}</b></div>'
            f'<div class="rk-bar" title="Capital tied up in positions and queued orders">'
            f'<i style="width:{util:.1f}%;background:{ucol}"></i></div>'
            f'<div class="rk-row"><span>Tied up <b>{money(val["invested"], cur, 0)}</b></span>'
            f'<span><b>{util:.0f}%</b> used · <b>{100 - util:.0f}%</b> free</span></div>'
            + (f'<div class="rk-row"><span>Reserved for queued orders</span><b>{money(res, cur, 0)}</b></div>'
               if res > 0 else "")
            + '</div>')
        # ---- devre kesici
        g = bk.guard_cfg(acct)
        keys = _guard_keys(aid)
        sig = (g["on"], g["period"], g["basis"], g["limit"], g["pct"])
        if ss.get(f"g_sig_{aid}") != sig:                 # kayıtlı ayar değişti (başka sekme / geri alınan hata)
            ss[f"g_sig_{aid}"] = sig
            ss[keys["on"]], ss[keys["period"]], ss[keys["basis"]] = g["on"], g["period"], g["basis"]
            ss[keys["limit"]], ss[keys["pct"]] = float(g["limit"]), float(g["pct"])
        lab, fg, bg = GUARD_LEVEL.get(gs["level"], GUARD_LEVEL["ok"])
        hp = float(gs.get("health", 100.0))
        badge = lab if gs["level"] in ("off", "breach") else f'{lab} · {hp:.0f}%'
        H(f'<div class="rk-hr"></div><div class="hd cb-head"><span class="cb-t">🚨 Circuit breaker</span>'
          f'<span class="cb-st" style="color:{fg};background:{bg}">{badge}</span></div>'
          f'<div class="hd rk-sub">Prop-firm style loss limit for this account: when the period loss (realised + '
          f'open) reaches it, all bots pause and the order ticket locks.</div>')
        on = toggle("Loss limit active", keys["on"], on_change=_guard_cb, args=(aid, "on"))
        seg("Period", list(bk.GUARD_PERIODS), keys["period"], "week", fmt=lambda x: GUARD_PER_LABEL[x],
            on_change=lambda: _guard_cb(aid, "period"))
        bas = seg("Limit as", list(bk.GUARD_BASES), keys["basis"], "fixed",
                  fmt=lambda x: f"Amount {CUR.get(cur, '')}" if x == "fixed" else "% of start",
                  on_change=lambda: _guard_cb(aid, "basis")) or "fixed"
        if bas == "fixed":
            st.number_input(f"Loss limit ({cur})", min_value=1.0, step=500.0, format="%.2f", key=keys["limit"],
                            on_change=_guard_cb, args=(aid, "limit"))
        else:
            st.number_input(f"Loss limit (% of the {money(acct['start'], cur, 0)} start)", min_value=0.5,
                            max_value=100.0, step=0.5, format="%.1f", key=keys["pct"],
                            on_change=_guard_cb, args=(aid, "pct"))
        ratio = min(1.0, gs["ratio"]) if gs["limit"] > 0 else 0.0
        # v5.5: renk kalan health'e göre — 100–75 koyu yeşil · 75–50 açık yeşil · 50–25 amber · 25–0 kırmızı
        bcol = GUARD_LEVEL.get(gs["level"], GUARD_LEVEL["ok"])[1] if gs["level"] != "off" else MUT
        if gs["level"] == "breach":
            bcol = DOWN
        t0 = pd.Timestamp(gs["t0"], unit="s", tz="UTC").tz_convert(md.TZ)
        since = ("Mon " + t0.strftime("%d.%m.")) if gs["period"] == "week" else t0.strftime("%d.%m.")
        H(f'<div class="cb-big"><b>{money(gs["loss"], cur)} / {money(gs["limit"], cur, 0)}</b>'
          f'<div class="cb-pct"><span><b>{tr(gs["ratio"] * 100, 1)}%</b> used</span>'
          f'<span><b>{hp:.0f}%</b> left</span></div></div>'
          f'<div class="rk-bar" title="Account health {hp:.0f}% — {lab}">'
          f'<i style="width:{ratio * 100:.1f}%;background:{bcol}"></i></div>'
          f'<div class="rk-row"><span>Realised since {since} {pl_b(gs["realized"], cur)}</span>'
          f'<span>Open {pl_b(gs["open"], cur)}</span></div>'
          + ('' if on else '<div class="rk-note">Switched off — no loss limit for this account.</div>'))


def render_pending(acct, cur, locked):
    """v5.5 — Pending orders: bekleyen limit emirleri. Kurs seviyeye gelince (alışta ≤, satışta ≥) kendiliğinden
    dolar: hem izleyicinin canlı turunda hem de botların 15 dakikalık turunda kontrol edilir."""
    pend = bk.pend_list(acct)
    if not pend:
        return
    q = md.get_live_quotes(sorted({o["sym"] for o in pend}))
    rows = ""
    for o in pend:
        qq = q.get(o["sym"]) or {}
        last = float(qq["last"]) if (qq.get("src") == "real" and qq.get("last")) else None
        buy, opn = o["side"] == "buy", o.get("kind") == "open"
        ref = float(o["est"] or 0) if opn else float(o["limit"] or 0)
        dec = pdec(o["sym"], ref or last or 0)
        away = None if (opn or not last or not ref) else (ref / last - 1) * 100
        mkt = bk.market_status(o["sym"]) if opn else None
        amt = float(o.get("amt") or 0) or ((last or ref) * float(o["qty"]) * float(o.get("fxm") or 1.0))
        sub_ = ""
        if locked and buy:
            st_, sc = "Blocked — account breached", DOWN
        elif o.get("err"):
            st_, sc = str(o["err"])[:46], WARN
        elif opn:
            if not mkt["open"]:
                st_, sc = "Waits for the open", DIM
                sub_ = mkt["label"] + (f' · {mkt["txt"]}' if mkt["txt"] else "")
            else:
                st_, sc = "Opening — fills within a minute", UP
        elif last is None:
            st_, sc = "Waiting for a live price", MUT
        elif not bk.market_open(o["sym"]):
            st_, sc = "Fills in the session", DIM
            sub_ = f'{bk.market_label(o["sym"])} closed'
        else:
            st_, sc = (f'Fills at {tr(ref, dec)} or {"lower" if buy else "higher"}'), MUT
        when = pd.Timestamp(o["ts"], unit="s", tz="UTC").tz_convert(md.TZ).strftime("%d.%m. %H:%M")
        sltp = ("—" if buy and not (o.get("stop") or o.get("tp")) else "")
        typ = ("BUY" if buy else "SELL") + (" AT OPEN" if opn else " LIMIT")
        rows += (f'<tr><td class="l"><span class="pos-sym">{avatar(o["sym"], 30)}<span><b>{esc(o["sym"])}</b>'
                 f'<i>{esc(md.company_name(o["sym"]) or "")[:20]}</i></span></span></td>'
                 f'<td class="l"><span class="badge" style="color:{UP if buy else DOWN};'
                 f'background:{UP_BG if buy else DOWN_BG}">{typ}</span></td>'
                 f'<td>{o["qty"]:g}</td>'
                 f'<td class="mono">{("Market" if opn else tr(ref, dec))}</td>'
                 f'<td>{tr(last, dec) if last else "—"}'
                 + (f'<div class="pos-ext" style="color:{col(-away if buy else away)}">{pct(away, 2)} away</div>'
                    if away is not None else "")
                 + f'</td><td>{money(amt, cur, 0) if amt else "—"}'
                 + (f'<div class="pos-ext" style="color:{MUT}">reserved</div>' if (opn and buy and amt) else "")
                 + f'</td><td class="sltp"><span style="color:{DOWN}">'
                   f'{tr(o["stop"], dec) if o.get("stop") else sltp}</span>'
                   f'<span style="color:{UP}">{tr(o["tp"], dec) if o.get("tp") else ""}</span></td>'
                   f'<td class="dim">{when}</td>'
                   f'<td class="l" style="color:{sc};font-size:11.5px">{esc(st_)}'
                   + (f'<div class="pos-ext" style="color:{MUT}">{esc(sub_)}</div>' if sub_ else "")
                   + '</td>'
                   f'<td class="act"><span class="acts"><a class="ghost" target="_self" '
                   f'href="{link(demo_pcancel=o["id"], f="demo")}" title="Cancel this order">× Cancel</a></span>'
                   f'</td></tr>')
    res = bk.pend_reserved(acct)
    with st.container(border=True, key="demo_pend"):
        H(f'<div class="hd" style="display:flex;align-items:center;gap:10px"><span class="panel-title" '
          f'style="white-space:nowrap">Pending orders</span><span class="pos-n">{len(pend)}</span><span class="muted small">waiting for your '
          f'price or for the exchange to open — they fill by themselves (checked live and with every bot round) '
          f'and stay until you cancel them</span></div>'
          f'<div style="overflow-x:auto"><table class="pos"><thead><tr><th class="l">Symbol</th><th class="l">Order'
          f'</th><th>Qty</th><th>Price</th><th>Now</th><th>Amount</th><th>SL / TP</th><th>Placed</th>'
          f'<th class="l">Status</th><th class="act"></th></tr></thead><tbody>{rows}</tbody></table></div>'
          + (f'<div class="muted small" style="margin-top:6px">{money(res, cur)} of your cash is reserved for the '
             f'queued buy orders — it is not invested yet, so there is no open P/L on it until the exchange '
             f'opens.</div>' if res > 0 else "")
          + ('<div class="rk-warn" style="margin-top:6px">Buy orders stay parked while the account is breached — '
             'sell orders still fill.</div>' if locked and any(o["side"] == "buy" for o in pend) else ""))



def _render_demo_body():
    """Demo reiter: başlangıç tutarı, kendi izleme listesi, elle emir, pozisyonlar ve geçmiş."""
    acct, val, eurusd = demo_state()
    cur = acct["ccy"]
    for k_, v_ in (ss.pop("_demo_set", None) or {}).items():      # widget değerleri yalnızca çizilmeden önce değişir
        ss[k_] = v_
    # v5.4: devre kesici — dönem zararı limite ulaştıysa hesap burada kilitlenir (botlar durur, emir bileti kapanır)
    try:
        gs, gnew = bk.guard_check(_me(), acct["id"], val)
    except Exception:
        gs, gnew = bk.guard_status(acct, val), False
    if gnew:
        acct = bk.demo_get(_me())
        st.toast(f'🚨 ACCOUNT BREACHED — {GUARD_PER_LABEL.get(gs["period"], "Weekly").lower()} loss '
                 f'{money(gs["loss"], cur)} reached the limit {money(gs["limit"], cur, 0)}. Bots paused, order ticket '
                 f'locked.')
    locked = bool(gs["locked"])
    stats = bk.demo_stats(acct)
    osym0, qs0 = demo_resolve(ss.get("demo_osym") or "")          # hesaplayıcı emir biletiyle eşlenir
    H(f'<div class="hd"><div class="page-title">Demo Account</div></div><div class="hd muted" style="padding-bottom:10px">'
      f'<span class="dot-live"></span>Paper trading with live prices — no real money. You are trading in '
      f'<b style="color:{TXT}">{esc(acct.get("name") or "Account")}</b>; every account keeps its own balance, '
      f'positions, orders, history, watchlist and bots.</div>')
    left, right = st.columns([1, 3.1], gap="medium")
    with left, st.container(key="demo_left"):
        render_demo_accounts(acct)
        with st.container(border=True):
            H(f'<div class="hd acct-head"><span class="panel-title">Balance</span><span class="acct-chip">'
              f'{esc(acct.get("name") or "Account")}</span></div>'
              f'<div class="demo-eq mono">{money(val["equity"], cur)}</div>'
              f'<div style="color:{col(val["total"])};font-weight:700;font-size:13px">'
              f'{"+" if val["total"] >= 0 else ""}{money(val["total"], cur)} ({pct(val["total_pct"])})</div>'
              f'<div class="demo-kv"><span>Started with</span><b class="mono">{money(acct["start"], cur, 0)}</b></div>'
              f'<div class="demo-kv"><span>Cash</span><b class="mono">{money(val["cash"], cur)}</b></div>'
              f'<div class="demo-kv"><span>In positions</span><b class="mono">{money(val["invested"], cur)}</b></div>'
              f'<div class="demo-kv"><span>Bots running</span><b class="mono">'
              f'{sum(1 for b in acct.get("bots") or [] if b.get("on"))}</b></div>'
              + (f'<div class="demo-kv"><span>EUR / USD</span><b class="mono">{tr(eurusd, 4)}</b></div>'
                 if (cur == "EUR" and eurusd) else "")
              + f'<a class="lnk small" target="_self" href="{link(sec="Short Term", f="bots")}">Manage bots →</a>')
        # v5.4: "Manage bots →" altında, alt alta (16 px): pozisyon hesaplayıcı + risk & maruziyet / devre kesici
        render_risk_calc(acct, val, cur, eurusd, osym0, qs0, locked)
        render_risk_panel(acct, val, cur, gs)
    with right:
        # v5.4: katı 4 × 2 ızgara — Win rate ve Risk-reward kapanmış işlemlerden (hesaba özel, her kapanışta güncel)
        n_ = stats["n"]
        wr_c = (UP if stats["win_rate"] >= 50 else DOWN) if n_ else TXT
        if not n_:
            rr_v, rr_c, rr_s = "1 : 0.00", TXT, ""
        elif stats["rr"] is None:
            rr_v, rr_c, rr_s = "1 : —", UP, "no loss yet"
        else:
            rr_v, rr_c = f'1 : {stats["rr"]:.2f}', (UP if stats["rr"] >= 1 else DOWN)
            rr_s = f'Ø {money(stats["avg_win"], cur, 0)} / {money(stats["avg_loss"], cur, 0)}'
        res_ = float(val.get("reserved") or 0)
        tiles = [("Equity", money(val["equity"], cur), TXT, "", ""),
                 ("Cash", money(val["cash"], cur), TXT, (f"{money(res_, cur, 0)} reserved" if res_ else ""),
                  ("Reserved for queued buy orders that fill at the next market open" if res_ else "")),
                 ("Invested", money(val["invested"], cur), TXT, "", ""),
                 ("Open P/L", ("+" if val["upl"] >= 0 else "") + money(val["upl"], cur), col(val["upl"]), "", ""),
                 ("Realised P/L", ("+" if val["rpl"] >= 0 else "") + money(val["rpl"], cur), col(val["rpl"]), "", ""),
                 ("Return", pct(val["total_pct"]), col(val["total_pct"]), "", ""),
                 ("Win rate", f'{stats["win_rate"]:.1f}%', wr_c, f'{stats["wins"]} / {n_}' if n_ else "",
                  "Profitable closed trades ÷ all closed trades (every sale with a result in the trade history)"),
                 ("Risk-reward", rr_v, rr_c, rr_s,
                  "Average winning trade : average losing trade (closed trades, risk 1 : reward X)")]
        th = ""
        for k, v, c, sb, tt in tiles:                # Py3.11: iç içe f-string yok
            t_attr = f' title="{esc(tt)}"' if tt else ""
            s_html = f"<i>{esc(sb)}</i>" if sb else ""
            th += (f'<div class="tile"{t_attr}><span class="k">{k}{s_html}</span>'
                   f'<span class="v mono" style="font-size:17px;color:{c}">{v}</span></div>')
        H(f'<div class="demo-tiles">{th}</div>')
        eq = acct.get("eq") or []
        rec_ = _demo_eq_series(acct, float(val["equity"]))        # v5.55: aus Trades + echten Kursen rekonstruiert
        if len(eq) >= 3 or rec_:
            with st.container(border=True):
                H('<span class="panel-title">Equity curve</span>')
                marks_ = []
                if rec_:
                    xs = [pd.Timestamp(t_, unit="s", tz="UTC").tz_convert(md.TZ) for t_ in rec_[0]] + \
                         [pd.Timestamp.now(tz=md.TZ)]
                    ys = list(rec_[1]) + [float(val["equity"])]
                    marks_ = rec_[2]
                else:
                    xs = [pd.Timestamp(e[0], unit="s", tz="UTC").tz_convert(md.TZ) for e in eq] + \
                         [pd.Timestamp.now(tz=md.TZ)]
                    ys = [float(e[1]) for e in eq] + [float(val["equity"])]
                up = ys[-1] >= float(acct["start"])
                fig = go.Figure(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=UP if up else DOWN, width=2,
                                                                                shape="spline", smoothing=0.45),
                                           fill="tozeroy", fillcolor=rgba(UP if up else DOWN, 0.10),
                                           hovertemplate="%{x|%d.%m %H:%M}: %{y:,.2f}<extra></extra>"))
                if marks_:      # Käufe ▲ / Verkäufe ▼ auf der Kurve
                    for sds, sym_, shp, clr in ((("buy", "short"), None, "triangle-up", UP),
                                                (("sell", "cover"), None, "triangle-down", DOWN)):
                        pts_ = [m for m in marks_ if m[2] in sds]
                        if pts_:
                            fig.add_trace(go.Scatter(
                                x=[pd.Timestamp(m[0], unit="s", tz="UTC").tz_convert(md.TZ) for m in pts_],
                                y=[m[3] for m in pts_], mode="markers", name="", showlegend=False,
                                marker=dict(symbol=shp, size=8, color=clr, line=dict(color="#0A0B0D", width=1)),
                                text=[f"{m[2]} {m[1]}" for m in pts_],
                                hovertemplate="%{text}<extra></extra>"))
                _layout(fig, 200, margin=dict(l=4, r=4, t=6, b=4))
                lo, hi = min(ys + [float(acct["start"])]), max(ys + [float(acct["start"])])
                pad = max((hi - lo) * 0.15, hi * 0.002)
                fig.update_yaxes(range=[lo - pad, hi + pad])
                fig.add_hline(y=float(acct["start"]), line_dash="dot", line_color=MUT, line_width=1)
                plot(fig, key="demo_eq")
        # ---- izleme listesi
        with st.container(border=True):
            watch = list(acct.get("watch") or [])
            H(f'<div class="hd" style="display:flex;justify-content:space-between;align-items:center;gap:10px;'
              f'flex-wrap:wrap"><span class="panel-title">My demo watchlist</span><span class="muted small">{len(watch)} / {bk.DEMO_WATCH_MAX} companies · hold &amp; drag a row (or use ↑ ↓) to reorder · '
              f'bots set to “Demo watchlist” trade only these</span></div>')
            a1, a2 = st.columns([3.4, 1], vertical_alignment="bottom")
            with a1:
                qadd = st.text_input("Add a company", key="demo_add", placeholder="Ticker or name — e.g. NVDA, "
                                     "Siemens, SAP.DE, BTC-USD")
            with a2:
                add = button("Add to watchlist", key="demo_add_btn", primary=True)
            if add and (qadd or "").strip():
                raw = _SYM_RE.sub("", qadd).upper()[:24]
                sym = None
                if raw and (md.get_quotes([raw]).get(raw) or {}).get("src") == "real":
                    sym = raw
                else:
                    res = md.search_symbols(qadd.strip()[:40])
                    sym = res[0]["ticker"] if res else None
                if not sym:
                    st.warning(f"Nothing found for “{qadd.strip()[:40]}”.")
                elif bk.inst_ccy(sym) is None:
                    st.warning(f"{sym} cannot be traded in the demo (only USD- and EUR-quoted stocks, ETFs and crypto).")
                elif sym in watch:
                    st.info(f"{sym} is already on the list.")
                elif len(watch) >= bk.DEMO_WATCH_MAX:
                    st.warning(f"The demo watchlist holds up to {bk.DEMO_WATCH_MAX} companies.")
                else:
                    bk.demo_edit(_me(), lambda a: a.setdefault("watch", []).append(sym))
                    ss["_demo_set"] = {"demo_add": ""}
                    st.toast(f"{sym} added to the demo watchlist")
                    st.rerun()
            if watch:
                q = md.get_ext_quotes(watch)
                held = {}
                for r in val["rows"]:
                    held[r["sym"]] = held.get(r["sym"], 0.0) + r["qty"]

                def rows_fn(syms):
                    out = []
                    for s_ in syms:
                        qs = q.get(s_) or {}
                        live = qs.get("src") == "real"
                        chp = qs.get("change_pct") or 0
                        hq = held.get(s_)
                        out.append(dict(av_parts(s_), id=s_, title=s_, sub=(md.company_name(s_) or "")[:40],
                                        cells=[{"v": (tr(qs.get("last")) if qs.get("last") else "—")
                                                + ("" if live else " ·"), "c": None if live else MUT},
                                               {"v": pct(chp), "c": col(chp)},
                                               {"v": (f"{hq:g} sh" if hq else "—"), "c": None if hq else MUT}]))
                    return out

                def on_order(new, moved=None):          # v5.2: kayıtlı demo listesinde tam splice
                    bk.demo_edit(_me(), lambda a: a.__setitem__("watch", apply_move(a.get("watch") or [], new, moved)))

                def on_remove(sym_):
                    bk.demo_edit(_me(), lambda a: a.__setitem__("watch", [x for x in a.get("watch") or [] if x != sym_]))
                    st.toast(f"{sym_} removed from the demo watchlist")
                    st.rerun()

                def on_open(sym_):                     # v5.30: Klick → voller Chart der Aktie (Markets, springt hin)
                    st.query_params["sec"] = "Markets"
                    st.query_params["sym"] = sym_
                    st.query_params["f"] = "chart"
                    st.rerun()

                watch_list_ui(watch, f"wl_demo_{acct['id']}", rows_fn=rows_fn, cols=["Last", "Today", "In account"],
                              colw=["92px", "74px", "82px"], title_col="Company", removable=True, max_h=360, av=28,
                              clickable=True, on_order=on_order, on_remove=on_remove, on_open=on_open)
            else:
                H('<div class="muted" style="padding:10px 0">The list is empty — add the companies you want to trade '
                  'or let your bots watch.</div>')
        # ---- emir
        if locked:                       # v5.4: ACCOUNT BREACHED — bilet kilitli
            H(breach_html(gs, cur, wide=True))
        with st.container(border=True):
            H('<div class="hd"><span class="panel-title">Order ticket</span><div class="muted small" '
              'style="margin-top:2px">Trade any company — type a ticker or a name. The watchlist is optional. Filled '
              'at the last live price while the exchange is open, otherwise queued for the open · no fees.</div>'
              '</div>')
            o1, o2, o3, o4, o5 = st.columns([1.6, 0.95, 1.05, 0.9, 1.2], vertical_alignment="bottom")
            with o1:
                otxt = st.text_input("Symbol", key="demo_osym", placeholder="Ticker or company — e.g. TTD, Siemens")
            with o2:
                side = seg("Side", ["Buy", "Sell"], "demo_oside", "Buy", disabled=locked)
            with o3:            # v5.5: Market = hemen canlı fiyattan · Limit = kurs seviyeye gelince
                otype = seg("Type", ["Market", "Limit"], "demo_otype", "Market", disabled=locked) or "Market"
            with o4:
                if ss.get("demo_oqty") is None:          # değer yalnızca oturumdan (hesaplayıcı buraya yazar)
                    ss["demo_oqty"] = 1.0
                qty = st.number_input("Shares", min_value=0.0, step=1.0, key="demo_oqty", disabled=locked)
            osym_, _qs_ = demo_resolve(otxt)
            mkt = bk.market_status(osym_) if osym_ else None       # v5.6: borsa açık mı?
            closed = bool(mkt and not mkt["open"] and otype != "Limit")
            with o5:
                go_ = button("Queue for the open" if closed else
                             ("Place limit order" if otype == "Limit" else "Place order"), key="demo_place",
                             primary=True, disabled=locked)
            osym, qs = osym_, _qs_
            picks = list(dict.fromkeys([r["sym"] for r in val["rows"]] + list(acct.get("watch") or [])))[:12]
            if picks:
                H('<div class="picks"><span class="muted">Quick pick</span>' + "".join(
                    f'<a target="_self" class="{"on" if p_ == osym else ""}" href="{link(demo_pick=p_, f="demo")}">'
                    f'{esc(p_)}</a>' for p_ in picks) + '</div>')
            fxm = bk.fx_mult(cur, bk.inst_ccy(osym), eurusd) if osym else None
            if mkt and not mkt["open"]:
                nxt = f' · opens {esc(mkt["txt"])}' if mkt["txt"] else ""
                H(f'<div class="mkt-shut"><span>🕒</span><div><b>{esc(mkt["label"])} is closed{nxt}</b>'
                  + (f'<span>A market order is not filled now — it is queued below and fills at the opening price. '
                     f'The money stays reserved until then.</span>' if otype != "Limit" else
                     f'<span>Your limit order waits here and can only fill once the exchange is open.</span>')
                  + '</div></div>')
            if not (otxt or "").strip():
                H('<div class="muted small">Type a ticker or a company name to see the live price.</div>')
            elif not osym:
                H(f'<div class="muted small">Nothing found for “{esc((otxt or "").strip()[:40])}”.</div>')
            elif bk.inst_ccy(osym) is None:
                H(f'<div class="muted small">{esc(osym)} cannot be traded in the demo — only stocks, ETFs and crypto '
                  f'quoted in USD or EUR.</div>')
            elif qs.get("src") == "real" and fxm:
                amt =float(qty or 0) * float(qs["last"]) * fxm
                have = sum(r["qty"] for r in val["rows"] if r["sym"] == osym and r["owner"] == "manual")
                free_ = float(val.get("free", val["cash"]))
                H(f'<div class="oquote"><span style="display:flex;align-items:center;gap:9px">{avatar(osym, 26)}<b>'
                  f'{esc(osym)}</b><span class="muted">{esc(md.company_name(osym) or "")[:40]}</span></span>'
                  f'<span>Price <b class="mono">{tr(qs["last"])}</b></span>'
                  f'<span>Order value <b class="mono">{money(amt, cur)}</b></span>'
                  f'<span>Cash after <b class="mono">'
                  f'{money(free_ - amt if side == "Buy" else free_ + amt, cur)}</b></span>'
                  f'<span>You hold <b class="mono">{have:g}</b></span></div>')
            else:
                H(f'<div class="muted small">No live price for {esc(osym)} right now — orders are only filled at '
                  f'real prices.</div>')
            sl = tp = 0.0
            mode = "Regular"
            live_px = float(qs["last"]) if (osym and qs.get("src") == "real" and qs.get("last") and fxm) else None
            lim = 0.0
            if otype == "Limit":    # v5.5: istenen kurs — emir beklemeye alınır, kurs gelince kendiliğinden dolar
                lk = f"demo_lim_{_san(osym)}" if osym else "demo_lim_"
                step_, fmt_ = px_step(live_px or 100.0)
                dec_ = 4 if fmt_ == "%.4f" else 2
                if live_px and not ss.get(lk):
                    ss[lk] = round(live_px * (0.97 if side == "Buy" else 1.03), dec_)
                lim = st.number_input("Limit price", min_value=0.0, step=step_, format=fmt_, key=lk,
                                      disabled=locked or not osym)
                if live_px and lim:
                    away = (lim / live_px - 1) * 100
                    bad = (lim > live_px) if side == "Buy" else (lim < live_px)
                    H(f'<div class="sltp-{"warn" if bad else "note2"}">'
                      + (f'{esc(osym)} is already {"below" if side == "Buy" else "above"} your limit — it would fill '
                         f'at the live price {tr(live_px)} right away. Use a market order instead.' if bad else
                         f'Waits until {esc(osym)} {"falls to" if side == "Buy" else "rises to"} {tr(lim, dec_)} '
                         f'({pct(away, 2)} from {tr(live_px)}). Good until you cancel it.')
                      + '</div>')
            ref_px = lim if (otype == "Limit" and lim) else live_px
            if side == "Buy":       # v4.8: Take Profit / Stop Loss — anahtar, +/− fiyat alanı, sonuç önizlemesi
                tp, sl, mode = sltp_inputs("demo", osym or "", ref_px, float(qty or 0), ref_px, fxm or 1.0, cur,
                                           tkey="demo_new")
                if not ss.get("demo_new_tp_on"):
                    tp = 0.0
                if not ss.get("demo_new_sl_on"):
                    sl = 0.0
            if go_:
                if not osym:
                    st.warning("Enter a ticker or a company name first.")
                elif otype == "Limit" and not lim:
                    st.warning("Enter a limit price first.")
                else:
                    sd = "buy" if side == "Buy" else "sell"
                    if otype == "Limit":
                        ok, msg = demo_limit(osym, sd, qty, lim, stop=sl, tp=tp, mode=mode)
                    else:
                        ok, msg = demo_order(osym, sd, qty, stop=sl, tp=tp, mode=mode, ticket=True)
                    if ok:
                        st.toast(msg)
                        st.rerun()
                    else:
                        st.warning(msg)
        render_pending(acct, cur, locked)
        # ---- pozisyonlar + geçmiş
        with st.container(border=True):
            H(f'<div class="hd" style="display:flex;align-items:center;gap:10px"><span class="panel-title">Open '
              f'positions</span><span class="pos-n">{len(val["rows"])}</span></div>')
            if val["rows"]:
                rows = ""
                for r in val["rows"]:
                    pc = UP if r["pnl"] >= 0 else DOWN
                    rows += (
                        f'<tr><td class="l"><span class="pos-sym">{avatar(r["sym"], 30)}<span><b>{esc(r["sym"])}</b>'
                        f'<i>{esc(md.company_name(r["sym"]) or "")[:20]}</i></span></span></td>'
                        f'<td class="l"><span class="pos-by{" bot" if r["owner"] != "manual" else ""}">'
                        f'{"Manual" if r["owner"] == "manual" else "🤖 " + esc(r["bot"])}</span></td>'
                        f'<td>{r["qty"]:g}{"<span class=sidechip>SHORT</span>" if r.get("side") == "short" else ""}</td>'
                        f'<td class="dim">{tr(r["entry"])}</td>'
                        f'<td>{tr(r["last"])}</td>'
                        f'<td class="sltp"><span style="color:{DOWN}">'
                        f'{(tr(r["stop"]) + ((" ↘" if r.get("side") == "short" else " ↗") if (r.get("trail") or r.get("trail_kj") or r.get("trail_cloud")) else "")) if (r.get("orders") and r.get("stop")) else "—"}'
                        f'</span><span style="color:{UP}">{_next_tp(r) if r.get("orders") else "—"}</span></td>'
                        f'<td>{money(r["value"], cur)}</td>'
                        f'<td><span class="pos-pl" style="color:{pc}">{"+" if r["pnl"] >= 0 else "−"}'
                        f'{money(abs(r["pnl"]), cur)}</span><span class="pos-pct" style="color:{pc};'
                        f'background:{rgba(pc, 0.13)}">{pct(r["pnl_pct"], 1)}</span></td>'
                        f'<td class="act"><span class="acts">'
                        + ('' if r.get("side") == "short" else
                           f'<a class="ghost edit" target="_self" href="{link(demo_edit=r["key"], f="demo_orders")}">'
                           f'SL / TP</a>')
                        + f'<a class="ghost" target="_self" href="{link(demo_sell=r["key"], f="demo")}">'
                          f'{"Cover all" if r.get("side") == "short" else "Sell all"}</a></span></td></tr>')
                tpc = UP if val["upl"] >= 0 else DOWN
                H(f'<div style="overflow-x:auto"><table class="pos"><thead><tr><th class="l">Symbol</th>'
                  f'<th class="l">Opened by</th><th>Qty</th><th>Entry</th><th>Last</th><th>SL / TP</th><th>Value</th><th>P / L'
                  f'</th><th class="act"></th></tr></thead><tbody>{rows}</tbody><tfoot><tr><td class="l" colspan="6">'
                  f'Total</td><td>{money(val["invested"], cur)}</td><td><span class="pos-pl" style="color:{tpc}">'
                  f'{"+" if val["upl"] >= 0 else "−"}{money(abs(val["upl"]), cur)}</span></td><td class="act"></td>'
                  f'</tr></tfoot></table></div>')
                orders_editor([r_ for r_ in val["rows"] if r_.get("side") != "short"], cur)   # short'u bot yönetir
                if any(r_.get("side") == "short" for r_ in val["rows"]):
                    H('<div class="muted small">Short positions (from the Ichimoku bot) are managed by their bot: the stop '
                      'trails down with the Kijun or the cloud edge. “Cover all” closes one by hand.</div>')
            else:
                H('<div class="muted" style="padding:8px 0">No open positions.</div>')
            trs = list(reversed(acct.get("trades") or []))[:25]
            if trs:
                rows = "".join(
                    f'<tr><td class="mono">{pd.Timestamp(t["ts"], unit="s", tz="UTC").tz_convert(md.TZ).strftime("%d.%m.%y %H:%M")}'
                    f'</td><td style="text-align:left"><span class="badge" style="color:{UP if t["side"] in ("buy", "cover") else DOWN};'
                    f'background:{UP_BG if t["side"] in ("buy", "cover") else DOWN_BG}">{t["side"].upper()}</span></td>'
                    f'<td style="text-align:left;font-family:inherit"><b>{esc(t["sym"])}</b></td><td>{t["qty"]:g}</td>'
                    f'<td>{tr(t["px"])}</td><td>{money(t["amt"], cur)}</td>'
                    f'<td style="color:{col(t["pnl"] or 0)}">{(("+" if t["pnl"] >= 0 else "") + money(t["pnl"], cur)) if t.get("pnl") is not None else "—"}</td>'
                    f'<td style="text-align:left;font-family:inherit" class="bnote">'
                    f'{esc(("🤖 " + t["bot"] + " — ") if t.get("owner") != "manual" else "")}{esc(t.get("reason") or "")}'
                    f'</td></tr>' for t in trs)
                H(f'<div style="font-size:12px;font-weight:700;margin:12px 0 2px 0">Trade history</div>'
                  f'<div style="overflow-x:auto;max-height:360px"><table class="jt bt"><thead><tr><th>When</th>'
                  f'<th style="text-align:left">Side</th><th style="text-align:left">Symbol</th><th>Qty</th><th>Price'
                  f'</th><th>Amount</th><th>Result</th><th style="text-align:left">Why</th></tr></thead><tbody>{rows}'
                  f'</tbody></table></div>')




# ======================================================================
# v5.8 — ÇOKLU İNDİKATÖR UYUMSUZLUĞU · PAIR LAB · MOMENTUM ROTASYONU
# ======================================================================
DIV_KIND_LABEL = {2: "Regular + hidden", 0: "Regular only", 1: "Hidden only"}
DIV_GRP_COL = {"Momentum": "#C4B5FD", "Trend momentum": "#5B8CFF", "Volume": "#22D3EE"}


def div_params(prefix):
    """Ekrandaki uyumsuzluk ayarları → strateji parametreleri (tahta, backtest ve bot aynı sözlüğü kullanır)."""
    sp = {}
    for a, (sfx, dflt) in DIV_W.items():
        v = ss.get(f"{prefix}_{sfx}", dflt)
        if a == "inds":
            v = ",".join(x for x in (v or []) if x in en.DIV_IND_KEYS) or ",".join(en.DIV_IND_KEYS)
        sp[a] = v
    return en.strat_params("divergence", sp)


def div_settings_ui(prefix, lengths=True):
    """Ayar paneli: kaç indikatör, tür, pivot, indikatör seçimi, risk ve uzunluklar (her biri açıklamalı)."""
    for a, (sfx, dflt) in DIV_W.items():
        ss.setdefault(f"{prefix}_{sfx}", copy.deepcopy(dflt))
    ss[f"{prefix}_inds"] = [x for x in (ss.get(f"{prefix}_inds") or []) if x in en.DIV_IND_KEYS]   # eski kayıtlar
    c1, c2, c3 = st.columns([1, 1.5, 1.3])
    with c1:
        st.number_input("Min. indicators", min_value=1, max_value=12, step=1, key=f"{prefix}_min",
                        help="How many indicators must diverge at the same time. 1–2 = many but noisy signals, "
                             "3–4 = balanced, 5+ = rare but strong.")
    with c2:
        H('<div class="boxlbl" style="margin-bottom:2px">Divergence type</div>')
        seg("Divergence type", [2, 0, 1], f"{prefix}_kinds", 2, fmt=DIV_KIND_LABEL.get)
    with c3:
        H('<div class="boxlbl" style="margin-bottom:2px">Pivot source</div>')
        seg("Pivot source", [0, 1], f"{prefix}_src", 0, fmt={0: "Close", 1: "High / low"}.get)
    st.multiselect("Indicators", list(en.DIV_IND_KEYS), key=f"{prefix}_inds",
                   format_func=lambda k_: f'{en.DIV_IND[k_]["name"]} · {en.DIV_IND[k_]["grp"]}',
                   help="Indicators that are checked for a divergence. Volume indicators switch off by themselves on "
                        "instruments without volume (indices, FX).")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.number_input("Pivot period (candles)", min_value=2, max_value=20, step=1, key=f"{prefix}_prd",
                        help="A swing low / high needs this many candles on each side. Smaller = earlier but more "
                             "pivots; it is confirmed only after this many candles (no repainting).")
        st.number_input("Max. stop distance (ATR)", min_value=0.5, max_value=8.0, step=0.5, key=f"{prefix}_risk",
                        format="%.1f", help="No trade if the stop beyond the divergence extreme is further away.")
    with c2:
        st.number_input("Max. pivots back", min_value=1, max_value=20, step=1, key=f"{prefix}_maxpp",
                        help="How many earlier swing lows / highs each indicator is compared with.")
        st.number_input("TP1 at least (R)", min_value=0.5, max_value=6.0, step=0.5, key=f"{prefix}_tp1",
                        format="%.1f", help="TP1 is the neckline (the swing between the two lows / highs) — at least "
                                            "this many times the risk away. 40 % is sold there.")
    with c3:
        st.number_input("Max. candles back", min_value=20, max_value=300, step=10, key=f"{prefix}_maxbars",
                        help="Divergences that span more candles than this are ignored (stale).")
        st.number_input("TP2 (R)", min_value=1.0, max_value=10.0, step=0.5, key=f"{prefix}_tp2", format="%.1f")
    st.checkbox("Only in the direction of the 200-day average", key=f"{prefix}_trend",
                help="Longs only above the 200-day SMA, shorts only below — keeps hidden (trend) divergences, drops "
                     "most counter-trend signals.")
    if lengths:
        with st.expander("Indicator lengths & what each indicator measures"):
            cols = st.columns(4)
            spec = [("rsi", "RSI length", 2, 50), ("mf", "MACD fast", 2, 50), ("ms", "MACD slow", 5, 100),
                    ("msig", "MACD signal", 2, 30), ("stn", "Stochastic length", 3, 50), ("stsm", "Stochastic smoothing", 1, 10),
                    ("cci", "CCI length", 5, 50), ("mom", "Momentum length", 2, 50), ("cmf", "CMF length", 5, 60),
                    ("mfi", "MFI length", 3, 50), ("wr", "Williams %R length", 3, 50), ("wt1", "WaveTrend channel", 4, 30),
                    ("wt2", "WaveTrend average", 8, 60)]
            for i, (sfx, lab, lo, hi) in enumerate(spec):
                with cols[i % 4]:
                    st.number_input(lab, min_value=lo, max_value=hi, step=1, key=f"{prefix}_{sfx}")
            H(div_guide_html(div_params(prefix)))
    return div_params(prefix)


def div_guide_html(P):
    """İndikatör rehberi: ne ölçer, uyumsuzluğu neden önemli, ayarı."""
    on = set(en.div_inds(P))
    rows = ""
    for k_ in en.DIV_IND_KEYS:
        t_ = en.div_ind_text(k_, P)
        c_ = DIV_GRP_COL.get(t_["grp"], MUT)
        rows += (f'<tr style="opacity:{1 if k_ in on else .45}"><td style="text-align:left;white-space:nowrap">'
                 f'<b>{esc(t_["name"])}</b><div class="bsub" style="color:{c_}">{esc(t_["grp"])}'
                 f'{"" if k_ in on else " · off"}</div></td><td style="text-align:left;font-family:inherit;'
                 f'white-space:normal">{esc(t_["what"])}</td><td style="text-align:left;font-family:inherit;'
                 f'white-space:normal;color:{SOFT}">{esc(t_["why"])}</td></tr>')
    return (f'<div style="overflow-x:auto;margin-top:6px"><table class="jt bt dvg"><thead><tr><th style="text-align:left">'
            f'Indicator</th><th style="text-align:left">What it measures</th><th style="text-align:left">Why its '
            f'divergence matters</th></tr></thead><tbody>{rows}</tbody></table></div>')


def div_breakdown_html(b, params=None):
    """Seçili sinyal: hangi indikatör ne kadar uyumsuz — iki noktadaki değerler."""
    hits = b.get("hits") or []
    if not hits:
        return ""
    P = en.strat_params("divergence", params)
    short = b.get("side") == "short"
    rows = ""
    for h_ in hits:
        t_ = en.div_ind_text(h_["ind"], P)
        c_ = DIV_GRP_COL.get(h_["grp"], MUT)
        up_ = h_["v2"] > h_["v1"]
        dec = 0 if max(abs(h_["v1"]), abs(h_["v2"])) >= 1000 else 2
        rows += (f'<tr title="{esc(t_["what"] + " " + t_["why"])}"><td style="text-align:left"><b>{esc(h_["name"])}</b>'
                 f'<div class="bsub" style="color:{c_}">{esc(h_["grp"])}</div></td><td style="text-align:left">'
                 f'<span class="badge" style="color:{ACCENT if h_["kind"] == "reg" else VIOLET};background:'
                 f'{ACC_BG if h_["kind"] == "reg" else "rgba(196,181,253,.14)"}">'
                 f'{"REG" if h_["kind"] == "reg" else "HIDDEN"}</span></td>'
                 f'<td>{tr(h_["v1"], dec)}</td><td><span style="color:{UP if up_ else DOWN}">{"▲" if up_ else "▼"}</span> '
                 f'{tr(h_["v2"], dec)}</td></tr>')
    off = [en.DIV_IND[k_]["name"] for k_ in en.div_inds(P) if k_ not in {h_["ind"] for h_ in hits}
           and not (b.get("no_vol") and k_ in en.DIV_VOL_KEYS)]
    ext = "high" if short else "low"
    return (f'<div class="boxlbl" style="margin-top:10px">Divergence breakdown · {len(hits)} of {b.get("n_on", len(hits))} '
            f'indicators</div><div class="muted small" style="margin:2px 0 4px 0">Price: {tr(b.get("x1"))} → '
            f'{tr(b.get("x2"))} (swing {ext}s, {int(b.get("len") or 0)} candles apart). Each row shows the '
            f'indicator at the first and the second swing — hover for what it measures.</div>'
            f'<div style="overflow-x:auto"><table class="jt bt dvb"><thead><tr><th style="text-align:left">Indicator</th>'
            f'<th style="text-align:left">Type</th><th>1st swing</th><th>2nd swing</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div>'
            + (f'<div class="muted small" style="margin-top:4px">No divergence: {esc(", ".join(off))}</div>' if off else "")
            + ('<div class="muted small">No volume data for this instrument — OBV, VW-MACD, CMF and MFI are off.</div>'
               if b.get("no_vol") else ""))


def _yf_period(yrs):
    """Test süresi + ısınma payı → yfinance dönem kodu."""
    yrs = float(yrs)
    return "2y" if yrs <= 2 else "5y" if yrs <= 5 else "10y" if yrs <= 10 else "max"


# ---------------------------------------------------------------- Pair Lab
PL_UNI = {"cand": "Curated candidates", "watch": "My watchlist", "custom": "My own pairs"}
PL_VERDICT = {"usable": (UP, UP_BG, "USABLE"), "watch": (WARN, WARN_BG, "WATCH"), "no": (MUT, NEU_BG, "NOT USABLE")}
PL_SIG = {"long": ("Long A · short B", UP), "short": ("Short A · long B", DOWN), "near": ("approaching", WARN),
          "—": ("—", MUT)}


def pl_cfg():
    return en.pair_cfg({"win": ss.get("w_pl_win", 120), "entry": ss.get("w_pl_entry", 2.5),
                        "exit": ss.get("w_pl_exit", 0.0), "stop": ss.get("w_pl_stop", 3.5),
                        "max_days": ss.get("w_pl_days", 30), "yrs": ss.get("w_pl_yrs", 3),
                        "comm": ss.get("w_pl_comm", 0.1)})


def pl_pairs(uni, groups=None, custom="", watch=None):
    """Taranacak çiftler: [(A, B, grup, gerekçe)] — aynı para birimi."""
    if uni == "custom":
        return [(a, b, "Custom", "your own pair") for a, b in en.pair_parse(custom)]
    if uni == "watch":
        syms = [s for s in dict.fromkeys(str(x).upper() for x in (watch or [])) if bk.inst_ccy(s)][:40]
        out = [(a, b, "Watchlist", "same-currency combination from your watchlist")
               for i, a in enumerate(syms) for b in syms[i + 1:] if bk.inst_ccy(a) == bk.inst_ccy(b)]
        return out[:300]
    return [(a, b, g, w) for a, b, g, w in en.PAIR_CANDIDATES if not groups or g in groups]


@st.cache_data(ttl=6 * 3600, show_spinner="Downloading daily prices and testing every pair — about a minute…")
def run_pair_lab(pairs_json, cfg_json, token):
    pairs = json.loads(pairs_json)
    cfg = json.loads(cfg_json)
    syms = sorted({s for a, b, _, _ in pairs for s in (a, b)})
    daily = md.get_daily_batch(tuple(syms), period=_yf_period(cfg["yrs"] + 1)) if syms else {}
    real = {t: df for t, df in daily.items() if df is not None and df.attrs.get("src", "real") == "real"}
    rows, miss = [], []
    for a, b, g, why in pairs:
        if a not in real or b not in real:
            miss.append(en.pair_key(a, b))
            continue
        try:
            r = en.pair_analyze(real[a], real[b], cfg, a, b)
        except Exception:
            r = None
        if r is None:
            miss.append(en.pair_key(a, b))
            continue
        r.pop("cfg", None)
        r.update({"group": g, "why_pair": why})
        rows.append(r)
    rows.sort(key=en.pair_rank_key)
    return {"rows": rows, "miss": miss, "n": len(pairs), "syms": len(syms), "real": len(real),
            "at": pd.Timestamp.now(tz=md.TZ).strftime("%d.%m. %H:%M"), "cfg": cfg}


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def run_pair_detail(a, b, cfg_json, token):
    cfg = json.loads(cfg_json)
    daily = md.get_daily_batch((a, b), period=_yf_period(cfg["yrs"] + 1))
    j = en.pair_frame(daily.get(a), daily.get(b))
    if j is None:
        return {"ok": False, "msg": "No common price history."}
    bt = en.pair_backtest(j, cfg)
    if not bt.get("ok"):
        return bt
    return {"ok": True, "bt": bt, "ca": j["Close_a"].iloc[bt["start"]:], "cb": j["Close_b"].iloc[bt["start"]:]}


def _pl_token():
    return f'{pd.Timestamp.now(tz=md.TZ):%Y-%m-%d}|{ss.get("pl_nonce", 0)}'


def _pl_run_cb():
    uni = ss.get("w_pl_uni", "cand")
    pairs = pl_pairs(uni, ss.get("w_pl_groups") or [], ss.get("w_pl_custom") or "", ss.get("watchlist") or [])
    ss.pl_ran = {"pairs": [list(x) for x in pairs], "cfg": pl_cfg(), "token": _pl_token(), "uni": uni}
    ss.pop("w_pl_sel", None)


def _pl_to_bot_cb(txt=None):
    """v5.12: Paar-Bot vorbereiten — die Paare sucht der Bot selbst (gleiche Prüfung wie hier im Pair Lab)."""
    ss["bot_strat"] = "pairs"
    toast_later("Pairs bot prepared — open “➕ New bot” below, pick the size and press Create bot. "
                "It tests the pairs every day and trades the best usable ones itself.")


def _pl_kpi_row(k):
    pf = k["pf"]
    return [("Win rate", f'{tr(k["win"], 0)}%' if k["n"] else "—", f'{k["wins"]} of {k["n"]} trades',
             UP if k["win"] >= 60 else NEU if k["win"] >= 50 else DOWN),
            ("Profit factor", ("∞" if pf == float("inf") else tr(pf)) if k["n"] else "—", "gross profit / loss",
             UP if pf >= 1.5 else NEU if pf >= 1 else DOWN),
            ("Avg. trade", pct(k["avg"]) if k["n"] else "—", f'{tr(k["days"], 0)} days on average', col(k["avg"])),
            ("Max. drawdown", f'{tr(k["mdd"], 1)}%', "of the equity curve", DOWN),
            ("CAGR", pct(k["cagr"], 1), f'total {pct(k["ret"], 1)}', col(k["cagr"])),
            ("Sharpe", tr(k["sharpe"]), f'in a trade {tr(k["expo"], 0)}% of the time', UP if k["sharpe"] >= 1 else NEU),
            ("1st half", f'{tr(k["win1"], 0)}%' if k["n1"] else "—", f'{k["n1"]} trades', TXT),
            ("2nd half", f'{tr(k["win2"], 0)}%' if k["n2"] else "—", f'{k["n2"]} trades', TXT)]


PL_DEFAULTS = {"w_pl_win": 120, "w_pl_entry": 2.5, "w_pl_exit": 0.0, "w_pl_stop": 3.5, "w_pl_days": 30,
               "w_pl_comm": 0.1, "w_pl_mint": 0}
RO_DEFAULTS = {"w_ro_uni": "ucits", "w_ro_top": 3, "w_ro_buf": 1, "w_ro_w1": 0.0, "w_ro_w3": 1.0, "w_ro_w6": 1.0,
               "w_ro_w12": 1.0, "w_ro_comm": 0.1, "w_ro_abs": True, "w_ro_mkt": True, "w_ro_skip": False,
               "w_ro_vol": False}


def render_pair_lab():
    """v5.8 — Pairs trading: aday çiftleri gerçek verilerle test eder, isabet oranına göre sıralar, 'kullanılabilir'
    olanları işaretler; seçilen çiftin spread'i, işlemleri ve güncel sinyali."""
    anchor("ai")
    for k_, v_ in PL_DEFAULTS.items():
        ss.setdefault(k_, v_)
    H('<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-top:6px"><span style="font-size:20px;'
      'font-weight:800">⚖️ Pairs trading · Pair Lab</span></div><div class="muted small" style="margin-top:3px;'
      'max-width:980px">Two instruments with the same business drift apart and come back. When the spread is '
      'stretched (z-score beyond ±2.5) the cheap one is bought and the expensive one sold short — dollar-neutral, so '
      'the market direction hardly matters. Both legs are closed together when the spread is back at its mean.</div>')
    with st.container(border=True):
        c1, c2 = st.columns([1.6, 2.4], vertical_alignment="top")
        with c1:
            H('<div class="boxlbl">Pairs to test</div>')
            uni = seg("Pairs to test", list(PL_UNI), "w_pl_uni", "cand", fmt=PL_UNI.get)
            if uni == "cand":
                ss["w_pl_groups"] = [g_ for g_ in (ss.get("w_pl_groups") or []) if g_ in en.PAIR_GROUPS]
                st.multiselect("Groups", list(en.PAIR_GROUPS), key="w_pl_groups", placeholder="all groups",
                               help="US stocks of the same industry, ETFs, futures, crypto and German stocks — "
                                    "%d hypotheses in total." % len(en.PAIR_CANDIDATES))
            elif uni == "custom":
                st.text_area("Your pairs", key="w_pl_custom", height=82, placeholder="KO/PEP, V/MA, BMW.DE/MBG.DE",
                             help="One pair per line or separated by commas; A/B, A-B is not allowed (tickers contain "
                                  "dashes) — use A/B or A B.")
            else:
                n_w = len([s for s in ss.get("watchlist") or [] if bk.inst_ccy(s)])
                H(f'<div class="muted small">All same-currency combinations of your {n_w} watchlist symbols '
                  f'(max. 300 pairs).</div>')
        with c2:
            k1, k2, k3, k4 = st.columns(4)
            with k1:
                H('<div class="boxlbl" style="margin-bottom:2px">Test period</div>')
                seg("Test period", [1, 3, 5], "w_pl_yrs", 3, fmt=lambda v: f"{v} yr")
                st.number_input("Window (days)", min_value=20, max_value=250, step=5, key="w_pl_win",
                                help="Rolling window for the hedge ratio β and the z-score — recomputed every day "
                                     "from past data only.")
            with k2:
                st.number_input("Entry |z|", min_value=1.0, max_value=4.0, step=0.25, key="w_pl_entry", format="%.2f")
                st.number_input("Exit |z| (0 = mean)", min_value=-1.0, max_value=1.5, step=0.25, key="w_pl_exit", format="%.2f")
            with k3:
                st.number_input("Stop |z|", min_value=2.0, max_value=8.0, step=0.25, key="w_pl_stop", format="%.2f",
                                help="The spread kept widening — the relationship may have broken.")
                st.number_input("Max. days in a trade", min_value=3, max_value=250, step=1, key="w_pl_days")
            with k4:
                st.number_input("Commission % (per leg)", min_value=0.0, max_value=1.0, step=0.05, key="w_pl_comm", format="%.2f")
                H("<div style='height:6px'></div>")
                st.button("▶  Run analysis", key="pl_run", type="primary", on_click=_pl_run_cb, **_wkw(st.button))
    U = en.PAIR_USABLE
    H(f'<div class="muted small" style="margin:2px 0 8px 0">“Usable” = cointegrated (Engle–Granger p ≤ '
      f'{tr(U["p"] * 100, 0)} % over the last year or the whole test), half-life {tr(U["hl_min"], 0)}–'
      f'{tr(U["hl_max"], 0)} days, at least {U["trades"]} trades, win rate ≥ {tr(U["win"], 0)} %, profit factor ≥ '
      f'{tr(U["pf"], 1)} and drawdown above {tr(U["mdd"], 0)} %. “Watch” = good backtest but the statistical link '
      f'is weak (or the reverse). The test is honest: hedge ratio and z-score are recomputed every day from past '
      f'data, trades happen at the next open, costs on both legs.</div>')
    ran = ss.get("pl_ran")
    if not ran:
        H(f'<div class="muted" style="padding:14px 0">Press <b>Run analysis</b> — Pulse downloads the daily prices of '
          f'all pairs and backtests each one (the {len(en.PAIR_CANDIDATES)} curated pairs take about a minute the '
          f'first time, then the result is cached for 6 hours).</div>')
        return
    res = run_pair_lab(json.dumps(ran["pairs"]), json.dumps(ran["cfg"], sort_keys=True), ran["token"])
    rows = res["rows"]
    if not rows:
        H(f'<div class="muted" style="padding:14px 0">No price data for these pairs ({len(res["miss"])} without '
          f'data). Check the symbols or try again later.</div>')
        return
    us = [r for r in rows if r["verdict"] == "usable"]
    wt = [r for r in rows if r["verdict"] == "watch"]
    sig_now = [r for r in rows if r["sig"] in ("long", "short") and r["verdict"] != "no"]
    best = max(rows, key=lambda r: (r["kpi"]["win"] if r["kpi"]["n"] >= U["trades"] else -1, r["kpi"]["pf"]))
    cs = st.columns(4, gap="small")
    for c_, (a_, b_, s_, cl_) in zip(cs, (
            ("Usable pairs", str(len(us)), f'of {len(rows)} tested · {len(wt)} to watch', UP if us else NEU),
            ("Best win rate", f'{tr(best["kpi"]["win"], 0)}%', f'{best["key"]} · {best["kpi"]["n"]} trades', UP),
            ("Signals now", str(len(sig_now)), "usable / watch pairs beyond ±%s" % tr(ran["cfg"]["entry"], 1),
             WARN if sig_now else NEU),
            ("Data", f'{res["real"]} / {res["syms"]}', f'symbols with real prices · {res["at"]}', TXT))):
        with c_:
            H(_kpi(a_, b_, s_, cl_))
    f1, f2, f3 = st.columns([1.6, 1, 1.2], vertical_alignment="center")
    with f1:
        show = seg("Show", ["usable", "watch", "all"], "w_pl_show", "watch",
                   fmt={"usable": "Usable", "watch": "Usable + watch", "all": "All pairs"}.get)
    with f2:
        mint = st.number_input("Min. trades", min_value=0, max_value=50, step=1, key="w_pl_mint")
    shown = [r for r in rows if (show == "all" or r["verdict"] == "usable" or (show == "watch" and
                                                                                r["verdict"] == "watch"))
             and r["kpi"]["n"] >= int(mint or 0)]
    with f3:
        csv = pd.DataFrame([{
            "Pair": r["key"], "A": r["a"], "B": r["b"], "Group": r["group"], "Why this pair": r["why_pair"],
            "Verdict": r["verdict_txt"], "Reasons": "; ".join(r["why"]), "Win rate %": round(r["kpi"]["win"], 1),
            "Trades": r["kpi"]["n"], "Profit factor": round(r["kpi"]["pf"], 3) if r["kpi"]["pf"] != float("inf")
            else "inf", "Avg trade %": round(r["kpi"]["avg"], 3), "Avg days": round(r["kpi"]["days"], 1),
            "Max drawdown %": round(r["kpi"]["mdd"], 2), "CAGR %": round(r["kpi"]["cagr"], 2),
            "Sharpe": round(r["kpi"]["sharpe"], 2), "Win rate 1st half %": round(r["kpi"]["win1"], 1)
            if r["kpi"]["n1"] else "", "Win rate 2nd half %": round(r["kpi"]["win2"], 1) if r["kpi"]["n2"] else "",
            "EG p (1y)": round(r["p1y"], 4), "EG p (test period)": round(r["pfull"], 4),
            "Half-life (days)": round(r["hl"], 1) if r["hl"] == r["hl"] and r["hl"] != float("inf") else "",
            "Return correlation (1y)": round(r["corr"], 3) if r["corr"] == r["corr"] else "",
            "Hedge beta": round(r["beta"], 4) if r["beta"] == r["beta"] else "", "z now": round(r["z"], 3)
            if r["z"] == r["z"] else "", "Signal now": PL_SIG.get(r["sig"], ("—", MUT))[0], "Last day": r["last"]}
            for r in rows]).to_csv(index=False).encode("utf-8")
        st.download_button("⬇ Download the full dataset (CSV)", csv, file_name="pulse_pair_lab.csv", mime="text/csv",
                           key="pl_csv", **_wkw(st.download_button))
    body = ""
    for i, r in enumerate(shown[:80], 1):
        k = r["kpi"]
        vf, vb, vl = PL_VERDICT[r["verdict"]]
        sl, sc = PL_SIG.get(r["sig"], ("—", MUT))
        pf = k["pf"]
        hl = r["hl"]
        body += (f'<tr><td style="color:{MUT}">{i}</td><td style="text-align:left;white-space:nowrap"><b>{esc(r["a"])} / '
                 f'{esc(r["b"])}</b><div class="bsub">{esc(r["group"])} · {esc(r["why_pair"])}</div></td>'
                 f'<td style="text-align:left"><span class="badge" style="color:{vf};background:{vb}" '
                 f'title="{esc("; ".join(r["why"]) or "all criteria met")}">{vl}</span></td>'
                 f'<td style="font-weight:700;color:{UP if k["win"] >= 60 else SOFT}">{tr(k["win"], 0)}%</td>'
                 f'<td>{k["n"]}</td><td>{"∞" if pf == float("inf") else tr(pf)}</td>'
                 f'<td style="color:{col(k["avg"])}">{pct(k["avg"])}</td><td style="color:{DOWN}">{tr(k["mdd"], 1)}%</td>'
                 f'<td style="color:{col(k["cagr"])}">{pct(k["cagr"], 1)}</td>'
                 f'<td style="color:{UP if r["p1y"] <= U["p"] else MUT}">{tr(r["p1y"] * 100, 1)}%</td>'
                 f'<td>{tr(hl, 0) if hl == hl and hl != float("inf") else "∞"}</td>'
                 f'<td class="mono">{tr(r["z"], 2)}</td><td style="text-align:left;color:{sc};white-space:nowrap">'
                 f'{esc(sl)}</td></tr>')
    H(f'<div style="overflow-x:auto;max-height:520px;margin-top:6px"><table class="jt bt pl"><thead><tr><th>#</th>'
      f'<th style="text-align:left">Pair · why it should work</th><th style="text-align:left">Verdict</th><th>Win rate'
      f'</th><th>Trades</th><th>PF</th><th>Avg.</th><th>Max DD</th><th>CAGR</th><th>EG p (1y)</th><th>Half-life</th>'
      f'<th>z now</th><th style="text-align:left">Signal now</th></tr></thead><tbody>{body}</tbody></table></div>'
      + ('<div class="muted" style="padding:10px 0">No pair passes this filter — show “All pairs”.</div>'
         if not shown else "")
      + (f'<div class="muted small" style="margin-top:4px">No usable data for {len(res["miss"])} pairs: '
         f'{esc(", ".join(res["miss"][:12]))}{" …" if len(res["miss"]) > 12 else ""}</div>' if res["miss"] else ""))
    if us:
        txt = ", ".join(r["key"] for r in us[:12])
        st.button("🤖 Create a pairs bot — it finds the best pairs itself", key="pl_tobot",
                  on_click=_pl_to_bot_cb, args=(txt,), **_wkw(st.button))
    ss["pl_usable_txt"] = ", ".join(r["key"] for r in us[:12])
    opts = [r["key"] for r in (shown or rows)]
    if ss.get("w_pl_sel") not in opts:                  # kayıtlı seçim bu listede yoksa (filtre / yeni tarama)
        ss.pop("w_pl_sel", None)
    sel_key = st.selectbox("Pair details", opts, key="w_pl_sel",
                           format_func=lambda k_: next((f'{r["key"]} · {r["verdict_txt"]} · win {tr(r["kpi"]["win"], 0)}% '
                                                        f'· {r["kpi"]["n"]} trades' for r in rows if r["key"] == k_), k_))
    r = next((x for x in rows if x["key"] == sel_key), rows[0])
    render_pair_detail(r, ran)


def render_pair_detail(r, ran):
    det = run_pair_detail(r["a"], r["b"], json.dumps(ran["cfg"], sort_keys=True), ran["token"])
    with st.container(border=True):
        vf, vb, vl = PL_VERDICT[r["verdict"]]
        H(f'<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap">{avatar(r["a"], 30)}{avatar(r["b"], 30)}'
          f'<b style="font-size:17px">{esc(r["a"])} / {esc(r["b"])}</b><span class="badge" style="color:{vf};'
          f'background:{vb}">{vl}</span><span class="muted small">{esc(r["why_pair"])}</span></div>'
          + (f'<div class="muted small" style="margin-top:4px">Why not usable: {esc("; ".join(r["why"]))}</div>'
             if r["why"] else ""))
        if not det.get("ok"):
            H(f'<div class="muted">{esc(det.get("msg") or "No data")}</div>')
            return
        bt, cfg = det["bt"], ran["cfg"]
        k = bt["kpi"]
        kp = _pl_kpi_row(k)
        for row in (kp[:4], kp[4:]):
            cs = st.columns(4, gap="small")
            for c_, (a_, b_, s_, cl_) in zip(cs, row):
                with c_:
                    H(_kpi(a_, b_, s_, cl_))
            H("<div style='height:6px'></div>")
        z_now, b_now = r["z"], r["beta"]
        sl, sc = PL_SIG.get(r["sig"], ("—", MUT))
        gross = 10000.0
        na = gross / (1 + b_now) if b_now == b_now and b_now > 0 else gross / 2
        hl_s = tr(r["hl"], 1) if r["hl"] == r["hl"] and r["hl"] != float("inf") else "∞"
        H(f'<div class="planrow"><span class="l">Now</span><span class="v">z {tr(z_now, 2)} · hedge β {tr(b_now, 2)} · '
          f'<b style="color:{sc}">{esc(sl)}</b></span></div>'
          f'<div class="planrow"><span class="l">Cointegration</span><span class="v">p {tr(r["p1y"] * 100, 1)}% (last '
          f'year) · {tr(r["pfull"] * 100, 1)}% (test period) · half-life {hl_s} days · '
          f'return correlation {tr(r["corr"], 2)}</span></div>'
          f'<div class="planrow"><span class="l">Sizing example</span><span class="v">$10,000 gross: '
          f'{"short" if z_now > 0 else "long"} {r["a"]} {money(na, "USD", 0)} · '
          f'{"long" if z_now > 0 else "short"} {r["b"]} {money(gross - na, "USD", 0)} (β-weighted)'
          f'</span></div>')
        z = bt["z"]
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.5, 0.5], vertical_spacing=0.05)
        ca, cb = det["ca"], det["cb"]
        fig.add_trace(go.Scatter(x=ca.index, y=ca / float(ca.iloc[0]) * 100, mode="lines", name=r["a"],
                                 line=dict(color=ACCENT, width=1.5)), 1, 1)
        fig.add_trace(go.Scatter(x=cb.index, y=cb / float(cb.iloc[0]) * 100, mode="lines", name=r["b"],
                                 line=dict(color=WARN, width=1.5)), 1, 1)
        fig.add_trace(go.Scatter(x=z.index, y=z, mode="lines", name="Spread z-score", line=dict(color=SOFT, width=1.2)),
                      2, 1)
        for y_, c_, d_ in ((cfg["entry"], WARN, "dash"), (-cfg["entry"], WARN, "dash"), (cfg["stop"], DOWN, "dot"),
                           (-cfg["stop"], DOWN, "dot"), (0.0, "#3A404A", "solid")):
            fig.add_hline(y=y_, line=dict(color=c_, width=1, dash=d_), row=2, col=1)
        T = bt["trades"]
        for side_, c_, nm in ((1, UP, "Long A · short B"), (-1, DOWN, "Short A · long B")):
            tt = [t for t in T if t["d"] == side_]
            if tt:
                fig.add_trace(go.Scatter(x=[t["ed"] for t in tt], y=[t["z0"] for t in tt], mode="markers", name=nm,
                                         marker=dict(color=c_, size=8)), 2, 1)
        if T:
            fig.add_trace(go.Scatter(x=[t["xd"] for t in T], y=[t["z1"] for t in T], mode="markers", name="Exit",
                                     marker=dict(color=PANEL, size=7, line=dict(color=TXT, width=2))), 2, 1)
        fig.update_yaxes(title_text="rebased 100", row=1, col=1)
        fig.update_yaxes(title_text="z", row=2, col=1)
        plot(_layout(fig, 420, legend=True), config=CHART_CFG, key="pl_chart")
        if T:
            why_ = {"Mean": ("Back at the mean", UP), "Stop": ("Spread stop", DOWN), "Time": ("Time exit", WARN),
                    "Hedge": ("Hedge invalid", WARN), "Open": ("Still open", NEU)}
            rows_ = "".join(
                f'<tr><td style="text-align:left;color:{SOFT}">{t["ed"].strftime("%b %d, %y")}</td>'
                f'<td style="text-align:left;color:{SOFT}">{t["xd"].strftime("%b %d, %y")}</td>'
                f'<td style="text-align:left"><span class="badge" style="color:{UP if t["d"] > 0 else DOWN};background:'
                f'{UP_BG if t["d"] > 0 else DOWN_BG}">{"LONG A / SHORT B" if t["d"] > 0 else "SHORT A / LONG B"}'
                f'</span></td><td class="mono">{tr(t["z0"], 2)} → {tr(t["z1"], 2)}</td><td>{t["days"]}d</td>'
                f'<td style="text-align:left"><span style="color:{why_.get(t["why"], ("", MUT))[1]}">'
                f'{why_.get(t["why"], (t["why"], MUT))[0]}</span></td><td style="font-weight:700;color:{col(t["ret"])}">'
                f'{pct(t["ret"])}</td><td style="color:{col(t["pnl"])}">{money(t["pnl"], "USD")}</td></tr>'
                for t in reversed(T[-40:]))
            H(f'<div style="overflow-x:auto;max-height:320px"><table class="jt bt"><thead><tr><th style="text-align:left">'
              f'Entry</th><th style="text-align:left">Exit</th><th style="text-align:left">Direction</th><th>z in → out'
              f'</th><th>Days</th><th style="text-align:left">Reason</th><th>Return</th><th>P/L ($10k)</th></tr></thead>'
              f'<tbody>{rows_}</tbody></table></div>')


# ---------------------------------------------------------------- Momentum rotation
RO_UNI_LABEL = dict({k_: v_["name"] for k_, v_ in en.ROT_UNIVERSES.items()}, watch="My watchlist",
                    custom="Custom list")


def ro_cfg():
    return en.rot_cfg({"top": ss.get("w_ro_top", 3), "w1": ss.get("w_ro_w1", 0.0), "w3": ss.get("w_ro_w3", 1.0),
                       "w6": ss.get("w_ro_w6", 1.0), "w12": ss.get("w_ro_w12", 1.0),
                       "skip": int(bool(ss.get("w_ro_skip", False))), "abs": int(bool(ss.get("w_ro_abs", True))),
                       "mkt": int(bool(ss.get("w_ro_mkt", True))), "buffer": ss.get("w_ro_buf", 1),
                       "vol_adj": int(bool(ss.get("w_ro_vol", False))), "comm": ss.get("w_ro_comm", 0.1),
                       "yrs": ss.get("w_ro_yrs", 5)})


def ro_universe():
    key = ss.get("w_ro_uni", "ucits")
    custom = [s for s in re.split(r"[\s,;]+", str(ss.get("w_ro_custom") or "").upper()) if s]
    return en.rot_universe(key, watch=ss.get("watchlist") or [], custom=custom)


@st.cache_data(ttl=6 * 3600, show_spinner="Downloading prices and simulating the monthly rotation…")
def run_rotation(uni_json, cfg_json, token):
    uni, cfg = json.loads(uni_json), json.loads(cfg_json)
    want = list(dict.fromkeys(uni["syms"] + [x for x in (uni.get("bench"), uni.get("safe")) if x]))
    if not want:
        return {"ok": False, "msg": "The universe is empty — add symbols."}
    daily = md.get_daily_batch(tuple(want), period=_yf_period(cfg["yrs"] + 1.5))
    real = {t: df for t, df in daily.items() if df is not None and df.attrs.get("src", "real") == "real"}
    fr = en.rot_frame(real, want)
    if fr is None or len(fr) < 300:
        return {"ok": False, "msg": "Not enough real price history for this universe (at least 300 days)."}
    bt = en.rot_backtest(fr, uni, cfg)
    held = bt["hist"][-1]["pick"] if bt.get("ok") and bt.get("hist") else []
    rk = en.rot_rank(fr, uni, cfg, held=held)
    return {"ok": True, "bt": bt, "rank": rk, "missing": [s for s in want if s not in real],
            "at": pd.Timestamp.now(tz=md.TZ).strftime("%d.%m. %H:%M")}


def _ro_to_bot_cb():
    ss["bot_strat"] = "rotation"
    toast_later("Rotation bot prepared with these settings — open “➕ New bot” below and press Create bot")


def render_rotation():
    """v5.8 — Momentum rotasyonu: bugünkü sıralama + aylık geçmiş testi (gösterge endekse karşı)."""
    anchor("ai")
    for k_, v_ in RO_DEFAULTS.items():
        ss.setdefault(k_, v_)
    H('<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-top:6px"><span style="font-size:20px;'
      'font-weight:800">🔄 Momentum rotation</span></div><div class="muted small" style="margin-top:3px;max-width:980px">'
      'Once a month the list is ranked by its 3-, 6- and 12-month return and the strongest are held with equal '
      'weight; what drops out is sold. Absolute momentum keeps losers out, the market filter moves everything to the '
      'safe haven when the benchmark falls below its 200-day average. Few trades, no stops — the trend does the '
      'work.</div>')
    with st.container(border=True):
        c1, c2 = st.columns([1.7, 2.3], vertical_alignment="top")
        with c1:
            H('<div class="boxlbl">Universe</div>')
            if ss.get("w_ro_uni") not in RO_UNI_LABEL:
                ss["w_ro_uni"] = "ucits"
            st.selectbox("Universe", list(RO_UNI_LABEL), key="w_ro_uni", format_func=RO_UNI_LABEL.get,
                         label_visibility="collapsed")
            if ss.get("w_ro_uni") == "custom":
                st.text_input("Symbols", key="w_ro_custom", placeholder="EUNL.DE, SXRV.DE, 4GLD.DE, IS3N.DE",
                              help="Up to 40 symbols, comma separated. Benchmark: MSCI World (EUR lists) or SPY.")
            uni = ro_universe()
            haven = (" · safe haven <b>" + esc(uni["safe"]) + "</b>") if uni.get("safe") else " · safe haven: cash"
            H(f'<div class="muted small" style="margin-top:4px">{esc(uni["note"])} Benchmark '
              f'<b>{esc(uni.get("bench") or "—")}</b>{haven} · {len(uni["syms"])} symbols.</div>')
        with c2:
            k1, k2, k3, k4 = st.columns(4)
            with k1:
                st.number_input("Hold top N", min_value=1, max_value=10, step=1, key="w_ro_top")
                st.number_input("Buffer (ranks)", min_value=0, max_value=5, step=1, key="w_ro_buf",
                                help="A holding is kept while it ranks within top N + buffer — fewer, cheaper trades.")
            with k2:
                st.number_input("Weight 1 month", min_value=0.0, max_value=5.0, step=0.5, key="w_ro_w1", format="%.1f")
                st.number_input("Weight 3 months", min_value=0.0, max_value=5.0, step=0.5, key="w_ro_w3", format="%.1f")
            with k3:
                st.number_input("Weight 6 months", min_value=0.0, max_value=5.0, step=0.5, key="w_ro_w6", format="%.1f")
                st.number_input("Weight 12 months", min_value=0.0, max_value=5.0, step=0.5, key="w_ro_w12", format="%.1f")
            with k4:
                H('<div class="boxlbl" style="margin-bottom:2px">Test period</div>')
                seg("Rotation test period", [3, 5, 10], "w_ro_yrs", 5, fmt=lambda v: f"{v} yr")
                st.number_input("Commission %", min_value=0.0, max_value=1.0, step=0.05, key="w_ro_comm", format="%.2f")
            t1, t2, t3, t4 = st.columns(4)
            with t1:
                st.checkbox("Absolute momentum", key="w_ro_abs", help="Only assets with a positive score are bought; "
                                                                     "free slots go to the safe haven / cash.")
            with t2:
                st.checkbox("Market filter (200-day)", key="w_ro_mkt", help="Benchmark below its 200-day average → "
                                                                           "everything to the safe haven / cash.")
            with t3:
                st.checkbox("Skip last month", key="w_ro_skip", help="Classic 12-1 momentum: the most recent month is "
                                                                    "left out (short-term reversal).")
            with t4:
                st.checkbox("Volatility-adjusted", key="w_ro_vol", help="Score divided by the 3-month volatility — "
                                                                       "calm trends rank higher.")
    cfg = ro_cfg()
    res = run_rotation(json.dumps(uni, sort_keys=True), json.dumps(cfg, sort_keys=True),
                       f'{pd.Timestamp.now(tz=md.TZ):%Y-%m-%d}|{ss.get("ro_nonce", 0)}')
    ss.ro_ran = {"uni": uni["key"], "cfg": cfg}
    if not res.get("ok"):
        H(f'<div class="muted" style="padding:14px 0">{esc(res.get("msg"))}</div>')
        return
    bt, rk = res["bt"], res["rank"]
    k = bt["kpi"]
    ron = rk["risk_on"]
    ron_txt = ("Benchmark above its 200-day average — the strongest assets are held." if ron else
               "Benchmark below its 200-day average — the rotation sits in the safe haven / cash.")
    H(f'<div class="critbar" style="margin-top:6px"><span class="badge" style="color:{UP if ron else DOWN};background:'
      f'{UP_BG if ron else DOWN_BG}">{"RISK ON" if ron else "RISK OFF"}</span><span class="muted small" '
      f'style="flex:1 1 300px">{ron_txt}'
      f' Ranking as of {esc(rk["date"])} · data {res["at"]}'
      f'{" · missing: " + esc(", ".join(res["missing"][:6])) if res["missing"] else ""}</span>'
      f'<span class="badge" style="color:{ACCENT};background:{ACC_BG}">Target: '
      f'{esc(", ".join(rk["pick"]) or "—")}{(" + " + esc(rk["safe"])) if rk["safe"] and rk["free"] > 0 else ""}'
      f'</span></div>')
    left, right = st.columns([1.25, 1], gap="medium")
    with left:
        with st.container(border=True):
            H('<span class="panel-title">Ranking now</span> <span class="muted small">score = weighted return · '
              '✓ above the 200-day average</span>')
            body = ""
            for r in rk["rows"][:25]:
                act_c = {"Buy": UP, "Hold": ACCENT, "Sell": DOWN}.get(r["act"], MUT)
                body += (f'<tr{" class=sel" if r["pick"] else ""}><td style="color:{MUT}">{r["rank"] or "—"}</td>'
                         f'<td style="text-align:left;white-space:nowrap"><span style="display:flex;align-items:center;'
                         f'gap:8px">{avatar(r["sym"], 24)}<b>{esc(r["sym"])}</b></span></td>'
                         + "".join(f'<td style="color:{col(r[x_]) if r[x_] == r[x_] else MUT}">'
                                   f'{pct(r[x_] * 100, 1) if r[x_] == r[x_] and r[x_] is not None else "—"}</td>'
                                   for x_ in ("r1", "r3", "r6", "r12"))
                         + f'<td style="font-weight:700;color:{col(r["score"])}">{tr(r["score"], 1)}</td>'
                           f'<td>{"✓" if r["above200"] else "·"}</td><td><span class="badge" style="color:{act_c};'
                           f'background:{NEU_BG}">{esc(r["act"])}</span></td></tr>')
            H(f'<div style="overflow-x:auto"><table class="jt bt"><thead><tr><th>#</th><th style="text-align:left">'
              f'Symbol</th><th>1 m</th><th>3 m</th><th>6 m</th><th>12 m</th><th>Score</th><th>200d</th><th>Action</th>'
              f'</tr></thead><tbody>{body}</tbody></table></div><div class="muted small" style="margin-top:4px">'
              f'Action compares with last month\'s basket of the backtest. A rotation bot does the same at the start '
              f'of every month with live prices.</div>')
        st.button("🤖 Create a rotation bot with these settings", key="ro_tobot", on_click=_ro_to_bot_cb,
                  **_wkw(st.button))
    with right:
        cs = st.columns(2, gap="small")
        kp = [("CAGR", pct(k["cagr"], 1), "benchmark " + (pct(k["b_cagr"], 1) if "b_cagr" in k else "—"),
               col(k["cagr"])),
              ("Max. drawdown", f'{tr(k["mdd"], 1)}%', "benchmark " + (f'{tr(k["b_mdd"], 1)}%' if "b_mdd" in k else "—"),
               DOWN),
              ("Sharpe", tr(k["sharpe"]), f'volatility {tr(k["vol"], 0)}% p.a.', UP if k["sharpe"] >= 1 else NEU),
              ("Winning months", f'{tr(k["mwin"], 0)}%', f'{k["months"]} months · best {pct(k["best_m"], 1)}', TXT),
              ("Turnover", f'{tr(k["turn"], 0)}%', f'per rebalance · {k["rebal"]} rebalances', TXT),
              ("In the safe haven", f'{tr(k["safe_pct"], 0)}%', "of the days", TXT)]
        for i, (a_, b_, s_, cl_) in enumerate(kp):
            with cs[i % 2]:
                H(_kpi(a_, b_, s_, cl_))
    with st.container(border=True):
        H(f'<span class="panel-title">Backtest · {esc(uni["name"])}</span> <span class="muted small">'
          f'{bt["range"][0]:%b %Y} – {bt["range"][1]:%b %Y} · monthly, trades at the first close of the month · '
          f'commission {tr(cfg["comm"], 2)} % per change</span>')
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.75, 0.25], vertical_spacing=0.04)
        if bt["bh"] is not None:
            fig.add_trace(go.Scatter(x=bt["bh"].index, y=bt["bh"], mode="lines", name=f'Benchmark ({uni.get("bench")})',
                                     line=dict(color="#6B7383", width=1.5, dash="dash")), 1, 1)
        fig.add_trace(go.Scatter(x=bt["eq"].index, y=bt["eq"], mode="lines", name="Rotation", fill="tozeroy",
                                 fillcolor="rgba(91,140,255,.08)", line=dict(color=ACCENT, width=2)), 1, 1)
        fig.add_trace(go.Scatter(x=bt["dd"].index, y=bt["dd"], mode="lines", name="Drawdown %", fill="tozeroy",
                                 fillcolor="rgba(248,113,113,.4)", line=dict(color="rgba(248,113,113,.7)", width=1)),
                      2, 1)
        plot(_layout(fig, 330, legend=True), config=CHART_CFG, key="ro_eq")
        hist = list(reversed(bt["hist"][-12:]))

        def _rest(h_):
            w_ = h_["safe"] if uni.get("safe") else h_["cash"]
            if w_ <= 1e-9:
                return ""
            return (" + " if h_["pick"] else "") + esc(uni.get("safe") or "cash") + " " + tr(w_ * 100, 0) + "%"
        if hist:
            rows_ = "".join(
                f'<tr><td style="text-align:left;color:{SOFT}">{h_["d"]:%b %d, %Y}</td><td style="text-align:left">'
                f'<b>{esc(", ".join(h_["pick"]))}</b>{_rest(h_)}'
                f'</td><td>{"✓" if h_["risk_on"] else "✕"}</td><td style="text-align:left;color:{MUT};font-family:inherit">'
                f'{esc(" · ".join(f"{s_} {tr(v_, 1)}" for s_, v_ in h_["top"][:5]))}</td></tr>' for h_ in hist)
            H(f'<div style="overflow-x:auto;max-height:300px;margin-top:6px"><table class="jt bt"><thead><tr>'
              f'<th style="text-align:left">Rebalanced</th><th style="text-align:left">Held</th><th>Risk on</th>'
              f'<th style="text-align:left">Top scores then</th></tr></thead><tbody>{rows_}</tbody></table></div>')


def _worker_chip():
    """v5.8: bot başlığında 7/24 durumu."""
    try:
        w = bk.worker_info() if bk.SHARED else None
    except Exception:
        w = None
    if w and w.get("alive"):
        return f'<span class="bchip" style="--c:{UP}">24/7 worker ✓</span>'
    return (f'<span class="bchip" style="--c:{MUT}" title="Bots run inside this app while the server is awake. Start '
            f'worker.py (PULSE_SHARED=1) on a PC / VPS for 24/7.">runs while the app is awake</span>')


def _bot_uni_txt(b):
    """v5.12: wo der Bot sucht — Paar-Bots im Auto-Modus: „Best pairs (auto)“."""
    if b.get("src") == "pairs" and (b.get("pairs") or {}).get("auto"):
        return "Best pairs (auto)"
    return BOT_UNI_NAME.get(b.get("universe"), b.get("universe") or "—")


def _bot_size_txt(b):
    """v5.12: 'max. 60 % of the account' (Strategie-Anteil)."""
    try:
        return f'max. {tr(en.bot_cfg(b.get("cfg"))["strat_pct"], 0)} % of the account'
    except Exception:
        return ""


def _bot_extra_html(b):
    """v5.8: çift botunun açık çiftleri / rotasyon botunun sepeti (bot satırının altında).
    v5.12: Strategie-Anteil · Ichimoku: selbst gewählte Stage je Markt · Paare: selbst gefundene Paare."""
    sz = _bot_size_txt(b) if b.get("src") != "rotation" else ""
    if b.get("src") == "ichimoku" and not (b.get("ichi") or {}).get("auto"):     # v5.15: feste Stufe
        return f'<span class="bsub">{esc(sz)} · Kumo breakout · 10/30/60 (fixed)</span>'
    if b.get("src") == "ichimoku" and (b.get("ichi") or {}).get("auto"):
        au = b.get("auto") or {}
        parts = []
        for sym_, nm_, _k in en.ICHI_MARKETS:
            a_ = au.get(sym_)
            if not a_:
                continue
            md_ = "staged ⅓ + ⅔" if int(a_.get("mode") or 0) == 1 else "Kumo breakout"
            if sym_ == "BTC-USD":
                md_ += " · " + {"btc926": "9/26/52", "btc1030": "10/30/60", "btc2060": "20/60/120"}.get(
                    a_.get("btc") or "btc1030", "10/30/60")
            parts.append(f"{nm_}: {md_}")
        txt = ("Auto stage — " + " · ".join(parts)) if parts else "Auto stage — chosen at the first check"
        return f'<span class="bsub">{esc(sz)} · {esc(txt)}</span>'
    if b.get("src") == "pairs":
        pt = b.get("pt") or {}
        auto = bool((b.get("pairs") or {}).get("auto"))
        au = b.get("auto") or {}
        lst = (b.get("pairs") or {}).get("list") or []
        pc = en.pair_cfg((b.get("pairs") or {}).get("p"))
        found = ("best pairs: " + ", ".join(x["key"] for x in (au.get("top") or [])) if au.get("top") else
                 "searching the best pairs…" if (auto and au.get("running")) else
                 "no usable pair today — searched again tomorrow" if (auto and au.get("err")) else
                 "best pairs: chosen at the first check" if auto else f"{len(lst)} pairs")
        head = (f'{sz} · {found} · entry ±{tr(pc["entry"], 2)} · exit {tr(pc["exit"], 2)} · stop ±'
                f'{tr(pc["stop"], 2)} z')
        if not pt:
            return f'<span class="bsub">{esc(head)} · no open pair</span>'
        items = " · ".join(f'{k_} {"long A / short B" if int(t_["d"]) > 0 else "short A / long B"} from z '
                           f'{tr(t_.get("z0"), 2)}' for k_, t_ in pt.items())
        return f'<span class="bsub">{esc(head)}</span><span class="bsub" style="color:{ACCENT}">Open: {esc(items)}</span>'
    if b.get("src") == "rotation":
        ro = b.get("rot") or {}
        rc = en.rot_cfg(ro.get("p"))
        rl = b.get("rot_last") or {}
        uni = RO_UNI_LABEL.get(ro.get("uni"), ro.get("uni") or "—")
        basket = ", ".join(rl.get("pick") or []) or "—"
        when = (pd.Timestamp(rl["ts"], unit="s", tz="UTC").tz_convert(md.TZ).strftime("%d.%m.%y")
                if rl.get("ts") else "not yet")
        return (f'<span class="bsub">{esc(uni)} · top {rc["top"]} · last rebalance {when}: {esc(basket)}'
                f'{(" + " + esc(rl["safe"])) if rl.get("safe") else ""}</span><span class="bsub"><a class="lnk" '
                f'target="_self" href="{link(bot_rot=b["id"], f="bots")}">Rebalance now</a></span>')
    return f'<span class="bsub">{esc(sz)}</span>' if sz else ""


BOT_SIZE_HELP = ("The most this bot may have invested at any time, as a share of the account. There is no fixed "
                 "number of positions: the bot takes every valid signal while this share has room, sizes each "
                 "position so that it risks at most 1 % of the account to its stop and puts at most 10 % of the "
                 "account into one position (Ichimoku trades only Bitcoin, one position; pairs: a third of this "
                 "share per pair).")


def _bot_auto_name(acct, base):
    """v5.12: Bot-Name automatisch — bei gleichem Namen mit Nummer (Pattern breakout bot 2 …)."""
    names = {str(b.get("name") or "").casefold() for b in acct.get("bots") or []}
    if base.casefold() not in names:
        return base
    i = 2
    while f"{base} {i}".casefold() in names:
        i += 1
    return f"{base} {i}"


def _bot_size_box(key="bot_alloc"):
    """v5.12: Max. size of strategy (%) — reine Auswahl (kein Tippen)."""
    opts = list(en.BOT_STRAT_OPTS)
    if ss.get(key) not in opts:
        ss[key] = en.BOT_STRAT_DEFAULT
    return st.selectbox("Max. size of strategy (%)", opts, key=key, format_func=lambda v: f"{v} %", help=BOT_SIZE_HELP)


def _flt_card(name, rows):
    """v5.12: Regel-Karten für einen Filter-Bot (aktive Bedingungen, höchstens 5 sichtbar)."""
    act = [r for r in en.normalize_conds(rows or []) if r.get("Active")]
    items = "".join(f'<div class="strat-step" style="--c:{ACCENT}"><span class="n">{i + 1}</span><div>'
                    f'<b>{esc(r["Indicator"])}</b><span>{esc(en.cond_text(r))}</span></div></div>'
                    for i, r in enumerate(act[:5]))
    if not act:
        items = ('<div class="muted small">No active condition in this filter yet — add some on the My Filter '
                 'page first.</div>')
    more = f'<div class="muted small" style="margin-top:4px">+ {len(act) - 5} more conditions</div>' if len(act) > 5 else ""
    return (f'<div class="strat-box"><div class="strat-hd"><span class="strat-ic">🧪</span><div><b>My Filter — '
            f'{esc(name)}</b><div class="muted small">The bot buys stocks of the whole market that pass your filter '
            f'(as on the My Filter page).</div></div></div><div class="strat-steps">{items}</div>{more}</div>')


def render_bot_form(acct):
    """v5.12 — Neuer Bot: nur Strategie + Max. size of strategy (%) (beim Musterausbruch zusätzlich Richtung,
    15-Minuten-Bestätigung und SPY/QQQ-Filter). Name, Risiko, Positionszahl, Trailing-Stop, Haltedauer, Mindest-
    Chance/Risiko und „Where it looks“ setzt der Bot selbst. Beschreibung + Regel-Karten 1–5 bleiben sichtbar."""
    saved = ss.get("saved_filters") or []
    cur_name = ss.get("flt_name") or "My filter"
    opts = ["ai"] + [f"st:{k}" for k in en.STRAT_KEYS if k != "ai"] + ["pairs", "rotation", "flt:__current__"] + \
        [f'flt:{x["name"]}' for x in saved if x.get("name") != cur_name]

    def fmt(o):
        if o == "ai":
            return "🤖 Pattern breakout — your Short Term patterns + 15-min confirmation (candles = bonus)"
        if o == "pairs":
            return "⚖️ Pairs trading — the bot finds the best pairs itself (z-score)"
        if o == "rotation":
            return "🔄 Momentum rotation — the strongest of a list, rebalanced monthly"
        if o.startswith("st:"):
            i_ = en.strat_info(o[3:], en.ichi_bot_params() if o == "st:ichimoku" else None)   # v5.15: 10/30/60
            return f'{i_["icon"]} {i_["long"]}'
        return f"My Filter — {cur_name} (as it is now)" if o == "flt:__current__" else f"My Filter — {o[4:]} (saved)"
    if ss.get("bot_strat") not in opts:
        ss["bot_strat"] = "ai"
    with st.expander("➕  New bot", expanded=not (acct.get("bots") or [])):
        c1, c2 = st.columns([2.5, 1.0], vertical_alignment="bottom")
        with c1:
            strat = st.selectbox("Strategy", opts, key="bot_strat", format_func=fmt)
        if strat == "rotation":            # v5.12: Momentum Rotation behält ihre Einstellungen — nur der Name entfällt
            _bot_form_special(acct, strat)
            return
        with c2:
            alloc = _bot_size_box()
        if strat == "pairs":
            _bot_form_special(acct, strat, alloc)
            return
        skey = strat[3:] if str(strat).startswith("st:") else None
        flt = None
        if str(strat).startswith("flt:"):
            if strat == "flt:__current__":
                flt = {"name": cur_name, "rows": en.normalize_conds(ss.flt_rows), "logic": ss.flt_logic,
                       "min": int(ss.flt_min or 1)}
            else:
                sv = next((x for x in saved if x.get("name") == strat[4:]), None) or {}
                flt = {"name": sv.get("name") or strat[4:], "rows": en.normalize_conds(sv.get("rows") or []),
                       "logic": sv.get("logic") or "AND", "min": int(sv.get("min") or 1)}
        bot_params, bot_ichi = None, None
        if skey == "ichimoku":              # v5.15: nur Bitcoin · feste Stufe Kumo breakout (10/30/60)
            bot_params = {"mode": int(en.ICHI_BOT_MODE)}
            bot_ichi = {"mkts": list(en.ICHI_BOT_MARKETS), "btc": en.ICHI_BOT_BTC, "auto": False}
        if skey == "divergence":            # v5.8: Einstellungen der Divergence-Tafel
            bot_params = div_params("w_dv")
        # Beschreibung + Regel-Karten 1–5 — immer sichtbar
        card_p = en.ichi_bot_params() if skey == "ichimoku" else bot_params      # v5.15: Karte = feste Bot-Regel
        H(strat_steps_html(skey or "ai", card_p if skey else {"bot": 1}) if (strat == "ai" or skey)   # v5.14
          else _flt_card(flt["name"], flt["rows"]))
        c15, reg, aid = False, False, "long"
        ss.setdefault("bot_c15", True)
        ss.setdefault("bot_reg", True)
        if strat == "ai":                   # v5.14: nur Long und nur bei passendem Markt (Entscheidung des Besitzers)
            reg = True
            k1, k2 = st.columns([1.25, 1.35], vertical_alignment="center")
            with k1:
                c15 = st.checkbox("Require the 15-minute confirmation", key="bot_c15",
                                  help="The breakout must hold beyond the level on the 15-minute chart with volume.")
            with k2:
                H('<div class="muted small" style="line-height:1.45">📈 <b>Long only</b> · buys only while SPY and QQQ '
                  'are above their 50-day EMA (market filter always on)</div>')
        elif flt is not None:
            reg = st.checkbox("Only buy while SPY and QQQ are above their 50-day EMA", key="bot_reg")
        slot = float(alloc) if skey == "ichimoku" else min(float(alloc), float(en.BOT_POS_MAX))
        extra = {
            "donchian2": "No price target: the stop rises with the 20-day low every day and the bot sells only there.",
            "ichimoku": "Bitcoin only, long and short, always as a Kumo breakout: entry on the daily close beyond the "
                        "cloud (Bitcoin settings 10/30/60), the stop follows the Kijun. No staged entry and no "
                        "automatic stage choice.",
            "wavetrend": "Mean reversion: targets are the Nadaraya-Watson mid-line (40 %) and the upper band.",
            "divergence": "Uses the settings of the Divergence board (⚙️ Divergence settings), long and short.",
            "flag": "Targets: 40 % at TP1, the rest at the measured move or by the ATR trailing stop.",
        }.get(skey or "", "")
        H('<div class="muted" style="font-size:11.5px;line-height:1.55">'
          + (esc(extra) + " " if extra else "")
          + f'<b>What the bot sets itself:</b> it scans the whole market (Ichimoku: Bitcoin only), never has more '
            f'than <b>{int(alloc)} %</b> of the account in this strategy and takes every valid signal while that share '
            f'has room — no fixed number of positions. Each position risks at most 1 % of the account to its stop '
            f'and is at most {tr(slot, 0)} % of the account. Exits follow the strategy (stop-loss, 40 % at TP1 then '
            f'stop to entry, the rest at TP2 or a 2 × ATR trailing stop; no time limit; Double Donchian and Ichimoku '
            f'only at their trailing stop). The name is set automatically.</div>')
        if button("Create bot", key="bot_create", primary=True):
            if len(acct.get("bots") or []) >= bk.BOT_MAX:
                st.warning(f"You can run up to {bk.BOT_MAX} bots. Delete one first.")
            else:
                base = ("Pattern breakout bot" if strat == "ai" else f'{en.strat_info(skey)["name"]} bot' if skey
                        else f'{flt["name"]} bot')
                nm = _bot_auto_name(acct, base)
                cfg = dict(en.BOT_AUTO, strat_pct=float(alloc), max_alloc=max(2.0, slot),
                           need_c15=bool(c15), regime=bool(reg), min_conf=0.0, ai_dir=aid)
                b = bk.bot_new(nm, "ai" if strat == "ai" else (skey or "filter"), "scan", cfg, flt,
                               params=bot_params, ichi=bot_ichi)
                _bot_add(b, nm)


def _bot_form_special(acct, strat, alloc=None):
    """v5.12: Paare — der Bot sucht die besten Paare selbst (nur Max. size of strategy); Rotation — eigene
    Einstellungen bleiben, nur der Name wird automatisch gesetzt."""
    if strat == "pairs":
        pc = pl_cfg()
        slot = float(alloc or en.BOT_STRAT_DEFAULT) * float(en.PAIR_SLOT_PART)
        H('<div class="strat-box"><div class="strat-hd"><span class="strat-ic">⚖️</span><div><b>Pairs trading — the '
          'bot finds the best pairs itself</b><div class="muted small">Every day it tests all candidate pairs (US '
          'stocks and ETFs such as KO/PEP, V/MA, XOM/CVX, GLD/SLV) exactly like the Pair Lab and trades only the '
          'usable ones.</div></div></div><div class="strat-steps">'
          + "".join(f'<div class="strat-step" style="--c:{c_}"><span class="n">{i + 1}</span><div><b>{esc(t_)}</b>'
                    f'<span>{esc(d_)}</span></div></div>' for i, (t_, d_, c_) in enumerate([
                        ("Find", "Cointegrated, half-life %s–%s days, at least %d backtest trades, win rate ≥ %s %% "
                                 "and profit factor ≥ %s — the best %d by quality are watched."
                         % (tr(en.PAIR_USABLE["hl_min"], 0), tr(en.PAIR_USABLE["hl_max"], 0),
                            en.PAIR_USABLE["trades"], tr(en.PAIR_USABLE["win"], 0), tr(en.PAIR_USABLE["pf"], 1),
                            bk.PAIRS_AUTO_N), ACCENT),
                        ("Entry", "Spread at |z| ≥ %s: long the cheap leg, short the expensive one (β-weighted, "
                                  "dollar-neutral) — the most extreme pair first." % tr(pc["entry"], 2), "#3DDC97"),
                        ("Size", "No fixed number of pairs: each pair gets a third of the strategy size (%s %% "
                                 "of the account, both legs); a new pair opens while the share has room."
                         % tr(slot, 1), "#F5B544"),
                        ("Exit", "Spread back at |z| ≤ %s — both legs together." % tr(pc["exit"], 2), "#60A5FA"),
                        ("Stop", "Spread stop at |z| ≥ %s or after %d trading days." % (tr(pc["stop"], 2),
                                                                                         int(pc["max_days"])),
                         "#F87171")]))
          + '</div></div>')
        H(f'<div class="muted" style="font-size:11.5px;line-height:1.55">Window {pc["win"]} days (Pair Lab settings). '
          f'A symbol is used by one open pair at a time; the live z uses the latest 15-minute price. The name is set '
          f'automatically.</div>')
        if button("Create bot", key="bot_create", primary=True):
            if len(acct.get("bots") or []) >= bk.BOT_MAX:
                st.warning(f"You can run up to {bk.BOT_MAX} bots. Delete one first.")
            else:
                nm = _bot_auto_name(acct, "Pairs bot")
                b = bk.bot_new(nm, "pairs", "pairs", {"strat_pct": float(alloc or 100),
                                                      "max_alloc": max(2.0, slot), "risk_pct": 1.0},
                               pairs={"auto": True, "list": [], "p": pc})
                _bot_add(b, nm)
        return
    rc = ro_cfg()
    uni = ro_universe()
    try:
        ra_ = float(ss.get("bot_ralloc", 60.0))
    except (TypeError, ValueError):
        ra_ = 60.0
    ss["bot_ralloc"] = min(100.0, max(5.0, ra_))
    alloc = st.number_input("Share of the account for the rotation (%)", min_value=5.0, max_value=100.0, step=5.0,
                            key="bot_ralloc",
                            help="Split equally across the top N; the rest of the account stays free.")
    H(f'<div class="muted" style="font-size:11.5px;line-height:1.5">Rotation settings from the Rotation page: '
      f'{esc(uni["name"])} ({len(uni["syms"])} symbols) · hold the top {rc["top"]} (buffer {rc["buffer"]}) · weights '
      f'1 / 3 / 6 / 12 months = {tr(rc["w1"], 1)} / {tr(rc["w3"], 1)} / {tr(rc["w6"], 1)} / {tr(rc["w12"], 1)} · '
      f'absolute momentum {"on" if rc["abs"] else "off"} · market filter {"on" if rc["mkt"] else "off"}. The first '
      f'basket is bought at the next check, then at the start of every month (each order while its market is '
      f'open). No stops — the monthly ranking decides. The name is set automatically.</div>')
    if button("Create bot", key="bot_create", primary=True):
        if len(acct.get("bots") or []) >= bk.BOT_MAX:
            st.warning(f"You can run up to {bk.BOT_MAX} bots. Delete one first.")
        elif not uni["syms"]:
            st.warning("The universe is empty — pick another one on the Rotation page.")
        else:
            nm = _bot_auto_name(acct, "Rotation bot")
            b = bk.bot_new(nm, "rotation", "rotation", {"max_alloc": float(alloc), "max_pos": rc["top"] + 1,
                                                        "strat_pct": float(alloc)},
                           rot={"uni": uni["key"], "syms": uni["syms"] if uni["key"] in ("watch", "custom") else [],
                                "p": rc})
            _bot_add(b, nm)


def _bot_add(b, nm):
    locked_ = bk.guard_locked(bk.demo_get(_me()))
    if locked_:                                  # v5.4: kilitli hesapta bot duraklatılmış başlar
        b["on"] = False
        b["guard_paused"] = True
    bk.demo_edit(_me(), lambda a: a.setdefault("bots", []).append(b), sync=True)     # v5.12: sofort dauerhaft
    st.toast(f"{nm} created but paused — the account is breached (loss limit)" if locked_ else
             f"{nm} is running — first check within 15 minutes")
    st.rerun()


def render_short():
    """Short Term: hazır yapay zeka stratejisi ya da kullanıcının kendi filtresi."""
    now0 = pd.Timestamp.now(tz=md.TZ)
    H(f'<div class="page-title">Swing &amp; Short Term</div><div class="muted" style="margin-bottom:10px">'
      f'<span class="dot-live"></span>{md.tr_date_label(now0)} {now0.year} · a ready-made strategy or your own filter'
      f'</div>')
    mode = seg("Mode", [AI_MODE, "My Filter"], "w_aimode", AI_MODE)
    if mode == AI_MODE:
        # v4.9: hangi hazır strateji taransın — aynı seçenekler botlarda ve Backtest'te de var
        H('<div class="strat-pick-l">Strategy</div>')
        strat = seg("Strategy", ST_PAGES, "w_strat", "ai", fmt=lambda k: STRAT_SEG.get(k, k))
        try:      # v5.58: Backtest-Regeln 2026/27 — Live-Status + Regeln und Belege (Fehler bricht die Seite nicht)
            render_bt_lessons(strat or "ai")
        except Exception:
            pass
        _sn = _ai_strat_name(strat or "ai")      # v5.59: Pulse AI erklärt die gewählte Strategie / den Bot
        ai_note("strat", f"Short Term: the strategy selected is {_sn}. The opportunity list below comes from it.")
        ai_explain(f"What does the {_sn} strategy and bot do? Explain it simply, step by step.", "aix_strat",
                   "Explain this strategy")
        if strat == "pairs":            # v5.8
            render_pair_lab()
        elif strat == "rotation":
            render_rotation()
        else:
            render_ai_opps(strat or "ai")
        render_bots_section(md.get_universe_history()["hist"])     # v4.3: botlar "My Open Trades"in yerinde
        return
    render_own_filter()


def render_own_filter():
    apply_pending_filter()
    U = md.get_universe_history()
    hist = U["hist"]
    fkey = U["fetched"].isoformat()
    conds = en.normalize_conds(ss.flt_rows)
    active = [c for c in conds if c["Active"]]
    N = len(active)
    # Koşul eklenince/çıkarılınca "en az N" eşiği aynı toleransı korusun (ör. 5/6 → 6/7)
    lastN = ss.get("flt_lastN")
    if lastN is not None and int(lastN) != N:
        ss.flt_min = int(min(max(1, int(ss.flt_min or 1) + (N - int(lastN))), max(1, N)))
    ss.flt_lastN = N
    min_match = int(min(max(1, int(ss.flt_min or 1)), max(1, N)))
    opps = run_scan(json.dumps(conds, ensure_ascii=False, sort_keys=True), ss.flt_logic, min_match, fkey)
    now = pd.Timestamp.now(tz=md.TZ)

    t1, t2 = st.columns([2.6, 2], vertical_alignment="bottom")
    with t1:
        H(f'<div style="font-size:20px;font-weight:800">My Filter</div><div class="muted">'
          f'<span class="dot-live"></span>Last scan {U["fetched"].strftime("%H:%M")} · {U["n"]} stocks scanned'
          f'</div>')
    with t2:
        b0, b1, b2 = st.columns([1.1, 1.2, 1.3], vertical_alignment="center")
        with b0:
            H(f'<div style="text-align:right">{src_chip(U["src"])}</div>')
        with b1:
            if button("Close filter" if ss.flt_edit else "Edit filter", key="btn_flt_edit"):
                ss.flt_edit = not ss.flt_edit
                st.rerun()
        with b2:
            if button("↻ Refresh scan", key="btn_rescan", primary=True):
                md.get_universe_history.clear()
                run_scan.clear()
                get_regime.clear()
                st.rerun()

    chips = "".join(f'<span class="crit">{esc(en.cond_text(c))}</span>' for c in active) or \
        '<span class="muted">No active conditions — the whole universe is listed</span>'
    logic_txt = ("all" if min_match >= N else f"at least {min_match}/{N} conditions") if ss.flt_logic == "AND" \
        else "any (OR)"
    H(f'<div class="critbar" style="margin-top:12px"><div style="display:flex;align-items:center;gap:10px">'
      f'<span class="ficon"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="{ACCENT}" '
      f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 5h18l-7 8v6l-4 2v-8z"/></svg>'
      f'</span><div><div class="boxlbl">Active filter · {esc(logic_txt)}</div><div style="font-size:15px;'
      f'font-weight:800">{esc(ss.flt_name or "My filter")}</div></div></div><div style="display:flex;flex-wrap:wrap;'
      f'gap:6px;flex:1 1 400px">{chips}</div><a class="btlink" target="_self" href="{link(sec="Backtest", bt_from_flt="1")}">'
      f'Backtest this filter →</a></div>')
    if ss.flt_edit:
        render_filter_editor(N)

    reg = get_regime(fkey)
    fg_, bg_, bd_, on_ = TONE[reg["tone"]]
    checks = "".join(f'<span style="display:flex;align-items:center;gap:6px"><b style="color:{UP if c["ok"] else DOWN}">'
                     f'{"✓" if c["ok"] else "✕"}</b>{esc(c["t"])}</span>' for c in reg["checks"])
    avg_rr = float(np.mean([o["rr"] for o in opps])) if opps else float("nan")
    k0, k1, k2 = st.columns([2, 1, 1], gap="small")
    with k0:
        H(f'<div class="regime" style="border:1px solid {bd_};background:{bg_}"><div style="display:flex;'
          f'justify-content:space-between;align-items:center"><span style="font-size:13px;font-weight:700;'
          f'color:{SOFT}">Market Regime</span><span style="font-size:11px;font-weight:800;color:{on_};'
          f'background:{fg_};border-radius:999px;padding:3px 10px">{esc(reg["badge"])}</span></div>'
          f'<span style="font-size:18px;font-weight:800">{esc(reg["label"])}</span><div style="display:flex;'
          f'flex-wrap:wrap;gap:6px 16px;font-size:12px;color:{SOFT}">{checks}</div></div>')
    with k1:
        H(f'<div class="kpi"><span class="l">Matches today</span><span class="v">{len(opps)}</span>'
          f'<span class="s">{N} conditions · {U["n"]} stocks scanned</span></div>')
    with k2:
        H(f'<div class="kpi"><span class="l">Average R/R</span><span class="v">1 : {tr(avg_rr, 1)}</span>'
          f'<span class="s">With the suggested entry-stop-target</span></div>')

    counts = {s: sum(1 for o in opps if o["setup"] == s) for s in en.SETUPS}
    anchor("opps")
    h1, h2, h3 = st.columns([1.3, 2.7, 1], vertical_alignment="center")
    with h1:
        H(f'<div style="display:flex;align-items:baseline;gap:10px;margin-top:10px"><span style="font-size:20px;'
          f'font-weight:800">Swing Opportunities</span><span class="muted">{len(opps)} matches</span></div>')
    with h2:
        setup = seg("Setup", ["All"] + en.SETUPS, "w_setup", "All",
                    fmt=lambda s: f"{s} {len(opps) if s == 'All' else counts.get(s, 0)}")
    with h3:
        sort = st.selectbox("Sort", ["Score", "Risk / Reward", "Daily change"], key="w_sort",
                            label_visibility="collapsed")
    lst = [o for o in opps if setup == "All" or o["setup"] == setup]
    keyf = {"Score": lambda o: -o["score"], "Risk / Reward": lambda o: -o["rr"],
            "Daily change": lambda o: -(o["chg"] if o["chg"] == o["chg"] else -99)}[sort]
    lst.sort(key=keyf)
    sel = next((o for o in lst if o["ticker"] == OPP), lst[0] if lst else None)

    left, right = st.columns([2.25, 1], gap="medium")
    with left:
        head = ('<div class="opp-grid opp-head"><span>Symbol</span><span>Setup</span><span class="r">Price</span>'
                '<span class="r">Entry</span><span class="r">Stop</span><span class="r">Target</span>'
                '<span class="r">R/R</span><span>Score</span></div>')
        rows = ""
        for o in lst:
            sfg, sbg = SETUP_STYLE[o["setup"]]
            ed = o.get("earn_days")
            earn = (f' <span class="badge" style="color:{WARN};background:{WARN_BG};font-size:10px">EARNINGS '
                    f'{int(ed)}D</span>' if ed == ed and ed is not None and 0 <= ed <= 10 else "")
            sc = UP if o["score"] >= 75 else ACCENT if o["score"] >= 65 else WARN
            rows += (f'<a class="opp-grid opp-row{" sel" if sel and o["ticker"] == sel["ticker"] else ""}" '
                     f'target="_self" href="{link(opp=o["ticker"], f="stchart")}">'
                     f'<span class="cellsym">{avatar(o["ticker"], 34)}'
                     f'<span style="min-width:0"><b style="font-size:14px">{esc(o["ticker"])}</b>{earn}'
                     f'<div class="nm" title="{esc(o["name"])}">{esc(o["name"])}</div></span></span>'
                     f'<span><span class="pill" style="color:{sfg};background:{sbg}">{esc(o["setup"])}</span></span>'
                     f'<span class="r"><div style="font-weight:600">{tr(o["price"])}</div><div style="font-size:11px;'
                     f'font-weight:600;color:{col(o["chg"])}">{pct(o["chg"])}</div></span>'
                     f'<span class="r" style="color:{SOFT}">{tr(o["entry_lo"])}–{tr(o["entry_hi"])}</span>'
                     f'<span class="r" style="color:{DOWN}">{tr(o["stop"])}</span>'
                     f'<span class="r" style="color:{UP}">{tr(o["target"])}</span>'
                     f'<span class="r" style="font-weight:700">{tr(o["rr"], 1)}</span>'
                     f'<span class="cellscore"><span class="scorebar"><span style="display:block;height:6px;'
                     f'width:{o["score"]}%;background:{sc}"></span></span><span class="mono" style="font-weight:600">'
                     f'{o["score"]}</span></span></a>')
        empty = ("" if lst else f'<div style="padding:28px 18px;text-align:center" class="muted">No matches with this filter. '
                 f'Loosen the thresholds in “Edit filter” or lower the “Minimum matching conditions”.</div>')
        H(f'<div class="opp"><div class="opp-scroll">{head}{rows}</div>{empty}<div class="opp-foot">'
          f'<span>Score: filter fit + trend strength + volume confirmation + relative strength (0–100)</span><span style="margin-left:'
          f'auto">Entry zone, stop and target are suggested from ATR(14)</span></div></div>')

    with right:
        if sel:
            sfg, sbg = SETUP_STYLE[sel["setup"]]
            with st.container(border=True):
                H(f'<div style="display:flex;align-items:center;gap:12px">{avatar(sel["ticker"], 40)}<div style="flex:1;'
                  f'min-width:0"><a class="plain" target="_self" href="{link(sec="Markets", sym=sel["ticker"])}">'
                  f'<b style="font-size:17px">{esc(sel["ticker"])}</b></a><div class="muted small">{esc(sel["name"])} · '
                  f'{esc(sel["sector"])}</div></div><span class="pill" style="color:{sfg};background:{sbg}">'
                  f'{esc(sel["setup"])}</span></div>')
                risk_p = (sel["mid"] - sel["stop"]) / sel["mid"] * 100
                rew_p = (sel["target"] - sel["mid"]) / sel["mid"] * 100
                H(f'<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px">'
                  f'<div class="tile"><span class="k">Risk</span><span class="v" style="color:{DOWN}">'
                  f'−{tr(risk_p)}%</span></div><div class="tile"><span class="k">Potential</span><span class="v" '
                  f'style="color:{UP}">+{tr(rew_p)}%</span></div><div class="tile"><span class="k">R/R</span>'
                  f'<span class="v">1 : {tr(sel["rr"], 1)}</span></div></div>')
                chk = ""
                for c in sel["checks"]:
                    ic, fg, bg = ("✓", UP, UP_BG) if c["ok"] else ("–", MUT, NEU_BG) if c["ok"] is None else \
                        ("✕", DOWN, DOWN_BG)
                    chk += (f'<div class="chk"><span class="ic" style="color:{fg};background:{bg}">{ic}</span>'
                            f'<span style="flex:1;color:{SOFT}">{esc(c["text"])}</span><span class="mono small">'
                            f'{esc(c["val"])}</span></div>')
                H(f'<div style="font-size:12px;font-weight:700;color:{SOFT};margin-top:12px;padding-bottom:4px">'
                  f'Filter checklist · {sel["passes"]}/{sel["n"]}</div>{chk}')
            with st.container(border=True):
                H(f'<div style="display:flex;justify-content:space-between;align-items:center"><span class="panel-title">'
                  f'Position Size</span><span class="muted">{esc(sel["ticker"])} · entry {tr(sel["mid"])}</span></div>')
                st.number_input("Account size ($)", min_value=0.0, step=1000.0, key="acct", format="%.0f")
                p1, p2 = st.columns([1, 1.25], vertical_alignment="center")
                with p1:
                    H('<div class="muted small">Risk per trade</div>')
                with p2:
                    risk_s = seg("Risk", ["0.5%", "1%", "2%"], "w_risk", "1%")
                rp = {"0.5%": 0.5, "1%": 1.0, "2%": 2.0}[risk_s]
                acct = float(ss.acct or 0)
                risk_amt = acct * rp / 100
                per = sel["mid"] - sel["stop"]
                qty = int(risk_amt // per) if per > 0 else 0
                pos_val = qty * sel["mid"]
                tiles = [("Amount at risk", money(risk_amt), TXT), ("Shares", tr(qty, 0), TXT),
                         ("Position value", f'{money(pos_val, dec=0)} · {tr(pos_val / acct * 100 if acct else 0, 0)}%',
                          DOWN if pos_val > acct else TXT),
                         ("Profit at target", "+" + money(qty * (sel["target"] - sel["mid"])), UP)]
                H(f'<div style="display:grid;grid-template-columns:repeat(2,1fr);gap:8px;margin:6px 0 10px 0">'
                  + "".join(f'<div class="tile"><span class="k">{k}</span><span class="v" style="color:{c_}">{v}</span>'
                            f'</div>' for k, v, c_ in tiles) + '</div>')
                a1, a2 = st.columns(2)
                with a1:
                    if button("🔔 Set alert", key="alert"):
                        st.toast(f"Entry alert for {sel['ticker']} at {tr(sel['entry_lo'])}–{tr(sel['entry_hi'])} "
                                 f"noted (in-app only; no notification service connected)")
                with a2:
                    if button("Add to trade journal", key="add_journal", primary=True):
                        if ss.journal is None:
                            ss.journal = []
                        ss.journal.append({"t": sel["ticker"], "dir": "LONG", "entry": sel["mid"], "stop": sel["stop"],
                                           "target": sel["target"], "atr": sel["atr"],
                                           "date": pd.Timestamp.today().strftime("%Y-%m-%d"), "example": False})
                        st.toast(f"{sel['ticker']} added to the trade journal")
        else:
            with st.container(border=True):
                H('<div class="muted">No opportunity selected.</div>')

    if sel:
        pats = en.st_patterns(hist[sel["ticker"]]) if sel["ticker"] in hist else []   # v5.11: Short Term-Muster
        sfg, sbg = SETUP_STYLE[sel["setup"]]
        render_st_focus(sel["ticker"], sel["name"], pats[0] if pats else None,
                        [("Entry", sel["mid"], ACCENT), ("Stop", sel["stop"], DOWN), ("Target", sel["target"], UP)],
                        chip=(f'<span class="pill" style="color:{sfg};background:{sbg}">{esc(sel["setup"])}</span>'
                              + (f' <span class="muted small">{esc(pats[0]["name"])}</span>' if pats else "")),
                        back="opps")
    # ---- v4.3: botlar tam genişlikte (iç içe sütun olmasın); elle tutulan işlem günlüğü altında ----
    render_bots_section(hist)


def render_journal(hist):
    anchor("journal")
    if ss.journal is None:
        ss.journal = _seed_journal(hist)
    jr = ss.journal
    q = md.get_ext_quotes([j["t"] for j in jr]) if jr else {}     # v5.27: tek canlı kurs (seans dışı birleşik)
    today = pd.Timestamp.today().normalize()
    tot_r, rows = 0.0, ""
    for i, j in enumerate(jr):
        last = q.get(j["t"], {}).get("last", j["entry"])
        sh = str(j.get("dir") or "LONG").upper() == "SHORT"       # v5.11: short kayıtlar aynalanır
        sg = -1.0 if sh else 1.0
        risk = max(sg * (j["entry"] - j["stop"]), 1e-9)
        ok_atr = j.get("atr") == j.get("atr")
        if sh:
            trail = min(j["stop"], last + 2 * j["atr"]) if ok_atr and last < j["entry"] else j["stop"]
        else:
            trail = max(j["stop"], last - 2 * j["atr"]) if ok_atr and last > j["entry"] else j["stop"]
        p_ = sg * (last / j["entry"] - 1) * 100
        R = sg * (last - j["entry"]) / risk
        tot_r += R
        prog = max(0.0, min(100.0, (last - j["stop"]) / (j["target"] - j["stop"]) * 100
                            if abs(j["target"] - j["stop"]) > 1e-9 else 0.0))
        days = int(np.busday_count(pd.Timestamp(j["date"]).date(), today.date()))
        ts_ = int(j.get("tstop") or 0)       # v5.58: Zeit-Stop (Handelstage ohne Ziel)
        hit_ = (last <= j["target"]) if sh else (last >= j["target"])
        d_txt = (f'{days}d' + (f'<span style="color:{MUT}"> / {ts_}</span>' if ts_ else "")
                 + (f'<div><span class="badge" style="color:{DOWN};background:{DOWN_BG};font-size:10px">time stop'
                    f'</span></div>' if ts_ and days >= ts_ and not hit_ else ""))
        ex = ' <span class="badge" style="color:#8D96A5;background:#1A1D23;font-size:10px">sample</span>' \
            if j.get("example") else ""
        sc_, sb_ = (DOWN, DOWN_BG) if sh else (UP, UP_BG)
        rows += (f'<tr><td><span style="display:flex;align-items:center;gap:10px">{avatar(j["t"], 30)}<b>{esc(j["t"])}'
                 f'</b>{ex}</span></td><td style="text-align:left"><span class="badge" style="color:{sc_};'
                 f'background:{sb_}">{"SHORT" if sh else "LONG"}</span></td><td style="color:{SOFT}">{tr(j["entry"])}</td>'
                 f'<td style="font-weight:600">{tr(last)}</td>'
                 f'<td style="color:{SOFT}">{tr(trail)}</td>'
                 f'<td style="color:{MUT}">{d_txt}</td><td style="font-weight:600;color:{col(p_)}"><div>{pct(p_)}</div>'
                 f'<div style="font-size:11px">{chg(R, 1)}R</div></td><td style="text-align:left"><span class="prog">'
                 f'<span style="left:calc({prog:.0f}% - 7px)"></span></span></td><td><a class="lnk small" '
                 f'target="_self" href="{link(close_tr=str(i), f="journal")}">Close</a></td></tr>')
    month = today.strftime("%Y-%m")
    closed = [c for c in ss.journal_closed if str(c.get("closed", "")).startswith(month)]
    def _won(c):        # v5.11: short kayıtta kazanç = çıkış girişin altında
        return (c["exit"] < c["entry"]) if str(c.get("dir") or "LONG").upper() == "SHORT" else (c["exit"] > c["entry"])
    hit = (f'{len(closed)} · {tr(100 * sum(1 for c in closed if _won(c)) / len(closed), 0)}% hit rate'
           if closed else "—")
    body = (f'<div style="overflow-x:auto"><table class="jt"><thead><tr><th>Symbol</th><th style="text-align:left">'
            f'Side</th><th>Entry</th><th>Last</th><th>Trailing stop</th><th>Days</th><th>P/L</th><th style="text-align:'
            f'left">Stop → Target</th><th></th></tr></thead><tbody>{rows}</tbody></table></div>') if jr else \
        '<div class="muted" style="padding:16px 22px">No open trades. Pick an opportunity and press “Add to trade journal”.</div>'
    H(f'<div class="opp" style="margin-top:16px"><div style="padding:18px 22px 12px;display:flex;flex-wrap:wrap;'
      f'justify-content:space-between;align-items:center;gap:12px"><div><div class="panel-title">My Open Trades</div>'
      f'<div class="muted small">Trade journal · live prices, trailing stop 2×ATR</div></div><div style="display:'
      f'flex;gap:18px;font-size:12px;color:{MUT}"><span>Open <b class="mono" style="color:{TXT}">{len(jr)}</b></span>'
      f'<span>Total <b class="mono" style="color:{col(tot_r)}">{chg(tot_r, 1)}R</b></span><span>Closed this month '
      f'<b class="mono" style="color:{TXT}">{hit}</b></span></div></div>{body}</div>')


# ======================================================================
# BÖLÜM: BACKTEST (Strateji Laboratuvarı)
# ======================================================================
QUICK = {c: s for c, s, _ in md.BT_QUICK}


def bt_symbol():
    """Arama kutusu doluysa oradan seçilen sembol, değilse hızlı seçim."""
    if (ss.get("bt_custom") or "").strip():
        if ss.get("bt_pick"):
            return ss.bt_pick
        return _SYM_RE.sub("", ss.bt_custom).upper()[:24] or QUICK.get(ss.bt_inst, "AAPL")
    return QUICK.get(ss.bt_inst, "AAPL")


def _bt_quick_pick():
    # Hızlı seçimden bir koda basılınca özel arama temizlenir
    ss.bt_custom = ""
    ss.pop("bt_pick", None)


def _data_token(sym):
    """Fiyat verisi değişince (ör. örnek → gerçek) backtest önbelleği yenilensin."""
    df = md.get_history(sym)
    if df.empty:
        return "none"
    return f'{df.attrs.get("src")}|{len(df)}|{df.index[-1]:%Y%m%d}|{float(df["Close"].iloc[-1]):.6g}'


def bt_cfg():
    cfg = {"sym": bt_symbol(), "yrs": int(ss.bt_yrs), "ind1": ss.bt_ind1, "p1": int(ss.bt_p1), "op1": ss.bt_op1,
           "v1": float(ss.bt_v1), "logic": ss.bt_logic, "c2on": bool(ss.bt_c2on), "src2": ss.bt_src2,
           "p2": int(ss.bt_p2), "op2": ss.bt_op2, "dir": ss.bt_dir, "slMode": ss.bt_slMode,
           "slV": float(ss.bt_slV), "tpMode": ss.bt_tpMode, "tpV": float(ss.bt_tpV),
           "maxBars": int(ss.bt_maxBars), "cap": float(ss.bt_cap), "risk": float(ss.bt_risk),
           "comm": float(ss.bt_comm), "extra": en.normalize_conds(ss.bt_extra), "extra_min": _bt_xmin()}
    k = ss.get("bt_strat")
    if k in en.STRAT_PARAMS:       # v4.9: hazır strateji — özel kurallar yok sayılır (eski kayıtlar aynı kalır)
        sp = {a: ss.get(w) for a, w in BT_SP_KEYS[k].items()}
        if k == "ichimoku":         # v5.3: mod + piyasa kuralları; genel teyit filtresi yok (yalnızca 1. strateji)
            sp["mode"] = 1 if ss.get("bt_i_mode") == "staged" else 0
        cfg.update({"strat": k, "sp": en.strat_params(k, sp)})
        if k == "ichimoku":
            cfg["ichi_cmp"] = bool(ss.get("bt_ichi_cmp"))
    return cfg


def _bt_xmin():
    n = len([c for c in en.normalize_conds(ss.bt_extra) if c["Active"]])
    k = int(ss.get("bt_xmin") or 0)
    return k if 0 < k < n else 0


def _bt_reset():
    # Tasarımdaki gibi: ayarlar varsayılana döner ve varsayılan strateji hemen çalışır
    for k, v in BT_WIDGETS.items():
        ss[k] = copy.deepcopy(v)
    ss.pop("bt_pick", None)
    ss.bt_extra = []
    ss.bt_extra_ver += 1
    ss.bt_ran = None


def _bt_load(cfg):
    m = {"yrs": "bt_yrs", "ind1": "bt_ind1", "p1": "bt_p1", "op1": "bt_op1", "v1": "bt_v1", "logic": "bt_logic",
         "c2on": "bt_c2on", "src2": "bt_src2", "p2": "bt_p2", "op2": "bt_op2", "dir": "bt_dir",
         "slMode": "bt_slMode", "slV": "bt_slV", "tpMode": "bt_tpMode", "tpV": "bt_tpV", "maxBars": "bt_maxBars",
         "cap": "bt_cap", "risk": "bt_risk", "comm": "bt_comm", "extra_min": "bt_xmin"}
    for a, b in m.items():
        if a in cfg:
            ss[b] = copy.deepcopy(cfg[a])
    k = cfg.get("strat")
    ss.bt_strat = k if k in en.STRAT_PARAMS else "custom"
    if k in en.STRAT_PARAMS:
        for a, w in BT_SP_KEYS[k].items():
            if a in (cfg.get("sp") or {}):
                v_ = cfg["sp"][a]
                if isinstance(BT_WIDGETS[w], list):      # v5.8: indikatör listesi "rsi,macd" olarak saklanır
                    ss[w] = [x for x in str(v_).split(",") if x in en.DIV_IND_KEYS]
                elif isinstance(BT_WIDGETS[w], bool):
                    ss[w] = bool(v_)
                else:
                    ss[w] = type(BT_WIDGETS[w])(v_)
        if k == "ichimoku":
            ss["bt_i_mode"] = "staged" if int((cfg.get("sp") or {}).get("mode") or 0) == 1 else "classic"
    code = next((c for c, s, _ in md.BT_QUICK if s == cfg.get("sym")), None)
    ss.bt_inst, ss.bt_custom = (code, "") if code else ("AAPL", cfg.get("sym", ""))
    ss.pop("bt_pick", None)
    if not code and cfg.get("sym"):
        ss.bt_pick = cfg["sym"]
    ss.bt_extra = copy.deepcopy(cfg.get("extra", []))
    ss.bt_extra_ver += 1
    ss.bt_ran = copy.deepcopy(cfg)


@st.cache_data(ttl=1800, show_spinner="Running backtest…")
def run_backtest(cfg_json, data_token=""):
    cfg = json.loads(cfg_json)
    df = md.get_history(cfg["sym"])
    if df.empty:
        return {"ok": False, "msg": f'Could not load price data for “{cfg["sym"]}”. Check the symbol.'}
    bench = None
    if any(c["Indicator"] == "Relative strength vs SPY (3M)" or c["Compare"] == "Relative strength vs SPY (3M)"
           for c in cfg.get("extra", [])):
        bench = md.get_history("SPY")["Close"]
    if cfg.get("strat") in en.STRAT_PARAMS:       # v5.3: hazır stratejilerde rejim / teyit filtresi yok
        res = en.backtest_strategy(df, cfg, None)
    else:
        res = en.backtest(df, cfg, cfg.get("extra"), bench)
    if not res.get("ok"):
        return res
    res["src"] = df.attrs.get("src", "real")
    d = md.get_company_detail(cfg["sym"]) if cfg["sym"] not in md.NAMES else None
    res["name"] = d["name"] if d else md.company_name(cfg["sym"])
    return res


def _bt_custom_rules():
    """Özel kurallar: gösterge koşulları, yön, stop / hedef (v4.9'dan önceki ayar paneli)."""
    step_head(4, "Entry rules")
    with st.container(border=True):
        H('<div class="boxlbl">Indicator 1</div>')
        c1, c2 = st.columns([2, 1])
        with c1:
            st.selectbox("Indicator 1", en.IND1_OPTIONS, key="bt_ind1", label_visibility="collapsed")
        with c2:
            st.number_input("Period", min_value=2, max_value=100, step=1, key="bt_p1",
                            label_visibility="collapsed", disabled=ss.bt_ind1 == en.IND1_OFF)
        c1, c2 = st.columns([2, 1])
        with c1:
            st.selectbox("Condition", list(en.OPS1), format_func=en.OPS1.get, key="bt_op1",
                         label_visibility="collapsed", disabled=ss.bt_ind1 == en.IND1_OFF)
        with c2:
            st.number_input("Threshold", step=1.0, key="bt_v1", label_visibility="collapsed", format="%.1f",
                            disabled=ss.bt_ind1 == en.IND1_OFF)
    seg("Logic", ["and", "or"], "bt_logic", "and", fmt=lambda x: "AND" if x == "and" else "OR")
    with st.container(border=True):
        c1, c2 = st.columns([2, 1], vertical_alignment="center")
        with c1:
            H('<div class="boxlbl">Indicator 2 · Trend filter</div>')
        with c2:
            st.checkbox("Use", key="bt_c2on")
        c1, c2 = st.columns([0.7, 2], vertical_alignment="center")
        with c1:
            H('<b style="font-size:13px;color:#C4CAD4">Price</b>')
        with c2:
            st.selectbox("Position", ["above", "below"], key="bt_op2", label_visibility="collapsed",
                         format_func={"above": "above", "below": "below"}.get, disabled=not ss.bt_c2on)
        c1, c2 = st.columns([2, 1])
        with c1:
            st.selectbox("Average", ["sma", "ema"], key="bt_src2", label_visibility="collapsed",
                         format_func=str.upper, disabled=not ss.bt_c2on)
        with c2:
            st.number_input("Average period", min_value=2, max_value=250, step=1, key="bt_p2",
                            label_visibility="collapsed", disabled=not ss.bt_c2on)
    with st.expander(f"+ Add condition (MACD, Bollinger, Volume…){f' · {len(ss.bt_extra)} extra conditions' if ss.bt_extra else ''}",
                     expanded=bool(ss.get("bt_show_extra"))):
        cond_editor("bt_extra", "bt_extra_ver", "bt_ed")
        n_ex = len([c for c in en.normalize_conds(ss.bt_extra) if c["Active"]])
        if n_ex >= 2:
            opts = [0] + list(range(n_ex - 1, 0, -1))
            if ss.get("bt_xmin") not in opts:
                ss.bt_xmin = 0
            st.selectbox("How many of the extra conditions must hold?", opts, key="bt_xmin",
                         format_func=lambda k: f"All ({n_ex}/{n_ex})" if k == 0 else f"At least {k}/{n_ex}")
        st.caption("Extra conditions are added to the entry signal with AND; they apply the same way to short trades.")
    H('<div class="hdr-line" style="margin:10px 0"></div>')
    step_head(5, "Side")
    seg("Side", ["long", "short", "both"], "bt_dir", "long",
        fmt={"long": "Long only", "short": "Short only", "both": "Both"}.get)
    st.caption("For short trades the conditions are mirrored (e.g. RSI < 30 → RSI > 70, price below the average).")
    H('<div class="hdr-line" style="margin:10px 0"></div>')
    step_head(6, "Exit rules")
    H(f'<span style="font-size:12px;font-weight:700;color:{DOWN}">Stop loss</span>')
    c1, c2 = st.columns([2.1, 1], vertical_alignment="center")
    with c1:
        seg("Stop type", ["pct", "atr"], "bt_slMode", "atr", fmt={"pct": "Fixed %", "atr": "ATR ×"}.get)
    with c2:
        st.number_input("Stop value", min_value=0.1, step=0.1, key="bt_slV", label_visibility="collapsed",
                        format="%.1f")
    H(f'<span style="font-size:12px;font-weight:700;color:{UP}">Take profit</span>')
    c1, c2 = st.columns([2.1, 1], vertical_alignment="center")
    with c1:
        seg("Take-profit type", ["pct", "rr", "atr"], "bt_tpMode", "rr",
            fmt={"pct": "Fixed %", "rr": "R multiple", "atr": "ATR ×"}.get)
    with c2:
        st.number_input("Take-profit value", min_value=0.1, step=0.1, key="bt_tpV", label_visibility="collapsed",
                        format="%.1f")
    st.number_input("Max. holding period (days, 0 = none)", min_value=0, step=1, key="bt_maxBars")


def _bt_strategy_rules(k):
    """v4.9: hazır stratejinin ayarları — parametreler, yön / süre (v5.3: genel teyit filtresi yok)."""
    sp_ = {a: ss.get(w) for a, w in BT_SP_KEYS[k].items()}
    if k == "ichimoku":
        sp_["mode"] = 1 if ss.get("bt_i_mode") == "staged" else 0
    H(strat_steps_html(k, sp_))
    H('<div class="hdr-line" style="margin:10px 0"></div>')
    step_head(4, "Parameters")
    if k == "ichimoku":
        st.selectbox("Market preset", list(en.ICHI_PRESETS), key="bt_i_preset", on_change=_ichi_preset_cb,
                     format_func=lambda k_: en.ICHI_PRESETS[k_]["label"],
                     help="Picks the market and its settings — the instrument above switches too (gold GC=F, silver "
                          "SI=F, crude oil CL=F, Bitcoin BTC-USD). Everything stays editable.")
        seg("Ichimoku mode", list(ICHI_MODE_LABEL), "bt_i_mode", "classic", fmt=ICHI_MODE_LABEL.get)
        c1, c2, c3 = st.columns(3)
        with c1:
            st.number_input("Tenkan (conversion line)", min_value=5, max_value=60, step=1, key="bt_i_ten")
        with c2:
            st.number_input("Kijun (base line & Chikou shift)", min_value=10, max_value=120, step=1, key="bt_i_kij")
        with c3:
            st.number_input("Senkou B (cloud span)", min_value=20, max_value=240, step=2, key="bt_i_sen")
        if ss.get("bt_i_mode") != "staged":
            c1, c2 = st.columns(2)
            with c1:
                st.number_input("Max. distance to the Kijun (ATR)", min_value=0.5, max_value=6.0, step=0.5,
                                key="bt_i_atr", format="%.1f",
                                help="Entries further from the Kijun are skipped — no chasing, the risk / reward "
                                     "stays sensible.")
            with c2:
                st.checkbox("Second entry: Kijun bounce", key="bt_i_bounce",
                            help="In a running trend, enter the pullback to the Kijun once price closes back beyond "
                                 "the Tenkan.")
        H('<div class="boxlbl" style="margin-top:6px">Market rules · part of the Ichimoku rule set</div>')
        c1, c2 = st.columns(2)
        with c1:
            st.checkbox("Weekly cloud (gold / silver)", key="bt_i_wk",
                        help="Long only while the last completed week closed above the weekly cloud, short only while "
                             "it closed below it.")
        with c2:
            st.number_input("ADX (14) at least · 0 = off (oil: 20)", min_value=0.0, max_value=40.0, step=1.0,
                            key="bt_i_adx", format="%.0f")
        st.checkbox("Compare the three Bitcoin variants (9/26/52 · 10/30/60 · 20/60/120)", key="bt_ichi_cmp",
                    help="Runs the backtest three times with the same rules and shows the results side by side. "
                         "Binance Academy's point: no single setting is best everywhere — check it yourself.")
    elif k == "divergence":                 # v5.8
        div_settings_ui("bt_v")
    elif k == "wavetrend":
        c1, c2, c3 = st.columns(3)
        with c1:
            st.number_input("WT channel (n1)", min_value=4, max_value=30, step=1, key="bt_w_n1")
            st.number_input("Oversold level (−)", min_value=30, max_value=80, step=1, key="bt_w_os")
        with c2:
            st.number_input("WT average (n2)", min_value=8, max_value=60, step=1, key="bt_w_n2")
            st.number_input("Volume at the cross (× 20-day avg.)", min_value=1.0, max_value=5.0, step=0.1,
                            key="bt_w_vol", format="%.1f")
        with c3:
            st.number_input("NW bandwidth (h)", min_value=2.0, max_value=20.0, step=0.5, key="bt_w_h", format="%.1f")
            st.number_input("NW band width (× mean error)", min_value=1.0, max_value=4.0, step=0.25,
                            key="bt_w_mult", format="%.2f")
        st.number_input("NW window (bars)", min_value=40, max_value=400, step=10, key="bt_w_win",
                        help="The envelope is computed bar by bar from PAST closes only (endpoint method) — "
                             "it never repaints, so the backtest is honest.")
    elif k == "donchian2":
        c1, c2, c3 = st.columns(3)
        with c1:
            st.number_input("Direction channel (days)", min_value=40, max_value=300, step=5, key="bt_d_trend",
                            help="A close above this N-day high switches the long side on.")
        with c2:
            st.number_input("Entry channel (days)", min_value=5, max_value=100, step=1, key="bt_d_entry",
                            help="Every close above this N-day high is bought while the direction is on.")
        with c3:
            st.number_input("Stop channel (days)", min_value=5, max_value=100, step=1, key="bt_d_exit",
                            help="The stop trails at this N-day low.")
    else:
        c1, c2 = st.columns(2)
        with c1:
            st.number_input("Advance at least (%)", min_value=10.0, max_value=200.0, step=5.0, key="bt_f_adv",
                            format="%.0f", help="Size of the rise before the flag (low to high of the flagpole).")
            st.number_input("Flag: min. candles", min_value=3, max_value=15, step=1, key="bt_f_min")
            st.number_input("Flag: max. pullback (%)", min_value=5.0, max_value=45.0, step=1.0, key="bt_f_depth",
                            format="%.0f", help="Deepest allowed drop from the base high inside the flag.")
        with c2:
            st.number_input("…within at most (days)", min_value=5, max_value=80, step=5, key="bt_f_pole",
                            help="Longest allowed flagpole.")
            st.number_input("Flag: max. candles", min_value=5, max_value=40, step=1, key="bt_f_max")
            st.number_input("Breakout volume (× 20-day avg.)", min_value=1.0, max_value=5.0, step=0.1, key="bt_f_vol",
                            format="%.1f")
        st.number_input("First target (R multiple, 40 % is sold there)", min_value=0.5, max_value=6.0, step=0.5,
                        key="bt_f_tp1", format="%.1f")
    H('<div class="hdr-line" style="margin:10px 0"></div>')
    step_head(5, "Side & time limit")
    if k == "divergence":                   # v5.8: boğa → long, ayı → short
        seg("Side", ["long", "short", "both"], "bt_dir", "both",
            fmt={"long": "Long only", "short": "Short only", "both": "Both"}.get)
        st.caption("Bullish divergences open longs, bearish divergences open shorts (targets mirrored below the "
                   "entry).")
    elif k in ("donchian2", "ichimoku"):
        seg("Side", ["long", "short", "both"], "bt_dir", "both" if k == "ichimoku" else "long",
            fmt={"long": "Long only", "short": "Short only", "both": "Both"}.get)
        st.caption("Short side is the mirror image: " + ("a close below the direction channel's low switches it on, "
                   "entries on a close below the entry channel's low, stop at the stop channel's high."
                   if k == "donchian2" else
                   "close below the cloud, Tenkan below Kijun, Chikou down — exit on a close above the Kijun. In the "
                   "staged mode a close into the cloud from above is stage 1 and a close below the cloud is stage 2."))
    elif k == "wavetrend":
        st.caption("Long only — the strategy buys washed-out dips at the lower band.")
    else:
        st.caption("Long only — the pattern is a continuation of a strong advance.")
    st.caption("No regime or confirmation filter here — those belong to the pattern-breakout strategy only.")
    st.number_input("Max. holding period (days, 0 = none)", min_value=0, step=1, key="bt_maxBars")


def _bt_strat_cb():
    """v5.3: Ichimoku seçilince seçili piyasa ön ayarı (enstrüman dahil) hemen uygulanır — strateji yalnızca altın,
    gümüş, petrol ve Bitcoin için."""
    if ss.get("bt_strat") == "ichimoku":
        _ichi_preset_cb()


def _ichi_preset_cb():
    """v5.3: piyasa ön ayarı — enstrümanı (GC=F / SI=F / CL=F / BTC-USD), süreleri, piyasa kuralını ve yönü
    (long + short) ayarlara yazar; hepsi değiştirilebilir kalır."""
    pr = en.ICHI_PRESETS.get(ss.get("bt_i_preset"))
    if not pr:
        return
    for a_, w_ in BT_SP_KEYS["ichimoku"].items():
        if a_ in pr["sp"]:
            ss[w_] = type(BT_WIDGETS[w_])(pr["sp"][a_])
    ss.bt_dir = pr["dir"]
    if pr.get("sym"):
        ss.bt_custom = pr["sym"]
        ss.bt_pick = pr["sym"]


def _bt_settings():
    with st.container(border=True):
        step_head(1, "Instrument")
        st.text_input("Search symbol", key="bt_custom", placeholder="🔍  Search index, stock, FX pair (e.g. tesla, GARAN.IS)",
                      label_visibility="collapsed")
        q_ = (ss.bt_custom or "").strip()
        if q_:
            found = md.search_symbols(q_)[:6]
            names = {r["ticker"]: r["name"] for r in found}
            opts = [r["ticker"] for r in found]
            raw = _SYM_RE.sub("", q_).upper()[:24]
            if raw and raw not in opts:
                opts.append(raw)
            if opts:
                H('<div class="muted small" style="margin:2px 0 4px 0">Symbols found — pick the one to test:</div>')
                seg("Symbols found", opts, "bt_pick", opts[0],
                    fmt=lambda t: f"{t} · {names[t][:18]}" if names.get(t) and names[t] != t else t)
        seg("Quick pick", list(QUICK), "bt_inst", "AAPL", on_change=_bt_quick_pick)
        if q_:
            H(f'<div class="muted small">Testing: <b class="mono">{esc(bt_symbol())}</b> · press one of the codes above '
              f'to go back to quick pick</div>')
        H('<div class="hdr-line" style="margin:10px 0"></div>')
        step_head(2, "Period", "Daily candles")
        yrs = seg("Period", [1, 3, 5], "bt_yrs", 3, fmt=lambda v: f"{v} yr")
        dfh = md.get_history(bt_symbol())
        if len(dfh) > 60:
            want = int(round(yrs * 252))
            n_ = max(30, min(want, len(dfh) - 1))
            short = f" · only {n_} candles available" if want > len(dfh) - 1 else ""
            H(f'<div class="mono small" style="color:{DIM}">{dfh.index[-n_]:%b %d, %y} – {dfh.index[-1]:%b %d, %y}'
              f'{short}</div>')
        H('<div class="hdr-line" style="margin:10px 0"></div>')
        step_head(3, "Strategy")
        st.selectbox("Strategy", list(BT_STRAT_NAME), key="bt_strat", format_func=BT_STRAT_NAME.get,
                     label_visibility="collapsed", on_change=_bt_strat_cb)
        if ss.bt_strat in en.STRAT_PARAMS:
            _bt_strategy_rules(ss.bt_strat)
        else:
            H('<div class="hdr-line" style="margin:10px 0"></div>')
            _bt_custom_rules()
        H('<div class="hdr-line" style="margin:10px 0"></div>')
        step_head(7, "Capital & risk")
        c1, c2, c3 = st.columns(3)
        with c1:
            st.number_input("Capital ($)", min_value=100.0, step=1000.0, key="bt_cap", format="%.0f")
        with c2:
            st.number_input("Risk / trade %", min_value=0.1, step=0.1, key="bt_risk", format="%.1f")
        with c3:
            st.number_input("Commission %", min_value=0.0, step=0.01, key="bt_comm", format="%.2f")
        H('<div class="hdr-line" style="margin:10px 0"></div>')
        r1, r2 = st.columns([1, 2])
        with r1:
            button("Reset", key="bt_reset", on_click=_bt_reset)
        with r2:
            if button("▶  Run backtest", key="bt_run", primary=True):
                ss.bt_ran = bt_cfg()
                st.rerun()


def _kpi(label, value, sub, color=TXT):
    return (f'<div class="kpi"><span class="l">{esc(label)}</span><span class="v" style="color:{color}">{value}</span>'
            f'<span class="s">{esc(sub)}</span></div>')


def _bt_results():
    cfg_now = bt_cfg()
    if ss.bt_ran is None:
        ss.bt_ran = cfg_now
    res = run_backtest(json.dumps(ss.bt_ran, ensure_ascii=False, sort_keys=True), _data_token(ss.bt_ran["sym"]))
    dirty = json.dumps(cfg_now, sort_keys=True, ensure_ascii=False) != \
        json.dumps(ss.bt_ran, sort_keys=True, ensure_ascii=False)
    sym = ss.bt_ran["sym"]
    if not res.get("ok"):
        with st.container(border=True):
            H(f'<div class="panel-title">{esc(sym)}</div><div class="muted" style="margin-top:6px">{esc(res.get("msg"))}</div>')
        return
    k = res["kpi"]
    cur = "TRY" if sym.endswith(".IS") else "USD"
    dg = pdec(sym, float(res["price"].iloc[-1]))
    fg_, bg_, bd_, on_ = TONE[k["tone"]]
    r0, r1 = res["range"]
    dirty_chip = (f'<span class="pill" style="color:{WARN};background:{WARN_BG}">Settings changed · run to '
                  f'update the results</span>' if dirty else "")
    H(f'<div class="critbar">{avatar(sym, 40)}<div style="flex:1 1 300px;min-width:0"><div style="font-size:16px;'
      f'font-weight:800">{esc(res["name"])} <span class="mono muted" style="font-size:12px;font-weight:500">{esc(sym)} · '
      f'{r0.strftime("%b %d, %y")} – {r1.strftime("%b %d, %y")}</span></div><div class="mono small" style="color:{SOFT};'
      f'line-height:1.5">{esc(res["desc"])}</div></div>{dirty_chip}{src_chip(res["src"])}<span class="pill" '
      f'style="color:{on_};background:{fg_ if k["tone"] != "bad" else "#3A2024"}">{esc(k["verdict"])}</span></div>')
    pf = k["pf"]
    pf_s = "∞" if pf == float("inf") else tr(pf)
    n = k["n"]
    dash = "—"
    kp = [("Net income", money(k["net"], cur, 0), f'{pct(k["net_pct"])} · starting {money(k["cap"], cur, 0)}', col(k["net"])),
          ("Win rate", f'{tr(k["win_rate"], 1)}%' if n else dash, f'{k["wins"]} wins · {k["losses"]} losses',
           UP if k["win_rate"] >= 50 else NEU),
          ("Profit factor", pf_s if n else dash, "Gross profit / gross loss", UP if pf >= 1.5 else NEU if pf >= 1 else DOWN),
          ("Max. drawdown", f'−{tr(abs(k["mdd"] * 100))}%', "Deepest drawdown from peak", DOWN),
          ("Realised R/R", f'1 : {tr(k["payoff"])}' if n else dash, "Avg. win / avg. loss",
           UP if k["payoff"] >= 1.5 else NEU),
          ("Forecast", f'{chg(k["exp_r"])}R' if n else dash, "Average per trade", col(k["exp_r"])),
          ("Number of trades", str(n), f'Avg. {tr(k["avg_bars"], 1)} days in position', TXT),
          ("Sharpe", tr(k["sharpe"]), f'Buy & hold {pct(k["bh_pct"], 1)}', UP if k["sharpe"] >= 1 else NEU)]
    for row in (kp[:4], kp[4:]):
        cs = st.columns(4, gap="small")
        for c_, (a, b, s_, cl) in zip(cs, row):
            with c_:
                H(_kpi(a, b, s_, cl))
        H("<div style='height:8px'></div>")

    # v5.1 — Ichimoku: üç Bitcoin varyantı yan yana (aynı filtreler, yalnızca 9/26/52 · 10/30/60 · 20/60/120)
    if ss.bt_ran.get("strat") == "ichimoku" and ss.bt_ran.get("ichi_cmp"):
        with st.container(border=True):
            H('<div class="sec-head"><h3>Variant comparison</h3><span class="muted">the same rules and filters — '
              'only the spans change · Binance Academy: no single setting is best everywhere</span></div>')
            rows_v = ""
            cur_sp = dict(ss.bt_ran.get("sp") or {})
            for vn, vsp in en.ICHI_VARIANTS:
                cfg_v = copy.deepcopy(ss.bt_ran)
                cfg_v["sp"] = en.strat_params("ichimoku", {**cur_sp, **vsp})
                cfg_v.pop("ichi_cmp", None)
                rv = run_backtest(json.dumps(cfg_v, ensure_ascii=False, sort_keys=True), _data_token(sym))
                sel_ = all(int(cur_sp.get(a, -1)) == int(b_) for a, b_ in vsp.items())
                if not rv.get("ok"):
                    rows_v += (f'<tr{" class=sel" if sel_ else ""}><td>{esc(vn)}</td>'
                               f'<td colspan="6" class="dim">{esc(rv.get("msg") or "—")}</td></tr>')
                    continue
                kv = rv["kpi"]
                nc = col(kv["net_pct"])
                rows_v += (f'<tr{" class=sel" if sel_ else ""}><td>{esc(vn)}{" · current" if sel_ else ""}</td>'
                           f'<td class="r">{kv["n"]}</td><td class="r">{tr(kv["win_rate"], 0)}%</td>'
                           f'<td class="r mono" style="color:{nc}">{pct(kv["net_pct"])}</td>'
                           f'<td class="r mono">{pct(kv["bh_pct"])}</td>'
                           f'<td class="r mono" style="color:{DOWN}">{tr(kv["mdd"], 1)}%</td>'
                           f'<td class="r">{tr(kv["pf"], 2) if kv["pf"] == kv["pf"] else "—"}</td></tr>')
            H('<table class="pos cmp"><thead><tr><th>Variant</th><th class="r">Trades</th><th class="r">Win rate'
              '</th><th class="r">Net</th><th class="r">Buy &amp; hold</th><th class="r">Max. drawdown</th>'
              '<th class="r">Profit factor</th></tr></thead><tbody>' + rows_v + "</tbody></table>")
            H('<div class="muted" style="font-size:11px;margin-top:6px">Each line is a full backtest over the same '
              'period with the same capital, risk and confirmations. Pick the variant that holds up across '
              'periods, not the one with the single best number.</div>')

    if res.get("div_stats"):                 # v5.8: hangi indikatörün uyumsuzluğu işe yaradı
        with st.container(border=True):
            H('<div class="sec-head"><h3>Which indicators worked on this symbol</h3><span class="muted">every trade '
              'counts for each indicator that was part of its divergence (partial exits combined)</span></div>')
            rows_d = "".join(
                f'<tr><td style="text-align:left"><b>{esc(d_["name"])}</b><div class="bsub" style="color:'
                f'{DIV_GRP_COL.get(d_["grp"], MUT)}">{esc(d_["grp"])}</div></td><td class="r">{d_["n"]}</td>'
                f'<td class="r" style="font-weight:700;color:{UP if d_["win"] >= 55 else SOFT if d_["win"] >= 45 else DOWN}">'
                f'{tr(d_["win"], 0)}%</td><td class="r">{"∞" if d_["pf"] == float("inf") else tr(d_["pf"], 2)}</td>'
                f'<td class="r mono" style="color:{col(d_["pnl"])}">{money(d_["pnl"], cur, 0)}</td></tr>'
                for d_ in res["div_stats"])
            H('<table class="pos cmp"><thead><tr><th>Indicator</th><th class="r">Trades</th><th class="r">Win rate</th>'
              '<th class="r">Profit factor</th><th class="r">Net</th></tr></thead><tbody>' + rows_d + '</tbody></table>'
              '<div class="muted" style="font-size:11px;margin-top:6px">Few trades per indicator = weak evidence. '
              'Switch off indicators that keep losing on your symbols in ⚙️ Divergence settings — and re-test on '
              'other symbols before trusting it.</div>')

    # Sermaye eğrisi + drawdown
    with st.container(border=True):
        H(f'<div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px">'
          f'<span class="panel-title">Equity Curve</span><span class="legend"><span><i style="background:{ACCENT}">'
          f'</i>Strategy</span><span><i style="background:#6B7383"></i>Buy &amp; hold</span><span><i style="background:'
          f'rgba(248,113,113,.45);height:8px"></i>Drawdown</span></span></div>')
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.78, 0.22], vertical_spacing=0.04)
        fig.add_trace(go.Scatter(x=res["bh"].index, y=res["bh"], mode="lines", name="Buy & hold",
                                 line=dict(color="#6B7383", width=1.5, dash="dash")), 1, 1)
        fig.add_trace(go.Scatter(x=res["eq"].index, y=res["eq"], mode="lines", name="Strategy", fill="tozeroy",
                                 fillcolor="rgba(91,140,255,.08)", line=dict(color=ACCENT, width=2)), 1, 1)
        fig.add_hline(y=k["cap"], line=dict(color="#3A404A", width=1, dash="dash"), row=1, col=1)
        fig.add_trace(go.Scatter(x=res["dd"].index, y=res["dd"] * 100, mode="lines", name="Drawdown %", fill="tozeroy",
                                 fillcolor="rgba(248,113,113,.4)", line=dict(color="rgba(248,113,113,.7)", width=1)), 2, 1)
        lo = min(float(res["eq"].min()), float(res["bh"].min()))
        hi = max(float(res["eq"].max()), float(res["bh"].max()))
        fig.update_yaxes(range=[lo - (hi - lo) * 0.06, hi + (hi - lo) * 0.06], row=1, col=1)
        plot(_layout(fig, 330), config=CHART_CFG, key="bt_eq")

    c1, c2 = st.columns([2, 1.1], gap="medium")
    T = res["trades"]
    with c1:
        with st.container(border=True):
            skey = res.get("strat")
            ma_lbl = (f'{ss.bt_ran["src2"].upper()}({ss.bt_ran["p2"]})' if (ss.bt_ran["c2on"] and not skey) else "")
            if skey == "donchian2":       # v4.9: kanallar çizilir — hangi çizgi neyi tetikliyor görülsün
                extra_leg = "".join(f'<span><i style="background:{ln["color"]}"></i>{esc(ln["name"])}</span>'
                                    for ln in res.get("lines") or [])
            elif skey == "flag":
                extra_leg = (f'<span><i style="background:{en.C_POLE}"></i>Advance</span><span><i style="background:'
                             f'{en.C_FLAG};height:8px;opacity:.6"></i>Flag</span>')
            elif skey in ("ichimoku", "wavetrend"):
                extra_leg = "".join(f'<span><i style="background:{ln["color"]}"></i>{esc(ln["name"])}</span>'
                                    for ln in res.get("lines") or [])
                if skey == "ichimoku":
                    extra_leg = '<span><i style="background:#8D96A5;height:8px;opacity:.5"></i>Kumo</span>' + extra_leg
            else:
                extra_leg = (f'<span><i style="background:{ACCENT if ma_lbl else "#3A404A"}"></i>'
                             f'{esc(ma_lbl or "Average off")}</span>')
            H(f'<div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px">'
              f'<span class="panel-title">Price &amp; Trades</span><span class="legend"><span><i style="background:'
              f'{UP};width:9px;height:9px;border-radius:50%"></i>Long entry</span><span><i style="background:{WARN};'
              f'width:9px;height:9px;border-radius:50%"></i>Short entry</span><span><i style="background:transparent;'
              f'border:2px solid {TXT};width:9px;height:9px;border-radius:50%;box-sizing:border-box"></i>Exit</span>'
              f'{extra_leg}</span></div>')
            fig = go.Figure(go.Scatter(x=res["price"].index, y=res["price"], mode="lines", name="Close",
                                       line=dict(color=SOFT, width=1.3)))
            if res["ma"] is not None:
                fig.add_trace(go.Scatter(x=res["ma"].index, y=res["ma"], mode="lines", name=ma_lbl,
                                         line=dict(color=ACCENT, width=1.4)))
            cl_ = res.get("cloud")
            if cl_ is not None:                       # Ichimoku bulutu: A ile B arası yumuşak dolgu
                fig.add_trace(go.Scatter(x=cl_["b"].index, y=cl_["b"], mode="lines", name="Senkou B",
                                         line=dict(color="#8D96A5", width=0.8, dash="dot"), showlegend=False))
                fig.add_trace(go.Scatter(x=cl_["a"].index, y=cl_["a"], mode="lines", name="Kumo (cloud)",
                                         line=dict(color="#8D96A5", width=0.8), fill="tonexty",
                                         fillcolor="rgba(141,150,165,.14)"))
            for ln in res.get("lines") or []:
                fig.add_trace(go.Scatter(x=ln["s"].index, y=ln["s"], mode="lines", name=ln["name"],
                                         line=dict(color=ln["color"], width=1.3, dash=ln.get("dash"),
                                                   shape="hv" if res.get("strat") == "donchian2" else "linear")))
            for bx in (res.get("boxes") or [])[-40:]:
                fig.add_trace(go.Scatter(x=[bx["q"], bx["p"]], y=[bx["pole_lo"], bx["hi"]], mode="lines",
                                         name=f'Advance +{tr(bx["adv"], 0)}%', showlegend=False, hoverinfo="skip",
                                         line=dict(color=en.C_POLE, width=2.5)))
                fig.add_trace(go.Scatter(x=[bx["p"], bx["b"], bx["b"], bx["p"], bx["p"]],
                                         y=[bx["lo"], bx["lo"], bx["hi"], bx["hi"], bx["lo"]], mode="lines",
                                         fill="toself", fillcolor="rgba(34,211,238,.16)", showlegend=False,
                                         name=f'Flag · {bx["f"]} candles', hoverinfo="skip",
                                         line=dict(color=en.C_FLAG, width=1)))
            for side, color_, nm in ((True, UP, "Long entry"), (False, WARN, "Short entry")):
                tt = [t for t in T if t["long"] == side]
                if tt:
                    fig.add_trace(go.Scatter(x=[t["ed"] for t in tt], y=[t["entry"] for t in tt], mode="markers",
                                             name=nm, marker=dict(color=color_, size=8)))
            if T:
                fig.add_trace(go.Scatter(x=[t["xd"] for t in T], y=[t["exit"] for t in T], mode="markers", name="Exit",
                                         marker=dict(color=PANEL, size=7, line=dict(color=TXT, width=2))))
            plot(_layout(fig, 320 if skey else 250), config=CHART_CFG, key="bt_px")
    with c2:
        with st.container(border=True):
            H('<div style="display:flex;justify-content:space-between;align-items:center"><span class="panel-title">'
              'Trade Results (R)</span><span class="muted small">Each bar is one trade</span></div>')
            fig = go.Figure(go.Bar(x=list(range(1, len(T) + 1)), y=[t["R"] for t in T],
                                   marker_color=[UP if t["R"] >= 0 else DOWN for t in T], name="R"))
            fig.add_hline(y=0, line=dict(color="#3A404A", width=1))
            plot(_layout(fig, 150), key="bt_r")
            mini = [("Avg. win", pct(k["avg_win_pct"]) if n else dash, UP),
                    ("Avg. loss", pct(k["avg_loss_pct"]) if n else dash, DOWN),
                    ("Best / worst", f'{pct(k["best"], 1)} / {pct(k["worst"], 1)}' if n else dash, TXT),
                    ("Losing streak (max.)", str(k["max_streak"]), WARN if k["max_streak"] >= 5 else TXT)]
            H('<div style="display:grid;grid-template-columns:repeat(2,1fr);gap:8px">' + "".join(
                f'<div class="tile"><span class="k">{a}</span><span class="v" style="color:{c_}">{b}</span></div>'
                for a, b, c_ in mini) + '</div>')

    with st.container(border=True):
        h1, h2, h3 = st.columns([2, 1.6, 0.9], vertical_alignment="center")
        with h1:
            H(f'<span class="panel-title">Trades</span> <span class="muted small">{n} trades · newest first</span>')
        with h2:
            tf = seg("Trade filter", ["All", "Winners", "Losers"], "w_bttf", "All")
        RS = {"TP": ("Target", UP, UP_BG), "SL": ("Stop", DOWN, DOWN_BG), "Time": ("Time exit", WARN, WARN_BG),
              "Open": ("Open", NEU, NEU_BG), "TP1": ("Target 1 · 40 %", UP, UP_BG), "TP2": ("Target 2", UP, UP_BG),
              "Trail": ("Channel stop", ACCENT, ACC_BG), "BE": ("Break-even stop", NEU, NEU_BG),
              "Kijun": ("Close beyond Kijun", ACCENT, ACC_BG), "WT": ("WT cross down", WARN, WARN_BG),
              "Cloud": ("Back out of the cloud", WARN, WARN_BG)}
        numbered = [(i + 1, t) for i, t in enumerate(T)]
        shown = [(no, t) for no, t in numbered if tf == "All" or (tf == "Winners") == (t["pnl"] > 0)][::-1][:150]
        with h3:
            csv = pd.DataFrame([{"#": no, "Side": "LONG" if t["long"] else "SHORT", "Entry date": t["ed"].date(),
                                 "Entry": round(t["entry"], 6), "Exit date": t["xd"].date(),
                                 "Exit": round(t["exit"], 6), "Reason": RS[t["reason"]][0], "Duration (days)": t["bars"],
                                 "Return %": round(t["ret"], 3), "R": round(t["R"], 3), "K/Z": round(t["pnl"], 2)}
                                for no, t in numbered]).to_csv(index=False).encode("utf-8")
            st.download_button("Download CSV", csv, file_name=f"backtest_{sym}.csv", mime="text/csv", key="bt_csv",
                               **_wkw(st.download_button))
        rows = ""
        for no, t in shown:
            rs = RS[t["reason"]]
            c_ = UP if t["pnl"] > 0 else DOWN
            d_fg, d_bg = (UP, UP_BG) if t["long"] else (WARN, WARN_BG)
            rows += (f'<tr><td style="color:{MUT}">{no}</td><td style="text-align:left"><span class="badge" '
                     f'style="color:{d_fg};background:{d_bg}">{"LONG" if t["long"] else "SHORT"}'
                     f'{(" · " + ("⅓" if t["stage"] == 1 else "⅔")) if t.get("stage") else ""}</span></td>'
                     f'<td style="text-align:left;color:{SOFT}">{t["ed"].strftime("%b %d, %y")}</td><td>{tr(t["entry"], dg)}</td>'
                     f'<td style="text-align:left;color:{SOFT}">{t["xd"].strftime("%b %d, %y")}</td><td>{tr(t["exit"], dg)}</td>'
                     f'<td style="text-align:left"><span class="badge" style="color:{rs[1]};background:{rs[2]}">{rs[0]}'
                     f'</span></td><td style="color:{MUT}">{t["bars"]}d</td><td style="font-weight:600;color:{c_}">'
                     f'{pct(t["ret"])}</td><td style="color:{c_}">{chg(t["R"])}R</td><td style="font-weight:600;color:{c_}">'
                     f'{"+" if t["pnl"] >= 0 else ""}{money(t["pnl"], cur)}</td></tr>')
        empty = ("" if rows else '<div class="muted" style="padding:28px;text-align:center">No trades were generated with these '
                 + ('settings. This setup is rare on a single symbol — try a longer period, a smaller advance / shorter '
                    'channels, or switch a market rule off.</div>' if res.get("strat") else
                    'settings. Try loosening the threshold or turning off the 2nd condition.</div>'))
        H(f'<div class="tt-wrap"><table class="jt" style="min-width:820px"><thead><tr><th>#</th><th style="text-align:'
          f'left">Side</th><th style="text-align:left">Entry date</th><th>Entry</th><th style="text-align:left">'
          f'Exit date</th><th>Exit</th><th style="text-align:left">Reason</th><th>Duration</th><th>Return</th><th>R</th>'
          f'<th>P/L</th></tr></thead><tbody>{rows}</tbody></table>{empty}</div><div class="muted small" '
          f'style="border-top:1px solid {LINE};padding-top:10px;margin-top:6px;line-height:1.5">Signals form on the candle '
          f'close; the trade is entered at the next candle\'s open. If stop and target are both hit in the same candle, '
          f'the stop is assumed.'
          + (' With a first target, 40 % of the position is sold there and listed as its own row; the stop on the '
             'rest moves to the entry.' if res.get("strat") == "flag" else
             ' The channel stop is recalculated every day and only ever moves in the trade\'s favour.'
             if res.get("strat") == "donchian2" else
             ' Divergences are judged on confirmed swings only (no repainting); 40 % is sold at the neckline and listed '
             'as its own row, the stop on the rest moves to the entry.' if res.get("strat") == "divergence" else "")
          + ' Past performance does not guarantee future results.</div>')


def render_backtest():
    t1, t2 = st.columns([2.2, 2.2], vertical_alignment="bottom")
    with t1:
        H('<div class="kicker">Backtest · Find your strategy</div><div class="page-title">Strategy Lab</div>'
          '<div class="muted">Test a ready-made strategy (Double Donchian, Flag) or combine indicators into your '
          'own entry and exit rules — on historical data.</div>')
    with t2:
        b0, b1, b2 = st.columns([1.5, 1.2, 1.2], vertical_alignment="center")
        with b0:
            src = md.get_history(bt_symbol()).attrs.get("src")
            chip = ('<span class="srcchip live">● Simulated on real price data</span>' if src == "real" else
                    '<span class="srcchip mock">Simulated on sample price data</span>' if src == "mock" else
                    '<span class="srcchip none">No price data</span>')
            H(f'<div style="text-align:right">{chip}</div>')
        with b2:  # önce kaydet → liste aynı çalıştırmada güncel olsun
            with st.popover("Save strategy", **_wkw(st.popover)):
                st.text_input("Strategy name", key="bt_save_name", placeholder="e.g. RSI dip + SMA200")
                if st.button("Save", key="bt_save_btn"):
                    ss.bt_saved.append({"name": (ss.get("bt_save_name") or f"Strategy {len(ss.bt_saved) + 1}")[:60],
                                        "cfg": bt_cfg()})
                    st.toast("Strategy saved")
        with b1:
            with st.popover("Saved strategies", **_wkw(st.popover)):
                if not ss.bt_saved:
                    st.caption("No saved strategies yet.")
                for i, s in enumerate(ss.bt_saved):
                    H(f'<div style="font-weight:800">{esc(s["name"])}</div><div class="muted small" '
                      f'style="margin-bottom:4px">{esc(s["cfg"]["sym"])} · {esc(en.describe(s["cfg"]))}</div>')
                    st.button("Load", key=f"bt_load_{i}", on_click=_bt_load, args=(copy.deepcopy(s["cfg"]),))
    H("<div style='height:10px'></div>")
    left, right = st.columns([1, 2.3], gap="medium")
    with left:
        _bt_settings()
    with right:
        _bt_results()


# ======================================================================
# BÖLÜM: FOREX & HABERLER
# ======================================================================
CAL_KEYS = [f"calccy_{c}" for c, _, _ in md.CAL_CCYS]


def _cal_sync():
    ss.cal_ccy = [c for c, _, _ in md.CAL_CCYS if ss.get(f"calccy_{c}")]


def _cal_set(codes):
    for c, _, _ in md.CAL_CCYS:
        ss[f"calccy_{c}"] = c in codes
    ss.cal_ccy = [c for c, _, _ in md.CAL_CCYS if c in codes]


def cal_currency_picker():
    """Para birimi seçimi: alt alta, bayrak + kod + ad; kendi listen kaydedilir."""
    sel = set(ss.get("cal_ccy") if ss.get("cal_ccy") is not None else [c for c, _, _ in md.CAL_CCYS])
    for c, _, _ in md.CAL_CCYS:
        k = f"calccy_{c}"
        if k not in ss:
            ss[k] = c in sel
    n = len(sel)
    lab = ("Currencies: all" if n == len(md.CAL_CCYS) else "Currencies: none" if n == 0 else
           "Currencies: " + ", ".join(c for c, _, _ in md.CAL_CCYS if c in sel) if n <= 3 else f"Currencies: {n} selected")
    with panel(lab, "cal_ccy_panel"):
        H('<div style="font-size:12px;font-weight:700;margin-bottom:2px">Show events for</div>'
          '<div class="muted small" style="margin-bottom:6px">Your choice is saved.</div>')
        b1, b2, b3 = st.columns(3)
        with b1:
            st.button("All", key="calccy_all", on_click=_cal_set, args=([c for c, _, _ in md.CAL_CCYS],),
                      **_wkw(st.button))
        with b2:
            st.button("Majors", key="calccy_maj", on_click=_cal_set, args=(md.CAL_MAJORS,), **_wkw(st.button))
        with b3:
            st.button("None", key="calccy_none", on_click=_cal_set, args=([],), **_wkw(st.button))
        for c, flag, name in md.CAL_CCYS:          # alt alta, kolay seçilsin
            st.checkbox(f"{flag}  {c} · {name}", key=f"calccy_{c}", on_change=_cal_sync)
    return [c for c, _, _ in md.CAL_CCYS if ss.get(f"calccy_{c}")]


def render_calendar():
    with st.container(border=True):
        f1, f2, f3, f4 = st.columns([1.1, 2, 1.6, 1.5], vertical_alignment="center")
        with f2:
            day = seg("Day", md.CAL_DAYS, "w_calday", "Today")
        with f3:
            imp = seg("Impact", md.CAL_IMPACTS, "w_calimp", "All")
        with f4:
            ccys = cal_currency_picker()
        rows = md.get_calendar_rows(day, imp, ccys)
        with f1:
            H(src_chip(rows[0]["src"] if rows else md._calendar_all()[0]["src"] if md._calendar_all() else "none"))
        out = ('<div class="cal-row" style="border:0;color:#8D96A5;font-size:11px;letter-spacing:.07em">'
               '<span style="width:120px">TIME</span><span style="width:70px">CCY</span><span style="width:40px">IMPACT'
               '</span><span style="flex:1">EVENT</span><span style="width:96px;text-align:right">ACTUAL</span>'
               '<span style="width:90px;text-align:right">FORECAST</span><span style="width:90px;text-align:right">'
               'PREVIOUS</span></div>')
        last_day = None
        for r in rows:
            if r["day_label"] != last_day:
                out += (f'<div style="padding:8px 6px;font-size:12px;font-weight:700;color:{SOFT};border-top:1px solid '
                        f'{LINE}">{esc(r["day_label"])}</div>')
                last_day = r["day_label"]
            ic = DOWN if r["impact"] >= 3 else WARN if r["impact"] == 2 else "#6B7383"
            dots = "".join(f'<i style="background:{ic if i < r["impact"] else "#2A2F37"}"></i>' for i in range(3))
            nxt = (f' <span class="badge" style="color:#0A0B0D;background:{ACCENT};font-size:9.5px">NEXT</span>'
                   if r["next"] else "")
            stt = r.get("state")
            if stt == "released":
                ev_ = r.get("eval")
                ac = UP if ev_ == 1 else DOWN if ev_ == -1 else TXT
                bg = UP_BG if ev_ == 1 else DOWN_BG if ev_ == -1 else "transparent"
                tip = {1: "better than forecast", -1: "worse than forecast", 0: "in line with forecast"}.get(
                    ev_, "released")
                act = (f'<span class="cal-act" title="{tip}" style="color:{ac};background:{bg}">'
                       f'{esc(r["actual"])}</span>')
            elif stt == "pending":
                act = '<span class="muted" style="font-style:italic" title="released — waiting for the value">pending…</span>'
            elif stt == "n/a":
                act = '<span class="muted" title="no value from the data source">n/a</span>'
            else:
                act = '<span class="muted">—</span>'
            flag = md.CCY_FLAG.get(r["cur"], "")
            out += (f'<div class="cal-row{" next" if r["next"] else ""}{" done" if stt == "released" else ""}">'
                    f'<span class="mono" style="width:120px">{r["time"]}{nxt}</span>'
                    f'<span style="width:70px;font-weight:700;font-size:12px">{flag} {esc(r["cur"])}</span>'
                    f'<span class="dots">{dots}</span><span style="flex:1">{esc(r["event"])}</span>'
                    f'<span class="mono" style="width:96px;text-align:right">{act}</span>'
                    f'<span class="mono muted" style="width:90px;text-align:right">{esc(r["forecast"])}</span>'
                    f'<span class="mono muted" style="width:90px;text-align:right">{esc(r["previous"])}</span></div>')
        if not rows:
            out += (f'<div class="muted" style="padding:18px 6px">No events with this filter'
                    f'{" — no currency selected" if not ccys else ""}.</div>')
        live = bool(rows and rows[0].get("tv_ok"))
        out += (f'<div class="muted small" style="padding-top:10px;display:flex;gap:14px;flex-wrap:wrap">'
                f'<span><span style="color:{DOWN}">■</span> High &nbsp;<span style="color:{WARN}">■</span> Medium &nbsp;'
                f'<span style="color:#6B7383">■</span> Low</span>'
                f'<span>Actual: <span class="cal-act" style="color:{UP};background:{UP_BG}">better</span> / '
                f'<span class="cal-act" style="color:{DOWN};background:{DOWN_BG}">worse</span> than forecast '
                f'(for unemployment and jobless claims lower is better)</span>'
                f'<span>{"Released values load automatically (TradingView feed, checked every 2 minutes)" if live else "Released values: source unreachable right now — retrying every 2 minutes"}</span></div>')
        H(f'<div style="overflow-x:auto"><div style="min-width:780px">{out}</div></div>')
    _save_state()       # bölüm kendi kendine yenilendiğinde para birimi seçimi de kaydedilsin


_frag = getattr(st, "fragment", None) or getattr(st, "experimental_fragment", None)
if _frag is not None:
    try:
        _calendar_live = _frag(run_every=120)(render_calendar)     # açıklanan değerler kendiliğinden gelsin
    except TypeError:
        _calendar_live = render_calendar
else:
    _calendar_live = render_calendar


def render_forex():
    now = pd.Timestamp.now(tz=md.TZ)
    H(f'<div class="page-title">Forex &amp; News</div><div class="muted" style="margin-bottom:8px">'
      f'<span class="dot-live"></span>{md.tr_date_label(now)} {now.year} · times in Berlin time</div>')
    health_panel()
    strip = md.get_macro_strip()
    cs = st.columns(6, gap="small")
    for c_, m in zip(cs, strip):
        cc = col(m["change_pct"])
        on = m.get("pair") == FX
        act = f"border-color:{ACCENT};background:#151922;" if on else ""
        with c_:
            # kartın tamamı bağlantı: tıklayınca aşağıdaki Forex Piyasası grafiğinde açılır
            H(f'<a class="plain" target="_self" href="{link(fx=m.get("pair") or FX, f="fx")}" '
              f'title="Open the {esc(m["name"])} chart"><div class="idx" style="padding:12px 14px;{act}">'
              f'<div style="display:flex;justify-content:space-between;'
              f'align-items:baseline"><b style="font-size:12.5px">{esc(m["name"])}</b><span class="chip mono">'
              f'{m["code"]}</span></div><div class="mono" style="font-size:19px;font-weight:600;margin-top:6px">'
              f'{tr(m["value"], m["dec"])}</div><div style="display:flex;justify-content:space-between;'
              f'align-items:flex-end"><span class="mono" style="color:{cc};font-size:12px;font-weight:600">'
              f'{pct(m["change_pct"])}</span>{svg_spark(m["series"], cc, 70, 26)}</div></div></a>')
    H(f'<div style="margin-top:6px;display:flex;align-items:center;gap:10px">'
      f'{src_chip(strip[0]["src"] if strip else "none")}'
      f'<span class="muted small">click a card or a pair on the right → the chart opens below</span></div>')

    # 01 Forex piyasası
    anchor("fx")
    H('<div class="sec-head" style="margin-top:18px"><span class="sec-no">01</span><h3>Forex Market</h3></div>')
    meta = md.fx_meta(FX)
    left, right = st.columns([2.15, 1], gap="medium")
    with left:
        with st.container(border=True):
            daily = md.get_history(meta["symbol"])
            if len(daily) < 2:
                H('<div class="muted">Could not load FX pair data.</div>')
            else:
                last, prev = float(daily["Close"].iloc[-1]), float(daily["Close"].iloc[-2])
                dec = meta["dec"]
                H(f'<div style="display:flex;align-items:center;gap:9px">{avatar(meta["symbol"], 30)}'
                  f'<span class="panel-title">{esc(FX)}</span><span class="chip">{esc(meta["name"])}</span>'
                  f'{src_chip(daily.attrs.get("src"))}</div><div style="display:flex;align-items:baseline;gap:11px;'
                  f'margin-top:6px"><span class="mono" style="font-size:30px;font-weight:600">{tr(last, dec)}</span>'
                  f'<span class="mono" style="color:{col(last - prev)};font-weight:600;font-size:13px">'
                  f'{chg(last - prev, dec)} ({pct((last / prev - 1) * 100)})</span></div>')
                lb, tf = range_controls("w_fxlb", "w_fxtf")
                full, bars, intr = chart_data(meta["symbol"], tf, lb)
                d = full.tail(bars)
                note = ch.lookback_note(full, tf, lb, bars, intr)
                H(f'<div style="display:flex;flex-wrap:wrap;gap:6px 18px;font-size:12px;margin:10px 0 6px 0">'
                  f'{period_stats(d, dec)}'
                  f'<span class="muted">{esc(ch.LOOKBACKS[ch.norm_lb(lb)]["name"])} · {candle_label(tf, intr)}</span>'
                  f'<span style="flex:1"></span><span class="muted small">double-click: zoom in · '
                  f'right-click: zoom out · draw with the tools on the left</span></div>'
                  + (f'<div class="muted small" style="color:{WARN};margin-bottom:6px">{esc(note)}</div>'
                     if note else ""))
                render_big_chart(meta["symbol"], tf, height=520, tf_key="w_fxtf", lb=lb)
                for a in ch.check_alerts(ss.alerts.get(meta["symbol"], []), daily):
                    st.toast(f"🔔 {FX}: {ch.alert_text(a)} — triggered")
    with right:
        with st.container(border=True, key="fx_pairs"):  # v5.20: so hoch wie der Chart links (CSS), Liste scrollt
            H('<div class="panel-title">FX Pairs</div>')
            cat = seg("Category", md.FX_CATEGORIES, "w_fxc", "All")
            rows = ""
            for p in md.get_fx_list(cat):
                act = f"background:#151922;box-shadow:inset 3px 0 0 {ACCENT};" if p["pair"] == FX else ""
                rows += (f'<a class="plain" target="_self" href="{link(fx=p["pair"], f="fx")}"><div class="row" '
                         f'style="{act}padding-left:8px;padding-right:6px">{avatar(p["symbol"], 28)}<div style="flex:1;'
                         f'min-width:0"><b style="font-size:13px">{esc(p["pair"])}</b><div class="muted" '
                         f'style="font-size:11.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">'
                         f'{esc(p["name"])}</div></div><div style="text-align:right"><div class="mono" '
                         f'style="font-size:13px">{tr(p["last"], p["dec"])}</div><div class="mono" style="font-size:11.5px;'
                         f'color:{col(p["change_pct"])};font-weight:700">{pct(p["change_pct"])}</div></div></div></a>')
            with st.container(key="fx_pairs_list"):
                H(rows)

    # 02 Ekonomik takvim
    H('<div class="sec-head" style="margin-top:18px"><span class="sec-no">02</span><h3>Economic Calendar</h3></div>')
    _calendar_live()

    # 03 Piyasa haberleri
    h1, h2 = st.columns([1, 2.2], vertical_alignment="center")
    with h1:
        H('<div class="sec-head" style="margin-top:18px"><span class="sec-no">03</span><h3>Market News</h3></div>')
    with h2:
        nc = seg("News category", md.NEWS_CATEGORIES, "w_nc", "All")
    data = md.get_forex_news(nc)
    f = data["featured"]
    sbg = {"Bullish": (UP, UP_BG), "Bearish": (DOWN, DOWN_BG)}
    if not f:
        with st.container(border=True):
            H('<div class="panel-title">Market News</div><div class="muted" style="margin-top:6px">'
              'No data is coming from the news sources right now. We don\'t show made-up headlines — try again '
              'in a few minutes.</div>')
        return

    def _feat_card(f, i):
        """Große Nachrichtenkarte. v5.18: erste Karte mit großem Bild, weitere etwas kompakter (.feat.sm)."""
        fs, fb = sbg.get(f["sentiment"], (NEU, NEU_BG))
        img = (f'<div class="img"><img src="{esc(f["thumb"])}" alt="" loading="lazy" '
               f'onerror="this.parentNode.style.display=\'none\'"></div>' if safe_url(f.get("thumb")) else "")
        furl = news_link(f)
        ttl = f'<a href="{esc(furl)}" target="_blank" rel="noopener">{esc(f["title"])} ↗</a>'
        tags = " ".join(f'<span class="chip mono">{esc(t)}</span>' for t in f.get("tags", []))
        kick = '<span class="topk">Top story</span>' if i == 0 else ""
        return (f'<a class="plain" href="{esc(furl)}" target="_blank" rel="noopener">'
                f'<div class="feat{" sm" if i else ""}">{img}<div class="fbody"><div style="display:flex;'
                f'align-items:center;gap:8px;margin-bottom:8px;flex-wrap:wrap">{kick}<span class="badge" '
                f'style="color:{fs};background:{fb}">{esc(f["sentiment"])}</span><span class="muted small">'
                f'{esc(f["category"])} · {esc(f["source"])} · {esc(f["when"])}</span>'
                f'{src_chip(data["src"]) if i == 0 else ""}</div><b class="ftitle">{ttl}</b>'
                f'<div class="muted fsum">{esc(f["summary"])}</div><div style="margin-top:12px;display:flex;gap:6px;'
                f'flex-wrap:wrap">{tags}</div></div></div></a>')
    tops = data.get("top") or [f]
    with st.container(key="fx_news_row"):           # v5.18: links 3–4 Top-Meldungen, rechts Liste in voller Höhe
        l, r = st.columns([1, 1.15], gap="medium")
        with l:
            H('<div class="toplist">' + "".join(_feat_card(t, i) for i, t in enumerate(tops)) + '</div>')
        with r:
            with st.container(border=True, key="fx_news"):
                H('<div class="muted small" style="margin-bottom:2px">Latest headlines · click one → opens on the '
                  'source website</div>')

                def _spark(it, sc):
                    th = safe_url(it.get("thumb"))
                    # haberin kendi görseli varsa üste gelir; yüklenemezse (alt="" → boş) altındaki mini grafik görünür
                    img = (f'<img src="{esc(th)}" alt="" loading="lazy" referrerpolicy="no-referrer">' if th else "")
                    return (f'<span class="nwspark{" hasimg" if th else ""}">'
                            f'{svg_spark(it["spark"], sc, 76, 40)}{img}</span>')
                with st.container(key="fx_news_list"):
                    H(news_rows(data["items"], left=_spark) or '<div class="muted">No news in this category.</div>')
                st.caption("The Bullish/Bearish tag is derived automatically from wording in the headline.")


# ======================================================================
# AKIŞ
# ======================================================================
# ======================================================================
# GİRİŞ EKRANI (Pulse — App Entry tasarımı) · şimdilik her e-posta / şifre kabul edilir
# ======================================================================
ENTRY_ACC = "#3DDC97"
ENTRY_LOGO = ('<svg viewBox="0 0 56 56" width="{w}" height="{w}" fill="none" aria-hidden="true">'
              '<circle cx="28" cy="28" r="26" stroke="#243042" stroke-width="1.5"></circle>'
              '<path d="M11 29 H19.5 L23 19.5 L28.5 37.5 L33 25.5 L36.5 29 H45" stroke="{c}" stroke-width="2.6" '
              'stroke-linecap="round" stroke-linejoin="round"{cls}></path></svg>')
_ENTRY_BARS = "".join(f'<rect x="{24 + i * 60}" y="{y}" width="26" height="{860 - y}"></rect>' for i, y in enumerate(
    [820, 800, 828, 788, 812, 776, 818, 796, 824, 782, 806, 830, 790, 814, 772, 810, 826, 786, 804, 822, 780, 808, 768]))
_ENTRY_PATH = ("M0 700 L60 660 L120 690 L180 620 L240 640 L300 580 L360 602 L420 540 L480 575 L540 520 L600 558 "
               "L660 480 L720 505 L780 450 L840 472 L900 410 L960 440 L1020 380 L1080 418 L1140 350 L1200 374 "
               "L1260 320 L1320 344 L1380 290 L1440 268")
_ECARD = ('.st-key-entry_card', 'div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] '
          '.entry-mark)', 'div[data-testid="stVerticalBlock"]:has(> .element-container .entry-mark)')


def _ecss(rule_tail, body):
    """Giriş kartı seçicilerini (yeni / eski Streamlit DOM) her kurala uygular."""
    return ",".join(f"{c}{rule_tail}" for c in _ECARD) + "{" + body + "}"


ENTRY_CSS = ("<style>"
             "@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;700&display=swap');"
             '.stApp,[data-testid="stAppViewContainer"]{background:#0A0E14 !important;background-image:none !important}'
             'header[data-testid="stHeader"],section[data-testid="stSidebar"]{display:none}'
             ".block-container{padding-top:0 !important;max-width:100% !important}"
             ".entry-bg{position:fixed;inset:0;z-index:0;pointer-events:none}"
             ".entry-bg svg{width:100%;height:100%;opacity:.17}"
             + _ecss("", "position:relative;z-index:2;background:rgba(15,21,30,.88);border:1px solid #1E2838;"
                         "border-radius:18px;padding:44px 40px 30px;gap:14px;margin-top:9vh;"
                         "font-family:Inter,'Helvetica Neue',Arial,sans-serif;box-shadow:0 24px 60px rgba(0,0,0,.35)")
             + ".entry-head{display:flex;flex-direction:column;align-items:center;gap:18px;margin-bottom:10px}"
             ".entry-head h1{margin:0;padding:0;font-family:'Space Grotesk',Inter,sans-serif;font-weight:700;font-size:26px;"
             "line-height:1;letter-spacing:.22em;text-transform:uppercase;color:#E6EAF0}"
             ".entry-head p{margin:0;font-size:14px;color:#94A3B8}"
             + _ecss(' [data-testid="stForm"]', "border:0;padding:0;background:transparent")
             + _ecss(' [data-testid="stWidgetLabel"] p', "font-size:13px;font-weight:500;color:#B9C4D2 !important")
             + _ecss(' [data-baseweb="input"]', "background:#0C131C !important;border-color:#243042 !important;"
                                                "border-radius:10px !important")
             + _ecss(' [data-baseweb="base-input"]', "background:#0C131C !important")
             + _ecss(" input", "height:46px;font-size:15px;color:#E6EAF0 !important;background:#0C131C !important;"
                               "font-family:Inter,sans-serif")
             + _ecss(" input::placeholder", "color:#8A99AD")
             + _ecss(' [data-testid="stCheckbox"] p', "font-size:13px;color:#B9C4D2 !important")
             + _ecss(' [data-testid="stFormSubmitButton"] button',
                     "width:100%;min-height:48px;border-radius:10px;border:0 !important;background:#3DDC97 !important;"
                     "color:#04150E !important;font-weight:600;font-size:15px;margin-top:6px")
             + _ecss(' [data-testid="stFormSubmitButton"] button p', "color:#04150E !important;font-weight:600")
             + _ecss(' [data-testid="stFormSubmitButton"] button:hover', "background:#62E6AE !important")
             + "@media (max-width:640px){" + _ecss("", "padding:32px 22px 24px !important;margin-top:3vh !important") + "}"
             + ".entry-msg{font-size:13px;border:1px solid;border-radius:10px;padding:9px 12px;margin:2px 0 4px 0;"
               "background:rgba(255,255,255,.02)}"
               ".entry-code{font-family:ui-monospace,monospace;font-size:22px;font-weight:700;letter-spacing:.12em;"
               "text-align:center;color:#E6EAF0;background:#0C131C;border:1px dashed #3DDC97;border-radius:12px;"
               "padding:16px 10px;margin:4px 0 8px 0}"
             + _ecss(' [data-testid="stBaseButton-tertiary"]', "color:#3DDC97 !important;font-size:13px;padding:0")
             + _ecss(' [data-testid="stBaseButton-tertiary"] p', "color:#3DDC97 !important;font-size:13px")
             + _ecss(' [data-testid="stBaseButton-primary"]', "width:100%;min-height:46px;border-radius:10px;border:0 "
                     "!important;background:#3DDC97 !important;color:#04150E !important;font-weight:600")
             + _ecss(' [data-testid="stBaseButton-primary"] p', "color:#04150E !important;font-weight:600")
             + _ecss(' [data-testid="stExpander"] details', "background:#0C131C !important;border-color:#243042 !important")
             + _ecss(' [data-testid="stExpander"] summary p', "color:#B9C4D2 !important;font-size:13px")
             + ".entry-foot{text-align:center;font-size:13px;color:#94A3B8;margin-top:4px}"
             ".pfoot-entry{position:relative;z-index:2;max-width:1100px;margin:38px auto 0 auto;display:grid;"
             "grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px 28px;font-size:11.5px;line-height:1.5;"
             "color:#7B8798;border-top:1px solid #1E2838;padding:16px 18px 20px 18px;"
             "font-family:Inter,'Helvetica Neue',Arial,sans-serif}"
             ".pfoot-entry h4{margin:0 0 4px 0;font-size:11.5px;font-weight:600;letter-spacing:.06em;"
             "text-transform:uppercase;color:#B9C4D2}"
             ".pfoot-entry a{color:#3DDC97;text-decoration:none}"
             ".pfoot-entry .pf-copy{grid-column:1/-1;border-top:1px solid #1E2838;padding-top:8px;font-size:11px}"
             ".entry-foot b{color:#3DDC97;font-weight:600}"
             "</style>")


_ENTRY_EKG = "M11 29 H19.5 L23 19.5 L28.5 37.5 L33 25.5 L36.5 29 H45"
# v5.45 (Besitzer): Logo-Badge mit endlos laufender EKG-Linie + sanftem Mint-Glow / Ring-Impuls (nur CSS, kein Rerun)
#   v5.47 (Besitzer): Linie kräftig grün mit Glow, darüber ein heller Schimmer, der durchläuft; Logo exakt mittig
#   v5.50 (Besitzer: zu hektisch): die nach außen laufenden Ring-Wellen (`.ering`) sind entfernt; Kreis, Puls-Linie
#   innen und der weiche Glow bleiben (Glow ohne Skalierung, nur ruhige Deckkraft)
ENTRY_LOGO_LIVE = ('<div class="elogo"><i class="eglow"></i>'
                   '<i class="eshine"></i>'
                   '<svg viewBox="0 0 56 56" width="72" height="72" fill="none" aria-hidden="true">'
                   '<circle cx="28" cy="28" r="26" stroke="#1F5F49" stroke-width="1.5"></circle>'
                   f'<path class="ekb" d="{_ENTRY_EKG}" stroke="#10E39A" stroke-width="2.8" stroke-linecap="round" '
                   'stroke-linejoin="round"></path>'
                   f'<path class="ekg" pathLength="100" d="{_ENTRY_EKG}" stroke="#D9FFF0" stroke-width="3" '
                   'stroke-linecap="round" stroke-linejoin="round"></path></svg></div>')
# v5.45: ruhige Hintergrund-Animation (60 fps CSS: nur transform / opacity bzw. Strich-Versatz, prefers-reduced-motion)
ENTRY_ANIM_CSS = (
    "<style>"
    ".entry-head{width:100%;align-items:center !important;text-align:center}"
    ".entry-head h1,.entry-head p{width:100%;text-align:center}"
    ".elogo{position:relative;width:72px;height:72px;display:grid;place-items:center;margin:0 auto}"
    ".elogo svg{position:relative;z-index:1;display:block}"
    ".elogo .ekb{filter:drop-shadow(0 0 3px rgba(16,227,154,.85)) drop-shadow(0 0 8px rgba(16,185,129,.55))}"
    ".elogo i{position:absolute;inset:0;border-radius:50%;pointer-events:none}"
    ".elogo .eglow{inset:-18px;background:radial-gradient(circle closest-side,rgba(16,227,154,.42),"
    "rgba(16,185,129,0) 72%);opacity:.6}"
    ".elogo .ekg{opacity:0}"
    # v5.48: feiner Schimmer, der um den Ring läuft; Lichtkegel im Raum; atmende Fläche unter der Linie
    ".elogo .eshine{z-index:2;background:conic-gradient(from 0deg,rgba(167,243,208,0) 0 72%,rgba(167,243,208,.95) 86%,"
    "rgba(167,243,208,0) 100%);-webkit-mask:radial-gradient(circle closest-side,transparent 88%,#000 90%,#000 96%,"
    "transparent 98%);mask:radial-gradient(circle closest-side,transparent 88%,#000 90%,#000 96%,transparent 98%);"
    "opacity:0}"
    ".entry-bg .eb-beam{position:absolute;top:-20vh;bottom:-20vh;left:-30vw;width:28vw;pointer-events:none;"
    "background:linear-gradient(90deg,rgba(16,185,129,0),rgba(16,185,129,.07),rgba(167,243,208,.10),"
    "rgba(16,185,129,.07),rgba(16,185,129,0));transform:skewX(-18deg);opacity:0}"
    ".entry-bg{overflow:hidden}"
    # v5.49 (Besitzer): Schriftzug PULSE in sauberem Mint-/Signalgrün, ein ruhiger Lichtschimmer läuft langsam durch
    "div.entry-head h1{background:linear-gradient(100deg,#0FB37E 0%,#2BDB98 34%,#CFFBEA 50%,#2BDB98 66%,#0FB37E 100%);"
    "background-size:260% 100%;background-position:50% 0;-webkit-background-clip:text;background-clip:text;"
    "color:transparent !important;-webkit-text-fill-color:transparent;filter:drop-shadow(0 0 12px rgba(16,227,154,.22))}"
    ".entry-bg .eb-orb{position:absolute;border-radius:50%;pointer-events:none;filter:blur(2px)}"
    ".entry-bg .eb-o1{width:52vw;height:52vw;left:-12vw;top:-18vw;background:radial-gradient(circle closest-side,"
    "rgba(16,185,129,.16),rgba(16,185,129,0))}"
    ".entry-bg .eb-o2{width:44vw;height:44vw;right:-10vw;bottom:-16vw;background:radial-gradient(circle closest-side,"
    "rgba(217,184,119,.10),rgba(217,184,119,0))}"
    "@media (prefers-reduced-motion:no-preference){"
    ".elogo .ekg{opacity:1;stroke-dasharray:22 78;animation:ekgrun 1.9s cubic-bezier(.45,0,.55,1) infinite}"
    ".elogo .ekb{animation:ekbeat 1.9s ease-in-out infinite}"
    ".elogo .eglow{animation:eglow 3.8s ease-in-out infinite}"
    ".entry-bg .eb-bars{animation:ebscroll 70s linear infinite}"
    ".entry-bg .eb-tick{animation:ebscroll 38s linear infinite}"
    ".entry-bg .eb-line{animation:ebfloat 14s ease-in-out infinite}"
    ".entry-bg .eb-run{stroke-dasharray:9 91;animation:ebrun 9s linear infinite}"
    ".entry-bg .eb-o1{animation:eborb 26s ease-in-out infinite}"
    ".entry-bg .eb-o2{animation:eborb 32s ease-in-out -9s infinite reverse}"
    ".elogo .eshine{opacity:1;animation:eshine 3.2s linear infinite}"
    # v5.49 (Besitzer: dezent und gleichmäßig): Lichtkegel langsamer, linear und schwächer; Fläche atmet flacher
    ".entry-bg .eb-beam{animation:ebbeam 24s linear infinite}"
    ".entry-bg .eb-area{animation:ebbreath 9s ease-in-out infinite}"
    ".entry-bg .eb-main{animation:ebglow 9s ease-in-out infinite}"
    "div.entry-head h1{animation:ewm 7s ease-in-out infinite}}"
    "@keyframes ewm{0%{background-position:110% 0}55%,100%{background-position:-10% 0}}"
    "@keyframes eshine{from{transform:rotate(0)}to{transform:rotate(360deg)}}"
    "@keyframes ebbeam{0%{transform:translateX(0) skewX(-18deg);opacity:0}20%{opacity:.6}"
    "80%{opacity:.6}100%{transform:translateX(160vw) skewX(-18deg);opacity:0}}"
    "@keyframes ebbreath{0%,100%{opacity:.12}50%{opacity:.2}}"
    "@keyframes ebglow{0%,100%{opacity:.85}50%{opacity:1}}"
    "@keyframes ekgrun{from{stroke-dashoffset:100}to{stroke-dashoffset:0}}"
    "@keyframes ekbeat{0%,100%{opacity:.82}40%{opacity:1}}"
    "@keyframes eglow{0%,100%{opacity:.45}50%{opacity:.75}}"
    "@keyframes ebscroll{from{transform:translateX(0)}to{transform:translateX(-1440px)}}"
    "@keyframes ebfloat{0%,100%{transform:translateY(0)}50%{transform:translateY(-14px)}}"
    "@keyframes ebrun{from{stroke-dashoffset:100}to{stroke-dashoffset:0}}"
    "@keyframes eborb{0%,100%{transform:translate(0,0) scale(1)}50%{transform:translate(4vw,3vw) scale(1.08)}}"
    "</style>")


def _eb_wave(i, n=48):
    """v5.47: periyodik (n noktada kendini tekrarlayan) dalga — kayan grafik dikişsiz döner."""
    t = 2 * math.pi * i / n
    return 600 - 70 * math.sin(2 * t) - 38 * math.sin(5 * t + 1.0) - 20 * math.sin(11 * t + 2.0) - 9 * math.sin(19 * t)


def _entry_bg():
    """v5.47 (Besitzer): lebendiger Hintergrund — Volumenbalken und eine Live-Kurslinie laufen endlos nach links
    weiter (zwei Kopien, dikişsiz), die große Aufwärtslinie schwebt mit Lichtpunkt, zwei weiche Licht-Orbs geben
    Tiefe. Nur CSS-Transform, keine Reruns; prefers-reduced-motion = still."""
    grid_h = "".join(f'<line x1="0" y1="{y}" x2="1440" y2="{y}"></line>' for y in (250, 370, 490, 610, 730))
    grid_v = "".join(f'<line x1="{x}" y1="0" x2="{x}" y2="900"></line>' for x in (240, 480, 720, 960, 1200))
    hs = [820, 800, 828, 788, 812, 776, 818, 796, 824, 782, 806, 830, 790, 814, 772, 810, 826, 786, 804, 822, 780, 808,
          768, 798]
    bars = "".join(f'<rect x="{k * 1440 + 24 + i * 60}" y="{y}" width="26" height="{860 - y}"></rect>'
                   for k in (0, 1) for i, y in enumerate(hs))
    pts = " ".join(f"{'M' if j == 0 else 'L'}{j * 30} {_eb_wave(j):.1f}" for j in range(97))
    return (f'<div class="entry-bg"><i class="eb-orb eb-o1"></i><i class="eb-orb eb-o2"></i><i class="eb-beam"></i>'
            f'<svg viewBox="0 0 1440 900" preserveAspectRatio="none" aria-hidden="true">'
            f'<g stroke="#3C4A5E" stroke-width="1">{grid_h}</g><g stroke="#2F3C4D" stroke-width="1">{grid_v}</g>'
            f'<g fill="#55657B" class="eb-bars">{bars}</g>'
            f'<g class="eb-tick"><path d="{pts}" fill="none" stroke="#10B981" stroke-width="1.6" opacity=".35" '
            f'stroke-linejoin="round"></path></g><g class="eb-line">'
            f'<path class="eb-area" d="{_ENTRY_PATH} L1440 900 L0 900 Z" fill="{ENTRY_ACC}" opacity="0.14"></path>'
            f'<path class="eb-main" d="{_ENTRY_PATH}" fill="none" stroke="{ENTRY_ACC}" stroke-width="3" '
            f'stroke-linejoin="round"></path>'
            f'<path class="eb-run" pathLength="100" d="{_ENTRY_PATH}" fill="none" stroke="#A7F3D0" stroke-width="4" '
            f'stroke-linecap="round" stroke-linejoin="round" opacity=".9"></path></g>'
            f'</svg></div>')


# ----------------------------------------------------------------------
# Kimlik doğrulama (v3.8): ilk açılışta e-posta + şifre belirlenir, sonra her açılışta giriş istenir.
# Şifre ve kurtarma kodu düz metin saklanmaz (PBKDF2-SHA256, tuzlu). Kayıt yeri:
#   1) sunucudaki .pulse_auth.json (uygulama içinden kurulur / sıfırlanır)
#   2) yoksa Streamlit Secrets → [pulse_auth] email, password_hash, recovery_hash (kalıcı)
# ----------------------------------------------------------------------
AUTH_FILE = os.environ.get("PULSE_AUTH_FILE") or os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                             ".pulse_auth.json")
AUTH_IDLE = 15 * 60          # bu kadar işlem yapılmazsa yeniden giriş (yeni sekme / yeni açılış zaten giriş ister)
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _pw_norm(pw):
    return unicodedata.normalize("NFC", str(pw or ""))


def _pw_hash(pw, it=240_000):
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", _pw_norm(pw).encode("utf-8"), salt, it)
    return f"pbkdf2_sha256${it}${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"


def _pw_check_raw(pw, stored):
    try:
        algo, it, salt, h = str(stored).split("$")
        if algo != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), base64.b64decode(salt), int(it))
        return hmac.compare_digest(base64.b64encode(dk).decode().encode(), h.encode())
    except Exception:
        return False


def _pw_check(pw, stored):
    """Şifre kontrolü. Aynı şifrenin farklı cihazlarda farklı kodlanması (Unicode birleşik / ayrık harfler,
    klavyenin / otomatik doldurmanın eklediği baş-son boşluk) girişi bozmasın diye bu biçimler de denenir."""
    pw = str(pw or "")
    seen = []
    for v in (pw, _pw_norm(pw), unicodedata.normalize("NFKC", pw), unicodedata.normalize("NFD", pw),
              pw.strip(), _pw_norm(pw.strip())):
        if v and v not in seen:
            seen.append(v)
            if _pw_check_raw(v, stored):
                return True
    return False


def _same(a, b):
    return hmac.compare_digest(str(a).encode("utf-8"), str(b).encode("utf-8"))


def _norm_email(e):
    return unicodedata.normalize("NFKC", str(e or "")).strip().lower()


def _rec(d, role=None):
    return {"email": _norm_email(d.get("email")), "password_hash": str(d.get("password_hash") or ""),
            "role": role or str(d.get("role") or "user"),
            "must_change": bool(d.get("must_change")), "created": str(d.get("created") or "")}


def _users_of(d, legacy_owner=True):
    """Kayıt sözlüğünden kullanıcı listesi (v2: users listesi, v1: tek kayıt → owner)."""
    if not isinstance(d, dict):
        return []
    users = [_rec(u) for u in d.get("users", [])] if "users" in d else \
        ([_rec(d, "owner")] if (legacy_owner and d.get("email")) else [])
    users = [u for u in users if u["email"] and u["password_hash"]]
    if users and not any(u["role"] == "owner" for u in users):
        users[0]["role"] = "owner"
    return users


def auth_store():
    """Kayıtlı kullanıcılar ve nerede durdukları.
      1) kalıcı depo (GitHub — [pulse_store] ayarlıysa): yeniden başlatmalardan etkilenmez
      2) sunucudaki dosya (.pulse_auth.json) — Streamlit Cloud'da yeniden başlatınca silinir
      3) Secrets ([[pulse_users]] ya da eski [pulse_auth]) — elle eklenmiş, değişiklikleri izlemez
    Hiçbiri yoksa None → ilk kurulum."""
    if bk.store_mode() == "github":
        users = _users_of(bk.kv_get("auth"))
        if users:
            return {"users": users, "where": "store"}
    try:
        with open(AUTH_FILE, encoding="utf-8") as fh:
            users = _users_of(json.load(fh))
        if users:
            return {"users": users, "where": "file"}
    except (OSError, ValueError, AttributeError):
        pass
    try:
        lst = _sec("pulse_users")
        users = []
        if lst:
            users = _users_of({"users": [dict(u) for u in lst]})
        elif _sec("pulse_auth"):
            users = _users_of(dict(_sec("pulse_auth")))
        if users:
            return {"users": users, "where": "secrets"}
    except Exception:
        pass
    return None


def auth_load():
    """Geriye uyumluluk: owner kaydı (yoksa None)."""
    stv = auth_store()
    if not stv:
        return None
    o = next((u for u in stv["users"] if u["role"] == "owner"), stv["users"][0])
    return {**o, "where": stv["where"]}


def auth_user(email):
    stv = auth_store()
    e = _norm_email(email)
    return next((u for u in (stv or {}).get("users", []) if _same(u["email"], e)), None)


def _auth_write(users):
    """Kullanıcıları kaydeder: kalıcı depo ayarlıysa oraya (hemen), ayrıca sunucudaki dosyaya."""
    where = None
    if bk.store_mode() == "github":
        where = bk.kv_put("auth", {"v": 2, "users": users}, sync=True)
    try:
        tmp = AUTH_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"v": 2, "users": users}, fh)
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        os.replace(tmp, AUTH_FILE)
    except OSError:
        if where is None:
            raise
    return where or "file"


def auth_upsert(email, pw, role=None, old_email=None, must_change=False):
    """Kullanıcı ekler / günceller; kaydı döndürür."""
    stv = auth_store() or {"users": []}
    users = [dict(u) for u in stv["users"]]
    key = _norm_email(old_email or email)
    cur = next((u for u in users if u["email"] == key), None)
    rec = {"email": _norm_email(email), "password_hash": _pw_hash(pw),
           "role": role or (cur or {}).get("role") or ("owner" if not users else "user"),
           "must_change": bool(must_change), "created": (cur or {}).get("created") or
           pd.Timestamp.now(tz="UTC").isoformat()}
    users = [u for u in users if u["email"] not in (key, rec["email"])]
    users.append(rec)
    users.sort(key=lambda u: (u["role"] != "owner", u["created"]))
    _auth_write(users)
    if cur and key != rec["email"]:              # e-posta değişti → ayarlar yeni adrese taşınır
        prof = bk.profile_get(key)
        if prof:
            bk.profile_put(rec["email"], prof)
            bk.profile_remove(key)
    return rec


def auth_remove(email):
    stv = auth_store() or {"users": []}
    users = [u for u in stv["users"] if u["email"] != _norm_email(email) or u["role"] == "owner"]
    _auth_write(users)
    bk.profile_remove(email)


def auth_save(email, pw):
    """İlk kurulum: owner hesabı."""
    return auth_upsert(email, pw, role="owner")


def owner_key():
    """Uygulama sahibinin anahtarı (Streamlit Secrets'ta, yalnızca sahibi görür):
    [pulse_admin] key = "…"  ya da  PULSE_ADMIN_KEY = "…"."""
    k = (_sec("pulse_admin") or {}).get("key") if isinstance(_sec("pulse_admin"), dict) else None
    k = k or _sec("PULSE_ADMIN_KEY") or os.environ.get("PULSE_ADMIN_KEY")
    return str(k) if k and len(str(k)) >= 8 else None


def _temp_password():
    return "".join(secrets.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(12))


def secrets_snippet(rec=None):
    """Tüm kullanıcılar için Secrets bloğu (yalnızca karmalar) — kalıcı depo kurulmadıysa yedek yol."""
    stv = auth_store() or {"users": [rec] if rec else []}
    out = []
    for u in stv["users"]:
        out.append(f'[[pulse_users]]\nemail = "{u["email"]}"\nrole = "{u["role"]}"\n'
                   f'password_hash = "{u["password_hash"]}"\n'
                   + ('must_change = true\n' if u.get("must_change") else ""))
    return "\n".join(out)


@st.cache_resource(show_spinner=False)
def _auth_guard():
    """Tüm oturumlar için ortak deneme sayacı (kaba kuvvet denemelerini yavaşlatır)."""
    return {"fails": []}


def _auth_locked():
    g = _auth_guard()
    now = time.time()
    g["fails"] = [t for t in g["fails"] if now - t < 900]
    n = len(g["fails"])
    if n < 8:
        return 0
    wait = min(900, 30 * 2 ** (n - 8)) - (now - g["fails"][-1])
    return int(max(0, wait))


def _auth_fail():
    _auth_guard()["fails"].append(time.time())


def _client_tag():
    """Oturumu tarayıcıya bağlamak için kaba bir iz (User-Agent özeti): bağlantıyı başka cihaza
    kopyalayan biri girişsiz açamasın."""
    try:
        ua = (st.context.headers or {}).get("User-Agent") or ""
    except Exception:
        ua = ""
    return hashlib.sha256(ua.encode("utf-8")).hexdigest()[:16] if ua else ""


def auth_valid():
    a = ss.get("auth")
    if not isinstance(a, dict) or not a.get("user"):
        return False
    if time.time() - float(a.get("last") or 0) > AUTH_IDLE:
        ss.auth = None
        return False
    tag = _client_tag()
    if a.get("tag") and tag and a["tag"] != tag:
        ss.auth = None
        return False
    stv = auth_store()
    u = auth_user(a["user"]) if stv else None
    if stv and (u is None or u.get("must_change")):      # silindi ya da şifresi sıfırlandı
        ss.auth = None
        return False
    if u:
        a["role"] = u["role"]
    return True


def is_owner():
    return (ss.get("auth") or {}).get("role") == "owner"


def _sign_in(email):
    u = auth_user(email) or {}
    ss.auth = {"user": _norm_email(email), "at": pd.Timestamp.now(tz=md.TZ).strftime("%Y-%m-%d %H:%M"),
               "last": time.time(), "tag": _client_tag(), "role": u.get("role", "user")}
    ss["_boot"] = True            # ilk yüklemede açılış ekranı
    ss["_cred_store"] = True      # tarayıcı şifre yöneticisine kaydetmeyi önersin
    try:
        stv = auth_store()
        if stv and stv["where"] != "store" and bk.store_mode() == "github" and bk.store_status()["ok"] \
                and bk.kv_get("auth") is None:
            _auth_write(stv["users"])           # kalıcı depo yeni kuruldu → mevcut girişler oraya taşınır
        _profile_load(ss.auth["user"])
    except Exception:
        pass


# Tarayıcının otomatik doldurduğu değerler, kullanıcı "Sign in"e basana kadar sayfaya verilmez (güvenlik).
# Düğmeye basıldığı anda değerleri Streamlit'e iletir; giriş yine yalnızca düğmeyle olur.
_AUTOFILL_JS = """<script>
(function(){
  var P = window.parent, D = P.document;
  if (!P.__pulseAuthHooks) {
    P.__pulseAuthHooks = true;
    var setter = Object.getOwnPropertyDescriptor(P.HTMLInputElement.prototype, 'value').set;
    var sync = function(){
      var user = null, pass = null;
      D.querySelectorAll('input[autocomplete="username"], input[type="password"]').forEach(function(i){
        var v = i.value; if (!v) return;
        setter.call(i, v);
        i.dispatchEvent(new P.Event('input', {bubbles: true}));
        if (i.type === 'password') { if (!pass) pass = v; } else { user = v; }
      });
      if (user && pass) P.__pulsePending = {id: user, pw: pass, t: Date.now()};
    };
    D.addEventListener('pointerdown', function(e){
      if (e.target && e.target.closest && e.target.closest('[data-testid="stFormSubmitButton"]')) sync();
    }, true);
    D.addEventListener('keydown', function(e){
      if (e.key === 'Enter' && e.target && e.target.tagName === 'INPUT') sync();
    }, true);
  }
})();
</script>"""
# Başarılı girişten sonra: Chrome / Edge'de şifre yöneticisine kaydetmeyi öner (kullanıcı onaylar)
_CRED_STORE_JS = """<script>
(function(){
  var P = window.parent, c = P.__pulsePending;
  P.__pulsePending = null;
  if (!c || Date.now() - c.t > 600000) return;
  try {
    if (P.PasswordCredential && P.navigator.credentials && P.navigator.credentials.store) {
      P.navigator.credentials.store(new P.PasswordCredential({id: c.id, password: c.pw, name: 'Pulse'}));
    }
  } catch (e) {}
})();
</script>"""


def _auth_header(title, sub):
    st.markdown(ENTRY_ANIM_CSS + '<div class="entry-mark"></div><div class="entry-head">'
                + ENTRY_LOGO_LIVE +
                f'<div style="display:flex;flex-direction:column;align-items:center;gap:8px;text-align:center">'
                f'<h1>{esc(title)}</h1><p>{esc(sub)}</p></div></div>', unsafe_allow_html=True)


def _auth_msg(kind, text):
    c = {"err": "#F87171", "ok": "#3DDC97", "info": "#94A3B8"}[kind]
    st.markdown(f'<div class="entry-msg" style="color:{c};border-color:{c}55">{esc(text)}</div>',
                unsafe_allow_html=True)


def _set_mode(m):
    ss["auth_mode"] = m
    ss.pop("_auth_err", None)
    if m != "reset":
        ss.pop("_rst_email", None)


def _btn_link():
    return {"type": "tertiary"} if "tertiary" in str(inspect.signature(st.button)) else {}


def _mask_email(e):
    name, _, dom = str(e).partition("@")
    return (name[:2] + "•" * max(1, len(name) - 2)) + "@" + dom


def _send_code(email):
    """Sıfırlama kodunu e-postayla yollar. Döner: hata metni ya da None."""
    code, why = bk.otp_issue(email)
    if code is None:
        return f"A code was just sent — you can request a new one in {why.split(':')[-1]} s."
    ok, err = bk.send_mail(
        email, f"Pulse — your code: {code}",
        f"Your Pulse code is {code}\n\nEnter it on the sign-in page to choose a new password. The code is valid "
        f"for 15 minutes and works once.\n\nIf you did not ask for it, you can ignore this email — your password "
        f"stays as it is.",
        f'<div style="font-family:Arial,sans-serif;font-size:15px;color:#111">Your Pulse code is'
        f'<div style="font-size:30px;font-weight:700;letter-spacing:6px;margin:14px 0">{code}</div>'
        f'Enter it on the sign-in page to choose a new password. The code is valid for 15 minutes and works '
        f'once.<br><br><span style="color:#666">If you did not ask for it, you can ignore this email — your '
        f'password stays as it is.</span></div>')
    if not ok:
        bk.otp_cancel(email)
        return err
    return None


def _where_hint(stv):
    """Giriş başarısız olduğunda: kayıtların nereden geldiği (yeniden başlatma sonrası eski kayıtlar)."""
    w = (stv or {}).get("where")
    if w == "secrets":
        return (" Logins were restored from the app's Secrets after a restart, so passwords changed later are "
                "not known any more — use “Forgot password?” to choose a new one.")
    if w == "file":
        return " If you are sure it is right, use “Forgot password?” to choose a new one."
    return " Use “Forgot password?” to choose a new one."


def render_auth():
    """Giriş kapısı: ilk kurulum · giriş · şifre değiştirme (geçici şifreden sonra) · e-posta koduyla sıfırlama."""
    st.markdown(ENTRY_CSS, unsafe_allow_html=True)
    st.markdown(_entry_bg(), unsafe_allow_html=True)
    stv = auth_store()
    mode = ss.get("auth_mode") or ("login" if stv else "setup")
    if stv and mode == "setup":
        mode = "login"
    if not stv and mode in ("login", "reset", "change"):
        mode = "setup"
    err = ss.pop("_auth_err", None)
    ok_ = ss.pop("_auth_ok", None)
    if not stv and bk.store_mode() == "github" and not bk.kv_loaded("auth"):
        # Kalıcı depo okunamadı: "ilk kurulum" ekranı açılırsa mevcut girişlerin üzerine yazılabilir → beklet
        _, mid, _ = st.columns([1, 1.05, 1])
        with mid:
            _auth_header("Pulse", "The login storage is not reachable right now")
            _auth_msg("err", (bk.store_status()["err"] or "GitHub did not answer") + ". Existing logins are safe; "
                      "please try again in a minute.")
            st.button("Try again", key="auth_retry", type="primary", **_wkw(st.button))
        st.markdown(imprint_html(entry=True), unsafe_allow_html=True)
        return
    _, mid, _ = st.columns([1, 1.05, 1])
    with mid:
        try:
            card = st.container(key="entry_card")
        except TypeError:          # eski Streamlit: key yok → :has() seçicisi devreye girer
            card = st.container()
        with card:
            if mode == "setup":
                _auth_header("Pulse", "First start — choose the email and password you will sign in with")
                if err:
                    _auth_msg("err", err)
                with st.form("entry_setup", border=False):
                    em = st.text_input("Email", placeholder="you@example.com", key="setup_email",
                                       autocomplete="username")
                    p1 = st.text_input("Password", type="password", placeholder="At least 8 characters",
                                       key="setup_pw", autocomplete="new-password")
                    p2 = st.text_input("Repeat password", type="password", placeholder="Same password again",
                                       key="setup_pw2", autocomplete="new-password")
                    go_ = st.form_submit_button("Create login", type="primary", **_wkw(st.form_submit_button))
                st.markdown('<div class="entry-foot">This is done once and makes you the <b>owner</b>: you can '
                            'later add friends and reset their logins. Use a real email address — if you forget '
                            'the password, the reset code is sent there.</div>', unsafe_allow_html=True)
                if go_:
                    e = _norm_email(em)
                    if not _EMAIL_RE.match(e):
                        ss["_auth_err"] = "Please enter a valid email address."
                    elif len(p1 or "") < 8:
                        ss["_auth_err"] = "The password needs at least 8 characters."
                    elif p1 != p2:
                        ss["_auth_err"] = "The two passwords do not match."
                    elif auth_store():
                        ss["_auth_err"] = "A login was created a moment ago — please sign in."
                        ss["auth_mode"] = "login"
                    else:
                        try:
                            auth_save(e, p1)
                        except OSError:
                            ss["_auth_err"] = "The login could not be saved on the server (write access denied)."
                        else:
                            ss["auth_mode"] = None
                            _sign_in(e)
                    st.rerun()
            elif mode == "change":
                who = ss.get("_chg_user") or ""
                _auth_header("New password", f"{who} — choose your own password")
                if err:
                    _auth_msg("err", err)
                with st.form("entry_change", border=False):
                    st.text_input("Email", value=who, key="chg_email", autocomplete="username", disabled=True)
                    p1 = st.text_input("New password", type="password", placeholder="At least 8 characters",
                                       key="chg_pw", autocomplete="new-password")
                    p2 = st.text_input("Repeat new password", type="password", key="chg_pw2",
                                       autocomplete="new-password")
                    go_ = st.form_submit_button("Save new password", type="primary", **_wkw(st.form_submit_button))
                st.button("← Back to sign in", key="chg_back", on_click=_set_mode, args=("login",), **_btn_link())
                if go_:
                    u = auth_user(who)
                    if not u or not ss.get("_chg_ok"):
                        ss["_auth_err"] = "Please sign in with the temporary password again."
                        ss["auth_mode"] = "login"
                    elif len(p1 or "") < 8:
                        ss["_auth_err"] = "The new password needs at least 8 characters."
                    elif p1 != p2:
                        ss["_auth_err"] = "The two passwords do not match."
                    else:
                        auth_upsert(who, p1, old_email=who, must_change=False)
                        ss.pop("_chg_ok", None)
                        ss["auth_mode"] = None
                        _sign_in(who)
                    st.rerun()
            elif mode == "reset":
                _render_reset(stv, err, ok_)
            else:
                _auth_header("Pulse", "Sign in to open your dashboard")
                if ok_:
                    _auth_msg("ok", ok_)
                if err:
                    _auth_msg("err", err)
                wait = _auth_locked()
                with st.form("entry_login", border=False):
                    em = st.text_input("Email", placeholder="you@example.com", key="login_email",
                                       autocomplete="username")
                    pw = st.text_input("Password", type="password", placeholder="Enter your password",
                                       key="login_pw", autocomplete="current-password")
                    go_ = st.form_submit_button("Sign in", type="primary", **_wkw(st.form_submit_button))
                st.button("Forgot password?", key="login_forgot", on_click=_set_mode, args=("reset",),
                          **_btn_link())
                if go_:
                    e = _norm_email(em)
                    u = auth_user(e)
                    if wait:
                        ss["_auth_err"] = f"Too many attempts — try again in {wait} s."
                    elif not e or not pw:
                        ss["_auth_err"] = "Please enter your email and your password."
                    elif u and _pw_check(pw, u["password_hash"]):
                        if u.get("must_change"):
                            ss["_chg_user"], ss["_chg_ok"] = u["email"], True
                            ss["auth_mode"] = "change"
                        else:
                            ss["auth_mode"] = None
                            _sign_in(u["email"])
                    elif u is None:
                        _auth_fail()
                        ss["_auth_err"] = (f"There is no login for {e} on this app. Check the address for typos, "
                                           f"or ask the owner to add you.")
                    else:
                        _auth_fail()
                        ss["_auth_err"] = f"The password for {e} is not correct." + _where_hint(stv)
                    st.rerun()
    st.markdown(imprint_html(entry=True), unsafe_allow_html=True)
    components.html(_AUTOFILL_JS, height=0)


def _render_reset(stv, err, ok_):
    """Şifre sıfırlama: e-postaya 6 haneli kod → kod + yeni şifre. Owner ayrıca owner anahtarını kullanabilir."""
    target = ss.get("_rst_email")
    okey = owner_key()
    if not target:
        _auth_header("Reset password", "We send a 6-digit code to your email address")
        if err:
            _auth_msg("err", err)
        if not bk.mail_ready():
            _auth_msg("info", "Sending emails is not set up for this app yet. The owner can switch it on in the "
                              "app's Secrets ([pulse_mail]); until then the owner resets passwords in "
                              "Account → Users.")
        with st.form("entry_reset", border=False):
            em = st.text_input("Email", placeholder="you@example.com", key="reset_email", autocomplete="username")
            go_ = st.form_submit_button("Send code", type="primary", **_wkw(st.form_submit_button))
        st.button("← Back to sign in", key="reset_back", on_click=_set_mode, args=("login",), **_btn_link())
        if go_:
            e = _norm_email(em)
            wait = _auth_locked()
            if wait:
                ss["_auth_err"] = f"Too many attempts — try again in {wait} s."
            elif not _EMAIL_RE.match(e):
                ss["_auth_err"] = "Please enter the email address of your login."
            elif not auth_user(e):
                _auth_fail()
                ss["_auth_err"] = f"There is no login for {e} on this app."
            elif not bk.mail_ready():
                ss["_auth_err"] = ("Emails cannot be sent yet — ask the owner to reset your password in "
                                   "Account → Users.")
            else:
                bad = _send_code(e)
                if bad:
                    ss["_auth_err"] = bad
                else:
                    ss["_rst_email"] = e
                    ss["_auth_ok"] = f"Code sent to {_mask_email(e)}. It can take a minute — check spam too."
            st.rerun()
        if okey:
            with st.expander("Owner: reset the owner login with the owner key"):
                with st.form("entry_reset_owner", border=False):
                    ok_key = st.text_input("Owner key (from the app's Secrets)", key="reset_okey", autocomplete="off")
                    oe = st.text_input("New owner email", placeholder="you@example.com", key="reset_oemail",
                                       autocomplete="username")
                    o1 = st.text_input("New password", type="password", placeholder="At least 8 characters",
                                       key="reset_opw", autocomplete="new-password")
                    o2 = st.text_input("Repeat new password", type="password", key="reset_opw2",
                                       autocomplete="new-password")
                    og = st.form_submit_button("Reset owner login", **_wkw(st.form_submit_button))
                if og:
                    e = _norm_email(oe)
                    owner = next((u for u in stv["users"] if u["role"] == "owner"), None)
                    wait = _auth_locked()
                    if wait:
                        ss["_auth_err"] = f"Too many attempts — try again in {wait} s."
                    elif not _same(str(ok_key or "").strip(), okey):
                        _auth_fail()
                        ss["_auth_err"] = "This owner key is not correct."
                    elif not _EMAIL_RE.match(e):
                        ss["_auth_err"] = "Please enter a valid email address."
                    elif len(o1 or "") < 8:
                        ss["_auth_err"] = "The new password needs at least 8 characters."
                    elif o1 != o2:
                        ss["_auth_err"] = "The two passwords do not match."
                    elif owner and e != owner["email"] and auth_user(e):
                        ss["_auth_err"] = "Another account already uses this email."
                    else:
                        try:
                            auth_upsert(e, o1, role="owner", old_email=owner["email"] if owner else None)
                        except OSError:
                            ss["_auth_err"] = "The new login could not be saved on the server."
                        else:
                            ss["auth_mode"] = "login"
                            ss["_auth_ok"] = "Owner login updated — sign in with the new email and password."
                    st.rerun()
        return
    _auth_header("Enter the code", f"Sent to {_mask_email(target)} · valid for 15 minutes")
    if ok_:
        _auth_msg("ok", ok_)
    if err:
        _auth_msg("err", err)
    with st.form("entry_reset2", border=False):
        st.text_input("Email", value=target, key="reset_email_ro", autocomplete="username", disabled=True)
        rc = st.text_input("Code from the email", placeholder="6 digits", key="reset_code", max_chars=12,
                           autocomplete="one-time-code")
        p1 = st.text_input("New password", type="password", placeholder="At least 8 characters",
                           key="reset_pw", autocomplete="new-password")
        p2 = st.text_input("Repeat new password", type="password", key="reset_pw2", autocomplete="new-password")
        go_ = st.form_submit_button("Save new password", type="primary", **_wkw(st.form_submit_button))
    again = st.button("Send a new code", key="reset_again", **_btn_link())
    st.button("← Back to sign in", key="reset_back2", on_click=_set_mode, args=("login",), **_btn_link())
    if again:
        bad = _send_code(target)
        if bad:
            ss["_auth_err"] = bad
        else:
            ss["_auth_ok"] = f"New code sent to {_mask_email(target)}."
        st.rerun()
    if go_:
        wait = _auth_locked()
        if wait:
            ss["_auth_err"] = f"Too many attempts — try again in {wait} s."
        elif len(p1 or "") < 8:
            ss["_auth_err"] = "The new password needs at least 8 characters."
        elif p1 != p2:
            ss["_auth_err"] = "The two passwords do not match."
        elif not auth_user(target):
            ss["_auth_err"] = "This login does not exist any more."
            _set_mode("login")
        else:
            res = bk.otp_check(target, rc)
            if res == "ok":
                try:
                    auth_upsert(target, p1, old_email=target, must_change=False)
                except OSError:
                    ss["_auth_err"] = "The new password could not be saved on the server."
                else:
                    for k in ("reset_code", "reset_pw", "reset_pw2", "_rst_email"):
                        ss.pop(k, None)
                    ss["auth_mode"] = "login"
                    ss["_auth_ok"] = "Password updated — sign in with your new password."
            elif res == "bad":
                _auth_fail()
                ss["_auth_err"] = "This code is not correct. Check the newest email from Pulse."
            else:
                ss.pop("_rst_email", None)
                ss["_auth_err"] = ("The code has expired or was entered wrongly too often — request a new one."
                                   if res == "expired" else "Too many wrong codes — request a new one.")
        st.rerun()


def _mail_temp_pw(email, tmp, new):
    """Geçici şifreyi (e-posta ayarlıysa) kullanıcıya yollar. Döner: gönderildi mi."""
    if not bk.mail_ready():
        return False
    url = bk.CFG.get("app_url") or ""
    ok, _ = bk.send_mail(
        email, "Pulse — your login" if new else "Pulse — your password was reset",
        (f"You were added to Pulse.\n\n" if new else "Your Pulse password was reset by the owner.\n\n")
        + f"Email: {email}\nTemporary password: {tmp}\n\n"
        + (f"Sign in here: {url}\n" if url else "")
        + "At the first sign-in you choose your own password.")
    return ok


def users_admin():
    """Owner: kullanıcı ekle, şifre sıfırla (geçici şifre), kaldır."""
    stv = auth_store() or {"users": [], "where": "file"}
    users = stv["users"]
    H('<div style="font-size:12px;font-weight:700;margin:14px 0 4px 0">Users <span class="muted" '
      'style="font-weight:500">· owner only</span></div>')
    rows = "".join(f'<div class="stat-row"><span class="lbl">{esc(u["email"])}</span><span class="muted small">'
                   f'{"owner" if u["role"] == "owner" else "user"}{" · must set new password" if u.get("must_change") else ""}'
                   f'</span></div>' for u in users)
    H(rows)
    res = ss.pop("_adm_result", None)
    if res:
        H(f'<div class="gtext" style="margin-top:6px">{res}</div>')
    others = [u["email"] for u in users if u["role"] != "owner"]
    if others:
        pick = st.selectbox("Account", others, key="adm_pick")
        # popover zaten sütun içinde: ikinci sütun seviyesi açılmaz, düğmeler alt alta
        if button("Reset password", key="adm_reset", help="Creates a temporary password; they choose a new "
                                                           "one at the next sign-in."):
            tmp = _temp_password()
            auth_upsert(pick, tmp, old_email=pick, must_change=True)
            sent = _mail_temp_pw(pick, tmp, new=False)
            ss["_adm_result"] = (f'Temporary password for <b>{esc(pick)}</b>: <span class="mono" '
                                 f'style="font-size:14px">{tmp}</span><br><span class="muted small">'
                                 f'{"Sent to them by email. " if sent else "Give it to them. "}At the next sign-in '
                                 f'they must choose a new password. Shown only now.</span>')
            st.rerun()
        if button("Remove user", key="adm_remove"):
            auth_remove(pick)
            ss["_adm_result"] = f'Removed <b>{esc(pick)}</b>.'
            st.rerun()
    with st.form("adm_add", border=False):
        ne = st.text_input("Add a user (email)", placeholder="friend@example.com", key="adm_new")
        add = st.form_submit_button("Add user", **_wkw(st.form_submit_button))
    if add:
        e = _norm_email(ne)
        if not _EMAIL_RE.match(e):
            ss["_adm_result"] = "Please enter a valid email address."
        elif auth_user(e):
            ss["_adm_result"] = f"{esc(e)} already has a login — use Reset password."
        else:
            tmp = _temp_password()
            auth_upsert(e, tmp, role="user", must_change=True)
            sent = _mail_temp_pw(e, tmp, new=True)
            ss["_adm_result"] = (f'Added <b>{esc(e)}</b>. Temporary password: <span class="mono" style="font-size:14px">'
                                 f'{tmp}</span><br><span class="muted small">'
                                 f'{"Sent to them by email. " if sent else ""}They choose their own password at the '
                                 f'first sign-in. Shown only now.</span>')
        st.rerun()
    setup_status()


def setup_status():
    """Owner: kalıcı depo ve e-posta kurulumu (durum + adım adım)."""
    stt = bk.store_status()
    stv = auth_store() or {}
    H('<div style="font-size:12px;font-weight:700;margin:14px 0 4px 0">Storage &amp; email <span class="muted" '
      'style="font-weight:500">· owner only</span></div>')
    if stt["mode"] == "github" and stt["ok"]:
        H(f'<div class="muted small"><span style="color:{UP}">●</span> Logins, watchlists, alerts and settings are '
          f'stored permanently in <span class="mono">{esc(stt["repo"])}</span> — they survive restarts.</div>')
    elif stt["mode"] == "github":
        H(f'<div class="small" style="color:{WARN}">● Permanent storage is configured but not working: '
          f'{esc(stt["err"])}. Until this is fixed, changes are kept only until the next restart.</div>')
    else:
        H(f'<div class="small" style="color:{WARN}">● Logins and settings are kept on this server only. Streamlit '
          f'Cloud clears them whenever the app restarts or goes to sleep — after that a password can suddenly '
          f'be “wrong” or the first-start screen returns. Set up permanent storage once:</div>')
        with st.expander("Set up permanent storage (5 minutes)"):
            H('<div class="muted small">1. On GitHub create a new <b>private</b> repository, e.g. '
              '<span class="mono">pulse-data</span>, and tick “Add a README”.<br>'
              '2. GitHub → Settings → Developer settings → Personal access tokens → <b>Fine-grained tokens</b> → '
              'Generate new token. Repository access: <b>Only select repositories</b> → pulse-data. Permissions → '
              'Repository permissions → <b>Contents: Read and write</b>. Copy the token.<br>'
              '3. Streamlit → your app → Settings → <b>Secrets</b>, add the lines below, save. The app restarts '
              'and from then on keeps everything.</div>')
            st.code('[pulse_store]\nrepo = "YOUR-GITHUB-NAME/pulse-data"\ntoken = "github_pat_…"', language="toml")
            if stv.get("users"):
                H('<div class="muted small">Without GitHub you can instead paste the current logins into Secrets '
                  '(hashes only). This is a snapshot: passwords changed later are lost at the next restart.</div>')
                st.code(secrets_snippet(), language="toml")
    if bk.mail_ready():
        H(f'<div class="muted small" style="margin-top:6px"><span style="color:{UP}">●</span> Email is set up '
          f'(sender <span class="mono">{esc(bk.CFG["mail"].get("user", ""))}</span>): “Forgot password?” sends a '
          f'code, and notifications can go out by email.</div>')
    else:
        H(f'<div class="small" style="color:{WARN};margin-top:6px">● Email is not set up, so “Forgot password?” '
          f'cannot send codes yet.</div>')
        with st.expander("Set up email with Gmail (3 minutes)"):
            H('<div class="muted small">1. In the Google account that should send the emails switch on '
              '<b>2-Step Verification</b> (myaccount.google.com → Security).<br>'
              '2. Open <span class="mono">myaccount.google.com/apppasswords</span>, create an app password named '
              '“Pulse” and copy the 16 letters.<br>'
              '3. Streamlit → Settings → <b>Secrets</b>, add:</div>')
            st.code('[pulse_mail]\nuser = "your.address@gmail.com"\napp_password = "abcd efgh ijkl mnop"',
                    language="toml")
    H(f'<div class="muted small" style="margin-top:6px">Logins currently come from: '
      f'{ {"store": "permanent storage", "file": "this server (temporary)", "secrets": "the Secrets snapshot"}.get(stv.get("where"), "—")} · '
      f'owner key {"set" if owner_key() else "not set"}.</div>')


IMPRINT_EMAILS = ("jan.erik.goebecke@gowu.de", "ardakyoroglu@gmail.com")


IMPRINT_PHONES = ("+49 1520 4456427", "+49 163 1389283")      # v5.64 (Besitzer)


def imprint_html(entry=False):
    """Impressum (§ 5 DDG) + Haftungsausschluss + Datenschutz-Kurzinfo. Name und Anschrift kommen aus
    Secrets → [pulse_imprint] (name, address, phone, responsible); die Kontakt-E-Mails stehen immer da."""
    imp = _sec("pulse_imprint") or {}
    imp = imp if isinstance(imp, dict) else {}
    mails = [m for m in (imp.get("emails") or IMPRINT_EMAILS) if m]
    ml = " · ".join(f'<a href="mailto:{esc(m)}">{esc(m)}</a>' for m in mails)
    who = ""
    if imp.get("name"):
        who += f'<b style="color:#C4CAD4">{esc(str(imp["name"]))}</b><br>'
    if imp.get("address"):
        who += "<br>".join(esc(x.strip()) for x in str(imp["address"]).replace("\n", ",").split(",") if x.strip()) + "<br>"
    # v5.64 (Besitzer): beide Telefonnummern fest im Impressum; eine Nummer aus den Secrets kommt dazu, falls neu
    phones = list(IMPRINT_PHONES)
    for p_ in ([imp.get("phone")] if imp.get("phone") else []) + list(imp.get("phones") or []):
        p_ = str(p_).strip()
        if p_ and p_.replace(" ", "") not in [x.replace(" ", "") for x in phones]:
            phones.append(p_)
    if phones:
        who += "Phone: " + " · ".join(
            f'<a href="tel:{esc(p_.replace(" ", ""))}">{esc(p_)}</a>' for p_ in phones) + "<br>"
    resp = imp.get("responsible") or imp.get("name")
    year = pd.Timestamp.now(tz=md.TZ).year
    # v5.47 (Besitzer): Footer komplett auf Englisch; Kontaktangaben und Rechtsgrundlagen (§ 5 DDG, § 18 MStV) bleiben
    return (f'<div class="pfoot{" pfoot-entry" if entry else ""}">'
            f'<div><h4>Imprint</h4>Information pursuant to § 5 DDG (German Digital Services Act)<br>'
            f'Pulse — Market &amp; Swing Intelligence<br>{who}'
            f'Contact: {ml}'
            + (f'<br>Responsible for content (§ 18 (2) MStV): {esc(str(resp))}' if resp else "")
            + '</div>'
            '<div><h4>Disclaimer</h4>Pulse is an information and analysis tool. Its content is '
            '<b style="color:#C4CAD4">not investment advice</b>, not a recommendation and not an offer or '
            'solicitation to buy or sell any financial instrument. Prices, metrics, estimates and signals come from '
            'third parties and from our own models; they may be delayed, incomplete or wrong. No guarantee is '
            'given for accuracy, completeness or timeliness. Trading securities involves risk up to the total loss '
            'of the capital invested; every user makes their own decisions at their own responsibility. The '
            'operators of linked third-party sites are solely responsible for their content.</div>'
            '<div><h4>Data &amp; Privacy</h4>Data sources: Yahoo Finance, Nasdaq, SEC EDGAR, ForexFactory, '
            'TradingView, CNN; optionally Unusual Whales. Trademarks and logos belong to their respective owners. '
            'We store only your sign-in e-mail, a password hash and your own settings (watchlist, alerts, '
            'notifications). There are no advertising or tracking cookies. Notifications are sent only at your '
            'request via ntfy or e-mail. For access to or deletion of your data, e-mail one of the addresses '
            'above.</div>'
            f'<div class="pf-copy">© {year} Pulse · All information without guarantee.</div></div>')


def render_footer():
    H(imprint_html())
    if is_owner() and not (_sec("pulse_imprint") or {}).get("address"):
        H('<div class="muted" style="font-size:11px;margin-top:4px">Owner note (only you see this): a German '
          'Impressum is only complete with the full name and a postal address of the person responsible. Add them '
          'in Streamlit → Settings → Secrets as <span class="mono">[pulse_imprint]</span> with '
          '<span class="mono">name = "…"</span>, <span class="mono">address = "Street 1, 12345 City"</span> and '
          'optionally <span class="mono">phone</span> — they then appear here automatically.</div>')


LOADING_HTML = """<div class="p-load-wrap"><style>
@keyframes pulse-ring{0%{transform:scale(.92);opacity:.5}75%{transform:scale(1.4);opacity:0}100%{transform:scale(1.4);opacity:0}}
@keyframes pulse-trace{0%{stroke-dashoffset:120}55%{stroke-dashoffset:0}100%{stroke-dashoffset:-120}}
@keyframes bar-slide{0%{transform:translateX(-100%)}100%{transform:translateX(100%)}}
.p-load{position:fixed;inset:0;z-index:1000000;background:#0A0E14;display:flex;flex-direction:column;align-items:center;
 justify-content:center;gap:44px;font-family:Inter,'Helvetica Neue',Arial,sans-serif}
.p-load .ring{position:absolute;inset:0;border-radius:999px;border:1px solid #3DDC97;animation:pulse-ring 2.4s ease-out infinite}
.p-load .trace{stroke-dasharray:120;animation:pulse-trace 2.4s linear infinite}
.p-load .bar{width:55%;height:100%;border-radius:999px;background:#3DDC97;animation:bar-slide 1.8s cubic-bezier(.4,0,.2,1) infinite}
.p-load h1{margin:0;padding:0;font-family:'Space Grotesk',Inter,sans-serif;font-weight:700;font-size:44px;line-height:1;
 letter-spacing:.24em;text-transform:uppercase;color:#E6EAF0}
</style>
<div class="p-load"><div style="display:flex;flex-direction:column;align-items:center;gap:28px">
<div style="position:relative;width:120px;height:120px;display:flex;align-items:center;justify-content:center">
<span class="ring"></span>
<svg viewBox="0 0 56 56" width="120" height="120" fill="none" aria-hidden="true">
<circle cx="28" cy="28" r="26" stroke="#243042" stroke-width="1.5"></circle>
<path d="M11 29 H19.5 L23 19.5 L28.5 37.5 L33 25.5 L36.5 29 H45" stroke="#243042" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"></path>
<path class="trace" d="M11 29 H19.5 L23 19.5 L28.5 37.5 L33 25.5 L36.5 29 H45" stroke="#3DDC97" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"></path>
</svg></div>
<div style="display:flex;flex-direction:column;align-items:center;gap:12px"><h1>Pulse</h1>
<p style="margin:0;font-size:13px;letter-spacing:.2em;text-transform:uppercase;color:#94A3B8">Market &amp; Swing Intelligence</p></div></div>
<div style="display:flex;flex-direction:column;align-items:center;gap:18px;width:min(260px,100%)">
<div style="width:100%;height:3px;border-radius:999px;background:#1B2431;overflow:hidden"><div class="bar"></div></div>
<p style="margin:0;font-size:13px;color:#94A3B8">Loading market data...</p></div></div></div>"""


# ======================================================================
# v5.12 — Dauerhaft speichern: Server (+ GitHub-Datenspeicher) und Browser-Sicherung
# ======================================================================
#   Quelle ist immer der Server: dort laufen die Bots, dort liegen Demo-Konten und Einstellungen (mit [pulse_store]
#   zusätzlich im GitHub-Datenspeicher — übersteht jeden Neustart). Zusätzlich bekommt dieser Browser nach jeder
#   Änderung eine Kopie (localStorage). Reihenfolge: erst lesen und prüfen, dann schreiben.
def _vault_ns(email):
    return "pulse:v1:" + hashlib.sha256(str(email or "").lower().encode("utf-8")).hexdigest()[:16]


def _vault_when(ts):
    try:
        t_ = pd.Timestamp(float(ts), unit="s", tz="UTC").tz_convert(md.TZ)
        return t_.strftime("%H:%M") if t_.date() == pd.Timestamp.now(tz=md.TZ).date() else t_.strftime("%d.%m.%y %H:%M")
    except Exception:
        return "—"


def _vault_sum_txt(sm):
    sm = sm or {}
    return (f'{int(sm.get("accounts") or 0)} demo account(s), {int(sm.get("bots") or 0)} bot(s), '
            f'{int(sm.get("positions") or 0)} open position(s), {int(sm.get("trades") or 0)} trade(s)')


def _vault_check(me, val):
    """Erste Antwort des Browsers auswerten. Döner: True → Kopie zurückgeholt (neu zeichnen)."""
    have = val.get("have")
    blob = None
    if isinstance(have, str) and have:
        try:
            blob = json.loads(have)
        except ValueError:
            blob = None
    verdict = "none"
    if isinstance(blob, dict):
        verdict, _info = bk.backup_check(me, blob, fresh=bool(ss.get("_srv_blank0")))
        if verdict == "wait":                # Datenspeicher gerade nicht lesbar → beim nächsten Lauf erneut
            return False
    ss["_vault_checked"] = True
    ss["_vault_ok"] = bool(val.get("ok"))
    if verdict == "restore":
        ok_, _msg = bk.backup_restore(me, blob, fresh=bool(ss.get("_srv_blank0")))
        if not ok_:                          # nicht zurückgeholt → die Kopie im Browser bleibt unangetastet
            ss["_vault_hold"] = True
            return False
        if ok_:
            sm = bk.backup_summary(blob)
            ss["_vault_restored"] = sm
            ss["_srv_blank0"] = False
            ss["_vault_sig"] = None
            _profile_load(me)
            ss["_srv_blank0"] = False
            ss["_vault_toast"] = f"Restored from this browser's backup ({_vault_when(sm['ts'])}): " + _vault_sum_txt(sm)
            return True
    elif verdict == "ask":
        ss["_vault_conflict"] = {"blob": blob, "bak": bk.backup_summary(blob), "srv": bk.server_summary(me)}
    return False


def browser_vault():
    """Pro Lauf genau einmal, vor allen Widgets: Browser-Sicherung lesen (beim ersten Mal) bzw. die aktuelle Kopie
    übergeben. Solange nicht geprüft (oder eine Rückfrage offen ist), wird im Browser nichts überschrieben."""
    me = _me()
    if not me or ch is None or bk is None:
        return
    if ss.pop("_vault_reload", False):       # nach „Restore backup“: wiederhergestellte Einstellungen laden
        _profile_load(me)
        ss["_srv_blank0"] = False
    val = ss.get("pulse_vault")
    redraw = False
    if not ss.get("_vault_checked") and not ss.get("_vault_hold") and isinstance(val, dict) and "have" in val:
        try:
            redraw = _vault_check(me, val)
        except Exception:
            ss["_vault_fail"] = int(ss.get("_vault_fail") or 0) + 1
            if ss["_vault_fail"] >= 3:       # lieber pausieren als eine gute Kopie überschreiben
                ss["_vault_hold"] = True
    if redraw:
        st.rerun()
    if isinstance(val, dict) and val.get("err"):
        ss["_vault_err"] = str(val["err"])
    elif isinstance(val, dict) and val.get("fixed"):
        ss.pop("_vault_err", None)
    try:
        readable = bool(bk.kv_loaded("demo") and bk.kv_loaded("profiles"))
    except Exception:
        readable = False
    armed = (bool(ss.get("_vault_checked")) and readable and not ss.get("_vault_conflict")
             and not ss.get("_vault_hold"))
    if armed:
        try:
            _b, sig, txt = bk.backup_blob(me)
            if sig != ss.get("_vault_sig"):
                ss["_vault_sig"], ss["_vault_txt"], ss["_vault_at"] = sig, txt, time.time()
                ss["_vault_big"] = txt is None
        except Exception:
            pass
    ch.vault(_vault_ns(me), save=ss.get("_vault_txt") if armed else None, armed=armed, key="pulse_vault")


def render_vault_prompt():
    """Browser-Kopie aus der Zeit vor einem Server-Reset gefunden → der Nutzer entscheidet (nichts geht still verloren)."""
    cf = ss.get("_vault_conflict")
    if not isinstance(cf, dict):
        return
    with st.container(border=True, key="vault_prompt"):
        H(f'<div class="hd"><span class="panel-title">💾 A backup of your data was found in this browser</span></div>'
          f'<div class="muted" style="font-size:12.5px;line-height:1.6">Backup from <b>'
          f'{esc(_vault_when((cf.get("bak") or {}).get("ts")))}</b>: {esc(_vault_sum_txt(cf.get("bak")))}.<br>'
          f'The server started fresh since then (most likely a restart without permanent storage) and now has '
          f'{esc(_vault_sum_txt(cf.get("srv")))}.<br><b>Restore backup</b> puts this copy back on the server and '
          f'replaces what is there now · <b>Keep server data</b> leaves the server as it is and replaces this browser '
          f'copy. Nothing changes until you choose.</div>')
        c1, c2, _c3 = st.columns([1.1, 1.1, 2.2])
        with c1:
            res = button("Restore backup", key="vault_restore", primary=True)
        with c2:
            keep = button("Keep server data", key="vault_keep")
    if res:
        ok_, msg = bk.backup_restore(_me(), cf.get("blob"), force=True)
        if ok_:
            ss["_vault_restored"] = cf.get("bak")
            ss["_vault_conflict"] = None
            ss["_vault_sig"] = None
            ss["_vault_reload"] = True         # Einstellungen laden, bevor im nächsten Lauf Widgets entstehen
            ss["_vault_toast"] = "Backup restored — " + _vault_sum_txt(cf.get("bak"))
        else:
            ss["_vault_toast"] = "Could not restore the backup: " + str(msg)
        st.rerun()
    if keep:
        ss["_vault_conflict"] = None
        ss["_vault_sig"] = None
        st.rerun()


def storage_line_html():
    """v5.12: Wo liegen die Daten gerade? (Server / GitHub-Datenspeicher / Browser-Sicherung)"""
    try:
        s = bk.store_status()
    except Exception:
        s = {"mode": "local", "ok": True, "err": ""}
    if s.get("mode") == "github" and s.get("ok"):
        a = (UP, "✓ saved permanently (server + GitHub data store — survives restarts)")
    elif s.get("mode") == "github":
        a = (WARN, "⚠ GitHub data store: " + str(s.get("err") or "not reachable") + " — kept on the server, retried")
    elif getattr(bk, "SHARED", False):
        a = (UP, "✓ saved on this computer's disk (always-on mode)")
    else:
        a = (WARN, "⚠ saved on the server only — a Streamlit Cloud restart wipes it; the app owner can make it "
                   "permanent under Account → Storage & email")
    if ss.get("_vault_err"):
        b = (WARN, "⚠ browser backup failed (browser storage full)")
    elif ss.get("_vault_big"):
        b = (WARN, "⚠ browser backup skipped (too much data for the browser)")
    elif ss.get("_vault_conflict"):
        b = (WARN, "browser backup waits for your choice (box at the top)")
    elif ss.get("_vault_hold"):
        b = (WARN, "browser backup paused (the stored copy could not be checked)")
    elif ss.get("_vault_checked") and not ss.get("_vault_ok"):
        b = (MUT, "no browser backup — this browser blocks local storage")
    elif ss.get("_vault_checked") and ss.get("_vault_at"):
        b = (UP, "✓ browser backup " + _vault_when(ss["_vault_at"]))
    else:
        b = (MUT, "browser backup: connecting …")
    rs = ss.get("_vault_restored")
    r_ = (f' · <span style="color:{ACCENT}">↺ restored from this browser\'s backup of '
          f'{esc(_vault_when(rs.get("ts")))}</span>') if isinstance(rs, dict) else ""
    return (f'<div class="muted small" style="margin-top:4px">💾 <span style="color:{a[0]}">{esc(a[1])}</span> · '
            f'<span style="color:{b[0]}">{esc(b[1])}</span>{r_}</div>')


# v5.12 — Auswahlmenüs nur per Klick / Tipp (alte Fassung, nur noch Ersatz). Seit v5.16 gilt chart.NOKBD_JS: gesperrt
# sind nur die Filter-Dropdowns im Markets-Bereich (chart.NOKBD_KEYS); alle anderen Felder bleiben tippbar.
_RO_JS = """<script>
(function(){
  try {
    var D = window.parent.document;
    if (!D || D.getElementById('pulse-ro-js')) return;
    var s = D.createElement('script');
    s.id = 'pulse-ro-js';
    s.textContent = '(' + function(){
      var D = document, SKIP = '.st-key-rc_pick', t = null;
      function fix(){
        t = null;
        var l = D.querySelectorAll('[data-baseweb="select"] input');
        for (var i = 0; i < l.length; i++) {
          var el = l[i];
          if (el.closest(SKIP)) continue;
          if (!el.readOnly) el.readOnly = true;
          if (el.getAttribute('inputmode') !== 'none') el.setAttribute('inputmode', 'none');
        }
      }
      fix();
      new MutationObserver(function(){ if (!t) t = setTimeout(fix, 40); })
        .observe(D.body, {childList: true, subtree: true});
    } + ')();';
    D.head.appendChild(s);
  } catch (e) {}
})();
</script>"""


# v5.49 (Besitzer: ruhige Reiterwechsel ohne schwarze / graue Lade-Blitze) — interne Links (`<a target="_self"
#   href="?…">`) luden bisher die ganze Seite neu (neue Verbindung, Ladebildschirm, Sprung). Jetzt: Klick abfangen,
#   URL per history.pushState setzen und Streamlits eigenen popstate-Weg auslösen → derselbe Websocket-Lauf mit neuen
#   Query-Parametern (Sitzung bleibt, kein Reload). Während des Laufs blendet `body.pnav` den alten Seiteninhalt unter
#   dem Header aus (nur Deckkraft), oben läuft eine feine Mint-Linie; neue Elemente blenden weich ein. Kommt nach
#   2,5 s kein Lauf zustande, lädt die Seite klassisch neu (Sicherheitsnetz). Mit Strg / ⌘ / Mitteltaste bleibt alles
#   wie gewohnt (neuer Tab).
_NAV_JS = """<script>
(function(){
  try {
    var D = window.parent.document;
    if (!D || D.getElementById('pulse-nav-js')) return;
    var s = D.createElement('script');
    s.id = 'pulse-nav-js';
    s.textContent = '(' + function(){
      var D = document, W = window, tick = null;
      function app(){ return D.querySelector('[data-testid="stApp"]'); }
      function state(){ var a = app(); return a ? a.getAttribute('data-test-script-state') : null; }
      function done(){ D.body.classList.remove('pnav'); if (tick) { clearInterval(tick); tick = null; } }
      function toTop(){
        [D.querySelector('[data-testid="stMain"]'), D.querySelector('[data-testid="stAppViewContainer"]'),
         D.scrollingElement].forEach(function(el){ try { if (el && el.scrollTop) el.scrollTop = 0; } catch (e) {} });
      }
      D.addEventListener('click', function(ev){
        if (ev.defaultPrevented || ev.button !== 0 || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
        var a = ev.target && ev.target.closest ? ev.target.closest('a[href]') : null;
        if (!a) return;
        var h = a.getAttribute('href') || '', t = (a.getAttribute('target') || '_self').toLowerCase();
        if (h.charAt(0) !== '?' || t !== '_self' || a.hasAttribute('download')) return;
        ev.preventDefault();
        if (a.closest('[data-testid="stPopoverBody"]'))
          D.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}));
        if (a.closest('[data-testid="stSidebar"]') && W.innerWidth <= 768) {
          var cb = D.querySelector('[data-testid="stSidebarCollapseButton"] button');
          if (cb) cb.click();
        }
        var url = W.location.pathname + h;
        if (url === W.location.pathname + W.location.search) return;
        var cur = new URLSearchParams(W.location.search), nxt = new URLSearchParams(h.slice(1));
        var page = (cur.get('sec') || 'Markets') !== (nxt.get('sec') || 'Markets');
        if (page) {
          D.querySelectorAll('.navbar a.active').forEach(function(x){ x.classList.remove('active'); });
          a.classList.add('active');
        }
        D.body.classList.add('pnav');
        W.history.pushState({}, '', url);
        try { W.dispatchEvent(new PopStateEvent('popstate', {state: {}})); } catch (e) { W.location.reload(); return; }
        if (page && !nxt.get('f')) setTimeout(toTop, 140);
        var t0 = Date.now();
        ran = state() === 'running';
        if (tick) clearInterval(tick);
        tick = setInterval(function(){
          var st_ = state();
          if (st_ === 'running') ran = true;
          if (ran && st_ === 'notRunning') { done(); return; }
          if (!ran && Date.now() - t0 > 2500) { done(); W.location.reload(); return; }
          if (Date.now() - t0 > 20000) done();
        }, 90);
      }, true);
      // jeder Laufbeginn wird erfasst, auch ein sehr kurzer zwischen zwei Abfragen
      var ran = false, mo = new MutationObserver(function(rs){
        rs.forEach(function(r){ if (r.oldValue === 'running' || state() === 'running') ran = true; });
      });
      (function watch(){ var a = app(); if (a) mo.observe(a, {attributes: true, attributeOldValue: true,
        attributeFilter: ['data-test-script-state']}); else setTimeout(watch, 300); })();
      // v5.52 (Besitzer): Forex & News — so viele Schlagzeilen, wie ganz in das Kästchen passen; Rest-Platz verteilt
      function fitNews(){
        D.querySelectorAll('.st-key-fx_news_list, .st-key-mk_news_list').forEach(fitList);
      }
      function fitList(L){
        var rows = Array.prototype.slice.call(L.querySelectorAll('a.nw'));
        if (!rows.length) return;
        rows.forEach(function(r){ r.style.display = ''; r.style.paddingTop = ''; r.style.paddingBottom = ''; });
        L.style.overflowY = 'hidden'; L.scrollTop = 0;
        var H = L.clientHeight, top = L.getBoundingClientRect().top;
        if (H < 160) { L.style.overflowY = ''; return; }
        var n = 0, used = 0;
        for (var i = 0; i < rows.length; i++) {
          var b = rows[i].getBoundingClientRect().bottom - top;
          if (b <= H) { n = i + 1; used = b; } else break;
        }
        if (n < 1) return;
        for (var j = n; j < rows.length; j++) rows[j].style.display = 'none';
        var pad = Math.floor(Math.max(0, H - used) / n / 2);
        if (pad > 0) for (var k = 0; k < n; k++) {
          var cs = W.getComputedStyle(rows[k]);
          rows[k].style.paddingTop = (parseFloat(cs.paddingTop) + pad) + 'px';
          rows[k].style.paddingBottom = (parseFloat(cs.paddingBottom) + pad) + 'px';
        }
      }
      var fnT = null;
      function fitSoon(){ if (fnT) clearTimeout(fnT); fnT = setTimeout(fitNews, 160); }
      new MutationObserver(fitSoon).observe(D.body, {childList: true, subtree: true});
      W.addEventListener('resize', fitSoon); W.addEventListener('orientationchange', fitSoon);
      D.addEventListener('load', fitSoon, true);          // Bilder der Schlagzeilen ändern die Zeilenhöhe
      fitSoon();
    } + ')();';
    D.head.appendChild(s);
  } catch (e) {}
})();
</script>"""


def _fx_loader():
    """v5.57 (Besitzer): pulse_fx.js (GSAP-Animationen, Scroll-Reveal, Lenis) einmal ins Hauptdokument einfügen;
    eine neue Fassung ersetzt die alte (data-v)."""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pulse_fx.js"), encoding="utf-8") as f_:
            src = f_.read()
    except Exception:
        return ""
    js = json.dumps(src).replace("</", "<\\/")
    return ('<script>(function(){try{var D=window.parent.document,v=' + json.dumps(APP_VERSION) + ';'
            'var o=D.getElementById("pulse-fx-js");if(o&&o.getAttribute("data-v")===v)return;if(o)o.remove();'
            'var s=D.createElement("script");s.id="pulse-fx-js";s.setAttribute("data-v",v);s.textContent=' + js + ';'
            'D.head.appendChild(s);}catch(e){}})();</script>')


_FX_JS = _fx_loader()


# ======================================================================
# v5.59 — Pulse AI asistanı: sol menüden açılan panel (ai_help.py: Gemini → Groq → OpenRouter → sözlük)
# ======================================================================
# Asistan sayfaları, botları ve ekrandaki önemli değerleri bilir (ai_note). "?" yerine ✦ Explain düğmeleri.
AI_LIMIT = 20            # kullanıcı başına günlük yapay zeka cevabı (sözlük cevapları sayılmaz)
AI_GREET = "Hi! I'm your Pulse helper. Ask me anything about stocks or about Pulse – no question is too basic."
AI_ICON = ('<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#9DB8FF" stroke-width="2" '
           'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
           '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/></svg>')
AI_PAGES = {
    "Markets": "Markets — market overview: index cards (S&P 500, Nasdaq …), a big chart for the chosen symbol "
               "(candles, indicators, support / resistance zones; entry and order-block markers sit right of the "
               "chart), Technical Summary with an A–Z grade (A = strongest buy, Z = strongest sell; weights momentum "
               "25%, pattern 20%, volume 20%, risk/reward 20%, trend 10%, volatility 5%) and an Indicators list "
               "(Buy / Neutral / Sell per indicator), watchlist, Top Movers (gainers, losers, volume), sectors, "
               "Global Trading Clocks (London, Tokyo, New York, Frankfurt) and a world clock, earnings week, sector "
               "map, upcoming IPOs, Global Macro map, Macro & Economic Data (Banking & Finance, Consumer, Labor "
               "Market, Economic Growth, Trade & Capital Flows) and watchlist news.",
    "Stock Brief": "Stock Brief — search one stock and get a one-page summary, Simple or Detailed. Head card: price, "
                   "market cap, forward P/E, overall factor grade, 52-week range and trait pills. Tabs: Overview (what "
                   "the company does, factor grades A+ to F for valuation, growth, profitability, momentum and revisions "
                   "now / 3 months ago / 6 months ago vs peers, bull vs bear, what it sells by segment, earnings date, "
                   "analyst targets, insiders, short interest), Fundamentals (6 traits: moat, growth, profitability, "
                   "balance sheet, valuation and the company's biggest swing factor; edge vs competitors table, "
                   "advantages / disadvantages), Technicals (candles with support / resistance and retest zones, RSI, "
                   "MACD, levels table, momentum gauge, trend checklist, Pulse setup check) and News & X (news summed up "
                   "by topic, news mood, news vs price chart, story cards, what X / Reddit / StockTwits say). Grades are "
                   "rules on real data, not advice.",
    "Valuation": "Valuation — one company in depth: head card with price and a value grade (A = discounted, Z = "
                 "expensive), earnings, financials and quarterly results, a fair value that blends several methods "
                 "(Valuation Range by Method shows each one), checks, dividends, peer comparison (multiples, growth / "
                 "multiple map, forward P/E), cyclicality, quality (ratios, Piotroski F-Score), analyst ratings and "
                 "expectations, revenue mix. The model depends on the company type: cyclical / commodity, defensive, "
                 "growth tech, capital-intensive / hardware. Only real company data, never sample data.",
    "Long Term": "Long Term — the big picture for long-term investing: CNN Fear & Greed index with its history, "
                 "semiconductors (price vs forward EPS), the VIX, short interest from FINRA (missing dates are "
                 "estimated and marked ≈), sector performance and map, and Cheap Companies (PEG / forward P/E screen).",
    "Short Term": "Short Term (Swing & Short Term) — pick a ready-made strategy and Pulse scans the market for trade "
                  "opportunities with entry, stop and targets (Rules 2026/27 card on top), or build your own filter "
                  "(My Filter). Below are the bots: each bot runs one strategy automatically on the demo account.",
    "Demo": "Demo — paper trading with play money at real prices: demo accounts, open positions, orders with stop-loss "
            "and take-profit, risk calculator and risk limits, bots and their results, equity curve.",
    "Backtest": "Backtest (Strategy Lab) — test a ready-made strategy or your own indicator rules on historical "
                "prices: win rate, net profit, max drawdown, risk/reward and every single trade.",
    "Forex & News": "Forex & News — currency pairs (EUR/USD …) and markets strip, forex chart with FX pairs, "
                    "economic calendar, top stories and the latest headlines (times in Berlin time).",
}
AI_BOT_RULES = ("Bot rules: bots trade on the Demo account. Limits are money only — about 1% of the account at risk "
                "to the stop, at most 10% of the account per position, plus the strategy's share (\"Max. size of "
                "strategy (%)\") and the cash available; no fixed number of positions. Pattern breakout trades long "
                "only, only while SPY and QQQ are above their 50-day EMA, with a 15-minute confirmation. The "
                "Ichimoku bot trades Bitcoin only. The bot form has only: strategy, max. size of strategy (%) and the "
                "strategy's rule cards.")
AI_PAIRS_TXT = ("Two instruments with the same business drift apart and come back. When the spread is stretched "
                "(z-score beyond ±2.5) the cheap one is bought and the expensive one sold short — dollar-neutral. "
                "Both legs close together when the spread is back at its mean.")
AI_ROT_TXT = ("Once a month the list is ranked by its 3-, 6- and 12-month return and the strongest are held with "
              "equal weight; what drops out is sold. Losers stay out; when the benchmark falls below its 200-day "
              "average everything moves to the safe haven. Few trades, no stops.")
AI_BOT_WORDS = {"ai": ("pattern",), "donchian2": ("donchian",), "flag": ("flag", "bayrak", "flagge"),
                "ichimoku": ("ichimoku", "kumo", "cloud", "bulut"), "wavetrend": ("wavetrend", "wave trend"),
                "divergence": ("divergen", "uyumsuz"), "pairs": ("pair", "çift"), "rotation": ("rotation", "rotasyon")}


def ai_note(key, text):
    """Sayfanın o an gösterdiği önemli değerler — asistanın "ekranı". main() her tam çalıştırmada sıfırlar."""
    try:
        ss.setdefault("_ai_notes", {})[key] = str(text)[:900]
    except Exception:
        pass


def _ai_strat_name(key):
    if key in ("pairs", "rotation"):
        return {"pairs": "Pairs trading", "rotation": "Momentum rotation"}[key]
    try:
        return en.strat_info(key)["name"]
    except Exception:
        return str(key)


@st.cache_data(ttl=3600, show_spinner=False)
def _ai_bot_kb(v):
    """Strateji / bot başına (ad, kısa açıklama, kural adımları) — engine.strat_info, arayüzdeki metinlerin aynısı."""
    out = {}
    for k in list(getattr(en, "STRAT_KEYS", [])):
        try:
            i = en.strat_info(k)
            steps = " ".join(f"{s_[0]}: {s_[1]}" for s_ in i.get("steps") or [])
            out[k] = (i["name"], i.get("tagline", ""), steps)
        except Exception:
            continue
    out["pairs"] = ("Pairs trading", AI_PAIRS_TXT, "")
    out["rotation"] = ("Momentum rotation", AI_ROT_TXT, "")
    return out


def _ai_knowledge(q):
    """Sayfalar + botlar. Sorulan ya da açık olan stratejinin kuralları tam, diğerleri tek satır (az token)."""
    ql = (q or "").lower()
    cur = ss.get("w_strat") if SEC == "Short Term" else None
    rows = []
    for k, (name, tag, steps) in _ai_bot_kb(APP_VERSION).items():
        full = k == cur or any(w in ql for w in AI_BOT_WORDS.get(k, ()) + (name.lower(),))
        rows.append(f"- {name}: {tag}" + (f" Rules: {steps}" if full and steps else ""))
    return ("PAGES (left menu: Main Menu = Markets, Valuation, Long Term · Trading = Short Term, Demo, Backtest · "
            "Other = Forex & News):\n" + "\n".join("- " + v for v in AI_PAGES.values()) +
            "\n\nBOTS / STRATEGIES (the same strategies appear in Short Term, in the bots and in Backtest):\n" +
            "\n".join(rows) + "\n" + AI_BOT_RULES)


def _ai_looking():
    """"Looking at" etiketi: (ana öğe, sayfa)."""
    if SEC in ("Markets", "Valuation", "Stock Brief"):
        return ACTIVE, SEC
    if SEC == "Short Term":
        if ss.get("w_aimode") == "My Filter":
            return "My Filter", SEC
        return _ai_strat_name(ss.get("w_strat") or "ai"), SEC
    if SEC == "Forex & News":
        return FX, SEC
    return {"Long Term": "Market mood", "Demo": "Demo account", "Backtest": "Strategy Lab"}.get(SEC, SEC), SEC


# v5.60: Türkçe / Almanca soru kelimeleri → sayfadaki İngilizce kart metinleri (kök eşleşmesi, kelime başı)
_AI_SYN = {"hedef": "target", "analist": "analyst", "temettü": "dividend", "temettu": "dividend", "gelir": "revenue",
           "kâr": "profit earnings income", "borç": "debt", "borc": "debt", "değer": "value valuation", "fiyat": "price",
           "hacim": "volume", "adil": "fair", "çeyrek": "quarter", "ceyrek": "quarter", "bilanço": "balance earnings",
           "nakit": "cash", "büyüme": "growth", "marj": "margin", "satış": "sales revenue", "rakip": "peer",
           "tahmin": "estimate forecast", "beklenti": "expectation estimate", "tavsiye": "rating", "öneri": "rating",
           "puan": "score grade", "gösterge": "indicator", "haber": "news", "takvim": "calendar",
           "korku": "fear", "açığa": "short", "sektör": "sector", "kursziel": "target", "ziel": "target",
           "umsatz": "revenue", "dividende": "dividend", "gewinn": "earnings profit", "schulden": "debt",
           "wachstum": "growth", "marge": "margin", "analyst": "analyst", "bewertung": "valuation", "kurs": "price",
           "prognose": "estimate forecast", "empfehlung": "rating", "nachrichten": "news", "fair": "fair value"}
_AI_STOP = set("the and for what how why does this that with are was you your can about from have show tell explain "
               "mean means bana nedir neden nasıl nasil için icin olan ile ben bir bu şu ne mi mı was ist wie warum "
               "der die das und für mit ein eine ich".split())


def _ai_words(q):
    out = set()
    for w in re.findall(r"[\wçğıöşüâäß/&.%-]+", (q or "").lower()):
        w = w.strip(".-%")
        if len(w) < 3 or w in _AI_STOP:
            continue
        out.add(w[:-1] if len(w) > 4 and w.endswith("s") else w)
        for k, v in _AI_SYN.items():
            if w.startswith(k.strip()):
                out.update(v.split())
    return out


def _ai_screen(q="", level="Simple"):
    """Asistanın "ekranı": not satırları + soruya en çok uyan kartların metni (sayfa sırasıyla) + kartların listesi."""
    main_, where_ = _ai_looking()
    lines = [f"Page: {where_} · looking at: {main_}"]
    try:
        nm = md.company_name(ACTIVE) if SEC in ("Markets", "Valuation") else ""
        if nm and nm != ACTIVE:
            lines.append(f"{ACTIVE} = {nm}")
    except Exception:
        pass
    lines += [str(v) for v in (ss.get("_ai_notes") or {}).values()]
    try:      # v5.60: fiyatı ikinci kaynakla doğrula (Finnhub hisse / ETF, Binance kripto)
        pc_ = md.price_check(ACTIVE) if SEC in ("Markets", "Valuation") and hasattr(md, "price_check") else None
        if pc_ and pc_.get("main"):
            d_ = pc_["diff_pct"]
            lines.append(f"Price check {ACTIVE}: Yahoo {tr(pc_['main'])} vs {pc_['via']} {tr(pc_['alt'])} "
                         f"(difference {d_:+.2f}%" + ("; sources disagree — mention it" if abs(d_) > 1.5 else "") + ")")
        elif pc_:
            lines.append(f"Price of {ACTIVE} comes from {pc_['via']} ({tr(pc_['alt'])}) because Yahoo did not answer.")
    except Exception:
        pass
    parts = list(dict.fromkeys(ss.get("_ai_seen") or []))          # aynı kart iki kez çizildiyse bir kez
    if parts:
        budget = 7000 if level == "Detailed" else 5000
        ws = _ai_words(q)
        low = [p_.lower() for p_ in parts]
        score = [sum(1 for w in ws if w in l_) for l_ in low]
        generic = not ws or max(score) == 0 or any(w in (q or "").lower() for w in ("page", "sayfa", "seite"))
        order = range(len(parts)) if generic else sorted(range(len(parts)), key=lambda i: (-score[i], i))
        pick, used = [], 0
        for i in order:
            if not generic and score[i] == 0:
                break
            if used + len(parts[i]) > budget and pick:
                continue
            pick.append(i)
            used += len(parts[i])
            if used >= budget:
                break
        lines.append("CARDS ON THE PAGE (text of the cards, numbers follow their labels; most relevant cards):")
        lines += ["• " + parts[i] for i in sorted(pick)]
        rest = [parts[i][:70] for i in range(len(parts)) if i not in pick][:40]
        if rest:
            lines.append("OTHER CARDS ON THE PAGE (only their start): " + " | ".join(rest))
    return "\n".join(lines)[:12000]


def _ai_chips():
    """Panelin öneri soruları: (etiket, tam soru) — sayfaya göre."""
    main_, where_ = _ai_looking()
    page_q = (f"Explain this page ({where_}) to me: what can I do here and what do the main numbers mean?")
    per = {
        "Markets": [("What does the A–Z grade mean?", f"What does the A–Z grade in the Technical Summary mean for "
                                                      f"{ACTIVE}?"),
                    ("What is RSI?", "What is RSI?"), ("Support & resistance?", "What are support and resistance?")],
        "Valuation": [("What is fair value?", f"What is fair value and how does Pulse estimate it for {ACTIVE}?"),
                      ("What is a P/E ratio?", "What is a P/E ratio?"),
                      ("Piotroski F-Score?", "What does the Piotroski F-Score mean?")],
        "Long Term": [("Fear & Greed?", "What is the Fear & Greed index and what does today's reading mean?"),
                      ("What is short interest?", "What is short interest?"), ("What is the VIX?", "What is the VIX?")],
        "Short Term": [(f"What does the {main_} bot do?", f"What does the {main_} bot do? Explain it simply."),
                       ("What is a stop-loss?", "What is a stop-loss?"), ("What is risk/reward?", "What is risk/reward?")],
        "Demo": [("What is a demo account?", "What is a demo account?"),
                 ("How do the bots trade?", "How do the Pulse bots trade and how big are their positions?"),
                 ("What is position size?", "What is position size?")],
        "Backtest": [("What is a backtest?", "What is a backtest?"), ("Max drawdown?", "What is max drawdown?"),
                     ("What is win rate?", "What is win rate and why is it not enough on its own?")],
        "Forex & News": [(f"What moves {FX}?", f"What moves the {FX} exchange rate?"),
                         ("What is a currency pair?", "What is a currency pair?"),
                         ("Why does news move prices?", "Why does news move prices?")],
    }
    return [("Explain this page", page_q)] + per.get(SEC, [])


def _ai_open(q=None):
    ss["ai_open"] = True
    if q:
        ss["ai_pending"] = str(q)[:600]


def _ai_toggle():
    ss["ai_open"] = not bool(ss.get("ai_open"))


def _ai_close():
    ss["ai_open"] = False


def _ai_chip_cb():
    v = ss.get("ai_chip")
    if v:
        ss["ai_pending"] = dict(ss.get("_ai_chipmap") or {}).get(v, v)
    ss["ai_chip"] = None


def ai_explain(q, key, label="Explain"):
    """✦ Explain — dieses Element von Pulse AI erklären lassen (v5.59, statt „?“: Besitzer wollte kein Fragezeichen)."""
    if ai is None:
        return
    try:
        st.button(label, key=key, type="tertiary", icon=":material/auto_awesome:", on_click=_ai_open, args=(q,),
                  help="Pulse AI explains this in simple words")
    except Exception:
        pass


_AI_SB_CSS = """<style>
.ai-card{margin:14px 2px 8px;padding:12px 12px 4px;border:1px solid #2F3B52;border-radius:12px;background:#151922}
.ai-card b{display:block;font-size:13px;color:#ECEEF1}
.ai-card span{display:block;font-size:12px;line-height:1.45;color:#A3ABB8;margin-top:3px}
.st-key-ai_tog{margin-top:-2px}
.st-key-ai_tog button{min-height:44px;border-radius:10px;font-weight:700}
[class*="st-key-aix_"] [data-testid="stBaseButton-tertiary"]{min-height:30px;padding:2px 0;color:#9DB8FF;
  font-size:12.5px;font-weight:600}
[class*="st-key-aix_"] [data-testid="stBaseButton-tertiary"] p{font-size:12.5px;color:#9DB8FF}
[class*="st-key-aix_"] [data-testid="stBaseButton-tertiary"]:hover,
[class*="st-key-aix_"] [data-testid="stBaseButton-tertiary"]:hover p{color:#ECEEF1}
</style>"""

_AI_CSS = """<style>
.st-key-ai_panel{position:fixed!important;top:0;bottom:0;left:var(--ai-left,0px);width:380px!important;
  max-width:100vw;height:100vh;z-index:999991;background:#0E0F12;border-right:1px solid #22262D;
  box-shadow:14px 0 34px rgba(0,0,0,.45);padding:16px 16px 12px;overflow-y:auto;overflow-x:hidden;
  gap:10px!important;box-sizing:border-box;flex-wrap:nowrap!important}
.st-key-ai_panel > div:has(.st-key-ai_bot),.st-key-ai_panel > .st-key-ai_bot{margin-top:auto}
.ai-head{display:flex;align-items:center;gap:11px;padding-right:52px;min-height:44px;padding-bottom:18px}
.ai-head .ic{width:36px;height:36px;border-radius:10px;background:#1B2130;display:flex;align-items:center;
  justify-content:center;flex-shrink:0}
.ai-head b{display:block;font-size:15.5px;color:#ECEEF1}
.ai-head span{display:block;font-size:12px;color:#A3ABB8}
.st-key-ai_x{position:absolute!important;top:16px;right:16px;width:auto!important;z-index:2}
.st-key-ai_x button{min-height:44px;width:44px;padding:0;border-radius:10px}
.ai-look{display:inline-block;font-size:12px;color:#C4CAD4;background:#15181D;border:1px solid #22262D;
  border-radius:999px;padding:5px 12px;margin-bottom:14px}
.ai-look b{color:#ECEEF1}
.aim-scroll{max-height:calc(100vh - 430px);min-height:120px;overflow-y:auto;display:flex;flex-direction:column-reverse;
  padding:2px 2px 2px 0;margin-bottom:16px}
.aim-list{display:flex;flex-direction:column;gap:12px}
.aim{display:flex;gap:9px;align-items:flex-start;max-width:94%}
.aim .b{border-radius:14px;padding:9px 13px;font-size:13.5px;line-height:1.55}
.aim .b p{margin:0 0 6px}.aim .b p:last-child{margin:0}
.aim .b ul{margin:2px 0 6px;padding-left:18px}.aim .b li{margin:1px 0}
.aim.bot .b{background:#16191E;border:1px solid #22262D;border-radius:14px 14px 14px 4px;color:#ECEEF1}
.aim.me{align-self:flex-end}
.aim.me .b{background:#1B2130;border:1px solid #2F3B52;border-radius:14px 14px 4px 14px;color:#ECEEF1}
.aim .av{width:26px;height:26px;border-radius:8px;background:#1B2130;display:flex;align-items:center;
  justify-content:center;flex-shrink:0;margin-top:2px}
.aim .via{margin-top:6px;font-size:10.5px;color:#8D96A5}
.ai-foot{display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;font-size:11px;color:#8D96A5}
.st-key-ai_bot [data-testid="stWidgetLabel"] p{font-size:11px;font-weight:700;letter-spacing:.06em;
  text-transform:uppercase;color:#8D96A5}
@media (min-width:1100px){
  body:has(.st-key-ai_panel) [data-testid="stMain"]{padding-left:380px}
}
@media (max-width:760px){.st-key-ai_panel{left:0;width:100vw!important;z-index:1000001}}
</style>"""

# v5.59: Panelin sol kenarı = Seitenleiste rechts (CSS-Variable --ai-left; zugeklappt / schmal → 0)
_AI_JS = """<script>
(function(){
  try {
    var D = window.parent.document;
    if (!D || D.getElementById('pulse-ai-js')) return;
    var s = D.createElement('script');
    s.id = 'pulse-ai-js';
    s.textContent = '(' + function(){
      var D = document, R = D.documentElement;
      function upd(){
        var sb = D.querySelector('[data-testid="stSidebar"]'), x = 0;
        if (sb && window.innerWidth > 760) {
          var r = sb.getBoundingClientRect();
          if (r.width > 60 && r.right > 60) x = Math.round(r.right);
        }
        if (R.style.getPropertyValue('--ai-left') !== x + 'px') R.style.setProperty('--ai-left', x + 'px');
      }
      window.addEventListener('resize', upd);
      setInterval(upd, 400);
      upd();
    } + ')();';
    D.head.appendChild(s);
  } catch (e) {}
})();
</script>"""


_AI_CARD = ('<div class="ai-card"><b>New to the market?</b><span>Ask anything in plain words – no question is too basic.'
            '</span></div>')


def render_ai_launcher(card=True):
    """Seitenleiste: Karte + „Ask Pulse AI“ (öffnet / schließt das Panel). v5.64: card=False → Karte steht schon im
    Seitenleisten-Block (render_sidebar)."""
    if ai is None:
        return
    if card:
        H(_AI_SB_CSS)
        H(_AI_CARD)
    st.button("Ask Pulse AI", key="ai_tog", type="primary", icon=":material/auto_awesome:", on_click=_ai_toggle,
              **_wkw(st.button))


def _ai_md(t):
    """Cevap → güvenli HTML: önce kaçış, sonra **kalın**, '- ' / '1.' listeleri, paragraflar (boş satır yok → H())."""
    out, lst = [], []
    for ln in esc(t or "").split("\n"):
        s_ = ln.strip()
        m_ = re.match(r"^(?:[-*•]|\d+[.)])\s+(.*)$", s_)
        if m_:
            lst.append("<li>" + m_.group(1) + "</li>")
            continue
        if lst:
            out.append("<ul>" + "".join(lst) + "</ul>")
            lst = []
        if s_:
            out.append("<p>" + s_ + "</p>")
    if lst:
        out.append("<ul>" + "".join(lst) + "</ul>")
    return _BOLD.sub(r"<b>\1</b>", "".join(out))


def _ai_msgs_html(hist):
    av = f'<span class="av">{AI_ICON}</span>'
    rows = [f'<div class="aim bot">{av}<div class="b"><p>{esc(AI_GREET)}</p></div></div>']
    for m_ in hist:
        if m_.get("role") == "user":
            rows.append(f'<div class="aim me"><div class="b"><p>{esc(m_.get("text"))}</p></div></div>')
        else:
            via = (f'<div class="via">via {esc(m_["via"])}</div>') if m_.get("via") else ""
            rows.append(f'<div class="aim bot">{av}<div class="b">{_ai_md(m_.get("text"))}{via}</div></div>')
    return '<div class="aim-scroll"><div class="aim-list">' + "".join(rows) + '</div></div>'


@st.fragment
def ai_panel():
    """Das Panel (Fragment: Fragen und Klicks im Panel rechnen nur das Panel neu, nicht die ganze Seite)."""
    if ai is None or not ss.get("ai_open"):
        return
    ss["_ai_cap"] = None                 # v5.60: das Panel selbst nie mitlesen
    H(_AI_CSS)
    with st.container(key="ai_panel"):
        H(f'<div class="ai-head"><span class="ic">{AI_ICON}</span><div><b>Pulse Assistant</b>'
          f'<span>Explains the market in simple words</span></div></div>')
        st.button(":material/close:", key="ai_x", on_click=_ai_close, help="Close assistant")   # CSS: oben rechts
        main_, where_ = _ai_looking()
        H(f'<div class="ai-look">Looking at: <b>{esc(main_)}</b> · {esc(where_)}</div>')
        lvl = seg("Answer style", ["Simple", "Detailed"], "ai_lvl", "Simple")
        box = st.container(key="ai_msgs")
        with st.container(key="ai_bot"):
            chips = _ai_chips()
            ss["_ai_chipmap"] = dict(chips)
            st.pills("Try asking", [c_[0] for c_ in chips], key="ai_chip", on_change=_ai_chip_cb)
            typed = st.chat_input("Ask a question…", key="ai_in", max_chars=600)
            left_ = max(0, AI_LIMIT - ai.used_today(_me()))
            foot = st.empty()
    if typed and typed.strip():
        ss["ai_pending"] = typed.strip()
    pend = ss.pop("ai_pending", None)
    hist = list(ss.get("ai_hist") or [])
    if pend:
        with box:
            if left_ <= 0:
                g_ = ai.glossary(pend)
                r_ = {"text": g_ or f"You have used today's {AI_LIMIT} AI answers. Common terms like RSI, stop-loss "
                                    "or P/E are still answered right away — or come back tomorrow.",
                      "via": "Pulse glossary" if g_ else ""}
            else:
                short_ = pend if len(pend) <= 60 else pend[:57] + "…"
                with st.spinner(f"Thinking about “{short_}”…"):
                    _prev = next((m_["text"] for m_ in reversed(hist) if m_.get("role") == "user"), "")
                    r_ = ai.ask(pend, history=hist, level=lvl, knowledge=_ai_knowledge(pend),
                                screen=_ai_screen(pend + " " + _prev, lvl), user=_me())   # Nachfrage: vorige Frage zählt mit
        hist += [{"role": "user", "text": pend}, {"role": "assistant", "text": r_["text"], "via": r_.get("via", "")}]
        ss["ai_hist"] = hist[-30:]
        left_ = max(0, AI_LIMIT - ai.used_today(_me()))
    with box:
        H(_ai_msgs_html(hist))
    extra = ""
    if is_owner():      # nur der Besitzer sieht, welche Dienste verbunden sind (nie die Schlüssel selbst)
        parts = []
        for p_ in ai.status():
            s_ = ("no key" if not p_["key"] else (p_["why"] + f", {p_['cool'] // 60 + 1} min") if p_["cool"] else "ok")
            parts.append(f"{p_['name']} {s_}")
        extra = f'<span>Owner · AI: {esc(" · ".join(parts))}</span>'
    foot.markdown(lmap(f'<div class="ai-foot"><span>{left_} of {AI_LIMIT} AI answers left today</span>'
                       f'<span>Educational only – not investment advice</span>{extra}</div>'),
                  unsafe_allow_html=True)


# ======================================================================
# v5.67 — Stock Brief („Search a stock“): Suche, Kopfkarte, Tabs Overview · Fundamentals · Technicals · News & X
# ======================================================================
# Besitzer: eine Seite fasst eine Aktie zusammen, Simple / Detailed. Nur echte Daten; was fehlt, wird ausgeblendet.
SB_TABS = ["Overview", "Fundamentals", "Technicals", "News & X"]
SB_TAB_ICON = {"Overview": ":material/dashboard:", "Fundamentals": ":material/account_balance:",
               "Technicals": ":material/candlestick_chart:", "News & X": ":material/newspaper:"}
CYAN, CORAL, ORANGE, LILAC = "#22D3EE", "#FB7185", "#FB923C", "#A78BFA"
SB_TRAIT = {"moat": ("#C4B5FD", "rgba(167,139,250,.16)", "shield"), "growth": ("#34D399", "rgba(52,211,153,.14)", "trend"),
            "profit": ("#67E8F9", "rgba(34,211,238,.13)", "pct"), "balance": ("#8FB0FF", "rgba(91,140,255,.16)", "wallet"),
            "valuation": ("#FDBA74", "rgba(251,146,60,.14)", "tag"), "dividend": ("#F5B544", "rgba(245,181,68,.13)", "coin"),
            "dilution": ("#FDA4AF", "rgba(251,113,133,.14)", "split"), "cyclical": ("#F5B544", "rgba(245,181,68,.13)", "wave"),
            "buyback": ("#6EE7B7", "rgba(52,211,153,.12)", "cycle"), "volatility": ("#FDA4AF", "rgba(251,113,133,.14)", "bolt"),
            "cash": ("#67E8F9", "rgba(34,211,238,.13)", "cash")}
SB_PAL = ["#5B8CFF", "#22D3EE", "#34D399", "#A78BFA", "#F5B544", "#FB7185", "#FB923C", "#67E8F9"]
_SBI = {
    "shield": '<path d="M12 3l8 3v6c0 4.5-3.4 8-8 9-4.6-1-8-4.5-8-9V6z"/>',
    "trend": '<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
    "pct": '<circle cx="7" cy="7" r="2.5"/><circle cx="17" cy="17" r="2.5"/><path d="M19 5L5 19"/>',
    "wallet": '<rect x="3" y="6" width="18" height="14" rx="2"/><path d="M3 10h18M16 15h2"/>',
    "tag": '<path d="M3 12V4h8l10 10-8 8z"/><circle cx="7.5" cy="8" r="1.5"/>',
    "coin": '<circle cx="12" cy="12" r="8"/><path d="M12 7v10M9.5 10c0-1.5 5-1.5 5 0s-5 1.5-5 3.5 5 1.5 5 0"/>',
    "split": '<path d="M12 3v6M12 9l-6 6v6M12 9l6 6v6"/>',
    "wave": '<path d="M2 12c2.5-6 5-6 7.5 0s5 6 7.5 0 3.5-4 5-2"/>',
    "cycle": '<path d="M20 12a8 8 0 0 1-14 5.3M4 12a8 8 0 0 1 14-5.3"/><path d="M18 3v4h-4M6 21v-4h4"/>',
    "bolt": '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
    "cash": '<rect x="2" y="6" width="20" height="12" rx="2"/><circle cx="12" cy="12" r="3"/>',
    "spark": '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/>',
    "brief": '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5h6v2M3 12h18"/>',
    "bars": '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    "chat": '<path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"/>',
    "cal": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M8 3v4M16 3v4M3 10h18"/>',
    "target": '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="4"/><circle cx="12" cy="12" r="1"/>',
    "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6"/>',
    "down": '<circle cx="12" cy="12" r="9"/><path d="M12 7v10M8 13l4 4 4-4"/>',
    "check": '<path d="M5 12l4 4 10-10"/>', "x": '<path d="M6 6l12 12M18 6L6 18"/>',
    "alert": '<path d="M12 3l10 18H2z"/><path d="M12 10v5M12 18v.5"/>',
    "layers": '<path d="M12 3l9 5-9 5-9-5z"/><path d="M3 13l9 5 9-5"/>',
    "chip": '<rect x="6" y="6" width="12" height="12" rx="2"/><rect x="9.5" y="9.5" width="5" height="5" rx="1"/>'
            '<path d="M9 3v3M15 3v3M9 18v3M15 18v3M3 9h3M3 15h3M18 9h3M18 15h3"/>',
    "network": '<rect x="2" y="14" width="20" height="6" rx="2"/><path d="M6 17h.01M10 17h.01M14 17h.01M7 14V9a5 5 0 0 1 10 0v5"/>',
    "game": '<path d="M6 9h12a4 4 0 0 1 3.9 4.8l-.6 2.9a2 2 0 0 1-3.4 1L15.5 15h-7l-2.4 2.7a2 2 0 0 1-3.4-1l-.6-2.9A4 4 0 0 1 '
            '6 9z"/><path d="M8 11v3M6.5 12.5h3M16 12h.01M18 13.5h.01"/>',
    "monitor": '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>',
    "car": '<path d="M3 13l2-5a2 2 0 0 1 2-1.3h10A2 2 0 0 1 19 8l2 5v4H3z"/><circle cx="7.5" cy="17" r="1.8"/>'
           '<circle cx="16.5" cy="17" r="1.8"/>',
    "cloud": '<path d="M7 18a5 5 0 1 1 1-9.9A6 6 0 0 1 19.5 10 4 4 0 0 1 18 18z"/>',
    "code": '<path d="M8 8l-4 4 4 4M16 8l4 4-4 4M14 5l-4 14"/>',
    "ad": '<path d="M3 11v2a1 1 0 0 0 1 1h2l5 4V6L6 10H4a1 1 0 0 0-1 1z"/><path d="M15 9a4 4 0 0 1 0 6M18 6a8 8 0 0 1 0 12"/>',
    "phone": '<rect x="7" y="2" width="10" height="20" rx="2"/><path d="M11 18h2"/>',
    "laptop": '<rect x="4" y="5" width="16" height="11" rx="1.5"/><path d="M2 19h20"/>',
    "watch": '<rect x="7" y="6" width="10" height="12" rx="3"/><path d="M9 6l1-3h4l1 3M9 18l1 3h4l1-3"/>',
    "service": '<path d="M4 15v-3a8 8 0 0 1 16 0v3"/><rect x="2" y="14" width="4" height="6" rx="1"/>'
               '<rect x="18" y="14" width="4" height="6" rx="1"/>',
    "bag": '<path d="M5 8h14l-1 12H6z"/><path d="M9 8V6a3 3 0 0 1 6 0v2"/>',
    "card": '<rect x="2" y="5" width="20" height="14" rx="2"/><path d="M2 10h20M6 15h4"/>',
    "bank": '<path d="M3 21h18M5 21V10M10 21V10M14 21V10M19 21V10M2 10l10-6 10 6"/>',
    "pill": '<path d="M10.5 20.5a5 5 0 0 1-7-7l6-6a5 5 0 0 1 7 7z"/><path d="M8.5 8.5l7 7"/>',
    "drop": '<path d="M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11z"/>',
    "play": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M10 9l5 3-5 3z"/>',
    "btc": '<circle cx="12" cy="12" r="9"/><path d="M9.5 7.5v9M9.5 8h4a2 2 0 0 1 0 4h-4h4.5a2 2 0 0 1 0 4h-4.5M11 6v2M11 16v2"/>',
    "building": '<rect x="5" y="3" width="14" height="18" rx="1"/><path d="M9 7h2M13 7h2M9 11h2M13 11h2M9 15h2M13 15h2"/>',
    "cup": '<path d="M4 8h13v5a6 6 0 0 1-12 0z"/><path d="M17 9h2a2 2 0 0 1 0 4h-2M7 3v2M11 3v2"/>',
    "rocket": '<path d="M12 2c4 3 6 7 5 13l-5 3-5-3c-1-6 1-10 5-13z"/><circle cx="12" cy="9" r="2"/><path d="M7 15l-3 4M17 15l3 4"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18a14 14 0 0 1 0-18"/>',
    "box": '<path d="M3 7l9-4 9 4v10l-9 4-9-4z"/><path d="M3 7l9 4 9-4M12 11v10"/>',
}
_SB_PROD = [("chip", r"data ?cent|compute|gpu|semicond|chip|processor|accelerat|memory|dram|nand|wafer|foundry"),
            ("network", r"network|connectiv|switch|ethernet|infiniband|router"),
            ("game", r"gaming|\bgames?\b|console|esports"),
            ("monitor", r"visuali|professional|workstation|display|graphic"),
            ("car", r"automot|vehicle|\bcars?\b|mobility|truck|motor"),
            ("cloud", r"cloud|aws|azure|hosting|infrastructure|server"),
            ("code", r"software|subscription|licens|saas|office|productivity|platform"),
            ("ad", r"advertis|\bads?\b|search|marketing"),
            ("phone", r"iphone|phone|smartphone|handset"),
            ("laptop", r"\bmac\b|computer|laptop|\bpc\b"),
            ("watch", r"wearable|watch|\bhome\b|accessor"),
            ("btc", r"bitcoin|crypto|mining|digital asset"),
            ("card", r"payment|transaction|\bcards?\b|processing|fintech"),
            ("bank", r"bank|lend|loan|deposit|interest income|credit|mortgage|wealth|asset manag"),
            ("pill", r"pharma|drug|medicin|oncolog|immunolog|vaccine|biolog|therap|health|medical|diagnos"),
            ("bolt", r"electric|power|renewable|solar|utilit|energy"),
            ("drop", r"\boil\b|\bgas\b|upstream|downstream|refin|chemical|petro"),
            ("play", r"stream|content|studio|entertain|music|film|\btv\b"),
            ("bag", r"retail|store|merchand|grocer|commerce|online|apparel|footwear|product"),
            ("cup", r"food|beverage|restaurant|coffee|drink|snack"),
            ("rocket", r"aerospace|defen[cs]e|space|launch|satellite|aircraft"),
            ("building", r"real estate|propert|reit|rental|leasing"),
            ("service", r"service|consult|support|maintenance"),
            ("globe", r"america|europe|asia|china|united states|international|emea|japan|rest of|other countr")]


def _sbi(name, color, size=19, sw=2):
    return (f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" fill="none" stroke="{color}" stroke-width="{sw}" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{_SBI.get(name, _SBI["box"])}</svg>')


def _sb_icon_for(label):
    s = str(label or "").lower()
    return next((k for k, rx in _SB_PROD if re.search(rx, s)), "box")


def _sb_g(g, filled=True):
    """Noten-Chip (A+ … F) — gefüllt für „jetzt“, umrandet für frühere Stände."""
    if not g:
        return ""
    k = g[0]
    if filled:
        cls_ = {"A": "fAp" if g == "A+" else "fA", "B": "fB", "C": "fC", "D": "fD"}.get(k, "fF")
    else:
        cls_ = {"A": "oA", "B": "oB", "C": "oC", "D": "oD"}.get(k, "oF")
    return f'<span class="sb-g {cls_}">{esc(g.replace("-", "−"))}</span>'


def _sb_pick():
    """Suchfeld: Auswahl / Eingabe → diese Aktie im Brief öffnen."""
    v = ss.get("sb_q")
    ss["sb_q"] = None
    if not v:
        return
    t = _wl_resolve(v)
    if not t:
        ss["_sb_msg"] = f"No symbol found for “{str(v)[:24]}”"
        return
    st.query_params["sym"] = t
    st.query_params["sec"] = "Stock Brief"


def _sb_wl(t):
    if t in ss.watchlist:
        _wl_set([x for x in ss.watchlist if x != t])
        ss["_sb_msg"] = f"{t} removed from the watchlist"
    else:
        _wl_set(list(ss.watchlist) + [t])
        ss["_sb_msg"] = f"{t} added to the watchlist"


@st.cache_data(ttl=1800, show_spinner=False)
def sb_bundle(sym, token, peer_ovr=(), vt=""):
    """v5.67: alles für den Stock Brief — nutzt das Valuation-Paket (gleicher Cache) und ergänzt TTM-Quartale,
    Faktor-Noten, Eigenschaften, technisches Bild, Segmente, Bilanztermin, Insider, Short-Daten (parallel geholt)."""
    b = value_bundle(sym, token, peer_ovr)
    if not b:
        return None
    d, f, r, an = b["d"], b["f"], b["r"], b["an"]
    peers = list(b.get("peers") or [])
    jobs = {"rb": lambda: md.get_revenue_breakdown(sym), "ei": lambda: md.get_earnings_info(sym),
            "ins": lambda: md.get_insiders(sym), "sp": lambda: md.get_share_profile(sym),
            "sq": lambda: md.get_sec_quarterly(sym), "yq": lambda: md.get_yf_quarterly_fin(sym)}
    for p in peers:
        jobs["px_" + p] = (lambda p_=p: md.get_history(p_))
    keys = list(jobs)

    def run(k):
        try:
            return jobs[k]()
        except Exception:
            return None
    res = dict(zip(keys, md._pmap(run, keys, workers=8)))
    qs, t0 = [], None
    try:
        sq = res.get("sq")
        fx = en.extend_annual(f, sq, 10) if (f or sq) else None
        fq = en.fiscal_quarters((fx or f or {}).get("dates") or [], sq, res.get("yq"))
        qs = en.brief_quarters(fq)
        t0 = en.ttm_at(qs, 0)
    except Exception:
        qs, t0 = [], None
    px, bench = b.get("px"), b.get("bench")
    real_px = d.get("src") == "real" and px is not None and len(px) > 80
    tech = en.chart_read(px, bench) if real_px else None
    own = dict(b["vals"].get(sym) or {})
    pv = {p: b["vals"][p] for p in peers if (b["vals"].get(p) or {}).get("src") not in (None, "none")}
    peer_px = {p: res.get("px_" + p) for p in peers
               if res.get("px_" + p) is not None and len(res["px_" + p]) > 60
               and res["px_" + p].attrs.get("src") == "real"}
    grades = None
    if real_px:
        try:
            grades = en.factor_grades(px, bench, qs, own, pv, an, b.get("pe_ser"), peer_px)
        except Exception:
            grades = None
    fair = None
    if f:
        try:
            fp = _fair_parts(b, sym, vt or b["cls"]["type"])
            if fp["bl"] and en._ok(fp["bl"].get("value")):
                fair = {"fair": float(fp["bl"]["value"]), "up": fp["bl"].get("upside"),
                        "n": len([m for m in fp["ms_all"] if not m.get("excluded")])}
        except Exception:
            fair = None
    pe_pctl = None
    try:
        ps_ = b.get("pe_ser")
        if ps_ is not None:
            h = ps_[ps_ > 0].tail(1260)
            if len(h) >= 120:
                pe_pctl = float((h < float(h.iloc[-1])).mean() * 100)
    except Exception:
        pe_pctl = None
    val_sc = None
    for row in (grades or {}).get("rows") or []:
        if row["key"] == "val":
            val_sc = row["scores"][0]
    val = {"fair": (fair or {}).get("fair"), "price": d.get("last"), "pe_pctl": pe_pctl, "score": val_sc}
    is_fin = _is_fin(d, sym)
    try:
        pays_div = _pays_dividend(sym, b.get("divst"), r, f)
    except Exception:
        pays_div = False
    traits = en.brief_traits(f, r, t0, d, an, own, pv, b.get("cls"), b.get("cyc"), pays_div, is_fin, val) \
        if (f or t0) else {"traits": [], "added": None, "left_out": ""}
    return {"sym": sym, "d": d, "t0": t0, "qn": len(qs), "tech": tech, "grades": grades, "fair": fair, "val": val,
            "traits": traits, "rb": res.get("rb") or {}, "ei": res.get("ei") or {}, "ins": res.get("ins") or {},
            "sp": res.get("sp") or {}, "pays_div": pays_div, "is_fin": is_fin, "peers": peers, "pv": pv,
            "own": own, "cls": b.get("cls") or {}, "an": an, "has_f": bool(f), "years": (f or {}).get("years") or []}


@st.cache_data(ttl=900, show_spinner=False)
def _sb_intraday(sym):
    try:
        df = md.get_intraday(sym, "1mo", "60m")
        return df if df is not None and df.attrs.get("src") == "real" and len(df) > 20 else None
    except Exception:
        return None


_SB_THEMES = [("Earnings", r"earning|revenue|quarter|results|guidance|\beps\b|profit|sales"),
              ("Analysts", r"analyst|price target|upgrade|downgrade|rating|overweight|outperform|underperform"),
              ("Deals", r"\bdeal|partner|acqui|merger|contract|agreement|order"),
              ("Products", r"launch|product|unveil|release|introduc|new model|chip"),
              ("Regulation", r"export|\bban\b|regulat|antitrust|lawsuit|probe|tariff|court|\bsec\b"),
              ("Market", r"stock market|nasdaq|s&p|rally|sell-?off|\bfed\b|rates|index"),
              ("Insiders", r"insider|sells shares|buys shares|stake|filing")]


def _sb_theme(title):
    s = str(title or "").lower()
    return next((k for k, rx in _SB_THEMES if re.search(rx, s)), "Other")


@st.cache_data(ttl=3600, show_spinner=False)
def _sb_news_lines(sym, name, titles):
    """„This week in 3 lines“ — Pulse AI fasst NUR die gegebenen Schlagzeilen zusammen (zählt nicht zum Tageslimit
    der Nutzer); ohne KI: je Thema die neueste echte Schlagzeile."""
    lines = []
    if ai is not None and titles:
        q = (f"Summarize what the news says about {name} ({sym}) in exactly 3 lines. Each line: a short topic of 1-2 "
             "words, then ' | ', then one plain sentence. Use only these headlines, add no outside facts and no advice:"
             "\n" + "\n".join(f"{i + 1}. {t}" for i, t in enumerate(titles[:14])))
        try:
            res = ai.ask(q, level="Simple", user="stock-brief")
            if res.get("ok") and res.get("via") and res.get("via") != "Pulse glossary":
                for ln in str(res.get("text") or "").splitlines():
                    ln = re.sub(r"^[\s\-*•\d.)]+", "", ln).strip().replace("**", "")
                    if "|" in ln:
                        a, b_ = ln.split("|", 1)
                        if a.strip() and b_.strip():
                            lines.append((a.strip()[:22], b_.strip()[:220]))
                if len(lines) >= 2:
                    return {"lines": lines[:3], "via": res.get("via")}
        except Exception:
            pass
    seen = {}
    for t in titles:
        th = _sb_theme(t)
        if th not in seen:
            seen[th] = t
    lines = [(k, v[:200]) for k, v in seen.items() if k != "Other"][:3]
    if len(lines) < 3:
        lines += [("Headline", v[:200]) for k, v in seen.items() if k == "Other"][:3 - len(lines)]
    return {"lines": lines, "via": ""}


def _sb_spark(series, color, w=170, h=46):
    try:
        s = [float(v) for v in series if v == v][-60:]
    except (TypeError, ValueError):
        return ""
    if len(s) < 2:
        return ""
    lo, hi = min(s), max(s)
    rng = (hi - lo) or 1
    pts = " ".join(f"{i * w / (len(s) - 1):.1f},{h - 3 - (v - lo) / rng * (h - 7):.1f}" for i, v in enumerate(s))
    return (f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" aria-hidden="true">'
            f'<polygon points="0,{h} {pts} {w},{h}" fill="{color}" fill-opacity=".13"/>'
            f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2" stroke-linejoin="round"/></svg>')


def _sb_hero(sym, d, sb):
    """Kopfkarte: Logo, Name (Serifenschrift, Markenfarbe als Schein), Eigenschafts-Pillen, Kurs, Linie, Kennzahlen."""
    cur = d.get("currency") or "USD"
    dec = pdec(sym, d["last"])
    nm_ = _full_name(d.get("name"), sym)
    if nm_.upper() == str(sym).upper():
        nm_ = _NAME_FIX.get(str(sym).upper()) or _full_name((md.NAMES.get(sym) or ("",))[0], sym) or nm_
    bc = _brand_color(sym)
    meta = " · ".join(x for x in [d.get("exchange"), d.get("sector"), d.get("industry"), d.get("country")] if x)
    emp = d.get("employees")
    if en._ok(emp):
        meta += f" · {int(emp) / 1000:,.0f}k employees" if emp >= 1000 else f" · {int(emp)} employees"
    pills = []
    for t in (sb.get("traits") or {}).get("traits") or []:
        c_, bg_, _ = SB_TRAIT.get(t["key"], (SOFT, NEU_BG, "box"))
        if t["tone"] == "warn":
            c_, bg_ = "#FDA4AF", "rgba(251,113,133,.14)"
        k_, v_ = t["key"], t["verdict"]
        if k_ == "moat":
            lab = f"{v_} moat" if v_ != "None visible" else "No moat visible"
        elif k_ == "growth":
            lab = f"{v_} growth"
        elif k_ == "profit":
            lab = v_ if v_ == "Loss-making" else f"{v_} margins"
        elif k_ == "valuation":
            lab = f"{v_} value" if v_.endswith("fair") else v_
        elif k_ == "balance":
            lab = v_
        else:
            lab = f"{t['name']}: {v_}"
        pills.append(f'<span class="sb-pill" style="background:{bg_};color:{c_}">{esc(lab)}</span>')
    tech = sb.get("tech")
    if tech:
        tc = {"Uptrend": ("#67E8F9", "rgba(34,211,238,.13)"), "Downtrend": ("#FDA4AF", "rgba(251,113,133,.14)")}.get(
            tech["trend"]["label"], (SOFT, NEU_BG))
        pills.append(f'<span class="sb-pill" style="background:{tc[1]};color:{tc[0]}">'
                     f'{esc(tech["trend"]["label"])} · momentum {esc(tech["mom"].lower())}</span>')
    px = sb.get("_px")
    spark = ""
    if px is not None and len(px) > 5:
        c60 = px["Close"].tail(60)
        spark = _sb_spark(c60, UP if float(c60.iloc[-1]) >= float(c60.iloc[0]) else DOWN)
    lo52, hi52 = d.get("low_52w"), d.get("high_52w")
    if tech:
        lo52, hi52 = tech.get("lo52", lo52), tech.get("hi52", hi52)
    rng = ""
    if en._ok(lo52) and en._ok(hi52) and hi52 > lo52:
        pos = max(0.0, min(100.0, (d["last"] - lo52) / (hi52 - lo52) * 100))
        rng = (f'<div style="flex:1 1 180px;min-width:0"><div class="sb-k">52-week range</div><div class="sb-rng">'
               f'<i style="left:{pos:.1f}%"></i></div><div class="mono sb-rng-l"><span>{tr(lo52, dec)}</span>'
               f'<span>{tr(hi52, dec)}</span></div></div>')
    stats = ""
    mc = d.get("market_cap") if en._ok(d.get("market_cap")) else (sb.get("own") or {}).get("market_cap")
    if en._ok(mc):
        stats += f'<div><div class="sb-k">Market cap</div><div class="mono sb-stat">{big(mc, cur)}</div></div>'
    fpe = next((x for x in (d.get("fwd_pe"), (sb.get("own") or {}).get("fwd_pe")) if en._ok(x) and x > 0), None)
    if fpe:
        stats += f'<div><div class="sb-k">Fwd P/E</div><div class="mono sb-stat">{tr(fpe, 1)}×</div></div>'
    g = (sb.get("grades") or {}).get("overall_grade")
    if g:
        stats += f'<div><div class="sb-k">Factor grade</div><div style="margin-top:3px">{_sb_g(g)}</div></div>'
    H(f'<div class="sb-hero" style="--bc2:{bc}38">'
      f'<div style="display:flex;gap:18px;align-items:center;flex:1 1 420px;min-width:0">{avatar(sym, 66, d.get("name"))}'
      f'<div style="display:flex;flex-direction:column;gap:8px;min-width:0">'
      f'<div style="display:flex;align-items:baseline;gap:12px;flex-wrap:wrap"><span class="sb-name">{esc(nm_)}</span>'
      f'<span class="sb-tick mono">{esc(sym)}</span></div>'
      f'<div class="sb-k" style="font-size:13px">{esc(meta)}</div>'
      f'<div style="display:flex;flex-wrap:wrap;gap:6px">{"".join(pills)}</div></div></div>'
      f'<div style="flex:0 1 470px;display:flex;flex-direction:column;gap:14px;min-width:0">'
      f'<div style="display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap">'
      f'<div><div class="sb-k">{esc(px_when(sym, d))} · {esc(cur)}</div><div style="display:flex;align-items:baseline;'
      f'gap:10px"><span class="mono sb-price">{tr(d["last"], dec)}</span><span class="sb-pill" style="background:'
      f'{UP_BG if d["change_pct"] >= 0 else DOWN_BG};color:{col(d["change_pct"])}">{pct(d["change_pct"])}</span>'
      f'</div></div>{spark}</div>'
      f'<div style="display:flex;flex-wrap:wrap;gap:12px 24px;align-items:flex-end">{stats}{rng}</div></div></div>')
    return nm_


def _sb_card(inner, extra=""):
    return f'<div class="sb-card" {extra}>{inner}</div>'


def _sb_title(icon, color, bg, title, sub=""):
    return (f'<div class="sb-row" style="align-items:center;margin-bottom:12px"><div class="sb-ic" style="background:{bg}">'
            f'{_sbi(icon, color)}</div><div style="min-width:0"><div class="sb-h">{esc(title)}</div>'
            + (f'<div class="sb-k">{esc(sub)}</div>' if sub else "") + '</div></div>')


def _sb_first_sentence(txt, n=200):
    s = re.split(r"(?<=[.!?])\s+", str(txt or "").strip())
    out = s[0] if s and s[0] else ""
    return out if len(out) <= n else out[:n].rsplit(" ", 1)[0] + "…"


def _sb_segments(rb):
    """Segmente aus der SEC-Gliederung: Produkte, sonst Geschäftsbereiche, sonst Regionen."""
    rev = (rb or {}).get("rev") or {}
    if (rb or {}).get("src") != "real":
        return None, []
    gs = rev.get("groups") or []
    for key in ("product", "segment", "geo"):
        g = next((x for x in gs if x.get("key") == key and len(x.get("rows") or []) >= 2 and not x.get("overlap")),
                 None)
        if g:
            return g, rev
    return None, rev


def _sb_overview(sym, nm, d, sb, lvl, news):
    tech, traits = sb.get("tech"), (sb.get("traits") or {}).get("traits") or []
    tmap = {t["key"]: t for t in traits}
    seg_, rev = _sb_segments(sb.get("rb"))
    # --- In 30 Sekunden
    rows = []
    biz = _sb_first_sentence(d.get("summary_en"), 210)
    if seg_ and seg_["rows"] and en._ok(seg_["rows"][0].get("share")):
        top = seg_["rows"][0]
        biz = (biz + " " if biz else "") + f'{top["label"]} brings in {top["share"]:.0f}% of sales.'
    if not biz:
        biz = " · ".join(x for x in [d.get("sector"), d.get("industry")] if x)
    if biz:
        rows.append(("brief", "#C4B5FD", "rgba(167,139,250,.16)", "Business", biz))
    nums = []
    if "growth" in tmap:
        nums.append(tmap["growth"]["text"].split(";")[0].rstrip("."))
    if "profit" in tmap:
        m_ = dict(tmap["profit"]["metrics"]).get("Net margin")
        if m_:
            nums.append(f"{m_} net margin")
    if "balance" in tmap and tmap["balance"]["verdict"] in ("Net cash", "Low debt", "High debt"):
        nums.append({"Net cash": "more cash than debt", "Low debt": "little debt",
                     "High debt": "high debt"}[tmap["balance"]["verdict"]])
    if "valuation" in tmap:
        v_ = tmap["valuation"]
        nums.append(v_["text"].split(",")[0].rstrip(".").replace("Priced", "priced"))
    if nums:
        rows.append(("bars", UP, UP_BG, "Numbers", "; ".join(nums) + "."))
    if tech:
        rows.append(("trend", "#67E8F9", "rgba(34,211,238,.13)", "Chart", tech["lines"][0] + " " +
                     next((x for x in tech["lines"] if x.startswith("Momentum")), "")))
    nlab = (news or {}).get("label")
    if news and news.get("n", 0) >= 3:
        nt = f'News mood {nlab.lower()} ({news.get("bull", 0)} positive, {news.get("bear", 0)} negative stories this week).'
        gx = md.grok_x(sym, nm, start=False)
        if gx.get("src") == "real" and gx.get("bull") is not None:
            nt += f' X is {gx["bull"]:.0f}% bullish.'
        rows.append(("chat", WARN, WARN_BG, "News & X", nt))
    c1 = _sb_title("spark", "#8FB0FF", ACC_BG, f"{nm} in 30 seconds") + "".join(
        f'<div class="sb-row" style="margin-bottom:12px"><div class="sb-ic" style="background:{bg}">{_sbi(ic, c_)}</div>'
        f'<div style="min-width:0"><div class="sb-eyb" style="color:{c_}">{esc(lab)}</div><div class="sb-txt">{esc(tx)}</div>'
        f'</div></div>' for ic, c_, bg, lab, tx in rows)
    # --- Faktor-Noten
    gr = sb.get("grades")
    c2 = ""
    if gr and any(r_["grades"][0] for r_ in gr["rows"]):
        ov = gr.get("overall")
        ring = ""
        n_now = len([r_ for r_ in gr["rows"] if r_["scores"][0] is not None])
        if ov is not None:
            gc = {"A": "#34D399", "B": "#A3E635", "C": "#FACC15", "D": "#FB923C"}.get(gr["overall_grade"][0], "#F87171")
            ring = (f'<div style="display:flex;align-items:center;gap:10px"><div style="text-align:right"><div class="sb-k">'
                    f'Overall</div><div class="sb-k" style="color:{SOFT}">avg of {n_now}'
                    f'</div></div><svg viewBox="0 0 56 56" width="56" height="56" role="img" aria-label="Overall grade">'
                    f'<circle cx="28" cy="28" r="23" fill="none" stroke="#22262D" stroke-width="6"/>'
                    f'<circle cx="28" cy="28" r="23" fill="none" stroke="{gc}" stroke-width="6" stroke-linecap="round" '
                    f'stroke-dasharray="{ov / 100 * 144.5:.1f} 145" transform="rotate(-90 28 28)"/>'
                    f'<text x="28" y="33" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="15" '
                    f'font-weight="700" fill="#ECEEF1">{esc(gr["overall_grade"].replace("-", "−"))}</text></svg></div>')
        body = ""
        for r_ in gr["rows"]:
            if not any(r_["grades"]):
                continue
            why = (f'<div class="sb-k" style="font-weight:400;margin-top:2px">{esc(", ".join(r_["why"][:3]))}</div>'
                   if lvl == "Detailed" and r_["why"] else "")
            body += (f'<tr><th scope="row" style="font-weight:600;color:#8FB0FF">{esc(r_["name"])}{why}</th>'
                     + "".join(f'<td style="text-align:center">{_sb_g(g_, i == 0)}</td>'
                               for i, g_ in enumerate(r_["grades"])) + '</tr>')
        peers_n = gr.get("n_peers") or 0
        c2 = (f'<div class="sb-row" style="align-items:center;margin-bottom:8px"><div style="flex:1;min-width:0">'
              f'<div class="sb-h">Factor grades</div><div class="sb-k">'
              f'{"vs " + str(peers_n) + " peers · " if peers_n >= 2 else ""}A+ best · F worst</div></div>{ring}</div>'
              f'<table class="sb-t"><thead><tr><th scope="col" style="width:40%">Factor</th><th scope="col" '
              f'style="width:20%;text-align:center">Now</th><th scope="col" style="width:20%;text-align:center">3M ago</th>'
              f'<th scope="col" style="width:20%;text-align:center">6M ago</th></tr></thead><tbody>{body}</tbody></table>'
              f'<div class="sb-k" style="margin-top:8px;line-height:1.4">Past columns use the same rules with the prices and '
              f'reported numbers of that time. Revisions = analysts changing their earnings estimates.</div>')
    # --- Bull / Bear
    bull, bear = en.brief_bull_bear(traits, tech, gr, (news or {}).get("label"), sb.get("ins"))
    watch = []
    ei = (sb.get("ei") or {}).get("next") or {}
    if ei.get("date") is not None and ei.get("days") is not None and 0 <= ei["days"] <= 120:
        watch.append(f'Earnings {pd.Timestamp(ei["date"]):%b %d}')
    if tech:
        if tech["R"]:
            watch.append(f'Close above {tech["R"][0]["hi"]:.2f}')
        z_ = tech.get("retest") or (tech["S"][0] if tech["S"] else None)
        if z_:
            watch.append(f'Hold of {z_["lo"]:.2f}–{z_["hi"]:.2f}')
    c3 = '<div class="sb-h" style="margin-bottom:12px">Bull vs bear</div>'
    if bull:
        c3 += ('<div class="sb-bb" style="--c:#34D399;--b:rgba(52,211,153,.08);--l:rgba(52,211,153,.28)">'
               '<div class="sb-eyb" style="color:#34D399">Bull case</div>'
               + "".join(f'<div class="sb-txt">• {esc(x)}</div>' for x in bull[:3]) + '</div>')
    if bear:
        c3 += ('<div class="sb-bb" style="--b:rgba(251,113,133,.08);--l:rgba(251,113,133,.28)">'
               '<div class="sb-eyb" style="color:#FDA4AF">Bear case</div>'
               + "".join(f'<div class="sb-txt">• {esc(x)}</div>' for x in bear[:3]) + '</div>')
    if watch:
        c3 += ('<div class="sb-bb" style="--b:rgba(245,181,68,.08);--l:rgba(245,181,68,.28)">'
               '<div class="sb-eyb" style="color:#F5B544;margin-bottom:6px">What to watch</div><div style="display:flex;'
               'flex-wrap:wrap;gap:6px">' + "".join(f'<span class="sb-pill sb-pill-o">{esc(x)}</span>' for x in watch)
               + '</div></div>')
    cards = [x for x in (c1 if rows else "", c2, c3 if (bull or bear or watch) else "") if x]
    if cards:
        H('<div class="sb-g3">' + "".join(_sb_card(x) for x in cards) + '</div>')
    # --- Was die Firma verkauft
    if seg_:
        segs = seg_["rows"][:6]
        tot = sum(float(x.get("share") or 0) for x in segs)
        bar = "".join(f'<div style="width:{max(1.0, float(x.get("share") or 0)):.1f}%;background:{SB_PAL[i % 8]}"></div>'
                      for i, x in enumerate(segs))
        if tot < 99 and not seg_.get("overlap"):
            bar += f'<div style="width:{max(0.0, 100 - tot):.1f}%;background:#3A404A"></div>'
        fy = pd.Timestamp(rev["ends"][0]).strftime("%b %Y") if rev.get("ends") else ""
        tiles = ""
        for i, x in enumerate(segs):
            c_ = SB_PAL[i % 8]
            ic = _sb_icon_for(x["label"])
            yoy = x.get("yoy")
            chip = (f'<span class="sb-pill" style="background:{UP_BG if yoy >= 0 else DOWN_BG};color:{col(yoy)}">'
                    f'{pct(yoy, 0)} YoY</span>' if en._ok(yoy) else "")
            val_ = (x.get("values") or [None])[0]
            tiles += (f'<div class="sb-prod" style="background:{c_}12;border:1px solid {c_}44">'
                      f'<div class="sb-pic" style="background:{c_}1F">{_sbi(ic, c_, 34, 1.8)}</div>'
                      f'<div style="font-size:15px;font-weight:700;color:#ECEEF1">{esc(x["label"])}</div>'
                      f'<div style="display:flex;align-items:baseline;gap:8px;flex-wrap:wrap"><span class="mono" '
                      f'style="font-size:25px;font-weight:700;color:{c_}">{tr(x.get("share"), 0)}%</span>{chip}</div>'
                      + (f'<div class="sb-k">{big(val_, rb_cur(sb))} in the fiscal year</div>' if en._ok(val_) else "")
                      + '</div>')
        title = {"product": f"What {nm} sells", "segment": f"{nm}'s businesses", "geo": f"Where {nm} sells"}.get(
            seg_["key"], f"What {nm} sells")
        H(_sb_card(f'<div style="display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 14px;margin-bottom:12px">'
                   f'<span class="sb-h">{esc(title)}</span><span class="sb-k">Share of sales and growth vs a year ago · '
                   f'SEC filing{" · fiscal year to " + fy if fy else ""}</span></div>'
                   f'<div class="sb-mix">{bar}</div><div class="sb-g5">{tiles}</div>', 'style="margin-bottom:16px"'))
    if lvl == "Detailed" and d.get("summary_en"):
        facts = " · ".join(x for x in [d.get("industry"), d.get("country"),
                                       (f"{int(d['employees']):,} employees" if en._ok(d.get("employees")) else "")]
                         if x)
        site = safe_url(d.get("website"))
        H(_sb_card(f'<div class="sb-h" style="margin-bottom:6px">About {esc(nm)}</div><div class="sb-k" '
                   f'style="margin-bottom:8px">{esc(facts)}'
                   + (f' · <a class="lnk" href="{esc(site)}" target="_blank" rel="noopener">website ↗</a>' if site else "")
                   + f'</div><div class="sb-txt" style="color:#C4CAD4">{esc(str(d["summary_en"])[:1400])}</div>',
                   'style="margin-bottom:16px"'))
    # --- Termine & Risiken
    tiles = []
    if ei.get("date") is not None and ei.get("days") is not None and ei["days"] >= 0:
        im = md.implied_move(sym, str(pd.Timestamp(ei["date"]).date())) if ei["days"] <= 45 else None
        when_ = {"bmo": " · before the open", "amc": " · after the close"}.get(ei.get("when"), "")
        if im:
            sub = f'Options imply a <b class="mono" style="color:#ECEEF1">±{im["pct"]:.1f}%</b> move'
        else:
            sub = f'in {ei["days"]} days{when_}'
        tiles.append(("cal", "#8FB0FF", ACC_BG, "Next earnings" + ("" if ei.get("confirmed") else " (expected)"),
                      f'{pd.Timestamp(ei["date"]):%b %d, %Y}', sub))
    an = sb.get("an") or {}
    if en._ok(an.get("target_mean")) and int(an.get("n") or 0) >= 2:
        lo_, hi_ = an.get("target_low"), an.get("target_high")
        bar_ = ""
        if en._ok(lo_) and en._ok(hi_) and hi_ > lo_:
            p1 = max(0, min(100, (d["last"] - lo_) / (hi_ - lo_) * 100))
            p2 = max(0, min(100, (an["target_mean"] - lo_) / (hi_ - lo_) * 100))
            bar_ = (f'<div class="sb-tbar"><i style="left:{p1:.0f}%;background:#FFFFFF"></i><i style="left:{p2:.0f}%;'
                    f'background:#C4B5FD"></i></div><div class="mono sb-rng-l"><span>{tr(lo_, 0)}</span>'
                    f'<span>{tr(hi_, 0)}</span></div>')
        up_ = (an["target_mean"] / d["last"] - 1) * 100
        tiles.append(("target", "#C4B5FD", "rgba(167,139,250,.16)", f'Analyst targets · {int(an["n"])} analysts',
                      f'{tr(an["target_mean"], 2 if an["target_mean"] < 1000 else 0)} avg',
                      f'<span style="color:{col(up_)}">{pct(up_, 1)}</span> vs today' + bar_))
    ins = sb.get("ins") or {}
    if ins.get("src") == "real" and en._ok(ins.get("net")):
        nb = ins["net"] > 0
        tiles.append(("user", "#F5B544", WARN_BG, "Insiders · 6 months", "Net buyers" if nb else "Net sellers",
                      f'{int(ins.get("buys") or 0)} buys · {int(ins.get("sells") or 0)} sells (Form 4)'))
    sp = sb.get("sp") or {}
    snap = (sp.get("snap") or [])
    if snap:
        sh_ = snap[-1].get("shares")
        fl = sp.get("float") or sp.get("so")
        if en._ok(sh_) and en._ok(fl) and fl > 0:
            dtc = snap[-1].get("dtc")
            tiles.append(("down", "#67E8F9", "rgba(34,211,238,.13)", "Short interest", f'{sh_ / fl * 100:.1f}% of float',
                          (f'{dtc:.1f} days to cover · ' if en._ok(dtc) else "")
                          + f'as of {esc(snap[-1].get("date") or "")}'))
    if tiles:
        H('<div class="sb-g4">' + "".join(_sb_card(
            f'<div class="sb-row"><div class="sb-ic" style="background:{bg}">{_sbi(ic, c_)}</div><div style="min-width:0;'
            f'flex:1"><div class="sb-k">{esc(k_)}</div><div class="mono" style="font-size:19px;font-weight:700;margin:2px 0;'
            f'color:{"#FDBA74" if v_ == "Net sellers" else "#ECEEF1"}">{esc(v_)}</div><div style="font-size:13px;'
            f'color:#A3ABB8">{s_}</div></div></div>') for ic, c_, bg, k_, v_, s_ in tiles) + '</div>')


def rb_cur(sb):
    return ((sb.get("rb") or {}).get("rev") or {}).get("currency") or "USD"


def _sb_meter(strength, color):
    return ('<div class="sb-bar" role="img" aria-label="' + f"{strength} of 5" + '">'
            + "".join(f'<span style="background:{color}"></span>' if i < strength else '<span></span>' for i in range(5))
            + '</div>')


def _sb_adv(sym, own, pv, traits):
    """Vor- und Nachteile gegenüber den Peers (nur aus Zahlen, die da sind)."""
    adv, dis = [], []

    def med(k):
        xs = [float(v.get(k)) for v in pv.values() if en._ok(v.get(k))]
        return float(np.median(xs)) if len(xs) >= 2 else None
    for k, lab, better_hi, unit in (("rev_growth", "sales growth", True, "%"), ("net_margin", "net margin", True, "%"),
                                    ("roe", "return on equity", True, "%"), ("fwd_pe", "forward P/E", False, "×")):
        m, x = med(k), own.get(k)
        if m is None or not en._ok(x):
            continue
        if k == "fwd_pe" and (x <= 0 or m <= 0):
            continue
        rel = (x - m) if unit == "%" else (x / m - 1) * 100
        good = rel > 0 if better_hi else rel < 0
        big_ = abs(rel) >= (5 if unit == "%" else 12)
        if not big_:
            continue
        txt = (f"{'Higher' if rel > 0 else 'Lower'} {lab} than peers ({x:.0f}{unit} vs {m:.0f}{unit})" if unit == "%"
               else f"{'Cheaper' if rel < 0 else 'Pricier'} than peers on {lab} ({x:.1f}× vs {m:.1f}×)")
        (adv if good else dis).append(txt)
    for t in traits:
        if t["key"] == "moat" and t["verdict"] == "Wide":
            adv.append("Wide moat in the numbers: high, steady margins and returns")
        if t["key"] == "balance" and t["verdict"] in ("Net cash",):
            adv.append("Net cash pays for research, buybacks or downturns")
        if t["key"] == "balance" and t["verdict"] == "High debt":
            dis.append("High debt next to operating profit")
        if t["key"] == "dilution":
            dis.append("Share count keeps growing (dilution)")
        if t["key"] == "profit" and t["verdict"] == "Loss-making":
            dis.append("Not profitable yet")
        if t["key"] == "buyback":
            adv.append("Steady buybacks shrink the share count")
        if t["key"] == "valuation" and t["tone"] == "warn":
            dis.append(t["text"].split(",")[0].rstrip("."))
        if t["key"] == "valuation" and t["tone"] == "good":
            adv.append(t["text"].split(",")[0].rstrip("."))
        if t["key"] == "volatility":
            dis.append("Bigger price swings than the market")
        if t["key"] == "cyclical":
            dis.append("Profits swing with the economic cycle")
    return adv[:4], dis[:4]


def _sb_fund(sym, nm, d, sb, lvl):
    if not sb.get("has_f") and not sb.get("t0"):
        H(_sb_card('<div class="sb-h">No company filings</div><div class="sb-txt" style="margin-top:6px;color:#A3ABB8">'
                   'Fundamentals need financial statements — ETFs, indices, currencies and crypto don\'t publish them. '
                   'The Technicals and News &amp; X tabs still work.</div>'))
        return
    tb = sb.get("traits") or {}
    traits = tb.get("traits") or []
    pills = ""
    if tb.get("added") and tb["added"] not in ("Moat", "Growth", "Profitability", "Balance sheet", "Valuation"):
        pills += f'<span class="sb-pill" style="background:rgba(251,113,133,.14);color:#FDA4AF">Added: {esc(tb["added"].lower())}</span>'
    if tb.get("left_out"):
        pills += f'<span class="sb-pill" style="background:{NEU_BG};color:{SOFT}">Left out: {esc(tb["left_out"].lower())}</span>'
    H(_sb_card(f'<div style="display:flex;flex-wrap:wrap;gap:10px 22px;align-items:center"><div class="sb-row" '
               f'style="align-items:center;flex:1 1 420px;min-width:0"><div class="sb-ic" style="background:rgba(167,139,250,.16)">'
               f'{_sbi("layers", "#C4B5FD")}</div><div style="min-width:0"><div class="sb-h">{len(traits)} traits that matter '
               f'for {esc(nm)}</div><div class="sb-txt" style="font-size:13px;color:#A3ABB8">Pulse always checks moat, growth, '
               f'profitability, balance sheet and valuation; the last slot goes to this company\'s biggest swing factor '
               f'(dividend only when the yield is ≥ 1.5%).</div></div></div><div style="display:flex;flex-wrap:wrap;gap:8px">'
               f'{pills}</div></div>', 'style="margin-bottom:16px;padding:14px 18px"'))
    cards = ""
    for t in traits:
        c_, bg_, ic = SB_TRAIT.get(t["key"], (SOFT, NEU_BG, "box"))
        pc_, pbg = (c_, bg_) if t["tone"] != "warn" else ("#FDA4AF", "rgba(251,113,133,.14)")
        bar_c = {"moat": "#A78BFA", "growth": "#34D399", "profit": "#22D3EE", "balance": "#5B8CFF",
                 "valuation": "#FB923C"}.get(t["key"], c_) if t["tone"] != "warn" else "#FB7185"
        mets = list(t["metrics"]) + (list(t.get("more") or []) if lvl == "Detailed" else [])
        cards += _sb_card(
            f'<div class="sb-row" style="align-items:center;margin-bottom:10px"><div class="sb-ic" style="background:{bg_}">'
            f'{_sbi(ic, c_)}</div><div class="sb-h" style="flex:1">{esc(t["name"])}</div><span class="sb-pill" '
            f'style="background:{pbg};color:{pc_}">{esc(t["verdict"])}</span></div>{_sb_meter(t["strength"], bar_c)}'
            f'<div class="sb-txt" style="margin:10px 0">{esc(t["text"])}</div><div style="display:flex;flex-wrap:wrap;gap:8px">'
            + "".join(f'<span class="sb-m">{esc(k_)} <b>{esc(v_)}</b></span>' for k_, v_ in mets) + '</div>')
    if cards:
        H(f'<div class="sb-g3">{cards}</div>')
    # --- Peers
    own, pv = sb.get("own") or {}, sb.get("pv") or {}
    rows_ = [(sym, own)] + [(p, v) for p, v in pv.items()]
    cols_ = [("rev_growth", "Sales growth", "%", True), ("net_margin", "Net margin", "%", True),
             ("fwd_pe", "Fwd P/E", "×", False), ("ps", "P/S", "×", False), ("ev_ebitda", "EV/EBITDA", "×", False)]
    if lvl == "Detailed":
        cols_ += [("pe", "P/E", "×", False), ("roe", "ROE", "%", True), ("peg", "PEG", "", False)]

    def okv(v, k):
        x = v.get(k)
        if x is None or not en._ok(x):
            return None
        if k in ("fwd_pe", "ps", "ev_ebitda", "pe", "peg") and x <= 0:
            return None
        return float(x)
    cols_ = [c for c in cols_ if sum(1 for _, v in rows_ if okv(v, c[0]) is not None) >= 2]
    tbl = ""
    if len(rows_) >= 2 and cols_:
        best = {}
        for k, _, _, hi_ in cols_:
            xs = [okv(v, k) for _, v in rows_ if okv(v, k) is not None]
            best[k] = (max(xs) if hi_ else min(xs)) if xs else None
        gmax = max([abs(okv(v, "rev_growth")) for _, v in rows_ if okv(v, "rev_growth") is not None] or [1.0]) or 1.0
        w0 = 26
        wc = int((100 - w0) / len(cols_))
        head = f'<th scope="col" style="width:{w0}%">Company</th>' + "".join(
            f'<th scope="col" style="width:{wc}%;text-align:{"left" if k == "rev_growth" else "right"}">{esc(lab)}</th>'
            for k, lab, _, _ in cols_)
        body = ""
        for t_, v in rows_:
            me = t_ == sym
            bgs = f'background:{ACC_BG};' if me else ""
            nmv = esc((md.NAMES.get(t_) or (v.get("name") or t_,))[0] if not me else nm)
            body += (f'<tr><th scope="row" style="{bgs}"><div style="display:flex;align-items:center;gap:10px">{avatar(t_, 28)}'
                     f'<div style="min-width:0"><div style="font-weight:{800 if me else 600};color:#ECEEF1">{esc(t_)}</div>'
                     f'<div class="sb-k" style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:150px">'
                     f'{nmv}</div></div></div></th>')
            for k, _, unit, _ in cols_:
                x = okv(v, k)
                if x is None:
                    body += f'<td style="{bgs}"></td>'
                    continue
                cb = "#34D399" if (best.get(k) is not None and abs(x - best[k]) < 1e-9) else ("#F87171" if (unit == "%"
                                                                                                          and x < 0) else "#ECEEF1")
                txt = f'{x:+.0f}%' if k == "rev_growth" else (f'{x:.0f}%' if unit == "%" else f'{x:.1f}{unit}')
                if k == "rev_growth":
                    w_ = max(2.0, min(100.0, abs(x) / gmax * 100))
                    body += (f'<td style="{bgs}"><div style="display:flex;align-items:center;gap:8px"><span class="mono" '
                             f'style="color:{cb};width:46px">{txt}</span><span class="sb-gbar"><i style="width:{w_:.0f}%;'
                             f'background:{"#34D399" if me else ("#F87171" if x < 0 else "#5B8CFF")}"></i></span></div></td>')
                else:
                    body += f'<td class="mono" style="text-align:right;color:{cb};{bgs}">{txt}</td>'
            body += "</tr>"
        tbl = (f'<div style="display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 12px;margin-bottom:10px">'
               f'<span class="sb-h">Edge vs competitors</span><span class="sb-k">Best value in each column in green · '
               f'peers: {esc(", ".join(list(pv)[:6]))}</span></div><div style="overflow-x:auto"><table class="sb-t" '
               f'style="min-width:{560 + 60 * max(0, len(cols_) - 5)}px"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')
    adv, dis = _sb_adv(sym, own, pv, traits)
    side = ""
    if adv:
        side += ('<div class="sb-card" style="background:rgba(52,211,153,.06);border-color:rgba(52,211,153,.28)">'
                 '<div class="sb-h" style="color:#34D399;margin-bottom:8px">Advantages</div>'
                 + "".join(f'<div class="sb-row" style="gap:8px;margin-bottom:8px">{_sbi("check", "#34D399", 18, 2.5)}'
                           f'<span class="sb-txt">{esc(x)}</span></div>' for x in adv) + '</div>')
    if dis:
        side += ('<div class="sb-card" style="background:rgba(251,113,133,.06);border-color:rgba(251,113,133,.28)">'
                 '<div class="sb-h" style="color:#FDA4AF;margin-bottom:8px">Disadvantages</div>'
                 + "".join(f'<div class="sb-row" style="gap:8px;margin-bottom:8px">{_sbi("x", "#FDA4AF", 18, 2.5)}'
                           f'<span class="sb-txt">{esc(x)}</span></div>' for x in dis) + '</div>')
    if tbl or side:
        H('<div class="sb-split">' + (_sb_card(tbl, 'style="flex:1.4 1 560px"') if tbl else "")
          + (f'<div style="flex:1 1 320px;display:flex;flex-direction:column;gap:16px;min-width:0">{side}</div>' if side
             else "") + '</div>')
    if lvl == "Detailed":
        H(f'<div class="sb-k" style="margin-top:4px">Want the full model? <a class="lnk" target="_self" '
          f'href="{link(sec="Valuation")}">Open {esc(sym)} in Valuation →</a></div>')


def _sb_chart(px, tech, lvl):
    """Kerzen + Zonen (Widerstand / Retest / Unterstützung), SMA 50 / 200, darunter RSI und MACD."""
    from plotly.subplots import make_subplots
    n = 250 if lvl == "Detailed" else 130
    d = px.tail(n).copy()
    try:
        d.index = pd.DatetimeIndex(d.index).tz_localize(None)
    except (TypeError, AttributeError):
        pass
    s = tech["series"]

    def ser(x):
        x = x.copy()
        try:
            x.index = pd.DatetimeIndex(x.index).tz_localize(None)
        except (TypeError, AttributeError):
            pass
        return x.reindex(d.index)
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, row_heights=[0.62, 0.17, 0.21], vertical_spacing=0.035)
    lo_v, hi_v = float(d["Low"].min()), float(d["High"].max())
    span = hi_v - lo_v or 1.0
    ymin, ymax = lo_v - span * 0.04, hi_v + span * 0.06
    minh = (ymax - ymin) * 0.012
    rt = tech.get("retest")
    # Beschriftungen: über der Zone links, darunter links, dann rechts — nie über einer anderen Beschriftung oder Zone
    bands = [(float(z["lo"]), float(z["hi"])) for z in list(tech["R"]) + ([rt] if rt else []) + list(tech["S"])]
    lab_h = (ymax - ymin) * 0.045
    used = []

    def _free(side, a, b, own):
        if a < ymin or b > ymax:
            return False
        if any(s_ == side and b > u0 and a < u1 for s_, u0, u1 in used):
            return False
        return not any(b > lo_ and a < hi_ for k_, (lo_, hi_) in enumerate(bands) if k_ != own)

    def zone(z, fill, line, label, lc, dash=None):
        lo, hi = float(z["lo"]), float(z["hi"])
        own = next((k_ for k_, bd in enumerate(bands) if bd == (lo, hi)), -1)
        if hi < ymin or lo > ymax:
            return
        if hi - lo < minh:
            mid = (hi + lo) / 2
            lo, hi = mid - minh / 2, mid + minh / 2
        fig.add_hrect(y0=lo, y1=hi, fillcolor=fill, line=dict(color=line, width=1, dash=dash) if line else dict(width=0),
                      layer="below", row=1, col=1)
        slot = next(((sd, a, b, ya) for sd, a, b, ya in (("L", hi, hi + lab_h, "bottom"), ("L", lo - lab_h, lo, "top"),
                                                          ("R", hi, hi + lab_h, "bottom"), ("R", lo - lab_h, lo, "top"))
                     if _free(sd, a, b, own)), None)
        if slot is None:
            return
        sd, a, b, ya = slot
        used.append((sd, a, b))
        fig.add_annotation(x=0.005 if sd == "L" else 0.995, xref="x domain", y=hi if ya == "bottom" else lo, yref="y",
                           text=f"<b>{label}</b>", showarrow=False, xanchor="left" if sd == "L" else "right", yanchor=ya,
                           font=dict(size=11, color=lc), bgcolor="rgba(10,11,13,.8)", borderpad=2)
    for i, z in enumerate(tech["R"]):
        zone(z, "rgba(248,113,113,.16)" if i == 0 else "rgba(248,113,113,.09)", None,
             f'R{i + 1} · resistance {z["lo"]:.2f}–{z["hi"]:.2f}', "#FCA5A5")
    if rt:
        zone(rt, "rgba(167,139,250,.18)", "#A78BFA",
             f'Retest zone {rt["lo"]:.2f}–{rt["hi"]:.2f} · {"held" if rt["status"] == "held" else "not tested yet"}',
             "#C4B5FD", "dot")
    for i, z in enumerate(tech["S"]):
        zone(z, "rgba(52,211,153,.15)" if i == 0 else "rgba(52,211,153,.08)", None,
             f'S{i + 1} · support {z["lo"]:.2f}–{z["hi"]:.2f}', "#6EE7B7")
    fig.add_trace(go.Candlestick(x=d.index, open=d["Open"], high=d["High"], low=d["Low"], close=d["Close"],
                                 increasing=dict(line=dict(color=UP, width=1), fillcolor=UP),
                                 decreasing=dict(line=dict(color=DOWN, width=1), fillcolor=DOWN), name="Price",
                                 showlegend=False), row=1, col=1)
    for k, c_, nm_ in (("sma50", WARN, "SMA 50"), ("sma200", ACCENT, "SMA 200")):
        y = ser(s[k])
        if y.notna().sum() > 5:
            fig.add_trace(go.Scatter(x=d.index, y=y, mode="lines", line=dict(color=c_, width=1.6), name=nm_), row=1, col=1)
    # Ausbruch / Retest markieren
    full_idx = pd.DatetimeIndex(tech["series"]["rsi"].index)
    try:
        full_idx = full_idx.tz_localize(None)
    except (TypeError, AttributeError):
        pass
    if rt:
        for key_, txt_, yv, c_ in (("b", "Breakout" if rt["dir"] == "up" else "Breakdown", "hi", "#6EE7B7"),
                                   ("rt", "Retest held", "lo", "#C4B5FD")):
            j = rt.get(key_)
            if j is None or j >= len(full_idx):
                continue
            x_ = full_idx[j]
            if x_ < d.index[0]:
                continue
            yy = float(d["High"].get(x_, rt["hi"])) if yv == "hi" else float(d["Low"].get(x_, rt["lo"]))
            fig.add_annotation(x=x_, y=yy, text=f"<b>{txt_}</b>", showarrow=True, arrowhead=0, arrowcolor=c_,
                               ax=0, ay=-34 if yv == "hi" else 34, font=dict(size=11, color=c_),
                               bgcolor="rgba(10,11,13,.85)", bordercolor=c_, borderpad=3, row=1, col=1)
    last = float(d["Close"].iloc[-1])
    fig.add_annotation(x=1.0, xref="x domain", y=last, yref="y", text=f"<b>{last:,.2f}</b>", showarrow=False,
                       xanchor="left", font=dict(size=11, color="#0A0B0D"), bgcolor="#ECEEF1", borderpad=3)
    # RSI
    r_ = ser(s["rsi"])
    fig.add_hrect(y0=30, y1=70, fillcolor="rgba(167,139,250,.07)", line_width=0, row=2, col=1)
    fig.add_hline(y=70, line=dict(color="rgba(248,113,113,.55)", dash="dash", width=1), row=2, col=1)
    fig.add_hline(y=30, line=dict(color="rgba(52,211,153,.55)", dash="dash", width=1), row=2, col=1)
    fig.add_trace(go.Scatter(x=d.index, y=r_, mode="lines", line=dict(color=LILAC, width=1.7), name="RSI 14",
                             showlegend=False), row=2, col=1)
    dv = tech.get("div")
    if dv and dv["i1"] < len(full_idx) and full_idx[dv["i1"]] >= d.index[0]:
        xs = [full_idx[dv["i1"]], full_idx[min(dv["i2"], len(full_idx) - 1)]]
        fig.add_trace(go.Scatter(x=xs, y=[dv["o1"], dv["o2"]], mode="lines+markers",
                                 line=dict(color="#FCA5A5" if dv["side"] == "bear" else "#6EE7B7", width=1.5, dash="dot"),
                                 marker=dict(size=6), name=dv["name"], showlegend=False), row=2, col=1)
    # MACD
    h_ = ser(s["hist"])
    fig.add_trace(go.Bar(x=d.index, y=h_, marker_color=[("rgba(52,211,153,.6)" if v >= 0 else "rgba(248,113,113,.6)")
                                                       if v == v else "rgba(0,0,0,0)" for v in h_],
                         name="Histogram", showlegend=False), row=3, col=1)
    fig.add_trace(go.Scatter(x=d.index, y=ser(s["macd"]), mode="lines", line=dict(color=ACCENT, width=1.6), name="MACD",
                             showlegend=False), row=3, col=1)
    fig.add_trace(go.Scatter(x=d.index, y=ser(s["sig"]), mode="lines", line=dict(color=WARN, width=1.4), name="Signal",
                             showlegend=False), row=3, col=1)
    _layout(fig, 640, legend=True, margin=dict(l=6, r=64, t=30, b=6))
    fig.update_layout(xaxis_rangeslider_visible=False, bargap=0.25, hovermode="x unified",
                      legend=dict(orientation="h", yanchor="bottom", y=1.01, x=0, font=dict(size=11)))
    fig.update_yaxes(range=[ymin, ymax], row=1, col=1)
    fig.update_yaxes(range=[0, 100], tickvals=[30, 70], row=2, col=1)
    fig.update_xaxes(rangebreaks=_rangebreaks(d.index))
    for i, t_ in ((2, "RSI 14"), (3, "MACD 12·26·9")):
        fig.add_annotation(x=0.005, xref="x domain", y=1.0, yref=f"y{i} domain", text=f"<b>{t_}</b>", showarrow=False,
                           xanchor="left", yanchor="top", font=dict(size=11, color=LILAC if i == 2 else "#8FB0FF"),
                           bgcolor="rgba(10,11,13,.6)")
    return fig


def _sb_gauge(v):
    """Halbkreis-Tacho für den RSI (0–30 grün, 30–70 violett, 70–100 rot)."""
    if not en._ok(v):
        return ""
    th = math.pi - max(0.0, min(100.0, v)) / 100 * math.pi
    x, y = 75 + 48 * math.cos(th), 75 - 48 * math.sin(th)
    return ('<svg viewBox="0 0 150 84" width="128" height="72" role="img" aria-label="RSI gauge">'
            '<path d="M15 75A60 60 0 0 1 39.7 26.5" fill="none" stroke="#34D399" stroke-width="10"/>'
            '<path d="M39.7 26.5A60 60 0 0 1 110.3 26.5" fill="none" stroke="#6D5BB8" stroke-width="10"/>'
            '<path d="M110.3 26.5A60 60 0 0 1 135 75" fill="none" stroke="#F87171" stroke-width="10"/>'
            f'<path d="M75 75L{x:.1f} {y:.1f}" stroke="#ECEEF1" stroke-width="3" stroke-linecap="round"/>'
            '<circle cx="75" cy="75" r="6" fill="#ECEEF1"/></svg>')


def _sb_tech(sym, d, sb, lvl):
    tech = sb.get("tech")
    px = sb.get("_px")
    if not tech or px is None:
        H(_sb_card('<div class="sb-h">No chart data</div><div class="sb-txt" style="margin-top:6px;color:#A3ABB8">The '
                   'technical picture needs at least 80 daily candles of real prices — they did not come back for this '
                   'symbol right now.</div>'))
        return
    dec = pdec(sym, d["last"])
    c1, c2 = st.columns([2.3, 1], gap="medium")
    with c1:
        with st.container(key="sb_chartcard"):
            H(f'<div style="display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 12px"><span class="sb-h">Price, zones '
              f'&amp; momentum</span><span class="sb-k">Daily candles · last {250 if lvl == "Detailed" else 130} sessions · '
              f'zones from swing highs / lows weighted by touches, volume and recency</span></div>')
            plot(_sb_chart(px, tech, lvl), key="sb_chart")
            pat, dv = tech.get("pattern"), tech.get("div")
            if pat or dv:
                bits = []
                if pat:
                    bits.append(f'{pat["name"].lower()} ({pat["note"]})')
                if dv:
                    bits.append(dv["name"].lower() + " on the RSI")
                H(f'<div class="sb-alert">{_sbi("alert", WARN, 20)}<div class="sb-txt"><b style="color:{WARN}">'
                  f'Pattern spotted:</b> {esc("; ".join(bits))}.</div></div>')
    with c2:
        rows = ""
        for lv in tech["levels"]:
            role = lv["role"]
            sw = {"res": ("#F87171", ""), "sup": ("#34D399", ""), "retest": ("#A78BFA", ""), "now": ("#ECEEF1", ""),
                  "ma": (WARN if lv["name"] == "SMA 50" else ACCENT, "line")}.get(role, (SOFT, ""))
            mark = (f'<span class="sb-sw" style="background:{sw[0]};height:{3 if sw[1] == "line" else 12}px"></span>')
            zone_ = (f'{tr(lv["lo"], dec)}–{tr(lv["hi"], dec)}' if abs(lv["hi"] - lv["lo"]) > 1e-9 else tr(lv["lo"], dec))
            dist = "—" if role == "now" else pct(lv["dist"], 1)
            dcol = SOFT if role in ("now", "ma") else ("#FCA5A5" if lv["dist"] > 0 else "#6EE7B7")
            bg = 'background:rgba(236,238,241,.06);' if role == "now" else ""
            nmx = lv["name"] + (" · " + ("held" if lv.get("status") == "held" else "untested")
                                if role == "retest" else "")
            tch = (f' <span class="sb-k">{lv["touches"]}×</span>' if lvl == "Detailed" and lv.get("touches") else "")
            rows += (f'<tr><th scope="row" style="{bg}"><span style="display:inline-flex;align-items:center;gap:8px;'
                     f'font-weight:{800 if role == "now" else 600};color:{"#C4B5FD" if role == "retest" else "#ECEEF1"}">'
                     f'{mark}{esc(nmx)}</span>{tch}</th>'
                     f'<td class="mono" style="text-align:right;white-space:nowrap;font-size:12.5px;{bg}">{zone_}</td>'
                     f'<td class="mono" style="text-align:right;color:{dcol};{bg}">{dist}</td></tr>')
        H(_sb_card(f'<div class="sb-row" style="align-items:baseline;margin-bottom:6px"><span class="sb-h" style="flex:1">'
                   f'Levels &amp; zones</span><span class="sb-k">from {tr(d["last"], dec)}</span></div>'
                   f'<table class="sb-t"><thead><tr><th scope="col" style="width:42%">Level</th><th scope="col" '
                   f'style="width:38%;text-align:right">Zone</th><th scope="col" style="width:20%;text-align:right">Away</th>'
                   f'</tr></thead><tbody>{rows}</tbody></table>', 'style="margin-bottom:16px"'))
        m_ = tech["macd"]
        mcol = {"Strong": UP, "Recovering": "#67E8F9", "Cooling": WARN, "Weak": DOWN}.get(tech["mom"], SOFT)
        zl_ = ("above" if m_["above0"] and m_["sig"] > 0 else "below" if (not m_["above0"]) and m_["sig"] < 0
               else "around")
        mtxt = (f'MACD {"above" if m_["dir"] == "up" else "below"} its signal'
                + ((" since today" if m_["ago"] == 0 else f' for {m_["ago"]} days') if m_["ago"] is not None else "")
                + f'; both lines {zl_} zero' + (" — histogram rising." if m_["rising"] else "."))
        rsi_txt = (f'Peaked at {tech["rsi_max40"]:.0f} in the last 2 months.' if en._ok(tech.get("rsi_max40")) else "")
        rs = tech.get("rs")
        rs_html = ""
        if en._ok(rs):
            w_ = max(4.0, min(100.0, 50 + rs * 1.5))
            rs_html = (f'<div><div style="display:flex;justify-content:space-between;align-items:baseline"><span class="sb-k">'
                       f'Relative strength vs S&amp;P 500 · 3M</span><span class="mono" style="font-weight:700;color:'
                       f'{col(rs)}">{pct(rs, 1)}</span></div><div class="sb-gbar" style="margin-top:6px;display:block">'
                       f'<i style="width:{w_:.0f}%;background:{col(rs)}"></i></div></div>')
        extra = ""
        if lvl == "Detailed":
            extra = ('<div style="display:flex;flex-wrap:wrap;gap:8px">'
                     + "".join(f'<span class="sb-m">{esc(k_)} <b>{esc(v_)}</b></span>' for k_, v_ in (
                         ("ATR 14", f'{tech["atr_pct"]:.1f}% / day' if en._ok(tech.get("atr_pct")) else ""),
                         ("Volume 5d vs 50d", f'{tech["vol_ratio"]:.1f}×' if en._ok(tech.get("vol_ratio")) else ""),
                         ("SMA 50", tr(tech["sma50"], dec) if en._ok(tech["sma50"]) else ""),
                         ("SMA 200", tr(tech["sma200"], dec) if en._ok(tech["sma200"]) else "")) if v_)
                     + '</div>')
        H(_sb_card(f'<div class="sb-row" style="align-items:center;margin-bottom:10px"><span class="sb-h" style="flex:1">'
                   f'Momentum</span><span class="sb-pill" style="background:{mcol}22;color:{mcol}">{esc(tech["mom"])}</span>'
                   f'</div><div class="sb-row" style="align-items:center;gap:14px;margin-bottom:12px">{_sb_gauge(tech["rsi"])}'
                   f'<div style="min-width:0"><div style="display:flex;align-items:baseline;gap:8px"><span class="mono" '
                   f'style="font-size:30px;font-weight:700">{tr(tech["rsi"], 0)}</span><span class="sb-k">RSI 14 · '
                   f'{esc(tech["rsi_lbl"].lower())}</span></div><div class="sb-txt" style="font-size:13px;color:#A3ABB8">'
                   f'{esc(rsi_txt)}</div></div></div><div class="sb-mac"><span class="sb-eyb" style="color:#8FB0FF">MACD</span>'
                   f'<div class="sb-txt" style="font-size:13px">{esc(mtxt)}</div></div>{rs_html}{extra}',
                   'style="display:flex;flex-direction:column;gap:12px"'))
    # --- Kurzfassung, Checkliste, Setup
    st_ = tech["setup"]
    scol = {"Setup ready": UP, "Wait": WARN, "Avoid": DOWN}.get(st_["status"], SOFT)
    a = _sb_card(_sb_title("spark", "#8FB0FF", ACC_BG, "What the chart says") + "".join(
        f'<div class="sb-row" style="gap:10px;margin-bottom:9px"><span class="mono" style="color:#8FB0FF;font-weight:700">'
        f'{i + 1}</span><span class="sb-txt">{esc(x)}</span></div>' for i, x in enumerate(tech["lines"][:4])))

    def ck(ok, txt):
        return (f'<div class="sb-row" style="gap:8px;margin-bottom:8px">{_sbi("check" if ok else "x", UP if ok else DOWN, 18, 2.5)}'
                f'<span class="sb-txt">{esc(txt)}</span></div>')
    b_ = _sb_card('<div class="sb-h" style="margin-bottom:10px">Trend checklist</div>'
                  + "".join(ck(ok, txt) for ok, txt in tech["checks"]))
    c_ = _sb_card(f'<div class="sb-row" style="align-items:center;margin-bottom:10px"><span class="sb-h" style="flex:1">'
                  f'Pulse setup check</span><span class="sb-pill" style="background:{scol}22;color:{scol}">'
                  f'{esc(st_["status"])}</span></div>' + "".join(ck(ok, txt) for ok, txt in st_["items"])
                  + f'<div class="sb-k" style="font-size:12.5px;line-height:1.45;margin-top:4px">{esc(st_["note"])} '
                  f'Your 2026/27 rules, simplified · educational only — not investment advice.</div>')
    H(f'<div class="sb-g3" style="margin-top:16px">{a}{b_}{c_}</div>')


def _sb_news_fig(intra, items, daily=None):
    """Kurs (Stundenkerzen der letzten ~10 Tage, sonst Tagesschluss) mit nummerierten Nachrichten-Punkten."""
    if intra is not None and len(intra):
        s = intra["Close"].astype(float)
        try:
            s.index = pd.DatetimeIndex(s.index).tz_convert(md.TZ).tz_localize(None)
        except (TypeError, AttributeError):
            try:
                s.index = pd.DatetimeIndex(s.index).tz_localize(None)
            except (TypeError, AttributeError):
                pass
        s = s[s.index >= s.index[-1] - pd.Timedelta(days=10)]
        hourly = True
    elif daily is not None and len(daily):
        s = daily["Close"].astype(float).tail(30)
        try:
            s.index = pd.DatetimeIndex(s.index).tz_localize(None)
        except (TypeError, AttributeError):
            pass
        hourly = False
    else:
        return None
    if len(s) < 5:
        return None
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=s.index, y=s.values, mode="lines", line=dict(color=ACCENT, width=2), fill="tozeroy",
                             fillcolor="rgba(91,140,255,.10)", name="Price", hovertemplate="%{y:,.2f}<extra></extra>"))
    xs, ys, cs, tx = [], [], [], []
    for it in items:
        if not it.get("ts"):
            continue
        t_ = pd.Timestamp(it["ts"], unit="s", tz="UTC").tz_convert(md.TZ).tz_localize(None)
        if not hourly:
            t_ = t_.normalize()
        pos = s.index.searchsorted(t_, side="right") - 1
        if pos < 0:
            continue
        xs.append(s.index[pos])
        ys.append(float(s.iloc[pos]))
        cs.append(UP if it.get("sent", 0) > 0 else DOWN if it.get("sent", 0) < 0 else "#C4CAD4")
        tx.append(str(it["_n"]))
    lo, hi = float(s.min()), float(s.max())
    pad = (hi - lo) * 0.18 or 1
    if xs:
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="markers+text", text=tx, textposition="middle center",
                                 textfont=dict(size=11, color="#0A0B0D", family="JetBrains Mono, monospace"),
                                 marker=dict(size=21, color=cs, line=dict(color="#0A0B0D", width=2)), name="News",
                                 hoverinfo="skip"))
    _layout(fig, 250, margin=dict(l=6, r=8, t=10, b=6))
    fig.update_yaxes(range=[lo - pad * 0.6, hi + pad], side="right")
    fig.update_xaxes(rangebreaks=_rangebreaks(s.index, intraday=hourly))
    return fig


def _sb_news(sym, nm, d, sb, lvl, mp):
    nw = (mp or {}).get("news") or {}
    soc = (mp or {}).get("social") or {}
    now = time.time()
    items = [i for i in (nw.get("items") or []) if i.get("title")]
    wk = [i for i in items if i.get("ts") and now - i["ts"] <= 7 * 86400]
    titles = tuple(i["title"] for i in sorted(wk or items, key=lambda x: -x.get("ts", 0))[:14])
    # --- Zusammenfassung + Stimmung
    sm = _sb_news_lines(sym, nm, titles) if titles else {"lines": [], "via": ""}
    left = _sb_title("spark", WARN, WARN_BG, "This week in 3 lines",
                     f'{"Pulse AI summary" if sm.get("via") else "Newest headline per topic"} of {len(wk) or len(items)} '
                     f'stories · last 7 days')
    if titles:
        tcol = {"Earnings": "#34D399", "Analysts": "#8FB0FF", "Deals": "#67E8F9", "Products": "#C4B5FD",
                "Regulation": "#FDA4AF", "Market": "#F5B544", "Insiders": "#FDBA74"}
        for i, (a, b_) in enumerate(sm["lines"]):
            c_ = tcol.get(a, SB_PAL[i % 8])
            left += (f'<div class="sb-row" style="gap:14px;margin-bottom:10px;align-items:baseline"><span class="sb-eyb" '
                     f'style="color:{c_};width:104px;flex:none">{esc(a)}</span><span class="sb-txt" style="font-size:15px">'
                     f'{esc(b_)}</span></div>')
        th = {}
        for t_ in titles:
            k_ = _sb_theme(t_)
            if k_ != "Other":
                th[k_] = th.get(k_, 0) + 1
        if th:
            left += '<div style="display:flex;flex-wrap:wrap;gap:6px">' + "".join(
                f'<span class="sb-pill" style="background:{tcol.get(k_, SOFT)}1F;color:{tcol.get(k_, SOFT)}">{esc(k_)} · {v_}</span>'
                for k_, v_ in sorted(th.items(), key=lambda x: -x[1])) + '</div>'
    else:
        left += '<div class="sb-txt" style="color:#A3ABB8">No stories about this company in the last 7 days.</div>'
    b_n, r_n, n_n = int(nw.get("bull") or 0), int(nw.get("bear") or 0), int(nw.get("neutral") or 0)
    tot = max(1, b_n + r_n + n_n)
    lab = nw.get("label") or "Not enough news"
    mood = {"Bullish": ("Mostly positive", UP, UP_BG), "Bearish": ("Mostly negative", DOWN, DOWN_BG),
            "Neutral": ("Mixed", WARN, WARN_BG)}.get(lab, ("Not enough news", SOFT, NEU_BG))
    right = (f'<div class="sb-mood" style="--mc:{mood[1]};background:{mood[2]}"><div class="sb-k">News mood · 7 days</div>'
             f'<div style="font-size:26px;font-weight:800;color:{mood[1]};line-height:1.1">{esc(mood[0])}</div>'
             f'<div class="sb-mix" style="height:10px"><div style="width:{b_n / tot * 100:.0f}%;background:#34D399"></div>'
             f'<div style="width:{n_n / tot * 100:.0f}%;background:#6B7280"></div><div style="width:{r_n / tot * 100:.0f}%;'
             f'background:#F87171"></div></div><div class="sb-k" style="display:flex;gap:14px;flex-wrap:wrap">'
             f'<span><b class="mono" style="color:#34D399">{b_n}</b> positive</span><span><b class="mono" style="color:'
             f'{SOFT}">{n_n}</b> neutral</span><span><b class="mono" style="color:#F87171">{r_n}</b> negative</span></div>'
             + (f'<div class="sb-k">{int(nw.get("n24") or 0)} stories in the last 24 h'
                + (f' · {nw["velocity"]:.1f}× the usual pace' if en._ok(nw.get("velocity")) else "") + '</div>')
             + '</div>')
    lc_ = _sb_card(left, "style='flex:1.6 1 520px'")
    H(f'<div class="sb-split" style="margin-bottom:16px">{lc_}'
      f'<div style="flex:1 1 300px;display:flex;min-width:0">{right}</div></div>')
    # --- Nachrichten + Kurs, X
    c1, c2 = st.columns([1.5, 1], gap="medium")
    nshow = 6 if lvl == "Simple" else 16
    shown = sorted(items, key=lambda x: (-(abs(x.get("s", 0)) * (1 + 0.3 * len(x.get("also") or []))),
                                         -x.get("ts", 0)))[:nshow]
    shown = sorted(shown, key=lambda x: x.get("ts", 0))
    for i, it in enumerate(shown):
        it["_n"] = i + 1
    with c1:
        with st.container(key="sb_newscard"):
            H(f'<div style="display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 12px"><span class="sb-h">News vs price'
              f'</span><span class="sb-k">Hourly prices · the numbers match the stories below</span></div>')
            fig = _sb_news_fig(_sb_intraday(sym), shown, sb.get("_px"))
            if fig is not None:
                plot(fig, key="sb_newsfig")
            cards = ""
            for it in sorted(shown, key=lambda x: -x.get("ts", 0)):
                sc = it.get("sent", 0)
                c_ = UP if sc > 0 else DOWN if sc < 0 else "#C4CAD4"
                tag = ("Positive", "rgba(52,211,153,.14)", "#6EE7B7") if sc > 0 else (
                    ("Negative", "rgba(248,113,113,.14)", "#FCA5A5") if sc < 0 else ("Neutral", NEU_BG, SOFT))
                imp_ = abs(it.get("s", 0)) + 0.15 * len(it.get("also") or [])
                imp = "High impact" if imp_ >= 0.55 else "Medium impact" if imp_ >= 0.25 else "Low impact"
                when = pd.Timestamp(it["ts"], unit="s", tz="UTC").tz_convert(md.TZ).strftime("%b %d") if it.get("ts") else ""
                summ = _sb_first_sentence(it.get("summary"), 170)
                url = safe_url(it.get("url"))
                ttl = (f'<a class="sb-nt" href="{esc(url)}" target="_blank" rel="noopener">{esc(it["title"])}</a>' if url
                       else f'<span class="sb-nt">{esc(it["title"])}</span>')
                sty_ = f' style="border-color:{c_}55"' if imp == "High impact" else ""
                cards += (f'<div class="sb-nw"{sty_}>'
                          f'<div class="sb-num" style="background:{c_}">{it["_n"]}</div><div style="flex:1;min-width:0;'
                          f'display:flex;flex-direction:column;gap:4px"><div style="display:flex;flex-wrap:wrap;gap:6px;'
                          f'align-items:center"><span class="sb-k">{esc(it.get("source") or "")} · {esc(when)}</span>'
                          f'<span class="sb-pill sb-pill-s" style="background:{tag[1]};color:{tag[2]}">{tag[0]}</span>'
                          f'<span class="sb-pill sb-pill-s" style="background:{WARN_BG if imp == "High impact" else NEU_BG};'
                          f'color:{WARN if imp == "High impact" else SOFT}">{imp}</span>'
                          + (f'<span class="sb-pill sb-pill-s" style="background:{NEU_BG};color:{SOFT}">'
                             f'{esc(it.get("type") or "")}</span>'
                             if lvl == "Detailed" and it.get("type") not in (None, "", "News") else "")
                          + f'</div>{ttl}' + (f'<div class="sb-k" style="font-size:13px;line-height:1.4">{esc(summ)}</div>'
                                              if summ and summ.lower()[:40] != it["title"].lower()[:40] else "")
                          + '</div></div>')
            if cards:
                H(f'<div class="sb-ngrid">{cards}</div>')
            else:
                H('<div class="sb-txt" style="color:#A3ABB8;margin-top:8px">No fresh stories for this company.</div>')
            if lvl == "Detailed" and nw.get("sources"):
                okl = [v["name"] for v in nw["sources"].values() if v.get("ok")]
                H(f'<div class="sb-k" style="margin-top:10px">Sources answering: {esc(", ".join(okl) or "none")}</div>')
    with c2:
        with st.container(key="sb_xcard"):
            _sb_xcard(sym, nm, soc, lvl)


def _sb_xcard(sym, nm, soc, lvl):
    gx = md.grok_x(sym, nm, start=True)
    if gx.get("src") in ("real", "loading"):
        sub_ = f'${esc(sym)} · read by Grok (x_search) · last 48 h'
        if gx.get("src") == "real" and en._ok(gx.get("read")):
            sub_ += f' · {int(gx["read"])} posts'
    else:
        sub_ = f'${esc(sym)} · Reddit, StockTwits, X counts'
    head = ('<div class="sb-row" style="align-items:center;margin-bottom:12px"><div class="sb-xlogo">X</div>'
            '<div style="min-width:0"><div class="sb-h">What X is saying</div><div class="sb-k">'
            + sub_ + '</div></div></div>')
    if gx.get("src") == "loading":
        H(head)
        _sb_grok_poll(sym)
        return
    if gx.get("src") == "real" and gx.get("bull") is not None:
        bu, ne, be = gx["bull"], gx["neutral"] or 0.0, gx["bear"] or 0.0
        body = _sb_split(bu, ne, be)
        if gx.get("vs_usual"):
            body += (f'<div class="sb-mac"><span class="sb-eyb" style="color:{WARN}">Mentions</span><div class="sb-txt" '
                     f'style="font-size:13px">{esc(gx["vs_usual"].capitalize())}.</div></div>')
        if gx.get("summary"):
            body += f'<div class="sb-txt">{esc(gx["summary"])}</div>'
        if gx.get("themes"):
            body += '<div style="display:flex;flex-wrap:wrap;gap:6px">' + "".join(
                f'<span class="sb-pill" style="background:{SB_PAL[i % 8]}22;color:{SB_PAL[i % 8]}">'
                f'#{esc(t.replace(" ", "").lower())}</span>'
                for i, t in enumerate(gx["themes"])) + '</div>'
        posts = gx.get("top") or []
        if posts:
            body += '<div class="sb-eyb" style="color:#8D96A5">Most-shared posts, summarised</div>'
            for p_ in posts[:(4 if lvl == "Detailed" else 3)]:
                pc = UP if p_["side"].startswith("bull") else DOWN if p_["side"].startswith("bear") else MUT
                body += (f'<div class="sb-row" style="gap:10px"><div class="sb-av" style="border-color:{pc};background:{pc}2E">'
                         f'</div><div style="min-width:0;display:flex;flex-direction:column;gap:2px"><div class="sb-k">'
                         f'{esc(p_["handle"])}</div><div class="sb-txt" style="font-size:14px">{esc(p_["summary"])}</div>'
                         f'<a class="lnk" style="font-size:12px" href="{esc(safe_url(p_["url"]))}" target="_blank" '
                         f'rel="noopener">Open on X ↗</a></div></div>')
        H(head + f'<div style="display:flex;flex-direction:column;gap:14px">{body}</div>' + _SB_X_NOTE)
        return
    # ohne Grok: Community-Zahlen (Reddit · StockTwits · X über Finnhub / Websuche)
    n = int(soc.get("n") or 0)
    body = ""
    if n >= 5:
        tot = max(1, int(soc.get("bull") or 0) + int(soc.get("bear") or 0) + int(soc.get("neutral") or 0))
        body += _sb_split(soc.get("bull", 0) / tot * 100, soc.get("neutral", 0) / tot * 100, soc.get("bear", 0) / tot * 100,
                          f'{n} posts')
    hy = soc.get("hype") or {}
    if en._ok(hy.get("x_last24h")):
        base = (hy.get("x_mentions") or 0) / 7.0
        if base > 0:
            body += (f'<div class="sb-mac"><span class="sb-eyb" style="color:{WARN}">Mentions</span><div class="sb-txt" '
                     f'style="font-size:13px">{hy["x_last24h"] / base:.1f}× the 7-day average on X today.</div></div>')
    for p_ in (soc.get("top") or [])[:(5 if lvl == "Detailed" else 3)]:
        pc = UP if p_.get("sent", 0) > 0 else DOWN if p_.get("sent", 0) < 0 else MUT
        url = safe_url(p_.get("url"))
        body += (f'<div class="sb-row" style="gap:10px"><div class="sb-av" style="border-color:{pc};background:{pc}2E"></div>'
                 f'<div style="min-width:0"><div class="sb-k">{esc(p_.get("src") or "")}</div><div class="sb-txt" '
                 f'style="font-size:14px">{esc(str(p_.get("title") or "")[:160])}</div>'
                 + (f'<a class="lnk" style="font-size:12px" href="{esc(url)}" target="_blank" rel="noopener">Open ↗</a>'
                    if url else "") + '</div></div>')
    why = gx.get("why") or ""
    hint = ""
    if why == "not connected":
        hint = ("Grok can read X live for every stock once the owner adds an xAI key (XAI_API_KEY) in the app's "
                "secrets." if is_owner() else "Live X analysis by Grok is not switched on in this app.")
    elif why:
        hint = f"Grok: {why}."
    if not body:
        body = '<div class="sb-txt" style="color:#A3ABB8">Not enough social posts about this stock right now.</div>'
    H(head + f'<div style="display:flex;flex-direction:column;gap:14px">{body}</div>'
      + (f'<div class="sb-k" style="margin-top:10px">{esc(hint)}</div>' if hint else "") + _SB_X_NOTE)


_SB_X_NOTE = ('<div class="sb-k" style="line-height:1.4;border-top:1px solid #1C1F25;padding-top:10px;margin-top:12px">'
              'Posts are opinions, not verified facts. Pulse shows them next to the numbers, never instead of them.</div>')


def _sb_split(bu, ne, be, extra=""):
    def num(v, c_, lab):
        return (f'<div><div class="mono" style="font-size:24px;font-weight:700;color:{c_}">{v:.0f}%</div>'
                f'<div class="sb-k">{lab}</div></div>')
    return (f'<div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px">'
            f'{num(bu, UP, "Bullish")}{num(ne, SOFT, "Neutral")}{num(be, DOWN, "Bearish")}</div>'
            f'<div class="sb-mix" style="height:10px"><div style="width:{bu:.0f}%;background:#34D399"></div>'
            f'<div style="width:{ne:.0f}%;background:#6B7280"></div><div style="width:{be:.0f}%;background:#F87171"></div></div>'
            + (f'<div class="sb-k">{esc(extra)}</div>' if extra else ""))


@st.fragment(run_every=4)
def _sb_grok_poll(sym):
    """Solange Grok liest: Platzhalter, alle 4 s nachfragen, danach die ganze Seite neu (Karte mit Ergebnis)."""
    if md.grok_x(sym, start=False).get("src") != "loading":
        st.rerun()
    H('<div class="sb-skel"><i></i><i></i><i style="width:70%"></i></div><div class="sb-k" style="margin-top:10px">'
      'Grok is reading X posts about this stock — usually 10–40 seconds.</div>')


def render_brief():
    """v5.67 (Besitzer): Stock Brief — „Search a stock“."""
    H(_SB_CSS)
    sym = ACTIVE
    c1, c2 = st.columns([3.3, 1], gap="medium", vertical_alignment="bottom")
    with c1:
        H('<div class="sb-eb">PULSE · STOCK BRIEF</div><div class="page-title" style="margin:2px 0 8px">Search a stock</div>')
        opts = list(md.NAMES)
        kw = dict(index=None, key="sb_q", on_change=_sb_pick, format_func=_wl_label, label_visibility="collapsed",
                  placeholder="Company name or ticker — e.g. NVIDIA, NVDA, Apple…")
        try:
            st.selectbox("Search a stock", opts, accept_new_options=True, **kw)
        except TypeError:
            st.selectbox("Search a stock", opts, **kw)
    with c2:
        lvl = seg("Detail level", ["Simple", "Detailed"], "sb_lvl", "Simple")
    msg = ss.pop("_sb_msg", None)
    if msg:
        st.toast(msg)
    rec = [t for t in (ss.get("sb_recent") or []) if t != sym][:6]
    H('<div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:2px 0 6px">'
      + ('<span class="sb-k">Recent</span>' + "".join(
          f'<a class="sb-chip" target="_self" href="{link(sym=t)}">{esc(t)}</a>' for t in rec) if rec else "")
      + '<span style="flex:1 1 12px"></span><span class="sb-k">Yahoo · SEC EDGAR · news feeds'
      + (' · X via Grok' if md.xai_key() else ' · Reddit / StockTwits') + '</span></div>')
    vt = (ss.get("vtype_ovr") or {}).get(sym) or ""
    ovr = tuple((ss.get("peer_ovr") or {}).get(sym) or ())
    token = md.tr_date_label(pd.Timestamp.now(tz=md.TZ)) + sym
    with st.spinner(f"Building the brief for {sym}…"):
        sb = sb_bundle(sym, token, ovr, vt)
    if not sb:
        H(_sb_card(f'<div class="sb-h">Nothing found for {esc(sym)}</div><div class="sb-txt" style="margin-top:6px;'
                   f'color:#A3ABB8">The data source did not answer for this symbol. Check the ticker or try again in a '
                   f'minute.</div>'))
        return
    if sb["d"].get("src") == "mock":
        st.error("Live company data is not reachable right now (the data source did not answer). The brief is only "
                 "built from real, current data — please try again in a few minutes.")
        return
    ss["sb_recent"] = [sym] + [t for t in (ss.get("sb_recent") or []) if t != sym][:7]
    b = value_bundle(sym, token, ovr)
    sb = dict(sb, _px=(b or {}).get("px"))
    d = md.live_detail(sym, sb["d"])
    nm = _sb_hero(sym, d, sb)
    t1, t2 = st.columns([2.5, 1.5], gap="small", vertical_alignment="center")
    with t1:
        tab = seg("Brief tab", SB_TABS, "sb_tab", "Overview", fmt=lambda o: f"{SB_TAB_ICON[o]} {o}")
    with t2:
        a1, a2, a3 = st.columns([2.4, 1, 1.6], gap="small", vertical_alignment="center")
        with a1:
            if ai is not None:
                st.button(f"Ask Pulse AI about {sym}", key="sb_ai", type="primary", icon=":material/auto_awesome:",
                          on_click=_ai_open, args=(f"Explain {nm} ({sym}) for me from the Stock Brief: what the company "
                                                   f"does, its factor grades, the chart and the news — in simple words.",),
                          **_wkw(st.button))
        with a2:
            on_ = sym in ss.watchlist
            st.button("Watching" if on_ else "Watch", key="sb_wl", icon=":material/star:" if on_ else ":material/star_border:",
                      help="On your watchlist — click to remove" if on_ else "Add to your watchlist",
                      on_click=_sb_wl, args=(sym,), **_wkw(st.button))
        with a3:
            H(f'<div class="sb-links"><a class="lnk" target="_self" href="{link(sec="Valuation")}">Valuation →</a>'
              f'<a class="lnk" target="_self" href="{link(sec="Markets", f="chart")}">Chart →</a></div>')
    mp = None
    if tab in ("Overview", "News & X"):
        try:
            mp = md.get_market_pulse(sym)
        except Exception:
            mp = None
    try:      # Pulse AI liest mit
        gr_ = sb.get("grades") or {}
        ai_note("brief", f'Stock Brief of {nm} ({sym}): price {tr(d.get("last"))}; factor grades '
                + ", ".join(f'{r_["name"]} {r_["grades"][0]}' for r_ in gr_.get("rows") or [] if r_["grades"][0])
                + "; traits " + ", ".join(f'{t["name"]} {t["verdict"]}' for t in (sb.get("traits") or {}).get("traits") or [])
                + ("; chart: " + " ".join((sb.get("tech") or {}).get("lines") or []) if sb.get("tech") else ""))
    except Exception:
        pass
    if tab == "Overview":
        _sb_overview(sym, nm, d, sb, lvl, (mp or {}).get("news"))
    elif tab == "Fundamentals":
        _sb_fund(sym, nm, d, sb, lvl)
    elif tab == "Technicals":
        _sb_tech(sym, d, sb, lvl)
    else:
        _sb_news(sym, nm, d, sb, lvl, mp)
    H('<div class="sb-k" style="text-align:center;margin-top:18px">Educational only — not investment advice.</div>')


_SB_CSS = """<style>
.sb-eb{font:600 11px 'JetBrains Mono',ui-monospace,monospace;letter-spacing:.16em;color:#8FB0FF}
.sb-card{background:#111317;border:1px solid #22262D;border-radius:18px;padding:18px 20px;box-sizing:border-box;min-width:0}
.sb-g3{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:16px;margin-bottom:16px}
.sb-g4{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:16px;margin-bottom:16px}
.sb-g5{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin-top:14px}
.sb-split{display:flex;flex-wrap:wrap;gap:16px;align-items:stretch;margin-bottom:16px}
.sb-h{font-size:16px;font-weight:700;color:#ECEEF1;line-height:1.3}
.sb-k{font-size:12px;color:#8D96A5}
.sb-eyb{font-size:11px;font-weight:700;letter-spacing:.08em;text-transform:uppercase}
.sb-txt{font-size:14px;line-height:1.45;color:#D7DBE2}
.sb-row{display:flex;gap:12px;align-items:flex-start}
.sb-ic{width:36px;height:36px;border-radius:11px;display:flex;align-items:center;justify-content:center;flex:none}
.sb-pill{display:inline-flex;align-items:center;gap:6px;padding:4px 10px;border-radius:999px;font-size:12px;font-weight:600;
  white-space:nowrap}
.sb-pill-s{padding:2px 8px}
.sb-pill-o{background:#0C0D10;color:#D7DBE2;border:1px solid #2A2F37}
.sb-chip{display:inline-flex;align-items:center;height:30px;padding:0 11px;border-radius:9px;border:1px solid #2A2F37;
  background:#0E1013;color:#C4CAD4!important;font:600 12px 'JetBrains Mono',monospace;text-decoration:none!important}
.sb-chip:hover{border-color:#5B8CFF;color:#FFFFFF!important}
.sb-hero{position:relative;overflow:hidden;border-radius:20px;border:1px solid #22262D;padding:22px 26px;margin:6px 0 14px;
  background:radial-gradient(640px 240px at 6% 0%,var(--bc2,rgba(91,140,255,.2)),rgba(0,0,0,0) 70%),
  radial-gradient(520px 220px at 96% 100%,rgba(91,140,255,.16),rgba(0,0,0,0) 70%),#111317;display:flex;flex-wrap:wrap;
  align-items:center;gap:18px 36px}
.sb-hero .av{border-radius:18px!important}
.sb-name{font-family:'Playfair Display','Didot','Bodoni 72',Georgia,serif;font-size:44px;font-weight:700;line-height:1.02;
  color:#FFFFFF;letter-spacing:-.01em}
.sb-tick{font-size:12px;color:#C4CAD4;border:1px solid #2E333B;border-radius:6px;padding:2px 8px}
.sb-price{font-size:40px;font-weight:700;letter-spacing:-.02em;color:#ECEEF1}
.sb-stat{font-size:20px;font-weight:700;color:#ECEEF1}
.sb-rng{position:relative;height:8px;margin:8px 0 6px;border-radius:4px;background:linear-gradient(90deg,#F87171,#F5B544 50%,#34D399)}
.sb-rng i{position:absolute;top:-4px;width:4px;height:16px;border-radius:2px;background:#FFFFFF;margin-left:-2px}
.sb-rng-l{display:flex;justify-content:space-between;font-size:12px;color:#A3ABB8}
.sb-tbar{position:relative;height:6px;margin:10px 0 4px;border-radius:3px;background:#22262D}
.sb-tbar i{position:absolute;top:-4px;width:3px;height:14px;border-radius:2px;margin-left:-1px}
.sb-g{display:inline-flex;align-items:center;justify-content:center;min-width:40px;height:26px;padding:0 6px;border-radius:8px;
  font:700 13px 'JetBrains Mono',monospace;box-sizing:border-box}
.sb-g.fAp{background:#047857;color:#FFFFFF}.sb-g.fA{background:#34D399;color:#052E1C}.sb-g.fB{background:#A3E635;color:#1A2E05}
.sb-g.fC{background:#FACC15;color:#3A2A00}.sb-g.fD{background:#FB923C;color:#3B1500}.sb-g.fF{background:#F87171;color:#3B0A0A}
.sb-g.oA{color:#34D399;border:1px solid rgba(52,211,153,.45)}.sb-g.oB{color:#BEF264;border:1px solid rgba(190,242,100,.4)}
.sb-g.oC{color:#FACC15;border:1px solid rgba(250,204,21,.4)}.sb-g.oD{color:#FDBA74;border:1px solid rgba(251,146,60,.45)}
.sb-g.oF{color:#FCA5A5;border:1px solid rgba(248,113,113,.45)}
.sb-t{width:100%;border-collapse:separate!important;border-spacing:0;border:0!important;margin:0!important}
.sb-t tr,.sb-t thead{border:0!important;background:transparent}
.sb-t th,.sb-t td{padding:9px 8px;border:0!important;border-bottom:1px solid #1C1F25!important;font-size:13.5px;text-align:left;
  vertical-align:middle;color:#ECEEF1;background:transparent}
.sb-t thead th{color:#8D96A5;font-size:12px;font-weight:600}
.sb-t tbody tr:last-child th,.sb-t tbody tr:last-child td{border-bottom:0!important}
.sb-m{display:inline-flex;align-items:baseline;gap:6px;padding:6px 10px;border-radius:10px;background:#0C0D10;
  border:1px solid #1C1F25;font-size:12px;color:#A3ABB8}
.sb-m b{font-family:'JetBrains Mono',monospace;color:#ECEEF1;font-size:13px}
.sb-bar{display:flex;gap:4px}.sb-bar span{flex:1;height:5px;border-radius:3px;background:#22262D}
.sb-bb{background:var(--b);border:1px solid var(--l);border-radius:12px;padding:12px 14px;margin-bottom:10px}
.sb-bb .sb-txt{margin-top:3px}
.sb-mix{display:flex;height:12px;border-radius:6px;overflow:hidden;gap:2px}
.sb-prod{display:flex;flex-direction:column;gap:8px;padding:14px;border-radius:14px;min-width:0}
.sb-pic{width:58px;height:58px;border-radius:16px;display:flex;align-items:center;justify-content:center}
.sb-gbar{flex:1;display:inline-block;height:6px;border-radius:3px;background:#22262D;min-width:40px}
.sb-gbar i{display:block;height:6px;border-radius:3px}
.sb-sw{display:inline-block;width:12px;border-radius:3px}
.sb-alert{display:flex;gap:12px;align-items:center;padding:12px 14px;border-radius:12px;background:rgba(245,181,68,.08);
  border:1px solid rgba(245,181,68,.3);margin-top:6px}
.sb-mac{display:flex;gap:10px;align-items:flex-start;padding:10px 12px;border-radius:12px;background:#0C0D10;border:1px solid #1C1F25}
.sb-mac .sb-eyb{flex:none;padding-top:2px}
.sb-mood{flex:1;display:flex;flex-direction:column;gap:10px;padding:18px;border-radius:18px;border:1px solid #22262D;
  box-sizing:border-box;min-width:0}
.sb-ngrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:10px;margin-top:6px}
.sb-nw{display:flex;gap:12px;align-items:flex-start;padding:12px 14px;border-radius:14px;background:#0C0D10;
  border:1px solid #1C1F25;min-width:0}
.sb-nt{font-size:15px;font-weight:600;line-height:1.35;color:#ECEEF1!important;text-decoration:none!important}
a.sb-nt:hover{color:#9DB8FF!important}
.sb-num{width:26px;height:26px;border-radius:50%;display:flex;align-items:center;justify-content:center;
  font:700 12px 'JetBrains Mono',monospace;color:#0A0B0D;flex:none}
.sb-xlogo{width:40px;height:40px;border-radius:11px;background:#000000;border:1px solid #2A2F37;display:flex;
  align-items:center;justify-content:center;font:800 19px 'Source Sans 3',sans-serif;color:#FFFFFF;flex:none}
.sb-av{width:30px;height:30px;border-radius:50%;border:2px solid;flex:none}
.sb-links{display:flex;gap:14px;justify-content:flex-end;flex-wrap:wrap;font-size:13px}
.sb-skel i{display:block;height:12px;border-radius:6px;margin:10px 0;background:linear-gradient(90deg,#16191E,#22262D,#16191E);
  background-size:200% 100%;animation:sbsk 1.4s linear infinite}
@keyframes sbsk{from{background-position:200% 0}to{background-position:-200% 0}}
@media (prefers-reduced-motion: reduce){.sb-skel i{animation:none}}
.st-key-sb_chartcard,.st-key-sb_newscard,.st-key-sb_xcard{background:#111317;border:1px solid #22262D;border-radius:18px;
  padding:16px 18px;box-sizing:border-box}
.st-key-sb_wl button{min-height:44px;width:44px}
.st-key-sb_ai button{min-height:44px;border-radius:12px;font-weight:700}
@media (max-width:760px){.sb-name{font-size:32px}.sb-price{font-size:32px}.sb-hero{padding:18px}}
@media (max-width:1100px){
[data-testid="stHorizontalBlock"]:has(.st-key-sb_chartcard),[data-testid="stHorizontalBlock"]:has(.st-key-sb_newscard){flex-wrap:wrap}
[data-testid="stHorizontalBlock"]:has(.st-key-sb_chartcard)>[data-testid="stColumn"],
[data-testid="stHorizontalBlock"]:has(.st-key-sb_newscard)>[data-testid="stColumn"]{flex:1 1 100%!important;width:100%!important;
  min-width:100%!important}}
</style>"""


def main():
    if not auth_valid():
        render_auth()
        return
    if not ss.get("_prof_loaded"):      # yeni oturum: hesabın kayıtlı ayarları (her cihazda aynı)
        _profile_load(ss.auth["user"])
        if ss.pop("_reopen", False):    # v5.8: en son açık olan bölüme dön
            st.rerun()
    ss.auth["last"] = time.time()           # hareketsizlik süresi sıfırlanır
    # v5.49: Seitenwechsel ohne Reload behält die Sitzung — die Suche vom vorigen Klick wird beim Wechsel geleert
    nav_sig_ = (SEC, ACTIVE, FX, OPP, AIP, SECTOR)
    if ss.get("_nav_sig") not in (None, nav_sig_) and ss.get("q"):
        ss["q"] = ""
    ss["_nav_sig"] = nav_sig_
    ss["_ai_notes"] = {}                     # v5.59: Pulse AI — die Seite trägt ihre Werte neu ein (ai_note)
    browser_vault()                          # v5.12: Browser-Sicherung (erst lesen + prüfen, dann schreiben)
    # v5.49: interne Links ohne Seiten-Reload; v5.57: dazu GSAP-Animationen, Scroll-Reveal, Lenis (ein iframe)
    # v5.59: + Lage des Pulse-AI-Panels neben der Seitenleiste
    components.html(_NAV_JS + _FX_JS + _AI_JS, height=0)
    components.html(getattr(ch, "NOKBD_JS", _RO_JS), height=0)   # v5.16: Markets-Filter ohne Tastatur (iPad)
    if ss.pop("_cred_store", False):
        components.html(_CRED_STORE_JS, height=0)
    boot = st.empty() if ss.pop("_boot", False) else None
    if boot is not None:
        boot.markdown(LOADING_HTML, unsafe_allow_html=True)     # sayfa hesaplanırken açılış ekranı
    try:
        _demo_actions()          # v4.3: demo / bot linkleri (çıkar, kapat, durdur, sil)
        notify_live()            # yeni bildirimler zil sayacına başlık çizilmeden önce girsin
        render_header()
        if ss.get("_vault_toast"):
            st.toast(ss.pop("_vault_toast"))
        render_vault_prompt()    # v5.12: Browser-Kopie aus der Zeit vor einem Server-Reset → Nutzer entscheidet
        _cap = {"parts": [], "n": 0}               # v5.60: Pulse AI liest die Karten dieser Seite mit (H())
        ss["_ai_cap"], ss["_ai_seen"] = _cap, _cap["parts"]
        {"Markets": render_piyasalar, "Stock Brief": render_brief, "Valuation": render_value, "Long Term": render_longterm,
         "Short Term": render_short, "Demo": render_demo, "Backtest": render_backtest,
         "Forex & News": render_forex}[SEC]()
        ss["_ai_cap"] = None
        render_footer()
        try:                     # v5.59: Pulse AI — fester Platz neben der Seitenleiste (Fehler bricht die Seite nicht)
            ai_panel()
        except Exception:
            pass
    finally:
        if boot is not None:
            boot.empty()




VT_COLOR = {"cyclical": WARN, "defensive": UP, "growth": ACCENT, "capital": VIOLET}
STATE_ICON = {"good": ("✓", UP), "bad": ("✕", DOWN), "flat": ("•", MUT)}


def _mon(x):
    try:
        return pd.Timestamp(x).strftime("%b %Y")
    except Exception:
        return "—"


def vtype_choice(b, sym):
    """Otomatik sınıflandırma + elle değiştirme (hisse başına saklanır)."""
    auto = b["cls"]["type"]
    opts = ["auto"] + list(en.VTYPE_ORDER)
    key = f"vt_{sym}"
    saved = (ss.get("vtype_ovr") or {}).get(sym, "auto")
    if key not in ss or ss.get(key) not in opts:
        ss[key] = saved if saved in opts else "auto"
    v = st.selectbox("Valuation model", opts, key=key,
                     format_func=lambda o: f"Auto — {en.VTYPES[auto]}" if o == "auto" else en.VTYPES[o])
    ov = dict(ss.get("vtype_ovr") or {})
    if v == "auto":
        ov.pop(sym, None)
    else:
        ov[sym] = v
    ss.vtype_ovr = dict(list(ov.items())[-60:])
    return auto if v == "auto" else v


def checks_html(rows):
    out = ""
    for r_ in rows:
        ic, c_ = STATE_ICON.get(r_["state"], STATE_ICON["flat"])
        note = f'<div class="muted small">{esc(r_["note"])}</div>' if r_.get("note") else ""
        out += (f'<div class="vrow"><span class="ic" style="color:{c_};background:{c_}1F">{ic}</span>'
                f'<span class="t">{esc(r_["name"])}{note}</span>'
                f'<span class="n" style="color:{TXT};font-family:ui-monospace,monospace;text-align:right">'
                f'{esc(r_["value"])}</span></div>')
    return out or '<div class="muted">Not enough data for these checks.</div>'


def cycle_fig(wk, timing, height=300):
    """Uzun dönem fiyat (log), geçmiş tepe/dipler ve sıradaki dönüş penceresi."""
    w = wk.tail(52 * 26)
    fig = go.Figure(go.Scatter(x=w.index, y=w.values, mode="lines", line=dict(color=SOFT, width=1.4),
                               name="Price", hovertemplate="%{x|%b %Y}: %{y:.2f}<extra></extra>"))
    piv = [p_ for p_ in (timing or {}).get("pivots", []) if pd.Timestamp(p_[0]) >= w.index[0]]
    for kind, col_, sym_ in (("peak", DOWN, "triangle-down"), ("trough", UP, "triangle-up")):
        pts = [p_ for p_ in piv if p_[2] == kind]
        if pts:
            fig.add_trace(go.Scatter(x=[pd.Timestamp(p_[0]) for p_ in pts], y=[p_[1] for p_ in pts],
                                     mode="markers", name=kind.capitalize() + "s",
                                     marker=dict(size=9, color=col_, symbol=sym_),
                                     hovertemplate=kind + " %{x|%b %Y}: %{y:.2f}<extra></extra>"))
    t = timing or {}
    for wkey, col_, lab in (("window", WARN, "next " + str(t.get("next_turn", "turn"))),
                            ("window_earnings", VIOLET, "earnings-path window")):
        win = t.get(wkey)
        if not win or (wkey == "window_earnings" and t.get("window")):
            continue
        fig.add_vrect(x0=pd.Timestamp(win[0]), x1=pd.Timestamp(win[1]) + pd.Timedelta(days=20),
                      fillcolor=rgba(col_, 0.18), line_width=0)
    if not t.get("window") and t.get("window_price"):
        win = t["window_price"]
        fig.add_vrect(x0=pd.Timestamp(win[0]), x1=pd.Timestamp(win[1]) + pd.Timedelta(days=20),
                      fillcolor=rgba(WARN, 0.14), line_width=0)
    fig.update_yaxes(type="log")
    fig.update_layout(legend=dict(orientation="h", y=1.12, x=0))
    return _layout(fig, height, legend=True, margin=dict(l=4, r=8, t=26, b=4))


@st.cache_data(ttl=600, show_spinner=False)
def _eq_prices(sym, daily):
    """v5.55: echte Schlusskurse für die Equity-Kurven-Rekonstruktion (stündlich, ältere Konten täglich); nie Beispieldaten."""
    try:
        df = md.get_history(sym) if daily else md.get_intraday(sym, "1mo", "60m")
        if df is None or not len(df) or df.attrs.get("src") != "real":
            return None
        s_ = df["Close"].astype(float)
        ix = pd.DatetimeIndex(s_.index)
        s_.index = ix.tz_localize("UTC") if ix.tz is None else ix.tz_convert("UTC")
        return s_
    except Exception:
        return None


def _demo_eq_series(acct, equity_now):
    """Fein gegliederte Equity-Kurve aus Trades + echten Kursen (bk.demo_equity_curve); None → Snapshots verwenden."""
    trs = acct.get("trades") or []
    if not trs:
        return None
    first = min(float(t.get("ts") or time.time()) for t in trs)
    daily = (time.time() - first) > 25 * 86400
    try:
        return bk.demo_equity_curve(acct, lambda s_: _eq_prices(s_, daily), equity_now)
    except Exception:
        return None


def yield_fig(divst, tnx_w, height=560):
    """v5.31: höhere Zeichenfläche (430 px statt 260) und Zonen-Beschriftungen ohne Überlappung — jede Beschriftung
    nimmt den ersten freien Platz: über / unter ihrer Linie, links, sonst rechts.
    v5.35 (Owner): noch höher (560 px), größere Zonen-Beschriftung und größeres Hover-Fenster."""
    ys = divst["yield_series"]
    # v5.32: kürzere Pausen (Wochen ohne Rendite) bleiben im Chart offen statt überbrückt;
    # v5.33: Schwelle am üblichen Abstand gemessen (wöchentlich 21 Tage, Monatsbalken ~75 Tage)
    dif = ys.index.to_series().diff()
    step = dif.median() if len(dif) > 2 else pd.Timedelta(days=7)
    br = dif > max(pd.Timedelta(days=21), step * 2.5)
    if br.any():
        ys = pd.concat([ys, pd.Series(np.nan, index=ys.index[br.to_numpy()] - pd.Timedelta(days=1))]).sort_index()
    fig = go.Figure(go.Scatter(x=ys.index, y=ys.values, mode="lines", name="Dividend yield (TTM)",
                               line=dict(color=UP, width=2), hovertemplate="%{x|%b %Y}: %{y:.2f}%<extra></extra>"))
    vals = [float(v) for v in ys.values if en._ok(v)]
    # v5.50 (Besitzer: Kurve unten „eingeklemmt“, z. B. META 0,3 % gegen 10Y 4–5 %): die Dividendenrendite füllt die
    #   linke Achse allein; die US-10Y-Rendite läuft auf einer eigenen linken Achse (gleiche Einheit, eigener Maßstab)
    t2 = False
    if tnx_w is not None and len(tnx_w):
        t_ = tnx_w[tnx_w.index >= ys.index[0]]
        if len(t_):
            fig.add_trace(go.Scatter(x=t_.index, y=t_.values, mode="lines", name="US 10Y yield (lower panel)",
                                     line=dict(color=MUT, width=1.3, dash="dot"), yaxis="y2",
                                     hovertemplate="%{x|%b %Y}: %{y:.2f}% (US 10Y)<extra></extra>"))
            t2 = True
    zones = [(divst["y_p75"], "cheap zone", UP), (divst["y_med"], "median", MUT), (divst["y_p25"], "expensive zone", DOWN)]
    zones = sorted([z for z in zones if en._ok(z[0])], key=lambda z: -z[0])
    vals += [z[0] for z in zones]
    lo, hi = (min(vals), max(vals)) if vals else (0.0, 1.0)
    pad = max((hi - lo) * 0.12, hi * 0.04, 0.02)
    lo, hi = max(0.0, lo - pad), hi + pad
    # v5.55 (Besitzer: Cheap Zone besser lesbar): mit US 10Y bekommt die Dividendenrendite die oberen ~76 % allein,
    #   die 10Y-Linie läuft in einem eigenen schmalen Panel darunter — nie mehr über den Zonen / zusammengedrückt
    ppu = (height - 60) * (0.76 if t2 else 1.0) / max(1e-9, hi - lo)    # Pixel pro Prozentpunkt (feste Achse)
    placed = []                                                # (Seite, Mitte der Beschriftung in px)
    for v, lab, c_ in zones:
        px_ = (hi - v) * ppu
        pos = "top left"
        for cand in ("top left", "bottom left", "top right", "bottom right"):
            mid = px_ - 10 if cand.startswith("top") else px_ + 10
            side = cand.split()[1]
            if all(sd != side or abs(mid - m) >= 19 for sd, m in placed):
                pos = cand
                break
        placed.append((pos.split()[1], px_ - 10 if pos.startswith("top") else px_ + 10))
        fig.add_hline(y=v, line=dict(color=c_, width=1, dash="dash"), annotation_text=f"{lab} {tr(v)}%",
                      annotation_position=pos, annotation_font=dict(color=c_, size=12),
                      annotation_bgcolor="rgba(10,11,13,.72)")
    fig.update_layout(yaxis=dict(ticksuffix="%", tickfont=dict(size=11), range=[lo, hi], nticks=7),
                      legend=dict(orientation="h", y=1.06, x=0),
                      hoverlabel=dict(font=dict(size=13), bgcolor="#14171C", bordercolor="#2A2F37"))
    out = _layout(fig, height, legend=True, margin=dict(l=2, r=4, t=30, b=2))
    if t2:      # v5.55: US 10Y als eigenes Panel unten (gleiche Zeitachse), Dividendenrendite oben mit eigener Achse
        out.update_layout(
            yaxis=dict(domain=[0.26, 1.0]),
            yaxis2=dict(domain=[0.0, 0.18], anchor="x", side="right", showgrid=True, gridcolor="#1A1D23",
                        ticksuffix="%", tickformat=".1f", nticks=3, tickfont=dict(size=10, color=MUT),
                        zeroline=False, fixedrange=True),
            xaxis=dict(anchor="y2"))
        out.add_annotation(xref="paper", yref="paper", x=0, y=0.2, xanchor="left", yanchor="bottom", showarrow=False,
                           text="US 10Y yield", font=dict(size=10, color=MUT))
    return out


def debt_fig(f, height=260):
    yrs = [str(y) for y in f["years"]]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=yrs, y=[v / 1e9 if en._ok(v) else None for v in f["ebitda"]], name="EBITDA (bn)",
                         marker_color=rgba(UP, 0.7)))
    fig.add_trace(go.Bar(x=yrs, y=[v / 1e9 if en._ok(v) else None for v in f["debt"]], name="Total debt (bn)",
                         marker_color=rgba(DOWN, 0.6)))
    nde = [en._d(n_, e_) for n_, e_ in zip(f["net_debt"], f["ebitda"])]
    fig.add_trace(go.Scatter(x=yrs, y=_clean(nde), name="Net debt / EBITDA", yaxis="y2", mode="lines+markers",
                             line=dict(color=WARN, width=2), hovertemplate="%{x}: %{y:.2f}x<extra></extra>"))
    fig.update_layout(barmode="group", yaxis2=dict(overlaying="y", side="right", showgrid=False, ticksuffix="x",
                                                   tickfont=dict(color=MUT, size=10)),
                      legend=dict(orientation="h", y=1.16, x=0))
    fig = _layout(fig, height, legend=True, margin=dict(l=36, r=40, t=26, b=4))
    fig.update_layout(yaxis=dict(side="left"))
    return fig


def timing_html(t):
    if not t:
        return '<div class="muted">Not enough price history to date the cycle.</div>'
    ph = t.get("phase", "—")
    pc = DOWN if ("Late" in ph or "down" in ph.lower()) else UP if ("Early up" in ph or "Bottoming" in ph) else WARN
    nxt = t.get("next_turn", "turn")
    if t.get("window"):
        w = t["window"]
        when = f'{_mon(w[0])} – {_mon(w[1])}'
        src = "price cycle and earnings path agree" if (t.get("window_price") and t.get("window_earnings")
                                                       and t.get("agree")) else \
            ("price-cycle statistics" if t.get("window_price") else "analyst earnings path")
    else:
        when, src = "no single window", "the two signals disagree"
    h = (f'<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap"><span class="panel-title">'
         f'Cycle Position &amp; Timing</span><span class="badge" style="color:{pc};background:{pc}1F">{esc(ph)}</span>'
         f'<span class="muted small" style="margin-left:auto">confidence: {esc(t.get("confidence", "low"))}</span></div>'
         f'<div class="plan" style="margin-top:10px"><div class="tile"><span class="k">Next {esc(nxt)} (price)</span>'
         f'<span class="v">{esc(when)}</span><span class="muted small">{esc(src)}</span></div>')
    et = t.get("earnings_turn")
    if et:
        h += (f'<div class="tile"><span class="k">Earnings {esc(et["kind"])} (analyst path)</span>'
              f'<span class="v">FY{et["fy"]}</span><span class="muted small">price usually turns 3–9 months '
              f'earlier</span></div>')
    h += '</div>'
    if not t.get("window") and (t.get("window_price") or t.get("window_earnings")):
        bits = []
        if t.get("window_price"):
            bits.append(f'price-cycle statistics: {_mon(t["window_price"][0])} – {_mon(t["window_price"][1])}')
        if t.get("window_earnings"):
            bits.append(f'earnings path: {_mon(t["window_earnings"][0])} – {_mon(t["window_earnings"][1])}')
        h += f'<div class="muted small">{esc(" · ".join(bits))}</div>'
    h += '<div class="greason" style="margin-top:8px">' + "".join(
        f"<div>• {esc(x)}</div>" for x in t.get("evidence", [])) + "</div>"
    h += ('<div class="muted small" style="margin-top:8px">A statistical estimate, not a forecast: cycles vary '
          'in length, so read it as a range. Upswings in the price usually end before earnings peak.</div>')
    return h


def fair_value_html(bl, ms_all, inp, pm, price, dec, wacc):
    """v5.10: adil değer kartı — değer, Undervalued / Overvalued rozeti, yöntemler (değer + ağırlık),
    kullanılan girdiler ve devreye giren yedekler."""
    up = bl.get("upside", 0.0)
    lab, sgn = en.value_label(up)
    lc = UP if sgn > 0 else DOWN if sgn < 0 else WARN
    badge = (f'<span class="badge" style="color:{lc};background:{lc}1F">{esc(lab)} {tr(abs(up), 0)}%</span>'
             if lab and lab != "Fairly valued" else
             (f'<span class="badge" style="color:{lc};background:{lc}1F">Fairly valued</span>' if lab else ""))
    h = (f'<div style="display:flex;align-items:baseline;gap:10px;margin-top:6px;flex-wrap:wrap">'
         f'<span class="mono" style="font-size:30px;font-weight:600">{tr(bl["value"], dec)}</span>'
         f'<span class="mono" style="color:{col(up)};font-weight:700">{pct(up)}</span>{badge}</div>'
         f'<div class="muted small">range {tr(bl["low"], dec)} – {tr(bl["high"], dec)} · today {tr(price, dec)}'
         f'</div>')
    used = [m for m in ms_all if m and m.get("weight", 0) > 0 and not m.get("excluded")]
    for m in used:
        w = bl["weights"].get(m["name"])
        h += (f'<div class="planrow" title="{esc(m.get("note") or "")}"><span class="l">{esc(m["name"])}</span>'
              f'<span class="v">{tr(m["base"], dec)} · {w}%</span></div>')
    if bl.get("capped"):                      # v5.64: Ausreißer nur bis 1,6× vom Median der Methoden gezählt
        h += ('<div class="muted small">Counted at most 1.6× away from the other methods\' median: '
              + esc(", ".join(bl["capped"])) + '</div>')
    out_ = [m for m in ms_all if m and m.get("excluded")]
    if out_:
        h += ('<div class="muted small">Left out: ' + esc("; ".join(
            f'{m["name"]} ({tr(m["base"], dec)} — {m.get("why") or "implausible"})' for m in out_)) + '</div>')
    bits = []
    _src = lambda k: f' ({inp[k]})' if inp.get(k) else ""     # noqa: E731 — v5.49: keine „(—)“-Platzhalter
    if en._ok(inp.get("fcf")):
        bits.append(f'FCF {big(inp["fcf"], "")}{_src("fcf_src")}')
    if en._ok(inp.get("eps_ttm")):
        bits.append(f'EPS TTM {tr(inp["eps_ttm"], 2)}{_src("eps_src")}')
    if en._ok(inp.get("eps_fwd")):
        bits.append(f'forward EPS {tr(inp["eps_fwd"], 2)}{_src("fwd_src")}')
    if en._ok(inp.get("g_eps")):
        bits.append(f'EPS growth {tr(inp["g_eps"], 1)}%')
    bits.append(f'WACC {tr(wacc, 1)}% (CAPM)')
    h += f'<div class="muted small" style="margin-top:6px">Inputs: {esc(" · ".join(bits))}</div>'
    notes = []
    if inp.get("loss_phase") and any(m.get("key") in ("c_evs", "nav") for m in used):
        notes.append("No positive earnings or free cash flow yet, so earnings and cash-flow models are left out — "
                     "the value rests on revenue, book value and, where close enough, analyst targets.")
    if inp.get("fwd_est"):
        notes.append("No analyst forecast came back, so forward EPS is estimated from the earnings trend.")
    if not any(en._ok((pm or {}).get(k)) for k in ("fwd_pe", "ev_ebitda", "peg")):
        notes.append("No peer multiples were available, so the multiples use the company's own history or "
                     "market averages.")
    if notes:
        h += f'<div class="muted small" style="margin-top:4px;color:{WARN}">{esc(" ".join(notes))}</div>'
    return h


def _divst_live(b, sym):
    """v5.32: temettü geçmişi paket önbelleğinde (30 dk) boş kaldıysa doğrudan yeniden dener (md önbelleği başarısız
    isteği 10 dk sonra tekrar sorar). Dönüş: (divst, grafik yoksa nedeni)."""
    ds = b.get("divst")
    if ds and ds.get("yield_series") is not None:
        return ds, ""
    px_ = None
    try:
        divs = md.get_dividends(sym)
        px_ = md.get_yield_px(sym)              # v5.33: Max-Historie → Monatsbalken der Chart-API; nie Beispielkurse
        ds2 = en.dividend_stats(divs, px_)
    except Exception:
        divs, ds2 = None, None
    if ds2 and ds2.get("yield_series") is not None:
        return ds2, ""
    # v5.33: kurzer, verständlicher Hinweis; in Klammern, welcher Teil fehlt (hilft bei der Fehlersuche)
    d_ok = divs is not None and len(divs) > 0
    tech = f'(dividends: {"ok" if d_ok else "no answer"} · prices: {"ok" if px_ is not None else "no answer"})'
    if divs is not None and len(divs) == 0 and divs.attrs.get("src") == "real":
        why = "This company has no dividend history, so there is nothing to chart."
    elif d_ok and px_ is not None:
        why = "The dividend history is too short for this chart (it needs about two years)."
    else:
        why = ("The chart data is loading — Yahoo Finance did not answer just now. It appears automatically within a "
               "few minutes; reload the page then. " + tech)
    return ds2 or ds, why


def _pays_dividend(sym, divst, r, f):
    """v5.66: zahlt die Firma ihren Aktionären Dividende?
    1) Dividenden-Statistik mit laufender Zahlung (`d0` > 0) → ja.
    2) Dividenden-Ereignisse aus den Kursdaten: Zahlung in den letzten 24 Monaten → ja; echte Antwort ohne ein einziges
       Ereignis → nein (auch wenn im Cashflow etwas steht, z. B. Vorzugsdividenden vor dem Börsengang).
    3) Nur wenn die Kursdaten nicht antworten: Dividenden im Cashflow der letzten 2 Jahre."""
    if ((divst or {}).get("d0") or 0) > 0:
        return True
    try:
        divs = md.get_dividends(sym)
    except Exception:
        divs = None
    if divs is not None and divs.attrs.get("src") == "real":
        if len(divs) == 0:
            return False
        try:
            last = pd.Timestamp(divs.index.max())
            if last.tzinfo is not None:
                last = last.tz_localize(None)
            return (pd.Timestamp.now() - last).days <= 730 and float(divs.iloc[-8:].sum()) > 0
        except Exception:
            return True
    dv_f = [x for x in ((f or {}).get("dividends_paid") or [])[-2:] if en._ok(x) and abs(x) > 0]
    return bool(dv_f) or (en._ok((r or {}).get("dividends")) and abs(r["dividends"]) > 0)


def _div_card(divst, div_why, b):
    """v5.34: Karte „Dividend Yield vs Its History“ (alle Modelltypen) — ohne Daten mit dem Grund statt leer."""
    ds = divst or {}
    with st.container(border=True):
        since_ = ds.get("y_since")
        H('<div class="panel-title">Dividend Yield vs Its History</div><div class="muted small">Trailing '
          '12-month yield · higher than usual = cheaper · dotted line: US 10Y yield'
          + (f' · history since {since_:%Y}, when dividends resumed after a pause' if since_ is not None else "")
          + '</div>')
        if ds.get("yield_series") is not None:
            plot(yield_fig(ds, b.get("tnx_w")), key="v_div")
        else:
            H(f'<div class="muted" style="margin-top:10px">{esc(div_why)}</div>')


def render_value_model(b, sym):
    d, f, r, an = b["d"], b["f"], b["r"], b["an"]
    price = d["last"]
    dec = pdec(sym, price)
    cls, cp, wc = b["cls"], b["capm"], b["wacc"]
    ke, wacc = cp["ke"], wc["wacc"]
    H('<div class="sec-head" style="margin-top:18px"><span class="sec-no">02</span><h3>Valuation Model</h3>'
      '<span class="muted">Methods chosen by company type · discount rate from CAPM</span></div>')
    c1, c2 = st.columns([1.55, 1], gap="medium")
    with c1:
        with st.container(border=True):
            vt = vtype_choice(b, sym)
            col_ = VT_COLOR.get(vt, ACCENT)
            auto = vt == cls["type"]
            H(f'<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-top:2px">'
              f'<span class="badge" style="color:{col_};background:{col_}1F;font-size:12.5px">{esc(en.VTYPES[vt])}</span>'
              f'<span class="muted small">{"classified from " + esc(cls["source"]) + " · confidence " + esc(cls["confidence"]) if auto else "set by you · auto would be " + esc(cls["label"])}</span></div>'
              f'<div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:8px">'
              + "".join(f'<span class="chip">{esc(x)}</span>' for x in cls["facts"]) + '</div>'
              + "".join(f'<div class="muted small" style="margin-top:6px">↳ {esc(x)}</div>' for x in cls["reasons"])
              + f'<div class="planrow" style="margin-top:10px"><span class="l">Cost of equity (CAPM)</span>'
              f'<span class="v">{tr(ke, 1)}% = {tr(cp["rf"], 2)}% + {tr(cp["beta"], 2)} × {tr(cp["erp"], 1)}%</span></div>'
              f'<div class="muted small">US 10Y yield{" (live)" if b.get("rf_src") == "real" else " (default — live rate unavailable)"} '
              f'+ beta × equity risk premium · WACC {tr(wacc, 1)}% '
              f'({tr(wc["we"] * 100, 0)}% equity, debt at {tr(wc["kd"], 1)}% before tax)</div>')
    fp_ = _fair_parts(b, sym, vt)           # v5.67: gleiche Rechnung auch für den Stock Brief
    ms_all, bl, checks, core, divst, div_why, fin_ = (fp_["ms_all"], fp_["bl"], fp_["checks"], fp_["core"],
                                                      fp_["divst"], fp_["div_why"], fp_["fin"])
    with c2:
        with st.container(border=True):
            H('<div class="panel-title">Blended Fair Value</div>')
            if bl:
                up = bl.get("upside", 0.0)
                H(fair_value_html(bl, ms_all, core.get("inputs") or {}, b["pm"], price, dec, wacc))
                if en._ok(an.get("target_mean")):
                    H(f'<div class="muted small" style="margin-top:6px">Analyst mean target {tr(an["target_mean"], dec)}'
                      f' ({pct((an["target_mean"] / price - 1) * 100)})</div>')
                if fin_:
                    H('<div class="muted small" style="margin-top:6px">Bank / fintech: EV/EBITDA, EV/sales and '
                      'free-cash-flow DCF are left out — valued on earnings, book value × ROE and dividends. '
                      'Recomputed with every data update (about every 30 minutes).</div>')
                if vt == "defensive" and not (divst or {}).get("d0"):
                    H('<div class="muted small" style="margin-top:6px">No dividend — the dividend methods are '
                      'skipped.</div>')
            elif any(m.get("excluded") for m in ms_all):
                H('<div class="muted" style="margin-top:6px">Every method landed more than 4× away from today\'s '
                  'price, which points to unreliable inputs for this stock — no blended value is shown.</div>')
            else:
                H('<div class="muted" style="margin-top:6px">Not enough data for the methods of this type. '
                  'Try another model type above.</div>')
    _value_model_tail(b, vt, checks, divst, div_why, f)


def _fair_parts(b, sym, vt):
    """v5.67: Methoden + gemischter fairer Wert (vorher mitten in render_value_model) — auch für den Stock Brief."""
    d, f, r, an = b["d"], b["f"], b["r"], b["an"]
    price = d["last"]
    ke, wacc = b["capm"]["ke"], b["wacc"]["wacc"]
    # yöntemler: karışık adil değeri besler; v4.4: "Methods" tablosu ve "Market-implied path" satırı kaldırıldı
    extra, pbpos, ms, checks = {}, None, [], []
    divst, div_why = _divst_live(b, sym)         # v5.34: für jeden Modelltyp (Chart steht überall unter den Checks)
    if vt == "cyclical":
        ms.append(en.normalized_earnings(f, an, en._shares(f, d), ke))
        m_pb, pbpos = en.pb_roe(f, ke, price, b["px"])
        ms.append(m_pb)
        checks = en.cyclical_checks(f, r, b.get("timing"), pbpos)
    elif vt == "defensive":
        ms, checks = en.defensive_models(f, r, an, d, divst, b["band"], ke, wacc, price)
    elif vt == "growth":
        ms, checks, extra = en.growth_models(sym, f, r, an, d, b["vals"], b["peers"], wacc, price)
    else:
        ms, checks, extra = en.capital_models(f, r, d, b["pm"], b["px"], wacc, price, an)
    ms = [m for m in ms if m]
    # v5.10: çekirdek hat (DCF · ileri F/K · FD/FAVÖK · PEG) — tek kaynak boş dönse de adil değer hesaplanır
    try:
        core = en.core_models(f, r, an, d, b.get("basis"), b["band"], b["px"], b["pm"], wacc, price)
    except Exception:
        core = {"methods": [], "inputs": {}}
    ms_all = en.merge_methods(vt, ms, core["methods"], price)
    fin_ = _is_fin(d, sym)
    if fin_:
        # v5.45 (Besitzer): Bank / Fintech (z. B. SoFi) — EV/EBITDA, EV/Sales, FCF-DCF und ROIC-Modelle verzerren den
        #   fairen Wert (Einlagen / Kredite sind Geschäft, nicht Schulden). Bewertet wird über Gewinn (Fwd P/E, PEG,
        #   P/E-Historie), Buchwert × ROE und Dividenden.
        ms_all = [m for m in ms_all if m.get("key") not in _FIN_DROP]
        if not any(m.get("key") == "pb" for m in ms_all):
            m_pb_, _ = en.pb_roe(f, ke, price, b["px"])
            if m_pb_:
                ms_all.append(m_pb_)
    # v5.47 (Besitzer: Fair Value realistischer, z. B. IREN): Markt-Anker — Konsens-Kursziel der Analysten als eigene,
    #   klar benannte Methode (nur mit ≥ 3 Analysten), damit reine Bilanz-/Gewinnmodelle einen Wachstumswert nicht
    #   allein auf einen Bruchteil des Kurses drücken. Ausreißer filtert en.blend.
    tm_ = (an or {}).get("target_mean")
    if en._ok(tm_) and tm_ > 0 and int((an or {}).get("n") or 0) >= 3 and \
            not any(m and m.get("key") == "target" for m in ms_all):
        m_t = en._method("target", "Analyst price targets", (an or {}).get("target_low"), tm_,
                         (an or {}).get("target_high"), f'consensus of {int(an["n"])} analysts (Yahoo Finance)', 0.2)
        if m_t:
            ms_all.append(m_t)
    bl = en.blend(ms_all, price)
    return {"ms_all": ms_all, "bl": bl, "checks": checks, "core": core, "divst": divst, "div_why": div_why,
            "fin": fin_, "extra": extra, "pbpos": pbpos}


def _value_model_tail(b, vt, checks, divst, div_why, f):
    # v5.62 (Besitzer): statt „Valuation Range by Method“ steht hier der komplette Modellteil — Model Settings,
    #   Value Path (Chart, Year by Year, EPS), Model Drivers, Quarter by Quarter, Sensitivity und DCF — für jede
    #   Aktie offen, nicht mehr in einem zugeklappten Expander
    render_value_future(b)        # v5.65: Überschrift „Value Path & DCF“ setzt render_value_future selbst (nur mit Inhalt)
    if checks:                    # v5.65: ohne prüfbare Daten keine leere Karte
        with st.container(border=True):
            title = {"cyclical": "Cycle Checks", "defensive": "Growth, Margins &amp; Dividend Safety",
                     "growth": "Growth Quality", "capital": "Debt, Profit Growth &amp; Consistency"}[vt]
            H(f'<div class="panel-title">{title}</div>' + checks_html(checks))
    # v5.34 (Owner): „Dividend Yield vs Its History“ direkt unter den Checks — bei JEDEM Modelltyp, sobald die Firma
    # Dividende zahlt (vorher nur bei „Defensive“; Apple wechselte auf Auto → Capital Intensive und der Chart verschwand)
    # v5.64 (Besitzer): ohne Dividende (keine Zahlung in den Kursdaten, im Cashflow oder in den Jahreszahlen) fällt die
    #   Karte ganz weg — auch bei „Defensive“; zahlt die Firma, bleibt sie wie bisher (mit Begründung, wenn Daten fehlen)
    # v5.66 (Besitzer, z. B. CRWV): entscheidend sind echte Dividenden-Zahlungen an Aktionäre — Cashflow-Posten allein
    #   (z. B. Vorzugsaktien vor dem Börsengang) zählen nicht, wenn die Kursdaten sicher keine Dividende zeigen
    if _pays_dividend(ACTIVE, divst, b["r"], f):
        _div_card(divst, div_why, b)
    # tipe özel grafik
    # v5.66 (Besitzer): Karte „Cycle Position & Timing“ entfernt — Price Cycles steht allein in voller Breite
    if vt == "cyclical" and b.get("wk") is not None and len(b["wk"]) > 60:     # v5.65: nur mit genug Kurshistorie
        with st.container(border=True):
            H('<div class="panel-title">Price Cycles</div><div class="muted small">Weekly closes (log scale) · '
              'past peaks and troughs · orange band: estimated window for the next turn (purple: earnings-path '
              'window when the two disagree)</div>')
            plot(cycle_fig(b["wk"], b.get("timing")), key="v_type")
    elif vt == "capital":
        with st.container(border=True):
            H('<div class="panel-title">Profits vs Debt</div><div class="muted small">EBITDA and total debt by '
              'year · line: net debt ÷ EBITDA</div>')
            plot(debt_fig(f), key="v_type")


DRV_SRC = {"analyst": "analyst", "override": "your input", "upswing": "upswing", "downturn": "post-peak",
           "recovery": "recovery", "model": "long-term", "held": "held ≥ prior", "capped": "below peak"}


def render_model_drivers(b, path, sel_fy, dec):
    """Sürücü tablosu: ciro → marj → faiz → net kâr → hisse → EPS → capex / FCF / net borç → değer."""
    dv = path["drivers"]
    base = dv["base"]
    hist = b["dhist"] or {}
    cur = b["d"].get("currency") or "USD"
    rows_fy = path["rows"]
    n = len(rows_fy)
    ac = st.session_state.get(f"vdrv_scen_{b['d'].get('ticker') or ACTIVE}") or "Base"

    def cells(vals, fmt, colorize=False):
        out = ""
        for k in range(n):
            v = vals[k] if k < len(vals) else None
            ok = en._ok(v)
            st_ = ""
            if colorize and ok:
                st_ = f' style="color:{col(v)}"'
            out += f'<td class="{"qsel" if rows_fy[k]["fy"] == sel_fy else ""}"{st_}>{fmt(v) if ok else "—"}</td>'
        return out

    with st.container(border=True):
        t1, t2 = st.columns([3, 1.2], vertical_alignment="center")
        with t1:
            H('<div class="panel-title">Model Drivers</div><div class="muted small">How each year\'s value is built. '
              'Analyst years: revenue and EPS follow consensus and the margin is the one that produces it. Later '
              'years: your growth and margin inputs. Interest = net debt × cost of debt (net cash earns the '
              'risk-free rate); FCF = net income + D&A − capex − working capital; part of FCF reduces net debt, '
              'the rest goes to dividends.</div>')
        with t2:
            seg("Scenario", ["Bear", "Base", "Bull"], f"vdrv_scen_{b['d'].get('ticker') or ACTIVE}", "Base")
        ac = st.session_state.get(f"vdrv_scen_{b['d'].get('ticker') or ACTIVE}") or "Base"
        sc = dv.get(ac.lower()) or base
        m_ = lambda x: big(x, cur)
        p1 = lambda x: f"{tr(x, 1)}%"
        head = "".join(f'<th class="{"qsel" if r["fy"] == sel_fy else ""}">{r["label"]}</th>' for r in rows_fy)
        last_rev = hist.get("rev_last")
        eps_prev = [hist.get("eps_last")] + list(sc["eps"][:-1])
        eps_yoy = [((e / p - 1) * 100) if (en._ok(p) and p > 0 and en._ok(e)) else None
                   for e, p in zip(sc["eps"], eps_prev)]
        val_key = {"Bear": "bear", "Base": "base", "Bull": "bull"}[ac]
        src_row = "".join(
            f'<td class="{"qsel" if rows_fy[k]["fy"] == sel_fy else ""}"><span class="muted" style="font-size:10.5px">'
            f'{esc(DRV_SRC.get(sc["src"][k], sc["src"][k]))}</span></td>' for k in range(n))
        lines = [
            ("Revenue", f'<td class="muted">{m_(last_rev) if en._ok(last_rev) else "—"}</td>' + cells(sc["rev"], m_)),
            ("Revenue growth (YoY)", f'<td class="muted">{p1(hist.get("g_rev_last")) if en._ok(hist.get("g_rev_last")) else "—"}</td>'
             + cells(sc["growth"], lambda x: pct(x, 1), True)),
            ("Source", '<td></td>' + src_row),
            ("Operating margin", f'<td class="muted">{p1(hist.get("op_m_last")) if en._ok(hist.get("op_m_last")) else "—"}</td>'
             + cells(sc["op_m"], p1)),
            ("EBIT", '<td></td>' + cells(sc["ebit"], m_)),
            ("Net interest (+ income / − cost)", '<td></td>' + cells([-x for x in sc["interest"]], m_, True)),
            ("Net income", '<td></td>' + cells(sc["ni"], m_)),
            ("Shares", f'<td class="muted">{big(hist.get("shares0"), "") if en._ok(hist.get("shares0")) else "—"}</td>'
             + cells(sc["shares"], lambda x: big(x, ""))),
            ("EPS", f'<td class="muted">{tr(hist.get("eps_last"), 2) if en._ok(hist.get("eps_last")) else "—"}</td>'
             + cells(sc["eps"], lambda x: tr(x, 2))),
            ("EPS growth (YoY)", '<td></td>' + cells(eps_yoy, lambda x: pct(x, 1), True)),
            ("Capex", '<td></td>' + cells(sc["capex"], m_)),
            ("Free cash flow", '<td></td>' + cells(sc["fcf"], m_)),
            ("Net debt (− = net cash)", f'<td class="muted">{m_(hist.get("net_debt0")) if en._ok(hist.get("net_debt0")) else "—"}</td>'
             + cells(sc["net_debt"], m_)),
            ("Net debt / EBITDA", '<td></td>' + cells(sc["nd_ebitda"], lambda x: f"{tr(x, 1)}x")),
            ("Value · P/E", '<td></td>' + cells(sc["value_pe"], lambda x: tr(x, dec))),
            ("Value · EV/EBIT", '<td></td>' + cells(sc["value_ev"], lambda x: tr(x, dec))),
            (f"Value ({path['lens']})", f'<td class="muted">{tr(b["d"]["last"], dec)}</td>'
             + cells([r["value"][val_key] for r in rows_fy], lambda x: f"<b>{tr(x, dec)}</b>")),
        ]
        body = "".join(f'<tr><td class="lbl">{esc(lb) if "<" not in lb else lb}</td>{cs}</tr>' for lb, cs in lines)
        H(f'<div class="dtab-wrap"><table class="ptab dtab"><thead><tr><th></th><th class="muted">Last FY · today</th>'
          f'{head}</tr></thead><tbody>{body}</tbody></table></div>')
        a = path.get("assump") or {}
        H(f'<div class="muted small" style="margin-top:6px">Assumptions: tax {tr(a.get("tax"), 1)}% · shares '
          f'{pct(a.get("share_chg"), 1)}/yr · capex {tr(a.get("capex_pct"), 1)}% and D&A {tr(a.get("da_pct"), 1)}% '
          f'of revenue · cost of debt {tr(a.get("kd"), 1)}%, cash yield {tr(a.get("rf"), 1)}% · '
          f'{tr(a.get("payout"), 0)}% of free cash flow paid out, the rest reduces net debt · working capital '
          f'5% of the revenue change.</div>')


def render_value_future(b):
    d, an = b["d"], b["an"]
    sym = d.get("ticker") or ACTIVE
    dec = pdec(sym, d["last"])
    # v5.65 (Besitzer): ist kein Value Path möglich (z. B. CoreWeave), verschwinden Überschrift, Model Settings und
    #   Pfad-Karten ganz — kein leerer Rahmen, kein „nicht möglich“-Text; ein sinnvoller DCF bleibt allein stehen
    def _head(with_path):
        H('<div style="display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;margin:14px 0 2px 0">'
          f'<span class="panel-title" style="font-size:16px">{"Value Path &amp; DCF" if with_path else "Discounted Cash Flow"}'
          '</span><span class="muted small">'
          + ('revenue · margin · debt · capex model, sensitivity and discounted cash flow' if with_path else
             'free cash flow based value') + '</span></div>')
        if with_path:
            H('<div class="muted small" style="margin-bottom:6px">' + (
                'Revenue growth → operating margin → interest on net debt → tax → share count → EPS, with capex, free '
                'cash flow and net debt rolled forward · valued on P/E and/or EV/EBIT · three scenarios. '
                if b.get("dhist") else 'Analyst EPS estimates → cycle → forward multiple · three scenarios. ')
              + 'This path assumes the market keeps pricing the stock the way it does today, so it is shown for '
                'reference and not used in the blended fair value.</div>')
    if not en._ok(b.get("eps_last")) and not b.get("dhist"):
        if _dcf_ok(b):
            _head(False)
            _dcf_card(b, dec)
        return
    head_ph = st.empty()
    with head_ph.container():
        _head(True)
    cfg_ph = st.empty()              # Model Settings als Dropdown — wird entfernt, wenn kein Pfad entsteht
    with cfg_ph.container():
        cfg = value_cfg(b, sym)
    est = an.get("fy") or []
    path = build_path(b, cfg)
    if not path:
        # eigene, geänderte Einstellungen → Dropdown bleibt, damit man sie zurücksetzen kann; sonst alles weg
        try:
            dft_ = vp_state(b, sym)["defaults"]
            cur_ = dict((ss.get("vp_cfg") or {}).get(sym) or {})
            custom_ = any(cur_.get(k) != v for k, v in dft_.items() if k in cur_)
        except Exception:
            custom_ = False
        if custom_:
            H('<div class="muted small" style="margin:4px 0 8px">These model settings give no valid value path for '
              'this company — change them back in the settings above.</div>')
        else:
            cfg_ph.empty()
            head_ph.empty()
        if _dcf_ok(b):
            if not custom_:
                _head(False)
            _dcf_card(b, dec)
        return
    b["path"] = path
    try:
        qd = md.get_quarterly(sym)
    except Exception:
        qd = {"src": "none", "q": [], "est": {}}
    try:                                     # v5.62: fehlende Quartale aus SEC (10-Q / 10-K) ergänzen
        fq_ = en.fiscal_quarters((b.get("f") or {}).get("dates") or [], md.get_sec_quarterly(sym),
                                 md.get_yf_quarterly_fin(sym))
        qd = en.merge_quarters(qd, fq_)
    except Exception:
        pass
    qp = en.quarter_path(path, qd, b.get("px"))
    # çeyrek seçimi (panel aşağıda; grafik bu seçimi şimdiden vurgular)
    fy_opts = [fy for fy in qp["fy_list"] if fy >= path["fy0"] or any(
        x["src"] == "reported" for x in qp["by_fy"][fy])]
    k_fy, k_q = f"vq_fy_{sym}", f"vq_q_{sym}"
    fy_lab = {fy: (f"FY{fy} · reported" if fy < path["fy0"] else f"FY{fy}") for fy in fy_opts}
    lab_fy = {v: k for k, v in fy_lab.items()}
    if ss.get(k_fy) not in lab_fy:
        ss[k_fy] = fy_lab[path["fy0"]]
    Q_OPTS = ["Full year", "Q1", "Q2", "Q3", "Q4"]
    if ss.get(k_q) not in Q_OPTS:
        ss[k_q] = "Full year"
    sel_fy = lab_fy[ss[k_fy]]
    sel_q = None if ss[k_q] == "Full year" else int(ss[k_q][1])
    c1 = st.container()          # v4.0: grafik tam genişlikte, iki tablo altında yan yana (boşluk kalmaz)
    with c1:
        with st.container(border=True):
            n_an = an.get("n") or max([e.get("n") or 0 for e in est] or [0])
            src = (f'{", ".join(e["label"] for e in est)} analyst estimates'
                   f'{" (" + str(n_an) + " analysts)" if n_an else ""}'
                   if est else "No analyst estimates — using the last reported YoY EPS growth")
            mtxt = (f'multiple calibrated to today\'s price: <b>{tr(path["m_cal"], 1)}x</b> FY{path["fy0"]} earnings'
                    if not path["rerated"] else
                    f'multiple {tr(path["m_cal"], 1)}x → <b>{tr(path["m_target"], 1)}x</b> over 3 years'
                    + (" after the peak" if path["cyclical"] else ""))
            drv = path.get("drivers")
            if drv:
                rv_n = len([e for e in (an.get("rev_fy") or []) if en._ok(e.get("avg"))])
                src = (f'revenue: {rv_n} analyst year{"s" if rv_n != 1 else ""}, then your growth inputs · '
                       f'EPS anchored to {len(est)} analyst year{"s" if len(est) != 1 else ""}'
                       f'{" (" + str(n_an) + " analysts)" if n_an else ""}' if (rv_n or est) else
                       'no analyst estimates — revenue grows at your yearly inputs')
                ev_t = (f', EV/EBIT {tr(path["ev_cal"], 1)}x' if path.get("ev_cal") else "")
                mtxt = (f'{esc(path["lens"])} lens · calibrated to today\'s price: P/E <b>{tr(path["m_cal"], 1)}x</b>{ev_t}'
                        + (f' → P/E {tr(path["m_target"], 1)}x over 3 years' if path["rerated"] else ""))
            H(f'<div class="panel-title">Value Path</div><div class="muted small">{esc(src)} · {mtxt}'
              f'{" · earnings peak FY" + str(path["peak_fy"]) + ", then a " + tr(path["drop"], 0) + ("% revenue drop" if drv else "% drop") if path["cyclical"] else ""}'
              f'</div>')
            plot(fair_path_chart(path, b["px"], d["last"], qp, sel_fy, sel_q), key="v_path")
            sc = path["scen"]
            if drv:
                H(f'<div class="muted small">Each fiscal year is valued on <i>that year\'s</i> modelled EPS and EBIT: '
                  f'P/E value = EPS × P/E, EV/EBIT value = (EBIT × EV/EBIT − net debt) ÷ shares'
                  f'{" — the chart shows their average" if path["lens"] == "Blend" else ""}. Bear: lowest analyst '
                  f'estimates, growth lower by 3 pts or 30% of the rate (whichever is more), model margins −10%'
                  f'{", a 25% deeper revenue drop" if path["cyclical"] else ""}, multiple −15% · Bull: the '
                  f'opposite. Dotted line: quarter by quarter (TTM EPS × multiple).</div>')
            else:
                H(f'<div class="muted small">Each fiscal year is valued on <i>that year\'s</i> EPS × the multiple; '
              f'after the analyst years EPS grows year over year (base {tr(sc["base"]["g"], 0)}% YoY). '
              f'Bear: lowest analyst estimate'
              f'{", " + tr(sc["bear"]["drop"], 0) + "% post-peak drop" if path["cyclical"] else ""}, '
              f'then {tr(sc["bear"]["g"], 0)}% YoY, multiple −15% · Bull: highest estimate'
              f'{", " + tr(sc["bull"]["drop"], 0) + "% drop" if path["cyclical"] else ""}, '
              f'then {tr(sc["bull"]["g"], 0)}% YoY, multiple +15%. Dotted line: quarter by quarter (TTM EPS × '
              f'multiple).</div>')
            pk_y, pk_v = path["price_peak_year"], path["price_peak_value"]
            up = (pk_v / d["last"] - 1) * 100
            if path["cyclical"]:
                notes = []
                if path.get("overridden"):
                    ov = [y for y in path["overridden"] if y > path["peak_fy"]]
                    hd = [y for y in path["overridden"] if y <= path["peak_fy"]]
                    if ov:
                        notes.append("analyst estimates for " + ", ".join(f"FY{y}" for y in ov) +
                                     " are replaced by the post-peak path")
                    if hd:
                        notes.append(", ".join(f"FY{y}" for y in hd) + " held at least at the prior year")
                if path.get("capped"):
                    notes.append("the multiple change would have pushed " +
                                 ", ".join(f"FY{y}" for y in path["capped"]) + " above the peak, so those values "
                                 "are capped just below it")
                H(f'<div class="gtext">In the base case the value peaks in <b>FY{pk_y}</b> — the earnings-peak year '
                  f'you selected — at <b>{tr(pk_v, dec)}</b> ({pct(up)} vs today), then follows earnings down.'
                  + (f' <span class="muted">Note: {esc("; ".join(notes))}.</span>' if notes else "") + '</div>')
            else:
                H(f'<div class="gtext">The base-case value is highest in <b>FY{pk_y}</b> at <b>{tr(pk_v, dec)}</b> '
                  f'({pct(up)} vs today).</div>')
    t1, t2 = st.columns(2, gap="small")
    with t1:
        with st.container(border=True):
            H('<div class="panel-title">Year by Year</div>')
            rows = ""
            for row in path["rows"]:
                up_ = row.get("upside")
                yy = row.get("yoy")
                rows += (f'<tr class="{"qsel" if row["fy"] == sel_fy else ""}"><td>{row["label"]}</td>'
                         f'<td><b>{tr(row["value"]["base"], dec)}</b><div class="muted" style="font-size:10.5px">'
                         f'{tr(row["value"]["bear"], dec)} – {tr(row["value"]["bull"], dec)}</div></td>'
                         f'<td style="color:{col(yy) if yy is not None else MUT}">{pct(yy) if yy is not None else "—"}</td>'
                         f'<td style="color:{col(up_) if up_ is not None else MUT}">'
                         f'{pct(up_) if up_ is not None else "—"}</td>'
                         f'<td style="color:{MUT}">{tr(row["mult"]["base"], 1)}x</td></tr>')
            H(f'<table class="ptab"><thead><tr><th>FY</th><th>Value <span class="muted" style="font-weight:400">'
              f'base · bear–bull</span></th><th>YoY</th><th>vs today</th><th>P/E</th></tr></thead>'
              f'<tbody>{rows}</tbody></table>')
    with t2:
        with st.container(border=True):
            erows = ""
            tagmap = {"analyst": ('analyst', "#6EE7B7"), "held": ("held", "#F5B544"),
                      "post-peak": ("post-peak", "#F5B544"), "capped": ("post-peak", "#F5B544"),
                      "downturn": ("post-peak", "#F5B544"), "override": ("your growth", "#93C5FD"),
                      "upswing": ("upswing", "#93C5FD"), "recovery": ("recovery", "#93C5FD")}
            for e in path["eps_rows"]:
                g_ = e.get("growth")
                tg = tagmap.get(e["src"])
                tag = (f'<span class="badge" style="color:{tg[1]};background:{tg[1]}1F">{tg[0]}</span>' if tg
                       else '<span class="muted small">model</span>')
                erows += (f'<tr><td>{e["label"]}</td><td><b>{tr(e["eps"]["base"], 2)}</b><div class="muted" '
                          f'style="font-size:10.5px">{tr(e["eps"]["bear"], 2)} – {tr(e["eps"]["bull"], 2)}</div></td>'
                          f'<td style="color:{col(g_) if g_ is not None else MUT}">'
                          f'{pct(g_) if g_ is not None else "—"}</td><td>{tag}</td></tr>')
            H(f'<div class="panel-title">EPS (fiscal year)</div>'
              f'<table class="ptab"><thead><tr><th>FY</th><th>EPS <span class="muted" style="font-weight:400">'
              f'base · bear–bull</span></th><th>YoY</th><th></th></tr></thead><tbody>{erows}</tbody></table>'
              f'<div class="muted small" style="margin-top:6px">Start: last fiscal-year EPS '
              f'{tr(path["eps_last"], 2)}. YoY = change vs the previous fiscal year (first value row: vs today\'s '
              f'price). ' + (f'FY{path["fy0"]} value ≈ today\'s price, because both multiples are calibrated to it.'
                             if path.get("drivers") else
                             f'FY{path["fy0"]} value = today\'s price, because the multiple is calibrated to it.')
              + '</div>')
    if path.get("drivers"):
        render_model_drivers(b, path, sel_fy, dec)
    # çeyrek çeyrek
    with st.container(border=True):
        H(f'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:10px;flex-wrap:wrap">'
          f'<span class="panel-title">Quarter by Quarter</span><span class="muted small">pick a fiscal year, then '
          f'a quarter · grey = reported, blue = analyst estimate, light blue = model estimate'
          f'{" · quarterly data: " + ("Yahoo Finance" if qp.get("src") == "real" else "not available — all quarters are model estimates") }'
          f'</span></div>')
        f1, f2 = st.columns([1.6, 1.1], vertical_alignment="center")
        with f1:
            seg("Fiscal year", [fy_lab[fy] for fy in fy_opts], k_fy, fy_lab[path["fy0"]])
        with f2:
            seg("Quarter", Q_OPTS, k_q, "Full year")
        sel_fy = lab_fy.get(ss.get(k_fy), path["fy0"])
        sel_q = None if ss.get(k_q, "Full year") == "Full year" else int(ss[k_q][1])
        render_quarters(b, path, qp, sym, dec, sel_fy, sel_q)
    sens = None
    try:
        key = "drop" if cfg["cyclical"] else "g_lt"
        base_v = cfg[key]
        rv = ([max(0.0, min(90.0, base_v + dlt)) for dlt in (-20, -10, 0, 10, 20)] if key == "drop"
              else [round(base_v + dlt, 1) for dlt in (-6, -3, 0, 3, 6)])
        rv = list(dict.fromkeys(rv))
        m0 = path["m_target"]
        mults = [round(m0 * k, 1) for k in (0.7, 0.85, 1.0, 1.15, 1.3)]
        kw = _model_kwargs(cfg)
        kw.pop("target_mult", None)
        if path.get("drivers"):
            sens = en.driver_sensitivity(d["last"], b["dhist"], an, kw, rv, mults, 5)
        else:
            for k in ("g_up", "m_target", "m_peak", "m_trough", "share_chg", "capex_pct", "lens", "g_over"):
                kw.pop(k, None)
            sens = en.value_sensitivity(d["last"], b["eps_last"], est, kw, rv, mults, 5)
    except Exception:
        sens = None
    b["sens"] = sens
    # v5.64 (Besitzer): ohne positiven Free Cashflow kein DCF-Block — Sensitivity nimmt dann die ganze Breite
    has_dcf = _dcf_ok(b)
    if has_dcf and sens:
        c3, c4 = st.columns([1.3, 1], gap="medium")
    elif sens:
        c3, c4 = st.container(), None
    else:                                   # v5.65: keine Sensitivity → keine leere Karte; DCF (falls da) allein
        c3, c4 = None, (st.container() if has_dcf else None)
    for c3_ in ([c3] if c3 is not None else []):
      with c3_:
        with st.container(border=True):
            lab = (("revenue drop after peak" if path.get("drivers") else "post-peak drop")
                   if (sens and sens["key"] == "drop") else "long-term growth (YoY)")
            H(f'<div class="panel-title">Sensitivity</div><div class="muted small">'
              f'Base value {sens["years"] if sens else 5} years out — rows: {lab}, columns: target P/E'
              f'{" (EV/EBIT moves in the same proportion)" if path.get("drivers") else ""}</div>')
            if sens:
                head = "".join(f"<th>{tr(m, 1)}x</th>" for m in sens["multiples"])
                body = ""
                for g, row in zip(sens["rows"], sens["grid"]):
                    cells = ""
                    for v in row:
                        if not en._ok(v):
                            cells += f'<td style="color:{MUT}">—</td>'
                            continue
                        up = (v / d["last"] - 1) * 100
                        c_ = UP if up >= 25 else WARN if up >= 0 else DOWN
                        cells += f'<td style="color:{c_}">{tr(v, 0)}</td>'
                    body += f'<tr><td>{tr(g, 0)}%</td>{cells}</tr>'
                H(f'<table class="ptab"><thead><tr><th>{"Drop" if sens["key"] == "drop" else "Growth"}</th>'
                  f'{head}</tr></thead><tbody>{body}</tbody></table>')
            else:
                H('<div class="muted">No sensitivity grid for these settings.</div>')
    if c4 is not None:
        with c4:
            _dcf_card(b, dec)
    # v5.65 (Besitzer): ohne P/E-Historie (keine positiven Gewinne) fällt die P/E-Karte weg, der EPS-Chart nimmt die
    #   ganze Breite
    ps_ = b.get("pe_ser")
    if ps_ is not None and len(ps_) > 20:
        c5, c6 = st.columns(2, gap="medium")
    else:
        c5, c6 = st.container(), None
    with c5:
        with st.container(border=True):
            H('<div class="panel-title">Earnings per Share: History and Projection</div>'
              '<div class="muted small">Bars are reported EPS · filled dot analyst estimate, hollow dot '
              'model</div>')
            plot(eps_proj_fig(b["f"], path), key="v_eps")
    if c6 is not None:
        _value_future_tail(b, path, c6)


def _dcf_ok(b):
    """v5.64: DCF nur, wenn das Modell gerechnet werden konnte (letzter Free Cashflow positiv) und ein Kurs da ist."""
    return bool(b.get("dcf") and (b.get("d") or {}).get("last"))


def _fcf_line(b):
    """v5.64 (Besitzer): positiven Free Cashflow klar ausweisen — letztes Geschäftsjahr, Marge, TTM aus SEC."""
    f = b.get("f") or {}
    cur = (b.get("d") or {}).get("currency") or "USD"
    fcf_, rev_ = en._last_ok(f.get("fcf") or []), en._last_ok(f.get("revenue") or [])
    yr = next((y for y, v in zip(reversed(f.get("years") or []), reversed(f.get("fcf") or [])) if en._ok(v)), None)
    if not (en._ok(fcf_) and fcf_ > 0):
        return ""
    bits = [f'Free cash flow is <b style="color:{UP}">positive</b>: {big(fcf_, cur)}'
            + (f' in FY{yr}' if yr else '')
            + (f' ({tr(fcf_ / rev_ * 100, 1)}% of revenue)' if en._ok(rev_) and rev_ > 0 else '')]
    its = ((b.get("basis") or {}).get("items") or {})
    o_, c_ = (its.get("ocf_ttm") or {}).get("val"), (its.get("capex_ttm") or {}).get("val")
    if en._ok(o_) and en._ok(c_):
        t_ = o_ - abs(c_)
        bits.append(f'last 12 months {big(t_, cur)} '
                    f'<span style="color:{UP if t_ > 0 else DOWN}">({"positive" if t_ > 0 else "negative"})</span> per SEC')
    return '<div class="gtext" style="margin-top:6px">' + " · ".join(bits) + '.</div>'


def _dcf_card(b, dec):
    """Discounted Cash Flow + reverse DCF (v5.62 eigene Funktion: auch ohne EPS-Pfad sichtbar).
    v5.64 (Besitzer): ohne positiven Free Cashflow (z. B. CoreWeave) wird der Block gar nicht gezeigt."""
    d = b["d"]
    if _dcf_ok(b):
        with st.container(border=True):
            H('<div class="panel-title">Discounted Cash Flow</div>')
            dv, rd = b.get("dcf"), b.get("rdcf")
            fl_ = _fcf_line(b)
            if fl_:
                H(fl_)
            if dv:
                up = (dv["value"] / d["last"] - 1) * 100
                H(f'<div class="plan"><div class="tile"><span class="k">DCF value</span>'
                  f'<span class="v">{tr(dv["value"], dec)}</span></div>'
                  f'<div class="tile"><span class="k">Versus today</span>'
                  f'<span class="v" style="color:{col(up)}">{pct(up)}</span></div></div>'
                  f'<div class="muted small">{tr(dv["discount"], 1)}% discount · {tr(dv["terminal"], 1)}% '
                  f'terminal growth · growth {tr(dv["growth"] * 0.85, 1)}% for 3 years, then fading to terminal by year '
                  f'10 · {tr(dv["terminal_share"], 0)}% of the value comes from the terminal value.</div>'
                  + (f'<div class="muted small" style="margin-top:4px">Starting cash flow normalised to '
                     f'{big(dv["fcf0"], d.get("currency") or "USD")} — the last year was far above the 3-year median.'
                     f'</div>' if dv.get("normalized") else '')
                  + '<div class="muted small" style="margin-top:4px">Kept realistic: starting growth at most '
                    f'{tr(en.DCF_G_CAP, 0)}%, discount rate at least {tr(en.DCF_R_MIN, 0)}%.</div>')
                if b.get("is_cyc"):
                    H('<div class="muted small" style="margin-top:4px">For a cyclical company the starting cash flow '
                      'depends on where it is in the cycle — read the DCF together with the path above.</div>')
            else:
                H('<div class="muted small">Free cash flow is not positive, so no DCF could be built.</div>')
            if rd:
                g0 = rd["growth"]
                cap = rd.get("capped")
                txt = (f'Today\'s price implies <b>{tr(g0, 1)}%</b> annual free cash flow growth '
                       f'over the next 10 years.')
                if cap == "above":
                    txt = (f'Today\'s price implies cash flow growth <b>above</b> {tr(g0, 0)}% '
                           f'— outside this range.')
                elif cap == "below":
                    txt = f'Today\'s price implies shrinking cash flow (below {tr(g0, 0)}%).'
                real = b["r"].get("fcf_cagr")
                if en._ok(real) and not cap:
                    fark = "above" if g0 > real else "below"
                    txt += (f' The company\'s actual free cash flow growth in recent years was '
                            f'{tr(real, 1)}% — the market expectation is {fark} that.')
                H(f'<div class="gtext">{txt}</div>')


def _value_future_tail(b, path, c6):
    """Historical P/E band neben dem EPS-Chart (Ende des Value-Path-Teils)."""
    with c6:
        with st.container(border=True):
            band, ps = b["band"], b.get("pe_ser")
            H('<div class="panel-title">Historical P/E Band</div><div class="muted small">Price ÷ trailing 12-month '
              'EPS from reported quarters (else the fiscal-year EPS) — where today\'s multiple sits versus its own '
              'history</div>')
            if ps is not None and len(ps) > 20:
                # v5.64: Bandlinien aus derselben Reihe wie die Linie (10. / 50. / 90. Perzentil)
                q10, q50, q90 = (float(ps.quantile(x)) for x in (0.1, 0.5, 0.9))
                hl = [(q90, f'90th pct · {tr(q90, 1)}x', DOWN), (q50, f'median · {tr(q50, 1)}x', MUT),
                      (q10, f'10th pct · {tr(q10, 1)}x', UP)]
                plot(line_fig([("P/E", ps.index, ps.values, ACCENT, False, False)],
                              height=250, suffix="x", hlines=hl, legend=False), key="v_peband")
            else:
                H('<div class="muted" style="padding:20px 0">No P/E history: the company had no positive trailing '
                  'earnings over these years, and a P/E is only defined for positive earnings.</div>')


_PEER_RE = re.compile(r"^[A-Z0-9][A-Z0-9.\-]{0,14}$")


def parse_peers(txt, sym):
    out = []
    for t in re.split(r"[,\s;]+", str(txt or "").upper()):
        t = t.strip()
        if t and t != sym and _PEER_RE.match(t) and t not in out:
            out.append(t)
    return out[:8]


def render_peer_editor(b, sym):
    """Rakip listesi: kaynağını göster, kullanıcı değiştirebilsin."""
    ovr = (ss.get("peer_ovr") or {}).get(sym)
    names = []
    for t in b["peers"]:
        v = b["vals"].get(t) or {}
        nm = v.get("name") or md.company_name(t)
        names.append(f"{t} ({nm})" if nm and nm != t else t)
    if names:      # v5.50: keine „—“-Platzhalter
        src_ = f'Peer source: <b>{esc(b["peer_src"])}</b> · ' if b.get("peer_src") else "Peers: "
        H(f'<div class="muted small" style="margin:0 0 6px">{src_}{esc(", ".join(names))}</div>')
    with st.expander("Edit peers"):
        H('<div class="muted small">Separate with commas. Foreign exchanges use the Yahoo symbol: SK Hynix '
          '<span class="mono">000660.KS</span>, Samsung <span class="mono">005930.KS</span>, Nanya '
          '<span class="mono">2408.TW</span>, Kioxia <span class="mono">285A.T</span>. Market caps are '
          'converted to dollars. Companies that are not listed (e.g. CXMT) can\'t be added.</div>')
        wk = f"peer_txt_{sym}"
        if wk not in ss:
            ss[wk] = ", ".join(b["peers"])
        st.text_input("Peers", key=wk, label_visibility="collapsed")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Apply", key=f"peer_apply_{sym}", **_wkw(st.button)):
                lst = parse_peers(ss.get(wk), sym)
                po = dict(ss.get("peer_ovr") or {})
                if lst:
                    po[sym] = lst
                else:
                    po.pop(sym, None)
                ss.peer_ovr = po
                st.rerun()
        with c2:
            if st.button("Reset to default", key=f"peer_reset_{sym}", disabled=not ovr, **_wkw(st.button)):
                po = dict(ss.get("peer_ovr") or {})
                po.pop(sym, None)
                ss.peer_ovr = po
                ss.pop(wk, None)
                st.rerun()


def _quote_card(kick, text, pills, by="Warren Buffett", big=False, up=False):
    """v5.35: Buffett-Zitatkarte (gelber 1-px-Rahmen, Anführungszeichen oben rechts, gelbe Pills) — Valuation.
    v5.52: big=True füllt die Karte großzügig (mehr Höhe, größere Schrift, Inhalt mittig)."""
    tags = "".join(f'<span class="on">{esc(p)}</span>' for p in pills)
    return (f'<div class="ltq-box{" big" if big else ""}{" up" if up else ""}"><div class="ltq"><div class="ltq-mark">“</div>'
            f'<div class="ltq-kick">{esc(kick)}</div><div class="ltq-txt">“{esc(text)}”</div>'
            f'<div class="ltq-foot"><span class="ltq-by">— {esc(by)}</span><span class="ltq-tags">{tags}</span>'
            f'</div></div></div>')


_PCOLS = ("pe", "fwd_pe", "ev_ebitda", "ps", "roe", "growth")    # v5.44: Spalten der Multiples Comparison
_FIN_WORDS = ("bank", "financial", "credit", "insurance", "capital markets", "mortgage", "asset management", "fintech",
              "lending")
_FIN_SYMS = {"SOFI", "JPM", "BAC", "C", "WFC", "GS", "MS", "SCHW", "COF", "AXP", "UPST", "AFRM", "LC", "HOOD", "PYPL",
             "ALLY", "USB", "PNC", "TFC", "BK", "STT", "BLK", "KRE", "KBE", "DBK.DE", "CBK.DE"}


_PSPEC = {"pe": (), "fwd_pe": (), "ev_ebitda": (), "ps": (), "roe": (0, False, "%"), "growth": (0, False, "%")}
_PHEAD = {"pe": "<th>P/E</th>", "fwd_pe": "<th>Fwd P/E</th>", "ev_ebitda": "<th>EV/EBITDA</th>",
          "ps": '<th title="Market value ÷ trailing 12-month revenue">P/S</th>',
          "roe": '<th title="Net income ÷ shareholders\' equity">ROE</th>',
          "growth": '<th title="Analysts\' next fiscal-year EPS estimate ÷ trailing 12-month EPS">Fwd EPS growth</th>'}
_FIN_DROP = {"c_eveb", "eveb", "evs", "c_dcf", "dcf", "owner", "eva"}


def _is_fin(d, sym=None):
    """v5.45: Bank / Fintech / Versicherer — dort sind EV/EBITDA, FCF-Rendite und Debt/Equity nicht aussagekräftig
    (Einlagen und Kredite sind das Geschäft, nicht Schulden), also ausblenden und nicht bewerten."""
    if str(sym or "").upper() in _FIN_SYMS:
        return True
    t = " ".join(str((d or {}).get(k) or "") for k in ("sector", "industry")).lower()
    return any(w in t for w in _FIN_WORDS)


def render_value_peers(b, sym):
    vals, peers, pm = b["vals"], b["peers"], b["pm"]
    if not peers:
        return
    # v5.51 (Besitzer): fehlende Peer-Kennzahlen gezielt nachladen (md.peer_refill: ein zweiter Abruf pro leerem Peer,
    #   am Cache vorbei, sonst die letzte gute Kopie von der Platte); danach die Mediane neu bilden
    try:
        if md.peer_refill(vals, [sym] + list(peers)):
            for k in list(pm):
                xs = [vals[p][k] for p in peers if p in vals and en._ok(vals[p].get(k)) and vals[p][k] > -1e6]
                pm[k] = float(np.median(xs)) if xs else float("nan")
    except Exception:
        pass
    # v5.50 (Besitzer): Karte / Tabelle nur, wenn genug belastbare Werte da sind — sonst kein leerer Kasten und keine
    #   Hinweis-Leiche; steht nur eine der beiden, nimmt sie die volle Breite. Firmen ganz ohne Kennzahl fallen weg.
    fig, smode = peer_scatter(sym, vals, peers)
    shown_ = [t for t in [sym] + list(peers) if vals.get(t)]
    # v5.45 (Besitzer): Spalte ohne einen einzigen belastbaren Wert fällt weg; bei Banken / Fintechs EV/EBITDA
    cols_ = [k for k in _PCOLS if not (k == "ev_ebitda" and _is_fin(b["d"], sym))
             and any(en._ok(vals[t].get(k)) for t in shown_)]
    shown_ = [t for t in shown_ if any(en._ok(vals[t].get(k)) for k in cols_)]
    show_mult = bool(cols_) and len(shown_) >= 2 and len([t for t in shown_ if t != sym]) >= 1
    names = [t for t in [sym] + list(peers) if vals.get(t)]
    order = sorted([t for t in names if en._ok(vals[t].get("fwd_pe")) and vals[t]["fwd_pe"] > 0],
                   key=lambda t: vals[t]["fwd_pe"])
    # v5.51 (Besitzer): kommt trotz Nachladen nichts Belastbares zusammen, entfällt der ganze Abschnitt — samt
    #   Überschrift und „Edit peers“ (keine Peer-Zeile ohne Grafik)
    if fig is None and not show_mult and len(order) < 2:
        if (ss.get("peer_ovr") or {}).get(sym):      # eigene Liste ohne Daten → automatische Peers (sonst gesperrt)
            po_ = dict(ss.get("peer_ovr") or {})
            po_.pop(sym, None)
            ss.peer_ovr = po_
            ss.pop(f"peer_txt_{sym}", None)
            st.toast("No data came back for your peer list — switched back to the automatic peers.")
            st.rerun()
        return
    H('<div class="sec-head" style="margin-top:18px"><span class="sec-no">03</span>'
      '<h3>Versus Peers</h3><span class="muted">Above the line: expensive for its growth</span></div>')
    render_peer_editor(b, sym)
    if fig is not None and show_mult:
        c1, c2 = st.columns([1, 1.25], gap="medium")
    else:
        c1 = c2 = st.container()
    if fig is not None:
        with c1, st.container(border=True):
            H('<div class="sec-head"><h3 style="font-size:15px">Growth / Multiple Map</h3>'
              '<span class="muted small" style="margin-left:auto">Circle size = market cap</span></div>')
            plot(fig, key="v_scatter")
            H('<div class="muted small">' + ('Horizontal: forward EPS growth (next fiscal-year estimate ÷ trailing 12 '
              'months) · Vertical: forward P/E.' if smode == "eps" else 'Too few analyst EPS forecasts — shown on '
              'sales instead: horizontal revenue growth, vertical P/S.')
              + ' The dashed line is the peers\' average trend.</div>')
    if show_mult:
        with c2, st.container(border=True):
            H('<div class="sec-head"><h3 style="font-size:15px">Multiples Comparison</h3>'
              '<span class="muted small" style="margin-left:auto">Coloured against the peer median</span>'
              '</div>')
            rows, marks_ = "", set()
            for t in shown_:
                v = vals.get(t)
                me = " me" if t == sym else ""
                nm = v.get("name") or ""
                nm = (nm[:16] + "…") if len(nm) > 17 else nm
                rows += (f'<tr class="{me.strip()}"><td><span style="display:flex;align-items:center;gap:9px">'
                         f'{avatar(t, 26, nm)}<span><b>{esc(t)}</b><div class="muted small">'
                         f'{esc(nm) if nm and nm != t else ""}'
                         f'{(" · " if nm and nm != t else "") + big(v.get("market_cap"), "USD") if en._ok(v.get("market_cap")) else ""}'
                         f'</div>'
                         f'</span></span></td>'
                         + "".join(_cell(v.get(k), pm.get(k), *_PSPEC[k], mark=_vmark(v, k), why=_nm(v, k))
                                   for k in cols_)
                         + "</tr>")
                if v.get("src") == "disk":
                    marks_.add("disk")
                for k_ in cols_:
                    mk_ = _vmark(v, k_)
                    if mk_:
                        marks_.add(mk_)
                    if not en._ok(v.get(k_)) and _nm(v, k_) not in ("", "n/a"):
                        marks_.add("nm")
            med = ("<tr class='med'><td>Peer median</td>"
                   + "".join(f'<td>{tr(pm.get(k), 0 if k in ("growth", "roe") else 1)}'
                             f'{"%" if k in ("growth", "roe") else ""}</td>' if en._ok(pm.get(k)) else "<td></td>"
                             for k in cols_)
                   + "</tr>")
            H('<div style="overflow-x:auto"><table class="ptab"><thead><tr><th>Company</th>'
              + "".join(_PHEAD[k] for k in cols_)
              + f'</tr></thead><tbody>{rows}{med}</tbody></table></div>')
            leg_ = [f'<span style="color:{UP}">green</span> = cheaper / stronger than the peer median, '
                    f'<span style="color:{DOWN}">red</span> = more expensive / weaker (±8% counts as in line)']
            if "*" in marks_:
                leg_.append("* computed by Pulse from SEC filings and the live price (Yahoo field missing)")
            if "≈" in marks_:
                leg_.append("≈ estimated from the earnings trend (no analyst forecast came back)")
            if "†" in marks_:
                leg_.append("† fallback: analysts' next-year EPS growth, or EV/sales in place of P/S")
            if "nm" in marks_:
                leg_.append("loss / neg. growth = the ratio is not meaningful for negative earnings or growth")
            if "disk" in marks_:
                leg_.append("some peers show their last saved figures — the source did not answer just now")
            H(f'<div class="muted small" style="margin-top:6px">{" · ".join(leg_)}</div>')
            me = vals.get(sym, {})
            note = ""          # v5.50: ohne Vergleichswerte kein Hinweistext
            if en._ok(me.get("fwd_pe")) and en._ok(pm.get("fwd_pe")) and pm["fwd_pe"]:
                prem = (me["fwd_pe"] / pm["fwd_pe"] - 1) * 100
                if abs(prem) < 3:
                    note = f"{sym} trades at about the same multiple as the peer median."
                else:
                    yon = "premium" if prem > 0 else "discount"
                    note = f"{sym} trades at a {tr(abs(prem), 0)}% {yon} to the peer median."
                    if en._ok(me.get("growth")) and en._ok(pm.get("growth")):
                        daha = me["growth"] > pm["growth"]
                        note += (" The premium is partly justified — its growth is above the median." if (prem > 0 and daha)
                                 else " Its growth is below the median, so the premium points to an expensive stock."
                                 if (prem > 0 and not daha)
                                 else " It trades at a discount despite above-median growth — worth a closer look."
                                 if (prem < 0 and daha)
                                 else " The discount fits its low growth.")
            if note:
                H(f'<div class="gtext">{esc(note)}</div>')
            band = b["band"]
            if band and band.get("pctile") is not None:
                H(f'<div class="planrow"><span class="l">Versus its own history</span>'
                  f'<span class="v">P/E {tr(band["current"], 1)} · {tr(band["pctile"], 0)}th percentile '
                  f'of recent years</span></div><div class="muted small">Band {tr(band["low"], 1)}x – '
                  f'{tr(band["high"], 1)}x, median {tr(band["median"], 1)}x '
                  f'({min(band["years"])}–{max(band["years"])}).</div>')
    # v5.51 (Besitzer): das Buffett-Zitat steht jetzt direkt unter „<Aktie> and S&P 500“ (render_value_cycle)
    # v4.4: "Growth and Net Margin" kaldırıldı — ileriye dönük F/K karşılaştırması tam genişlikte
    # v5.47 (Besitzer): nur Firmen mit Forward-P/E zeigen (keine leeren „n/a“-Balken); unter 2 Werten keine Karte
    if len(order) < 2:
        return
    with st.container(border=True):
        H('<div class="panel-title">Forward P/E Comparison</div><div class="muted small">Dashed '
          'line peer median · blue is the selected company</div>')
        plot(bar_fig(order, [("Fwd P/E", [vals[t].get("fwd_pe") for t in order],
                              [ACCENT if t == sym else "#4A515C" for t in order])],
                     height=260, suffix="x", hline=pm.get("fwd_pe"), hl_label="peer median",
                     legend=False, text=True), key="v_pfwd")
        est_ = [t for t in order if "fwd_pe" in (vals[t].get("est") or [])]
        miss_ = [t for t in names if t not in order]
        if est_ or miss_:
            bits_ = []
            if est_:
                bits_.append("≈ trend estimate (no analyst forecast): " + ", ".join(est_))
            if miss_:
                bits_.append("no forward P/E (losses or no data): " + ", ".join(miss_))
            H(f'<div class="muted small">{esc(" · ".join(bits_))}</div>')


def render_value_cycle(b):
    cyc, sea = b["cyc"], b["sea"]
    sym = b["d"].get("ticker") or ACTIVE
    H('<div class="sec-head" style="margin-top:18px"><span class="sec-no">04</span>'
      '<h3>Cyclicality</h3><span class="muted">What happens when the market falls, how volatile earnings are</span>'
      '</div>')
    if not cyc:
        H('<div class="muted">Not enough price history.</div>')
        return
    px, bench = b.get("px"), b.get("bench")
    c1, c2 = st.columns([1, 1.15], gap="medium")
    with c1:
        with st.container(border=True):
            lab = cyc["label"]
            lc = DOWN if "High" in lab else WARN if lab == "Cyclical" else ACCENT if lab == "Mixed" else UP
            H(f'<div style="display:flex;align-items:center;gap:10px"><span class="panel-title">Profile</span>'
              f'<span class="badge" style="color:{lc};background:{lc}1F">{esc(lab)}</span></div>')
            # v5.45 (Besitzer): Kennzahlen ohne belastbaren Wert werden ausgeblendet statt „—“ / „—%“
            raw_ = [("Beta", cyc.get("beta"), lambda x: tr(x, 2)),
                    ("Downside capture", cyc.get("down_capture"), lambda x: f'{tr(x, 0)}%'),
                    ("Upside capture", cyc.get("up_capture"), lambda x: f'{tr(x, 0)}%'),
                    ("Annual volatility", cyc.get("ann_vol"), lambda x: f'{tr(x, 1)}%'),
                    ("Revenue growth volatility", cyc.get("rev_vol"), lambda x: f'{tr(x, 1)}%'),
                    ("EPS growth volatility", cyc.get("eps_vol"), lambda x: f'{tr(x, 1)}%'),
                    ("Max drawdown (3 yrs)", cyc.get("max_dd"), lambda x: f'{tr(x, 1)}%'),
                    ("Years revenue shrank", cyc.get("rev_down_years"), str)]
            tiles = [(k, f(v)) for k, v, f in raw_ if en._ok(v)]
            H('<div class="vgrid">' + "".join(
                f'<div class="tile"><span class="k">{esc(k)}</span><span class="v">{v}</span></div>'
                for k, v in tiles) + "</div>")
            H('<div class="muted small" style="margin-top:8px">A downside capture above 100% means the stock '
              'falls harder than the index when the index falls. SPY is the reference.</div>')
            if cyc.get("drawdowns"):
                rows = ""
                for dd in cyc["drawdowns"][::-1]:
                    rows += (f'<div class="vrow"><span class="t">15%+ drawdown · {dd["bars"]} trading days</span>'
                             f'<span class="n" style="color:{DOWN}">{pct(dd["depth"])}</span>'
                             f'<span class="n">{"recovered" if dd["recovered"] else "ongoing"}</span></div>')
                H(f'<div style="font-size:12px;font-weight:700;color:{SOFT};margin-top:12px">Recent drawdown '
                  f'periods</div>{rows}')
    with c2:
        with st.container(border=True):
            H(f'<div class="panel-title">{esc(sym)} and S&amp;P 500</div><div class="muted small">Last 3 years, '
              f'start = 100</div>')
            if px is not None and bench is not None and len(px) > 60 and len(bench) > 60:
                a_ = px["Close"].tail(756)
                b2 = bench["Close"].reindex(a_.index).ffill().dropna()
                a_ = a_.reindex(b2.index)
                if len(a_) > 30 and float(a_.iloc[0]) and float(b2.iloc[0]):
                    na, nb = a_ / float(a_.iloc[0]) * 100, b2 / float(b2.iloc[0]) * 100
                    plot(line_fig([(sym, na.index, na.values, ACCENT, False, False),
                                   ("S&P 500", nb.index, nb.values, "#8D96A5", True, False)],
                                  height=250, hlines=[(100, "start", "#3A404A")]), key="v_rel")
                    diff = float(na.iloc[-1] - nb.iloc[-1])
                    H(f'<div class="muted small">Over 3 years {esc(sym)} {pct(float(na.iloc[-1]) - 100)}, '
                      f'S&amp;P 500 {pct(float(nb.iloc[-1]) - 100)} — difference '
                      f'<b style="color:{col(diff)}">{tr(diff, 1)} points</b>.</div>')
            else:
                H('<div class="muted">Not enough data for a comparison.</div>')
            # v5.51 (Besitzer): Buffett-Zitat direkt unter „<Aktie> and S&P 500“ — in derselben Karte, ruhig, kein
            #   eigener Block mehr zwischen den Abschnitten (vorher `.qmid` vor dem Forward-P/E-Vergleich)
            # v5.52 (Besitzer): Karte füllt den Platz großzügig, gleiches Gelb (#F5B544) und Stil wie die übrigen Zitate
            H(_quote_card("On quality", md.VAL_QUOTE_WONDERFUL, ["Wonderful company", "Fair price"], big=True))
    c3, c4 = st.columns([1.15, 1], gap="medium")
    with c3:
        with st.container(border=True):
            H('<div class="panel-title">Distance from Peak</div><div class="muted small">Each day, the loss versus the '
              'highest level up to that day — stock and index side by side</div>')
            if px is not None and len(px) > 60:
                ua = en.underwater(px["Close"].tail(756))
                ser = [(sym, ua.index, ua.values, DOWN, False, True)]
                if bench is not None and len(bench) > 60:
                    ub = en.underwater(bench["Close"].tail(756))
                    ser.append(("S&P 500", ub.index, ub.values, "#8D96A5", True, False))
                # v5.31: Achse bis +10 % (Kurve klebt am Hoch nicht mehr am Rand) + gestrichelte Nulllinie
                lows = [float(np.nanmin(s_[2])) for s_ in ser if len(s_[2])]
                lo = min(-30.0, (min(lows) if lows else -30.0) * 1.08)
                fig_uw = line_fig(ser, height=230, suffix="%")
                fig_uw.update_yaxes(range=[lo, 10], zeroline=False)
                fig_uw.add_hline(y=0, line=dict(color="#6B7380", width=1, dash="dash"))
                plot(fig_uw, key="v_uw")
    with c4:
        with st.container(border=True):
            H('<div class="panel-title">Seasonality</div>')
            if sea:
                ms = sea["months"]
                mode_ = sea.get("mode") or "own"
                labs = [MONTHS_TR[m["month"] - 1][:3] for m in ms]
                vals_ = [m["avg"] for m in ms]
                # v5.62: Monate aus dem S&P 500 (junge Aktie ohne eigene Werte) grau
                cols_ = [("#8D96A5" if m.get("src") == "bench" else (UP if (m["avg"] or 0) >= 0 else DOWN)) for m in ms]
                plot(bar_fig(labs, [("Average return", vals_, cols_)],
                             height=200, suffix="%", hline=0, legend=False), key="v_season")
                own_ = [m for m in ms if m.get("src", "own") == "own" and m["avg"] is not None] or \
                    [m for m in ms if m["avg"] is not None]
                best = max(own_, key=lambda m: m["avg"])
                worst = min(own_, key=lambda m: m["avg"])
                if mode_ == "own":
                    cap_ = f'Average return by month over the last {sea["n_years"]} years'
                elif mode_ == "short":
                    cap_ = (f'Listed recently — average by month over its {sea.get("n_months")} trading months '
                            f'(one or two values per month, a small sample)')
                else:
                    cap_ = (f'Listed recently — coloured bars use its own {sea.get("n_months")} months, grey bars are '
                            f'the S&amp;P 500 average for months it has not traded yet'
                            + (f' ({sea["bench_years"]} years)' if sea.get("bench_years") else ''))
                H(f'<div class="muted small">{cap_}</div>'
                  f'<div class="planrow" style="margin-top:8px"><span class="l">Strongest month</span>'
                  f'<span class="v" style="color:{UP}">{MONTHS_TR[best["month"] - 1]} '
                  f'{pct(best["avg"])} · {tr(best["win"], 0)}% positive</span></div>'
                  f'<div class="planrow"><span class="l">Weakest month</span>'
                  f'<span class="v" style="color:{DOWN}">{MONTHS_TR[worst["month"] - 1]} '
                  f'{pct(worst["avg"])} · {tr(worst["win"], 0)}% positive</span></div>'
                  f'<div class="muted small" style="margin-top:6px">Seasonality alone is not a signal; '
                  f'it misleads when the sample is small.</div>')
            else:
                H('<div class="muted">Not enough history.</div>')


def render_value_quality(b):
    fsc, zsc, cons = b["fsc"], b["zsc"], b["cons"]
    H('<div class="sec-head" style="margin-top:18px"><span class="sec-no">05</span>'
      '<h3>Balance-Sheet Consistency</h3><span class="muted">Does it keep moving the same way over the years, can it carry its debt'
      '</span></div>')
    c1, c2 = st.columns([1, 1], gap="medium")
    with c1:
        with st.container(border=True):
            if fsc:
                fc = UP if fsc["score"] >= 7 else WARN if fsc["score"] >= 4 else DOWN
                H(f'<div style="display:flex;align-items:center;gap:10px"><span class="panel-title">'
                  f'Piotroski F-Score</span><span class="badge" style="color:{fc};background:{fc}1F">'
                  f'{fsc["score"]} / 9 · {esc(fsc["label"])}</span></div>')
                rows = ""
                for c in fsc["checks"]:
                    ic, cc, bg = ("✓", UP, UP_BG) if c["ok"] else ("✕", DOWN, DOWN_BG)
                    rows += (f'<div class="vrow"><span class="ic" style="color:{cc};background:{bg}">{ic}</span>'
                             f'<span class="t">{esc(c["t"])}</span>'
                             f'<span class="n">{esc(c["note"])}</span></div>')
                H(rows + '<div class="muted small" style="margin-top:8px">Nine checks: profitability, '
                         'leverage/liquidity and efficiency. 7+ is strong, 3 or less is weak.</div>'
                  # v5.31: Buffett-Zitat im Stil der Long-Term-Karte (gelber Rahmen, Anführungszeichen, Pills)
                  + _quote_card("On value", md.VAL_QUOTE_PRICE, ("Price", "Value"), up=True))
            else:
                H('<div class="muted">The F-score needs statements for at least two years.</div>')
    with c2:
        with st.container(border=True):
            if zsc:
                zc = UP if zsc["zone"] == "Safe" else WARN if zsc["zone"] == "Grey zone" else DOWN
                H(f'<div style="display:flex;align-items:center;gap:10px"><span class="panel-title">'
                  f'Altman Z-Score</span><span class="badge" style="color:{zc};background:{zc}1F">'
                  f'{tr(zsc["z"], 2)} · {esc(zsc["zone"])}</span></div>'
                  f'<div class="muted small">above 2.99 safe · 1.81–2.99 grey zone · below that risky</div>'
                  + "".join(f'<div class="planrow"><span class="l">{esc(k)}</span>'
                            f'<span class="v">{tr(v, 2)}</span></div>'
                            for k, v in zsc["parts"].items()))
            if cons:
                cc = UP if cons["pct"] >= 80 else WARN if cons["pct"] >= 55 else DOWN
                H(f'<div style="display:flex;align-items:center;gap:10px;margin-top:14px">'
                  f'<span class="panel-title">Consistency</span>'
                  f'<span class="badge" style="color:{cc};background:{cc}1F">{cons["hit"]} / {cons["of"]} · '
                  f'{esc(cons["label"])}</span></div>')
                rows = ""
                for r in cons["rows"]:
                    ic, c_, bg = ("✓", UP, UP_BG) if r["ok"] else ("~", WARN, WARN_BG)
                    rows += (f'<div class="vrow"><span class="ic" style="color:{c_};background:{bg}">{ic}</span>'
                             f'<span class="t">{esc(r["t"])}</span>'
                             f'<span class="n">{r["hit"]}/{r["of"]} yrs</span></div>')
                H(rows)


try:
    main()
finally:
    _save_state()
