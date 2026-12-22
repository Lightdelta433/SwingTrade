"""
========================================================================
 HESAPLAMA MOTORU  (engine.py)  —  v3
========================================================================
İndikatörler, düzenlenebilir filtre motoru (swing tarayıcı), piyasa
rejimi ve backtest. Ağ erişimi ve Streamlit İÇERMEZ — saf hesaplama.

Filtre koşulu (dict) — Short Term filtresi ve Backtest ek koşulları
aynı yapıyı kullanır:
    {"Aktif": True, "Gösterge": "RSI (14)", "Koşul": "≥",
     "Karşılaştır": "Sayı" | <başka gösterge adı>, "Değer": 40.0}

Yeni bir indikatör eklemek için INDICATORS sözlüğüne bir satır ekle;
filtre editörü, arama ve backtest onu otomatik olarak tanır.
========================================================================
"""

import bisect
import re

import numpy as np
import pandas as pd

ENGINE_VERSION = "5.75"
NAN = float("nan")


# ======================================================================
# Biçim yardımcısı (Türkçe sayı)
# ======================================================================
def fmt_num(v, dec=None):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return str(v)
    if v != v:
        return "—"
    if dec is None:
        if abs(v - round(v)) < 1e-9:
            dec = 0
        elif abs(v * 10 - round(v * 10)) < 1e-9:
            dec = 1
        else:
            dec = 2
    return f"{v:,.{dec}f}"


def _last(s):
    try:
        v = s.iloc[-1]
        return float(v) if pd.notna(v) else NAN
    except Exception:
        return NAN


def _ok(x):
    return x == x and x is not None


# ======================================================================
# Temel indikatör serileri
# ======================================================================
def sma(s, n):
    n = int(n)
    return s.rolling(n, min_periods=n).mean()


def ema(s, n):
    n = int(n)
    return s.ewm(span=n, adjust=False, min_periods=n).mean()


def rsi(close, n=14):
    n = int(n)
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    out = 100 - 100 / (1 + up / dn.replace(0, np.nan))
    return out.where(~((dn == 0) & up.notna()), 100.0)


def stoch_k(df, n=14):
    n = int(n)
    hh = df["High"].rolling(n, min_periods=n).max()
    ll = df["Low"].rolling(n, min_periods=n).min()
    return (df["Close"] - ll) / (hh - ll).replace(0, np.nan) * 100


def williams_r(df, n=14):
    n = int(n)
    hh = df["High"].rolling(n, min_periods=n).max()
    ll = df["Low"].rolling(n, min_periods=n).min()
    return (hh - df["Close"]) / (hh - ll).replace(0, np.nan) * -100


def cci(df, n=20):
    n = int(n)
    tp = (df["High"] + df["Low"] + df["Close"]) / 3
    ma = tp.rolling(n, min_periods=n).mean()
    md = tp.rolling(n, min_periods=n).apply(lambda x: np.mean(np.abs(x - x.mean())), raw=True)
    return (tp - ma) / (0.015 * md.replace(0, np.nan))


def mfi(df, n=14):
    n = int(n)
    tp = (df["High"] + df["Low"] + df["Close"]) / 3
    mf = tp * df["Volume"].astype(float)
    up = mf.where(tp > tp.shift(), 0.0)
    dn = mf.where(tp < tp.shift(), 0.0)
    r = up.rolling(n, min_periods=n).sum() / dn.rolling(n, min_periods=n).sum().replace(0, np.nan)
    return 100 - 100 / (1 + r)


def macd(close, f=12, s=26, sig=9):
    line = close.ewm(span=f, adjust=False).mean() - close.ewm(span=s, adjust=False).mean()
    signal = line.ewm(span=sig, adjust=False).mean()
    return line, signal, line - signal


def atr(df, n=14):
    n = int(n)
    pc = df["Close"].shift()
    tr = pd.concat([df["High"] - df["Low"], (df["High"] - pc).abs(), (df["Low"] - pc).abs()],
                   axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()


def boll_pctb(close, n=20, k=2.0):
    m = sma(close, n)
    sd = close.rolling(int(n), min_periods=int(n)).std()
    up, lo = m + k * sd, m - k * sd
    return (close - lo) / (up - lo).replace(0, np.nan)


def relvol(df, n=20):
    v = df["Volume"].astype(float)
    return v / v.rolling(int(n), min_periods=int(n)).mean().replace(0, np.nan)


def pct_ret(close, n):
    return (close / close.shift(int(n)) - 1) * 100


def _bench_rs(df, ctx, n=63):
    b = ctx.get("bench") if ctx else None
    if b is None or len(b) == 0:
        return pd.Series(np.nan, index=df.index)
    b = b.reindex(df.index.union(b.index)).ffill().reindex(df.index)
    return pct_ret(df["Close"], n) - pct_ret(b, n)


def _const(df, v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        v = NAN
    return pd.Series(v, index=df.index, dtype=float)


# ======================================================================
# İNDİKATÖR KATALOĞU — filtre editörü, arama ve backtest buradan okur
#   kind: price | osc | pct | ratio | days  (değer biçimlendirme için)
# ======================================================================
INDICATORS = {
    "Price": {"fn": lambda df, ctx: df["Close"], "group": "Price", "kind": "price",
              "desc": "Last closing price."},
    "SMA 20": {"fn": lambda df, ctx: sma(df["Close"], 20), "group": "Trend", "kind": "price",
               "desc": "20-day simple moving average — short-term trend."},
    "SMA 50": {"fn": lambda df, ctx: sma(df["Close"], 50), "group": "Trend", "kind": "price",
               "desc": "50-day simple moving average — the medium-term trend swing traders watch most."},
    "SMA 200": {"fn": lambda df, ctx: sma(df["Close"], 200), "group": "Trend", "kind": "price",
                "desc": "200-day average — price above it is considered a long-term bull regime."},
    "EMA 20": {"fn": lambda df, ctx: ema(df["Close"], 20), "group": "Trend", "kind": "price",
               "desc": "20-day exponential average — gives more weight to recent prices."},
    "EMA 50": {"fn": lambda df, ctx: ema(df["Close"], 50), "group": "Trend", "kind": "price",
               "desc": "50-day exponential average."},
    "RSI (14)": {"fn": lambda df, ctx: rsi(df["Close"], 14), "group": "Momentum", "kind": "osc",
                 "desc": "Relative Strength Index (0–100). Above 70 overbought, below 30 oversold; "
                         "the 40–60 band points to a pullback within a trend."},
    "Stochastic %K (14)": {"fn": lambda df, ctx: stoch_k(df, 14), "group": "Momentum", "kind": "osc",
                          "desc": "Where the close sits in the last 14-day range (0–100). Above 80 overbought, "
                                  "below 20 oversold."},
    "Williams %R (14)": {"fn": lambda df, ctx: williams_r(df, 14), "group": "Momentum", "kind": "osc",
                         "desc": "Between −100 and 0. Above −20 overbought, below −80 oversold."},
    "CCI (20)": {"fn": lambda df, ctx: cci(df, 20), "group": "Momentum", "kind": "osc",
                 "desc": "Commodity Channel Index. Above +100 strong uptrend, below −100 strong downtrend."},
    "MFI (14)": {"fn": lambda df, ctx: mfi(df, 14), "group": "Volume", "kind": "osc",
                 "desc": "Money Flow Index — volume-weighted RSI (0–100). Above 80 overbought, below 20 oversold."},
    "MACD line": {"fn": lambda df, ctx: macd(df["Close"])[0], "group": "Momentum", "kind": "price",
                     "desc": "EMA 12 − EMA 26. Above zero is upward momentum."},
    "MACD signal": {"fn": lambda df, ctx: macd(df["Close"])[1], "group": "Momentum", "kind": "price",
                    "desc": "9-day exponential average of the MACD line."},
    "MACD histogram": {"fn": lambda df, ctx: macd(df["Close"])[2], "group": "Momentum", "kind": "price",
                       "desc": "MACD − signal. Crossing above zero shows buying momentum starting."},
    "Bollinger %B (20,2)": {"fn": lambda df, ctx: boll_pctb(df["Close"]), "group": "Volatility", "kind": "ratio",
                            "desc": "Where price sits inside the Bollinger band: 0 lower band, 1 upper band. "
                                    "Below 0 oversold, above 1 overbought."},
    "ATR % (14)": {"fn": lambda df, ctx: atr(df, 14) / df["Close"] * 100, "group": "Volatility", "kind": "pct",
                   "desc": "Average true range as a share of price — a measure of daily volatility."},
    "Relative volume (20d)": {"fn": lambda df, ctx: relvol(df, 20), "group": "Volume", "kind": "ratio",
                           "desc": "Today's volume / 20-day average volume. Above 1.5 means strong interest."},
    "Daily change %": {"fn": lambda df, ctx: pct_ret(df["Close"], 1), "group": "Returns", "kind": "pct",
                         "desc": "Percent change on the last day."},
    "1W return %": {"fn": lambda df, ctx: pct_ret(df["Close"], 5), "group": "Returns", "kind": "pct",
                         "desc": "Return over the last 5 trading days."},
    "1M return %": {"fn": lambda df, ctx: pct_ret(df["Close"], 21), "group": "Returns", "kind": "pct",
                      "desc": "Return over the last 21 trading days (momentum)."},
    "3M return %": {"fn": lambda df, ctx: pct_ret(df["Close"], 63), "group": "Returns", "kind": "pct",
                      "desc": "Return over the last 63 trading days."},
    "Distance to 52W high %": {"fn": lambda df, ctx: (df["Close"] / df["High"].rolling(252, min_periods=20).max() - 1) * 100,
                              "group": "Trend", "kind": "pct",
                              "desc": "Distance from the 52-week high in percent (0 = at the high, −10 = 10% below it)."},
    "Relative strength vs SPY (3M)": {"fn": lambda df, ctx: _bench_rs(df, ctx, 63), "group": "Relative strength", "kind": "pct",
                                 "desc": "Stock return over the last 3 months − S&P 500 (SPY) return (points). "
                                         "Positive means stronger than the index."},
    "Days to earnings": {"fn": lambda df, ctx: _const(df, (ctx or {}).get("earn_days", NAN)),
                            "group": "Calendar", "kind": "days",
                            "desc": "Days until the next earnings report (empty if no data)."},
}
IND_NAMES = list(INDICATORS)

ALIASES = {
    "rsi": "RSI (14)", "macd": "MACD histogram", "stoch": "Stochastic %K (14)",
    "stochastic": "Stochastic %K (14)", "bollinger": "Bollinger %B (20,2)", "boll": "Bollinger %B (20,2)",
    "atr": "ATR % (14)", "volatility": "ATR % (14)", "volatility": "ATR % (14)",
    "volume": "Relative volume (20d)", "volume": "Relative volume (20d)", "sma": "SMA 50", "ema": "EMA 20",
    "average": "SMA 50", "moving average": "SMA 50", "cci": "CCI (20)", "mfi": "MFI (14)",
    "williams": "Williams %R (14)", "momentum": "1M return %", "return": "1M return %",
    "balance sheet": "Days to earnings", "bilanco": "Days to earnings", "earnings": "Days to earnings",
    "relative strength": "Relative strength vs SPY (3M)", "relative strength": "Relative strength vs SPY (3M)",
    "rs": "Relative strength vs SPY (3M)", "peak": "Distance to 52W high %", "52": "Distance to 52W high %",
    "price": "Price", "price": "Price",
}


def find_indicators(q):
    """İsim eşleşmeleri önce, sonra takma adlar, en son grup eşleşmeleri."""
    q = (q or "").strip().lower()
    if len(q) < 2:
        return []
    out = []

    def add(n):
        if n not in out:
            out.append(n)

    for n in IND_NAMES:
        if q in n.lower():
            add(n)
    for k, v in ALIASES.items():
        if q in k or (len(k) >= 3 and k in q):
            add(v)
    for n in IND_NAMES:
        if q in INDICATORS[n]["group"].lower():
            add(n)
    return out[:8]


# Bilanço takvimi gerçek veriyle geldiğinde, pencerede (3 hafta) bilançosu
# olmayan hisseler bu değeri alır → "Bilançoya kalan gün > 10" koşulunu geçer.
EARN_FAR = 99.0


def fmt_ind_value(name, v):
    if v is None or v != v:
        return "no data"
    kind = INDICATORS.get(name, {}).get("kind", "price")
    if kind == "osc":
        return fmt_num(v, 1)
    if kind == "pct":
        return ("+" if v >= 0 else "−") + fmt_num(abs(v), 1) + "%"
    if kind == "ratio":
        return fmt_num(v, 2) + ("×" if "volume" in name.lower() else "")
    if kind == "days":
        return "3+ weeks" if v >= EARN_FAR else f"{int(round(v))} days"
    return fmt_num(v, 2)


# ======================================================================
# KOŞUL MOTORU
# ======================================================================
OPS = ["<", ">", "≤", "≥", "crosses above", "crosses below"]
NUM = "Number"
COMPARE_OPTIONS = [NUM] + IND_NAMES
COND_COLS = ["Active", "Indicator", "Condition", "Compare", "Value"]

DEFAULT_FILTER = [
    {"Active": True, "Indicator": "Price", "Condition": ">", "Compare": "SMA 50", "Value": 0.0},
    {"Active": True, "Indicator": "SMA 50", "Condition": ">", "Compare": "SMA 200", "Value": 0.0},
    {"Active": True, "Indicator": "RSI (14)", "Condition": "≥", "Compare": NUM, "Value": 40.0},
    {"Active": True, "Indicator": "RSI (14)", "Condition": "≤", "Compare": NUM, "Value": 60.0},
    {"Active": True, "Indicator": "Relative volume (20d)", "Condition": ">", "Compare": NUM, "Value": 1.5},
    {"Active": True, "Indicator": "Relative strength vs SPY (3M)", "Condition": ">", "Compare": NUM, "Value": 0.0},
]

# Bir indikatör filtreye/backtest'e eklendiğinde mantıklı varsayılan koşul
SUGGESTED = {
    "RSI (14)": (">", NUM, 50.0), "Stochastic %K (14)": ("<", NUM, 20.0),
    "Williams %R (14)": ("<", NUM, -80.0), "CCI (20)": (">", NUM, 100.0), "MFI (14)": ("<", NUM, 20.0),
    "MACD histogram": ("crosses above", NUM, 0.0), "MACD line": (">", "MACD signal", 0.0),
    "MACD signal": ("<", "MACD line", 0.0), "Bollinger %B (20,2)": ("<", NUM, 0.0),
    "ATR % (14)": ("<", NUM, 4.0), "Relative volume (20d)": (">", NUM, 1.5),
    "Daily change %": (">", NUM, 0.0), "1W return %": (">", NUM, 0.0),
    "1M return %": (">", NUM, 5.0), "3M return %": (">", NUM, 10.0),
    "Distance to 52W high %": (">", NUM, -10.0), "Relative strength vs SPY (3M)": (">", NUM, 0.0),
    "Days to earnings": (">", NUM, 10.0), "Price": (">", "SMA 50", 0.0),
    "SMA 20": ("<", "Price", 0.0), "SMA 50": (">", "SMA 200", 0.0), "SMA 200": ("<", "Price", 0.0),
    "EMA 20": ("<", "Price", 0.0), "EMA 50": ("<", "Price", 0.0),
}


def suggested_condition(name):
    op, cmp_, val = SUGGESTED.get(name, (">", NUM, 0.0))
    return {"Active": True, "Indicator": name, "Condition": op, "Compare": cmp_, "Value": float(val)}


def normalize_conds(rows):
    out = []
    for r in rows or []:
        try:
            if not isinstance(r, dict):
                continue
            g, k = r.get("Indicator"), r.get("Condition")
            c = r.get("Compare") or NUM
            if g not in INDICATORS or k not in OPS or (c != NUM and c not in INDICATORS):
                continue
            v = r.get("Value")
            try:
                v = float(v)
                if v != v:
                    v = 0.0
            except (TypeError, ValueError):
                v = 0.0
            a = r.get("Active")
            a = True if a is None or a != a else bool(a)
            out.append({"Active": a, "Indicator": g, "Condition": k, "Compare": c, "Value": v})
        except Exception:
            continue
    return out


def cond_text(c):
    rhs = c["Compare"] if c["Compare"] != NUM else fmt_num(c["Value"])
    return f'{c["Indicator"]} {c["Condition"]} {rhs}'


def needed(conds):
    s = set()
    for c in conds:
        s.add(c["Indicator"])
        if c["Compare"] != NUM:
            s.add(c["Compare"])
    return s


def compute_series(df, names, ctx=None):
    ctx = ctx or {}
    out = {}
    for n in names:
        if n in out or n not in INDICATORS:
            continue
        try:
            out[n] = INDICATORS[n]["fn"](df, ctx).astype(float)
        except Exception:
            out[n] = pd.Series(np.nan, index=df.index)
    return out


def _rhs(c, S, index):
    if c["Compare"] == NUM:
        return pd.Series(float(c["Value"]), index=index)
    return S[c["Compare"]]


def eval_series(c, S):
    """Koşulun her bar için doğru/yanlış serisi (backtest)."""
    L = S[c["Indicator"]]
    R = _rhs(c, S, L.index)
    op = c["Condition"]
    if op == "<":
        m = L < R
    elif op == ">":
        m = L > R
    elif op == "≤":
        m = L <= R
    elif op == "≥":
        m = L >= R
    elif op == "crosses above":
        m = (L.shift() < R.shift()) & (L >= R)
    else:
        m = (L.shift() > R.shift()) & (L <= R)
    valid = L.notna() & R.notna()
    if op in ("crosses above", "crosses below"):
        valid &= L.shift().notna() & R.shift().notna()
    return (m & valid).fillna(False).astype(bool)


def eval_last(c, S):
    """Son bar için (durum, sol değer, sağ değer). Veri yoksa durum None."""
    L = S[c["Indicator"]]
    R = _rhs(c, S, L.index)
    if len(L) < 2:
        return None, NAN, NAN
    l1, r1, l0, r0 = L.iloc[-1], R.iloc[-1], L.iloc[-2], R.iloc[-2]
    if pd.isna(l1) or pd.isna(r1):
        return None, float(l1) if pd.notna(l1) else NAN, float(r1) if pd.notna(r1) else NAN
    op = c["Condition"]
    if op == "<":
        ok = l1 < r1
    elif op == ">":
        ok = l1 > r1
    elif op == "≤":
        ok = l1 <= r1
    elif op == "≥":
        ok = l1 >= r1
    else:
        if pd.isna(l0) or pd.isna(r0):
            return None, float(l1), float(r1)
        ok = (l0 < r0 and l1 >= r1) if op == "crosses above" else (l0 > r0 and l1 <= r1)
    return bool(ok), float(l1), float(r1)


# ======================================================================
# SWING TARAYICI
# ======================================================================
SETUPS = ["Pullback", "Breakout", "Support bounce", "Momentum"]
BASE_NEEDS = ["Price", "SMA 50", "SMA 200", "EMA 20", "RSI (14)", "Relative volume (20d)",
              "1M return %", "Relative strength vs SPY (3M)", "Daily change %"]


def classify_setup(df, S):
    c = _last(S["Price"])
    o = float(df["Open"].iloc[-1])
    hi20 = float(df["High"].iloc[-21:-1].max()) if len(df) > 21 else NAN
    lo60 = float(df["Low"].iloc[-60:].min())
    rv, r = _last(S["Relative volume (20d)"]), _last(S["RSI (14)"])
    m1, e20, s50 = _last(S["1M return %"]), _last(S["EMA 20"]), _last(S["SMA 50"])
    if _ok(hi20) and c >= hi20 * 0.995 and (not _ok(rv) or rv >= 1.2):
        return "Breakout"
    if _ok(r) and _ok(m1) and r >= 60 and m1 >= 8:
        return "Momentum"
    if c <= lo60 * 1.06 and c > o:
        return "Support bounce"
    if _ok(s50) and _ok(e20) and c > s50 and abs(c / e20 - 1) <= 0.03:
        return "Pullback"
    return "Momentum" if (_ok(r) and r >= 55) else "Pullback"


def trade_levels(setup, df, S, a):
    """ATR(14) bazlı giriş bölgesi, stop ve hedef önerisi."""
    c = _last(S["Price"])
    if not _ok(a) or a <= 0:
        a = c * 0.02
    e20 = _last(S["EMA 20"])
    e20 = e20 if _ok(e20) else c
    lo20 = float(df["Low"].tail(20).min())
    if setup == "Breakout":
        lo, hi = c - 0.2 * a, c + 0.2 * a
        mid = (lo + hi) / 2
        stop, tgt = mid - 1.5 * a, mid + 3.5 * a
    elif setup == "Pullback":
        base = min(c, e20)
        lo, hi = base - 0.2 * a, base + 0.3 * a
        mid = (lo + hi) / 2
        stop, tgt = lo - 1.2 * a, mid + 3.0 * a
    elif setup == "Support bounce":
        lo, hi = c - 0.3 * a, c + 0.1 * a
        mid = (lo + hi) / 2
        stop, tgt = min(lo20 - 0.3 * a, mid - 1.0 * a), mid + 2.5 * a
    else:  # Momentum
        lo, hi = c - 0.4 * a, c
        mid = (lo + hi) / 2
        stop, tgt = mid - 1.6 * a, mid + 3.2 * a
    rr = (tgt - mid) / max(mid - stop, 1e-9)
    return {"entry_lo": lo, "entry_hi": hi, "mid": mid, "stop": stop, "target": tgt, "rr": rr, "atr": a}


def _score(fit, S):
    c, s50, s200 = _last(S["Price"]), _last(S["SMA 50"]), _last(S["SMA 200"])
    trend = 0.5 * (1 if _ok(s50) and c > s50 else 0) + 0.5 * (1 if _ok(s50) and _ok(s200) and s50 > s200 else 0)
    rv = _last(S["Relative volume (20d)"])
    vol = min(max((rv - 0.6) / 1.4, 0), 1) if _ok(rv) else 0.3
    rs = _last(S["Relative strength vs SPY (3M)"])
    rsc = min(max((rs + 10) / 20, 0), 1) if _ok(rs) else 0.5
    return int(round(100 * (0.5 * fit + 0.25 * trend + 0.15 * vol + 0.10 * rsc)))


def scan(hist, conds, logic="AND", min_match=None, bench=None, earn_days=None, names=None):
    """Evren üzerinde filtreyi çalıştırır, eşleşenleri setup/seviye/skorla döndürür.
    hist: {ticker: OHLCV DataFrame}; conds: koşul listesi (normalize edilir)."""
    names = names or {}
    earn_days = earn_days or {}
    active = [c for c in normalize_conds(conds) if c["Active"]]
    N = len(active)
    need = set(BASE_NEEDS) | needed(active)
    need_min = N if not min_match else max(1, min(int(min_match), N))
    out = []
    for t, df in hist.items():
        if t == "SPY" or df is None or len(df) < 60:
            continue
        ctx = {"bench": bench, "earn_days": earn_days.get(t, NAN)}
        S = compute_series(df, need, ctx)
        checks, passes = [], 0
        for c in active:
            st_, lv, _rv = eval_last(c, S)
            checks.append({"text": cond_text(c), "ok": st_, "val": fmt_ind_value(c["Indicator"], lv)})
            passes += 1 if st_ else 0
        if N:
            ok = passes >= 1 if logic == "OR" else passes >= need_min
            if not ok:
                continue
        a = _last(atr(df, 14))
        setup = classify_setup(df, S)
        lv = trade_levels(setup, df, S, a)
        fit = passes / N if N else 1.0
        nm, sec = names.get(t, (t, ""))
        out.append({
            "ticker": t, "name": nm, "sector": sec, "setup": setup,
            "price": _last(S["Price"]), "chg": _last(S["Daily change %"]),
            **lv, "score": _score(fit, S), "passes": passes, "n": N, "checks": checks,
            "rsi": _last(S["RSI (14)"]), "relvol": _last(S["Relative volume (20d)"]),
            "rs": _last(S["Relative strength vs SPY (3M)"]), "earn_days": earn_days.get(t, NAN),
            "src": df.attrs.get("src", "real"),
        })
    out.sort(key=lambda x: -x["score"])
    return out


# ======================================================================
# PİYASA REJİMİ
# ======================================================================
def market_regime(spy_df=None, vix=None, pct_above50=None, leader=None):
    checks, above, low = [], None, None
    if spy_df is not None and len(spy_df) >= 200:
        c = float(spy_df["Close"].iloc[-1])
        s200 = float(sma(spy_df["Close"], 200).iloc[-1])
        above = c > s200
        checks.append({"t": "SPX > SMA 200" if above else "SPX < SMA 200", "ok": above})
    if vix is not None and _ok(vix):
        low = vix < 20
        checks.append({"t": f"VIX {fmt_num(vix, 1)} · {'below' if low else 'above'} 20", "ok": low})
    if pct_above50 is not None and _ok(pct_above50):
        checks.append({"t": f"Share of stocks above SMA 50: {fmt_num(pct_above50, 0)}%",
                       "ok": pct_above50 >= 50})
    if leader:
        checks.append({"t": f"Leading sector: {leader}", "ok": True})
    if above and low is not False:
        label, badge, tone = "Uptrend · low volatility", "GOOD FOR SWING", "good"
    elif above:
        label, badge, tone = "Uptrend · high volatility", "CAUTIOUS", "warn"
    elif above is False and low:
        label, badge, tone = "Weak trend · low volatility", "BE SELECTIVE", "warn"
    elif above is False:
        label, badge, tone = "Downtrend · high volatility", "DEFENSIVE", "bad"
    else:
        label, badge, tone = "No regime data", "—", "warn"
    return {"label": label, "badge": badge, "tone": tone, "checks": checks}


# ======================================================================
# BACKTEST — tasarımdaki Strateji Laboratuvarı'nın birebir portu
# Sinyal mum kapanışında oluşur, giriş bir sonraki mumun açılışında.
# Aynı mumda stop ve hedef görülürse stop varsayılır.
# ======================================================================
IND1 = {
    "RSI": {"fn": lambda df, p: rsi(df["Close"], p), "mirror": lambda v: 100 - v},
    "Stochastic %K": {"fn": lambda df, p: stoch_k(df, p), "mirror": lambda v: 100 - v},
    "MFI": {"fn": lambda df, p: mfi(df, p), "mirror": lambda v: 100 - v},
    "Williams %R": {"fn": lambda df, p: williams_r(df, p), "mirror": lambda v: -100 - v},
    "CCI": {"fn": lambda df, p: cci(df, p), "mirror": lambda v: -v},
}
IND1_OFF = "— (none)"
IND1_OPTIONS = list(IND1) + [IND1_OFF]
OPS1 = {"lt": "below (<)", "gt": "above (>)", "xup": "crosses above", "xdn": "crosses below"}
OPS1_SHORT = {"lt": "<", "gt": ">", "xup": "↗ crosses", "xdn": "↘ crosses"}
_MIR = {"lt": "gt", "gt": "lt", "xup": "xdn", "xdn": "xup"}

BT_DEFAULTS = {"yrs": 3, "ind1": "RSI", "p1": 14, "op1": "lt", "v1": 30.0, "logic": "and",
               "c2on": True, "src2": "sma", "p2": 200, "op2": "above", "dir": "long",
               "slMode": "atr", "slV": 2.0, "tpMode": "rr", "tpV": 2.0, "maxBars": 0,
               "cap": 10000.0, "risk": 1.0, "comm": 0.1, "extra_min": 0}


def _extra_need(cfg, n):
    """Ek koşullardan en az kaçı sağlanmalı (0/boş = hepsi)."""
    try:
        k = int(cfg.get("extra_min") or 0)
    except (TypeError, ValueError):
        k = 0
    return n if k <= 0 or k >= n else k


def describe(cfg):
    cfg = {**BT_DEFAULTS, **(cfg or {})}
    if cfg.get("strat") in STRAT_PARAMS:
        return describe_strategy(cfg)
    parts = []
    if cfg["ind1"] in IND1:
        parts.append(f'{cfg["ind1"]}({int(cfg["p1"])}) {OPS1_SHORT.get(cfg["op1"], "<")} {fmt_num(cfg["v1"])}')
    if cfg["c2on"]:
        parts.append(f'Price {">" if cfg["op2"] == "above" else "<"} {str(cfg["src2"]).upper()}({int(cfg["p2"])})')
    s = (" AND " if cfg["logic"] == "and" else " OR ").join(parts)
    ex = [cond_text(c) for c in normalize_conds(cfg.get("extra")) if c["Active"]]
    if ex:
        k = _extra_need(cfg, len(ex))
        joined = " AND ".join(ex) if k == len(ex) else f"[at least {k}/{len(ex)}: " + " · ".join(ex) + "]"
        s = (s + " AND " if s else "") + joined
    s = s or "No conditions"
    s += " · " + {"long": "Long", "short": "Short", "both": "Long + Short"}.get(cfg["dir"], "Long")
    s += " · SL " + (f'{fmt_num(cfg["slV"], 1)}%' if cfg["slMode"] == "pct" else f'{fmt_num(cfg["slV"], 1)}×ATR')
    if cfg["tpMode"] == "pct":
        s += f' · TP {fmt_num(cfg["tpV"], 1)}%'
    elif cfg["tpMode"] == "rr":
        s += f' · TP {fmt_num(cfg["tpV"], 1)}R'
    else:
        s += f' · TP {fmt_num(cfg["tpV"], 1)}×ATR'
    if int(cfg["maxBars"]) > 0:
        s += f' · max. {int(cfg["maxBars"])}d'
    return s


def _bt_finish(trades, eq, c, dates, start, cap, cfg, ma=None, more=None):
    """Backtest sonuçları (KPI, eğriler) — özel kurallar ve hazır stratejiler ortak kullanır."""
    total = len(c)
    # ---- sonuçlar ----
    idx = dates[start:]
    eq_s = pd.Series(eq[start:], index=idx)
    bh_s = pd.Series(cap * c[start:] / c[start], index=idx)
    dd_s = eq_s / eq_s.cummax() - 1
    for t in trades:
        t["ed"], t["xd"] = dates[t["ei"]], dates[t["xi"]]
    n = len(trades)
    wins = [t for t in trades if t["pnl"] > 0]
    losses = [t for t in trades if t["pnl"] <= 0]
    gw = sum(t["pnl"] for t in wins)
    gl = sum(t["pnl"] for t in losses)
    final = float(eq_s.iloc[-1])
    rets = eq_s.pct_change().dropna()
    sharpe = float(rets.mean() / rets.std() * np.sqrt(252)) if len(rets) > 2 and rets.std() > 0 else 0.0
    avg = lambda arr, f: (sum(f(t) for t in arr) / len(arr)) if arr else 0.0
    pf = (gw / -gl) if gl < 0 else (float("inf") if gw > 0 else 0.0)
    avg_win, avg_loss = avg(wins, lambda t: t["pnl"]), avg(losses, lambda t: t["pnl"])
    payoff = (avg_win / -avg_loss) if avg_loss < 0 else 0.0
    exp_r = avg(trades, lambda t: t["R"])
    streak = max_streak = 0
    for t in trades:
        streak = streak + 1 if t["pnl"] <= 0 else 0
        max_streak = max(max_streak, streak)
    good = n >= 10 and pf >= 1.3 and exp_r > 0
    okish = n >= 5 and pf >= 1
    verdict = "Too few samples" if n < 5 else "Promising" if good else "Borderline" if okish else "Weak"
    tone = "warn" if n < 5 else "good" if good else "warn" if okish else "bad"
    kpi = {
        "cap": cap, "final": final, "net": final - cap, "net_pct": (final / cap - 1) * 100,
        "n": n, "wins": len(wins), "losses": len(losses),
        "win_rate": len(wins) / n * 100 if n else 0.0, "pf": pf,
        "mdd": float(dd_s.min()) if len(dd_s) else 0.0, "payoff": payoff, "exp_r": exp_r,
        "avg_bars": avg(trades, lambda t: t["bars"]), "sharpe": sharpe,
        "bh_pct": (c[-1] / c[start] - 1) * 100,
        "avg_win_pct": avg(wins, lambda t: t["ret"]), "avg_loss_pct": avg(losses, lambda t: t["ret"]),
        "best": max((t["ret"] for t in trades), default=0.0),
        "worst": min((t["ret"] for t in trades), default=0.0),
        "max_streak": max_streak, "verdict": verdict, "tone": tone,
    }
    return {"ok": True, "trades": trades, "eq": eq_s, "bh": bh_s, "dd": dd_s,
            "price": pd.Series(c[start:], index=idx),
            "ma": ma, **(more or {}),
            "kpi": kpi, "range": (idx[0], idx[-1]), "desc": describe(cfg), "cfg": cfg}


def backtest(df, cfg, extra=None, bench=None):
    cfg = {**BT_DEFAULTS, **(cfg or {})}
    if extra is None:
        extra = cfg.get("extra")
    cfg["extra"] = normalize_conds(extra)
    if df is None or len(df) == 0:
        return {"ok": False, "msg": "No price data."}
    df = df.dropna(subset=["Open", "High", "Low", "Close"]).copy()
    total = len(df)
    if total < 60:
        return {"ok": False, "msg": "Not enough price data (at least 60 candles needed)."}
    N = int(round(float(cfg["yrs"]) * 252))
    N = max(30, min(N, total - 1))
    start = total - N
    o, h, l, c = (df[k].to_numpy(dtype=float) for k in ("Open", "High", "Low", "Close"))
    dates = df.index
    p1, p2 = max(2, int(cfg["p1"])), max(2, int(cfg["p2"]))
    use1 = cfg["ind1"] in IND1
    ind1 = IND1[cfg["ind1"]]["fn"](df, p1).to_numpy(dtype=float) if use1 else None
    ma = (ema if cfg["src2"] == "ema" else sma)(df["Close"], p2).to_numpy(dtype=float)
    av = atr(df, 14).to_numpy(dtype=float)
    extra_c = [x for x in normalize_conds(extra) if x["Active"]]
    emask = None
    if extra_c:
        S = compute_series(df, needed(extra_c), {"bench": bench})
        cnt = np.zeros(total, dtype=int)
        for x in extra_c:
            cnt += eval_series(x, S).to_numpy().astype(int)
        emask = cnt >= _extra_need(cfg, len(extra_c))
    has_any = use1 or bool(cfg["c2on"]) or bool(extra_c)
    thr1 = float(cfg["v1"])
    thr1_s = IND1[cfg["ind1"]]["mirror"](thr1) if use1 else NAN

    def test(op, v, pv, t):
        if v != v or t != t:
            return False
        if op == "lt":
            return v < t
        if op == "gt":
            return v > t
        if pv != pv:
            return False
        if op == "xup":
            return pv < t <= v
        return pv > t >= v

    def signal(i, long):
        if not has_any:
            return False
        parts = []
        if use1:
            op = cfg["op1"] if long else _MIR.get(cfg["op1"], "gt")
            parts.append(test(op, ind1[i], ind1[i - 1], thr1 if long else thr1_s))
        if cfg["c2on"]:
            if ma[i] != ma[i]:
                parts.append(False)
            else:
                above, want = c[i] > ma[i], cfg["op2"] == "above"
                parts.append(above == want if long else above != want)
        main = (all(parts) if cfg["logic"] == "and" else any(parts)) if parts else True
        if emask is not None:
            main = main and bool(emask[i])
        return main

    cap = max(100.0, float(cfg["cap"]))
    risk_pct = max(0.01, float(cfg["risk"])) / 100
    comm = max(0.0, float(cfg["comm"])) / 100
    max_bars = int(cfg["maxBars"])
    cash, pos, trades = cap, None, []
    eq = np.full(total, cap, dtype=float)

    def close_pos(i, px, reason):
        nonlocal cash, pos
        sg = 1 if pos["long"] else -1
        gross = sg * (px - pos["entry"]) * pos["qty"]
        fees = comm * (pos["entry"] + px) * pos["qty"]
        pnl = gross - fees
        cash += pnl
        trades.append({"long": pos["long"], "ei": pos["ei"], "xi": i, "entry": pos["entry"], "exit": px,
                       "reason": reason, "pnl": pnl,
                       "ret": (sg * (px - pos["entry"]) / pos["entry"] - comm * (pos["entry"] + px) / pos["entry"]) * 100,
                       "R": pnl / pos["risk_amt"] if pos["risk_amt"] else 0.0, "bars": i - pos["ei"] + 1})
        pos = None

    for i in range(max(start, 1), total):
        if pos is not None and i >= pos["ei"]:
            if pos["long"]:
                if l[i] <= pos["sl"]:
                    close_pos(i, min(o[i], pos["sl"]), "SL")
                elif h[i] >= pos["tp"]:
                    close_pos(i, max(o[i], pos["tp"]), "TP")
            else:
                if h[i] >= pos["sl"]:
                    close_pos(i, max(o[i], pos["sl"]), "SL")
                elif l[i] <= pos["tp"]:
                    close_pos(i, min(o[i], pos["tp"]), "TP")
            if pos is not None and max_bars > 0 and i - pos["ei"] + 1 >= max_bars:
                close_pos(i, c[i], "Time")
        eq[i] = cash + ((1 if pos["long"] else -1) * (c[i] - pos["entry"]) * pos["qty"] if pos else 0.0)
        if pos is None and i < total - 1:
            side = None
            if cfg["dir"] != "short" and signal(i, True):
                side = True
            elif cfg["dir"] != "long" and signal(i, False):
                side = False
            if side is not None:
                px = o[i + 1]
                a = av[i] if av[i] == av[i] else px * 0.02
                sd = px * max(0.05, float(cfg["slV"])) / 100 if cfg["slMode"] == "pct" else a * max(0.1, float(cfg["slV"]))
                if cfg["tpMode"] == "pct":
                    td = px * max(0.05, float(cfg["tpV"])) / 100
                elif cfg["tpMode"] == "rr":
                    td = sd * max(0.1, float(cfg["tpV"]))
                else:
                    td = a * max(0.1, float(cfg["tpV"]))
                qty = min(cash * risk_pct / sd, cash / px) if sd > 0 and px > 0 else 0
                if qty > 0:
                    pos = {"long": side, "ei": i + 1, "entry": px, "qty": qty, "risk_amt": qty * sd,
                           "sl": px - sd if side else px + sd, "tp": px + td if side else px - td}
    if pos is not None:
        close_pos(total - 1, c[total - 1], "Open")
    eq[total - 1] = cash

    return _bt_finish(trades, eq, c, dates, start, cap, cfg,
                      ma=pd.Series(ma[start:], index=dates[start:]) if cfg["c2on"] else None)


# ======================================================================
# GRAFİK İNDİKATÖRLERİ
# Hepsi gerçek OHLCV üzerinde çalışır; ayarlar arayüzden değiştirilebilir.
# ======================================================================
def wavetrend(df, n1=10, n2=21, sig=4):
    """LazyBear WaveTrend: wt1 (hızlı), wt2 (sinyal). Aşırı alım +60, aşırı satım −60."""
    ap = (df["High"] + df["Low"] + df["Close"]) / 3
    esa = ema(ap, n1)
    d = ema((ap - esa).abs(), n1)
    ci = (ap - esa) / (0.015 * d.replace(0, np.nan))
    wt1 = ema(ci, n2)
    return wt1, sma(wt1, max(2, int(sig)))


def nadaraya_watson(close, h=8.0, mult=3.0, window=500):
    """Nadaraya-Watson tahmincisi (Gauss çekirdeği) + ortalama mutlak hata bandı."""
    s = pd.to_numeric(close, errors="coerce").dropna()
    n = min(int(window), len(s))
    empty = pd.Series(np.nan, index=close.index)
    if n < 20:
        return empty, empty.copy(), empty.copy()
    y = s.to_numpy(float)[-n:]
    i = np.arange(n, dtype=float)
    h = max(0.5, float(h))
    w = np.exp(-((i[:, None] - i[None, :]) ** 2) / (2 * h * h))
    mid = (w * y).sum(1) / w.sum(1)
    mae = float(np.mean(np.abs(y - mid))) * max(0.1, float(mult))
    idx = s.index[-n:]
    up = pd.Series(mid + mae, index=idx).reindex(close.index)
    lo = pd.Series(mid - mae, index=idx).reindex(close.index)
    md = pd.Series(mid, index=idx).reindex(close.index)
    return up, lo, md


def pivot_points(s, left=5, right=5):
    """(tepe indeksleri, dip indeksleri) — her iki yanında da uç değer olan barlar."""
    v = pd.to_numeric(s, errors="coerce").to_numpy(float)
    n = len(v)
    left, right = max(1, int(left)), max(1, int(right))
    hi, lo = [], []
    for i in range(left, n - right):
        x = v[i]
        if x != x:
            continue
        w = v[i - left:i + right + 1]
        if np.all(np.isnan(w)):
            continue
        if x >= np.nanmax(w):
            hi.append(i)
        if x <= np.nanmin(w):
            lo.append(i)
    return hi, lo


DIV_KINDS = {"reg_bull": ("Bullish divergence", "bull"), "hid_bull": ("Hidden bullish", "bull"),
             "reg_bear": ("Bearish divergence", "bear"), "hid_bear": ("Hidden bearish", "bear")}


def divergences(df, osc, left=5, right=5, min_gap=5, max_gap=60, hidden=True, limit=14):
    """Fiyat ile osilatör arasındaki klasik ve gizli uyumsuzluklar.
    Pivotlar osilatörden alınır, fiyat aynı barlardan okunur."""
    osc = pd.to_numeric(osc, errors="coerce")
    hi, lo = pivot_points(osc, left, right)
    hv, lv = df["High"].to_numpy(float), df["Low"].to_numpy(float)
    ov = osc.to_numpy(float)
    out = []

    def add(i1, i2, kind, py1, py2):
        out.append({"i1": int(i1), "i2": int(i2), "p1": float(py1), "p2": float(py2),
                    "o1": float(ov[i1]), "o2": float(ov[i2]), "kind": kind})

    for seq, is_low in ((lo, True), (hi, False)):
        for a, b in zip(seq, seq[1:]):
            gap = b - a
            if not (min_gap <= gap <= max_gap):
                continue
            if ov[a] != ov[a] or ov[b] != ov[b]:
                continue
            if is_low:
                p1, p2 = lv[a], lv[b]
                if p2 < p1 and ov[b] > ov[a]:
                    add(a, b, "reg_bull", p1, p2)
                elif hidden and p2 > p1 and ov[b] < ov[a]:
                    add(a, b, "hid_bull", p1, p2)
            else:
                p1, p2 = hv[a], hv[b]
                if p2 > p1 and ov[b] < ov[a]:
                    add(a, b, "reg_bear", p1, p2)
                elif hidden and p2 < p1 and ov[b] > ov[a]:
                    add(a, b, "hid_bear", p1, p2)
    out.sort(key=lambda d: -d["i2"])
    return out[:int(limit)]


def ranked_sr_zones(df, lookback=300, left=8, right=8, merge_pct=0.6, max_zones=8,
                    weak_below=35.0):
    """Destek/direnç bantları: pivotları fiyata göre kümeler, her kümeyi temas sayısı,
    hacim ve yakınlık ile puanlar; en güçlü bant %100 olacak şekilde normalize eder."""
    d = df.tail(int(lookback))
    n = len(d)
    if n < 40:
        return []
    hi, lo = pivot_points(d["High"], left, right)
    pl_hi, pl_lo = pivot_points(d["Low"], left, right)
    hv, lv = d["High"].to_numpy(float), d["Low"].to_numpy(float)
    vol = pd.to_numeric(d["Volume"], errors="coerce").fillna(0.0).to_numpy(float)
    pts = [(i, hv[i], vol[i]) for i in hi] + [(i, lv[i], vol[i]) for i in pl_lo]
    if not pts:
        return []
    pts.sort(key=lambda x: x[1])
    close = float(d["Close"].iloc[-1])
    tol = max(1e-9, close * float(merge_pct) / 100)
    groups, cur = [], [pts[0]]
    for p in pts[1:]:
        if p[1] - cur[-1][1] <= tol:
            cur.append(p)
        else:
            groups.append(cur)
            cur = [p]
    groups.append(cur)
    vol_max = max(1.0, float(np.nanmax(vol)) if len(vol) else 1.0)
    raw = []
    for g in groups:
        idxs = [x[0] for x in g]
        prices = [x[1] for x in g]
        touches = len(g)
        vsum = sum(x[2] for x in g) / (vol_max * touches)
        recency = (max(idxs) + 1) / n
        score = touches * 1.0 + vsum * 1.2 + recency * 1.5
        raw.append({"lo": min(prices), "hi": max(prices), "touches": touches,
                    "start": min(idxs), "last": max(idxs), "score": score})
    top = max(r["score"] for r in raw) or 1.0
    out = []
    for r in raw:
        pct = round(r["score"] / top * 100)
        mid = (r["lo"] + r["hi"]) / 2
        pad = max(tol * 0.5, (r["hi"] - r["lo"]) * 0.15)
        kind = "res" if mid > close else "sup"
        weak = pct < float(weak_below)
        base = "Resistance" if kind == "res" else "Support"
        out.append({"lo": r["lo"] - pad, "hi": r["hi"] + pad, "pct": int(pct), "kind": kind,
                    "weak": bool(weak), "touches": r["touches"],
                    "start": int(r["start"]) + (len(df) - n), "last": int(r["last"]) + (len(df) - n),
                    "label": ("Weak " + base) if weak else base})
    out.sort(key=lambda z: -z["pct"])
    return out[:int(max_zones)]


# ======================================================================
# v3.1 — ek göstergeler (Supertrend, VIDYA, Bollinger, Volatility Stop,
#        Stokastik, ADX) · tamamı gerçek OHLCV üzerinden hesaplanır
# ======================================================================
def bollinger(close, n=20, k=2.0):
    """Bollinger bantları: (üst, orta, alt)."""
    n, k = int(n), float(k)
    m = sma(close, n)
    sd = close.rolling(n, min_periods=n).std()
    return m + k * sd, m, m - k * sd


def stoch(df, k=14, d=3, smooth=3):
    """Stokastik osilatör: (%K yumuşatılmış, %D)."""
    k, d, smooth = int(k), int(d), int(smooth)
    lo = df["Low"].rolling(k, min_periods=k).min()
    hi = df["High"].rolling(k, min_periods=k).max()
    raw = (df["Close"] - lo) / (hi - lo).replace(0, np.nan) * 100
    kk = raw.rolling(smooth, min_periods=smooth).mean() if smooth > 1 else raw
    return kk, kk.rolling(d, min_periods=d).mean()


def adx(df, n=14):
    """Wilder ADX: (adx, +DI, −DI). Trendin gücü — yönü değil."""
    n = int(n)
    up = df["High"].diff()
    dn = -df["Low"].diff()
    plus = pd.Series(np.where((up > dn) & (up > 0), up, 0.0), index=df.index)
    minus = pd.Series(np.where((dn > up) & (dn > 0), dn, 0.0), index=df.index)
    a = atr(df, n)
    pdi = 100 * plus.ewm(alpha=1 / n, adjust=False, min_periods=n).mean() / a.replace(0, np.nan)
    mdi = 100 * minus.ewm(alpha=1 / n, adjust=False, min_periods=n).mean() / a.replace(0, np.nan)
    dx = 100 * (pdi - mdi).abs() / (pdi + mdi).replace(0, np.nan)
    return dx.ewm(alpha=1 / n, adjust=False, min_periods=n).mean(), pdi, mdi


def supertrend(df, n=10, mult=3.0):
    """Supertrend: (çizgi, yön). Yön +1 yükseliş (çizgi altta), −1 düşüş."""
    n, mult = int(n), float(mult)
    a = atr(df, n).to_numpy(float)
    hl2 = ((df["High"] + df["Low"]) / 2).to_numpy(float)
    c = df["Close"].to_numpy(float)
    up, lo = hl2 + mult * a, hl2 - mult * a
    line = np.full(len(c), np.nan)
    dirn = np.ones(len(c), dtype=int)
    fu, fl = np.nan, np.nan
    for i in range(len(c)):
        if not np.isfinite(a[i]):
            continue
        pc = c[i - 1] if i else c[i]
        fu = up[i] if not np.isfinite(fu) or up[i] < fu or pc > fu else fu
        fl = lo[i] if not np.isfinite(fl) or lo[i] > fl or pc < fl else fl
        prev = dirn[i - 1] if i else 1
        if prev == 1:
            dirn[i] = -1 if c[i] < fl else 1
        else:
            dirn[i] = 1 if c[i] > fu else -1
        if dirn[i] != prev:
            fu, fl = up[i], lo[i]
        line[i] = fl if dirn[i] == 1 else fu
    return pd.Series(line, index=df.index), pd.Series(dirn, index=df.index)


def vidya(df, length=10, mom=20, mult=2.0):
    """Volumatic VIDYA — Chande değişken ortalaması + trend dönüşünde sabitlenen ATR bandı.
    Döner: (vidya, üst bant, alt bant, yön, dönüş noktaları)."""
    length, mom, mult = int(length), int(mom), float(mult)
    close = df["Close"]
    d = close.diff()
    gain = d.clip(lower=0).rolling(mom, min_periods=mom).sum()
    loss = (-d.clip(upper=0)).rolling(mom, min_periods=mom).sum()
    cmo = ((gain - loss) / (gain + loss).replace(0, np.nan)).abs()
    c = close.to_numpy(float)
    k = cmo.to_numpy(float)
    a = atr(df, 14).to_numpy(float)
    alpha = 2.0 / (length + 1)
    v = np.full(len(c), np.nan)
    ub = np.full(len(c), np.nan)
    lb = np.full(len(c), np.nan)
    dirn = np.zeros(len(c), dtype=int)
    flips = []
    prev = np.nan
    cur_dir = 0
    for i in range(len(c)):
        if not np.isfinite(k[i]):
            continue
        prev = c[i] if not np.isfinite(prev) else c[i] * alpha * k[i] + prev * (1 - alpha * k[i])
        v[i] = prev
        nd = 1 if c[i] > prev else -1
        if cur_dir == 0:
            cur_dir = nd
        elif nd != cur_dir:
            cur_dir = nd
            band = a[i] if np.isfinite(a[i]) else abs(c[i]) * 0.02
            ub[i], lb[i] = prev + mult * band, prev - mult * band
            flips.append({"i": int(i), "dir": int(nd), "p": float(prev)})
        dirn[i] = cur_dir
        if i and not np.isfinite(ub[i]):
            ub[i], lb[i] = ub[i - 1], lb[i - 1]
    idx = close.index
    return (pd.Series(v, index=idx), pd.Series(ub, index=idx), pd.Series(lb, index=idx),
            pd.Series(dirn, index=idx), flips[-40:])


def volatility_stop(df, n=20, mult=2.0):
    """ATR iz süren stop: (stop çizgisi, yön). Yön +1 long, −1 short."""
    n, mult = int(n), float(mult)
    a = atr(df, n).to_numpy(float)
    c = df["Close"].to_numpy(float)
    stop = np.full(len(c), np.nan)
    dirn = np.ones(len(c), dtype=int)
    cur, d0 = np.nan, 1
    for i in range(len(c)):
        if not np.isfinite(a[i]):
            continue
        off = mult * a[i]
        if not np.isfinite(cur):
            cur, d0 = c[i] - off, 1
        elif d0 == 1:
            if c[i] < cur:
                d0, cur = -1, c[i] + off
            else:
                cur = max(cur, c[i] - off)
        else:
            if c[i] > cur:
                d0, cur = 1, c[i] - off
            else:
                cur = min(cur, c[i] + off)
        stop[i], dirn[i] = cur, d0
    return pd.Series(stop, index=df.index), pd.Series(dirn, index=df.index)


def obv(df):
    """On-Balance Volume."""
    sign = np.sign(df["Close"].diff().fillna(0.0))
    return (sign * df["Volume"].astype(float)).cumsum()


# ======================================================================
# Formasyon tespiti — klasik grafik formasyonları
# ======================================================================
def _slope(xs, ys):
    if len(xs) < 2:
        return 0.0
    x = np.asarray(xs, float)
    y = np.asarray(ys, float)
    den = ((x - x.mean()) ** 2).sum()
    return float(((x - x.mean()) * (y - y.mean())).sum() / den) if den else 0.0


def chart_patterns(df, left=4, right=4, lookback=180, tol=0.035, limit=4):
    """Son barlarda klasik formasyonlar: çift dip/tepe, OBO, ters OBO, üçgen, bayrak.
    Döner: [{"name","kind","conf","i","note"}] — kind: bull | bear | neutral."""
    if df is None or len(df) < 40:
        return []
    d = df.tail(int(lookback))
    n = len(d)
    hi_i, _ = pivot_points(d["High"], left, right)
    _, lo_i = pivot_points(d["Low"], left, right)
    H = d["High"].to_numpy(float)
    L = d["Low"].to_numpy(float)
    C = d["Close"].to_numpy(float)
    px = float(C[-1])
    out = []

    def rel(a, b):
        return abs(a - b) / max(abs(b), 1e-9)

    # ---- çift dip / çift tepe
    if len(lo_i) >= 2:
        i1, i2 = lo_i[-2], lo_i[-1]
        gap = i2 - i1
        if 5 <= gap <= 90 and rel(L[i1], L[i2]) <= tol:
            mid = [j for j in hi_i if i1 < j < i2]
            neck = float(H[max(mid, key=lambda j: H[j])]) if mid else float(H[i1:i2 + 1].max())
            if neck > max(L[i1], L[i2]):
                conf = 0.55 + 0.25 * (1 - rel(L[i1], L[i2]) / tol) + (0.2 if px > neck else 0.0)
                out.append({"name": "Double bottom", "kind": "bull", "conf": float(round(min(1.0, conf), 2)),
                            "i": int(i2) + (len(df) - n), "i0": int(i1) + (len(df) - n), "neck": neck,
                            "lv": [float(L[i1]), float(L[i2])], "broken": bool(px > neck),
                            "target": neck + (neck - min(L[i1], L[i2])),
                            "note": "neckline %s%s" % (fmt_num(neck, 2), " broken" if px > neck else " not broken yet")})
    if len(hi_i) >= 2:
        i1, i2 = hi_i[-2], hi_i[-1]
        gap = i2 - i1
        if 5 <= gap <= 90 and rel(H[i1], H[i2]) <= tol:
            mid = [j for j in lo_i if i1 < j < i2]
            neck = float(L[min(mid, key=lambda j: L[j])]) if mid else float(L[i1:i2 + 1].min())
            if neck < min(H[i1], H[i2]):
                conf = 0.55 + 0.25 * (1 - rel(H[i1], H[i2]) / tol) + (0.2 if px < neck else 0.0)
                out.append({"name": "Double top", "kind": "bear", "conf": float(round(min(1.0, conf), 2)),
                            "i": int(i2) + (len(df) - n), "i0": int(i1) + (len(df) - n), "neck": neck,
                            "lv": [float(H[i1]), float(H[i2])], "broken": bool(px < neck),
                            "target": neck - (max(H[i1], H[i2]) - neck),
                            "note": "neckline %s%s" % (fmt_num(neck, 2), " broken" if px < neck else " not broken yet")})
    # ---- omuz-baş-omuz / ters OBO
    if len(hi_i) >= 3:
        a, b, c = hi_i[-3], hi_i[-2], hi_i[-1]
        if H[b] > H[a] and H[b] > H[c] and rel(H[a], H[c]) <= tol * 1.8 and (c - a) <= 140:
            mids = [j for j in lo_i if a < j < c]
            neck = float(np.mean([L[j] for j in mids])) if mids else float(L[a:c + 1].min())
            out.append({"name": "Head and shoulders", "kind": "bear", "conf": 0.72,
                        "i": int(c) + (len(df) - n), "i0": int(a) + (len(df) - n), "neck": neck,
                        "lv": [float(H[a]), float(H[b]), float(H[c])], "broken": bool(px < neck),
                        "target": neck - (float(H[b]) - neck),
                        "note": "neckline %s%s" % (fmt_num(neck, 2), " broken" if px < neck else "")})
    if len(lo_i) >= 3:
        a, b, c = lo_i[-3], lo_i[-2], lo_i[-1]
        if L[b] < L[a] and L[b] < L[c] and rel(L[a], L[c]) <= tol * 1.8 and (c - a) <= 140:
            mids = [j for j in hi_i if a < j < c]
            neck = float(np.mean([H[j] for j in mids])) if mids else float(H[a:c + 1].max())
            out.append({"name": "Inverse head and shoulders", "kind": "bull", "conf": 0.72,
                        "i": int(c) + (len(df) - n), "i0": int(a) + (len(df) - n), "neck": neck,
                        "lv": [float(L[a]), float(L[b]), float(L[c])], "broken": bool(px > neck),
                        "target": neck + (neck - float(L[b])),
                        "note": "neckline %s%s" % (fmt_num(neck, 2), " broken" if px > neck else "")})
    # ---- üçgen (son 3 tepe / 3 dip eğimi)
    if len(hi_i) >= 3 and len(lo_i) >= 3:
        hs = _slope(hi_i[-3:], [H[j] for j in hi_i[-3:]]) / max(px, 1e-9) * 100
        ls = _slope(lo_i[-3:], [L[j] for j in lo_i[-3:]]) / max(px, 1e-9) * 100
        flat = 0.035
        if hs < -flat and ls > flat:
            out.append({"name": "Symmetrical triangle", "kind": "neutral", "conf": 0.6,
                        "i": int(max(hi_i[-1], lo_i[-1])) + (len(df) - n), "note": "squeeze — breakout pending"})
        elif abs(hs) <= flat and ls > flat:
            out.append({"name": "Ascending triangle", "kind": "bull", "conf": 0.68,
                        "i": int(max(hi_i[-1], lo_i[-1])) + (len(df) - n),
                        "note": "horizontal resistance %s" % fmt_num(float(np.mean([H[j] for j in hi_i[-3:]])), 2)})
        elif hs < -flat and abs(ls) <= flat:
            out.append({"name": "Descending triangle", "kind": "bear", "conf": 0.68,
                        "i": int(max(hi_i[-1], lo_i[-1])) + (len(df) - n),
                        "note": "horizontal support %s" % fmt_num(float(np.mean([L[j] for j in lo_i[-3:]])), 2)})
    # ---- bayrak / flama (sert hareket + sıkışma)
    if n >= 45:
        imp = (C[-20] / C[-40] - 1) * 100 if C[-40] else 0.0
        rng = (H[-15:].max() - L[-15:].min()) / max(px, 1e-9) * 100
        if abs(imp) >= 8 and rng <= max(4.0, abs(imp) * 0.45):
            out.append({"name": "Bull flag" if imp > 0 else "Bear flag",
                        "kind": "bull" if imp > 0 else "bear", "conf": 0.6,
                        "i": len(df) - 1,
                        "note": "%s%% move followed by a squeeze in a %s%% band"
                                % (fmt_num(abs(imp), 1), fmt_num(rng, 1))})
    out.sort(key=lambda p: (-p["conf"], -p["i"]))
    return out[:int(limit)]


# ======================================================================
# A–Z notu — altı grup, kural tabanlı puanlama ve Türkçe yorum
#   A = en güçlü alım · M/N = nötr · Z = en güçlü satım
# ======================================================================
GRADE_GROUPS = [("mom", "Momentum", 25), ("form", "Pattern & divergence", 20),
                ("vol", "Volume", 20), ("rr", "Risk / Reward", 20),
                ("trend", "Trend & averages", 10), ("volat", "Volatility & position", 5)]
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def _f(v, dec=2):
    return fmt_num(v, dec)


def _g_momentum(df):
    close = df["Close"]
    why, parts = [], []
    r_s = rsi(close, 14)
    r, r5 = _last(r_s), _last(r_s.shift(5))
    if _ok(r):
        dr = (r - r5) if _ok(r5) else 0.0
        if r >= 70:
            s, t = 68, "RSI %s — strong but overbought, risk of a pullback" % _f(r, 1)
        elif r >= 58:
            s, t = 90, "RSI %s — buyers have the momentum" % _f(r, 1)
        elif r >= 50:
            s, t = 66, "RSI %s — slightly above 50" % _f(r, 1)
        elif r >= 42:
            s, t = 40, "RSI %s — below 50, momentum weak" % _f(r, 1)
        elif r > 30:
            s, t = 24, "RSI %s — sellers dominate" % _f(r, 1)
        else:
            s, t = 38, "RSI %s — oversold, a relief bounce is possible" % _f(r, 1)
        s = min(100, max(0, s + (6 if dr > 4 else -6 if dr < -4 else 0)))
        parts.append((s, 1.1))
        why.append(t + (" and rising over the last 5 bars" if dr > 4 else " and weakening over the last 5 bars" if dr < -4 else ""))
    line, sig, hist = macd(close)
    h, hp = _last(hist), _last(hist.shift(1))
    if _ok(h):
        rising = _ok(hp) and h > hp
        hv = hist.to_numpy(float)
        cross = next((k for k in range(1, min(40, len(hv))) if _ok(hv[-k]) and _ok(hv[-k - 1])
                      and np.sign(hv[-k]) != np.sign(hv[-k - 1])), None)
        if h > 0:
            s = 92 if rising else 68
            t = "MACD histogram positive and %s" % ("widening" if rising else "narrowing")
        else:
            s = 34 if rising else 10
            t = "MACD histogram negative and %s" % ("recovering" if rising else "deepening")
        if cross is not None and cross <= 5:
            t += " · turned %d bars ago" % cross
            s = min(100, s + 6) if h > 0 else max(0, s - 6)
        parts.append((s, 1.2))
        why.append(t)
    k_s, d_s = stoch(df)
    kk, dd = _last(k_s), _last(d_s)
    if _ok(kk) and _ok(dd):
        if kk > 80:
            s, t = 48, "Stochastic %s — overbought" % _f(kk, 0)
        elif kk < 20:
            s, t = 52, "Stochastic %s — oversold" % _f(kk, 0)
        elif kk > dd:
            s, t = 82, "Stochastic %s, above its signal" % _f(kk, 0)
        else:
            s, t = 28, "Stochastic %s, below its signal" % _f(kk, 0)
        parts.append((s, 0.8))
        why.append(t)
    if not parts:
        return 50.0, ["Not enough bars for momentum"]
    tot = sum(w for _, w in parts)
    return sum(s * w for s, w in parts) / tot, why


def _g_form(df, patterns=None, div_list=None):
    pats = chart_patterns(df) if patterns is None else patterns
    if div_list is None:
        div_list = divergences(df, rsi(df["Close"], 14), limit=6)
    n = len(df)
    bull = bear = 0.0
    why = []
    for p in pats:
        w = float(p.get("conf", 0.6))
        if p["kind"] == "bull":
            bull += w
        elif p["kind"] == "bear":
            bear += w
        why.append("%s (%s)" % (p["name"], p.get("note", "")) if p.get("note") else p["name"])
    fresh = [d for d in div_list if n - 1 - int(d.get("i2", 0)) <= 12]
    for d in fresh:
        kind = DIV_KINDS.get(d.get("kind"), ("", ""))[1]
        label = DIV_KINDS.get(d.get("kind"), ("Divergence", ""))[0]
        if kind == "bull":
            bull += 0.55
        elif kind == "bear":
            bear += 0.55
        why.append("%s — RSI and price are diverging" % label)
    if not pats and not fresh:
        return 50.0, ["No clear pattern or divergence"]
    net = (bull - bear) / max(1.0, bull + bear)
    return 50 + net * 46, why


def _g_volume(df):
    why, parts = [], []
    rv, frac = vol_ratio(df, 20)
    up = _last(df["Close"].diff()) or 0.0
    pace = (" — on pace, the bar is %s%% complete" % _f(frac * 100, 0)) if frac < 0.97 else ""
    if _ok(rv):
        if rv >= 1.5:
            s = 90 if up >= 0 else 14
            why.append("Volume %sx above average, %s bar%s" % (_f(rv, 1), "up" if up >= 0 else "down", pace))
        elif rv >= 1.0:
            s = 68 if up >= 0 else 34
            why.append("Volume slightly above average (%sx%s)" % (_f(rv, 1), pace))
        elif rv >= 0.8:
            s = 54 if up >= 0 else 42
            why.append("Volume around average (%sx%s)" % (_f(rv, 2), pace))
        else:
            s = 44
            why.append("Volume below average (%sx%s) — weak confirmation of the move" % (_f(rv, 1), pace))
        parts.append((s, 1.2))
    m = _last(mfi(df, 14))
    if _ok(m):
        s = 88 if m >= 60 else 68 if m >= 50 else 34 if m >= 40 else 16
        parts.append((s, 1.0))
        why.append("Money flow (MFI) %s" % _f(m, 0))
    o = obv(df)
    if len(o) > 25:
        ov = o.to_numpy(float)[-21:]
        sl = _slope(range(len(ov)), ov)
        base = abs(float(df["Volume"].tail(21).mean())) or 1.0
        rr = sl / base
        s = 86 if rr > 0.25 else 64 if rr > 0.02 else 36 if rr > -0.25 else 14
        parts.append((s, 0.9))
        why.append("OBV %s over the last 20 bars" % ("rising" if rr > 0.02 else "falling" if rr < -0.02 else "flat"))
    if not parts:
        return 50.0, ["No volume data"]
    tot = sum(w for _, w in parts)
    return sum(s * w for s, w in parts) / tot, why


def _g_rr(df, zones=None):
    px = float(df["Close"].iloc[-1])
    a = _last(atr(df, 14)) or px * 0.02
    if zones is None:
        zones = ranked_sr_zones(df)
    levels_up, levels_dn = [], []
    for z in zones or []:
        mid = (z["lo"] + z["hi"]) / 2
        (levels_up if mid > px else levels_dn).append((mid, z.get("pct", 50), z.get("label", "band")))
    for p in (50, 200):
        v = _last(sma(df["Close"], p))
        if _ok(v):
            (levels_up if v > px else levels_dn).append((v, 55, "SMA %d" % p))
    why, notes = [], []
    if not levels_up:
        hh = float(df["High"].tail(252).max())
        if hh > px * 1.004:
            levels_up.append((hh, 50, "52-week high"))
            notes.append("No pivot band left above; target is the 52-week high")
        else:
            levels_up.append((px + 2.5 * a, 50, "ATR target"))
            notes.append("Price at its high, no resistance above — target 2.5×ATR")
    if not levels_dn:
        levels_dn.append((px - 2.0 * a, 50, "ATR stop"))
        notes.append("No recorded support below — stop 2×ATR")
    res = min(levels_up, key=lambda x: x[0])
    sup = max(levels_dn, key=lambda x: x[0])
    rew = max(0.0, (res[0] - px) / px * 100)
    raw_risk = max(0.0, (px - sup[0]) / px * 100)
    atr_pct = a / px * 100
    # Stop 0,5×ATR'den dar olamaz: gürültü stopu düşürmesin, R/R şişmesin
    risk = max(raw_risk, 0.5 * atr_pct)
    rr = min(10.0, rew / risk) if risk > 0.02 else 0.0
    why.append("Nearest resistance: %s %s (+%s%%), nearest support: %s %s (−%s%%)"
               % (res[2], _f(res[0]), _f(rew, 1), sup[2], _f(sup[0]), _f(raw_risk, 1)))
    if risk > raw_risk + 0.01:
        notes.append("Support is %s%% away; the stop was pulled to a 0.5×ATR (%s%%) floor so noise doesn't trigger it"
                     % (_f(raw_risk, 1), _f(risk, 1)))
    if rr >= 2.5:
        s = 95
    elif rr >= 2:
        s = 86
    elif rr >= 1.5:
        s = 72
    elif rr >= 1:
        s = 55
    elif rr >= 0.6:
        s = 34
    else:
        s = 14
    why.append("Risk/reward 1 : %s%s" % (_f(rr, 2), "+" if rr >= 10 else ""))
    return float(s), why + notes


def _g_trend(df):
    close = df["Close"]
    px = float(close.iloc[-1])
    why, parts = [], []
    ms = {p: _last(sma(close, p)) for p in (20, 50, 100, 200)}
    have = [p for p in (20, 50, 100, 200) if _ok(ms[p])]
    if have:
        above = sum(1 for p in have if px > ms[p])
        s = above / len(have) * 100
        order = all(ms[have[i]] >= ms[have[i + 1]] for i in range(len(have) - 1))
        rev = all(ms[have[i]] <= ms[have[i + 1]] for i in range(len(have) - 1))
        if order and len(have) >= 3:
            s = min(100, s + 12)
            why.append("Averages in perfect alignment (20>50>100>200)")
        elif rev and len(have) >= 3:
            s = max(0, s - 12)
            why.append("Averages in downtrend alignment (20<50<100<200)")
        why.append("Price above %d/%d moving averages" % (above, len(have)))
        parts.append((s, 1.3))
    try:
        _, sd = supertrend(df, 10, 3.0)
        v = int(sd.iloc[-1])
        parts.append((84 if v > 0 else 16, 1.0))
        why.append("Supertrend %s" % ("up" if v > 0 else "down"))
    except Exception:
        pass
    ax, pdi, mdi = adx(df, 14)
    av = _last(ax)
    if _ok(av):
        why.append("ADX %s — trend %s" % (_f(av, 0), "strong" if av >= 25 else "weak/flat"))
        if av < 18 and parts:
            parts = [(50 + (s - 50) * 0.55, w) for s, w in parts]
    if not parts:
        return 50.0, ["Not enough bars for trend"]
    tot = sum(w for _, w in parts)
    return sum(s * w for s, w in parts) / tot, why


def _g_volat(df):
    close = df["Close"]
    px = float(close.iloc[-1])
    why, parts = [], []
    b = _last(boll_pctb(close, 20, 2.0))
    if _ok(b):
        if b > 1:
            s, t = 38, "Outside the upper Bollinger band — overextended"
        elif b >= 0.55:
            s, t = 82, "In the upper half of the Bollinger band (%%B %s)" % _f(b * 100, 0)
        elif b >= 0.45:
            s, t = 58, "Mid Bollinger"
        elif b >= 0:
            s, t = 34, "In the lower half of the Bollinger band (%%B %s)" % _f(b * 100, 0)
        else:
            s, t = 46, "Outside the lower Bollinger band — a bounce may come"
        parts.append((s, 1.0))
        why.append(t)
    a = _last(atr(df, 14))
    s20 = _last(sma(close, 20))
    if _ok(a) and _ok(s20) and a > 0:
        ext = (px - s20) / a
        if abs(ext) > 3:
            parts.append((40 if ext > 0 else 50, 0.8))
            why.append("Price is %s ATR away from its 20-day average — a pullback is likely" % _f(abs(ext), 1))
        else:
            parts.append((70 if ext > 0 else 46, 0.8))
    if len(df) > 60:
        lo, hi = float(df["Low"].tail(252).min()), float(df["High"].tail(252).max())
        if hi > lo:
            pos = (px - lo) / (hi - lo) * 100
            why.append("At %s%% of its 1-year range" % _f(pos, 0))
            parts.append((min(100, max(0, pos * 0.8 + 10)), 0.7))
    if not parts:
        return 50.0, []
    tot = sum(w for _, w in parts)
    return sum(s * w for s, w in parts) / tot, why


def grade(df, zones=None, tf_name="daily"):
    """Altı grubu puanlar, 0–100 skoru A–Z harfine çevirir ve Türkçe yorum üretir."""
    if df is None or len(df) < 30:
        return None
    pats = chart_patterns(df)
    divs = divergences(df, rsi(df["Close"], 14), limit=6)
    fns = {"mom": lambda: _g_momentum(df), "form": lambda: _g_form(df, pats, divs),
           "vol": lambda: _g_volume(df), "rr": lambda: _g_rr(df, zones),
           "trend": lambda: _g_trend(df), "volat": lambda: _g_volat(df)}
    groups, total = [], 0.0
    for key, name, w in GRADE_GROUPS:
        try:
            s, why = fns[key]()
        except Exception:
            s, why = 50.0, []
        s = float(min(100.0, max(0.0, s)))
        total += s * w / 100.0
        groups.append({"key": key, "name": name, "weight": w, "score": round(s, 1),
                       "points": round(s * w / 100.0, 1), "reasons": why})
    score = float(min(100.0, max(0.0, total)))
    li = int(round((100 - score) / 4.0))
    li = min(25, max(0, li))
    letter = LETTERS[li]
    if li <= 3:
        action, tone = "Strong Buy", "bull"
    elif li <= 8:
        action, tone = "Buy", "bull"
    elif li <= 11:
        action, tone = "Weak Buy", "bull"
    elif li <= 14:
        action, tone = "Neutral", "flat"
    elif li <= 17:
        action, tone = "Weak Sell", "bear"
    elif li <= 22:
        action, tone = "Sell", "bear"
    else:
        action, tone = "Strong Sell", "bear"
    return {"score": round(score, 1), "letter": letter, "action": action, "tone": tone,
            "groups": groups, "patterns": pats, "tf": tf_name,
            "text": _grade_text(df, groups, letter, action, score, tf_name, pats)}


def _grade_text(df, groups, letter, action, score, tf_name, pats):
    """Puanlardan doğal dilde Türkçe yorum kurar — uydurma yok, hepsi hesaplanan değerlerden."""
    gd = {g["key"]: g for g in groups}
    px = float(df["Close"].iloc[-1])
    out = []
    top = max(groups, key=lambda g: g["score"])
    bot = min(groups, key=lambda g: g["score"])
    out.append("On the %s timeframe, with %s points, I rate it **%s** — %s."
               % (tf_name, _f(score, 0), letter, action.lower()))
    mom, trend = gd["mom"], gd["trend"]
    lead = []
    if mom["reasons"]:
        lead.append(mom["reasons"][0])
    if trend["reasons"]:
        lead.append(trend["reasons"][-1] if len(trend["reasons"]) > 1 else trend["reasons"][0])
    if lead:
        out.append("What drives the picture: " + "; ".join(lead) + ".")
    if gd["form"]["reasons"] and pats:
        bits = [p["name"].lower() + ((" (" + p["note"] + ")") if p.get("note") else "") for p in pats[:2]]
        out.append("Patterns: " + ", ".join(bits) + ".")
    elif gd["form"]["reasons"]:
        out.append(gd["form"]["reasons"][0] + ".")
    if gd["vol"]["reasons"]:
        out.append(gd["vol"]["reasons"][0] + ".")
    if gd["rr"]["reasons"]:
        out.append(" ".join(r.rstrip(".") + "." for r in gd["rr"]["reasons"][:2]))
    out.append("Strongest side %s (%s/100), weakest side %s (%s/100). Last price %s."
               % (top["name"].lower(), _f(top["score"], 0), bot["name"].lower(), _f(bot["score"], 0), _f(px)))
    if gd["volat"]["reasons"]:
        out.append("Risk note: " + gd["volat"]["reasons"][0] + ".")
    return " ".join(out)


# ======================================================================
# v3.2 — Kurulum formasyonları (günlük): üçgen · dikdörtgen · merdiven · kırılım
#   Hepsi pivot noktaları üzerinden çalışır; her biri kırılacak SEVİYEYİ döndürür,
#   böylece 15 dakikalık teyit ve stop/hedef planı aynı seviyeyi kullanabilir.
# ======================================================================
SETUP_NAMES = {"triangle_sym": "Symmetrical triangle", "triangle_asc": "Ascending triangle",
               "triangle_desc": "Descending triangle", "rectangle": "Rectangle (horizontal channel)",
               "ladder": "Staircase (higher highs/lows)", "breakout": "Breakout",
               "breakdown": "Breakdown"}


def _fit(xs, ys):
    """En küçük kareler doğrusu: (eğim, sabit)."""
    x = np.asarray(xs, float)
    y = np.asarray(ys, float)
    if len(x) < 2:
        return 0.0, float(y[0]) if len(y) else 0.0
    den = ((x - x.mean()) ** 2).sum()
    if den <= 0:
        return 0.0, float(y.mean())
    m = float(((x - x.mean()) * (y - y.mean())).sum() / den)
    return m, float(y.mean() - m * x.mean())


def _state(close, level, a, side):
    """Fiyatın seviyeye göre durumu: kırılım / geri test / oluşum."""
    if a <= 0:
        a = max(abs(close) * 0.01, 1e-6)
    d = (close - level) / a if side == "bull" else (level - close) / a
    if d >= 0.25:
        return "breakout"
    if d >= -0.35:
        return "retest"
    return "forming"


def _vol_x(df, n=20):
    v = df["Volume"].astype(float)
    base = v.iloc[-n - 1:-1].mean()
    return float(v.iloc[-1] / base) if base and base == base and base > 0 else 1.0


def _close_pos(df):
    """Kapanışın günün aralığındaki yeri (1 = en tepe)."""
    h, lo, c = float(df["High"].iloc[-1]), float(df["Low"].iloc[-1]), float(df["Close"].iloc[-1])
    return (c - lo) / (h - lo) if h > lo else 0.5


def setup_patterns(df, lookback=140, left=3, right=3, limit=4):
    """Günlük grafikte kurulum formasyonları. Döner: [{key,name,kind,level,lower,state,
    bars_since,conf,vol_x,note,start}]  — en güçlüden zayıfa."""
    if df is None or len(df) < 45:
        return []
    d = df.tail(int(lookback))
    n = len(d)
    H = d["High"].to_numpy(float)
    L = d["Low"].to_numpy(float)
    C = d["Close"].to_numpy(float)
    px = float(C[-1])
    a = _last(atr(d, 14)) or px * 0.02
    hi_i, _ = pivot_points(d["High"], left, right)
    _, lo_i = pivot_points(d["Low"], left, right)
    vx = _vol_x(d)
    cpos = _close_pos(d)
    out = []

    # ---------------- 1) ÜÇGEN -------------------------------------------------
    # Son 3 tepeye ve son 3 dibe doğru uydurulur; bantların daralması aranır.
    if len(hi_i) >= 3 and len(lo_i) >= 3:
        hx, hy = hi_i[-3:], [H[j] for j in hi_i[-3:]]
        lx, ly = lo_i[-3:], [L[j] for j in lo_i[-3:]]
        span = max(hx[-1], lx[-1]) - min(hx[0], lx[0])
        if 15 <= span <= 130:
            sh, bh = _fit(hx, hy)
            sl, bl = _fit(lx, ly)
            x0 = min(hx[0], lx[0])
            w0 = (sh * x0 + bh) - (sl * x0 + bl)
            w1 = (sh * (n - 1) + bh) - (sl * (n - 1) + bl)
            shp, slp = sh / px * 100, sl / px * 100      # %/bar
            flat = 0.045
            key = None
            if w0 > 0 and w1 > 0:
                if shp < -flat and slp > flat and w1 < w0 * 0.78:
                    key, kind = "triangle_sym", "bull" if C[-1] > (C[-20] if n > 20 else C[0]) else "bear"
                elif abs(shp) <= flat and slp > flat and w1 < w0 * 0.88:
                    key, kind = "triangle_asc", "bull"
                elif shp < -flat and abs(slp) <= flat and w1 < w0 * 0.88:
                    key, kind = "triangle_desc", "bear"
            if key:
                up_line = sh * (n - 1) + bh
                dn_line = sl * (n - 1) + bl
                level = up_line if kind == "bull" else dn_line
                st_ = _state(px, level, a, kind)
                conf = 0.55 + (0.18 if w1 < w0 * 0.6 else 0.08) + (0.12 if st_ == "breakout" else 0.0)
                out.append({"key": key, "name": SETUP_NAMES[key], "kind": kind,
                            "level": float(level), "lower": float(dn_line if kind == "bull" else up_line),
                            "state": st_, "bars_since": 0, "conf": round(min(1.0, conf), 2),
                            "vol_x": round(vx, 2), "start": int(min(hx[0], lx[0])) + (len(df) - n),
                            "note": "band narrowed %s%%" % fmt_num((1 - w1 / w0) * 100, 0)})

    # ---------------- 2) DİKDÖRTGEN -------------------------------------------
    # Son tepeler birbirine, son dipler birbirine yakın → yatay sıkışma.
    if len(hi_i) >= 2 and len(lo_i) >= 2:
        hs = [H[j] for j in hi_i[-3:]]
        ls = [L[j] for j in lo_i[-3:]]
        top, bot = float(np.mean(hs)), float(np.mean(ls))
        tol = 0.028
        span = max(hi_i[-1], lo_i[-1]) - min(hi_i[-len(hs)], lo_i[-len(ls)])
        flat_top = all(abs(v - top) / max(top, 1e-9) <= tol for v in hs)
        flat_bot = all(abs(v - bot) / max(bot, 1e-9) <= tol for v in ls)
        height = (top - bot) / max(px, 1e-9)
        if flat_top and flat_bot and 0.025 <= height <= 0.30 and span >= 15:
            kind = "bull" if px >= (top + bot) / 2 else "bear"
            level = top if kind == "bull" else bot
            st_ = _state(px, level, a, kind)
            conf = 0.58 + (0.14 if len(hs) >= 3 and len(ls) >= 3 else 0.0) + \
                (0.14 if st_ == "breakout" else 0.0)
            out.append({"key": "rectangle", "name": SETUP_NAMES["rectangle"], "kind": kind,
                        "level": float(level), "lower": float(bot if kind == "bull" else top),
                        "state": st_, "bars_since": 0, "conf": round(min(1.0, conf), 2),
                        "vol_x": round(vx, 2),
                        "start": int(min(hi_i[-len(hs)], lo_i[-len(ls)])) + (len(df) - n),
                        "note": "%s – %s band, height %s%%"
                                % (fmt_num(bot, 2), fmt_num(top, 2), fmt_num(height * 100, 1))})

    # ---------------- 3) MERDİVEN ---------------------------------------------
    # Üst üste yükselen zirveler VE yükselen dipler (ya da tersi).
    if len(hi_i) >= 3 and len(lo_i) >= 3:
        hs = [H[j] for j in hi_i[-3:]]
        ls = [L[j] for j in lo_i[-3:]]
        step = 0.01
        up_h = all(hs[i + 1] > hs[i] * (1 + step) for i in range(2))
        up_l = all(ls[i + 1] > ls[i] * (1 + step) for i in range(2))
        dn_h = all(hs[i + 1] < hs[i] * (1 - step) for i in range(2))
        dn_l = all(ls[i + 1] < ls[i] * (1 - step) for i in range(2))
        kind = "bull" if (up_h and up_l) else "bear" if (dn_h and dn_l) else None
        if kind:
            level = float(hs[-1] if kind == "bull" else ls[-1])
            st_ = _state(px, level, a, kind)
            legs = (hs[-1] / hs[0] - 1) * 100 if kind == "bull" else (1 - ls[-1] / ls[0]) * 100
            conf = 0.56 + min(0.2, abs(legs) / 100) + (0.12 if st_ == "breakout" else 0.0)
            out.append({"key": "ladder", "name": SETUP_NAMES["ladder"], "kind": kind,
                        "level": level, "lower": float(ls[-1] if kind == "bull" else hs[-1]),
                        "state": st_, "bars_since": 0, "conf": round(min(1.0, conf), 2),
                        "vol_x": round(vx, 2), "start": int(min(hi_i[-3], lo_i[-3])) + (len(df) - n),
                        "note": "in three steps %s%%" % fmt_num(abs(legs), 1)})

    # ---------------- 4) KIRILIM ----------------------------------------------
    # N barlık zirvenin ATR payıyla üstünde kapanış + hacim teyidi + güçlü kapanış yeri.
    for N, tag in ((20, "20-day"), (55, "55-day")):
        if n < N + 6:
            continue
        prior_h = float(np.nanmax(H[-N - 1:-1]))
        prior_l = float(np.nanmin(L[-N - 1:-1]))
        if px > prior_h + 0.25 * a:
            since = 0
            for k in range(1, min(12, n - N)):
                ref = float(np.nanmax(H[-N - 1 - k:-1 - k]))
                if C[-1 - k] > ref + 0.25 * a:
                    since = k
                else:
                    break
            rng10 = (np.nanmax(H[-12:-1]) - np.nanmin(L[-12:-1])) / max(a, 1e-9)
            conf = 0.5 + (0.18 if vx >= 1.5 else 0.06 if vx >= 1.1 else -0.08) \
                + (0.12 if cpos >= 0.65 else 0.0) + (0.1 if rng10 <= 4.5 else 0.0) \
                + (0.08 if N == 55 else 0.0)
            out.append({"key": "breakout", "name": "%s high breakout" % tag, "kind": "bull",
                        "level": prior_h, "lower": prior_l, "state": "breakout",
                        "bars_since": int(since), "conf": round(min(1.0, max(0.15, conf)), 2),
                        "vol_x": round(vx, 2), "start": int(n - N - 1) + (len(df) - n),
                        "note": "%s high %s cleared · volume %sx%s"
                                % (tag, fmt_num(prior_h, 2), fmt_num(vx, 1),
                                   " · from a tight squeeze" if rng10 <= 4.5 else "")})
            break
        if px < prior_l - 0.25 * a:
            out.append({"key": "breakdown", "name": "%s low breakdown" % tag, "kind": "bear",
                        "level": prior_l, "lower": prior_h, "state": "breakout", "bars_since": 0,
                        "conf": 0.55, "vol_x": round(vx, 2), "start": int(n - N - 1) + (len(df) - n),
                        "note": "%s low %s broken" % (tag, fmt_num(prior_l, 2))})
            break

    out.sort(key=lambda p: (-(p["state"] == "breakout"), -p["conf"]))
    return out[:int(limit)]


# ======================================================================
# v5.11 — Short Term formasyonları: YALNIZCA kullanıcının seçtiği grafik formasyonları
#   Boğa bayrağı · boğa flaması (düşen kama biçimi dahil) · simetrik üçgen · alçalan üçgen · dikdörtgen / yatay
#   bant (yukarı ve aşağı kırılım) · yatay direnç kırılımı · omuz-baş-omuz (boyun çizgisi kırılımı).
#   Her formasyon, kırılımdan BİR ÖNCEKİ mumda biten pencerede aranır (k = 0 … ST_PAT_K mum önce): kırılımdan
#   sonraki mumlar formasyonu bozmaz. k = 0 → oluşuyor (fiyat hâlâ içeride) · k ≥ 1 → kırılım e+1. mumda.
#   Çıktı setup_patterns ile aynı biçimde (+ 'geo' grafik çizimi, 'side', 'target' ölçülü hedef).
# ======================================================================
ST_PAT_NAMES = {"bull_flag": "Bull flag", "bull_pennant": "Bull pennant", "triangle_sym": "Symmetrical triangle",
                "triangle_desc": "Descending triangle", "rectangle": "Rectangle (range)",
                "res_breakout": "Resistance breakout", "hs_top": "Head and shoulders"}
ST_PAT_KEYS = list(ST_PAT_NAMES)
ST_PAT_K = 10             # en fazla kaç mum önceki kırılım hâlâ listelenir
ST_PAT_BASE = {"bull_flag": 0.62, "bull_pennant": 0.62, "triangle_sym": 0.58, "triangle_desc": 0.6,
               "rectangle": 0.58, "res_breakout": 0.56, "hs_top": 0.62}


def _touches(mask, gap=3):
    """True değerlerden kaç ayrı temas var (aralarında en az `gap` mum)."""
    n_, last_ = 0, -10 ** 6
    for i, m in enumerate(mask):
        if m:
            if i - last_ > gap:
                n_ += 1
            last_ = i
    return n_


def _touch_idx(mask, gap=3):
    """Her temas grubunun ilk mumu."""
    out, last_ = [], -10 ** 6
    for i, m in enumerate(mask):
        if m:
            if i - last_ > gap:
                out.append(i)
            last_ = i
    return out


def _prior_trend(C, s, back=30, pct=0.04):
    """Formasyondan önceki eğilim: +1 yükseliş, −1 düşüş, 0 belirsiz."""
    s0 = max(0, s - back)
    if s - s0 < 8 or not C[s0]:
        return 0
    ch = C[s] / C[s0] - 1
    return 1 if ch >= pct else -1 if ch <= -pct else 0


def _st_done(A, key, kind, e, up, dn, conf, note, start, geo, target=None):
    """Ortak bitiş: kırılım geçerli mi (k ≥ 1 ise e+1. mum), şimdiki durum, kaç mum önce, hacim, seviye."""
    C, V, a, last = A["C"], A["V"], A["a"], A["n"] - 1
    lvl = up if kind == "bull" else dn
    oth = dn if kind == "bull" else up
    if e >= last:
        st_, since, j = "forming", 0, last
        px = C[last]
        if (kind == "bull" and px > lvl(last) + 0.25 * a) or (kind == "bear" and px < lvl(last) - 0.25 * a):
            return None                       # bugünkü mum zaten kırdı → k = 1 penceresinde yakalanır
    else:
        j = e + 1
        brk = C[j] > lvl(j) + 0.25 * a if kind == "bull" else C[j] < lvl(j) - 0.25 * a
        if not brk:
            return None
        st_ = _state(float(C[last]), float(lvl(last)), a, kind)
        if st_ == "forming":                   # kırılım geri döndü (başarısız) → gösterilmez
            return None
        since = last - j
    base = V[max(0, j - 20):j]
    vx = float(V[j] / base.mean()) if len(base) and base.mean() > 0 else 1.0
    if st_ != "forming":
        conf += 0.10 + (0.06 if vx >= 1.5 else 0.0)
    off = A["off"]
    return {"key": key, "name": ST_PAT_NAMES[key], "kind": kind, "side": "long" if kind == "bull" else "short",
            "level": float(lvl(last)), "lower": float(oth(last)), "state": st_, "bars_since": int(since),
            "conf": round(float(min(1.0, max(0.2, conf))), 2), "vol_x": round(vx, 2), "start": int(start) + off,
            "note": note, "target": (float(target) if target is not None and target == target else None),
            "geo": geo, "end": int(e) + off}


def _gp(A, i, p):
    return (int(i) + A["off"], float(p))


def _st_rect(A, e):
    """Dikdörtgen / yatay bant: düz tavan (≥ 2 tepe) + düz taban (≥ 2 dip), tüm mumlar bandın içinde, eğilimsiz.
    Temaslar pivot tepe / diplerden sayılır — pencerenin kenarına denk gelen yarım hareketler temas sayılmaz."""
    H, L, C, a = A["H"], A["L"], A["C"], A["a"]
    best = None
    for w in (12, 16, 20, 25, 30, 40, 50, 60):
        s = e - w + 1
        if s < 1:
            break
        ph = [i for i in A["hi"] if s <= i <= e]
        pl = [i for i in A["lo"] if s <= i <= e]
        if len(ph) < 2 or len(pl) < 2:
            continue
        top, bot = float(max(H[i] for i in ph)), float(min(L[i] for i in pl))
        hgt, mid = top - bot, (top + bot) / 2
        if mid <= 0 or not (0.025 <= hgt / mid <= 0.30 and 1.5 * a <= hgt <= 12 * a):
            continue
        if float(H[s:e + 1].max()) > top + 0.35 * a or float(L[s:e + 1].min()) < bot - 0.35 * a:
            continue                           # bandın dışına taşan mum var
        tt, tb = max(0.3 * a, 0.012 * top), max(0.3 * a, 0.012 * bot)
        th = [i for i in ph if H[i] >= top - tt]
        tl = [i for i in pl if L[i] <= bot + tb]
        if len(th) < 2 or len(tl) < 2:
            continue
        sl, _b = _fit(np.arange(w), C[s:e + 1])
        if abs(sl) * w > 0.45 * hgt:
            continue
        sc = len(th) + len(tl) + w / 25.0
        if best is None or sc > best[0]:
            best = (sc, s, top, bot, th, tl)
    if not best:
        return None
    _sc, s, top, bot, th, tl = best
    nt, nb = len(th), len(tl)
    last = A["n"] - 1
    tr_ = _prior_trend(C, s)
    if e < last:
        kind = "bull" if C[e + 1] > top else "bear"
    else:
        kind = "bull" if tr_ > 0 else "bear" if tr_ < 0 else ("bull" if C[e] >= (top + bot) / 2 else "bear")
    conf = ST_PAT_BASE["rectangle"] + min(0.12, 0.03 * (nt + nb - 4)) + \
        (0.06 if (tr_ > 0 and kind == "bull") or (tr_ < 0 and kind == "bear") else 0.0)
    up, dn = (lambda x: top), (lambda x: bot)
    hgt = top - bot
    geo = {"lines": [{"pts": [_gp(A, s, top), _gp(A, last, top)], "w": 2},
                     {"pts": [_gp(A, s, bot), _gp(A, last, bot)], "w": 2}],
           "dots": [_gp(A, i, H[i]) for i in th] + [_gp(A, i, L[i]) for i in tl],
           "fill": [_gp(A, s, top), _gp(A, e, top), _gp(A, e, bot), _gp(A, s, bot)],
           "at": _gp(A, (s + e) // 2, top)}
    note = "%s – %s range, %d / %d touches, height %s%%" % (fmt_num(bot, 2), fmt_num(top, 2), nt, nb,
                                                            fmt_num(hgt / ((top + bot) / 2) * 100, 1))
    return _st_done(A, "rectangle", kind, e, up, dn, conf, note, s, geo,
                    target=(top + hgt) if kind == "bull" else (bot - hgt))


def _st_res(A, e):
    """Yatay direnç kırılımı: aynı tavana ≥ 2 pivot tepe, mumlar tavanın altında, taban serbest (yükselen dipler de
    olabilir); kırılım güçlü bir mumla (görseldeki büyük yeşil mum)."""
    H, L, C, O, a = A["H"], A["L"], A["C"], A["O"], A["a"]
    best = None
    for w in (15, 20, 30, 40, 60):
        s = e - w + 1
        if s < 1:
            break
        ph = [i for i in A["hi"] if s <= i <= e]
        if len(ph) < 2:
            continue
        R = float(max(H[i] for i in ph))
        if float(H[s:e + 1].max()) > R + 0.35 * a:
            continue
        tt = max(0.25 * a, 0.01 * R)
        th = [i for i in ph if H[i] >= R - tt]
        if len(th) < 2 or th[-1] - th[0] < 5:
            continue
        depth = (R - float(L[s:e + 1].min())) / R if R else 0
        if not (0.02 <= depth <= 0.30):
            continue
        # gerçek direnç: temaslar arasında fiyat belirgin geri çekilmeli (düzgün yükselen trendde ardışık tepeler
        # direnç sayılmaz) ve temaslar yatay olmalı
        if float(L[th[0]:th[-1] + 1].min()) > R - max(1.5 * a, 0.025 * R):
            continue
        if abs(_fit(th, [H[i] for i in th])[0]) * (th[-1] - th[0]) > tt:
            continue
        sc = len(th) + w / 30.0
        if best is None or sc > best[0]:
            best = (sc, s, R, th)
    if not best:
        return None
    _sc, s, R, th = best
    nt = len(th)
    last = A["n"] - 1
    if e < last:
        j = e + 1
        rg = H[j] - L[j]
        if rg <= 0 or (C[j] - L[j]) / rg < 0.5 or C[j] <= O[j]:
            return None                        # kırılım mumu zayıf
    elif C[e] < R - 1.0 * a:
        return None                            # dirence yaklaşmadı — henüz kurulum yok
    up = (lambda x: R)
    lo_ = float(L[s:e + 1].min())
    dn = (lambda x: lo_)
    conf = ST_PAT_BASE["res_breakout"] + min(0.12, 0.04 * (nt - 2)) + (0.05 if _prior_trend(C, s) > 0 else 0.0)
    dots = [_gp(A, i, H[i]) for i in th]
    if e < last:
        dots.append(_gp(A, e + 1, C[e + 1]))
    geo = {"lines": [{"pts": [_gp(A, s, R), _gp(A, last, R)], "w": 2}], "dots": dots, "fill": None,
           "at": _gp(A, th[0], R)}
    note = "resistance %s, %d touches" % (fmt_num(R, 2), nt)
    return _st_done(A, "res_breakout", "bull", e, up, dn, conf, note, s, geo, target=R + (R - lo_))


def _seq(idx, arr, kind, a):
    """Son 3 (ya da 2) pivot: 'dn' alçalan · 'up' yükselen · 'flat' yatay."""
    for m in (3, 2):
        if len(idx) < m:
            continue
        xs = idx[-m:]
        ys = [float(arr[i]) for i in xs]
        if kind == "dn" and all(ys[k + 1] < ys[k] - 0.25 * a for k in range(m - 1)):
            return xs
        if kind == "up" and all(ys[k + 1] > ys[k] + 0.25 * a for k in range(m - 1)):
            return xs
        if kind == "flat" and max(ys) - min(ys) <= max(0.5 * a, 0.015 * np.mean(ys)):
            return xs
    return None


def _st_tri(A, e, desc=False):
    """Simetrik üçgen (alçalan tepeler + yükselen dipler) · alçalan üçgen (alçalan tepeler + yatay taban)."""
    H, L, C, a, r = A["H"], A["L"], A["C"], A["a"], A["r"]
    hi = [i for i in A["hi"] if e - 120 <= i <= e - r]
    lo = [i for i in A["lo"] if e - 120 <= i <= e - r]
    hx = _seq(hi, H, "dn", a)
    lx = _seq(lo, L, "flat" if desc else "up", a)
    if not hx or not lx:
        return None
    x0 = min(hx[0], lx[0])
    if not (12 <= e - x0 <= 120) or max(hx[0], lx[0]) >= min(hx[-1], lx[-1]):
        return None                            # tepeler ve dipler iç içe olmalı
    sh, bh = _fit(hx, [H[i] for i in hx])
    if desc:
        S = float(np.mean([L[i] for i in lx]))
        sl, bl = 0.0, S
    else:
        sl, bl = _fit(lx, [L[i] for i in lx])
    up = (lambda x: sh * x + bh)
    dn = (lambda x: sl * x + bl)
    w0, w1 = up(x0) - dn(x0), up(e) - dn(e)
    if w0 <= 0 or w1 <= 0 or w1 > w0 * (0.8 if desc else 0.75) or sh >= 0:
        return None
    if w0 < max(2.0 * a, 0.03 * float(C[e])):
        return None                            # çok küçük — gürültü, formasyon değil
    if not desc and (sl <= 0 or not (0.25 <= (-sh) / sl <= 4.0)):
        return None
    cc = C[x0:e + 1]
    xs = np.arange(x0, e + 1)
    if np.any(cc > up(xs) + 0.4 * a) or np.any(cc < dn(xs) - 0.4 * a):
        return None
    last = A["n"] - 1
    tr_ = _prior_trend(C, x0)
    key = "triangle_desc" if desc else "triangle_sym"
    if e < last:
        kind = "bull" if C[e + 1] > up(e + 1) else "bear"
        if desc and kind == "bull":
            return None                        # alçalan üçgen yalnızca aşağı kırılımla (görsel)
    else:
        kind = "bear" if desc else ("bull" if tr_ >= 0 else "bear")
    conf = ST_PAT_BASE[key] + (0.08 if w1 < w0 * 0.55 else 0.03) + \
        (0.06 if (tr_ > 0 and kind == "bull") or (tr_ < 0 and kind == "bear") else 0.0) + \
        (0.04 if len(hx) >= 3 and len(lx) >= 3 else 0.0)
    geo = {"lines": [{"pts": [_gp(A, x0, up(x0)), _gp(A, last, up(last))], "w": 2},
                     {"pts": [_gp(A, x0, dn(x0)), _gp(A, last, dn(last))], "w": 2}],
           "dots": [_gp(A, i, H[i]) for i in hx] + [_gp(A, i, L[i]) for i in lx],
           "fill": [_gp(A, x0, up(x0)), _gp(A, e, up(e)), _gp(A, e, dn(e)), _gp(A, x0, dn(x0))],
           "at": _gp(A, (x0 + e) // 2, max(up(x0), up(e)))}
    note = ("horizontal support %s, lower highs" % fmt_num(dn(e), 2) if desc else
            "band narrowed %s%%" % fmt_num((1 - w1 / w0) * 100, 0))
    target = (dn(last) - w0) if kind == "bear" else (up(last) + w0)
    return _st_done(A, key, kind, e, up, dn, conf, note, x0, geo, target=target)


def _env_line(xs, ys, upper, a):
    """Noktalardan geçen doğru (en küçük kareler), sonra zarf: tüm noktalar çizginin altında (üst) / üstünde (alt)."""
    xs = np.asarray(xs, float)
    ys = np.asarray(ys, float)
    m, b = _fit(xs, ys) if len(xs) >= 2 else (0.0, float(ys[0]) if len(ys) else 0.0)
    b = float(np.max(ys - m * xs)) if upper else float(np.min(ys - m * xs))
    return m, b


def _st_flag(A, e):
    """Boğa bayrağı / flaması: sert yükseliş (direk) + sıkı, yukarı eğimsiz konsolidasyon. Üst çizgi direğin
    tepesinden başlar ve alçalan ara tepelerden geçer; alt çizgi konsolidasyonun diplerinden. Paralel → bayrak,
    daralan → flama (iki çizgi de aşağı eğimliyse düşen kama biçimi)."""
    H, L, C, a = A["H"], A["L"], A["C"], A["a"]
    best = None
    for fl in range(4, 21):
        pe = e - fl
        if pe < 6:
            break
        if H[pe] < float(H[pe + 1:e + 1].max()):
            continue                           # bayrak direğin tepesini aşmamalı
        w_lo = np.arange(max(0, pe - 20), pe - 2)
        if not len(w_lo):
            continue
        p0 = int(w_lo[np.argmin(L[w_lo])])
        hgt = float(H[pe] - L[p0])
        if hgt <= 0 or L[p0] <= 0:
            continue
        # direğin başı: dipten sonra fiyatın dip + %15 yükseklik bandında kaldığı SON mum (yatay taban direğe sayılmaz)
        ps = max(k for k in range(p0, pe) if L[k] <= L[p0] + 0.15 * hgt)
        plen = pe - ps
        gain = hgt / float(L[p0])
        if plen < 2 or hgt < 2.5 * a or gain < 0.06 or gain / max(plen, 1) < 0.006 or fl > 1.5 * plen + 6:
            continue
        fx = np.arange(pe + 1, e + 1)
        retr = (float(H[pe]) - float(L[fx].min())) / hgt
        if retr > 0.5:
            continue
        rng_f, rng_p = float((H[fx] - L[fx]).mean()), float((H[ps:pe + 1] - L[ps:pe + 1]).mean())
        if rng_p <= 0 or rng_f > 1.0 * rng_p:
            continue
        sh_ = [i for i in fx[:-1] if H[i] >= H[i - 1] and H[i] >= H[i + 1]]
        sl_ = [i for i in fx if (i == fx[-1] or L[i] <= L[i + 1]) and L[i] <= L[i - 1]]
        ux = [pe] + sh_ if sh_ else [pe, int(fx[np.argmax(H[fx])])]
        su, bu = _env_line(ux, [H[i] for i in ux], True, a)
        lx_ = sl_ if len(sl_) >= 2 else list(fx)
        sl, bl = _env_line(lx_, [L[i] for i in lx_], False, a)
        bl = min(bl, float(np.min(L[fx] - sl * fx)))
        bu = max(bu, float(np.max(H[fx] - su * fx)))
        w0 = (su * fx[0] + bu) - (sl * fx[0] + bl)
        w1 = (su * fx[-1] + bu) - (sl * fx[-1] + bl)
        if w0 <= 0 or w1 <= 0 or su > 0.08 * a:
            continue
        ratio = w1 / w0
        if ratio <= 0.65 and su < 0 and sl > su:
            key = "bull_pennant"
        elif ratio <= 1.35 and sl <= 0.08 * a:
            key = "bull_flag"
        else:
            continue
        sc = gain * 10 + (1 - retr) + min(fl, 12) / 12.0 + (1 - rng_f / rng_p)
        if best is None or sc > best[0]:
            best = (sc, key, ps, pe, su, bu, sl, bl, gain, retr, rng_f / rng_p, hgt)
    if not best:
        return None
    _sc, key, ps, pe, su, bu, sl, bl, gain, retr, tight, hgt = best
    up = (lambda x: su * x + bu)
    dn = (lambda x: sl * x + bl)
    last = A["n"] - 1
    conf = ST_PAT_BASE[key] + min(0.12, gain) + (0.06 if retr <= 0.33 else 0.0) + (0.04 if tight <= 0.6 else 0.0)
    xe = max(e, min(last, e + 3))
    geo = {"lines": [{"pts": [_gp(A, ps, L[ps]), _gp(A, pe, H[pe])], "w": 2, "c": "#3DDC97"},
                     {"pts": [_gp(A, pe, up(pe)), _gp(A, xe, up(xe))], "w": 2},
                     {"pts": [_gp(A, pe + 1, dn(pe + 1)), _gp(A, xe, dn(xe))], "w": 2}],
           "dots": [_gp(A, ps, L[ps]), _gp(A, pe, H[pe])],
           "fill": [_gp(A, pe, up(pe)), _gp(A, e, up(e)), _gp(A, e, dn(e)), _gp(A, pe + 1, dn(pe + 1))],
           "at": _gp(A, pe, H[pe])}
    wedge = key == "bull_pennant" and sl < 0
    note = "%s%% pole in %d days, %s pullback %s%%%s" % (
        fmt_num(gain * 100, 0), pe - ps, "pennant" if key == "bull_pennant" else "flag", fmt_num(retr * 100, 0),
        " · falling-wedge shape" if wedge else "")
    return _st_done(A, key, "bull", e, up, dn, conf, note, ps, geo, target=up(last) + hgt)


def _st_hs(A, e):
    """Omuz-baş-omuz (tepe): sol omuz < baş > sağ omuz, omuzlar benzer; boyun çizgisi iki dipten geçer."""
    H, L, C, a, r = A["H"], A["L"], A["C"], A["a"], A["r"]
    hi = [i for i in A["hi"] if e - 140 <= i <= e - r]
    if len(hi) < 3:
        return None
    last = A["n"] - 1
    trip = [(hi[-3], hi[-2], hi[-1])] + ([(hi[-4], hi[-3], hi[-2])] if len(hi) >= 4 else [])
    for ls, hd, rs in trip:
        if hd - ls < 4 or rs - hd < 4 or rs - ls > 120:
            continue
        if not (H[hd] > H[ls] + 0.5 * a and H[hd] > H[rs] + 0.5 * a):
            continue
        if abs(H[ls] - H[rs]) > max(1.2 * a, 0.05 * H[hd]):
            continue
        t1 = ls + int(np.argmin(L[ls:hd + 1]))
        t2 = hd + int(np.argmin(L[hd:rs + 1]))
        if t2 <= t1:
            continue
        m = (L[t2] - L[t1]) / (t2 - t1)
        if abs(m) > 0.3 * a:
            continue
        neck = (lambda x, m=m, t1=t1: L[t1] + m * (x - t1))
        if H[ls] < neck(ls) + 1.0 * a or H[rs] < neck(rs) + 1.0 * a:
            continue
        if H[hd] - neck(hd) < max(2.0 * a, 0.03 * float(H[hd])):
            continue                           # baş boyun çizgisinin yeterince üstünde değil
        xs = np.arange(rs, e + 1)
        if np.any(C[xs] < neck(xs) - 0.25 * a) or H[rs + 1:e + 1].max(initial=-np.inf) > H[hd]:
            continue                           # e'den önce kırılmış ya da baş aşılmış
        tr_ = _prior_trend(C, ls)
        conf = ST_PAT_BASE["hs_top"] + (0.06 if tr_ > 0 else 0.0) + \
            (0.05 if abs(H[ls] - H[rs]) <= 0.6 * a else 0.0)
        top = (lambda x: H[rs])
        hh = float(H[hd] - neck(hd))
        geo = {"lines": [{"pts": [_gp(A, ls, H[ls]), _gp(A, t1, L[t1]), _gp(A, hd, H[hd]), _gp(A, t2, L[t2]),
                                  _gp(A, rs, H[rs])], "w": 1.6, "dash": True},
                         {"pts": [_gp(A, max(0, t1 - 3), neck(max(0, t1 - 3))), _gp(A, last, neck(last))], "w": 2}],
               "dots": [_gp(A, ls, H[ls]), _gp(A, hd, H[hd]), _gp(A, rs, H[rs])], "fill": None,
               "at": _gp(A, hd, H[hd])}
        note = "neckline %s%s" % (fmt_num(neck(last), 2), " broken" if e < last else " — right shoulder formed")
        return _st_done(A, "hs_top", "bear", e, top, neck, conf, note, ls, geo, target=neck(last) - hh)
    return None


_ST_DETECT = [("bull_flag", _st_flag), ("triangle_sym", lambda A, e: _st_tri(A, e, False)),
              ("triangle_desc", lambda A, e: _st_tri(A, e, True)), ("rectangle", _st_rect),
              ("res_breakout", _st_res), ("hs_top", _st_hs)]


def st_patterns(df, lookback=160, limit=4, keys=None):
    """v5.11 — Short Term: yalnızca kullanıcının formasyonları. Döner: [{key,name,kind,side,level,lower,state,
    bars_since,conf,vol_x,note,start,end,target,geo}] — önce kırılım / geri test, sonra güven."""
    if df is None or len(df) < 45:
        return []
    d = df.tail(int(lookback))
    n = len(d)
    A = {"H": d["High"].to_numpy(float), "L": d["Low"].to_numpy(float), "C": d["Close"].to_numpy(float),
         "O": d["Open"].to_numpy(float), "V": pd.to_numeric(d["Volume"], errors="coerce").fillna(0.0).to_numpy(float),
         "n": n, "off": len(df) - n, "r": 3}
    if not np.isfinite(A["C"]).all() or A["C"][-1] <= 0:
        A["C"] = np.nan_to_num(A["C"], nan=float(np.nanmean(A["C"])))
    A["a"] = _last(atr(d, 14)) or float(A["C"][-1]) * 0.02
    if not A["a"] or A["a"] != A["a"]:
        A["a"] = float(A["C"][-1]) * 0.02
    A["hi"], _ = pivot_points(d["High"], 3, 3)
    _, A["lo"] = pivot_points(d["Low"], 3, 3)
    found = {}
    for k in list(range(1, ST_PAT_K + 1)) + [0]:      # önce kırılımlar (en yeni önce), sonra oluşan formasyon
        e = n - 1 - k
        if e < 30:
            break
        for key, fn in _ST_DETECT:
            if key in found or (key == "bull_flag" and "bull_pennant" in found):
                continue
            if keys and key not in keys and not (key == "bull_flag" and "bull_pennant" in keys):
                continue
            try:
                p = fn(A, e)
            except Exception:
                p = None
            if p:
                found[p["key"]] = p
    out = list(found.values())
    rect = found.get("rectangle")
    if rect and "res_breakout" in found and abs(found["res_breakout"]["level"] - rect["level"]) <= 0.5 * A["a"]:
        out = [p for p in out if p["key"] != "res_breakout"]       # aynı tavan: dikdörtgen yeterli
    out.sort(key=lambda p: (-(p["state"] in ("breakout", "retest")), -p["conf"], p["bars_since"]))
    return out[:int(limit)]


def st_geometry(df, key):
    """v5.11 — seçili formasyonun çizimi (setup_geometry biçimi) — st_patterns ile aynı tespitten."""
    try:
        p = next((x for x in st_patterns(df, limit=8) if x["key"] == key), None)
    except Exception:
        p = None
    if not p or not p.get("geo"):
        return None
    g = dict(p["geo"])
    g.update(key=key, label=p["name"] + (" ▼" if p["kind"] == "bear" else ""))
    return g


# ---------------------------------------------------------------- v5.11 — mum formasyonları (bonus)
CANDLES = {"hammer": ("Hammer", "bull"), "shooting_star": ("Shooting star", "bear"),
           "bull_engulf": ("Bullish engulfing", "bull"), "bear_engulf": ("Bearish engulfing", "bear"),
           "morning_star": ("Morning star", "bull"), "evening_star": ("Evening star", "bear"),
           "dragonfly": ("Dragonfly doji", "bull"), "three_soldiers": ("Three white soldiers", "bull"),
           "rising_three": ("Rising three methods", "bull"), "falling_three": ("Falling three methods", "bear")}
CANDLE_PTS = 6.0          # AI skoru: işlem yönünde mum varsa bonus (yoksa ceza YOK)
CANDLE_PTS_15 = 3.0       # 15 dakikalık grafikte de varsa ek bonus


def candle_patterns(df, lookback=3):
    """v5.11 — 10 mum formasyonu; son `lookback` mumdan birinde BİTENLER. Döner: [{key,name,kind,i,ago,bars}]
    (en yeni önce). Dönüş formasyonları kısa bir geri çekilme / yükseliş bağlamı ister, devam formasyonları istemez."""
    if df is None or len(df) < 12:
        return []
    d = df.tail(40)
    O, H, L, C = (d[c].to_numpy(float) for c in ("Open", "High", "Low", "Close"))
    n, off = len(C), len(df) - len(d)
    body = np.abs(C - O)
    rng = H - L
    upw = H - np.maximum(O, C)
    low = np.minimum(O, C) - L
    out = []

    def add(key, i, bars):
        nm, kd = CANDLES[key]
        out.append({"key": key, "name": nm, "kind": kd, "i": int(i) + off, "ago": int(n - 1 - i), "bars": bars})

    def dip(i):
        return L[i] <= np.min(L[max(0, i - 5):i + 1]) * 1.002 or C[i - 1] < C[max(0, i - 4)]

    def peak(i):
        return H[i] >= np.max(H[max(0, i - 5):i + 1]) * 0.998 or C[i - 1] > C[max(0, i - 4)]

    for i in range(max(6, n - int(lookback)), n):
        ab = float(np.mean(body[i - 10:i])) if i >= 10 else float(np.mean(body[:i]))
        ar = float(np.mean(rng[i - 10:i])) if i >= 10 else float(np.mean(rng[:i]))
        R = rng[i]
        if ab <= 0 or ar <= 0 or R <= 0:
            continue
        bull_i, bear_i = C[i] > O[i], C[i] < O[i]
        # tek mum
        if body[i] <= 0.35 * R and low[i] >= 2 * body[i] and low[i] >= 0.55 * R and upw[i] <= 0.15 * R \
                and R >= 0.6 * ar and dip(i):
            add("hammer", i, 1)
        if body[i] <= 0.35 * R and upw[i] >= 2 * body[i] and upw[i] >= 0.55 * R and low[i] <= 0.15 * R \
                and R >= 0.6 * ar and peak(i):
            add("shooting_star", i, 1)
        if body[i] <= 0.1 * R and upw[i] <= 0.1 * R and low[i] >= 0.65 * R and R >= 0.5 * ar and dip(i):
            add("dragonfly", i, 1)
        # iki mum
        p = i - 1
        if C[p] < O[p] and bull_i and O[i] <= C[p] and C[i] >= O[p] and body[i] > body[p] \
                and body[i] >= 0.5 * ab and (C[p] < C[max(0, p - 2)] or dip(p)):
            add("bull_engulf", i, 2)
        if C[p] > O[p] and bear_i and O[i] >= C[p] and C[i] <= O[p] and body[i] > body[p] \
                and body[i] >= 0.5 * ab and (C[p] > C[max(0, p - 2)] or peak(p)):
            add("bear_engulf", i, 2)
        # üç mum
        a1, a2 = i - 2, i - 1
        if C[a1] < O[a1] and body[a1] >= max(0.6 * rng[a1], ab) and body[a2] <= 0.35 * body[a1] \
                and max(O[a2], C[a2]) <= C[a1] + 0.1 * body[a1] and bull_i and C[i] > (O[a1] + C[a1]) / 2 \
                and body[i] >= 0.5 * body[a1]:
            add("morning_star", i, 3)
        if C[a1] > O[a1] and body[a1] >= max(0.6 * rng[a1], ab) and body[a2] <= 0.35 * body[a1] \
                and min(O[a2], C[a2]) >= C[a1] - 0.1 * body[a1] and bear_i and C[i] < (O[a1] + C[a1]) / 2 \
                and body[i] >= 0.5 * body[a1]:
            add("evening_star", i, 3)
        tw = (a1, a2, i)
        if all(C[k] > O[k] and body[k] >= 0.5 * ab and body[k] >= 0.5 * rng[k] and upw[k] <= 0.35 * body[k]
               for k in tw) and C[a2] > C[a1] and C[i] > C[a2] and O[a1] < O[a2] <= C[a1] and O[a2] < O[i] <= C[a2]:
            add("three_soldiers", i, 3)
        # beş mum: yükselen / düşen üç metot
        if i >= 4:
            f, mid = i - 4, (i - 3, i - 2, i - 1)
            if C[f] > O[f] and body[f] >= max(1.2 * ab, 0.6 * rng[f]) and bull_i and C[i] > C[f] \
                    and body[i] >= 0.8 * ab and all(body[k] <= 0.6 * body[f] and H[k] <= H[f] and L[k] >= L[f]
                                                    for k in mid) and sum(C[k] < O[k] for k in mid) >= 2:
                add("rising_three", i, 5)
            if C[f] < O[f] and body[f] >= max(1.2 * ab, 0.6 * rng[f]) and bear_i and C[i] < C[f] \
                    and body[i] >= 0.8 * ab and all(body[k] <= 0.6 * body[f] and H[k] <= H[f] and L[k] >= L[f]
                                                    for k in mid) and sum(C[k] > O[k] for k in mid) >= 2:
                add("falling_three", i, 5)
    out.sort(key=lambda c: (c["ago"], -c["bars"]))
    return out


def candles_for(cands, kind):
    """İşlem yönündeki mumlar (bull → long, bear → short)."""
    return [c for c in (cands or []) if c.get("kind") == kind]


def candle_text(c, tf="daily"):
    """'Bullish engulfing (daily, today)' · '(15-min, 2 candles ago)'."""
    ago = int(c.get("ago") or 0)
    if tf == "daily":
        when = "today" if ago == 0 else "yesterday" if ago == 1 else "%d days ago" % ago
    else:
        when = "last candle" if ago == 0 else "%d candle%s ago" % (ago, "" if ago == 1 else "s")
    return "%s (%s, %s)" % (c["name"], tf, when)


def confirm_15m(df15, level, kind="bull", vol_n=20, window=26):
    """Günlük kırılımın 15 dakikalık grafikte tutup tutmadığı.
    teyitli = seviyenin üstünde + hacimli kesiş + EMA9>EMA21 · bekleniyor = zayıf · bozuldu = altına döndü."""
    out = {"state": "no data", "ok": False, "vol_x": None, "bars_since": None,
           "note": "Could not load 15-minute data", "last": None, "candles": []}
    if df15 is None or len(df15) < 12 or level is None or not _ok(level):
        return out
    try:                                          # v5.11: son 15 dakikalık mumlarda da mum formasyonları
        out["candles"] = candle_patterns(df15, 4)
    except Exception:
        out["candles"] = []
    c = df15["Close"].to_numpy(float)
    v = df15["Volume"].astype(float).to_numpy()
    px = float(c[-1])
    out["last"] = px
    e9, e21 = _last(ema(df15["Close"], 9)), _last(ema(df15["Close"], 21))
    aligned = _ok(e9) and _ok(e21) and ((e9 > e21) if kind == "bull" else (e9 < e21))
    above = px > level if kind == "bull" else px < level
    cross = None
    lo = max(1, len(c) - int(window))
    for i in range(len(c) - 1, lo - 1, -1):
        prev, cur = c[i - 1], c[i]
        if kind == "bull" and prev <= level < cur:
            cross = i
            break
        if kind == "bear" and prev >= level > cur:
            cross = i
            break
    vx = None
    if cross is not None:
        base = v[max(0, cross - vol_n):cross]
        m = float(base.mean()) if len(base) else 0.0
        vx = round(float(v[cross]) / m, 2) if m > 0 else None
        out["bars_since"] = int(len(c) - 1 - cross)
    last_vx = None
    base = v[-vol_n - 1:-1]
    if len(base) and base.mean() > 0:
        last_vx = round(float(v[-1]) / float(base.mean()), 2)
    out["vol_x"] = vx if vx is not None else last_vx
    strong = (vx is not None and vx >= 1.3) or (last_vx is not None and last_vx >= 1.3)
    if not above:
        out["state"] = "failed"
        out["note"] = "15m price turned back through the %s level (%s)" % (fmt_num(level, 2),
                                                              "below" if kind == "bull" else "above")
        return out
    if strong and aligned:
        out["state"], out["ok"] = "confirmed", True
        out["note"] = "15m holding above %s · volume %sx · EMA9>EMA21" \
            % (fmt_num(level, 2), fmt_num(out["vol_x"] or 1, 1))
    else:
        out["state"] = "pending"
        eksik = []
        if not strong:
            eksik.append("volume weak")
        if not aligned:
            eksik.append("EMA alignment has not turned yet")
        out["note"] = "15m above the level but " + " and ".join(eksik)
    return out


def swing_plan(df, zones, level=None, kind="bull", tp1_part=0.40):
    """Stop / hedef planı: stop son günlük mumun ya da destek bandının altı,
    TP1 bir sonraki S/R bandı (burada %40 satılır), kalan %60 trendi takip eder;
    TP1'e ulaşınca kalanın stopu TP1 seviyesine çekilir."""
    if df is None or len(df) < 20:
        return None
    px = float(df["Close"].iloc[-1])
    a = _last(atr(df, 14)) or px * 0.02
    last_low = float(df["Low"].iloc[-1])
    last_high = float(df["High"].iloc[-1])
    zones = zones or []
    sup = [z for z in zones if (z["lo"] + z["hi"]) / 2 < px]
    res = [z for z in zones if (z["lo"] + z["hi"]) / 2 > px]
    sup.sort(key=lambda z: -(z["lo"] + z["hi"]) / 2)
    res.sort(key=lambda z: (z["lo"] + z["hi"]) / 2)
    if kind == "bull":
        cands = [("last daily candle", last_low - 0.08 * a)]
        if sup:
            cands.append(("support band", float(sup[0]["lo"]) - 0.08 * a))
        if level is not None and _ok(level):
            cands.append(("breakout level", float(level) - 0.5 * a))
        name, stop = min(cands, key=lambda x: x[1])
        if px - stop > 3.2 * a:                       # çok geniş stop → ATR'ye çek
            name, stop = "2×ATR (bands too far)", px - 2.0 * a
        risk = max(px - stop, 0.15 * a)
        t1_src = "resistance band"
        tp1 = float(res[0]["lo"]) if res else px + 2.0 * risk
        if not res:
            t1_src = "2R target"
        if tp1 <= px + 0.35 * risk:                   # bant çok yakınsa bir sonrakine geç
            if len(res) > 1:
                tp1 = float(res[1]["lo"])
            else:
                tp1, t1_src = px + 2.0 * risk, "2R target"
        t2_src = "the second band above"
        nxt = [z for z in res if float(z["lo"]) > tp1 * 1.001]
        tp2 = float(nxt[0]["lo"]) if nxt else px + 3.5 * risk
        if not nxt:
            t2_src = "3.5R target"
    else:
        cands = [("last daily candle", last_high + 0.08 * a)]
        if res:
            cands.append(("resistance band", float(res[0]["hi"]) + 0.08 * a))
        name, stop = max(cands, key=lambda x: x[1])
        if stop - px > 3.2 * a:
            name, stop = "2×ATR (bands too far)", px + 2.0 * a
        risk = max(stop - px, 0.15 * a)
        tp1 = float(sup[0]["hi"]) if sup else px - 2.0 * risk
        t1_src = "support band" if sup else "2R target"
        nxt = [z for z in sup if float(z["hi"]) < tp1 * 0.999]
        tp2 = float(nxt[0]["hi"]) if nxt else px - 3.5 * risk
        t2_src = "the second band below" if nxt else "3.5R target"
    rr1 = abs(tp1 - px) / risk if risk > 0 else 0.0
    rr2 = abs(tp2 - px) / risk if risk > 0 else 0.0
    part = float(min(0.9, max(0.1, tp1_part)))
    return {"entry": round(px, 4), "stop": round(stop, 4), "tp1": round(tp1, 4), "tp2": round(tp2, 4),
            "risk": round(risk, 4), "risk_pct": round(risk / px * 100, 2),
            "rr1": round(rr1, 2), "rr2": round(rr2, 2), "atr": round(float(a), 4),
            "stop_src": name, "tp1_src": t1_src, "tp2_src": t2_src,
            "part1": part, "part2": round(1 - part, 2),
            "rule": ("Sell %d%% at TP1 and let the remaining %d%% ride the trend; once TP1 is hit "
                     "the stop on the rest moves up to TP1 (%s)."
                     % (round(part * 100), round((1 - part) * 100), fmt_num(tp1, 2)))}


# ======================================================================
# v3.2 — "Yapay Zeka Trade Fırsatları" taraması
#   1) Ucuz filtreler (fiyat, günlük değişim, piyasa değeri) → hacme göre sırala
#   2) İlk N adayın günlük verisinde EMA21 / EMA50 kapısı
#   3) Kalanların ilk 20'sinde formasyon + 15 dakikalık teyit + stop/hedef planı
# ======================================================================
AI_FILTER = {
    "min_price": 3.0,        # fiyat ≥ 3 $
    "min_change": 0.01,      # günlük değişim > %0,01 (pozitif yönde)
    "min_cap": 300e6,        # piyasa değeri ≥ 300 M$
    "ema_fast": 21,          # fiyat 21 EMA üstünde
    "ema_slow": 50,          # fiyat 50 EMA üstünde
    "regime_ema": 50,        # SPY ve QQQ 50 günlük EMA üstünde
    "prelim": 60,            # günlük veri çekilecek aday sayısı
    "top": 20,               # nihai liste
    "tp1_part": 0.40,        # TP1'de satılacak oran
}
AI_STATE_PTS = {"breakout": 20.0, "retest": 12.0, "forming": 5.0}
AI_C15_PTS = {"confirmed": 20.0, "pending": 8.0, "no data": 6.0, "failed": 0.0}


def ai_cfg(over=None):
    c = dict(AI_FILTER)
    for k, v in (over or {}).items():
        if k in c:
            try:
                c[k] = type(AI_FILTER[k])(v)
            except (TypeError, ValueError):
                pass
    return c


def ai_regime(idx, n=50):
    """SPY / QQQ 50 günlük EMA'nın üstünde mi? Filtrenin bölge kapısı."""
    out, ok = {}, True
    for k, df in (idx or {}).items():
        if df is None or len(df) < n + 5:
            out[k] = None
            ok = False
            continue
        px = float(df["Close"].iloc[-1])
        e = _last(ema(df["Close"], n))
        good = bool(_ok(e) and px > e)
        out[k] = {"price": px, "ema": float(e) if _ok(e) else None, "ok": good,
                  "pct": ((px / e - 1) * 100) if (_ok(e) and e) else None}
        ok = ok and good
    out["ok"] = bool(ok and idx)
    # v5.11: short tarafı için ayna kapı — iki endeks de 50 günlük EMA'nın ALTINDA
    vals = [v for k_, v in out.items() if k_ not in ("ok", "dn")]
    out["dn"] = bool(idx and vals and all(v is not None and v["ema"] is not None and v["price"] < v["ema"]
                                           for v in vals))
    return out


def ai_prefilter(snap, cfg=None, side="long"):
    """Anlık görüntüde ucuz filtreler; hacme göre azalan sırada döndürür.
    v5.11: side='short' → günlük değişim NEGATİF (ayna); fiyat ve piyasa değeri aynı."""
    c = ai_cfg(cfg)
    steps = {"evren": 0, "price": 0, "degisim": 0, "piyasa_degeri": 0, "capless": True}
    if snap is None or len(snap) == 0:
        return snap, steps
    capless = bool((getattr(snap, "attrs", None) or {}).get("capless"))
    d = snap.copy()
    steps["evren"] = len(d)
    d = d[d["last"].astype(float) >= c["min_price"]]
    steps["price"] = len(d)
    if side == "short":
        d = d[d["change_pct"].astype(float) < -c["min_change"]]
    else:
        d = d[d["change_pct"].astype(float) > c["min_change"]]
    steps["degisim"] = len(d)
    if not capless:
        cap = pd.to_numeric(d["market_cap"], errors="coerce")
        d = d[cap >= c["min_cap"]]
    steps["piyasa_degeri"] = len(d)
    steps["capless"] = capless
    d = d.sort_values("volume", ascending=False, na_position="last").reset_index(drop=True)
    return d, steps


ST_UNIVERSE_N = 150      # v5.3: hazır stratejilerde günlük verisi çekilen en likit hisse sayısı


def strat_universe(snap, n=ST_UNIVERSE_N):
    """v5.3 — hazır stratejilerin (2–5) tarama evreni: FİLTRE YOK — fiyat, günlük değişim, piyasa değeri ve rejim
    kapısı yalnızca 1. stratejide (AI / formasyon kırılımı). Burada tek sınır veri çekme kapasitesi: günlük işlem
    tutarına (fiyat × adet) göre en likit N hisse; strateji kendi kurulumunu bunların hepsinde arar."""
    steps = {"evren": 0, "liquid": 0, "capless": bool((getattr(snap, "attrs", None) or {}).get("capless"))}
    if snap is None or len(snap) == 0:
        return snap, steps
    d = snap.copy()
    steps["evren"] = len(d)
    px = pd.to_numeric(d["last"], errors="coerce")
    vol = pd.to_numeric(d["volume"], errors="coerce")
    d = d[(px > 0) & (vol > 0)].copy()
    d["dollar_vol"] = pd.to_numeric(d["last"], errors="coerce") * pd.to_numeric(d["volume"], errors="coerce")
    d = d.sort_values("dollar_vol", ascending=False, na_position="last").head(int(n)).reset_index(drop=True)
    steps["liquid"] = len(d)
    return d, steps


def ai_evaluate(ticker, df, df15=None, zones=None, cfg=None, meta=None, side=None):
    """Tek sembol: EMA kapısı, formasyon, 15dk teyidi ve işlem planı.
    v5.11: formasyonlar YALNIZCA st_patterns (kullanıcının Short Term formasyonları) · side 'long' (boğa formasyonu,
    fiyat EMA21 / EMA50 üstünde) ya da 'short' (ayı formasyonu, fiyat ikisinin de altında) — verilmezse EMA'lardan.
    Mumlar (Hammer, Engulfing, Morning Star …) işlem yönündeyse skora bonus; yoksa ceza yok."""
    c = ai_cfg(cfg)
    if df is None or len(df) < 60:
        return None
    close = df["Close"]
    px = float(close.iloc[-1])
    ef, es = _last(ema(close, c["ema_fast"])), _last(ema(close, c["ema_slow"]))
    if not (_ok(ef) and _ok(es)):
        return None
    above, below = bool(px > ef and px > es), bool(px < ef and px < es)
    side = side if side in ("long", "short") else ("short" if below else "long")
    ema_ok = above if side == "long" else below
    want = "bull" if side == "long" else "bear"
    zones = ranked_sr_zones(df) if zones is None else zones
    pats = st_patterns(df)
    mine = [dict(p, side=side) for p in pats if p["kind"] == want]
    against = [p for p in pats if p["kind"] != want]
    best = mine[0] if mine else None
    plan = swing_plan(df, zones, level=(best or {}).get("level"), kind=want, tp1_part=c["tp1_part"])
    if plan and side == "short":
        plan["side"] = "short"
        plan["rule"] = plan["rule"].replace("Sell %d%%" % round(plan["part1"] * 100),
                                            "Cover %d%%" % round(plan["part1"] * 100)).replace("moves up", "moves down")
    c15 = confirm_15m(df15, best["level"], best["kind"]) if (df15 is not None and best) else None
    try:
        cands = candle_patterns(df, 3)
    except Exception:
        cands = []
    pro = candles_for(cands, want)
    score = 0.0
    if best:
        score += 40.0 * float(best["conf"])
        score += AI_STATE_PTS.get(best["state"], 0.0)
        if best["vol_x"] and best["vol_x"] >= 1.5:
            score += 5.0
        if pro:                                   # v5.11: mum işlem yönünde → avantaj
            score += CANDLE_PTS
    if any(p["state"] in ("breakout", "retest") for p in against):
        score -= 6.0                              # karşı yönde kırılmış formasyon
    if c15:
        score += AI_C15_PTS.get(c15["state"], 0.0)
    if plan:
        score += 12.0 * min(1.0, plan["rr1"] / 3.0)
    if ema_ok:
        score += 8.0
    m = meta or {}
    return {"ticker": ticker, "name": m.get("name") or ticker, "price": px,
            "chg": _day_chg(df, m), "volume": float(m.get("volume") or 0.0),
            "market_cap": m.get("market_cap"), "sector": m.get("sector") or "",
            "ema_ok": ema_ok, "ema_fast": float(ef), "ema_slow": float(es), "side": side,
            "patterns": pats, "best": best, "plan": plan, "c15": c15, "against": against[:2],
            "candles": cands, "candle_pro": pro,
            "zones": (zones or [])[:6], "score": round(min(100.0, max(0.0, score)), 1)}


def _day_chg(df, m):
    """v5.0: günün yüzdesi fiyatla AYNI kaynaktan (günlük kapanış / önceki kapanış) — tarayıcıdaki eski
    yüzdeyle fiyatın karışmasını önler; veri yoksa taramadaki değere düşer."""
    try:
        c = df["Close"].astype(float)
        if len(c) >= 2 and float(c.iloc[-2]):
            return (float(c.iloc[-1]) / float(c.iloc[-2]) - 1) * 100
    except Exception:
        pass
    return float((m or {}).get("change_pct") or 0.0)


def ai_fresh_breakout(r, max_bars=1):
    """Bildirime düşecek kadar taze ve teyitli bir kırılım mı?"""
    b, c15 = r.get("best"), r.get("c15")
    want = "bear" if r.get("side") == "short" else "bull"      # v5.11: kısa tarafta aşağı kırılım da bildirilir
    if not b or b["state"] != "breakout" or b["kind"] != want:
        return False
    if int(b.get("bars_since") or 0) > max_bars:
        return False
    return bool(r.get("ema_ok")) and bool(c15 and c15.get("state") in ("confirmed", "pending"))


def ai_apply_15m(r, c15):
    """15 dakikalık teyit sonucunu sonuca ve skora işler."""
    if not r:
        return r
    r["c15"] = c15
    if c15:
        bonus = AI_C15_PTS.get(c15.get("state"), 0.0)
        b_ = r.get("best") or {}
        if b_ and candles_for(c15.get("candles"), b_.get("kind")):     # v5.11: 15 dk grafikte de teyit mumu
            bonus += CANDLE_PTS_15
        r["score"] = round(min(100.0, r["score"] + bonus), 1)
    return r


def ai_summary(r):
    """Sonucu tek cümlede özetler (kural tabanlı)."""
    if not r:
        return ""
    b, p, c = r.get("best"), r.get("plan"), r.get("c15")
    bits = []
    if b:
        durum = {"breakout": "breakout happened", "retest": "retesting the level",
                 "forming": "still forming"}.get(b["state"], b["state"])
        bits.append("%s — %s (%s)" % (b["name"], durum, b["note"]))
    else:
        bits.append("None of the Short Term patterns (flag, pennant, symmetrical / descending triangle, range, "
                    "resistance breakout, head and shoulders) — it only passed the trend and volume conditions")
    if c:
        bits.append("15-minute confirmation: %s — %s" % (c["state"], c["note"]))
    pro = r.get("candle_pro") or []
    if b and pro:
        bits.append("Candle bonus: %s" % ", ".join(candle_text(x) for x in pro[:2]))
    if p:
        bits.append("%s %s · stop %s (%s, %s%s%%) · TP1 %s (%s, R/R 1:%s)"
                    % ("Short entry" if r.get("side") == "short" else "Entry", fmt_num(p["entry"], 2),
                       fmt_num(p["stop"], 2), p["stop_src"], "+" if r.get("side") == "short" else "−",
                       fmt_num(p["risk_pct"], 1), fmt_num(p["tp1"], 2), p["tp1_src"], fmt_num(p["rr1"], 2)))
        bits.append(p["rule"])
    return " ".join(bits)


# ======================================================================
# v3.3 — DEĞER ANALİZİ
#   Finansal tablolardan seri çıkarma, oranlar, kalite skorları,
#   adil değer patikası, DCF / ters DCF, döngüsellik ve değer notu.
# ======================================================================
NAN = float("nan")
INC_ROWS = {
    "revenue": ("Total Revenue", "Operating Revenue", "Revenue"),
    "gross": ("Gross Profit",),
    "op_income": ("Operating Income", "EBIT"),
    "net_income": ("Net Income Common Stockholders", "Net Income"),
    "ebitda": ("Normalized EBITDA", "EBITDA"),
    "interest": ("Interest Expense",),
    "pretax": ("Pretax Income",),
    "shares": ("Diluted Average Shares", "Basic Average Shares"),
    "eps": ("Diluted EPS", "Basic EPS"),
    "rnd": ("Research And Development", "Research Development"),
    "da_inc": ("Reconciled Depreciation", "Depreciation And Amortization In Income Statement",
               "Depreciation Amortization Depletion Income Statement"),
    "tax_rate": ("Tax Rate For Calcs",),
}
BAL_ROWS = {
    "assets": ("Total Assets",),
    "cur_assets": ("Current Assets", "Total Current Assets"),
    "cur_liab": ("Current Liabilities", "Total Current Liabilities"),
    "liab": ("Total Liabilities Net Minority Interest", "Total Liabilities"),
    "equity": ("Stockholders Equity", "Total Stockholder Equity"),
    "cash": ("Cash Cash Equivalents And Short Term Investments", "Cash And Cash Equivalents"),
    "debt": ("Total Debt", "Long Term Debt"),
    "retained": ("Retained Earnings",),
    "working_cap": ("Working Capital",),
    "deferred_rev": ("Current Deferred Revenue", "Deferred Revenue Current", "Deferred Revenue"),
    "deferred_rev_nc": ("Non Current Deferred Revenue", "Non Current Deferred Liabilities"),
    "shares_out": ("Ordinary Shares Number", "Share Issued"),
}
CF_ROWS = {
    "ocf": ("Operating Cash Flow", "Total Cash From Operating Activities"),
    "capex": ("Capital Expenditure",),
    "fcf_rep": ("Free Cash Flow",),
    "buyback": ("Repurchase Of Capital Stock",),
    "dividends_paid": ("Cash Dividends Paid", "Common Stock Dividend Paid"),
    "da_cf": ("Depreciation And Amortization", "Depreciation Amortization Depletion"),
    "sbc": ("Stock Based Compensation",),
}


def _row(df, *names):
    if df is None or getattr(df, "empty", True):
        return None
    idx = {str(i).strip().lower(): i for i in df.index}
    for n in names:
        k = n.strip().lower()
        if k in idx:
            return df.loc[idx[k]]
    for n in names:                      # tam eşleşme yoksa içerik araması
        k = n.strip().lower()
        for low, orig in idx.items():
            if k in low:
                return df.loc[orig]
    return None


def _vals(s, n):
    out = []
    if s is not None:
        for v in list(s)[-n:]:
            try:
                f = float(v)
            except (TypeError, ValueError):
                f = NAN
            out.append(f)
    while len(out) < n:
        out.insert(0, NAN)
    return out


def _d(a, b):
    """Güvenli bölme."""
    try:
        a, b = float(a), float(b)
    except (TypeError, ValueError):
        return NAN
    if b == 0 or b != b or a != a:
        return NAN
    return a / b


def financials(stmts, years=5):
    """Tablolardan yıl yıl hizalanmış seriler. Döner: dict ya da None."""
    if not stmts:
        return None
    inc = stmts.get("income")
    if inc is None or getattr(inc, "empty", True):
        return None
    cols = list(inc.columns)[-years:]
    n = len(cols)
    if n < 2:
        return None
    f = {"n": n, "years": [int(pd.Timestamp(c).year) for c in cols], "dates": [pd.Timestamp(c) for c in cols]}
    for k, names in INC_ROWS.items():
        f[k] = _vals(_row(inc, *names), n)
    for k, names in BAL_ROWS.items():
        f[k] = _vals(_row(stmts.get("balance"), *names), n)
    for k, names in CF_ROWS.items():
        f[k] = _vals(_row(stmts.get("cashflow"), *names), n)
    # türetilenler
    f["fcf"] = [r if r == r else (o + c if (o == o and c == c) else NAN)
                for r, o, c in zip(f["fcf_rep"], f["ocf"], f["capex"])]
    f["net_debt"] = [(dd - cc) if (dd == dd and cc == cc) else NAN
                     for dd, cc in zip(f["debt"], f["cash"])]
    f["gross_m"] = [_d(g, r) * 100 for g, r in zip(f["gross"], f["revenue"])]
    f["op_m"] = [_d(o, r) * 100 for o, r in zip(f["op_income"], f["revenue"])]
    f["net_m"] = [_d(x, r) * 100 for x, r in zip(f["net_income"], f["revenue"])]
    f["fcf_m"] = [_d(x, r) * 100 for x, r in zip(f["fcf"], f["revenue"])]
    f["roe"] = [_d(x, e) * 100 for x, e in zip(f["net_income"], f["equity"])]
    f["roa"] = [_d(x, a) * 100 for x, a in zip(f["net_income"], f["assets"])]
    if not any(v == v for v in f["eps"]):       # EPS yoksa net kâr / hisse adedi
        f["eps"] = [_d(x, s) for x, s in zip(f["net_income"], f["shares"])]
    # amortisman: önce nakit akışı tablosu, yoksa gelir tablosu, o da yoksa FAVÖK − FVÖK
    f["da"] = [a if a == a else (b if b == b else ((e - o) if (e == e and o == o and e > o) else NAN))
               for a, b, e, o in zip(f["da_cf"], f["da_inc"], f["ebitda"], f["op_income"])]
    f["shares"] = [s_ if s_ == s_ else so for s_, so in zip(f["shares"], f["shares_out"])]
    return f


_SEC_ANNUAL_MAP = {"revenue": "revenue", "gross": "gross", "op_income": "op_income", "net_income": "net_income",
                   "eps": "eps", "ocf": "ocf", "capex": "capex", "da": "da", "dil_shares": "shares"}
_SEC_BS_MAP = {"assets": "assets", "equity": "equity", "cash": "cash", "debt": "debt"}


def extend_annual(f, sec, max_years=10):
    """v5.62 (Besitzer: mehr vergangene Jahre, leere Stellen füllen) — NUR für die Anzeige (Fundamentals-Charts,
    Quartalsjahre): eine Kopie von `f` mit älteren Geschäftsjahren aus SEC (10-K / 20-F) davor und Lücken der
    Yahoo-Jahre aus SEC gefüllt. Bewertung / Kennzahlen rechnen weiter mit dem unveränderten `f`.
    Capex wie bei Yahoo negativ; abgeleitete Reihen (FCF, Margen, ROE …) werden für ergänzte Stellen neu gerechnet."""
    sec = sec or {}
    ser = sec.get("series") or {}
    bs = sec.get("bs") or {}
    ann = {}                                          # Jahresende → {feld: wert}
    for m, fk in _SEC_ANNUAL_MAP.items():
        for k, v in (ser.get(m) or {}).items():
            try:
                a_, b_ = _ts(k[0]), _ts(k[1])
            except Exception:
                continue
            if not (340 <= (b_ - a_).days <= 380) or not _ok(v):
                continue
            ann.setdefault(b_, {})[fk] = -abs(float(v)) if fk == "capex" else float(v)
    if not ann and not f:
        return f
    base = dict(f) if f else {"n": 0, "years": [], "dates": []}
    dates = list(base.get("dates") or [])
    n0 = len(dates)

    def near(d_):
        return next((e for e in ann if abs((e - d_).days) <= 20), None)
    new_ends = sorted(e for e in ann if not any(abs((e - d_).days) <= 20 for d_ in dates)
                      and (not dates or e < min(dates)))
    if dates and max_years:
        new_ends = [e for e in new_ends if (max(dates) - e).days <= 366 * max_years]
    if max_years:
        keep = max(0, max_years - n0)
        new_ends = new_ends[len(new_ends) - keep:] if keep else []
    k_new = len(new_ends)
    out = {"n": n0 + k_new, "years": [int(e.year) for e in new_ends] + list(base.get("years") or []),
           "dates": list(new_ends) + dates}
    for k, v in base.items():
        if k in ("n", "years", "dates"):
            continue
        if isinstance(v, list) and len(v) == n0:
            out[k] = [NAN] * k_new + list(v)
        else:
            out[k] = v
    for fk in list(_SEC_ANNUAL_MAP.values()) + list(_SEC_BS_MAP.values()):
        out.setdefault(fk, [NAN] * out["n"])
    filled = set()
    for i, d_ in enumerate(out["dates"]):
        e = near(d_)
        if e is not None:
            for fk, v in ann[e].items():
                cur = out[fk][i]
                if not (_ok(cur)):
                    out[fk][i] = v
                    filled.add(i)
        for m, fk in _SEC_BS_MAP.items():
            if _ok(out[fk][i]):
                continue
            v = next((x for e_, x in (bs.get(m) or {}).items() if abs((_ts(e_) - d_).days) <= 20), None)
            if _ok(v):
                out[fk][i] = float(v)
                filled.add(i)
    for i in sorted(filled):                         # abgeleitete Reihen nur dort, wo sie fehlen
        def put(key, val):
            lst = out.setdefault(key, [NAN] * out["n"])
            if not _ok(lst[i]) and _ok(val):
                lst[i] = val
        r_, ni = out["revenue"][i], out["net_income"][i]
        o_, c_ = out["ocf"][i], out["capex"][i]
        fcf = (o_ + c_) if (_ok(o_) and _ok(c_)) else NAN
        put("fcf", fcf)
        dd, cc = out["debt"][i], out["cash"][i]
        put("net_debt", (dd - cc) if (_ok(dd) and _ok(cc)) else NAN)
        put("gross_m", _d(out["gross"][i], r_) * 100)
        put("op_m", _d(out["op_income"][i], r_) * 100)
        put("net_m", _d(ni, r_) * 100)
        put("fcf_m", _d(out["fcf"][i], r_) * 100)
        put("roe", _d(ni, out["equity"][i]) * 100)
        put("roa", _d(ni, out["assets"][i]) * 100)
    out["sec_years"] = k_new
    return out if out["n"] else f


def cagr(series, years=None):
    """Bileşik yıllık büyüme (%); negatiften pozitife geçişlerde anlamsız olacağı için NaN."""
    v = [x for x in (series or []) if x == x]
    if len(v) < 2:
        return NAN
    a, b = v[0], v[-1]
    k = (years if years is not None else len(v) - 1)
    if k <= 0 or a is None or a <= 0 or b <= 0:
        return NAN
    return ((b / a) ** (1.0 / k) - 1) * 100


def yoy(series):
    out = [NAN]
    for i in range(1, len(series or [])):
        a, b = series[i - 1], series[i]
        out.append(((b / a - 1) * 100) if (a == a and b == b and a > 0) else NAN)
    return out


def sh_returns(f, basis):
    """v5.52 — Shareholder Returns je Geschäftsjahr: Yahoo-Jahre, Lücken aus SEC (Jahreswerte), neuere Jahre und
    die letzten 12 Monate aus SEC. Rückgabe (labels, buybacks, dividends) in USD (positiv) — None = kein Wert."""
    f = f or {}
    an_ = (basis or {}).get("annual") or {}
    its = (basis or {}).get("items") or {}
    sb_, sd_ = an_.get("buyback") or {}, an_.get("divpaid") or {}

    def near(m, ts):
        for e_, v in m.items():
            try:
                if abs((pd.Timestamp(e_) - ts).days) <= 25:
                    return abs(float(v))
            except (TypeError, ValueError):
                continue
        return None

    def ok(x):
        return x is not None and x == x
    cols = []                                   # (Zeitpunkt, Label, buyback, dividend)
    for i, ts in enumerate(f.get("dates") or []):
        bb, dv = f["buyback"][i], f["dividends_paid"][i]
        bb = abs(bb) if ok(bb) else near(sb_, ts)
        dv = abs(dv) if ok(dv) else near(sd_, ts)
        cols.append((ts, str(ts.year), bb, dv))
    last = cols[-1][0] if cols else None
    for e_ in sorted(set(list(sb_) + list(sd_))):               # SEC-Geschäftsjahre nach dem letzten Yahoo-Jahr
        ts = pd.Timestamp(e_)
        if last is not None and (ts - last).days > 25:
            cols.append((ts, str(ts.year), near(sb_, ts), near(sd_, ts)))
            last = ts
    tb, td = its.get("bb_ttm"), its.get("div_ttm")
    m_ = re.search(r"(\d{4}-\d{2}-\d{2})", str((tb or td or {}).get("as_of") or ""))
    if m_ and "last 12" in str((tb or td or {}).get("as_of") or ""):
        ts = pd.Timestamp(m_.group(1))
        if last is None or (ts - last).days > 60:
            cols.append((ts, f"{ts.year} TTM", abs(tb["val"]) if tb else None, abs(td["val"]) if td else None))
    cols = [c for c in cols if ok(c[2]) or ok(c[3])][-6:]
    return ([c[1] for c in cols], [c[2] if ok(c[2]) else None for c in cols],
            [c[3] if ok(c[3]) else None for c in cols])


def fin_ratios(f, detail=None):
    """Son yılın oranları + tarihsel eğilim."""
    if not f:
        return {}
    d = detail or {}
    i = f["n"] - 1
    rev, ni = f["revenue"][i], f["net_income"][i]
    ebit, ebitda = f["op_income"][i], f["ebitda"][i]
    mcap = d.get("market_cap", NAN)
    nd = f["net_debt"][i]
    ev = (mcap + nd) if (mcap == mcap and nd == nd) else NAN
    return {
        "revenue": rev, "net_income": ni, "ebitda": ebitda, "fcf": f["fcf"][i],
        "gross_m": f["gross_m"][i], "op_m": f["op_m"][i], "net_m": f["net_m"][i], "fcf_m": f["fcf_m"][i],
        "roe": f["roe"][i], "roa": f["roa"][i],
        "debt_equity": _d(f["debt"][i], f["equity"][i]),
        "net_debt_ebitda": _d(nd, ebitda),
        "current_ratio": _d(f["cur_assets"][i], f["cur_liab"][i]),
        "interest_cover": _d(ebit, abs(f["interest"][i])) if f["interest"][i] == f["interest"][i] else NAN,
        "ev": ev, "ev_ebitda": _d(ev, ebitda), "ev_sales": _d(ev, rev),
        "fcf_yield": _d(f["fcf"][i], mcap) * 100,
        "accrual": (_d(f["fcf"][i], ni) if ni == ni and ni > 0 else NAN),
        "rev_cagr": cagr(f["revenue"]), "eps_cagr": cagr(f["eps"]), "fcf_cagr": cagr(f["fcf"]),
        "rev_yoy": yoy(f["revenue"]), "eps_yoy": yoy(f["eps"]),
        "share_chg": _share_chg(f["shares"]), "share_chg_1y": _share_chg(f["shares"], last_only=True),
        "share_chg_yrs": _share_chg(f["shares"], per_year=True),
        "buyback": f["buyback"][i], "dividends": f["dividends_paid"][i],
    }


def _share_chg(sh, last_only=False, per_year=False):
    """v5.28 — hisse adedi değişimi (%), İLK GEÇERLİ değerden (Yahoo'nun en eski yılı çoğu zaman boş → eskiden '–%').
    last_only: son yıl ↔ bir önceki geçerli yıl · per_year: yıllık bileşik."""
    v = [(k, x) for k, x in enumerate(sh or []) if x == x and x and x > 0]
    if len(v) < 2:
        return NAN
    (k0, a), (k1, b) = (v[-2], v[-1]) if last_only else (v[0], v[-1])
    if per_year:
        return ((b / a) ** (1.0 / max(1, k1 - k0)) - 1) * 100
    return (b / a - 1) * 100


def _money(v):
    """Kısa para metni: $60.5B · $812M · $45K."""
    if v != v or v is None:
        return "n/a"
    a, sg = abs(v), "-" if v < 0 else ""
    for d, u in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if a >= d:
            return "%s$%s%s" % (sg, fmt_num(a / d, 1), u)
    return "%s$%s" % (sg, fmt_num(a, 0))


def _arrow(a, b, dec=2, mul=1.0, suf=""):
    """'önceki → şimdi' metni (eksik taraf 'n/a')."""
    f_ = lambda x: (fmt_num(x * mul, dec) + suf) if x == x else "n/a"   # noqa: E731
    return "%s → %s" % (f_(a), f_(b))


# ---------------------------------------------------------------- kalite skorları
def piotroski(f):
    """Piotroski F-skoru (0–9): kârlılık, kaldıraç/likidite ve verimlilik kontrolleri."""
    if not f or f["n"] < 2:
        return None
    i, j = f["n"] - 1, f["n"] - 2
    roa_now, roa_prev = _d(f["net_income"][i], f["assets"][i]), _d(f["net_income"][j], f["assets"][j])
    lev_now, lev_prev = _d(f["debt"][i], f["assets"][i]), _d(f["debt"][j], f["assets"][j])
    cur_now, cur_prev = _d(f["cur_assets"][i], f["cur_liab"][i]), _d(f["cur_assets"][j], f["cur_liab"][j])
    turn_now, turn_prev = _d(f["revenue"][i], f["assets"][i]), _d(f["revenue"][j], f["assets"][j])
    ocf, ni = f["ocf"][i], f["net_income"][i]
    gm_now, gm_prev = f["gross_m"][i], f["gross_m"][j]
    # v5.28: her satırın sağında somut değer (önceki yıl → son yıl)
    checks = [
        ("Net income positive", roa_now == roa_now and roa_now > 0,
         "Net income %s · ROA %s%%" % (_money(ni), fmt_num(roa_now * 100, 1)) if ni == ni else "no data"),
        ("Operating cash flow positive", ocf == ocf and ocf > 0, "Operating cash flow %s" % _money(ocf)),
        ("Return on assets rising", roa_now == roa_now and roa_prev == roa_prev and roa_now > roa_prev,
         "ROA " + _arrow(roa_prev, roa_now, 1, 100.0, "%")),
        ("Cash flow above earnings", (ocf == ocf and ni == ni and ocf > ni),
         ("Cash flow / net income %s×" % fmt_num(ocf / ni, 2)) if (ocf == ocf and ni == ni and ni > 0)
         else "OCF %s vs NI %s" % (_money(ocf), _money(ni))),
        ("Debt/assets falling", lev_now == lev_now and lev_prev == lev_prev and lev_now <= lev_prev,
         "Debt/assets " + _arrow(lev_prev, lev_now, 2)),
        ("Current ratio rising", cur_now == cur_now and cur_prev == cur_prev and cur_now > cur_prev,
         "Current ratio " + _arrow(cur_prev, cur_now, 2)),
        ("Share count not rising", (f["shares"][i] == f["shares"][i] and f["shares"][j] == f["shares"][j]
                                  and f["shares"][i] <= f["shares"][j] * 1.002),
         ("%s%% annual" % fmt_num(_d(f["shares"][i], f["shares"][j]) * 100 - 100, 1))
         if (f["shares"][i] == f["shares"][i] and f["shares"][j] == f["shares"][j]) else "no data"),
        ("Gross margin rising", (gm_now == gm_now and gm_prev == gm_prev and gm_now > gm_prev),
         "Gross margin " + _arrow(gm_prev, gm_now, 1, 1.0, "%")),
        ("Asset turnover rising", turn_now == turn_now and turn_prev == turn_prev and turn_now > turn_prev,
         "Asset turnover " + _arrow(turn_prev, turn_now, 2)),
    ]
    score = sum(1 for _, ok, _ in checks if ok)
    label = "Strong" if score >= 7 else "Moderate" if score >= 4 else "Weak"
    return {"score": score, "max": 9, "label": label,
            "checks": [{"t": t, "ok": bool(ok), "note": nt} for t, ok, nt in checks]}


def altman_z(f, market_cap):
    """Altman Z-skoru — iflas riski. >2,99 güvenli · 1,81–2,99 gri · <1,81 riskli."""
    if not f or f["n"] < 1:
        return None
    i = f["n"] - 1
    A = f["assets"][i]
    if A != A or A <= 0:
        return None
    wc = f["working_cap"][i]
    if wc != wc:
        ca, cl = f["cur_assets"][i], f["cur_liab"][i]
        wc = (ca - cl) if (ca == ca and cl == cl) else NAN
    x1, x2 = _d(wc, A), _d(f["retained"][i], A)
    x3 = _d(f["op_income"][i], A)
    x4 = _d(market_cap, f["liab"][i])
    x5 = _d(f["revenue"][i], A)
    parts = [x1, x2, x3, x4, x5]
    if sum(1 for p in parts if p == p) < 4:
        return None
    z = (1.2 * (x1 if x1 == x1 else 0) + 1.4 * (x2 if x2 == x2 else 0) + 3.3 * (x3 if x3 == x3 else 0)
         + 0.6 * (x4 if x4 == x4 else 0) + 1.0 * (x5 if x5 == x5 else 0))
    zone = "Safe" if z >= 2.99 else "Grey zone" if z >= 1.81 else "Risky"
    return {"z": round(float(z), 2), "zone": zone,
            "parts": {"Working capital/Assets": x1, "Retained earnings/Assets": x2,
                      "EBIT/Assets": x3, "Market cap/Debt": x4, "Sales/Assets": x5}}


def consistency(f):
    """Bilanço sürekliliği: yıl yıl aynı yönde mi gidiyor?"""
    if not f or f["n"] < 3:
        return None
    def _up(key, tol=0.0):
        v = [x for x in f[key] if x == x]
        if len(v) < 3:
            return None
        return sum(1 for a, b in zip(v, v[1:]) if b >= a * (1 - tol)), len(v) - 1
    rows = []
    for key, name, tol in (("revenue", "Revenue grew every year", 0.0), ("net_income", "Net income grew every year", 0.0),
                           ("fcf", "Free cash flow grew every year", 0.0),
                           ("gross_m", "Gross margin held", 0.05), ("equity", "Equity grew", 0.0)):
        r = _up(key, tol)
        if r:
            rows.append({"t": name, "hit": r[0], "of": r[1], "ok": r[0] == r[1]})
    pos_fcf = sum(1 for x in f["fcf"] if x == x and x > 0)
    n_fcf = sum(1 for x in f["fcf"] if x == x)
    if n_fcf:
        rows.append({"t": "Free cash flow always positive", "hit": pos_fcf, "of": n_fcf,
                     "ok": pos_fcf == n_fcf})
    pos_ni = sum(1 for x in f["net_income"] if x == x and x > 0)
    n_ni = sum(1 for x in f["net_income"] if x == x)
    if n_ni:
        rows.append({"t": "Net income always positive", "hit": pos_ni, "of": n_ni, "ok": pos_ni == n_ni})
    hit = sum(r["hit"] for r in rows)
    of = sum(r["of"] for r in rows)
    pct = _d(hit, of) * 100
    return {"rows": rows, "hit": hit, "of": of, "pct": pct,
            "label": "Very stable" if pct >= 85 else "Stable" if pct >= 65
            else "Choppy" if pct >= 45 else "Irregular"}


# ---------------------------------------------------------------- değerleme
def hist_eps_drop(eps):
    """Geçmiş yıllık EPS'te en sert zirve → sonraki dip düşüşü (%). Döngü derinliği için."""
    xs = [float(v) for v in (eps or []) if _ok(v)]
    best = None
    for i, a in enumerate(xs):
        if a <= 0:
            continue
        lo = min(xs[i + 1:], default=a)
        d = (1 - lo / a) * 100
        if best is None or d > best:
            best = d
    return best


SCEN_KEYS = ("bear", "base", "bull")


def value_path(price, eps_last, est=None, g_lt=8.0, years=5, cyclical=False, peak_idx=None,
               drop=45.0, down_years=2, target_mult=None, rerate_years=3, fy0=None, fy0_left=0.5,
               window=None, g_near=None, fy0_end=None):
    """Mali yıl bazında değer patikası (v3.8): Değer_FY = EPS_FY × çarpan_FY — kâr ve çarpan aynı yıla ait.

    * EPS yıl yıl, YoY büyümeyle kurulur: önce analist tahminleri (taban = ortalama, kötümser = en düşük,
      iyimser = en yüksek), sonra her yıl `g_lt` (YoY). Çok yıllık ortalama / pencere yok (`window` yok sayılır).
    * Döngüsel modda kâr TAM OLARAK seçilen mali yılda (`peak_idx`) zirve yapar: zirveye kadar azalmaz,
      zirveden sonra `down_years` yılda `drop` % geriler ve ufuk içinde zirvenin altında kalır. Zirveden
      sonraki yıllarda analist tahmini varsa da düşüş modeli geçerlidir (işaretlenir).
    * Çarpan bugünkü fiyata, içinde bulunulan mali yılın (FY0) EPS'ine kalibre edilir: FY0 değeri = bugünkü
      fiyat. `target_mult` verilirse çarpan `rerate_years` içinde o değere kayar (döngüselde zirveden sonra).
    * Döngüselde her senaryonun en yüksek değeri seçilen zirve yılındadır; çarpan değişimi bunu bozarsa o
      yılın değeri zirvenin hemen altına çekilir ve `capped` ile bildirilir.
    """
    if not _ok(eps_last):
        return None
    est = [e for e in (est or []) if _ok(e.get("avg"))]
    years = int(years)
    H = years + 1                                  # FY0 … FY0+years
    g_lt = float(g_lt if _ok(g_lt) else 8.0)
    if not _ok(g_near):
        g_near = g_lt
    this_year = int(pd.Timestamp.now().year)
    fy0 = int(fy0 or this_year)
    try:
        end0 = pd.Timestamp(fy0_end) if fy0_end else pd.Timestamp(year=fy0, month=12, day=31)
    except Exception:
        end0 = pd.Timestamp(year=fy0, month=12, day=31)
    ends = [end0 + pd.DateOffset(years=k) for k in range(H)]
    if peak_idx is None:
        peak_idx = int(np.argmax([e["avg"] for e in est])) if est else 0
    peak_idx = int(min(H - 1, max(0, peak_idx)))
    drop = float(min(95.0, max(0.0, drop if _ok(drop) else 45.0)))
    down_years = int(max(1, down_years))
    sp = {"bear": {"est": "low", "g": g_lt * 0.5 - 1.0, "drop": min(95.0, drop * 1.35), "m": 0.85},
          "base": {"est": "avg", "g": g_lt, "drop": drop, "m": 1.0},
          "bull": {"est": "high", "g": g_lt * 1.5 + 1.0, "drop": drop * 0.6, "m": 1.15}}
    eps, srcs = {}, {}
    for key, p in sp.items():
        gl = p["g"] / 100.0
        e, src = [], []
        for i in range(H):
            post = cyclical and i > peak_idx
            if i < len(est) and not post:
                v = float(est[i].get(p["est"], est[i]["avg"]))
                if not _ok(v):
                    v = float(est[i]["avg"])
                sc = "analyst"
            elif i == 0:
                v = float(eps_last) * (1 + g_near / 100.0)
                sc = "model"
            elif post:
                pk = e[peak_idx]
                if i <= peak_idx + down_years:
                    v = pk * (1 - p["drop"] / 100.0 * (i - peak_idx) / down_years)
                else:
                    # dipten toparlanma: YoY büyüme (yılda en fazla %25), ufuk içinde zirvenin altında
                    v = e[-1] * (1 + min(0.25, max(gl, 0.0)))
                v = min(v, pk * 0.97) if pk > 0 else v
                sc = "post-peak" if i < len(est) else "model"
            else:
                prev = e[-1]
                if cyclical and i <= peak_idx:
                    # analist tahmini bitti ama zirve daha ileride: son YoY büyümenin yarısıyla devam
                    last_g = (e[-1] / e[-2] - 1) if (len(e) > 1 and e[-2] > 0) else gl
                    v = prev * (1 + min(0.40, max(gl, last_g * 0.5)))
                else:
                    v = prev * (1 + gl)
                sc = "model"
            if cyclical and 0 < i <= peak_idx and e and e[-1] > 0 and v < e[-1] * 1.01:
                v = e[-1] * 1.01                     # zirve seçilen yılda olsun: öncesi azalmaz
                sc = "held"
            e.append(float(v))
            src.append(sc)
        eps[key], srcs[key] = e, src

    e0 = eps["base"][0]
    if max(eps["base"]) <= 0:
        return None
    if _ok(price) and price > 0 and e0 > 0:
        m_cal = float(price) / e0
    else:
        m_cal = float(target_mult) if _ok(target_mult) and target_mult > 0 else 15.0
    m_cal = float(min(80.0, max(1.0, m_cal)))
    m_tgt = float(target_mult) if (_ok(target_mult) and target_mult > 0) else m_cal
    start = peak_idx if cyclical else 0

    def mult(k, key):
        t = min(1.0, max(0.0, (k - start) / float(max(1, rerate_years))))
        ts = min(1.0, k / float(max(1, rerate_years)))
        m = m_cal + (m_tgt - m_cal) * t
        return m * (1 + (sp[key]["m"] - 1) * ts)

    vals, mults, capped = {}, {}, []
    for key in SCEN_KEYS:
        vs = [max(0.0, eps[key][k] * mult(k, key)) for k in range(H)]
        ms = [mult(k, key) for k in range(H)]
        if cyclical and vs[peak_idx] > 0:
            top = vs[peak_idx]
            for k in range(H):
                if k != peak_idx and vs[k] >= top:
                    vs[k] = top * 0.99
                    ms[k] = vs[k] / eps[key][k] if eps[key][k] > 0 else ms[k]
                    if key == "base":
                        capped.append(fy0 + k)
        vals[key], mults[key] = vs, ms
    rows = []
    for k in range(H):
        prev_v = vals["base"][k - 1] if k else (float(price) if _ok(price) and price > 0 else None)
        prev_e = eps["base"][k - 1] if k else float(eps_last)
        row = {"year": fy0 + k, "fy": fy0 + k, "label": f"FY{fy0 + k}", "k": k, "end": ends[k],
               "value": {key: round(vals[key][k], 2) for key in SCEN_KEYS},
               "eps": {key: round(eps[key][k], 3) for key in SCEN_KEYS},
               "mult": {key: round(mults[key][k], 2) for key in SCEN_KEYS},
               "src": srcs["base"][k],
               "eps_yoy": round((eps["base"][k] / prev_e - 1) * 100, 1) if prev_e and prev_e > 0 else None,
               "yoy": round((vals["base"][k] / prev_v - 1) * 100, 1) if prev_v and prev_v > 0 else None}
        if _ok(price) and price > 0:
            row["upside"] = round((vals["base"][k] / price - 1) * 100, 1)
        rows.append(row)
    eps_rows = [{"fy": r["fy"], "label": r["label"], "src": r["src"], "eps": r["eps"], "growth": r["eps_yoy"]}
                for r in rows]
    base_vals = vals["base"]
    pk_k = peak_idx if cyclical else int(np.argmax(base_vals))
    today = {"year": this_year, "k": -1, "value": {key: float(price) if _ok(price) else base_vals[0]
                                                   for key in SCEN_KEYS}}
    return {"rows": rows, "today": today, "eps_rows": eps_rows, "eps_last": float(eps_last),
            "m_cal": round(m_cal, 2), "m_target": round(m_tgt, 2), "window": 1, "cyclical": bool(cyclical),
            "peak_fy": fy0 + peak_idx, "peak_idx": peak_idx, "drop": drop, "down_years": down_years,
            "g_lt": g_lt, "fy0": fy0, "n_est": len(est), "price_peak_year": fy0 + pk_k,
            "price_peak_value": base_vals[pk_k], "rerated": m_tgt != m_cal, "capped": capped,
            "ends": ends, "fy0_end": end0, "eps_series": eps, "mult_series": mults,
            "overridden": [fy0 + k for k in range(H) if srcs["base"][k] in ("post-peak", "held")],
            "scen": {k: {"g": round(v["g"], 1), "drop": round(v["drop"], 0), "m": v["m"], "est": v["est"]}
                     for k, v in sp.items()}}


def value_sensitivity(price, eps_last, est, cfg, rows_vals, mults, years=5):
    """Duyarlılık: satır = döngüselde zirve sonrası düşüş, değilse uzun vade büyümesi; sütun = hedef çarpan."""
    key = "drop" if cfg.get("cyclical") else "g_lt"
    grid = []
    for rv in rows_vals:
        line = []
        for m in mults:
            c = dict(cfg)
            c[key] = rv
            c["target_mult"] = m
            p = value_path(price, eps_last, est, years=years, **c)
            line.append(p["rows"][-1]["value"]["base"] if p else float("nan"))
        grid.append(line)
    return {"key": key, "rows": list(rows_vals), "multiples": list(mults), "grid": grid, "years": years}


DCF_G_CAP = 25.0        # v5.65: höchstes Startwachstum im DCF (%) — darüber dominiert eine Annahme das Ergebnis
DCF_R_MIN = 8.0         # v5.65: kleinster Diskontsatz (%) für Aktien
DCF_SPREAD_MIN = 4.0    # v5.65: Diskontsatz mindestens 4 Punkte über dem ewigen Wachstum


def dcf_start_fcf(fcfs):
    """v5.65: Start-Cashflow normalisiert — liegt das letzte Jahr mehr als 1,5× über dem Median der letzten 3 positiven
    Jahre (Einmaleffekt), zählt der Mittelwert aus beiden. Rückgabe (fcf0, normalisiert?)."""
    xs = [float(x) for x in (fcfs or []) if _ok(x)]
    if not xs:
        return NAN, False
    last = xs[-1]
    pos = [x for x in xs[-3:] if x > 0]
    if last > 0 and len(pos) >= 2:
        med = float(np.median(pos))
        if last > 1.5 * med:
            return (last + med) / 2.0, True
    return last, False


def dcf(fcf0, shares, growth_pct, years=10, discount=9.0, terminal=2.5, net_debt=0.0, realistic=True):
    """İndirgenmiş nakit akışı: büyüme uç değere doğru azalarak gider.
    v5.65 (Besitzer: realistischer): Startwachstum ≤ DCF_G_CAP %, Diskontsatz ≥ DCF_R_MIN % und ≥ ewiges Wachstum +
    DCF_SPREAD_MIN Punkte; das Wachstum hält in den ersten 3 Jahren 85 % des Startwerts und fällt dann linear auf das
    ewige Wachstum. `realistic=False` nur für den reverse DCF (dort wird das Wachstum gesucht)."""
    if not (_ok(fcf0) and _ok(shares)) or shares <= 0 or fcf0 <= 0:
        return None
    g_in = growth_pct if _ok(growth_pct) else 5.0
    if realistic:
        g_in = min(g_in, DCF_G_CAP)
        discount = max(float(discount), DCF_R_MIN, float(terminal) + DCF_SPREAD_MIN)
    r, t = discount / 100.0, terminal / 100.0
    if r <= t:
        r = t + 0.02
    g0 = max(-0.1, min(0.5, g_in / 100.0))
    pv, fcf = 0.0, float(fcf0)
    for k in range(1, int(years) + 1):
        if realistic:
            hold, g1 = 3, g0 * 0.85
            gk = g1 if k <= hold else g1 + (t - g1) * (k - hold) / max(1, years - hold)
        else:
            gk = g0 + (t - g0) * (k - 1) / max(1, years - 1)     # büyüme kademeli olarak uç değere iner
        fcf *= (1 + gk)
        pv += fcf / ((1 + r) ** k)
    tv = fcf * (1 + t) / (r - t)
    pv += tv / ((1 + r) ** years)
    eq = pv - (net_debt if _ok(net_debt) else 0.0)
    return {"value": round(eq / shares, 2), "pv": pv, "terminal_share": round(tv / ((1 + r) ** years) / pv * 100, 1),
            "discount": discount, "terminal": terminal, "growth": g0 * 100, "years": years}


def reverse_dcf(price, fcf0, shares, years=10, discount=9.0, terminal=2.5, net_debt=0.0):
    """Bugünkü fiyat hangi büyümeyi fiyatlıyor? (ikiye bölerek çözülür)"""
    if not (_ok(price) and _ok(fcf0) and _ok(shares)) or price <= 0 or fcf0 <= 0 or shares <= 0:
        return None
    discount = max(float(discount), DCF_R_MIN, float(terminal) + DCF_SPREAD_MIN)   # v5.65: wie im DCF
    lo, hi = -20.0, 45.0
    f = lambda g: (dcf(fcf0, shares, g, years, discount, terminal, net_debt, realistic=False) or {}).get("value", NAN)
    vlo, vhi = f(lo), f(hi)
    if not (_ok(vlo) and _ok(vhi)):
        return None
    if price > vhi:        # fiyat arama aralığının üstünde kalıyor
        return {"growth": hi, "capped": "above"}
    if price < vlo:
        return {"growth": lo, "capped": "below"}
    for _ in range(50):
        mid = (lo + hi) / 2
        if f(mid) < price:
            lo = mid
        else:
            hi = mid
    return {"growth": round((lo + hi) / 2, 1), "capped": None}


def pe_band(px, f, pe_now=None):
    """Hissenin kendi tarihsel P/E aralığı ve bugünkü konumu (yüzdelik dilim)."""
    if px is None or len(px) < 200 or not f:
        return None
    close = px["Close"] if "Close" in getattr(px, "columns", []) else px
    samples = []
    for yr, eps in zip(f["years"], f["eps"]):
        if not _ok(eps) or eps <= 0:
            continue
        try:
            sel = close[[pd.Timestamp(d).year == yr for d in close.index]]
        except Exception:
            continue
        for v in sel.to_numpy(float)[::5]:
            if v == v:
                samples.append(v / eps)
    if len(samples) < 20:
        return None
    a = np.array(samples, float)
    lo, med, hi = float(np.percentile(a, 10)), float(np.median(a)), float(np.percentile(a, 90))
    cur = pe_now if _ok(pe_now) else NAN
    pct = float((a < cur).mean() * 100) if _ok(cur) else NAN
    return {"low": round(lo, 1), "median": round(med, 1), "high": round(hi, 1),
            "current": round(float(cur), 1) if _ok(cur) else None,
            "pctile": round(pct, 0) if pct == pct else None, "n": len(samples),
            "years": [y for y, e in zip(f["years"], f["eps"]) if _ok(e) and e > 0]}


# ---------------------------------------------------------------- döngüsellik
def _drawdowns(close, min_pct=10.0):
    """Zirveden en az %min_pct düşen dönemler: [(başlangıç, dip, düşüş%, toparlanma barı)]"""
    v = np.asarray(close, float)
    out, peak, pi = [], v[0], 0
    i = 0
    while i < len(v):
        if v[i] > peak:
            peak, pi = v[i], i
        dd = (v[i] / peak - 1) * 100
        if dd <= -min_pct:
            j, trough, ti = i, v[i], i
            while j < len(v) and v[j] < peak:
                if v[j] < trough:
                    trough, ti = v[j], j
                j += 1
            out.append({"start": pi, "trough": ti, "end": min(j, len(v) - 1),
                        "depth": round((trough / peak - 1) * 100, 1),
                        "bars": int(min(j, len(v) - 1) - pi),
                        "recovered": bool(j < len(v))})
            peak, pi, i = v[min(j, len(v) - 1)], min(j, len(v) - 1), min(j, len(v) - 1) + 1
            continue
        i += 1
    return out


def cyclicality(px, bench=None, f=None, days=756):
    """Hissenin döngüselliği: beta, düşüşte davranış, büyüme oynaklığı, dip-tepe kayıpları."""
    if px is None or len(px) < 120:
        return None
    close = px["Close"].tail(days)
    r = close.pct_change().dropna()
    out = {"n": len(r), "ann_vol": round(float(r.std() * np.sqrt(252) * 100), 1)}
    if bench is not None and len(bench) > 120:
        b = bench["Close"] if "Close" in getattr(bench, "columns", []) else bench
        br = b.pct_change().dropna()
        j = r.index.intersection(br.index)
        if len(j) > 100:
            x, y = br.loc[j].to_numpy(float), r.loc[j].to_numpy(float)
            var = float(np.var(x))
            out["beta"] = round(float(np.cov(y, x)[0, 1] / var), 2) if var > 0 else None
            dn = x < 0
            up = x > 0
            if dn.sum() > 10 and float(x[dn].mean()) != 0:
                out["down_capture"] = round(float(y[dn].mean() / x[dn].mean()) * 100, 0)
            if up.sum() > 10 and float(x[up].mean()) != 0:
                out["up_capture"] = round(float(y[up].mean() / x[up].mean()) * 100, 0)
            out["corr"] = round(float(np.corrcoef(y, x)[0, 1]), 2)
    dds = _drawdowns(close.to_numpy(float), 15.0)
    out["drawdowns"] = dds[-4:]
    out["max_dd"] = round(min([d["depth"] for d in dds], default=0.0), 1)
    if f:
        gv = [g for g in yoy(f["revenue"]) if g == g]
        ev = [g for g in yoy(f["eps"]) if g == g]
        out["rev_vol"] = round(float(np.std(gv)), 1) if len(gv) >= 2 else None
        out["eps_vol"] = round(float(np.std(ev)), 1) if len(ev) >= 2 else None
        out["rev_down_years"] = sum(1 for g in gv if g < 0)
    b, dc = out.get("beta"), out.get("down_capture")
    ev = out.get("eps_vol")
    pts = 0
    pts += 2 if (b is not None and b >= 1.3) else 1 if (b is not None and b >= 1.0) else 0
    pts += 2 if (dc is not None and dc >= 120) else 1 if (dc is not None and dc >= 95) else 0
    pts += 2 if (ev is not None and ev >= 45) else 1 if (ev is not None and ev >= 22) else 0
    pts += 1 if out.get("rev_down_years", 0) >= 1 else 0
    out["score"] = pts
    out["label"] = "Highly cyclical" if pts >= 5 else "Cyclical" if pts >= 3 else \
        "Mixed" if pts >= 2 else "Defensive"
    return out


def seasonality(px, years=10):
    """Takvim ayına göre ortalama getiri (%) ve pozitif ay oranı."""
    if px is None or len(px) < 300:
        return None
    close = px["Close"].tail(int(years * 252))
    try:
        m = close.resample("ME").last()
    except ValueError:
        m = close.resample("M").last()
    r = (m.pct_change() * 100).dropna()
    if len(r) < 24:
        return None
    out = []
    for mon in range(1, 13):
        sel = r[[pd.Timestamp(d).month == mon for d in r.index]]
        a = sel.to_numpy(float)
        out.append({"month": mon, "avg": round(float(a.mean()), 2) if len(a) else None,
                    "win": round(float((a > 0).mean() * 100), 0) if len(a) else None, "n": int(len(a))})
    return {"months": out, "n_years": int(len(r) / 12)}


def _month_rets(px, years=10):
    if px is None or len(px) < 40 or "Close" not in px:
        return None
    close = px["Close"].dropna().tail(int(years * 252))
    try:
        m = close.resample("ME").last()
    except ValueError:
        m = close.resample("M").last()
    r = (m.pct_change() * 100).dropna()
    return r if len(r) else None


def seasonality_full(px, bench=None, years=10):
    """v5.62 (Besitzer: Seasonality nie leer) — 1) volle Historie wie `seasonality` (mode 'own');
    2) junge Aktie mit ≥ 12 Monatsrenditen: eigene Monate, kleine Stichprobe (mode 'short');
    3) sonst eigene Monate, wo vorhanden, die übrigen aus dem Vergleichsindex (S&P 500, mode 'mixed', `src` je Monat).
    Nur echte Kurse — keine erfundenen Werte."""
    s = seasonality(px, years)
    if s:
        s["mode"] = "own"
        for m in s["months"]:
            m["src"] = "own"
        return s
    own = _month_rets(px, years)
    bs = seasonality(bench, years) if bench is not None else None
    if own is None and not bs:
        return None
    out = []
    for mon in range(1, 13):
        a = own[[pd.Timestamp(d).month == mon for d in own.index]].to_numpy(float) if own is not None else []
        if len(a):
            out.append({"month": mon, "avg": round(float(a.mean()), 2), "win": round(float((a > 0).mean() * 100), 0),
                        "n": int(len(a)), "src": "own"})
        elif bs:
            bm = bs["months"][mon - 1]
            out.append({**bm, "src": "bench"})
        else:
            out.append({"month": mon, "avg": None, "win": None, "n": 0, "src": "none"})
    n_own = int(len(own)) if own is not None else 0
    mode = "short" if all(m["src"] == "own" for m in out) else "mixed"
    return {"months": out, "n_years": max(1, n_own // 12), "n_months": n_own, "mode": mode,
            "bench_years": (bs or {}).get("n_years")}


# ---------------------------------------------------------------- değer notu
VALUE_GROUPS = [("peer", "Multiples vs peers", 25), ("own", "Versus own history", 15),
                ("growth", "Growth", 20), ("quality", "Balance sheet & quality", 20),
                ("cash", "Cash generation", 20)]


def _score_band(v, bands, default=50.0):
    """bands: [(eşik, puan)] — v eşikten küçük/eşitse o puan."""
    if not _ok(v):
        return default
    for th, s in bands:
        if v <= th:
            return s
    return bands[-1][1]


def value_grade(ratios, peers_med, band, fscore, zs, cons, cyc, analyst=None, detail=None):
    """Değerleme notu (A–Z): çarpanlar, büyüme, bilanço kalitesi ve nakit üretimi."""
    d = detail or {}
    g, why = {}, {}
    # 1) rakiplere göre
    w, prem_txt = [], []
    for key, label in (("pe", "P/E"), ("fwd_pe", "Fwd P/E"), ("ev_ebitda", "EV/EBITDA")):
        mine = d.get(key) if key in ("pe", "fwd_pe") else ratios.get("ev_ebitda")
        med = (peers_med or {}).get(key)
        if _ok(mine) and _ok(med) and med > 0 and mine > 0:
            prem = (mine / med - 1) * 100
            w.append(_score_band(prem, [(-30, 95), (-15, 85), (0, 72), (15, 55), (35, 35), (60, 20), (1e9, 8)]))
            prem_txt.append("%s %s (%s vs %s)" % (
                label, ("%s%% premium" % fmt_num(prem, 0)) if prem >= 0 else ("%s%% discount" % fmt_num(-prem, 0)),
                fmt_num(mine, 1), fmt_num(med, 1)))
    g["peer"] = float(np.mean(w)) if w else 50.0
    why["peer"] = prem_txt or ["Peer multiples could not be calculated"]
    # 2) kendi geçmişi
    if band and band.get("pctile") is not None:
        p = band["pctile"]
        g["own"] = _score_band(p, [(10, 95), (25, 85), (45, 70), (60, 55), (75, 38), (90, 20), (1e9, 8)])
        why["own"] = ["At the %sth percentile of its recent P/E distribution (median %s)" %
                      (fmt_num(p, 0), fmt_num(band["median"], 1))]
    else:
        g["own"], why["own"] = 50.0, ["Historical P/E band could not be calculated"]
    # 3) büyüme
    gr = []
    for v, lbl in ((ratios.get("rev_cagr"), "Revenue"), (ratios.get("eps_cagr"), "EPS")):
        if _ok(v):
            gr.append(_score_band(v, [(0, 12), (5, 35), (10, 58), (18, 78), (30, 92), (1e9, 96)]))
    fg = (analyst or {}).get("growth_next_y")
    if _ok(fg):
        gr.append(_score_band(fg, [(0, 15), (5, 38), (12, 62), (22, 82), (1e9, 93)]))
    g["growth"] = float(np.mean(gr)) if gr else 50.0
    why["growth"] = ["Revenue %s annual %s%%, EPS %s%%" %
                     ("compound", fmt_num(ratios.get("rev_cagr"), 1), fmt_num(ratios.get("eps_cagr"), 1))]
    # 4) kalite
    q = []
    if fscore:
        q.append(fscore["score"] / 9 * 100)
        why.setdefault("quality", []).append("Piotroski %d/9" % fscore["score"])
    if zs:
        q.append(_score_band(-zs["z"], [(-4, 95), (-2.99, 80), (-1.81, 50), (1e9, 20)]))
        why.setdefault("quality", []).append("Altman Z %s (%s)" % (fmt_num(zs["z"], 2), zs["zone"]))
    if cons:
        q.append(cons["pct"])
        why.setdefault("quality", []).append("Consistency %s/%s checks" % (cons["hit"], cons["of"]))
    de = ratios.get("debt_equity")
    if _ok(de):
        q.append(_score_band(de, [(0.3, 92), (0.8, 75), (1.5, 55), (2.5, 35), (1e9, 15)]))
    g["quality"] = float(np.mean(q)) if q else 50.0
    why.setdefault("quality", ["Not enough balance-sheet data"])
    # 5) nakit üretimi
    c = []
    fy = ratios.get("fcf_yield")
    if _ok(fy):
        c.append(_score_band(-fy, [(-8, 95), (-5, 85), (-3, 70), (-1.5, 52), (0, 32), (1e9, 12)]))
        why.setdefault("cash", []).append("Free cash flow yield %s%%" % fmt_num(fy, 1))
    ac = ratios.get("accrual")
    if _ok(ac):
        c.append(_score_band(-ac, [(-1.2, 92), (-0.9, 78), (-0.6, 58), (-0.3, 35), (1e9, 15)]))
        why.setdefault("cash", []).append("Cash flow/net income %s" % fmt_num(ac, 2))
    sc = ratios.get("share_chg")
    if _ok(sc):
        c.append(_score_band(sc, [(-5, 92), (-1, 78), (1, 60), (4, 38), (1e9, 18)]))
        why.setdefault("cash", []).append(
            "Share count changed %s%% across the statements (%s)"
            % (fmt_num(abs(sc), 1), "rose — dilution" if sc > 0 else "fell — buybacks"))
    g["cash"] = float(np.mean(c)) if c else 50.0
    why.setdefault("cash", ["No cash-flow data"])

    groups, total = [], 0.0
    for key, name, wgt in VALUE_GROUPS:
        s = float(min(100.0, max(0.0, g.get(key, 50.0))))
        total += s * wgt / 100.0
        groups.append({"key": key, "name": name, "weight": wgt, "score": round(s, 1),
                       "points": round(s * wgt / 100.0, 1), "reasons": why.get(key, [])})
    score = float(min(100.0, max(0.0, total)))
    li = min(25, max(0, int(round((100 - score) / 4.0))))
    letter = LETTERS[li]
    if li <= 3:
        action, tone = "Clearly discounted", "bull"
    elif li <= 8:
        action, tone = "Reasonably priced", "bull"
    elif li <= 14:
        action, tone = "Fairly valued", "flat"
    elif li <= 19:
        action, tone = "Premium", "bear"
    else:
        action, tone = "Clearly expensive", "bear"
    return {"score": round(score, 1), "letter": letter, "action": action, "tone": tone, "groups": groups}


# ---------------------------------------------------------------- grafik serileri
def pe_series(px, f, step=3):
    """Zaman içinde P/E: her günün fiyatı, o mali yılın EPS'ine bölünür."""
    if px is None or not f or len(px) < 60:
        return None
    eps = {y: e for y, e in zip(f["years"], f["eps"]) if _ok(e) and e > 0}
    if not eps:
        return None
    last_y = max(eps)
    close = px["Close"]
    xs, ys = [], []
    for d, v in zip(close.index[::step], close.to_numpy(float)[::step]):
        y = pd.Timestamp(d).year
        e = eps.get(y) or (eps[last_y] if y > last_y else None)
        if e and v == v:
            xs.append(d)
            ys.append(v / e)
    if len(xs) < 20:
        return None
    return pd.Series(ys, index=pd.DatetimeIndex(xs))


def pe_series_ttm(px, fq=None, f=None, step=3, lag_days=40):
    """v5.64 (Besitzer: P/E-Historie möglichst vollständig): Kurs ÷ TTM-EPS (Summe von 4 aufeinanderfolgenden gemeldeten
    Quartalen aus fiscal_quarters — SEC 10-Q / 10-K, Q4 abgeleitet, plus Yahoo), gültig ab Quartalsende + `lag_days`
    (Veröffentlichung). Lücken / zu wenige Quartale → Jahres-EPS aus `f` (auch um SEC-Jahre verlängert).
    Nur positive EPS ergeben ein P/E; nichts wird geschätzt."""
    if px is None or len(px) < 60:
        return None
    qs = []
    for fy in sorted(fq or {}):
        for q in (fq[fy].get("quarters") or []):
            if q.get("src") == "reported" and _ok(q.get("eps")):
                qs.append((pd.Timestamp(q["end"]), float(q["eps"])))
    qs.sort()
    ttm = []
    for i in range(3, len(qs)):
        win = qs[i - 3:i + 1]
        if (win[-1][0] - win[0][0]).days <= 300:
            ttm.append((win[-1][0] + pd.Timedelta(days=lag_days), sum(e for _, e in win)))
    ann = []
    if f:
        for d_, e in zip(f.get("dates") or [], f.get("eps") or []):
            if _ok(e):
                ann.append((pd.Timestamp(d_) + pd.Timedelta(days=lag_days + 20), float(e)))
    ann.sort()
    close = px["Close"]
    idx = pd.DatetimeIndex(close.index)
    if idx.tz is not None:
        idx = idx.tz_localize(None)
    xs, ys = [], []
    vals = close.to_numpy(float)
    for d, v in zip(idx[::step], vals[::step]):
        if v != v:
            continue
        e = None
        cand = [x for x in ttm if x[0] <= d]
        if cand and (d - cand[-1][0]).days <= 200:
            e = cand[-1][1]
        else:
            ca = [x for x in ann if x[0] <= d]
            if ca and (d - ca[-1][0]).days <= 420:
                e = ca[-1][1]
        if e is not None and e > 0:
            pe = v / e
            if 0 < pe < 1000:
                xs.append(d)
                ys.append(pe)
    if len(xs) < 20:
        return None
    return pd.Series(ys, index=pd.DatetimeIndex(xs))


def underwater(close):
    """Zirveden uzaklık (%) — 0 zirvede, negatif düşüşte."""
    c = pd.Series(close).astype(float)
    return (c / c.cummax() - 1) * 100


def altman_contrib(zs):
    """Altman Z'nin bileşen katkıları (ağırlıklı)."""
    if not zs:
        return []
    w = {"Working capital/Assets": 1.2, "Retained earnings/Assets": 1.4, "EBIT/Assets": 3.3,
         "Market cap/Debt": 0.6, "Sales/Assets": 1.0}
    return [(k, round(w[k] * v, 3)) for k, v in zs["parts"].items() if _ok(v)]


# ======================================================================
# v3.6 — ŞİRKET TİPİNE GÖRE DEĞERLEME
#   Döngüsel & emtia · Defansif · Büyüme teknolojisi · Sermaye yoğun & donanım
#   Sınıflandırma: elle derlenmiş rakip grubu → Yahoo endüstrisi → finansal ölçütler.
#   İskonto oranı CAPM: risksiz faiz (ABD 10Y) + beta × hisse risk primi.
# ======================================================================
VTYPES = {"cyclical": "Cyclical & Commodity", "defensive": "Defensive",
          "growth": "Growth Tech", "capital": "Capital Intensive & Hardware"}
VTYPE_ORDER = ["cyclical", "defensive", "growth", "capital"]
ERP = 5.0          # hisse senedi risk primi (%)
G_TERM = 3.0       # uzun vade nominal büyüme (%)

_IND_TYPE = {
    # döngüsel & emtia
    "steel": "cyclical", "aluminum": "cyclical", "copper": "cyclical", "other industrial metals & mining": "cyclical",
    "gold": "cyclical", "silver": "cyclical", "other precious metals & mining": "cyclical", "coking coal": "cyclical",
    "thermal coal": "cyclical", "uranium": "cyclical", "chemicals": "cyclical", "specialty chemicals": "cyclical",
    "agricultural inputs": "cyclical", "airlines": "cyclical", "marine shipping": "cyclical", "trucking": "cyclical",
    "building materials": "cyclical", "residential construction": "cyclical", "paper & paper products": "cyclical",
    "lumber & wood production": "cyclical", "farm & heavy construction machinery": "cyclical",
    "recreational vehicles": "cyclical", "auto manufacturers": "cyclical", "auto parts": "cyclical",
    "auto & truck dealerships": "cyclical", "oil & gas e&p": "cyclical", "oil & gas integrated": "cyclical",
    "oil & gas refining & marketing": "cyclical", "oil & gas equipment & services": "cyclical",
    "oil & gas drilling": "cyclical", "banks - diversified": "cyclical", "banks - regional": "cyclical",
    "metal fabrication": "cyclical", "resorts & casinos": "cyclical", "lodging": "cyclical",
    "travel services": "cyclical", "leisure": "cyclical", "engineering & construction": "cyclical",
    # defansif
    "household & personal products": "defensive", "beverages - non-alcoholic": "defensive",
    "beverages - brewers": "defensive", "beverages - wineries & distilleries": "defensive",
    "packaged foods": "defensive", "confectioners": "defensive", "tobacco": "defensive",
    "discount stores": "defensive", "grocery stores": "defensive", "food distribution": "defensive",
    "drug manufacturers - general": "defensive", "drug manufacturers - specialty & generic": "defensive",
    "healthcare plans": "defensive", "medical distribution": "defensive",
    "medical instruments & supplies": "defensive", "pharmaceutical retailers": "defensive",
    "waste management": "defensive", "oil & gas midstream": "defensive",
    "financial data & stock exchanges": "defensive", "credit services": "defensive",
    # büyüme teknolojisi
    "software - application": "growth", "software - infrastructure": "growth",
    "internet content & information": "growth", "internet retail": "growth",
    "electronic gaming & multimedia": "growth", "biotechnology": "growth", "health information services": "growth",
    "information technology services": "growth",
    # sermaye yoğun & donanım
    "semiconductors": "capital", "semiconductor equipment & materials": "capital",
    "communication equipment": "capital", "computer hardware": "capital", "consumer electronics": "capital",
    "electronic components": "capital", "scientific & technical instruments": "capital",
    "telecom services": "capital", "aerospace & defense": "capital", "electrical equipment & parts": "capital",
    "specialty industrial machinery": "capital", "solar": "capital",
}
_IND_PREFIX = [("utilities", "defensive"), ("reit", "defensive"), ("insurance", "defensive"),
               ("beverages", "defensive"), ("drug manufacturers", "defensive"), ("oil & gas", "cyclical"),
               ("banks", "cyclical"), ("software", "growth"), ("semiconductor", "capital"), ("auto", "cyclical")]
_TARGET_FCF_M = {"software - application": 28.0, "software - infrastructure": 28.0,
                 "internet content & information": 25.0, "electronic gaming & multimedia": 22.0,
                 "biotechnology": 25.0, "health information services": 20.0, "internet retail": 12.0,
                 "credit services": 30.0, "information technology services": 15.0}


def _med(xs):
    v = [float(x) for x in xs if _ok(x)]
    return float(np.median(v)) if v else NAN


def _pctl(xs, q):
    v = [float(x) for x in xs if _ok(x)]
    return float(np.percentile(v, q)) if v else NAN


def _last_ok(xs):
    for x in reversed(list(xs or [])):
        if _ok(x):
            return float(x)
    return NAN


def _industry_type(industry, sector=""):
    ind = str(industry or "").strip().lower()
    if ind in _IND_TYPE:
        return _IND_TYPE[ind]
    for pre, t in _IND_PREFIX:
        if ind.startswith(pre):
            return t
    sec = str(sector or "").strip().lower()
    if sec in ("utilities", "consumer defensive"):
        return "defensive"
    if sec in ("energy", "basic materials"):
        return "cyclical"
    return None


def class_metrics(f, r, an, d, cyc):
    """Sınıflandırmada kullanılan ölçütler (yüzde)."""
    m = {}
    rev = f["revenue"] if f else []
    yo = (r or {}).get("rev_yoy") or []
    g_last = _last_ok(yo)
    g_fwd = (an or {}).get("rev_growth_0y", NAN)
    m["growth"] = g_fwd if _ok(g_fwd) else (g_last if _ok(g_last) else (r or {}).get("rev_cagr", NAN))
    m["growth_hist"] = (r or {}).get("rev_cagr", NAN)
    if f:
        cx = [abs(c) / v * 100 for c, v in zip(f["capex"], rev) if _ok(c) and _ok(v) and v > 0]
        rd = [x / v * 100 for x, v in zip(f["rnd"], rev) if _ok(x) and _ok(v) and v > 0]
        om = [x for x in f["op_m"] if _ok(x)]
        m["capex_int"] = float(np.mean(cx)) if cx else NAN
        m["rnd_int"] = float(np.mean(rd)) if rd else 0.0
        m["margin_swing"] = (max(om) - min(om)) if len(om) >= 2 else NAN
        m["eps_neg_years"] = sum(1 for e in f["eps"] if _ok(e) and e < 0)
        m["rev_down_years"] = sum(1 for x in yo if _ok(x) and x < -2)
    else:
        m.update(capex_int=NAN, rnd_int=0.0, margin_swing=NAN, eps_neg_years=0, rev_down_years=0)
    b = (d or {}).get("beta")
    m["beta"] = float(b) if _ok(b) else (cyc or {}).get("beta", NAN)
    dy = (d or {}).get("div_yield")
    m["div_yield"] = float(dy) if _ok(dy) else 0.0
    m["cyc_label"] = (cyc or {}).get("label", "")
    return m


def _metric_scores(m, sector=""):
    sec = str(sector or "").lower()
    s = {k: 0.0 for k in VTYPE_ORDER}
    g, cx, rd = m.get("growth"), m.get("capex_int"), m.get("rnd_int", 0.0)
    if _ok(g):
        s["growth"] += 3 if g >= 20 else 1 if g >= 12 else 0
    s["growth"] += 1 if rd >= 12 else 0
    if _ok(cx):
        s["capital"] += 2 if cx >= 10 else 1 if cx >= 6 else 0
    s["capital"] += 1 if sec in ("technology", "communication services", "industrials") else 0
    s["cyclical"] += 1 if m.get("rev_down_years", 0) >= 1 else 0
    s["cyclical"] += 1 if (_ok(m.get("margin_swing")) and m["margin_swing"] >= 12) else 0
    s["cyclical"] += 1 if m.get("eps_neg_years", 0) >= 1 else 0
    s["cyclical"] += 1 if (_ok(m.get("beta")) and m["beta"] >= 1.3) else 0
    s["cyclical"] += 2 if m.get("cyc_label") in ("Cyclical", "Highly cyclical") else 0
    s["defensive"] += 1 if (_ok(m.get("beta")) and m["beta"] < 0.85) else 0
    s["defensive"] += 1 if m.get("div_yield", 0) >= 1.5 else 0
    s["defensive"] += 2 if (m.get("rev_down_years", 0) == 0 and _ok(m.get("margin_swing"))
                            and m["margin_swing"] < 6) else 0
    s["defensive"] += 2 if sec in ("consumer defensive", "utilities", "healthcare") else 0
    return s


def classify_company(d, f, r, an, cyc, group=None):
    """Değerleme tipi + gerekçe. group: md.peer_group() sonucu (elle derlenmiş, 'vtype' içerebilir)."""
    d = d or {}
    m = class_metrics(f, r, an, d, cyc)
    scores = _metric_scores(m, d.get("sector"))
    reasons, src, t = [], None, None
    if group and group.get("vtype"):
        t, src = group["vtype"], 'peer group "%s"' % group["name"]
    if t is None:
        t = _industry_type(d.get("industry"), d.get("sector"))
        if t:
            src = 'industry "%s"' % (d.get("industry") or d.get("sector"))
    prior = t
    if t == "defensive" and _ok(m["growth"]) and m["growth"] >= 25 and m["rnd_int"] >= 10:
        t = "growth"
        reasons.append("Revenue growth %s%% with R&D at %s%% of revenue — valued as growth, not as a "
                       "defensive dividend payer" % (fmt_num(m["growth"], 0), fmt_num(m["rnd_int"], 0)))
    if t == "defensive" and src and not src.startswith("peer group") and _ok(m["beta"]) and m["beta"] >= 1.5:
        alt = max(VTYPE_ORDER, key=lambda k: (scores[k], -VTYPE_ORDER.index(k)))
        if alt != "defensive" and scores[alt] >= 2:
            reasons.append("Beta %s is too high for a defensive stock — classified by its financials as %s"
                           % (fmt_num(m["beta"], 2), VTYPES[alt].lower()))
            t = alt
    if t == "growth" and _ok(m["growth"]) and m["growth"] < 10 and m["rnd_int"] < 8:
        alt = "defensive" if (m["div_yield"] >= 1.0 and (not _ok(m["beta"]) or m["beta"] < 1.1)) else \
            "capital" if (_ok(m["capex_int"]) and m["capex_int"] >= 10) else \
            max(VTYPE_ORDER, key=lambda k: (scores[k] if k != "growth" else -1, -VTYPE_ORDER.index(k)))
        if alt not in ("defensive", "capital") and scores.get(alt, 0) < 2:
            alt = "growth"
        if alt != "growth":
            reasons.append("Growth below 10%% with little R&D — closer to %s" % VTYPES[alt].lower())
            t = alt
    if t == "cyclical" and src and src.startswith("industry") and m["rnd_int"] >= 10 and _ok(m["growth"]) \
            and m["growth"] >= 10:
        t = "growth"
        reasons.append("A technology platform in a cyclical industry (R&D %s%% of revenue, growth %s%%)"
                       % (fmt_num(m["rnd_int"], 0), fmt_num(m["growth"], 0)))
    if t is None:
        tie = ["growth", "capital", "cyclical", "defensive"]      # eşitlikte öncelik
        t = max(VTYPE_ORDER, key=lambda k: (scores[k], -tie.index(k)))
        src = "financial metrics"
    best = max(scores.values())
    if src and src.startswith("peer group"):
        conf = "high"
    elif prior and t == prior:
        conf = "high" if scores[t] >= best - 1 else "medium"
    else:
        conf = "medium" if scores[t] - sorted(scores.values())[-2] >= 2 else "low"
    facts = []
    if d.get("industry"):
        facts.append("Industry: %s" % d["industry"])
    if _ok(m["growth"]):
        facts.append("Revenue growth %s%%" % fmt_num(m["growth"], 1))
    if _ok(m["capex_int"]):
        facts.append("Capex %s%% of revenue" % fmt_num(m["capex_int"], 1))
    if m["rnd_int"]:
        facts.append("R&D %s%% of revenue" % fmt_num(m["rnd_int"], 1))
    if _ok(m["beta"]):
        facts.append("Beta %s" % fmt_num(m["beta"], 2))
    if m["div_yield"]:
        facts.append("Dividend yield %s%%" % fmt_num(m["div_yield"], 2))
    if _ok(m["margin_swing"]):
        facts.append("Operating margin range %s pts" % fmt_num(m["margin_swing"], 1))
    if m["rev_down_years"]:
        facts.append("Revenue fell in %d of the last years" % m["rev_down_years"])
    return {"type": t, "label": VTYPES[t], "source": src or "financial metrics", "confidence": conf,
            "reasons": reasons, "facts": facts, "scores": scores, "metrics": m}


# ---------------------------------------------------------------- iskonto oranı
def capm(beta, rf):
    b = float(min(2.2, max(0.6, beta))) if _ok(beta) else 1.0
    rf = float(rf) if _ok(rf) else 4.3
    return {"rf": rf, "beta": b, "erp": ERP, "ke": rf + b * ERP}


def wacc_calc(ke, mcap, debt, interest, rf=4.3, tax=21.0):
    E = float(mcap) if _ok(mcap) and mcap > 0 else NAN
    D = float(debt) if _ok(debt) and debt > 0 else 0.0
    kd = abs(float(interest)) / D * 100 if (_ok(interest) and D > 0) else rf + 1.5
    kd = float(min(rf + 6.0, max(rf + 0.5, kd)))
    we = E / (E + D) if _ok(E) else 0.8
    return {"kd": kd, "we": we, "wacc": we * ke + (1 - we) * kd * (1 - tax / 100.0), "tax": tax}


def _shares(f, d):
    s = _last_ok(f["shares"]) if f else NAN
    if not _ok(s) and _ok((d or {}).get("market_cap")) and _ok((d or {}).get("last")) and d["last"] > 0:
        s = d["market_cap"] / d["last"]
    return s


def _method(key, name, low, base, high, note, weight):
    if not (_ok(base) and base > 0):
        return None
    lo = low if _ok(low) and low > 0 else base
    hi = high if _ok(high) and high > 0 else base
    lo, hi = min(lo, base, hi), max(lo, base, hi)
    return {"key": key, "name": name, "low": round(float(lo), 2), "base": round(float(base), 2),
            "high": round(float(hi), 2), "note": note, "weight": weight}


def blend(methods, price=None, band=4.0, spread=2.5):
    """Ağırlıklı ortalama. Taban değeri fiyatın 1/band – band katı dışında kalan yöntem bozuk girdiye
    işaret ettiği için harmana katılmaz (tabloda 'excluded' görünür).
    v5.47 (Besitzer: „nicht künstlich extrem gedrückt“): Band 6 → 4 und zusätzlich robuster Ausreißer-Filter — bei
    ≥ 3 Methoden fällt jede heraus, deren Wert mehr als `spread`-fach vom gewichteten Median der übrigen abweicht
    (z. B. Buchwert-Modell bei einem Wachstumswert, EV/EBITDA bei negativem EBITDA)."""
    for x in methods:
        if x and _ok(price) and price > 0 and x.get("weight", 0) > 0:
            b_ = 6.0 if x.get("key") == "target" else band     # v5.49: Konsens-Kursziel = Markt-Anker, kein Modell
            x["excluded"] = not (price / b_ <= x["base"] <= price * b_)
            if x["excluded"]:
                x["why"] = "implausible vs. the share price"
    ms = [x for x in methods if x and x.get("weight", 0) > 0 and not x.get("excluded")]
    if len(ms) >= 3:
        srt = sorted(ms, key=lambda x: x["base"])
        half, acc, med = sum(x["weight"] for x in srt) / 2.0, 0.0, srt[-1]["base"]
        for x in srt:
            acc += x["weight"]
            if acc >= half:
                med = x["base"]
                break
        for x in ms:
            if not (med / spread <= x["base"] <= med * spread):
                x["excluded"], x["why"] = True, "far from the other methods"
        ms = [x for x in ms if not x.get("excluded")]
    if not ms:
        return None
    # v5.64 (Besitzer: realistischer, kein Ausreißer verzerrt das Gesamtbild): bei ≥ 3 Methoden zählt jede höchstens
    #   bis zum `cap`-fachen Abstand vom gewichteten Median der Methoden (Winsorisierung) — der Wert bleibt in der
    #   Tabelle sichtbar, im Mix wird er nur bis zur Grenze gezählt (low / high im selben Verhältnis).
    cap, capped, adj = 1.6, [], []
    if len(ms) >= 3:
        srt = sorted(ms, key=lambda x: x["base"])
        half, acc, med2 = sum(x["weight"] for x in srt) / 2.0, 0.0, srt[-1]["base"]
        for x in srt:
            acc += x["weight"]
            if acc >= half:
                med2 = x["base"]
                break
    else:
        med2 = None
    for x in ms:
        k = 1.0
        if med2 and med2 > 0 and x["base"] > 0:
            tgt = min(max(x["base"], med2 / cap), med2 * cap)
            if abs(tgt - x["base"]) > 1e-9:
                k = tgt / x["base"]
                capped.append(x["name"])
        adj.append((x, k))
    w = sum(x["weight"] for x in ms)
    val = sum(x["base"] * k * x["weight"] for x, k in adj) / w
    lo = sum(x["low"] * k * x["weight"] for x, k in adj) / w
    hi = sum(x["high"] * k * x["weight"] for x, k in adj) / w
    out = {"value": round(val, 2), "low": round(lo, 2), "high": round(hi, 2),
           "weights": {x["name"]: round(x["weight"] / w * 100) for x in ms}, "capped": capped}
    if _ok(price) and price > 0:
        out["upside"] = round((val / price - 1) * 100, 1)
    return out


def _year_end_price(px, date):
    """Verilen tarihteki (ya da öncesindeki son) kapanış."""
    if px is None or not len(px):
        return NAN
    c = px["Close"] if "Close" in getattr(px, "columns", []) else px
    idx = pd.DatetimeIndex(c.index)
    if idx.tz is not None:
        idx = idx.tz_localize(None)
    dt = pd.Timestamp(date)
    if dt.tzinfo is not None:
        dt = dt.tz_localize(None)
    v = c.to_numpy(float)[idx <= dt]
    return float(v[-1]) if len(v) and idx[0] <= dt else NAN


# ---------------------------------------------------------------- 1) döngüsel & emtia
def normalized_earnings(f, an, shares, ke):
    """Döngü ortası kâr: elde olan yılların medyan net marjı × trend ciro × döngü ortası P/E.
    Trend ciro, ciro serisine (geçmiş + analist tahmini) oturtulan log-doğrusal eğrinin bu mali yıldaki
    değeridir — döngünün tepesini ve dibini düzler, yapısal büyümeyi korur."""
    if not f or not _ok(shares) or shares <= 0:
        return None
    pts = [(i, x) for i, x in enumerate(f["revenue"]) if _ok(x) and x > 0]
    mar = [x for x in f["net_m"] if _ok(x)]
    est = []
    for k, (e, rv) in enumerate(zip((an or {}).get("fy") or [], (an or {}).get("rev_fy") or [])):
        if _ok(e.get("avg")) and _ok(rv.get("avg")) and rv["avg"] > 0:
            mm = e["avg"] * shares / rv["avg"] * 100
            if -60 <= mm <= 80:
                mar.append(mm)
                est.append(e["label"])
            pts.append((f["n"] + k, rv["avg"]))
    if len(mar) < 3 or len(pts) < 2:
        return None
    xs = np.array([p_[0] for p_ in pts], float)
    ys = np.log(np.array([p_[1] for p_ in pts], float))
    b1, b0 = np.polyfit(xs, ys, 1)
    t_now = f["n"] if (an or {}).get("rev_fy") else f["n"] - 1
    rev_tr = float(np.exp(b0 + b1 * t_now))
    pe_mid = float(min(20.0, max(8.0, 100.0 / max(1.0, ke - G_TERM))))
    eps_of = lambda mm: mm / 100.0 * rev_tr / shares   # noqa: E731
    base = eps_of(_med(mar)) * pe_mid
    low = eps_of(_pctl(mar, 25)) * pe_mid * 0.85
    high = eps_of(_pctl(mar, 75)) * pe_mid * 1.15
    note = ("Median net margin %s%% over %d years%s × trend revenue %s (log-linear fit, %s%%/yr) → mid-cycle "
            "EPS %s × %sx" % (fmt_num(_med(mar), 1), len(mar), (" (incl. %s estimates)" % ", ".join(est)) if est
                               else "", _bn(rev_tr), fmt_num((np.exp(b1) - 1) * 100, 1),
                               fmt_num(eps_of(_med(mar)), 2), fmt_num(pe_mid, 1)))
    return _method("norm", "Mid-cycle earnings", low, base, high, note, 0.35)


def pb_roe(f, ke, price=None, px=None):
    """Döngü ortası özkaynak kârlılığına göre hak edilen P/B × defter değeri; geçmiş P/B konumu."""
    if not f:
        return None, None
    eq, sh = _last_ok(f["equity"]), _last_ok(f["shares"])
    if not (_ok(eq) and _ok(sh)) or eq <= 0 or sh <= 0:
        return None, None
    bvps = eq / sh
    roes = [x for x in f["roe"] if _ok(x)]
    if len(roes) < 2:
        return None, None
    jpb = lambda roe: float(min(8.0, max(0.3, (roe - G_TERM) / max(1.0, ke - G_TERM))))   # noqa: E731
    roe_mid = _med(roes)
    # v5.49: bei negativer Median-ROE läuft die gerechtfertigte P/B in die Untergrenze 0,3x — kein Aussagewert
    m = None if roe_mid <= 0 else _method("pb", "P/B vs mid-cycle ROE", bvps * jpb(_pctl(roes, 25)), bvps * jpb(roe_mid),
                bvps * jpb(_pctl(roes, 75)),
                "Book value %s/share × justified P/B %sx (median ROE %s%%, cost of equity %s%%)" % (
                    fmt_num(bvps, 2), fmt_num(jpb(roe_mid), 2), fmt_num(roe_mid, 1), fmt_num(ke, 1)), 0.25)
    hist = []
    for dt, e, s_ in zip(f["dates"], f["equity"], f["shares"]):
        p = _year_end_price(px, dt)
        if _ok(p) and _ok(e) and _ok(s_) and e > 0 and s_ > 0:
            hist.append(p / (e / s_))
    pos = None
    if _ok(price) and price > 0:
        cur = price / bvps
        pos = {"current": round(cur, 2), "hist": [round(x, 2) for x in hist],
               "pctile": round(float(np.mean([x < cur for x in hist]) * 100), 0) if len(hist) >= 3 else None,
               "bvps": round(bvps, 2)}
    return m, pos


def zigzag(close, thr):
    """Fiyatın en az `thr` (oran) dönüş yaptığı onaylı tepe/dipler: [(tarih, fiyat, 'peak'|'trough')]."""
    v = close.to_numpy(float)
    idx = close.index
    piv, mode = [], None
    lo_i = hi_i = ext = 0
    for i in range(1, len(v)):
        if mode is None:
            if v[i] < v[lo_i]:
                lo_i = i
            if v[i] > v[hi_i]:
                hi_i = i
            if v[i] >= v[lo_i] * (1 + thr):
                piv.append((lo_i, "trough"))
                mode, ext = "up", i
            elif v[i] <= v[hi_i] * (1 - thr):
                piv.append((hi_i, "peak"))
                mode, ext = "down", i
        elif mode == "up":
            if v[i] > v[ext]:
                ext = i
            elif v[i] <= v[ext] * (1 - thr):
                piv.append((ext, "peak"))
                mode, ext = "down", i
        else:
            if v[i] < v[ext]:
                ext = i
            elif v[i] >= v[ext] * (1 + thr):
                piv.append((ext, "trough"))
                mode, ext = "up", i
    return [(idx[i], float(v[i]), k) for i, k in piv]


def _fy_end(an, fy):
    """Mali yıl sonu tarihi (yaklaşık): analistin FY0 sonu + yıl farkı."""
    end0 = (an or {}).get("fy0_end")
    fy0 = (an or {}).get("fy0")
    try:
        if end0 and fy0:
            return pd.Timestamp(end0) + pd.DateOffset(years=int(fy) - int(fy0))
    except Exception:
        pass
    return pd.Timestamp(year=int(fy), month=12, day=31)


def cycle_timing(px_long, f, an, today=None):
    """Döngünün neresindeyiz, sıradaki tepe/dip ne zaman olabilir.

    İki bağımsız tahmin birleştirilir:
      1) Fiyat döngüsü — uzun geçmişteki tepe/dip aralarının medyan süresi (zigzag).
      2) Kâr döngüsü — analist EPS büyüme patikası, marjın kendi aralığındaki yeri ve tahmin revizyonları.
    Fiyat genelde kâr dönüşünden 3–9 ay önce döner.
    """
    if px_long is None or len(px_long) < 400:
        return None
    c = px_long["Close"].astype(float)
    try:
        c.index = c.index.tz_localize(None)
    except (TypeError, AttributeError):
        pass
    w = c.resample("W-FRI").last().dropna()
    if len(w) < 104:
        return None
    today = pd.Timestamp(today or w.index[-1])
    vol = float(w.pct_change().std() * np.sqrt(52))
    thr = float(min(0.45, max(0.25, 1.1 * vol)))
    piv = zigzag(w, thr)
    out = {"thr": round(thr * 100), "pivots": [(str(pd.Timestamp(t).date()), round(p, 2), k) for t, p, k in piv],
           "evidence": []}
    ups = [(piv[i + 1][0] - piv[i][0]).days for i in range(len(piv) - 1)
           if piv[i][2] == "trough" and piv[i + 1][2] == "peak"]
    downs = [(piv[i + 1][0] - piv[i][0]).days for i in range(len(piv) - 1)
             if piv[i][2] == "peak" and piv[i + 1][2] == "trough"]
    out["n_cycles"] = min(len(ups), len(downs))
    out["med_up_days"] = int(np.median(ups)) if ups else None
    out["med_down_days"] = int(np.median(downs)) if downs else None
    # şu anki bacak
    leg, last = None, None
    if piv:
        last = piv[-1]
        leg = "up" if last[2] == "trough" else "down"
        out["last_pivot"] = {"date": str(pd.Timestamp(last[0]).date()), "price": round(last[1], 2), "kind": last[2]}
        out["elapsed_days"] = int((today - pd.Timestamp(last[0])).days)
    out["leg"] = leg
    durs = ups if leg == "up" else downs
    win_px = None
    if last is not None and durs:
        med = float(np.median(durs))
        lo, hi = (float(np.percentile(durs, 25)), float(np.percentile(durs, 75))) if len(durs) >= 3 \
            else (med * 0.7, med * 1.3)
        if hi - lo < 90:
            half = max(45.0, 0.15 * med)
            lo, hi = med - half, med + half
        t0 = pd.Timestamp(last[0])
        a, b = t0 + pd.Timedelta(days=lo), t0 + pd.Timedelta(days=hi)
        if b < today:          # ortalamayı aşmış: önümüzdeki aylarda
            a, b = today, today + pd.Timedelta(days=max(90, (hi - lo) / 2))
        elif a < today:
            a = today
        win_px = (a, b)
        out["progress"] = round(out["elapsed_days"] / med, 2) if med else None
        out["evidence"].append(
            "Price cycle: %s leg since %s (%d weeks). Past %s legs lasted a median %d weeks (%d cycles found, "
            "swings of %d%%+)." % ("up" if leg == "up" else "down", out["last_pivot"]["date"],
                                   out["elapsed_days"] // 7, "up" if leg == "up" else "down", int(med // 7),
                                   len(durs), out["thr"]))
    # kâr döngüsü
    fys = (an or {}).get("fy") or []
    g0 = fys[0].get("growth") if fys else None
    g1 = fys[1].get("growth") if len(fys) > 1 else None
    fy0 = fys[0]["fy"] if fys else None
    e_turn = None
    if g0 is not None and fy0:
        if g0 > 0 and g1 is not None and g1 <= 0:
            e_turn = ("peak", fy0)
        elif g0 > 0 and g1 is not None and g1 < g0:
            e_turn = ("peak", fy0 + 1 if g1 < max(15.0, g0 / 2) else fy0 + 2)
        elif g0 > 0:
            e_turn = ("peak", fy0 + 2)
        elif g1 is not None and g1 > 0:
            e_turn = ("trough", fy0)
        else:
            e_turn = ("trough", fy0 + 1)
        out["evidence"].append("Analyst EPS growth: FY%s %s%s." % (
            fy0, ("+" if g0 >= 0 else "") + fmt_num(g0, 0) + "%",
            (", FY%s %s" % (fy0 + 1, ("+" if g1 >= 0 else "") + fmt_num(g1, 0) + "%")) if g1 is not None else ""))
    om = [x for x in (f or {}).get("op_m", []) if _ok(x)]
    mpos = None
    if len(om) >= 3:
        lo_m, hi_m = min(om), max(om)
        mpos = (om[-1] - lo_m) / (hi_m - lo_m) * 100 if hi_m > lo_m else 50.0
        out["margin_pos"] = round(mpos)
        out["evidence"].append("Operating margin %s%% is at %d%% of its %d-year range (%s%% – %s%%)." % (
            fmt_num(om[-1], 1), round(mpos), len(om), fmt_num(lo_m, 1), fmt_num(hi_m, 1)))
    rv = (an or {}).get("revisions") or {}
    r1 = rv.get("+1y", rv.get("0y"))
    if _ok(r1):
        out["revision_90d"] = round(r1, 1)
        out["evidence"].append("Next-year EPS estimate revised %s%s%% over 90 days." % (
            "+" if r1 >= 0 else "−", fmt_num(abs(r1), 1)))
    win_e = None
    if e_turn:
        end = _fy_end(an, e_turn[1])
        win_e = (end - pd.DateOffset(months=9), end - pd.DateOffset(months=3))
        if win_e[1] < today:
            win_e = (today, today + pd.DateOffset(months=6))
        elif win_e[0] < today:
            win_e = (today, win_e[1])
        out["earnings_turn"] = {"kind": e_turn[0], "fy": int(e_turn[1])}
    # aşama
    prog = out.get("progress")
    e_rising = g0 is not None and g0 > 0 and (g1 is None or g1 > 0)
    late = (mpos is not None and mpos >= 80) or (g0 is not None and g1 is not None and 0 < g1 < g0 / 2) \
        or (_ok(r1) and r1 < -5 and (g0 or 0) > 0) or (prog is not None and prog >= 0.85)
    if leg == "up" or (leg is None and (g0 or 0) > 0):
        phase = "Late upswing" if late else ("Early upswing" if (prog is not None and prog < 0.4 and
                                                                   (mpos is None or mpos < 50)) else "Mid upswing")
        nxt = "peak"
    elif e_rising and (prog is None or prog < 0.5):
        phase = "Early downswing — price leading earnings"
        nxt = "trough"
        out["evidence"].append("The price has turned down while analysts still expect earnings growth — "
                               "markets usually start pricing an earnings peak 6–12 months ahead.")
    else:
        phase = "Bottoming" if ((prog is not None and prog >= 0.6) or (g1 is not None and g1 > 0)) else "Downswing"
        nxt = "trough"
    out["phase"], out["next_turn"] = phase, nxt
    # pencereleri birleştir (fiyat penceresi kâr dönüşüyle aynı türdeyse)
    wins = [w_ for w_ in (win_px, win_e if (e_turn and e_turn[0] == nxt) else None) if w_]
    if wins:
        if len(wins) == 2:
            a, b = max(wins[0][0], wins[1][0]), min(wins[0][1], wins[1][1])
            out["agree"] = a <= b
        else:
            a, b = wins[0]
        if out.get("agree", True):     # örtüşmüyorsa tek tarih uydurmuyoruz — iki pencere ayrı gösterilir
            out["window"] = (str(pd.Timestamp(a).date()), str(pd.Timestamp(b).date()))
    out["window_price"] = tuple(str(pd.Timestamp(x).date()) for x in win_px) if win_px else None
    out["window_earnings"] = tuple(str(pd.Timestamp(x).date()) for x in win_e) if win_e else None
    n_sig = sum(1 for x in (win_px, win_e) if x) + (1 if mpos is not None else 0) + (1 if _ok(r1) else 0)
    out["confidence"] = "medium" if (n_sig >= 3 and out.get("agree", True) and out["n_cycles"] >= 2) else "low"
    return out


# ---------------------------------------------------------------- 2) defansif
def dividend_stats(divs, px, today=None):
    """Hisse başı temettü geçmişi: son 12 ay, yıllık büyüme, art arda artış, verim bandı."""
    if divs is None or len(divs) == 0:
        return None
    s = pd.Series(divs).astype(float)
    try:
        s.index = pd.DatetimeIndex(s.index).tz_localize(None)
    except (TypeError, AttributeError):
        s.index = pd.DatetimeIndex(s.index)
    s = s[s > 0]
    if s.empty:
        return None
    today = pd.Timestamp(today or pd.Timestamp.today().normalize())
    d0 = float(s[s.index > today - pd.Timedelta(days=365)].sum())
    annual = s.groupby(s.index.year).sum()
    annual = annual[annual.index < today.year]
    cagr5 = NAN
    if len(annual) >= 3:
        a = annual.tail(6)
        k = len(a) - 1
        if a.iloc[0] > 0 and k > 0:
            cagr5 = ((a.iloc[-1] / a.iloc[0]) ** (1 / k) - 1) * 100
    raises = int(sum(1 for i in range(1, len(annual)) if annual.iloc[i] > annual.iloc[i - 1] * 1.001))
    out = {"d0": round(d0, 4), "cagr5": round(cagr5, 2) if _ok(cagr5) else NAN, "years": int(len(annual)),
           "raises": raises, "annual": {int(k): round(float(v), 4) for k, v in annual.tail(10).items()}}
    if px is not None and len(px) > 36:          # v5.33: auch Monatsbalken (Chart-API-Ausweichweg), vorher > 300 Tage
        c = px["Close"].astype(float)
        try:
            c.index = c.index.tz_localize(None)
        except (TypeError, AttributeError):
            pass
        w = c.resample("W-FRI").last().dropna()
        cum = s.cumsum()
        ttm = []
        for t, p in w.items():
            got = cum[cum.index <= t]
            old = cum[cum.index <= t - pd.Timedelta(days=365)]
            dd = (got.iloc[-1] if len(got) else 0.0) - (old.iloc[-1] if len(old) else 0.0)
            ttm.append(dd / p * 100 if p > 0 else NAN)
        ys = pd.Series(ttm, index=w.index, dtype=float)
        if len(ys):
            ys = ys[ys.index >= ys.index[0] + pd.Timedelta(days=365)]
        ys = ys[ys > 1e-6]                          # v5.33: Rundungsreste (Summe 0 ≠ 0.0) zählen nicht als Rendite
        # v5.32: nach einer Dividendenpause > ~1 Jahr (z. B. Apple 1996–2012) zählt nur die aktuelle Phase — sonst
        # verbindet der Chart die Lücke mit einer erfundenen Linie und alte Renditen verzerren die Zonen
        if len(ys) > 1:
            gap = ys.index.to_series().diff() > pd.Timedelta(days=400)
            if gap.any():
                since = ys.index[gap.to_numpy().nonzero()[0][-1]]
                ys = ys[ys.index >= since + pd.Timedelta(days=360)]     # erstes Jahr: 12-Monats-Summe noch unvollständig
                out["y_since"] = ys.index[0] if len(ys) else since
        span = (ys.index[-1] - ys.index[0]).days if len(ys) > 1 else 0
        if len(ys) > 52 or (len(ys) >= 24 and span >= 730):     # wöchentlich > 1 Jahr, monatlich ≥ 2 Jahre
            out["yield_series"] = ys
            out["y_now"] = round(float(ys.iloc[-1]), 2)
            out["y_med"] = round(float(ys.median()), 2)
            out["y_p25"] = round(float(ys.quantile(0.25)), 2)
            out["y_p75"] = round(float(ys.quantile(0.75)), 2)
    return out


def ddm_two_stage(d0, g1, ke, years=5, g2=G_TERM):
    if not (_ok(d0) and d0 > 0 and _ok(ke)):
        return NAN
    k = max(ke, g2 + 1.5) / 100.0
    g1_, g2_ = g1 / 100.0, g2 / 100.0
    pv, dv = 0.0, d0
    for t in range(1, years + 1):
        dv *= 1 + g1_
        pv += dv / (1 + k) ** t
    tv = dv * (1 + g2_) / (k - g2_)
    return pv + tv / (1 + k) ** years


def _trend(xs, n=2):
    """Son n yılın ortalaması − önceki n yılın ortalaması."""
    v = [x for x in xs if _ok(x)]
    if len(v) < 3:
        return NAN
    n = min(n, len(v) // 2) or 1
    return float(np.mean(v[-n:]) - np.mean(v[-2 * n:-n]))


def _row_check(name, value, state, note=""):
    return {"name": name, "value": value, "state": state, "note": note}


def defensive_models(f, r, an, d, divst, band, ke, wacc, price):
    ms, checks = [], []
    sh = _shares(f, d)
    eps_g = (an or {}).get("growth_0y", NAN)
    if not _ok(eps_g):
        eps_g = (r or {}).get("eps_cagr", NAN)
    if divst and _ok(divst.get("d0")) and divst["d0"] > 0:
        dg = divst.get("cagr5")
        parts = [x for x in (dg, eps_g) if _ok(x)]
        g1 = float(min(10.0, max(0.0, np.mean(parts)))) if parts else 4.0
        d0 = divst["d0"]
        ms.append(_method("ddm", "Dividend discount (2-stage)", ddm_two_stage(d0, g1, ke + 1.0),
                          ddm_two_stage(d0, g1, ke), ddm_two_stage(d0, g1, ke - 1.0),
                          "Dividend %s/share growing %s%%/yr for 5 years, then %s%%; cost of equity %s%% (±1 pt)"
                          % (fmt_num(d0, 2), fmt_num(g1, 1), fmt_num(G_TERM, 1), fmt_num(ke, 1)), 0.30))
        if divst.get("y_med"):
            ms.append(_method("yield", "Dividend yield vs own history", d0 / (divst["y_p75"] / 100),
                              d0 / (divst["y_med"] / 100), d0 / (divst["y_p25"] / 100),
                              "Price at which today's dividend would yield its historical median %s%% "
                              "(range %s%% – %s%%)" % (fmt_num(divst["y_med"], 2), fmt_num(divst["y_p25"], 2),
                                                       fmt_num(divst["y_p75"], 2)), 0.20))
    fe = NAN
    fys = (an or {}).get("fy") or []
    if fys and _ok(fys[0].get("avg")):
        fe = fys[0]["avg"]
    elif _ok((d or {}).get("eps")):
        fe = d["eps"]
    if band and _ok(fe) and fe > 0:
        ms.append(_method("pe_hist", "P/E vs own history", fe * band["low"], fe * band["median"], fe * band["high"],
                          "Forward EPS %s × historical P/E %sx (10th–90th pct %sx – %sx)" % (
                              fmt_num(fe, 2), fmt_num(band["median"], 1), fmt_num(band["low"], 1),
                              fmt_num(band["high"], 1)), 0.25))
    if f:
        fcf, nd = _last_ok(f["fcf"]), _last_ok(f["net_debt"])
        g = (r or {}).get("rev_cagr", NAN)
        g = float(min(8.0, max(0.0, g))) if _ok(g) else 3.0
        if _ok(fcf) and fcf > 0 and _ok(sh):
            v = [(dcf(fcf, sh, g, 10, w, G_TERM, nd if _ok(nd) else 0.0) or {}).get("value", NAN)
                 for w in (wacc + 1, wacc, wacc - 1)]
            ms.append(_method("dcf", "Free-cash-flow DCF", v[0], v[1], v[2],
                              "FCF %s growing %s%% fading to %s%%, WACC %s%% (±1 pt)" % (
                                  _bn(fcf), fmt_num(g, 1), fmt_num(G_TERM, 1), fmt_num(wacc, 1)), 0.25))
    # kontroller: temettünün yanında büyüme, marj ve kâr
    if f:
        ry = (r or {}).get("rev_yoy") or []
        rt = _trend(ry)
        last_g = _last_ok(ry)
        checks.append(_row_check("Revenue growth", "%s%% last yr" % fmt_num(last_g, 1) if _ok(last_g) else "—",
                                 "good" if (_ok(rt) and rt > 0.5) else "bad" if (_ok(rt) and rt < -2) else "flat",
                                 ("accelerating (%s pts)" % fmt_num(rt, 1)) if (_ok(rt) and rt > 0.5) else
                                 ("slowing (%s pts)" % fmt_num(rt, 1)) if (_ok(rt) and rt < -0.5) else "steady"))
        ey = (r or {}).get("eps_yoy") or []
        et = _trend(ey)
        checks.append(_row_check("EPS growth", "%s%% last yr" % fmt_num(_last_ok(ey), 1) if _ok(_last_ok(ey)) else "—",
                                 "good" if (_ok(et) and et > 0.5) else "bad" if (_ok(et) and et < -3) else "flat",
                                 (("analysts expect %s%% this year" % fmt_num(eps_g, 1)) if _ok(eps_g) else "")))
        for key, lab in (("gross_m", "Gross margin"), ("op_m", "Operating margin"), ("net_m", "Net margin")):
            v = [x for x in f[key] if _ok(x)]
            if len(v) >= 2:
                ch = v[-1] - v[0]
                checks.append(_row_check(lab, "%s%%" % fmt_num(v[-1], 1),
                                         "good" if ch > 0.5 else "bad" if ch < -1.5 else "flat",
                                         "%s%s pts over %d yrs" % ("+" if ch >= 0 else "−", fmt_num(abs(ch), 1),
                                                                   len(v) - 1)))
        ni = [x for x in f["net_income"] if _ok(x)]
        if len(ni) >= 3:
            up = sum(1 for i in range(1, len(ni)) if ni[i] >= ni[i - 1])
            checks.append(_row_check("Earnings consistency", "%d/%d yrs up" % (up, len(ni) - 1),
                                     "good" if up >= len(ni) - 2 else "bad" if up <= (len(ni) - 1) / 2 else "flat",
                                     "net income rose year over year"))
        dp, nil, fcfl = _last_ok(f["dividends_paid"]), _last_ok(f["net_income"]), _last_ok(f["fcf"])
        if _ok(dp) and dp != 0 and _ok(nil) and nil > 0:
            pr = abs(dp) / nil * 100
            checks.append(_row_check("Payout ratio", "%s%%" % fmt_num(pr, 0),
                                     "good" if pr <= 65 else "bad" if pr > 90 else "flat",
                                     "dividends ÷ net income"))
            if _ok(fcfl) and fcfl > 0:
                cv = fcfl / abs(dp)
                checks.append(_row_check("Dividend cover (FCF)", "%sx" % fmt_num(cv, 2),
                                         "good" if cv >= 1.3 else "bad" if cv < 1 else "flat",
                                         "free cash flow ÷ dividends"))
        nde = (r or {}).get("net_debt_ebitda", NAN)
        if _ok(nde):
            checks.append(_row_check("Net debt / EBITDA", "%sx" % fmt_num(nde, 2),
                                     "good" if nde < 2 else "bad" if nde > 3.5 else "flat", ""))
    if divst:
        if _ok(divst.get("cagr5")):
            checks.append(_row_check("Dividend growth", "%s%%/yr" % fmt_num(divst["cagr5"], 1),
                                     "good" if divst["cagr5"] >= 4 else "bad" if divst["cagr5"] < 0 else "flat",
                                     "raised in %d of %d years" % (divst["raises"], max(1, divst["years"] - 1))))
    return ms, checks


def _bn(x):
    if not _ok(x):
        return "—"
    a = abs(x)
    for dv, s_ in ((1e12, "T"), (1e9, "B"), (1e6, "M")):
        if a >= dv:
            return ("−" if x < 0 else "") + fmt_num(a / dv, 1) + s_
    return fmt_num(x, 0)


# ---------------------------------------------------------------- 3) büyüme teknolojisi
def target_margin_dcf(rev0, g0, m0, m_t, wacc, shares, net_debt=0.0, years=10, g_term=G_TERM, m_year=7, dil=0.0):
    """Ciro azalan hızla büyür, serbest nakit akışı marjı hedef marja yaklaşır, WACC ile iskonto edilir."""
    if not (_ok(rev0) and rev0 > 0 and _ok(shares) and shares > 0 and _ok(wacc)):
        return None
    w = max(wacc, g_term + 2.0) / 100.0
    g0 = float(min(100.0, max(-20.0, g0 if _ok(g0) else 10.0)))
    m0 = float(min(60.0, max(-80.0, m0 if _ok(m0) else 0.0)))
    rev, pv, rows, fcf = float(rev0), 0.0, [], 0.0
    for k in range(1, years + 1):
        gk = g0 + (g_term - g0) * (k - 1) / max(1, years - 1)
        rev *= 1 + gk / 100.0
        mk = m0 + (m_t - m0) * min(1.0, k / float(m_year))
        fcf = rev * mk / 100.0
        pv += fcf / (1 + w) ** k
        rows.append({"k": k, "rev": rev, "growth": gk, "margin": mk, "fcf": fcf})
    tv = fcf * (1 + g_term / 100.0) / (w - g_term / 100.0) if fcf > 0 else 0.0
    pv += tv / (1 + w) ** years
    eq = pv - (net_debt if _ok(net_debt) else 0.0)
    sh = shares * (1 + max(0.0, dil) / 100.0) ** 5
    return {"value": eq / sh, "rows": rows, "tv_share": (tv / (1 + w) ** years) / pv * 100 if pv > 0 else NAN}


def reverse_target_dcf(price, rev0, m0, m_t, wacc, shares, net_debt=0.0, dil=0.0):
    if not (_ok(price) and price > 0):
        return None
    fn = lambda g: (target_margin_dcf(rev0, g, m0, m_t, wacc, shares, net_debt, dil=dil) or {}).get("value", NAN)  # noqa
    lo, hi = -15.0, 100.0
    vlo, vhi = fn(lo), fn(hi)
    if not (_ok(vlo) and _ok(vhi)):
        return None
    if price >= vhi:
        return {"growth": hi, "capped": "above"}
    if price <= vlo:
        return {"growth": lo, "capped": "below"}
    for _ in range(60):
        mid = (lo + hi) / 2
        if fn(mid) < price:
            lo = mid
        else:
            hi = mid
    return {"growth": round((lo + hi) / 2, 1), "capped": None}


def ev_sales_regression(sym, vals, peers, rev0, net_debt, shares):
    """Rakiplerde EV/Satış ~ ciro büyümesi doğrusu; bu şirketin büyümesine düşen çarpan."""
    pts = []
    for t in peers:
        v = (vals or {}).get(t) or {}
        if _ok(v.get("ev_sales")) and _ok(v.get("rev_growth")) and 0 < v["ev_sales"] < 80:
            pts.append((float(v["rev_growth"]), float(v["ev_sales"])))
    me = (vals or {}).get(sym) or {}
    g = me.get("rev_growth")
    if len(pts) < 3 or not _ok(g) or not (_ok(rev0) and rev0 > 0 and _ok(shares) and shares > 0):
        return None
    xs, ys = np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
    if np.ptp(xs) < 1e-6:
        return None
    b, a = np.polyfit(xs, ys, 1)
    resid = float(np.std(ys - (a + b * xs)))
    evs = max(0.3, a + b * g)
    nd = net_debt if _ok(net_debt) else 0.0
    px = lambda m: (m * rev0 - nd) / shares   # noqa: E731
    return {"ev_sales": round(evs, 2), "slope": round(b, 3), "n": len(pts), "growth": round(g, 1),
            "method": _method("evs", "EV/Sales vs growth (peers)", px(max(0.2, evs - resid)), px(evs),
                              px(evs + resid),
                              "Peer line: EV/Sales = %s + %s × growth (%d peers) → %sx at %s%% growth" % (
                                  fmt_num(a, 2), fmt_num(b, 3), len(pts), fmt_num(evs, 2), fmt_num(g, 1)), 0.30)}


def growth_models(sym, f, r, an, d, vals, peers, wacc, price):
    ms, checks, extra = [], [], {}
    if not f:
        return ms, checks, extra
    sh = _shares(f, d)
    rev0, nd = _last_ok(f["revenue"]), _last_ok(f["net_debt"])
    m0 = _last_ok(f["fcf_m"])
    g0 = (an or {}).get("rev_growth_0y", NAN)
    if not _ok(g0):
        g0 = _last_ok((r or {}).get("rev_yoy") or [])
    if not _ok(g0):
        g0 = (r or {}).get("rev_cagr", NAN)
    ind = str((d or {}).get("industry") or "").lower()
    m_t = _TARGET_FCF_M.get(ind, 20.0)
    if _ok(m0) and m0 > m_t:
        m_t = float(min(40.0, m0))
    sc = (r or {}).get("share_chg", NAN)
    dil = float(min(4.0, max(0.0, sc / max(1, f["n"] - 1)))) if _ok(sc) else 0.0
    if _ok(rev0) and _ok(sh):
        # v4.4: "Target-margin DCF" yöntemi (ve fiyatın ima ettiği büyüme metni) kullanıcı isteğiyle kaldırıldı;
        # büyüme tipinde değer artık rakiplere göre EV/Satış doğrusundan gelir.
        reg = ev_sales_regression(sym, vals, peers, rev0, nd, sh)
        if reg and reg["method"]:
            ms.append(reg["method"])
            extra["evs"] = reg
    # kontroller
    gl = _last_ok((r or {}).get("rev_yoy") or [])
    r40 = (gl if _ok(gl) else 0) + (m0 if _ok(m0) else 0)
    if _ok(gl) and _ok(m0):
        checks.append(_row_check("Rule of 40", fmt_num(r40, 0), "good" if r40 >= 40 else "bad" if r40 < 25 else "flat",
                                 "revenue growth %s%% (last FY) + FCF margin %s%%" % (fmt_num(gl, 1), fmt_num(m0, 1))))
    rt = _trend((r or {}).get("rev_yoy") or [])
    if _ok(rt):
        checks.append(_row_check("Growth trend", "%s%s pts" % ("+" if rt >= 0 else "−", fmt_num(abs(rt), 1)),
                                 "good" if rt > 0 else "bad" if rt < -8 else "flat", "recent vs earlier revenue growth"))
    gm = [x for x in f["gross_m"] if _ok(x)]
    if gm:
        checks.append(_row_check("Gross margin", "%s%%" % fmt_num(gm[-1], 1),
                                 "good" if gm[-1] >= 60 else "bad" if gm[-1] < 35 else "flat",
                                 "high gross margin leaves room for scale"))
    rd = [x / v * 100 for x, v in zip(f["rnd"], f["revenue"]) if _ok(x) and _ok(v) and v > 0]
    if rd:
        checks.append(_row_check("R&D intensity", "%s%%" % fmt_num(rd[-1], 1), "flat", "of revenue"))
    sbc = [x / v * 100 for x, v in zip(f["sbc"], f["revenue"]) if _ok(x) and _ok(v) and v > 0]
    if sbc:
        checks.append(_row_check("Stock comp", "%s%%" % fmt_num(sbc[-1], 1),
                                 "good" if sbc[-1] < 8 else "bad" if sbc[-1] > 20 else "flat", "of revenue"))
    if dil:
        checks.append(_row_check("Share dilution", "%s%%/yr" % fmt_num(dil, 1), "bad" if dil > 2 else "flat", ""))
    cash = _last_ok(f["cash"])
    fcf = _last_ok(f["fcf"])
    if _ok(fcf) and fcf < 0 and _ok(cash):
        run = cash / -fcf
        checks.append(_row_check("Cash runway", "%s yrs" % fmt_num(run, 1), "good" if run >= 3 else "bad" if run < 1.5
                                 else "flat", "cash ÷ annual cash burn"))
    checks += recurring_checks(f)
    return ms, checks, extra


def recurring_checks(f):
    """Abonelik/tekrarlayan gelir göstergesi: ertelenmiş gelir (peşin tahsil edilen abonelik ve bakım)."""
    out = []
    if not f:
        return out
    dr = [((a if _ok(a) else 0.0) + (b if _ok(b) else 0.0)) if (_ok(a) or _ok(b)) else NAN
          for a, b in zip(f["deferred_rev"], f["deferred_rev_nc"])]
    ratio = [x / v * 100 for x, v in zip(dr, f["revenue"]) if _ok(x) and _ok(v) and v > 0]
    if ratio:
        g = cagr([x for x in dr if _ok(x)])
        rg = cagr(f["revenue"])
        note = "deferred revenue %s" % _bn(_last_ok(dr))
        if _ok(g):
            note += ", growing %s%%/yr%s" % (fmt_num(g, 1), (" vs revenue %s%%" % fmt_num(rg, 1)) if _ok(rg) else "")
        out.append(_row_check("Recurring revenue (proxy)", "%s%% of revenue" % fmt_num(ratio[-1], 1),
                              "good" if ratio[-1] >= 15 else "flat", note))
    return out


# ---------------------------------------------------------------- 4) sermaye yoğun & donanım
def roic_series(f, tax=21.0):
    out = []
    for oi, e, dbt, c in zip(f["op_income"], f["equity"], f["debt"], f["cash"]):
        ic = (e if _ok(e) else NAN) + (dbt if _ok(dbt) else 0.0) - (c if _ok(c) else 0.0)
        out.append(oi * (1 - tax / 100) / ic * 100 if (_ok(oi) and _ok(ic) and ic > 0) else NAN)
    return out


def eva_value(ic, roic, wacc, growth, years=10, keep=0.0):
    """Değer = yatırılmış sermaye + ekonomik kârın (ROIC − WACC) bugünkü değeri.
    keep: 10. yılda kalan fark payı (0 = tamamen erir)."""
    if not (_ok(ic) and ic > 0 and _ok(roic) and _ok(wacc)):
        return NAN
    w = wacc / 100.0
    spread0 = (roic - wacc) / 100.0
    g = max(-0.05, min(0.25, (growth if _ok(growth) else 3.0) / 100.0))
    cap, pv = float(ic), 0.0
    for t in range(1, years + 1):
        sp = spread0 * (1 - (1 - keep) * (t - 1) / max(1, years - 1))
        pv += sp * cap / (1 + w) ** t
        gt = g + (G_TERM / 100.0 - g) * (t - 1) / max(1, years - 1)
        cap *= 1 + gt
    if keep > 0:
        sp_end = spread0 * keep
        pv += sp_end * cap / max(1e-6, w - G_TERM / 100.0) / (1 + w) ** years
    return ic + pv


def hist_ev_ebitda(f, px):
    out = []
    for dt, s_, nd, eb in zip(f["dates"], f["shares"], f["net_debt"], f["ebitda"]):
        p = _year_end_price(px, dt)
        if _ok(p) and _ok(s_) and _ok(eb) and eb > 0:
            out.append((p * s_ + (nd if _ok(nd) else 0.0)) / eb)
    return out


def capital_models(f, r, d, pm, px, wacc, price, an=None):
    ms, checks, extra = [], [], {}
    if not f:
        return ms, checks, extra
    sh = _shares(f, d)
    nd = _last_ok(f["net_debt"])
    nd0 = nd if _ok(nd) else 0.0
    eb = _last_ok(f["ebitda"])
    # 1) FD/FAVÖK — rakip medyanı ve kendi geçmişi
    hist = hist_ev_ebitda(f, px)
    extra["hist_ev_ebitda"] = hist
    peer_m = (pm or {}).get("ev_ebitda", NAN)
    own_m = _med(hist) if len(hist) >= 2 else NAN
    cands = [x for x in (peer_m, own_m) if _ok(x) and 2 < x < 150]
    if _ok(eb) and eb > 0 and _ok(sh) and cands:
        mid = float(np.mean(cands))
        lo, hi = min(cands + [mid * 0.85]), max(cands + [mid * 1.15])
        ev2px = lambda m: (m * eb - nd0) / sh   # noqa: E731
        ms.append(_method("eveb", "EV/EBITDA (peers + own history)", ev2px(lo), ev2px(mid), ev2px(hi),
                          "EBITDA %s × %sx (peer median %s, own median %s)" % (
                              _bn(eb), fmt_num(mid, 1), (fmt_num(peer_m, 1) + "x") if _ok(peer_m) else "—",
                              (fmt_num(own_m, 1) + "x") if _ok(own_m) else "—"), 0.35))
    # 2) ROIC − WACC (ekonomik kâr)
    roics = roic_series(f)
    extra["roic"] = roics
    ro = _med(roics[-3:]) if any(_ok(x) for x in roics) else NAN
    eq, dbt, c = _last_ok(f["equity"]), _last_ok(f["debt"]), _last_ok(f["cash"])
    ic = (eq if _ok(eq) else NAN) + (dbt if _ok(dbt) else 0.0) - (c if _ok(c) else 0.0)
    g = (an or {}).get("rev_growth_0y", NAN)
    if not _ok(g):
        g = (r or {}).get("rev_cagr", NAN)
    g = float(min(40.0, max(-10.0, g))) if _ok(g) else NAN
    # v5.49: ROIC ≤ 0 (Aufbau- / Verlustphase) würde Anlaufverluste 10 Jahre fortschreiben → Modell entfällt
    if _ok(ic) and ic > 0 and _ok(ro) and ro > 0 and _ok(sh):
        to_px = lambda v: (v - nd0) / sh if _ok(v) else NAN   # noqa: E731
        ms.append(_method("eva", "ROIC vs WACC (economic profit)",
                          to_px(eva_value(ic, ro, wacc, g)), to_px(eva_value(ic, ro, wacc, g, keep=0.25)),
                          to_px(eva_value(ic, ro, wacc, g, keep=0.5)),
                          "Invested capital %s growing %s%%, ROIC %s%% vs WACC %s%%; a quarter of the excess "
                          "return persists after 10 yrs (low: none, high: half)" % (
                              _bn(ic), fmt_num(g if _ok(g) else 3.0, 1), fmt_num(ro, 1), fmt_num(wacc, 1)), 0.25))
        extra["ic"], extra["roic_now"] = ic, ro
    # 3) Sahip kazancı DCF (bakım yatırımı ≈ amortisman)
    ocf, cx, da = _last_ok(f["ocf"]), _last_ok(f["capex"]), _last_ok(f["da"])
    if _ok(ocf) and _ok(cx):
        maint = min(abs(cx), da) if _ok(da) else abs(cx)
        oe = ocf - maint
        extra["owner"] = {"ocf": ocf, "maint": maint, "growth_capex": abs(cx) - maint, "oe": oe}
        gg = float(min(40.0, max(0.0, g))) if _ok(g) else 4.0
        if oe > 0 and _ok(sh):
            v = [(dcf(oe, sh, gx, 10, wx, G_TERM, nd0) or {}).get("value", NAN)
                 for gx, wx in ((gg * 0.6, wacc + 1), (gg, wacc), (gg * 1.3, wacc - 1))]
            ms.append(_method("owner", "Owner-earnings DCF", v[0], v[1], v[2],
                              "Operating cash flow %s − maintenance capex %s (≈ depreciation) = %s; growth %s%%, "
                              "WACC %s%%" % (_bn(ocf), _bn(maint), _bn(oe), fmt_num(gg, 1), fmt_num(wacc, 1)), 0.25))
    # kontroller — borç, kâr/borç büyümesi, süreklilik
    nde = [_d(n_, e_) for n_, e_ in zip(f["net_debt"], f["ebitda"])]
    nde_ok = [x for x in nde if _ok(x)]
    if nde_ok:
        tr_ = nde_ok[-1] - nde_ok[0] if len(nde_ok) >= 2 else 0
        checks.append(_row_check("Net debt / EBITDA", "%sx" % fmt_num(nde_ok[-1], 2),
                                 "good" if nde_ok[-1] < 1.5 else "bad" if nde_ok[-1] > 3 else "flat",
                                 ("%s%s over %d yrs" % ("+" if tr_ >= 0 else "−", fmt_num(abs(tr_), 2), len(nde_ok) - 1))
                                 if len(nde_ok) >= 2 else ""))
    de = (r or {}).get("debt_equity", NAN)
    if _ok(de):
        checks.append(_row_check("Debt / equity", "%sx" % fmt_num(de, 2),
                                 "good" if de < 0.6 else "bad" if de > 1.5 else "flat", ""))
    ic_ = (r or {}).get("interest_cover", NAN)
    if _ok(ic_):
        checks.append(_row_check("Interest coverage", "%sx" % fmt_num(ic_, 1),
                                 "good" if ic_ >= 8 else "bad" if ic_ < 3 else "flat", "EBIT ÷ interest"))
    gd, ge, gn = cagr(f["debt"]), cagr(f["ebitda"]), cagr(f["net_income"])
    if _ok(ge) or _ok(gn):
        prof = ge if _ok(ge) else gn
        if _ok(gd):
            st_ = "good" if prof >= gd else "bad" if prof < gd - 5 else "flat"
            checks.append(_row_check("Profit vs debt growth", "%s%% vs %s%%/yr" % (fmt_num(prof, 1), fmt_num(gd, 1)),
                                     st_, "EBITDA growth vs total-debt growth"))
        else:
            checks.append(_row_check("Profit vs debt growth", "%s%%/yr" % fmt_num(prof, 1), "flat",
                                     "EBITDA growth (debt history missing)"))
    fp = [x for x in f["fcf"] if _ok(x)]
    if fp:
        k = sum(1 for x in fp if x > 0)
        checks.append(_row_check("Free cash flow consistency", "%d/%d yrs positive" % (k, len(fp)),
                                 "good" if k == len(fp) else "bad" if k <= len(fp) / 2 else "flat", ""))
    em = [_d(e, v) * 100 for e, v in zip(f["ebitda"], f["revenue"])]
    em = [x for x in em if _ok(x)]
    if len(em) >= 3:
        sd = float(np.std(em))
        checks.append(_row_check("EBITDA margin stability", "%s%% ± %s" % (fmt_num(em[-1], 1), fmt_num(sd, 1)),
                                 "good" if sd < 4 else "bad" if sd > 10 else "flat", "std. dev. across years"))
    cxr = [abs(x) / v * 100 for x, v in zip(f["capex"], f["revenue"]) if _ok(x) and _ok(v) and v > 0]
    if cxr:
        checks.append(_row_check("Capex intensity", "%s%% of revenue" % fmt_num(cxr[-1], 1),
                                 "flat", "avg %s%%" % fmt_num(float(np.mean(cxr)), 1)))
    if _ok(ro):
        checks.append(_row_check("ROIC vs WACC", "%s%% vs %s%%" % (fmt_num(ro, 1), fmt_num(wacc, 1)),
                                 "good" if ro > wacc + 2 else "bad" if ro < wacc else "flat", "value created per dollar"))
    checks += recurring_checks(f)
    return ms, checks, extra


def cyclical_checks(f, r, timing, pbpos):
    out = []
    if timing:
        if timing.get("margin_pos") is not None:
            mp = timing["margin_pos"]
            out.append(_row_check("Margin vs own range", "%d%% of range" % mp,
                                  "bad" if mp >= 80 else "good" if mp <= 30 else "flat",
                                  "high = earnings near a cyclical peak"))
        if timing.get("revision_90d") is not None:
            rv = timing["revision_90d"]
            out.append(_row_check("Estimate revisions (90d)", "%s%s%%" % ("+" if rv >= 0 else "−", fmt_num(abs(rv), 1)),
                                  "good" if rv > 2 else "bad" if rv < -2 else "flat", "next-year EPS"))
    if pbpos and pbpos.get("pctile") is not None:
        out.append(_row_check("P/B vs own history", "%sx (%dth pct)" % (fmt_num(pbpos["current"], 2), pbpos["pctile"]),
                              "bad" if pbpos["pctile"] >= 80 else "good" if pbpos["pctile"] <= 25 else "flat",
                              "cyclicals tend to bottom near low P/B"))
    if f:
        nde = (r or {}).get("net_debt_ebitda", NAN)
        if _ok(nde):
            out.append(_row_check("Net debt / EBITDA", "%sx" % fmt_num(nde, 2),
                                  "good" if nde < 1.5 else "bad" if nde > 3 else "flat",
                                  "debt must survive the downturn"))
        neg = sum(1 for e in f["eps"] if _ok(e) and e < 0)
        out.append(_row_check("Loss years", "%d of %d" % (neg, f["n"]), "bad" if neg else "good", ""))
    return out


# ======================================================================
# v3.7 — yarım mum hacmi · fiyat boşlukları (gap) · grafik indikatörlerinin değerlendirmesi
# ======================================================================
def bar_progress(df, now=None):
    """Son mumun ne kadarı tamamlandı (0–1]. Ay başında aylık mumun hacmi 'ortalamanın 0,1 katı'
    görünmesin diye hacim bu orana bölünerek tahmin edilir. Bilinmiyorsa 1."""
    try:
        idx = pd.DatetimeIndex(df.index)
        if len(idx) < 3:
            return 1.0
        last = idx[-1]
        tz = last.tz
        now = pd.Timestamp.now(tz="America/New_York") if now is None else pd.Timestamp(now)
        if now.tzinfo is None:
            now = now.tz_localize("America/New_York")
        nl = now.tz_convert(tz).tz_localize(None) if tz is not None else now.tz_convert("America/New_York").tz_localize(None)
        lastn = last.tz_localize(None) if tz is not None else last
        step = float(pd.Series(idx[-12:]).diff().dt.total_seconds().median() or 0) / 86400
        today = nl.normalize()
        if step >= 25:                                   # aylık (etiket ay sonu)
            m0 = lastn.to_period("M").start_time
            m1 = lastn.to_period("M").end_time.normalize()
            if today > m1 or today < m0:
                return 1.0
            tot = max(1, len(pd.bdate_range(m0, m1)))
            done = len(pd.bdate_range(m0, today))
            return float(min(1.0, max(0.05, done / tot)))
        if step >= 5:                                    # haftalık (etiket cuma)
            w0 = (lastn - pd.Timedelta(days=lastn.weekday())).normalize()
            w1 = w0 + pd.Timedelta(days=4)
            if today > w1 or today < w0:
                return 1.0
            done = len(pd.bdate_range(w0, today))
            return float(min(1.0, max(0.05, done / 5)))
        if step >= 0.9:                                  # günlük: seans içindeyse
            ny = now.tz_convert("America/New_York").tz_localize(None)
            if lastn.normalize() != ny.normalize() or ny.weekday() > 4:
                return 1.0
            o = ny.normalize() + pd.Timedelta(hours=9, minutes=30)
            mins = (ny - o).total_seconds() / 60
            if mins <= 0 or mins >= 390:
                return 1.0
            return float(max(0.05, mins / 390))
    except Exception:
        return 1.0
    return 1.0


def vol_ratio(df, n=20):
    """(son mum hacmi / önceki n mumun ortalaması, tamamlanma oranı). Yarım mum orana göre büyütülür."""
    v = pd.to_numeric(df["Volume"], errors="coerce").astype(float)
    if len(v) < n + 1 or float(v.tail(n + 1).sum()) <= 0:
        return float("nan"), 1.0
    base = float(v.iloc[-n - 1:-1].mean())
    frac = bar_progress(df)
    last = float(v.iloc[-1]) / frac
    return (last / base if base > 0 else float("nan")), frac


def price_gaps(df, lookback=260, min_pct=0.25, max_n=8):
    """Doldurulmamış fiyat boşlukları. Yukarı boşluk (bugünkü dip > dünkü tepe) fiyatın altında kalırsa
    destek, aşağı boşluk direnç olur. Sonradan kısmen dolan boşluk daralır, tamamen dolan silinir.
    Döner: [{lo, hi, kind: sup|res, dir: up|down, i, date, pct (boyut %), dist (fiyata uzaklık %)}]"""
    d = df.tail(int(lookback) + 1)
    n = len(d)
    if n < 5:
        return []
    H, L = d["High"].to_numpy(float), d["Low"].to_numpy(float)
    px = float(d["Close"].iloc[-1])
    out = []
    for i in range(1, n):
        if L[i] > H[i - 1] * (1 + min_pct / 100):
            lo, hi, dirn = H[i - 1], L[i], "up"
        elif H[i] < L[i - 1] * (1 - min_pct / 100):
            lo, hi, dirn = H[i], L[i - 1], "down"
        else:
            continue
        # sonraki barlar boşluğu ne kadar doldurdu?
        for j in range(i + 1, n):
            if dirn == "up":
                if L[j] < hi:
                    hi = max(lo, L[j])
            else:
                if H[j] > lo:
                    lo = min(hi, H[j])
            if hi - lo <= max(1e-9, px * 0.0005):
                break
        if hi - lo <= max(1e-9, px * 0.0005) or hi <= lo:
            continue
        mid = (lo + hi) / 2
        out.append({"lo": float(lo), "hi": float(hi), "dir": dirn, "kind": "sup" if mid < px else "res",
                    "i": int(i + (len(df) - n)), "date": d.index[i],
                    "pct": float((hi - lo) / lo * 100), "dist": float((mid / px - 1) * 100)})
    out.sort(key=lambda g: abs(g["dist"]))
    return out[:int(max_n)]


TF_KIND_NAME = {"intraday": "intraday trading", "swing": "swing trading", "position": "position trading"}


def tf_kind(tf):
    t = str(tf or "1d")
    if t in ("1m", "5m", "15m", "30m", "1h"):
        return "intraday"
    if t in ("1wk", "1mo"):
        return "position"
    return "swing"


def _ib_row(name, value, sig, note, src="chart"):
    return {"name": name, "value": value, "sig": int(sig), "note": note, "src": src}


def _slope_word(s, n=5):
    s = pd.to_numeric(s, errors="coerce").dropna()
    if len(s) <= n:
        return 0.0
    a, b = float(s.iloc[-1]), float(s.iloc[-1 - n])
    return (a / b - 1) * 100 if b else 0.0


def _ma_row(df, s, label, src):
    px = float(df["Close"].iloc[-1])
    v = _last(s)
    if not _ok(v):
        return None
    sl = _slope_word(s)
    d = (px / v - 1) * 100
    if px > v and sl >= 0:
        sig, note = 1, "price %s%% above, average rising" % _f(d, 1)
    elif px < v and sl <= 0:
        sig, note = -1, "price %s%% below, average falling" % _f(abs(d), 1)
    elif px > v:
        sig, note = 0, "price above (%s%%) but the average is still falling" % _f(d, 1)
    else:
        sig, note = 0, "price below (%s%%) but the average is still rising" % _f(abs(d), 1)
    return _ib_row(label, _f(v), sig, note, src)


def _rsi_row(df, n=14, ob=70, os_=30, src="chart"):
    r = rsi(df["Close"], n)
    v = _last(r)
    if not _ok(v):
        return None
    up = _slope_word(r, 3) > 0
    if v >= ob:
        sig, note = -1, "overbought (>%s) — pullback risk" % _f(ob, 0)
    elif v <= os_:
        sig, note = 1, "oversold (<%s) — bounce potential" % _f(os_, 0)
    elif v >= 50:
        sig, note = (1 if up else 0), "bullish half (>50), %s" % ("rising" if up else "flattening")
    else:
        sig, note = (-1 if not up else 0), "bearish half (<50), %s" % ("rising" if up else "falling")
    return _ib_row("RSI (%d)" % n, _f(v, 1), sig, note, src)


def _macd_row(df, f=12, s=26, sg=9, src="chart"):
    line, sig_, hist = macd(df["Close"], f, s, sg)
    mv, sv, hv = _last(line), _last(sig_), _last(hist)
    if not (_ok(mv) and _ok(sv)):
        return None
    hp = float(hist.dropna().iloc[-2]) if hist.dropna().shape[0] > 1 else hv
    grow = abs(hv) > abs(hp)
    if mv > sv:
        sig = 1
        note = "line above signal%s, %s zero" % (", histogram growing" if grow else ", histogram shrinking",
                                                 "above" if mv > 0 else "below")
    else:
        sig = -1
        note = "line below signal%s, %s zero" % (", histogram growing" if grow else ", histogram shrinking",
                                                 "above" if mv > 0 else "below")
    return _ib_row("MACD (%d, %d, %d)" % (f, s, sg), _f(mv), sig, note, src)


def _stoch_row(df, k=14, d=3, sm=3, ob=80, os_=20, src="chart"):
    kk, dd = stoch(df, k, d, sm)
    kv, dv = _last(kk), _last(dd)
    if not _ok(kv):
        return None
    if kv >= ob:
        sig, note = -1, "overbought (>%s)%s" % (_f(ob, 0), ", %K turning below %D" if _ok(dv) and kv < dv else "")
    elif kv <= os_:
        sig, note = 1, "oversold (<%s)%s" % (_f(os_, 0), ", %K turning above %D" if _ok(dv) and kv > dv else "")
    elif _ok(dv):
        sig, note = (1, "%K above %D") if kv > dv else (-1, "%K below %D")
    else:
        sig, note = 0, "mid-range"
    return _ib_row("Stochastic (%d, %d, %d)" % (k, d, sm), _f(kv, 1), sig, note, src)


def _boll_row(df, n=20, k=2.0, src="chart"):
    up, mid, lo = bollinger(df["Close"], n, k)
    u, m, l_ = _last(up), _last(mid), _last(lo)
    if not (_ok(u) and _ok(l_)) or u <= l_:
        return None
    px = float(df["Close"].iloc[-1])
    pb = (px - l_) / (u - l_)
    bw = ((up - lo) / mid.replace(0, np.nan)).dropna()
    squeeze = len(bw) > 60 and float(bw.iloc[-1]) <= float(bw.tail(120).quantile(0.12))
    mup = _slope_word(mid) >= 0
    if pb > 1:
        sig, note = -1, "closed above the upper band — stretched"
    elif pb < 0:
        sig, note = 1, "closed below the lower band — stretched to the downside"
    elif pb >= 0.5:
        sig, note = (1 if mup else 0), "upper half (%%B %s)%s" % (_f(pb * 100, 0), ", basis rising" if mup else
                                                                 ", basis falling")
    else:
        sig, note = (-1 if not mup else 0), "lower half (%%B %s)%s" % (_f(pb * 100, 0), ", basis falling"
                                                                      if not mup else ", basis rising")
    if squeeze:
        note += " · squeeze: bands at their narrowest — breakout setup"
    return _ib_row("Bollinger (%d, %s)" % (n, _f(k, 1)), "%B " + _f(pb * 100, 0), sig, note, src)


def _dir_row(name, line, dirn, df, src="chart", what="line"):
    v, dv = _last(line), _last(dirn)
    if not _ok(v) or not _ok(dv):
        return None
    px = float(df["Close"].iloc[-1])
    dser = pd.to_numeric(dirn, errors="coerce").dropna()
    flips = dser.ne(dser.shift()).cumsum()
    age = int((flips == flips.iloc[-1]).sum()) if len(flips) else 0
    if dv > 0:
        return _ib_row(name, _f(v), 1, "uptrend for %d bars · %s %s%% below price" % (age, what, _f((1 - v / px) * 100, 1)),
                       src)
    return _ib_row(name, _f(v), -1, "downtrend for %d bars · %s %s%% above price" % (age, what, _f((v / px - 1) * 100, 1)),
                   src)


def _adx_row(df, n=14, src="auto"):
    a, p, m = adx(df, n)
    av, pv, mv = _last(a), _last(p), _last(m)
    if not _ok(av):
        return None
    if av < 20:
        return _ib_row("ADX (%d)" % n, _f(av, 1), 0, "below 20 — no real trend, range conditions", src)
    side = pv > mv
    return _ib_row("ADX (%d)" % n, _f(av, 1), 1 if side else -1,
                   "%s trend (%s), +DI %s −DI" % ("strong" if av >= 25 else "developing",
                                                  "up" if side else "down", ">" if side else "<"), src)


def _vol_row(df, src="chart"):
    rv, frac = vol_ratio(df, 20)
    if not _ok(rv):
        return None
    up = float(df["Close"].iloc[-1]) >= float(df["Open"].iloc[-1])
    pace = " (pace, bar %s%% complete)" % _f(frac * 100, 0) if frac < 0.97 else ""
    if rv >= 1.5:
        sig = 1 if up else -1
        note = "heavy volume on a %s bar%s" % ("up" if up else "down", pace)
    elif rv >= 0.8:
        sig, note = 0, "around average%s" % pace
    else:
        sig, note = 0, "below average — weak confirmation%s" % pace
    return _ib_row("Volume vs 20-bar avg", _f(rv, 2) + "x", sig, note, src)


def _atr_row(df, n=14, src="chart"):
    a = atr(df, n)
    v = _last(a)
    if not _ok(v):
        return None
    px = float(df["Close"].iloc[-1])
    avg = float(a.tail(50).mean())
    trend = "rising" if v > avg * 1.1 else "falling" if v < avg * 0.9 else "steady"
    return _ib_row("ATR (%d)" % n, _f(v), 0, "%s%% of price, volatility %s — size stops with it" % (_f(v / px * 100, 1), trend),
                   src)


def _wt_row(df, n1=10, n2=21, ob=60, os_=-60, src="chart"):
    a, b = wavetrend(df, n1, n2)
    av, bv = _last(a), _last(b)
    if not _ok(av):
        return None
    if av >= ob:
        sig, note = -1, "overbought (>%s)" % _f(ob, 0)
    elif av <= os_:
        sig, note = 1, "oversold (<%s)" % _f(os_, 0)
    elif _ok(bv):
        sig, note = (1, "fast line above signal") if av > bv else (-1, "fast line below signal")
    else:
        sig, note = 0, "mid-range"
    return _ib_row("WaveTrend (%d, %d)" % (n1, n2), _f(av, 1), sig, note, src)


def _nw_row(df, h=8.0, mult=3.0, src="chart"):
    up, lo, mid = nadaraya_watson(df["Close"], h, mult)
    u, l_, m = _last(up), _last(lo), _last(mid)
    if not (_ok(u) and _ok(l_)):
        return None
    px = float(df["Close"].iloc[-1])
    if px > u:
        sig, note = -1, "above the upper envelope — stretched"
    elif px < l_:
        sig, note = 1, "below the lower envelope — stretched to the downside"
    else:
        rising = _slope_word(mid, 3) >= 0
        sig, note = 0, "inside the envelope, centre line %s" % ("rising" if rising else "falling")
    return _ib_row("Nadaraya-Watson", _f(m), sig, note, src)


def _zones_row(df, z, src="chart"):
    zones = ranked_sr_zones(df, z.get("lookback", 300), z.get("left", 8), z.get("right", 8),
                            z.get("merge", 0.6), z.get("max", 8))
    if not zones:
        return None
    px = float(df["Close"].iloc[-1])
    sup = [x for x in zones if (x["lo"] + x["hi"]) / 2 < px]
    res = [x for x in zones if (x["lo"] + x["hi"]) / 2 >= px]
    s = max(sup, key=lambda x: x["hi"]) if sup else None
    r = min(res, key=lambda x: x["lo"]) if res else None
    ds = (px / s["hi"] - 1) * 100 if s else None
    dr = (r["lo"] / px - 1) * 100 if r else None
    if s and (s["lo"] <= px <= s["hi"] * 1.015):
        return _ib_row("Ranked S/R", _f(s["hi"]), 1, "sitting on support (%s%% strength)" % s["pct"], src)
    if r and (r["lo"] * 0.985 <= px <= r["hi"]):
        return _ib_row("Ranked S/R", _f(r["lo"]), -1, "pressing into resistance (%s%% strength)" % r["pct"], src)
    bits = []
    if s:
        bits.append("support %s (−%s%%)" % (_f(s["hi"]), _f(ds, 1)))
    if r:
        bits.append("resistance %s (+%s%%)" % (_f(r["lo"]), _f(dr, 1)))
    sig = 0
    if ds is not None and dr is not None:
        sig = 1 if dr > ds * 2 else -1 if ds > dr * 2 else 0
    return _ib_row("Ranked S/R", _f((s or r)["hi"] if s else r["lo"]), sig, " · ".join(bits), src)


def _div_row(df, dcfg, src="chart"):
    srcn = dcfg.get("src", "rsi")
    osc = {"rsi": lambda: rsi(df["Close"], 14), "macd": lambda: macd(df["Close"])[0],
           "wt": lambda: wavetrend(df)[0]}.get(srcn, lambda: rsi(df["Close"], 14))()
    dv = divergences(df, osc, dcfg.get("left", 5), dcfg.get("right", 5), hidden=dcfg.get("hidden", True))
    n = len(df)
    recent = [x for x in dv if n - 1 - x["i2"] <= 15]
    if not recent:
        return _ib_row("Divergence (%s)" % srcn.upper(), "—", 0, "no divergence in the last 15 bars", src)
    x = recent[0]
    name, side = DIV_KINDS.get(x["kind"], ("Divergence", "bull"))
    return _ib_row("Divergence (%s)" % srcn.upper(), "%d bars ago" % (n - 1 - x["i2"]), 1 if side == "bull" else -1,
                   name.lower(), src)


def _vwap_row(df, src="auto"):
    try:
        idx = pd.DatetimeIndex(df.index)
        day = idx.normalize()
        last_day = day[-1]
        d = df[day == last_day]
        tp = (d["High"] + d["Low"] + d["Close"]) / 3
        vv = d["Volume"].astype(float)
        if float(vv.sum()) <= 0:
            return None
        vw = float((tp * vv).sum() / vv.sum())
    except Exception:
        return None
    px = float(df["Close"].iloc[-1])
    d_ = (px / vw - 1) * 100
    return _ib_row("VWAP (session)", _f(vw), 1 if px > vw else -1,
                   "price %s%% %s session VWAP" % (_f(abs(d_), 1), "above" if px > vw else "below"), src)


# zaman dilimine göre otomatik set: ne değerlendiriliyorsa ona uygun göstergeler
AUTO_SETS = {
    "intraday": ["ema9", "ema21", "vwap", "rsi14", "stoch", "macd", "boll", "vol"],
    "swing": ["rsi14", "macd", "stoch", "boll", "adx", "sma20", "sma50", "sma200", "sup", "vol"],
    "position": ["sma10", "sma40", "rsi14", "macd", "adx", "boll", "vol"],
}


def indicator_board(df, cfg=None, tf="1d", defaults=None):
    """Grafikte açık olan her göstergeyi kendi ayarlarıyla değerlendirir. Kullanıcı varsayılanların
    dışında hiçbir şey eklemediyse zaman dilimine uygun bir set (AUTO_SETS) de eklenir.
    Döner: {rows, buy, sell, neutral, score, label, auto (bool), kind}"""
    cfg = cfg or {}
    defaults = defaults or {}
    rows, have = [], set()

    def add(r, key):
        if r is not None and key not in have:
            rows.append(r)
            have.add(key)

    on = lambda k: bool((cfg.get(k) or {}).get("on"))  # noqa: E731
    if on("sma"):
        for p in (cfg["sma"].get("ps") or []):
            add(_ma_row(df, sma(df["Close"], int(p)), "SMA %d" % int(p), "chart"), "sma%d" % int(p))
    if on("boll"):
        b = cfg["boll"]
        add(_boll_row(df, b.get("n", 20), b.get("k", 2.0)), "boll")
    if on("sup"):
        line, dirn = supertrend(df, cfg["sup"].get("n", 10), cfg["sup"].get("mult", 3.0))
        add(_dir_row("Supertrend (%d, %s)" % (cfg["sup"].get("n", 10), _f(cfg["sup"].get("mult", 3.0), 1)),
                     line, dirn, df), "sup")
    if on("vidya"):
        v = cfg["vidya"]
        vv, _, _, vd, _ = vidya(df, v.get("len", 10), v.get("mom", 20), v.get("mult", 2.0))
        add(_dir_row("VIDYA (%d)" % v.get("len", 10), vv, vd, df, what="average"), "vidya")
    if on("vstop"):
        v = cfg["vstop"]
        line, dirn = volatility_stop(df, v.get("n", 20), v.get("mult", 2.0))
        add(_dir_row("Volatility Stop (%d, %s)" % (v.get("n", 20), _f(v.get("mult", 2.0), 1)), line, dirn, df,
                     what="stop"), "vstop")
    if on("nw"):
        add(_nw_row(df, cfg["nw"].get("h", 8.0), cfg["nw"].get("mult", 3.0)), "nw")
    if on("zones"):
        add(_zones_row(df, cfg["zones"]), "zones")
    if on("rsi"):
        r = cfg["rsi"]
        add(_rsi_row(df, int(r.get("len", 14)), r.get("ob", 70), r.get("os", 30)), "rsi%d" % int(r.get("len", 14)))
    if on("macd"):
        m = cfg["macd"]
        add(_macd_row(df, int(m.get("f", 12)), int(m.get("s", 26)), int(m.get("sig", 9))), "macd")
    if on("stoch"):
        s = cfg["stoch"]
        add(_stoch_row(df, int(s.get("k", 14)), int(s.get("d", 3)), int(s.get("smooth", 3)), s.get("ob", 80),
                       s.get("os", 20)), "stoch")
    if on("wt"):
        w = cfg["wt"]
        add(_wt_row(df, int(w.get("n1", 10)), int(w.get("n2", 21)), w.get("ob", 60), w.get("os", -60)), "wt")
    if on("atr"):
        add(_atr_row(df, int(cfg["atr"].get("n", 14))), "atr")
    if on("div"):
        add(_div_row(df, cfg["div"]), "div")
    if on("vol"):
        add(_vol_row(df), "vol")
    # kullanıcı varsayılanların dışında bir şey açtı mı?
    added = [k for k, v in cfg.items() if isinstance(v, dict) and v.get("on") and
             not (defaults.get(k) or {}).get("on")]
    kind = tf_kind(tf)
    auto = not added
    if auto:
        for key in AUTO_SETS[kind]:
            if key in have:
                continue
            if key.startswith("sma"):
                p = int(key[3:])
                add(_ma_row(df, sma(df["Close"], p), "SMA %d" % p, "auto"), key)
            elif key.startswith("ema"):
                p = int(key[3:])
                add(_ma_row(df, ema(df["Close"], p), "EMA %d" % p, "auto"), key)
            elif key == "rsi14":
                add(_rsi_row(df, 14, src="auto"), key)
            elif key == "macd":
                add(_macd_row(df, src="auto"), key)
            elif key == "stoch":
                add(_stoch_row(df, src="auto"), key)
            elif key == "boll":
                add(_boll_row(df, src="auto"), key)
            elif key == "adx":
                add(_adx_row(df, src="auto"), key)
            elif key == "sup":
                line, dirn = supertrend(df, 10, 3.0)
                add(_dir_row("Supertrend (10, 3.0)", line, dirn, df, src="auto"), key)
            elif key == "vwap":
                add(_vwap_row(df), key)
            elif key == "vol":
                add(_vol_row(df, src="auto"), key)
    score = sum(r["sig"] for r in rows)
    buy = sum(1 for r in rows if r["sig"] > 0)
    sell = sum(1 for r in rows if r["sig"] < 0)
    n = max(1, len(rows))
    ratio = score / n
    label = ("Strong Buy" if ratio >= 0.5 else "Buy" if ratio >= 0.15 else "Strong Sell" if ratio <= -0.5 else
             "Sell" if ratio <= -0.15 else "Neutral")
    return {"rows": rows, "buy": buy, "sell": sell, "neutral": len(rows) - buy - sell, "score": score,
            "label": label, "auto": auto, "kind": kind, "added": added}


# ======================================================================
# v3.8 — Çeyrek çeyrek patika: raporlanan / analist / model (yıllık tahminden dağıtılan)
# ======================================================================
Q_SRC_NAME = {"reported": "Reported", "analyst": "Analyst estimate", "model": "Model estimate"}


def _q_ends(fy_end):
    fy_end = pd.Timestamp(fy_end).normalize()
    return [fy_end - pd.DateOffset(months=3 * (4 - q)) for q in (1, 2, 3, 4)]


def _spread(rem, m, last):
    """Kalan yıllık EPS'i m çeyreğe dağıt: son bilinen çeyrekten geometrik bir eğimle (toplam tam tutar)."""
    if m <= 0:
        return [], None
    if not (_ok(last) and last > 0 and _ok(rem) and rem > 0):
        return [rem / m] * m, None

    def tot(r):
        return sum(last * r ** j for j in range(1, m + 1))
    lo, hi = 0.05, 20.0
    if tot(lo) > rem or tot(hi) < rem:
        return [rem / m] * m, None
    for _ in range(60):
        mid = (lo + hi) / 2
        if tot(mid) < rem:
            lo = mid
        else:
            hi = mid
    r = (lo + hi) / 2
    return [last * r ** j for j in range(1, m + 1)], (r - 1) * 100


def merge_quarters(qd, fq):
    """v5.62: Yahoo-Quartale (get_quarterly) um gemeldete Quartale aus fiscal_quarters (SEC 10-Q / 10-K, Q4 abgeleitet)
    ergänzen — fehlende EPS / Umsätze werden gefüllt, fehlende Quartale angehängt (`sec` = True)."""
    qd = dict(qd or {})
    rows = [dict(r) for r in (qd.get("q") or [])]
    added = 0
    for fy in sorted(fq or {}):
        for q in fq[fy].get("quarters") or []:
            if q.get("src") != "reported":
                continue
            eps, rev = q.get("eps"), q.get("revenue")
            if not (_ok(eps) or _ok(rev)):
                continue
            e = pd.Timestamp(q["end"])
            m = next((r for r in rows if abs((pd.Timestamp(r["end"]) - e).days) <= 25), None)
            if m is None:
                rows.append({"end": e, "eps": float(eps) if _ok(eps) else NAN,
                             "eps_gaap": float(eps) if _ok(eps) else NAN, "rev": float(rev) if _ok(rev) else NAN,
                             "est": NAN, "surprise": NAN, "sec": True})
                added += 1
                continue
            if not _ok(m.get("eps")) and _ok(eps):
                m["eps"] = float(eps)
                m["gaap"] = True
            if not _ok(m.get("rev")) and _ok(rev):
                m["rev"] = float(rev)
    rows.sort(key=lambda r: pd.Timestamp(r["end"]))
    qd["q"] = rows
    if added and qd.get("src") != "real" and rows:
        qd["src"] = "real"
    return qd


def quarter_path(path, q=None, px=None):
    """Değer patikasının çeyrek kırılımı. Her mali yılın 4 çeyreği:
    * reported — şirketin açıkladığı EPS (Yahoo earnings_history; yoksa GAAP),
    * analyst  — sıradaki iki çeyrek için analist ortalaması (en düşük / en yüksek = kötümser / iyimser),
    * model    — kalan çeyrekler: o yılın EPS'inden (analist ya da model) bilinen çeyrekler çıkarılır,
                 kalan son bilinen çeyrekten başlayan düzgün bir QoQ eğimiyle dağıtılır (toplam = yıllık EPS).
    Değer = TTM EPS (son 4 çeyrek) × o tarihteki çarpan; 4. çeyrekte yıllık değerle aynıdır."""
    if not path:
        return None
    q = q or {}
    ends_fy = list(path["ends"])
    fy0 = path["fy0"]
    fy_list = [fy0 - 1] + [fy0 + k for k in range(len(ends_fy))]
    fy_end = {fy0 - 1: ends_fy[0] - pd.DateOffset(years=1)}
    fy_end.update({fy0 + k: e for k, e in enumerate(ends_fy)})
    totals = {key: {fy0 - 1: path["eps_last"]} for key in SCEN_KEYS}
    for key in SCEN_KEYS:
        for k, v in enumerate(path["eps_series"][key]):
            totals[key][fy0 + k] = v
    actual = [r for r in (q.get("q") or []) if _ok(r.get("eps"))]
    est = q.get("est") or {}
    slots = []
    for fy in fy_list:
        for qi, qe in enumerate(_q_ends(fy_end[fy]), start=1):
            slots.append({"fy": fy, "q": qi, "label": f"FY{fy} Q{qi}", "end": qe})
    # raporlanan çeyrekleri eşleştir
    for s in slots:
        m = next((r for r in actual if abs((pd.Timestamp(r["end"]) - s["end"]).days) <= 25), None)
        if m:
            s["src"] = "reported"
            s["eps"] = {key: float(m["eps"]) for key in SCEN_KEYS}
            s["rev"] = m.get("rev") if _ok(m.get("rev")) else None
            s["est_then"] = m.get("est") if _ok(m.get("est")) else None
            s["surprise"] = m.get("surprise") if _ok(m.get("surprise")) else None
            s["gaap"] = bool(m.get("gaap"))
    # analist çeyrekleri: son raporlanandan sonraki iki çeyrek
    last_rep = max([i for i, s in enumerate(slots) if s.get("src") == "reported"], default=None)
    if last_rep is None:
        today = pd.Timestamp.now().normalize()
        last_rep = max([i for i, s in enumerate(slots) if s["end"] < today - pd.Timedelta(days=40)], default=-1)
    for off, key_ in ((1, "0q"), (2, "+1q")):
        i = last_rep + off
        e = est.get(key_)
        if e and 0 <= i < len(slots) and not slots[i].get("src"):
            slots[i]["src"] = "analyst"
            slots[i]["eps"] = {"bear": e["low"], "base": e["avg"], "bull": e["high"]}
            slots[i]["n"] = e.get("n")
            slots[i]["rev"] = e.get("rev")
    # model çeyrekleri: yıl yıl, kronolojik
    for fy in fy_list:
        idx = [i for i, s in enumerate(slots) if s["fy"] == fy]
        unk = [i for i in idx if not slots[i].get("src")]
        if not unk:
            continue
        for i in unk:
            slots[i]["src"] = "model"
            slots[i].setdefault("eps", {})
        for key in SCEN_KEYS:
            known = sum(slots[i]["eps"][key] for i in idx if i not in unk)
            rem = totals[key].get(fy, float("nan")) - known
            # YoY: bilinmeyen çeyrek = geçen yılın aynı çeyreği × (kalan / geçen yılın o çeyreklerinin toplamı)
            ly = [slots[i - 4]["eps"].get(key) if i >= 4 else None for i in unk]
            ok_ly = all(_ok(v) and v > 0 for v in ly)
            if not _ok(rem):
                vals_, g_ = [float("nan")] * len(unk), None
            elif ok_ly and rem > 0:
                g = rem / sum(ly)
                vals_, g_ = [v * g for v in ly], (g - 1) * 100
            else:
                prev = [slots[j]["eps"][key] for j in range(min(unk)) if key in slots[j].get("eps", {})]
                vals_, _r = _spread(rem, len(unk), prev[-1] if prev else None)
                g_ = None
            for i, v in zip(unk, vals_):
                slots[i]["eps"][key] = float(v)
                if key == "base":
                    slots[i]["scale"] = g_
    # çarpan (yıl sonları arasında doğrusal), TTM, QoQ, YoY, değer
    m_ser = path["mult_series"]

    def mult_at(t, key):
        xs = [ends_fy[0] - pd.DateOffset(years=1)] + ends_fy
        ys = [m_ser[key][0]] + list(m_ser[key])
        if t <= xs[0]:
            return ys[0]
        for a in range(1, len(xs)):
            if t <= xs[a]:
                f_ = (t - xs[a - 1]).days / max(1, (xs[a] - xs[a - 1]).days)
                return ys[a - 1] + (ys[a] - ys[a - 1]) * f_
        return ys[-1]
    close = None
    if px is not None and len(px):
        close = px["Close"].astype(float).copy()
        try:
            close.index = close.index.tz_localize(None)
        except (TypeError, AttributeError):
            pass
    today = pd.Timestamp.now().normalize()
    for i, s in enumerate(slots):
        e = s["eps"]["base"]
        p_ = slots[i - 1]["eps"]["base"] if i else None
        y_ = slots[i - 4]["eps"]["base"] if i >= 4 else None
        s["qoq"] = (e / p_ - 1) * 100 if (_ok(e) and _ok(p_) and p_ > 0) else None
        s["yoy"] = (e / y_ - 1) * 100 if (_ok(e) and _ok(y_) and y_ > 0) else None
        if i >= 3:
            s["ttm"] = {key: sum(slots[j]["eps"][key] for j in range(i - 3, i + 1)) for key in SCEN_KEYS}
            s["value"] = {key: max(0.0, s["ttm"][key] * mult_at(s["end"], key)) for key in SCEN_KEYS}
            s["mult"] = mult_at(s["end"], "base")
        else:
            s["ttm"], s["value"], s["mult"] = None, None, None
        s["past"] = s["end"] < today
        if close is not None and s["past"]:
            c_ = close[close.index <= s["end"]]
            s["price"] = float(c_.iloc[-1]) if len(c_) else None
    # yıllık değerle tutarlılık: 4. çeyrek = yıllık değer (yıllık tavan uygulandıysa)
    for s in slots:
        if s["q"] == 4 and s["fy"] >= fy0 and s.get("value"):
            row = next((r for r in path["rows"] if r["fy"] == s["fy"]), None)
            if row and s["src"] != "reported":
                s["value"] = dict(row["value"])
    # döngüselde zirve: hiçbir gelecek çeyrek, zirve yılının 4. çeyreğini geçmez
    if path.get("cyclical"):
        pk = next((s for s in slots if s["fy"] == path["peak_fy"] and s["q"] == 4), None)
        if pk and pk.get("value"):
            for s in slots:
                if s is pk or not s.get("value") or s["src"] == "reported":
                    continue
                for key in SCEN_KEYS:
                    if s["value"][key] >= pk["value"][key]:
                        s["value"][key] = pk["value"][key] * 0.99
    by_fy = {fy: [s for s in slots if s["fy"] == fy] for fy in fy_list}
    return {"slots": slots, "by_fy": by_fy, "fy_list": fy_list, "fy_end": fy_end,
            "has_reported": any(s["src"] == "reported" for s in slots),
            "est": est, "next_date": q.get("next_date"), "src": q.get("src", "none")}


# ======================================================================
# v3.9 — Mali yıl → çeyrek finansallar (SEC dönemlerinden ya da Yahoo çeyreklerinden)
# ======================================================================
Q_METRICS = ["revenue", "gross", "op_income", "net_income", "eps", "ocf", "capex"]
Q_BS = ["assets", "equity", "cash", "debt"]          # v4.2: çeyrek sonu bilanço kalemleri


def _ts(x):
    t = pd.Timestamp(x)
    try:
        t = t.tz_localize(None)
    except (TypeError, AttributeError):
        pass
    return t.normalize()


def sec_fy_ends(series, ends=None, max_years=10):
    """v5.62: Geschäftsjahresenden aus SEC-Jahreszeiträumen (Umsatz / Nettogewinn / operatives Ergebnis) mit den
    vorhandenen Enden zusammenführen; ein SEC-Ende innerhalb von 20 Tagen eines vorhandenen gilt als dasselbe Jahr."""
    ends = sorted({_ts(e) for e in (ends or []) if e is not None})
    ser = series if isinstance(series, dict) else {}
    found = []
    for m in ("revenue", "net_income", "op_income"):
        for k in (ser.get(m) or {}):
            try:
                a_, b_ = _ts(k[0]), _ts(k[1])
            except Exception:
                continue
            if 340 <= (b_ - a_).days <= 380:
                found.append(b_)
    for e in sorted(set(found)):
        if not any(abs((e - x).days) <= 20 for x in ends):
            ends.append(e)
    ends = sorted(ends)
    if ends and max_years:
        last = ends[-1]
        ends = [e for e in ends if (last - e).days <= 366 * max_years]
    return ends


def fiscal_quarters(fy_ends, sec=None, yq=None, qest=None, cur_fy_end=None, max_years=10):
    """Her mali yıl için 4 çeyrek. Kaynak sırası: SEC (3 aylık dönem; yoksa yıl başından birikimli farkı;
    Q4 = yıllık − ilk 9 ay), Yahoo (son ~5 çeyrek). İçinde bulunulan mali yılda raporlanmamış çeyrekler
    analist beklentisiyle (EPS, ciro) 'expected' olarak işaretlenir.
    Döner: {fy: {"start", "end", "status", "quarters": [...], "src"}}"""
    sec_bs = (sec or {}).get("bs") or {}
    sec_via = (sec or {}).get("via") or "SEC 10-Q / 10-K"      # v5.28: ayna / Alpha Vantage kaynağı adıyla
    sec = (sec or {}).get("series") or {}
    yq = (yq or {}).get("series") or {}
    bs_sec = {m: {_ts(e): v for e, v in (sec_bs.get(m) or {}).items()} for m in Q_BS}
    ends = sorted({_ts(e) for e in fy_ends if e is not None})
    orig0 = list(ends) + ([_ts(cur_fy_end)] if cur_fy_end is not None else [])
    # v5.62 (Besitzer: mehr vergangene Jahre, z. B. IREN / CoreWeave): ältere Geschäftsjahre aus den SEC-Jahreszeiträumen
    #   (10-K / 20-F, 340–380 Tage) ergänzen — Yahoo liefert nur ~4 Jahre. Höchstens `max_years` Jahre insgesamt.
    ends = sec_fy_ends(sec, ends, max_years)
    if cur_fy_end is not None:
        ce = _ts(cur_fy_end)
        if not ends or ce > ends[-1] + pd.Timedelta(days=200):
            ends.append(ce)
    secp = {m: [(_ts(a), _ts(b), v) for (a, b), v in ser.items()] for m, ser in sec.items()}
    out = {}
    prev_end = None
    for fe in ends:
        fs = (prev_end + pd.Timedelta(days=1)) if prev_end is not None else (fe - pd.DateOffset(years=1) +
                                                                            pd.Timedelta(days=1))
        prev_end = fe
        qends = [fe - pd.DateOffset(months=3 * (4 - k)) for k in (1, 2, 3, 4)]
        qs = [{"q": k, "end": qends[k - 1], "src": None, "derived": set()} for k in (1, 2, 3, 4)]
        used_sec = used_yf = False
        for m in Q_METRICS:
            per = secp.get(m) or []
            direct, ytd, annual = {}, {}, None
            for a, b, v in per:
                d = (b - a).days
                if abs((b - fe).days) <= 12 and abs((a - fs).days) <= 12 and 340 <= d <= 380:
                    annual = v
                for k in (1, 2, 3, 4):
                    if abs((b - qends[k - 1]).days) <= 12:
                        if 75 <= d <= 105:
                            direct[k] = (v, b)
                        if k < 4 and abs((a - fs).days) <= 12 and d > 105:
                            ytd[k] = v
            vals = {}
            if m != "eps":
                cum = {0: 0.0}
                for k in (1, 2, 3):
                    if k in ytd:
                        cum[k] = ytd[k]
                    elif k in direct and (k - 1) in cum:
                        cum[k] = cum[k - 1] + direct[k][0]
                if annual is not None:
                    cum[4] = annual
                for k in (1, 2, 3, 4):
                    if k in direct and k < 4:
                        vals[k] = direct[k][0]
                    elif k in cum and (k - 1) in cum:
                        vals[k] = cum[k] - cum[k - 1]
                        if k == 4 or k not in direct:
                            qs[k - 1]["derived"].add(m)
                    elif k in direct:
                        vals[k] = direct[k][0]
            else:
                for k in (1, 2, 3):
                    if k in direct:
                        vals[k] = direct[k][0]
                if 4 in direct:
                    vals[4] = direct[4][0]
                elif annual is not None and all(k in vals for k in (1, 2, 3)):
                    vals[4] = annual - sum(vals[k] for k in (1, 2, 3))
                    qs[3]["derived"].add("eps")
            for k in (1, 2, 3, 4):
                if k in direct:
                    qs[k - 1]["end"] = direct[k][1]
            if vals:
                used_sec = True
            # Yahoo (3 aylık) — SEC'te olmayanlar için
            for k in (1, 2, 3, 4):
                if k in vals:
                    continue
                for e_, v in (yq.get(m) or {}).items():
                    if abs((_ts(e_) - qends[k - 1]).days) <= 20:
                        vals[k] = v
                        used_yf = True
                        break
            for k, v in vals.items():
                qs[k - 1][m] = float(abs(v) if m == "capex" else v)
        for q in qs:                         # bilanço: çeyrek sonu değeri (SEC; yoksa Yahoo)
            for m in Q_BS:
                v = next((x for e_, x in bs_sec[m].items() if abs((e_ - q["end"]).days) <= 12), None)
                if v is None:
                    v = next((x for e_, x in (yq.get(m) or {}).items() if abs((_ts(e_) - q["end"]).days) <= 20), None)
                    if v is not None:
                        used_yf = True
                else:
                    used_sec = True
                if v is not None:
                    q[m] = float(v)
            if _ok(q.get("debt")) and _ok(q.get("cash")):
                q["net_debt"] = q["debt"] - q["cash"]
        for q in qs:
            if any(m in q for m in Q_METRICS):
                q["src"] = "reported"
            r_ = q.get("revenue")
            if _ok(r_) and r_:
                for m, nm in (("gross", "gross_m"), ("op_income", "op_m"), ("net_income", "net_m")):
                    if _ok(q.get(m)):
                        q[nm] = q[m] / r_ * 100
            if _ok(q.get("ocf")):
                q["fcf"] = q["ocf"] - (q.get("capex") or 0.0)
                if _ok(r_) and r_:
                    q["fcf_m"] = q["fcf"] / r_ * 100
            q["derived"] = sorted(q["derived"])
        status = "in progress" if fe > pd.Timestamp.now().normalize() else "reported"
        out[int(fe.year)] = {"start": fs, "end": fe, "status": status, "quarters": qs,
                             "src": sec_via if used_sec else ("Yahoo Finance" if used_yf else None)}
    # içinde bulunulan yılda raporlanmamış çeyrekler: analist beklentisi
    est = qest or {}
    if out:
        cur = out[max(out)]
        if cur["status"] == "in progress":
            last = max([q["q"] for q in cur["quarters"] if q["src"] == "reported"], default=0)
            for off, key in ((1, "0q"), (2, "+1q")):
                k = last + off
                e = est.get(key)
                if e and k <= 4:
                    q = cur["quarters"][k - 1]
                    q["src"] = "expected"
                    q["eps"] = e.get("avg")
                    q["eps_range"] = (e.get("low"), e.get("high"))
                    q["n"] = e.get("n")
                    if e.get("rev"):
                        q["revenue"] = e["rev"]
            for q in cur["quarters"]:
                if q["src"] is None:
                    q["src"] = "no estimate"
    # v5.62: aus SEC ergänzte Jahre ohne ein einziges gemeldetes Quartal (z. B. 20-F-Jahre nur mit Jahreszahlen) nicht
    #   als leere Spalten zeigen — die Jahreswerte stehen in den Jahres-Charts (extend_annual)
    for fy in list(out):
        v_ = out[fy]
        try:
            e_ = _ts(v_.get("end"))
        except Exception:
            continue
        if not any(abs((e_ - o).days) <= 20 for o in orig0) and \
                not any(q.get("src") == "reported" for q in v_["quarters"]):
            del out[fy]
    # QoQ / YoY
    flat = [(fy, q) for fy in sorted(out) for q in out[fy]["quarters"]]
    for i, (fy, q) in enumerate(flat):
        for m in ("revenue", "eps", "net_income", "gross", "op_income", "ocf", "capex", "fcf",
                  "assets", "equity", "cash", "debt"):
            v = q.get(m)
            pv = flat[i - 1][1].get(m) if i else None
            yv = flat[i - 4][1].get(m) if i >= 4 else None
            q[m + "_qoq"] = (v / pv - 1) * 100 if (_ok(v) and _ok(pv) and pv > 0) else None
            q[m + "_yoy"] = (v / yv - 1) * 100 if (_ok(v) and _ok(yv) and yv > 0) else None
        for m in ("gross_m", "op_m", "net_m", "fcf_m", "net_debt"):     # puan / mutlak fark
            v = q.get(m)
            pv = flat[i - 1][1].get(m) if i else None
            yv = flat[i - 4][1].get(m) if i >= 4 else None
            q[m + "_qoq"] = (v - pv) if (_ok(v) and _ok(pv)) else None
            q[m + "_yoy"] = (v - yv) if (_ok(v) and _ok(yv)) else None
    return out


# ======================================================================
# v3.9 — Sürücü modeli: ciro büyümesi (yıl yıl) → marj → faiz / net borç → hisse sayısı → EPS, capex → FCF
#        Değer: F/K merceği (EPS × çarpan) ve FD/FAVÖK merceği ((EBIT × çarpan − net borç) / hisse)
# ======================================================================
LENSES = ["Blend", "P/E", "EV/EBIT"]


def _med_d(xs, default):
    v = [float(x) for x in xs if _ok(x)]
    return float(np.median(v)) if v else default


def hist_rev_drop(revs):
    """Raporlanan yıllık cirolarda zirveden dibe en büyük düşüş (%); hiç düşüş yoksa 0."""
    worst, peak = 0.0, None
    for r in revs or []:
        if not (_ok(r) and r > 0):
            continue
        peak = r if peak is None else max(peak, r)
        worst = max(worst, (1 - r / peak) * 100)
    return float(worst)


def hist_cagr(revs):
    """Raporlanan yıllık ciroların bileşik büyümesi (%/yıl); en az 3 yıl gerekir."""
    v = [r for r in revs or [] if _ok(r) and r > 0]
    if len(v) < 3:
        return None
    return float(((v[-1] / v[0]) ** (1.0 / (len(v) - 1)) - 1) * 100)


def driver_hist(f, an, b_wacc=None, rf=4.3, basis=None):
    """Sürücü modelinin başlangıç değerleri — yalnızca şirketin raporladığı rakamlardan.
    basis (mock_data.get_latest_basis): en son 10-Q / 10-K'dan son 12 ay ve son bilanço; verilirse marj,
    capex, amortisman, hisse sayısı ve net borç buradan alınır (yıllık tablo yerine). 'basis' alanı her
    girdinin değerini, dönemini ve kaynağını listeler."""
    if not f:
        return None
    n = f["n"]
    last = lambda k: next((f[k][i] for i in range(n - 1, -1, -1) if _ok(f[k][i])), float("nan"))  # noqa: E731
    rev = last("revenue")
    sh = last("shares")
    if not (_ok(rev) and rev > 0 and _ok(sh) and sh > 0):
        return None
    caps = [abs(c) / r for c, r in zip(f["capex"][-3:], f["revenue"][-3:]) if _ok(c) and _ok(r) and r > 0]
    das = [d / r for d, r in zip(f["da"][-3:], f["revenue"][-3:]) if _ok(d) and _ok(r) and r > 0]
    tax = _med_d([t for t in f.get("tax_rate", []) if _ok(t) and 0 <= t <= 0.5], 0.18)
    pay = []
    for i in range(max(0, n - 3), n):
        fc = f["fcf"][i]
        ret = abs(f["buyback"][i] if _ok(f["buyback"][i]) else 0) + abs(
            f["dividends_paid"][i] if _ok(f["dividends_paid"][i]) else 0)
        if _ok(fc) and fc > 0:
            pay.append(min(1.5, ret / fc))
    shs = [s_ for s_ in f["shares"] if _ok(s_) and s_ > 0]
    chg = (shs[-1] / shs[-2] - 1) * 100 if len(shs) >= 2 else 0.0
    revs = [r for r in f["revenue"] if _ok(r) and r > 0]
    g_rev = (revs[-1] / revs[-2] - 1) * 100 if len(revs) >= 2 else 5.0
    nd = last("net_debt")
    kd = (b_wacc or {}).get("kd") if b_wacc else None
    yrs = [str(y) for y in (f.get("years") or [])]
    fy_tag = f'fiscal year {yrs[-1]}' if yrs else "last fiscal year"
    ann = "annual report (company filing via Yahoo Finance)"
    out = {"rev_last": float(rev), "shares0": float(sh), "net_debt0": float(nd) if _ok(nd) else 0.0,
           "op_m_hist": [m for m in f["op_m"] if _ok(m)], "op_m_last": last("op_m"),
           "capex_pct": float(min(60.0, _med_d(caps, 0.05) * 100)), "da_pct": float(min(40.0, _med_d(das, 0.04) * 100)),
           "tax": float(tax * 100), "payout": float(min(100.0, max(0.0, _med_d(pay, 0.5) * 100))),
           "share_chg": float(max(-6.0, min(6.0, chg))), "g_rev_last": float(max(-50.0, min(150.0, g_rev))),
           "kd": float(kd if _ok(kd) else rf + 1.5), "rf": float(rf), "eps_last": last("eps"),
           "rev_hist": revs, "hist_years": yrs[-len(revs):] if yrs else []}
    rows = {"rev": ("Revenue (last fiscal year)", out["rev_last"], "money", fy_tag, ann),
            "opm": ("Operating margin", out["op_m_last"], "pct", fy_tag, ann),
            "capex": ("Capex as % of revenue", out["capex_pct"], "pct", "median of the last 3 fiscal years", ann),
            "da": ("Depreciation as % of revenue", out["da_pct"], "pct", "median of the last 3 fiscal years", ann),
            "shares": ("Diluted shares", out["shares0"], "num", fy_tag, ann),
            "nd": ("Net debt (− = net cash)", out["net_debt0"], "money", fy_tag, ann),
            "tax": ("Tax rate", out["tax"], "pct", "median of the reported years", ann),
            "chg": ("Share count change per year", out["share_chg"], "pct", "last two fiscal years", ann),
            "payout": ("Share of free cash flow paid out", out["payout"], "pct", "last 3 fiscal years", ann)}
    it = (basis or {}).get("items") or {}
    use = lambda k: it[k] if (k in it and _ok(it[k].get("val"))) else None  # noqa: E731
    rt, ot = use("rev_ttm"), use("op_ttm")
    if rt and rt["val"] > 0:
        out["rev_ttm"] = float(rt["val"])
        rows["rev_ttm"] = ("Revenue (last 12 months)", rt["val"], "money", rt["as_of"], rt["source"])
        if ot:
            out["op_m_last"] = float(ot["val"] / rt["val"] * 100)
            rows["opm"] = ("Operating margin", out["op_m_last"], "pct", ot["as_of"], ot["source"])
        ct, dt = use("capex_ttm"), use("da_ttm")
        if ct:
            out["capex_pct"] = float(min(60.0, abs(ct["val"]) / rt["val"] * 100))
            rows["capex"] = ("Capex as % of revenue", out["capex_pct"], "pct", ct["as_of"], ct["source"])
        if dt and dt["val"] > 0:
            out["da_pct"] = float(min(40.0, dt["val"] / rt["val"] * 100))
            rows["da"] = ("Depreciation as % of revenue", out["da_pct"], "pct", dt["as_of"], dt["source"])
    ds = use("dil_shares")
    if ds and 0.6 * sh <= ds["val"] <= 1.6 * sh:          # birim hatasına karşı: yıllık rakama yakın olmalı
        out["shares0"] = float(ds["val"])
        rows["shares"] = ("Diluted shares", out["shares0"], "num", ds["as_of"], ds["source"])
    cash, debt = use("cash"), use("debt")
    if cash and debt:
        out["net_debt0"] = float(debt["val"] - cash["val"])
        rows["nd"] = ("Net debt (− = net cash)", out["net_debt0"], "money", debt["as_of"],
                      debt["source"] if debt["source"] == cash["source"] else debt["source"] + " / " + cash["source"])
    # uzun geçmiş (SEC): marj aralığı ve ciro döngüsü yalnızca raporlanan yıllardan
    an_ = (basis or {}).get("annual") or {}
    rv, op = an_.get("revenue") or {}, an_.get("op_income") or {}
    if len(rv) > len(revs):
        ys = sorted(rv)
        out["rev_hist"] = [rv[y] for y in ys]
        out["hist_years"] = [y[:4] for y in ys]
    ms = [(y[:4], op[y] / rv[y] * 100) for y in sorted(rv) if y in op and rv[y] > 0]
    if len(ms) > len(out["op_m_hist"]):
        out["op_m_hist"] = [m for _, m in ms]
        out["op_m_years"] = [y for y, _ in ms]
    else:
        out["op_m_years"] = yrs[-len(out["op_m_hist"]):] if yrs else []
    out["basis"] = [{"k": k, "label": r_[0], "val": r_[1], "fmt": r_[2], "as_of": r_[3], "source": r_[4]}
                    for k, r_ in rows.items()]
    out["basis_src"] = (basis or {}).get("src") or "none"
    return out


def driver_trough(opm_hist, m_peak):
    """Varsayılan dip marjı: şirketin raporladığı yılların EN DÜŞÜK faaliyet marjı (v4.0 — eskiden medyanın
    %40'ı gibi bir varsayımdı). Zirvenin en az 1 puan altında tutulur; −50 ile sınırlı."""
    hs = [m for m in opm_hist or [] if _ok(m)]
    t = min(hs) if hs else m_peak - 5.0
    return float(max(-50.0, min(t, m_peak - 1.0)))


def driver_margin_defaults(hist, an, fy0=None):
    """Varsayılan marjlar: son analist yılının ima ettiği faaliyet marjı ('last'), zirve ('peak' — bununla
    geçmiş zirvenin büyüğü) ve dip ('trough')."""
    n_an = len([e for e in (an or {}).get("fy") or [] if _ok(e.get("avg"))])
    p = driver_path(1.0e9, hist, an, years=max(1, n_an), fy0=fy0) if hist else None
    ms = p["drivers"]["base"]["op_m"][:max(1, n_an)] if p else []
    last = ms[-1] if ms else (hist["op_m_last"] if hist and _ok(hist.get("op_m_last")) else 15.0)
    hs = max(hist["op_m_hist"]) if hist and hist["op_m_hist"] else last
    peak = float(max(last, hs, max(ms) if ms else last))
    return {"last": float(last), "peak": peak, "trough": driver_trough((hist or {}).get("op_m_hist") or [last], peak)}


def driver_defaults(hist, an, cyclical=False, peak_idx=0, years=5, g_lt=8.0, g_up=None, drop=30.0, fy0=None):
    """Her yıl için varsayılan ciro büyümesi (YoY %) ve kaynağı — analist / model / döngü."""
    fy0 = int(fy0 or pd.Timestamp.now().year)
    H_ = int(years) + 1
    est_rev = [e for e in (an or {}).get("rev_fy") or [] if _ok(e.get("avg"))]
    out = []
    prev = hist["rev_last"]
    an_g = [(e["avg"] / (est_rev[i - 1]["avg"] if i else prev) - 1) * 100 for i, e in enumerate(est_rev)]
    last_an_g = an_g[-1] if an_g else hist["g_rev_last"]
    g_up = g_up if _ok(g_up) else max(g_lt, last_an_g * 0.5 if _ok(last_an_g) else g_lt)
    down_years = 2
    per_down = ((1 - min(90.0, max(0.0, drop)) / 100.0) ** (1.0 / down_years) - 1) * 100
    for i in range(H_):
        if i < len(est_rev) and not (cyclical and i > peak_idx):
            out.append((round(an_g[i], 1), "analyst"))
        elif cyclical and i <= peak_idx:
            out.append((round(g_up, 1), "upswing"))
        elif cyclical and i <= peak_idx + down_years:
            out.append((round(per_down, 1), "downturn"))
        elif cyclical:
            out.append((round(g_lt, 1), "recovery"))
        else:
            out.append((round(g_lt, 1), "model"))
    return [{"fy": fy0 + i, "g": g, "src": src_} for i, (g, src_) in enumerate(out)]


def driver_path(price, hist, an, years=5, cyclical=False, peak_idx=0, drop=30.0, g_lt=8.0, g_up=None,
                g_over=None, m_target=None, m_peak=None, m_trough=None, margin_years=3, share_chg=None,
                capex_pct=None, tax=None, lens="Blend", target_mult=None, rerate_years=3, fy0=None, fy0_end=None,
                **_ignore):
    """Sürücü tabanlı değer patikası (mali yıl). Analist yıllarında EPS analist ortalamasına eşitlenir
    (marj buna göre çıkarılır); sonraki yıllar ciro büyümesi × marj × faiz × vergi × hisse sayısıyla kurulur.
    Döngüselde kâr ve değer tam olarak `peak_idx` yılında zirve yapar. Çıktı value_path ile uyumludur."""
    if not hist or not _ok(price) or price <= 0:
        return None
    fy0 = int(fy0 or pd.Timestamp.now().year)
    H_ = int(years) + 1
    peak_idx = int(min(H_ - 1, max(0, peak_idx or 0)))
    g_over = {int(k): float(v) for k, v in (g_over or {}).items() if _ok(v)}
    try:
        end0 = pd.Timestamp(fy0_end) if fy0_end else pd.Timestamp(year=fy0, month=12, day=31)
    except Exception:
        end0 = pd.Timestamp(year=fy0, month=12, day=31)
    ends = [end0 + pd.DateOffset(years=k) for k in range(H_)]
    est_eps = [e for e in (an or {}).get("fy") or [] if _ok(e.get("avg"))]
    est_rev = [e for e in (an or {}).get("rev_fy") or [] if _ok(e.get("avg"))]
    tax = float(hist["tax"] if tax is None or not _ok(tax) else tax) / 100.0
    tax = min(0.4, max(0.0, tax))
    chg = float(hist["share_chg"] if share_chg is None or not _ok(share_chg) else share_chg) / 100.0
    capx = float(hist["capex_pct"] if capex_pct is None or not _ok(capex_pct) else capex_pct) / 100.0
    da_p = hist["da_pct"] / 100.0
    pay = hist["payout"] / 100.0
    kd, rf = hist["kd"] / 100.0, hist["rf"] / 100.0
    defs = driver_defaults(hist, an, cyclical, peak_idx, years, g_lt, g_up, drop, fy0)
    opm_hist = hist["op_m_hist"] or [10.0]
    drivers, eps, srcs = {}, {}, {}
    for key, sgn in (("bear", -1), ("base", 0), ("bull", 1)):
        est_k = {"bear": "low", "base": "avg", "bull": "high"}[key]
        rev, gr, opm, ebit, intr, ni, shs, e_, da, cap, fcf, nd, src = ([] for _ in range(13))
        nd_prev, r_prev = hist["net_debt0"], hist["rev_last"]
        m_last = hist["op_m_last"] if _ok(hist["op_m_last"]) else opm_hist[-1]
        i_last = -1
        for i in range(H_):
            fy = fy0 + i
            d = defs[i]
            sh = hist["shares0"] * (1 + chg) ** (i + 1)
            interest = nd_prev * (kd if nd_prev > 0 else rf)
            post = cyclical and i > peak_idx
            # --- ciro
            if fy in g_over:
                g = g_over[fy] + sgn * max(3.0, abs(g_over[fy]) * 0.3)
                r = r_prev * (1 + g / 100.0)
                sc = "override"
            elif i < len(est_rev) and not post:
                r = float(est_rev[i].get(est_k) or est_rev[i]["avg"])
                g = (r / r_prev - 1) * 100
                sc = "analyst"
            else:
                g0 = d["g"]
                if d["src"] == "downturn":
                    g = g0 * (1.25 if sgn < 0 else 0.75 if sgn > 0 else 1.0)
                else:
                    g = g0 + sgn * max(3.0, abs(g0) * 0.3)
                r = r_prev * (1 + g / 100.0)
                sc = d["src"] if d["src"] != "model" else "model"
            # --- marj
            anchored = i < len(est_eps) and not post and fy not in g_over
            if anchored:
                ev_ = float(est_eps[i].get(est_k) or est_eps[i]["avg"])
                ni_t = ev_ * sh
                ebt = ni_t / (1 - tax) if ni_t > 0 else ni_t
                m = (ebt + interest) / r * 100 if r > 0 else m_last
                if not (-50 <= m <= 80):
                    m = max(-50.0, min(80.0, m))
                    anchored = False
                m_last, i_last = m, i
            else:
                if cyclical:
                    mp = m_peak if _ok(m_peak) else max(m_last, max(opm_hist))
                    mt = m_trough if _ok(m_trough) else driver_trough(opm_hist, mp)
                    if i <= peak_idx:
                        span = max(1, peak_idx - i_last)
                        m = m_last + (mp - m_last) * min(1.0, (i - i_last) / span)
                    else:
                        rp = rev[peak_idx] if peak_idx < len(rev) else r
                        rt = rp * (1 - min(90.0, max(1.0, drop)) / 100.0)
                        pos = (r - rt) / (rp - rt) if rp > rt else 0.0
                        m = mt + (mp - mt) * min(1.0, max(0.0, pos))
                else:
                    tgt = m_target if _ok(m_target) else m_last
                    m = m_last + (tgt - m_last) * min(1.0, (i - i_last) / float(max(1, margin_years)))
                if sgn and not anchored:
                    m = m * (0.9 if sgn < 0 else 1.07) if m > 0 else m * (1.1 if sgn < 0 else 0.93)
            eb = r * m / 100.0
            ebt = eb - interest
            n_i = ebt * (1 - tax) if ebt > 0 else ebt
            if anchored:
                n_i = float(est_eps[i].get(est_k) or est_eps[i]["avg"]) * sh
            dep = r * da_p
            cx = r * capx
            fc = n_i + dep - cx - 0.05 * (r - r_prev)
            nd_new = nd_prev - fc * (1 - pay)
            for lst, v in ((rev, r), (gr, g), (opm, m), (ebit, eb), (intr, interest), (ni, n_i), (shs, sh),
                           (e_, n_i / sh), (da, dep), (cap, cx), (fcf, fc), (nd, nd_new)):
                lst.append(float(v))
            src.append("analyst" if anchored else sc)
            nd_prev, r_prev = nd_new, r
        # döngüsel zirve: EPS seçilen yılda en yüksek
        if cyclical:
            for i in range(1, H_):
                pk = e_[peak_idx]
                adj = None
                if i <= peak_idx and e_[i - 1] > 0 and e_[i] < e_[i - 1] * 1.01:
                    adj, tag = e_[i - 1] * 1.01, "held"
                elif i > peak_idx and pk > 0 and e_[i] > pk * 0.97:
                    adj, tag = pk * 0.97, "capped"
                if adj is not None:
                    e_[i] = adj
                    ni[i] = adj * shs[i]
                    ebt = ni[i] / (1 - tax) if ni[i] > 0 else ni[i]
                    ebit[i] = ebt + intr[i]
                    opm[i] = ebit[i] / rev[i] * 100 if rev[i] else opm[i]
                    src[i] = tag
        drivers[key] = {"rev": rev, "growth": gr, "op_m": opm, "ebit": ebit, "interest": intr, "ni": ni,
                        "shares": shs, "eps": e_, "da": da, "capex": cap, "fcf": fcf, "net_debt": nd,
                        "ebitda": [a + b_ for a, b_ in zip(ebit, da)],
                        "nd_ebitda": [n_ / (a + b_) if (a + b_) > 0 else float("nan") for n_, a, b_ in zip(nd, ebit, da)],
                        "src": src}
        eps[key], srcs[key] = e_, src
    base = drivers["base"]
    e0 = base["eps"][0]
    eb0 = base["ebit"][0]
    pe_cal = min(80.0, max(1.0, price / e0)) if e0 > 0 else None
    ev_now = price * hist["shares0"] + hist["net_debt0"]
    ev_cal = min(80.0, max(2.0, ev_now / eb0)) if eb0 > 0 else None
    if pe_cal is None and ev_cal is None:
        return None
    m_ref = pe_cal or 15.0
    m_tgt = float(target_mult) if (_ok(target_mult) and target_mult > 0) else m_ref
    start = peak_idx if cyclical else 0
    lens = lens if lens in LENSES else "Blend"
    vals, mults, capped = {}, {}, []
    for key, mm in (("bear", 0.85), ("base", 1.0), ("bull", 1.15)):
        dv = drivers[key]
        vs, pe_l, ev_l = [], [], []
        for k in range(H_):
            t = min(1.0, max(0.0, (k - start) / float(max(1, rerate_years))))
            ts = min(1.0, k / float(max(1, rerate_years)))
            rel = (m_ref + (m_tgt - m_ref) * t) / m_ref * (1 + (mm - 1) * ts)
            v_pe = dv["eps"][k] * pe_cal * rel if pe_cal else None
            v_ev = ((dv["ebit"][k] * ev_cal * rel - dv["net_debt"][k]) / dv["shares"][k]) if ev_cal else None
            pick = [x for x in ((v_pe,) if lens == "P/E" else (v_ev,) if lens == "EV/EBIT" else (v_pe, v_ev))
                    if x is not None]
            if not pick:
                pick = [x for x in (v_pe, v_ev) if x is not None]
            vs.append(max(0.0, float(np.mean(pick))))
            pe_l.append(v_pe)
            ev_l.append(v_ev)
        if cyclical and vs[peak_idx] > 0:
            top = vs[peak_idx]
            for k in range(H_):
                if k != peak_idx and vs[k] >= top:
                    vs[k] = top * 0.99
                    if key == "base":
                        capped.append(fy0 + k)
        dv["value_pe"], dv["value_ev"], dv["value"] = pe_l, ev_l, vs
        vals[key] = vs
        mults[key] = [v / e if e > 0 else (pe_cal or 15.0) for v, e in zip(vs, dv["eps"])]
    rows = []
    for k in range(H_):
        prev_v = vals["base"][k - 1] if k else price
        prev_e = base["eps"][k - 1] if k else hist.get("eps_last")
        row = {"year": fy0 + k, "fy": fy0 + k, "label": f"FY{fy0 + k}", "k": k, "end": ends[k],
               "value": {key: round(vals[key][k], 2) for key in SCEN_KEYS},
               "eps": {key: round(eps[key][k], 3) for key in SCEN_KEYS},
               "mult": {key: round(mults[key][k], 2) for key in SCEN_KEYS},
               "src": srcs["base"][k],
               "eps_yoy": round((base["eps"][k] / prev_e - 1) * 100, 1) if (_ok(prev_e) and prev_e > 0) else None,
               "yoy": round((vals["base"][k] / prev_v - 1) * 100, 1) if prev_v > 0 else None,
               "upside": round((vals["base"][k] / price - 1) * 100, 1)}
        rows.append(row)
    pk_k = peak_idx if cyclical else int(np.argmax(vals["base"]))
    eps_last = hist.get("eps_last") if _ok(hist.get("eps_last")) else base["eps"][0]
    return {"rows": rows, "today": {"year": int(pd.Timestamp.now().year), "k": -1,
                                    "value": {key: float(price) for key in SCEN_KEYS}},
            "eps_rows": [{"fy": r["fy"], "label": r["label"], "src": r["src"], "eps": r["eps"], "growth": r["eps_yoy"]}
                         for r in rows],
            "eps_last": float(eps_last), "m_cal": round(pe_cal or 0.0, 2), "ev_cal": round(ev_cal or 0.0, 2),
            "m_target": round(m_tgt, 2), "rerated": m_tgt != m_ref, "cyclical": bool(cyclical),
            "peak_fy": fy0 + peak_idx, "peak_idx": peak_idx, "drop": float(drop), "g_lt": float(g_lt),
            "fy0": fy0, "n_est": len(est_eps), "price_peak_year": fy0 + pk_k, "price_peak_value": vals["base"][pk_k],
            "capped": capped, "ends": ends, "fy0_end": end0, "eps_series": eps, "mult_series": mults,
            "overridden": [fy0 + k for k in range(H_) if srcs["base"][k] in ("held", "capped")],
            "drivers": drivers, "defaults": defs, "lens": lens, "window": 1,
            "assump": {"tax": tax * 100, "share_chg": chg * 100, "capex_pct": capx * 100, "da_pct": da_p * 100,
                       "payout": pay * 100, "kd": kd * 100, "rf": rf * 100},
            "scen": {"bear": {"g": -1, "drop": drop * 1.25, "m": 0.85, "est": "low"},
                     "base": {"g": 0, "drop": drop, "m": 1.0, "est": "avg"},
                     "bull": {"g": 1, "drop": drop * 0.75, "m": 1.15, "est": "high"}}}


def driver_sensitivity(price, hist, an, cfg, rows_vals, mults, years=5):
    """Duyarlılık: satır = döngüselde ciro düşüşü, değilse uzun vade büyümesi (YoY); sütun = hedef F/K."""
    key = "drop" if cfg.get("cyclical") else "g_lt"
    grid = []
    for rv in rows_vals:
        line = []
        for m in mults:
            c = dict(cfg)
            c[key] = rv
            c["target_mult"] = m
            p = driver_path(price, hist, an, years=years, **c)
            line.append(p["rows"][-1]["value"]["base"] if p else float("nan"))
        grid.append(line)
    return {"key": key, "rows": list(rows_vals), "multiples": list(mults), "grid": grid, "years": years}


# ======================================================================
# v4.0 — Short Term grafiği için katmanlar
#   setup_geometry : tablodaki formasyonun (üçgen, dikdörtgen, merdiven, kırılım) çizgileri
#   order_blocks   : güçlü bir hareketten önceki son ters mum (kurumsal emir bölgesi) — hacim teyitli
#   volume_spikes  : ortalamanın belirgin üstünde hacimle yapılan alım / satım barları
#   Konumlar verilen df'nin satır numaralarıdır (0 … len-1).
# ======================================================================
PAT_COLOR = {"bull": "#F5B544", "bear": "#F5B544", "neutral": "#F5B544"}


def setup_geometry(df, key, lookback=140, left=3, right=3):
    """Formasyonun çizimi: {'key','label','lines':[{'pts':[(i, fiyat)…],'dash','w'}],'dots':[(i, fiyat)…],
    'fill':[(i, fiyat)…],'at':(i, fiyat)}  — setup_patterns ile aynı pivotlardan. Bulunamazsa None."""
    if df is None or len(df) < 45 or not key:
        return None
    if key in ST_PAT_KEYS:                    # v5.11: Short Term formasyonları kendi çizimiyle
        return st_geometry(df, key)
    d = df.tail(int(lookback))
    n, off = len(d), len(df) - len(d)
    H = d["High"].to_numpy(float)
    L = d["Low"].to_numpy(float)
    C = d["Close"].to_numpy(float)
    px = float(C[-1])
    a = _last(atr(d, 14)) or px * 0.02
    hi_i, _ = pivot_points(d["High"], left, right)
    _, lo_i = pivot_points(d["Low"], left, right)
    g = lambda i, p: (int(i) + off, float(p))
    last = n - 1
    if key.startswith("triangle") and len(hi_i) >= 3 and len(lo_i) >= 3:
        hx, hy = hi_i[-3:], [H[j] for j in hi_i[-3:]]
        lx, ly = lo_i[-3:], [L[j] for j in lo_i[-3:]]
        sh, bh = _fit(hx, hy)
        sl, bl = _fit(lx, ly)
        x0 = min(hx[0], lx[0])
        up0, up1 = sh * x0 + bh, sh * last + bh
        dn0, dn1 = sl * x0 + bl, sl * last + bl
        return {"key": key, "label": SETUP_NAMES.get(key, "Triangle"),
                "lines": [{"pts": [g(x0, up0), g(last, up1)], "w": 2},
                          {"pts": [g(x0, dn0), g(last, dn1)], "w": 2}],
                "dots": [g(i, H[i]) for i in hx] + [g(i, L[i]) for i in lx],
                "fill": [g(x0, up0), g(last, up1), g(last, dn1), g(x0, dn0)],
                "at": g((x0 + last) // 2, max(up0, up1))}
    if key == "rectangle" and len(hi_i) >= 2 and len(lo_i) >= 2:
        hs_i, ls_i = hi_i[-3:], lo_i[-3:]
        top = float(np.mean([H[j] for j in hs_i]))
        bot = float(np.mean([L[j] for j in ls_i]))
        x0 = min(hs_i[0], ls_i[0])
        return {"key": key, "label": "Rectangle",
                "lines": [{"pts": [g(x0, top), g(last, top)], "w": 2}, {"pts": [g(x0, bot), g(last, bot)], "w": 2}],
                "dots": [g(i, H[i]) for i in hs_i] + [g(i, L[i]) for i in ls_i],
                "fill": [g(x0, top), g(last, top), g(last, bot), g(x0, bot)], "at": g((x0 + last) // 2, top)}
    if key == "ladder" and len(hi_i) >= 3 and len(lo_i) >= 3:
        hs_i, ls_i = hi_i[-3:], lo_i[-3:]
        piv = sorted([(i, H[i], "h") for i in hs_i] + [(i, L[i], "l") for i in ls_i])
        zig = [g(i, p) for i, p, _ in piv]
        steps = []
        for seq, arr in ((hs_i, H), (ls_i, L)):          # basamaklar: her tepe / dip bir sonrakine kadar yatay
            for k, i in enumerate(seq):
                end = seq[k + 1] if k + 1 < len(seq) else last
                steps.append({"pts": [g(i, arr[i]), g(end, arr[i])], "dash": True, "w": 1.5})
        up = H[hs_i[-1]] > H[hs_i[0]]
        return {"key": key, "label": "Staircase " + ("▲" if up else "▼"),
                "lines": [{"pts": zig, "w": 2}] + steps,
                "dots": zig, "fill": None, "at": g(hs_i[-1], H[hs_i[-1]])}
    if key in ("breakout", "breakdown"):
        for N in (20, 55):
            if n < N + 6:
                continue
            prior_h = float(np.nanmax(H[-N - 1:-1]))
            prior_l = float(np.nanmin(L[-N - 1:-1]))
            x0 = n - N - 1
            if key == "breakout" and px > prior_h + 0.25 * a:
                j = x0 + int(np.nanargmax(H[-N - 1:-1]))
                return {"key": key, "label": f"{N}-day high breakout",
                        "lines": [{"pts": [g(x0, prior_h), g(last, prior_h)], "w": 2},
                                  {"pts": [g(x0, prior_l), g(last, prior_l)], "dash": True, "w": 1}],
                        "dots": [g(j, prior_h), g(last, C[-1])], "fill": None, "at": g(j, prior_h)}
            if key == "breakdown" and px < prior_l - 0.25 * a:
                j = x0 + int(np.nanargmin(L[-N - 1:-1]))
                return {"key": key, "label": f"{N}-day low breakdown",
                        "lines": [{"pts": [g(x0, prior_l), g(last, prior_l)], "w": 2},
                                  {"pts": [g(x0, prior_h), g(last, prior_h)], "dash": True, "w": 1}],
                        "dots": [g(j, prior_l), g(last, C[-1])], "fill": None, "at": g(j, prior_l)}
    return None


def order_blocks(df, lookback=220, vol_n=20, imp_atr=1.2, vol_x=1.3, max_n=4):
    """Order block'lar (kurumsal emir bölgeleri).
    Yükseliş OB: güçlü bir yükselişten (≥ imp_atr × ATR, önceki 10 barın zirvesini aşan kapanış) hemen önceki
    son düşüş mumu; düşüş OB: tersi. Hareket ortalamanın en az vol_x katı hacimle gelmiş olmalı.
    Bölge = o mumun aralığı. Fiyat bölgenin öbür ucunun ötesinde kapanırsa bölge geçersiz ("mitigated").
    Döner: [{kind: bull|bear, i, lo, hi, vol_x, move_atr, end (geçersizleştiği bar | None), tests, dist}]
    — geçerli olanlar, fiyata en yakından uzağa; en çok max_n."""
    if df is None or len(df) < vol_n + 15:
        return []
    d = df.tail(int(lookback))
    n, off = len(d), len(df) - len(d)
    O = d["Open"].to_numpy(float)
    H = d["High"].to_numpy(float)
    L = d["Low"].to_numpy(float)
    C = d["Close"].to_numpy(float)
    V = d["Volume"].to_numpy(float)
    A = atr(d, 14).to_numpy(float)
    px = float(C[-1])
    has_vol = float(np.nansum(V)) > 0
    out = []
    i = vol_n
    while i < n - 2:
        a = A[i]
        if not (a == a and a > 0):
            i += 1
            continue
        va = float(np.nanmean(V[i - vol_n:i])) if has_vol else 0.0
        hit = None
        for side in ("bull", "bear"):
            if side == "bull" and not C[i] < O[i]:
                continue
            if side == "bear" and not C[i] > O[i]:
                continue
            j_end = min(n - 1, i + 3)
            if side == "bull":
                ext = float(np.max(C[i + 1:j_end + 1]))
                move = (ext - H[i]) / a
                broke = ext > float(np.max(H[max(0, i - 10):i + 1]))
            else:
                ext = float(np.min(C[i + 1:j_end + 1]))
                move = (L[i] - ext) / a
                broke = ext < float(np.min(L[max(0, i - 10):i + 1]))
            if move < imp_atr or not broke:
                continue
            vx = float(np.max(V[i:j_end + 1]) / va) if (has_vol and va > 0) else None
            if vx is not None and vx < vol_x:
                continue
            lo, hi = float(L[i]), float(H[i])
            if hi - lo > 2.0 * a:                     # çok uzun mum: gövde + ilgili fitil
                lo, hi = (lo, float(max(O[i], C[i]))) if side == "bull" else (float(min(O[i], C[i])), hi)
            end, tests = None, 0
            inside = False
            for j in range(j_end + 1, n):
                if side == "bull":
                    if C[j] < lo:
                        end = j
                        break
                    touch = L[j] <= hi
                else:
                    if C[j] > hi:
                        end = j
                        break
                    touch = H[j] >= lo
                if touch and not inside:
                    tests += 1
                inside = touch
            hit = {"kind": side, "i": int(i) + off, "lo": lo, "hi": hi,
                   "vol_x": round(vx, 2) if vx is not None else None, "move_atr": round(float(move), 2),
                   "end": (int(end) + off) if end is not None else None, "tests": int(tests),
                   "dist": float(((lo + hi) / 2 / px - 1) * 100) if px > 0 else 0.0}
            break
        if hit:
            out.append(hit)
            i += 2
        else:
            i += 1
    live = [o for o in out if o["end"] is None]
    # aynı yöndeki üst üste binen bölgelerden hacmi yüksek olan kalır
    live.sort(key=lambda o: -(o["vol_x"] or 0))
    keep = []
    for o in live:
        if any(k["kind"] == o["kind"] and o["lo"] <= k["hi"] and o["hi"] >= k["lo"] for k in keep):
            continue
        keep.append(o)
    near = [o for o in keep if abs(o["dist"]) <= 25.0] or keep      # uzak bölgeler çizilmez
    near.sort(key=lambda o: abs(o["dist"]))
    return near[:int(max_n)]


def volume_spikes(df, n=20, mult=2.0, lookback=160, max_n=14):
    """Ortalamanın (önceki n bar) en az mult katı hacimli barlar.
    Yön: kapanış aralığın üst yarısında ve önceki kapanışın üstündeyse ALIM, alt yarısında ve altındaysa SATIM;
    belirsiz barlar atlanır. Döner: [{i, side: buy|sell, ratio, close_pos, chg}] (eski → yeni)."""
    if df is None or len(df) < n + 5:
        return []
    d = df.tail(int(lookback) + n)
    off = len(df) - len(d)
    H = d["High"].to_numpy(float)
    L = d["Low"].to_numpy(float)
    C = d["Close"].to_numpy(float)
    V = d["Volume"].to_numpy(float)
    if float(np.nansum(V)) <= 0:
        return []
    out = []
    for i in range(n, len(d)):
        base = float(np.nanmean(V[i - n:i]))
        if not (base > 0) or not (V[i] == V[i]):
            continue
        r = V[i] / base
        if r < mult:
            continue
        rng = H[i] - L[i]
        pos = (C[i] - L[i]) / rng if rng > 0 else 0.5
        chg = (C[i] / C[i - 1] - 1) * 100 if C[i - 1] > 0 else 0.0
        if pos >= 0.55 and chg > 0:
            side = "buy"
        elif pos <= 0.45 and chg < 0:
            side = "sell"
        else:
            continue
        out.append({"i": int(i) + off, "side": side, "ratio": round(float(r), 1), "close_pos": round(float(pos), 2),
                    "chg": round(float(chg), 2)})
    out.sort(key=lambda m: -m["ratio"])
    out = sorted(out[:int(max_n)], key=lambda m: m["i"])
    return out


# ======================================================================
# v4.3 — Otomatik işlem botları: giriş / çıkış kararları (saf fonksiyonlar, veri çekmez)
#   Giriş: AI filtresi (formasyon + EMA kapısı + 15 dk teyit + plan) ya da kullanıcının kendi filtresi.
#   Çıkış: stop · TP1'de kısmi satış (stop girişe çekilir) · TP2 · ATR iz süren stop · süre sınırı.
#   Karar 15 dakikalık mumlarla verilir; aynı mumda stop ve hedef görülürse stop varsayılır.
# ======================================================================
BOT_DEFAULT = {
    "risk_pct": 1.0,       # işlem başına riske edilen hesap yüzdesi
    "max_pos": 5,          # v5.14: pozisyon SAYISI sınırı yok — yalnızca eski botlarda strat_pct hesabı için
    "max_alloc": 20.0,     # tek pozisyonun hesap içindeki en büyük payı (%) — eski botlar / rotasyon
    "min_rr": 1.5,         # TP1 için en az ödül / risk
    "need_c15": True,      # 15 dakikalık teyit şart mı (AI botu)
    "regime": True,        # SPY ve QQQ 50 EMA üstünde değilse alım yapma (v5.14: formasyon botunda HER ZAMAN açık)
    "trail_atr": 2.0,      # iz süren stop: en yüksek − N × ATR (TP1'den sonra)
    "max_days": 15,        # v5.14: KULLANILMIYOR — 15 günlük süre sınırı kaldırıldı (eski kayıtlarda kalabilir)
    "tp1_part": 0.40,      # TP1'de satılan pay
    "max_chase": 1.0,      # fiyat girişin en fazla N × risk üstündeyse hâlâ alınır
    "cooldown_days": 1,    # stop olduktan sonra aynı hisseye bekleme
    "min_conf": 0.0,       # v4.9: hazır stratejilerde en az teyit skoru (0 = kapalı)
    "ai_dir": "long",      # v5.11: formasyon botu yönü — v5.14: her zaman 'long' (eski 'both' kayıtları da long)
    "strat_pct": 0.0,      # v5.12: Max. size of strategy (%) — botun TOPLAMDA kullanabileceği hesap payı.
                           #   0 = eski bot: max_alloc (tek pozisyon payı) × max_pos'tan hesaplanır (davranış aynı kalır)
}
BOT_LIMITS = {"risk_pct": (0.1, 5.0), "max_pos": (1, 20), "max_alloc": (2.0, 100.0), "min_rr": (0.5, 6.0),
              "trail_atr": (0.5, 6.0), "max_days": (1, 120), "tp1_part": (0.1, 0.9), "max_chase": (0.0, 5.0),
              "cooldown_days": (0, 30), "min_conf": (0.0, 100.0), "strat_pct": (0.0, 100.0)}
# v5.12 — formdan kalkan alanların sabit değerleri (bot bunları kendisi kullanır, kullanıcıya sorulmaz)
# v5.14 — pozisyon sayısı ve 15 günlük süre sınırı yok: bot her geçerli sinyali alır; sınır yalnızca para
#   (stopa kadar %1 risk · tek pozisyon en fazla BOT_POS_MAX % · stratejinin toplam payı · nakit)
BOT_AUTO = {"risk_pct": 1.0, "trail_atr": 2.0, "min_rr": 1.5}
BOT_POS_MAX = 10.0          # v5.14: tek pozisyonun hesaptaki en büyük payı (%), strateji payını aşamaz —
                            #   backtest (sayı sınırı yok): %10 en iyisi (Donchian +7,2 % / yıl, formasyon +7,3 %)
PAIR_SLOT_PART = 1 / 3      # v5.14: çift başına brüt büyüklük = strateji payının ⅓'ü (iki bacak birlikte), sayı sınırı yok
BOT_STRAT_OPTS = [5, 10, 15, 20, 25, 30, 40, 50, 60, 70, 80, 90, 100]      # Max. size of strategy (%) — seçenekler
BOT_STRAT_DEFAULT = 100


def bot_cfg(over=None):
    c = dict(BOT_DEFAULT)
    for k, v in (over or {}).items():
        if k not in c:
            continue
        if k == "ai_dir":
            c[k] = v if v in ("long", "both") else "long"
            continue
        try:
            v = type(BOT_DEFAULT[k])(v)
        except (TypeError, ValueError):
            continue
        if k in BOT_LIMITS:
            lo, hi = BOT_LIMITS[k]
            v = type(BOT_DEFAULT[k])(min(max(v, lo), hi))
        c[k] = v
    if c["strat_pct"] <= 0:                 # v5.12: eski bot → aynı davranış (5 × %20 = %100 …)
        c["strat_pct"] = float(min(100.0, c["max_alloc"] * c["max_pos"]))
    return c


def bot_signal_ai(r, cfg=None, regime_ok=True, regime_dn=False):
    """ai_evaluate sonucu (15 dk teyidi işlenmiş) → (sinyal | None, neden).
    sinyal: {'entry','stop','tp1','tp2','atr','why','side'}
    v5.14 (sahibin kararı): YALNIZCA long ve YALNIZCA piyasa rejimi uygunken (SPY ve QQQ 50 günlük EMA üstünde) —
    eski kayıtlardaki ai_dir='both' / regime=False yok sayılır. regime_dn uyumluluk için duruyor."""
    c = bot_cfg(cfg)
    if not r:
        return None, "not enough price history"
    if r.get("side") == "short":
        return None, "short setup — pattern breakout trades long only"
    if not regime_ok:
        return None, "market filter: SPY / QQQ below the 50-day EMA — no new longs"
    short = False
    b, p, c15 = r.get("best"), r.get("plan"), r.get("c15")
    if not r.get("ema_ok"):
        return None, "price above the 21 / 50 EMA" if short else "price below the 21 / 50 EMA"
    if not b or b.get("kind") != ("bear" if short else "bull"):
        return None, "no bearish pattern" if short else "no bullish pattern"
    if b.get("state") not in ("breakout", "retest"):
        return None, "pattern is still %s" % b.get("state")
    if c["need_c15"] and not (c15 and c15.get("state") == "confirmed"):
        return None, "15-minute confirmation: %s" % ((c15 or {}).get("state") or "missing")
    if not p:
        return None, "no trade plan"
    px = float(r["price"])
    risk = (float(p["stop"]) - float(p["entry"])) if short else (float(p["entry"]) - float(p["stop"]))
    if risk <= 0:
        return None, "stop is not above the entry" if short else "stop is not below the entry"
    if p["rr1"] < c["min_rr"]:
        return None, "reward / risk 1:%s is below 1:%s" % (fmt_num(p["rr1"], 1), fmt_num(c["min_rr"], 1))
    if (not short and px > float(p["entry"]) + c["max_chase"] * risk) or \
            (short and px < float(p["entry"]) - c["max_chase"] * risk):
        return None, "price already ran away from the entry"
    if (not short and px <= float(p["stop"])) or (short and px >= float(p["stop"])):
        return None, "price is at / %s the stop" % ("above" if short else "below")
    cnd = r.get("candle_pro") or []
    return ({"entry": px, "stop": float(p["stop"]), "tp1": float(p["tp1"]), "tp2": float(p["tp2"]),
             "atr": float(p.get("atr") or 0.0), "side": "short" if short else "long",
             "why": "%s%s — %s, 15-min %s, R/R 1:%s%s" % ("Short · " if short else "", b.get("name"), b.get("state"),
                                                         (c15 or {}).get("state") or "n/a", fmt_num(p["rr1"], 1),
                                                         (" · candle: " + cnd[0]["name"]) if cnd else "")},
            "signal")


def bot_signal_filter(o, cfg=None):
    """en.scan satırı (kendi filtren) → (sinyal | None, neden). Giriş bölgesi içinde ya da hemen üstündeyse alınır."""
    c = bot_cfg(cfg)
    if not o:
        return None, "no match"
    px, stop, tgt = float(o.get("price") or 0), float(o.get("stop") or 0), float(o.get("target") or 0)
    hi = float(o.get("entry_hi") or px)
    risk = px - stop
    if not (px > 0 and stop > 0 and tgt > px and risk > 0):
        return None, "levels are not usable"
    rr = (tgt - px) / risk
    tp1 = px + (tgt - px) * 0.5
    if (tp1 - px) / risk < c["min_rr"] / 2 or rr < c["min_rr"]:
        return None, "reward / risk 1:%s is below 1:%s" % (fmt_num(rr, 1), fmt_num(c["min_rr"], 1))
    if px > hi + c["max_chase"] * risk * 0.5:
        return None, "price is above the entry zone"
    return ({"entry": px, "stop": stop, "tp1": tp1, "tp2": tgt, "atr": float(o.get("atr") or 0.0),
             "why": "%s — %d/%d filter conditions, R/R 1:%s" % (o.get("setup") or "Filter match",
                                                               int(o.get("passes") or 0), int(o.get("n") or 0),
                                                               fmt_num(rr, 1))}, "signal")


def bot_slot(cfg, equity, pos_max=None):
    """Bir pozisyonun en büyük değeri. v5.14: pozisyon sayısı sınırı yok → tek pozisyon en fazla BOT_POS_MAX %
    (ve strateji payından fazla değil). pos_max: tek piyasalı bot (Ichimoku / Bitcoin) için farklı üst sınır."""
    c = bot_cfg(cfg)
    cap = float(BOT_POS_MAX if pos_max is None else pos_max)
    return max(0.0, float(equity)) * min(cap, c["strat_pct"]) / 100.0


def pair_slot(cfg, equity):
    """v5.14: bir çiftin brüt büyüklüğü (iki bacak) = strateji payı × PAIR_SLOT_PART; çift sayısı sınırı yok —
    yeni çift yalnızca strateji payında yer varsa açılır."""
    c = bot_cfg(cfg)
    return max(0.0, float(equity)) * c["strat_pct"] / 100.0 * float(PAIR_SLOT_PART)


def bot_size(equity, cash, price, stop, fx=1.0, cfg=None, frac=False, used=0.0, pos_max=None):
    """Adet. v5.12 — 'Max. size of strategy (%)': bot TOPLAMDA hesabın strat_pct'si kadar kullanır.
    Tek pozisyon en fazla: BOT_POS_MAX % (v5.14, sayı sınırı yok) · hesabın risk %'si (stopa kadar) · stratejide
    kalan pay (used = botun açık pozisyonlarının hesap parasıyla değeri) · nakit. fx: enstrüman → hesap kuru.
    v5.3: short'ta stop girişin üstündedir (mesafe mutlak alınır) · frac=True: kripto için kesirli adet (4 hane)."""
    c = bot_cfg(cfg)
    risk_per = abs(float(price) - float(stop)) * fx
    if not (risk_per > 0 and price > 0 and equity > 0):
        return 0
    unit = float(price) * fx
    budget = float(equity) * c["strat_pct"] / 100.0
    q_risk = equity * c["risk_pct"] / 100.0 / risk_per
    q_slot = bot_slot(c, equity, pos_max) / unit
    q_left = max(0.0, budget - max(0.0, float(used or 0.0))) / unit
    q_cash = max(0.0, cash) / unit
    q = max(0.0, min(q_risk, q_slot, q_left, q_cash))
    if frac:
        return float(np.floor(q * 10000 + 1e-9) / 10000)
    return int(np.floor(q + 1e-9))


def bot_manage(pos, bars, cfg=None, now=None):
    """Açık pozisyonu son kontrolden beri oluşan 15 dk mumlarıyla yönetir.
    pos: {'qty','entry','stop','tp1','tp2','atr','tp1_done','hi','opened'(epoch), v5.3: 'side','lo'}
    bars: [(ts, open, high, low, close)] eski → yeni. Döner: (olaylar, güncel pos alanları)
    olay: {'qty','price','reason','ts'} — short'ta stop yukarıda, hedefler aşağıda, iz süren stop aşağı iner."""
    c = bot_cfg(cfg)
    short = pos.get("side") == "short"
    qty = float(pos.get("qty") or 0)
    stop, tp1, tp2 = float(pos["stop"]), float(pos.get("tp1") or 0), float(pos.get("tp2") or 0)
    entry, a = float(pos["entry"]), float(pos.get("atr") or 0)
    hi = float(pos.get("hi") or entry)
    lo = float(pos.get("lo") or entry)
    trail = float(pos.get("trail") or 0)
    done1 = bool(pos.get("tp1_done"))
    ev = []
    last_ts = pos.get("checked") or 0
    for ts, o, h, l, cl in bars:
        if qty <= 0:
            break
        last_ts = ts
        if short:
            if stop > 0 and h >= stop:                      # önce stop (temkinli taraf)
                px = max(stop, o) if o > stop else stop     # boşlukla açıldıysa açılış fiyatı
                ev.append({"qty": qty, "price": float(px), "ts": ts,
                           "reason": ("Trailing stop" if (done1 or trail > 0 or pos.get("trail_kj")
                                                          or pos.get("trail_cloud")) and stop < entry else
                                      "Break-even stop" if done1 else "Stop-loss")})
                qty = 0
                break
            if not done1 and tp1 > 0 and l <= tp1:
                part = max(1.0, np.floor(qty * c["tp1_part"])) if qty >= 2 else qty
                ev.append({"qty": float(part), "price": float(min(tp1, o) if o < tp1 else tp1), "ts": ts,
                           "reason": "TP1 reached — partial exit, stop moved to entry"})
                qty -= part
                done1 = True
                stop = min(stop, entry)
            if qty > 0 and tp2 > 0 and l <= tp2:
                ev.append({"qty": qty, "price": float(min(tp2, o) if o < tp2 else tp2), "ts": ts,
                           "reason": "TP2 reached"})
                qty = 0
                break
            lo = min(lo, l)
            if done1 and a > 0:
                stop = min(stop, lo + c["trail_atr"] * a)
            if trail > 0:
                stop = min(stop, lo + trail)
            continue
        if l <= stop:                                   # önce stop (aynı mumda ikisi de varsa temkinli taraf)
            px = min(stop, o) if o < stop else stop     # boşlukla açıldıysa açılış fiyatı
            ev.append({"qty": qty, "price": float(px), "ts": ts,
                       "reason": ("Trailing stop" if done1 and stop > entry else
                                  "Break-even stop" if done1 else "Stop-loss")})
            qty = 0
            break
        if not done1 and tp1 > 0 and h >= tp1:
            part = max(1.0, np.floor(qty * c["tp1_part"])) if qty >= 2 else qty
            ev.append({"qty": float(part), "price": float(max(tp1, o) if o > tp1 else tp1), "ts": ts,
                       "reason": "TP1 reached — partial exit, stop moved to entry"})
            qty -= part
            done1 = True
            stop = max(stop, entry)
        if qty > 0 and tp2 > 0 and h >= tp2:
            ev.append({"qty": qty, "price": float(max(tp2, o) if o > tp2 else tp2), "ts": ts,
                       "reason": "TP2 reached"})
            qty = 0
            break
        hi = max(hi, h)
        if done1 and a > 0:
            stop = max(stop, hi - c["trail_atr"] * a)
        if trail > 0:                                   # v4.8: elle "Trailing" stop — en yüksek fiyatın sabit altı
            stop = max(stop, hi - trail)
    # v5.14: 15 günlük süre sınırı KALDIRILDI (backtest: Flagge PF 1,24 → 1,98) — çıkış yalnızca stop / hedef /
    #   iz süren stop; eski pozisyonlardaki cfg['max_days'] yok sayılır. `now` uyumluluk için duruyor.
    return ev, {"qty": qty, "stop": float(stop), "hi": float(hi), "lo": float(lo), "tp1_done": done1,
                "checked": last_ts}


# ======================================================================
# v4.9 — Hazır stratejiler: "Doppelter Donchian" ve "Flagge nach starkem Anstieg"
#   Her strateji aynı sözlük biçimini üretir (ai_evaluate ile uyumlu): best (kurulum), plan (giriş / stop /
#   hedef), checks (çoklu zaman dilimi + gösterge + formasyon teyitleri), skor. Böylece Short Term listesi,
#   botlar, grafik çizimi ve backtest aynı tanımdan beslenir.
# ======================================================================
STRAT_KEYS = ["ai", "donchian2", "flag", "ichimoku", "wavetrend", "divergence"]
STRAT_PARAMS = {
    "donchian2": {"n_trend": 120, "n_entry": 20, "n_exit": 20},
    "flag": {"min_adv": 30.0, "pole_max": 40, "flag_min": 5, "flag_max": 15, "max_depth": 25.0,
             "max_retr": 50.0, "vol_x": 1.5, "tp1_r": 2.0},
    # v5.1 — Ichimoku: Kumo kırılımı + Kijun geri çekilmesi, Kijun izleme çıkışı (kapanış esaslı)
    # v5.3 — long + short · mode 0 = Kumo kırılımı, 1 = kademeli Kumo girişi (buluta giriş ⅓ + kırılım ⅔) ·
    #        piyasa kuralları stratejinin kendi ayarı: wk_cloud (haftalık bulut) · adx_min (ADX alt sınırı, 0 = kapalı)
    "ichimoku": {"tenkan": 9, "kijun": 26, "senkou": 52, "max_atr": 2.0, "bounce": 1, "mode": 0, "wk_cloud": 0,
                 "adx_min": 0.0},
    # v5.1 — WaveTrend kesişimi + hacim + Nadaraya-Watson bandı (uç nokta yöntemi, geleceğe bakmaz)
    "wavetrend": {"n1": 10, "n2": 21, "os": 53, "vol_x": 1.2, "nw_h": 8.0, "nw_mult": 2.5, "nw_win": 120},
    # v5.8 — çoklu indikatör uyumsuzluğu (LonesomeTheBlue yöntemi): prd = pivot periyodu · src 0 kapanış / 1 dip-tepe ·
    #        kinds 0 düzenli / 1 gizli / 2 ikisi · min_n = en az kaç indikatör · maxpp / maxbars = geriye kaç pivot / bar ·
    #        trend 1 = yalnızca 200 günlük ortalama yönünde · risk_atr = stop en fazla N × ATR · tp1_r / tp2_r (R)
    "divergence": {"prd": 5, "src": 0, "kinds": 2, "min_n": 3, "maxpp": 10, "maxbars": 100,
                   "inds": "rsi,macd,hist,stoch,cci,mom,obv,vwmacd,cmf,mfi,willr,wt", "trend": 0, "risk_atr": 3.0,
                   "tp1_r": 1.5, "tp2_r": 3.0, "rsi_n": 14, "macd_f": 12, "macd_s": 26, "macd_sig": 9,
                   "stoch_n": 14, "stoch_sm": 3, "cci_n": 10, "mom_n": 10, "cmf_n": 21, "mfi_n": 14, "willr_n": 14,
                   "wt_n1": 10, "wt_n2": 21},
}
STRAT_LIMITS = {"n_trend": (40, 300), "n_entry": (5, 100), "n_exit": (5, 100), "min_adv": (10.0, 200.0),
                "pole_max": (5, 80), "flag_min": (3, 15), "flag_max": (5, 40), "max_depth": (5.0, 45.0),
                "max_retr": (20.0, 80.0), "vol_x": (1.0, 5.0), "tp1_r": (0.5, 6.0),
                "tenkan": (5, 60), "kijun": (10, 120), "senkou": (20, 240), "max_atr": (0.5, 6.0),
                "bounce": (0, 1), "n1": (4, 30), "n2": (8, 60), "os": (30, 80),
                "nw_h": (2.0, 20.0), "nw_mult": (1.0, 4.0), "nw_win": (40, 400),
                "mode": (0, 1), "wk_cloud": (0, 1), "adx_min": (0.0, 40.0),
                "prd": (2, 20), "src": (0, 1), "kinds": (0, 2), "min_n": (1, 12), "maxpp": (1, 20),
                "maxbars": (20, 300), "trend": (0, 1), "risk_atr": (0.5, 8.0), "tp2_r": (1.0, 10.0),
                "rsi_n": (2, 50), "macd_f": (2, 50), "macd_s": (5, 100), "macd_sig": (2, 30), "stoch_n": (3, 50),
                "stoch_sm": (1, 10), "cci_n": (5, 50), "mom_n": (2, 50), "cmf_n": (5, 60), "mfi_n": (3, 50),
                "willr_n": (3, 50), "wt_n1": (4, 30), "wt_n2": (8, 60)}
# v5.3 — Ichimoku piyasa ön ayarları: aynı kural seti, her piyasanın kendi ayarı ve kuralları; hepsi long + short.
#   Altın / gümüş: haftalık kapanış haftalık bulutun üstünde (short: altında) · petrol: ADX ≥ 20 ·
#   Bitcoin: üç süre varyantı (Binance Academy: tek bir ayar her yerde en iyisi değil — backtest karşılaştırır).
_ICHI_STD = {"tenkan": 9, "kijun": 26, "senkou": 52}
ICHI_PRESETS = {
    "gold": {"label": "Gold · 9 / 26 / 52 · weekly-cloud rule", "sym": "GC=F",
             "sp": dict(_ICHI_STD, wk_cloud=1, adx_min=0.0), "dir": "both"},
    "silver": {"label": "Silver · 9 / 26 / 52 · weekly-cloud rule", "sym": "SI=F",
               "sp": dict(_ICHI_STD, wk_cloud=1, adx_min=0.0), "dir": "both"},
    "oil": {"label": "Crude oil (WTI) · 9 / 26 / 52 · ADX ≥ 20", "sym": "CL=F",
            "sp": dict(_ICHI_STD, wk_cloud=0, adx_min=20.0), "dir": "both"},
    "btc926": {"label": "Bitcoin · 9 / 26 / 52 (standard)", "sym": "BTC-USD",
               "sp": dict(_ICHI_STD, wk_cloud=0, adx_min=0.0), "dir": "both"},
    "btc1030": {"label": "Bitcoin · 10 / 30 / 60 (24/7 markets)", "sym": "BTC-USD",
                "sp": {"tenkan": 10, "kijun": 30, "senkou": 60, "wk_cloud": 0, "adx_min": 0.0}, "dir": "both"},
    "btc2060": {"label": "Bitcoin · 20 / 60 / 120 (slow)", "sym": "BTC-USD",
                "sp": {"tenkan": 20, "kijun": 60, "senkou": 120, "wk_cloud": 0, "adx_min": 0.0}, "dir": "both"},
    "standard": {"label": "Standard · 9 / 26 / 52 · no market rule", "sym": None,
                 "sp": dict(_ICHI_STD, wk_cloud=0, adx_min=0.0), "dir": "both"},
}
ICHI_VARIANTS = [("9 / 26 / 52", {"tenkan": 9, "kijun": 26, "senkou": 52}),
                 ("10 / 30 / 60", {"tenkan": 10, "kijun": 30, "senkou": 60}),
                 ("20 / 60 / 120", {"tenkan": 20, "kijun": 60, "senkou": 120})]
# v5.3 — Ichimoku yalnızca bu dört piyasada taranır / işlem görür (sembol, ad, ön ayar)
ICHI_MARKETS = [("GC=F", "Gold", "gold"), ("SI=F", "Silver", "silver"), ("CL=F", "Crude oil (WTI)", "oil"),
                ("BTC-USD", "Bitcoin", "btc")]
# v5.14 (sahibin kararı): Ichimoku BOTU yalnızca Bitcoin'de işlem yapar (backtest 2006–2026: kazancın neredeyse
#   tamamı Bitcoin'den; altın PF 1,18, gümüş 1,02). Tahta ve backtest dört piyasayı göstermeye devam eder.
ICHI_BOT_MARKETS = ("BTC-USD",)
# v5.15 (sahibin kararı): Ichimoku botu SABİT Kumo breakout (mod 0, Kijun izli stop) — kademeli giriş ve otomatik
#   aşama seçimi yok (backtest: otomatik seçim Bitcoin'de PF 3,2 → 2,0 düşürdü). Bitcoin ayarı 10/30/60.
ICHI_BOT_MODE = 0
ICHI_BOT_BTC = "btc1030"
ICHI_BTC = ("btc926", "btc1030", "btc2060")
ICHI_MODES = {0: "Kumo breakout + Kijun trail", 1: "Staged Kumo entry (⅓ into the cloud, ⅔ on the breakout)"}


def ichi_bot_params():
    """v5.15 — die festen Einstellungen des Ichimoku-Bots (Bitcoin 10/30/60, Kumo breakout) + Bot-Kennung für die Karte."""
    return dict(ichi_market_params("BTC-USD", ICHI_BOT_BTC, ICHI_BOT_MODE), bot=1)


def ichi_market_params(sym, btc="btc1030", mode=0, bounce=1, max_atr=2.0):
    """Bir Ichimoku piyasasının ayarları: piyasanın ön ayarı + seçilen mod (Bitcoin'de seçilen varyant)."""
    pk = {"GC=F": "gold", "SI=F": "silver", "CL=F": "oil"}.get(str(sym or "").upper())
    if pk is None:
        pk = btc if btc in ICHI_BTC else ("btc1030" if str(sym or "").upper() == "BTC-USD" else "standard")
    return strat_params("ichimoku", dict(ICHI_PRESETS[pk]["sp"], mode=int(mode or 0), bounce=int(bounce),
                                         max_atr=float(max_atr)))


def ichi_market_name(sym):
    return next((n for s_, n, _ in ICHI_MARKETS if s_ == str(sym or "").upper()), str(sym or ""))
ST_FRESH = 3          # kırılım kaç gün "taze" sayılır (liste rozeti)
ST_BOT_FRESH = 1      # bot en geç kaç gün sonra hâlâ alır
# v5.6 — Ichimoku tazelik filtresi: sinyal gücü ilk Kumo kırılımından (günlük kapanış bulutun dışına) bu yana geçen
# mum sayısına bağlı. 1–3. mum: Strong breakout / armed (yeni giriş) · 4–10: Mature trend / aging (giriş yok, tut ya
# da Kijun geri çekilmesini bekle) · >10: kırılım sinyali yok (nötr — sıradaki kurulum: Kijun bounce / second entry)
ICHI_FRESH = 3
ICHI_AGING = 10
C_TREND, C_ENTRY, C_STOP, C_ON, C_POLE, C_FLAG = "#A78BFA", "#F5B544", "#F87171", "#3DDC97", "#3DDC97", "#22D3EE"


def strat_params(key, over=None):
    """Strateji ayarları: varsayılan + kullanıcı değerleri (sınırlar içinde)."""
    base = dict(STRAT_PARAMS.get(key) or {})
    for k, v in (over or {}).items():
        if k not in base:
            continue
        try:
            v = type(base[k])(v)
        except (TypeError, ValueError):
            continue
        lo, hi = STRAT_LIMITS.get(k, (v, v))
        base[k] = type(base[k])(min(max(v, lo), hi))
    if key == "flag" and base["flag_max"] < base["flag_min"]:
        base["flag_max"] = base["flag_min"]
    if key == "donchian2" and base["n_trend"] <= base["n_entry"]:
        base["n_trend"] = base["n_entry"] + 1
    if key == "ichimoku":
        if base["kijun"] <= base["tenkan"]:
            base["kijun"] = base["tenkan"] + 1
        if base["senkou"] <= base["kijun"]:
            base["senkou"] = base["kijun"] + 1
    if key == "wavetrend" and base["n2"] <= base["n1"]:
        base["n2"] = base["n1"] + 1
    if key == "divergence":
        on = [k for k in ("rsi", "macd", "hist", "stoch", "cci", "mom", "obv", "vwmacd", "cmf", "mfi", "willr", "wt")
              if k in set(re.findall(r"[a-z]+", str(base["inds"]).lower()))]
        base["inds"] = ",".join(on or ["rsi", "macd", "obv"])
        base["min_n"] = int(min(base["min_n"], len(base["inds"].split(","))))
        if base["macd_s"] <= base["macd_f"]:
            base["macd_s"] = base["macd_f"] + 1
        if base["wt_n2"] <= base["wt_n1"]:
            base["wt_n2"] = base["wt_n1"] + 1
        if base["tp2_r"] <= base["tp1_r"]:
            base["tp2_r"] = base["tp1_r"] + 0.5
    return base


def strat_info(key, params=None):
    """Stratejinin adı ve herkesin anlayacağı kural adımları (arayüz ve README bunu kullanır)."""
    if key == "donchian2":
        P = strat_params(key, params)
        return {"key": key, "name": "Double Donchian", "icon": "📈", "targets": False,
                "long": "Double Donchian (%d / %d)" % (P["n_trend"], P["n_entry"]),
                "tagline": "Trend following with two price channels: the long one gives the direction, "
                           "the short one gives the entries and the trailing stop.",
                "steps": [("Direction", "A close above the %d-day high switches the long side on. It stays on until "
                                        "price closes below the %d-day low." % (P["n_trend"], P["n_trend"]), C_TREND),
                          ("Entry", "While the direction is on, every close above the %d-day high is bought."
                           % P["n_entry"], C_ENTRY),
                          ("Stop", "The stop sits at the %d-day low and moves up with it day by day — it never "
                                   "moves down." % P["n_exit"], C_STOP),
                          ("Exit", "No price target: the trade ends when price falls to the trailing %d-day low. "
                                   "Winners are allowed to run." % P["n_exit"], C_ON),
                          ("Targets", "None on purpose — the trend decides. Big winners pay for the many small "
                                      "losses; the bot never sells early at a fixed price.", C_FLAG)]}
    if key == "flag":
        P = strat_params(key, params)
        return {"key": key, "name": "Flag after a strong advance", "icon": "🚩", "targets": True,
                "long": "Flag after a strong advance (≥ %s%%)" % fmt_num(P["min_adv"], 0),
                "tagline": "A fast advance, a short and tight pause, then the breakout to a new high on a "
                           "volume surge.",
                "steps": [("Advance", "Price rises %s%% or more within at most %d trading days (the flagpole)."
                           % (fmt_num(P["min_adv"], 0), P["pole_max"]), C_POLE),
                          ("Flag", "Then %d to %d tight candles: the pullback stays within %s%% of the high, gives "
                                   "back at most %s%% of the advance, and the candles are smaller than during the "
                                   "advance." % (P["flag_min"], P["flag_max"], fmt_num(P["max_depth"], 0),
                                                 fmt_num(P["max_retr"], 0)), C_FLAG),
                          ("Entry", "Buy the close above the base high with volume of at least %s× the 20-day "
                                    "average." % fmt_num(P["vol_x"], 1), C_ENTRY),
                          ("Stop", "Just below the low of the flag.", C_STOP),
                          ("Exit", "Sell 40%% at %sR (the stop then moves to the entry); the rest runs to the "
                                   "measured move — the height of the advance added to the breakout."
                           % fmt_num(P["tp1_r"], 1), C_ON)]}
    if key == "ichimoku":
        P = strat_params(key, params)
        t_, k_, sn = P["tenkan"], P["kijun"], P["senkou"]
        is_bot = bool((params or {}).get("bot"))          # v5.15: Karte im Bot-Formular (feste Bitcoin-Regel)
        rules = []
        if P["wk_cloud"]:
            rules.append("the last completed week closed above the weekly cloud (short: below)")
        if P["adx_min"] > 0:
            rules.append("ADX (14) at least %s" % fmt_num(P["adx_min"], 0))
        rule_txt = ("Market rule: " + " and ".join(rules) + ".") if rules else "No extra market rule."
        mkts = ("Gold, silver, crude oil (WTI) and Bitcoin on the board — the bot trades Bitcoin only (v5.14). "
                "Long and short, everything on daily closes.")
        if int(P["mode"]) == 1:
            return {"key": key, "name": "Ichimoku staged Kumo entry", "icon": "☁️", "targets": False,
                    "long": "Ichimoku — staged Kumo entry (%d / %d / %d)" % (t_, k_, sn),
                    "tagline": mkts + " A small first position when price enters the cloud, the rest when it "
                                      "leaves the cloud on the other side.",
                    "steps": [("Stage 1 · into the cloud",
                               "A close back inside the cloud after closing below it opens ⅓ of the position "
                               "(short: entering the cloud from above). " + rule_txt, C_FLAG),
                              ("Stop for stage 1", "Just below the cloud bottom (short: above the cloud top) — out "
                                                   "if a close falls back out of the cloud.", C_STOP),
                              ("Stage 2 · out of the cloud",
                               "A close above the cloud (short: below it) adds the remaining ⅔ — or opens ⅔ if "
                               "stage 1 was skipped.", C_ON),
                              ("Trail", "After stage 2 both parts trail on the Kijun (%d): out on the first close "
                                        "below it (short: above). No price target." % k_, C_ENTRY),
                              ("Settings", "Tenkan %d · Kijun %d · Senkou B %d — the cloud is drawn %d candles "
                                           "ahead." % (t_, k_, sn, k_), C_TREND)]}
        return {"key": key, "name": "Ichimoku Kumo breakout", "icon": "☁️", "targets": False,
                "long": "Ichimoku — Kumo breakout with Kijun trail (%d / %d / %d)" % (t_, k_, sn),
                "tagline": ("The bot trades Bitcoin only, always as a Kumo breakout with the Bitcoin settings %d / %d / %d "
                            "— long and short, everything on daily closes." % (t_, k_, sn)) if is_bot else
                           (mkts + " One rule set for every market — only the settings change (weekly-cloud rule "
                                   "for gold / silver, ADX ≥ 20 for oil, three span variants for Bitcoin)."),
                "steps": [("Breakout", "Close above the cloud (above Senkou A and B) with Tenkan (%d) above "
                                       "Kijun (%d). Short: close below the cloud, Tenkan below Kijun. %s"
                           % (t_, k_, rule_txt), C_TREND),
                          ("Chikou check", "Today's close is above the close %d candles ago (short: below) — the "
                                           "past is not in the way." % k_, C_FLAG),
                          ("Not chasing", "Entry only while price is at most %s ATR away from the Kijun, so the "
                                          "risk / reward stays sensible." % fmt_num(P["max_atr"], 1), C_ENTRY),
                          ("Second entry", "Kijun bounce: in a running trend, enter the pullback to the Kijun once "
                                           "price closes back beyond the Tenkan." + ("" if P["bounce"] else
                                           " (switched off)"), C_ON),
                          ("Exit", "Initial stop just beyond the Kijun; afterwards trail — out as soon as a close "
                                   "is on the other side of the Kijun. No price target.", C_STOP)]}
    if key == "wavetrend":
        P = strat_params(key, params)
        return {"key": key, "name": "WaveTrend + NW envelope", "icon": "🌊", "targets": True,
                "long": "WaveTrend cross + volume + Nadaraya-Watson envelope (%d / %d)" % (P["n1"], P["n2"]),
                "tagline": "Buys the washed-out dip: the WaveTrend oscillator turns up in oversold territory "
                           "right where price touches the lower Nadaraya-Watson band, confirmed by volume. "
                           "The band is computed without look-ahead (endpoint method, no repainting).",
                "steps": [("Oversold", "WaveTrend (%d / %d) is below −%d — the selling is stretched."
                           % (P["n1"], P["n2"], int(P["os"])), C_TREND),
                          ("At the band", "Price touches or dips below the lower Nadaraya-Watson envelope "
                                          "(Gaussian kernel, ±%s× mean error)." % fmt_num(P["nw_mult"], 1), C_FLAG),
                          ("Trigger", "WaveTrend crosses back above its signal line, with volume at least %s× "
                                      "the 20-day average." % fmt_num(P["vol_x"], 1), C_ENTRY),
                          ("Targets", "Sell 40% at the NW mid-line (stop moves to the entry); the rest runs to "
                                      "the upper band.", C_ON),
                          ("Stop", "Below the low of the dip — and out early if WaveTrend crosses down again "
                                   "above zero.", C_STOP)]}
    if key == "divergence":
        P = strat_params(key, params)
        on = div_inds(P)
        kinds = {0: "regular", 1: "hidden", 2: "regular or hidden"}[int(P["kinds"])]
        return {"key": key, "name": "Divergence (many indicators)", "icon": "🔀", "targets": True,
                "long": "Divergence for many indicators — at least %d of %d" % (P["min_n"], len(on)),
                "tagline": "Price makes a new low (high) but the oscillators and volume indicators do not: the move is "
                           "running out of steam. The more indicators disagree at the same time, the stronger the "
                           "signal. Long and short, confirmed pivots only — nothing repaints.",
                "steps": [("Pivots", "Swing lows / highs of the %s with %d candles on each side; only pivots that are "
                                     "already confirmed count — up to %d pivots and %d candles back."
                           % ("close" if not int(P["src"]) else "candle lows / highs", P["prd"], P["maxpp"],
                              P["maxbars"]), C_TREND),
                          ("Divergence", "Each of the %d indicators (%s) is checked for a %s divergence: price makes a "
                                         "lower low but the indicator a higher low (bearish: mirrored), and nothing in "
                                         "between crosses the line." % (len(on), ", ".join(DIV_IND[k]["name"] for k in on),
                                                                      kinds), C_FLAG),
                          ("Signal", "At least %d indicators diverge at the same time and the indicator or the close has "
                                     "turned on the last candle%s." % (P["min_n"], " — only in the direction of the "
                                                                       "200-day average" if int(P["trend"]) else ""),
                           C_ENTRY),
                          ("Stop", "Just beyond the divergence extreme (0.2 ATR buffer) — no trade if that is more than "
                                   "%s ATR away." % fmt_num(P["risk_atr"], 1), C_STOP),
                          ("Targets", "Sell 40 %% at the neckline (the swing between the two lows / highs, at least "
                                      "%sR); the rest runs to %sR." % (fmt_num(P["tp1_r"], 1), fmt_num(P["tp2_r"], 1)),
                           C_ON)]}
    if (params or {}).get("bot"):           # v5.14: der Bot handelt nur Long und nur bei passendem Markt
        return {"key": "ai", "name": "Pattern breakout", "icon": "🤖", "targets": True,
                "long": "Pattern breakout (AI Opportunities) — bot: long only",
                "tagline": "Your bullish Short Term patterns — bull flag, bull pennant, symmetrical triangle, rectangle / "
                           "range and resistance breakout — confirmed on the 15-minute chart. A confirming candle "
                           "adds a bonus. The bot never shorts and buys only while the market is healthy.",
                "steps": [("Trend & market", "Price above the 21- and 50-day EMA, and SPY and QQQ above their 50-day "
                                             "EMA — otherwise no new buys.", C_TREND),
                          ("Pattern", "Bull flag, bull pennant (also falling-wedge shaped), symmetrical triangle, "
                                      "rectangle / range or resistance breakout.", C_FLAG),
                          ("Entry", "Breakout or retest of the pattern line, confirmed on the 15-minute chart. A "
                                    "bullish candle (hammer, engulfing, morning star, dragonfly doji, three soldiers, "
                                    "rising three methods) is a bonus — none = no bonus, no penalty.", C_ENTRY),
                          ("Stop", "Below the last daily candle, the nearest band or the breakout level.", C_STOP),
                          ("Exit", "40% at TP1 (next band), the rest at TP2 or by the 2 × ATR trailing stop — no "
                                   "time limit.", C_ON)]}
    if (params or {}).get("bt26"):          # v5.58: Scanner mit den Backtest-Regeln 2026/27 (Bots unverändert)
        R = BT26
        return {"key": "ai", "name": "Pattern breakout", "icon": "🤖", "targets": True,
                "long": "Pattern breakout (AI Opportunities) · backtest rules 2026/27",
                "tagline": "Only your Short Term patterns, confirmed on the 15-minute chart — now with the rules "
                           "the 2026 backtest review kept: a volatility gate, a fakeout buffer, a chase guard, "
                           "session timing, a wider minimum stop and a time stop.",
                "steps": [("Trend & volatility", "Longs: price above the 21- and 50-day EMA, SPY and QQQ above "
                                                 "their 50-day EMA. Size by the VIX term structure: VIX below VIX3M "
                                                 "and above realized volatility = full size, negative premium = ½, "
                                                 "VIX above VIX3M = no new longs. Shorts (below both EMAs): ½ size.",
                           C_TREND),
                          ("Pattern", "Longs: bull flag, bull pennant, symmetrical triangle, rectangle / range or "
                                      "resistance breakout. Shorts: descending triangle, range breakdown or head & "
                                      "shoulders below the neckline.", C_FLAG),
                          ("Entry", "Price %s–%s ATR beyond the line (fakeout buffer, no chasing) or a retest of "
                                    "it, a strong breakout close, confirmed on the 15-minute chart. Breaks in the "
                                    "first hour count most; a retest slower than 60 minutes waits for a new push. "
                                    "While today's daily candle is open the signal is provisional."
                           % (fmt_num(R["buffer_atr"], 2), fmt_num(R["chase_atr"], 1)), C_ENTRY),
                          ("Stop", "Beyond the last daily candle, the nearest band or the breakout level — but at "
                                   "least %s ATR away (stop-run guard); risk %s%% of the account × size."
                           % (fmt_num(R["min_stop_atr"], 0), fmt_num(R["risk_pct"], 0)), C_STOP),
                          ("Exit", "40%% at TP1 (next band), the rest at TP2 or by the trailing stop. Time stop: "
                                   "no TP1 within %d trading days → out at the close." % R["time_stop"], C_ON)]}
    return {"key": "ai", "name": "Pattern breakout", "icon": "🤖", "targets": True,
            "long": "Pattern breakout (AI Opportunities)",
            "tagline": "Only your Short Term patterns — bull flag, bull pennant, symmetrical and descending triangle, "
                       "rectangle / range, resistance breakout and head & shoulders — confirmed on the 15-minute "
                       "chart. A confirming candle adds a bonus.",
            "steps": [("Trend", "Longs: price above the 21- and 50-day EMA. Shorts: below both.", C_TREND),
                      ("Pattern", "Longs: bull flag, bull pennant (also falling-wedge shaped), symmetrical triangle, "
                                  "rectangle / range or resistance breakout. Shorts: descending triangle, range "
                                  "breakdown or head & shoulders below the neckline.", C_FLAG),
                      ("Entry", "Breakout or retest of the pattern line, confirmed on the 15-minute chart. A "
                                "confirming candle in the trade's direction (hammer, engulfing, morning / evening "
                                "star, dragonfly doji, three soldiers, rising / falling three methods) is a bonus — "
                                "none = no bonus, no penalty.", C_ENTRY),
                      ("Stop", "Beyond the last daily candle, the nearest band or the breakout level.", C_STOP),
                      ("Exit", "40% at TP1 (next band), the rest at TP2 or by the trailing stop.", C_ON)]}


# ---------------------------------------------------------------- Doppelter Donchian
def donchian_series(df, n_trend=120, n_entry=20, n_exit=20):
    """İki kanal. Tüm seviyeler bir ÖNCEKİ barlardan hesaplanır (bugünkü bar dahil değil) → geleceğe bakmaz.
    dir: +1 = son kırılım 120 günlük zirvenin üstüne, −1 = dibin altına, 0 = henüz yok."""
    H, L = df["High"].astype(float), df["Low"].astype(float)
    c = df["Close"].to_numpy(float)
    nt, ne, nx = int(n_trend), int(n_entry), int(n_exit)
    hi_t = H.rolling(nt, min_periods=nt).max().shift(1).to_numpy(float)
    lo_t = L.rolling(nt, min_periods=nt).min().shift(1).to_numpy(float)
    hi_e = H.rolling(ne, min_periods=ne).max().shift(1).to_numpy(float)
    lo_e = L.rolling(ne, min_periods=ne).min().shift(1).to_numpy(float)
    lo_x = L.rolling(nx, min_periods=nx).min().shift(1).to_numpy(float)
    hi_x = H.rolling(nx, min_periods=nx).max().shift(1).to_numpy(float)
    dirn = np.zeros(len(c), dtype=int)
    d = 0
    for i in range(len(c)):
        if hi_t[i] == hi_t[i]:
            if c[i] > hi_t[i]:
                d = 1
            elif c[i] < lo_t[i]:
                d = -1
        dirn[i] = d
    return {"hi_t": hi_t, "lo_t": lo_t, "hi_e": hi_e, "lo_e": lo_e, "lo_x": lo_x, "hi_x": hi_x, "dir": dirn,
            "c": c, "h": H.to_numpy(float), "l": L.to_numpy(float), "o": df["Open"].to_numpy(float),
            "n_exit": nx}


def donchian_sim(s, start=1):
    """Yalnızca kural mantığı (long): [{'ei' sinyal barı,'level','entry','stop','xi','exit'}]; açık işlem xi=None."""
    C, L, O, nx = s["c"], s["l"], s["o"], s["n_exit"]
    out, pos = [], None
    for i in range(max(1, int(start)), len(C)):
        if pos is not None:
            lx = s["lo_x"][i]
            if lx == lx:
                pos["stop"] = max(pos["stop"], float(lx))
            if L[i] <= pos["stop"]:
                pos["xi"], pos["exit"] = i, float(min(O[i], pos["stop"]))
                out.append(pos)
                pos = None
                continue
        he = s["hi_e"][i]
        if pos is None and s["dir"][i] == 1 and he == he and C[i] > he:
            pos = {"ei": i, "level": float(he), "entry": float(C[i]), "xi": None, "exit": None,
                   "stop": float(np.nanmin(L[max(0, i - nx + 1):i + 1]))}
    if pos is not None:
        out.append(pos)
    return out


def _vx_at(df, i, n=20):
    """i. barın hacmi / önceki n barın ortalaması; son (yarım) bar için günün ilerleyişine göre büyütülür."""
    v = pd.to_numeric(df["Volume"], errors="coerce").to_numpy(float)
    if i == len(v) - 1:
        r = vol_ratio(df, n)[0]
        if r == r:
            return float(r)
    base = v[max(0, i - n):i]
    m = float(np.nanmean(base)) if len(base) else 0.0
    return float(v[i] / m) if m > 0 and v[i] == v[i] else 1.0


def strat_donchian(df, n_trend=120, n_entry=20, n_exit=20, **_):
    """Son barın durumu. Yön kapalıysa None. state: breakout (taze kırılım) · retest · running (işlem sürüyor)
    · armed (yön açık, 20 günlük zirvenin kırılması bekleniyor)."""
    nt, ne, nx = int(n_trend), int(n_entry), int(n_exit)
    if df is None or len(df) < nt + ne + 2:
        return None
    s = donchian_series(df, nt, ne, nx)
    last = len(df) - 1
    C, L = s["c"], s["l"]
    px = float(C[last])
    if s["dir"][last] != 1 or not _ok(s["hi_e"][last]):
        return None
    a = _last(atr(df, 14)) or px * 0.02
    k = last
    while k > 0 and s["dir"][k - 1] == 1:
        k -= 1
    stop_now = float(np.nanmin(L[max(0, last - nx + 1):last + 1]))
    trades = donchian_sim(s, start=max(1, k))
    t = trades[-1] if trades and trades[-1]["xi"] is None else None
    cpos = _close_pos(df)
    age = last - k
    if t is not None:
        since = last - t["ei"]
        level = t["level"]
        vx = _vx_at(df, t["ei"])
        if since <= ST_FRESH and px >= level - 0.35 * a:
            state = "breakout" if px >= level else "retest"
            conf = 0.60 + (0.15 if vx >= 1.5 else 0.06 if vx >= 1.1 else -0.05) + (0.10 if cpos >= 0.65 else 0.0) \
                + (0.05 if age <= 60 else 0.0)
            name = "Break of the %d-day high" % ne
            note = ("close above the %d-day high %s · direction on for %d days (%d-day high cleared) · volume %sx"
                    % (ne, fmt_num(level, 2), age, nt, fmt_num(vx, 1)))
        else:
            state, conf = "running", 0.50
            name = "Trend trade running"
            note = ("in the trade for %d days since the break of %s · trailing stop now %s"
                    % (since, fmt_num(level, 2), fmt_num(max(t["stop"], stop_now), 2)))
        stop = max(float(t["stop"]), stop_now) if state == "running" else stop_now
    else:
        since, level, vx = 0, float(s["hi_e"][last]), _vx_at(df, last)
        dist = (level / px - 1) * 100 if px else 0.0
        state = "armed"
        conf = 0.45 + (0.15 if dist <= 2 else 0.08 if dist <= 5 else 0.0)
        name = "Armed below %d-day high" % ne
        note = ("direction on for %d days — waiting for a close above the %d-day high %s (%s%% away)"
                % (age, ne, fmt_num(level, 2), fmt_num(max(0.0, dist), 1)))
        stop = stop_now
    return {"key": "donchian2", "name": name, "kind": "bull", "level": float(level), "lower": float(stop),
            "state": state, "bars_since": int(since), "conf": round(min(1.0, max(0.15, conf)), 2),
            "vol_x": round(float(vx), 2), "vol_ok": True, "note": note, "start": int(k), "stop": float(stop),
            "dir_i": int(k), "dir_bars": int(age), "hi_t": float(s["hi_t"][last]) if _ok(s["hi_t"][last]) else None,
            "n_trend": nt, "n_entry": ne, "n_exit": nx}


# ---------------------------------------------------------------- Flagge nach starkem Anstieg
def _flag_at(h, l, c, v, e, P):
    """e = bazın (bayrağın) son barı. Direk + bayrak geometrisi ya da None.
    p = direğin tepesi (bazın en yüksek noktası), q = direğin dibi; bayrak barları p+1 … e."""
    fmin, fmax = int(P["flag_min"]), int(P["flag_max"])
    lo = e - fmax
    if lo < 3 or e >= len(h):
        return None
    p = lo + int(np.nanargmax(h[lo:e + 1]))
    f = e - p
    if f < fmin or f > fmax:
        return None
    if p == lo and h[p] < np.nanmax(h[max(0, p - 3):p]):        # asıl tepe daha geride → baz çok uzun
        return None
    q0 = max(0, p - int(P["pole_max"]))
    q = q0 + int(np.nanargmin(l[q0:p + 1]))
    if p - q < 2 or l[q] <= 0:
        return None
    adv = h[p] / l[q] - 1
    if adv * 100 < float(P["min_adv"]):
        return None
    base_hi, base_lo = float(h[p]), float(np.nanmin(l[p + 1:e + 1]))
    depth = (base_hi - base_lo) / base_hi
    retr = (base_hi - base_lo) / max(base_hi - l[q], 1e-9)
    if depth * 100 > float(P["max_depth"]) or retr * 100 > float(P["max_retr"]):
        return None
    rng = (h - l) / np.where(c > 0, c, np.nan)
    r_pole = float(np.nanmean(rng[q:p + 1]))
    r_flag = float(np.nanmean(rng[p + 1:e + 1]))
    tight = r_flag / r_pole if r_pole > 0 else 1.0
    if tight > 1.0:                                             # "enge Kerzen": bayrak mumları direkten küçük
        return None
    v_pole = float(np.nanmean(v[q:p + 1])) if len(v) else 0.0
    volr = float(np.nanmean(v[p + 1:e + 1])) / v_pole if v_pole > 0 else 1.0
    return {"q": int(q), "p": int(p), "e": int(e), "f": int(f), "adv": float(adv * 100), "pole_bars": int(p - q),
            "base_hi": base_hi, "base_lo": base_lo, "pole_lo": float(l[q]), "pole_h": float(base_hi - l[q]),
            "depth": float(depth * 100), "retr": float(retr * 100), "tight": float(tight), "volr": float(volr)}


def strat_flag(df, **params):
    """Son barın durumu: breakout (baz zirvesi kırıldı) · retest · forming (bayrak sürüyor). Yoksa None."""
    P = strat_params("flag", params)
    if df is None or len(df) < P["flag_max"] + 12:
        return None
    h, l, c = (df[k].to_numpy(float) for k in ("High", "Low", "Close"))
    v = pd.to_numeric(df["Volume"], errors="coerce").fillna(0.0).to_numpy(float)
    last = len(df) - 1
    px = float(c[last])
    a = _last(atr(df, 14)) or px * 0.02

    def pack(g, state, b, since, vx):
        vol_ok = bool(vx >= float(P["vol_x"]))
        level = g["base_hi"]
        if state == "forming":
            dist = (level / px - 1) * 100 if px else 0.0
            name = "Flag forming (day %d)" % g["f"]
            note = ("+%s%% in %d days, then %d tight candles (pullback %s%%) — buy trigger: close above %s on "
                    "≥ %s× volume (%s%% away)" % (fmt_num(g["adv"], 0), g["pole_bars"], g["f"],
                                                 fmt_num(g["depth"], 1), fmt_num(level, 2),
                                                 fmt_num(P["vol_x"], 1), fmt_num(max(0.0, dist), 1)))
            conf = 0.45 + (0.10 if g["tight"] <= 0.7 else 0.04) + (0.08 if g["volr"] <= 0.8 else 0.0) \
                + (0.07 if dist <= 3 else 0.0)
        else:
            name = "Flag breakout" if state == "breakout" else "Flag retest"
            note = ("+%s%% in %d days, %d-candle flag (pullback %s%%), base high %s cleared · volume %sx%s"
                    % (fmt_num(g["adv"], 0), g["pole_bars"], g["f"], fmt_num(g["depth"], 1), fmt_num(level, 2),
                       fmt_num(vx, 1), "" if vol_ok else " — below the %s× surge" % fmt_num(P["vol_x"], 1)))
            conf = 0.55 + (0.18 if vol_ok else -0.10) + (0.08 if g["tight"] <= 0.7 else 0.03) \
                + (0.06 if g["volr"] <= 0.8 else 0.0) + (0.06 if g["adv"] >= 50 else 0.0) \
                + (0.05 if state == "breakout" else 0.0)
        return {"key": "flag", "name": name, "kind": "bull", "level": float(level),
                "lower": float(g["base_lo"]), "stop": float(g["base_lo"] - 0.1 * a), "state": state,
                "bars_since": int(since), "conf": round(min(1.0, max(0.15, conf)), 2), "vol_x": round(float(vx), 2),
                "vol_ok": vol_ok, "note": note, "start": g["q"], "b": b, **g}

    for k in range(0, ST_FRESH + 1):                    # kırılım bugün ya da en fazla ST_FRESH gün önce
        b = last - k
        g = _flag_at(h, l, c, v, b - 1, P)
        if not g or not (c[b] > g["base_hi"]):
            continue
        if k > 0 and float(np.nanmin(l[b + 1:last + 1])) <= g["base_lo"]:   # sonradan bayrağın dibine düştüyse geçersiz
            continue
        d = (px - g["base_hi"]) / a
        if d < -1.0:
            continue
        return pack(g, "breakout" if d >= 0 else "retest", int(b), k, _vx_at(df, b))
    g = _flag_at(h, l, c, v, last, P)
    if g and c[last] <= g["base_hi"]:
        return pack(g, "forming", None, 0, _vx_at(df, last))
    return None


# ---------------------------------------------------------------- Ichimoku (v5.1)
def ichimoku_series(df, tenkan=9, kijun=26, senkou=52):
    """Ichimoku bileşenleri. Bulut BUGÜNE kaydırılmış hâliyle verilir (spanA/B = kijun dönem önce hesaplanan
    değerler) — yani c[i] > spanA[i] doğrudan "kapanış bulutun üstünde" demektir. Geleceğe bakış yok."""
    H, L, C = df["High"].astype(float), df["Low"].astype(float), df["Close"].astype(float)
    t_, k_, s_ = int(tenkan), int(kijun), int(senkou)

    def mid(n):
        return (H.rolling(n, min_periods=n).max() + L.rolling(n, min_periods=n).min()) / 2
    ten, kij = mid(t_), mid(k_)
    spa = ((ten + kij) / 2).shift(k_)              # bugünün üstündeki bulut
    spb = mid(s_).shift(k_)
    return {"ten": ten.to_numpy(float), "kij": kij.to_numpy(float), "spa": spa.to_numpy(float),
            "spb": spb.to_numpy(float), "c": C.to_numpy(float), "h": H.to_numpy(float), "l": L.to_numpy(float),
            "disp": k_,
            "ten_f": ten.to_numpy(float), "kij_f": kij.to_numpy(float)}


def ichi_kumo_ages(s, short=False):
    """v5.6 — her bar için: kapanış kaç mumdur kesintisiz bulutun dışında? 1 = ilk kırılım mumu (önceki kapanış
    bulutun içinde ya da öbür yanındaydı), 0 = kapanış bulutun dışında değil. short: bulutun altı."""
    c, a_, b_ = s["c"], s["spa"], s["spb"]
    n = len(c)
    out = np.zeros(n, dtype=int)
    run = 0
    for j in range(n):
        if _ok(a_[j]) and _ok(b_[j]) and ((c[j] < min(a_[j], b_[j])) if short else (c[j] > max(a_[j], b_[j]))):
            run += 1
        else:
            run = 0
        out[j] = run
    return out


def ichi_fresh_trigger(s, ages, rule, av, P, i, short=False):
    """v5.6 — klasik modda kırılım girişi: i. bar, taze pencerede (Kumo yaşı 1–ICHI_FRESH) giriş koşullarının
    (bulut + Tenkan/Kijun + Chikou + piyasa kuralı + ≤ max_atr Kijun mesafesi) İLK tuttuğu gün mü?
    Geçmiş testi, grafikteki noktalar ve tahta aynı kuralı kullanır."""
    def ok(j):
        if j < 1 or not (1 <= int(ages[j]) <= ICHI_FRESH) or not rule[j] or not _ichi_ok(s, j, short):
            return False
        kj, c_ = s["kij"][j], s["c"][j]
        a = av[j] if (av is not None and av[j] == av[j]) else c_ * 0.02
        if not _ok(kj) or a <= 0:
            return False
        return ((kj - c_) if short else (c_ - kj)) <= float(P["max_atr"]) * a
    return ok(i) and not ok(i - 1)


def ichi_grade(age):
    """Kırılım yaşına göre sinyal kademesi: 'strong' (1–3) · 'aging' (4–10) · 'late' (>10) · 'none' (0)."""
    age = int(age or 0)
    if age <= 0:
        return "none"
    if age <= ICHI_FRESH:
        return "strong"
    if age <= ICHI_AGING:
        return "aging"
    return "late"


def ichi_age_text(age):
    """'candle 2 of 3' · 'candle 6 — aging' · 'candle 14 — no breakout signal'."""
    g = ichi_grade(age)
    if g == "strong":
        return "candle %d of %d" % (age, ICHI_FRESH)
    if g == "aging":
        return "candle %d — aging" % age
    if g == "late":
        return "candle %d — no breakout signal" % age
    return "not beyond the cloud"


def _ichi_ok(s, i, short=False):
    """i. barın kapanışında 1–3 numaralı giriş koşulları (bulut + Tenkan/Kijun + Chikou)."""
    c, k_ = s["c"], s["disp"]
    if i < k_ or not (_ok(s["spa"][i]) and _ok(s["spb"][i]) and _ok(s["ten"][i]) and _ok(s["kij"][i])):
        return False
    if short:
        return (c[i] < min(s["spa"][i], s["spb"][i]) and s["ten"][i] < s["kij"][i] and c[i] < c[i - k_])
    return (c[i] > max(s["spa"][i], s["spb"][i]) and s["ten"][i] > s["kij"][i] and c[i] > c[i - k_])


def _ichi_trend_ok(s, i, short=False):
    """Geri çekilme girişi için trend şartı: bulutun üstünde (short: altında) + Chikou temiz. (Tenkan kısa vadeli
    olduğundan sağlıklı bir Kijun geri çekilmesinde geçici olarak Kijun'un öbür yanına sarkabilir — burada
    aranmaz; tetik zaten 'Tenkan'ın öbür yanına kapanış'tır.)"""
    c, k_ = s["c"], s["disp"]
    if i < k_ or not (_ok(s["spa"][i]) and _ok(s["spb"][i])):
        return False
    if short:
        return c[i] < min(s["spa"][i], s["spb"][i]) and c[i] < c[i - k_]
    return c[i] > max(s["spa"][i], s["spb"][i]) and c[i] > c[i - k_]


def _ichi_bounce(s, i, short=False):
    """Kijun geri çekilmesi: trend koşulları dururken son 5 barda Kijun'a dokunulmuş ve bugün Tenkan'ın
    üstüne (short: altına) kapanmış (dün değil) olmalı."""
    c, l, h, ten, kij = s["c"], s["l"], s["h"], s["ten"], s["kij"]
    if i < 6 or not (_ok(ten[i]) and _ok(ten[i - 1])):
        return False
    if short:
        touched = any(_ok(kij[j]) and h[j] >= kij[j] * 0.996 for j in range(max(0, i - 5), i + 1))
        return touched and c[i] < ten[i] and c[i - 1] >= ten[i - 1]
    touched = any(_ok(kij[j]) and l[j] <= kij[j] * 1.004 for j in range(max(0, i - 5), i + 1))
    return touched and c[i] > ten[i] and c[i - 1] <= ten[i - 1]


def _ichi_weekly_masks(df, P):
    """Haftalık bulut kuralı (yalnızca TAMAMLANMIŞ haftalar): (yukarı_maske, aşağı_maske) — günlük indeks boyunca.
    yukarı = son tamamlanmış haftanın kapanışı haftalık bulutun ÜSTÜNDE, aşağı = ALTINDA. Veri yetmezse hepsi False."""
    n = len(df)
    up = np.zeros(n, dtype=bool)
    dn = np.zeros(n, dtype=bool)
    w = _weekly(df)
    if w is None or len(w) < 12:
        return up, dn
    try:
        wi = ichimoku_series(w, P["tenkan"], P["kijun"], P["senkou"])
        fin = np.isfinite(wi["spa"]) & np.isfinite(wi["spb"])
        u = pd.Series((wi["c"] > np.fmax(wi["spa"], wi["spb"])) & fin, index=w.index).shift(1)
        d = pd.Series((wi["c"] < np.fmin(wi["spa"], wi["spb"])) & fin, index=w.index).shift(1)
        idx = df.index.tz_localize(None) if getattr(df.index, "tz", None) is not None else df.index
        for ser, out in ((u, up), (d, dn)):
            m = ser.reindex(ser.index.union(idx)).ffill().reindex(idx)
            out[:] = m.fillna(False).to_numpy(dtype=bool)
    except Exception:
        return np.zeros(n, dtype=bool), np.zeros(n, dtype=bool)
    return up, dn


def _ichi_rule_masks(df, P):
    """Piyasa kuralları (stratejinin kendi ayarı): (long_ok, short_ok, açıklama) dizileri."""
    n = len(df)
    lo = np.ones(n, dtype=bool)
    so = np.ones(n, dtype=bool)
    if int(P.get("wk_cloud") or 0):
        up, dn = _ichi_weekly_masks(df, P)
        lo &= up
        so &= dn
    if float(P.get("adx_min") or 0) > 0:
        ax = np.nan_to_num(adx(df, 14)[0].to_numpy(float), nan=0.0) >= float(P["adx_min"])
        lo &= ax
        so &= ax
    return lo, so


def _ichi_rule_note(df, P, short):
    """Son barda piyasa kuralı neden tutmuyor? (kısa açıklama)"""
    bits = []
    if int(P.get("wk_cloud") or 0):
        up, dn = _ichi_weekly_masks(df, P)
        if not (dn[-1] if short else up[-1]):
            bits.append("last week did not close %s the weekly cloud" % ("below" if short else "above"))
    if float(P.get("adx_min") or 0) > 0:
        ax = _last(adx(df, 14)[0])
        if not (_ok(ax) and ax >= float(P["adx_min"])):
            bits.append("ADX %s is below %s" % (fmt_num(ax, 0) if _ok(ax) else "—", fmt_num(P["adx_min"], 0)))
    return " · ".join(bits)


def _ichi_classic(df, s, P, short, a, rule_ok):
    """Kumo kırılımı (mod 0) — bir yön için son barın durumu."""
    last = len(df) - 1
    full_ok = _ichi_ok(s, last, short)
    bounce_ok = bool(P["bounce"]) and _ichi_trend_ok(s, last, short) and _ichi_bounce(s, last, short)
    if not (full_ok or bounce_ok):
        return None
    px, kij = float(s["c"][last]), float(s["kij"][last])
    dist = ((kij - px) if short else (px - kij)) / a if a > 0 else 99.0
    # v5.6: yaş = İLK Kumo kırılımından (kapanışın bulutun dışına çıktığı mum = 1) bu yana geçen mum sayısı —
    # Tenkan/Kijun ya da Chikou sonradan tutsa da sinyal o andan itibaren yaşlanır
    kage = int(ichi_kumo_ages(s, short)[last])
    grade = ichi_grade(kage)
    age = max(0, kage - 1)
    k0 = last - age
    lo_c, hi_c = float(min(s["spa"][last], s["spb"][last])), float(max(s["spa"][last], s["spb"][last]))
    word, side = ("below", "short") if short else ("above", "long")
    base = {"key": "ichimoku", "kind": "bear" if short else "bull", "side": side, "mode": 0,
            "level": lo_c if short else hi_c, "lower": kij,
            "stop": float(kij + 0.25 * a) if short else float(kij - 0.25 * a),
            "vol_x": round(_vx_at(df, last), 2), "vol_ok": True, "start": int(max(0, k0 - P["kijun"])),
            "kij": kij, "ten": float(s["ten"][last]), "dist_atr": round(float(dist), 2), "age": int(age),
            "kumo_age": kage, "grade": grade,
            "trail_kj": int(P["kijun"]), "spa": float(s["spa"][last]), "spb": float(s["spb"][last]),
            "cloud_lo": lo_c, "cloud_hi": hi_c, "atr": float(a)}
    tag = " (short)" if short else ""
    strong = full_ok and grade == "strong"
    brk = "breakdown" if short else "breakout"
    if (strong or bounce_ok) and not rule_ok and dist <= P["max_atr"]:
        why = _ichi_rule_note(df, P, short)
        return dict(base, name="Kumo signal%s — market rule not met" % tag, state="armed",
                    bars_since=0 if (bounce_ok and not strong) else int(age), conf=0.40,
                    note="the Ichimoku signal is there, but " + (why or "the market rule is not met"))
    if strong and dist <= P["max_atr"]:
        conf = 0.62 + (0.10 if dist <= 1.0 else 0.0) + (0.06 if kage == 1 else 0.03 if kage == 2 else 0.0)
        return dict(base, name="Candle %d of %d · strong %s · armed%s" % (kage, ICHI_FRESH, brk, tag),
                    state="breakout", bars_since=int(age), conf=round(min(1.0, conf), 2),
                    note="fresh Kumo %s — the daily close left the cloud %s · Tenkan %s Kijun, Chikou clear · %s ATR "
                         "from the Kijun (max %s) · full signal strength for a new entry"
                         % (brk, "today" if kage == 1 else "%d candles ago" % (kage - 1), "<" if short else ">",
                            fmt_num(dist, 1), fmt_num(P["max_atr"], 1)))
    if bounce_ok and dist <= P["max_atr"]:
        return dict(base, name="Kijun bounce%s · second entry" % tag, state="retest", bars_since=0, conf=0.60,
                    note="follow-up setup: the running trend (candle %d since the Kumo %s) pulled back to the Kijun "
                         "and closed back %s the Tenkan · %s ATR from the Kijun"
                         % (kage, brk, word, fmt_num(dist, 1)))
    if not full_ok:
        return None
    if grade == "strong":                            # taze ama Kijun'dan çok uzak
        return dict(base, name="Candle %d of %d · extended %s the Kijun%s" % (kage, ICHI_FRESH, word, tag),
                    state="armed", bars_since=int(age), conf=0.40,
                    note="fresh %s, but price is %s ATR from the Kijun (max %s) — wait for the pullback or the "
                         "Kijun bounce" % (brk, fmt_num(dist, 1), fmt_num(P["max_atr"], 1)))
    if grade == "aging":                             # 4–10. mum: hareket sürüyor, taze giriş değil
        return dict(base, name="Candle %d · mature trend · aging%s" % (kage, tag), state="aging",
                    bars_since=int(age), conf=0.42,
                    note="the Kumo %s is %d candles old — the move is already running, so this is no fresh entry "
                         "any more: hold an open trade (exit on a close %s the Kijun %s) or wait for the Kijun "
                         "pullback" % (brk, kage, "above" if short else "below", fmt_num(kij, 2)))
    return dict(base, name="Candle %d · no breakout signal%s" % (kage, tag), state="late",
                bars_since=int(age), conf=0.30,
                note="candle %d since the Kumo %s — no breakout signal any more (risk of consolidation or "
                     "exhaustion). Next setup: a Kijun bounce (second entry) · open trades exit on a close %s the "
                     "Kijun %s" % (kage, brk, "above" if short else "below", fmt_num(kij, 2)))


def _ichi_staged_flags(s, i, short):
    """Kademeli mod sinyalleri i. barın kapanışında: (buluta_giriş, kırılım, içeride, öbür_yanda)."""
    c = s["c"]
    if i < 1 or not all(_ok(s[k][j]) for k in ("spa", "spb") for j in (i, i - 1)):
        return False, False, False, False
    lo, hi = min(s["spa"][i], s["spb"][i]), max(s["spa"][i], s["spb"][i])
    lo1, hi1 = min(s["spa"][i - 1], s["spb"][i - 1]), max(s["spa"][i - 1], s["spb"][i - 1])
    inside = lo <= c[i] <= hi
    if short:
        return inside and c[i - 1] > hi1, c[i] < lo and c[i - 1] >= lo1, inside, c[i] < lo
    return inside and c[i - 1] < lo1, c[i] > hi and c[i - 1] <= hi1, inside, c[i] > hi


def _ichi_staged(df, s, P, short, a, rule_ok):
    """Kademeli Kumo girişi (mod 1) — bir yön için son barın durumu.
    Aşama 1: bulutun dışından (long: alttan) içine kapanış → pozisyonun ⅓'ü, stop bulut kenarının hemen dışında.
    Aşama 2: bulutun öbür yanına kapanış → kalan ⅔ (aşama 1 yoksa ⅔ tek başına); sonra Kijun izleme çıkışı."""
    last = len(df) - 1
    _, _, inside, beyond = _ichi_staged_flags(s, last, short)
    if not (inside or beyond):
        return None
    c = s["c"]
    px, kij = float(c[last]), float(s["kij"][last])
    lo_c, hi_c = float(min(s["spa"][last], s["spb"][last])), float(max(s["spa"][last], s["spb"][last]))
    j = last
    if beyond:
        while j - 1 > P["senkou"] and _ichi_staged_flags(s, j - 1, short)[3]:
            j -= 1
        if not _ichi_staged_flags(s, j, short)[1]:         # kesintisiz koşunun başı gerçek bir kırılım mı?
            return None
    else:
        while j - 1 > P["senkou"] and _ichi_staged_flags(s, j - 1, short)[2]:
            j -= 1
        if not _ichi_staged_flags(s, j, short)[0]:         # buluta bu yönden mi girdi? (öbür yönden değilse yok)
            return None
    age = last - j
    tag = " (short)" if short else ""
    kij_ok = _ok(kij) and ((kij > px) if short else (kij < px))
    if beyond:
        stop = (kij + 0.25 * a if kij_ok else hi_c + 0.25 * a) if short else \
            (kij - 0.25 * a if kij_ok else lo_c - 0.25 * a)
    else:
        stop = hi_c + 0.25 * a if short else lo_c - 0.25 * a
    base = {"key": "ichimoku", "kind": "bear" if short else "bull", "side": "short" if short else "long",
            "mode": 1, "stage": 2 if beyond else 1, "level": (lo_c if short else hi_c) if beyond else
            (hi_c if short else lo_c), "lower": kij, "stop": float(stop), "vol_x": round(_vx_at(df, last), 2),
            "vol_ok": True, "start": int(max(0, j - P["kijun"])), "kij": kij, "ten": float(s["ten"][last]),
            "dist_atr": round(float(((kij - px) if short else (px - kij)) / a) if a > 0 else 0.0, 2),
            "age": int(age), "trail_kj": int(P["kijun"]) if beyond else 0, "spa": float(s["spa"][last]),
            "spb": float(s["spb"][last]), "cloud_lo": lo_c, "cloud_hi": hi_c, "atr": float(a)}
    if not beyond:
        base["trail_cloud"] = "%d-%d-%d" % (P["tenkan"], P["kijun"], P["senkou"])
    fresh_win = (age + 1 <= ICHI_FRESH) if beyond else (age <= ST_FRESH)    # v5.6: aşama 2 = Kumo kırılımı 1–3
    if fresh_win and not rule_ok:
        why = _ichi_rule_note(df, P, short)
        return dict(base, name="Stage %d signal%s — market rule not met" % (base["stage"], tag), state="armed",
                    bars_since=int(age), conf=0.40,
                    note="the cloud signal is there, but " + (why or "the market rule is not met"))
    if beyond:
        kage = age + 1                                   # v5.6: mum 1 = bulutun dışına ilk kapanış
        base.update({"kumo_age": kage, "grade": ichi_grade(kage)})
        if kage <= ICHI_FRESH:
            return dict(base, name="Stage 2 · candle %d of %d · strong %s%s"
                        % (kage, ICHI_FRESH, "breakdown" if short else "breakout", tag), state="breakout",
                        bars_since=int(age), conf=round(0.62 + (0.06 if age == 0 else 0.0), 2),
                        note="close %s the cloud — add the remaining ⅔ (or open ⅔ if stage 1 was skipped) · "
                             "candle %d of %d · both parts trail on the Kijun %s"
                             % ("below" if short else "above", kage, ICHI_FRESH, fmt_num(kij, 2)))
        if kage <= ICHI_AGING:
            return dict(base, name="Stage 2 · candle %d · mature trend · aging%s" % (kage, tag), state="aging",
                        bars_since=int(age), conf=0.42,
                        note="the stage-2 close is %d candles old — no fresh entry; hold (exit on a close %s the "
                             "Kijun %s) or wait for the pullback" % (kage, "above" if short else "below",
                                                                    fmt_num(kij, 2)))
        return dict(base, name="Stage 2 · candle %d · no breakout signal%s" % (kage, tag),
                    state="late", bars_since=int(age), conf=0.30,
                    note="candle %d since the cloud exit — no breakout signal any more · open trades exit on a "
                         "close %s the Kijun %s" % (kage, "above" if short else "below", fmt_num(kij, 2)))
    if age <= ST_FRESH:
        return dict(base, name="Stage 1 · into the cloud%s" % tag, state="cloud_in", bars_since=int(age),
                    conf=round(0.55 + (0.05 if age == 0 else 0.0), 2),
                    note="closed inside the cloud after closing %s it — open ⅓ · stop %s the cloud %s (%s) · "
                         "stage 2 on a close %s %s" % ("above" if short else "below", "above" if short else "below",
                                                        "top" if short else "bottom", fmt_num(stop, 2),
                                                        "below" if short else "above",
                                                        fmt_num(lo_c if short else hi_c, 2)))
    return dict(base, name="Inside the cloud%s · stage 1 held" % tag, state="running", bars_since=int(age),
                conf=0.45, note="stage 1 open for %d days — stage 2 on a close %s %s; out on a close %s %s"
                                % (age, "below" if short else "above", fmt_num(lo_c if short else hi_c, 2),
                                   "above" if short else "below", fmt_num(hi_c if short else lo_c, 2)))


_ICHI_STATE_ORDER = {"breakout": 0, "retest": 0, "cloud_in": 0, "armed": 1, "aging": 2, "running": 2, "late": 3}


def strat_ichimoku(df, tenkan=9, kijun=26, senkou=52, max_atr=2.0, bounce=1, mode=0, wk_cloud=0, adx_min=0.0,
                   side="both", **_):
    """Son barın durumu, long ve short ayrı ayrı değerlendirilir (en uygulanabilir olan döner).
    Mod 0: breakout (taze Kumo kırılımı, 1–3. mum) · retest (Kijun geri çekilmesi) · armed (uzamış / piyasa kuralı
    yok) · aging (4–10. mum) · late (>10. mum, kırılım sinyali yok). Mod 1: cloud_in (aşama 1) · breakout (aşama 2,
    1–3. mum) · aging · late · running (aşama 1 sürüyor) · armed."""
    P = strat_params("ichimoku", {"tenkan": tenkan, "kijun": kijun, "senkou": senkou, "max_atr": max_atr,
                                  "bounce": bounce, "mode": mode, "wk_cloud": wk_cloud, "adx_min": adx_min})
    need = P["senkou"] + P["kijun"] + 5
    if df is None or len(df) < need:
        return None
    s = ichimoku_series(df, P["tenkan"], P["kijun"], P["senkou"])
    px = float(s["c"][-1])
    a = _last(atr(df, 14)) or px * 0.02
    lo_ok, so_ok = _ichi_rule_masks(df, P)
    fn = _ichi_staged if int(P["mode"]) == 1 else _ichi_classic
    res = []
    if side in ("both", "long"):
        res.append(fn(df, s, P, False, a, bool(lo_ok[-1])))
    if side in ("both", "short"):
        res.append(fn(df, s, P, True, a, bool(so_ok[-1])))
    res = [r for r in res if r]
    if not res:
        return None
    res.sort(key=lambda r: _ICHI_STATE_ORDER.get(r["state"], 9))
    return res[0]


def ichi_status(df, params=None):
    """Sinyal yokken piyasanın Ichimoku durumu (bekleme satırı için): bulutun neresinde, neyi bekliyor."""
    P = strat_params("ichimoku", params)
    if df is None or len(df) < P["senkou"] + P["kijun"] + 5:
        return {"name": "Not enough history", "note": "at least %d daily candles are needed"
                % (P["senkou"] + P["kijun"] + 5), "level": None}
    s = ichimoku_series(df, P["tenkan"], P["kijun"], P["senkou"])
    px = float(s["c"][-1])
    lo, hi = float(min(s["spa"][-1], s["spb"][-1])), float(max(s["spa"][-1], s["spb"][-1]))
    kij, ten = float(s["kij"][-1]), float(s["ten"][-1])
    staged = int(P["mode"]) == 1
    up_age, dn_age = int(ichi_kumo_ages(s, False)[-1]), int(ichi_kumo_ages(s, True)[-1])
    if px > hi:
        nm = "Above the cloud — no fresh signal" + (" (candle %d)" % up_age if up_age else "")
        nt = ("Long needs a fresh breakout; " + ("Tenkan is below the Kijun" if ten <= kij else
                                               "the trend is older or the Chikou is in the way")
              + " · short only after a close below %s" % fmt_num(lo, 2))
        if staged:
            nt = "trend above the cloud without a fresh stage-2 close · short stage 1 on a close back inside the cloud"
        lvl = hi
    elif px < lo:
        nm = "Below the cloud — no fresh signal" + (" (candle %d)" % dn_age if dn_age else "")
        nt = ("Short needs a fresh breakdown; " + ("Tenkan is above the Kijun" if ten >= kij else
                                                 "the trend is older or the Chikou is in the way")
              + " · long only after a close above %s" % fmt_num(hi, 2))
        if staged:
            nt = "below the cloud — long stage 1 on a close back inside the cloud (above %s)" % fmt_num(lo, 2)
        lvl = lo
    else:
        nm = "Inside the cloud — no direction"
        nt = ("waiting: long on a close above %s, short on a close below %s" % (fmt_num(hi, 2), fmt_num(lo, 2)))
        lvl = hi
    return {"name": nm, "note": nt, "level": lvl, "cloud_lo": lo, "cloud_hi": hi, "kij": kij}


def kijun_stop(df, kijun=26, now=None):
    """Bot pozisyonu için güncel Kijun (tamamlanmış günlük mumlardan)."""
    if df is None or len(df) < int(kijun) + 1:
        return None
    d = df
    try:
        if bar_progress(df, now) < 1.0:
            d = df.iloc[:-1]
    except Exception:
        pass
    H, L = d["High"].astype(float), d["Low"].astype(float)
    n = int(kijun)
    v = (float(H.tail(n).max()) + float(L.tail(n).min())) / 2
    return v if v == v and v > 0 else None


def cloud_stop(df, spec="9-26-52", side="long", now=None):
    """v5.3 — kademeli modda aşama 1 stopu: tamamlanmış son günlük mumdaki bulut kenarı (long: alt kenar,
    short: üst kenar), 0,25 ATR dışarıda. spec = 'tenkan-kijun-senkou'."""
    try:
        t_, k_, s_ = (int(x) for x in str(spec).split("-"))
    except (TypeError, ValueError):
        return None
    if df is None or len(df) < s_ + k_ + 2:
        return None
    d = df
    try:
        if bar_progress(df, now) < 1.0:
            d = df.iloc[:-1]
    except Exception:
        pass
    s = ichimoku_series(d, t_, k_, s_)
    a, b = s["spa"][-1], s["spb"][-1]
    if not (_ok(a) and _ok(b)):
        return None
    av = _last(atr(d, 14)) or float(d["Close"].iloc[-1]) * 0.02
    v = (max(a, b) + 0.25 * av) if side == "short" else (min(a, b) - 0.25 * av)
    return float(v) if v == v and v > 0 else None


# ---------------------------------------------------------------- WaveTrend + Nadaraya-Watson (v5.1)
def nw_causal(close, h=8.0, mult=2.5, win=120):
    """Nadaraya-Watson zarfı, UÇ NOKTA yöntemi: her barın değeri yalnızca o bara kadarki kapanışlardan
    (Gauss çekirdeği, geriye dönük) hesaplanır → yeniden boyama / geleceğe bakış yok.
    Döner: (üst, alt, orta) numpy dizileri."""
    y = pd.to_numeric(close, errors="coerce").ffill().to_numpy(float)
    n = len(y)
    h = max(0.5, float(h))
    L = int(min(max(10, int(win)), max(n, 10)))
    k = np.arange(L, dtype=float)
    w = np.exp(-(k * k) / (2 * h * h))
    mid = np.full(n, np.nan)
    for i in range(n):
        m = min(L, i + 1)
        ww = w[:m]
        mid[i] = float((ww * y[i::-1][:m]).sum() / ww.sum())
    err = np.abs(y - mid)
    mae = pd.Series(err).rolling(win, min_periods=20).mean().to_numpy(float) * max(0.1, float(mult))
    return mid + mae, mid - mae, mid


def wavetrend_series(df, P):
    """WT + NW bantları + hacim oranı (hepsi geriye dönük)."""
    wt1, wt2 = wavetrend(df, P["n1"], P["n2"])
    up, lo, mid = nw_causal(df["Close"], P["nw_h"], P["nw_mult"], int(P["nw_win"]))
    v = pd.to_numeric(df["Volume"], errors="coerce").fillna(0.0)
    vavg = v.rolling(20, min_periods=5).mean().shift(1)
    return {"wt1": wt1.to_numpy(float), "wt2": wt2.to_numpy(float), "up": up, "lo": lo, "mid": mid,
            "v": v.to_numpy(float), "vavg": vavg.to_numpy(float),
            "c": df["Close"].to_numpy(float), "l": df["Low"].to_numpy(float), "h": df["High"].to_numpy(float)}


def _wt_cross_up(s, i):
    return (i >= 1 and _ok(s["wt1"][i]) and _ok(s["wt2"][i]) and _ok(s["wt1"][i - 1]) and _ok(s["wt2"][i - 1])
            and s["wt1"][i] > s["wt2"][i] and s["wt1"][i - 1] <= s["wt2"][i - 1])


def _wt_touch(s, i, lookback=3):
    return any(_ok(s["lo"][j]) and s["l"][j] <= s["lo"][j] for j in range(max(1, i - lookback + 1), i + 1))


def _wt_sig_at(s, i, P, df=None):
    """i. barın kapanışında alım sinyali var mı? (kesişim + aşırı satım + bant + hacim)"""
    if not (_wt_cross_up(s, i) and _ok(s["lo"][i])):
        return False
    if not (min(s["wt1"][i - 1], s["wt1"][i]) <= -float(P["os"]) * 0.75 or s["wt1"][i - 1] <= -float(P["os"])):
        return False
    if not _wt_touch(s, i):
        return False
    va = s["vavg"][i]
    if df is not None and i == len(s["c"]) - 1:
        vx = _vx_at(df, i)
        return vx >= float(P["vol_x"])
    return bool(va and va > 0 and s["v"][i] / va >= float(P["vol_x"]))


def strat_wavetrend(df, **params):
    """Son barın durumu: breakout (taze sinyal) · forming (bantta, kesişim bekleniyor) · running."""
    P = strat_params("wavetrend", params)
    need = int(P["nw_win"]) + 30
    if df is None or len(df) < need:
        return None
    s = wavetrend_series(df, P)
    last = len(df) - 1
    px = float(s["c"][last])
    a = _last(atr(df, 14)) or px * 0.02
    if not _ok(s["lo"][last]):
        return None

    def pack(b, state, name, note, conf, vx):
        low0 = float(np.nanmin(s["l"][max(0, b - 4):b + 1]))
        return {"key": "wavetrend", "kind": "bull", "name": name, "state": state,
                "level": float(s["mid"][b]), "lower": float(s["lo"][b]), "stop": float(low0 - 0.25 * a),
                "bars_since": int(last - b), "conf": round(min(1.0, max(0.15, conf)), 2),
                "vol_x": round(float(vx), 2), "vol_ok": True, "note": note, "start": int(max(0, b - 40)),
                "wt": round(float(s["wt1"][b]), 1), "touch_lo": low0, "nw_up": float(s["up"][last]),
                "nw_mid": float(s["mid"][last]), "nw_lo": float(s["lo"][last]), "b": int(b)}

    for k in range(0, ST_FRESH + 1):
        b = last - k
        if b < 2 or not _wt_sig_at(s, b, P, df if k == 0 else None):
            continue
        if float(np.nanmin(s["l"][b:last + 1])) < float(np.nanmin(s["l"][max(0, b - 4):b + 1])) - 0.25 * a:
            continue                                    # sinyalden sonra dip kırıldıysa geçersiz
        vx = _vx_at(df, b)
        wt0 = float(s["wt1"][b - 1])
        conf = 0.58 + (0.12 if wt0 <= -float(P["os"]) else 0.04) + (0.08 if vx >= 1.8 else 0.0)             + (0.06 if s["c"][b] <= s["mid"][b] else 0.0)
        return pack(b, "breakout", "WaveTrend cross at the lower band",
                    "WT turned up from %s (oversold −%d), price at the lower NW band · volume %sx"
                    % (fmt_num(wt0, 0), int(P["os"]), fmt_num(vx, 1)), conf, vx)
    # bantta ama kesişim yok → kurulum oluşuyor
    if _wt_touch(s, last) and _ok(s["wt1"][last]) and s["wt1"][last] <= -float(P["os"]) * 0.75             and s["wt1"][last] <= s["wt2"][last]:
        vx = _vx_at(df, last)
        return pack(last, "forming", "At the lower band — waiting for the WT cross",
                    "WaveTrend %s, price at the lower NW band — the buy trigger is the cross back above the "
                    "signal line on ≥ %s× volume" % (fmt_num(s["wt1"][last], 0), fmt_num(P["vol_x"], 1)),
                    0.45, vx)
    return None


# ---------------------------------------------------------------- plan, teyitler, skor
def strat_plan(key, df, sig, params=None, tp1_part=0.40):
    """İşlem planı (swing_plan ile aynı anahtarlar). Donchian'da hedef yok: tp1 / tp2 = None."""
    if df is None or not sig:
        return None
    P = strat_params(key, params)
    px = float(df["Close"].iloc[-1])
    a = _last(atr(df, 14)) or px * 0.02
    live = sig["state"] in ("breakout", "retest", "running", "cloud_in")
    short = sig.get("side") == "short"
    if key == "wavetrend":
        entry = px                                   # tetik gösterge kesişimi — fiyat seviyesi değil
    elif key == "ichimoku" and not live:
        entry = float(sig.get("kij") or sig["level"])    # aşırı uzamışsa: Kijun'a geri çekilmeyi bekle
    else:
        entry = px if live else float(sig["level"])
    stop = float(sig["stop"])
    risk = max((stop - entry) if short else (entry - stop), 0.15 * a)
    out = {"entry": round(entry, 4), "stop": round(stop, 4), "risk": round(risk, 4),
           "risk_pct": round(risk / entry * 100, 2) if entry else 0.0, "atr": round(float(a), 4),
           "pending": not live, "side": "short" if short else "long"}
    if key == "donchian2":
        out.update({"tp1": None, "tp2": None, "rr1": None, "rr2": None, "part1": 0.0, "part2": 1.0,
                    "trail_n": int(P["n_exit"]), "stop_src": "%d-day low (trails up daily)" % P["n_exit"],
                    "tp1_src": "no target", "tp2_src": "no target",
                    "rule": ("No price target. The stop sits at the %d-day low (%s) and is raised every day to the "
                             "new %d-day low; the whole position is sold when price falls to it."
                             % (P["n_exit"], fmt_num(stop, 2), P["n_exit"]))})
        return out
    if key == "ichimoku":
        below, above = ("above", "below") if short else ("below", "above")
        kj = fmt_num(sig.get("kij") or stop, 2)
        out.update({"tp1": None, "tp2": None, "rr1": None, "rr2": None, "part1": 0.0, "part2": 1.0,
                    "tp1_src": "no target", "tp2_src": "no target"})
        if int(sig.get("mode") or 0) == 1 and int(sig.get("stage") or 0) == 1:
            edge = fmt_num(sig.get("cloud_hi") if short else sig.get("cloud_lo"), 2)
            far = fmt_num(sig.get("cloud_lo") if short else sig.get("cloud_hi"), 2)
            out.update({"stage": 1, "size_frac": round(1 / 3, 4), "trail_cloud": sig.get("trail_cloud"),
                        "stop_src": "just %s the cloud %s (%s)" % (below, "top" if short else "bottom", edge),
                        "rule": ("Stage 1: %s ⅓ of the position. Stop just %s the cloud %s (%s) — out if a close "
                                 "falls back out of the cloud. Stage 2 adds the remaining ⅔ on a close %s %s; after "
                                 "that both parts trail on the Kijun." % ("sell short" if short else "buy", below,
                                                                         "top" if short else "bottom", edge,
                                                                         above if not short else "below", far))})
            return out
        if int(sig.get("mode") or 0) == 1:
            out.update({"stage": 2, "size_frac": round(2 / 3, 4), "trail_kj": int(sig.get("trail_kj") or P["kijun"]),
                        "stop_src": "just %s the Kijun (%s)" % (below, kj),
                        "rule": ("Stage 2: add the remaining ⅔ (or open ⅔ if stage 1 was skipped). No price target — "
                                 "both parts trail on the Kijun (%s) and are closed on the first daily close %s it."
                                 % (kj, above if short else below))})
            return out
        out.update({"trail_kj": int(sig.get("trail_kj") or P["kijun"]),
                    "stop_src": "just %s the Kijun (%s)" % (below, kj),
                    "rule": ("No price target. The initial stop sits just %s the Kijun (%s); afterwards the trade "
                             "is closed as soon as a daily close is %s the Kijun — winners run along the base line."
                             % (below, kj, above if short else below))})
        return out
    part = float(min(0.9, max(0.1, tp1_part)))
    if key == "divergence":                  # v5.8: TP1 = boyun çizgisi (en az tp1_r), TP2 = tp2_r × risk
        nk = float(sig.get("neck") or entry)
        if short:
            tp1 = min(nk, entry - float(P["tp1_r"]) * risk)
            tp2 = min(entry - float(P["tp2_r"]) * risk, tp1 - risk)
        else:
            tp1 = max(nk, entry + float(P["tp1_r"]) * risk)
            tp2 = max(entry + float(P["tp2_r"]) * risk, tp1 + risk)
        neck_used = abs(tp1 - nk) < 1e-9
        out.update({"tp1": round(tp1, 4), "tp2": round(tp2, 4), "rr1": round(abs(tp1 - entry) / risk, 2),
                    "rr2": round(abs(tp2 - entry) / risk, 2), "part1": part, "part2": round(1 - part, 2),
                    "stop_src": "%s the divergence %s" % (("above", "high") if short else ("below", "low")),
                    "tp1_src": (("neckline (swing between the two %s)" % ("highs" if short else "lows"))
                                if neck_used else "%sR target" % fmt_num(P["tp1_r"], 1)),
                    "tp2_src": "%sR target" % fmt_num(P["tp2_r"], 1),
                    "rule": ("%s %d%% at TP1 (%s) and move the stop on the rest to the entry; the remaining %d%% runs "
                             "to TP2 (%s) or is closed by the trailing stop."
                             % ("Cover" if short else "Sell", round(part * 100), fmt_num(tp1, 2),
                                round((1 - part) * 100), fmt_num(tp2, 2)))})
        return out
    if key == "wavetrend":
        tp1 = float(sig.get("nw_mid") or (entry + 1.5 * risk))
        tp2 = float(sig.get("nw_up") or (entry + 3.0 * risk))
        tp1 = max(tp1, entry + 0.6 * risk)
        tp2 = max(tp2, tp1 + 0.8 * risk)
        out.update({"tp1": round(tp1, 4), "tp2": round(tp2, 4), "rr1": round((tp1 - entry) / risk, 2),
                    "rr2": round((tp2 - entry) / risk, 2), "part1": part, "part2": round(1 - part, 2),
                    "stop_src": "below the low of the dip", "tp1_src": "Nadaraya-Watson mid-line",
                    "tp2_src": "upper Nadaraya-Watson band",
                    "rule": ("Sell %d%% at the NW mid-line (%s) and move the stop on the rest to the entry; the "
                             "remaining %d%% runs to the upper band (%s). Out early if WaveTrend crosses back "
                             "down above zero." % (round(part * 100), fmt_num(tp1, 2), round((1 - part) * 100),
                                                   fmt_num(tp2, 2)))})
        return out
    tp1 = entry + float(P["tp1_r"]) * risk
    mm = float(sig["level"]) + float(sig.get("pole_h") or 0.0)
    alt = entry + (float(P["tp1_r"]) + 1.5) * risk
    tp2, t2 = (mm, "measured move (height of the advance)") if mm >= alt else \
        (alt, "%sR target" % fmt_num(P["tp1_r"] + 1.5, 1))
    out.update({"tp1": round(tp1, 4), "tp2": round(tp2, 4), "rr1": round((tp1 - entry) / risk, 2),
                "rr2": round((tp2 - entry) / risk, 2), "part1": part, "part2": round(1 - part, 2),
                "stop_src": "below the flag low", "tp1_src": "%sR target" % fmt_num(P["tp1_r"], 1), "tp2_src": t2,
                "rule": ("Sell %d%% at TP1 (%s) and move the stop on the rest to the entry; the remaining %d%% "
                         "runs to TP2 (%s) or is closed by the trailing stop."
                         % (round(part * 100), fmt_num(tp1, 2), round((1 - part) * 100), fmt_num(tp2, 2)))})
    return out


def _weekly(df):
    """Günlük → haftalık (cuma kapanışı). Tarih indeksi yoksa None."""
    try:
        if not isinstance(df.index, pd.DatetimeIndex) or len(df) < 30:
            return None
        d = df[["Open", "High", "Low", "Close", "Volume"]].copy()
        if d.index.tz is not None:
            d.index = d.index.tz_localize(None)
        return d.resample("W-FRI").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last",
                                        "Volume": "sum"}).dropna(subset=["Close"])
    except Exception:
        return None


CHECK_GROUPS = ["Multi-timeframe", "Indicators", "Formation & levels", "Market"]
CHECK_15M = "15-minute chart"


def _ck(grp, name, value, state, mx, note, frac=None):
    """state: ok | warn | bad | na. Puan: ok = tam, warn = yarım (ya da frac), bad = 0, na = hesaba katılmaz."""
    f = {"ok": 1.0, "warn": 0.5, "bad": 0.0}.get(state)
    if frac is not None and f is not None:
        f = float(min(1.0, max(0.0, frac)))
    return {"grp": grp, "name": name, "value": value, "state": state, "max": float(mx),
            "pts": (round(f * mx, 1) if f is not None else None), "note": note}


def check_15m(c15, live=True):
    """15 dakikalık teyit satırı (tarama sonrasında işlenir)."""
    g = CHECK_GROUPS[0]
    if not live:
        return _ck(g, CHECK_15M, "after the breakout", "na", 10, "Checked once price breaks the level.")
    if not c15 or c15.get("state") in (None, "no data"):
        return _ck(g, CHECK_15M, "no data", "na", 10, "15-minute candles could not be loaded.")
    stt = c15["state"]
    return _ck(g, CHECK_15M, stt, {"confirmed": "ok", "pending": "warn"}.get(stt, "bad"), 10, c15.get("note") or "")


def checks_score(checks):
    """Teyit skoru 0–100 (yalnızca hesaplanabilen satırlar) ve etiketi."""
    mx = sum(c["max"] for c in checks if c["pts"] is not None)
    pts = sum(c["pts"] for c in checks if c["pts"] is not None)
    sc = round(pts / mx * 100, 1) if mx > 0 else 0.0
    lab = "Strong" if sc >= 75 else "Solid" if sc >= 60 else "Mixed" if sc >= 45 else "Weak"
    n_ok = sum(1 for c in checks if c["state"] == "ok")
    n_all = sum(1 for c in checks if c["state"] != "na")
    return {"score": sc, "label": lab, "ok": n_ok, "n": n_all}


def strat_checks(key, df, sig, plan=None, bench=None, zones=None, regime_ok=None, c15=None):
    """Sinyali destekleyen / zayıflatan bağımsız teyitler: haftalık ve günlük trend, 15 dk, göstergeler,
    formasyonlar, yukarıdaki direnç. Her satır puanlanır; toplam = teyit skoru.
    v5.3: yalnızca BİLGİ — hiçbir satır alımı engellemez (filtreler yalnızca 1. stratejide). Piyasa rejimi ve
    15 dakikalık teyit satırı yok; short sinyallerde (Ichimoku) her yön kontrolü aynalanır."""
    G = CHECK_GROUPS
    out = []
    close = df["Close"].astype(float)
    px = float(close.iloc[-1])
    short = sig.get("side") == "short"
    live = sig["state"] in ("breakout", "retest", "running", "cloud_in")
    # ---- 1) çoklu zaman dilimi
    w = _weekly(df)
    if w is not None and len(w) >= 14:
        wc = w["Close"]
        nl = 30 if len(w) >= 33 else 20 if len(w) >= 23 else 10
        ml, ms = _last(sma(wc, nl)), sma(wc, 10)
        ms_now, ms_prev = _last(ms), (float(ms.iloc[-4]) if len(ms) >= 4 and _ok(ms.iloc[-4]) else NAN)
        above = bool(_ok(ml) and px > ml)
        rising = bool(_ok(ms_now) and _ok(ms_prev) and ms_now > ms_prev)
        w_ok, w_any = ((not above and not rising), (not above or not rising)) if short else \
            ((above and rising), (above or rising))
        out.append(_ck(G[0], "Weekly trend", "%s the %d-week average · 10-week %s"
                       % ("above" if above else "below", nl, "rising" if rising else "falling"),
                       "ok" if w_ok else "warn" if w_any else "bad", 12,
                       "The bigger picture should point the same way as the trade."))
        hi52, lo52 = float(df["High"].tail(252).max()), float(df["Low"].tail(252).min())
        pos = (px - lo52) / (hi52 - lo52) * 100 if hi52 > lo52 else 50.0
        if key == "divergence":               # v5.8: dönüş sinyali — 52 haftalık konum kırılım ölçütü değil
            pass
        elif short:
            out.append(_ck(G[0], "Position in the 52-week range", "%s%% of the range" % fmt_num(pos, 0),
                           "ok" if pos <= 25 else "warn" if pos <= 50 else "bad", 8,
                           "Breakdowns work best near the yearly low — little support below."))
        else:
            out.append(_ck(G[0], "Position in the 52-week range", "%s%% of the range" % fmt_num(pos, 0),
                           "ok" if pos >= 75 else "warn" if pos >= 50 else "bad", 8,
                           "Breakouts work best near the yearly high — little overhead supply."))
    else:
        out.append(_ck(G[0], "Weekly trend", "not enough history", "na", 12, ""))
    e21, e50, s200 = _last(ema(close, 21)), _last(ema(close, 50)), _last(sma(close, 200))
    if short:
        parts = [_ok(e21) and px < e21, _ok(e21) and _ok(e50) and e21 < e50]
        if _ok(s200):
            parts.append(px < s200)
    else:
        parts = [_ok(e21) and px > e21, _ok(e21) and _ok(e50) and e21 > e50]
        if _ok(s200):
            parts.append(px > s200)
    n_ok = sum(bool(x) for x in parts)
    cmp_ = "<" if short else ">"
    out.append(_ck(G[0], "Daily trend", "%d of %d: price %s EMA21 · EMA21 %s EMA50%s"
                   % (n_ok, len(parts), cmp_, cmp_, (" · price %s SMA200" % cmp_) if _ok(s200) else ""),
                   "ok" if n_ok == len(parts) else "warn" if n_ok >= len(parts) - 1 else "bad", 12,
                   "Moving averages stacked in the right order."))
    if key == "ai":                      # 1. strateji: 15 dakikalık teyit kendi kuralının parçası
        out.append(check_15m(c15, live=sig["state"] in ("breakout", "retest")))
    # ---- 2) göstergeler
    ax = _last(adx(df, 14)[0])
    if _ok(ax):
        out.append(_ck(G[1], "ADX (14) trend strength", fmt_num(ax, 0),
                       "ok" if ax >= 25 else "warn" if ax >= 18 else "bad", 10,
                       "Above 25 = a real trend, below 18 = sideways market."))
    r = _last(rsi(close, 14))
    if _ok(r) and key == "divergence":       # v5.8: dönüşte RSI aşırı bölgeden geliyorsa iyi
        stt = ("ok" if r >= 55 else "warn" if r >= 45 else "bad") if short else \
            ("ok" if r <= 45 else "warn" if r <= 55 else "bad")
        out.append(_ck(G[1], "RSI (14) at the turn", fmt_num(r, 0), stt, 8,
                       "A turn from stretched territory (long: below 45, short: above 55) has more room to run."))
    elif _ok(r):
        if short:
            stt = "ok" if 22 <= r <= 45 else "warn" if (45 < r <= 50 or r < 22) else "bad"
            out.append(_ck(G[1], "RSI (14) momentum", fmt_num(r, 0), stt, 8,
                           "22–45 is healthy downside momentum" + (" — below 22 a bounce is likely" if r < 22 else "")
                           + "."))
        else:
            stt = "ok" if 55 <= r <= 78 else "warn" if (50 <= r < 55 or r > 78) else "bad"
            out.append(_ck(G[1], "RSI (14) momentum", fmt_num(r, 0), stt, 8,
                           "55–78 is healthy momentum" + (" — above 78 a pause is likely" if r > 78 else "") + "."))
    line, sg, _h = macd(close)
    ml_, ms_ = _last(line), _last(sg)
    if _ok(ml_) and _ok(ms_):
        if short:
            out.append(_ck(G[1], "MACD", "above signal" if ml_ > ms_ else "below signal",
                           "ok" if ml_ < ms_ and ml_ < 0 else "warn" if ml_ < ms_ or ml_ < 0 else "bad", 6,
                           "MACD below its signal line and below zero."))
        else:
            out.append(_ck(G[1], "MACD", "above signal" if ml_ > ms_ else "below signal",
                           "ok" if ml_ > ms_ and ml_ > 0 else "warn" if ml_ > ms_ or ml_ > 0 else "bad", 6,
                           "MACD above its signal line and above zero."))
    vx = float(sig.get("vol_x") or 1.0)
    if key == "flag" and sig["state"] == "forming":
        vr = float(sig.get("volr") or 1.0)
        out.append(_ck(G[1], "Volume in the flag", "%s%% of the advance's volume" % fmt_num(vr * 100, 0),
                       "ok" if vr <= 0.8 else "warn" if vr <= 1.05 else "bad", 10,
                       "Volume should dry up while the flag forms."))
    elif sig["state"] in ("breakout", "retest"):
        out.append(_ck(G[1], "Volume on the signal day" if key == "divergence" else "Breakout volume",
                       "%s× the 20-day average" % fmt_num(vx, 1),
                       "ok" if vx >= 1.5 else "warn" if vx >= 1.0 else "bad", 10,
                       "A breakout on high volume shows real buying."))
    else:
        out.append(_ck(G[1], "Breakout volume", "on the breakout day", "na", 10, ""))
    if bench is not None and len(bench) > 70 and key != "ichimoku":     # emtia / kripto: S&P kıyası anlamsız
        rs = _last(_bench_rs(df, {"bench": bench}, 63))
        if _ok(rs):
            out.append(_ck(G[1], "Relative strength vs S&P 500 (3M)", "%s%s pts" % ("+" if rs >= 0 else "−",
                                                                                   fmt_num(abs(rs), 1)),
                           "ok" if rs >= 5 else "warn" if rs >= 0 else "bad", 8,
                           "Leaders outperform the index before and after the breakout."))
    if plan:
        rp = float(plan.get("risk_pct") or 0.0)
        out.append(_ck(G[1], "Stop distance", "%s%% %s the entry" % (fmt_num(rp, 1), "above" if short else "below"),
                       "ok" if rp <= 8 else "warn" if rp <= 15 else "bad", 6,
                       "A wide stop means a small position for the same risk."))
    # ---- 3) formasyon ve seviyeler — v5.11: yalnızca Short Term formasyonları (st_patterns) + mum bonusu
    try:
        pats = [p for p in st_patterns(df, limit=6) if not (key == "ai" and p["key"] == sig.get("key"))]
    except Exception:
        pats = []
    bull = [p for p in pats if p["kind"] == "bull" and p["state"] in ("breakout", "retest")]
    bear = [p for p in pats if p["kind"] == "bear" and p["state"] in ("breakout", "retest")]
    bull_f = [p for p in pats if p["kind"] == "bull" and p["state"] == "forming"]
    bear_f = [p for p in pats if p["kind"] == "bear" and p["state"] == "forming"]
    pro, con = ((bear, bull) if short else (bull, bear))
    pro_f, con_f = ((bear_f, bull_f) if short else (bull_f, bear_f))
    if pro:
        out.append(_ck(G[2], "Chart patterns", "%s (%s)" % (pro[0]["name"], pro[0]["state"]), "ok", 8,
                       "Another of the Short Term patterns points the same way."))
    elif con:
        out.append(_ck(G[2], "Chart patterns", "%s (%s)" % (con[0]["name"], con[0]["state"]), "bad", 8,
                       "A pattern in the other direction argues against the trade."))
    elif pro_f or con_f:
        x_ = (pro_f or con_f)[0]
        out.append(_ck(G[2], "Chart patterns", "%s forming" % x_["name"], "warn" if con_f and not pro_f else "ok", 8,
                       "A pattern is still forming — " + ("same direction." if pro_f else "watch it, it points the "
                                                                                          "other way.")))
    else:
        out.append(_ck(G[2], "Chart patterns", "none nearby", "warn", 8, "No second pattern confirms or contradicts."))
    try:
        cds = candle_patterns(df, 3)
    except Exception:
        cds = []
    want = "bear" if short else "bull"
    pro_c = candles_for(cds, want)
    pro_15 = candles_for((c15 or {}).get("candles"), want)
    if pro_c or pro_15:
        txt_ = ", ".join([candle_text(x) for x in pro_c[:2]] + [candle_text(x, "15-min") for x in pro_15[:1]])
        out.append(_ck(G[2], "Candle signal", txt_, "ok", 6,
                       "A confirming candle right before the entry (hammer, engulfing, morning / evening star, "
                       "three soldiers …) — a bonus, never a requirement."))
    else:
        opp = [x for x in cds if x["kind"] != want]
        out.append(_ck(G[2], "Candle signal", "none" + (" · opposite candle: %s" % candle_text(opp[0]) if opp else ""),
                       "na", 6, "No confirming candle — no bonus, no penalty."))
    zones = ranked_sr_zones(df) if zones is None else zones
    ref = float((plan or {}).get("entry") or px)
    risk = float((plan or {}).get("risk") or 0.0)
    res = sorted([z for z in zones or [] if not z.get("weak") and float(z["lo"]) > ref * 1.003],
                 key=lambda z: z["lo"])
    if risk > 0 and short:
        sup = sorted([z for z in zones or [] if not z.get("weak") and float(z["hi"]) < ref * 0.997],
                     key=lambda z: -z["hi"])
        if not sup:
            out.append(_ck(G[2], "Room to the next support", "open air below", "ok", 10,
                           "No strong support band below the entry."))
        else:
            room = (ref - float(sup[0]["hi"])) / risk
            out.append(_ck(G[2], "Room to the next support", "%sR down to %s" % (fmt_num(room, 1),
                                                                                fmt_num(sup[0]["hi"], 2)),
                           "ok" if room >= 2 else "warn" if room >= 1 else "bad", 10,
                           "The next support should be at least twice the risk away."))
    elif risk > 0:
        if not res:
            out.append(_ck(G[2], "Room to the next resistance", "open air above", "ok", 10,
                           "No strong resistance band above the entry."))
        else:
            room = (float(res[0]["lo"]) - ref) / risk
            out.append(_ck(G[2], "Room to the next resistance", "%sR up to %s" % (fmt_num(room, 1),
                                                                                  fmt_num(res[0]["lo"], 2)),
                           "ok" if room >= 2 else "warn" if room >= 1 else "bad", 10,
                           "The next resistance should be at least twice the risk away."))
    if key == "donchian2":
        age = int(sig.get("dir_bars") or 0)
        out.append(_ck(G[2], "Age of the trend signal", "%d days since the %d-day breakout" % (age, sig["n_trend"]),
                       "ok" if age <= 90 else "warn" if age <= 180 else "bad", 6,
                       "Early entries of a new trend carry further than late ones."))
    elif key == "flag":
        out.append(_ck(G[2], "Tightness of the flag", "candles %s%% of the advance's size"
                       % fmt_num(float(sig.get("tight") or 1) * 100, 0),
                       "ok" if sig.get("tight", 1) <= 0.7 else "warn", 8,
                       "The tighter the candles, the cleaner the breakout."))
        out.append(_ck(G[2], "Depth of the flag", "%s%% pullback · %s%% of the advance given back"
                       % (fmt_num(sig.get("depth", 0), 1), fmt_num(sig.get("retr", 0), 0)),
                       "ok" if sig.get("retr", 100) <= 33 else "warn", 6,
                       "Strong flags hold the upper third of the advance."))
    elif key == "ichimoku":
        d_ = float(sig.get("dist_atr") or 0.0)
        side_w = "below" if short else "above"
        thick = None
        if sig.get("spa") is not None and sig.get("spb") is not None:
            thick = abs(float(sig["spa"]) - float(sig["spb"])) / max(float(sig.get("atr") or 1.0), 1e-9)
        if int(sig.get("stage") or 0) == 1:              # kademeli mod, aşama 1: fiyat bulutun içinde
            if thick is not None:
                out.append(_ck(G[2], "Thickness of the cloud", "%s ATR between Senkou A and B" % fmt_num(thick, 1),
                               "ok" if thick <= 1.0 else "warn" if thick <= 2.0 else "bad", 8,
                               "A thin cloud is crossed easily — a thick one often turns price back."))
            far = float((sig.get("cloud_lo") if short else sig.get("cloud_hi")) or px)
            room = abs(far - px) / max(float(sig.get("atr") or 1.0), 1e-9)
            out.append(_ck(G[2], "Distance to stage 2", "%s ATR to the %s edge" % (fmt_num(room, 1),
                                                                                  "lower" if short else "upper"),
                           "ok" if room <= 1.0 else "warn" if room <= 2.0 else "bad", 6,
                           "The closer the far edge, the sooner the second stage can follow."))
        else:
            out.append(_ck(G[2], "Distance to the Kijun", "%s ATR %s the base line" % (fmt_num(d_, 1), side_w),
                           "ok" if d_ <= 1.2 else "warn" if d_ <= 2.0 else "bad", 8,
                           "Entries close to the Kijun keep the stop tight — no chasing."))
            if thick is not None:
                out.append(_ck(G[2], "Thickness of the cloud", "%s ATR between Senkou A and B" % fmt_num(thick, 1),
                               "ok" if thick >= 1.0 else "warn", 6,
                               "A thick cloud behind the price is strong support (short: resistance); a thin one "
                               "breaks easily."))
            ka = int(sig.get("kumo_age") or (int(sig.get("age") or 0) + 1))
            if sig.get("state") == "retest":           # Kijun geri çekilmesi kendi başına bir kurulum
                out.append(_ck(G[2], "Age of the breakout", "candle %d — follow-up setup (Kijun bounce)" % ka, "ok", 6,
                               "A Kijun bounce is a second entry into a running trend — the breakout age does not "
                               "count against it."))
            else:
                g_ = ichi_grade(ka)
                out.append(_ck(G[2], "Age of the breakout", "%s %s the cloud" % (ichi_age_text(ka), side_w),
                               "ok" if g_ == "strong" else "warn" if g_ == "aging" else "bad", 10,
                               "Candle 1–%d after the Kumo breakout = full signal strength; %d–%d = mature trend "
                               "(hold, no new entry); after %d the breakout signal has expired."
                               % (ICHI_FRESH, ICHI_FRESH + 1, ICHI_AGING, ICHI_AGING)))
    elif key == "wavetrend":
        w_ = float(sig.get("wt") or 0.0)
        out.append(_ck(G[2], "Depth of the washout", "WaveTrend %s at the signal" % fmt_num(w_, 0),
                       "ok" if w_ <= -50 else "warn" if w_ <= -35 else "bad", 8,
                       "The deeper the oversold reading, the stronger the snap-back tends to be."))
        try:
            mid_ = float(sig.get("nw_mid") or 0.0)
            up_ = float(sig.get("nw_up") or 0.0)
            pxn = float(df["Close"].iloc[-1])
            pos_ = (pxn - float(sig.get("nw_lo") or pxn)) / max(up_ - float(sig.get("nw_lo") or 0.0), 1e-9)
            out.append(_ck(G[2], "Position in the envelope", "%s%% of the band width" % fmt_num(pos_ * 100, 0),
                           "ok" if pos_ <= 0.35 else "warn" if pos_ <= 0.6 else "bad", 6,
                           "Buying low in the band leaves room up to the mid-line and the upper band."))
        except Exception:
            pass
    elif key == "divergence":                # v5.8: kaç indikatör, hacim teyidi, tür, uzunluk
        n_, on_, mn_ = int(sig.get("n") or 0), int(sig.get("n_on") or 0), int(sig.get("min_n") or 3)
        out.append(_ck(G[2], "Indicators diverging", "%d of %d · %s" % (n_, on_, ", ".join(sig.get("inds") or [])),
                       "ok" if n_ >= max(mn_ + 2, (on_ + 1) // 2) else "warn" if n_ >= mn_ else "bad", 12,
                       "The more independent indicators disagree with price at once, the more reliable the turn."))
        if not sig.get("no_vol"):
            vn = sum(1 for x in sig.get("hits") or [] if x.get("ind") in DIV_VOL_KEYS)
            out.append(_ck(G[2], "Volume confirms", "%d of 4 volume indicators (OBV · VW-MACD · CMF · MFI)" % vn,
                           "ok" if vn >= 2 else "warn" if vn == 1 else "bad", 8,
                           "Volume indicators show whether real money is behind the turn."))
        out.append(_ck(G[2], "Type", "%d regular · %d hidden" % (int(sig.get("reg") or 0), int(sig.get("hid") or 0)),
                       "ok", 4, "Regular = reversal of the last swing; hidden = the trend continues after a pullback."))
        ln_ = int(sig.get("len") or 0)
        out.append(_ck(G[2], "Length", "%d candles between the two %s" % (ln_, "highs" if short else "lows"),
                       "ok" if 8 <= ln_ <= 60 else "warn", 6,
                       "Divergences over 8–60 candles are the most reliable — very short ones are noise, very long "
                       "ones are stale."))
    # ---- 4) piyasa — rejim yalnızca 1. stratejide (AI / formasyon kırılımı)
    if key == "ai" and regime_ok is not None:
        out.append(_ck(G[3], "Market regime", "S&P 500 and Nasdaq %s their 50-day EMA"
                       % ("above" if regime_ok else "not both above"), "ok" if regime_ok else "bad", 8,
                       "Most breakouts fail when the indices are in a downtrend."))
    return out


def _strat_score(sig, cs):
    return round(min(100.0, max(0.0, 0.40 * float(sig["conf"]) * 100 + 0.60 * float(cs["score"]))), 1)


def strat_evaluate(key, ticker, df, meta=None, bench=None, regime_ok=None, params=None, tp1_part=0.40):
    """Tek sembol, tek strateji → ai_evaluate ile aynı biçimde satır (+ 'strat', 'checks', 'conf')."""
    if key not in STRAT_PARAMS or df is None or len(df) < 45:
        return None
    P = strat_params(key, params)
    fn = {"donchian2": strat_donchian, "flag": strat_flag, "ichimoku": strat_ichimoku,
          "wavetrend": strat_wavetrend, "divergence": strat_divergence}.get(key)
    try:
        sig = fn(df, **P)
    except Exception:
        sig = None
    if not sig:
        return None
    close = df["Close"].astype(float)
    px = float(close.iloc[-1])
    ef, es = _last(ema(close, 21)), _last(ema(close, 50))
    zones = ranked_sr_zones(df)
    plan = strat_plan(key, df, sig, P, tp1_part)
    checks = strat_checks(key, df, sig, plan, bench, zones, regime_ok, None)
    cs = checks_score(checks)
    m = meta or {}
    return {"ticker": ticker, "name": m.get("name") or ticker, "price": px,
            "chg": _day_chg(df, m), "volume": float(m.get("volume") or 0.0),
            "market_cap": m.get("market_cap"), "sector": m.get("sector") or "",
            "ema_ok": bool(_ok(ef) and _ok(es) and px > ef and px > es),
            "ema_fast": float(ef) if _ok(ef) else None, "ema_slow": float(es) if _ok(es) else None,
            "patterns": [sig], "best": sig, "plan": plan, "c15": None, "zones": (zones or [])[:6],
            "strat": key, "params": P, "checks": checks, "conf": cs, "score": _strat_score(sig, cs)}


def strat_apply_15m(r, c15):
    """15 dakikalık teyidi satıra işler: teyit satırı, teyit skoru ve toplam skor yeniden hesaplanır."""
    if not r or not r.get("best"):
        return r
    r["c15"] = c15
    row = check_15m(c15, live=r["best"]["state"] in ("breakout", "retest"))
    r["checks"] = [row if c["name"] == CHECK_15M else c for c in r.get("checks") or []]
    r["conf"] = checks_score(r["checks"])
    r["score"] = _strat_score(r["best"], r["conf"])
    return r


def strat_summary(r):
    """Kural tabanlı tek paragraf açıklama."""
    if not r or not r.get("best"):
        return ""
    b, p, cs = r["best"], r.get("plan"), r.get("conf") or {}
    info = strat_info(r.get("strat"), r.get("params"))
    bits = ["%s: %s — %s." % (info["name"], b["name"], b["note"])]
    if p:
        if p.get("tp1") is None:
            bits.append("%s %s · stop %s (%s, −%s%%)."
                        % ("Buy-stop at" if p.get("pending") else "Entry", fmt_num(p["entry"], 2),
                           fmt_num(p["stop"], 2), p["stop_src"], fmt_num(p["risk_pct"], 1)))
        else:
            bits.append("%s %s · stop %s (%s, −%s%%) · TP1 %s (R/R 1:%s) · TP2 %s (%s)."
                        % ("Buy-stop at" if p.get("pending") else "Entry", fmt_num(p["entry"], 2),
                           fmt_num(p["stop"], 2), p["stop_src"], fmt_num(p["risk_pct"], 1), fmt_num(p["tp1"], 2),
                           fmt_num(p["rr1"], 1), fmt_num(p["tp2"], 2), p["tp2_src"]))
        bits.append(p["rule"])
    if cs:
        weak = [c["name"] for c in r.get("checks") or [] if c["state"] == "bad"]
        bits.append("Confirmation %s/100 (%s): %d of %d checks agree%s."
                    % (fmt_num(cs["score"], 0), cs["label"].lower(), cs["ok"], cs["n"],
                       (" — against it: " + ", ".join(weak[:3])) if weak else ""))
    return " ".join(bits)


def strat_fresh(r, max_bars=None):
    """Bildirim / bot için yeterince taze sinyal mi? (Ichimoku'da Kijun geri çekilmesi de sinyaldir;
    v5.6: Ichimoku kırılımı 1–3. mumda taze sayılır.)"""
    b = (r or {}).get("best")
    ichi = (r or {}).get("strat") == "ichimoku"
    if max_bars is None:
        max_bars = (ICHI_FRESH - 1) if ichi else ST_BOT_FRESH
    states = ("breakout", "retest", "cloud_in") if ichi else ("breakout",)
    return bool(b and b["state"] in states and int(b.get("bars_since") or 0) <= max_bars
                and b.get("vol_ok", True))


def bot_signal_strat(r, cfg=None, regime_ok=True):
    """strat_evaluate satırı → (sinyal | None, neden).
    v5.3: hazır stratejilerde EK FİLTRE YOK — rejim kapısı, 15 dakikalık teyit, en az teyit skoru ve en az
    ödül / risk yalnızca 1. stratejide (AI) geçerli. Burada yalnızca stratejinin kendi kuralları kontrol edilir:
    durum, tazelik, (bayrak / WT) hacim, stopun doğru yanda olması, kaçmış giriş. Ichimoku long + short ve
    kademeli modda aşama 1 (⅓) / aşama 2 (⅔)."""
    if not r:
        return None, "no setup"
    b, p, key = r.get("best"), r.get("plan"), r.get("strat")
    if not b:
        return None, "no setup"
    staged = key == "ichimoku" and int(b.get("mode") or 0) == 1
    if b["state"] == "armed":
        if key == "divergence":
            return None, "divergence found, but the stop would be wider than %s ATR" % fmt_num(
                strat_params(key, r.get("params")).get("risk_atr", 3.0), 1)
        if key == "ichimoku" and "market rule" in str(b.get("name") or ""):
            return None, b.get("note") or "market rule not met"
        return None, ("extended — waiting for the pullback to the Kijun" if key == "ichimoku" else
                      "armed — waiting for the close above %s" % fmt_num(b["level"], 2))
    if b["state"] == "forming":
        return None, ("at the band — waiting for the WaveTrend cross" if key == "wavetrend" else
                      "divergence forming — waiting for the turn" if key == "divergence" else
                      "flag still forming — trigger %s" % fmt_num(b["level"], 2))
    if b["state"] == "aging":                      # v5.6: 4–10. mum
        return None, ("breakout is %d candles old — mature trend, no fresh entry (waiting for a Kijun pullback)"
                      % int(b.get("kumo_age") or 0))
    if b["state"] == "late":                       # v5.6: >10. mum
        return None, "no breakout signal — the trend is %d candles old" % int(b.get("kumo_age") or 0)
    buy_states = ("cloud_in", "breakout") if staged else \
        (("breakout", "retest") if key == "ichimoku" else ("breakout",))
    if b["state"] not in buy_states:
        return None, ("trend trade already running" if b["state"] == "running" else "price back below the level")
    max_old = (ICHI_FRESH - 1) if key == "ichimoku" else ST_BOT_FRESH     # v5.6: Ichimoku 1–3. mum alınır
    if int(b.get("bars_since") or 0) > max_old:
        return None, "signal is %d days old" % int(b["bars_since"])
    if not b.get("vol_ok", True):
        return None, "breakout volume %sx is below the required surge" % fmt_num(b.get("vol_x") or 0, 1)
    if not p:
        return None, "no trade plan"
    short = b.get("side") == "short"
    px, stop = float(r["price"]), float(p["stop"])
    risk = (stop - px) if short else (px - stop)
    if risk <= 0:
        return None, "price is beyond the stop"
    c = bot_cfg(cfg)
    if key in ("donchian2", "flag") and px > float(b["level"]) + c["max_chase"] * max(risk, float(p["risk"])):
        return None, "price already ran away from the breakout level"
    if key == "ichimoku" and not staged and float(b.get("dist_atr") or 0) > \
            strat_params(key, r.get("params")).get("max_atr", 2.0) + 0.5:
        return None, "price is too far from the Kijun"
    if key == "divergence" and p.get("tp1") is not None and \
            ((not short and px >= float(p["tp1"])) or (short and px <= float(p["tp1"]))):
        return None, "price already reached TP1 (the neckline)"
    has_tp = p.get("tp1") is not None
    why = "%s — %s" % (strat_info(key, r.get("params"))["name"], b["name"])
    sig = {"entry": px, "stop": stop, "tp1": float(p["tp1"]) if has_tp else 0.0,
           "tp2": float(p["tp2"]) if has_tp else 0.0, "atr": float(p.get("atr") or 0.0), "why": why, "strat": key,
           "side": "short" if short else "long"}
    if key == "donchian2":
        sig.update({"trail_n": int(p.get("trail_n") or 20), "no_time": True})
    elif key == "ichimoku":
        sig["no_time"] = True
        if staged and int(b.get("stage") or 0) == 1:
            sig.update({"stage": 1, "size_frac": 1 / 3, "trail_cloud": b.get("trail_cloud") or p.get("trail_cloud")})
        elif staged:
            sig.update({"stage": 2, "size_frac": 2 / 3, "trail_kj": int(p.get("trail_kj") or 26)})
        else:
            sig["trail_kj"] = int(p.get("trail_kj") or 26)
    return sig, "signal"


def channel_stop(df, n=20, now=None):
    """Bot pozisyonu için güncel kanal stopu: tamamlanmış son n günlük mumun en düşüğü (bugünkü yarım mum hariç)."""
    if df is None or len(df) < n + 1:
        return None
    d = df
    try:
        if bar_progress(df, now) < 1.0:
            d = df.iloc[:-1]
    except Exception:
        pass
    v = float(d["Low"].astype(float).tail(int(n)).min())
    return v if v == v and v > 0 else None


# ---------------------------------------------------------------- grafikte çizim
def _steps(arr, i0, i1):
    """Basamaklı çizgi: her bar için (i−0.5, v) → (i+0.5, v). NaN'lar atlanır."""
    pts = []
    for i in range(int(i0), int(i1) + 1):
        v = arr[i]
        if v == v:
            pts += [(i - 0.5, float(v)), (i + 0.5, float(v))]
    return pts


def strategy_geometry(df, key, params=None, span=260):
    """Stratejinin grafikteki çizimi: [{'label','color','lines':[{'pts','dash','w','c'}],'dots','fill','at'}…].
    Her parça kendi etiketini taşır; konumlar df'nin satır numaralarıdır (kesirli olabilir)."""
    if df is None or len(df) < 30:
        return []
    P = strat_params(key, params)
    last = len(df) - 1
    out = []
    if key == "donchian2":
        nt, ne, nx = P["n_trend"], P["n_entry"], P["n_exit"]
        if len(df) < nt + ne + 2:
            return []
        s = donchian_series(df, nt, ne, nx)
        i0 = max(nt, last - int(span))
        C = s["c"]
        # yön açıkken 20 günlük kanalın içi hafifçe boyanır
        i = i0
        while i <= last:
            if s["dir"][i] == 1 and _ok(s["hi_e"][i]) and _ok(s["lo_x"][i]):
                j = i
                while j + 1 <= last and s["dir"][j + 1] == 1:
                    j += 1
                up = _steps(s["hi_e"], i, j)
                dn = _steps(s["lo_x"], i, j)
                if up and dn:
                    out.append({"label": None, "color": C_ON, "lines": [], "dots": [], "fill": up + dn[::-1],
                                "at": None})
                i = j + 1
            else:
                i += 1
        mid = max(i0, last - 55)
        out.append({"label": "%d-day high · gives the direction" % nt, "color": C_TREND,
                    "lines": [{"pts": _steps(s["hi_t"], i0, last), "w": 5}], "dots": [], "fill": None,
                    "at": (mid, float(s["hi_t"][mid])) if _ok(s["hi_t"][mid]) else None})
        out.append({"label": "%d-day high · buy on a close above" % ne, "color": C_ENTRY,
                    "lines": [{"pts": _steps(s["hi_e"], i0, last), "w": 2}], "dots": [], "fill": None,
                    "at": (last - 6, float(s["hi_e"][last - 6])) if _ok(s["hi_e"][last - 6]) else None})
        out.append({"label": "%d-day low · trailing stop" % nx, "color": C_STOP,
                    "lines": [{"pts": _steps(s["lo_x"], i0, last), "w": 2, "dash": True}], "dots": [],
                    "fill": None,
                    "at": (last - 6, float(s["lo_x"][last - 6])) if _ok(s["lo_x"][last - 6]) else None})
        flips = [i for i in range(max(i0, 1), last + 1) if s["dir"][i] == 1 and s["dir"][i - 1] != 1]
        if flips:
            f = flips[-1]
            out.append({"label": "Direction ON · close above the %d-day high" % nt, "color": C_TREND, "lines": [],
                        "dots": [(f, float(C[f]))], "fill": None, "at": (f, float(C[f]))})
        tr_ = [t for t in donchian_sim(s, start=max(1, nt)) if t["ei"] >= i0][-6:]
        if tr_:
            t = tr_[-1]
            out.append({"label": "Buy · close above the %d-day high" % ne, "color": C_ON, "lines": [],
                        "dots": [(x["ei"], x["entry"]) for x in tr_], "fill": None, "at": (t["ei"], t["entry"])})
            xs = [x for x in tr_ if x["xi"] is not None]
            if xs:
                x = xs[-1]
                out.append({"label": "Sell · %d-day low hit" % nx, "color": C_STOP, "lines": [],
                            "dots": [(y["xi"], y["exit"]) for y in xs], "fill": None, "at": (x["xi"], x["exit"])})
        return out
    if key == "flag":
        sig = strat_flag(df, **P)
        if not sig:
            return []
        q, p, e, b = sig["q"], sig["p"], sig["e"], sig.get("b")
        hi, lo = sig["base_hi"], sig["base_lo"]
        h = df["High"].to_numpy(float)
        c = df["Close"].to_numpy(float)
        out.append({"label": "Advance +%s%% in %d days" % (fmt_num(sig["adv"], 0), sig["pole_bars"]),
                    "color": C_POLE, "lines": [{"pts": [(q, sig["pole_lo"]), (p, hi)], "w": 3}],
                    "dots": [(q, sig["pole_lo"]), (p, hi)], "fill": None,
                    "at": ((q + p) / 2.0, (sig["pole_lo"] + hi) / 2.0)})
        out.append({"label": "Flag · %d tight candles · pullback %s%%" % (sig["f"], fmt_num(sig["depth"], 1)),
                    "color": C_FLAG,
                    "lines": [{"pts": [(p, hi), (e + 0.5, hi)], "w": 2}, {"pts": [(p + 0.5, lo), (e + 0.5, lo)], "w": 2}],
                    "dots": [], "fill": [(p + 0.5, hi), (e + 0.5, hi), (e + 0.5, lo), (p + 0.5, lo)],
                    "at": ((p + e) / 2.0 + 0.5, lo)})
        if b is not None:
            out.append({"label": "Breakout above the base high · volume %s×" % fmt_num(sig["vol_x"], 1),
                        "color": C_ENTRY, "lines": [{"pts": [(e + 0.5, hi), (last + 0.5, hi)], "w": 2, "dash": True}],
                        "dots": [(b, float(c[b]))], "fill": None, "at": (b, float(h[b]))})
        else:
            out.append({"label": "Buy trigger · close above %s on ≥ %s× volume" % (fmt_num(hi, 2),
                                                                                    fmt_num(P["vol_x"], 1)),
                        "color": C_ENTRY, "lines": [{"pts": [(e + 0.5, hi), (last + 0.5, hi)], "w": 2, "dash": True}],
                        "dots": [], "fill": None, "at": (last, hi)})
        out.append({"label": "Stop · below the flag low", "color": C_STOP,
                    "lines": [{"pts": [(p + 0.5, sig["stop"]), (last + 0.5, sig["stop"])], "w": 1.5, "dash": True}],
                    "dots": [], "fill": None, "at": (last, sig["stop"])})
        return out
    if key == "ichimoku":
        if len(df) < P["senkou"] + P["kijun"] + 5:
            return []
        s = ichimoku_series(df, P["tenkan"], P["kijun"], P["senkou"])
        i0 = max(P["senkou"] + P["kijun"], last - int(span))

        def line(arr, a_, b_):
            return [(i, float(arr[i])) for i in range(a_, b_ + 1) if arr[i] == arr[i]]
        # bulut: A ve B arasında, renk üstünlüğe göre (yeşil = A üstte, kırmızı = B üstte) — parça parça
        i = i0
        segs = []
        while i <= last:
            if not (_ok(s["spa"][i]) and _ok(s["spb"][i])):
                i += 1
                continue
            up_ = s["spa"][i] >= s["spb"][i]
            j = i
            while j + 1 <= last and _ok(s["spa"][j + 1]) and _ok(s["spb"][j + 1]) and (s["spa"][j + 1] >= s["spb"][j + 1]) == up_:
                j += 1
            segs.append((i, j, up_))
            i = j + 1
        for a_, b_, up_ in segs:
            aa = line(s["spa"], max(i0, a_ - 1), b_)
            bb = line(s["spb"], max(i0, a_ - 1), b_)
            if len(aa) > 1 and len(bb) > 1:
                out.append({"label": None, "color": C_ON if up_ else C_STOP, "lines": [],
                            "dots": [], "fill": aa + bb[::-1], "at": None, "soft": True})
        mid_i = (i0 + last) // 2
        ymid = s["spb"][mid_i] if _ok(s["spb"][mid_i]) else s["spa"][mid_i]
        out.append({"label": "Kumo (cloud) · Senkou A / B", "color": "#8D96A5",
                    "lines": [{"pts": line(s["spa"], i0, last), "w": 1}, {"pts": line(s["spb"], i0, last), "w": 1,
                                                                         "dash": True}],
                    "dots": [], "fill": None, "at": (mid_i, float(ymid)) if _ok(ymid) else None})
        out.append({"label": "Tenkan (%d)" % P["tenkan"], "color": "#5B8CFF",
                    "lines": [{"pts": line(s["ten"], i0, last), "w": 1.6}], "dots": [], "fill": None,
                    "at": (last - 4, float(s["ten"][last - 4])) if _ok(s["ten"][last - 4]) else None})
        out.append({"label": "Kijun (%d) · stop & trail — exit on a close beyond it" % P["kijun"], "color": C_ENTRY,
                    "lines": [{"pts": line(s["kij"], i0, last), "w": 2.2}], "dots": [], "fill": None,
                    "at": (last - 11, float(s["kij"][last - 11])) if _ok(s["kij"][last - 11]) else None})
        lo_ok, so_ok = _ichi_rule_masks(df, P)
        C_SHORT2 = "#FB923C"
        if int(P["mode"]) == 1:          # v5.3: kademeli mod — aşama 1 (buluta giriş) ve aşama 2 (kırılım)
            d1l, d2l, d1s, d2s = [], [], [], []
            for i in range(max(i0, P["senkou"] + 1), last + 1):
                e_l, b_l, _, _ = _ichi_staged_flags(s, i, False)
                e_s, b_s, _, _ = _ichi_staged_flags(s, i, True)
                if e_l and lo_ok[i]:
                    d1l.append((i, float(s["c"][i])))
                if b_l and lo_ok[i]:
                    d2l.append((i, float(s["c"][i])))
                if e_s and so_ok[i]:
                    d1s.append((i, float(s["c"][i])))
                if b_s and so_ok[i]:
                    d2s.append((i, float(s["c"][i])))
            for pts, lab, col_ in ((d1l, "Stage 1 · into the cloud from below (⅓)", C_FLAG),
                                   (d2l, "Stage 2 · close above the cloud (⅔)", C_ON),
                                   (d1s, "Stage 1 short · into the cloud from above (⅓)", C_SHORT2),
                                   (d2s, "Stage 2 short · close below the cloud (⅔)", C_STOP)):
                if pts:
                    out.append({"label": lab, "color": col_, "lines": [], "dots": pts[-4:], "fill": None,
                                "at": pts[-1]})
            return out
        # giriş noktaları: kırılım (yalnız taze, 1–3. mum) ve geri çekilme sinyal günleri (long ve short)
        dots_b, dots_r, dots_bs, dots_rs = [], [], [], []
        av_ = atr(df, 14).to_numpy(dtype=float)
        ag_l, ag_s = ichi_kumo_ages(s, False), ichi_kumo_ages(s, True)
        for i in range(max(i0, P["senkou"] + P["kijun"] + 1), last + 1):
            if ichi_fresh_trigger(s, ag_l, lo_ok, av_, P, i):
                dots_b.append((i, float(s["c"][i])))
            elif P["bounce"] and _ichi_trend_ok(s, i) and _ichi_bounce(s, i) and lo_ok[i]:
                dots_r.append((i, float(s["c"][i])))
            if ichi_fresh_trigger(s, ag_s, so_ok, av_, P, i, True):
                dots_bs.append((i, float(s["c"][i])))
            elif P["bounce"] and _ichi_trend_ok(s, i, True) and _ichi_bounce(s, i, True) and so_ok[i]:
                dots_rs.append((i, float(s["c"][i])))
        for pts, lab, col_, n_ in ((dots_b, "Fresh Kumo breakout · candle 1–%d after the cloud exit" % ICHI_FRESH,
                                    C_ON, 5),
                                   (dots_r, "Kijun bounce · back above the Tenkan", C_FLAG, 4),
                                   (dots_bs, "Fresh Kumo breakdown (short) · candle 1–%d" % ICHI_FRESH, C_STOP, 5),
                                   (dots_rs, "Kijun bounce (short) · back below the Tenkan", C_SHORT2, 4)):
            if pts:
                out.append({"label": lab, "color": col_, "lines": [], "dots": pts[-n_:], "fill": None, "at": pts[-1]})
        return out
    if key == "wavetrend":
        sig = strat_wavetrend(df, **P)
        s = wavetrend_series(df, P)
        i0 = max(25, last - int(span), int(np.argmax(~np.isnan(s["lo"]))))

        def line(arr, a_, b_):
            return [(i, float(arr[i])) for i in range(a_, b_ + 1) if arr[i] == arr[i]]
        band_up, band_lo = line(s["up"], i0, last), line(s["lo"], i0, last)
        if len(band_up) > 1 and len(band_lo) > 1:
            out.append({"label": None, "color": "#8B9CF8", "lines": [], "dots": [],
                        "fill": band_up + band_lo[::-1], "at": None, "soft": True})
        out.append({"label": "Nadaraya-Watson envelope (±%s× error)" % fmt_num(P["nw_mult"], 1),
                    "color": "#8B9CF8",
                    "lines": [{"pts": band_up, "w": 1.3}, {"pts": band_lo, "w": 1.3}], "dots": [], "fill": None,
                    "at": (last - 7, float(s["up"][last - 7])) if _ok(s["up"][last - 7]) else None})
        out.append({"label": "NW mid-line · TP1 (40% sold here)", "color": C_ENTRY,
                    "lines": [{"pts": line(s["mid"], i0, last), "w": 1.5, "dash": True}], "dots": [], "fill": None,
                    "at": (last - 16, float(s["mid"][last - 16])) if _ok(s["mid"][last - 16]) else None})
        dots = []
        for i in range(max(i0 + 1, 2), last + 1):
            if _wt_sig_at(s, i, P, df if i == last else None):
                dots.append((i, float(s["c"][i])))
        if dots:
            out.append({"label": "WT cross up at the band · volume ≥ %s×" % fmt_num(P["vol_x"], 1),
                        "color": C_ON, "lines": [], "dots": dots[-5:], "fill": None, "at": dots[-1]})
        if sig:
            out.append({"label": "Stop · below the dip", "color": C_STOP,
                        "lines": [{"pts": [(max(i0, sig["b"] - 4), sig["stop"]), (last + 0.5, sig["stop"])],
                                   "w": 1.3, "dash": True}], "dots": [], "fill": None,
                        "at": (last - 2, sig["stop"])})
        return out
    if key == "divergence":                  # v5.8: uyumsuzluk çizgileri (fiyat) + son sinyalin stop / hedefleri
        ctx = div_context(df, P)
        if not ctx["on"]:
            return []
        i0 = max(int(P["prd"]) + 7, last - int(span))
        av_ = atr(df, 14).to_numpy(dtype=float)
        bull, bear, det = div_scan(ctx, P, i0, last)
        sigs = []
        for t in sorted(det):
            sg = div_signal_at(t, ctx, P, bull, bear, det)
            if sg:
                sigs.append(div_pack(t, sg[0], sg[1], ctx, av_))
        for pk in sigs[-6:]:
            bull_ = pk["side"] > 0
            nm = [DIV_IND[x["ind"]]["name"] for x in pk["hits"] if x["ind"] in DIV_IND]
            out.append({"label": "%s divergence ×%d · %s" % ("Bullish" if bull_ else "Bearish", len(nm),
                                                              ", ".join(nm[:5]) + (" …" if len(nm) > 5 else "")),
                        "color": C_ON if bull_ else C_STOP,
                        "lines": [{"pts": [(pk["p"], pk["x1"]), (pk["e"], pk["x2"])], "w": 2.2,
                                   "dash": pk["hid"] > pk["reg"]}],
                        "dots": [(pk["t"], float(ctx["c"][pk["t"]]))], "fill": None, "at": (pk["e"], pk["x2"])})
        sig = strat_divergence(df, **P)
        if sig:
            plan = strat_plan("divergence", df, sig, P)
            x0 = max(i0, int(sig["e"]))
            for y_, lab_, col_ in ((plan["stop"], "Stop · " + plan["stop_src"], C_STOP),
                                   (plan["tp1"], "TP1 (40 %) · " + plan["tp1_src"], C_ENTRY),
                                   (plan["tp2"], "TP2 · " + plan["tp2_src"], "#6EE7B7")):
                out.append({"label": lab_, "color": col_, "lines": [{"pts": [(x0, y_), (last + 0.5, y_)], "w": 1.3,
                                                                     "dash": True}],
                            "dots": [], "fill": None, "at": (last - 2, y_)})
        return out
    return []


# ---------------------------------------------------------------- backtest
BT_STRAT_REASONS = {"TP1": "Target 1 (partial)", "TP2": "Target 2", "Trail": "Channel stop", "BE": "Break-even stop",
                    "Kijun": "Close beyond the Kijun", "WT": "WaveTrend cross down",
                    "Cloud": "Close back out of the cloud (stage 1)"}


def describe_strategy(cfg):
    key = cfg.get("strat")
    P = strat_params(key, cfg.get("sp"))
    if key == "donchian2":
        s = ("Double Donchian · direction: close beyond the %d-day channel · entry: close beyond the %d-day "
             "channel · stop: trailing %d-day %s" % (P["n_trend"], P["n_entry"], P["n_exit"],
                                                    "low" if cfg.get("dir", "long") == "long" else "low / high"))
        s += " · " + {"long": "Long", "short": "Short", "both": "Long + Short"}.get(cfg.get("dir"), "Long")
    elif key == "flag":
        s = ("Flag after a strong advance · advance ≥ %s%% in ≤ %d days · %d–%d tight candles (pullback ≤ %s%%) · "
             "entry: close above the base high on ≥ %s× volume · stop below the flag low · 40%% at %sR, rest at the "
             "measured move · Long" % (fmt_num(P["min_adv"], 0), P["pole_max"], P["flag_min"], P["flag_max"],
                                      fmt_num(P["max_depth"], 0), fmt_num(P["vol_x"], 1), fmt_num(P["tp1_r"], 1)))
    if key == "ichimoku":
        if int(P["mode"]) == 1:
            s = ("Ichimoku %d / %d / %d · staged: ⅓ on the close into the cloud (stop just outside the cloud), ⅔ on "
                 "the close out of the other side · both parts trail on the Kijun"
                 % (P["tenkan"], P["kijun"], P["senkou"]))
        else:
            s = ("Ichimoku %d / %d / %d · entry: fresh Kumo breakout only (candle 1–%d after the close left the "
                 "cloud; %d–%d = aging, no entry), Tenkan / Kijun in line, Chikou clear, ≤ %s ATR from the Kijun%s · "
                 "exit: close beyond the Kijun (initial stop just past it)"
                 % (P["tenkan"], P["kijun"], P["senkou"], ICHI_FRESH, ICHI_FRESH + 1, ICHI_AGING,
                    fmt_num(P["max_atr"], 1), " · + Kijun-bounce entries (second entry)" if P["bounce"] else ""))
        rules = ([("weekly-cloud rule")] if P["wk_cloud"] else []) + \
            (["ADX ≥ %s" % fmt_num(P["adx_min"], 0)] if P["adx_min"] > 0 else [])
        if rules:
            s += " · market rule: " + ", ".join(rules)
        s += " · " + {"long": "Long", "short": "Short", "both": "Long + Short"}.get(cfg.get("dir"), "Long")
    elif key == "wavetrend":
        s = ("WaveTrend %d / %d cross up below −%d at the lower Nadaraya-Watson band (±%s× error, window %d) on "
             "≥ %s× volume · 40%% at the mid-line, rest at the upper band · out on a WT cross down above zero · Long"
             % (P["n1"], P["n2"], int(P["os"]), fmt_num(P["nw_mult"], 1), int(P["nw_win"]), fmt_num(P["vol_x"], 1)))
    elif key == "divergence":
        on = div_inds(P)
        s = ("Divergence for many indicators · at least %d of %d (%s) · pivots %d candles each side, up to %d pivots / "
             "%d candles back · %s · signal on the turn, trade at the next open · stop beyond the extreme (≤ %s ATR) · "
             "40%% at the neckline (≥ %sR), rest at %sR%s"
             % (P["min_n"], len(on), ", ".join(DIV_IND[k]["name"] for k in on), P["prd"], P["maxpp"], P["maxbars"],
                DIV_KIND_SET[int(P["kinds"])].lower(), fmt_num(P["risk_atr"], 1), fmt_num(P["tp1_r"], 1),
                fmt_num(P["tp2_r"], 1), " · 200-day trend filter" if int(P["trend"]) else ""))
        s += " · " + {"long": "Long", "short": "Short", "both": "Long + Short"}.get(cfg.get("dir"), "Long")
    if int(cfg.get("maxBars") or 0) > 0:
        s += " · max. %dd" % int(cfg["maxBars"])
    return s


def _bt_ichi_staged(df, cfg, P):
    """v5.3 — kademeli Kumo girişinin geçmiş testi. İki parça: aşama 1 (buluta giriş) riskin ⅓'ü, aşama 2 (bulutun
    öbür yanına kapanış) ⅔'ü; aşama 1 yoksa aşama 2 tek başına ⅔ açar. Sinyal mum kapanışında, işlem bir sonraki
    açılışta. Aşama 1 tek başınayken: buluttan geri dönüş kapanışı → çık ("Cloud"); aşama 2'den sonra her iki parça
    Kijun'un öbür yanındaki kapanışla çıkar ("Kijun"). Aynı mumda stop görülürse stop. Her parça ayrı işlem satırı."""
    total = len(df)
    N = max(30, min(int(round(float(cfg["yrs"]) * 252)), total - 1))
    start = total - N
    o, h, l, c = (df[k].to_numpy(dtype=float) for k in ("Open", "High", "Low", "Close"))
    dates = df.index
    av = atr(df, 14).to_numpy(dtype=float)
    s = ichimoku_series(df, P["tenkan"], P["kijun"], P["senkou"])
    rule_l, rule_s = _ichi_rule_masks(df, P)
    side_long = cfg.get("dir", "long") != "short"
    side_short = cfg.get("dir", "long") != "long"
    cap = max(100.0, float(cfg["cap"]))
    risk_pct = max(0.01, float(cfg["risk"])) / 100
    comm = max(0.0, float(cfg["comm"])) / 100
    max_bars = int(cfg["maxBars"])
    cash, legs, trades, pend, xnext = cap, [], [], None, None
    eq = np.full(total, cap, dtype=float)

    def close_leg(i, lg, px, reason):
        nonlocal cash
        sg = 1 if lg["long"] else -1
        pnl = sg * (px - lg["entry"]) * lg["qty"] - comm * (lg["entry"] + px) * lg["qty"]
        cash += pnl
        trades.append({"long": lg["long"], "ei": lg["ei"], "xi": i, "entry": lg["entry"], "exit": px,
                       "reason": reason, "pnl": pnl, "stage": lg["stage"],
                       "ret": (sg * (px - lg["entry"]) / lg["entry"] - comm * (lg["entry"] + px) / lg["entry"]) * 100,
                       "R": pnl / (lg["qty"] * lg["sd"]) if lg["sd"] > 0 else 0.0, "bars": i - lg["ei"] + 1})

    def edges(i):
        return min(s["spa"][i], s["spb"][i]), max(s["spa"][i], s["spb"][i])

    def stop_for(i, short, stage):
        a = av[i] if av[i] == av[i] else c[i] * 0.02
        lo_c, hi_c = edges(i)
        if stage == 1:
            return hi_c + 0.25 * a if short else lo_c - 0.25 * a
        kij = s["kij"][i]
        if short:
            return kij + 0.25 * a if (_ok(kij) and kij > c[i]) else hi_c + 0.25 * a
        return kij - 0.25 * a if (_ok(kij) and kij < c[i]) else lo_c - 0.25 * a

    for i in range(max(start, 1), total):
        if legs and xnext:                                       # dünkü kapanış kuralı → bugünkü açılışta çık
            for lg in legs:
                close_leg(i, lg, o[i], xnext)
            legs, xnext = [], None
        if pend is not None:                                     # dünkü sinyal → bugünkü açılışta gir
            px, lng = o[i], pend["long"]
            sd = (px - pend["stop"]) if lng else (pend["stop"] - px)
            used = sum(x["qty"] * x["entry"] for x in legs)
            if sd > 0 and px > 0:
                frac = 1 / 3 if pend["stage"] == 1 else 2 / 3
                qty = min(cash * risk_pct * frac / sd, max(0.0, cash - used) / px)
                if qty > 0:
                    if pend["stage"] == 2:                       # aşama 1'in stopu da Kijun stopuna çekilir
                        for lg in legs:
                            lg["sl"] = max(lg["sl"], pend["stop"]) if lng else min(lg["sl"], pend["stop"])
                    legs.append({"long": lng, "ei": i, "entry": px, "qty": qty, "sd": sd, "sl": pend["stop"],
                                 "stage": pend["stage"]})
            pend = None
        for lg in list(legs):                                    # gün içi stop
            hit = (l[i] <= lg["sl"]) if lg["long"] else (h[i] >= lg["sl"])
            if hit:
                px = min(o[i], lg["sl"]) if lg["long"] else max(o[i], lg["sl"])
                stage2 = any(x["stage"] == 2 for x in legs)
                close_leg(i, lg, px, "Trail" if stage2 and ((lg["sl"] > lg["entry"]) == lg["long"]) else "SL")
                legs.remove(lg)
        if legs:                                                 # kapanış kuralları
            lng = legs[0]["long"]
            lo_c, hi_c = edges(i)
            if any(x["stage"] == 2 for x in legs):
                kij = s["kij"][i]
                out_ = _ok(kij) and ((lng and c[i] < kij) or (not lng and c[i] > kij))
                why = "Kijun"
            else:
                out_ = _ok(lo_c) and ((lng and c[i] < lo_c) or (not lng and c[i] > hi_c))
                why = "Cloud"
            if out_:
                if i == total - 1:
                    for lg in legs:
                        close_leg(i, lg, c[i], why)
                    legs = []
                else:
                    xnext = why
            if legs and max_bars > 0 and i - min(x["ei"] for x in legs) + 1 >= max_bars:
                for lg in legs:
                    close_leg(i, lg, c[i], "Time")
                legs, xnext = [], None
        eq[i] = cash + sum((1 if x["long"] else -1) * (c[i] - x["entry"]) * x["qty"] for x in legs)
        if i >= total - 1 or xnext:
            continue
        if not legs:                                             # yeni sinyal: aşama 1 ya da doğrudan aşama 2
            for want, short in ((side_long, False), (side_short, True)):
                if not want or not (rule_s[i] if short else rule_l[i]):
                    continue
                e_, b_, _, _ = _ichi_staged_flags(s, i, short)
                if e_ or b_:
                    stg = 1 if e_ else 2
                    pend = {"long": not short, "stage": stg, "stop": stop_for(i, short, stg)}
                    break
        elif len(legs) == 1 and legs[0]["stage"] == 1:           # aşama 1 açık → aşama 2 ekle
            short = not legs[0]["long"]
            _, b_, _, _ = _ichi_staged_flags(s, i, short)
            if b_ and (rule_s[i] if short else rule_l[i]):
                pend = {"long": legs[0]["long"], "stage": 2, "stop": stop_for(i, short, 2)}
    for lg in legs:
        close_leg(total - 1, lg, c[total - 1], "Open")
    eq[total - 1] = cash
    idx = dates[start:]
    more = {"strat": "ichimoku", "boxes": [], "staged": True,
            "lines": [{"name": "Tenkan (%d)" % P["tenkan"], "color": "#5B8CFF", "dash": None,
                       "s": pd.Series(s["ten"][start:], index=idx)},
                      {"name": "Kijun (%d) — trail after stage 2" % P["kijun"], "color": C_ENTRY, "dash": None,
                       "s": pd.Series(s["kij"][start:], index=idx)}],
            "cloud": {"a": pd.Series(s["spa"][start:], index=idx), "b": pd.Series(s["spb"][start:], index=idx)}}
    trades.sort(key=lambda t: (t["xi"], t["ei"]))
    res = _bt_finish(trades, eq, c, dates, start, cap, cfg, ma=None, more=more)
    res["desc"] = describe_strategy(cfg)
    return res


def backtest_strategy(df, cfg, bench=None):
    """Hazır stratejinin geçmiş testi. Sinyal mum kapanışında oluşur, işlem bir sonraki açılışta açılır;
    aynı mumda stop ve hedef görülürse stop varsayılır. Sonuç biçimi backtest() ile aynıdır (+ çizim verileri)."""
    cfg = {**BT_DEFAULTS, **(cfg or {})}
    key = cfg.get("strat")
    if key not in STRAT_PARAMS:
        return {"ok": False, "msg": "Unknown strategy."}
    P = strat_params(key, cfg.get("sp"))
    cfg["sp"] = P
    if df is None or len(df) == 0:
        return {"ok": False, "msg": "No price data."}
    df = df.dropna(subset=["Open", "High", "Low", "Close"]).copy()
    total = len(df)
    need = {"donchian2": P.get("n_trend", 0) + P.get("n_entry", 0) + 5,
            "ichimoku": P.get("senkou", 0) + P.get("kijun", 0) + 10,
            "wavetrend": int(P.get("nw_win", 0)) + 30, "divergence": 80}.get(key, 60)
    if total < need:
        return {"ok": False, "msg": "Not enough price data (at least %d candles needed)." % need}
    if key == "ichimoku" and int(P["mode"]) == 1:          # v5.3: kademeli giriş — iki parçalı ayrı motor
        return _bt_ichi_staged(df, cfg, P)
    N = max(30, min(int(round(float(cfg["yrs"]) * 252)), total - 1))
    start = total - N
    o, h, l, c = (df[k].to_numpy(dtype=float) for k in ("Open", "High", "Low", "Close"))
    v = pd.to_numeric(df["Volume"], errors="coerce").fillna(0.0).to_numpy(float)
    dates = df.index
    av = atr(df, 14).to_numpy(dtype=float)
    # v5.3: hazır stratejilerde genel teyit filtresi YOK (haftalık trend / ADX / rejim yalnızca 1. stratejide).
    # Ichimoku'nun piyasa kuralları (haftalık bulut, ADX alt sınırı) stratejinin kendi ayarıdır — yöne göre.
    if key == "ichimoku":
        rule_l, rule_s = _ichi_rule_masks(df, P)
    else:
        rule_l = rule_s = np.ones(total, dtype=bool)
    cap = max(100.0, float(cfg["cap"]))
    risk_pct = max(0.01, float(cfg["risk"])) / 100
    comm = max(0.0, float(cfg["comm"])) / 100
    max_bars = int(cfg["maxBars"])
    part1 = 0.40
    cash, pos, trades, marks = cap, None, [], []
    eq = np.full(total, cap, dtype=float)
    s = donchian_series(df, P["n_trend"], P["n_entry"], P["n_exit"]) if key == "donchian2" else None
    ichi = ichimoku_series(df, P["tenkan"], P["kijun"], P["senkou"]) if key == "ichimoku" else None
    ages_l = ichi_kumo_ages(ichi, False) if ichi is not None else None      # v5.6: Kumo-kırılım yaşı
    ages_s = ichi_kumo_ages(ichi, True) if ichi is not None else None
    wts = wavetrend_series(df, P) if key == "wavetrend" else None
    side_long = cfg.get("dir", "long") != "short" or key in ("flag", "wavetrend")
    side_short = key in ("donchian2", "ichimoku", "divergence") and cfg.get("dir", "long") != "long"
    dctx = div_context(df, P) if key == "divergence" else None       # v5.8: uyumsuzluklar bir kez taranır
    if dctx is not None:
        d_bull, d_bear, d_det = div_scan(dctx, P, max(start - 2, int(P["prd"]) + 7), total - 1)

    def close_part(i, px, reason, qty):
        nonlocal cash, pos
        sg = 1 if pos["long"] else -1
        gross = sg * (px - pos["entry"]) * qty
        fees = comm * (pos["entry"] + px) * qty
        pnl = gross - fees
        cash += pnl
        trades.append({"long": pos["long"], "ei": pos["ei"], "xi": i, "entry": pos["entry"], "exit": px,
                       "reason": reason, "pnl": pnl,
                       "ret": (sg * (px - pos["entry"]) / pos["entry"] - comm * (pos["entry"] + px) / pos["entry"]) * 100,
                       "R": pnl / (qty * pos["sd"]) if pos["sd"] > 0 else 0.0, "bars": i - pos["ei"] + 1,
                       "inds": pos.get("inds")})
        pos["qty"] -= qty
        if pos["qty"] <= 1e-12:
            pos = None

    def signal(i):
        """i. barın kapanışındaki sinyal → {'long','stop','tp1','tp2','mark'} ya da None."""
        if key == "donchian2":
            nx = P["n_exit"]
            if side_long and s["dir"][i] == 1 and s["hi_e"][i] == s["hi_e"][i] and c[i] > s["hi_e"][i]:
                return {"long": True, "stop": float(np.nanmin(l[max(0, i - nx + 1):i + 1])), "tp1": None, "tp2": None}
            if side_short and s["dir"][i] == -1 and s["lo_e"][i] == s["lo_e"][i] and c[i] < s["lo_e"][i]:
                return {"long": False, "stop": float(np.nanmax(h[max(0, i - nx + 1):i + 1])), "tp1": None, "tp2": None}
            return None
        if key == "ichimoku":
            a = av[i] if av[i] == av[i] else c[i] * 0.02
            kij = ichi["kij"][i]
            if not _ok(kij) or a <= 0:
                return None
            if side_long and rule_l[i]:
                fresh = ichi_fresh_trigger(ichi, ages_l, rule_l, av, P, i)      # v5.6: yalnız 1–3. mum
                bnc = (P["bounce"] and _ichi_trend_ok(ichi, i) and _ichi_bounce(ichi, i))   # Kijun geri çekilmesi
                if (fresh or bnc) and (c[i] - kij) <= float(P["max_atr"]) * a:
                    return {"long": True, "stop": float(kij - 0.25 * a), "tp1": None, "tp2": None}
            if side_short and rule_s[i]:
                fresh = ichi_fresh_trigger(ichi, ages_s, rule_s, av, P, i, True)
                bnc = (P["bounce"] and _ichi_trend_ok(ichi, i, True) and _ichi_bounce(ichi, i, True))
                if (fresh or bnc) and (kij - c[i]) <= float(P["max_atr"]) * a:
                    return {"long": False, "stop": float(kij + 0.25 * a), "tp1": None, "tp2": None}
            return None
        if key == "wavetrend":
            if not (side_long and _wt_sig_at(wts, i, P)):
                return None
            a = av[i] if av[i] == av[i] else c[i] * 0.02
            lo0 = float(np.nanmin(l[max(0, i - 4):i + 1]))
            mid_, up_ = wts["mid"][i], wts["up"][i]
            if not (_ok(mid_) and _ok(up_)):
                return None
            return {"long": True, "stop": float(lo0 - 0.25 * a), "tp1": float(mid_), "tp2": float(up_)}
        if key == "divergence":
            sg = div_signal_at(i, dctx, P, d_bull, d_bear, d_det)
            if not sg:
                return None
            side, hits = sg
            if (side > 0 and not side_long) or (side < 0 and not side_short):
                return None
            pk = div_pack(i, side, hits, dctx, av)
            return {"long": side > 0, "stop": pk["stop"], "tp1": "div", "tp2": None, "neck": pk["neck"],
                    "atr": pk["atr"], "inds": [x["ind"] for x in hits]}
        g = _flag_at(h, l, c, v, i - 1, P)
        if not g or not (c[i] > g["base_hi"]):
            return None
        base = v[max(0, i - 20):i]
        m = float(base.mean()) if len(base) else 0.0
        if not (m > 0 and v[i] / m >= float(P["vol_x"])):
            return None
        a = av[i] if av[i] == av[i] else c[i] * 0.02
        return {"long": True, "stop": float(g["base_lo"] - 0.1 * a), "tp1": "r", "tp2": float(g["base_hi"] + g["pole_h"]),
                "mark": dict(g, b=i)}

    for i in range(max(start, 1), total):
        if pos is not None and i >= pos["ei"]:
            lng = pos["long"]
            if pos.get("xnext"):                                    # dünkü kapanış kuralı → bugünkü açılışta çık
                close_part(i, o[i], pos.pop("xnext"), pos["qty"])
        if pos is not None and i >= pos["ei"]:
            lng = pos["long"]
            if pos["chan"]:                                         # kanal stopu her gün yeniden hesaplanır
                ch_ = s["lo_x"][i] if lng else s["hi_x"][i]
                if ch_ == ch_:
                    pos["sl"] = max(pos["sl"], float(ch_)) if lng else min(pos["sl"], float(ch_))
            hit_sl = (l[i] <= pos["sl"]) if lng else (h[i] >= pos["sl"])
            if hit_sl:
                px = min(o[i], pos["sl"]) if lng else max(o[i], pos["sl"])
                close_part(i, px, "Trail" if pos["chan"] else ("BE" if pos["done1"] else "SL"), pos["qty"])
            else:                                                   # v5.8: hedefler short'ta aşağıda
                if pos["tp1"] is not None and not pos["done1"] and \
                        ((h[i] >= pos["tp1"]) if lng else (l[i] <= pos["tp1"])):
                    q1 = pos["qty"] * part1
                    pos["done1"] = True
                    pos["sl"] = max(pos["sl"], pos["entry"]) if lng else min(pos["sl"], pos["entry"])
                    close_part(i, max(o[i], pos["tp1"]) if lng else min(o[i], pos["tp1"]), "TP1", q1)
                if pos is not None and pos["tp2"] is not None and \
                        ((h[i] >= pos["tp2"]) if lng else (l[i] <= pos["tp2"])):
                    close_part(i, max(o[i], pos["tp2"]) if lng else min(o[i], pos["tp2"]), "TP2", pos["qty"])
            if pos is not None and key == "ichimoku":               # kural: Kijun'un altındaki KAPANIŞ → çık
                kij = ichi["kij"][i]
                if _ok(kij) and ((lng and c[i] < kij) or (not lng and c[i] > kij)):
                    if i == total - 1:
                        close_part(i, c[i], "Kijun", pos["qty"])
                    else:
                        pos["xnext"] = "Kijun"
            if pos is not None and key == "wavetrend":              # WT sıfırın üstünde aşağı kesişim → çık
                if (i >= 1 and _ok(wts["wt1"][i]) and _ok(wts["wt2"][i]) and wts["wt1"][i] < wts["wt2"][i]
                        and wts["wt1"][i - 1] >= wts["wt2"][i - 1] and wts["wt1"][i] > 0):
                    if i == total - 1:
                        close_part(i, c[i], "WT", pos["qty"])
                    else:
                        pos["xnext"] = "WT"
            if pos is not None and max_bars > 0 and i - pos["ei"] + 1 >= max_bars:
                close_part(i, c[i], "Time", pos["qty"])
        eq[i] = cash + ((1 if pos["long"] else -1) * (c[i] - pos["entry"]) * pos["qty"] if pos else 0.0)
        if pos is None and i < total - 1:
            sg_ = signal(i)
            if sg_:
                px = o[i + 1]
                sd = (px - sg_["stop"]) if sg_["long"] else (sg_["stop"] - px)
                tp1 = tp2 = None
                if sd > 0 and px > 0:
                    if sg_["tp1"] == "div":                     # v5.8: boyun çizgisi / R hedefleri; stop çok genişse yok
                        if sd > float(P["risk_atr"]) * float(sg_["atr"]):
                            sd = 0.0
                        else:
                            tp1, tp2, _r = div_targets(1 if sg_["long"] else -1, px, sg_["stop"], sg_["neck"], P)
                    elif sg_["tp1"] == "r":
                        tp1 = px + float(P["tp1_r"]) * sd
                        tp2 = sg_["tp2"]
                        if tp2 is not None:
                            tp2 = max(tp2, px + (float(P["tp1_r"]) + 1.5) * sd)
                    elif sg_["tp1"] is not None:                # v5.8 düzeltme: WaveTrend TP1 (NW orta çizgi) işlenir
                        tp1 = max(float(sg_["tp1"]), px + 0.6 * sd)
                        tp2 = max(float(sg_["tp2"]), tp1 + 0.8 * sd) if sg_["tp2"] is not None else None
                    else:
                        tp2 = sg_["tp2"]
                if sd > 0 and px > 0:
                    qty = min(cash * risk_pct / sd, cash / px)
                    if qty > 0:
                        pos = {"long": sg_["long"], "ei": i + 1, "entry": px, "qty": qty, "sd": sd,
                               "sl": sg_["stop"], "tp1": tp1, "tp2": tp2, "done1": False, "chan": key == "donchian2",
                               "inds": sg_.get("inds")}
                        if sg_.get("mark"):
                            marks.append(sg_["mark"])
    if pos is not None:
        close_part(total - 1, c[total - 1], "Open", pos["qty"])
    eq[total - 1] = cash
    idx = dates[start:]
    more = {"strat": key, "lines": [], "boxes": []}
    if key == "donchian2":
        dirs = pd.Series(s["dir"][start:], index=idx)
        more["lines"] = [
            {"name": "%d-day high (direction)" % P["n_trend"], "color": C_TREND, "dash": None,
             "s": pd.Series(s["hi_t"][start:], index=idx)},
            {"name": "%d-day high (entry)" % P["n_entry"], "color": C_ENTRY, "dash": None,
             "s": pd.Series(s["hi_e"][start:], index=idx)},
            {"name": "%d-day low (trailing stop)" % P["n_exit"], "color": C_STOP, "dash": "dot",
             "s": pd.Series(s["lo_x"][start:], index=idx)}]
        if side_short:
            more["lines"].append({"name": "%d-day low (direction, short)" % P["n_trend"], "color": C_TREND,
                                  "dash": "dash", "s": pd.Series(s["lo_t"][start:], index=idx)})
        more["dir"] = dirs
    elif key == "ichimoku":
        more["lines"] = [
            {"name": "Tenkan (%d)" % P["tenkan"], "color": "#5B8CFF", "dash": None,
             "s": pd.Series(ichi["ten"][start:], index=idx)},
            {"name": "Kijun (%d) — trail" % P["kijun"], "color": C_ENTRY, "dash": None,
             "s": pd.Series(ichi["kij"][start:], index=idx)}]
        more["cloud"] = {"a": pd.Series(ichi["spa"][start:], index=idx),
                         "b": pd.Series(ichi["spb"][start:], index=idx)}
    elif key == "wavetrend":
        more["lines"] = [
            {"name": "NW upper band", "color": "#8B9CF8", "dash": None, "s": pd.Series(wts["up"][start:], index=idx)},
            {"name": "NW mid-line (TP1)", "color": C_ENTRY, "dash": "dot", "s": pd.Series(wts["mid"][start:], index=idx)},
            {"name": "NW lower band", "color": "#8B9CF8", "dash": None, "s": pd.Series(wts["lo"][start:], index=idx)}]
    else:
        for g in marks:
            if g["q"] >= start:
                more["boxes"].append({"q": dates[g["q"]], "p": dates[g["p"]], "e": dates[g["e"]], "b": dates[g["b"]],
                                      "hi": g["base_hi"], "lo": g["base_lo"], "pole_lo": g["pole_lo"],
                                      "adv": g["adv"], "f": g["f"]})
    if key == "divergence":
        more["div_stats"] = div_ind_stats(trades)
    res = _bt_finish(trades, eq, c, dates, start, cap, cfg, ma=None, more=more)
    res["desc"] = describe_strategy(cfg)
    return res


# ======================================================================
# v5.8 — ÇOKLU İNDİKATÖR UYUMSUZLUĞU ("Divergence for many indicators")
#   LonesomeTheBlue'nun TradingView yöntemi: fiyat pivotları (onaylı), her indikatör için son N pivot geriye
#   doğru taranır; düzenli (fiyat daha düşük dip, indikatör daha yüksek dip) ya da gizli (fiyat daha yüksek dip,
#   indikatör daha düşük dip) uyumsuzluk + "görüş hattı" (aradaki barlar iki noktayı birleştiren çizginin
#   öbür yanına geçmez). Bitiş noktası bir önceki bar; bu barda indikatör ya da kapanış dönmüş olmalı → yeniden
#   boyama yok, geleceğe bakış yok. Kaç indikatör aynı anda uyumsuzsa sinyalin gücü o kadar yüksek.
# ======================================================================
def cmf(df, n=21):
    """Chaikin Money Flow (n): kapanışın mum içindeki yeri × hacim, n mumda toplanır (−1 … +1)."""
    n = int(n)
    h, l, c = (df[k].astype(float) for k in ("High", "Low", "Close"))
    v = pd.to_numeric(df["Volume"], errors="coerce").fillna(0.0)
    mfm = (((c - l) - (h - c)) / (h - l).replace(0, np.nan)).fillna(0.0)
    return (mfm * v).rolling(n, min_periods=n).sum() / v.rolling(n, min_periods=n).sum().replace(0, np.nan)


def momentum(close, n=10):
    """Momentum (n): kapanış − n mum önceki kapanış."""
    return close - close.shift(int(n))


def vw_macd(df, f=12, s=26):
    """Hacim ağırlıklı MACD: VWMA(f) − VWMA(s) — hacmi yüksek mumlar daha çok sayılır."""
    c = df["Close"].astype(float)
    v = pd.to_numeric(df["Volume"], errors="coerce").fillna(0.0)
    cv = c * v

    def vwma(n):
        n = int(n)
        return cv.rolling(n, min_periods=n).sum() / v.rolling(n, min_periods=n).sum().replace(0, np.nan)
    return vwma(f) - vwma(s)


DIV_IND_KEYS = ("rsi", "macd", "hist", "stoch", "cci", "mom", "obv", "vwmacd", "cmf", "mfi", "willr", "wt")
DIV_VOL_KEYS = ("obv", "vwmacd", "cmf", "mfi")
DIV_KIND_SET = {0: "Regular only", 1: "Hidden only", 2: "Regular + hidden"}
DIV_IND = {
    "rsi": {"name": "RSI", "grp": "Momentum",
            "what": "Relative Strength Index (%(rsi_n)d) — Wilder's share of up-moves, 0–100; below 30 oversold, "
                    "above 70 overbought.",
            "why": "Price prints a new extreme but the RSI does not — the move is losing speed."},
    "macd": {"name": "MACD", "grp": "Trend momentum",
             "what": "MACD line: EMA(%(macd_f)d) − EMA(%(macd_s)d) of the close — how far the fast trend runs away "
                     "from the slow one.",
             "why": "The fast trend stops pulling away from the slow trend — the swing is running out of steam."},
    "hist": {"name": "MACD hist.", "grp": "Trend momentum",
             "what": "MACD histogram: MACD line − its %(macd_sig)d-period signal line — the acceleration of the trend.",
             "why": "The earliest MACD signal: momentum turns before the lines cross."},
    "stoch": {"name": "Stochastic", "grp": "Momentum",
              "what": "Stochastic %%K (%(stoch_n)d, smoothed %(stoch_sm)d): where the close sits in the "
                      "%(stoch_n)d-candle high–low range, 0–100.",
              "why": "Price makes a new extreme, yet it closes less extreme inside its range."},
    "cci": {"name": "CCI", "grp": "Momentum",
            "what": "Commodity Channel Index (%(cci_n)d): distance of the typical price from its average in mean "
                    "deviations; ±100 = stretched.",
            "why": "The stretch away from the average shrinks — the extreme is being absorbed."},
    "mom": {"name": "Momentum", "grp": "Momentum",
            "what": "Momentum (%(mom_n)d): close minus the close %(mom_n)d candles ago, in price units.",
            "why": "The latest %(mom_n)d-candle move is smaller than the previous one."},
    "obv": {"name": "OBV", "grp": "Volume",
            "what": "On-Balance Volume: running total of volume — added on up closes, subtracted on down closes.",
            "why": "Volume flows the other way than price: accumulation at lows, distribution at highs."},
    "vwmacd": {"name": "VW-MACD", "grp": "Volume",
               "what": "Volume-weighted MACD: VWMA(%(macd_f)d) − VWMA(%(macd_s)d) — candles with heavy volume "
                       "count more.",
               "why": "Like MACD, but it only counts when volume agrees."},
    "cmf": {"name": "CMF", "grp": "Volume",
            "what": "Chaikin Money Flow (%(cmf_n)d): where each close sits inside its candle, weighted by volume, "
                    "summed over %(cmf_n)d candles (−1 … +1).",
            "why": "Closes move to the other end of the candles on volume — buyers (sellers) step in."},
    "mfi": {"name": "MFI", "grp": "Volume",
            "what": "Money Flow Index (%(mfi_n)d): a volume-weighted RSI of the typical price, 0–100.",
            "why": "Less money flows with the move on the second swing than on the first."},
    "willr": {"name": "Williams %R", "grp": "Momentum",
              "what": "Williams %%R (%(willr_n)d): distance of the close from the %(willr_n)d-candle high, 0 to −100.",
              "why": "Same idea as the Stochastic, unsmoothed — reacts first."},
    "wt": {"name": "WaveTrend", "grp": "Momentum",
           "what": "LazyBear WaveTrend (%(wt_n1)d / %(wt_n2)d): a channel oscillator of the typical price; ±60 = "
                   "stretched.",
           "why": "The oscillator washes out less on the second swing."},
}


def div_inds(P):
    """Açık indikatörler (sabit sırada)."""
    raw = set(re.findall(r"[a-z]+", str((P or {}).get("inds") or "")))
    return [k for k in DIV_IND_KEYS if k in raw]


def div_ind_text(key, P=None):
    P = strat_params("divergence", P)
    d = DIV_IND.get(key) or {"name": key, "grp": "", "what": "", "why": ""}
    try:
        what = d["what"] % P
    except (KeyError, TypeError, ValueError):
        what = d["what"]
    return {"key": key, "name": d["name"], "grp": d["grp"], "what": what, "why": d["why"] % P if "%" in d["why"]
            else d["why"]}


def div_series(df, P, on=None):
    """Açık indikatörlerin serileri (numpy). Hepsi yalnızca geçmiş barlardan hesaplanır."""
    on = list(on if on is not None else div_inds(P))
    c = df["Close"].astype(float)
    out = {}
    if "rsi" in on:
        out["rsi"] = rsi(c, P["rsi_n"])
    if "macd" in on or "hist" in on:
        line, _sg, hist = macd(c, P["macd_f"], P["macd_s"], P["macd_sig"])
        if "macd" in on:
            out["macd"] = line
        if "hist" in on:
            out["hist"] = hist
    if "stoch" in on:
        out["stoch"] = stoch(df, P["stoch_n"], 3, P["stoch_sm"])[0]
    if "cci" in on:
        out["cci"] = cci(df, P["cci_n"])
    if "mom" in on:
        out["mom"] = momentum(c, P["mom_n"])
    if "obv" in on:
        out["obv"] = obv(df)
    if "vwmacd" in on:
        out["vwmacd"] = vw_macd(df, P["macd_f"], P["macd_s"])
    if "cmf" in on:
        out["cmf"] = cmf(df, P["cmf_n"])
    if "mfi" in on:
        out["mfi"] = mfi(df, P["mfi_n"])
    if "willr" in on:
        out["willr"] = williams_r(df, P["willr_n"])
    if "wt" in on:
        out["wt"] = wavetrend(df, P["wt_n1"], P["wt_n2"])[0]
    return {k: pd.to_numeric(out[k], errors="coerce").to_numpy(float) for k in on if k in out}


def div_context(df, P):
    """Tarama için ortak veri: indikatörler, fiyat kaynağı, onaylı pivotlar. Hacim verisi yoksa (endeks, döviz)
    hacim indikatörleri kendiliğinden kapanır."""
    on = div_inds(P)
    vol = pd.to_numeric(df["Volume"], errors="coerce").fillna(0.0)
    no_vol = float(vol.tail(120).abs().sum()) <= 0
    if no_vol:
        on = [k for k in on if k not in DIV_VOL_KEYS]
    h, l, c = (df[k].astype(float).to_numpy() for k in ("High", "Low", "Close"))
    lo_src, hi_src = (l, h) if int(P["src"]) == 1 else (c, c)
    prd = int(P["prd"])
    _ph0, pl = pivot_points(pd.Series(lo_src), prd, prd)
    ph, _pl0 = pivot_points(pd.Series(hi_src), prd, prd)
    ctx = {"ind": div_series(df, P, on), "on": on, "no_vol": no_vol, "h": h, "l": l, "c": c,
           "lo": lo_src, "hi": hi_src, "pl": pl, "ph": ph, "n": len(c), "P": P}
    ctx["sma200"] = sma(df["Close"].astype(float), 200).to_numpy(float) if int(P["trend"]) else None
    return ctx


def _div_at(t, side, ctx, P, confirm=True):
    """t. barın kapanışında görünen uyumsuzluklar. side: +1 boğa (dipler) · −1 ayı (tepeler).
    Yalnızca t'ye kadar onaylanmış fiyat pivotları kullanılır (p + prd ≤ t). confirm=True: bitiş noktası t−1 ve
    t'de indikatör ya da kapanış dönmüş olmalı; confirm=False: bitiş noktası t (henüz dönüş yok — "forming").
    Döner: [{'ind','kind','p','e'}] — her indikatör en fazla bir kez (önce düzenli, yoksa gizli)."""
    prd = int(P["prd"])
    e = t - 1 if confirm else t
    if e < 1 or t >= ctx["n"]:
        return []
    piv = ctx["pl"] if side > 0 else ctx["ph"]
    src = ctx["lo"] if side > 0 else ctx["hi"]
    c = ctx["c"]
    k = bisect.bisect_right(piv, t - prd)
    cands = []
    for j in range(k - 1, -1, -1):
        p = piv[j]
        ln = t - p
        if ln > int(P["maxbars"]) or len(cands) >= int(P["maxpp"]):
            break
        if ln > 5 and p < e:
            cands.append(p)
    if not cands:
        return []
    kinds = int(P["kinds"])
    want = (["reg"] if kinds in (0, 2) else []) + (["hid"] if kinds in (1, 2) else [])
    x_e = src[e]
    out = []
    for key, arr in ctx["ind"].items():
        a_e = arr[e]
        if a_e != a_e:
            continue
        if confirm:
            a_t = arr[t]
            if side > 0 and not ((a_t == a_t and a_t > a_e) or c[t] > c[e]):
                continue
            if side < 0 and not ((a_t == a_t and a_t < a_e) or c[t] < c[e]):
                continue
        found = None
        for kind in want:
            for p in cands:
                a_p = arr[p]
                if a_p != a_p:
                    continue
                x_p = src[p]
                if side > 0:
                    ok_ = (a_e > a_p and x_e < x_p) if kind == "reg" else (a_e < a_p and x_e > x_p)
                else:
                    ok_ = (a_e < a_p and x_e > x_p) if kind == "reg" else (a_e > a_p and x_e < x_p)
                if not ok_:
                    continue
                if e - p > 1:                                   # görüş hattı: aradaki barlar çizgiyi kesmez
                    f = (np.arange(p + 1, e) - p) / float(e - p)
                    l1 = a_p + (a_e - a_p) * f
                    l2 = c[p] + (c[e] - c[p]) * f
                    seg_a, seg_c = arr[p + 1:e], c[p + 1:e]
                    with np.errstate(invalid="ignore"):
                        bad = (np.any(seg_a < l1) or np.any(seg_c < l2)) if side > 0 else \
                            (np.any(seg_a > l1) or np.any(seg_c > l2))
                    if bad:
                        continue
                found = {"ind": key, "kind": kind, "p": int(p), "e": int(e)}
                break
            if found:
                break
        if found:
            out.append(found)
    return out


def div_scan(ctx, P, i0, i1):
    """[i0, i1] aralığındaki her bar için onaylı uyumsuzluk sayıları (boğa, ayı) + eşiği geçen barların ayrıntısı."""
    n = ctx["n"]
    bull, bear, det = np.zeros(n, dtype=int), np.zeros(n, dtype=int), {}
    mn = int(P["min_n"])
    for t in range(max(int(i0), int(P["prd"]) + 7), min(int(i1), n - 1) + 1):
        hb = _div_at(t, 1, ctx, P)
        hs = _div_at(t, -1, ctx, P)
        bull[t], bear[t] = len(hb), len(hs)
        if len(hb) >= mn or len(hs) >= mn:
            det[t] = (hb, hs)
    return bull, bear, det


def div_signal_at(t, ctx, P, bull, bear, det):
    """t'de yeni sinyal var mı? (eşik + kümenin ilk barı + isteğe bağlı 200 günlük trend filtresi)
    Döner: (side, hits) ya da None."""
    mn = int(P["min_n"])
    if t < 1 or t not in det:
        return None
    nb, ns = int(bull[t]), int(bear[t])
    side = 1 if (nb >= mn and nb > ns) else (-1 if (ns >= mn and ns > nb) else 0)
    if not side:
        return None
    if (bull[t - 1] if side > 0 else bear[t - 1]) >= mn:     # aynı uyumsuzluğun devamı — yeni sinyal değil
        return None
    s2 = ctx.get("sma200")
    if s2 is not None:
        m = s2[t]
        if not _ok(m) or (side > 0 and ctx["c"][t] < m) or (side < 0 and ctx["c"][t] > m):
            return None
    return side, det[t][0 if side > 0 else 1]


def div_pack(t, side, hits, ctx, av):
    """Sinyalin seviyeleri: ortak başlangıç pivotu, stop (uyumsuzluk ucunun ötesi), boyun çizgisi (iki dip arasındaki
    tepe — ayıda iki tepe arasındaki dip)."""
    h, l, c = ctx["h"], ctx["l"], ctx["c"]
    e = int(hits[0]["e"]) if hits else t - 1
    a = float(av[t]) if _ok(av[t]) and av[t] > 0 else float(c[t]) * 0.02
    ps = [int(x["p"]) for x in hits]
    p_ref = max(set(ps), key=lambda q: (ps.count(q), q)) if ps else max(0, e - 10)
    w0 = max(0, e - 1)
    if side > 0:
        stop = float(np.nanmin(l[w0:t + 1])) - 0.2 * a
        neck = float(np.nanmax(h[p_ref + 1:e])) if e - p_ref > 1 else float(h[e])
    else:
        stop = float(np.nanmax(h[w0:t + 1])) + 0.2 * a
        neck = float(np.nanmin(l[p_ref + 1:e])) if e - p_ref > 1 else float(l[e])
    reg = sum(1 for x in hits if x["kind"] == "reg")
    return {"side": side, "t": int(t), "e": e, "p": int(p_ref), "stop": stop, "neck": neck, "atr": a,
            "hits": hits, "reg": reg, "hid": len(hits) - reg,
            "x1": float((ctx["lo"] if side > 0 else ctx["hi"])[p_ref]),
            "x2": float((ctx["lo"] if side > 0 else ctx["hi"])[e])}


def div_targets(side, entry, stop, neck, P):
    """TP1 = boyun çizgisi (en az tp1_r × risk) · TP2 = tp2_r × risk (TP1'in en az 1R ötesinde)."""
    r = (entry - stop) if side > 0 else (stop - entry)
    if not (r > 0):
        return None, None, r
    if side > 0:
        t1 = max(float(neck), entry + float(P["tp1_r"]) * r)
        t2 = max(entry + float(P["tp2_r"]) * r, t1 + r)
    else:
        t1 = min(float(neck), entry - float(P["tp1_r"]) * r)
        t2 = min(entry - float(P["tp2_r"]) * r, t1 - r)
    return t1, t2, r


def _div_hit_rows(hits, ctx, P):
    """Arayüz için indikatör satırları: ad, tür, iki noktadaki değer."""
    rows = []
    for x in hits:
        arr = ctx["ind"].get(x["ind"])
        if arr is None:
            continue
        tx = div_ind_text(x["ind"], P)
        rows.append({"ind": x["ind"], "name": tx["name"], "grp": tx["grp"], "kind": x["kind"], "p": int(x["p"]),
                     "e": int(x["e"]), "v1": float(arr[x["p"]]), "v2": float(arr[x["e"]])})
    return rows


def strat_divergence(df, **params):
    """Son barların durumu: breakout (taze, onaylı uyumsuzluk) · armed (uyumsuzluk var ama stop çok geniş) ·
    forming (fiyat yeni uç yaptı, indikatörler uyumsuz — dönüş bekleniyor)."""
    P = strat_params("divergence", params)
    if df is None or len(df) < 60:
        return None
    ctx = div_context(df, P)
    if not ctx["on"]:
        return None
    last = ctx["n"] - 1
    av = atr(df, 14).to_numpy(float)
    i0 = max(int(P["prd"]) + 7, last - ST_FRESH - 1)
    bull, bear, det = div_scan(ctx, P, i0, last)
    mn = int(P["min_n"])

    def pack(t, side, hits, state, confirm=True):
        pk = div_pack(t, side, hits, ctx, av)
        rows = _div_hit_rows(hits, ctx, P)
        nm = [r_["name"] for r_ in rows]
        word = "Bullish" if side > 0 else "Bearish"
        ext = "low" if side > 0 else "high"
        reg_, hid_ = pk["reg"], pk["hid"]
        dom = "reg" if reg_ >= hid_ else "hid"
        lower_px = (side > 0) == (dom == "reg")          # düzenli boğa / gizli ayı: fiyat daha düşük
        moved = "%s %s" % ("lower" if lower_px else "higher", ext)
        ind_moved = "%s %ss" % ("higher" if lower_px else "lower", ext)
        dom_nm = [r_["name"] for r_ in rows if r_["kind"] == dom]
        oth_nm = [r_["name"] for r_ in rows if r_["kind"] != dom]
        nv = sum(1 for r_ in rows if r_["ind"] in DIV_VOL_KEYS)
        conf = 0.50 + 0.07 * (len(hits) - mn) + (0.05 if reg_ else 0.0) + (0.06 if nv >= 2 else 0.0)
        if state == "armed":
            conf *= 0.8
        if state == "forming":
            conf = 0.40 + 0.03 * (len(hits) - mn)
        vx = _vx_at(df, t)
        pxe = float(ctx["c"][t])
        sig = {"key": "divergence", "kind": "bull" if side > 0 else "bear", "side": "long" if side > 0 else "short",
               "name": "%s ×%d · %s" % (word, len(hits), ", ".join(nm[:4]) + (" …" if len(nm) > 4 else "")),
               "state": state, "level": pxe, "stop": float(pk["stop"]), "neck": float(pk["neck"]),
               "bars_since": int(last - t), "conf": round(min(0.95, max(0.15, conf)), 2), "vol_x": round(float(vx), 2),
               "vol_ok": True, "start": int(max(0, pk["p"] - 6)), "b": int(t), "e": int(pk["e"]), "p": int(pk["p"]),
               "hits": rows, "inds": nm, "n": len(hits), "n_on": len(ctx["on"]), "min_n": mn,
               "reg": int(reg_), "hid": int(hid_), "len": int(pk["e"] - pk["p"]), "x1": pk["x1"], "x2": pk["x2"],
               "no_vol": bool(ctx["no_vol"]), "atr": float(pk["atr"])}
        sig["note"] = ("Price made a %s (%s → %s over %d candles) but %s made %s (%s)%s"
                       % (moved, fmt_num(pk["x1"], 2), fmt_num(pk["x2"], 2), sig["len"],
                          ", ".join(dom_nm) or "the indicators", ind_moved,
                          "regular — reversal" if dom == "reg" else "hidden — trend continuation",
                          (" · also %s: %s" % ("hidden" if dom == "reg" else "regular", ", ".join(oth_nm)))
                          if oth_nm else ""))
        if state == "forming":
            sig["note"] += (" · not confirmed yet — the trigger is a close %s today's close (or the indicators "
                            "turning)" % ("above" if side > 0 else "below"))
        elif state == "armed":
            sig["note"] += " · stop %s ATR away — wider than the %s ATR limit" % (
                fmt_num(abs(pxe - pk["stop"]) / max(pk["atr"], 1e-9), 1), fmt_num(P["risk_atr"], 1))
        return sig

    for t in range(last, last - ST_FRESH - 1, -1):
        if t <= i0:
            break
        sg = div_signal_at(t, ctx, P, bull, bear, det)
        if not sg:
            continue
        side, hits = sg
        pk = div_pack(t, side, hits, ctx, av)
        if t < last:                                           # sinyalden sonra stop kırıldıysa geçersiz
            if side > 0 and float(np.nanmin(ctx["l"][t + 1:last + 1])) <= pk["stop"]:
                continue
            if side < 0 and float(np.nanmax(ctx["h"][t + 1:last + 1])) >= pk["stop"]:
                continue
        wide = abs(float(ctx["c"][t]) - pk["stop"]) > float(P["risk_atr"]) * pk["atr"]
        return pack(t, side, hits, "armed" if wide else "breakout")
    best = None
    for side in (1, -1):
        hits = _div_at(last, side, ctx, P, confirm=False)
        if len(hits) >= mn and (best is None or len(hits) > len(best[1])):
            best = (side, hits)
    if best:
        s2 = ctx.get("sma200")
        if s2 is not None and _ok(s2[last]) and ((best[0] > 0 and ctx["c"][last] < s2[last]) or
                                                 (best[0] < 0 and ctx["c"][last] > s2[last])):
            return None
        return pack(last, best[0], best[1], "forming", confirm=False)
    return None


def div_many(df, P=None, i_from=0):
    """Grafik katmanı ("Many indicators"): onaylı uyumsuzluk sinyalleri — divergences() ile aynı biçim
    (+ 'n' indikatör sayısı, 'inds' adlar). i_from'dan önceki sinyaller atlanır."""
    P = strat_params("divergence", P)
    if df is None or len(df) < 60:
        return []
    ctx = div_context(df, P)
    if not ctx["on"]:
        return []
    last = ctx["n"] - 1
    bull, bear, det = div_scan(ctx, P, max(int(i_from), int(P["prd"]) + 7), last)
    out = []
    for t in sorted(det):
        sg = div_signal_at(t, ctx, P, bull, bear, det)
        if not sg:
            continue
        side, hits = sg
        ps = [x["p"] for x in hits]
        p = max(set(ps), key=lambda q: (ps.count(q), q))
        e = hits[0]["e"]
        reg = sum(1 for x in hits if x["kind"] == "reg")
        src = ctx["lo"] if side > 0 else ctx["hi"]
        kind = ("reg_" if reg * 2 >= len(hits) else "hid_") + ("bull" if side > 0 else "bear")
        out.append({"i1": int(p), "i2": int(e), "p1": float(src[p]), "p2": float(src[e]), "o1": None, "o2": None,
                    "kind": kind, "n": len(hits), "t": int(t),
                    "inds": [DIV_IND[x["ind"]]["name"] for x in hits if x["ind"] in DIV_IND]})
    return out


def div_ind_stats(trades):
    """Backtest: hangi indikatörün uyumsuzluğu bu sembolde işe yaradı? Kısmi çıkışlar aynı pozisyonda toplanır."""
    pos = {}
    for t in trades:
        k = (t.get("ei"), bool(t.get("long")))
        d = pos.setdefault(k, {"pnl": 0.0, "inds": t.get("inds") or []})
        d["pnl"] += float(t.get("pnl") or 0.0)
    rows = []
    for key in DIV_IND_KEYS:
        ps = [d for d in pos.values() if key in d["inds"]]
        if not ps:
            continue
        w = [d for d in ps if d["pnl"] > 0]
        gw = sum(d["pnl"] for d in w)
        gl = -sum(d["pnl"] for d in ps if d["pnl"] <= 0)
        rows.append({"ind": key, "name": DIV_IND[key]["name"], "grp": DIV_IND[key]["grp"], "n": len(ps),
                     "wins": len(w), "win": len(w) / len(ps) * 100, "pf": (gw / gl) if gl > 0 else (float("inf") if gw
                                                                                                   > 0 else 0.0),
                     "pnl": sum(d["pnl"] for d in ps)})
    rows.sort(key=lambda r: (-r["win"], -r["n"]))
    return rows


# ======================================================================
# v5.8 — PAIRS TRADING (istatistiksel arbitraj)
#   İki hisse birlikte hareket ediyorsa (eşbütünleşik), aralarındaki fark (spread) ortalamasına döner. Spread'in
#   z-skoru ±2'yi geçince ucuz olan alınır, pahalı olan açığa satılır; z sıfıra dönünce ikisi birlikte kapatılır.
#   Hedge oranı ve z-skoru kayan pencerede, her gün yalnızca o güne kadarki veriden hesaplanır (geleceğe bakmaz).
#   Engle–Granger testi: log fiyatlarda OLS → artıklara ADF. p-değeri: iki değişkenli, sabitli test için
#   144 000 simülasyondan (T = 300–750) — MacKinnon'un kritik değerleriyle örtüşür (1 % −3.90, 5 % −3.34, 10 % −3.04).
# ======================================================================
EG_PTAB = ((-4.57, 0.001), (-4.34, 0.0025), (-4.13, 0.005), (-3.91, 0.01), (-3.69, 0.02), (-3.55, 0.03),
           (-3.35, 0.05), (-3.18, 0.075), (-3.06, 0.10), (-2.86, 0.15), (-2.71, 0.20), (-2.58, 0.25),
           (-2.46, 0.30), (-2.25, 0.40), (-2.06, 0.50), (-1.87, 0.60), (-1.65, 0.70), (-1.40, 0.80),
           (-1.00, 0.90), (-0.63, 0.95), (0.10, 0.99))
EG_CRIT = {1: -3.90, 5: -3.34, 10: -3.04}
# v5.14 — giriş |z| 2,0 → 2,5 ve z penceresi 60 → 120 gün (walk-forward 2008–2026, botun aylık seçimiyle:
#   PF 1,04 → 1,33 · 2015'ten beri 0,86 → 1,21). Ek "seçim dışı test yılı" filtresi denendi, sonucu kötüleştirdi.
PAIR_DEFAULTS = {"win": 120, "entry": 2.5, "exit": 0.0, "stop": 3.5, "max_days": 30, "yrs": 3, "comm": 0.1,
                 "cap": 10000.0, "form": 252}
PAIR_LIMITS = {"win": (20, 250), "entry": (1.0, 4.0), "exit": (-1.0, 1.5), "stop": (2.0, 8.0), "max_days": (3, 250),
               "yrs": (1, 10), "comm": (0.0, 1.0), "cap": (100.0, 1e9), "form": (120, 756)}
# "Kullanılabilir" eşikleri — arayüzde ve README'de aynen yazılır
PAIR_USABLE = {"p": 0.05, "hl_min": 2.0, "hl_max": 40.0, "trades": 6, "win": 60.0, "pf": 1.2, "mdd": -25.0}
PAIR_GROUPS = ("US stocks", "ETFs", "Futures", "Crypto", "Europe")
# v5.8 — Aday çiftler: aynı para birimi, aynı iş modeli / aynı fiyat sürücüsü. Bu liste bir HİPOTEZ listesidir —
# hangisinin gerçekten kullanılabilir olduğunu Pair Lab gerçek verilerle test eder (isabet oranı, PF, eşbütünleşme).
PAIR_CANDIDATES = [
    ("KO", "PEP", "US stocks", "Soft drinks — same customers, same costs"),
    ("PG", "CL", "US stocks", "Household & personal care"),
    ("CL", "KMB", "US stocks", "Household paper & care products"),
    ("MDLZ", "HSY", "US stocks", "Snacks & chocolate (cocoa prices)"),
    ("MO", "PM", "US stocks", "Tobacco — US vs international Marlboro"),
    ("GIS", "CAG", "US stocks", "Packaged food"),
    ("WMT", "COST", "US stocks", "Big-box retail"),
    ("HD", "LOW", "US stocks", "Home improvement — same housing cycle"),
    ("MCD", "YUM", "US stocks", "Quick-service restaurant franchisors"),
    ("V", "MA", "US stocks", "Card networks — near-identical business"),
    ("JPM", "BAC", "US stocks", "Money-centre banks"),
    ("GS", "MS", "US stocks", "Investment banks"),
    ("C", "WFC", "US stocks", "Large US banks"),
    ("SPGI", "MCO", "US stocks", "Credit ratings duopoly"),
    ("ICE", "CME", "US stocks", "Exchange operators"),
    ("MMC", "AON", "US stocks", "Insurance brokers"),
    ("CB", "TRV", "US stocks", "Property & casualty insurers"),
    ("ADP", "PAYX", "US stocks", "Payroll processors"),
    ("XOM", "CVX", "US stocks", "Integrated oil majors"),
    ("COP", "EOG", "US stocks", "Oil producers (E&P)"),
    ("SLB", "HAL", "US stocks", "Oilfield services"),
    ("VLO", "MPC", "US stocks", "Refiners — same crack spread"),
    ("KMI", "WMB", "US stocks", "Gas pipelines"),
    ("BP", "SHEL", "US stocks", "European oil majors (US listings)"),
    ("UNP", "CSX", "US stocks", "Railroads"),
    ("UPS", "FDX", "US stocks", "Parcel delivery"),
    ("CAT", "DE", "US stocks", "Heavy machinery"),
    ("LMT", "NOC", "US stocks", "Defence primes"),
    ("GD", "LHX", "US stocks", "Defence & government tech"),
    ("WM", "RSG", "US stocks", "Waste management duopoly"),
    ("DAL", "UAL", "US stocks", "Network airlines — same fuel & demand"),
    ("MAR", "HLT", "US stocks", "Hotel franchisors"),
    ("NUE", "STLD", "US stocks", "Steel mini-mills"),
    ("FCX", "SCCO", "US stocks", "Copper miners"),
    ("LIN", "APD", "US stocks", "Industrial gases"),
    ("VMC", "MLM", "US stocks", "Construction aggregates"),
    ("SHW", "PPG", "US stocks", "Paints & coatings"),
    ("AMAT", "LRCX", "US stocks", "Semiconductor equipment"),
    ("KLAC", "AMAT", "US stocks", "Semiconductor equipment"),
    ("TXN", "ADI", "US stocks", "Analog chips"),
    ("TMO", "DHR", "US stocks", "Life-science tools"),
    ("UNH", "ELV", "US stocks", "Managed care"),
    ("ABT", "MDT", "US stocks", "Medical devices"),
    ("MRK", "PFE", "US stocks", "Big pharma"),
    ("DUK", "SO", "US stocks", "Regulated utilities (Southeast)"),
    ("AEP", "XEL", "US stocks", "Regulated utilities"),
    ("T", "VZ", "US stocks", "Telecom duopoly"),
    ("PSA", "EXR", "US stocks", "Self-storage REITs"),
    ("O", "NNN", "US stocks", "Net-lease REITs"),
    ("AVB", "EQR", "US stocks", "Apartment REITs"),
    ("EWA", "EWC", "ETFs", "Australia vs Canada — commodity economies (classic pair)"),
    ("GDX", "GDXJ", "ETFs", "Gold miners — large vs junior"),
    ("GLD", "SLV", "ETFs", "Gold vs silver"),
    ("USO", "BNO", "ETFs", "WTI vs Brent oil funds"),
    ("KRE", "KBE", "ETFs", "Regional banks vs all banks"),
    ("HYG", "JNK", "ETFs", "High-yield bond funds"),
    ("IWM", "IJR", "ETFs", "US small caps — Russell 2000 vs S&P 600"),
    ("EWG", "EWQ", "ETFs", "Germany vs France"),
    ("GC=F", "SI=F", "Futures", "Gold vs silver futures"),
    ("CL=F", "BZ=F", "Futures", "WTI vs Brent crude"),
    ("ZC=F", "ZW=F", "Futures", "Corn vs wheat"),
    ("ZS=F", "ZM=F", "Futures", "Soybeans vs soybean meal (crush)"),
    ("BTC-USD", "ETH-USD", "Crypto", "Bitcoin vs Ether"),
    ("BMW.DE", "MBG.DE", "Europe", "German premium carmakers"),
    ("VOW3.DE", "MBG.DE", "Europe", "German carmakers"),
    ("ALV.DE", "MUV2.DE", "Europe", "Allianz vs Munich Re"),
    ("DBK.DE", "CBK.DE", "Europe", "German banks"),
    ("RWE.DE", "EOAN.DE", "Europe", "German utilities"),
    ("ADS.DE", "PUM.DE", "Europe", "Sportswear — Adidas vs Puma"),
]


def pair_key(a, b):
    return "%s/%s" % (str(a).upper(), str(b).upper())


def pair_parse(txt):
    """"KO/PEP, V-MA; XOM CVX" → [('KO','PEP'), …] (en fazla 300 çift, tekrarsız)."""
    out, seen = [], set()
    for part in re.split(r"[,;\n]+", str(txt or "")):
        part = re.sub(r"\s+(?:vs\.?|v)\s+", "/", part.strip(), flags=re.I)
        syms = [s for s in re.split(r"[\s/|:]+", part.upper()) if s][:2]
        if len(syms) == 2 and syms[0] != syms[1]:
            k = pair_key(*syms)
            if k not in seen:
                seen.add(k)
                out.append((syms[0], syms[1]))
    return out[:300]


def pair_cfg(over=None):
    c = dict(PAIR_DEFAULTS)
    for k, v in (over or {}).items():
        if k not in c:
            continue
        try:
            v = type(PAIR_DEFAULTS[k])(v)
        except (TypeError, ValueError):
            continue
        lo, hi = PAIR_LIMITS.get(k, (v, v))
        c[k] = type(PAIR_DEFAULTS[k])(min(max(v, lo), hi))
    if c["exit"] >= c["entry"]:
        c["exit"] = round(c["entry"] - 0.5, 2)
    if c["stop"] <= c["entry"]:
        c["stop"] = round(c["entry"] + 1.0, 2)
    return c


def eg_pvalue(t):
    """Engle–Granger t istatistiği → yaklaşık p-değeri."""
    if not _ok(t):
        return NAN
    xs = [a for a, _ in EG_PTAB]
    ps = [b for _, b in EG_PTAB]
    if t <= xs[0]:
        return 0.0005
    if t >= xs[-1]:
        return 0.995
    return float(np.interp(t, xs, ps))


def _ols(y, x):
    xm, ym = float(np.mean(x)), float(np.mean(y))
    sxx = float(np.sum((x - xm) ** 2))
    if not sxx > 0:
        return NAN, NAN, None
    b = float(np.sum((x - xm) * (y - ym)) / sxx)
    a = ym - b * xm
    return a, b, y - a - b * x


def adf_t(e, lags=1):
    """ADF t istatistiği (sabitsiz — artıklar sıfır ortalamalı): Δe_t = γ·e_{t−1} + Σ φ_i·Δe_{t−i}."""
    e = np.asarray(e, float)
    e = e[~np.isnan(e)]
    if len(e) < 30:
        return NAN
    de = np.diff(e)
    Y = de[lags:]
    X = np.column_stack([e[lags:-1]] + [de[lags - k:-k] for k in range(1, lags + 1)])
    try:
        beta = np.linalg.lstsq(X, Y, rcond=None)[0]
        inv = np.linalg.inv(X.T @ X)
    except Exception:
        return NAN
    res = Y - X @ beta
    s2 = float(res @ res) / max(1, len(Y) - X.shape[1])
    se = float(np.sqrt(s2 * inv[0, 0]))
    return float(beta[0] / se) if se > 0 else NAN


def half_life(e):
    """Ortalamaya dönüş yarı ömrü (gün): Δe = λ·e_{t−1} + c → −ln2 / λ."""
    e = np.asarray(e, float)
    e = e[~np.isnan(e)]
    if len(e) < 20:
        return NAN
    x = e[:-1]
    X = np.column_stack([x, np.ones(len(x))])
    try:
        lam = float(np.linalg.lstsq(X, np.diff(e), rcond=None)[0][0])
    except Exception:
        return NAN
    return float(-np.log(2) / lam) if lam < 0 else float("inf")


def eg_test(la, lb):
    """Engle–Granger: log A = α + β·log B + e → ADF(e). Döner: {t, p, beta, alpha, hl}."""
    la, lb = np.asarray(la, float), np.asarray(lb, float)
    m = ~(np.isnan(la) | np.isnan(lb))
    la, lb = la[m], lb[m]
    if len(la) < 60:
        return {"t": NAN, "p": NAN, "beta": NAN, "alpha": NAN, "hl": NAN}
    a, b, e = _ols(la, lb)
    if e is None:
        return {"t": NAN, "p": NAN, "beta": NAN, "alpha": NAN, "hl": NAN}
    t = adf_t(e, 1)
    return {"t": t, "p": eg_pvalue(t), "beta": b, "alpha": a, "hl": half_life(e)}


def _pair_idx(df):
    d = df[["Open", "Close"]].astype(float).copy()
    idx = pd.DatetimeIndex(d.index)
    if idx.tz is not None:
        idx = idx.tz_localize(None)
    d.index = idx.normalize()
    return d[~d.index.duplicated(keep="last")]


def pair_frame(da, db):
    """İki sembolün ortak günleri: Open_a, Close_a, Open_b, Close_b (pozitif, boşluksuz)."""
    if da is None or db is None or len(da) < 60 or len(db) < 60:
        return None
    try:
        j = _pair_idx(da).join(_pair_idx(db), how="inner", lsuffix="_a", rsuffix="_b").dropna()
    except Exception:
        return None
    j = j[(j > 0).all(axis=1)]
    return j if len(j) >= 60 else None


def pair_zscore(j, win=60):
    """Kayan pencerede (win gün) OLS: log A = α_t + β_t·log B. z_t = (log A − α_t − β_t·log B) / σ_t —
    t gününün değeri yalnızca t'ye kadarki win günden hesaplanır."""
    y = np.log(j["Close_a"].to_numpy(float))
    x = np.log(j["Close_b"].to_numpy(float))
    n, w = len(y), int(win)
    nan = np.full(n, np.nan)
    if n < w + 2:
        return nan, nan.copy(), nan.copy(), nan.copy()
    y0, x0 = y - y[0], x - x[0]

    def rs(v):
        cs = np.cumsum(np.insert(v, 0, 0.0))
        out = np.full(n, np.nan)
        out[w - 1:] = cs[w:] - cs[:-w]
        return out
    sx, sy, sxx, syy, sxy = rs(x0), rs(y0), rs(x0 * x0), rs(y0 * y0), rs(x0 * y0)
    W = float(w)
    vx = sxx - sx * sx / W
    cxy = sxy - sx * sy / W
    vy = syy - sy * sy / W
    with np.errstate(invalid="ignore", divide="ignore"):
        beta = np.where(vx > 1e-12, cxy / vx, np.nan)
        alpha = (sy - beta * sx) / W
        ssr = np.maximum(vy - beta * cxy, 0.0)
        sd = np.sqrt(ssr / (W - 2))
        z = np.where(sd > 1e-12, (y0 - alpha - beta * x0) / sd, np.nan)
    return z, beta, alpha, sd


def pair_backtest(j, cfg=None):
    """Bir çiftin geçmiş testi. Sinyal günün kapanışında, işlem ertesi açılışta (iki bacak birlikte):
    z ≤ −giriş → A al + B açığa sat (β ile dolar dengeli) · z ≥ +giriş → tersi. Çıkış: z ortalamaya döner
    (|z| ≤ çıkış bandı), z durdurma seviyesini aşar, süre dolar ya da hedge oranı geçersizleşir (β ≤ 0).
    Pozisyon büyüklüğü: brüt = sermayenin %100'ü (yarısı long, yarısı short). Komisyon her bacakta, giriş + çıkış."""
    c = pair_cfg(cfg)
    n = len(j) if j is not None else 0
    if n < c["win"] + 30:
        return {"ok": False, "msg": "Not enough common history (at least %d days needed)." % (c["win"] + 30)}
    z, beta, _alpha, _sd = pair_zscore(j, c["win"])
    oa, ca, ob, cb = (j[k].to_numpy(float) for k in ("Open_a", "Close_a", "Open_b", "Close_b"))
    N = max(30, min(int(round(c["yrs"] * 252)), n - c["win"] - 1))
    start = n - N
    cap, comm = float(c["cap"]), float(c["comm"]) / 100.0
    cash, pos, trades, pend, xnext = cap, None, [], None, None
    eq = np.full(n, cap)
    inpos = np.zeros(n, dtype=bool)

    def close(i, pa, pb, why):
        nonlocal cash, pos
        g = pos["d"] * (pos["qa"] * (pa - pos["pa"]) - pos["qb"] * (pb - pos["pb"]))
        fee = comm * (pos["qa"] * pa + pos["qb"] * pb)
        cash += g - fee
        pnl = g - fee - pos["fee0"]
        trades.append({"d": pos["d"], "ei": pos["ei"], "xi": i, "pa0": pos["pa"], "pb0": pos["pb"], "pa1": pa, "pb1": pb,
                       "z0": pos["z0"], "z1": float(z[i - 1]) if i >= 1 and _ok(z[i - 1]) else NAN, "why": why,
                       "pnl": pnl, "ret": pnl / pos["gross"] * 100.0, "days": i - pos["ei"] + 1, "beta": pos["beta"]})
        pos = None

    for i in range(max(start, c["win"]), n):
        if pos is not None and xnext:
            close(i, oa[i], ob[i], xnext)
            xnext = None
        if pend is not None and pos is None:
            d, bt = pend
            gross = max(0.0, cash)
            na = gross / (1.0 + bt)
            nb = gross - na
            if na > 0 and nb > 0 and oa[i] > 0 and ob[i] > 0:
                fee0 = comm * gross
                cash -= fee0
                pos = {"d": d, "ei": i, "pa": oa[i], "pb": ob[i], "qa": na / oa[i], "qb": nb / ob[i], "beta": bt,
                       "z0": float(z[i - 1]), "gross": gross, "fee0": fee0}
            pend = None
        upl = pos["d"] * (pos["qa"] * (ca[i] - pos["pa"]) - pos["qb"] * (cb[i] - pos["pb"])) if pos else 0.0
        eq[i] = cash + upl
        inpos[i] = pos is not None
        if i >= n - 1:
            continue
        zi = z[i]
        if not _ok(zi):
            continue
        if pos is not None:
            d = pos["d"]
            if (d > 0 and zi >= -c["exit"]) or (d < 0 and zi <= c["exit"]):
                xnext = "Mean"
            elif (d > 0 and zi <= -c["stop"]) or (d < 0 and zi >= c["stop"]):
                xnext = "Stop"
            elif i - pos["ei"] + 1 >= c["max_days"]:
                xnext = "Time"
            elif not (_ok(beta[i]) and beta[i] > 0):
                xnext = "Hedge"
        elif _ok(beta[i]) and beta[i] > 0:
            if zi <= -c["entry"]:
                pend = (1, float(beta[i]))
            elif zi >= c["entry"]:
                pend = (-1, float(beta[i]))
    if pos is not None:
        close(n - 1, ca[n - 1], cb[n - 1], "Open")
        eq[n - 1] = cash
    idx = j.index[start:]
    eq_s = pd.Series(eq[start:], index=idx)
    dd = eq_s / eq_s.cummax() - 1
    rets = eq_s.pct_change().dropna()
    wins = [t for t in trades if t["pnl"] > 0]
    gw = sum(t["pnl"] for t in wins)
    gl = -sum(t["pnl"] for t in trades if t["pnl"] <= 0)
    half = start + N // 2
    t1 = [t for t in trades if t["ei"] < half]
    t2 = [t for t in trades if t["ei"] >= half]
    yrs = max(len(eq_s) / 252.0, 1e-9)
    fin = float(eq_s.iloc[-1])
    k = {"n": len(trades), "wins": len(wins), "win": (len(wins) / len(trades) * 100.0) if trades else 0.0,
         "pf": float(gw / gl) if gl > 0 else (float("inf") if gw > 0 else 0.0),
         "avg": float(np.mean([t["ret"] for t in trades])) if trades else 0.0,
         "days": float(np.mean([t["days"] for t in trades])) if trades else 0.0,
         "ret": (fin / cap - 1) * 100.0, "cagr": ((fin / cap) ** (1 / yrs) - 1) * 100.0 if fin > 0 else -100.0,
         "mdd": float(dd.min()) * 100.0 if len(dd) else 0.0,
         "sharpe": float(rets.mean() / rets.std() * np.sqrt(252)) if len(rets) > 2 and rets.std() > 0 else 0.0,
         "expo": float(inpos[start:].mean() * 100.0),
         "win1": (sum(1 for t in t1 if t["pnl"] > 0) / len(t1) * 100.0) if t1 else NAN,
         "win2": (sum(1 for t in t2 if t["pnl"] > 0) / len(t2) * 100.0) if t2 else NAN,
         "n1": len(t1), "n2": len(t2)}
    for t in trades:
        t["ed"], t["xd"] = j.index[t["ei"]], j.index[t["xi"]]
    return {"ok": True, "kpi": k, "trades": trades, "eq": eq_s, "dd": dd * 100.0, "cfg": c,
            "z": pd.Series(z[start:], index=idx), "beta": pd.Series(beta[start:], index=idx),
            "range": (idx[0], idx[-1]), "start": start}


def pair_verdict(a):
    """Kullanılabilir · İzle · Kullanılamaz — ve nedenleri (eşikler PAIR_USABLE'da)."""
    U = PAIR_USABLE
    k = a.get("kpi") or {}
    why = []
    p_best = min([p for p in (a.get("p1y"), a.get("pfull")) if _ok(p)] or [1.0])
    coint = p_best <= U["p"]
    hl = a.get("hl")
    hl_ok = _ok(hl) and U["hl_min"] <= hl <= U["hl_max"]
    bt_ok = (k.get("n", 0) >= U["trades"] and k.get("win", 0) >= U["win"] and k.get("pf", 0) >= U["pf"]
             and k.get("mdd", -100) >= U["mdd"])
    if not coint:
        why.append("not cointegrated (p %s)" % (fmt_num(p_best * 100, 1) + " %"))
    if not hl_ok:
        why.append("half-life %s days" % (fmt_num(hl, 0) if _ok(hl) and hl != float("inf") else "∞"))
    if k.get("n", 0) < U["trades"]:
        why.append("only %d trades" % k.get("n", 0))
    else:
        if k.get("win", 0) < U["win"]:
            why.append("win rate %s %%" % fmt_num(k.get("win", 0), 0))
        if k.get("pf", 0) < U["pf"]:
            why.append("profit factor %s" % fmt_num(k.get("pf", 0), 2))
        if k.get("mdd", -100) < U["mdd"]:
            why.append("drawdown %s %%" % fmt_num(k.get("mdd", 0), 0))
    if coint and hl_ok and bt_ok:
        return "usable", "Usable", why
    if bt_ok or (coint and hl_ok):
        return "watch", "Watch", why
    return "no", "Not usable", why


def pair_analyze(da, db, cfg=None, a=None, b=None):
    """Tek çiftin tam analizi: eşbütünleşme (son 1 yıl ve tüm test dönemi), yarı ömür, getiri korelasyonu,
    güncel β ve z, geçmiş test, karar. Veri yetersizse None."""
    c = pair_cfg(cfg)
    j = pair_frame(da, db)
    if j is None or len(j) < c["win"] + 60:
        return None
    bt = pair_backtest(j, c)
    if not bt.get("ok"):
        return None
    la, lb = np.log(j["Close_a"].to_numpy(float)), np.log(j["Close_b"].to_numpy(float))
    f = int(min(c["form"], len(la)))
    e1 = eg_test(la[-f:], lb[-f:])
    ef = eg_test(la[bt["start"]:], lb[bt["start"]:])
    ra, rb = np.diff(la[-f:]), np.diff(lb[-f:])
    corr = float(np.corrcoef(ra, rb)[0, 1]) if len(ra) > 10 and np.std(ra) > 0 and np.std(rb) > 0 else NAN
    z_now = float(bt["z"].iloc[-1]) if len(bt["z"]) and _ok(bt["z"].iloc[-1]) else NAN
    b_now = float(bt["beta"].iloc[-1]) if len(bt["beta"]) and _ok(bt["beta"].iloc[-1]) else NAN
    sig = "—"
    if _ok(z_now) and _ok(b_now) and b_now > 0:
        if z_now <= -c["entry"]:
            sig = "long"
        elif z_now >= c["entry"]:
            sig = "short"
        elif abs(z_now) >= 0.75 * c["entry"]:
            sig = "near"
    out = {"a": a, "b": b, "key": pair_key(a or "A", b or "B"), "n_days": len(j), "kpi": bt["kpi"],
           "p1y": e1["p"], "t1y": e1["t"], "pfull": ef["p"], "tfull": ef["t"], "hl": e1["hl"], "corr": corr,
           "beta": b_now, "beta_static": e1["beta"], "z": z_now, "sig": sig, "cfg": c,
           "last": str(j.index[-1].date()), "px_a": float(j["Close_a"].iloc[-1]), "px_b": float(j["Close_b"].iloc[-1])}
    out["verdict"], out["verdict_txt"], out["why"] = pair_verdict(out)
    return out


def pair_rank_key(r):
    """Sıralama: önce karar (usable → watch → no), sonra isabet oranı, sonra PF; az işlemli çiftler geride."""
    k = r.get("kpi") or {}
    order = {"usable": 0, "watch": 1, "no": 2}.get(r.get("verdict"), 3)
    enough = 0 if k.get("n", 0) >= PAIR_USABLE["trades"] else 1
    pf = k.get("pf", 0.0)
    return (order, enough, -k.get("win", 0.0), -(pf if pf != float("inf") else 99.0), -k.get("n", 0))


def pair_signal_live(da, db, cfg=None, live_a=None, live_b=None):
    """Bot için güncel z: günlük kapanışlar + (varsa) canlı fiyat bugünün değeri olarak.
    Döner: {'z','beta','pa','pb'} ya da None."""
    c = pair_cfg(cfg)
    j = pair_frame(da, db)
    if j is None or len(j) < c["win"] + 5:
        return None
    j = j.copy()
    if live_a and live_b and live_a > 0 and live_b > 0:
        today = pd.Timestamp.now().normalize()
        if j.index[-1] >= today:
            j.iloc[-1, j.columns.get_loc("Close_a")] = float(live_a)
            j.iloc[-1, j.columns.get_loc("Close_b")] = float(live_b)
        else:
            row = pd.DataFrame({"Open_a": [live_a], "Close_a": [live_a], "Open_b": [live_b], "Close_b": [live_b]},
                               index=[today])
            j = pd.concat([j, row])
    z, beta, _a, _s = pair_zscore(j, c["win"])
    if not (_ok(z[-1]) and _ok(beta[-1])):
        return None
    return {"z": float(z[-1]), "beta": float(beta[-1]), "pa": float(j["Close_a"].iloc[-1]),
            "pb": float(j["Close_b"].iloc[-1])}


# ======================================================================
# v5.8 — MOMENTUM ROTASYONU
#   Her ay sonunda evrendeki enstrümanlar son 3 / 6 / 12 ayın getirisine göre sıralanır; en güçlü N tanesi eşit
#   ağırlıkla tutulur. Mutlak momentum: getirisi negatif olan alınmaz (yer güvenli limana / nakde kalır). Piyasa
#   filtresi: gösterge endeks 200 günlük ortalamasının altındaysa hepsi güvenli limana. Tampon: elde tutulan bir
#   enstrüman sıralamada ilk N + tampon içinde kaldıkça satılmaz (gereksiz alım-satım olmasın).
#   Sinyal ay sonu kapanışında, işlem ayın ilk işlem gününün kapanışında (bir gün gecikme → geleceğe bakmaz).
# ======================================================================
ROT_UNIVERSES = {
    "us_sectors": {"name": "US sector ETFs (SPDR)", "ccy": "USD", "bench": "SPY", "safe": "IEF",
                   "syms": ["XLK", "XLF", "XLV", "XLE", "XLI", "XLY", "XLP", "XLU", "XLB", "XLRE", "XLC"],
                   "note": "US-listed ETFs — EU retail investors usually cannot buy them (no KID); use the UCITS "
                           "list for real money."},
    "ucits": {"name": "UCITS ETFs on Xetra", "ccy": "EUR", "bench": "EUNL.DE", "safe": "EUNH.DE",
              "syms": ["EUNL.DE", "SXR8.DE", "SXRV.DE", "EXS1.DE", "SXRT.DE", "IS3N.DE", "ZPRR.DE", "4GLD.DE"],
              "note": "MSCI World, S&P 500, Nasdaq-100, DAX, Euro Stoxx 50, Emerging Markets, Russell 2000 and gold — "
                      "all buyable for EU investors; safe haven: euro government bonds (EUNH)."},
    "assets": {"name": "Global asset classes (US ETFs)", "ccy": "USD", "bench": "SPY", "safe": "SHY",
               "syms": ["SPY", "QQQ", "IWM", "EFA", "EEM", "TLT", "IEF", "GLD", "DBC", "VNQ"],
               "note": "Stocks, bonds, gold, commodities and real estate — the classic dual-momentum universe."},
    "nasdaq": {"name": "Nasdaq-100 leaders", "ccy": "USD", "bench": "QQQ", "safe": None,
               "syms": ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "AVGO", "TSLA", "COST", "NFLX", "AMD",
                        "ADBE", "PEP", "CSCO", "TMUS", "INTU", "QCOM", "AMAT", "TXN", "ISRG"],
               "note": "Single stocks rotate faster and swing harder than ETFs — expect deeper drawdowns."},
    "dax": {"name": "German large caps (DAX names)", "ccy": "EUR", "bench": "^GDAXI", "safe": None,
            "syms": ["SAP.DE", "SIE.DE", "ALV.DE", "DTE.DE", "AIR.DE", "MBG.DE", "BMW.DE", "BAS.DE", "MUV2.DE",
                     "IFX.DE", "ADS.DE", "DBK.DE", "DHL.DE", "RWE.DE", "EOAN.DE", "VOW3.DE", "HEN3.DE", "MRK.DE",
                     "RHM.DE", "DB1.DE"],
            "note": "20 of the largest German companies; benchmark: the DAX index."},
}
ROT_DEFAULTS = {"top": 3, "w1": 0.0, "w3": 1.0, "w6": 1.0, "w12": 1.0, "skip": 0, "abs": 1, "mkt": 1, "buffer": 1,
                "vol_adj": 0, "comm": 0.1, "yrs": 5, "cap": 10000.0}
ROT_LIMITS = {"top": (1, 10), "w1": (0.0, 5.0), "w3": (0.0, 5.0), "w6": (0.0, 5.0), "w12": (0.0, 5.0), "skip": (0, 1),
              "abs": (0, 1), "mkt": (0, 1), "buffer": (0, 5), "vol_adj": (0, 1), "comm": (0.0, 1.0), "yrs": (1, 15),
              "cap": (100.0, 1e9)}
ROT_LB = {"w1": 21, "w3": 63, "w6": 126, "w12": 252}


def rot_cfg(over=None):
    c = dict(ROT_DEFAULTS)
    for k, v in (over or {}).items():
        if k not in c:
            continue
        try:
            v = type(ROT_DEFAULTS[k])(v)
        except (TypeError, ValueError):
            continue
        lo, hi = ROT_LIMITS.get(k, (v, v))
        c[k] = type(ROT_DEFAULTS[k])(min(max(v, lo), hi))
    if c["w1"] + c["w3"] + c["w6"] + c["w12"] <= 0:
        c["w3"] = c["w6"] = c["w12"] = 1.0
    return c


def rot_universe(key, watch=None, custom=None):
    """Evren tanımı: {'name','syms','bench','safe','ccy','note'} — izleme listesi / özel liste dahil."""
    if key in ROT_UNIVERSES:
        return dict(ROT_UNIVERSES[key], key=key)
    syms = [s for s in (watch if key == "watch" else custom) or [] if s]
    syms = list(dict.fromkeys(str(s).upper() for s in syms))[:40]
    eur = sum(1 for s in syms if str(s).upper().endswith((".DE", ".F", ".PA", ".AS", ".MI", ".MC")))
    ccy = "EUR" if syms and eur * 2 > len(syms) else "USD"
    return {"key": key, "name": "My watchlist" if key == "watch" else "Custom list", "syms": syms,
            "bench": "EUNL.DE" if ccy == "EUR" else "SPY", "safe": None, "ccy": ccy,
            "note": "Your own symbols — benchmark %s." % ("MSCI World (EUNL)" if ccy == "EUR" else "S&P 500 (SPY)")}


def rot_frame(hist, syms):
    """Kapanışlar tablosu (tarih × sembol), tarih indeksi normalize; eksik günler önceki kapanışla doldurulmaz."""
    cols = {}
    for s in syms:
        df = (hist or {}).get(s)
        if df is None or not len(df):
            continue
        cl = pd.to_numeric(df["Close"], errors="coerce")
        idx = pd.DatetimeIndex(cl.index)
        if idx.tz is not None:
            idx = idx.tz_localize(None)
        cl.index = idx.normalize()
        cols[s] = cl[~cl.index.duplicated(keep="last")]
    if not cols:
        return None
    fr = pd.DataFrame(cols).sort_index()
    return fr.dropna(how="all")


def rot_scores(fr, i, cfg):
    """i. satırdaki (gün) momentum skoru: ağırlıklı 1 / 3 / 6 / 12 ay getirisi (isteğe bağlı son ay atlanır,
    oynaklığa bölünür). Döner: {sym: (skor, {w1: getiri…}, oynaklık)} — yeterli geçmişi olmayan atlanır."""
    c = rot_cfg(cfg)
    sk = 21 if c["skip"] else 0
    out = {}
    for s in fr.columns:
        col = fr[s].to_numpy(float)
        j = i - sk
        if j < 0 or not _ok(col[j]) or col[j] <= 0:
            continue
        rets, wsum, sc = {}, 0.0, 0.0
        okk = True
        for wk, L in ROT_LB.items():
            if j - L < 0 or not _ok(col[j - L]) or col[j - L] <= 0:
                if c[wk] > 0:
                    okk = False
                rets[wk] = NAN
                continue
            r = col[j] / col[j - L] - 1
            rets[wk] = r
            if c[wk] > 0:
                sc += c[wk] * r
                wsum += c[wk]
        if not okk or wsum <= 0:
            continue
        sc /= wsum
        seg = col[max(0, i - 63):i + 1]
        seg = seg[~np.isnan(seg)]
        vol = float(np.std(np.diff(np.log(seg))) * np.sqrt(252)) if len(seg) > 20 else NAN
        if c["vol_adj"] and _ok(vol) and vol > 0:
            sc = sc / vol
        out[s] = (float(sc), rets, vol)
    return out


def rot_pick(scores, held, cfg, risk_on=True):
    """Hedef sepet: ilk N (mutlak momentum ve tamponla). Döner: (seçilenler, sıralama listesi)."""
    c = rot_cfg(cfg)
    rank = sorted(scores, key=lambda s: -scores[s][0])
    if not risk_on and c["mkt"]:
        return [], rank
    ok_ = [s for s in rank if (scores[s][0] > 0 or not c["abs"])]
    keep = [s for s in held if s in ok_ and rank.index(s) < c["top"] + c["buffer"]]
    pick = list(keep)
    for s in ok_:
        if len(pick) >= c["top"]:
            break
        if s not in pick:
            pick.append(s)
    return pick[:c["top"]], rank


def _month_last(s):
    """Ay sonu değerleri (pandas sürümünden bağımsız: 'ME' yeni, 'M' eski takma ad)."""
    try:
        return s.resample("ME").last()
    except ValueError:
        return s.resample("M").last()


def _rot_risk_on(fr_b, i):
    if fr_b is None:
        return True
    col = fr_b.to_numpy(float)
    if i < 200 or not _ok(col[i]):
        return True
    m = np.nanmean(col[i - 199:i + 1])
    return bool(col[i] >= m)


def rot_backtest(fr, uni, cfg=None):
    """Aylık rotasyonun geçmiş testi. fr: kapanışlar (evren + gösterge + güvenli liman). Ay sonu sinyal, ertesi
    işlem günü kapanışında işlem; komisyon değişen ağırlık başına. Döner: eğri, gösterge eğrisi, ay ay sepetler,
    KPI'lar."""
    c = rot_cfg(cfg)
    syms = [s for s in uni["syms"] if s in fr.columns]
    if not syms:
        return {"ok": False, "msg": "No price data for this universe."}
    bench = uni.get("bench") if uni.get("bench") in fr.columns else None
    safe = uni.get("safe") if uni.get("safe") in fr.columns else None
    n = len(fr)
    if n < 300:
        return {"ok": False, "msg": "Not enough history (at least 300 trading days needed)."}
    N = max(60, min(int(round(c["yrs"] * 252)), n - 253))
    start = n - N
    px = fr.ffill().to_numpy(float)
    cols = list(fr.columns)
    ci = {s: cols.index(s) for s in cols}
    uni_fr = fr[syms].ffill(limit=5)
    months = fr.index.to_period("M")
    is_me = np.zeros(n, dtype=bool)
    is_me[:-1] = months[1:] != months[:-1]
    w = {}                                   # sembol → ağırlık (1/N)
    val, comm = float(c["cap"]), float(c["comm"]) / 100.0
    eq = np.full(n, np.nan)
    hist_rows, pending, turns = [], None, 0.0
    held_days, safe_days = 0, 0
    for i in range(start, n):
        if i > start:
            r = 0.0
            for s, ww in w.items():
                a0, a1 = px[i - 1, ci[s]], px[i, ci[s]]
                if _ok(a0) and _ok(a1) and a0 > 0:
                    r += ww * (a1 / a0 - 1)
            val *= (1 + r)
            if w:
                held_days += 1
                if safe and set(w) == {safe}:
                    safe_days += 1
        if pending is not None:                       # dünkü ay sonu sinyali → bugünkü kapanışta işlem
            new_w, info = pending
            ch = sum(abs(new_w.get(s, 0.0) - w.get(s, 0.0)) for s in set(new_w) | set(w))
            val -= comm * ch * val
            turns += ch
            w = new_w
            hist_rows.append(dict(info, d=fr.index[i]))
            pending = None
        eq[i] = val
        if is_me[i] and i < n - 1:
            sc = rot_scores(uni_fr, i, c)
            risk_on = _rot_risk_on(fr[bench].ffill(limit=5) if (bench and c["mkt"]) else None, i)
            held = [s for s in w if s in syms]
            pick, rank = rot_pick(sc, held, c, risk_on)
            slots = c["top"]
            new_w = {s: 1.0 / slots for s in pick}
            rest = (slots - len(pick)) / slots
            if rest > 1e-9 and safe:
                new_w[safe] = new_w.get(safe, 0.0) + rest
            pending = (new_w, {"pick": list(pick), "risk_on": risk_on, "safe": rest if safe else 0.0,
                               "cash": 0.0 if safe else rest,
                               "top": [(s, round(sc[s][0] * 100, 1)) for s in rank[:max(5, slots + 2)]]})
    idx = fr.index[start:]
    eq_s = pd.Series(eq[start:], index=idx).ffill()
    bh = None
    if bench:
        bcol = fr[bench].ffill().to_numpy(float)[start:]
        if _ok(bcol[0]) and bcol[0] > 0:
            bh = pd.Series(c["cap"] * bcol / bcol[0], index=idx)
    dd = eq_s / eq_s.cummax() - 1
    rets = eq_s.pct_change().dropna()
    mon = _month_last(eq_s).pct_change().dropna() if len(eq_s) > 40 else pd.Series(dtype=float)
    yrs = max(len(eq_s) / 252.0, 1e-9)
    fin = float(eq_s.iloc[-1])
    k = {"ret": (fin / c["cap"] - 1) * 100, "cagr": ((fin / c["cap"]) ** (1 / yrs) - 1) * 100 if fin > 0 else -100,
         "mdd": float(dd.min()) * 100 if len(dd) else 0.0,
         "sharpe": float(rets.mean() / rets.std() * np.sqrt(252)) if len(rets) > 2 and rets.std() > 0 else 0.0,
         "vol": float(rets.std() * np.sqrt(252) * 100) if len(rets) > 2 else 0.0,
         "mwin": float((mon > 0).mean() * 100) if len(mon) else 0.0, "months": int(len(mon)),
         "best_m": float(mon.max() * 100) if len(mon) else 0.0, "worst_m": float(mon.min() * 100) if len(mon) else 0.0,
         "turn": turns / max(1, len(hist_rows)) * 100, "rebal": len(hist_rows),
         "safe_pct": safe_days / max(1, N) * 100}
    if bh is not None:
        bfin = float(bh.iloc[-1])
        bdd = bh / bh.cummax() - 1
        k.update({"b_ret": (bfin / c["cap"] - 1) * 100,
                  "b_cagr": ((bfin / c["cap"]) ** (1 / yrs) - 1) * 100 if bfin > 0 else -100,
                  "b_mdd": float(bdd.min()) * 100})
    return {"ok": True, "eq": eq_s, "bh": bh, "dd": dd * 100, "kpi": k, "hist": hist_rows, "cfg": c, "uni": uni,
            "range": (idx[0], idx[-1])}


def rot_rank(fr, uni, cfg=None, held=None):
    """Bugünkü sıralama tablosu + hedef sepet (son tamamlanmış ay sonuna göre DEĞİL — bugünkü kapanışa göre;
    bot ay başında aynı hesabı yapar)."""
    c = rot_cfg(cfg)
    syms = [s for s in uni["syms"] if s in fr.columns]
    if not syms:
        return None
    i = len(fr) - 1
    ff = fr.ffill(limit=5)
    sc = rot_scores(ff[syms], i, c)
    bench = uni.get("bench") if uni.get("bench") in fr.columns else None
    risk_on = _rot_risk_on(ff[bench] if (bench and c["mkt"]) else None, i)
    held = [s for s in (held or []) if s in syms]
    pick, rank = rot_pick(sc, held, c, risk_on)
    rows = []
    for r_, s in enumerate(rank, 1):
        score, rets, vol = sc[s]
        col = ff[s].to_numpy(float)
        sma_ = np.nanmean(col[-200:]) if np.sum(~np.isnan(col[-200:])) >= 150 else NAN
        act = ("Hold" if s in held else "Buy") if s in pick else ("Sell" if s in held else "—")
        rows.append({"rank": r_, "sym": s, "score": score * 100 if not c["vol_adj"] else score, "r1": rets.get("w1"),
                     "r3": rets.get("w3"), "r6": rets.get("w6"), "r12": rets.get("w12"), "vol": vol,
                     "above200": bool(_ok(sma_) and _ok(col[-1]) and col[-1] >= sma_), "pos": score > 0,
                     "pick": s in pick, "act": act, "px": float(col[-1]) if _ok(col[-1]) else NAN})
    for s in held:
        if s not in sc:
            rows.append({"rank": None, "sym": s, "score": NAN, "r1": NAN, "r3": NAN, "r6": NAN, "r12": NAN,
                         "vol": NAN, "above200": False, "pos": False, "pick": False, "act": "Sell", "px": NAN})
    slots = c["top"]
    safe = uni.get("safe")
    return {"rows": rows, "pick": pick, "risk_on": risk_on, "free": slots - len(pick), "safe": safe,
            "date": str(fr.index[i].date()), "bench": bench, "cfg": c}


# ======================================================================
# v5.10 — Karışık adil değer için ÇEKİRDEK yöntemler (her şirket tipinde çalışır)
#   DCF (serbest nakit akışı + WACC/CAPM) · İleri F/K çarpanı · FD/FAVÖK çarpanı · PEG (büyümeye göre F/K).
#   Girdi zinciri çok kademeli: SEC dosyaları (son 12 ay) → Yahoo tabloları (son mali yıl) → Yahoo temel
#   alanları (TTM EPS, ileri EPS) → analist tahmini → son çare: kazanç eğiliminden tahmin (açıkça işaretlenir).
#   Böylece tek bir kaynak (ör. rakip verisi, analist alanı, SEC) geçici olarak boş dönse de değer hesaplanır.
# ======================================================================
CORE_W = {"c_dcf": 0.35, "c_fpe": 0.30, "c_eveb": 0.20, "c_peg": 0.15, "c_evs": 0.25, "nav": 0.20}
CORE_DEF = {"pe": 18.0, "ev_ebitda": 14.0, "peg": 1.5}       # rakip / geçmiş yoksa piyasa ortalamaları
# çekirdek yöntem ↔ tipe özel yöntemlerde aynı fikir (çift saymamak için)
CORE_DUP = {"c_dcf": ("dcf", "owner"), "c_eveb": ("eveb",), "c_fpe": ("pe_hist", "norm"), "c_peg": (),
            "c_evs": ("evs",), "nav": ("pb",)}


def _first_ok(*pairs):
    """[(değer, kaynak), …] → ilk geçerli (değer, kaynak); yoksa (NAN, '')."""
    for v, src in pairs:
        if _ok(v):
            return float(v), src
    return NAN, ""


def _clamp(x, lo, hi):
    return float(min(hi, max(lo, x)))


def _bitem(basis, k):
    it = ((basis or {}).get("items") or {}).get(k) or {}
    return it.get("val", NAN) if isinstance(it, dict) else NAN


def core_inputs(f, r, an, d, basis=None, band=None, px=None):
    """Çekirdek yöntemlerin girdileri; her biri kaynağıyla. est=True → analist tahmini yok, eğilimden tahmin."""
    f = f or None
    r, an, d = r or {}, an or {}, d or {}
    real_d = d.get("src") != "mock"                      # örnek veriler değerlemeye girmez
    price = d.get("last", NAN)
    sh, sh_src = _first_ok((_shares(f, d) if f else NAN, "statements"),
                           (_bitem(basis, "dil_shares"), "SEC filings"),
                           (_bitem(basis, "shares_out"), "SEC cover page"),
                           (d.get("shares_out") if real_d else NAN, "Yahoo"))
    debt, cash = _bitem(basis, "debt"), _bitem(basis, "cash")
    nd, nd_src = _first_ok((_last_ok(f["net_debt"]) if f else NAN, "statements"),
                           ((debt if _ok(debt) else 0.0) - cash if _ok(cash) else NAN, "SEC filings"))
    if not _ok(nd):
        nd, nd_src = 0.0, "assumed 0"
    ocf, cx = _bitem(basis, "ocf_ttm"), _bitem(basis, "capex_ttm")
    fcf, fcf_src = _first_ok((ocf - abs(cx) if (_ok(ocf) and _ok(cx)) else NAN, "last 12 months, SEC filings"),
                             (_last_ok(f["fcf"]) if f else NAN, "last fiscal year"))
    ni, dsh = _bitem(basis, "ni_ttm"), _bitem(basis, "dil_shares")
    eps_ttm, eps_src = _first_ok((d.get("eps") if real_d else NAN, "Yahoo, TTM"),
                                 (an.get("trailing_eps"), "Yahoo, TTM"),
                                 (ni / dsh if (_ok(ni) and _ok(dsh) and dsh > 0) else NAN, "SEC filings, TTM"),
                                 (_last_ok(f["eps"]) if f else NAN, "last fiscal year"))
    # ileri 12 ay EPS: analist → cari + gelecek mali yıl karışımı → ileri F/K'dan → eğilim tahmini
    fys = [e for e in (an.get("fy") or []) if _ok(e.get("avg"))]
    ntm = NAN
    if len(fys) >= 2:
        left = an.get("fy0_left", 0.5)
        left = _clamp(left if _ok(left) else 0.5, 0.0, 1.0)
        ntm = fys[0]["avg"] * left + fys[1]["avg"] * (1 - left)
    elif fys:
        ntm = fys[0]["avg"]
    fpe_d = d.get("fwd_pe") if real_d else NAN
    fwd, fwd_src = _first_ok((an.get("fwd_eps"), "Yahoo analysts"),
                             (ntm, "analyst consensus, next 12 months"),
                             (price / fpe_d if (_ok(fpe_d) and fpe_d > 0 and _ok(price)) else NAN, "Yahoo forward P/E"))
    # büyüme (ciro ve EPS) — analist → raporlanan
    g_rev, grev_src = _first_ok((an.get("rev_growth_0y"), "analysts"),
                                (_last_ok(r.get("rev_yoy") or []), "last fiscal year"),
                                (r.get("rev_cagr"), "multi-year average"))
    est = False
    if not _ok(fwd) and _ok(eps_ttm) and eps_ttm > 0:
        g_t, _ = _first_ok((r.get("eps_cagr"), ""), (g_rev, ""))
        g_t = _clamp(g_t if _ok(g_t) else 6.0, -20.0, 40.0)
        fwd, fwd_src, est = eps_ttm * (1 + g_t / 100.0), "trend estimate (no analyst forecast)", True
    g_eps, geps_src = NAN, ""
    if _ok(fwd) and _ok(eps_ttm) and eps_ttm > 0 and not est:
        g_eps, geps_src = (fwd / eps_ttm - 1) * 100, "forward vs trailing EPS"
    if not _ok(g_eps):
        g_eps, geps_src = _first_ok((an.get("growth_1y"), "analysts (next year)"),
                                    (an.get("growth_0y"), "analysts (this year)"),
                                    (an.get("growth_5y"), "analysts (5 years)"),
                                    (r.get("eps_cagr"), "multi-year EPS average"), (g_rev, "revenue growth"))
    parts = [x for x in (an.get("growth_5y"), g_rev, g_eps) if _ok(x)]
    g_dcf = _clamp(float(np.mean(parts)), -5.0, 25.0) if parts else 6.0
    eb, eb_src = _first_ok((_last_ok(f["ebitda"]) if f else NAN, "last fiscal year"),
                           (_bitem(basis, "op_ttm") + _bitem(basis, "da_ttm")
                            if (_ok(_bitem(basis, "op_ttm")) and _ok(_bitem(basis, "da_ttm"))) else NAN,
                            "last 12 months, SEC filings"))
    # v5.49: Umsatz der nächsten 12 Monate (Analysten, wie die Forward-EPS gemischt) → sonst TTM → letztes GJ;
    #   Buchwert je Aktie (SEC-Bilanz → Abschluss) — Anker für Verlust-/Aufbauphasen (z. B. IREN)
    rfy = [e for e in (an.get("rev_fy") or []) if _ok(e.get("avg")) and e["avg"] > 0]
    r_ntm = NAN
    if len(rfy) >= 2:
        left = an.get("fy0_left", 0.5)
        left = _clamp(left if _ok(left) else 0.5, 0.0, 1.0)
        r_ntm = rfy[0]["avg"] * left + rfy[1]["avg"] * (1 - left)
    elif rfy:
        r_ntm = rfy[0]["avg"]
    rev, rev_src = _first_ok((r_ntm, "analyst consensus, next 12 months"),
                             (_bitem(basis, "rev_ttm"), "last 12 months, SEC filings"),
                             (_last_ok(f["revenue"]) if f else NAN, "last fiscal year"))
    eq, eq_src = _first_ok((_bitem(basis, "equity"), "SEC balance sheet"),
                           (_last_ok(f["equity"]) if f else NAN, "last fiscal year"))
    own_eveb = NAN
    if f is not None and px is not None:
        try:
            h = [x for x in hist_ev_ebitda(f, px) if _ok(x) and 2 < x < 150]
            own_eveb = _med(h) if len(h) >= 2 else NAN
        except Exception:
            own_eveb = NAN
    return {"price": price, "shares": sh, "shares_src": sh_src, "net_debt": nd, "net_debt_src": nd_src,
            "fcf": fcf, "fcf_src": fcf_src, "eps_ttm": eps_ttm, "eps_src": eps_src, "eps_fwd": fwd,
            "fwd_src": fwd_src, "fwd_est": est, "g_eps": g_eps, "g_eps_src": geps_src, "g_rev": g_rev,
            "g_rev_src": grev_src, "g_dcf": g_dcf, "ebitda": eb, "ebitda_src": eb_src,
            "own_pe": (band or {}).get("median", NAN) if band else NAN, "own_eveb": own_eveb,
            "rev": rev, "rev_src": rev_src, "equity": eq, "equity_src": eq_src}


def _mult(peer, own, lo_ok, hi_ok, default):
    """Adil çarpan: rakip medyanı ile kendi geçmiş medyanının ortalaması; ikisi de yoksa piyasa ortalaması."""
    cands = [float(x) for x in (peer, own) if _ok(x) and lo_ok < x < hi_ok]
    if not cands:
        return default, default * 0.85, default * 1.15, "market average %sx" % fmt_num(default, 1)
    m = float(np.mean(cands))
    lo, hi = min(cands + [m * 0.85]), max(cands + [m * 1.15])
    bits = []
    if _ok(peer) and lo_ok < peer < hi_ok:
        bits.append("peer median %sx" % fmt_num(peer, 1))
    if _ok(own) and lo_ok < own < hi_ok:
        bits.append("own history %sx" % fmt_num(own, 1))
    return m, lo, hi, " and ".join(bits)


def core_models(f, r, an, d, basis, band, px, pm, wacc, price):
    """Dört çekirdek yöntem → {'methods': [...], 'inputs': {...}}. Eksik girdide yöntem atlanır."""
    inp = core_inputs(f, r, an, d, basis, band, px)
    pm = pm or {}
    ms = []
    sh, nd = inp["shares"], inp["net_debt"]
    w = _clamp(wacc if _ok(wacc) else 9.0, 6.0, 15.0)
    # 1) DCF — serbest nakit akışı, CAPM'den gelen WACC ile iskonto
    fcf, g = inp["fcf"], inp["g_dcf"]
    if _ok(fcf) and fcf > 0 and _ok(sh) and sh > 0:
        g_lo, g_hi = (g * 0.7, g * 1.3) if g > 0 else (g - 2.0, g + 2.0)
        v = [(dcf(fcf, sh, gx, 10, wx, G_TERM, nd) or {}).get("value", NAN)
             for gx, wx in ((g_lo, w + 1), (g, w), (g_hi, w - 1))]
        ms.append(_method("c_dcf", "DCF · free cash flow", v[0], v[1], v[2],
                          "FCF %s (%s) growing %s%%, fading to %s%% · WACC %s%% (CAPM)" % (
                              _bn(fcf), inp["fcf_src"], fmt_num(g, 1), fmt_num(G_TERM, 1), fmt_num(w, 1)),
                          CORE_W["c_dcf"]))
    # 2) İleri F/K çarpanı
    fe = inp["eps_fwd"]
    if _ok(fe) and fe > 0:
        m, lo, hi, why = _mult(pm.get("fwd_pe"), inp["own_pe"], 4, 90, CORE_DEF["pe"])
        ms.append(_method("c_fpe", "Forward P/E multiple", fe * lo, fe * m, fe * hi,
                          "Forward EPS %s (%s) × %sx (%s)" % (fmt_num(fe, 2), inp["fwd_src"], fmt_num(m, 1), why),
                          CORE_W["c_fpe"]))
    # 3) FD/FAVÖK çarpanı
    eb = inp["ebitda"]
    if _ok(eb) and eb > 0 and _ok(sh) and sh > 0:
        m, lo, hi, why = _mult(pm.get("ev_ebitda"), inp["own_eveb"], 2, 80, CORE_DEF["ev_ebitda"])
        to_px = lambda x: (x * eb - nd) / sh    # noqa: E731
        ms.append(_method("c_eveb", "EV/EBITDA multiple", to_px(lo), to_px(m), to_px(hi),
                          "EBITDA %s (%s) × %sx (%s), minus net debt %s" % (_bn(eb), inp["ebitda_src"],
                                                                           fmt_num(m, 1), why, _bn(nd)),
                          CORE_W["c_eveb"]))
    # 4) PEG — büyümeye göre adil F/K
    ge = inp["g_eps"]
    if _ok(fe) and fe > 0 and _ok(ge) and ge > 0:
        gg = _clamp(ge, 5.0, 30.0)
        pp = pm.get("peg")
        peg = _clamp(pp, 1.0, 2.5) if (_ok(pp) and pp > 0) else CORE_DEF["peg"]
        pe_at = lambda k: _clamp(k * gg, 8.0, 50.0)     # noqa: E731
        ms.append(_method("c_peg", "PEG · growth-adjusted P/E", fe * pe_at(peg * 0.8), fe * pe_at(peg),
                          fe * pe_at(peg * 1.2),
                          "Fair P/E = PEG %s × EPS growth %s%% (%s) = %sx" % (
                              fmt_num(peg, 2), fmt_num(gg, 1), inp["g_eps_src"] or "estimate", fmt_num(pe_at(peg), 1)),
                          CORE_W["c_peg"]))
    # 5) v5.49 (Besitzer: Fair Value nicht unlogisch niedrig, z. B. IREN): Verlust- / Aufbauphase — ohne positiven
    #    Gewinn und ohne positiven freien Cashflow greifen DCF, Forward-P/E und PEG nicht. Dann tragen Umsatz und
    #    Substanz die Bewertung: EV/Sales der Peers (auf Forward-Basis umgerechnet) × Umsatz der nächsten 12 Monate
    #    und der Buchwert je Aktie als Substanz-Anker. Beides nur, wenn die Gewinn-Methoden fehlen.
    keys = {x["key"] for x in ms if x}
    inp["loss_phase"] = not ({"c_fpe", "c_dcf"} & keys)
    if inp["loss_phase"]:
        rv, evs = inp["rev"], pm.get("ev_sales")
        r_ttm = _first_ok((_bitem(basis, "rev_ttm"), ""), (_last_ok(f["revenue"]) if f else NAN, ""))[0]
        capped = _ok(rv) and _ok(r_ttm) and r_ttm > 0 and rv > 2 * r_ttm and "next 12" in inp["rev_src"]
        if capped:          # Ausführungsrisiko: mehr als eine Verdopplung wird noch nicht angerechnet
            rv = 2 * r_ttm
        if _ok(rv) and rv > 0 and _ok(sh) and sh > 0 and _ok(evs) and 0.3 < evs < 40:
            pg = pm.get("rev_growth")
            pg = _clamp(pg if _ok(pg) else 0.0, 0.0, 100.0)
            fm = evs / (1 + pg / 100.0) if "next 12" in inp["rev_src"] else evs
            to_px = lambda x: (x * rv - nd) / sh    # noqa: E731
            ms.append(_method("c_evs", "EV/Sales · revenue multiple", to_px(fm * 0.75), to_px(fm), to_px(fm * 1.25),
                              "Revenue %s (%s) × %sx (peer median EV/Sales %sx%s), minus net debt %s" % (
                                  _bn(rv), inp["rev_src"], fmt_num(fm, 2), fmt_num(evs, 2),
                                  (", on a forward basis at %s%% peer growth" % fmt_num(pg, 0))
                                  if "next 12" in inp["rev_src"] else "", _bn(nd))
                              + ("; forecast revenue credited at most 2× the last 12 months (execution risk)"
                                 if capped else ""), CORE_W["c_evs"]))
        eq = inp["equity"]
        if _ok(eq) and eq > 0 and _ok(sh) and sh > 0:
            bv = eq / sh
            ms.append(_method("nav", "Book value (asset backing)", bv * 0.8, bv, bv * 1.2,
                              "Equity %s (%s) ÷ %s shares = %s per share — losses make earnings and cash-flow "
                              "models meaningless, so the balance sheet anchors the value" % (
                                  _bn(eq), inp["equity_src"], _bn(sh).replace("$", ""), fmt_num(bv, 2)),
                              CORE_W["nav"]))
    return {"methods": [x for x in ms if x], "inputs": inp}


def _in_band(m, price, band=6.0):
    return not (_ok(price) and price > 0) or price / band <= m["base"] <= price * band


def merge_methods(vt, type_ms, core_ms, price=None, band=6.0):
    """Tipe özel yöntemler + çekirdek yöntemler (mükerrer fikir eklenmez).
    growth: çekirdek her zaman eklenir (eskiden tek yöntem vardı: rakiplere göre EV/Satış)
    capital: aynı fikri taşımayan çekirdek yöntemler eklenir (ör. ileri F/K, PEG)
    defensive / cyclical: tipe özel yöntemlerden en az ikisi geçerliyse dokunulmaz; değilse çekirdek yedek."""
    tm = [m for m in (type_ms or []) if m]
    ok_t = [m for m in tm if _in_band(m, price, band)]
    have = {m["key"] for m in ok_t}
    cm = [c for c in (core_ms or []) if c]
    if vt == "growth":
        add = [c for c in cm if not (c["key"] in ("c_evs", "nav") and set(CORE_DUP.get(c["key"], ())) & have)]
    elif vt == "capital":
        add = [c for c in cm if not (set(CORE_DUP.get(c["key"], ())) & have)]
    else:
        if len(ok_t) >= 2:
            add = []
        else:
            add = [c for c in cm if not (set(CORE_DUP.get(c["key"], ())) & have)
                   and not (vt == "cyclical" and c["key"] == "c_peg")]
    return tm + add


def value_label(upside, fair_band=5.0):
    """Yukarı / aşağı potansiyel → ('Undervalued' | 'Overvalued' | 'Fairly valued', yön)."""
    if not _ok(upside):
        return "", 0
    if upside >= fair_band:
        return "Undervalued", 1
    if upside <= -fair_band:
        return "Overvalued", -1
    return "Fairly valued", 0


# ======================================================================
# v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) und Short Interest
# ======================================================================
RECESSIONS = (("2007-12-01", "2009-06-30"), ("2020-02-01", "2020-04-30"))      # NBER-Rezessionen
SEMIS_SRC = ("Source: Ritholtz Wealth Management, data via Bloomberg Finance L.P., original idea from Yardeni Research")
SEMIS_TICKER = "^SOX"                       # PHLX Semiconductor — Yahoo hat keinen S&P-500-Halbleiter-Index
SEMIS_REF_START = "2005-01"                 # Monatswerte (Monatsmitte); letzter Wert = Stand des Charts
SEMIS_REF_END = "2026-11-12"
SEMIS_REF_CLIP = ("2009-12", "2010-07")     # Forward EPS über +200 % (außerhalb der Skala)
SEMIS_REF_PEAK = 953.0                      # „2010: up to +953 %“
# Werte aus dem Ritholtz-Chart (S&P 500 Semiconductors, YoY %, Jan 2005 – 12.11.2026) gelesen — je Monat ≈ ±3–5
# Prozentpunkte. Forward-EPS-Historie (Konsens) gibt es in keiner freien Quelle; deshalb diese Referenzreihe.
SEMIS_REF_EPS = (
    10, -2.3, -5.3, -7.7, -8.3, -9.6, 2.3, 8.3, 20.8, 35.3, 37.4, 33.3, 29.8, 28.5, 26.7, 22.8, 23.2, 24.6, 2.7,
    0.5, -1.2, -4.1, -7.5, -8.4, -7.5, -7.7, -7.4, -8.7, -7.8, -8.6, -1.5, 1.2, 3.3, 7.8, 6.9, 7.8, 8.9, 8.4, 8.3,
    8.3, 6.8, 8.4, 1.7, -0.5, -6.5, -24.3, -49.9, -71.2, -83.4, -85.9, -83.5, -76.2, -69, -63.6, -48.2, -39.6,
    -33.2, 8.7, 61.1, None, None, None, None, None, None, None, None, 165.2, 124.8, 80.2, 61.7, 43.9, 37.4, 31.1,
    28, 20.7, 17.8, 15.5, 11.2, 9.2, 9.9, 9.8, 3.5, 1.8, -0.5, -1.5, -2.3, -4.2, -6.6, -9, -12.7, -12.2, -14.2,
    -19.4, -18.4, -15.5, -15.4, -15.5, -15.1, -15.7, -15.4, -14.3, -6.9, -3.9, 2.4, 14.5, 17, 19.3, 22.3, 22.5, 22,
    24.1, 25, 29.8, 30.5, 29.5, 29.7, 27.7, 30.8, 33.3, 29.8, 28, 21.3, 19.1, 16.9, 7.5, 4.2, 2, -1.5, -0.5, -0.9,
    -3.6, -1.8, 3.2, 3.5, 1.8, 2.7, 6.5, 10.9, 14.3, 19, 23.7, 25.8, 30, 30.8, 27.4, 35, 39.9, 40.4, 40.4, 41.9,
    41, 39.2, 39.8, 39.6, 39.5, 43.4, 43.4, 42.4, 42.8, 45.1, 44.9, 40.9, 37.7, 33.3, 29.4, 21.1, 10.9, 2.7, -2.9,
    -5.3, -6.5, -10.9, -15.1, -14.6, -13.9, -13.3, -12.1, -8.6, -1.5, 2, 6.3, 3.8, 1.4, 2.3, 8.4, 11.2, 13.7, 15,
    16.3, 18.5, 20.2, 22, 27.1, 32.3, 39, 42.4, 42.5, 41.2, 39.9, 38.1, 35.3, 34.4, 34.1, 32, 31.4, 30.2, 27.3,
    23.8, 21.3, 8.9, 1.5, -0.5, -9, -14.2, -19.3, -25, -28, -28.5, -29.8, -25.5, -22.5, -11.5, 2.9, 14.1, 25.2,
    39.5, 52.9, 61.8, 73, 77.2, 84.1, 83.2, 80.8, 76.4, 69, 62.4, 62.1, 59.5, 54.4, 53.2, 47.3, 44.6, 40.7, 34.8,
    33.5, 33.9, 37.4, 41.6, 46.7, 51.6, 64.5, 69.5, 79.9, 98.7, 119.7, 136.6, 149.2, 156.6, 161, 161, 161, 160)
SEMIS_REF_PRICE = (
    -20.7, -17.8, -15.4, -13, -8, 6.8, 21.6, 21.4, 27.6, 13.3, 14.8, 16.9, 16.9, 8.7, 8.9, 10.9, -1.5, -14, -15.4,
    -12.4, -5.1, 1.5, 0.6, -0.9, -2.4, -2.4, -1.5, 0.6, 12.4, 24.3, 27.1, 19, 16.6, 14.8, 12.1, -2.1, -6.6, -6.6,
    -5.3, -4.8, -6, -16.6, -18.4, -19.3, -46.1, -37.7, -44, -43.7, -40.7, -40.1, -36.6, -35.3, -34.4, -34.1, -16,
    -12.4, -12.4, 17.6, 47.6, 54.3, 56.1, 57.9, 49.6, 42.5, 29.5, 24.6, 22, 1.8, 1.5, 13.6, 14.6, 13.6, 16.4, 19.1,
    11.2, 11.3, 13.9, 22.2, 13.9, 13.9, 4.5, 4.4, 4.6, 4.8, 5.1, 5.1, 7.5, 2.1, -0.3, 0, 3.3, 15.4, 10.3, -6.9,
    -6.8, -5.1, -8.4, -9, -7.5, -8.4, 10.6, 10.6, 9.9, 8.7, 20.1, 30.5, 31.7, 29.5, 28.5, 28.6, 28, 29.2, 28, 37.1,
    38.3, 40.1, 37.1, 34.1, 37.1, 36.2, 35.3, 34.1, 25.8, 25.5, 22.6, 8.6, -5.4, -4.2, 4.2, 4.8, 3.9, -11, -11.2,
    -7.7, -2.4, -3, 7.6, 18.2, 28.8, 34.7, 34.2, 32, 38.3, 44.6, 45.5, 45.5, 45.5, 45.5, 46.7, 45.8, 29.4, 29.5,
    29.4, 44.9, 44.9, 44, 35.9, 36.2, 34.1, 35.1, 35.9, 34.4, 29.2, 29.8, 28, -5.4, -6.3, -9.5, -8.4, -8, 7.5, 7.4,
    0.3, 0.6, 2.7, 3.6, 5.7, 30.6, 32.6, 48.7, 46.4, 26.5, 11.5, 11.5, 39.8, 38.3, 38.9, 47.9, 46.4, 42.8, 46.4,
    46.6, 49.1, 53.1, 80.2, 72.4, 54.1, 53.4, 49.9, 47.6, 47.6, 51.9, 53.1, 50.4, 19.6, 20.2, 15.1, 3.6, 2, -11.8,
    -11.2, -11.8, -26.8, -30.5, -30.8, -29.8, -11.2, -7.8, -4.5, 2.1, 59.4, 59.1, 52.3, 61.2, 74.8, 75.1, 71.2,
    93.8, 93.5, 111.6, 108.5, 102.8, 108.2, 109.7, 92.3, 90.6, 102.8, 111, 93.2, 86.2, 76, 11.3, 9.3, 13.3, 15.2,
    16.6, 47.3, 50.4, 50.4, 51, 41.9, 45.8, 52.8, 60.3, 70.6, 104, 99.5, 87.9, 55.2, 53.4, 48.5, 13.3, 12.2)


def semis_ref():
    """Referenzreihe aus dem Chart: DataFrame (Index = Monatsmitte, letzter = 12.11.2026) mit eps, price, clip."""
    n = len(SEMIS_REF_EPS)
    idx = list(pd.date_range(SEMIS_REF_START + "-01", periods=n, freq="MS") + pd.Timedelta(days=14))
    idx[-1] = pd.Timestamp(SEMIS_REF_END)
    mon = [d.strftime("%Y-%m") for d in idx]
    clip = [SEMIS_REF_CLIP[0] <= m <= SEMIS_REF_CLIP[1] for m in mon]
    return pd.DataFrame({"eps": [np.nan if v is None else float(v) for v in SEMIS_REF_EPS],
                         "price": [float(v) for v in SEMIS_REF_PRICE], "clip": clip}, index=pd.DatetimeIndex(idx))


def yoy_weekly(close, start="2005-01-01"):
    """Veränderung zum Vorjahr in % — ein Wert je Woche (letzter Handelstag der Woche) ab `start`."""
    try:
        s = pd.Series(close).dropna().astype(float)
        idx = pd.DatetimeIndex(s.index)
        if idx.tz is not None:
            idx = idx.tz_localize(None)
        s = pd.Series(s.values, index=idx.normalize()).sort_index()
        s = s[~s.index.duplicated(keep="last")]
    except (TypeError, ValueError):
        return pd.Series(dtype=float)
    if len(s) < 260:
        return pd.Series(dtype=float)
    w = s.groupby(s.index.to_period("W-FRI")).tail(1)
    prev = s.asof(w.index - pd.Timedelta(days=365))
    out = pd.Series((w.values / prev.values - 1.0) * 100.0, index=w.index)
    out = out.replace([np.inf, -np.inf], np.nan).dropna()
    return out[out.index >= pd.Timestamp(start)]


SI_DAYS_MATCH = 90          # Aktienzahl gilt für Short-Interest-Stichtage höchstens ±90 Tage entfernt


def _nearest(series, when, tol_days):
    """Wert der Reihe am nächsten Datum (höchstens tol_days entfernt) — sonst None."""
    if series is None or not len(series):
        return None
    i = series.index.get_indexer([when], method="nearest")[0]
    if i < 0 or abs((series.index[i] - when).days) > tol_days:
        return None
    v = series.iloc[i]
    return float(v) if v == v and v > 0 else None


def si_frame(rows, close=None, counts=None):
    """Short-Interest-Tabelle je Stichtag.
    rows: [{date, shares, adv, dtc}] (FINRA) · close: Tagesschlusskurse · counts: Aktienzahl (Float bzw. Aktien im
    Umlauf) je Datum. Ergebnis: DataFrame (Index = Stichtag) mit shares, adv, dtc, price, dollar, pct."""
    recs = []
    for r in rows or []:
        try:
            d = pd.Timestamp(str(r.get("date"))[:10])
            q = float(r.get("shares"))
        except (TypeError, ValueError):
            continue
        if not (q == q) or q < 0:
            continue
        adv = r.get("adv")
        adv = float(adv) if adv is not None and float(adv) == float(adv) and float(adv) > 0 else None
        dtc = r.get("dtc")
        dtc = float(dtc) if dtc is not None and float(dtc) == float(dtc) and 0 <= float(dtc) < 999 else None
        if dtc is None and adv:
            dtc = q / adv
        recs.append((d, q, adv, dtc, bool(r.get("est"))))
    if not recs:
        return pd.DataFrame(columns=["shares", "adv", "dtc", "price", "dollar", "pct", "est", "pe"])
    df = pd.DataFrame(recs, columns=["date", "shares", "adv", "dtc", "est"]).drop_duplicates("date", keep="last")
    df = df.set_index("date").sort_index()
    px = None
    if close is not None and len(close):
        c = pd.Series(close).dropna().astype(float)
        ci = pd.DatetimeIndex(c.index)
        c.index = (ci.tz_localize(None) if ci.tz is not None else ci).normalize()
        px = c.sort_index()
        px = px[~px.index.duplicated(keep="last")]
    cnt = None
    if counts is not None and len(counts):
        k = pd.Series(counts).dropna().astype(float)
        ki = pd.DatetimeIndex(k.index)
        k.index = (ki.tz_localize(None) if ki.tz is not None else ki).normalize()
        cnt = k.sort_index()
        cnt = cnt[~cnt.index.duplicated(keep="last")]
    prices, dollars, pcts, pes = [], [], [], []
    for d, row in df.iterrows():
        p = None
        if px is not None:
            v = px.asof(d)
            p = float(v) if v == v else None
        prices.append(p)
        dollars.append(row["shares"] * p if p else None)
        n = _nearest(cnt, d, SI_DAYS_MATCH)
        pe = bool(row["est"])
        if not n:                       # v5.16: keine Aktienzahl aus der Zeit → nächste bekannte (≈, markiert)
            n = _nearest(cnt, d, 10 ** 6)
            pe = pe or bool(n)
        pcts.append(100.0 * row["shares"] / n if n else None)
        pes.append(pe)
    df["price"], df["dollar"], df["pct"], df["pe"] = prices, dollars, pcts, pes
    return df


def si_kpis(df):
    """Kennzahlen zum letzten Stichtag: Datum, Short-Aktien, Vorwert, Änderung %, $-Volumen, Days to cover, % Float.
    v5.16: nur echte Stichtage (geschätzte Termine zählen nicht) — ohne echte Termine: leer."""
    if df is None or not len(df):
        return {}
    if "est" in df.columns:
        df = df[~df["est"].astype(bool)]
        if not len(df):
            return {}
    last = df.iloc[-1]
    prev = df.iloc[-2] if len(df) > 1 else None
    chg = None
    if prev is not None and prev["shares"]:
        chg = (last["shares"] / prev["shares"] - 1.0) * 100.0

    def _f(v):
        try:
            v = float(v)
            return v if v == v else None
        except (TypeError, ValueError):
            return None
    return {"date": df.index[-1], "shares": _f(last["shares"]), "prev": _f(prev["shares"]) if prev is not None else None,
            "chg_pct": chg, "dollar": _f(last["dollar"]), "dtc": _f(last["dtc"]), "pct": _f(last["pct"]),
            "adv": _f(last["adv"]), "price": _f(last["price"]), "pct_est": bool(last.get("pe", False))}


# ----------------------------------------------------------------------
# v5.16 — lückenlose Short-Interest-Historie (2021 bis heute)
# ----------------------------------------------------------------------
#   Freie Quellen liefern oft nur die letzten 1–2 Stichtage. Fehlende Termine werden geschätzt und markiert (est):
#   Ankerkurve (SI_BASE in mock_data, ungefähre Short-Quote je Stützmonat) bzw. ohne Anker Volumen × Aktienzahl,
#   jeweils auf den nächsten echten Stichtag skaliert — so schließt die Schätzung nahtlos an die echten Werte an.
SI_FILL_TOL = 6             # ein echter Stichtag deckt Termine bis ±6 Tage ab
SI_VOL_EXP = 0.25           # Einfluss des Volumens (20 Tage ÷ 250 Tage) auf die Ankerkurve


def _ts_naive(x):
    t_ = pd.Timestamp(x)
    return (t_.tz_convert("UTC").tz_localize(None) if t_.tzinfo is not None else t_).normalize()


def _split_factor(splits, d):
    """Produkt aller Splits NACH dem Datum d (damals gemeldete Stückzahl × Faktor = heutige Einheiten)."""
    f = 1.0
    for s, r in splits:
        if s > d:
            f *= r
    return f


def si_split_adjust(rows, counts=None, splits=None):
    """FINRA meldet Stückzahlen wie damals (vor einem Split kleiner) — Yahoo-Kurse und -Volumen sind split-bereinigt.
    Short-Aktien und Volumen der Zeilen werden in heutige Einheiten umgerechnet; die Aktienzahl nur, wenn ihr Verlauf
    den Sprung am Split wirklich zeigt (sonst ist sie schon bereinigt). Döner: (rows, counts)."""
    sp = []
    for k, v in (splits or {}).items():
        try:
            r = float(v)
            if r > 0 and abs(r - 1) > 1e-6:
                sp.append((_ts_naive(k), r))
        except (TypeError, ValueError):
            continue
    if not sp:
        return list(rows or []), dict(counts or {})
    out = []
    for r in rows or []:
        try:
            f = _split_factor(sp, _ts_naive(str(r.get("date"))[:10]))
        except (TypeError, ValueError):
            out.append(r)
            continue
        if f == 1.0:
            out.append(r)
            continue
        r2 = dict(r)
        for k in ("shares", "adv"):
            if r2.get(k) is not None:
                r2[k] = float(r2[k]) * f
        out.append(r2)
    cnt = {}
    for k, v in (counts or {}).items():
        try:
            cnt[_ts_naive(k)] = float(v)
        except (TypeError, ValueError):
            continue
    for s, r in sp:
        bef = [v for d, v in cnt.items() if s - pd.Timedelta(days=200) <= d < s]
        aft = [v for d, v in cnt.items() if s <= d <= s + pd.Timedelta(days=200)]
        if bef and aft and 0.5 * r <= float(np.median(aft)) / float(np.median(bef)) <= 2.0 * r:
            cnt = {d: (v * r if d < s else v) for d, v in cnt.items()}
    return out, {d.strftime("%Y-%m-%d"): v for d, v in cnt.items()}


def _anchor_curve(anchors):
    """[(YYYY-MM, %)] → (x = Tage seit 1970, y = %) für np.interp (Stützmonat = Monatsmitte)."""
    pts = []
    for m, v in anchors or ():
        try:
            pts.append(((pd.Timestamp(str(m) + "-15") - pd.Timestamp("1970-01-01")).days, float(v)))
        except (TypeError, ValueError):
            continue
    pts.sort()
    return np.array([p[0] for p in pts], dtype=float), np.array([p[1] for p in pts], dtype=float)


def si_fill(rows, schedule, hist=None, counts=None, cnt_now=None, anchors=None):
    """Fehlende Stichtage (schedule = alle FINRA-Termine bis zum letzten echten) schätzen.
    rows: echte Zeilen [{date, shares, adv, dtc}] · hist: Tageskurse mit Volume (split-bereinigt) · counts: Aktienzahl
    je Datum · anchors: [(YYYY-MM, % Short-Quote)] oder None. Döner: alle Zeilen sortiert, geschätzte mit est=True."""
    real = {}
    for r in rows or []:
        try:
            d = _ts_naive(str(r.get("date"))[:10])
            q = float(r.get("shares"))
        except (TypeError, ValueError):
            continue
        if q == q and q >= 0:
            real[d] = dict(r, date=d.strftime("%Y-%m-%d"), est=False)
    sched = sorted({_ts_naive(x) for x in schedule or []})
    rd = sorted(real)
    tol = pd.Timedelta(days=SI_FILL_TOL)
    miss = [d for d in sched if not any(abs(d - x) <= tol for x in rd)]
    if not miss:
        return [real[k] for k in rd]
    adv20 = adv250 = None
    if hist is not None and len(hist) and "Volume" in hist:
        v = pd.Series(hist["Volume"]).astype(float)
        vi = pd.DatetimeIndex(v.index)
        v.index = (vi.tz_localize(None) if vi.tz is not None else vi).normalize()
        v = v[~v.index.duplicated(keep="last")].sort_index().replace(0.0, np.nan)
        if v.notna().sum() > 30:
            adv20, adv250 = v.rolling(20, min_periods=8).mean(), v.rolling(250, min_periods=60).mean()
    cnt = None
    cd = {}
    for k, val in (counts or {}).items():
        try:
            if val and float(val) > 0:
                cd[_ts_naive(k)] = float(val)
        except (TypeError, ValueError):
            continue
    if cnt_now:
        try:
            cd.setdefault(_ts_naive(pd.Timestamp.now()), float(cnt_now))
        except (TypeError, ValueError):
            pass
    if cd:
        cnt = pd.Series(cd).sort_index()
    ax, ay = _anchor_curve(anchors)
    use_anchor = len(ax) > 0

    def _at(s, d):
        if s is None:
            return None
        x = s.asof(d)
        return float(x) if x == x and x > 0 else None

    def raw(d):
        a20, n = _at(adv20, d), _nearest(cnt, d, 10 ** 6)
        if use_anchor:
            if not n:
                return None
            p = float(np.interp((d - pd.Timestamp("1970-01-01")).days, ax, ay))
            a250 = _at(adv250, d)
            vm = min(1.25, max(0.8, (a20 / a250) ** SI_VOL_EXP)) if (a20 and a250) else 1.0
            return p / 100.0 * n * vm
        if a20 and n:
            return float(np.sqrt(a20 * n))
        return None
    ks = []                                     # (datum, log k) an echten Terminen
    for d in rd:
        e = raw(d)
        if e and real[d]["shares"]:
            ks.append((d, float(np.log(float(real[d]["shares"]) / e))))
    if not ks and not use_anchor:
        return [real[k] for k in rd]
    out = dict(real)
    kx = np.array([(d - pd.Timestamp("1970-01-01")).days for d, _ in ks], dtype=float)
    ky = np.array([k for _, k in ks], dtype=float)
    for d in miss:
        e = raw(d)
        if not e:
            continue
        lk = float(np.interp((d - pd.Timestamp("1970-01-01")).days, kx, ky)) if len(kx) else 0.0
        q = e * float(np.exp(lk))
        a20 = _at(adv20, d)
        out[d] = {"date": d.strftime("%Y-%m-%d"), "shares": round(q), "adv": round(a20) if a20 else None,
                  "dtc": round(q / a20, 2) if a20 else None, "est": True}
    return [out[k] for k in sorted(out)]


# ======================================================================
# v5.58 — Backtest-Lehren 2026/27 für Short Term (Auswertung von 11 Studien, Dez. 2026)
# ======================================================================
#   Gilt NUR für den Scanner und seine Anzeige. Bots (backend), ai_evaluate, swing_plan und confirm_15m bleiben
#   unverändert — die Regeln werden nachträglich auf eine Kopie des Plans angewandt.
#   Quellen: Zarattini/Mele/Aziz 2025 (VIX-Struktur + eVRP), Panchal 2026 (525 CMT-Regeln auf SPY), Pineda 2026
#   (QQQ-ORB-Retest), Kamat 2026 (Uhrzeit, Filterstapel, Fragilität), Chan/Lopes 2026 (Same-Bar-Fehler), Poluri 2026
#   (Donchian + ATR), Wang u. a. 2026 (VP-MACD), Mariani 2025 (KAMA: Data Snooping), Bloch 2025 (RMA: Fakeouts).
# ======================================================================
BT26 = {
    "evrp_n": 10,            # erwartete Vola = Std. der letzten 10 SPY-Tagesrenditen × √252 (Zarattini 2025)
    "size_calm": 1.0,        # VIX < VIX3M und eVRP > 0 → volle Größe
    "size_caution": 0.5,     # VIX < VIX3M, eVRP ≤ 0 → halbe Größe
    "size_stress": 0.0,      # VIX ≥ VIX3M (Backwardation) → keine neuen Longs
    "vix_cap": 30.0,         # über VIX 30 höchstens halbe Größe (Bloch 2025)
    "vix_cap_size": 0.5,
    "short_size": 0.5,       # Shorts halbe Größe (Panchal 2026: Long-Short-Varianten klar schwächer)
    "risk_pct": 1.0,         # Grundrisiko je Trade bis zum Stop (wie die Bot-Regel v5.14)
    "buffer_atr": 0.25,      # Fakeout-Puffer: Kurs ≥ Level + 0,25 ATR (Panchal 2026: ATR-Puffer senkt den Drawdown)
    "chase_atr": 1.5,        # > 1,5 ATR über dem Level → nicht hinterherlaufen, Retest abwarten (Pineda 2026)
    "close_pos": 0.5,        # Ausbruchskerze schließt in der oberen Hälfte (Wang 2026 / Pineda 2026)
    "min_stop_atr": 1.0,     # Stop mindestens 1 ATR entfernt (Stop-Runs, Bloch 2025)
    "drive_min": 60,         # Eröffnungsphase: die ersten 60 Minuten (Pineda 2026: 82 % der Ausbrüche in 30 Min.)
    "late_min": 120,         # Kreuzung später als 120 Minuten nach der Eröffnung = spät (kleinere Folgebewegung)
    "close_win": 30,         # die letzten 30 Minuten zählen als Schlussfenster (Tageskerze praktisch fertig)
    "retest_tol": 0.0005,    # Retest = Berührung des Levels ± 0,05 % (Pineda 2026)
    "retest_fast": 1,        # Retest innerhalb von 1 × 15-Min.-Bar = schnell (69 % Fortsetzung)
    "retest_slow": 4,        # ab 4 Bars (≥ 60 Min.) = langsam (26 % Fortsetzung)
    "time_stop": 10,         # Handelstage ohne TP1 → Ausstieg zum Schluss (Panchal 2026: endliche Haltedauer)
}
BT26_SIZE_LABEL = {"calm": "Calm", "caution": "Caution", "stress": "Stress", "na": "No data"}


def _closes(df):
    try:
        s = pd.to_numeric(df["Close"], errors="coerce").dropna()
        return s if len(s) else None
    except Exception:
        return None


def vol_regime(spy=None, vix=None, vix3m=None, R=None):
    """Volatilitätsregime aus VIX-Terminstruktur und erwartetem Volatilitäts-Risikoaufschlag (eVRP).
    Döner: {state calm|caution|stress|na, size, vix, vix3m, erv, evrp, ts contango|backwardation|None, label, note}."""
    R = dict(BT26, **(R or {}))
    out = {"state": "na", "size": 1.0, "vix": None, "vix3m": None, "erv": None, "evrp": None, "ts": None,
           "label": "No data", "note": ""}
    vc = _closes(vix) if vix is not None else None
    if vc is None:
        out["note"] = "VIX could not be loaded — the volatility rule is off, normal size."
        return out
    v = float(vc.iloc[-1])
    out["vix"] = v
    sc = _closes(spy) if spy is not None else None
    n = int(R["evrp_n"])
    if sc is not None and len(sc) > n + 1:
        rets = np.log(sc.astype(float)).diff().dropna().tail(n)
        if len(rets) >= n:
            erv = float(rets.std(ddof=1) * np.sqrt(252) * 100)
            out["erv"], out["evrp"] = erv, v - erv
    v3c = _closes(vix3m) if vix3m is not None else None
    if v3c is not None:
        out["vix3m"] = float(v3c.iloc[-1])
        out["ts"] = "contango" if v < out["vix3m"] else "backwardation"
    evrp, notes = out["evrp"], []
    if out["ts"] == "backwardation":
        st_, size = "stress", R["size_stress"]
        notes.append("VIX above VIX3M: the market prices more fear now than in 3 months — no new longs")
    elif out["ts"] is None and evrp is None:
        out["note"] = "Neither VIX3M nor enough S&P 500 history — the volatility rule is off, normal size."
        return out
    elif evrp is not None and evrp <= 0:
        st_, size = "caution", R["size_caution"]
        notes.append("realized volatility is above the VIX (negative premium) — half size")
    else:
        st_, size = "calm", R["size_calm"]
        notes.append("VIX below VIX3M and above realized volatility — full size")
    if out["ts"] is None:
        notes.append("VIX3M not available, term-structure part off")
    if v > R["vix_cap"] and size > R["vix_cap_size"]:
        size = R["vix_cap_size"]
        notes.append("VIX above %s caps the size at ½" % fmt_num(R["vix_cap"], 0))
    out.update(state=st_, size=float(size), label=BT26_SIZE_LABEL[st_], note="; ".join(notes) + ".")
    return out


def session_state(now=None, hours="auto", R=None):
    """US-Sitzung in New-York-Zeit: pre | drive | mid | close | after | closed.
    hours = (Eröffnung, Schluss) in ET-Minuten des Tages, None (Wochenende / Feiertag) oder "auto" (nur Wochentag)."""
    R = dict(BT26, **(R or {}))
    t = pd.Timestamp.now(tz="America/New_York") if now is None else pd.Timestamp(now)
    if t.tzinfo is None:
        t = t.tz_localize("America/New_York")
    t = t.tz_convert("America/New_York")
    hm = t.hour * 60 + t.minute
    if isinstance(hours, str):
        hours = (9 * 60 + 30, 16 * 60) if t.weekday() < 5 else None
    if not hours:
        ph, lab = "closed", "Market closed today"
    else:
        o, c = int(hours[0]), int(hours[1])
        if hm < o:
            ph, lab = "pre", "Before the open"
        elif hm < o + int(R["drive_min"]):
            ph, lab = "drive", "Opening drive"
        elif hm < c - int(R["close_win"]):
            ph, lab = "mid", "Midday session"
        elif hm < c:
            ph, lab = "close", "Closing window"
        else:
            ph, lab = "after", "After the close"
    return {"phase": ph, "label": lab, "et": t.strftime("%H:%M"), "day": t.tz_localize(None).normalize(),
            "open_bar": ph in ("drive", "mid"), "hours": hours}


def _et_index(df15):
    idx = pd.DatetimeIndex(df15.index)
    try:
        return idx.tz_convert("America/New_York") if idx.tz is not None else idx.tz_localize("America/New_York")
    except Exception:
        return idx


def c15_timing(df15, level, kind="bull", hours=None, R=None, window=26):
    """15-Minuten-Ablauf nach der Kreuzung des Levels: Uhrzeit der Kreuzung (heute?), Retest und dessen Tempo.
    Döner: {today, cross_et, cross_min, phase drive|mid|late|None, retest None|bars, holding, note}."""
    R = dict(BT26, **(R or {}))
    out = {"today": False, "cross_et": None, "cross_min": None, "phase": None, "retest": None, "holding": None}
    if df15 is None or len(df15) < 6 or level is None or not _ok(level):
        return out
    c = pd.to_numeric(df15["Close"], errors="coerce").to_numpy(float)
    lo = pd.to_numeric(df15["Low"], errors="coerce").to_numpy(float)
    hi = pd.to_numeric(df15["High"], errors="coerce").to_numpy(float)
    idx = _et_index(df15)
    L = float(level)
    bull = kind != "bear"
    cross = None
    for i in range(len(c) - 1, max(1, len(c) - int(window)) - 1, -1):
        if (bull and c[i - 1] <= L < c[i]) or (not bull and c[i - 1] >= L > c[i]):
            cross = i
            break
    out["holding"] = bool(c[-1] > L) if bull else bool(c[-1] < L)
    if cross is None:
        return out
    ts = idx[cross]
    out["today"] = bool(ts.normalize() == idx[-1].normalize())
    open_m = int((hours or (9 * 60 + 30, 16 * 60))[0])
    m = int(ts.hour * 60 + ts.minute - open_m)
    out["cross_et"], out["cross_min"] = ts.strftime("%H:%M"), m
    out["phase"] = "drive" if m < int(R["drive_min"]) else ("mid" if m < int(R["late_min"]) else "late")
    tol = L * float(R["retest_tol"])
    out["cont"] = False
    for j in range(cross + 1, len(c)):
        if (bull and lo[j] <= L + tol) or (not bull and hi[j] >= L - tol):
            out["retest"] = int(j - cross)
            # Fortsetzung = nach dem Retest über das Hoch (Short: unter das Tief) vor dem Retest hinaus
            pre = hi[cross:j].max() if bull else lo[cross:j].min()
            post = hi[j + 1:] if bull else lo[j + 1:]
            out["cont"] = bool(len(post) and ((post.max() > pre) if bull else (post.min() < pre)))
            break
    return out


def bt26_plan(plan, size, R=None, now=None, guard=True):
    """Kopie des Plans mit Positionsgröße, effektivem Risiko, Zeit-Stop und (Pattern breakout) Stop-Run-Schutz."""
    if not plan:
        return plan
    R = dict(BT26, **(R or {}))
    p = dict(plan)
    short = p.get("side") == "short"
    a, px = float(p.get("atr") or 0.0), float(p.get("entry") or 0.0)
    if guard and a > 0 and px > 0 and float(p.get("risk") or 0.0) < R["min_stop_atr"] * a:
        old = float(p["stop"])
        p["stop"] = round(px + R["min_stop_atr"] * a if short else px - R["min_stop_atr"] * a, 4)
        risk = abs(px - p["stop"])
        p["risk"], p["risk_pct"] = round(risk, 4), round(risk / px * 100, 2)
        if p.get("tp1") is not None:
            p["rr1"] = round(abs(float(p["tp1"]) - px) / risk, 2) if risk > 0 else 0.0
            p["rr2"] = round(abs(float(p["tp2"]) - px) / risk, 2) if risk > 0 else 0.0
        p["stop_src"] = "%s → widened to %s×ATR (stop-run guard, was %s)" % (
            p.get("stop_src") or "stop", fmt_num(R["min_stop_atr"], 0), fmt_num(old, 2))
        p["widened"] = True
    p["size_x"] = float(size)
    p["risk_eff"] = round(float(R["risk_pct"]) * float(size), 2)
    if p.get("tp1") is not None:
        d0 = pd.Timestamp.now(tz="America/New_York") if now is None else pd.Timestamp(now)
        if d0.tzinfo is not None:
            d0 = d0.tz_localize(None)
        p["time_stop"] = int(R["time_stop"])
        p["ts_date"] = (d0.normalize() + pd.offsets.BDay(int(R["time_stop"]))).strftime("%Y-%m-%d")
    return p


def _bt_row(name, state, value, note):
    return {"name": name, "state": state, "value": value, "note": note}


def bt26_apply(r, df=None, df15=None, reg=None, sess=None, R=None, strat="ai"):
    """Wendet die 2026er Regeln auf einen Scanner-Treffer an. Setzt r['bt'] (Urteil + Prüfzeilen),
    ersetzt r['plan'] durch eine angepasste Kopie (Original in r['plan0']) und korrigiert den Score.
    strat 'ai' = alle Regeln · andere Aktienstrategien = nur Größe, Zeit-Stop und vorläufige Tageskerze."""
    R = dict(BT26, **(R or {}))
    b, p = r.get("best"), r.get("plan")
    full = strat == "ai"
    short = (r.get("side") or (b or {}).get("side")) == "short"
    rows, adj = [], 0.0
    vk, verdict = "watch", "Setup forming"
    if not b:
        r["bt"] = {"vk": "none", "verdict": "No setup", "rows": [], "size": 0.0}
        return r
    live = b["state"] in ("breakout", "retest")
    fresh = b["state"] == "breakout" and int(b.get("bars_since") or 0) == 0
    # 1) Volatilitätsregime + Seite
    size = 1.0
    reg = reg or {}
    if reg.get("state") in ("calm", "caution", "stress"):
        if short:
            size = R["short_size"]
            if reg["state"] == "calm":
                rows.append(_bt_row("Volatility regime", "warn", "calm · short ½",
                                    "A calm regime (VIX below VIX3M, positive premium) favours longs; shorts trade "
                                    "at half size."))
                adj -= 3.0
            else:
                rows.append(_bt_row("Volatility regime", "ok", "%s · short ½" % reg["label"].lower(),
                                    "Stress or a negative premium supports the short side; shorts still trade at half "
                                    "size (long-short rules were clearly weaker in the 525-rule study)."))
        else:
            size = float(reg["size"])
            stt = "ok" if size >= 1.0 else ("warn" if size > 0 else "bad")
            rows.append(_bt_row("Volatility regime", stt, "%s · size ×%s" % (reg["label"].lower(), fmt_num(size, 1)),
                                reg.get("note") or ""))
            adj += {"ok": 2.0, "warn": -3.0, "bad": -10.0}[stt]
    elif short:
        size = R["short_size"]
        rows.append(_bt_row("Volatility regime", "na", "no data · short ½", reg.get("note") or ""))
    else:
        rows.append(_bt_row("Volatility regime", "na", "no data · size ×1", reg.get("note") or ""))
    flags = set()
    a = float((p or {}).get("atr") or 0.0)
    px, lvl = float(r.get("price") or 0.0), float(b.get("level") or 0.0)
    if full and a > 0 and b["state"] in ("breakout", "retest"):
        ext = ((lvl - px) if short else (px - lvl)) / a
        if b["state"] == "breakout":
            if ext < R["buffer_atr"]:
                flags.add("thin")
                rows.append(_bt_row("Fakeout buffer", "bad", "%s ATR past the line" % fmt_num(ext, 2),
                                    "Needs a close at least %s ATR beyond the line — breakouts that only scrape "
                                    "through fail more often." % fmt_num(R["buffer_atr"], 2)))
                adj -= 8.0
            elif ext > R["chase_atr"]:
                flags.add("extended")
                rows.append(_bt_row("Chase guard", "bad", "%s ATR past the line" % fmt_num(ext, 2),
                                    "More than %s ATR beyond the line: the further price ran before a pullback, the "
                                    "lower the continuation rate — wait for the retest." % fmt_num(R["chase_atr"], 1)))
                adj -= 8.0
            else:
                rows.append(_bt_row("Fakeout buffer & chase guard", "ok", "%s ATR past the line" % fmt_num(ext, 2),
                                    "Inside the %s–%s ATR entry zone." % (fmt_num(R["buffer_atr"], 2),
                                                                         fmt_num(R["chase_atr"], 1))))
        else:
            rows.append(_bt_row("Fakeout buffer & chase guard", "ok", "retest of the line",
                                "Entry on the bounce from the broken line — the buffer rule applies to fresh "
                                "breakouts."))
        if fresh and df is not None and len(df):
            cp = _close_pos(df)
            good = (cp <= 1 - R["close_pos"]) if short else (cp >= R["close_pos"])
            rows.append(_bt_row("Breakout candle close", "ok" if good else "warn",
                                "%s%% of the day's range" % fmt_num(cp * 100, 0),
                                "A strong close in the trade's direction (upper half for longs, lower half for shorts) "
                                "filters weak breakouts."))
            if not good:
                adj -= 4.0
    # 3) 15 Minuten: Uhrzeit der Kreuzung und Tempo des Retests
    c15 = r.get("c15") or {}
    if full and b["state"] in ("breakout", "retest") and df15 is not None:
        tm = c15_timing(df15, lvl, "bear" if short else "bull", (sess or {}).get("hours"), R)
        if tm["cross_et"] and tm["today"]:
            ph = tm["phase"]
            stt = {"drive": "ok", "mid": "ok", "late": "warn"}[ph]
            rows.append(_bt_row("Time of the 15-min break", stt, "%s ET · %s" % (tm["cross_et"], {
                "drive": "opening drive", "mid": "morning", "late": "late session"}[ph]),
                "Breaks in the first hour carried the largest follow-through; later breaks moved about a third "
                "less."))
            adj += {"drive": 3.0, "mid": 0.0, "late": -3.0}[ph]
        if tm["cross_et"] and tm["retest"] is not None:
            rb = int(tm["retest"])
            if rb >= R["retest_slow"] and tm.get("cont") and tm["holding"]:
                rows.append(_bt_row("Retest speed", "ok", "slow · %d min, then a new push" % (rb * 15),
                                    "The retest was slow, but price has since moved past its pre-retest extreme."))
            elif rb >= R["retest_slow"]:
                flags.add("slow")
                rows.append(_bt_row("Retest speed", "bad", "%d bars · %d min" % (rb, rb * 15),
                                    "A slow retest (≥ 60 min) continued only about 1 in 4 times — wait for a new "
                                    "push or the daily close."))
                adj -= 6.0
            elif rb <= R["retest_fast"] and tm["holding"]:
                rows.append(_bt_row("Retest speed", "ok", "%d bar · held" % rb,
                                    "A fast retest that holds (≤ 15 min) continued about 7 in 10 times."))
                adj += 3.0
            else:
                rows.append(_bt_row("Retest speed", "warn" if tm["holding"] else "bad",
                                    "%d bars%s" % (rb, " · held" if tm["holding"] else " · lost the line"),
                                    "Between fast and slow — needs the 15-minute confirmation."))
        elif tm["cross_et"]:
            rows.append(_bt_row("Retest speed", "ok", "no retest yet", "Price has not come back to the line."))
    # 4) Tageskerze noch offen?
    provisional = False
    if (sess or {}).get("open_bar") and live and df is not None and len(df):
        try:
            last_day = pd.Timestamp(df.index[-1]).tz_localize(None).normalize() \
                if pd.Timestamp(df.index[-1]).tzinfo is not None else pd.Timestamp(df.index[-1]).normalize()
        except Exception:
            last_day = None
        if last_day is not None and last_day == sess.get("day") and (fresh or b["state"] == "retest"):
            confirmed = (c15.get("state") == "confirmed") if full else False
            provisional = not confirmed
            rows.append(_bt_row("Daily candle", "ok" if confirmed else "warn",
                                "open · " + ("15-min confirmed" if confirmed else "provisional"),
                                "Today's daily candle is not finished — a daily signal counts at the closing window "
                                "(last 30 min) or, for the pattern breakout, once the 15-minute chart confirms it."))
    # 5) Plan: Größe, effektives Risiko, Zeit-Stop, Stop-Run-Schutz
    if p:
        r["plan0"] = p
        r["plan"] = p = bt26_plan(p, size, R, guard=full)
        if p.get("widened"):
            rows.append(_bt_row("Stop distance", "warn", "widened to %s×ATR" % fmt_num(R["min_stop_atr"], 0),
                                "Stops closer than %s ATR get run by normal noise — the stop was moved, the size "
                                "shrinks to keep the same risk." % fmt_num(R["min_stop_atr"], 0)))
        if p.get("time_stop"):
            rows.append(_bt_row("Time stop", "ok", "%d trading days" % p["time_stop"],
                                "No TP1 within %d trading days → exit at the close (finite holding periods "
                                "helped pattern trades)." % p["time_stop"]))
    # Urteil
    if b["state"] == "running":
        vk, verdict = "hold", "In trend · no new entry"
    elif not live:
        vk, verdict = "watch", "Setup forming"
    elif not short and size <= 0:
        vk, verdict = "block", "Paused · volatility"
    elif "thin" in flags:
        vk, verdict = "wait", "Wait · thin breakout"
    elif "extended" in flags:
        vk, verdict = "wait", "Wait · extended"
    elif "slow" in flags:
        vk, verdict = "wait", "Wait · slow retest"
    elif provisional:
        vk, verdict = "prov", "Provisional"
    else:
        vk, verdict = "entry", "Entry" + (" · size ×%s" % fmt_num(size, 1) if size < 1 else "")
    r["score"] = round(min(100.0, max(0.0, float(r.get("score") or 0.0) + (adj if full else 0.0))), 1)
    r["bt"] = {"vk": vk, "verdict": verdict, "rows": rows, "size": size, "flags": sorted(flags)}
    return r


# ======================================================================
# v5.67 — Stock Brief: Faktor-Noten, sechs Eigenschaften, technisches Bild mit Zonen / Retest
# ======================================================================
# Besitzer: „Search a stock“-Seite. Noten jetzt / vor 3 / vor 6 Monaten; die relevanten Eigenschaften zuerst, kurze
# Sätze. Alles aus echten Daten; was fehlt, bleibt leer — nie erfundene Werte.
GRADE_CUTS = [(90, "A+"), (82, "A"), (75, "A-"), (68, "B+"), (61, "B"), (54, "B-"), (47, "C+"), (40, "C"),
              (33, "C-"), (26, "D+"), (19, "D"), (12, "D-")]
_G_GROWTH = [(-30, 0), (-10, 15), (0, 33), (6, 47), (12, 60), (20, 72), (30, 84), (50, 95), (80, 100)]
_G_NETM = [(-30, 0), (-10, 14), (0, 32), (5, 46), (10, 58), (15, 68), (22, 80), (30, 90), (40, 100)]
_G_GROSSM = [(5, 10), (20, 35), (35, 52), (50, 68), (65, 84), (80, 100)]
_G_ROE = [(-20, 0), (0, 28), (8, 48), (15, 64), (22, 78), (35, 92), (50, 100)]
VAL_KEYS = (("fwd_pe", "Fwd P/E", 1.2), ("pe", "P/E", 0.8), ("ps", "P/S", 0.7), ("ev_ebitda", "EV/EBITDA", 0.8),
            ("peg", "PEG", 0.6))
VAL_REF = {"fwd_pe": 21.0, "pe": 24.0, "ps": 3.0, "ev_ebitda": 15.0, "peg": 1.6}     # breiter Markt (grob)


def grade_letter(score):
    """0–100 → A+ … F (None ohne Wert)."""
    if score is None or not _ok(score):
        return None
    for cut, g in GRADE_CUTS:
        if score >= cut:
            return g
    return "F"


def _num_ok(x):
    return x is not None and _ok(x)


def _interp(x, pts):
    if not _num_ok(x):
        return NAN
    x = float(x)
    if x <= pts[0][0]:
        return float(pts[0][1])
    for (a, ya), (b, yb) in zip(pts, pts[1:]):
        if x <= b:
            return float(ya + (yb - ya) * (x - a) / (b - a)) if b != a else float(yb)
    return float(pts[-1][1])


def _clip(x, lo=0.0, hi=100.0):
    return float(max(lo, min(hi, x)))


def _wmean(parts):
    ok = [(float(s), float(w)) for s, w in parts if _num_ok(s) and w > 0]
    if not ok:
        return NAN
    return sum(s * w for s, w in ok) / sum(w for _, w in ok)


def _pchg(a, b):
    return (a / b - 1) * 100 if (_num_ok(a) and _num_ok(b) and b > 0) else NAN


def _nz(xs):
    return [float(x) for x in (xs or []) if _num_ok(x)]


def brief_quarters(fq):
    """fiscal_quarters → nur gemeldete Quartale, chronologisch, ohne Doppelte."""
    rows = []
    for fy in sorted(fq or {}):
        for q in (fq[fy].get("quarters") or []):
            if q.get("src") == "reported" and q.get("end") is not None:
                rows.append(q)
    rows.sort(key=lambda q: q["end"])
    out = []
    for q in rows:
        if out and abs((q["end"] - out[-1]["end"]).days) < 25:
            out[-1] = q
        else:
            out.append(q)
    return out


def ttm_at(qs, back=0):
    """TTM-Kennzahlen `back` Quartale vor dem letzten gemeldeten (+ Vorjahres-TTM). None bei < 4 Quartalen."""
    n = len(qs or []) - int(back)
    if n < 4:
        return None
    win = qs[n - 4:n]
    if (win[-1]["end"] - win[0]["end"]).days > 330:
        return None
    prev = qs[n - 8:n - 4] if n >= 8 else None
    if prev and ((win[0]["end"] - prev[-1]["end"]).days > 130 or (prev[-1]["end"] - prev[0]["end"]).days > 330):
        prev = None

    def s(rows, k):
        if not rows:
            return NAN
        v = [r.get(k) for r in rows]
        return float(sum(v)) if all(_num_ok(x) for x in v) else NAN
    out = {"end": win[-1]["end"]}
    for k in ("revenue", "gross", "op_income", "net_income", "eps", "ocf", "fcf"):
        out[k] = s(win, k)
        out[k + "_p"] = s(prev, k)
    eq = win[-1].get("equity")
    out["equity"] = float(eq) if _num_ok(eq) else NAN
    nd = win[-1].get("net_debt")
    out["net_debt"] = float(nd) if _num_ok(nd) else NAN
    rv = out["revenue"]
    for k, m in (("gross", "gross_m"), ("op_income", "op_m"), ("net_income", "net_m"), ("fcf", "fcf_m")):
        out[m] = out[k] / rv * 100 if (_num_ok(out[k]) and _num_ok(rv) and rv > 0) else NAN
    out["rev_g"] = _pchg(out["revenue"], out["revenue_p"])
    out["eps_g"] = _pchg(out["eps"], out["eps_p"])
    if not _ok(out["eps_g"]):
        out["eps_g"] = _pchg(out["net_income"], out["net_income_p"])
    out["fcf_g"] = _pchg(out["fcf"], out["fcf_p"])
    out["roe"] = (out["net_income"] / out["equity"] * 100
                  if (_num_ok(out["net_income"]) and _num_ok(out["equity"]) and out["equity"] > 0) else NAN)
    return out


def _naive(s):
    s = s.copy()
    try:
        s.index = pd.DatetimeIndex(s.index).tz_localize(None)
    except (TypeError, AttributeError):
        pass
    return s


def momentum_score(c, bc=None, back=0):
    """Momentum am Tag `back` Handelstage zurück: Rendite 1 / 3 / 6 Monate und 12 Monate ohne den letzten Monat über
    dem Vergleichsindex, dazu Lage zu SMA 50 / 200. → (0–100, Gründe)."""
    i = len(c) - 1 - int(back)
    if i < 130:
        return NAN, []

    def ret(s, j, k, skip=0):
        if s is None or j - k < 0 or j - skip < 0:
            return NAN
        a, b = float(s.iloc[j - k]), float(s.iloc[j - skip])
        return (b / a - 1) * 100 if (a == a and b == b and a > 0) else NAN
    parts, why = [], []
    for k, w, lab, skip in ((21, 0.15, "1M", 0), (63, 0.3, "3M", 0), (126, 0.3, "6M", 0), (252, 0.25, "12M", 21)):
        r_ = ret(c, i, k, skip)
        if not _ok(r_):
            continue
        b_ = ret(bc, i, k, skip) if bc is not None else NAN
        parts.append((r_ - (b_ if _ok(b_) else 0.0), w))
        if lab in ("3M", "6M"):
            why.append(f"{lab} {r_:+.0f}%" + (f" (S&P 500 {b_:+.0f}%)" if _ok(b_) else ""))
    ex = _wmean(parts)
    if not _ok(ex):
        return NAN, why
    px_ = float(c.iloc[i])
    s50 = float(c.iloc[max(0, i - 49):i + 1].mean())
    s200 = float(c.iloc[i - 199:i + 1].mean()) if i >= 199 else NAN
    adj = (4 if px_ > s50 else -4)
    if _ok(s200):
        adj += (7 if px_ > s200 else -7) + (4 if s50 > s200 else -4)
        why.append("above the 200-day average" if px_ > s200 else "below the 200-day average")
    return _clip(50 + ex * 1.0 + adj), why


def valuation_score(own, peers, scale_own=1.0, scale_peers=None, pe_hist=None, at=None):
    """Multiples gegen den Peer-Median (ohne Peers: grobe Marktwerte) + Lage des eigenen KGV in seiner 5-Jahres-Spanne.
    Frühere Tage: Multiples × (Kurs damals ÷ Kurs heute), Fundamentaldaten konstant angenommen; das KGV kommt
    direkt aus der Serie Kurs ÷ TTM-EPS. Höher = günstiger. → (0–100, Gründe)."""
    parts, why = [], []
    for k, lab, w in VAL_KEYS:
        c = (own or {}).get(k)
        if not _num_ok(c) or c <= 0 or c > 2000:
            continue
        c = float(c) * float(scale_own)
        ps_ = []
        for p, v in (peers or {}).items():
            x = (v or {}).get(k)
            if _num_ok(x) and 0 < x < 2000:
                ps_.append(float(x) * float((scale_peers or {}).get(p, 1.0)))
        ref = float(np.median(ps_)) if len(ps_) >= 2 else VAL_REF[k]
        parts.append((_clip(50 - 55 * np.log2(c / ref)), w))
        why.append(f"{lab} {c:.1f}× vs {'peers' if len(ps_) >= 2 else 'market'} {ref:.1f}×")
    if pe_hist is not None:
        try:
            h = pe_hist[pe_hist.index <= at] if at is not None else pe_hist
            h = h[h > 0].tail(1260)
            if len(h) >= 120:
                cur = float(h.iloc[-1])
                pctl = float((h < cur).mean() * 100)
                parts.append((_clip(100 - pctl), 1.4))
                why.append(f"P/E at the {pctl:.0f}th percentile of its 5-year range")
        except Exception:
            pass
    return _wmean(parts), why


def growth_score(t, peer_rev_g=None):
    if not t:
        return NAN, []
    parts, why = [], []
    if _ok(t["rev_g"]):
        parts.append((_interp(t["rev_g"], _G_GROWTH), 1.0))
        why.append(f"revenue {t['rev_g']:+.0f}% (12 months)")
    if _ok(t["eps_g"]):
        parts.append((_interp(t["eps_g"], _G_GROWTH), 0.7))
        why.append(f"earnings {t['eps_g']:+.0f}%")
    if _ok(t.get("fcf_g", NAN)) and _num_ok(t.get("fcf")) and t["fcf"] > 0:
        parts.append((_interp(t["fcf_g"], _G_GROWTH), 0.3))
    if _num_ok(peer_rev_g) and _ok(t["rev_g"]):
        parts.append((_clip(50 + (t["rev_g"] - peer_rev_g) * 1.2), 0.6))
        why.append(f"peers {peer_rev_g:+.0f}%")
    return _wmean(parts), why


def profit_score(t, peer_net_m=None):
    if not t:
        return NAN, []
    parts, why = [], []
    if _ok(t["gross_m"]):
        parts.append((_interp(t["gross_m"], _G_GROSSM), 0.7))
        why.append(f"gross margin {t['gross_m']:.0f}%")
    if _ok(t["net_m"]):
        parts.append((_interp(t["net_m"], _G_NETM), 1.0))
        why.append(f"net margin {t['net_m']:.0f}%")
    if _ok(t["fcf_m"]):
        parts.append((_interp(t["fcf_m"], _G_NETM), 0.8))
        why.append(f"FCF margin {t['fcf_m']:.0f}%")
    if _ok(t["roe"]):
        parts.append((_interp(t["roe"], _G_ROE), 0.7))
    if _num_ok(peer_net_m) and _ok(t["net_m"]):
        parts.append((_clip(50 + (t["net_m"] - peer_net_m) * 2.0), 0.5))
    return _wmean(parts), why


def revisions_score(an):
    """Analysten-Schätzungsänderungen (EPS laufendes / nächstes Geschäftsjahr: 30 und 90 Tage, Anzahl hoch / runter)."""
    an = an or {}
    tr_, ud = an.get("trend") or {}, an.get("updown") or {}
    c30, c90, why = [], [], []
    for k in ("0y", "+1y"):
        t = tr_.get(k) or {}
        cur = t.get("cur")
        for key, lst in (("30", c30), ("90", c90)):
            old = t.get(key)
            if _num_ok(cur) and _num_ok(old) and abs(old) > 1e-9:
                lst.append((cur - old) / abs(old) * 100)
    parts = []
    if c90:
        m90 = float(np.mean(c90))
        parts.append((_clip(50 + m90 * 3.5), 1.0))
        why.append(f"EPS estimates {m90:+.1f}% in 90 days")
    elif _num_ok((an.get("revisions") or {}).get("0y")):
        m90 = float(an["revisions"]["0y"])
        parts.append((_clip(50 + m90 * 3.5), 1.0))
        why.append(f"EPS estimates {m90:+.1f}% in 90 days")
    if c30:
        parts.append((_clip(50 + float(np.mean(c30)) * 6), 0.7))
    up = sum(int((ud.get(k) or {}).get("up30") or 0) for k in ("0y", "+1y"))
    dn = sum(int((ud.get(k) or {}).get("down30") or 0) for k in ("0y", "+1y"))
    if up + dn >= 2:
        parts.append((_clip(50 + (up - dn) / (up + dn) * 40), 0.8))
        why.append(f"{up} up / {dn} down revisions in 30 days")
    return _wmean(parts), why


def factor_grades(px, bench, qs, own_vals, peer_vals, an, pe_hist=None, peer_px=None):
    """v5.67: Faktor-Noten Valuation · Growth · Profitability · Momentum · Revisions, jeweils jetzt, vor 3 und vor 6
    Monaten — gleiche Regeln mit den Kursen bzw. den gemeldeten Quartalen von damals. Revisions nur jetzt (frühere
    Schätzungsstände liegen nicht vor). Noten relativ zu den Peers, wo es Peers gibt."""
    if px is None or len(px) < 60:
        return None
    c = _naive(px["Close"].astype(float))
    bc = None
    if bench is not None and len(bench):
        bc = _naive(bench["Close"].astype(float)).reindex(c.index, method="ffill")
    pv = [v for v in (peer_vals or {}).values() if v]
    peer_g = float(np.median(_nz(v.get("rev_growth") for v in pv))) if len(_nz(v.get("rev_growth") for v in pv)) >= 2 \
        else None
    peer_nm = float(np.median(_nz(v.get("net_margin") for v in pv))) if len(_nz(v.get("net_margin") for v in pv)) >= 2 \
        else None
    pph = {p: _naive(s["Close"].astype(float)) for p, s in (peer_px or {}).items() if s is not None and len(s) > 60}
    vals_ = []
    for back in (0, 63, 126):
        if len(c) <= back + 1:
            vals_.append((NAN, []))
            continue
        i = len(c) - 1 - back
        at = c.index[i]
        sc_p = {}
        for p, s in pph.items():
            try:
                old = s[s.index <= at]
                if len(old) and float(s.iloc[-1]) > 0:
                    sc_p[p] = float(old.iloc[-1]) / float(s.iloc[-1])
            except Exception:
                pass
        vals_.append(valuation_score(own_vals, peer_vals, float(c.iloc[i]) / float(c.iloc[-1]), sc_p, pe_hist, at))
    rows = [("val", "Valuation", vals_),
            ("growth", "Growth", [growth_score(ttm_at(qs, k), peer_g) for k in (0, 1, 2)]),
            ("profit", "Profitability", [profit_score(ttm_at(qs, k), peer_nm) for k in (0, 1, 2)]),
            ("mom", "Momentum", [momentum_score(c, bc, b) for b in (0, 63, 126)]),
            ("rev", "Revisions", [revisions_score(an), (NAN, []), (NAN, [])])]
    out = []
    for key, name, res in rows:
        sc = [r[0] for r in res]
        out.append({"key": key, "name": name, "scores": [round(x, 1) if _ok(x) else None for x in sc],
                    "grades": [grade_letter(x) for x in sc], "why": res[0][1]})
    now = [r["scores"][0] for r in out if r["scores"][0] is not None]
    ov = float(np.mean(now)) if len(now) >= 3 else None
    return {"rows": out, "overall": ov, "overall_grade": grade_letter(ov), "n_peers": len(pv)}


# ---------------------------------------------------------------- Eigenschaften (Traits)
def _tone_of(score):
    return "good" if score >= 4 else "warn" if score <= 2 else "neutral"


def brief_traits(f, r, t, d, an, own_vals, peer_vals, cls=None, cyc=None, pays_div=False, is_fin=False, val=None):
    """Sechs Eigenschaften: immer Moat, Growth, Profitability, Balance sheet, Valuation; der sechste Platz geht an den
    größten Hebel dieser Firma (Dividende nur bei echter Rendite ≥ 1,5 %, sonst Verwässerung, Zyklik, Rückkäufe,
    Schwankung, Cash-Qualität). → {"traits", "added", "left_out"}"""
    f, r, d, an = f or {}, r or {}, d or {}, an or {}
    t = t or {}
    val = val or {}
    pv = [v for v in (peer_vals or {}).values() if v]
    out = []

    def tr(key, name, verdict, strength, text, metrics, more=None, icon=None):
        strength = int(max(0, min(5, round(strength))))
        out.append({"key": key, "name": name, "verdict": verdict, "strength": strength,
                    "tone": _tone_of(strength), "text": text, "metrics": [m for m in metrics if m and m[1]],
                    "more": [m for m in (more or []) if m and m[1]], "icon": icon or key})

    def pc(x, dec=0, sign=False):
        if not _num_ok(x):
            return ""
        return (f"{x:+.{dec}f}%" if sign else f"{x:.{dec}f}%")

    def money(x):
        if not _num_ok(x):
            return ""
        a, sg_ = abs(x), ("−" if x < 0 else "")
        for div, s in ((1e12, "T"), (1e9, "B"), (1e6, "M")):
            if a >= div:
                v = a / div
                return f"{sg_}${v:.1f}{s}" if v < 100 else f"{sg_}${v:.0f}{s}"
        return f"{sg_}${a:,.0f}"
    # --- Moat (aus den Zahlen: Marge, Kapitalrendite, Stabilität, Beständigkeit)
    gm = _nz(f.get("gross_m"))
    if _ok(t.get("gross_m", NAN)):
        gm = gm + [t["gross_m"]]
    roic = _nz(roic_series(f)) if f.get("op_income") else []
    roe = _nz(f.get("roe"))
    nm = _nz(f.get("net_m"))
    rv = _nz(f.get("revenue"))
    pts, facts = 0, []
    gm_avg = float(np.mean(gm)) if gm else NAN
    if _ok(gm_avg):
        pts += 2 if gm_avg >= 60 else 1 if gm_avg >= 40 else 0
        facts.append(("Gross margin avg", pc(gm_avg)))
    ret_avg, ret_lab = (float(np.mean(roic)), "Return on capital avg") if roic else \
        ((float(np.mean(roe)), "Return on equity avg") if roe else (NAN, ""))
    if _ok(ret_avg):
        hi_, mid_ = (20, 12) if ret_lab.startswith("Return on capital") else (25, 15)
        pts += 2 if ret_avg >= hi_ else 1 if ret_avg >= mid_ else 0
        facts.append((ret_lab, pc(ret_avg)))
    if len(nm) >= 3 and float(np.std(nm)) <= 6 and float(np.mean(nm)) >= 10:
        pts += 1
    if len(rv) >= 3 and sum(1 for a, b in zip(rv, rv[1:]) if b > a) >= len(rv) - 2:
        pts += 1
    if facts:
        if pts >= 5:
            v_, s_, tx = "Wide", 5, ("High, steady margins and returns on capital for years — a sign of pricing power "
                                    "that rivals find hard to copy.")
        elif pts >= 3:
            v_, s_, tx = "Narrow", 3, ("Some edge shows in the numbers, but margins or returns on capital are not "
                                      "consistently high.")
        else:
            v_, s_, tx = "None visible", 1, ("The numbers show no lasting edge yet — margins or returns on capital "
                                            "are low or unsteady.")
        tr("moat", "Moat", v_, s_, tx, facts[:2],
           [("Judged from", f"{len(f.get('years') or []) or len(roe)} years of margins and returns")])
    # --- Growth
    rg = t.get("rev_g", NAN)
    if not _num_ok(rg):
        ry = r.get("rev_yoy")
        rg = ry[-1] if isinstance(ry, list) and ry else NAN
    eg = t.get("eps_g", NAN)
    fy_ = an.get("rev_fy") or []
    g_next = fy_[1].get("growth") if len(fy_) >= 2 else (fy_[0].get("growth") if fy_ else None)
    if not _num_ok(g_next):
        e_ = an.get("fy") or []
        g_next = e_[1].get("growth") if len(e_) >= 2 else None
    cg = r.get("rev_cagr", NAN)
    if _num_ok(rg) or _num_ok(cg):
        base = rg if _num_ok(rg) else cg
        v_ = "High" if base >= 20 else "Solid" if base >= 8 else "Slow" if base >= 0 else "Shrinking"
        s_ = 5 if base >= 20 else 4 if base >= 8 else 2 if base >= 0 else 1
        tx = (f"Sales {'grew' if base >= 0 else 'fell'} {abs(base):.0f}% over the last 12 months"
              if _num_ok(rg) else f"Sales {'grew' if base >= 0 else 'fell'} {abs(base):.0f}% a year on average")
        if _num_ok(g_next):
            tx += f"; analysts expect {g_next:+.0f}% next year."
        else:
            tx += "."
        tr("growth", "Growth", v_, s_, tx,
           [("Sales 12M", pc(rg, 0, True)), ("3y CAGR", pc(cg, 0, True)), ("Next yr est.", pc(g_next, 0, True))],
           [("Earnings 12M", pc(eg, 0, True))])
    # --- Profitability
    nmv = t.get("net_m") if _ok(t.get("net_m", NAN)) else (nm[-1] if nm else NAN)
    fcfm = t.get("fcf_m") if _ok(t.get("fcf_m", NAN)) else (_nz(f.get("fcf_m")) or [NAN])[-1]
    gmv = t.get("gross_m") if _ok(t.get("gross_m", NAN)) else (gm[-1] if gm else NAN)
    if _num_ok(nmv):
        v_ = ("Very high" if nmv >= 25 else "High" if nmv >= 15 else "Average" if nmv >= 5 else "Thin" if nmv >= 0
              else "Loss-making")
        s_ = 5 if nmv >= 25 else 4 if nmv >= 15 else 3 if nmv >= 5 else 2 if nmv >= 0 else 1
        if nmv >= 0:
            share = ("More than half" if nmv >= 50 else f"About {nmv:.0f}¢")
            tx = f"{share} of every sales dollar ends up as profit"
        else:
            tx = f"The company loses about {abs(nmv):.0f}¢ on every sales dollar"
        ni_, fcf_ = t.get("net_income", NAN), t.get("fcf", NAN)
        if _num_ok(ni_) and _num_ok(fcf_) and ni_ > 0:
            q = fcf_ / ni_
            tx += "; free cash flow follows earnings." if q >= 0.8 else "; free cash flow lags earnings." \
                if q >= 0 else "; free cash flow is negative."
        else:
            tx += "."
        tr("profit", "Profitability", v_, s_, tx, [("Net margin", pc(nmv)), ("FCF margin", pc(fcfm))],
           [("Gross margin", pc(gmv)), ("Return on equity", pc(t.get("roe") if _ok(t.get("roe", NAN)) else
                                                             r.get("roe")))])
    # --- Balance sheet
    if is_fin:
        pb_ = (own_vals or {}).get("pb")
        tr("balance", "Balance sheet", "Bank-style", 3,
           "For banks and insurers debt is part of the business — Pulse looks at return on equity and price to book "
           "instead of debt ratios.", [("Return on equity", pc(r.get("roe"))),
                                       ("Price / book", f"{pb_:.1f}×" if _num_ok(pb_) else "")])
    else:
        nd = (f.get("net_debt") or [NAN])[-1] if f.get("net_debt") else NAN
        if not _num_ok(nd) and _num_ok(t.get("net_debt")):
            nd = t["net_debt"]
        nde = r.get("net_debt_ebitda", NAN)
        de = r.get("debt_equity", NAN)
        bb = r.get("buyback", NAN)
        if _num_ok(nd):
            if nd < 0:
                v_, s_ = "Net cash", 5
                tx = "More cash than debt — interest costs barely matter."
            elif _num_ok(nde) and nde < 1.5:
                v_, s_, tx = "Low debt", 4, "Debt is small next to yearly operating profit."
            elif _num_ok(nde) and nde < 3:
                v_, s_, tx = "Moderate debt", 3, "Debt is manageable but worth watching if profits fall."
            else:
                v_, s_ = "High debt", 1
                tx = ("Debt is high next to operating profit — a risk if earnings drop or rates stay high."
                      if _num_ok(nde) and nde > 0 else "Debt with little or no operating profit to carry it.")
            if _num_ok(bb) and abs(bb) > 0:
                tx = tx[:-1] + f"; {money(abs(bb))} of buybacks last year."
            tr("balance", "Balance sheet", v_, s_, tx,
               [("Net cash" if nd < 0 else "Net debt", money(abs(nd))),
                ("Net debt / EBITDA", f"{nde:.1f}×" if _num_ok(nde) and nd > 0 else ""),
                ("Debt / equity", f"{de:.2f}" if _num_ok(de) else "")],
               [("Interest cover", f"{r.get('interest_cover'):.0f}×" if _num_ok(r.get("interest_cover")) else ""),
                ("Current ratio", f"{r.get('current_ratio'):.1f}" if _num_ok(r.get("current_ratio")) else "")])
    # --- Valuation
    fair, price = val.get("fair"), val.get("price")
    fpe = (own_vals or {}).get("fwd_pe")
    p_fpe = _nz(v.get("fwd_pe") for v in pv if _num_ok(v.get("fwd_pe")) and v.get("fwd_pe") > 0)
    m_fpe = float(np.median(p_fpe)) if len(p_fpe) >= 2 else None
    if _num_ok(fair) and _num_ok(price) and fair > 0:
        up = (price / fair - 1) * 100
        v_ = ("Below fair" if up <= -15 else "Near fair" if up <= 15 else "Above fair" if up <= 50 else "Far above fair")
        s_ = 5 if up <= -25 else 4 if up <= -10 else 3 if up <= 15 else 2 if up <= 50 else 1
        tx = (f"Priced {abs(up):.0f}% {'above' if up > 0 else 'below'} Pulse's blended fair value"
              if abs(up) >= 3 else "Priced right at Pulse's blended fair value")
        pp = val.get("pe_pctl")
        if _num_ok(pp):
            tx += (", but cheaper than usual for its own history." if (up > 15 and pp < 40) else
                   ", and expensive for its own history." if pp > 70 else ".")
        else:
            tx += "."
        tr("valuation", "Valuation", v_, s_, tx,
           [("Fair value", f"{fair:,.2f}"), ("Price vs fair", pc(up, 0, True)),
            ("Fwd P/E", (f"{fpe:.1f}×" + (f" vs peers {m_fpe:.1f}×" if m_fpe else "")) if _num_ok(fpe) and fpe > 0 else "")],
           [("P/E history", f"{pp:.0f}th percentile (5 years)" if _num_ok(pp) else "")])
    elif _num_ok(val.get("score")):
        sc = val["score"]
        v_ = "Cheap vs peers" if sc >= 62 else "In line" if sc >= 42 else "Rich"
        tr("valuation", "Valuation", v_, 5 if sc >= 75 else 4 if sc >= 62 else 3 if sc >= 42 else 2 if sc >= 25 else 1,
           {"Cheap vs peers": "Priced below peers and its own history", "In line": "Priced in line with peers and its "
            "own history", "Rich": "Priced above peers and its own history"}[v_]
           + ", judged from its multiples (no blended fair value for this stock).",
           [("Fwd P/E", (f"{fpe:.1f}×" + (f" vs peers {m_fpe:.1f}×" if m_fpe else "")) if _num_ok(fpe) and fpe > 0 else "")])
    # --- 6. Platz: größter Hebel dieser Firma
    dy = d.get("div_yield") or 0.0
    ni_ = (f.get("net_income") or [NAN])[-1] if f.get("net_income") else NAN
    dvp = r.get("dividends", NAN)
    payout = abs(dvp) / ni_ * 100 if (_num_ok(dvp) and _num_ok(ni_) and ni_ > 0) else NAN
    shy = r.get("share_chg_yrs", NAN)
    fcf_last = (f.get("fcf") or [NAN])[-1] if f.get("fcf") else NAN
    mc = d.get("market_cap")
    bb = r.get("buyback", NAN)
    bby = abs(bb) / mc * 100 if (_num_ok(bb) and _num_ok(mc) and mc > 0) else NAN
    beta = d.get("beta") if _num_ok(d.get("beta")) else (cyc or {}).get("beta")
    left = ""
    if pays_div and _num_ok(dy) and dy < 1.5:
        left = f"Dividend — {dy:.2f}% yield, too small to matter"
    elif not pays_div:
        left = "Dividend — none paid"
    sixth = None
    if pays_div and _num_ok(dy) and dy >= 1.5:
        safe = _num_ok(payout) and payout <= 75
        sixth = ("dividend", "Dividend", "Safe" if safe else "Stretched" if _num_ok(payout) else "Paid",
                 4 if safe else 2 if _num_ok(payout) else 3,
                 f"Pays {dy:.1f}% a year" + (f", {payout:.0f}% of profit — " + ("room to keep paying." if safe else
                                                                                   "little room if profits fall.")
                                              if _num_ok(payout) else "."),
                 [("Yield", f"{dy:.2f}%"), ("Payout", pc(payout))])
    elif (_num_ok(shy) and shy >= 3) or (_num_ok(fcf_last) and fcf_last < 0 and _num_ok(shy) and shy > 1):
        sixth = ("dilution", "Dilution", "High" if _num_ok(shy) and shy >= 6 else "Some", 1 if shy >= 6 else 2,
                 f"The share count grows about {shy:.0f}% a year — each share owns a smaller slice unless profits "
                 "grow faster." if _num_ok(shy) else "New shares are issued to fund the business.",
                 [("Shares / year", pc(shy, 1, True)), ("Free cash flow", money(fcf_last))])
    elif (cls or {}).get("type") == "cyclical" or (cyc or {}).get("label") in ("Cyclical", "Highly cyclical"):
        lab = (cyc or {}).get("label") or "Cyclical"
        sixth = ("cyclical", "Cyclicality", lab, 2 if "Highly" in lab else 3,
                 "Profits and the share price swing with the economy and prices of what it sells — timing matters.",
                 [("Beta", f"{beta:.2f}" if _num_ok(beta) else "")])
    elif _num_ok(bby) and bby >= 1.0:
        sixth = ("buyback", "Shareholder returns", "Buybacks", 4,
                 f"Buys back about {bby:.1f}% of its shares a year — every remaining share owns a bigger slice.",
                 [("Buybacks last year", money(abs(bb))), ("Buyback yield", f"{bby:.1f}%")])
    elif _num_ok(beta) and beta >= 1.6:
        sixth = ("volatility", "Volatility", "High", 2,
                 f"Moves about {beta:.1f}× as much as the market — bigger swings both ways.",
                 [("Beta", f"{beta:.2f}")])
    else:
        ni2, fc2 = t.get("net_income", NAN), t.get("fcf", NAN)
        if _num_ok(ni2) and _num_ok(fc2) and ni2 > 0:
            q = fc2 / ni2
            sixth = ("cash", "Cash conversion", "Strong" if q >= 0.9 else "Fair" if q >= 0.6 else "Weak",
                     4 if q >= 0.9 else 3 if q >= 0.6 else 2,
                     f"Turns {q * 100:.0f}% of its profit into free cash.", [("FCF / net income", f"{q * 100:.0f}%")])
    if sixth:
        tr(sixth[0], sixth[1], sixth[2], sixth[3], sixth[4], sixth[5])
    return {"traits": out, "added": sixth[1] if sixth else None, "left_out": left}


# ---------------------------------------------------------------- technisches Bild
def _flip_zones(d, zones, atr_now, look=120, pre=20):
    """Zonen, die die Rolle gewechselt haben: alter Widerstand nach Ausbruch (oder alte Unterstützung nach Bruch)
    → Retest-Zone. status: held (Kurs kam zurück und hielt) · pending (noch kein Test)."""
    C = d["Close"].to_numpy(float)
    L, Hh = d["Low"].to_numpy(float), d["High"].to_numpy(float)
    n = len(C)
    tol = 0.25 * atr_now if _num_ok(atr_now) else 0.0
    out = []
    start = max(pre + 1, n - look)
    for z in zones:
        lo, hi = float(z["lo"]), float(z["hi"])
        if C[-1] > hi:                       # Zone liegt unter dem Kurs: alter Widerstand?
            b = None
            for i in range(n - 1, start - 1, -1):
                if C[i] > hi >= C[i - 1] and np.nanmax(C[max(0, i - pre):i]) <= hi * 1.005:
                    b = i
                    break
            if b is None:
                continue
            after = list(range(b + 1, n))
            if any(C[j] < lo - tol for j in after):
                continue
            rt = next((j for j in after if L[j] <= hi + tol), None)
            out.append({"lo": lo, "hi": hi, "dir": "up", "b": int(b), "rt": rt, "pct": z.get("pct", 0),
                        "status": "held" if rt is not None else "pending"})
        elif C[-1] < lo:                     # Zone liegt über dem Kurs: alte Unterstützung?
            b = None
            for i in range(n - 1, start - 1, -1):
                if C[i] < lo <= C[i - 1] and np.nanmin(C[max(0, i - pre):i]) >= lo * 0.995:
                    b = i
                    break
            if b is None:
                continue
            after = list(range(b + 1, n))
            if any(C[j] > hi + tol for j in after):
                continue
            rt = next((j for j in after if Hh[j] >= lo - tol), None)
            out.append({"lo": lo, "hi": hi, "dir": "down", "b": int(b), "rt": rt, "pct": z.get("pct", 0),
                        "status": "held" if rt is not None else "pending"})
    out.sort(key=lambda x: -x["b"])
    return out


def _brief_patterns(d, r_, ml, s50, s200, cross_ago, golden, retest, price, max_n=2):
    """v5.71 (Besitzer: höchstens 1–2 wirklich prägnante Muster, nichts auf Krampf auffüllen). Jeder Kandidat bekommt
    eine Punktzahl aus Art × Sicherheit × Aktualität; gescheiterte Formationen (Kurs jenseits des Extrems — z. B. ein
    Doppelboden, dessen Tiefs schon unterschritten sind), erledigte (Kursziel erreicht) und alte fallen weg. Übrig
    bleiben höchstens max_n Muster mit Punktzahl ≥ _PAT_MIN, je Familie eines (Chartformation: eine je Richtung —
    Doppeltop und SKS auf denselben Hochs wären doppelt). Döner: [{name, kind bull|bear|neutral,
    detail, ago, conf, type, score}], stärkstes zuerst — leer, wenn nichts heraussticht. Jede Zeile nennt ihre Werte."""
    n = len(d)
    C = d["Close"].astype(float).to_numpy()
    L_ = d["Low"].astype(float).to_numpy()
    H_ = d["High"].astype(float).to_numpy()
    cands = []

    def dt(i):
        try:
            return pd.Timestamp(d.index[int(i)]).strftime("%b %d")
        except (IndexError, TypeError, ValueError):
            return ""

    def rec(ago, win):
        return max(0.0, 1.0 - float(ago) / float(win))

    def add(item, w, ago_eff, win, fam, tier=1):
        # v5.73: tier 2 = etwas weiter gefasst (älter / knapper) — nur für den zweiten Platz, nie allein
        item.update(score=round(w * item["conf"] * (0.5 + 0.5 * rec(ago_eff, win)), 3), fam=fam, tier=tier)
        cands.append(item)
    try:
        whats = {"Double bottom": "two lows at", "Double top": "two highs at",
                 "Head and shoulders": "left shoulder / head / right shoulder at",
                 "Inverse head and shoulders": "left shoulder / head / right shoulder at"}
        for p in chart_patterns(d, limit=6):
            i = int(p["i"])
            ago = n - 1 - i
            if p["conf"] < 0.6 or ago < 0:
                continue
            bull = p["kind"] == "bull"
            if not p.get("lv"):            # Dreieck / Flagge: nur frisch und deutlich
                if ago <= 25:
                    strict = ago <= 15 and p["conf"] >= 0.65
                    add({"name": p["name"], "kind": p["kind"], "detail": f'{p["note"]} (last swing {dt(i)})',
                         "ago": ago, "conf": p["conf"], "type": "chart"}, 0.8 if strict else 0.7, ago,
                        15 if strict else 25, "chart-" + p["kind"], 1 if strict else 2)
                continue
            lv, neck = [float(v) for v in p["lv"]], float(p["neck"])
            ext = min(lv) if bull else max(lv)
            after = C[i + 1:] if i + 1 < n else C[:0]
            if len(after) and ((bull and after.min() < ext * 0.99) or (not bull and after.max() > ext * 1.01)):
                continue                    # gescheitert: Kurs hat das Extrem der Formation hinter sich gelassen
            tgt = p.get("target")
            base = (f'{whats.get(p["name"], "points at")} {" / ".join(fmt_num(v, 2) for v in lv)} '
                    f'({dt(p.get("i0", i))} → {dt(i)})')
            if p.get("broken"):
                cross_ = np.where(after > neck)[0] if bull else np.where(after < neck)[0]
                bi = i + 1 + int(cross_[0]) if len(cross_) else n - 1
                b_ago = n - 1 - bi
                if b_ago > 60:
                    continue
                if _ok(tgt) and tgt > 0:
                    seg_l, seg_h = L_[bi:], H_[bi:]
                    if (bull and len(seg_h) and seg_h.max() >= tgt) or (not bull and len(seg_l) and seg_l.min() <= tgt):
                        continue            # erledigt: Kursziel schon erreicht
                det = base + f'; neckline {fmt_num(neck, 2)} broken on {dt(bi)}'
                if _ok(tgt) and tgt > 0:
                    det += f'; measured target ≈ {fmt_num(tgt, 2)} ({(tgt / price - 1) * 100:+.1f}% from here)'
                add({"name": p["name"], "kind": p["kind"], "detail": det, "ago": b_ago, "conf": p["conf"],
                     "type": "chart"}, 1.0, b_ago, 40 if b_ago <= 40 else 60, "chart-" + p["kind"],
                    1 if b_ago <= 40 else 2)
            else:
                dist_n = abs(price / neck - 1)
                if ago > 45 or dist_n > 0.07:
                    continue                # noch nicht fertig und weit weg von der Nackenlinie → kein Signal
                strict = ago <= 30 and dist_n <= 0.04
                det = base + f'; neckline {fmt_num(neck, 2)} not broken yet ({(neck / price - 1) * 100:+.1f}% away)'
                if _ok(tgt) and tgt > 0:
                    det += f'; measured target ≈ {fmt_num(tgt, 2)} if it breaks'
                add({"name": p["name"], "kind": p["kind"], "detail": det, "ago": ago, "conf": p["conf"],
                     "type": "chart"}, 0.85 if strict else 0.75, ago, 30 if strict else 45, "chart-" + p["kind"],
                    1 if strict else 2)
    except Exception:
        pass
    for osc, lab in ((r_, "RSI"), (ml, "MACD")):
        try:
            seen = set()
            for x in divergences(d, osc, limit=8):
                ago = n - 1 - int(x["i2"])
                reg = x["kind"] in ("reg_bull", "reg_bear")
                # v5.73: regulär ≤ 12 Sitzungen = Stufe 1; regulär ≤ 20 oder versteckt ≤ 12 nur für Platz 2
                if ago > (20 if reg else 12) or ("reg" if reg else "hid") in seen:
                    continue
                seen.add("reg" if reg else "hid")
                nm_, side_ = DIV_KINDS[x["kind"]]
                if reg:
                    pr, ov = ("lower low", "higher low") if side_ == "bull" else ("higher high", "lower high")
                else:
                    pr, ov = ("higher low", "lower low") if side_ == "bull" else ("lower high", "higher high")
                fo = "%.0f" if lab == "RSI" else "%.2f"
                det = (f'price made a {pr} ({fmt_num(x["p1"], 2)} → {fmt_num(x["p2"], 2)}) while {lab} made a {ov} '
                       f'({fo % x["o1"]} → {fo % x["o2"]}), {dt(x["i1"])} → {dt(x["i2"])}'
                       + ("" if reg else " — trend-continuation signal"))
                strict = reg and ago <= 12
                add({"name": f"{nm_} ({lab})", "kind": side_, "detail": det, "ago": ago, "conf": 0.66,
                     "type": "div"}, 0.75 if reg else 0.62, ago, 12 if strict else 20, "div", 1 if strict else 2)
        except Exception:
            pass
    try:
        for cp in candle_patterns(d, lookback=3):
            multi = cp.get("bars", 1) >= 2
            if cp["ago"] > (2 if multi else 1):
                continue                    # Stufe 1: frische Mehr-Kerzen-Muster (Stern, Engulfing …)
            strict = multi and cp["ago"] <= 1
            when = {0: " (today)", 1: " (yesterday)"}.get(cp["ago"], f' ({cp["ago"]} sessions ago)')
            add({"name": f'{cp["name"]} candle', "kind": cp["kind"],
                 "detail": (f'{cp["bars"]}-candle' if multi else "single-candle") + f' pattern completed {dt(cp["i"])}'
                           + when,
                 "ago": cp["ago"], "conf": 0.55, "type": "candle"}, 0.7 if multi else 0.58, cp["ago"] * 2,
                2 if strict else 4, "candle", 1 if strict else 2)
    except Exception:
        pass
    if cross_ago is not None and cross_ago <= 30 and golden is not None:
        v50, v200 = _last(s50), _last(s200)
        add({"name": "Golden cross" if golden else "Death cross", "kind": "bull" if golden else "bear",
             "detail": f'SMA 50 crossed {"above" if golden else "below"} SMA 200 {cross_ago} sessions ago '
                       f'(now {fmt_num(v50, 2)} vs {fmt_num(v200, 2)})',
             "ago": int(cross_ago), "conf": 0.62, "type": "cross"}, 0.8, cross_ago, 15 if cross_ago <= 15 else 30,
            "cross", 1 if cross_ago <= 15 else 2)
    if retest and retest.get("status") == "held" and retest.get("rt") is not None:
        ago = n - 1 - int(retest["rt"])
        if ago <= 40:
            up = retest.get("dir") == "up"
            add({"name": "Breakout and retest" if up else "Breakdown and retest", "kind": "bull" if up else "bear",
                 "detail": f'{"broke above" if up else "fell below"} {fmt_num(retest["lo"], 2)}–{fmt_num(retest["hi"], 2)}'
                           + (f' on {dt(retest["b"])}' if retest.get("b") is not None else "")
                           + f', came back to the zone on {dt(retest["rt"])} and '
                           + ("held — old resistance now support" if up else "was rejected — old support now resistance"),
                 "ago": ago, "conf": 0.64, "type": "retest"}, 0.9, ago, 20 if ago <= 20 else 40, "retest",
                1 if ago <= 20 else 2)
    cands.sort(key=lambda x: (-x["score"], x["ago"]))
    out, fams = [], set()
    for x in cands:                     # Platz 1 (und 2): nur Stufe 1 mit voller Mindest-Punktzahl
        if x["tier"] != 1 or x["score"] < _PAT_MIN or x["fam"] in fams:
            continue
        fams.add(x["fam"])
        out.append(x)
        if len(out) >= int(max_n):
            break
    if out and len(out) < int(max_n):   # v5.73 (Besitzer): zweites passendes Muster, wenn es eines gibt
        for x in cands:
            if x in out or x["fam"] in fams or x["score"] < _PAT_MIN2:
                continue
            fams.add(x["fam"])
            out.append(x)
            if len(out) >= int(max_n):
                break
    return [{k: v for k, v in x.items() if k not in ("fam", "tier")} for x in out]


_PAT_MIN = 0.36     # v5.71: Mindest-Punktzahl für „Patterns spotted“ (darunter wird nichts gezeigt)
_PAT_MIN2 = 0.24    # v5.73: Mindest-Punktzahl für ein zweites Muster neben einem starken ersten


def chart_read(df, bench=None):
    """v5.67: technisches Bild für den Stock Brief aus Tageskerzen — Trend (SMA 50 / 200, Kreuzungen, höhere Tiefs),
    Momentum (RSI, MACD, Divergenz), Zonen (Unterstützung / Widerstand / Retest), Muster, Kurzfassung und ein
    Setup-Check. None bei weniger als 80 Kerzen."""
    if df is None or len(df) < 80:
        return None
    d = df.tail(420).copy()
    try:
        d.index = pd.DatetimeIndex(d.index).tz_localize(None)
    except (TypeError, AttributeError):
        pass
    c = d["Close"].astype(float)
    n = len(c)
    price = float(c.iloc[-1])
    s50, s200 = sma(c, 50), sma(c, 200)
    r_ = rsi(c)
    ml, sg, hist = macd(c)
    a_ = atr(d)
    atr_now = _last(a_)
    v50, v200 = _last(s50), _last(s200)
    rsi_now = _last(r_)
    zones = ranked_sr_zones(d, lookback=300, max_zones=12) or []
    flips = _flip_zones(d, zones, atr_now)
    retest = flips[0] if flips else None
    sup = sorted([z for z in zones if z["hi"] < price], key=lambda z: -z["hi"])
    res = sorted([z for z in zones if z["lo"] > price], key=lambda z: z["lo"])

    def pick(lst, k=2):
        strong = [z for z in lst if not z.get("weak")]
        out_ = (strong or lst)[:k]
        if len(out_) < k:
            out_ += [z for z in lst if z not in out_][:k - len(out_)]
        return out_
    if retest:
        sup = [z for z in sup if not (z["lo"] <= retest["hi"] and z["hi"] >= retest["lo"])]
        res = [z for z in res if not (z["lo"] <= retest["hi"] and z["hi"] >= retest["lo"])]
    S, R = pick(sup), pick(res)
    hi52 = float(d["High"].tail(252).max())
    lo52 = float(d["Low"].tail(252).min())
    levels = []
    for i, z in enumerate(R[::-1]):
        levels.append({"name": f"R{len(R) - i}", "role": "res", "lo": z["lo"], "hi": z["hi"], "touches": z["touches"],
                       "pct": z["pct"], "dist": (z["lo"] / price - 1) * 100})
    if hi52 > price * 1.01 and not any(z["lo"] <= hi52 <= z["hi"] * 1.01 for z in R):
        levels.insert(0, {"name": "52-week high", "role": "res", "lo": hi52, "hi": hi52, "touches": None, "pct": None,
                          "dist": (hi52 / price - 1) * 100})
    levels.append({"name": "Price now", "role": "now", "lo": price, "hi": price, "dist": 0.0})
    mavs = [("SMA 50", v50), ("SMA 200", v200)]
    if retest:
        levels.append({"name": "Retest zone", "role": "retest", "lo": retest["lo"], "hi": retest["hi"],
                       "status": retest["status"], "dist": ((retest["hi"] if retest["dir"] == "up" else retest["lo"])
                                                            / price - 1) * 100})
    for i, z in enumerate(S):
        levels.append({"name": f"S{i + 1}", "role": "sup", "lo": z["lo"], "hi": z["hi"], "touches": z["touches"],
                       "pct": z["pct"], "dist": (z["hi"] / price - 1) * 100})
    for nm_, v in mavs:
        if _ok(v):
            levels.append({"name": nm_, "role": "ma", "lo": v, "hi": v, "dist": (v / price - 1) * 100})
    levels.sort(key=lambda x: -x["hi"])
    # Trend
    up200, up50 = (_ok(v200) and price > v200), (_ok(v50) and price > v50)
    cross_ago, golden = None, None
    if _ok(v50) and _ok(v200):
        diff = (s50 - s200).dropna()
        sgn = np.sign(diff.to_numpy())
        ch = np.where(sgn[1:] != sgn[:-1])[0]
        golden = bool(sgn[-1] > 0)
        if len(ch):
            cross_ago = int(len(sgn) - 1 - (ch[-1] + 1))
    if up200 and golden:
        trend = "Uptrend"
    elif (not up200) and golden is False and _ok(v200):
        trend = "Downtrend"
    else:
        trend = "Sideways"
    _, plo = pivot_points(d["Low"], 5, 5)
    hl = [float(d["Low"].iloc[i]) for i in plo[-3:]]
    higher_lows = len(hl) == 3 and hl[0] < hl[1] < hl[2]
    lower_highs = False
    phi, _ = pivot_points(d["High"], 5, 5)
    hh_ = [float(d["High"].iloc[i]) for i in phi[-3:]]
    if len(hh_) == 3 and hh_[0] > hh_[1] > hh_[2]:
        lower_highs = True
    # MACD
    mv, sv = float(ml.iloc[-1]), float(sg.iloc[-1])
    sgn_m = np.sign((ml - sg).dropna().to_numpy())
    chm = np.where(sgn_m[1:] != sgn_m[:-1])[0]
    m_ago = int(len(sgn_m) - 1 - (chm[-1] + 1)) if len(chm) else None
    m_dir = "up" if mv > sv else "down"
    h_ = hist.dropna()
    rising = len(h_) >= 3 and float(h_.iloc[-1]) > float(h_.iloc[-2]) > float(h_.iloc[-3])
    # RSI
    rmax = float(r_.tail(40).max()) if len(r_.dropna()) else NAN
    rlab = ("Overbought" if rsi_now >= 70 else "Strong" if rsi_now >= 55 else "Neutral" if rsi_now >= 45
            else "Weak" if rsi_now > 30 else "Oversold") if _ok(rsi_now) else ""
    if _ok(rsi_now) and rsi_now >= 55 and mv > sv:
        mom = "Strong"
    elif mv < sv and _ok(rsi_now) and rsi_now >= 45 and trend == "Uptrend":
        mom = "Cooling"
    elif mv < sv and _ok(rsi_now) and rsi_now < 45:
        mom = "Weak"
    elif mv > sv and _ok(rsi_now) and rsi_now < 55:
        mom = "Recovering"
    else:
        mom = "Neutral"
    # Divergenz, Muster
    dv = None
    try:
        for x in divergences(d, r_, limit=6):
            if x["i2"] >= n - 30 and x["kind"] in ("reg_bear", "reg_bull"):
                dv = dict(x, name=DIV_KINDS[x["kind"]][0], side=DIV_KINDS[x["kind"]][1])
                break
    except Exception:
        dv = None
    # v5.71: ein Muster gilt nur, wenn es die Auswahl der stärksten (_brief_patterns) besteht — auch für die Kurzfassung
    patterns = _brief_patterns(d, r_, ml, s50, s200, cross_ago, golden, retest, price)
    top_ = patterns[0] if patterns else None
    pat = ({"name": top_["name"], "kind": top_["kind"], "note": top_["detail"], "conf": top_["conf"]}
           if top_ and top_["type"] == "chart" else None)
    # Relative Stärke, Volumen
    rs = NAN
    if bench is not None and len(bench) > 70:
        try:
            b_ = _naive(bench["Close"].astype(float)).reindex(c.index, method="ffill")
            rs = (price / float(c.iloc[-64]) - 1) * 100 - (float(b_.iloc[-1]) / float(b_.iloc[-64]) - 1) * 100
        except Exception:
            rs = NAN
    vol = pd.to_numeric(d["Volume"], errors="coerce")
    vr = float(vol.tail(5).mean() / vol.tail(50).mean()) if float(vol.tail(50).mean() or 0) > 0 else NAN
    # Kurzfassung (drei bis vier Sätze)
    lines = []
    if trend == "Uptrend":
        lines.append("Uptrend intact: price above the 50- and 200-day averages"
                     + (f", golden cross {max(1, round(cross_ago / 5))} weeks ago." if cross_ago is not None
                        and cross_ago <= 130 else "."))
    elif trend == "Downtrend":
        lines.append("Downtrend: price below the 200-day average and the 50-day under the 200-day"
                     + (f" (death cross {max(1, round(cross_ago / 5))} weeks ago)." if cross_ago is not None
                        and cross_ago <= 130 else "."))
    else:
        lines.append("No clear trend: " + ("above" if up200 else "below") + " the 200-day average, "
                     + ("above" if up50 else "below") + " the 50-day.")
    if R:
        z = R[0]
        lines.append(f"Next resistance {z['lo']:.2f}–{z['hi']:.2f}" + (f" ({z['touches']} touches)" if z.get("touches")
                                                                         and z["touches"] >= 2 else "") + ".")
    if retest:
        lines.append(f"Retest zone {retest['lo']:.2f}–{retest['hi']:.2f}: old "
                     + ("resistance, now support" if retest["dir"] == "up" else "support, now resistance")
                     + (" — tested and held." if retest["status"] == "held" else " — not tested yet."))
    elif S:
        z = S[0]
        lines.append(f"Nearest support {z['lo']:.2f}–{z['hi']:.2f}.")
    ml_txt = f"Momentum {mom.lower()}: RSI {rsi_now:.0f}" if _ok(rsi_now) else f"Momentum {mom.lower()}"
    if m_ago is not None and m_ago <= 15:
        ml_txt += f", MACD crossed {m_dir} {'today' if m_ago == 0 else str(m_ago) + ' days ago'}"
    if dv:
        ml_txt += f" — {dv['name'].lower()}"
    lines.append(ml_txt + ".")
    if top_:
        side_ = {"bull": "bullish", "bear": "bearish"}.get(top_["kind"], "neutral")
        when_ = "today" if top_["ago"] == 0 else f"{top_['ago']} sessions ago"
        lines.append(f"Pattern: {top_['name'].lower()} ({side_}, {when_}).")
    # Setup-Check (Bildung, keine Empfehlung)
    zone_ = retest if (retest and retest["dir"] == "up") else (S[0] if S else None)
    in_zone = bool(zone_ and _ok(atr_now) and zone_["lo"] <= price <= zone_["hi"] + 0.75 * atr_now)
    rsi_reset = _ok(rsi_now) and 38 <= rsi_now <= 55
    tgt = R[0]["lo"] if R else (hi52 if hi52 > price * 1.02 else NAN)
    stop = (zone_["lo"] - 0.5 * atr_now) if (zone_ and _ok(atr_now)) else NAN
    rr = (tgt - price) / (price - stop) if (_ok(tgt) and _ok(stop) and price > stop) else NAN
    items = [(trend == "Uptrend", "Trend up"),
             (in_zone, f"Pullback into a zone ({zone_['lo']:.2f}–{zone_['hi']:.2f})" if zone_ else "Pullback into a zone"),
             (rsi_reset, f"RSI reset to 38–55 (now {rsi_now:.0f})" if _ok(rsi_now) else "RSI reset"),
             (_ok(rr) and rr >= 2, f"Reward / risk ≥ 2 ({rr:.1f} at today's price)" if _ok(rr) else "Reward / risk ≥ 2")]
    if trend == "Downtrend":
        status, note = "Avoid", "Downtrend — the rules skip long setups until price is back above the 200-day average."
    elif all(ok for ok, _ in items):
        status, note = "Setup ready", "All checks pass at today's price."
    else:
        status = "Wait"
        note = (f"The rules would wait for a hold of {zone_['lo']:.2f}–{zone_['hi']:.2f}"
                + (" with MACD turning back up." if mv < sv else ".")) if zone_ else "The rules would wait for a clear zone."
    checks = [(up200 and up50, "Price above SMA 50 and SMA 200"), (bool(golden), "Golden cross (SMA 50 over 200)"),
              (higher_lows, "Higher lows" + (": " + " → ".join(f"{x:.0f}" for x in hl) if len(hl) == 3 else "")),
              (mv > sv, "MACD above its signal"), (not (dv and dv["side"] == "bear") and not lower_highs,
                                                   "No bearish divergence or lower highs")]
    return {"price": price, "atr": atr_now, "atr_pct": atr_now / price * 100 if _ok(atr_now) else NAN,
            "sma50": v50, "sma200": v200, "rsi": rsi_now, "rsi_max40": rmax, "rsi_lbl": rlab, "mom": mom,
            "macd": {"line": mv, "sig": sv, "hist": mv - sv, "dir": m_dir, "ago": m_ago, "above0": mv > 0,
                     "rising": bool(rising)},
            "trend": {"label": trend, "above50": up50, "above200": up200, "golden": golden, "cross_ago": cross_ago,
                      "higher_lows": higher_lows, "lows": hl},
            "zones": zones, "S": S, "R": R, "retest": retest, "levels": levels, "hi52": hi52, "lo52": lo52,
            "div": dv, "pattern": pat, "patterns": patterns, "rs": rs, "vol_ratio": vr, "lines": lines, "checks": checks,
            "setup": {"status": status, "items": items, "note": note, "rr": rr, "stop": stop, "target": tgt},
            "series": {"sma50": s50, "sma200": s200, "rsi": r_, "macd": ml, "sig": sg, "hist": hist}}


# ---------------------------------------------------------------- Kurzfassung, Bull / Bear
def brief_focus(tech, ei=None, news=None, si=None, price=None):
    """v5.72 (Besitzer: „Fire“-Reihe): höchstens vier prägnante, gerade aktuelle Signalpunkte — nur, was die Daten
    zeigen (frisches Muster, RSI-Extrem, Nähe zum 52-Wochen-Hoch / -Tief, Bericht in Kürze, Volumen- / Nachrichten-
    schub, hohe Leerverkaufsquote, frischer MACD-Wechsel). [(Text, tone bull|bear|neutral)], wichtigstes zuerst."""
    out = []
    nx = (ei or {}).get("next") or {}
    if nx.get("days") is not None and 0 <= nx["days"] <= 21:
        out.append(("Earnings " + ("today" if nx["days"] == 0 else "tomorrow" if nx["days"] == 1
                                   else f"in {nx['days']} days"), "neutral"))
    if tech:
        pats = tech.get("patterns") or []
        if pats:
            p = pats[0]
            out.append((f"{p['name']} " + ("today" if p["ago"] == 0 else f"{p['ago']}d ago"), p["kind"]))
        r = tech.get("rsi")
        if _ok(r) and r >= 70:
            out.append((f"RSI {r:.0f} — overbought", "bear"))
        elif _ok(r) and r <= 30:
            out.append((f"RSI {r:.0f} — oversold", "bull"))
        px, hi, lo = tech.get("price"), tech.get("hi52"), tech.get("lo52")
        if _ok(px) and _ok(hi) and hi > 0 and px >= hi * 0.97:
            out.append(("New 52-week high" if px >= hi * 0.999 else f"{(1 - px / hi) * 100:.1f}% below the 52-week high",
                        "bull"))
        elif _ok(px) and _ok(lo) and lo > 0 and px <= lo * 1.05:
            out.append((f"{(px / lo - 1) * 100:.1f}% above the 52-week low", "bear"))
        vr = tech.get("vol_ratio")
        if _ok(vr) and vr >= 1.8:
            out.append((f"Volume {vr:.1f}× normal", "neutral"))
        m = tech.get("macd") or {}
        if m.get("ago") is not None and m["ago"] <= 2:
            out.append(("MACD just turned " + ("up" if m.get("dir") == "up" else "down"),
                        "bull" if m.get("dir") == "up" else "bear"))
    vel = (news or {}).get("velocity")
    if _ok(vel) and vel >= 2:
        out.append((f"News flow {vel:.1f}× the usual pace", "neutral"))
    try:
        rows = (si or {}).get("rows") or []
        fl = float((si or {}).get("float") or 0)
        if rows and fl > 0:
            sp = float(rows[-1].get("shares") or 0) / fl * 100
            if sp >= 10:
                out.append((f"Short interest {sp:.0f}% of float", "neutral"))
    except (TypeError, ValueError):
        pass
    return out[:4]


def brief_horizon(tech, traits, grades=None, an=None, ei=None, fair=None, price=None):
    """v5.72 (Besitzer: Zukunft / mittelfristig / langfristig): je Zeitraum, was die Daten heute zeigen — kurz (Chart),
    mittel (Bericht, Analystenziel, Schätzungen, fairer Wert), lang (Burggraben, Wachstum, Marge, Bilanz). Keine
    Prognose. [{key, label, span, lean, points}] — lean: positive | negative | mixed."""
    out = []

    def lean(pos, neg):
        return "positive" if pos > neg else "negative" if neg > pos else "mixed"
    if tech:
        tl, mom = tech["trend"]["label"], tech.get("mom") or "Neutral"
        pts = [f"{tl}, momentum {mom.lower()}"]
        if tech.get("R"):
            z = tech["R"][0]
            pts.append(f"resistance {fmt_num(z['lo'], 2)}–{fmt_num(z['hi'], 2)}")
        z2 = tech.get("retest") or (tech["S"][0] if tech.get("S") else None)
        if z2:
            pts.append(f"support {fmt_num(z2['lo'], 2)}–{fmt_num(z2['hi'], 2)}")
        pos = (tl == "Uptrend") + (mom in ("Strong", "Recovering"))
        neg = (tl == "Downtrend") + (mom in ("Weak", "Cooling"))
        out.append({"key": "short", "label": "Short term", "span": "days to weeks · chart", "lean": lean(pos, neg),
                    "points": pts})
    pts, pos, neg = [], 0, 0
    nx = (ei or {}).get("next") or {}
    if nx.get("date") is not None and nx.get("days") is not None and 0 <= nx["days"] <= 120:
        pts.append(f"next report {pd.Timestamp(nx['date']):%b %d}" + ("" if nx.get("confirmed") else " (expected)"))
    tm = (an or {}).get("target_mean")
    if _ok(tm) and _ok(price) and price > 0 and int((an or {}).get("n") or 0) >= 1:
        up = (tm / price - 1) * 100
        pts.append(f"analyst target {fmt_num(tm, 2)} ({up:+.0f}%)")
        pos += up >= 10
        neg += up <= -5
    for r in (grades or {}).get("rows") or []:
        g = r["grades"][0]
        if r.get("key") == "rev" and g:
            pts.append("estimates " + ("rising" if g[0] in "AB" else "falling" if g[0] in "DF" else "steady"))
            pos += g[0] in "AB"
            neg += g[0] in "DF"
    if fair and _ok(fair.get("fair")) and _ok(price) and price > 0:
        fu = (fair["fair"] / price - 1) * 100
        pts.append(f"blended fair value {fmt_num(fair['fair'], 2)} ({fu:+.0f}%)")
        pos += fu >= 10
        neg += fu <= -10
    if pts:
        out.append({"key": "mid", "label": "Medium term", "span": "3–12 months · reports & estimates",
                    "lean": lean(pos, neg), "points": pts})
    pts, pos, neg = [], 0, 0
    for t in traits or []:
        if t["key"] in ("moat", "growth", "profit", "balance"):
            v = t["verdict"]
            pts.append({"moat": f"{v.lower()} moat" if v != "None visible" else "no visible moat",
                        "growth": f"{v.lower()} growth", "profit": f"{v.lower()} margins",
                        "balance": v.lower()}.get(t["key"], v.lower()))
            pos += t["tone"] == "good"
            neg += t["tone"] == "warn"
    if pts:
        out.append({"key": "long", "label": "Long term", "span": "years · business quality", "lean": lean(pos, neg),
                    "points": pts})
    return out


def brief_bull_bear(traits, tech, grades=None, news_mood=None, insiders=None):
    """Drei Punkte je Seite aus den Eigenschaften und dem Chart (nur, was die Daten zeigen)."""
    bull, bear = [], []
    for t in (traits or []):
        k, v = t["key"], t["verdict"]
        txt = {"moat": f"{v} moat" if v != "None visible" else "No moat visible in the numbers",
               "growth": f"{v} growth" if v != "Shrinking" else "Sales are shrinking",
               "profit": f"{v} margins" if v != "Loss-making" else "Not profitable yet",
               "valuation": t["text"].split(",")[0].rstrip("."),
               "balance": {"Net cash": "Net cash balance sheet", "Low debt": "Little debt",
                           "High debt": "High debt"}.get(v, f"Balance sheet: {v.lower()}"),
               "dividend": f"Dividend: {v.lower()}", "dilution": "Shares keep getting diluted",
               "cyclical": "Cyclical business", "buyback": "Steady buybacks",
               "volatility": "Bigger swings than the market", "cash": f"Cash conversion: {v.lower()}"}.get(k, f"{t['name']}: {v}")
        if t["tone"] == "good":
            bull.append(txt)
        elif t["tone"] == "warn":
            bear.append(txt)
    if tech:
        if tech["trend"]["label"] == "Uptrend":
            bull.append("Chart: uptrend above the 200-day average")
        elif tech["trend"]["label"] == "Downtrend":
            bear.append("Chart: downtrend below the 200-day average")
        if tech["mom"] in ("Cooling", "Weak"):
            bear.append(f"Momentum {tech['mom'].lower()}")
        elif tech["mom"] == "Strong":
            bull.append("Momentum strong")
        if tech.get("div"):
            (bear if tech["div"]["side"] == "bear" else bull).append(tech["div"]["name"])
    for r in (grades or {}).get("rows") or []:
        g = r["grades"][0]
        if r["key"] == "rev" and g:
            if g[0] in "AB" and g not in ("B-",):
                bull.append("Analysts are raising estimates")
            elif g[0] in "DF":
                bear.append("Analysts are cutting estimates")
    if news_mood in ("Bullish", "Bearish"):
        (bull if news_mood == "Bullish" else bear).append(f"News flow {news_mood.lower()}")
    if insiders and _num_ok(insiders.get("net")) and insiders.get("net"):
        (bull if insiders["net"] > 0 else bear).append("Insiders " + ("buying" if insiders["net"] > 0 else "selling"))
    return bull[:4], bear[:4]
