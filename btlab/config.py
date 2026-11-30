"""Ayarlar: varsayılanlar, seçenekler (arayüz yalnız bu listelerden seçtirir — kaba ızgara = daha az overfitting),
normalleştirme, iki çalıştırma arasındaki fark ve çalıştırma kimliği."""
import copy
import hashlib
import json

STRATEGIES = {   # anahtar: (görünen ad, desteklenen yönler)
    "ai": ("Pattern breakout", ("long",)),
    "donchian2": ("Double Donchian", ("long", "short")),
    "flag": ("Flag", ("long",)),
    "ichimoku": ("Ichimoku Kumo breakout", ("long", "short")),
    "wavetrend": ("WaveTrend", ("long",)),
    "divergence": ("Divergence", ("long", "short")),
}
STRAT_ORDER = ("donchian2", "ai", "flag", "ichimoku", "wavetrend", "divergence")
STRAT_DIR = {"donchian2": "long", "ai": "long", "flag": "long", "ichimoku": "both", "wavetrend": "long",
             "divergence": "both"}           # Pulse botundaki yönler (Double Donchian: yalnız long tarafı)

UNIVERSES = {
    "sp500": "S&P 500",
    "ndx100": "Nasdaq-100",
    "r2000": "Russell 2000",
    "pulse175": "Pulse 175 (US large caps)",
    "btc": "Bitcoin",
    "crypto": "Crypto majors (BTC, ETH, SOL, XRP, BNB)",
    "custom": "Custom list",
}
YEARS = (1, 2, 3, 5, 7, 10)
HOLDOUT = (0, 10, 20, 30)
DIRECTIONS = {"both": "Long + short", "long": "Long only", "short": "Short only"}

# Strateji parametreleri — yalnız birkaç anlamlı kademe (ilk değer = Pulse varsayılanı DEĞİL olabilir; varsayılan
# engine.strat_params'tan gelir, burada sadece seçilebilir değerler var)
PARAM_OPTS = {
    "donchian2": {"n_trend": (60, 120, 200, 250), "n_entry": (10, 20, 55), "n_exit": (10, 20, 55)},
    "flag": {"vol_x": (1.2, 1.5, 2.0), "tp1_r": (1.5, 2.0, 3.0), "flag_max": (10, 15, 20)},
    "wavetrend": {"os": (45, 53, 60), "vol_x": (1.0, 1.2, 1.5)},
    "divergence": {"min_n": (2, 3, 4), "risk_atr": (2.0, 3.0, 4.0), "tp1_r": (1.0, 1.5, 2.0), "tp2_r": (2.0, 3.0, 4.0)},
    "ichimoku": {"preset": ("market", "9/26/52", "10/30/60", "20/60/120"), "bounce": (1, 0), "max_atr": (1.5, 2.0, 3.0)},
    "ai": {"min_rr": (1.0, 1.5, 2.0)},
}
PARAM_DEFAULTS = {   # Pulse botundaki değerler (v5.15)
    "donchian2": {"n_trend": 120, "n_entry": 20, "n_exit": 20},
    "flag": {"vol_x": 1.5, "tp1_r": 2.0, "flag_max": 15},
    "wavetrend": {"os": 53, "vol_x": 1.2},
    "divergence": {"min_n": 3, "risk_atr": 3.0, "tp1_r": 1.5, "tp2_r": 3.0},
    "ichimoku": {"preset": "market", "bounce": 1, "max_atr": 2.0},
    "ai": {"min_rr": 1.5},
}
PARAM_LABELS = {
    "n_trend": "Trend channel (days)", "n_entry": "Entry channel (days)", "n_exit": "Exit channel (days)",
    "vol_x": "Volume vs. 20-day average (×)", "tp1_r": "TP1 (R)", "flag_max": "Max. flag length (days)",
    "os": "Oversold level (−)", "min_n": "Min. indicators with divergence", "risk_atr": "Max. risk (× ATR)",
    "tp2_r": "TP2 (R)", "preset": "Tenkan / Kijun / Senkou", "bounce": "Kijun bounce as 2nd entry",
    "max_atr": "Max. distance to Kijun (× ATR)", "min_rr": "Min. reward / risk",
}
PRESET_LABELS = {"market": "Pulse bot (BTC 10/30/60, others 9/26/52)", "9/26/52": "9 / 26 / 52",
                 "10/30/60": "10 / 30 / 60", "20/60/120": "20 / 60 / 120"}

FILTER_OPTS = {
    "trend_long": {"off": "Off", "sma200": "Longs only while the index is above its SMA200",
                   "sma200_band": "Longs only above SMA200 (2 % band, 3-day confirmation)"},
    "trend_short": {"off": "Off", "sma200": "Shorts only while the index is below its SMA200",
                    "sma200_band": "Shorts only below SMA200 (2 % band, 3-day confirmation)"},
    "vol": {"off": "Off", "calm": "Only calm markets (VIX < 20)", "elevated": "Only VIX ≥ 20",
            "no_stress": "No entries at VIX > 30"},
    "panic": {"off": "Off", "on": "No new shorts in panic phases (index < SMA200, VIX > 30, rebound ≥ 5 %)"},
    "breadth": {"off": "Off", "on": "Longs only if > 50 % of the universe is above SMA200 (shorts < 50 %)"},
    "chop": {"off": "Off", "er": "No entries in choppy markets (index efficiency ratio 100 d < 0.10)"},
    "gap": {"off": "Off", "atr1": "Skip the entry if the open gaps more than 1 × ATR"},
    "stock_trend": {"off": "Off", "sma200": "Longs only above the stock's own SMA200 (shorts below)"},
}
FILTER_LABELS = {"trend_long": "Trend filter · longs", "trend_short": "Trend filter · shorts",
                 "vol": "Volatility filter", "panic": "Panic filter (shorts)", "breadth": "Market breadth",
                 "chop": "Sideways / choppy filter", "gap": "Gap filter (entry)", "stock_trend": "Stock trend"}
EXIT_OPTS = {
    "stop": {"strategy": "Strategy default", "atr1.5": "1.5 × ATR", "atr2": "2 × ATR", "atr3": "3 × ATR",
             "pct5": "5 %", "pct8": "8 %", "pct10": "10 %"},
    "target": {"strategy": "Strategy default", "r1.5": "1.5 R (whole position)", "r2": "2 R (whole position)",
               "r3": "3 R (whole position)", "none": "No target"},
    "trail": {"strategy": "Strategy default", "atr2": "2 × ATR from entry", "atr3": "3 × ATR from entry",
              "atr5": "5 × ATR from entry", "atr10": "10 × ATR from entry", "none": "No trailing stop"},
    "time": {0: "No time stop", 10: "10 days", 20: "20 days", 40: "40 days", 60: "60 days"},
}
EXIT_LABELS = {"stop": "Stop-loss", "target": "Take-profit", "trail": "Trailing stop", "time": "Time stop"}
SIZING_OPTS = {
    "amount": (5000, 10000, 20000),
    "volscale": {"off": "Off — full amount on every trade",
                 "on": "Smaller positions in high volatility (invest × min(1, 20 / VIX), rest stays cash)"},
}
COST_OPTS = {"comm": (0.0, 0.05, 0.10, 0.20), "slip": (0.0, 0.05, 0.10, 0.25)}

DEFAULTS = {
    "strategy": "donchian2",
    "params": {},
    "universe": "sp500",
    "tickers": [],
    "years": 5,
    "holdout": 20,
    "direction": "auto",
    "filters": {k: "off" for k in FILTER_OPTS},
    "exits": {"stop": "strategy", "target": "strategy", "trail": "strategy", "time": 0},
    "sizing": {"amount": 10000, "volscale": "off"},
    "costs": {"comm": 0.10, "slip": 0.05},
}


def strat_label(key):
    return STRATEGIES.get(key, (key,))[0]


def default_cfg(**over):
    c = copy.deepcopy(DEFAULTS)
    for k, v in over.items():
        c[k] = copy.deepcopy(v)
    return normalize(c)


def normalize(cfg):
    """Eksik alanları doldur, bilinmeyen seçenekleri varsayılana çek, parametreleri stratejinin değerleriyle tamamla."""
    c = copy.deepcopy(DEFAULTS)
    cfg = copy.deepcopy(cfg or {})
    for k in ("strategy", "universe", "years", "holdout", "direction"):
        if k in cfg:
            c[k] = cfg[k]
    if c["strategy"] not in STRATEGIES:
        c["strategy"] = DEFAULTS["strategy"]
    if c["universe"] not in UNIVERSES:
        c["universe"] = DEFAULTS["universe"]
    c["years"] = int(c["years"]) if int(c["years"]) in YEARS else DEFAULTS["years"]
    c["holdout"] = int(c["holdout"]) if int(c["holdout"]) in HOLDOUT else DEFAULTS["holdout"]
    sides = STRATEGIES[c["strategy"]][1]
    if c["direction"] not in DIRECTIONS or (c["direction"] != "long" and "short" not in sides):
        c["direction"] = STRAT_DIR[c["strategy"]]
    c["tickers"] = clean_tickers(cfg.get("tickers") or []) if c["universe"] == "custom" else []
    p = dict(PARAM_DEFAULTS.get(c["strategy"], {}))
    for k, v in (cfg.get("params") or {}).items():
        if k in PARAM_OPTS.get(c["strategy"], {}) and v in PARAM_OPTS[c["strategy"]][k]:
            p[k] = v
    c["params"] = p
    for grp, opts in (("filters", FILTER_OPTS), ("exits", EXIT_OPTS)):
        src = cfg.get(grp) or {}
        for k, o in opts.items():
            v = src.get(k, c[grp][k])
            if k == "time":
                try:
                    v = int(v)
                except (TypeError, ValueError):
                    v = 0
            c[grp][k] = v if v in o else c[grp][k]
    s = cfg.get("sizing") or {}
    c["sizing"]["amount"] = float(s.get("amount", 10000) or 10000)
    c["sizing"]["volscale"] = s.get("volscale", "off") if s.get("volscale", "off") in SIZING_OPTS["volscale"] else "off"
    k_ = cfg.get("costs") or {}
    c["costs"]["comm"] = float(k_.get("comm", 0.10))
    c["costs"]["slip"] = float(k_.get("slip", 0.05))
    return c


def clean_tickers(lst):
    out = []
    for t in lst:
        t = str(t).strip().upper().replace(".", "-")
        if t and len(t) <= 12 and all(ch.isalnum() or ch in "-=^" for ch in t) and t not in out:
            out.append(t)
    return out[:300]


def flatten(cfg, prefix=""):
    out = {}
    for k, v in cfg.items():
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            out.update(flatten(v, key + "."))
        elif isinstance(v, (list, tuple)):
            out[key] = ",".join(str(x) for x in v)
        else:
            out[key] = v
    return out


def diff(parent, child):
    """[(anahtar, eski, yeni)] — normalleştirilmiş iki ayar arasındaki tüm farklar. Strateji değişirse parametre farkları
    sayılmaz (tek değişiklik = strateji)."""
    a, b = flatten(normalize(parent)), flatten(normalize(child))
    if a.get("strategy") != b.get("strategy"):
        a = {k: v for k, v in a.items() if not k.startswith("params.")}
        b = {k: v for k, v in b.items() if not k.startswith("params.")}
    keys = sorted(set(a) | set(b))
    return [(k, a.get(k), b.get(k)) for k in keys if a.get(k) != b.get(k)]


def describe(key, old, new):
    return f"{nice_key(key)}: {nice_val(key, old)} → {nice_val(key, new)}"


def nice_key(key):
    grp, _, k = key.partition(".")
    if grp == "filters":
        return FILTER_LABELS.get(k, k)
    if grp == "exits":
        return EXIT_LABELS.get(k, k)
    if grp == "params":
        return PARAM_LABELS.get(k, k)
    return {"strategy": "Strategy", "universe": "Universe", "years": "Lookback (years)", "holdout": "Hold-out (%)",
            "direction": "Direction", "tickers": "Tickers", "sizing.amount": "Amount per trade",
            "sizing.volscale": "Volatility sizing",
            "costs.comm": "Commission (%)", "costs.slip": "Slippage (%)"}.get(key, key)


def nice_val(key, v):
    grp, _, k = key.partition(".")
    if grp == "filters":
        return FILTER_OPTS.get(k, {}).get(v, v)
    if grp == "exits":
        return EXIT_OPTS.get(k, {}).get(v, v)
    if key == "strategy":
        return strat_label(v)
    if key == "universe":
        return UNIVERSES.get(v, v)
    if key == "direction":
        return DIRECTIONS.get(v, v)
    if key == "params.preset":
        return PRESET_LABELS.get(v, v)
    if key == "sizing.volscale":
        return SIZING_OPTS["volscale"].get(v, v)
    return v


def cfg_hash(cfg):
    s = json.dumps(normalize(cfg), sort_keys=True, default=str)
    return hashlib.sha1(s.encode("utf-8")).hexdigest()[:6]


def summary(cfg):
    """Tek satırlık özet (ledger / notlar için)."""
    c = normalize(cfg)
    on = [f"{FILTER_LABELS[k]}={v}" for k, v in c["filters"].items() if v != "off"]
    ex = [f"{EXIT_LABELS[k]}={v}" for k, v in c["exits"].items() if v not in ("strategy", 0)]
    p = ", ".join(f"{k}={v}" for k, v in c["params"].items())
    return (f"{strat_label(c['strategy'])} · {UNIVERSES[c['universe']]} · {c['years']}y · hold-out {c['holdout']} % · "
            f"{c['direction']} · params [{p}] · filters [{', '.join(on) or 'none'}] · exits [{', '.join(ex) or 'strategy'}]")
