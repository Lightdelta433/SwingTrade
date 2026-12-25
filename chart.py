"""
========================================================================
 PULSE CHART  (chart.py)  —  v3
========================================================================
TradingView tarzı grafik bileşeninin Python tarafı:

  * `chart_data`   — seçilen zaman aralığı için gerçek OHLCV (gün içi / günlük)
  * `build_payload`— indikatörleri gerçek veriyle hesaplar, JSON'a çevirir
  * `render_chart` — bileşeni çizer ve kullanıcı olaylarını (çizim, alarm,
                     indikatör ayarı, grafik türü) Python'a geri verir
  * `check_alerts` — alarm koşullarını son barlara göre kontrol eder

Arayüz kodu `pulse_chart/index.html` dosyasındadır; bu klasörün app.py ile
aynı yerde olması gerekir.
========================================================================
"""

import base64
import json
import os
import re
import tempfile
import zlib

import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

import engine as en
import mock_data as md

CHART_VERSION = "6.0"
_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pulse_chart")
_INDEX = os.path.join(_DIR, "index.html")

# ----------------------------------------------------------------------
# Mum aralıkları — küçükten büyüğe sıralı (TradingView düzeni)
#   src : (yfinance periyodu, yfinance aralığı) · None = günlük geçmişten türet
#   agg : 0 yok · N saatlik barı N'erli topla · "W" haftalık · "M" aylık
#   bars: açılışta görünen mum sayısı
# ----------------------------------------------------------------------
INTERVALS = {
    "1m":  {"name": "1 minute", "adj": "1-minute",   "short": "1m",  "src": ("5d", "1m"),    "agg": 0,   "bars": 180},
    "5m":  {"name": "5 minutes", "adj": "5-minute",  "short": "5m",  "src": ("1mo", "5m"),   "agg": 0,   "bars": 160},
    "15m": {"name": "15 minutes", "adj": "15-minute", "short": "15m", "src": ("1mo", "15m"),  "agg": 0,   "bars": 130},
    "30m": {"name": "30 minutes", "adj": "30-minute", "short": "30m", "src": ("1mo", "30m"),  "agg": 0,   "bars": 120},
    "1h":  {"name": "1 hour", "adj": "1-hour",     "short": "1H",  "src": ("6mo", "1h"),   "agg": 0,   "bars": 120},
    "4h":  {"name": "4 hours", "adj": "4-hour",    "short": "4H",  "src": ("1y", "1h"),    "agg": 4,   "bars": 90},
    "1d":  {"name": "Daily", "adj": "daily",      "short": "1D",  "src": None,            "agg": 0,   "bars": 150},
    "1wk": {"name": "Weekly", "adj": "weekly",     "short": "1W",  "src": None,            "agg": "W", "bars": 160},
    "1mo": {"name": "Monthly", "adj": "monthly",    "short": "1M",  "src": None,            "agg": "M", "bars": 120},
}
INTERVAL_ORDER = ["1m", "5m", "15m", "30m", "1h", "4h", "1d", "1wk", "1mo"]
DEFAULT_INTERVAL = "1d"
# Eski sürümlerden gelen zaman aralığı kodları
LEGACY_TF = {"1G": "5m", "1H": "30m", "4S": "4h", "1A": "1d", "3A": "1d", "1Y": "1d",
             "5Y": "1wk", "Hf": "1wk"}


def norm_tf(tf):
    """Geçersiz ya da eski kodları geçerli bir aralığa çevirir."""
    if tf in INTERVALS:
        return tf
    return LEGACY_TF.get(tf, DEFAULT_INTERVAL)


def tf_name(tf):
    return INTERVALS[norm_tf(tf)]["name"]


def tf_short(tf):
    return INTERVALS[norm_tf(tf)]["short"]


def is_intraday(tf):
    return bool(INTERVALS[norm_tf(tf)]["src"])


def interval_list():
    """Bileşene gönderilecek liste: [anahtar, tam ad, kısa ad]."""
    return [[k, INTERVALS[k]["name"], INTERVALS[k]["short"]] for k in INTERVAL_ORDER]

# İndikatör varsayılanları — TradingView standartları, arayüzden değiştirilebilir
DEFAULT_CFG = {
    "sma": {"on": True, "ps": [20, 50, 100, 200],
            "cols": ["#5B8CFF", "#F5B544", "#C4B5FD", "#EF5350", "#22D3EE", "#F472B6"]},
    "nw": {"on": False, "h": 8.0, "mult": 3.0, "c": "#22D3EE"},
    "boll": {"on": False, "n": 20, "k": 2.0, "c": "#9AA4B2"},
    "sup": {"on": False, "n": 10, "mult": 3.0, "cu": "#26A69A", "cd": "#EF5350"},
    "vidya": {"on": False, "len": 10, "mom": 20, "mult": 2.0, "cu": "#26A69A", "cd": "#EF5350"},
    "vstop": {"on": False, "n": 20, "mult": 2.0, "cu": "#26A69A", "cd": "#EF5350"},
    # v4.0: yalnızca en önemli 3–4 bölge (uzak / ikincil seviyeler çizilmez)
    "zones": {"on": True, "lookback": 300, "left": 8, "right": 8, "merge": 0.6, "max": 4,
              "cs": "#26A69A", "cr": "#EF5350"},
    "gaps": {"on": True, "lookback": 260, "min": 0.25, "max": 2, "cs": "#26A69A", "cr": "#EF5350"},
    "legend": {"on": False},
    "vol": {"on": True, "cu": "#26A69A", "cd": "#EF5350"},
    "rsi": {"on": True, "len": 14, "ob": 70, "os": 30, "c": "#C4B5FD"},
    "macd": {"on": False, "f": 12, "s": 26, "sig": 9, "c": "#5B8CFF", "cs": "#F5B544"},
    "wt": {"on": False, "n1": 10, "n2": 21, "ob": 60, "os": -60, "c": "#22D3EE", "cs": "#F5B544"},
    "stoch": {"on": False, "k": 14, "d": 3, "smooth": 3, "ob": 80, "os": 20,
              "c": "#5B8CFF", "cs": "#F5B544"},
    "atr": {"on": False, "n": 14, "c": "#F5B544"},
    "div": {"on": False, "src": "rsi", "left": 5, "right": 5, "hidden": True, "min": 3},
    # v5.72 (Besitzer): Kerzenfarben (Doppelklick auf die Kerzen) — Körper / Rahmen / Docht je bullisch / bärisch,
    # Farben als #RRGGBB oder mit Deckkraft #RRGGBBAA; prev = nach dem Vortagesschluss färben
    "candle": {"on": True, "body": True, "border": True, "wick": True, "prev": False,
               "bu": "#26A69A", "bd": "#EF5350", "ru": "#26A69A", "rd": "#EF5350", "wu": "#26A69A", "wd": "#EF5350"},
}
CONDS = {"cross": "crosses", "above": "rises above", "below": "falls below",
         "cross_up": "crosses above", "cross_dn": "crosses below"}
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
_HEX8 = re.compile(r"^#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?$")


def _color(v, fallback, alpha=False):
    v = str(v or "")
    return v if (_HEX8 if alpha else _HEX).match(v) else fallback


def merge_cfg(user):
    """Kullanıcı ayarlarını varsayılanlarla birleştirir ve sınırlar içinde tutar."""
    out = {}
    for k, d in DEFAULT_CFG.items():
        cur = dict(d)
        u = (user or {}).get(k) or {}
        for f, v in u.items():
            if f not in cur:
                continue
            if f == "ps":
                try:
                    v = [int(x) for x in v if 1 < int(x) < 1000][:6] or d["ps"]
                except (TypeError, ValueError):
                    v = d["ps"]
            elif f == "cols":
                try:
                    v = [_color(x, d["cols"][i % len(d["cols"])]) for i, x in enumerate(list(v)[:6])] or d["cols"]
                except TypeError:
                    v = d["cols"]
            elif isinstance(d[f], str) and d[f].startswith("#"):
                v = _color(v, d[f], alpha=(k == "candle"))
            elif isinstance(d[f], bool):
                v = bool(v)
            elif isinstance(d[f], (int, float)):
                try:
                    v = type(d[f])(v)
                except (TypeError, ValueError):
                    v = d[f]
            cur[f] = v
        cur["on"] = bool(cur.get("on"))
        out[k] = cur
    if out["div"]["src"] not in ("rsi", "macd", "wt", "many"):
        out["div"]["src"] = "rsi"
    out["div"]["min"] = int(min(12, max(1, out["div"].get("min", 3))))      # v5.8: "Many indicators" eşiği
    out["rsi"]["len"] = int(min(100, max(2, out["rsi"]["len"])))
    out["macd"]["s"] = int(max(out["macd"]["f"] + 1, out["macd"]["s"]))
    out["zones"]["lookback"] = int(min(1200, max(60, out["zones"]["lookback"])))
    out["zones"]["max"] = int(min(4, max(2, out["zones"]["max"])))
    out["gaps"]["lookback"] = int(min(2000, max(20, out["gaps"]["lookback"])))
    out["gaps"]["min"] = float(min(10.0, max(0.05, out["gaps"]["min"])))
    out["gaps"]["max"] = int(min(3, max(1, out["gaps"]["max"])))
    out["nw"]["h"] = float(min(100.0, max(1.0, out["nw"]["h"])))
    out["boll"]["n"] = int(min(200, max(2, out["boll"]["n"])))
    out["stoch"]["k"] = int(min(100, max(2, out["stoch"]["k"])))
    out["atr"]["n"] = int(min(100, max(2, out["atr"]["n"])))
    out["sup"]["n"] = int(min(100, max(2, out["sup"]["n"])))
    out["vstop"]["n"] = int(min(100, max(2, out["vstop"]["n"])))
    out["vidya"]["len"] = int(min(100, max(2, out["vidya"]["len"])))
    out["vidya"]["mom"] = int(min(200, max(2, out["vidya"]["mom"])))
    return out


_OHLC_AGG = {"Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum"}


def _to_4h(df, k=4):
    """Saatlik barları gün içinde k'şarlı gruplayıp 4 saatlik mum üretir (TradingView gibi
    seans başından sayar; yarım kalan son grup kendi mumu olur)."""
    if df is None or df.empty:
        return df
    idx = pd.DatetimeIndex(df.index)
    day = idx.normalize().to_numpy()
    gid = np.zeros(len(df), dtype=np.int64)
    g, cnt = 0, 0
    for i in range(len(df)):
        if i and (day[i] != day[i - 1] or cnt >= k):
            g += 1
            cnt = 0
        gid[i] = g
        cnt += 1
    out = df.groupby(gid).agg(**{c: (c, f) for c, f in _OHLC_AGG.items()})
    out.index = pd.DatetimeIndex(idx[np.searchsorted(gid, out.index.to_numpy())], name="Date")
    out.attrs["src"] = df.attrs.get("src", "real")
    return out


def _resample(df, rule):
    """Günlük barları haftalığa / aylığa çevirir."""
    if df is None or df.empty:
        return df
    out = df.resample(rule).agg(_OHLC_AGG).dropna(subset=["Close"])
    out.attrs["src"] = df.attrs.get("src", "real")
    return out


def _to_weekly(df):
    return _resample(df, "W-FRI")


def _to_monthly(df):
    try:
        return _resample(df, "ME")
    except ValueError:          # eski pandas
        return _resample(df, "M")


# ----------------------------------------------------------------------
# Lookback (geriye bakış) — mum aralığından bağımsız: "son 1 ay, 4 saatlik mumlarla"
#   days: takvim günü · sess: son N işlem günü · None = tüm geçmiş
# ----------------------------------------------------------------------
LOOKBACKS = {
    "1D":  {"name": "1 day",    "sess": 1},
    "5D":  {"name": "5 days",   "sess": 5},
    "1M":  {"name": "1 month",  "days": 31},
    "3M":  {"name": "3 months", "days": 92},
    "6M":  {"name": "6 months", "days": 183},
    "YTD": {"name": "Year to date", "ytd": True},
    "1Y":  {"name": "1 year",   "days": 366},
    "2Y":  {"name": "2 years",  "days": 731},
    "5Y":  {"name": "5 years",  "days": 1827},
    "MAX": {"name": "All data"},
}
LOOKBACK_ORDER = list(LOOKBACKS)
DEFAULT_LOOKBACK = "6M"
# yfinance'in gün içi veriyi geriye ne kadar verdiği (gün)
INTRADAY_LIMIT = {"1m": 7, "5m": 60, "15m": 60, "30m": 60, "1h": 730, "4h": 730}
MAX_KEEP = 6000


def norm_lb(lb):
    return lb if lb in LOOKBACKS else DEFAULT_LOOKBACK


def lb_days(lb):
    """Lookback'in yaklaşık takvim günü karşılığı (veri çekme periyodu seçmek için)."""
    spec = LOOKBACKS[norm_lb(lb)]
    if "sess" in spec:
        return spec["sess"] * 1.5 + 2
    if spec.get("ytd"):
        return (pd.Timestamp.today() - pd.Timestamp(year=pd.Timestamp.today().year, month=1, day=1)).days + 1
    return spec.get("days") or 1e9


def _intraday_period(tf, lb):
    """Gün içi aralık için yfinance periyodu: lookback + gösterge ısınması, sınırı aşmadan."""
    need = lb_days(lb)
    if tf == "1m":
        return "7d"
    if tf in ("5m", "15m", "30m"):
        return "1mo" if need <= 12 else "60d"
    return "3mo" if need <= 35 else "1y" if need <= 200 else "730d"


def lookback_start(idx, lb):
    """Görünür aralığın başlangıç zamanı (None = hepsi)."""
    if idx is None or len(idx) == 0:
        return None
    spec = LOOKBACKS[norm_lb(lb)]
    last = pd.Timestamp(idx[-1])
    if "sess" in spec:
        days = pd.DatetimeIndex(idx).normalize().unique()
        return days[-min(len(days), spec["sess"])]
    if spec.get("ytd"):
        return pd.Timestamp(year=last.year, month=1, day=1, tz=last.tz)
    if spec.get("days"):
        return last - pd.Timedelta(days=spec["days"])
    return None


def visible_bars(full, lb):
    """Lookback penceresine düşen mum sayısı (en az 1)."""
    if full is None or full.empty:
        return 0
    start = lookback_start(full.index, lb)
    if start is None:
        return len(full)
    try:
        n = int((full.index >= start).sum())
    except TypeError:
        n = int((full.index.tz_localize(None) >= start.tz_localize(None)).sum())
    return max(1, n)


def chart_data(sym, tf, lb=None):
    """(veri, gösterilecek mum sayısı, gün içi mi). `lb` verilirse görünür mum sayısı
    lookback penceresinden hesaplanır; verilmezse aralığın varsayılan mum sayısı kullanılır."""
    spec = INTERVALS[norm_tf(tf)]
    tfn = norm_tf(tf)
    if spec["src"]:
        period, interval = spec["src"]
        if lb is not None:
            period = _intraday_period(tfn, lb)
        full = md.get_intraday(sym, period, interval)
        if len(full) > 10:
            if spec["agg"]:
                full = _to_4h(full, int(spec["agg"]))
            n = visible_bars(full, lb) if lb is not None else min(len(full), spec["bars"])
            return full, n, True
        daily = md.get_history(sym)          # gün içi veri yoksa günlüğe düş
        n = visible_bars(daily, lb) if lb is not None else min(len(daily) or 150, INTERVALS["1d"]["bars"])
        return daily, n, False
    daily = md.get_history_max(sym) if (lb is not None and norm_lb(lb) == "MAX") else md.get_history(sym)
    if daily.empty:
        return daily, spec["bars"], False
    out = _to_weekly(daily) if spec["agg"] == "W" else \
        _to_monthly(daily) if spec["agg"] == "M" else daily
    n = visible_bars(out, lb) if lb is not None else min(len(out), spec["bars"])
    return out, n, False


def lookback_note(full, tf, lb, bars, intraday):
    """Seçilen lookback + mum aralığı tam karşılanamıyorsa kısa açıklama (yoksa "")."""
    if full is None or full.empty:
        return ""
    tfn, lbn = norm_tf(tf), norm_lb(lb)
    if is_intraday(tfn) and not intraday:
        return "No intraday data for this symbol — showing daily candles."
    start = lookback_start(full.index, lbn)
    if start is not None and pd.Timestamp(full.index[0]) > start and tfn in INTRADAY_LIMIT:
        return (f"{INTERVALS[tfn]['adj'].capitalize()} candles only go back about {INTRADAY_LIMIT[tfn]} days — "
                f"showing all available data. Pick a larger candle interval to see the full "
                f"{LOOKBACKS[lbn]['name']}.")
    if bars > MAX_KEEP:
        return f"Showing the last {MAX_KEEP:,} candles — pick a larger candle interval for the full range."
    if bars < 3:
        return (f"Only {bars} candle{'s' if bars != 1 else ''} in this period — "
                f"pick a smaller candle interval.")
    return ""


def _ser(s, dec=6):
    out = []
    for v in s:
        try:
            f = float(v)
        except (TypeError, ValueError):
            out.append(None)
            continue
        out.append(None if f != f else round(f, dec))
    return out


@st.cache_data(ttl=900, show_spinner=False)
def build_payload(sym, tf, cfg_json, data_token, max_bars=900, lb=None):
    """Grafiğin ihtiyaç duyduğu her şeyi tek bir JSON'a toplar (hepsi gerçek veriden)."""
    cfg = merge_cfg(json.loads(cfg_json))
    full, bars_n, intraday = chart_data(sym, tf, lb)
    if full.empty:
        return {"ok": False, "sym": sym}
    bars_n = int(min(bars_n, MAX_KEEP))
    # Görünür aralıktan biraz fazlasını gönder: kullanıcı geriye kaydırabilsin
    keep = int(min(len(full), MAX_KEEP, max(max_bars, bars_n + max(300, bars_n // 2))))
    df = full.tail(keep)
    ind = {}
    if cfg["sma"]["on"]:
        for p in cfg["sma"]["ps"]:
            ind["sma%d" % p] = _ser(en.sma(full["Close"], p).tail(keep))
    if cfg["nw"]["on"]:
        up, lo, mid = en.nadaraya_watson(df["Close"], cfg["nw"]["h"], cfg["nw"]["mult"])
        ind["nw_up"], ind["nw_lo"], ind["nw_mid"] = _ser(up), _ser(lo), _ser(mid)
    if cfg["boll"]["on"]:
        bu, bm, bl = en.bollinger(full["Close"], cfg["boll"]["n"], cfg["boll"]["k"])
        ind["bb_up"], ind["bb_mid"], ind["bb_lo"] = _ser(bu.tail(keep)), _ser(bm.tail(keep)), _ser(bl.tail(keep))
    if cfg["sup"]["on"]:
        sl, sd = en.supertrend(full, cfg["sup"]["n"], cfg["sup"]["mult"])
        ind["sup"], ind["sup_dir"] = _ser(sl.tail(keep)), _ser(sd.tail(keep), 0)
    if cfg["vidya"]["on"]:
        vv, vu, vl, vd, flips = en.vidya(full, cfg["vidya"]["len"], cfg["vidya"]["mom"], cfg["vidya"]["mult"])
        ind["vid"], ind["vid_up"], ind["vid_lo"] = _ser(vv.tail(keep)), _ser(vu.tail(keep)), _ser(vl.tail(keep))
        ind["vid_dir"] = _ser(vd.tail(keep), 0)
        off = len(full) - keep
        ind["vid_flips"] = [[f["i"] - off, f["dir"], round(f["p"], 6)] for f in flips if f["i"] >= off]
    if cfg["vstop"]["on"]:
        vs, vsd = en.volatility_stop(full, cfg["vstop"]["n"], cfg["vstop"]["mult"])
        ind["vstop"], ind["vstop_dir"] = _ser(vs.tail(keep)), _ser(vsd.tail(keep), 0)
    if cfg["stoch"]["on"]:
        sk, sd2 = en.stoch(full, cfg["stoch"]["k"], cfg["stoch"]["d"], cfg["stoch"]["smooth"])
        ind["stoch_k"], ind["stoch_d"] = _ser(sk.tail(keep)), _ser(sd2.tail(keep))
    if cfg["atr"]["on"]:
        ind["atr"] = _ser(en.atr(full, cfg["atr"]["n"]).tail(keep))
    rsi = macd_line = wt1 = None
    if cfg["rsi"]["on"] or (cfg["div"]["on"] and cfg["div"]["src"] == "rsi"):
        rsi = en.rsi(full["Close"], cfg["rsi"]["len"]).tail(keep)
        if cfg["rsi"]["on"]:
            ind["rsi"] = _ser(rsi)
    if cfg["macd"]["on"] or (cfg["div"]["on"] and cfg["div"]["src"] == "macd"):
        line, sig, hist = en.macd(full["Close"], cfg["macd"]["f"], cfg["macd"]["s"], cfg["macd"]["sig"])
        macd_line = line.tail(keep)
        if cfg["macd"]["on"]:
            ind["macd"], ind["macd_sig"], ind["macd_hist"] = \
                _ser(macd_line), _ser(sig.tail(keep)), _ser(hist.tail(keep))
    if cfg["wt"]["on"] or (cfg["div"]["on"] and cfg["div"]["src"] == "wt"):
        a, b = en.wavetrend(full, cfg["wt"]["n1"], cfg["wt"]["n2"])
        wt1 = a.tail(keep)
        if cfg["wt"]["on"]:
            ind["wt1"], ind["wt2"] = _ser(wt1), _ser(b.tail(keep))
    zones = []
    if cfg["zones"]["on"]:
        z = cfg["zones"]
        zones = key_zones(en.ranked_sr_zones(df, z["lookback"], z["left"], z["right"], z["merge"], 14),
                          float(df["Close"].iloc[-1]), z["max"])
    gaps = []
    if cfg["gaps"]["on"]:
        g = cfg["gaps"]
        gaps = [{"lo": round(x["lo"], 6), "hi": round(x["hi"], 6), "kind": x["kind"], "dir": x["dir"],
                 "start": x["i"], "pct": round(x["pct"], 2)}
                for x in en.price_gaps(df, g["lookback"], g["min"], g["max"])]
    divs = []
    if cfg["div"]["on"] and cfg["div"]["src"] == "many":     # v5.8: 12 indikatör birden (onaylı sinyaller)
        off = len(full) - keep
        try:
            many = en.div_many(full, {"prd": cfg["div"]["left"], "min_n": cfg["div"]["min"],
                                      "kinds": 2 if cfg["div"]["hidden"] else 0}, i_from=off)
        except Exception:
            many = []
        divs = [dict(d_, i1=d_["i1"] - off, i2=d_["i2"] - off, t=d_["t"] - off) for d_ in many if d_["i1"] >= off][-40:]
    elif cfg["div"]["on"]:
        osc = {"rsi": rsi, "macd": macd_line, "wt": wt1}.get(cfg["div"]["src"])
        if osc is not None:
            divs = en.divergences(df, osc, cfg["div"]["left"], cfg["div"]["right"],
                                  hidden=cfg["div"]["hidden"])
    bars = [[int(pd.Timestamp(ts).value // 10 ** 6), round(float(o), 6), round(float(h), 6),
             round(float(lo2), 6), round(float(c), 6), float(v)]
            for ts, o, h, lo2, c, v in zip(df.index, df["Open"], df["High"], df["Low"],
                                           df["Close"], df["Volume"])]
    d = md.get_company_detail(sym)
    name = (d or {}).get("name") or md.company_name(sym)
    dec = 4 if sym.endswith("=X") else (0 if float(df["Close"].iloc[-1]) >= 10000 else 2)
    return {"ok": True, "sym": sym, "name": name, "dec": dec,
            "src": df.attrs.get("src", "real"), "intraday": intraday,
            "interval": norm_tf(tf), "intervalName": tf_name(tf), "intervals": interval_list(),
            "bars": bars, "ind": ind, "zones": zones, "gaps": gaps, "divs": divs, "cfg": cfg,
            "visible": bars_n, "lookback": norm_lb(lb) if lb is not None else ""}


ZONE_MAX_DIST = 18.0     # fiyata bundan uzak bantlar çizilmez (%)


def key_zones(zones, px, n=4):
    """En önemli n bant: fiyatın hemen üstündeki direnç ve hemen altındaki destek her zaman,
    kalan yerler güce göre. Zayıf ("Weak") ve uzak bantlar elenir."""
    n = int(max(1, n))
    mid = lambda z: (z["lo"] + z["hi"]) / 2.0
    near = [z for z in zones if px > 0 and abs(mid(z) / px - 1) * 100 <= ZONE_MAX_DIST]
    strong = [z for z in near if not z.get("weak")] or near
    pick = []
    above = sorted([z for z in strong if mid(z) >= px], key=lambda z: mid(z))
    below = sorted([z for z in strong if mid(z) < px], key=lambda z: -mid(z))
    for grp in (above, below):
        if grp:
            pick.append(grp[0])
    for z in sorted(strong, key=lambda z: -z.get("pct", 0)):
        if len(pick) >= n:
            break
        if z not in pick:
            pick.append(z)
    return sorted(pick[:n], key=lambda z: -z.get("pct", 0))


def data_token(sym, tf, lb=None):
    """Fiyat verisi değişince payload önbelleği yenilensin."""
    full, n, _ = chart_data(sym, tf, lb)
    if full.empty:
        return "none"
    return "%s|%d|%d|%s|%.6g" % (full.attrs.get("src"), len(full), n, full.index[-1],
                                 float(full["Close"].iloc[-1]))


# ----------------------------------------------------------------------
# Bileşen
# ----------------------------------------------------------------------
UI_VERSION = "6.0"     # pulse_chart/index.html içindeki <meta name="pulse-ui"> ile aynı olmalı


def frontend_version():
    """Sunucudaki pulse_chart/index.html sürümü; dosya yoksa None, işaret yoksa 'old'."""
    try:
        with open(_INDEX, encoding="utf-8") as fh:
            head = fh.read(4000)
    except OSError:
        return None
    m = re.search(r'name="pulse-ui"\s+content="([^"]+)"', head)
    return m.group(1) if m else "old"


@st.cache_resource(show_spinner=False)
def _component():
    if not os.path.isfile(_INDEX):
        return None
    try:
        return components.declare_component("pulse_chart", path=_DIR)
    except Exception:
        return None


def missing_frontend():
    return not os.path.isfile(_INDEX)


# ----------------------------------------------------------------------
# v4.8 — sıralanabilir liste (izleme listeleri): ⋮⋮ ile sürükle-bırak, ↑ / ↓, isteğe bağlı kaldır
# ----------------------------------------------------------------------
_LIST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pulse_list")
_LIST_INDEX = os.path.join(_LIST_DIR, "index.html")


# v5.0: bileşen uygulamaya gömülü — pulse_list/index.html yüklenmemiş olsa bile sürükle-bırak çalışır.
# (_LIST_B64, pulse_list/index.html dosyasının birebir base64 kopyasıdır; sürüm testleri eş olduğunu doğrular.)
_LIST_B64 = (
    "PCFkb2N0eXBlIGh0bWw+CjxodG1sIGxhbmc9ImVuIj4KPGhlYWQ+CjxtZXRhIGNoYXJzZXQ9InV0Zi04Ij4KPG1ldGEgbmFtZT0i"
    "cHVsc2UtbGlzdCIgY29udGVudD0iNS4zMCI+CjxtZXRhIG5hbWU9InZpZXdwb3J0IiBjb250ZW50PSJ3aWR0aD1kZXZpY2Utd2lk"
    "dGgsaW5pdGlhbC1zY2FsZT0xIj4KPHRpdGxlPlB1bHNlIHNvcnRhYmxlIGxpc3Q8L3RpdGxlPgo8c3R5bGU+Ci8qIFB1bHNlIOKA"
    "lCBzxLFyYWxhbmFiaWxpciBsaXN0ZSAoaXpsZW1lIGxpc3RlbGVyaSkuIHY1LjA6IHNhdMSxcsSxbiBIRVJIQU5HxLAgYmlyIHll"
    "cmluZGVuIHPDvHLDvGtsZQogICAoZmFyZTogNiBweCBoYXJla2V0bGUgYmHFn2xhciDCtyBkb2t1bm1hdGlrOiBiYXPEsWzEsSB0"
    "dXQsIHNvbnJhIHPDvHLDvGtsZSksIOKLruKLriB0dXRhbWFjxLEgYW7EsW5kYSBzw7xyw7xrbGVyLAogICDihpEgLyDihpMgb2ts"
    "YXLEsSB0ZWsga29udW0gdGHFn8Sxcjsg4piA77iPIC8g8J+MmSBzZWFucyBkxLHFn8SxIHNhdMSxcsSxIHNhxJ9hIHlhc2zEsSBn"
    "w7ZzdGVyaWxpci4KICAgdjUuMjogaGVkZWYgPSDEsE1MRUPEsE4gQUxUSU5EQUvEsCBzYXTEsXIgKHR1dHVsYW4gbm9rdGFkYW4g"
    "YmHEn8SxbXPEsXopOyBkacSfZXIgc2F0xLFybGFyIHllcmluZGUga2FsxLFyLAogICBtYXZpIGVrbGVtZSDDp2l6Z2lzaSAoKyB5"
    "ZW5pIHPEsXJhIG51bWFyYXPEsSkgYsSxcmFrxLFsYWNhayB5ZXJpIHRhbSBnw7ZzdGVyaXI7IGLEsXJha8SxbmNhIHRhbSBzcGxp"
    "Y2UgdGHFn8SxbWEuICovCjpyb290ey0tYmc6dHJhbnNwYXJlbnQ7LS1yb3c6IzBGMTExNTstLXJvd2g6IzE1MTkyMjstLWxpbmU6"
    "IzFDMUYyNTstLXR4dDojRUNFRUYxOy0tbXV0OiM4RDk2QTU7LS1kaW06IzVCNjI3MDsKIC0tYWNjOiM1QjhDRkY7LS11cDojM0RE"
    "Qzk3Oy0tZG93bjojRjg3MTcxOy0tc2VsOiMxNTE5MjI7LS1zZWxiZDojOEFCNEY4Oy0tc2VsYmc6cmdiYSgxMzgsMTgwLDI0OCwu"
    "MTApfQo6cm9vdC5saWdodHstLXJvdzojRkZGRkZGOy0tcm93aDojRjNGNUY5Oy0tbGluZTojRTZFOUVGOy0tdHh0OiMxNDE3MUM7"
    "LS1tdXQ6IzVCNjQ3NTstLWRpbTojOUFBMkIxOy0tc2VsOiNFRUYyRkI7CiAtLXNlbGJkOiMxQTczRTg7LS1zZWxiZzojRThGMEZF"
    "fQoqe2JveC1zaXppbmc6Ym9yZGVyLWJveH0KW2hpZGRlbl17ZGlzcGxheTpub25lICFpbXBvcnRhbnR9Cmh0bWwsYm9keXttYXJn"
    "aW46MDtwYWRkaW5nOjA7YmFja2dyb3VuZDp2YXIoLS1iZyk7Y29sb3I6dmFyKC0tdHh0KTsKIGZvbnQtZmFtaWx5OiJTb3VyY2Ug"
    "U2FucyAzIiwiU291cmNlIFNhbnMgUHJvIixzeXN0ZW0tdWksLWFwcGxlLXN5c3RlbSwiU2Vnb2UgVUkiLHNhbnMtc2VyaWY7Zm9u"
    "dC1zaXplOjEzcHg7CiAtd2Via2l0LWZvbnQtc21vb3RoaW5nOmFudGlhbGlhc2VkO292ZXJmbG93OmhpZGRlbn0KI3dyYXB7cG9z"
    "aXRpb246cmVsYXRpdmU7b3ZlcmZsb3cteTphdXRvO292ZXJmbG93LXg6aGlkZGVuO292ZXJzY3JvbGwtYmVoYXZpb3I6Y29udGFp"
    "bjtwYWRkaW5nOjAgMnB4fQojd3JhcDo6LXdlYmtpdC1zY3JvbGxiYXJ7d2lkdGg6OHB4fQojd3JhcDo6LXdlYmtpdC1zY3JvbGxi"
    "YXItdGh1bWJ7YmFja2dyb3VuZDpjb2xvci1taXgoaW4gc3JnYix2YXIoLS1hY2MpIDMwJSwjMkEyRjM3KTtib3JkZXItcmFkaXVz"
    "OjhweH0KLmhkcntkaXNwbGF5OmdyaWQ7YWxpZ24taXRlbXM6Y2VudGVyO2dhcDo4cHg7cGFkZGluZzo2cHggOHB4IDdweCA4cHg7"
    "Zm9udC1zaXplOjEwLjVweDtmb250LXdlaWdodDo3MDA7CiBsZXR0ZXItc3BhY2luZzouMDdlbTt0ZXh0LXRyYW5zZm9ybTp1cHBl"
    "cmNhc2U7Y29sb3I6dmFyKC0tZGltKTtib3JkZXItYm90dG9tOjFweCBzb2xpZCB2YXIoLS1saW5lKX0KLmxpc3R7cG9zaXRpb246"
    "cmVsYXRpdmU7bGlzdC1zdHlsZTpub25lO21hcmdpbjowO3BhZGRpbmc6MH0KLnJvd3tkaXNwbGF5OmdyaWQ7YWxpZ24taXRlbXM6"
    "Y2VudGVyO2dhcDo4cHg7cGFkZGluZzo2cHggOHB4O2JvcmRlci1yYWRpdXM6MTBweDsKIGJhY2tncm91bmQ6dHJhbnNwYXJlbnQ7"
    "cG9zaXRpb246cmVsYXRpdmU7dXNlci1zZWxlY3Q6bm9uZTstd2Via2l0LXVzZXItc2VsZWN0Om5vbmU7LXdlYmtpdC10b3VjaC1j"
    "YWxsb3V0Om5vbmU7CiB0cmFuc2l0aW9uOmJhY2tncm91bmQgLjEycyBlYXNlLGJveC1zaGFkb3cgLjEycyBlYXNlLG9wYWNpdHkg"
    "LjEycyBlYXNlfQoucm93Ky5yb3c6OmJlZm9yZXtjb250ZW50OiIiO3Bvc2l0aW9uOmFic29sdXRlO2xlZnQ6MTBweDtyaWdodDox"
    "MHB4O3RvcDowO2hlaWdodDoxcHg7YmFja2dyb3VuZDp2YXIoLS1saW5lKTsKIHBvaW50ZXItZXZlbnRzOm5vbmV9Ci5yb3c6aG92"
    "ZXI6OmJlZm9yZSwucm93OmhvdmVyKy5yb3c6OmJlZm9yZSwucm93LnNlbDo6YmVmb3JlLC5yb3cuc2VsKy5yb3c6OmJlZm9yZXtv"
    "cGFjaXR5OjB9Ci5yb3c6aG92ZXJ7YmFja2dyb3VuZDp2YXIoLS1yb3doKX0KLyogdjUuMzAgKE93bmVyKTogamVkZSBaZWlsZSBo"
    "YXQgbGlua3MgZWluZSBkZXplbnRlIGJsYXVlIEthbnRlOyBkaWUgZ2V3w6RobHRlIGVpbmUga3LDpGZ0aWdlLiBCZWltIEFudGlw"
    "cGVuIG9kZXIKICAgR3JlaWZlbiAoRHJhZykgbGV1Y2h0ZXQgZGVyIFJhaG1lbiBydW5kdW0gYmxhdSwgYmVpbSBMb3NsYXNzZW4g"
    "c3ByaW5ndCBlciB6dXLDvGNrIGF1ZiBkaWUgbGlua2UgS2FudGUuICovCi5yb3d7Ym94LXNoYWRvdzppbnNldCAycHggMCAwIGNv"
    "bG9yLW1peChpbiBzcmdiLHZhcigtLXNlbGJkKSAzOCUsdHJhbnNwYXJlbnQpfQoucm93LnNlbHtiYWNrZ3JvdW5kOnZhcigtLXNl"
    "bGJnKTtib3gtc2hhZG93Omluc2V0IDNweCAwIDAgdmFyKC0tc2VsYmQpfQoucm93LnNlbCAubm0gYntjb2xvcjp2YXIoLS1zZWxi"
    "ZCl9Ci5yb3cucHJlc3N7YmFja2dyb3VuZDp2YXIoLS1zZWxiZyk7CiBib3gtc2hhZG93Omluc2V0IDAgMCAwIDEuNXB4IHZhcigt"
    "LXNlbGJkKSwwIDAgMTRweCAtMnB4IGNvbG9yLW1peChpbiBzcmdiLHZhcigtLXNlbGJkKSA1NSUsdHJhbnNwYXJlbnQpfQovKiB2"
    "NS4yIHPDvHLDvGtsZW1lOiBrYXluYWsgc2F0xLFyIHllcmluZGUgc29sdWsga2FsxLFyIChuZXJlZGVuIGdlbGRpxJ9pIGJlbGxp"
    "KSwgImhheWFsZXQiIGtvcHlhIGltbGVjaSBpemxlciwKICAgZWtsZW1lIMOnaXpnaXNpIGhlZGVmIGFyYWzEscSfxLEgZ8O2c3Rl"
    "cmlyIOKAlCBkacSfZXIgc2F0xLFybGFyIEtBWU1BWiwgYsO2eWxlY2UgaW1sZWNpbiBhbHTEsW5kYWtpIHNhdMSxciA9IGhlZGVm"
    "ICovCi5yb3cuc3Jje29wYWNpdHk6LjM2O291dGxpbmU6MXB4IGRhc2hlZCBjb2xvci1taXgoaW4gc3JnYix2YXIoLS1hY2MpIDUw"
    "JSx0cmFuc3BhcmVudCk7b3V0bGluZS1vZmZzZXQ6LTJweH0KLnJvdy5zcmM6OmJlZm9yZSwucm93LnNyYysucm93OjpiZWZvcmV7"
    "b3BhY2l0eTowfQoucm93Lmdob3N0e3Bvc2l0aW9uOmFic29sdXRlO3RvcDowO2xlZnQ6MnB4O3JpZ2h0OjJweDt6LWluZGV4OjEw"
    "O3BvaW50ZXItZXZlbnRzOm5vbmU7dHJhbnNpdGlvbjpub25lOwogYmFja2dyb3VuZDp2YXIoLS1yb3doKTt3aWxsLWNoYW5nZTp0"
    "cmFuc2Zvcm07CiBib3gtc2hhZG93OjAgMTRweCAzMnB4IC0xMHB4IHJnYmEoMCwwLDAsLjcwKSxpbnNldCAwIDAgMCAxLjVweCB2"
    "YXIoLS1zZWxiZCksMCAwIDE2cHggLTJweCBjb2xvci1taXgoaW4gc3JnYix2YXIoLS1zZWxiZCkgNjAlLHRyYW5zcGFyZW50KX0K"
    "OnJvb3QubGlnaHQgLnJvdy5naG9zdHtib3gtc2hhZG93OjAgMTJweCAyOHB4IC0xMHB4IHJnYmEoMjAsMjMsMjgsLjMwKSxpbnNl"
    "dCAwIDAgMCAxLjVweCB2YXIoLS1zZWxiZCl9Ci5yb3cuZ2hvc3QgLmh7Y29sb3I6dmFyKC0tYWNjKX0KLmRyb3BsaW5le3Bvc2l0"
    "aW9uOmFic29sdXRlO3RvcDowO2xlZnQ6NnB4O3JpZ2h0OjZweDtoZWlnaHQ6MnB4O2JvcmRlci1yYWRpdXM6MnB4O3otaW5kZXg6"
    "MTI7cG9pbnRlci1ldmVudHM6bm9uZTsKIGJhY2tncm91bmQ6dmFyKC0tYWNjKTt3aWxsLWNoYW5nZTp0cmFuc2Zvcm07CiBib3gt"
    "c2hhZG93OjAgMCAwIDFweCBjb2xvci1taXgoaW4gc3JnYix2YXIoLS1hY2MpIDI1JSx0cmFuc3BhcmVudCksMCAwIDEwcHggY29s"
    "b3ItbWl4KGluIHNyZ2IsdmFyKC0tYWNjKSA2MCUsdHJhbnNwYXJlbnQpfQouZHJvcGxpbmU6OmFmdGVye2NvbnRlbnQ6IiI7cG9z"
    "aXRpb246YWJzb2x1dGU7cmlnaHQ6LTNweDt0b3A6NTAlO3dpZHRoOjZweDtoZWlnaHQ6NnB4O21hcmdpbi10b3A6LTNweDtib3Jk"
    "ZXItcmFkaXVzOjUwJTsKIGJhY2tncm91bmQ6dmFyKC0tYWNjKX0KLmRsLW57cG9zaXRpb246YWJzb2x1dGU7bGVmdDotNHB4O3Rv"
    "cDo1MCU7dHJhbnNmb3JtOnRyYW5zbGF0ZVkoLTUwJSk7bWluLXdpZHRoOjE4cHg7aGVpZ2h0OjE4cHg7cGFkZGluZzowIDVweDsK"
    "IGJvcmRlci1yYWRpdXM6OXB4O2JhY2tncm91bmQ6dmFyKC0tYWNjKTtjb2xvcjojZmZmO2ZvbnQ6ODAwIDEwLjVweC8xOHB4IHVp"
    "LW1vbm9zcGFjZSxTRk1vbm8tUmVndWxhcixNZW5sbyxtb25vc3BhY2U7CiB0ZXh0LWFsaWduOmNlbnRlcjtib3gtc2hhZG93OjAg"
    "MCAwIDJweCByZ2JhKDEwLDExLDEzLC41NSl9Cjpyb290LmxpZ2h0IC5kbC1ue2JveC1zaGFkb3c6MCAwIDAgMnB4IHJnYmEoMjU1"
    "LDI1NSwyNTUsLjkpfQouZHJvcGxpbmUudG9wIC5kbC1ue3RyYW5zZm9ybTp0cmFuc2xhdGVZKC0zcHgpfQouZHJvcGxpbmUuYm90"
    "IC5kbC1ue3RyYW5zZm9ybTp0cmFuc2xhdGVZKGNhbGMoLTEwMCUgKyAzcHgpKX0KI3dyYXAuZHJhZ2dpbmcgLnJvdzpob3Zlcnti"
    "YWNrZ3JvdW5kOnRyYW5zcGFyZW50fQojd3JhcC5kcmFnZ2luZywjd3JhcC5kcmFnZ2luZyAqe2N1cnNvcjpncmFiYmluZyAhaW1w"
    "b3J0YW50fQoucm93Lm1vdmVke2FuaW1hdGlvbjpmbGFzaCAuN3MgZWFzZX0KQGtleWZyYW1lcyBmbGFzaHswJXtiYWNrZ3JvdW5k"
    "OmNvbG9yLW1peChpbiBzcmdiLHZhcigtLWFjYykgMjIlLHRyYW5zcGFyZW50KX0xMDAle2JhY2tncm91bmQ6dHJhbnNwYXJlbnR9"
    "fQouaHt3aWR0aDoxOHB4O2hlaWdodDoyOHB4O2Rpc3BsYXk6ZmxleDthbGlnbi1pdGVtczpjZW50ZXI7anVzdGlmeS1jb250ZW50"
    "OmNlbnRlcjtjb2xvcjp2YXIoLS1kaW0pO2N1cnNvcjpncmFiOwogYm9yZGVyLXJhZGl1czo2cHg7dG91Y2gtYWN0aW9uOm5vbmU7"
    "Zm9udC1zaXplOjE1cHg7bGV0dGVyLXNwYWNpbmc6LTNweDtsaW5lLWhlaWdodDoxO291dGxpbmU6bm9uZX0KLmg6aG92ZXIsLmg6"
    "Zm9jdXMtdmlzaWJsZXtjb2xvcjp2YXIoLS10eHQpO2JhY2tncm91bmQ6Y29sb3ItbWl4KGluIHNyZ2IsdmFyKC0tYWNjKSAxNCUs"
    "dHJhbnNwYXJlbnQpfQouYXZ7cG9zaXRpb246cmVsYXRpdmU7ZGlzcGxheTppbmxpbmUtZmxleDthbGlnbi1pdGVtczpjZW50ZXI7"
    "anVzdGlmeS1jb250ZW50OmNlbnRlcjtib3JkZXItcmFkaXVzOjUwJTtvdmVyZmxvdzpoaWRkZW47CiBmbGV4Om5vbmU7Zm9udC13"
    "ZWlnaHQ6ODAwO2xldHRlci1zcGFjaW5nOi0uMDJlbX0KLmF2IGltZ3twb3NpdGlvbjphYnNvbHV0ZTtpbnNldDowO3dpZHRoOjEw"
    "MCU7aGVpZ2h0OjEwMCU7b2JqZWN0LWZpdDpjb250YWluO2JhY2tncm91bmQ6I0YxRjJGNDtwYWRkaW5nOjNweH0KLm5te21pbi13"
    "aWR0aDowO2xpbmUtaGVpZ2h0OjEuMjU7Y3Vyc29yOmRlZmF1bHR9Ci5jbGlja2FibGUgLm5te2N1cnNvcjpwb2ludGVyfQoubm0g"
    "YntkaXNwbGF5OmJsb2NrO2ZvbnQtZmFtaWx5OnVpLW1vbm9zcGFjZSxTRk1vbm8tUmVndWxhcixNZW5sbyxtb25vc3BhY2U7Zm9u"
    "dC1zaXplOjEyLjVweDt3aGl0ZS1zcGFjZTpub3dyYXA7CiBvdmVyZmxvdzpoaWRkZW47dGV4dC1vdmVyZmxvdzplbGxpcHNpc30K"
    "Lm5tIGl7ZGlzcGxheTpibG9jaztmb250LXN0eWxlOm5vcm1hbDtjb2xvcjp2YXIoLS1tdXQpO2ZvbnQtc2l6ZToxMXB4O3doaXRl"
    "LXNwYWNlOm5vd3JhcDtvdmVyZmxvdzpoaWRkZW47CiB0ZXh0LW92ZXJmbG93OmVsbGlwc2lzfQouY3t0ZXh0LWFsaWduOnJpZ2h0"
    "O2ZvbnQtZmFtaWx5OnVpLW1vbm9zcGFjZSxTRk1vbm8tUmVndWxhcixNZW5sbyxtb25vc3BhY2U7Zm9udC12YXJpYW50LW51bWVy"
    "aWM6dGFidWxhci1udW1zOwogd2hpdGUtc3BhY2U6bm93cmFwO2xpbmUtaGVpZ2h0OjEuMjU7bWluLXdpZHRoOjA7b3ZlcmZsb3c6"
    "aGlkZGVuO3RleHQtb3ZlcmZsb3c6ZWxsaXBzaXN9Ci5jIC5ze2Rpc3BsYXk6YmxvY2s7Zm9udC1zaXplOjExcHg7Zm9udC13ZWln"
    "aHQ6NzAwfQouYXJ7ZGlzcGxheTpmbGV4O2dhcDoycHh9Ci5hciBidXR0b24sLnJte3dpZHRoOjI0cHg7aGVpZ2h0OjI0cHg7Ym9y"
    "ZGVyLXJhZGl1czo3cHg7Ym9yZGVyOjFweCBzb2xpZCB0cmFuc3BhcmVudDtiYWNrZ3JvdW5kOnRyYW5zcGFyZW50O2NvbG9yOnZh"
    "cigtLWRpbSk7CiBmb250LXNpemU6MTNweDtsaW5lLWhlaWdodDoxO2N1cnNvcjpwb2ludGVyO2Rpc3BsYXk6aW5saW5lLWZsZXg7"
    "YWxpZ24taXRlbXM6Y2VudGVyO2p1c3RpZnktY29udGVudDpjZW50ZXI7cGFkZGluZzowfQouYXIgYnV0dG9uOmhvdmVyOm5vdCg6"
    "ZGlzYWJsZWQpe2NvbG9yOnZhcigtLXR4dCk7Ym9yZGVyLWNvbG9yOmNvbG9yLW1peChpbiBzcmdiLHZhcigtLWFjYykgNDUlLHRy"
    "YW5zcGFyZW50KTsKIGJhY2tncm91bmQ6Y29sb3ItbWl4KGluIHNyZ2IsdmFyKC0tYWNjKSAxMiUsdHJhbnNwYXJlbnQpfQouYXIg"
    "YnV0dG9uOmRpc2FibGVke29wYWNpdHk6LjI1O2N1cnNvcjpkZWZhdWx0fQoucm06aG92ZXJ7Y29sb3I6dmFyKC0tZG93bik7Ym9y"
    "ZGVyLWNvbG9yOnJnYmEoMjQ4LDExMywxMTMsLjQ1KTtiYWNrZ3JvdW5kOnJnYmEoMjQ4LDExMywxMTMsLjA4KX0KLmVtcHR5e2Nv"
    "bG9yOnZhcigtLW11dCk7cGFkZGluZzoxMnB4IDZweDtmb250LXNpemU6MTIuNXB4fQouZXh0cXtncmlkLWNvbHVtbjozLy0xO2dy"
    "aWQtcm93OjI7ZGlzcGxheTpmbGV4O2p1c3RpZnktY29udGVudDpmbGV4LWVuZDthbGlnbi1pdGVtczpiYXNlbGluZTtnYXA6N3B4"
    "OwogbWFyZ2luLXRvcDoxcHg7Zm9udC1mYW1pbHk6dWktbW9ub3NwYWNlLFNGTW9uby1SZWd1bGFyLE1lbmxvLG1vbm9zcGFjZTtm"
    "b250LXZhcmlhbnQtbnVtZXJpYzp0YWJ1bGFyLW51bXM7CiBmb250LXNpemU6MTAuNXB4O2ZvbnQtd2VpZ2h0OjYwMDt3aGl0ZS1z"
    "cGFjZTpub3dyYXA7b3ZlcmZsb3c6aGlkZGVuO21pbi13aWR0aDowfQouZXh0cSBpe2ZvbnQtc3R5bGU6bm9ybWFsO2ZvbnQtc2l6"
    "ZToxMHB4O2ZvbnQtZmFtaWx5OiJTZWdvZSBVSSBFbW9qaSIsIk5vdG8gQ29sb3IgRW1vamkiLHNhbnMtc2VyaWZ9Ci5leHRxIGVt"
    "e2ZvbnQtc3R5bGU6bm9ybWFsO2ZvbnQtc2l6ZTo5cHg7Zm9udC13ZWlnaHQ6ODAwO2xldHRlci1zcGFjaW5nOi4wN2VtO3RleHQt"
    "dHJhbnNmb3JtOnVwcGVyY2FzZTtjb2xvcjp2YXIoLS1kaW0pfQouZXh0cSBie2ZvbnQtd2VpZ2h0OjcwMDtjb2xvcjp2YXIoLS10"
    "eHQpfQouc3J7cG9zaXRpb246YWJzb2x1dGU7d2lkdGg6MXB4O2hlaWdodDoxcHg7b3ZlcmZsb3c6aGlkZGVuO2NsaXA6cmVjdCgw"
    "IDAgMCAwKX0KPC9zdHlsZT4KPC9oZWFkPgo8Ym9keT4KPGRpdiBpZD0id3JhcCI+PGRpdiBpZD0iaGRyIiBjbGFzcz0iaGRyIiBo"
    "aWRkZW4+PC9kaXY+PHVsIGlkPSJsaXN0IiBjbGFzcz0ibGlzdCIgcm9sZT0ibGlzdGJveCI+PC91bD4KPGRpdiBpZD0iZW1wdHki"
    "IGNsYXNzPSJlbXB0eSIgaGlkZGVuPjwvZGl2PjwvZGl2Pgo8ZGl2IGlkPSJsaXZlIiBjbGFzcz0ic3IiIGFyaWEtbGl2ZT0icG9s"
    "aXRlIj48L2Rpdj4KPHNjcmlwdD4KInVzZSBzdHJpY3QiOwpjb25zdCBpblN0cmVhbWxpdCA9IHdpbmRvdy5wYXJlbnQgJiYgd2lu"
    "ZG93LnBhcmVudCAhPT0gd2luZG93Owpjb25zdCBTID0ge3Jvd3M6IFtdLCBvcHRzOiB7fSwgbjogMCwgZHJhZzogbnVsbCwgc2Vu"
    "dDogW10sIHZpczogMH07CmNvbnN0IHdyYXAgPSBkb2N1bWVudC5nZXRFbGVtZW50QnlJZCgid3JhcCIpLCBsaXN0ID0gZG9jdW1l"
    "bnQuZ2V0RWxlbWVudEJ5SWQoImxpc3QiKTsKCmZ1bmN0aW9uIHN0U2VuZCh0eXBlLCBkYXRhKXsgaWYoIWluU3RyZWFtbGl0KSBy"
    "ZXR1cm47CiAgd2luZG93LnBhcmVudC5wb3N0TWVzc2FnZShPYmplY3QuYXNzaWduKHtpc1N0cmVhbWxpdE1lc3NhZ2U6IHRydWUs"
    "IHR5cGU6IHR5cGV9LCBkYXRhIHx8IHt9KSwgIioiKTsgfQpmdW5jdGlvbiBzZW5kKGV2KXsKICBTLm4gPSBNYXRoLm1heChTLm4g"
    "KyAxLCBEYXRlLm5vdygpKTsgICAgIC8vIGlmcmFtZSB5ZW5pZGVuIHnDvGtsZW5zZSBkZSAoc2VrbWUgZGXEn2nFn2ltaSkgc2F5"
    "YcOnIGhlcCB5ZW5pIOKGkiBvbGF5IGtheWJvbG1hegogIGNvbnN0IHYgPSBPYmplY3QuYXNzaWduKHtuOiBTLm4sIGtleTogUy5v"
    "cHRzLmtleSB8fCAiIn0sIGV2KTsKICBTLnNlbnQucHVzaCh2KTsKICBzdFNlbmQoInN0cmVhbWxpdDpzZXRDb21wb25lbnRWYWx1"
    "ZSIsIHt2YWx1ZTogdiwgZGF0YVR5cGU6ICJqc29uIn0pOwp9CmZ1bmN0aW9uIGVzYyhzKXsgcmV0dXJuIFN0cmluZyhzID09IG51"
    "bGwgPyAiIiA6IHMpLnJlcGxhY2UoL1smPD4iJ10vZywgYyA9PiAoeyImIjoiJmFtcDsiLCI8IjoiJmx0OyIsIj4iOiImZ3Q7IiwK"
    "ICAnIic6IiZxdW90OyIsIiciOiImIzM5OyJ9KVtjXSk7IH0KCi8qIGRhciBla3JhbmRhICh0ZWxlZm9uKSBzw7x0dW5sYXIgc29u"
    "ZGFuIGdpemxlbmlyIOKAlCBzYXnEsWxhciBhc2xhIHRhxZ9tYXogLyBrZXNpbG1leiwgYWQgc8O8dHVudSBlbiBheiA4MCBweCBr"
    "YWzEsXIgKi8KZnVuY3Rpb24gdmlzQ29scygpewogIGNvbnN0IGNvbHMgPSBTLm9wdHMuY29scyB8fCBbXSwgY29sdyA9IFMub3B0"
    "cy5jb2x3IHx8IFtdOwogIGNvbnN0IFcgPSAod3JhcC5jbGllbnRXaWR0aCB8fCBkb2N1bWVudC5kb2N1bWVudEVsZW1lbnQuY2xp"
    "ZW50V2lkdGggfHwgNDAwKSAtIDQ7CiAgY29uc3QgcHggPSB3ID0+IHBhcnNlRmxvYXQodykgfHwgNzA7CiAgY29uc3QgZml4ZWQg"
    "PSBrID0+IDE4ICsgKFMub3B0cy5hdiB8fCAyNikgKyBjb2x3LnNsaWNlKDAsIGspLnJlZHVjZSgoYSwgdykgPT4gYSArIHB4KHcp"
    "LCAwKSArIDUyCiAgICArIChTLm9wdHMucmVtb3ZhYmxlID8gMjQgOiAwKSArIDggKiAoMyArIGsgKyAoUy5vcHRzLnJlbW92YWJs"
    "ZSA/IDEgOiAwKSkgKyAxNjsKICBsZXQgbiA9IGNvbHMubGVuZ3RoOwogIHdoaWxlKG4gPiAxICYmIFcgLSBmaXhlZChuKSA8IDgw"
    "KSBuLS07CiAgcmV0dXJuIG47Cn0KZnVuY3Rpb24gZ3JpZCgpewogIGNvbnN0IG5jID0gUy52aXM7CiAgcmV0dXJuICIxOHB4ICIg"
    "KyAoUy5vcHRzLmF2IHx8IDI2KSArICJweCBtaW5tYXgoMCwxZnIpICIgKyAoUy5vcHRzLmNvbHcgfHwgW10pLnNsaWNlKDAsIG5j"
    "KS5tYXAodyA9PiB3IHx8ICJhdXRvIikuam9pbigiICIpCiAgICArICIgNTJweCIgKyAoUy5vcHRzLnJlbW92YWJsZSA/ICIgMjRw"
    "eCIgOiAiIik7Cn0KCmZ1bmN0aW9uIGV4dEhUTUwocil7CiAgY29uc3QgZSA9IHIuZXh0OwogIGlmKCFlIHx8IGUucHggPT0gbnVs"
    "bCkgcmV0dXJuICIiOwogIHJldHVybiAnPHNwYW4gY2xhc3M9ImV4dHEiIHRpdGxlPSInICsgZXNjKGUubGFiIHx8ICIiKSArICcg"
    "4oCUIGNoYW5nZSB2cyB0aGUgcmVndWxhciBjbG9zZSI+PGkgc3R5bGU9ImNvbG9yOicKICAgICsgZXNjKGUuaWMgfHwgInZhcigt"
    "LW11dCkiKSArICciPicgKyBlc2MoZS5pIHx8ICIiKSArICc8L2k+JwogICAgKyAoZS5zID8gJzxlbT4nICsgZXNjKGUucykgKyAn"
    "PC9lbT4nIDogIiIpCiAgICArICc8Yj4nICsgZXNjKGUucHgpICsgJzwvYj48c3BhbiBzdHlsZT0iY29sb3I6JwogICAgKyBlc2Mo"
    "ZS5jIHx8ICJ2YXIoLS1tdXQpIikgKyAnIj4nICsgZXNjKGUudCB8fCAiIikgKyAnPC9zcGFuPjwvc3Bhbj4nOwp9CgpmdW5jdGlv"
    "biByb3dIVE1MKHIsIGksIG4pewogIGNvbnN0IHN6ID0gUy5vcHRzLmF2IHx8IDI2OwogIGNvbnN0IGF2ID0gJzxzcGFuIGNsYXNz"
    "PSJhdiIgc3R5bGU9IndpZHRoOicgKyBzeiArICdweDtoZWlnaHQ6JyArIHN6ICsgJ3B4O2ZvbnQtc2l6ZTonICsgTWF0aC5tYXgo"
    "OSwgTWF0aC5yb3VuZChzeiAqIC4zNCkpCiAgICArICdweDtiYWNrZ3JvdW5kOicgKyBlc2Moci5hdmJnIHx8ICIjMjYzMDNGIikg"
    "KyAnO2NvbG9yOicgKyBlc2Moci5hdmZnIHx8ICIjQzlEM0UzIikgKyAnIj4nICsgZXNjKHIuaW5pIHx8ICI/IikKICAgICsgKHIu"
    "bG9nbyA/ICc8aW1nIHNyYz0iJyArIGVzYyhyLmxvZ28pICsgJyIgYWx0PSIiIGxvYWRpbmc9ImxhenkiIG9uZXJyb3I9InRoaXMu"
    "cmVtb3ZlKCkiPicgOiAiIikgKyAnPC9zcGFuPic7CiAgY29uc3QgY2VsbHMgPSAoci5jZWxscyB8fCBbXSkuc2xpY2UoMCwgUy52"
    "aXMpLm1hcChjID0+ICc8c3BhbiBjbGFzcz0iYyI+JyArIChjLnYgIT0gbnVsbCA/ICc8c3BhbicgKyAoYy5jID8gJyBzdHlsZT0i"
    "Y29sb3I6JyArIGVzYyhjLmMpICsgJyInIDogIiIpCiAgICArIChjLmIgPyAnIGNsYXNzPSJzIicgOiAiIikgKyAnPicgKyBlc2Mo"
    "Yy52KSArICc8L3NwYW4+JyA6ICIiKQogICAgKyAoYy5zICE9IG51bGwgPyAnPHNwYW4gY2xhc3M9InMiJyArIChjLnNjID8gJyBz"
    "dHlsZT0iY29sb3I6JyArIGVzYyhjLnNjKSArICciJyA6ICIiKSArICc+JyArIGVzYyhjLnMpICsgJzwvc3Bhbj4nIDogIiIpCiAg"
    "ICArICc8L3NwYW4+Jykuam9pbigiIik7CiAgcmV0dXJuICc8bGkgY2xhc3M9InJvdycgKyAoci5zZWwgPyAiIHNlbCIgOiAiIikg"
    "KyAnIiByb2xlPSJvcHRpb24iIGRhdGEtaWQ9IicgKyBlc2Moci5pZCkgKyAnIiBzdHlsZT0iZ3JpZC10ZW1wbGF0ZS1jb2x1bW5z"
    "OicKICAgICsgZ3JpZCgpICsgJyI+JwogICAgKyAnPHNwYW4gY2xhc3M9ImgiIHRhYmluZGV4PSIwIiByb2xlPSJidXR0b24iIGFy"
    "aWEtbGFiZWw9Ik1vdmUgJyArIGVzYyhyLnRpdGxlKSArICcgKGRyYWcsIG9yIHVzZSB0aGUgYXJyb3cga2V5cykiICcKICAgICsg"
    "J3RpdGxlPSJEcmFnIHRvIHJlb3JkZXIiPuKLruKLrjwvc3Bhbj4nICsgYXYKICAgICsgJzxzcGFuIGNsYXNzPSJubSIgdGl0bGU9"
    "IicgKyBlc2Moci5zdWIgfHwgIiIpICsgJyI+PGI+JyArIGVzYyhyLnRpdGxlKSArICc8L2I+PGk+JyArIGVzYyhyLnN1YiB8fCAi"
    "IikgKyAnPC9pPjwvc3Bhbj4nCiAgICArIGNlbGxzCiAgICArIGV4dEhUTUwocikKICAgICsgJzxzcGFuIGNsYXNzPSJhciI+PGJ1"
    "dHRvbiBjbGFzcz0idXAiIGFyaWEtbGFiZWw9Ik1vdmUgJyArIGVzYyhyLnRpdGxlKSArICcgdXAiIHRpdGxlPSJNb3ZlIHVwIicg"
    "KyAoaSA9PT0gMCA/ICIgZGlzYWJsZWQiIDogIiIpCiAgICArICc+4oaRPC9idXR0b24+PGJ1dHRvbiBjbGFzcz0iZG4iIGFyaWEt"
    "bGFiZWw9Ik1vdmUgJyArIGVzYyhyLnRpdGxlKSArICcgZG93biIgdGl0bGU9Ik1vdmUgZG93biInICsgKGkgPT09IG4gLSAxID8g"
    "IiBkaXNhYmxlZCIgOiAiIikKICAgICsgJz7ihpM8L2J1dHRvbj48L3NwYW4+JwogICAgKyAoUy5vcHRzLnJlbW92YWJsZSA/ICc8"
    "YnV0dG9uIGNsYXNzPSJybSIgYXJpYS1sYWJlbD0iUmVtb3ZlICcgKyBlc2Moci50aXRsZSkgKyAnIiB0aXRsZT0iUmVtb3ZlIj7D"
    "lzwvYnV0dG9uPicgOiAiIikKICAgICsgJzwvbGk+JzsKfQoKZnVuY3Rpb24gcmVuZGVyKCl7CiAgY29uc3Qgcm93cyA9IFMucm93"
    "cywgbiA9IHJvd3MubGVuZ3RoOwogIFMudmlzID0gdmlzQ29scygpOwogIGNvbnN0IGhkciA9IGRvY3VtZW50LmdldEVsZW1lbnRC"
    "eUlkKCJoZHIiKSwgZW0gPSBkb2N1bWVudC5nZXRFbGVtZW50QnlJZCgiZW1wdHkiKTsKICB3cmFwLmNsYXNzTGlzdC50b2dnbGUo"
    "ImNsaWNrYWJsZSIsICEhUy5vcHRzLmNsaWNrYWJsZSk7CiAgaWYoUy5vcHRzLmNvbHMgJiYgUy5vcHRzLmNvbHMuc29tZShCb29s"
    "ZWFuKSAmJiBuKXsKICAgIGhkci5oaWRkZW4gPSBmYWxzZTsKICAgIGhkci5zdHlsZS5ncmlkVGVtcGxhdGVDb2x1bW5zID0gZ3Jp"
    "ZCgpOwogICAgaGRyLmlubmVySFRNTCA9ICc8c3Bhbj48L3NwYW4+PHNwYW4+PC9zcGFuPjxzcGFuPicgKyBlc2MoUy5vcHRzLnRp"
    "dGxlX2NvbCB8fCAiIikgKyAnPC9zcGFuPicKICAgICAgKyBTLm9wdHMuY29scy5zbGljZSgwLCBTLnZpcykubWFwKGMgPT4gJzxz"
    "cGFuIHN0eWxlPSJ0ZXh0LWFsaWduOnJpZ2h0Ij4nICsgZXNjKGMpICsgJzwvc3Bhbj4nKS5qb2luKCIiKQogICAgICArICc8c3Bh"
    "bj48L3NwYW4+JyArIChTLm9wdHMucmVtb3ZhYmxlID8gIjxzcGFuPjwvc3Bhbj4iIDogIiIpOwogIH0gZWxzZSBoZHIuaGlkZGVu"
    "ID0gdHJ1ZTsKICBlbS5oaWRkZW4gPSBuID4gMDsKICBlbS50ZXh0Q29udGVudCA9IFMub3B0cy5lbXB0eSB8fCAiVGhlIGxpc3Qg"
    "aXMgZW1wdHkuIjsKICBsaXN0LmlubmVySFRNTCA9IHJvd3MubWFwKChyLCBpKSA9PiByb3dIVE1MKHIsIGksIG4pKS5qb2luKCIi"
    "KTsKICBmaXQoKTsKfQoKZnVuY3Rpb24gZml0KCl7CiAgY29uc3QgZnVsbCA9IGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJoZHIi"
    "KS5vZmZzZXRIZWlnaHQgKyBsaXN0Lm9mZnNldEhlaWdodCArIChTLnJvd3MubGVuZ3RoID8gMCA6IDQ2KSArIDQ7CiAgY29uc3Qg"
    "aCA9IE1hdGgubWF4KDQwLCBNYXRoLm1pbihmdWxsLCBTLm9wdHMubWF4X2ggfHwgNDIwKSk7CiAgd3JhcC5zdHlsZS5oZWlnaHQg"
    "PSBoICsgInB4IjsKICBzdFNlbmQoInN0cmVhbWxpdDpzZXRGcmFtZUhlaWdodCIsIHtoZWlnaHQ6IGh9KTsKfQoKZnVuY3Rpb24g"
    "b3JkZXIoKXsgcmV0dXJuIFsuLi5saXN0LmNoaWxkcmVuXS5tYXAobGkgPT4gbGkuZGF0YXNldC5pZCk7IH0KZnVuY3Rpb24gc2F5"
    "KHQpeyBkb2N1bWVudC5nZXRFbGVtZW50QnlJZCgibGl2ZSIpLnRleHRDb250ZW50ID0gdDsgfQoKLyogdjUuMjogVEFNIGRpemkg"
    "dGHFn8SxbWEgKHNwbGljZSkg4oCUIHRha2FzIERFxJ7EsEwuIMOWxJ9lIGVza2kgaW5kZWtzaW5kZW4gw6fEsWthcsSxbMSxciB2"
    "ZSB0YW0gaGVkZWYgaW5kZWtzZSBla2xlbmlyOgogICBhcmFkYWtpIMO2xJ9lbGVyIHRhbSBiaXIga29udW0ga2F5YXIsIGdlcmkg"
    "a2FsYW4gaGVya2VzIGfDtnJlbGkgc8SxcmFzxLFuxLEga29ydXIuCiAgIMOWcm4uIFtOVkRBLCBBQVBMXSDihpIgQUFQTCBiaXIg"
    "eXVrYXLEsTogW0FBUEwsIE5WREFdIMK3IDUuIHPEsXJhZGFuIDEuJ3llOiAx4oCTNCBhcmFzxLEgdGFtIGJpciBhxZ9hxJ/EsSBr"
    "YXlhci4gKi8KZnVuY3Rpb24gYXJyYXlNb3ZlKGxpc3QsIGZyb21JbmRleCwgdG9JbmRleCl7CiAgY29uc3QgW21vdmVkXSA9IGxp"
    "c3Quc3BsaWNlKGZyb21JbmRleCwgMSk7CiAgbGlzdC5zcGxpY2UodG9JbmRleCwgMCwgbW92ZWQpOwogIHJldHVybiBsaXN0Owp9"
    "CgpmdW5jdGlvbiBjb21taXQocHJldiwgZmxhc2hJZCl7CiAgY29uc3Qgbm93ID0gb3JkZXIoKTsKICBpZihub3cuam9pbigiXHUw"
    "MDAxIikgPT09IHByZXYuam9pbigiXHUwMDAxIikpIHJldHVybjsKICBjb25zdCBieUlkID0ge307IFMucm93cy5mb3JFYWNoKHIg"
    "PT4gYnlJZFtyLmlkXSA9IHIpOwogIFMucm93cyA9IG5vdy5tYXAoaWQgPT4gYnlJZFtpZF0pOwogIC8vIFN0cmVhbWxpdCd0ZW4g"
    "RVNLxLAgc8SxcmF5bGEgZ2VjaWttacWfIGJpciDDp2l6aW0gZ2VsaXJzZSB5ZW5pIHPEsXJhecSxIGdlcmkgYWxtYXPEsW4gKGHF"
    "n2HEn8SxZGEgYXBwbHlBcmdzKQogIFMuZ3VhcmQgPSB7cHJldjogcHJldi5qb2luKCJcdTAwMDEiKSwgbm93OiBub3cuc2xpY2Uo"
    "KSwgdW50aWw6IERhdGUubm93KCkgKyA2MDAwfTsKICByZW5kZXIoKTsKICBjb25zdCBsaSA9IGxpc3QucXVlcnlTZWxlY3Rvcign"
    "LnJvd1tkYXRhLWlkPSInICsgQ1NTLmVzY2FwZShmbGFzaElkKSArICciXScpOwogIGlmKGxpKXsgbGkuY2xhc3NMaXN0LmFkZCgi"
    "bW92ZWQiKTsgfQogIHNlbmQoe3Q6ICJvcmRlciIsIG9yZGVyOiBub3csIG1vdmVkOiBmbGFzaElkLCBmcm9tOiBwcmV2LmluZGV4"
    "T2YoZmxhc2hJZCksIHRvOiBub3cuaW5kZXhPZihmbGFzaElkKX0pOwogIHNheShmbGFzaElkICsgIiBtb3ZlZCB0byBwb3NpdGlv"
    "biAiICsgKG5vdy5pbmRleE9mKGZsYXNoSWQpICsgMSkpOwp9CgpmdW5jdGlvbiByZW9yZGVyRG9tKG5leHQpewogIGNvbnN0IGJ5"
    "SWQgPSB7fTsgWy4uLmxpc3QuY2hpbGRyZW5dLmZvckVhY2gobGkgPT4gYnlJZFtsaS5kYXRhc2V0LmlkXSA9IGxpKTsKICBuZXh0"
    "LmZvckVhY2goeCA9PiBsaXN0LmFwcGVuZENoaWxkKGJ5SWRbeF0pKTsKfQoKZnVuY3Rpb24gbW92ZShpLCBqKXsgICAgICAgICAg"
    "ICAgICAgICAgICAgIC8vIOKGkSAvIOKGkyAvIGtsYXZ5ZTogaSDihpIgaiAoaW5kZWtzKSwgYXluxLEgc3BsaWNlIGt1cmFsxLEK"
    "ICBjb25zdCBwcmV2ID0gb3JkZXIoKTsKICBpZihqIDwgMCB8fCBqID49IHByZXYubGVuZ3RoIHx8IGkgPT09IGopIHJldHVybjsK"
    "ICBjb25zdCBpZCA9IHByZXZbaV07CiAgcmVvcmRlckRvbShhcnJheU1vdmUocHJldi5zbGljZSgpLCBpLCBqKSk7CiAgY29tbWl0"
    "KHByZXYsIGlkKTsKICBjb25zdCBoID0gbGlzdC5xdWVyeVNlbGVjdG9yKCcucm93W2RhdGEtaWQ9IicgKyBDU1MuZXNjYXBlKGlk"
    "KSArICciXSAuaCcpOyBpZihoKSBoLmZvY3VzKHtwcmV2ZW50U2Nyb2xsOiBmYWxzZX0pOwp9CgovKiAtLS0tIHPDvHLDvGtsZS1i"
    "xLFyYWs6IHNhdMSxcsSxbiBIRVJIQU5HxLAgYmlyIHllcmluZGVuIChsb2dvLCBhZCwgZml5YXQpIC0tLS0KICAgZmFyZTogNiBw"
    "eCBkaWtleSBoYXJla2V0bGUgYmHFn2xhciAodMSxa2xhbWEgImHDpyIgb2xhcmFrIGthbMSxcikgwrcg4ouu4ouuIHR1dGFtYWPE"
    "sTogYW7EsW5kYQogICBkb2t1bm1hdGlrIC8ga2FsZW06IDMwMCBtcyBiYXPEsWzEsSB0dXQgKGtheWTEsXJtYSBzZXJiZXN0IGth"
    "bMSxciksIHNvbnJhIHPDvHLDvGtsZSAqLwpjb25zdCBIT0xEX01TID0gMzAwLCBNT1VTRV9TTE9QID0gNiwgVE9VQ0hfU0xPUCA9"
    "IDEwOwpTLnBlbmQgPSBudWxsOyBTLmp1c3REcmFnZ2VkID0gMDsKCi8qIGltbGVjaW4gbGlzdGUgacOnZXJpxJ9pbmRla2kgeSBr"
    "b251bXUgKGxpc3RlIGtheWTEsXLEsWxtxLHFnyBvbHNhIGRhIGRvxJ9ydSkgKi8KZnVuY3Rpb24gY29udGVudFkoY2xpZW50WSl7"
    "IHJldHVybiBjbGllbnRZIC0gbGlzdC5nZXRCb3VuZGluZ0NsaWVudFJlY3QoKS50b3A7IH0KCi8qIGhlZGVmIGluZGVrcyA9IGlt"
    "bGVjaW4gQUxUSU5EQUvEsCBzYXTEsXIuIFNhdMSxcmxhciBzw7xyw7xrbGVtZSBib3l1bmNhIHllcmluZGUgZHVydXIgKGtheWTE"
    "sXJtYSBhbmltYXN5b251IHlvayksCiAgIHlhbmkgZWtyYW5kYSDDvHplcmluZSBnZWxpbmVuIHNhdMSxciBpbGUgaGVzYXBsYW5h"
    "biBoZWRlZiBoZXIgemFtYW4gYXluxLFkxLFyLiDDnHN0dGUg4oaSIDAsIGFsdHRhIOKGkiBzb24uICovCmZ1bmN0aW9uIHRhcmdl"
    "dEluZGV4KGN5KXsKICBjb25zdCByb3dzID0gUy5kcmFnLnJvd3M7IGxldCB0byA9IDA7CiAgZm9yKGxldCBrID0gMDsgayA8IHJv"
    "d3MubGVuZ3RoOyBrKyspeyBpZihjeSA+PSByb3dzW2tdLm9mZnNldFRvcCkgdG8gPSBrOyBlbHNlIGJyZWFrOyB9CiAgcmV0dXJu"
    "IHRvOwp9CgpmdW5jdGlvbiBzdGFydERyYWcobGksIGNhcEVsLCBlKXsKICBjb25zdCByb3dzID0gWy4uLmxpc3QuY2hpbGRyZW5d"
    "LCBmcm9tID0gcm93cy5pbmRleE9mKGxpKTsKICB0cnl7IGNhcEVsLnNldFBvaW50ZXJDYXB0dXJlKGUucG9pbnRlcklkKTsgfWNh"
    "dGNoKF8peyB9CiAgY29uc3QgZyA9IGxpLmNsb25lTm9kZSh0cnVlKTsgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg"
    "Ly8gaW1sZWNpIGl6bGV5ZW4gaGF5YWxldAogIGcuY2xhc3NMaXN0LnJlbW92ZSgic2VsIiwgIm1vdmVkIik7IGcuY2xhc3NMaXN0"
    "LmFkZCgiZ2hvc3QiKTsKICBnLnJlbW92ZUF0dHJpYnV0ZSgicm9sZSIpOyBnLnNldEF0dHJpYnV0ZSgiYXJpYS1oaWRkZW4iLCAi"
    "dHJ1ZSIpOwogIGcucXVlcnlTZWxlY3RvckFsbCgiYnV0dG9uLFt0YWJpbmRleF0iKS5mb3JFYWNoKHggPT4geC5zZXRBdHRyaWJ1"
    "dGUoInRhYmluZGV4IiwgIi0xIikpOwogIGNvbnN0IGxuID0gZG9jdW1lbnQuY3JlYXRlRWxlbWVudCgiZGl2Iik7ICAgICAgICAg"
    "ICAgICAgICAgICAgIC8vIGVrbGVtZSDDp2l6Z2lzaSArIHllbmkgc8SxcmEgbnVtYXJhc8SxCiAgbG4uY2xhc3NOYW1lID0gImRy"
    "b3BsaW5lIjsgbG4uaGlkZGVuID0gdHJ1ZTsgbG4uaW5uZXJIVE1MID0gJzxzcGFuIGNsYXNzPSJkbC1uIj48L3NwYW4+JzsKICB3"
    "cmFwLmFwcGVuZENoaWxkKGcpOyB3cmFwLmFwcGVuZENoaWxkKGxuKTsKICBTLmRyYWcgPSB7bGk6IGxpLCBpZDogbGkuZGF0YXNl"
    "dC5pZCwgZnJvbTogZnJvbSwgdG86IGZyb20sIGxhc3RUbzogZnJvbSwgcm93czogcm93cywgcHJldjogb3JkZXIoKSwKICAgICAg"
    "ICAgICAgZ2hvc3Q6IGcsIGxpbmU6IGxuLCBjeTA6IGNvbnRlbnRZKGUuY2xpZW50WSksIHRvcDA6IGxpLm9mZnNldFRvcCwgaDog"
    "bGkub2Zmc2V0SGVpZ2h0LAogICAgICAgICAgICB5OiBlLmNsaWVudFksIHJhZjogMH07CiAgbGkuY2xhc3NMaXN0LmFkZCgic3Jj"
    "Iik7IHdyYXAuY2xhc3NMaXN0LmFkZCgiZHJhZ2dpbmciKTsKICBwbGFjZSgpOwogIFMuZHJhZy5yYWYgPSByZXF1ZXN0QW5pbWF0"
    "aW9uRnJhbWUoZWRnZVNjcm9sbCk7CiAgc2F5KCJNb3ZpbmcgIiArIGxpLmRhdGFzZXQuaWQgKyAiIOKAlCByZWxlYXNlIHRvIGRy"
    "b3AsIEVzY2FwZSB0byBjYW5jZWwiKTsKfQoKLyogaGF5YWxldGkgaW1sZWNlIGfDtnJlIHllcmxlxZ90aXIsIGhlZGVmaSBoZXNh"
    "cGxhLCBla2xlbWUgw6dpemdpc2luaSBoZWRlZiBhcmFsxLHEn2Ega295ICovCmZ1bmN0aW9uIHBsYWNlKCl7CiAgY29uc3QgZCA9"
    "IFMuZHJhZzsgaWYoIWQpIHJldHVybjsKICBjb25zdCBjeSA9IGNvbnRlbnRZKGQueSksIGxvID0gbGlzdC5vZmZzZXRUb3A7CiAg"
    "bGV0IHRvcCA9IGQudG9wMCArIChjeSAtIGQuY3kwKTsgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgLy8gdHV0dWxhbiBu"
    "b2t0YSBrb3J1bnVyCiAgdG9wID0gTWF0aC5tYXgoLWQuaCAqIDAuNSwgTWF0aC5taW4obGlzdC5vZmZzZXRIZWlnaHQgLSBkLmgg"
    "KiAwLjUsIHRvcCkpOwogIGQuZ2hvc3Quc3R5bGUudHJhbnNmb3JtID0gInRyYW5zbGF0ZVkoIiArIChsbyArIHRvcCkgKyAicHgp"
    "IjsKICBjb25zdCB0byA9IHRhcmdldEluZGV4KGN5KTsKICBkLnRvID0gdG87CiAgaWYodG8gPT09IGQuZnJvbSl7CiAgICBkLmxp"
    "bmUuaGlkZGVuID0gdHJ1ZTsgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgLy8ga2VuZGkgeWVyaW5kZSDi"
    "hpIgZGXEn2nFn2lrbGlrIHlvawogIH0gZWxzZSB7CiAgICBjb25zdCByID0gZC5yb3dzW3RvXTsKICAgIC8vIHl1a2FyxLEgdGHF"
    "n8SxbWE6IGhlZGVmIHNhdMSxcsSxbiDDnFNUw5xORSDCtyBhxZ9hxJ/EsSB0YcWfxLFtYTogaGVkZWYgc2F0xLFyxLFuIEFMVElO"
    "QQogICAgY29uc3QgeSA9IHRvIDwgZC5mcm9tID8gci5vZmZzZXRUb3AgOiByLm9mZnNldFRvcCArIHIub2Zmc2V0SGVpZ2h0Owog"
    "ICAgY29uc3QgeXkgPSBNYXRoLm1heCgxLCBNYXRoLm1pbih3cmFwLnNjcm9sbEhlaWdodCAtIDEsIGxvICsgeSkpOwogICAgZC5s"
    "aW5lLmhpZGRlbiA9IGZhbHNlOwogICAgZC5saW5lLnN0eWxlLnRyYW5zZm9ybSA9ICJ0cmFuc2xhdGVZKCIgKyAoeXkgLSAxKSAr"
    "ICJweCkiOwogICAgZC5saW5lLmNsYXNzTGlzdC50b2dnbGUoInRvcCIsIHl5IDwgMTEpOyAgICAgICAgICAgICAgICAgICAgIC8v"
    "IG51bWFyYSBrZW5hcmRhIGtlc2lsbWVzaW4g4oaSIGnDp2Uga2F0bGEKICAgIGQubGluZS5jbGFzc0xpc3QudG9nZ2xlKCJib3Qi"
    "LCB5eSA+IHdyYXAuc2Nyb2xsSGVpZ2h0IC0gMTEpOwogICAgZC5saW5lLmZpcnN0Q2hpbGQudGV4dENvbnRlbnQgPSBTdHJpbmco"
    "dG8gKyAxKTsKICB9CiAgaWYodG8gIT09IGQubGFzdFRvKXsKICAgIGQubGFzdFRvID0gdG87CiAgICBzYXkodG8gPT09IGQuZnJv"
    "bSA/ICJCYWNrIGF0IGl0cyBwbGFjZSIgOiAiRHJvcCBhdCBwb3NpdGlvbiAiICsgKHRvICsgMSkpOwogIH0KfQoKLyoga2VuYXJh"
    "IHlha2xhxZ/EsW5jYSAoaW1sZcOnIGR1cnNhIGJpbGUpIHl1bXXFn2FrIG90b21hdGlrIGtheWTEsXJtYSDigJQgemFtYW5hIGJh"
    "xJ9sxLEsIGthcmUgaMSxesSxbmRhbiBiYcSfxLFtc8SxejoKICAga2VuYXJhIG5lIGthZGFyIHlha8SxbnNhIG8ga2FkYXIgaMSx"
    "emzEsSAoa2VuYXLEsW4gZMSxxZ/EsW5kYSBlbiBmYXpsYSB+MTMwMCBweC9zKSAqLwpmdW5jdGlvbiBlZGdlU2Nyb2xsKHRzKXsK"
    "ICBjb25zdCBkID0gUy5kcmFnOyBpZighZCkgcmV0dXJuOwogIGNvbnN0IGR0ID0gZC50cyA/IE1hdGgubWluKDUwLCB0cyAtIGQu"
    "dHMpIDogMTY7IGQudHMgPSB0czsKICBpZih3cmFwLnNjcm9sbEhlaWdodCA+IHdyYXAuY2xpZW50SGVpZ2h0ICsgMSl7CiAgICBj"
    "b25zdCB3ciA9IHdyYXAuZ2V0Qm91bmRpbmdDbGllbnRSZWN0KCksIFogPSAyODsKICAgIGxldCBwcm94ID0gMDsKICAgIGlmKGQu"
    "eSA8IHdyLnRvcCArIFopIHByb3ggPSAtTWF0aC5taW4oMS41LCAod3IudG9wICsgWiAtIGQueSkgLyBaKTsKICAgIGVsc2UgaWYo"
    "ZC55ID4gd3IuYm90dG9tIC0gWikgcHJveCA9IE1hdGgubWluKDEuNSwgKGQueSAtICh3ci5ib3R0b20gLSBaKSkgLyBaKTsKICAg"
    "IGlmKHByb3gpewogICAgICBkLmFjYyA9IChkLmFjYyB8fCAwKSArIHByb3ggKiAwLjkgKiBkdDsgICAgICAgICAgICAgICAgICAg"
    "IC8vIHB4IGJpcmlraW1pIChhbHQtcGlrc2VsIGtheWJvbG1hc8SxbikKICAgICAgY29uc3Qgc3RlcCA9IGQuYWNjID4gMCA/IE1h"
    "dGguZmxvb3IoZC5hY2MpIDogTWF0aC5jZWlsKGQuYWNjKTsKICAgICAgaWYoc3RlcCl7IGQuYWNjIC09IHN0ZXA7IGNvbnN0IHMw"
    "ID0gd3JhcC5zY3JvbGxUb3A7IHdyYXAuc2Nyb2xsVG9wICs9IHN0ZXA7IGlmKHdyYXAuc2Nyb2xsVG9wICE9PSBzMCkgcGxhY2Uo"
    "KTsgfQogICAgfSBlbHNlIGQuYWNjID0gMDsKICB9CiAgZC5yYWYgPSByZXF1ZXN0QW5pbWF0aW9uRnJhbWUoZWRnZVNjcm9sbCk7"
    "Cn0KZnVuY3Rpb24gY2xlYXJQZW5kKCl7IGNvbnN0IHAgPSBTLnBlbmQ7IGlmKHAgJiYgcC50aW1lcikgY2xlYXJUaW1lb3V0KHAu"
    "dGltZXIpOyBTLnBlbmQgPSBudWxsOyB9CgpsaXN0LmFkZEV2ZW50TGlzdGVuZXIoInBvaW50ZXJkb3duIiwgZnVuY3Rpb24oZSl7"
    "CiAgaWYoZS5idXR0b24gPiAwIHx8IFMuZHJhZykgcmV0dXJuOwogIGlmKGUudGFyZ2V0LmNsb3Nlc3QoIi5hciwucm0iKSkgcmV0"
    "dXJuOyAgICAgICAgICAgICAgICAgICAgICAvLyBva2xhciB2ZSDDlyBzw7xyw7xrbGVtZSBiYcWfbGF0bWF6CiAgY29uc3QgbGkg"
    "PSBlLnRhcmdldC5jbG9zZXN0KCIucm93Iik7IGlmKCFsaSkgcmV0dXJuOwogIHByZXNzKGxpKTsgICAgICAgICAgICAgICAgICAg"
    "ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgLy8gdjUuMzA6IFJhaG1lbiBydW5kdW0gYmxhdSwgc29sYW5nZSBnZWRy"
    "w7xja3QKICBjb25zdCBoID0gZS50YXJnZXQuY2xvc2VzdCgiLmgiKTsKICBpZihoKXsgZS5wcmV2ZW50RGVmYXVsdCgpOyBzdGFy"
    "dERyYWcobGksIGgsIGUpOyByZXR1cm47IH0gICAgLy8gdHV0YW1hw6c6IGFuxLFuZGEKICBjb25zdCB0b3VjaCA9IGUucG9pbnRl"
    "clR5cGUgIT09ICJtb3VzZSI7CiAgY29uc3QgcCA9IHtsaTogbGksIHgwOiBlLmNsaWVudFgsIHkwOiBlLmNsaWVudFksIGV2OiB7"
    "cG9pbnRlcklkOiBlLnBvaW50ZXJJZCwgY2xpZW50WTogZS5jbGllbnRZfSwgdGltZXI6IG51bGx9OwogIGlmKHRvdWNoKSBwLnRp"
    "bWVyID0gc2V0VGltZW91dChmdW5jdGlvbigpeyAgICAgICAgICAgICAgICAgICAvLyBiYXPEsWzEsSB0dXQg4oaSIHPDvHLDvGts"
    "ZQogICAgaWYoUy5wZW5kID09PSBwICYmICFTLmRyYWcpeyBTLnBlbmQgPSBudWxsOyBzdGFydERyYWcocC5saSwgcC5saSwgcC5l"
    "dik7IH0gfSwgSE9MRF9NUyk7CiAgUy5wZW5kID0gcDsgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg"
    "ICAgICAgICAvLyBmYXJlOiBoYXJla2V0IGXFn2nEn2luaSBiZWtsZQp9KTsKZG9jdW1lbnQuYWRkRXZlbnRMaXN0ZW5lcigidG91"
    "Y2htb3ZlIiwgZnVuY3Rpb24oZSl7IGlmKFMuZHJhZykgZS5wcmV2ZW50RGVmYXVsdCgpOyB9LCB7cGFzc2l2ZTogZmFsc2V9KTsK"
    "Cmxpc3QuYWRkRXZlbnRMaXN0ZW5lcigicG9pbnRlcm1vdmUiLCBmdW5jdGlvbihlKXsKICBjb25zdCBwID0gUy5wZW5kOwogIGlm"
    "KHAgJiYgIVMuZHJhZyl7CiAgICBjb25zdCBkeCA9IE1hdGguYWJzKGUuY2xpZW50WCAtIHAueDApLCBkeSA9IE1hdGguYWJzKGUu"
    "Y2xpZW50WSAtIHAueTApOwogICAgaWYoZS5wb2ludGVyVHlwZSA9PT0gIm1vdXNlIil7CiAgICAgIGlmKGR5ID4gTU9VU0VfU0xP"
    "UCAmJiBkeSA+IGR4KXsgY2xlYXJQZW5kKCk7IHN0YXJ0RHJhZyhwLmxpLCBwLmxpLCB7cG9pbnRlcklkOiBlLnBvaW50ZXJJZCwg"
    "Y2xpZW50WTogcC55MH0pOyB9CiAgICAgIGVsc2UgaWYoZHggPiAxNCkgY2xlYXJQZW5kKCk7CiAgICB9IGVsc2UgaWYoZHggPiBU"
    "T1VDSF9TTE9QIHx8IGR5ID4gVE9VQ0hfU0xPUCkgY2xlYXJQZW5kKCk7IC8vIHBhcm1hayBrYXlkxLFyxLF5b3Ig4oaSIG5vcm1h"
    "bCBzY3JvbGwKICB9CiAgY29uc3QgZCA9IFMuZHJhZzsgaWYoIWQpIHJldHVybjsKICBkLnkgPSBlLmNsaWVudFk7CiAgcGxhY2Uo"
    "KTsKfSk7CmZ1bmN0aW9uIGVuZERyYWcoY2FuY2VsKXsKICBjbGVhclBlbmQoKTsKICBjb25zdCBkID0gUy5kcmFnOyBpZighZCkg"
    "cmV0dXJuOwogIFMuZHJhZyA9IG51bGw7CiAgY2FuY2VsQW5pbWF0aW9uRnJhbWUoZC5yYWYpOwogIGQuZ2hvc3QucmVtb3ZlKCk7"
    "IGQubGluZS5yZW1vdmUoKTsKICBkLmxpLmNsYXNzTGlzdC5yZW1vdmUoInNyYyIpOyB3cmFwLmNsYXNzTGlzdC5yZW1vdmUoImRy"
    "YWdnaW5nIik7CiAgY29uc3QgdG8gPSBjYW5jZWwgPT09IHRydWUgPyBkLmZyb20gOiBkLnRvOwogIGNvbnN0IHN0YXNoID0gUy5z"
    "dGFzaDsgUy5zdGFzaCA9IG51bGw7CiAgaWYodG8gIT09IGQuZnJvbSl7CiAgICBTLmp1c3REcmFnZ2VkID0gRGF0ZS5ub3coKTsg"
    "ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgLy8gaGVtZW4gYXJkxLFuZGFuIGdlbGVuIGNsaWNrICJhw6ciIHNheW1h"
    "c8SxbgogICAgaWYoc3Rhc2gpeyAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIC8vIHPD"
    "vHLDvGtsZXJrZW4gZ2VsZW4gdGF6ZSB2ZXJpIChmaXlhdGxhcikg4oCUIHPEsXJhIHllcmVsIGthbMSxcgogICAgICBTLm9wdHMg"
    "PSBzdGFzaC5vcHRzIHx8IFMub3B0czsKICAgICAgY29uc3QgYnkgPSB7fTsgKHN0YXNoLnJvd3MgfHwgW10pLmZvckVhY2gociA9"
    "PiB7IGlmKHIgJiYgci5pZCAhPSBudWxsKSBieVtyLmlkXSA9IHI7IH0pOwogICAgICBTLnJvd3MgPSBTLnJvd3MubWFwKHIgPT4g"
    "Ynlbci5pZF0gfHwgcik7CiAgICB9CiAgICByZW9yZGVyRG9tKGFycmF5TW92ZShkLnByZXYuc2xpY2UoKSwgZC5mcm9tLCB0bykp"
    "OyAgICAgICAgICAgLy8gdGFtIHNwbGljZTogw6fEsWthciDihpIgaGVkZWZlIGVrbGUKICAgIGNvbW1pdChkLnByZXYsIGQuaWQp"
    "OwogIH0gZWxzZSB7CiAgICBpZihjYW5jZWwgPT09IHRydWUpIHNheSgiTW92ZSBjYW5jZWxsZWQiKTsKICAgIGlmKHN0YXNoKSBh"
    "cHBseUFyZ3Moc3Rhc2gpOwogIH0KfQpsaXN0LmFkZEV2ZW50TGlzdGVuZXIoInBvaW50ZXJ1cCIsIGVuZERyYWcpOwpmdW5jdGlv"
    "biBwcmVzcyhsaSl7IHVucHJlc3MoKTsgaWYobGkpeyBsaS5jbGFzc0xpc3QuYWRkKCJwcmVzcyIpOyBTLnByZXNzZWQgPSBsaTsg"
    "fSB9CmZ1bmN0aW9uIHVucHJlc3MoKXsgaWYoUy5wcmVzc2VkKXsgUy5wcmVzc2VkLmNsYXNzTGlzdC5yZW1vdmUoInByZXNzIik7"
    "IFMucHJlc3NlZCA9IG51bGw7IH0gfQpbInBvaW50ZXJ1cCIsICJwb2ludGVyY2FuY2VsIiwgInBvaW50ZXJsZWF2ZSJdLmZvckVh"
    "Y2goZXYgPT4gbGlzdC5hZGRFdmVudExpc3RlbmVyKGV2LCB1bnByZXNzKSk7CmRvY3VtZW50LmFkZEV2ZW50TGlzdGVuZXIoInBv"
    "aW50ZXJ1cCIsIHVucHJlc3MpOyB3aW5kb3cuYWRkRXZlbnRMaXN0ZW5lcigiYmx1ciIsIHVucHJlc3MpOwpsaXN0LmFkZEV2ZW50"
    "TGlzdGVuZXIoInBvaW50ZXJjYW5jZWwiLCBmdW5jdGlvbigpeyBlbmREcmFnKHRydWUpOyB9KTsgICAvLyB0YXJhecSxY8SxIGhh"
    "cmVrZXRpIGRldnJhbGTEsSDihpIgaXB0YWwKbGlzdC5hZGRFdmVudExpc3RlbmVyKCJsb3N0cG9pbnRlcmNhcHR1cmUiLCBlbmRE"
    "cmFnKTsKZG9jdW1lbnQuYWRkRXZlbnRMaXN0ZW5lcigia2V5ZG93biIsIGZ1bmN0aW9uKGUpewogIGlmKFMuZHJhZyAmJiBlLmtl"
    "eSA9PT0gIkVzY2FwZSIpeyBlLnByZXZlbnREZWZhdWx0KCk7IGVuZERyYWcodHJ1ZSk7IH0KfSk7CgovKiAtLS0tIHTEsWtsYW1h"
    "bGFyICsga2xhdnllIC0tLS0gKi8KbGlzdC5hZGRFdmVudExpc3RlbmVyKCJjbGljayIsIGZ1bmN0aW9uKGUpewogIGNvbnN0IGxp"
    "ID0gZS50YXJnZXQuY2xvc2VzdCgiLnJvdyIpOyBpZighbGkpIHJldHVybjsKICBjb25zdCBpID0gWy4uLmxpc3QuY2hpbGRyZW5d"
    "LmluZGV4T2YobGkpOwogIGlmKGUudGFyZ2V0LmNsb3Nlc3QoIi51cCIpKSByZXR1cm4gbW92ZShpLCBpIC0gMSk7CiAgaWYoZS50"
    "YXJnZXQuY2xvc2VzdCgiLmRuIikpIHJldHVybiBtb3ZlKGksIGkgKyAxKTsKICBpZihlLnRhcmdldC5jbG9zZXN0KCIucm0iKSkg"
    "cmV0dXJuIHNlbmQoe3Q6ICJyZW1vdmUiLCBpZDogbGkuZGF0YXNldC5pZH0pOwogIGlmKERhdGUubm93KCkgLSBTLmp1c3REcmFn"
    "Z2VkIDwgNDAwKSByZXR1cm47ICAgICAgICAgICAgICAgLy8gc8O8csO8a2xlbWUgc29ucmFzxLEgdMSxa2xhbWEgZGXEn2lsCiAg"
    "aWYoUy5vcHRzLmNsaWNrYWJsZSAmJiBlLnRhcmdldC5jbG9zZXN0KCIubm0sLmF2LC5jLC5leHRxIikpewogICAgLy8gdjUuMjk6"
    "IGJsYXVlciBSYWhtZW4gc29mb3J0IGJlaW0gVGlwcGVuIChuaWNodCBlcnN0IG5hY2ggZGVtIE5ldWxhZGVuIGRlciBTZWl0ZSkK"
    "ICAgIFsuLi5saXN0LmNoaWxkcmVuXS5mb3JFYWNoKHggPT4geC5jbGFzc0xpc3QudG9nZ2xlKCJzZWwiLCB4ID09PSBsaSkpOwog"
    "ICAgc2VuZCh7dDogIm9wZW4iLCBpZDogbGkuZGF0YXNldC5pZH0pOwogIH0KfSk7Cmxpc3QuYWRkRXZlbnRMaXN0ZW5lcigia2V5"
    "ZG93biIsIGZ1bmN0aW9uKGUpewogIGNvbnN0IGggPSBlLnRhcmdldC5jbG9zZXN0KCIuaCIpOyBpZighaCkgcmV0dXJuOwogIGNv"
    "bnN0IGxpID0gaC5jbG9zZXN0KCIucm93Iik7IGNvbnN0IGkgPSBbLi4ubGlzdC5jaGlsZHJlbl0uaW5kZXhPZihsaSk7CiAgaWYo"
    "ZS5rZXkgPT09ICJBcnJvd1VwIil7IGUucHJldmVudERlZmF1bHQoKTsgbW92ZShpLCBpIC0gMSk7IH0KICBlbHNlIGlmKGUua2V5"
    "ID09PSAiQXJyb3dEb3duIil7IGUucHJldmVudERlZmF1bHQoKTsgbW92ZShpLCBpICsgMSk7IH0KICBlbHNlIGlmKGUua2V5ID09"
    "PSAiSG9tZSIpeyBlLnByZXZlbnREZWZhdWx0KCk7IG1vdmUoaSwgMCk7IH0KICBlbHNlIGlmKGUua2V5ID09PSAiRW5kIil7IGUu"
    "cHJldmVudERlZmF1bHQoKTsgbW92ZShpLCBsaXN0LmNoaWxkcmVuLmxlbmd0aCAtIDEpOyB9Cn0pOwoKZnVuY3Rpb24gYXBwbHlB"
    "cmdzKGEpewogIGRvY3VtZW50LmRvY3VtZW50RWxlbWVudC5jbGFzc0xpc3QudG9nZ2xlKCJsaWdodCIsICEhYS5saWdodCk7CiAg"
    "aWYoYS5hY2NlbnQpIGRvY3VtZW50LmRvY3VtZW50RWxlbWVudC5zdHlsZS5zZXRQcm9wZXJ0eSgiLS1hY2MiLCBhLmFjY2VudCk7"
    "CiAgaWYoUy5kcmFnKXsgUy5zdGFzaCA9IGE7IHJldHVybjsgfSAgICAgICAgICAgICAgICAgICAgLy8gc8O8csO8a2xlbWUgc8O8"
    "cmVya2VuIMOnaXptZSDigJQgYml0aW5jZSB1eWd1bGEKICBTLm9wdHMgPSBhLm9wdHMgfHwge307CiAgbGV0IHJvd3MgPSAoYS5y"
    "b3dzIHx8IFtdKS5maWx0ZXIociA9PiByICYmIHIuaWQgIT0gbnVsbCk7CiAgY29uc3QgZyA9IFMuZ3VhcmQ7CiAgaWYoZyl7ICAg"
    "ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgLy8gdGHFn8SxbWFkYW4gaGVtZW4gc29ucmEgZXNr"
    "aSBzxLFyYXlsYSBnZWxlbiDDp2l6aW0KICAgIGNvbnN0IGlkcyA9IHJvd3MubWFwKHIgPT4gci5pZCkuam9pbigiXHUwMDAxIik7"
    "CiAgICBpZihEYXRlLm5vdygpIDwgZy51bnRpbCAmJiBpZHMgPT09IGcucHJldil7CiAgICAgIGNvbnN0IGJ5ID0ge307IHJvd3Mu"
    "Zm9yRWFjaChyID0+IGJ5W3IuaWRdID0gcik7CiAgICAgIHJvd3MgPSBnLm5vdy5tYXAoaWQgPT4gYnlbaWRdKS5maWx0ZXIoQm9v"
    "bGVhbik7ICAgLy8gdmVyaSB0YXplLCBzxLFyYSB5ZW5pIGthbMSxcgogICAgfSBlbHNlIFMuZ3VhcmQgPSBudWxsOyAgICAgICAg"
    "ICAgICAgICAgICAgICAgICAgICAgIC8vIHllbmkgc8SxcmEgKHlhIGRhIGJhxZ9rYSBkZcSfacWfaWtsaWspIGdlbGRpCiAgfQog"
    "IFMucm93cyA9IHJvd3M7CiAgcmVuZGVyKCk7Cn0Kd2luZG93LmFkZEV2ZW50TGlzdGVuZXIoIm1lc3NhZ2UiLCBmdW5jdGlvbihl"
    "KXsKICBjb25zdCBkID0gZS5kYXRhIHx8IHt9OwogIGlmKGQudHlwZSA9PT0gInN0cmVhbWxpdDpyZW5kZXIiKSBhcHBseUFyZ3Mo"
    "ZC5hcmdzIHx8IHt9KTsKfSk7Cm5ldyBSZXNpemVPYnNlcnZlcihmaXQpLm9ic2VydmUobGlzdCk7Cm5ldyBSZXNpemVPYnNlcnZl"
    "cihmdW5jdGlvbigpeyBpZighUy5kcmFnICYmIFMub3B0cy5jb2xzICYmIHZpc0NvbHMoKSAhPT0gUy52aXMpIHJlbmRlcigpOyB9"
    "KS5vYnNlcnZlKGRvY3VtZW50LmRvY3VtZW50RWxlbWVudCk7CmlmKHdpbmRvdy5fX1BMSVNUX0FSR1NfXykgYXBwbHlBcmdzKHdp"
    "bmRvdy5fX1BMSVNUX0FSR1NfXyk7ICAgICAgIC8vIHlhbG7EsXpjYSDDtm5pemxlbWUgLyB0ZXN0CmVsc2UgaWYoaW5TdHJlYW1s"
    "aXQpIHN0U2VuZCgic3RyZWFtbGl0OmNvbXBvbmVudFJlYWR5Iiwge2FwaVZlcnNpb246IDF9KTsKd2luZG93LlBMSVNUID0ge1M6"
    "IFMsIG1vdmU6IG1vdmUsIG9yZGVyOiBvcmRlciwgYXBwbHlBcmdzOiBhcHBseUFyZ3MsIHNlbnQ6ICgpID0+IFMuc2VudCwgYXJy"
    "YXlNb3ZlOiBhcnJheU1vdmV9Owo8L3NjcmlwdD4KPC9ib2R5Pgo8L2h0bWw+Cg=="
)


def _ver_tuple(v):
    """'5.2' → (5, 2); okunamazsa (0,)."""
    try:
        return tuple(int(x) for x in str(v).split("."))
    except (TypeError, ValueError):
        return (0,)


def _list_version(head):
    m = re.search(r'name="pulse-list"\s+content="([^"]+)"', head or "")
    return m.group(1) if m else "0"


def list_versions():
    """(gömülü sürüm, klasördeki sürüm ya da None) — ör. ('5.2', '5.0')."""
    emb = _list_version(base64.b64decode(_LIST_B64)[:600].decode("utf-8", "ignore")) if _LIST_B64 else None
    try:
        with open(_LIST_INDEX, encoding="utf-8") as fh:
            disk = _list_version(fh.read(600))
    except OSError:
        disk = None
    return emb, disk


@st.cache_resource(show_spinner=False)
def _list_component():
    """v5.2: klasördeki pulse_list/index.html yalnızca gömülü kopyadan ESKİ değilse kullanılır. Repoda eski bir
    dosya kalmışsa (ör. 5.0) yeni sürükle-bırak yine de devrede olur — gömülü kopya geçici klasöre yazılır."""
    emb, disk = list_versions()
    d = _LIST_DIR
    if (disk is None or (emb and _ver_tuple(disk) < _ver_tuple(emb))) and not _LIST_B64:
        if disk is None:
            return None
    elif disk is None or (emb and _ver_tuple(disk) < _ver_tuple(emb)):
        try:
            import hashlib
            tag = hashlib.sha1(_LIST_B64.encode("ascii")).hexdigest()[:10]
            d = os.path.join(tempfile.gettempdir(), f"pulse_list_{tag}")
            os.makedirs(d, exist_ok=True)
            fp = os.path.join(d, "index.html")
            if not os.path.isfile(fp):
                with open(fp, "wb") as f:
                    f.write(base64.b64decode(_LIST_B64))
        except Exception:
            if disk is None:
                return None
            d = _LIST_DIR
    try:
        return components.declare_component("pulse_list", path=d)
    except Exception:
        return None


def list_available():
    return _list_component() is not None


def sortable_list(rows, key, *, cols=None, colw=None, title_col="", removable=False, clickable=False, max_h=420,
                  av=26, light=False, accent=None, empty=""):
    """rows: [{'id','title','sub','ini','avbg','avfg','logo','sel', 'cells': [{'v','c','s','sc'}]}].
    Döner: son olay ({'t': 'order'|'open'|'remove', 'n', ...}) ya da None. Bileşen yoksa None (çağıran yedeği çizer)."""
    comp = _list_component()
    if comp is None:
        return None
    return comp(key=key, default=None, rows=rows, light=bool(light), accent=accent,
                opts={"key": key, "cols": cols or [], "colw": colw or [], "title_col": title_col,
                      "removable": bool(removable), "clickable": bool(clickable), "max_h": int(max_h), "av": int(av),
                      "empty": empty})


# ----------------------------------------------------------------------
# v5.9 — Global Macro dünya ısı haritası (pulse_macro/index.html)
#   Bileşen uygulamaya gömülü (zlib + base64): klasör yüklenmemiş ya da eski kalmışsa da çalışır.
#   İsteğe bağlı: pulse_macro/countries-110m.json (world-atlas) yüklenirse harita CDN yerine oradan okunur.
# ----------------------------------------------------------------------
_MACRO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pulse_macro")
_MACRO_INDEX = os.path.join(_MACRO_DIR, "index.html")
_MACRO_Z = (
    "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"
    "wk351xX/P+qeDF8="
)


def _macro_html():
    try:
        return zlib.decompress(base64.b64decode("".join(_MACRO_Z))) if _MACRO_Z else b""
    except Exception:
        return b""


def _macro_version(head):
    m = re.search(r'name="pulse-macro"\s+content="([^"]+)"', head or "")
    return m.group(1) if m else "0"


def macro_versions():
    """(gömülü sürüm, klasördeki sürüm ya da None) — ör. ('5.9', None)."""
    emb = _macro_html()
    emb_v = _macro_version(emb[:600].decode("utf-8", "ignore")) if emb else None
    try:
        with open(_MACRO_INDEX, encoding="utf-8") as fh:
            disk = _macro_version(fh.read(600))
    except OSError:
        disk = None
    return emb_v, disk


@st.cache_resource(show_spinner=False)
def _macro_component():
    """Klasördeki dosya gömülü kopyadan eski değilse o kullanılır; yoksa gömülü kopya geçici klasöre yazılır."""
    emb_v, disk = macro_versions()
    d = _MACRO_DIR
    if disk is None or (emb_v and _ver_tuple(disk) < _ver_tuple(emb_v)):
        html = _macro_html()
        if not html:
            if disk is None:
                return None
        else:
            try:
                import hashlib
                import shutil
                d = os.path.join(tempfile.gettempdir(), "pulse_macro_" + hashlib.sha1(html).hexdigest()[:10])
                os.makedirs(d, exist_ok=True)
                fp = os.path.join(d, "index.html")
                if not os.path.isfile(fp):
                    with open(fp, "wb") as f:
                        f.write(html)
                geo = os.path.join(_MACRO_DIR, "countries-110m.json")
                if os.path.isfile(geo) and not os.path.isfile(os.path.join(d, "countries-110m.json")):
                    shutil.copyfile(geo, os.path.join(d, "countries-110m.json"))
            except Exception:
                if disk is None:
                    return None
                d = _MACRO_DIR
    try:
        return components.declare_component("pulse_macro", path=d)
    except Exception:
        return None


# ---------------------------------------------------------------- v5.12 — Browser-Sicherung (localStorage)
# Unsichtbare Mini-Komponente: liest beim ersten Laden die Sicherung aus dem Browser (einmal) und schreibt danach
# jede neue Kopie hinein. Gleiche Herkunft wie die App → die Kopie bleibt nach F5 und nach Neustarts erhalten
# (solange die Browserdaten nicht gelöscht werden). Keine Passwörter — nur Demo-Konten, Bots und Einstellungen.
_VAULT_HTML = """<!doctype html><html><head><meta charset="utf-8"><meta name="pulse-vault" content="2"></head>
<body style="margin:0;background:transparent"><script>
(function(){
  // v5.12 — Browser-Sicherung. Regel: erst LESEN und melden, dann schreiben. Solange die App die gelesene Kopie
  // nicht geprüft hat (armed=false), wird nie geschrieben — eine leere Server-Kopie kann eine gute Sicherung also
  // nicht überschreiben. Gleicher Text wird nicht doppelt geschrieben.
  var first = true, last = null, bad = false;
  function send(t, d){ window.parent.postMessage(Object.assign({isStreamlitMessage: true, type: t}, d || {}), "*"); }
  function ls(){ try { var s = window.localStorage; s.getItem("x"); return s; } catch (e) { return null; } }
  window.addEventListener("message", function(ev){
    var d = ev.data || {};
    if (d.type !== "streamlit:render") return;
    var a = d.args || {}, s = ls(), ns = String(a.ns || "pulse:vault"), out = {ok: !!s}, tell = false;
    if (first) {
      first = false;
      if (!a.armed) {                       // erste Antwort: gespeicherte Kopie an die App
        try { out.have = s ? s.getItem(ns) : null; } catch (e) { out.have = null; }
        tell = true;
      }
    } else if (!a.armed) {
      send("streamlit:setFrameHeight", {height: 0});
      return;
    }
    if (s && a.armed && typeof a.save === "string" && a.save && a.save !== last) {
      try {
        s.setItem(ns, a.save); s.setItem(ns + ":t", String(Date.now())); last = a.save;
        if (bad) { bad = false; out.fixed = true; tell = true; }
      } catch (e) { bad = true; out.err = "quota"; tell = true; }    // die alte Kopie bleibt dabei erhalten
    }
    if (tell) send("streamlit:setComponentValue", {value: out, dataType: "json"});
    send("streamlit:setFrameHeight", {height: 0});
  });
  send("streamlit:componentReady", {apiVersion: 1});
})();
</script></body></html>"""


@st.cache_resource(show_spinner=False)
def _vault_component():
    try:
        import hashlib
        d = os.path.join(tempfile.gettempdir(), "pulse_vault_" + hashlib.sha1(_VAULT_HTML.encode("utf-8")).hexdigest()[:10])
        os.makedirs(d, exist_ok=True)
        fp = os.path.join(d, "index.html")
        if not os.path.isfile(fp):
            with open(fp, "w", encoding="utf-8") as f:
                f.write(_VAULT_HTML)
        return components.declare_component("pulse_vault", path=d)
    except Exception:
        return None


def vault(ns, save=None, armed=False, key="pulse_vault"):
    """Browser-Sicherung. Erste Antwort (armed=False): {'ok', 'have': gespeicherter Text | None}. Danach (armed=True)
    schreibt der Browser `save` — nur dann; bei vollem Speicher kommt {'ok', 'err': 'quota'} zurück."""
    comp = _vault_component()
    if comp is None:
        return None
    try:
        return comp(key=key, default=None, ns=str(ns), armed=bool(armed),
                    save=save if (armed and isinstance(save, str)) else None)
    except Exception:
        return None



# ======================================================================
# v5.36 — Markets: mechanische 4-in-1 Weltzeituhr (London · Tokio · New York · Frankfurt)
# ======================================================================
#   Eigene Komponente (declare_component, Datei im temporären Ordner, Name mit Inhalts-Hash → nie veralteter
#   Browser-Cache). Die Zeiger laufen komplett im Browser (Sekundenzeiger springt mechanisch mit kurzem Nachfedern);
#   Streamlit liefert nur die Index-Tagesänderungen (FTSE 100, Nikkei 225, S&P 500, DAX 40) — neue Werte kommen
#   per streamlit:render ohne Neuladen des iframes. v5.38: Zifferblätter ohne Schrift (Flaggen-Medaille 12 Uhr,
#   Indexwert-Plakette 6 Uhr, beide außerhalb der Zeigerreichweite), Info-Karten mit Ortszeit / Zeitzone / Status /
#   Live-Countdown, offizielle Feiertags- und Frühschluss-Kalender 2026–2027, Zeitleiste in Nutzer-Ortszeit mit
#   Overlap-Zeilen (Frankfurt × London, London × New York).
_CLOCK_HTML = r"""<!doctype html><html><head><meta charset="utf-8"><meta name="pulse-clock" content="11">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet"
 href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600;700&display=swap">
<style>
html,body{margin:0;background:transparent;font-family:Inter,system-ui,-apple-system,sans-serif;color:#E6E9EE;
 -webkit-font-smoothing:antialiased;-webkit-tap-highlight-color:transparent;overflow:hidden;
 text-rendering:geometricPrecision;-webkit-text-size-adjust:100%}
/* v5.52 (Besitzer): immer scharf, exakt ausgerichtet — Zifferblatt auf ganze Pixel gerastert (--cs / --pad per JS),
   Rahmen nie abgeschnitten (iframe-Höhe aus scrollHeight), SVG ohne Kantenglättungs-Verschiebung */
*{box-sizing:border-box}
/* v5.36 / v5.38 — dunkle Glasfläche, Zonen-Glows (London Königsblau, Tokio Indigo, New York Azur, Frankfurt Petrol),
   Guilloché-Rosette, langsamer Lichtschimmer. Nur transform / opacity animiert (GPU, schont den iPad-Akku). */
.wrap{position:relative;overflow:hidden;border-radius:18px;padding:16px 10px 16px;background:#06080C;
 border:1px solid rgba(255,255,255,.07);box-shadow:inset 0 1px 0 rgba(255,255,255,.05),0 18px 40px rgba(0,0,0,.35)}
.amb{position:absolute;inset:0;pointer-events:none}
.zg{position:absolute;width:95%;aspect-ratio:1/1;border-radius:50%;transform:translate(-50%,-50%);animation:drift 14s ease-in-out infinite alternate}
.zg.l{left:6%;top:10%;background:radial-gradient(circle,rgba(77,124,255,.55),rgba(77,124,255,.16) 38%,transparent 66%)}
.zg.t{left:94%;top:10%;background:radial-gradient(circle,rgba(155,123,255,.52),rgba(155,123,255,.15) 38%,transparent 66%);
 animation-duration:17s;animation-delay:-5s}
.zg.n{left:6%;top:42%;background:radial-gradient(circle,rgba(47,168,255,.50),rgba(47,168,255,.14) 38%,transparent 66%);
 animation-duration:19s;animation-delay:-9s}
.zg.f{left:94%;top:42%;background:radial-gradient(circle,rgba(25,194,174,.50),rgba(25,194,174,.14) 38%,transparent 66%);
 animation-duration:15s;animation-delay:-3s}
@keyframes drift{0%{transform:translate(-50%,-50%) scale(.9);opacity:.6}50%{opacity:1}
 100%{transform:translate(-46%,-54%) scale(1.08);opacity:.8}}
.guil{position:absolute;left:50%;top:34%;width:150%;aspect-ratio:1/1;transform:translate(-50%,-50%);opacity:.9;
 animation:spin 260s linear infinite}
.sheen{position:absolute;left:50%;top:34%;width:170%;aspect-ratio:1/1;transform:translate(-50%,-50%);
 background:conic-gradient(from 0deg,transparent 0 38%,rgba(255,255,255,.045) 46%,transparent 54%,transparent 88%,
 rgba(120,170,255,.035) 94%,transparent 100%);animation:spin 26s linear infinite}
@keyframes spin{to{transform:translate(-50%,-50%) rotate(360deg)}}
.inner{position:relative;display:flex;flex-direction:column;align-items:center;gap:16px;opacity:0}
/* v5.56 (Besitzer: immer derselbe Hintergrund, keine Zwischenzustände): erst zeigen, wenn Größe / Pixelraster gesetzt sind */
html.rdy .inner{opacity:1;transition:opacity .28s ease}
.case{position:relative;width:var(--cs,min(100%,720px));height:var(--cs,auto);aspect-ratio:1/1;border-radius:50%;
 padding:var(--pad,2.3%);flex:0 0 auto;align-self:flex-start;margin-left:var(--off,0px);
 background:radial-gradient(circle at 30% 20%,rgba(255,238,196,.42),transparent 40%),
  radial-gradient(circle at 74% 84%,rgba(12,6,0,.5),transparent 46%),
  repeating-conic-gradient(rgba(255,234,186,.2) 0 .9deg,rgba(38,20,4,.34) .9deg 1.8deg),
  conic-gradient(from 200deg,#4a3214,#dcbb7e 7%,#8a6530 15%,#3b2810 27%,#c9a467 39%,#6b4c22 51%,
  #ead09a 61%,#7a5a2a 73%,#33230d 86%,#b38e55 94%,#4a3214);
 box-shadow:0 28px 60px rgba(0,0,0,.6),0 0 0 1px rgba(214,172,96,.45),0 0 0 3px rgba(30,18,4,.55),
  inset 0 0 0 1px rgba(255,228,168,.55),inset 0 3px 4px rgba(255,240,205,.35),inset 0 -4px 6px rgba(0,0,0,.55)}
.case::before{content:"";position:absolute;inset:0;border-radius:50%;pointer-events:none;
 background:repeating-conic-gradient(from -.7deg,rgba(28,15,2,.8) 0 1.4deg,transparent 1.4deg 30deg)}
.dial{position:absolute;inset:var(--pad,2.3%);border-radius:50%;
 background:radial-gradient(circle at 50% 38%,rgba(255,255,255,.06),transparent 58%),
  repeating-linear-gradient(45deg,#0c0e12 0 3px,#14171c 3px 6px),
  repeating-linear-gradient(-45deg,rgba(0,0,0,.35) 0 3px,transparent 3px 6px);
 background-blend-mode:normal,normal,multiply;
 box-shadow:0 0 0 1.5px rgba(222,186,118,.75),0 0 0 3.5px rgba(26,15,3,.85),
  inset 0 0 0 2px rgba(0,0,0,.65),inset 0 10px 30px rgba(0,0,0,.75),inset 0 -6px 18px rgba(255,255,255,.04)}
.halos{position:absolute;inset:var(--pad,2.3%);border-radius:50%;overflow:hidden;pointer-events:none;
 isolation:isolate;clip-path:circle(50% at 50% 50%);-webkit-clip-path:circle(50% at 50% 50%)}
.halo{position:absolute;width:46.1%;aspect-ratio:1/1;border-radius:50%;transform:translate(-50%,-50%);pointer-events:none;
 animation:halo 5.5s ease-in-out infinite alternate}
@keyframes halo{0%{opacity:.55}100%{opacity:1}}
#sv{position:absolute;inset:0;width:100%;height:100%;overflow:visible;shape-rendering:geometricPrecision}
#sv text{font-family:Inter,system-ui,sans-serif}
/* Info-Karten: je Börse eine, gleiche Anordnung wie die Sub-Uhren */
.cards{width:min(100%,720px);display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
.card{position:relative;overflow:hidden;border-radius:12px;padding:10px 12px 9px;
 background:linear-gradient(180deg,rgba(255,255,255,.05),rgba(255,255,255,.02));
 background:radial-gradient(120% 90% at 0% 0%,color-mix(in srgb,var(--z) 20%,transparent),transparent 62%),
  linear-gradient(180deg,rgba(255,255,255,.05),rgba(255,255,255,.02));
 border:1px solid rgba(255,255,255,.08);box-shadow:inset 0 2px 0 var(--z)}
.card .r1{display:flex;align-items:center;gap:7px;min-width:0}
.card .fl{width:24px;height:16px;border-radius:3px;flex:0 0 auto;box-shadow:0 0 0 1px rgba(255,255,255,.2);overflow:hidden}
.card .nm{font-weight:600;font-size:13.5px;white-space:nowrap}
.card .ex{font-size:11px;color:#8D96A5;letter-spacing:.04em;white-space:nowrap}
.card .tag{display:none;font-size:10px;color:#F8D48C;border:1px solid rgba(245,181,68,.5);border-radius:999px;padding:0 6px;
 white-space:nowrap;flex:0 0 auto}
.card .tag.on{display:inline-block}
.card .pill{margin-left:auto;font-size:10.5px;font-weight:700;letter-spacing:.08em;padding:2px 8px;border-radius:999px;
 border:1px solid #5B6270;color:#9AA3B2;background:#171b22;white-space:nowrap}
.card .pill.open{border-color:#22AB94;color:#7EE2CF;background:#0f2b27;box-shadow:0 0 10px rgba(34,171,148,.35)}
.card .pill.lunch,.card .pill.hol{border-color:#F5B544;color:#F8D48C;background:#2d2410}
.card .r2{display:flex;align-items:baseline;gap:6px;margin-top:7px;min-width:0}
.card .tm{font:600 13px 'JetBrains Mono',ui-monospace,monospace;color:#EEF1F5;white-space:nowrap}
.card .tz{font-size:11px;color:#8D96A5;white-space:nowrap}
.card .cd{margin-left:auto;white-space:nowrap;color:#C4CAD4;font-size:11.5px;font-variant-numeric:tabular-nums}
.card .r3{display:flex;align-items:baseline;justify-content:space-between;margin-top:7px;padding-top:6px;
 border-top:1px solid rgba(255,255,255,.07);font-size:12px}
.card .ix{color:#9AA3B2}
.card .pv{font:700 13.5px 'JetBrains Mono',ui-monospace,monospace;color:#9AA3B2}
.foot{width:min(100%,720px);display:flex;align-items:center;gap:10px;padding:9px 12px;border-radius:12px;
 background:linear-gradient(180deg,rgba(255,255,255,.055),rgba(255,255,255,.02));border:1px solid rgba(255,255,255,.08);
 font-size:12.5px;line-height:1.45}
.foot .dot{flex:0 0 auto;width:8px;height:8px;border-radius:50%;background:#5B6270}
.foot .dot.on{background:#22AB94;box-shadow:0 0 10px #22AB94}
.foot .dot.ov{background:#F5B544;box-shadow:0 0 10px #F5B544}
.foot b{font-weight:600}
.foot .mut{color:#9AA3B2}
.tl{width:min(100%,720px);padding:0 12px;box-sizing:border-box}
.tl .info{font-size:11.5px;color:#C4CAD4;margin:0;line-height:1.5}
.tl .info b{color:#F8D48C;font-weight:600}
.note{font-size:10.5px;color:#7F8896;text-align:center;line-height:1.5}
@media (prefers-reduced-motion:reduce){.guil,.sheen,.zg,.halo{animation:none}}
</style></head><body>
<svg width="0" height="0" style="position:absolute" aria-hidden="true">
 <defs>
  <clipPath id="fl-uk-s"><path d="M0,0 v30 h60 v-30 z"/></clipPath>
  <clipPath id="fl-uk-t"><path d="M30,15 h30 v15 z v15 h-30 z h-30 v-15 z v-15 h30 z"/></clipPath>
 </defs>
 <symbol id="fl-uk" viewBox="0 0 60 30" preserveAspectRatio="xMidYMid slice">
  <g clip-path="url(#fl-uk-s)"><path d="M0,0 v30 h60 v-30 z" fill="#012169"/>
   <path d="M0,0 L60,30 M60,0 L0,30" stroke="#fff" stroke-width="6"/>
   <path d="M0,0 L60,30 M60,0 L0,30" clip-path="url(#fl-uk-t)" stroke="#C8102E" stroke-width="4"/>
   <path d="M30,0 v30 M0,15 h60" stroke="#fff" stroke-width="10"/>
   <path d="M30,0 v30 M0,15 h60" stroke="#C8102E" stroke-width="6"/></g>
 </symbol>
 <symbol id="fl-jp" viewBox="0 0 30 20" preserveAspectRatio="xMidYMid slice">
  <rect width="30" height="20" fill="#fff"/><circle cx="15" cy="10" r="6" fill="#BC002D"/>
 </symbol>
 <symbol id="fl-us" viewBox="0 0 38 20" preserveAspectRatio="xMidYMid slice">
  <rect width="38" height="20" fill="#B22234"/>
  <path d="M0,1.54h38v1.54h-38z M0,4.62h38v1.54h-38z M0,7.69h38v1.54h-38z M0,10.77h38v1.54h-38z M0,13.85h38v1.54h-38z
   M0,16.92h38v1.54h-38z" fill="#fff"/>
  <rect width="15.2" height="10.77" fill="#3C3B6E"/>
  <g fill="#fff"><circle cx="1.9" cy="1.6" r=".55"/><circle cx="4.7" cy="1.6" r=".55"/><circle cx="7.6" cy="1.6" r=".55"/>
   <circle cx="10.4" cy="1.6" r=".55"/><circle cx="13.3" cy="1.6" r=".55"/><circle cx="3.3" cy="3.7" r=".55"/>
   <circle cx="6.1" cy="3.7" r=".55"/><circle cx="9" cy="3.7" r=".55"/><circle cx="11.8" cy="3.7" r=".55"/>
   <circle cx="1.9" cy="5.4" r=".55"/><circle cx="4.7" cy="5.4" r=".55"/><circle cx="7.6" cy="5.4" r=".55"/>
   <circle cx="10.4" cy="5.4" r=".55"/><circle cx="13.3" cy="5.4" r=".55"/><circle cx="3.3" cy="7.3" r=".55"/>
   <circle cx="6.1" cy="7.3" r=".55"/><circle cx="9" cy="7.3" r=".55"/><circle cx="11.8" cy="7.3" r=".55"/>
   <circle cx="1.9" cy="9.2" r=".55"/><circle cx="4.7" cy="9.2" r=".55"/><circle cx="7.6" cy="9.2" r=".55"/>
   <circle cx="10.4" cy="9.2" r=".55"/><circle cx="13.3" cy="9.2" r=".55"/></g>
 </symbol>
 <symbol id="fl-de" viewBox="0 0 5 3" preserveAspectRatio="xMidYMid slice">
  <rect width="5" height="1" fill="#000"/><rect y="1" width="5" height="1" fill="#DD0000"/>
  <rect y="2" width="5" height="1" fill="#FFCE00"/>
 </symbol>
</svg>
<div class="wrap" id="wrap">
 <div class="amb">
  <div class="zg l"></div><div class="zg t"></div><div class="zg n"></div><div class="zg f"></div>
  <svg class="guil" viewBox="-200 -200 400 400" aria-hidden="true" id="guil"></svg>
  <div class="sheen"></div>
 </div>
 <div class="inner">
  <div class="case" role="img" aria-label="World clock: London, Tokyo, New York, Frankfurt">
   <div class="dial"></div>
   <div class="halos">
    <div class="halo" style="left:28.6%;top:28.6%;animation-delay:0s;background:radial-gradient(circle closest-side,
     transparent 0 74%,rgba(77,124,255,.9) 79%,rgba(77,124,255,.45) 86%,rgba(77,124,255,.14) 94%,transparent 100%)"></div>
    <div class="halo" style="left:71.4%;top:28.6%;animation-delay:-2s;background:radial-gradient(circle closest-side,
     transparent 0 74%,rgba(155,123,255,.9) 79%,rgba(155,123,255,.45) 86%,rgba(155,123,255,.14) 94%,transparent 100%)"></div>
    <div class="halo" style="left:28.6%;top:71.4%;animation-delay:-3.5s;background:radial-gradient(circle closest-side,
     transparent 0 74%,rgba(47,168,255,.9) 79%,rgba(47,168,255,.45) 86%,rgba(47,168,255,.14) 94%,transparent 100%)"></div>
    <div class="halo" style="left:71.4%;top:71.4%;animation-delay:-1s;background:radial-gradient(circle closest-side,
     transparent 0 74%,rgba(25,194,174,.9) 79%,rgba(25,194,174,.45) 86%,rgba(25,194,174,.14) 94%,transparent 100%)"></div>
   </div>
   <svg id="sv" viewBox="0 0 1000 1000" aria-hidden="true"></svg>
  </div>
  <div class="cards" id="cards"></div>
  <div class="foot" id="foot"><span class="dot"></span><span>…</span></div>
  <div class="tl" id="tl"></div>
  <div class="note">Regular trading hours (LSE 08:00–16:30, TSE 09:00–11:30 / 12:30–15:30, NYSE 09:30–16:00,
   Xetra 09:00–17:30, each local time) · official holiday and early-close calendars 2026–2027 · index moves from
   Yahoo Finance</div>
 </div>
</div>
<script>
(function(){
  var NS = "http://www.w3.org/2000/svg";
  var GREEN = "#22AB94", RED = "#F7525F", AMBER = "#F5B544", GREY = "#5B6270";
  // Börsen: reguläre Handelszeiten in Ortszeit (Minuten seit Mitternacht), Tokio mit Mittagspause. Genau ein Leitindex.
  var C = [
    {id: "LON", name: "London", ex: "LSE", tz: "Europe/London", loc: "en-GB", fl: "fl-uk", s: [[480, 990]],
     ix: ["^FTSE", "FTSE 100"], x: 296, y: 296, col: "#4D7CFF", edge: "#101b40"},
    {id: "TYO", name: "Tokyo", ex: "TSE", tz: "Asia/Tokyo", loc: "en-GB", abbr: "JST", fl: "fl-jp", s: [[540, 690], [750, 930]],
     ix: ["^N225", "Nikkei 225"], x: 704, y: 296, col: "#9B7BFF", edge: "#1d1542"},
    {id: "NYC", name: "New York", ex: "NYSE", tz: "America/New_York", loc: "en-US", fl: "fl-us", s: [[570, 960]],
     ix: ["^GSPC", "S&P 500"], x: 296, y: 704, col: "#2FA8FF", edge: "#08233f"},
    {id: "FRA", name: "Frankfurt", ex: "Xetra", tz: "Europe/Berlin", loc: "en-GB", fl: "fl-de", s: [[540, 1050]],
     ix: ["^GDAXI", "DAX 40"], x: 704, y: 704, col: "#19C2AE", edge: "#06302d"}
  ];
  var BY = {}; C.forEach(function(c){ BY[c.id] = c; });
  // Offizielle Feiertags- und Frühschluss-Kalender (NYSE, londonstockexchange.com, Deutsche Börse, JPX) 2026–2027
  var HOL = {
    LON: {"2026-01-01": "New Year's Day", "2026-04-03": "Good Friday", "2026-04-06": "Easter Monday",
      "2026-05-04": "Early May bank holiday", "2026-05-25": "Spring bank holiday", "2026-08-31": "Summer bank holiday",
      "2026-12-25": "Christmas Day", "2026-12-28": "Boxing Day (substitute)", "2027-01-01": "New Year's Day",
      "2027-03-26": "Good Friday", "2027-03-29": "Easter Monday", "2027-05-03": "Early May bank holiday",
      "2027-05-31": "Spring bank holiday", "2027-08-30": "Summer bank holiday", "2027-12-27": "Christmas Day (substitute)",
      "2027-12-28": "Boxing Day (substitute)"},
    TYO: {"2026-01-01": "New Year's Day", "2026-01-02": "Market holiday", "2026-01-12": "Coming of Age Day",
      "2026-02-11": "National Foundation Day", "2026-02-23": "Emperor's Birthday", "2026-03-20": "Vernal Equinox",
      "2026-04-29": "Showa Day", "2026-05-04": "Greenery Day", "2026-05-05": "Children's Day",
      "2026-05-06": "Constitution Day (observed)", "2026-07-20": "Marine Day", "2026-08-11": "Mountain Day",
      "2026-09-21": "Respect for the Aged Day", "2026-09-22": "National holiday", "2026-09-23": "Autumnal Equinox",
      "2026-10-12": "Sports Day", "2026-11-03": "Culture Day", "2026-11-23": "Labor Thanksgiving Day",
      "2026-12-31": "Market holiday", "2027-01-01": "New Year's Day", "2027-01-11": "Coming of Age Day",
      "2027-02-11": "National Foundation Day", "2027-02-23": "Emperor's Birthday", "2027-03-22": "Vernal Equinox (observed)",
      "2027-04-29": "Showa Day", "2027-05-03": "Constitution Day", "2027-05-04": "Greenery Day",
      "2027-05-05": "Children's Day", "2027-07-19": "Marine Day", "2027-08-11": "Mountain Day",
      "2027-09-20": "Respect for the Aged Day", "2027-09-23": "Autumnal Equinox", "2027-10-11": "Sports Day",
      "2027-11-03": "Culture Day", "2027-11-23": "Labor Thanksgiving Day", "2027-12-31": "Market holiday"},
    NYC: {"2026-01-01": "New Year's Day", "2026-01-19": "Martin Luther King Jr. Day", "2026-02-16": "Washington's Birthday",
      "2026-04-03": "Good Friday", "2026-05-25": "Memorial Day", "2026-06-19": "Juneteenth",
      "2026-07-03": "Independence Day (observed)", "2026-09-07": "Labor Day", "2026-11-26": "Thanksgiving Day",
      "2026-12-25": "Christmas Day", "2027-01-01": "New Year's Day", "2027-01-18": "Martin Luther King Jr. Day",
      "2027-02-15": "Washington's Birthday", "2027-03-26": "Good Friday", "2027-05-31": "Memorial Day",
      "2027-06-18": "Juneteenth (observed)", "2027-07-05": "Independence Day (observed)", "2027-09-06": "Labor Day",
      "2027-11-25": "Thanksgiving Day", "2027-12-24": "Christmas Day (observed)"},
    FRA: {"2026-01-01": "New Year's Day", "2026-04-03": "Good Friday", "2026-04-06": "Easter Monday",
      "2026-05-01": "Labour Day", "2026-12-24": "Christmas Eve", "2026-12-25": "Christmas Day",
      "2026-12-31": "New Year's Eve", "2027-01-01": "New Year's Day", "2027-03-26": "Good Friday",
      "2027-03-29": "Easter Monday", "2027-12-24": "Christmas Eve", "2027-12-31": "New Year's Eve"}
  };
  var EARLY = {LON: {"2026-12-24": 750, "2026-12-31": 750, "2027-12-24": 750, "2027-12-31": 750},
    NYC: {"2026-11-27": 780, "2026-12-24": 780, "2027-11-26": 780}};
  var R = 170, Q = {}, reduce = false;
  try { reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches; } catch (e) {}

  function el(tag, attrs, parent, text){
    var n = document.createElementNS(NS, tag);
    for (var k in attrs) n.setAttribute(k, attrs[k]);
    if (text != null) n.textContent = text;
    if (parent) parent.appendChild(n);
    return n;
  }
  function pt(cx, cy, r, deg){ var a = (deg - 90) * Math.PI / 180; return [cx + r * Math.cos(a), cy + r * Math.sin(a)]; }
  function z2(n){ return (n < 10 ? "0" : "") + n; }

  // ---------- Zeitzonen (IANA, Sommer-/Winterzeit automatisch über Intl)
  var WD = {Sun: 0, Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6}, FMT = {}, ABF = {};
  function parts(tz, ms){
    var f = FMT[tz] || (FMT[tz] = new Intl.DateTimeFormat("en-GB", {timeZone: tz, hourCycle: "h23", weekday: "short",
      year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit"}));
    var o = {};
    f.formatToParts(new Date(ms)).forEach(function(p){ o[p.type] = p.value; });
    return {wd: WD[o.weekday], y: +o.year, mo: +o.month, d: +o.day, h: +o.hour % 24, m: +o.minute, s: +o.second};
  }
  function offMin(tz, ms){ var p = parts(tz, ms);
    return (Date.UTC(p.y, p.mo - 1, p.d, p.h, p.m, p.s) - Math.floor(ms / 1000) * 1000) / 60000; }
  function wallToUtc(tz, y, mo, d, min){          // Ortszeit (Börse) → UTC-Millisekunden, DST-sicher (2 Schritte)
    var g = Date.UTC(y, mo - 1, d) + min * 60000, t = g - offMin(tz, g) * 60000;
    return g - offMin(tz, t) * 60000;
  }
  function tzName(tz, loc, ms){
    var f = ABF[tz + loc] || (ABF[tz + loc] = new Intl.DateTimeFormat(loc, {timeZone: tz, timeZoneName: "short"}));
    var n = ""; f.formatToParts(new Date(ms)).forEach(function(p){ if (p.type === "timeZoneName") n = p.value; });
    return n;
  }
  function ymd(y, mo, d){ return y + "-" + z2(mo) + "-" + z2(d); }
  function addDays(y, mo, d, n){ var t = new Date(Date.UTC(y, mo - 1, d + n));
    return {y: t.getUTCFullYear(), mo: t.getUTCMonth() + 1, d: t.getUTCDate(), wd: t.getUTCDay()}; }
  function segs(c, y, mo, d, wd){                  // Handelsabschnitte eines Börsentags (leer: Wochenende / Feiertag)
    if (wd < 1 || wd > 5) return {list: [], why: "Weekend"};
    var k = ymd(y, mo, d), h = HOL[c.id][k];
    if (h) return {list: [], why: h, hol: true};
    var L = c.s.map(function(s){ return [s[0], s[1]]; }), e = EARLY[c.id] && EARLY[c.id][k];
    if (e) L[L.length - 1][1] = e;
    return {list: L, early: !!e};
  }
  function status(c, now){
    var p = parts(c.tz, now), sg = segs(c, p.y, p.mo, p.d, p.wd), L = sg.list, wall = p.h * 60 + p.m + p.s / 60;
    var st = {p: p, day: sg};
    for (var i = 0; i < L.length; i++) {
      if (wall >= L[i][0] && wall < L[i][1]) {
        st.code = "OPEN"; st.open = true; st.until = wallToUtc(c.tz, p.y, p.mo, p.d, L[i][1]);
        st.lbl = i < L.length - 1 ? "Lunch in " : "Closes in "; st.early = sg.early && i === L.length - 1;
        return st;
      }
    }
    if (L.length > 1 && wall >= L[0][1] && wall < L[1][0]) {
      st.code = "LUNCH"; st.lunch = true; st.until = wallToUtc(c.tz, p.y, p.mo, p.d, L[1][0]); st.lbl = "Reopens in ";
      return st;
    }
    st.code = sg.hol ? "HOLIDAY" : "CLOSED";
    st.why = L.length ? (wall < L[0][0] ? "Opens today" : "Closed for the day") : sg.why;
    for (var dd = 0; dd < 15; dd++) {
      var t = addDays(p.y, p.mo, p.d, dd), g = segs(c, t.y, t.mo, t.d, t.wd);
      if (!g.list.length || (dd === 0 && wall >= g.list[0][0])) continue;
      st.until = wallToUtc(c.tz, t.y, t.mo, t.d, g.list[0][0]); st.lbl = "Opens in ";
      return st;
    }
    return st;
  }
  function fmtCd(sec){
    sec = Math.max(0, Math.floor(sec));
    var d = Math.floor(sec / 86400), h = Math.floor(sec % 86400 / 3600), m = Math.floor(sec % 3600 / 60), s = sec % 60;
    if (d) return d + "d " + h + "h " + z2(m) + "m";
    if (h) return h + "h " + z2(m) + "m " + z2(s) + "s";
    return m + "m " + z2(s) + "s";
  }
  function hm(min){ min = Math.round(min); return z2(Math.floor(min / 60) % 24) + ":" + z2(min % 60); }

  // ---------- Guilloché-Rosette im Hintergrund
  (function(){
    var g = document.getElementById("guil");
    for (var i = 0; i < 48; i++) el("ellipse", {cx: 0, cy: 0, rx: 190, ry: 70, fill: "none",
      stroke: "rgba(255,255,255,.028)", "stroke-width": .6, transform: "rotate(" + (i * 7.5) + ")"}, g);
    for (var j = 1; j <= 9; j++) el("circle", {cx: 0, cy: 0, r: j * 22, fill: "none",
      stroke: "rgba(140,180,255,.03)", "stroke-width": .5}, g);
  })();

  // ---------- Hauptgehäuse
  var sv = document.getElementById("sv");
  var defs = el("defs", {}, sv);
  defs.innerHTML =
    '<radialGradient id="face" cx="50%" cy="40%" r="62%"><stop offset="0" stop-color="#1d222a"/>' +
    '<stop offset=".7" stop-color="#11141a"/><stop offset="1" stop-color="#080a0d"/></radialGradient>' +
    '<linearGradient id="ring" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#cfd5dd"/>' +
    '<stop offset=".35" stop-color="#5d6672"/><stop offset=".6" stop-color="#e3e7ec"/>' +
    '<stop offset="1" stop-color="#3b424c"/></linearGradient>' +
    '<radialGradient id="cap" cx="40%" cy="35%" r="70%"><stop offset="0" stop-color="#f3f5f8"/><stop offset=".55" stop-color="#9aa3af"/>' +
    '<stop offset="1" stop-color="#3b424c"/></radialGradient>' +
    '<linearGradient id="hand" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#8f99a6"/>' +
    '<stop offset=".5" stop-color="#f1f4f7"/><stop offset="1" stop-color="#9aa3af"/></linearGradient>' +
    '<linearGradient id="xh" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#9fb2cc" stop-opacity="0"/>' +
    '<stop offset=".5" stop-color="#9fb2cc" stop-opacity=".45"/><stop offset="1" stop-color="#9fb2cc" stop-opacity="0"/></linearGradient>' +
    '<filter id="glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="5" result="b"/>' +
    '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>' +
    '<filter id="lume" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.2" result="b"/>' +
    '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>';
  for (var i = 0; i < 120; i++) {
    var big = i % 10 === 0, mid = i % 2 === 0;
    var a = pt(500, 500, 474, i * 3), b = pt(500, 500, big ? 446 : mid ? 458 : 464, i * 3);
    el("line", {x1: a[0], y1: a[1], x2: b[0], y2: b[1], stroke: big ? "#dfe4ea" : "rgba(200,208,220,.38)",
      "stroke-width": big ? 3.2 : 1.1, "stroke-linecap": "round"}, sv);
  }
  el("rect", {x: 40, y: 499, width: 920, height: 2, fill: "url(#xh)"}, sv);
  el("rect", {x: 40, y: 499, width: 920, height: 2, fill: "url(#xh)", transform: "rotate(90 500 500)"}, sv);
  el("text", {x: 500, y: 112, "text-anchor": "middle", "font-size": 22, "font-weight": 700, "letter-spacing": 7,
    fill: "#dfe4ea"}, sv, "PULSE");
  el("text", {x: 500, y: 140, "text-anchor": "middle", "font-size": 13, "letter-spacing": 4, fill: "#8d96a5"}, sv,
    "GLOBAL SESSIONS");

  // Sub-Zifferblätter: nur Indizes und Zeiger — keine Schrift im Zeigerbereich (nichts wird durchkreuzt).
  // Flagge als Medaille auf dem Rand bei 12 Uhr, Indexwert als Plakette bei 6 Uhr — beide außerhalb der Zeigerreichweite.
  C.forEach(function(c){
    var g = el("g", {}, sv);
    c.ring = el("circle", {cx: c.x, cy: c.y, r: R + 10, fill: "none", stroke: GREY, "stroke-width": 3.5,
      "stroke-opacity": .5}, g);
    el("circle", {cx: c.x, cy: c.y, r: R + 3, fill: "url(#ring)"}, g);
    defs.insertAdjacentHTML("beforeend", '<radialGradient id="face_' + c.id + '" cx="50%" cy="40%" r="62%">' +
      '<stop offset="0" stop-color="#1d222a"/><stop offset=".62" stop-color="#12151b"/>' +
      '<stop offset="1" stop-color="' + c.edge + '"/></radialGradient>' +
      '<clipPath id="md_' + c.id + '"><circle cx="' + c.x + '" cy="' + (c.y - R - 6) + '" r="20"/></clipPath>');
    el("circle", {cx: c.x, cy: c.y, r: R, fill: "url(#face_" + c.id + ")"}, g);
    for (var j = 1; j <= 15; j++) el("circle", {cx: c.x, cy: c.y, r: j * 10.5, fill: "none",
      stroke: "rgba(255,255,255,.035)", "stroke-width": .8}, g);
    el("circle", {cx: c.x, cy: c.y, r: R - 2, fill: "none", stroke: "rgba(0,0,0,.7)", "stroke-width": 5}, g);
    el("circle", {cx: c.x, cy: c.y, r: R - 5, fill: "none", stroke: c.col, "stroke-opacity": .6, "stroke-width": 2.2}, g);
    for (var t = 0; t < 60; t++) {
      var hr = t % 5 === 0, p1 = pt(c.x, c.y, R - 12, t * 6), p2 = pt(c.x, c.y, hr ? R - 34 : R - 22, t * 6);
      el("line", {x1: p1[0], y1: p1[1], x2: p2[0], y2: p2[1], stroke: hr ? "#e8ecf1" : "rgba(214,221,230,.42)",
        "stroke-width": hr ? 4.2 : 1.4, "stroke-linecap": "round"}, g);
      if (hr && t % 15 !== 0) { var p3 = pt(c.x, c.y, R - 30, t * 6);
        el("circle", {cx: p3[0], cy: p3[1], r: 2.2, fill: "#c9f7e4", filter: "url(#lume)"}, g); }
    }
    // v5.40: dezenter Städtename als Wasserzeichen — liegt unter den Zeigern, die einfach darüber laufen
    el("text", {x: c.x, y: c.y - 70, "text-anchor": "middle", "font-size": 15, "font-weight": 600,
      "letter-spacing": 4, fill: "#D9B877", "fill-opacity": .45}, g, c.name.toUpperCase());
    // Zeiger
    c.hH = el("g", {}, g);
    el("path", {d: "M -8 14 L -5 -" + (R * .5) + " L 0 -" + (R * .5 + 12) + " L 5 -" + (R * .5) + " L 8 14 Z",
      fill: "url(#hand)", stroke: "#2b3038", "stroke-width": 1}, c.hH);
    el("path", {d: "M -2.4 -18 L -2 -" + (R * .5 - 4) + " L 2 -" + (R * .5 - 4) + " L 2.4 -18 Z", fill: "#c9f7e4",
      filter: "url(#lume)"}, c.hH);
    c.hM = el("g", {}, g);
    el("path", {d: "M -6 16 L -3.6 -" + (R * .78) + " L 0 -" + (R * .78 + 12) + " L 3.6 -" + (R * .78) + " L 6 16 Z",
      fill: "url(#hand)", stroke: "#2b3038", "stroke-width": 1}, c.hM);
    el("path", {d: "M -1.8 -22 L -1.5 -" + (R * .78 - 4) + " L 1.5 -" + (R * .78 - 4) + " L 1.8 -22 Z", fill: "#c9f7e4",
      filter: "url(#lume)"}, c.hM);
    c.hS = el("g", {}, g);
    el("line", {x1: 0, y1: 34, x2: 0, y2: -(R * .86), stroke: "#FF4B4B", "stroke-width": 2.4, "stroke-linecap": "round"}, c.hS);
    el("circle", {cx: 0, cy: 30, r: 7, fill: "#FF4B4B"}, c.hS);
    el("circle", {cx: 0, cy: -(R * .72), r: 4.2, fill: "#ffd2d2", filter: "url(#lume)"}, c.hS);
    el("circle", {cx: c.x, cy: c.y, r: 10, fill: "url(#cap)", stroke: "#2b3038", "stroke-width": 1}, g);
    el("circle", {cx: c.x, cy: c.y, r: 3.4, fill: "#FF4B4B"}, g);
    // Flaggen-Medaille (12 Uhr, auf dem Rand)
    var my = c.y - R - 6;
    el("circle", {cx: c.x, cy: my, r: 25, fill: "none", stroke: c.col, "stroke-opacity": .8, "stroke-width": 1.6,
      filter: "url(#lume)"}, g);
    el("circle", {cx: c.x, cy: my, r: 23, fill: "#0b0e12"}, g);
    // Clip an einer Gruppe, nicht am <use> selbst (dessen x/y verschieben sonst auch die Clip-Form)
    var gm = el("g", {"clip-path": "url(#md_" + c.id + ")"}, g);
    el("use", {href: "#" + c.fl, x: c.x - 20, y: my - 20, width: 40, height: 40}, gm);
    el("circle", {cx: c.x, cy: my, r: 21.5, fill: "none", stroke: "url(#ring)", "stroke-width": 3}, g);
    // Indexwert-Plakette (6 Uhr, auf dem Rand)
    var py = c.y + R + 6;
    c.pvBox = el("rect", {x: c.x - 64, y: py - 19, width: 128, height: 38, rx: 19, fill: "#0b0e12", stroke: GREY,
      "stroke-width": 1.4}, g);
    c.pvT = el("text", {x: c.x, y: py + 8, "text-anchor": "middle", "font-size": 23, "font-weight": 700, fill: "#9aa3b2",
      "font-family": "JetBrains Mono, ui-monospace, monospace"}, g, "…");
  });
  // Zentrum: v5.44 (Besitzer) mitteleuropäische Zeit (Europe/Berlin, CET/CEST automatisch) statt UTC
  el("circle", {cx: 500, cy: 500, r: 72, fill: "url(#face)", stroke: "url(#ring)", "stroke-width": 3}, sv);
  var cetL = el("text", {x: 500, y: 474, "text-anchor": "middle", "font-size": 13, "letter-spacing": 3, fill: "#8d96a5"},
    sv, "CET");
  var utcT = el("text", {x: 500, y: 508, "text-anchor": "middle", "font-size": 25, "font-weight": 600, fill: "#eef1f5",
    "font-family": "JetBrains Mono, ui-monospace, monospace"}, sv, "--:--:--");
  var utcD = el("text", {x: 500, y: 532, "text-anchor": "middle", "font-size": 12, "letter-spacing": 2, fill: "#8d96a5"}, sv, "");

  // ---------- Info-Karten (gleiche Anordnung wie die Uhren: London | Tokio / New York | Frankfurt)
  var cards = document.getElementById("cards");
  C.forEach(function(c){
    var d = document.createElement("div");
    d.className = "card"; d.style.setProperty("--z", c.col);
    d.innerHTML = '<div class="r1"><svg class="fl" viewBox="0 0 30 20" aria-hidden="true"><use href="#' + c.fl +
      '" width="30" height="20"/></svg><span class="nm">' + c.name + '</span><span class="ex">' + c.ex +
      '</span><span class="tag">½ day</span><span class="pill">—</span></div>' +
      '<div class="r2"><span class="tm">--:--:--</span><span class="tz"></span><span class="cd"></span></div>' +
      '<div class="r3"><span class="ix">' + c.ix[1] + '</span><span class="pv">…</span></div>';
    cards.appendChild(d);
    c.k = {card: d, pill: d.querySelector(".pill"), tag: d.querySelector(".tag"), tm: d.querySelector(".tm"),
      tz: d.querySelector(".tz"), cd: d.querySelector(".cd"), pv: d.querySelector(".pv")};
  });

  // ---------- Session-Zeitleiste in der Ortszeit des Nutzers, mit Überlappungs-Zeilen
  var UTZ = "Europe/Berlin";
  try { UTZ = Intl.DateTimeFormat().resolvedOptions().timeZone || UTZ; } catch (e) {}
  // v5.39 (Besitzer): Balken-Zeitleiste entfernt — nur die Infozeile „Overlaps today“ bleibt
  var tl = document.getElementById("tl");
  var OV = [{a: "FRA", b: "LON", name: "Frankfurt × London"}, {a: "LON", b: "NYC", name: "London × New York"}];
  var info = document.createElement("div"); info.className = "info"; tl.appendChild(info);
  function localMidnight(ms){ var d = new Date(ms); return new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime(); }
  function spansLocal(c, now){
    var p = parts(c.tz, now), mid = localMidnight(now), out = [];
    for (var dd = -1; dd <= 1; dd++) {
      var t = addDays(p.y, p.mo, p.d, dd), g = segs(c, t.y, t.mo, t.d, t.wd);
      g.list.forEach(function(s){
        var a = (wallToUtc(c.tz, t.y, t.mo, t.d, s[0]) - mid) / 60000, b = (wallToUtc(c.tz, t.y, t.mo, t.d, s[1]) - mid) / 60000;
        a = Math.max(0, a); b = Math.min(1440, b);
        if (b > a) out.push([a, b]);
      });
    }
    return out;
  }
  function inter(A, B){ var o = []; A.forEach(function(a){ B.forEach(function(b){
    var x = Math.max(a[0], b[0]), y = Math.min(a[1], b[1]); if (y > x) o.push([x, y]); }); }); return o; }
  var tlKey = "", SP = {};
  function drawTimeline(now, S){
    var dkey = new Date(now).toDateString() + C.map(function(c){ return S[c.id].code; }).join("");
    if (dkey !== tlKey) {
      tlKey = dkey;
      C.forEach(function(c){ SP[c.id] = spansLocal(c, now); });
      var parts_ = [];
      OV.forEach(function(o){
        o.sp = inter(SP[o.a], SP[o.b]);
        if (o.sp.length) parts_.push("<b>" + o.name + "</b> " + o.sp.map(function(s){ return hm(s[0]) + "–" + hm(s[1]); }).join(", "));
      });
      info.innerHTML = parts_.length ? "Overlaps today: " + parts_.join(" · ") :
        "No overlaps today — at least one of the exchanges is closed.";
    }
  }

  // ---------- Statuszeile: aktive Sessions, laufender Overlap, nächste Eröffnung (live, sekundengenau)
  var foot = document.getElementById("foot");
  function drawFoot(now, S){
    var open = C.filter(function(c){ return S[c.id].open; }), html, dot = open.length ? "on" : "";
    var left = function(c){ return fmtCd((S[c.id].until - now) / 1000); };
    var nextOpen = C.filter(function(c){ return !S[c.id].open && S[c.id].until; })
      .sort(function(a, b){ return S[a.id].until - S[b.id].until; })[0];
    // gleiche Eröffnungszeit (z. B. London + Frankfurt 08:00 UTC) → in einer Angabe zusammenfassen
    var same = nextOpen ? C.filter(function(c){ return !S[c.id].open && S[c.id].until &&
      Math.abs(S[c.id].until - S[nextOpen.id].until) < 1000; }) : [];
    var nx = nextOpen ? ' <span class="mut">· next: ' + same.map(function(c){ return c.name; }).join(" & ") + " " +
      (same.length > 1 ? "open in " : S[nextOpen.id].lbl.toLowerCase()) + left(nextOpen) + "</span>" : "";
    if (S.LON.open && S.NYC.open) {
      var end = Math.min(S.LON.until, S.NYC.until);
      html = "<b>London × New York overlap</b> <span class=\"mut\">· most liquid window of the day · ends in " +
        fmtCd((end - now) / 1000) + (S.FRA.open ? " · Frankfurt also open" : "") + "</span>";
      dot = "ov";
    } else if (S.FRA.open && S.LON.open) {
      html = "<b>Frankfurt × London overlap</b> <span class=\"mut\">· European main session</span>" +
        (S.NYC.until && !S.NYC.open ? ' <span class="mut">· New York opens in ' + left(BY.NYC) + "</span>" : nx);
      dot = "ov";
    } else if (open.length) {
      html = "<b>Open now: " + open.map(function(c){ return c.name; }).join(", ") + "</b> <span class=\"mut\">· " +
        open[0].name + " " + S[open[0].id].lbl.toLowerCase() + left(open[0]) + "</span>" + nx;
    } else {
      html = "<b>All four exchanges closed</b>" + (S.TYO.lunch ? ' <span class="mut">· Tokyo lunch break</span>' : "") + nx;
    }
    var hol = C.filter(function(c){ return S[c.id].code === "HOLIDAY"; });
    if (hol.length) html += ' <span class="mut">· holiday: ' + hol.map(function(c){ return c.name + " (" + S[c.id].why + ")"; })
      .join(", ") + "</span>";
    foot.innerHTML = '<span class="dot ' + dot + '"></span><span>' + html + "</span>";
  }

  // ---------- Karten + Ringe
  function drawCards(now, S){
    C.forEach(function(c){
      var s = S[c.id], k = c.k, p = s.p;
      k.tm.textContent = z2(p.h) + ":" + z2(p.m) + ":" + z2(p.s);
      k.tz.textContent = c.abbr || tzName(c.tz, c.loc, now);
      k.cd.textContent = s.until ? s.lbl + fmtCd((s.until - now) / 1000) : (s.why || "");
      k.pill.textContent = s.code;
      k.pill.className = "pill" + (s.open ? " open" : s.lunch ? " lunch" : s.code === "HOLIDAY" ? " hol" : "");
      k.card.title = s.why ? c.name + ": " + s.why : "";
      k.tag.className = "tag" + (s.day.early ? " on" : "");
      var col = s.open ? GREEN : s.lunch ? AMBER : GREY;
      c.ring.setAttribute("stroke", col);
      c.ring.setAttribute("stroke-opacity", s.open ? 1 : s.lunch ? .85 : .35);
      c.ring.setAttribute("filter", s.open || s.lunch ? "url(#glow)" : "");
    });
  }
  // ---------- Indexwerte (von Streamlit, Yahoo Finance) — genau ein Leitindex je Börse
  function drawQuotes(){
    C.forEach(function(c){
      var q = Q[c.ix[0]], ok = q && isFinite(q.chg);
      var txt = ok ? (q.chg > 0 ? "+" : q.chg < 0 ? "−" : "") + Math.abs(q.chg).toFixed(2) + "%" : "n/a";
      var col = !ok ? "#7f8896" : q.chg > 0 ? GREEN : q.chg < 0 ? RED : "#c4cad4";
      c.pvT.textContent = txt; c.pvT.setAttribute("fill", col);
      c.pvBox.setAttribute("stroke", ok ? col : GREY); c.pvBox.setAttribute("stroke-opacity", ok ? .75 : .5);
      c.k.pv.textContent = txt; c.k.pv.style.color = col;
    });
  }

  // ---------- Uhrwerk: Sekundenzeiger springt mechanisch (kurzes Nachfedern), Minuten- und Stundenzeiger gleiten
  function tick(t){
    if (reduce) return t < .12 ? 0 : 1;
    var d = .17;
    if (t >= d + .14) return 1;
    if (t < d) { var p = t / d, c1 = 1.9, c3 = c1 + 1; return 1 + c3 * Math.pow(p - 1, 3) + c1 * Math.pow(p - 1, 2); }
    var q = (t - d) / .14; return 1 + .018 * Math.sin(q * Math.PI * 2) * (1 - q);
  }
  var S = {}, lastSec = -1, lastBr = 0, settled = false;
  var DN = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"], MN = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG",
    "SEP", "OCT", "NOV", "DEC"];
  function rot(g, deg, c){ g.setAttribute("transform", "translate(" + c.x + " " + c.y + ") rotate(" + deg.toFixed(2) + ")"); }
  function frame(){
    var now = Date.now(), sec = Math.floor(now / 1000), ms = now - sec * 1000;
    if (sec !== lastSec) {
      lastSec = sec;
      var t0 = sec * 1000;
      C.forEach(function(c){ S[c.id] = status(c, t0); });
      var b = parts("Europe/Berlin", t0);
      utcT.textContent = z2(b.h) + ":" + z2(b.m) + ":" + z2(b.s);
      utcD.textContent = DN[b.wd] + " " + z2(b.d) + " " + MN[b.mo - 1];
      cetL.textContent = tzName("Europe/Berlin", "en-GB", t0) || "CET";
      C.forEach(function(c){
        var p = S[c.id].p;
        rot(c.hH, (p.h % 12 + p.m / 60 + p.s / 3600) * 30, c);
        rot(c.hM, (p.m + p.s / 60) * 6, c);
      });
      drawCards(t0, S); drawFoot(t0, S); drawTimeline(t0, S);
    }
    if (ms < 420 || reduce) {
      var e = tick(ms / 1000);
      C.forEach(function(c){ rot(c.hS, (S[c.id].p.s - 1 + e) * 6, c); });
      settled = false;
    } else if (!settled) {
      settled = true;
      C.forEach(function(c){ rot(c.hS, S[c.id].p.s * 6, c); });
    }
    if (!reduce && now - lastBr > 80) {             // offene Börsen: Statusring atmet leicht
      lastBr = now;
      var br = .72 + .28 * Math.sin(now / 900);
      C.forEach(function(c){ if (S[c.id] && S[c.id].open) c.ring.setAttribute("stroke-opacity", br.toFixed(3)); });
    }
    requestAnimationFrame(frame);
  }

  // ---------- Streamlit-Anbindung (eigene Komponente: neue Werte ohne Neuladen des iframes)
  function send(t, d){ try { window.parent.postMessage(Object.assign({isStreamlitMessage: true, type: t}, d || {}), "*"); } catch (e) {} }
  var lastH = 0, lastCs = "", fitRaf = 0;
  function snap(){      // Zifferblatt auf gerade ganze Pixel (kein Verschwimmen, keine halben Pixel-Verschiebungen)
    var wr = document.getElementById("wrap");
    var inner = (wr ? wr.clientWidth : 0) - 20;                // Innenbreite zwischen den 10-px-Polstern (ohne Rand)
    if (inner < 40) return;
    var cs = Math.max(260, Math.min(720, Math.floor(inner / 2) * 2));
    var off = Math.max(0, Math.floor((inner - cs) / 2));      // ganzzahliger Abstand links → Schraffur / Rand nie auf halben Pixeln
    var key = cs + ":" + off;
    if (key !== lastCs) {
      lastCs = key;
      var st = document.documentElement.style;
      st.setProperty("--cs", cs + "px"); st.setProperty("--pad", Math.round(cs * 0.023) + "px");
      st.setProperty("--off", off + "px");
    }
    document.documentElement.classList.add("rdy");
  }
  function fitNow(){
    if (fitRaf) { cancelAnimationFrame(fitRaf); fitRaf = 0; }
    snap();
    var w = document.getElementById("wrap");
    if (!w || w.clientWidth < 40) {          // v5.68: noch ohne Breite (iframe versteckt / Höhe 0) → vorläufige Höhe,
      if (!lastH) { lastH = 760; send("streamlit:setFrameHeight", {height: 760}); }   // damit es sichtbar wird
      return;
    }
    var h = Math.ceil(Math.max(w.getBoundingClientRect().height, w.scrollHeight)) + 2;
    if (h < 240) return;                                   // Zwischenzustand beim Umbau nie als Höhe senden
    if (Math.abs(h - lastH) > 1) { lastH = h; send("streamlit:setFrameHeight", {height: h}); }
  }
  // v5.68: Chrome lässt requestAnimationFrame in versteckten / 0-hohen iframes nicht laufen → Zeit-Rückfall
  function fit(){ if (fitRaf) return; fitRaf = requestAnimationFrame(fitNow); setTimeout(function(){ if (fitRaf) fitNow(); }, 150); }
  window.addEventListener("message", function(ev){
    var d = ev.data || {};
    if (d.type !== "streamlit:render") return;
    Q = (d.args || {}).q || {};
    drawQuotes(); fit();
  });
  window.addEventListener("resize", fit);
  if (window.ResizeObserver) new ResizeObserver(fit).observe(document.getElementById("wrap"));
  window.__pulseClockSet = function(q){ Q = q || {}; drawQuotes(); };    // für Tests / Rückfall ohne Komponente
  drawQuotes();
  requestAnimationFrame(frame);
  send("streamlit:componentReady", {apiVersion: 1});
  snap(); fitNow(); setTimeout(fit, 60); setTimeout(fit, 400); setTimeout(fit, 1500); setTimeout(fit, 4000);
  setTimeout(function(){ document.documentElement.classList.add("rdy"); }, 900);   // Rückfall: nie unsichtbar bleiben
  window.addEventListener("orientationchange", function(){ setTimeout(fit, 120); });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(fit);
})();
</script></body></html>"""


# v5.41: Hash des HTML im Komponenten-Namen UND als Cache-Schlüssel — sonst liefert st.cache_resource nach einem
#   Update die alte Komponente und Browser zeigen die alte Uhr (gleiche URL /component/…pulse_clock/index.html).
import hashlib as _hl
_CLOCK_H = _hl.sha1(_CLOCK_HTML.encode("utf-8")).hexdigest()[:10]


@st.cache_resource(show_spinner=False)
def _clock_component(h=None):
    h = h or _CLOCK_H
    try:
        d = os.path.join(tempfile.gettempdir(), "pulse_clock_" + h)
        os.makedirs(d, exist_ok=True)
        fp = os.path.join(d, "index.html")
        if not os.path.isfile(fp):
            with open(fp, "w", encoding="utf-8") as f:
                f.write(_CLOCK_HTML)
        return components.declare_component("pulse_clock_" + h, path=d)
    except Exception:
        return None


def world_clock(quotes, key="world_clock"):
    """v5.36: Weltzeituhr. quotes = {'^FTSE': {'chg': 0.85}, …} (nur echte Werte; fehlende zeigt die Uhr als n/a)."""
    q = {k: {"chg": float(v["chg"])} for k, v in (quotes or {}).items()
         if isinstance(v, dict) and v.get("chg") is not None and np.isfinite(v["chg"])}
    comp = _clock_component(_CLOCK_H)
    if comp is not None:
        try:
            comp(key=key, default=None, q=q)
            return
        except Exception:
            pass
    # Rückfall: statisches iframe (Zeiger laufen trotzdem; neue Indexwerte erst beim nächsten Neuladen)
    html = _CLOCK_HTML.replace("</body>", "<script>window.__pulseClockSet(" + json.dumps(q) + ")</script></body>")
    components.html(html, height=780)



# ======================================================================
# v5.44 — Session & Liquidity Radar (Markets, rechte Spalte neben der ausgeklappten Uhr)
# ======================================================================
#   v5.47 (Besitzer): nur noch Weltuhr (23 Städte in 4 Regionen, Flagge, Live-Zeit, Abstand, Tag / Nacht) — keine
#   Sessions / „Next up“ / heutigen Handelszeiten mehr (die stehen schon in der Uhr). Zeit-Helfer (parts, offMin, tzName,
#   z2) kommen weiter aus _CLOCK_HTML (_SESS_JS).
_SESS_JS = _CLOCK_HTML[_CLOCK_HTML.index("  var C = ["):_CLOCK_HTML.index("  // ---------- Guilloché")]
_RADAR_HTML = r"""<!doctype html><html><head><meta charset="utf-8"><meta name="pulse-radar" content="5">
<style>
body{opacity:0}html.rdy body{opacity:1;transition:opacity .25s ease}
html,body{margin:0;padding:0;background:transparent;overflow:hidden;font-family:Inter,"Source Sans 3",system-ui,sans-serif;
 color:#E6E9EE;-webkit-font-smoothing:antialiased}
.rd{border-radius:16px;padding:14px 14px 12px;background:linear-gradient(180deg,#0d1016,#07090d);
 border:1px solid rgba(217,184,119,.24);box-shadow:inset 0 1px 0 rgba(255,236,190,.06)}
.hd{display:flex;align-items:center;gap:8px;font-size:11px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;
 color:#D9B877;white-space:nowrap}
.hd .dot{width:7px;height:7px;border-radius:50%;background:#D9B877;box-shadow:0 0 8px rgba(217,184,119,.8);flex:none}
.hd .clk{margin-left:auto;font:500 11.5px "JetBrains Mono",ui-monospace,monospace;color:#8d96a5;letter-spacing:0;
 text-transform:none}
.sub{margin-top:4px;font-size:11.5px;color:#7E8796}
.grp{margin:14px 0 2px;font-size:10px;letter-spacing:.12em;text-transform:uppercase;color:#B89A62;
 display:flex;align-items:center;gap:8px}
.grp::after{content:"";flex:1;height:1px;background:linear-gradient(90deg,rgba(217,184,119,.28),transparent)}
.wr{display:flex;align-items:center;gap:10px;height:40px;border-bottom:1px solid rgba(255,255,255,.045)}
.wr:last-child{border-bottom:0}
.wr img{width:22px;height:15px;border-radius:2px;object-fit:cover;box-shadow:0 0 0 1px rgba(255,255,255,.12);flex:none}
.wr .nm{flex:1;min-width:0;display:flex;flex-direction:column;line-height:1.2}
.wr .nm b{font-size:13px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.wr .nm i{font-style:normal;font-size:10.5px;color:#6E7787;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.wr .tt{display:flex;flex-direction:column;align-items:flex-end;line-height:1.2}
.wr .tm{font:600 13px "JetBrains Mono",ui-monospace,monospace;color:#E6E9EE}
.wr .mt{font:500 10.5px "JetBrains Mono",ui-monospace,monospace;color:#6E7787}
.wr .mt .d{color:#D9B877}.wr .mt .n{color:#5E6676}
.ft{margin-top:12px;font-size:10.5px;color:#5E6676;line-height:1.45}
</style></head><body>
<div class="rd">
  <div class="hd"><span class="dot"></span><span>World Clock</span><span class="clk" id="clk"></span></div>
  <div class="sub" id="sub"></div>
  <div id="wc"></div>
  <div class="ft">Live local time in each city · offset to your time · ☀ day / ☾ night there</div>
</div>
<script>
(function(){
  var NS = "http://www.w3.org/2000/svg";
__SESS_JS__
  // v5.47 (Besitzer): nur noch Weltuhr — keine Wiederholung der vier Uhr-Börsen (London, Frankfurt, New York, Tokio)
  var LTZ = (Intl.DateTimeFormat().resolvedOptions().timeZone) || "Europe/Berlin";
  var DN = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
  var G = [
    ["Americas", [["us", "Los Angeles", "United States", "America/Los_Angeles"], ["us", "Chicago", "United States", "America/Chicago"],
      ["mx", "Mexico City", "Mexico", "America/Mexico_City"], ["co", "Bogotá", "Colombia", "America/Bogota"],
      ["ca", "Toronto", "Canada", "America/Toronto"], ["ar", "Buenos Aires", "Argentina", "America/Argentina/Buenos_Aires"],
      ["br", "São Paulo", "Brazil", "America/Sao_Paulo"]]],
    ["Europe", [["ch", "Zurich", "Switzerland", "Europe/Zurich"], ["gr", "Athens", "Greece", "Europe/Athens"],
      ["fi", "Helsinki", "Finland", "Europe/Helsinki"], ["tr", "Istanbul", "Türkiye", "Europe/Istanbul"]]],
    ["Middle East & Africa", [["eg", "Cairo", "Egypt", "Africa/Cairo"], ["za", "Johannesburg", "South Africa", "Africa/Johannesburg"],
      ["sa", "Riyadh", "Saudi Arabia", "Asia/Riyadh"], ["ae", "Dubai", "United Arab Emirates", "Asia/Dubai"]]],
    ["Asia-Pacific", [["in", "Mumbai", "India", "Asia/Kolkata"], ["id", "Jakarta", "Indonesia", "Asia/Jakarta"],
      ["sg", "Singapore", "Singapore", "Asia/Singapore"], ["hk", "Hong Kong", "Hong Kong", "Asia/Hong_Kong"],
      ["cn", "Shanghai", "China", "Asia/Shanghai"], ["kr", "Seoul", "South Korea", "Asia/Seoul"],
      ["au", "Sydney", "Australia", "Australia/Sydney"], ["nz", "Auckland", "New Zealand", "Pacific/Auckland"]]]];
  var $ = function(id){ return document.getElementById(id); };
  function offTxt(m){ if (!m) return "±0h"; var a = Math.abs(m), h = Math.floor(a / 60), r = a % 60;
    return (m > 0 ? "+" : "−") + h + (r ? ":" + z2(r) : "") + "h"; }
  function build(now){
    $("wc").innerHTML = G.map(function(g){
      var L = g[1].slice().sort(function(a, b){ return offMin(a[3], now) - offMin(b[3], now); });
      return '<div class="grp">' + g[0] + '</div>' + L.map(function(c){
        return '<div class="wr"><img src="https://flagcdn.com/w40/' + c[0] + '.png" alt="" loading="lazy" ' +
          'onerror="this.style.visibility=\'hidden\'"><span class="nm"><b>' + c[1] + '</b><i>' + c[2] + '</i></span>' +
          '<span class="tt"><span class="tm" data-tz="' + c[3] + '"></span><span class="mt" data-tz="' + c[3] +
          '"></span></span></div>';
      }).join("");
    }).join("");
    var im = document.querySelectorAll(".wr img");
    for (var i = 0; i < im.length; i++) im[i].addEventListener("load", fit);
  }
  function tick(){
    var now = Math.floor(Date.now() / 1000) * 1000, q = parts(LTZ, now), lo = offMin(LTZ, now);
    if (!$("wc").firstChild) build(now);
    $("clk").textContent = z2(q.h) + ":" + z2(q.m) + ":" + z2(q.s) + " " + (tzName(LTZ, "en-GB", now) || "");
    $("sub").textContent = "Your time · " + DN[q.wd] + " " + z2(q.d) + "." + z2(q.mo) + ".";
    document.querySelectorAll(".wr .tm").forEach(function(e){ var p = parts(e.dataset.tz, now);
      e.textContent = z2(p.h) + ":" + z2(p.m) + ":" + z2(p.s); });
    document.querySelectorAll(".wr .mt").forEach(function(e){ var p = parts(e.dataset.tz, now), day = p.h >= 6 && p.h < 18;
      e.innerHTML = DN[p.wd] + " · " + offTxt(offMin(e.dataset.tz, now) - lo) + ' <span class="' + (day ? "d" : "n") + '">' +
        (day ? "☀" : "☾") + "</span>"; });
    fit();
  }
  function send(t, d){ try { window.parent.postMessage(Object.assign({isStreamlitMessage: true, type: t}, d || {}), "*"); }
    catch (e) {} }
  var lastH = 0;
  function fit(){ var h = Math.ceil(document.body.scrollHeight) + 2;
    if (Math.abs(h - lastH) > 1) { lastH = h; send("streamlit:setFrameHeight", {height: h}); } }
  window.addEventListener("message", function(ev){ var d = ev.data || {}; if (d.type === "streamlit:render") fit(); });
  send("streamlit:componentReady", {apiVersion: 1});
  requestAnimationFrame(function(){ requestAnimationFrame(function(){ document.documentElement.classList.add("rdy"); }); });
  setTimeout(function(){ document.documentElement.classList.add("rdy"); }, 900);
  tick(); setInterval(tick, 1000);
  window.addEventListener("resize", fit);
})();
</script></body></html>""".replace("__SESS_JS__", _SESS_JS)
_RADAR_H = _hl.sha1(_RADAR_HTML.encode("utf-8")).hexdigest()[:10]


@st.cache_resource(show_spinner=False)
def _radar_component(h=None):
    h = h or _RADAR_H
    try:
        d = os.path.join(tempfile.gettempdir(), "pulse_radar_" + h)
        os.makedirs(d, exist_ok=True)
        fp = os.path.join(d, "index.html")
        if not os.path.isfile(fp):
            with open(fp, "w", encoding="utf-8") as f:
                f.write(_RADAR_HTML)
        return components.declare_component("pulse_radar_" + h, path=d)
    except Exception:
        return None


def session_radar(key="session_radar"):
    """v5.44: Session & Liquidity Radar (läuft komplett im Browser, Python schickt nichts)."""
    comp = _radar_component(_RADAR_H)
    if comp is not None:
        try:
            comp(key=key, default=None)
            return
        except Exception:
            pass
    components.html(_RADAR_HTML, height=470)

# ======================================================================
# v5.13 — Long Term: Halbleiter-Chart (Kurs vs. Forward EPS) und Short-Interest-Chart (3 Tabs)
# ======================================================================
#   Eigenständige HTML/SVG-Grafiken (components.html): Hover-Tooltip, Touch, passt sich der Breite an, Tabs bzw.
#   Kurs-Umschalter ohne Neuladen der Seite (Auswahl merkt sich der Browser).
_LT_SEMIS_HTML = """<!doctype html><html><head><meta charset="utf-8"><meta name="pulse-lt" content="semis-1">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@400;600;700&display=swap" rel="stylesheet">
<style>
html,body{margin:0;padding:0;background:transparent;overflow:hidden}
body{color:var(--txt);font-family:"Source Sans 3","Source Sans Pro",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.top{display:flex;align-items:center;gap:10px;flex-wrap:wrap;min-height:30px;margin:0 0 4px}
.leg{display:flex;gap:14px;flex-wrap:wrap;font-size:12.5px;color:var(--soft);align-items:center}
@media (max-width:520px){.leg{gap:9px;font-size:11.5px}.tog button{padding:5px 8px;font-size:11px}}
.leg span{display:inline-flex;align-items:center;gap:6px;white-space:nowrap}
.leg i{display:inline-block;width:18px;height:3px;border-radius:2px}
.leg i.rec{height:10px;width:12px;border-radius:2px}
.tog{margin-left:auto;display:inline-flex;border:1px solid var(--border);border-radius:999px;overflow:hidden}
.tog button{background:transparent;border:0;color:var(--mut);font:600 11.5px/1 inherit;padding:6px 10px;cursor:pointer;
  font-family:inherit;white-space:nowrap}
.tog button.on{background:var(--accbg);color:var(--txt)}
.wrap{position:relative}
svg{display:block;width:100%;overflow:visible;touch-action:pan-y}
.ax{font-size:11px;fill:var(--mut);font-variant-numeric:tabular-nums}
.lab{font-size:11.5px;font-weight:700;font-variant-numeric:tabular-nums}
.ann{font-size:10.5px;fill:var(--soft);font-weight:600}
.tip{position:absolute;pointer-events:none;background:var(--tipbg);border:1px solid var(--border);border-radius:10px;
  padding:7px 10px;font-size:12px;line-height:1.5;box-shadow:0 8px 22px rgba(0,0,0,.35);display:none;white-space:nowrap;
  z-index:5;color:var(--txt)}
.tip b{font-weight:700}.tip .d{color:var(--mut);font-size:11px;margin-bottom:2px}
.tip i{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px;vertical-align:-1px}
.empty{color:var(--mut);font-size:13px;padding:40px 6px;text-align:center}
</style></head><body>
<div class="top"><div class="leg" id="leg"></div><div class="tog" id="tog"></div></div>
<div class="wrap" id="wrap"><svg id="svg"></svg><div class="tip" id="tip"></div></div>
<script>
(function(){
  var D = /*__DATA__*/null;
  var C = D.c, R = document.documentElement.style;
  ["txt","mut","soft","border","grid","zero","accbg","tipbg"].forEach(function(k){ R.setProperty("--" + k, C[k]); });
  var KEY = "pulse:semis_src", mode = D.has_live ? "live" : "ref";
  try { var m0 = localStorage.getItem(KEY); if (m0 === "ref" || (m0 === "live" && D.has_live)) mode = m0; } catch (e) {}
  var DAY = 864e5, svg = document.getElementById("svg"), tip = document.getElementById("tip");
  var NS = "http://www.w3.org/2000/svg";
  function el(n, a, p){
    var e = document.createElementNS(NS, n);
    for (var k in a) e.setAttribute(k, a[k]);
    if (p) p.appendChild(e);
    return e;
  }
  function pct(v, d){
    if (v === null || v === undefined || isNaN(v)) return "—";
    return (v > 0 ? "+" : "") + v.toFixed(d === undefined ? 1 : d) + " %";
  }
  var MON = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
  function fdate(t, daily){
    var d = new Date(t);
    return (daily ? d.getUTCDate() + " " : "") + MON[d.getUTCMonth()] + " " + d.getUTCFullYear();
  }
  function legend(){
    var L = document.getElementById("leg");
    L.innerHTML = '<span><i style="background:' + C.eps + '"></i>Forward EPS</span>' +
      '<span><i style="background:' + C.price + '"></i>Stock price</span>' +
      '<span><i class="rec" style="background:' + C.rec + ';border:1px solid ' + C.recline + '"></i>Recession</span>';
    var T = document.getElementById("tog");
    T.innerHTML = "";
    var nar = document.body.clientWidth < 520;
    [["live", nar ? "Live ^SOX" : "Price: live ^SOX"], ["ref", nar ? "Source chart" : "Price: source chart"]].forEach(function(o){
      if (o[0] === "live" && !D.has_live) return;
      var b = document.createElement("button");
      b.textContent = o[1]; b.className = mode === o[0] ? "on" : ""; b.setAttribute("data-m", o[0]);
      b.onclick = function(){ mode = o[0]; try { localStorage.setItem(KEY, mode); } catch (e) {} legend(); draw(); };
      T.appendChild(b);
    });
    T.style.display = D.has_live ? "" : "none";
  }
  function series(){
    var ref = D.ref, eps = [], pr = [];
    for (var i = 0; i < ref.t.length; i++) {
      eps.push({t: ref.t[i], v: ref.eps[i], clip: !!ref.clip[i]});
      pr.push({t: ref.t[i], v: ref.price[i]});
    }
    if (mode === "live" && D.has_live) {
      pr = [];
      for (var j = 0; j < D.live.t.length; j++) pr.push({t: D.live.t[j], v: D.live.v[j]});
    }
    return {eps: eps, pr: pr, daily: mode === "live" && D.has_live};
  }
  function draw(){
    var S = series(), W = Math.max(280, document.body.clientWidth);
    var topH = document.querySelector(".top").offsetHeight, H = Math.max(220, (D.h || 300) - Math.max(0, topH - 34));
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    svg.setAttribute("viewBox", "0 0 " + W + " " + H); svg.setAttribute("height", H);
    var narrow = W < 520, m = {l: 44, r: narrow ? 58 : 66, t: 12, b: 22};
    var pw = W - m.l - m.r, ph = H - m.t - m.b;
    var t0 = Date.UTC(2005, 0, 1), tl = S.eps[S.eps.length - 1].t;
    S.pr.forEach(function(p){ if (p.t > tl) tl = p.t; });
    var t1 = tl + 40 * DAY;
    var lo = -100, hi = 200;
    S.pr.forEach(function(p){
      if (p.v !== null) { lo = Math.min(lo, Math.floor(p.v / 50) * 50); hi = Math.max(hi, Math.ceil(p.v / 50) * 50); }
    });
    function X(t){ return m.l + (t - t0) / (t1 - t0) * pw; }
    function Y(v){ return m.t + (hi - v) / (hi - lo) * ph; }
    var defs = el("defs", {}, svg), cp = el("clipPath", {id: "pc"}, defs);
    el("rect", {x: m.l, y: m.t, width: pw, height: ph}, cp);
    // Rezessionen
    D.rec.forEach(function(r){
      var a = X(r[0]), b = X(r[1]);
      el("rect", {x: a, y: m.t, width: Math.max(2, b - a), height: ph, fill: C.rec}, svg);
    });
    // Gitter + y-Achse
    for (var v = lo; v <= hi; v += 50) {
      el("line", {x1: m.l, x2: m.l + pw, y1: Y(v), y2: Y(v), stroke: v === 0 ? C.zero : C.grid, "stroke-width": v === 0 ? 1.2 : 1}, svg);
      var tx = el("text", {x: m.l - 6, y: Y(v) + 3.5, "text-anchor": "end", "class": "ax"}, svg);
      tx.textContent = v + "%";
    }
    // x-Achse: Jahre
    var step = W < 420 ? 4 : (narrow ? 4 : 2), y0 = new Date(t0).getUTCFullYear(), y1 = new Date(t1).getUTCFullYear();
    for (var yy = y0 + 1; yy <= y1; yy++) {
      if ((yy - 2006) % step) continue;
      var xx = X(Date.UTC(yy, 0, 1));
      if (xx < m.l + 8 || xx > m.l + pw - 8) continue;
      el("line", {x1: xx, x2: xx, y1: m.t + ph, y2: m.t + ph + 4, stroke: C.grid}, svg);
      var lb = el("text", {x: xx, y: m.t + ph + 16, "text-anchor": "middle", "class": "ax"}, svg);
      lb.textContent = yy;
    }
    var g = el("g", {"clip-path": "url(#pc)"}, svg);
    function path(pts, col, w, op){
      var d = "", pen = false;
      pts.forEach(function(p){
        var v = p.clip ? hi + 80 : p.v;
        if (v === null || v === undefined || isNaN(v)) { pen = false; return; }
        d += (pen ? "L" : "M") + X(p.t).toFixed(1) + " " + Y(v).toFixed(1); pen = true;
      });
      return el("path", {d: d, fill: "none", stroke: col, "stroke-width": w, "stroke-linejoin": "round",
                         "stroke-linecap": "round", opacity: op || 1}, g);
    }
    path(S.pr, C.price, S.daily ? 1.3 : 1.8, 0.95);
    path(S.eps, C.eps, 2.4, 1);
    // 2010-Spitze außerhalb der Skala
    var ci = S.eps.filter(function(p){ return p.clip; });
    if (ci.length) {
      var cx = X(ci[Math.floor(ci.length / 2)].t);
      var at = el("text", {x: cx + 10, y: m.t + 13, "class": "ann"}, svg);
      at.textContent = narrow ? "2010: +" + D.peak + "%" : "2010: up to +" + D.peak + "%";
    }
    // Endpunkte
    function endp(p, col, txt, dy){
      if (!p || p.v === null) return;
      var x = X(p.t), y = Y(p.v);
      el("circle", {cx: x, cy: y, r: 3.6, fill: col, stroke: C.bgdot, "stroke-width": 1.2}, svg);
      var t = el("text", {x: x + 7, y: y + 4 + (dy || 0), "class": "lab", fill: col}, svg);
      t.textContent = txt;
    }
    var le = S.eps[S.eps.length - 1], lp = S.pr[S.pr.length - 1];
    var dy = Math.abs(Y(le.v) - Y(lp.v)) < 14 ? (Y(le.v) < Y(lp.v) ? -6 : 6) : 0;
    endp(le, C.eps, pct(le.v), dy);
    endp(lp, C.price, pct(lp.v), -dy);
    // Hover
    var cross = el("line", {y1: m.t, y2: m.t + ph, stroke: C.mut, "stroke-dasharray": "3 3", opacity: 0}, svg);
    var d1 = el("circle", {r: 3.6, fill: C.eps, opacity: 0}, svg), d2 = el("circle", {r: 3.4, fill: C.price, opacity: 0}, svg);
    var hit = el("rect", {x: m.l, y: m.t, width: pw, height: ph, fill: "transparent"}, svg);
    function near(arr, t, tol){
      var lo_ = 0, hi_ = arr.length - 1;
      while (hi_ - lo_ > 1) { var mid = (lo_ + hi_) >> 1; if (arr[mid].t < t) lo_ = mid; else hi_ = mid; }
      var b = Math.abs(arr[lo_].t - t) <= Math.abs(arr[hi_].t - t) ? arr[lo_] : arr[hi_];
      return Math.abs(b.t - t) <= tol ? b : null;
    }
    function move(cx_){
      var t = t0 + (cx_ - m.l) / pw * (t1 - t0);
      if (t < t0 || t > tl + 20 * DAY) { hide(); return; }
      var pe = near(S.eps, t, 20 * DAY), pp = near(S.pr, t, (S.daily ? 6 : 20) * DAY);
      if (!pe && !pp) { hide(); return; }
      var tt = pp ? pp.t : pe.t, x = X(tt);
      cross.setAttribute("x1", x); cross.setAttribute("x2", x); cross.setAttribute("opacity", 0.7);
      if (pe && !pe.clip && pe.v !== null) {
        d1.setAttribute("cx", X(pe.t)); d1.setAttribute("cy", Y(pe.v)); d1.setAttribute("opacity", 1);
      }
      else d1.setAttribute("opacity", 0);
      if (pp && pp.v !== null) { d2.setAttribute("cx", X(pp.t)); d2.setAttribute("cy", Y(pp.v)); d2.setAttribute("opacity", 1); }
      else d2.setAttribute("opacity", 0);
      var ev = pe ? (pe.clip ? "&gt; +200 % (2010 peak +" + D.peak + " %)" : pct(pe.v)) : "—";
      tip.innerHTML = '<div class="d">' + fdate(tt, S.daily) + '</div>' +
        '<div><i style="background:' + C.eps + '"></i>Forward EPS <b>' + ev + '</b></div>' +
        '<div><i style="background:' + C.price + '"></i>Stock price <b>' + (pp ? pct(pp.v) : "—") + '</b></div>';
      tip.style.display = "block";
      var tw = tip.offsetWidth, left = x + 14;
      if (left + tw > W - 4) left = x - tw - 14;
      tip.style.left = Math.max(2, left) + "px"; tip.style.top = (m.t + 6) + "px";
    }
    function hide(){
      cross.setAttribute("opacity", 0); d1.setAttribute("opacity", 0); d2.setAttribute("opacity", 0);
      tip.style.display = "none";
    }
    function pos(e){
      var r = svg.getBoundingClientRect(), p = e.touches ? e.touches[0] : e;
      return (p.clientX - r.left) * (W / r.width);
    }
    hit.addEventListener("mousemove", function(e){ move(pos(e)); });
    hit.addEventListener("mouseleave", hide);
    hit.addEventListener("touchstart", function(e){ move(pos(e)); }, {passive: true});
    hit.addEventListener("touchmove", function(e){ move(pos(e)); }, {passive: true});
    window.__pulseSemis = {mode: mode, n_eps: S.eps.length, n_price: S.pr.length, W: W, lo: lo, hi: hi};
  }
  legend(); draw();
  var rt = null;
  window.addEventListener("resize", function(){ clearTimeout(rt); rt = setTimeout(function(){ legend(); draw(); }, 80); });
})();
</script></body></html>
"""

_LT_SI_HTML = """<!doctype html><html><head><meta charset="utf-8"><meta name="pulse-lt" content="si-2">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@400;600;700&display=swap" rel="stylesheet">
<style>
html,body{margin:0;padding:0;background:transparent;overflow:hidden}
body{color:var(--txt);font-family:"Source Sans 3","Source Sans Pro",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
  -webkit-tap-highlight-color:transparent}
.tabs{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 8px;align-items:center}
.tabs button{font-family:inherit;font-size:12.5px;font-weight:600;color:var(--soft);background:transparent;cursor:pointer;
  border:1px solid var(--border);border-radius:10px;padding:7px 11px;white-space:nowrap;transition:background .15s,color .15s}
.tabs button:hover{color:var(--txt)}
.tabs button.on{background:var(--accbg);border-color:var(--acc);color:var(--txt)}
.nav{margin-left:auto;display:none;gap:4px;align-items:center}
.nav.show{display:inline-flex}
.tabs .nav button{color:var(--accsoft);padding:7px 10px}
.tabs .nav button:disabled{opacity:.3;cursor:default}
.ttl{font-size:15px;font-weight:700;margin:2px 0 2px;color:var(--txt)}
.leg2{display:flex;gap:12px;align-items:center;flex-wrap:wrap;font-size:11.5px;color:var(--mut);min-height:17px;margin:0 0 4px}
.leg2 span{white-space:nowrap}
.leg2 i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;vertical-align:-1px}
.leg2 .hint{margin-left:auto;color:var(--accsoft)}
.wrap{position:relative}
svg{display:block;width:100%;overflow:visible;touch-action:pan-y}
.ax{font-size:11px;fill:var(--mut);font-variant-numeric:tabular-nums}
.q{font-size:10.5px;fill:var(--mut)}
.mo{font-size:11px;fill:var(--soft)}
.yr{font-size:11.5px;fill:var(--accsoft);font-weight:700}
.yrg{cursor:pointer}
.yrg:hover .yr{fill:var(--txt);text-decoration:underline}
.lab{font-size:12.5px;font-weight:700;fill:var(--acc);font-variant-numeric:tabular-nums}
.tip{position:absolute;pointer-events:none;background:var(--tipbg);border:1px solid var(--border);border-radius:10px;
  padding:7px 10px;font-size:12px;line-height:1.5;box-shadow:0 8px 22px rgba(0,0,0,.35);display:none;white-space:nowrap;
  z-index:5;color:var(--txt)}
.tip b{font-weight:700}.tip .d{color:var(--mut);font-size:11px;margin-bottom:2px}
.tip .e{color:var(--accsoft);font-size:11px;margin-top:3px}
.empty{color:var(--mut);font-size:13px;line-height:1.5;padding:70px 10px;text-align:center}
</style></head><body>
<div class="tabs" id="tabs"></div>
<div class="ttl" id="ttl"></div>
<div class="leg2" id="leg"></div>
<div class="wrap" id="wrap"><svg id="svg"></svg><div class="tip" id="tip"></div></div>
<script>
(function(){
  var D = /*__DATA__*/null;
  var C = D.c, R = document.documentElement.style;
  ["txt","mut","soft","border","grid","acc","accbg","accsoft","tipbg"].forEach(function(k){ R.setProperty("--" + k, C[k]); });
  var TABS = [["si", "Short Interest Chart", " Short Interest Over Time", "Short interest"],
              ["dtc", "Days to Cover Chart", " Days to Cover Over Time", "Days to cover"],
              ["pct", "Short Percent of Float Chart", " Percentage of Float Shorted Over Time", "% of float"]];
  var SHR = D.unit === "shares";
  var KEY = "pulse:si_tab", tab = "si", zoom = null;
  try { var t0_ = localStorage.getItem(KEY); if (t0_ === "si" || t0_ === "dtc" || t0_ === "pct") tab = t0_; } catch (e) {}
  if (D.tab) tab = D.tab;
  var DAY = 864e5, svg = document.getElementById("svg"), tip = document.getElementById("tip"), NS = "http://www.w3.org/2000/svg";
  var MON = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
  var YEARS = [];
  D.rows.forEach(function(r){ var y = new Date(r.t).getUTCFullYear(); if (YEARS.indexOf(y) < 0) YEARS.push(y); });
  YEARS.sort();
  function el(n, a, p){
    var e = document.createElementNS(NS, n);
    for (var k in a) e.setAttribute(k, a[k]);
    if (p) p.appendChild(e);
    return e;
  }
  function money(v, d){ if (v === null || v === undefined) return "—"; var a = Math.abs(v);
    if (a >= 1e12) return "$" + (v / 1e12).toFixed(d === undefined ? 2 : d) + "T";
    if (a >= 1e9) return "$" + (v / 1e9).toFixed(d === undefined ? 2 : d) + "B";
    if (a >= 1e6) return "$" + (v / 1e6).toFixed(d === undefined ? 1 : d) + "M";
    return "$" + Math.round(v).toLocaleString("en-US"); }
  function shares(v){ if (v === null || v === undefined) return "—"; var a = Math.abs(v);
    if (a >= 1e9) return (v / 1e9).toFixed(2) + "B"; if (a >= 1e6) return (v / 1e6).toFixed(2) + "M";
    if (a >= 1e3) return (v / 1e3).toFixed(1) + "K"; return String(Math.round(v)); }
  function fmt(v, k, axis){
    if (v === null || v === undefined) return "—";
    if (k === "si" && SHR) return shares(v);
    if (k === "si") return axis ? money(v, 0) : money(v);
    if (k === "dtc") return v.toFixed(2);
    return v.toFixed(2) + "%";
  }
  function nice(maxv){
    if (!(maxv > 0)) return {top: 1, step: 0.25};
    var raw = maxv / 4, p = Math.pow(10, Math.floor(Math.log10(raw))), f = raw / p;
    var s = f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10;
    var step = s * p;
    return {top: Math.ceil(maxv / step) * step, step: step};
  }
  function fdate(t, long){ var d = new Date(t); return long ? MON[d.getUTCMonth()] + " " + d.getUTCDate() + ", " + d.getUTCFullYear()
                                                         : MON[d.getUTCMonth()] + " " + d.getUTCDate(); }
  function yearOf(t){ return new Date(t).getUTCFullYear(); }
  function isEst(r){ return tab === "pct" ? !!(r.e || r.pe) : !!r.e; }
  function setZoom(y){ zoom = y; tabs(); draw(); }
  function tabs(){
    var T = document.getElementById("tabs"); T.innerHTML = "";
    var nar = document.body.clientWidth < 470;
    TABS.forEach(function(o){
      var b = document.createElement("button"); b.textContent = nar ? o[3] : o[1]; b.className = o[0] === tab ? "on" : "";
      b.setAttribute("data-k", o[0]);
      b.onclick = function(){ tab = o[0]; try { localStorage.setItem(KEY, tab); } catch (e) {} tabs(); draw(); };
      T.appendChild(b);
    });
    var nv = document.createElement("span"); nv.className = "nav" + (zoom ? " show" : "");
    if (zoom) {
      var i = YEARS.indexOf(zoom);
      var pv = document.createElement("button"); pv.textContent = "‹"; pv.title = "Previous year"; pv.disabled = i <= 0;
      pv.onclick = function(){ if (i > 0) setZoom(YEARS[i - 1]); };
      var nx = document.createElement("button"); nx.textContent = "›"; nx.title = "Next year"; nx.disabled = i >= YEARS.length - 1;
      nx.onclick = function(){ if (i < YEARS.length - 1) setZoom(YEARS[i + 1]); };
      var bk = document.createElement("button"); bk.textContent = nar ? "← Years" : "← Back to year overview";
      bk.setAttribute("data-k", "back"); bk.onclick = function(){ setZoom(null); };
      nv.appendChild(bk); nv.appendChild(pv); nv.appendChild(nx);
    }
    T.appendChild(nv);
    var o = TABS.filter(function(x){ return x[0] === tab; })[0];
    document.getElementById("ttl").textContent = D.sym + o[2] + (o[0] === "si" && SHR ? " (shares)" : "") +
      (zoom ? " · " + zoom : "");
  }
  function val(r){ return tab === "si" ? (SHR ? r.sh : r.dollar) : (tab === "dtc" ? r.dtc : r.pct); }
  function legend(pts){
    var L = document.getElementById("leg"), anyE = pts.some(isEst), h = "";
    if (anyE) h += '<span><i style="background:' + C.bar + '"></i>FINRA report</span>' +
                   '<span><i style="background:' + C.bar + ';opacity:.6"></i>≈ estimate (no FINRA history)</span>';
    if (pts.length) h += zoom ? '<span class="hint">' + pts.length + " reports in " + zoom + " · tap a bar</span>"
                              : '<span class="hint">Tap a year to see its 24 reports</span>';
    L.innerHTML = h;
  }
  function draw(){
    var W = Math.max(280, document.body.clientWidth);
    var view = zoom ? D.rows.filter(function(r){ return yearOf(r.t) === zoom; }) : D.rows;
    var pts = view.filter(function(r){ var v = val(r); return v !== null && v !== undefined && !isNaN(v); });
    legend(pts);
    var tabH = document.getElementById("tabs").offsetHeight, H = Math.max(200, (D.h || 290) - Math.max(0, tabH - 40));
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    svg.setAttribute("viewBox", "0 0 " + W + " " + H); svg.setAttribute("height", H);
    tip.style.display = "none";
    window.__pulseSI = {tab: tab, n: pts.length, W: W, zoom: zoom};
    if (!pts.length) {
      var fo = el("foreignObject", {x: 0, y: 0, width: W, height: H}, svg);
      var dv = document.createElement("div"); dv.className = "empty";
      dv.innerHTML = tab === "pct" ? "No share count from the same period yet for " + D.sym +
        " — this view fills in by itself over time (the app remembers the share count every day)."
        : "No short-interest data for " + D.sym + (zoom ? " in " + zoom : "") + ".";
      fo.appendChild(dv); return;
    }
    var narrow = W < 470, m = {l: narrow ? 44 : 52, r: 12, t: 26, b: narrow ? 30 : 46};
    var pw = W - m.l - m.r, ph = H - m.t - m.b;
    var t0, t1, last = D.rows[D.rows.length - 1].t;
    if (zoom) { t0 = Date.UTC(zoom, 0, 1) - 4 * DAY; t1 = Date.UTC(zoom + 1, 0, 1) + 4 * DAY; }
    else { t0 = Math.min(Date.UTC(2021, 0, 1), D.rows[0].t); t1 = last + 18 * DAY; }
    function X(t){ return m.l + (t - t0) / (t1 - t0) * pw; }
    var mx = 0; pts.forEach(function(r){ mx = Math.max(mx, val(r)); });
    var nk = nice(mx * 1.12);
    function Y(v){ return m.t + ph - v / nk.top * ph; }
    for (var v = 0; v <= nk.top + 1e-9; v += nk.step) {
      el("line", {x1: m.l, x2: m.l + pw, y1: Y(v), y2: Y(v), stroke: C.grid, "stroke-width": 1}, svg);
      var tx = el("text", {x: m.l - 7, y: Y(v) + 3.5, "text-anchor": "end", "class": "ax"}, svg);
      tx.textContent = fmt(v, tab, true);
    }
    el("line", {x1: m.l, x2: m.l + pw, y1: Y(0), y2: Y(0), stroke: C.zero, "stroke-width": 1.2}, svg);
    var gap = 1e18; for (var i = 1; i < D.rows.length; i++) gap = Math.min(gap, D.rows[i].t - D.rows[i - 1].t);
    if (!(gap < 1e17) || gap < 8 * DAY) gap = 15 * DAY;
    var bw = Math.max(1.6, Math.min(zoom ? 24 : 14, gap / (t1 - t0) * pw * (zoom ? 0.62 : 0.66)));
    var defs = el("defs", {}, svg);
    function grad(id, col, a, b){
      var lg = el("linearGradient", {id: id, x1: 0, y1: 0, x2: 0, y2: 1}, defs);
      el("stop", {offset: "0%", "stop-color": col, "stop-opacity": a}, lg);
      el("stop", {offset: "100%", "stop-color": col, "stop-opacity": b}, lg);
    }
    grad("gb", C.bar, 0.92, 0.10); grad("gl", C.barhi, 1, 0.35); grad("ge", C.bar, 0.62, 0.10);
    var pat = el("pattern", {id: "ph", width: 5, height: 5, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)"}, defs);
    el("line", {x1: 0, y1: 0, x2: 0, y2: 5, stroke: C.bar, "stroke-width": 1.3, "stroke-opacity": 0.55}, pat);
    var bars = el("g", {}, svg);
    pts.forEach(function(r){
      var x = X(r.t), y = Y(val(r)), isl = r.t === last, est = isEst(r);
      var a = {x: (x - bw / 2).toFixed(2), y: y.toFixed(2), width: bw.toFixed(2), height: Math.max(0.5, Y(0) - y).toFixed(2),
               rx: Math.min(2, bw / 3)};
      a.fill = est ? "url(#ge)" : (isl ? "url(#gl)" : "url(#gb)");
      el("rect", a, bars);
      if (est && bw >= 7) { var a2 = {}; for (var k in a) a2[k] = a[k]; a2.fill = "url(#ph)"; el("rect", a2, bars); }
    });
    var lr = pts[pts.length - 1], lx = X(lr.t), dx = Math.min(lx, m.l + pw - 2);
    if (zoom) {
      // Monate (Jan … Dec) + Quartalslinien Q1–Q4
      var mwid = pw / 12.2;
      for (var mo = 0; mo < 12; mo++) {
        var ms = Date.UTC(zoom, mo, 1), me = Date.UTC(zoom, mo + 1, 1), mxp = (X(ms) + X(me)) / 2;
        var mt = el("text", {x: mxp, y: m.t + ph + 15, "text-anchor": "middle", "class": "mo"}, svg);
        mt.textContent = mwid > 30 ? MON[mo] : MON[mo].charAt(0);
        if (mo > 0) el("line", {x1: X(ms), x2: X(ms), y1: m.t + ph, y2: m.t + ph + 5, stroke: C.zero, "stroke-width": 1}, svg);
      }
      if (!narrow) {
        for (var q = 0; q < 4; q++) {
          var qa = X(Date.UTC(zoom, q * 3, 1)), qb = X(Date.UTC(zoom, q * 3 + 3, 1));
          el("line", {x1: qa + 3, x2: qb - 3, y1: m.t + ph + 24, y2: m.t + ph + 24, stroke: C.acc, "stroke-width": 2,
                      "stroke-linecap": "round", opacity: 0.75}, svg);
          var qt2 = el("text", {x: (qa + qb) / 2, y: m.t + ph + 39, "text-anchor": "middle", "class": "q"}, svg);
          qt2.textContent = "Q" + (q + 1);
        }
      }
    } else {
      // Quartale + Jahre — Jahreszahlen sind anklickbar (Drill-down in die 24 Stichtage des Jahres)
      var ya = new Date(t0).getUTCFullYear(), yb = new Date(t1).getUTCFullYear();
      for (var yy = ya; yy <= yb; yy++) {
        var ys = Math.max(t0, Date.UTC(yy, 0, 1)), ye = Math.min(t1, Date.UTC(yy + 1, 0, 1));
        if (ye - ys < 20 * DAY) continue;
        var xa = X(ys), xb = X(ye);
        if (!narrow) {
          for (var q2 = 0; q2 < 4; q2++) {
            var qs = Date.UTC(yy, q2 * 3, 1), qe = Date.UTC(yy, q2 * 3 + 3, 1);
            if (qs < t0 - DAY || qe > t1 + 40 * DAY) continue;
            var qx = (X(Math.max(qs, t0)) + X(Math.min(qe, t1))) / 2;
            if (qx > dx - 52) continue;
            var qt = el("text", {x: qx, y: m.t + ph + 15, "text-anchor": "middle", "class": "q"}, svg);
            qt.textContent = "Q" + (q2 + 1);
          }
          el("line", {x1: xa + 3, x2: xb - 3, y1: m.t + ph + 24, y2: m.t + ph + 24, stroke: C.acc, "stroke-width": 2,
                      "stroke-linecap": "round", opacity: 0.75}, svg);
        }
        if (xb - xa > 26 && YEARS.indexOf(yy) >= 0) {
          var g = el("g", {"class": "yrg", "data-y": yy, role: "button"}, svg);
          el("rect", {x: xa, y: m.t + ph + (narrow ? 2 : 18), width: xb - xa, height: narrow ? 26 : 28, fill: "transparent"}, g);
          var yt = el("text", {x: (xa + xb) / 2, y: m.t + ph + (narrow ? 19 : 40), "text-anchor": "middle", "class": "yr"}, g);
          yt.textContent = yy;
          (function(y_){ g.addEventListener("click", function(){ setZoom(y_); }); })(yy);
        }
      }
    }
    var ly = Y(val(lr));
    el("circle", {cx: lx, cy: ly, r: 4.6, fill: C.dot, stroke: C.dotring, "stroke-width": 1.6}, svg);
    var lbt = fmt(val(lr), tab, false);
    if (tab === "si" && !SHR) lbt = money(val(lr), val(lr) >= 1e9 ? 0 : 1);
    if (isEst(lr)) lbt = "≈ " + lbt;
    var lb = el("text", {x: dx, y: m.t - 9, "text-anchor": "end", "class": "lab"}, svg);
    lb.textContent = (narrow || zoom) ? lbt + " · " + fdate(lr.t, false) : lbt;
    el("line", {x1: lx, x2: lx, y1: m.t - 4, y2: ly - 6, stroke: C.acc, "stroke-width": 1, "stroke-dasharray": "2 3", opacity: 0.6}, svg);
    if (!narrow && !zoom) {
      var dl = el("text", {x: dx, y: m.t + ph + 15, "text-anchor": "end", "class": "lab"}, svg);
      dl.textContent = fdate(lr.t, false);
    }
    var hl = el("rect", {y: m.t, height: ph, fill: C.acc, opacity: 0}, svg);
    var hit = el("rect", {x: m.l, y: m.t, width: pw, height: ph, fill: "transparent"}, svg);
    function move(cx){
      var t = t0 + (cx - m.l) / pw * (t1 - t0), best = null, bd = 1e18;
      pts.forEach(function(r){ var d = Math.abs(r.t - t); if (d < bd) { bd = d; best = r; } });
      if (!best || bd > 40 * DAY) { hide(); return; }
      var x = X(best.t);
      hl.setAttribute("x", x - Math.max(bw, 6) / 2); hl.setAttribute("width", Math.max(bw, 6)); hl.setAttribute("opacity", 0.12);
      var rows = '<div class="d">' + fdate(best.t, true) + '</div>' +
        '<div>Short interest <b>' + (best.e ? "≈ " : "") + shares(best.sh) + '</b> shares</div>' +
        '<div>Dollar value <b>' + (best.e ? "≈ " : "") + money(best.dollar) + '</b></div>' +
        '<div>Days to cover <b>' + (best.dtc === null ? "—" : (best.e ? "≈ " : "") + best.dtc.toFixed(2)) + '</b></div>' +
        '<div>Of the float <b>' + (best.pct === null ? "—" : ((best.e || best.pe) ? "≈ " : "") + best.pct.toFixed(2) + "%") +
        '</b></div>';
      if (best.e) rows += '<div class="e">≈ estimate — no FINRA report for this date</div>';
      else if (best.pe) rows += '<div class="e">% of float uses the nearest known share count</div>';
      tip.innerHTML = rows; tip.style.display = "block";
      var tw = tip.offsetWidth, left = x + 12;
      if (left + tw > W - 4) left = x - tw - 12;
      tip.style.left = Math.max(2, left) + "px"; tip.style.top = (m.t + 4) + "px";
    }
    function hide(){ hl.setAttribute("opacity", 0); tip.style.display = "none"; }
    function pos(e){
      var r = svg.getBoundingClientRect(), p = e.touches ? e.touches[0] : e;
      return (p.clientX - r.left) * (W / r.width);
    }
    hit.addEventListener("mousemove", function(e){ move(pos(e)); });
    hit.addEventListener("mouseleave", hide);
    hit.addEventListener("touchstart", function(e){ move(pos(e)); }, {passive: true});
    hit.addEventListener("touchmove", function(e){ move(pos(e)); }, {passive: true});
    window.__pulseSI = {tab: tab, n: pts.length, W: W, top: nk.top, label: lbt, zoom: zoom,
                        est: pts.filter(isEst).length};
  }
  tabs(); draw();
  var rt = null;
  window.addEventListener("resize", function(){ clearTimeout(rt); rt = setTimeout(function(){ tabs(); draw(); }, 80); });
})();
</script></body></html>
"""


_LT_VIX_HTML = """<!doctype html><html><head><meta charset="utf-8"><meta name="pulse-lt" content="vix-1">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@400;600;700&display=swap" rel="stylesheet">
<style>
html,body{margin:0;padding:0;background:transparent;overflow:hidden}
body{color:var(--txt);font-family:"Source Sans 3","Source Sans Pro",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
  -webkit-tap-highlight-color:transparent;-webkit-user-select:none;user-select:none}
.mono{font-family:ui-monospace,"SF Mono","IBM Plex Mono",Menlo,Consolas,monospace;font-variant-numeric:tabular-nums}
.hd{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}
.val{font-size:34px;font-weight:700;letter-spacing:-.02em;line-height:1.05}
.pill{font-size:13px;font-weight:700;border-radius:8px;padding:3px 8px}
.chg{font-size:14px;font-weight:700}
.zone{margin-left:auto;font-size:11px;font-weight:700;border-radius:999px;padding:3px 9px;border:1px solid var(--border);
  white-space:nowrap;align-self:center}
.sub{font-size:11.5px;color:var(--mut);margin:3px 0 8px}
.tf{display:flex;align-items:stretch;border-top:1px solid var(--line);border-bottom:1px solid var(--line);margin:0 0 6px;
  overflow-x:auto;scrollbar-width:none}
.tf::-webkit-scrollbar{display:none}
.tf button{flex:1 0 auto;font-family:inherit;font-size:12.5px;font-weight:600;color:var(--soft);background:transparent;border:0;
  border-right:1px solid var(--line);padding:8px 10px 7px;cursor:pointer;position:relative;white-space:nowrap;
  font-variant-numeric:tabular-nums;touch-action:manipulation}
.tf button:last-child{border-right:0}
.tf button:hover{color:var(--txt)}
.tf button.on{color:var(--accsoft)}
.tf button.on::after{content:"";position:absolute;left:22%;right:22%;bottom:0;height:2px;border-radius:2px;background:var(--acc)}
.wrap{position:relative}
svg{display:block;width:100%;overflow:visible;touch-action:pan-y}
.ax{font-size:11px;fill:var(--mut);font-variant-numeric:tabular-nums}
.pcl{font-size:10.5px;fill:var(--mut);font-variant-numeric:tabular-nums}
.tip{position:absolute;pointer-events:none;background:var(--tipbg);border:1px solid var(--border);border-radius:10px;
  padding:6px 9px;font-size:12px;line-height:1.45;box-shadow:0 8px 22px rgba(0,0,0,.35);display:none;white-space:nowrap;z-index:5}
.tip .d{color:var(--mut);font-size:11px}
.stats{display:grid;grid-template-columns:repeat(3,1fr);border-top:1px solid var(--line);margin-top:6px}
.stats div{display:flex;justify-content:space-between;align-items:baseline;gap:8px;padding:6px 10px 5px;font-size:12px;
  color:var(--mut);border-bottom:1px solid var(--line);border-right:1px solid var(--line)}
.stats div:nth-child(3n){border-right:0}
.stats b{color:var(--txt);font-weight:600;font-family:ui-monospace,"SF Mono",Menlo,Consolas,monospace;font-variant-numeric:tabular-nums}
@media (max-width:440px){.stats{grid-template-columns:repeat(2,1fr)}.stats div:nth-child(3n){border-right:1px solid var(--line)}
  .stats div:nth-child(2n){border-right:0}.val{font-size:28px}.tf button{padding:8px 8px 7px;font-size:12px}}
.empty{color:var(--mut);font-size:13px;padding:60px 6px;text-align:center}
</style></head><body>
<div class="hd"><span class="val mono" id="val">—</span><span class="pill mono" id="pill"></span>
  <span class="chg mono" id="chg"></span><span class="zone" id="zone"></span></div>
<div class="sub" id="sub"></div>
<div class="tf" id="tf"></div>
<div class="wrap" id="wrap"><svg id="svg"></svg><div class="tip" id="tip"></div></div>
<div class="stats" id="stats"></div>
<script>
(function(){
  var D = /*__DATA__*/null;
  var C = D.c, R = document.documentElement.style;
  ["txt","mut","soft","border","grid","acc","accbg","accsoft","tipbg"].forEach(function(k){ R.setProperty("--" + k, C[k]); });
  R.setProperty("--line", C.line || C.grid);
  var TF = [["1D", "today"], ["5D", "past 5 days"], ["1M", "past month"], ["6M", "past 6 months"], ["YTD", "since Jan 1"],
            ["1Y", "past year"], ["5Y", "past 5 years"], ["MAX", "all time"]];
  var KEY = "pulse:vix_tf", tf = "1D";
  try { var k0 = localStorage.getItem(KEY); if (TF.some(function(x){ return x[0] === k0; })) tf = k0; } catch (e) {}
  var DAY = 864e5, NS = "http://www.w3.org/2000/svg", svg = document.getElementById("svg"), tip = document.getElementById("tip");
  var MON = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
  var L = D.last || {};
  function el(n, a, p){
    var e = document.createElementNS(NS, n);
    for (var k in a) e.setAttribute(k, a[k]);
    if (p) p.appendChild(e);
    return e;
  }
  function f2(v){ return (v === null || v === undefined || isNaN(v)) ? "—" : Number(v).toFixed(2); }
  function sg(v, d){ return (v >= 0 ? "+" : "−") + Math.abs(v).toFixed(d === undefined ? 2 : d); }
  function hm(t){ var d = new Date(t); return ("0" + d.getUTCHours()).slice(-2) + ":" + ("0" + d.getUTCMinutes()).slice(-2); }
  function md_(t){ var d = new Date(t); return MON[d.getUTCMonth()] + " " + d.getUTCDate(); }
  function mdy(t){ var d = new Date(t); return MON[d.getUTCMonth()] + " " + d.getUTCDate() + ", " + d.getUTCFullYear(); }
  function zip(o){ var out = []; if (!o || !o.t) return out;
    for (var i = 0; i < o.t.length; i++) if (o.v[i] !== null && o.v[i] !== undefined) out.push({t: o.t[i], v: o.v[i]}); return out; }
  var INTRA = zip(D.intra), HOUR = zip(D.hour), DAILY = zip(D.daily), WEEK = zip(D.weekly);
  function dayKey(t){ return Math.floor(t / DAY); }
  function series(k){
    var lastT = DAILY.length ? DAILY[DAILY.length - 1].t : 0, s;
    if (k === "1D") { if (!INTRA.length) return {pts: [], intra: true};
      var dk = dayKey(INTRA[INTRA.length - 1].t); return {pts: INTRA.filter(function(p){ return dayKey(p.t) === dk; }), intra: true}; }
    if (k === "5D") return {pts: INTRA.length ? INTRA : DAILY.slice(-5), intra: !!INTRA.length};
    if (k === "1M") return {pts: HOUR.length ? HOUR : DAILY.filter(function(p){ return p.t >= lastT - 31 * DAY; }), intra: !!HOUR.length};
    if (k === "6M") s = lastT - 183 * DAY;
    else if (k === "YTD") s = Date.UTC(new Date(lastT).getUTCFullYear(), 0, 1);
    else if (k === "1Y") s = lastT - 365 * DAY;
    else if (k === "5Y") s = lastT - 5 * 365.25 * DAY;
    if (k === "MAX") { var w = WEEK.slice(); if (DAILY.length && (!w.length || DAILY[DAILY.length - 1].t > w[w.length - 1].t))
      w.push(DAILY[DAILY.length - 1]); return {pts: w, intra: false}; }
    return {pts: DAILY.filter(function(p){ return p.t >= s; }), intra: false};
  }
  function nice(lo, hi, n){
    var span = Math.max(hi - lo, 0.5), raw = span / n, p = Math.pow(10, Math.floor(Math.log10(raw))), f = raw / p;
    var st = (f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10) * p;
    return {lo: Math.floor(lo / st) * st, hi: Math.ceil(hi / st) * st, st: st};
  }
  function zone(v){ if (!(v > 0)) return ["", C.mut];
    if (v < 15) return ["Calm · below 15", C.up]; if (v < 20) return ["Normal · 15–20", C.soft];
    if (v < 30) return ["Elevated · 20–30", C.warn]; return ["High fear · 30+", C.down]; }
  function buttons(){
    var T = document.getElementById("tf"); T.innerHTML = "";
    TF.forEach(function(o){ var b = document.createElement("button"); b.type = "button"; b.textContent = o[0] === "MAX" ? "Max" : o[0];
      b.className = o[0] === tf ? "on" : ""; b.setAttribute("data-k", o[0]);
      b.onclick = function(){ tf = o[0]; try { localStorage.setItem(KEY, tf); } catch (e) {} buttons(); draw(); }; T.appendChild(b); });
  }
  function header(pts){
    var lastV = L.v, base, lbl = TF.filter(function(x){ return x[0] === tf; })[0][1];
    if (tf === "1D") base = L.prev; else base = pts.length ? pts[0].v : null;
    if ((tf !== "1D") && pts.length) lastV = pts[pts.length - 1].v;
    document.getElementById("val").textContent = f2(L.v);
    var pill = document.getElementById("pill"), ch = document.getElementById("chg");
    if (base && lastV) {
      var dv = lastV - base, dp = dv / base * 100, col = dv < 0 ? C.down : C.price;
      pill.textContent = (dv < 0 ? "▼ " : "▲ ") + Math.abs(dp).toFixed(2) + "%";
      pill.style.color = col; pill.style.background = dv < 0 ? "rgba(248,113,113,.13)" : "rgba(77,163,255,.13)";
      ch.textContent = sg(dv) + " " + lbl; ch.style.color = col;
      return col;
    }
    pill.textContent = ""; ch.textContent = ""; return C.price;
  }
  function stats(){
    var S = [["Open", L.open], ["High", L.high], ["Low", L.low], ["Prev. close", L.prev], ["52-wk high", L.wk_hi], ["52-wk low", L.wk_lo]];
    document.getElementById("stats").innerHTML = S.map(function(s){
      return "<div><span>" + s[0] + "</span><b>" + f2(s[1]) + "</b></div>"; }).join("");
    var z = zone(L.v), Z = document.getElementById("zone"); Z.textContent = z[0]; Z.style.color = z[1];
    Z.style.display = z[0] ? "" : "none";
    var sub = L.t ? (L.intra ? mdy(L.t) + ", " + hm(L.t) + " CT" : "Close " + mdy(L.t)) : "";
    document.getElementById("sub").textContent = sub + (D.src === "mock" ? " · sample data (no connection)" : " · CBOE via Yahoo");
  }
  function ticks(pts, intra, k, pw){
    var out = [], prev = null, maxN = Math.max(3, Math.floor(pw / 70));
    function key(t){ var d = new Date(t);
      if (k === "1D") return d.getUTCHours();
      if (k === "5D") return dayKey(t);
      if (k === "1M") return Math.floor((Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate()) - Date.UTC(1970, 0, 5)) /
                                        (7 * DAY));
      if (k === "5Y" || k === "MAX") return d.getUTCFullYear();
      return d.getUTCFullYear() * 12 + d.getUTCMonth(); }
    function txt(t){ var d = new Date(t);
      if (k === "1D") return hm(Date.UTC(1970, 0, 1, d.getUTCHours()));
      if (k === "5D" || k === "1M") return md_(t);
      if (k === "5Y" || k === "MAX") return String(d.getUTCFullYear());
      return d.getUTCMonth() === 0 ? String(d.getUTCFullYear()) : MON[d.getUTCMonth()]; }
    for (var i = 0; i < pts.length; i++) {
      var kk = key(pts[i].t);
      if (i > 0 && kk !== prev) out.push({i: i, s: txt(pts[i].t)});
      prev = kk;
    }
    var step = Math.max(1, Math.ceil(out.length / maxN));
    return out.filter(function(_, j){ return j % step === 0; });
  }
  function draw(){
    var W = Math.max(260, document.body.clientWidth), H = D.h || 220;
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    svg.setAttribute("viewBox", "0 0 " + W + " " + H); svg.setAttribute("height", H); tip.style.display = "none";
    var S = series(tf), pts = S.pts, col = header(pts);
    window.__pulseVIX = {tf: tf, n: pts.length, W: W};
    if (pts.length < 2) {
      var fo = el("foreignObject", {x: 0, y: 0, width: W, height: H}, svg), dv = document.createElement("div");
      dv.className = "empty";
      dv.textContent = tf === "1D" ? "No intraday VIX data right now — try 5D or 1M." : "No VIX data for this range.";
      fo.appendChild(dv); return;
    }
    var narrow = W < 440, m = {l: narrow ? 34 : 40, r: tf === "1D" ? (narrow ? 62 : 74) : 10, t: 10, b: 24};
    var pw = W - m.l - m.r, ph = H - m.t - m.b, lo = 1e9, hi = -1e9;
    pts.forEach(function(p){ lo = Math.min(lo, p.v); hi = Math.max(hi, p.v); });
    if (tf === "1D" && L.prev) { lo = Math.min(lo, L.prev); hi = Math.max(hi, L.prev); }
    var pad = (hi - lo) * 0.08 || 0.5, nk = nice(lo - pad, hi + pad, 4);
    function X(i){ return m.l + i / (pts.length - 1) * pw; }
    function Y(v){ return m.t + ph - (v - nk.lo) / (nk.hi - nk.lo) * ph; }
    for (var v = nk.lo; v <= nk.hi + 1e-9; v += nk.st) {
      el("line", {x1: m.l, x2: m.l + pw, y1: Y(v), y2: Y(v), stroke: C.grid, "stroke-width": 1}, svg);
      var tx = el("text", {x: m.l - 6, y: Y(v) + 3.5, "text-anchor": "end", "class": "ax"}, svg);
      tx.textContent = nk.st < 1 ? v.toFixed(1) : Math.round(v);
    }
    ticks(pts, S.intra, tf, pw).forEach(function(tk){
      var x = X(tk.i);
      el("line", {x1: x, x2: x, y1: m.t + ph, y2: m.t + ph + 4, stroke: C.zero, "stroke-width": 1}, svg);
      var tt = el("text", {x: x, y: m.t + ph + 16, "text-anchor": "middle", "class": "ax"}, svg); tt.textContent = tk.s;
    });
    var defs = el("defs", {}, svg), lg = el("linearGradient", {id: "va", x1: 0, y1: 0, x2: 0, y2: 1}, defs);
    el("stop", {offset: "0%", "stop-color": col, "stop-opacity": 0.22}, lg);
    el("stop", {offset: "100%", "stop-color": col, "stop-opacity": 0}, lg);
    var d = "", area = "";
    pts.forEach(function(p, i){ d += (i ? "L" : "M") + X(i).toFixed(1) + " " + Y(p.v).toFixed(1); });
    area = d + "L" + X(pts.length - 1).toFixed(1) + " " + (m.t + ph) + "L" + m.l + " " + (m.t + ph) + "Z";
    el("path", {d: area, fill: "url(#va)"}, svg);
    if (tf === "1D" && L.prev) {
      var py = Y(L.prev);
      el("line", {x1: m.l, x2: m.l + pw, y1: py, y2: py, stroke: C.mut, "stroke-width": 1, "stroke-dasharray": "2 4"}, svg);
      var p1 = el("text", {x: m.l + pw + 6, y: py - 4, "class": "pcl"}, svg); p1.textContent = "Prev. close";
      var p2 = el("text", {x: m.l + pw + 6, y: py + 9, "class": "pcl"}, svg); p2.textContent = f2(L.prev);
    }
    el("path", {d: d, fill: "none", stroke: col, "stroke-width": 1.7, "stroke-linejoin": "round", "stroke-linecap": "round"}, svg);
    var lp = pts[pts.length - 1];
    el("circle", {cx: X(pts.length - 1), cy: Y(lp.v), r: 3.6, fill: col, stroke: C.tipbg, "stroke-width": 1.4}, svg);
    var vl = el("line", {y1: m.t, y2: m.t + ph, stroke: C.soft, "stroke-width": 1, opacity: 0}, svg);
    var dot = el("circle", {r: 4, fill: col, stroke: C.tipbg, "stroke-width": 1.5, opacity: 0}, svg);
    var hit = el("rect", {x: m.l, y: m.t, width: pw, height: ph, fill: "transparent"}, svg);
    function move(cx){
      var i = Math.round((cx - m.l) / pw * (pts.length - 1)); i = Math.max(0, Math.min(pts.length - 1, i));
      var p = pts[i], x = X(i), y = Y(p.v);
      vl.setAttribute("x1", x); vl.setAttribute("x2", x); vl.setAttribute("opacity", 0.5);
      dot.setAttribute("cx", x); dot.setAttribute("cy", y); dot.setAttribute("opacity", 1);
      tip.innerHTML = '<div class="d">' + (S.intra ? mdy(p.t) + ", " + hm(p.t) + " CT" : mdy(p.t)) + "</div>" +
        '<b class="mono">' + f2(p.v) + "</b>";
      tip.style.display = "block";
      var tw = tip.offsetWidth, left = x + 10; if (left + tw > W - 2) left = x - tw - 10;
      tip.style.left = Math.max(0, left) + "px"; tip.style.top = Math.max(0, y - 46) + "px";
    }
    function hide(){ vl.setAttribute("opacity", 0); dot.setAttribute("opacity", 0); tip.style.display = "none"; }
    function pos(e){ var r = svg.getBoundingClientRect(), p = e.touches ? e.touches[0] : e; return (p.clientX - r.left) * (W / r.width); }
    hit.addEventListener("mousemove", function(e){ move(pos(e)); });
    hit.addEventListener("mouseleave", hide);
    hit.addEventListener("touchstart", function(e){ move(pos(e)); }, {passive: true});
    hit.addEventListener("touchmove", function(e){ move(pos(e)); }, {passive: true});
    hit.addEventListener("touchend", function(){ setTimeout(hide, 1600); }, {passive: true});
  }
  buttons(); stats(); draw();
  var rt = null;
  window.addEventListener("resize", function(){ clearTimeout(rt); rt = setTimeout(draw, 80); });
})();
</script></body></html>
"""


# v6.0 (Besitzer): Schrift der Oberfläche (Archivo, Ziffern gleich breit) auch in den eingebetteten Charts — einmal hier statt
#   in jeder Vorlage; lädt sie nicht, gilt die bisherige Schrift
_UI_FACE = ("<style>@font-face{font-family:'Archivo Variable';font-style:normal;font-display:swap;font-weight:100 900;"
            "font-stretch:62% 125%;src:url(https://cdn.jsdelivr.net/npm/@fontsource-variable/archivo@5.3.1/files/"
            "archivo-latin-standard-normal.woff2) format('woff2')}</style>")
_UI_FONTED = {}


def _ui_font(tpl):
    k = hash(tpl)
    if k not in _UI_FONTED:
        h = tpl.replace("<style>", _UI_FACE + "\n<style>", 1)
        h = h.replace('"Source Sans 3","Source Sans Pro"', '"Archivo Variable","Source Sans 3","Source Sans Pro"')
        h = h.replace("ui-monospace,", '"Archivo Variable",ui-monospace,')
        _UI_FONTED[k] = h
    return _UI_FONTED[k]


def _lt_fill(tpl, data):
    js = json.dumps(data, separators=(",", ":"), default=str).replace("</", "<\\/")
    return _ui_font(tpl).replace("/*__DATA__*/null", js, 1)


def semis_html(data):
    """Halbleiter-Grafik. data: {c (Farben), ref{t, eps, price, clip}, live{t, v}, has_live, rec[[t0, t1]], peak, h}"""
    return _lt_fill(_LT_SEMIS_HTML, data)


def si_html(data):
    """Short-Interest-Grafik mit 3 Tabs. data: {c, sym, rows[{t, sh, dollar, dtc, pct, e?, pe?}], unit, h, tab?}
    v5.16: Jahreszahlen anklickbar (Drill-down in die 24 Stichtage), geschätzte Termine (e / pe) heller markiert."""
    return _lt_fill(_LT_SI_HTML, data)


def _ms_lt(ts):
    """Zeitpunkt → Millisekunden (Uhrzeit ohne Zeitzone gilt als UTC — so zeigt die Grafik die Börsenzeit)."""
    t_ = pd.Timestamp(ts)
    if t_.tzinfo is not None:
        t_ = t_.tz_localize(None)
    return int(t_.value // 1_000_000)


def _lt_ser(s):
    s = pd.Series(s).astype(float).dropna()
    return {"t": [_ms_lt(i) for i in s.index], "v": [round(float(x), 2) for x in s.values]}


def vix_data(v, colors, h=220):
    """v5.16: VIX-Bündel (md.get_vix) → Daten für die VIX-Grafik.
    last = aktueller Wert, Vortagesschluss, Eröffnung / Hoch / Tief der Sitzung, 52-Wochen-Spanne · Reihen: 5-Minuten
    (5 Tage), Stunden (1 Monat), Tage (5 Jahre), Wochen (ganze Historie, für „Max“)."""
    daily = v.get("daily")
    intra, hour = v.get("intra"), v.get("hour")
    out = {"c": colors, "h": int(h), "src": v.get("src"), "last": {}, "intra": {"t": [], "v": []},
           "hour": {"t": [], "v": []}, "daily": {"t": [], "v": []}, "weekly": {"t": [], "v": []}}
    if daily is None or not len(daily):
        return out
    dc = daily["Close"].astype(float).dropna()
    di = pd.DatetimeIndex(dc.index)
    dc.index = di.tz_localize(None) if di.tz is not None else di
    end = dc.index[-1]
    out["daily"] = _lt_ser(dc[dc.index >= end - pd.Timedelta(days=int(5 * 365.25) + 10)])
    out["weekly"] = _lt_ser(dc.resample("W-FRI").last().dropna())
    if intra is not None and len(intra):
        out["intra"] = _lt_ser(intra["Close"])
    if hour is not None and len(hour):
        out["hour"] = _lt_ser(hour["Close"])
    has_i = intra is not None and len(intra) > 0
    sess = pd.Timestamp(intra.index[-1]).normalize() if has_i else end.normalize()
    if has_i and sess < end.normalize():
        sess, has_i = end.normalize(), False             # Tageskerze ist neuer als die Minutenkerzen
    before = dc[dc.index.normalize() < sess]
    prev = float(before.iloc[-1]) if len(before) else None
    row = daily[pd.DatetimeIndex(daily.index).normalize() == sess] if len(daily) else daily
    if has_i:
        bars = intra[pd.DatetimeIndex(intra.index).normalize() == sess]
        last_v, last_t = float(bars["Close"].iloc[-1]), bars.index[-1]
    else:
        bars, last_v, last_t = None, float(dc.iloc[-1]), dc.index[-1]
    if len(row):
        o, hi, lo = float(row["Open"].iloc[-1]), float(row["High"].iloc[-1]), float(row["Low"].iloc[-1])
    elif bars is not None and len(bars):
        o, hi, lo = float(bars["Open"].iloc[0]), float(bars["High"].max()), float(bars["Low"].min())
    else:
        o = hi = lo = None
    if hi is not None:
        hi, lo = max(hi, last_v), min(lo, last_v)
    yr = daily.tail(252)
    out["last"] = {"v": round(last_v, 2), "t": _ms_lt(last_t), "intra": bool(has_i), "prev": prev,
                   "open": o, "high": hi, "low": lo,
                   "wk_hi": float(max(yr["High"].max(), last_v)), "wk_lo": float(min(yr["Low"].min(), last_v))}
    return out


def vix_html(data):
    """VIX-Grafik: Wert + Veränderung, Zeitrahmen 1D … Max (Wechsel ohne Neuladen), Linie mit Fläche, Kennzahlen."""
    return _lt_fill(_LT_VIX_HTML, data)


# v5.21 — Macro & Economic Data (Markets, Global Macro haritasının hemen altı; v5.24: 3 konu): konu düğmeleri (Pill) → alt grafik
# düğmeleri → zaman aralığı (1Y · 5Y · 10Y · All). Açılır liste yok; seçim tarayıcıda, sayfa yenilenmez (localStorage).
# Veri: econ.get_econ() (FRED · OECD · IMF · ECB · Dünya Bankası + Global Macro anlık görüntüsü).
_ECON_HTML = r"""<!doctype html><html><head><meta charset="utf-8"><meta name="pulse-econ" content="5.35">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@400;600;700;800&display=swap" rel="stylesheet">
<style>
/* Pulse v5.21 — Macro & Economic Data (Markets, Global Macro haritasının altı). Konu → alt grafik → zaman aralığı
   tamamen düğmelerle (açılır liste yok, klavye açılmaz). Grafikler SVG / HTML: zaman serisi (çubuk + çizgi, iki
   eksen), ülke çubukları (x ekseninde bayraklar), ısı haritası. Veri yoksa 'n/a' — değer uydurulmaz. */
:root{--txt:#ECEEF1;--soft:#C4CAD4;--mut:#8D96A5;--dim:#5B6270;--line:#1C1F25;--border:#22262D;--grid:#1A1D23;
 --zero:#3A404A;--tipbg:#111317;--na:#22262D;--p0:#2A2A2E;--p0t:#E4E4E8;--p0h:#38383E;--p1:#FFFFFF;--p1t:#000000;
 --sp:#2A2A2E;--spt:#A7ADB8;--spon:#FFFFFF;--hov:rgba(255,255,255,.05);
 --font:"Source Sans 3","Source Sans Pro",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
 --mono:ui-monospace,"SF Mono","IBM Plex Mono",Menlo,Consolas,monospace}
:root.light{--na:#E6E8EC;--p0:#ECEEF1;--p0t:#2E3440;--p0h:#E1E4EA;--p1:#14171C;--p1t:#FFFFFF;--sp:#DADDE3;
 --spt:#5F6878;--spon:#14171C;--hov:rgba(15,23,42,.05)}
*{box-sizing:border-box}
html,body{margin:0;padding:0;background:transparent;overflow:hidden;height:100%}
body{color:var(--txt);font-family:var(--font);font-size:13px;-webkit-font-smoothing:antialiased;
 -webkit-tap-highlight-color:transparent;-webkit-user-select:none;user-select:none}
button{font-family:inherit;color:inherit;touch-action:manipulation}
#app{height:100vh;display:flex;flex-direction:column;padding:12px 1px 2px 1px;border-top:1px solid var(--line)}
.hd{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;margin:0 0 10px 0}
.hd h3{margin:0;font-size:16px;font-weight:800;letter-spacing:-.01em}
.hd .hs{color:var(--mut);font-size:12px}
.hd .st{margin-left:auto;color:var(--mut);font-size:11px;display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.st i{display:inline-block;width:6px;height:6px;border-radius:50%;margin-right:4px;vertical-align:1px}
.st em{font-style:normal;color:#F7525F;margin-left:3px}.st em.ld{color:#F5B544}
.pills{display:flex;flex-wrap:wrap;gap:6px}
.pill{border:0;border-radius:999px;background:var(--p0);color:var(--p0t);font-size:12.5px;font-weight:700;
 padding:7px 13px;line-height:1.1;cursor:pointer;white-space:nowrap;transition:background .12s ease,color .12s ease}
.pill:hover{background:var(--p0h)}
.pill.on{background:var(--p1);color:var(--p1t)}
.subs{display:flex;flex-wrap:wrap;gap:6px;margin:9px 0 10px 0;padding-top:9px;border-top:1px dashed var(--line)}
.sp{border:1px solid var(--sp);border-radius:999px;background:transparent;color:var(--spt);font-size:11.5px;
 font-weight:700;padding:4px 10px 4px 8px;line-height:1.15;cursor:pointer;white-space:nowrap;display:inline-flex;
 align-items:center;gap:6px}
.sp i{width:7px;height:7px;border-radius:2px;flex:none}
.sp:hover{color:var(--txt);border-color:var(--zero)}
.sp.on{border-color:var(--spon);color:var(--txt);background:var(--hov)}
.card{flex:1 1 auto;min-height:0;display:flex;flex-direction:column;border:1px solid var(--border);border-radius:12px;
 padding:11px 12px 8px 12px;background:color-mix(in srgb,var(--tipbg) 55%,transparent)}
.ch{display:flex;gap:12px;align-items:flex-start;flex-wrap:wrap}
.cht{flex:1 1 260px;min-width:0}
.cht .t{font-size:15px;font-weight:800;letter-spacing:-.01em;line-height:1.2}
.cht .s{font-size:12px;color:var(--mut);margin-top:2px;line-height:1.35}
.kp{display:flex;gap:6px 14px;flex-wrap:wrap;justify-content:flex-end;flex:0 1 auto;max-width:100%}
.k{display:flex;flex-direction:column;gap:1px;min-width:0}
.k .kn{display:flex;align-items:center;gap:5px;font-size:11px;font-weight:700;color:var(--mut);white-space:nowrap}
.k .kn b{width:10px;height:10px;border-radius:2px;flex:none;display:inline-block}
.k .kn b.ln{height:3px;border-radius:2px}
.k .kv{font-family:var(--mono);font-variant-numeric:tabular-nums;font-size:15px;font-weight:700;white-space:nowrap}
.k .kv small{font-family:var(--font);font-size:10.5px;font-weight:600;color:var(--mut);margin-left:5px}
.k .kv .up{color:#22AB94}.k .kv .dn{color:#F7525F}
/* v5.35 (Owner): Luft zwischen Prozentwert und Trend-Dreieck */
.k .kv .up,.k .kv .dn{display:inline-block;margin-left:5px}
.k .kv .tg{font-family:var(--font);font-size:10px;font-weight:800;letter-spacing:.04em;text-transform:uppercase;
 margin-left:6px;padding:1px 6px;border-radius:4px;vertical-align:2px}
.hm .rh{display:flex;align-items:center;gap:7px;padding-left:2px;font-size:12px;font-weight:600;color:var(--txt);
 white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
.hm .rh .fl,.hm .rh .fle{width:18px;height:18px;border-radius:50%;flex:none;object-fit:cover}
.hm .qh{display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:700;color:var(--soft);
 white-space:nowrap;border-bottom:1px solid var(--grid)}
.hm.tv .c{border-radius:0;font-weight:600}
.k .kv .fle{display:inline-flex;vertical-align:-2px;margin-right:5px;width:14px;height:14px;font-size:12px}
.plot{position:relative;flex:1 1 auto;min-height:150px;margin-top:8px;overflow:hidden}
svg{display:block;position:absolute;left:0;top:0;overflow:visible;touch-action:pan-y}
.ax{font-size:10.5px;fill:var(--mut);font-variant-numeric:tabular-nums;font-family:var(--font)}
.vl{font-size:10px;font-weight:700;fill:var(--soft);font-variant-numeric:tabular-nums;font-family:var(--font)}
.xf{position:absolute;left:0;right:0;bottom:0;height:34px}
.xf .f{position:absolute;bottom:0;transform:translateX(-50%);display:flex;flex-direction:column;align-items:center;gap:2px}
.xf .f span{font-size:9.5px;font-weight:700;color:var(--mut);line-height:1}
.fl{width:16px;height:16px;border-radius:50%;object-fit:cover;display:block;box-shadow:0 0 0 1px rgba(255,255,255,.12);
 background:var(--na)}
:root.light .fl{box-shadow:0 0 0 1px rgba(20,23,28,.14)}
.fle{width:16px;height:16px;display:flex;align-items:center;justify-content:center;font-size:13px;line-height:1;
 font-family:"Apple Color Emoji","Segoe UI Emoji","Noto Color Emoji",sans-serif}
.hm{position:absolute;inset:0;display:grid}
.hm .c{border-radius:3px;display:flex;align-items:center;justify-content:center;font-family:var(--mono);
 font-variant-numeric:tabular-nums;font-weight:700;overflow:hidden;cursor:default}
.hm .c.sel{outline:2px solid var(--txt);outline-offset:-1px}
.hm .rl{display:flex;align-items:center;justify-content:flex-end;padding-right:7px;font-size:10.5px;color:var(--mut);
 font-variant-numeric:tabular-nums;white-space:nowrap}
.hm .cl{display:flex;flex-direction:column;align-items:center;justify-content:flex-start;gap:3px;padding-top:6px}
.hm .cl span{font-size:10px;font-weight:700;color:var(--soft);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;
 max-width:100%}
.tip{position:absolute;pointer-events:none;background:var(--tipbg);border:1px solid var(--border);border-radius:10px;
 padding:7px 10px;font-size:12px;line-height:1.45;box-shadow:0 10px 26px rgba(0,0,0,.4);display:none;z-index:5;
 white-space:nowrap}
.tip .d{color:var(--mut);font-size:11px;font-weight:700;margin-bottom:2px;display:flex;align-items:center;gap:6px}
.tip .r{display:flex;align-items:center;gap:7px}
.tip .r b{width:9px;height:9px;border-radius:2px;flex:none;display:inline-block}
.tip .r .n{color:var(--soft);flex:1}
.tip .r .v{font-family:var(--mono);font-weight:700;margin-left:10px}
.tip .p{color:var(--mut);font-size:10.5px}
.msg{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;text-align:center;padding:16px;
 color:var(--mut);font-size:12.5px;line-height:1.5}
.ft{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-top:6px;padding-top:7px;border-top:1px solid var(--line)}
.tf{display:inline-flex;border:1px solid var(--border);border-radius:8px;overflow:hidden;flex:none}
.tf button{border:0;background:transparent;color:var(--mut);font-size:11.5px;font-weight:700;padding:5px 11px;
 cursor:pointer;font-variant-numeric:tabular-nums}
.tf button+button{border-left:1px solid var(--border)}
.tf button.on{background:var(--p1);color:var(--p1t)}
.tf button:hover:not(.on):not(:disabled){color:var(--txt)}
.tf button:disabled{opacity:.38;cursor:default}
.lg{display:flex;align-items:center;gap:3px;flex-wrap:wrap;font-size:10.5px;color:var(--mut)}
.lg span{display:inline-flex;align-items:center;justify-content:center;min-width:34px;height:15px;border-radius:3px;
 padding:0 4px;font-weight:700;font-variant-numeric:tabular-nums}
.ftr{margin-left:auto;color:var(--mut);font-size:11px;text-align:right}
</style></head><body><div id="app">
<div class="hd"><h3>Macro &amp; Economic Data</h3><span class="hs">official statistics, refreshed automatically · pick a topic, then a chart</span>
 <span class="st" id="st"></span></div>
<div class="pills" id="p1" role="tablist" aria-label="Topic"></div>
<div class="subs" id="p2" role="tablist" aria-label="Chart"></div>
<div class="card">
 <div class="ch"><div class="cht"><div class="t" id="ct"></div><div class="s" id="cs"></div></div><div class="kp" id="kp"></div></div>
 <div class="plot" id="plot"><svg id="svg"></svg><div class="xf" id="xf"></div><div class="hm" id="hm"></div>
  <div class="msg" id="msg"></div><div class="tip" id="tip"></div></div>
 <div class="ft"><div class="tf" id="tf"></div><div class="lg" id="lg"></div><div class="ftr" id="ftr"></div></div>
</div></div>
<script>
(function(){
"use strict";
const D = /*__DATA__*/null || {};
const C = D.c || {}, P = D.d || {}, LIGHT = !!D.light;
const R = document.documentElement;
function setv(k, v){ if(v) R.style.setProperty(k, v); }
setv("--txt", C.txt); setv("--mut", C.mut); setv("--soft", C.soft); setv("--border", C.border);
setv("--tipbg", C.tipbg); setv("--grid", C.grid); setv("--zero", C.zero); setv("--line", C.line);
if(LIGHT) R.classList.add("light");

const TOP = P.topics || [], CH = P.charts || [], S = P.S || {}, X = P.X || {}, HM = P.H || null, XS = P.xs || {};
const BY = {}; CH.forEach(c => { BY[c.id] = c; });
const TFS = ["1Y", "5Y", "10Y", "All"], DAY = 864e5, YR = 365.25 * DAY;
const MON = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
const FLAG = "https://cdn.jsdelivr.net/npm/flag-icons@7/flags/1x1/";
const NS = "http://www.w3.org/2000/svg";
const $ = id => document.getElementById(id);
const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

let st = {tp: TOP.length ? TOP[0].k : "", sub: {}, tf: {}};
try { const j = JSON.parse(localStorage.getItem("pulse-econ-1") || "null");
  if(j && typeof j === "object") st = Object.assign(st, j); } catch(e) {}
if(!TOP.some(t => t.k === st.tp)) st.tp = TOP.length ? TOP[0].k : "";
function save(){ try { localStorage.setItem("pulse-econ-1", JSON.stringify(st)); } catch(e) {} }

/* ---------- yardımcılar ---------- */
function emoji(a2){ a2 = String(a2 || "").toUpperCase(); if(!/^[A-Z]{2}$/.test(a2)) return "🏳";
  return String.fromCodePoint(0x1F1E6 + a2.charCodeAt(0) - 65, 0x1F1E6 + a2.charCodeAt(1) - 65); }
function flag(a2, sz){ const e = esc(emoji(a2)); const s = sz ? ' style="width:' + sz + 'px;height:' + sz + 'px"' : "";
  return '<img class="fl" alt=""' + s + ' decoding="async" src="' + FLAG + esc(String(a2).toLowerCase()) + '.svg" data-e="' + e +
    '" onerror="this.outerHTML=\'<span class=&quot;fle&quot;>\'+this.dataset.e+\'</span>\'">'; }
function chartsOf(tp){ return CH.filter(c => c.tp === tp); }
function isFb(c){ const u = P.used || {}, xu = P.XU || {};
  if(c.kind === "xb") return !!(xu[c.id] && xu[c.id] !== String(c.x || "").split("|")[0]);
  return (c.ser || []).some(s => u[s.r] && u[s.r] !== s.r.split("|")[0]); }
function nm(s){ const u = P.used || {}; return (s.n2 && u[s.r] && u[s.r] !== s.r.split("|")[0]) ? s.n2 : s.n; }
function un(s){ const u = P.used || {}; return (s.u2 != null && u[s.r] && u[s.r] !== s.r.split("|")[0]) ? s.u2 : s.u; }
function curChart(){ const l = chartsOf(st.tp); let id = st.sub[st.tp];
  if(!l.some(c => c.id === id)) id = l.length ? l[0].id : null; return id ? BY[id] : null; }
function tfOf(c){ const t = st.tf[c.id]; return TFS.indexOf(t) >= 0 ? t : (c.tf || "5Y"); }
function fmtDate(t, f){ const d = new Date(t), y = d.getUTCFullYear(), m = d.getUTCMonth();
  if(f === "a") return "" + y; if(f === "q") return "Q" + (Math.floor(m / 3) + 1) + " " + y;
  if(f === "m") return MON[m] + " " + y; return d.getUTCDate() + " " + MON[m] + " " + y; }
function grp(n, dg){ return n.toLocaleString("en-US", {minimumFractionDigits: dg, maximumFractionDigits: dg}); }
function fmtV(v, u, sign){
  if(v == null || !isFinite(v)) return "n/a";
  const a = Math.abs(v), neg = v < 0 ? "−" : (sign && v > 0 ? "+" : "");
  if(u === "%") return neg + (a >= 100 ? grp(a, 0) : a >= 10 ? a.toFixed(1) : a.toFixed(2)) + "%";
  if(u === "k") return neg + (a >= 1000 ? grp(a / 1000, 2) + "M" : grp(a, a >= 100 ? 0 : 1) + "k");
  if(u === "M") return neg + a.toFixed(2) + "M";
  if(u === "$bn") return neg + "$" + (a >= 1000 ? grp(a / 1000, 2) + "tn" : grp(a, a >= 100 ? 0 : 1) + "bn");
  if(u === "$") return neg + "$" + grp(a, a >= 1000 ? 0 : 2);
  return neg + (a >= 1000 ? grp(a, 0) : a >= 100 ? a.toFixed(1) : a.toFixed(2));
}
function tick(v, u){
  if(u === "%") return (Math.abs(v) < 1e-9 ? "0" : (+v.toFixed(2)).toString().replace("-", "−")) + "%";
  const a = Math.abs(v), s = v < 0 ? "−" : "";
  if(u === "$bn") return s + (a >= 1000 ? (+(a / 1000).toFixed(1)) + "tn" : (+a.toFixed(0)) + "bn");
  if(u === "k") return s + (a >= 1000 ? (+(a / 1000).toFixed(1)) + "M" : (+a.toFixed(0)) + "k");
  if(a >= 10000) return s + (+(a / 1000).toFixed(0)) + "k";
  return s + (+a.toFixed(a >= 100 ? 0 : 2)).toString();
}
function nice(lo, hi, n){
  if(!isFinite(lo) || !isFinite(hi)){ lo = 0; hi = 1; }
  if(lo === hi){ const d = Math.abs(lo) * 0.1 || 1; lo -= d; hi += d; }
  const raw = (hi - lo) / n, mag = Math.pow(10, Math.floor(Math.log10(raw))), r = raw / mag;
  const step = (r < 1.5 ? 1 : r < 3 ? 2 : r < 7 ? 5 : 10) * mag;
  const a = Math.floor(lo / step + 1e-9) * step, b = Math.ceil(hi / step - 1e-9) * step, t = [];
  for(let v = a; v <= b + step * 1e-6; v += step) t.push(+v.toFixed(10));
  return {lo: a, hi: b, t};
}
function el(tag, at, parent){ const e = document.createElementNS(NS, tag); for(const k in at) e.setAttribute(k, at[k]);
  if(parent) parent.appendChild(e); return e; }
function signOf(r){ return /:(mom|diff)/.test(r || ""); }
function lum(hex){ const m = /^#?([0-9a-f]{6})$/i.exec(hex || ""); if(!m) return 0;
  const n = parseInt(m[1], 16); return (0.299 * (n >> 16) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255)) / 255; }

/* ---------- seri çözme ---------- */
const DEC = {};
function dec(key){
  if(DEC[key] !== undefined) return DEC[key];
  const e = S[key]; if(!e || !e.v){ DEC[key] = null; return null; }
  const x = [], y = []; let pj = -1;
  for(let i = 0; i < e.v.length; i++){
    const k = e.s + i; let t;
    if(e.f === "m") t = Date.UTC(Math.floor(k / 12), k % 12, 1);
    else if(e.f === "q") t = Date.UTC(Math.floor(k / 4), (k % 4) * 3, 1);
    else if(e.f === "a") t = Date.UTC(k, 0, 1);
    else t = (e.s + i * 7) * DAY;
    x.push(t); y.push(e.v[i]);
    if(e.pj != null && e.f === "a" && k >= e.pj && pj < 0) pj = i;
  }
  const per = {m: 31 * DAY, q: 92 * DAY, a: 366 * DAY, w: 7 * DAY}[e.f] || 31 * DAY;
  return (DEC[key] = {f: e.f, x, y, pj, per});
}
/* v5.30: 10Y / All → ein Punkt je Jahr (letzter Monat des Jahres; laufendes Jahr = letzter verfügbarer Monat) */
const DECY = {};
function yearly(key){
  if(DECY[key] !== undefined) return DECY[key];
  const d = dec(key); if(!d){ DECY[key] = null; return null; }
  const by = new Map();
  for(let i = 0; i < d.x.length; i++){ if(d.y[i] == null) continue; by.set(new Date(d.x[i]).getUTCFullYear(), i); }
  const x = [], y = [], lab = [];
  [...by.keys()].sort((a, b) => a - b).forEach(yr => { const i = by.get(yr); x.push(Date.UTC(yr, 0, 1)); y.push(d.y[i]);
    lab.push(fmtDate(d.x[i], d.f)); });
  return (DECY[key] = {f: "a", x, y, lab, pj: -1, per: 366 * DAY});
}
function lastIdx(d){ for(let i = d.y.length - 1; i >= 0; i--) if(d.y[i] != null) return i; return -1; }
function lastActual(d){ let i = lastIdx(d); if(d.pj >= 0) i = Math.min(i, d.pj - 1);
  while(i >= 0 && d.y[i] == null) i--; return i; }
function nearest(d, t){
  let lo = 0, hi = d.x.length - 1; if(hi < 0) return -1;
  while(hi - lo > 1){ const m = (lo + hi) >> 1; if(d.x[m] < t) lo = m; else hi = m; }
  const i = Math.abs(d.x[lo] - t) <= Math.abs(d.x[hi] - t) ? lo : hi;
  return Math.abs(d.x[i] - t) <= d.per * 0.62 ? i : -1;
}

/* ---------- üst kısım ---------- */
function renderStatus(){
  const s = (P.status || []).filter(z => z.k !== "Global Macro");
  const wbOk = s.some(z => z.k === "World Bank" && z.n);
  let h = s.map(z => { const ld = !z.ok && (z.err === "loading" || (!z.err && P.loading));
    const rep = !z.ok && !ld && z.k === "IMF" && wbOk;          // IMF gesperrt → Weltbank-Ersatz aktiv
    const col = z.ok ? "#22AB94" : (ld || z.n || rep ? "#F5B544" : "#F7525F");
    const why = z.ok ? "" : (ld ? '<em class="ld">loading…</em>' : rep ? '<em class="ld">→ World Bank</em>' :
      (z.err ? "<em>" + esc(z.err) + "</em>" : ""));
    return '<span title="' + esc(z.ok ? "Updated" : (z.n ? "Last data kept — " : "") + (z.err || "not reachable yet") +
      " · retried automatically every 10 min") + '"><i style="background:' + col + '"></i>' + esc(z.k) + why + "</span>"; }).join("");
  if(P.t){ const d = new Date(P.t * 1000); h += '<span>· ' + d.getUTCDate() + " " + MON[d.getUTCMonth()] + " " +
    String(d.getUTCHours()).padStart(2, "0") + ":" + String(d.getUTCMinutes()).padStart(2, "0") + " UTC</span>"; }
  $("st").innerHTML = h;
}
function renderPills(){
  $("p1").innerHTML = TOP.map(t => '<button class="pill' + (t.k === st.tp ? " on" : "") + '" role="tab" aria-selected="' +
    (t.k === st.tp) + '" data-k="' + esc(t.k) + '">' + esc(t.n) + "</button>").join("");
  const cur = curChart();
  $("p2").innerHTML = chartsOf(st.tp).map(c => {
    const col = c.kind === "hm" ? "#14A9C2" : ((c.ser && c.ser[0] && c.ser[0].c) || (XS[c.id] && XS[c.id][0].c) || "#8D96A5");
    const shape = c.kind === "xb" || (c.ser && c.ser[0] && c.ser[0].t === "bar") ? "2px" : "50%";
    return '<button class="sp' + (cur && c.id === cur.id ? " on" : "") + '" role="tab" data-id="' + esc(c.id) + '"><i style="background:' +
      col + ';border-radius:' + shape + '"></i>' + esc(c.lab) + "</button>"; }).join("");
}
$("p1").addEventListener("click", ev => { const b = ev.target.closest(".pill"); if(!b) return;
  st.tp = b.dataset.k; save(); renderPills(); draw(); });
$("p2").addEventListener("click", ev => { const b = ev.target.closest(".sp"); if(!b) return;
  st.sub[st.tp] = b.dataset.id; save(); renderPills(); draw(); });
$("tf").addEventListener("click", ev => { const b = ev.target.closest("button"); if(!b || b.disabled) return;
  const c = curChart(); if(!c) return; st.tf[c.id] = b.dataset.tf; save(); draw(); });

/* ---------- çizim ---------- */
let HOV = null, LASTWH = "";
const svg = $("svg"), tip = $("tip"), plot = $("plot");
function clear(){
  while(svg.firstChild) svg.removeChild(svg.firstChild);
  $("xf").innerHTML = ""; $("hm").innerHTML = ""; $("hm").style.display = "none"; $("hm").className = "hm"; $("msg").style.display = "none";
  $("kp").innerHTML = ""; $("lg").innerHTML = ""; tip.style.display = "none"; HOV = null; svg.style.display = "block";
}
function msg(t){ $("msg").innerHTML = "<div>" + t + "</div>"; $("msg").style.display = "flex"; }
function noData(c){
  if(!P.S){ msg("Loading macro data… Pulse fetches the statistics in the background — this module fills in by itself.");
    return; }
  if(P.loading){ msg("Loading " + esc(c.src) + " … this chart fills in automatically."); return; }
  const stl = P.status || [];
  const bad = (c.need || []).map(id => stl.find(z => z.id === id)).filter(z => z && !z.ok && z.err && z.err !== "loading");
  if(bad.some(z => z.id === "bea" && /BEA_API_KEY/.test(z.err))){
    msg("This chart comes straight from the official BEA interface, which needs a free key.<br>" +
      "Add <b>BEA_API_KEY</b> to the Streamlit secrets (free sign-up at apps.bea.gov/API/signup) — it then fills in by itself.");
    return; }
  if(bad.length){ msg(bad.map(z => esc(z.k) + ": " + esc(z.err)).join(" · ") + "<br>Pulse retries automatically."); return; }
  msg("No data from " + esc(c.src) + " yet — this chart fills in automatically as soon as the source responds.");
}
function draw(){
  clear();
  const c = curChart();
  if(!c){ msg("No charts."); return; }
  const fb = isFb(c);
  $("ct").textContent = c.title; $("cs").textContent = fb && c.sub2 ? c.sub2 : c.sub;
  const tf = tfOf(c);
  $("tf").innerHTML = TFS.map(t => '<button data-tf="' + t + '"' + (c.kind === "xb" ? " disabled" : "") +
    (c.kind !== "xb" && t === tf ? ' class="on"' : "") + (c.kind === "xb" ? ' title="Latest release per country — no time axis"' : "") +
    ">" + t + "</button>").join("");
  $("ftr").textContent = "Source: " + (fb && c.src2 ? c.src2 : c.src) + (fb && !c.src2 ? " (fallback series in use)" : "");
  if(c.kind === "ts") drawTS(c, tf); else if(c.kind === "xb") drawXB(c); else drawHM(c, tf);
}

function kpiTS(c, items){
  $("kp").innerHTML = items.map(it => {
    const s = it.s, d = it.d, sw = '<b class="' + (s.t === "bar" ? "" : "ln") + '" style="background:' + s.c + '"></b>';
    if(!d) return '<div class="k"><div class="kn">' + sw + esc(nm(s)) + '</div><div class="kv" style="color:var(--dim)">n/a</div></div>';
    const i = lastActual(d), p = i > 0 ? d.y[i - 1] : null, v = i >= 0 ? d.y[i] : null;
    const vv = c.idx ? (it.base ? v / it.base * 100 : null) : v;
    let ch = "";
    if(v != null && p != null && !c.idx){ const dlt = v - p;
      ch = Math.abs(dlt) > 1e-9 ? '<span class="' + (dlt > 0 ? "up" : "dn") + '">' + (dlt > 0 ? "▲" : "▼") + "</span>" : ""; }
    const tg = (s.tag && v != null) ? '<span class="tg" style="color:' + (v < 0 ? "#F7525F" : "#22AB94") + ";background:" +
      (v < 0 ? "rgba(247,82,95,.14)" : "rgba(34,171,148,.14)") + '">' + esc(v < 0 ? s.tag[1] : s.tag[0]) + "</span>" : "";
    return '<div class="k"><div class="kn">' + sw + esc(nm(s)) + '</div><div class="kv">' +
      fmtV(vv, c.idx ? "" : un(s), signOf(s.r)) + ch + tg + "<small>" + (i >= 0 ? (d.lab ? d.lab[i] : fmtDate(d.x[i], d.f)) : "") +
      "</small></div></div>";
  }).join("");
}

function drawTS(c, tf){
  const agg = !!c.yagg && (tf === "10Y" || tf === "All");
  const items = (c.ser || []).map(s => ({s, d: agg ? yearly(s.r) : dec(s.r)}));
  const live = items.filter(it => it.d && lastIdx(it.d) >= 0);
  if(!live.length){ kpiTS(c, items); noData(c); return; }
  let xmax = -Infinity; live.forEach(it => { xmax = Math.max(xmax, it.d.x[lastIdx(it.d)]); });
  const span = {"1Y": 1.0 * YR, "5Y": 5 * YR, "10Y": 10 * YR}[tf];
  let x0 = span ? xmax - span : Infinity;
  if(!span) live.forEach(it => { x0 = Math.min(x0, it.d.x[0]); });
  const prim = live.slice().sort((a, b) => a.d.per - b.d.per || b.d.x.length - a.d.x.length)[0];
  // en az 4 nokta görünsün (yıllık seriler · 1Y)
  live.forEach(it => { const cnt = it.d.x.filter((t, i) => t >= x0 && it.d.y[i] != null).length;
    if(cnt < 4){ const nn = it.d.x.length; if(nn) x0 = Math.min(x0, it.d.x[Math.max(0, nn - 4)]); } });
  // görünür değerler (+ endeks tabanı)
  live.forEach(it => { const d = it.d; it.i0 = d.x.findIndex(t => t >= x0); if(it.i0 < 0) it.i0 = d.x.length;
    it.base = null;
    if(c.idx){ for(let i = it.i0; i < d.y.length; i++) if(d.y[i] != null){ it.base = d.y[i]; break; } }
    it.val = i => { const v = d.y[i]; return v == null ? null : (c.idx ? (it.base ? v / it.base * 100 : null) : v); }; });
  kpiTS(c, items);
  const W = plot.clientWidth, H = plot.clientHeight; LASTWH = W + "x" + H;
  const axes = {l: {lo: Infinity, hi: -Infinity, bar: false, u: ""}, r: {lo: Infinity, hi: -Infinity, bar: false, u: ""}};
  live.forEach(it => { const A = axes[it.s.a === "r" ? "r" : "l"]; A.u = A.u || (c.idx ? "" : un(it.s)); if(it.s.t === "bar") A.bar = true;
    for(let i = it.i0; i < it.d.x.length; i++){ const v = it.val(i); if(v == null) continue; A.lo = Math.min(A.lo, v); A.hi = Math.max(A.hi, v); } });
  if(c.stack){ const pos = new Map(), neg = new Map();          // v5.30: gestapelte Balken → Summen je Zeitpunkt
    live.filter(it => it.s.t === "bar").forEach(it => { for(let i = it.i0; i < it.d.x.length; i++){
      const v = it.val(i); if(v == null) continue;
      const m = v >= 0 ? pos : neg; m.set(it.d.x[i], (m.get(it.d.x[i]) || 0) + v); } });
    const A = axes.l; pos.forEach(v => { A.hi = Math.max(A.hi, v); }); neg.forEach(v => { A.lo = Math.min(A.lo, v); }); }
  ["l", "r"].forEach(k => { const A = axes[k]; if(!isFinite(A.lo)) return;
    if(A.bar || (A.lo < 0 && A.hi > 0)){ A.lo = Math.min(A.lo, 0); A.hi = Math.max(A.hi, 0); }
    const pad = (A.hi - A.lo) * 0.06 || Math.abs(A.hi) * 0.05 || 1;
    if(!(A.bar && A.lo === 0)) A.lo -= pad; A.hi += pad;
    if(A.lo < 0 && A.lo + pad >= 0 && A.bar) A.lo = Math.min(A.lo, 0);
    Object.assign(A, nice(A.lo, A.hi, Math.max(3, Math.min(6, Math.floor(H / 55))))); A.on = true; });
  const hasR = axes.r.on, hasL = axes.l.on;
  const tw = A => A.on ? Math.max(...A.t.map(v => tick(v, A.u).length)) * 6.2 + 10 : 0;
  const ml = Math.max(hasL ? tw(axes.l) : 8, 8), mr = hasR ? tw(axes.r) : 10, mt = 6, mb = 22;
  const pw = Math.max(40, W - ml - mr), ph = Math.max(40, H - mt - mb);
  const bars = live.filter(it => it.s.t === "bar");
  const halfP = bars.length ? Math.max(...bars.map(it => it.d.per)) * 0.5 : 0;
  const xa = x0 - halfP, xb = xmax + halfP;
  const X_ = t => ml + (t - xa) / Math.max(1, xb - xa) * pw;
  const Y = (A, v) => mt + (1 - (v - A.lo) / Math.max(1e-12, A.hi - A.lo)) * ph;
  svg.setAttribute("width", W); svg.setAttribute("height", H); svg.setAttribute("viewBox", "0 0 " + W + " " + H);
  const g = el("g", {}, svg);
  // ızgara + eksenler
  const GA = hasL ? axes.l : axes.r;
  GA.t.forEach(v => { el("line", {x1: ml, x2: ml + pw, y1: Y(GA, v), y2: Y(GA, v), stroke: "var(--grid)", "stroke-width": 1}, g); });
  ["l", "r"].forEach(k => { const A = axes[k]; if(!A.on) return;
    if(A.lo < 0 && A.hi > 0) el("line", {x1: ml, x2: ml + pw, y1: Y(A, 0), y2: Y(A, 0), stroke: "var(--zero)", "stroke-width": 1}, g);
    A.t.forEach(v => { const tx = el("text", {x: k === "l" ? ml - 6 : ml + pw + 6, y: Y(A, v) + 3.5, class: "ax",
      "text-anchor": k === "l" ? "end" : "start"}, g); tx.textContent = tick(v, A.u); }); });
  if(hasL && hasR){ // eksen rengi ipucu: sağ eksen serilerinin rengi
    const rc = live.find(it => it.s.a === "r"); if(rc) el("rect", {x: ml + pw + 2, y: mt, width: 2, height: ph, fill: rc.s.c, opacity: .35, rx: 1}, g); }
  // x etiketleri
  const yrs = (xmax - x0) / YR, ticks = [];
  const y0 = new Date(Math.max(x0, xa)).getUTCFullYear(), y1 = new Date(xmax).getUTCFullYear();
  if(yrs <= 1.6){ for(let y = y0; y <= y1 + 1; y++) for(let m = 0; m < 12; m += (yrs <= 0.8 ? 1 : 2)){
    const t = Date.UTC(y, m, 1); if(t >= xa && t <= xb) ticks.push([t, m === 0 ? "" + y : MON[m]]); } }
  else { const stp = yrs <= 9 ? 1 : yrs <= 18 ? 2 : yrs <= 40 ? 5 : 10;
    for(let y = Math.ceil(y0 / stp) * stp; y <= y1 + 1; y += stp){ const t = Date.UTC(y, 0, 1); if(t >= xa && t <= xb) ticks.push([t, "" + y]); } }
  let lastX = -1e9;
  ticks.forEach(([t, lab]) => { const px = X_(t); if(px - lastX < 34) return; lastX = px;
    el("line", {x1: px, x2: px, y1: mt + ph, y2: mt + ph + 4, stroke: "var(--zero)"}, g);
    const tx = el("text", {x: px, y: mt + ph + 16, class: "ax", "text-anchor": "middle"}, g); tx.textContent = lab; });
  // çubuklar
  if(bars.length){
    let minDx = Infinity; bars.forEach(it => { minDx = Math.min(minDx, it.d.per * pw / Math.max(1, xb - xa)); });
    const slot = Math.max(1, Math.min(minDx * 0.8, c.stack ? 64 : 46)), bw = c.stack ? slot : Math.max(1, slot / bars.length);
    const bPos = new Map(), bNeg = new Map();
    bars.forEach((it, k) => { const A = axes[it.s.a === "r" ? "r" : "l"], z = Y(A, Math.max(A.lo, Math.min(A.hi, 0)));
      const gb = el("g", {fill: it.s.c}, g);
      for(let i = it.i0; i < it.d.x.length; i++){ const v = it.val(i); if(v == null) continue;
        let base = 0;
        if(c.stack){ const m = v >= 0 ? bPos : bNeg; base = m.get(it.d.x[i]) || 0; m.set(it.d.x[i], base + v); }
        const cx = X_(it.d.x[i]) - slot / 2 + (c.stack ? 0 : k * bw), yv = Y(A, base + v), y0 = c.stack ? Y(A, base) : z;
        const r = el("rect", {x: (cx + (bw > 3 ? 0.5 : 0)).toFixed(1), y: Math.min(yv, y0).toFixed(1),
          width: Math.max(0.8, bw - (bw > 3 ? 1 : 0)).toFixed(1),
          height: Math.max(0.8, Math.abs(y0 - yv)).toFixed(1), rx: bw > 6 && !c.stack ? 1.5 : 0}, gb);
        if(it.s.neg && v < 0) r.setAttribute("fill", it.s.neg); } });
  }
  // çizgiler / alanlar
  const defs = el("defs", {}, svg);
  live.filter(it => it.s.t !== "bar").forEach((it, k) => {
    const A = axes[it.s.a === "r" ? "r" : "l"], d = it.d;
    const segs = [[]], dash = [[]]; let prev = null;
    for(let i = Math.max(0, it.i0 - 0); i < d.x.length; i++){ const v = it.val(i);
      if(v == null){ if(segs[segs.length - 1].length) segs.push([]); continue; }
      const pt = [X_(d.x[i]), Y(A, v)];
      if(d.pj >= 0 && i >= d.pj){ if(!dash[0].length && prev) dash[0].push(prev); dash[0].push(pt); }
      else segs[segs.length - 1].push(pt);
      prev = pt; }
    const pathOf = pts => pts.map((p, j) => (j ? "L" : "M") + p[0].toFixed(1) + " " + p[1].toFixed(1)).join("");
    if(it.s.t === "area"){
      const gid = "ga" + k; const lg = el("linearGradient", {id: gid, x1: 0, y1: 0, x2: 0, y2: 1}, defs);
      el("stop", {offset: "0%", "stop-color": it.s.c, "stop-opacity": .32}, lg); el("stop", {offset: "100%", "stop-color": it.s.c, "stop-opacity": 0}, lg);
      const zb = Y(A, A.lo < 0 && A.hi > 0 ? 0 : A.lo);
      segs.forEach(pts => { if(pts.length < 2) return;
        el("path", {d: pathOf(pts) + "L" + pts[pts.length - 1][0].toFixed(1) + " " + zb + "L" + pts[0][0].toFixed(1) + " " + zb + "Z",
          fill: "url(#" + gid + ")", stroke: "none"}, g); }); }
    const sw = live.length > 3 ? 1.7 : 2;
    const layers = [[it.s.c, null]];
    if(it.s.neg && A.lo < 0){             // v5.30: unter null andere Farbe (TradingView: grün / rot)
      const zy = Math.max(mt, Math.min(mt + ph, Y(A, 0))), cid = "cz" + k + "_" + c.id;
      el("rect", {x: 0, y: 0, width: W, height: zy}, el("clipPath", {id: cid + "a"}, defs));
      el("rect", {x: 0, y: zy, width: W, height: Math.max(0, H - zy)}, el("clipPath", {id: cid + "b"}, defs));
      layers[0] = [it.s.c, "url(#" + cid + "a)"]; layers.push([it.s.neg, "url(#" + cid + "b)"]); }
    layers.forEach(([col, clip]) => segs.forEach(pts => {
      const at = pts.length === 1 ? {cx: pts[0][0], cy: pts[0][1], r: 2.2, fill: col} :
        {d: pathOf(pts), fill: "none", stroke: col, "stroke-width": sw, "stroke-linejoin": "round", "stroke-linecap": "round"};
      if(!pts.length) return; if(clip) at["clip-path"] = clip; el(pts.length === 1 ? "circle" : "path", at, g); }));
    if(dash[0].length > 1) el("path", {d: pathOf(dash[0]), fill: "none", stroke: it.s.c, "stroke-width": sw, "stroke-dasharray": "4 4",
      opacity: .85}, g);
  });
  if(live.some(it => it.d.pj >= 0)){
    const it = live.find(z => z.d.pj >= 0), px = X_(it.d.x[it.d.pj]);
    if(px > ml && px < ml + pw){ el("rect", {x: px, y: mt, width: ml + pw - px, height: ph, fill: "var(--hov)"}, g);
      const tx = el("text", {x: px + 5, y: mt + 11, class: "ax"}, g); tx.textContent = "IMF projection"; } }
  // imleç
  const cross = el("line", {y1: mt, y2: mt + ph, stroke: "var(--mut)", "stroke-dasharray": "3 3", visibility: "hidden"}, svg);
  const dots = live.map(it => el("circle", {r: 3.6, fill: it.s.c, stroke: "var(--tipbg)", "stroke-width": 1.5, visibility: "hidden"}, svg));
  HOV = ev => {
    const rc = svg.getBoundingClientRect(), mx = ev.clientX - rc.left;
    if(mx < ml - 4 || mx > ml + pw + 4){ hide(); return; }
    const t = xa + (mx - ml) / pw * (xb - xa);
    const pi = nearest(prim.d, t); const tt = pi >= 0 ? prim.d.x[pi] : t;
    let rows = "", any = false;
    live.forEach((it, j) => { const i = nearest(it.d, tt), v = i >= 0 && i >= it.i0 ? it.val(i) : null;
      const A = axes[it.s.a === "r" ? "r" : "l"];
      if(v != null){ any = true; dots[j].setAttribute("cx", X_(it.d.x[i])); dots[j].setAttribute("cy", Y(A, v));
        dots[j].setAttribute("visibility", it.s.t === "bar" ? "hidden" : "visible"); } else dots[j].setAttribute("visibility", "hidden");
      rows += '<div class="r"><b style="background:' + (it.s.neg && v != null && v < 0 ? it.s.neg : it.s.c) + '"></b><span class="n">' +
        esc(nm(it.s)) + '</span><span class="v">' + fmtV(v, c.idx ? "" : un(it.s), signOf(it.s.r)) +
        (it.d.pj >= 0 && i >= it.d.pj ? ' <span class="p">proj.</span>' : "") + "</span></div>"; });
    if(!any){ hide(); return; }
    const px = X_(tt); cross.setAttribute("x1", px); cross.setAttribute("x2", px); cross.setAttribute("visibility", "visible");
    tip.innerHTML = '<div class="d">' + (pi >= 0 && prim.d.lab ? "Latest: " + prim.d.lab[pi] : fmtDate(tt, prim.d.f)) + "</div>" + rows;
    tip.style.display = "block";
    const tw2 = tip.offsetWidth, th = tip.offsetHeight;
    let lx = px + 14; if(lx + tw2 > W - 2) lx = px - tw2 - 14; tip.style.left = Math.max(2, lx) + "px";
    tip.style.top = Math.max(0, Math.min(H - th, (ev.clientY - rc.top) - th / 2)) + "px";
  };
  function hide(){ tip.style.display = "none"; cross.setAttribute("visibility", "hidden"); dots.forEach(d => d.setAttribute("visibility", "hidden")); }
  HOV.hide = hide;
}

function drawXB(c){
  const rows0 = (X[c.id] || []).slice(), ser = (c.ser && c.ser.length) ? c.ser : (XS[c.id] || []);
  if(!rows0.length || !ser.length){ noData(c); return; }
  const rows = rows0.sort((a, b) => ((b.v[0] == null) - (a.v[0] == null)) || ((b.v[0] == null ? -1e9 : b.v[0]) - (a.v[0] == null ? -1e9 : a.v[0])));
  // göstergeler
  const vals = rows.filter(r => r.v[0] != null);
  const med = vals.length ? vals.map(r => r.v[0]).sort((a, b) => a - b)[Math.floor((vals.length - 1) / 2)] : null;
  const kk = (lab, r) => r ? '<div class="k"><div class="kn">' + esc(lab) + '</div><div class="kv">' + flag(r.a2, 14).replace('class="fl"', 'class="fl" style="display:inline-block;vertical-align:-2px;width:14px;height:14px;margin-right:5px"') +
    fmtV(r.v[0], c.u) + "<small>" + esc(r.n) + "</small></div></div>" : "";
  $("kp").innerHTML = kk("Highest", vals[0]) + kk("Lowest", vals[vals.length - 1]) +
    (med != null ? '<div class="k"><div class="kn">Median</div><div class="kv">' + fmtV(med, c.u) + "<small>" + vals.length + " countries</small></div></div>" : "");
  $("lg").innerHTML = ser.length > 1 ? ser.map(s => '<span style="background:' + s.c + ';color:' + (lum(s.c) > .6 ? "#000" : "#fff") + '">' + esc(s.n) + "</span>").join("") :
    (c.signc ? '<span style="background:' + c.signc[0] + ';color:#fff">surplus</span><span style="background:' + c.signc[1] + ';color:#fff">deficit</span>' : "");
  const W = plot.clientWidth, H = plot.clientHeight, fh = 34; LASTWH = W + "x" + H;
  let lo = 0, hi = 0; rows.forEach(r => r.v.forEach(v => { if(v != null){ lo = Math.min(lo, v); hi = Math.max(hi, v); } }));
  const pad = (hi - lo) * 0.1 || 1; const A = nice(lo < 0 ? lo - pad : 0, hi > 0 ? hi + pad : 0, Math.max(3, Math.min(6, Math.floor(H / 60))));
  const tw = Math.max(...A.t.map(v => tick(v, c.u).length)) * 6.2 + 10;
  const ml = tw, mr = 6, mt = 14, mb = fh + 4, pw = W - ml - mr, ph = Math.max(40, H - mt - mb);
  const n = rows.length, slot = pw / n, bw = Math.max(2, Math.min(slot * 0.74 / ser.length, 30));
  const Y = v => mt + (1 - (v - A.lo) / (A.hi - A.lo)) * ph;
  svg.setAttribute("width", W); svg.setAttribute("height", H); svg.setAttribute("viewBox", "0 0 " + W + " " + H);
  const g = el("g", {}, svg);
  A.t.forEach(v => { el("line", {x1: ml, x2: ml + pw, y1: Y(v), y2: Y(v), stroke: Math.abs(v) < 1e-9 ? "var(--zero)" : "var(--grid)"}, g);
    const tx = el("text", {x: ml - 6, y: Y(v) + 3.5, class: "ax", "text-anchor": "end"}, g); tx.textContent = tick(v, c.u); });
  const band = el("rect", {y: mt, height: ph, fill: "var(--hov)", visibility: "hidden"}, g);
  const z = Y(0), lbl = ser.length === 1 ? bw >= 15 : bw >= 13;
  rows.forEach((r, i) => { const cx = ml + slot * (i + 0.5);
    ser.forEach((s, k) => { const v = r.v[k]; if(v == null) return;
      const x = cx - bw * ser.length / 2 + k * bw, y = Y(v), col = c.signc && ser.length === 1 ? (v >= 0 ? c.signc[0] : c.signc[1]) : s.c;
      el("rect", {x: (x + 0.5).toFixed(1), y: Math.min(y, z).toFixed(1), width: Math.max(1, bw - 1).toFixed(1), height: Math.max(1, Math.abs(z - y)).toFixed(1),
        rx: bw > 8 ? 2 : 0, fill: col}, g);
      if(lbl){ const tx = el("text", {x: x + bw / 2, y: v >= 0 ? y - 4 : y + 11, class: "vl", "text-anchor": "middle",
        "font-size": ser.length > 1 ? 9 : 10}, g);
        tx.textContent = c.u === "%" ? (Math.abs(v) >= 100 ? v.toFixed(0) : Math.abs(v) >= 10 ? v.toFixed(1) : v.toFixed(1)).replace("-", "−") :
          (Math.abs(v) >= 1000 ? (v / 1000).toFixed(1) + "k" : v.toFixed(0)); } }); });
  const fz = slot >= 26 ? 16 : 13;
  $("xf").innerHTML = rows.map((r, i) => '<div class="f" style="left:' + (ml + slot * (i + 0.5)).toFixed(1) + 'px">' + flag(r.a2, fz) +
    (slot >= 22 ? "<span>" + esc(r.a2) + "</span>" : "") + "</div>").join("");
  HOV = ev => { const rc = svg.getBoundingClientRect(), mx = ev.clientX - rc.left, i = Math.floor((mx - ml) / slot);
    if(i < 0 || i >= n || ev.clientY - rc.top > H){ HOV.hide(); return; }
    const r = rows[i]; band.setAttribute("x", ml + slot * i); band.setAttribute("width", slot); band.setAttribute("visibility", "visible");
    tip.innerHTML = '<div class="d">' + flag(r.a2, 14) + esc(r.n) + "</div>" + ser.map((s, k) => '<div class="r"><b style="background:' +
      (c.signc && ser.length === 1 ? (r.v[k] >= 0 ? c.signc[0] : c.signc[1]) : s.c) + '"></b><span class="n">' + esc(s.n) + '</span><span class="v">' +
      fmtV(r.v[k], c.u) + '</span></div><div class="p">' + esc(r.p[k] || "") + "</div>").join("");
    tip.style.display = "block"; const tw2 = tip.offsetWidth, th = tip.offsetHeight, px = ml + slot * (i + 0.5);
    let lx = px + slot / 2 + 6; if(lx + tw2 > W - 2) lx = px - slot / 2 - tw2 - 6;
    tip.style.left = Math.max(2, lx) + "px"; tip.style.top = Math.max(0, Math.min(H - th, ev.clientY - rc.top - th / 2)) + "px"; };
  HOV.hide = () => { tip.style.display = "none"; band.setAttribute("visibility", "hidden"); };
}

/* v5.30 — BIP-Heatmap im TradingView-Stil: Länder als Zeilen, Quartale als Spalten; ~2 % neutral (dunkel),
   darüber Petrol / Türkis, darunter Braun / Orange */
function hmix(a, b, t){ return "#" + [0, 2, 4].map(i => Math.round(parseInt(a.substr(i, 2), 16) * (1 - t) +
  parseInt(b.substr(i, 2), 16) * t).toString(16).padStart(2, "0")).join(""); }
function heatC(v){ if(v == null) return null;
  if(v >= 3) return hmix("0B4A50", "00B8D4", Math.min(1, (v - 3) / 5));
  if(v <= 1.5) return hmix("33251A", "9A5216", Math.min(1, (1.5 - v) / 3));
  return LIGHT ? "#DDE2E7" : "#111418"; }
function qLab(q, short){ const m = /^(\d{4})-Q(\d)$/.exec(q); if(!m) return q; return "Q" + m[2] + (short ? " '" + m[1].slice(2) : " " + m[1]); }

function drawHM(c, tf){
  if(!HM || !HM.q || !HM.q.length){ noData(c); return; }
  svg.style.display = "none";
  const nq = {"1Y": 5, "5Y": 20, "10Y": 40}[tf] || HM.q.length;
  let qs = HM.q.slice(-nq), vs = HM.v.slice(-nq);
  while(qs.length > 1 && vs[vs.length - 1].every(v => v == null)){ qs = qs.slice(0, -1); vs = vs.slice(0, -1); }
  const cols = HM.cols;
  let lr = qs.length - 1; while(lr > 0 && vs[lr].every(v => v == null)) lr--;
  const pairs = cols.map((col, j) => [col, vs[lr][j]]).filter(p => p[1] != null).sort((a, b) => b[1] - a[1]);
  const FLS = 'class="fl" style="display:inline-block;vertical-align:-2px;width:14px;height:14px;margin-right:5px;border-radius:50%"';
  const kk = (lab, p) => p ? '<div class="k"><div class="kn">' + esc(lab) + '</div><div class="kv">' +
    flag(p[0].a2, 14).replace('class="fl"', FLS) +
    fmtV(p[1], "%") + "<small>" + esc(p[0].n) + "</small></div></div>" : "";
  $("kp").innerHTML = '<div class="k"><div class="kn">Latest quarter</div><div class="kv">' + qLab(qs[lr]) + "<small>" + pairs.length + " of " + cols.length + " reported</small></div></div>" +
    kk("Strongest", pairs[0]) + kk("Weakest", pairs[pairs.length - 1]);
  const lgv = [[-1, "≤ 0"], [1, "1"], [2, "1.5 – 3"], [4.5, "4.5"], [6.5, "6.5"], [9, "≥ 8"]];
  $("lg").innerHTML = lgv.map(p => '<span style="background:' + heatC(p[0]) + ";color:" +
    (LIGHT && p[0] > 1.5 && p[0] < 3 ? "#0B0D10" : "#F4F6F8") + '">' + p[1] + "</span>").join("") +
    '<span style="background:var(--na);color:var(--mut)">n/a</span>';
  const W = plot.clientWidth, H = plot.clientHeight, hh = 30; LASTWH = W + "x" + H;
  const lw = W < 560 ? 64 : 150, n = cols.length, cw = (W - lw) / qs.length, rh = (H - hh) / n;
  const showV = cw >= 44 && rh >= 16, every = Math.max(1, Math.ceil(56 / Math.max(1, cw)));
  const dp = cw >= 74 ? 2 : 1, pc = cw >= 62, fz = Math.max(9.5, Math.min(14, rh * 0.42, cw / 4.6));
  const hm = $("hm"); hm.className = "hm tv"; hm.style.display = "grid";
  hm.style.gridTemplateColumns = lw + "px repeat(" + qs.length + ",minmax(0,1fr))";
  hm.style.gridTemplateRows = hh + "px repeat(" + n + ",minmax(0,1fr))"; hm.style.gap = (cw >= 14 ? 1 : 0) + "px";
  let h = "<div></div>" + qs.map((q, r) => '<div class="qh">' + ((qs.length - 1 - r) % every === 0 ? qLab(q, true) : "") +
    "</div>").join("");
  cols.forEach((col, j) => {
    const rn = lw >= 120 ? col.n.replace("United States", "USA").replace("United Kingdom", "UK") : col.a2;
    h += '<div class="rh">' + flag(col.a2, 18) + "<span>" + esc(rn) + "</span></div>";
    qs.forEach((q, r) => { const v = vs[r][j], bg = heatC(v);
      h += '<div class="c" data-r="' + r + '" data-j="' + j + '" style="background:' + (bg || "var(--na)") + ";color:" +
        (bg && LIGHT && v > 1.5 && v < 3 ? "#0B0D10" : "#F4F6F8") + ";font-size:" + fz.toFixed(1) + 'px">' +
        (showV ? (v == null ? '<span style="opacity:.45">n/a</span>' : (+v.toFixed(dp) < 0 ? "−" : "") + (+Math.abs(v).toFixed(dp)) +
          (pc ? '<small style="opacity:.75;margin-left:1px">%</small>' : "")) : "") + "</div>"; }); });
  hm.innerHTML = h;
  let sel = null;
  HOV = ev => { const cell = ev.target.closest && ev.target.closest(".c"); if(!cell){ HOV.hide(); return; }
    if(sel && sel !== cell) sel.classList.remove("sel"); sel = cell; cell.classList.add("sel");
    const r = +cell.dataset.r, j = +cell.dataset.j, col = cols[j], v = vs[r][j];
    tip.innerHTML = '<div class="d">' + flag(col.a2, 14) + esc(col.n) + '</div><div class="r"><span class="n">' + qLab(qs[r]) +
      '</span><span class="v">' + fmtV(v, "%") + '</span></div><div class="p">' + esc(v == null ? "no figure published" : "real GDP, YoY · " + (col.src || "")) + "</div>";
    tip.style.display = "block"; const rc = plot.getBoundingClientRect(), cr = cell.getBoundingClientRect();
    const tw2 = tip.offsetWidth, th = tip.offsetHeight; let lx = cr.right - rc.left + 6; if(lx + tw2 > W - 2) lx = cr.left - rc.left - tw2 - 6;
    tip.style.left = Math.max(2, lx) + "px"; tip.style.top = Math.max(0, Math.min(H - th, cr.top - rc.top + cr.height / 2 - th / 2)) + "px"; };
  HOV.hide = () => { tip.style.display = "none"; if(sel) sel.classList.remove("sel"); sel = null; };
}

plot.addEventListener("pointermove", ev => { if(HOV) HOV(ev); });
plot.addEventListener("pointerdown", ev => { if(HOV) HOV(ev); });
plot.addEventListener("pointerleave", ev => { if(HOV && HOV.hide && ev.pointerType !== "touch") HOV.hide(); });
let rq = 0;
window.addEventListener("resize", () => { cancelAnimationFrame(rq); rq = requestAnimationFrame(draw); });
if(window.ResizeObserver) new ResizeObserver(() => { if(plot.clientWidth + "x" + plot.clientHeight !== LASTWH){
  cancelAnimationFrame(rq); rq = requestAnimationFrame(draw); } }).observe(plot);
renderStatus(); renderPills(); draw();
if(document.fonts && document.fonts.ready) document.fonts.ready.then(() => draw());
})();
</script></body></html>"""


def econ_html(data):
    """Makro & ekonomi modülü. data: {c (renkler, _lt_colors), light, d (econ.get_econ yükü), h}."""
    return _lt_fill(_ECON_HTML, data)


# v5.16 — Tastatur-Sperre NUR für die reinen Filter-Dropdowns im Markets-Bereich: Top Movers („All markets“, „All
# sizes“, „Any volume“) und das Kerzen-Intervall am Chart. Dort öffnet sich nie die Bildschirmtastatur: das innere
# Eingabefeld ist readonly, inputmode="none" und pointer-events: none (kein Textcursor); ein Tipp irgendwo auf das
# Feld öffnet die Liste. Alle anderen Auswahl- und Suchfelder (Company, Symbol- / Asset-Suche, Eingaben) bleiben
# normale Felder, in denen man tippen kann. Weiteres Feld sperren: seinen Streamlit-key in NOKBD_KEYS eintragen.
# Neuere Streamlit-Versionen bauen st.selectbox als React-Aria-Combobox (kein [data-baseweb="select"]) — gesucht wird
# deshalb über die Klasse st-key-<key>, die Streamlit jedem Widget mit key gibt.
# v5.18: auch „Symbol“ unter Short Interest Overview (Long Term) — nur Auswahl aus der Liste
# v5.29: auch Valuation → „Valuation model“ (vt_<SYM>), Quarterly Results (Kennzahlen qm_<SYM>, rechte Achse
# qr_<SYM>, Jahre qs_<SYM>) und Demo → Kontowahl (demo_acc) + Konto verwalten (Währung / Startguthaben). Ein Eintrag
# mit "*" am Ende gilt für alle Keys mit diesem Anfang (Keys mit Symbol / Konto-ID).
NOKBD_KEYS = ("w_mov_reg", "w_mov_cap", "w_mov_rv", "w_tf", "w_si_sym",
              "vt_*", "qm_*", "qr_*", "qs_*", "demo_acc", "mng_ccy_*", "mng_start_*")
_NOKBD_TPL = """<script>
(function(){
  try {
    var D = window.parent.document;
    if (!D || D.getElementById('pulse-nokbd-3')) return;
    var BOX = /*__BOX__*/'';
    var st = D.createElement('style');
    st.id = 'pulse-nokbd-css';
    st.textContent = BOX.split(',').map(function(x){ return x + ' input'; }).join(',') +
      '{pointer-events:none !important;caret-color:transparent !important;-webkit-user-select:none;user-select:none}' +
      BOX.split(',').map(function(x){ return x + ' [role="group"],' + x + ' [data-baseweb="select"]>div'; }).join(',') +
      '{cursor:pointer}';
    D.head.appendChild(st);
    var s = D.createElement('script');
    s.id = 'pulse-nokbd-3';
    s.textContent = '(' + function(BOX){
      var D = document, W = window, q = null;
      var SEL = BOX.split(',').map(function(x){ return x + ' input'; }).join(',');
      var TOUCH = W.matchMedia && W.matchMedia('(pointer:coarse)').matches;
      function set(el, k, v){ if (el.getAttribute(k) !== v) el.setAttribute(k, v); }
      function lock(el){
        if (!el || el.tagName !== 'INPUT') return;
        if (!el.readOnly) el.readOnly = true;
        set(el, 'readonly', 'readonly'); set(el, 'inputmode', 'none'); set(el, 'autocomplete', 'off');
        set(el, 'autocorrect', 'off'); set(el, 'autocapitalize', 'off'); set(el, 'spellcheck', 'false');
      }
      function scan(){ q = null; var l = D.querySelectorAll(SEL); for (var i = 0; i < l.length; i++) lock(l[i]); }
      function box(t){ return t && t.closest ? t.closest(BOX) : null; }
      ['pointerdown', 'touchstart', 'mousedown'].forEach(function(ev){
        D.addEventListener(ev, function(e){
          var b = box(e.target); if (!b) return;
          var l = b.querySelectorAll('input'); for (var i = 0; i < l.length; i++) lock(l[i]);
        }, {capture: true, passive: true});
      });
      // Tipp auf das Feld (nicht auf den Pfeil) → Liste über den Pfeil-Knopf öffnen; das Feld selbst bekommt keinen Tipp
      D.addEventListener('click', function(e){
        var b = box(e.target);
        if (!b || (e.target.closest && e.target.closest('button'))) return;
        var btn = b.querySelector('button[aria-haspopup]');
        if (btn && !btn.disabled) btn.click();
      }, true);
      D.addEventListener('focusin', function(e){
        var t = e.target;
        if (!t || t.tagName !== 'INPUT' || !box(t) || t.readOnly) return;
        lock(t);
        if (TOUCH) { t.blur(); setTimeout(function(){ try { t.focus({preventScroll: true}); } catch (x) {} }, 0); }
      }, true);
      scan();
      new MutationObserver(function(){ if (!q) q = W.requestAnimationFrame ? W.requestAnimationFrame(scan) : setTimeout(scan, 16); })
        .observe(D.body, {childList: true, subtree: true, attributes: true, attributeFilter: ['readonly', 'inputmode']});
    } + ')(' + JSON.stringify(BOX) + ');';
    D.head.appendChild(s);
  } catch (e) {}
})();
</script>"""
def _nokbd_sel(k):
    return ('[class*="st-key-%s"]' % k[:-1]) if k.endswith("*") else ".st-key-" + k


NOKBD_JS = _NOKBD_TPL.replace("/*__BOX__*/''", json.dumps(",".join(_nokbd_sel(k) for k in NOKBD_KEYS)), 1)


def macro_available():
    return _macro_component() is not None


def macro_map(data, key="mc_map", tab="gdp", scope="g20", order="desc", light=False, rev=0):
    """Global Macro bileşeni. Döner: son olay ({'t': 'state', 'tab', 'scope', 'order', 'n'}) ya da None.
    Sekme / ülke seçimi tarayıcıda çalışır; yalnızca sekme / kapsam / sıralama değişince olay gelir."""
    comp = _macro_component()
    if comp is None:
        return None
    return comp(key=key, default=None, data=data, tab=tab, scope=scope, order=order, light=bool(light),
                rev=int(rev or 0))


def render_chart(payload, draws, alerts, chart_type="candles", height=640, rev=0, key="chart", light=False,
                 ov=None, fit=0.0, hmax=0, pmin=0):
    """Grafiği çizer. Kullanıcı bir şey değiştirdiyse olay sözlüğü döndürür.
    ov: isteğe bağlı katman (formasyon çizgileri, order block'lar, hacim işaretleri, dark pool seviyeleri, plan seviyeleri).
    fit/hmax/pmin (v4.2): yükseklik görünür pencerenin `fit` oranına büyür, fiyat paneli en az `pmin` px kalır,
    üst sınır `hmax` px."""
    comp = _component()
    args = dict(payload)
    args.update({"draws": draws or [], "alerts": alerts or [], "type": chart_type,
                 "height": int(height), "rev": int(rev), "light": bool(light), "ov": ov,
                 "fit": float(fit or 0), "hmax": int(hmax or 0), "pmin": int(pmin or 0)})
    if comp is None:
        html = open(_INDEX, encoding="utf-8").read() if os.path.isfile(_INDEX) else ""
        if html:
            html = html.replace("</head>", "<script>window.__PULSE_ARGS__=" +
                                json.dumps(args) + ";</script></head>")
            components.html(html, height=int(height) + 8, scrolling=False)
        return None
    return comp(key=key, default=None, **args)


# ======================================================================
# v5.75 — Stock Brief: „Price, zones & momentum“ mit ziehbaren Bereichen (Kurs / RSI / MACD / ganze Höhe)
# ======================================================================
#   Dieselbe Plotly-Figur wie vorher, aber in einer eigenen Komponente: Plotly in Streamlit lässt sich im Browser nicht
#   umbauen. plotly.min.js kommt aus dem installierten plotly-Paket (kein CDN). Zonen-Beschriftungen stehen rechts neben
#   dem Plot, Ausbruch / Retest suchen einen freien Platz neben den Kerzen. Höhen: localStorage pulse-sbchart-v1.
_SBC_HTML = r"""<!doctype html><html><head><meta charset="utf-8"><meta name="pulse-sbchart" content="1">
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
html,body{margin:0;background:transparent;overflow:hidden;font-family:"Source Sans","Source Sans Pro",-apple-system,sans-serif;
 -webkit-user-select:none;user-select:none;-webkit-touch-callout:none}
#box{position:relative;width:100%}
#ov{position:absolute;left:0;top:0;pointer-events:none;overflow:visible}
.g{position:absolute;left:0;height:22px;display:flex;align-items:center;justify-content:center;cursor:row-resize;
 touch-action:none;z-index:5}
.g::before{content:"";position:absolute;left:0;right:0;top:50%;height:1px;background:#23272E}
.g i{position:relative;width:40px;height:10px;border-radius:5px;background:#15181D;border:1px solid #343A44;
 display:flex;align-items:center;justify-content:center;gap:5px;box-sizing:border-box}
.g i::before,.g i::after{content:"";width:3px;height:3px;border-radius:50%;background:#8D96A5}
.g:hover i,.g.on i{border-color:#5B8CFF;background:#1B2130}
.g:hover::before,.g.on::before{background:#5B8CFF}
#gb{cursor:ns-resize;height:16px}#gb::before{display:none}
#gb i{width:54px;height:4px;border:0;border-radius:2px;background:#3A404A}#gb i::before,#gb i::after{display:none}
#gb:hover i,#gb.on i{background:#5B8CFF}
</style></head><body><div id="box"><div id="p"></div><svg id="ov"></svg>
<div class="g" id="g1" title="Drag: RSI height · double tap: reset"><i></i></div>
<div class="g" id="g2" title="Drag: MACD height · double tap: reset"><i></i></div>
<div class="g" id="gb" title="Drag: chart height · double tap: reset"><i></i></div></div>
<script>
"use strict";
var KEY="pulse-sbchart-v1", DEF={t:660,r:92,m:112}, U=null;
function clamp(v,a,b){ return Math.max(a,Math.min(b,v)); }
function norm(u){ var o={}; for(var k in DEF){ var v=u&&u[k]; o[k]=(typeof v==="number"&&isFinite(v))?v:DEF[k]; }
  o.t=clamp(o.t,380,1500); o.r=clamp(o.r,40,o.t-320); o.m=clamp(o.m,40,o.t-240-o.r); return o; }
try{ U=JSON.parse(localStorage.getItem(KEY)||"null"); }catch(e){}
U=norm(U);
function save(){ try{ localStorage.setItem(KEY,JSON.stringify(U)); }catch(e){} }
function send(t,d){ window.parent.postMessage(Object.assign({isStreamlitMessage:true,type:t},d||{}),"*"); }
var lastH=0;
function frameH(){ var h=U.t+18; if(h!==lastH){ lastH=h; send("streamlit:setFrameHeight",{height:h}); } }
/* Daten kommen, bevor plotly.min.js geladen ist → früh zuhören, später zeichnen */
var IN=null, onIn=null;
window.addEventListener("message",function(e){ var d=e.data;
  if(d&&d.type==="streamlit:render"&&d.args&&d.args.fig){ IN=d.args; if(onIn) onIn(); } });
send("streamlit:componentReady",{apiVersion:1}); frameH();
</script><script src="plotly.min.js"></script><script>
"use strict";
var P=document.getElementById("p"), OV=document.getElementById("ov"), A=null, F=null, M=null, busy=false, again=false;
var MT=30, MB=24, GAP=24, NS="http://www.w3.org/2000/svg";
var cx=document.createElement("canvas").getContext("2d");
function tw(s,f){ cx.font=f; return cx.measureText(s).width; }
function geo(){
  var W=document.documentElement.clientWidth||600, small=W<520, fs=small?10:11, f="700 "+fs+"px sans-serif";
  var tk=clamp(tw(M.tag,"700 11px sans-serif")+12,44,90), lw=0;
  M.zones.forEach(function(z){ lw=Math.max(lw,tw(small?z.s:z.t,f)); });
  var R=Math.round(tk+10+(lw?lw+14:52)), H=U.t-MT-MB, hp=H-U.r-U.m-2*GAP;
  return {W:W,small:small,fs:fs,f:f,tk:tk,R:R,PW:W-6-R,H:H,hp:hp,yr:MT+hp+GAP,ym:MT+hp+GAP+U.r+GAP};
}
function py(g,v){ return MT+(M.ymax-v)/(M.ymax-M.ymin)*g.hp; }
/* Ausbruch / Retest: nur ein kleiner Pfeil über / unter der Kerze (nie auf Kerzen oder Linien); der Name steht oben neben
   der Legende */
function events(g){
  var n=M.hi.length, bw=g.PW/n, hw=6, hh=6, used=[];
  return M.events.map(function(e){
    var c=(e.i+.5)*bw, a=clamp(Math.floor((c-hw)/bw),0,n-1), b=clamp(Math.floor((c+hw)/bw),0,n-1), d=e.up?-1:1;
    var y=e.up?1e9:-1e9;
    for(var k=a;k<=b;k++) y=e.up?Math.min(y,py(g,M.hi[k])):Math.max(y,py(g,M.lo[k]));
    y+=d*(hh+3);
    function hit(){ for(var k=a;k<=b;k++) for(var q=0;q<M.lines.length;q++){ var v=M.lines[q][k];
        if(v!=null&&Math.abs(py(g,v)-y)<hh+3) return true; }
      return used.some(function(o){ return Math.abs(o[0]-c)<2*hw&&Math.abs(o[1]-y)<2*hh; }); }
    for(var t=0;t<40&&hit();t++) y+=d*2;
    y=clamp(y,MT+hh,MT+g.hp-hh); used.push([c,y]);
    return {x:M.x[e.i],y:M.ymax-(y-MT)/g.hp*(M.ymax-M.ymin),xref:"x",yref:"y",text:e.up?"▼":"▲",showarrow:false,
      font:{size:12,color:e.color},xanchor:"center",yanchor:"middle"};
  });
}
function layout(){
  var g=geo(), T=U.t, B=MB, y=function(a,b){ return [clamp(1-(b-MT)/g.H,0,1),clamp(1-(a-MT)/g.H,0,1)]; };
  var l=F.layout; l.height=T; l.width=g.W; l.autosize=false; l.margin={l:6,r:g.R,t:MT,b:B};
  l.yaxis.domain=y(MT,MT+g.hp); l.yaxis2.domain=y(g.yr,g.yr+U.r); l.yaxis3.domain=y(g.ym,g.ym+U.m);
  l.annotations=events(g).concat([{x:1,xref:"x domain",y:M.last,yref:"y",text:"<b>"+M.tag+"</b>",showarrow:false,
    xanchor:"left",font:{size:11,color:"#0A0B0D"},bgcolor:"#ECEEF1",borderpad:3}]);
  return g;
}
function el(t,a,s){ var e=document.createElementNS(NS,t); for(var k in a) e.setAttribute(k,a[k]); if(s!=null) e.textContent=s;
  OV.appendChild(e); return e; }
function overlay(g){
  OV.innerHTML=""; OV.setAttribute("width",g.W); OV.setAttribute("height",U.t);
  var x0=6+g.PW+g.tk, bh=g.small?16:18, lo=MT+bh/2, hi=MT+g.hp-bh/2;
  var L=M.zones.map(function(z){ var y=clamp(py(g,z.y),MT,MT+g.hp); return {z:z,y0:y,y:y}; }).sort(function(a,b){ return a.y0-b.y0; });
  L.forEach(function(a,k){ a.y=Math.max(a.y,k?L[k-1].y+bh+3:lo); });
  for(var k=L.length-1;k>=0;k--) L[k].y=Math.min(L[k].y,k<L.length-1?L[k+1].y-bh-3:hi);
  L.forEach(function(a){
    var t=g.small?a.z.s:a.z.t, w=tw(t,g.f)+10;
    el("path",{d:"M"+(x0-3)+" "+a.y0+"L"+(x0+2)+" "+a.y0+"L"+(x0+7)+" "+a.y,stroke:a.z.color,fill:"none","stroke-width":1,opacity:.75});
    el("rect",{x:x0+7,y:a.y-bh/2,width:w,height:bh,rx:5,fill:"#0D0F12",stroke:a.z.color,"stroke-opacity":.55});
    el("text",{x:x0+12,y:a.y+g.fs*.36,fill:a.z.color,"font-size":g.fs,"font-weight":700,"font-family":"sans-serif"},t);
  });
  M.panes.forEach(function(p,k){ var y=k?g.ym:g.yr;
    el("text",{x:x0+7,y:y+11,fill:p.color,"font-size":g.fs,"font-weight":700,"font-family":"sans-serif"},p.name);
    if(p.val&&(k?U.m:U.r)>=30)
      el("text",{x:x0+7,y:y+26,fill:"#C4CAD4","font-size":g.fs+1,"font-weight":700,"font-family":"sans-serif"},p.val);
  });
  var ex=g.W-6, ef="700 "+(g.small?10:11)+"px sans-serif";
  M.events.slice().reverse().forEach(function(e){ var t=(e.up?"▼ ":"▲ ")+e.text, w=tw(t,ef);
    el("text",{x:ex-w,y:25,fill:e.color,"font-size":g.small?10:11,"font-weight":700,"font-family":"sans-serif"},t); ex-=w+12; });
  [["g1",g.yr-GAP/2-11],["g2",g.ym-GAP/2-11]].forEach(function(q){ var e=document.getElementById(q[0]);
    e.style.top=q[1]+"px"; e.style.width=(6+g.PW)+"px"; });
  var b=document.getElementById("gb"); b.style.top=(U.t+1)+"px"; b.style.width=g.W+"px";
}
function render(){
  if(!F) return; if(busy){ again=true; return; }
  busy=true; frameH(); var g=layout(); overlay(g);
  Plotly.react(P,F.data,F.layout,{displayModeBar:false,doubleClick:"reset",scrollZoom:false,responsive:false}).then(done,done);
}
function done(){ busy=false; document.documentElement.classList.add("rdy"); if(again){ again=false; requestAnimationFrame(render); } }
onIn=function(){ if(!IN||IN.fig===A) return; A=IN.fig; F=JSON.parse(A); M=IN.meta; F.layout.uirevision=M.sym; render(); };
onIn();
var lw=0; window.addEventListener("resize",function(){ var w=document.documentElement.clientWidth; if(w!==lw){ lw=w; render(); } });
/* Griffe: g1 = RSI, g2 = MACD (Kurs gleicht aus), gb = ganze Höhe */
[["g1","r"],["g2","m"],["gb","t"]].forEach(function(q){
  var e=document.getElementById(q[0]), d=null, tap=0;
  e.addEventListener("pointerdown",function(ev){ d={y:ev.clientY,u:Object.assign({},U),mv:false}; e.classList.add("on");
    try{ e.setPointerCapture(ev.pointerId); }catch(x){} ev.preventDefault(); });
  e.addEventListener("pointermove",function(ev){ if(!d) return; var dy=ev.clientY-d.y; if(Math.abs(dy)>3) d.mv=true;
    if(!d.mv) return; var u=Object.assign({},d.u);
    if(q[1]==="r") u.r=clamp(d.u.r-dy,40,d.u.t-280-d.u.m);
    else if(q[1]==="m") u.m=clamp(d.u.m-dy,40,d.u.t-280-d.u.r);
    else u.t=clamp(d.u.t+dy,Math.max(380,d.u.r+d.u.m+280),1500);
    U=norm(u); render(); });
  function up(){ if(!d) return; var mv=d.mv, n=Date.now(); d=null; e.classList.remove("on");
    if(mv){ save(); return; }
    if(n-tap<420){ tap=0; U=norm(q[1]==="t"?null:Object.assign({},U,q[1]==="r"?{r:DEF.r}:{m:DEF.m})); save(); render(); } else tap=n; }
  e.addEventListener("pointerup",up); e.addEventListener("pointercancel",up);
});
</script></body></html>
"""
_SBC_H = _hl.sha1(_SBC_HTML.encode("utf-8")).hexdigest()[:10]


@st.cache_resource(show_spinner=False)
def _sbc_component(h=None):
    try:
        import shutil

        import plotly
        js = os.path.join(os.path.dirname(plotly.__file__), "package_data", "plotly.min.js")
        d = os.path.join(tempfile.gettempdir(), "pulse_sbchart_%s_%s" % (_SBC_H, plotly.__version__))
        os.makedirs(d, exist_ok=True)
        dst = os.path.join(d, "plotly.min.js")
        if not os.path.isfile(dst) or os.path.getsize(dst) != os.path.getsize(js):
            shutil.copyfile(js, dst + ".tmp%d" % os.getpid())
            os.replace(dst + ".tmp%d" % os.getpid(), dst)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(_SBC_HTML)
        return components.declare_component("pulse_sbchart_" + _SBC_H, path=d)
    except Exception:
        return None


def brief_chart(fig, meta, key="sb_chart"):
    """True = gezeichnet; False = Aufrufer zeigt die normale Plotly-Figur."""
    comp = _sbc_component(_SBC_H)
    if comp is None:
        return False
    try:
        comp(key=key, default=None, fig=fig.to_json(), meta=meta)
        return True
    except Exception:
        return False


# ----------------------------------------------------------------------
# Alarmlar
# ----------------------------------------------------------------------
def check_alerts(alerts, df, lookback=3):
    """Son barlara bakarak tetiklenen alarmları işaretler; tetiklenenleri döndürür."""
    if not alerts or df is None or len(df) < 2:
        return []
    c = df["Close"].tail(lookback + 1).to_numpy(float)
    hi = df["High"].tail(lookback + 1).to_numpy(float)
    lo = df["Low"].tail(lookback + 1).to_numpy(float)
    fired = []
    for a in alerts:
        if a.get("triggered"):
            continue
        p = float(a.get("price", 0))
        cond, hit = a.get("cond", "cross"), False
        for i in range(1, len(c)):
            prev, cur = c[i - 1], c[i]
            if cond == "above":
                hit = hi[i] >= p
            elif cond == "below":
                hit = lo[i] <= p
            elif cond == "cross_up":
                hit = prev < p <= cur
            elif cond == "cross_dn":
                hit = prev > p >= cur
            else:
                hit = (prev < p <= cur) or (prev > p >= cur)
            if hit:
                break
        if hit:
            a["triggered"] = True
            a["at"] = str(df.index[-1])[:16]
            fired.append(a)
    return fired


def alert_text(a):
    return "Price %s %s" % (CONDS.get(a.get("cond"), ""), en.fmt_num(a.get("price"), 2))
