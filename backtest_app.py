"""Pulse Backtest Lab — eigene Streamlit-App (zweite App auf Streamlit Cloud, gleiches Repo, Hauptdatei backtest_app.py).
Eine App für alle Strategien. Rechnen in btlab/, hier nur Oberfläche.

Speicher: [pulse_store] aus den Secrets (privates Daten-Repo, Ordner 'btlab/') — sonst lokal (nicht dauerhaft).
Optional: [btlab] password_sha256 = "<sha256 des Passworts>" → Passwortabfrage. Daten: Yahoo (lokal: BTLAB_PICKLE)."""
import hashlib
import hmac
import importlib
import json
import math
import os
import re
import sys
import threading
import time

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

# v1.4: Streamlit Cloud bir push'tan sonra yalnız bu dosyayı yeniden çalıştırır, btlab modülleri bellekte eski kalır.
# Sürüm değiştiyse btlab'ı burada yeniden yükle — reboot gerekmez (reboot sunucudaki yerel kayıtları siler).
_BTLAB_MODS = ("btlab", "btlab.config", "btlab.data", "btlab.usmarket", "btlab.coins", "btlab.universe", "btlab.earnings",
               "btlab.exits", "btlab.metrics", "btlab.regime",
               "btlab.store", "btlab.filters", "btlab.bases", "btlab.strategies", "btlab.paper", "btlab.public", "btlab.traders", "btlab.own", "btlab.fib",
               "btlab.checks", "btlab.sim",
               "btlab.chartdata", "btlab.cli")


def _btlab_hot_reload():
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(here, "btlab", "__init__.py"), encoding="utf-8") as fh:
            m = re.search(r'BTLAB_VERSION\s*=\s*"([^"]+)"', fh.read())
        pkg = sys.modules.get("btlab")
        if not m or pkg is None or getattr(pkg, "BTLAB_VERSION", None) == m.group(1):
            return
        lock = sys.__dict__.setdefault("_btlab_reload_lock", threading.Lock())
        with lock:
            if getattr(sys.modules.get("btlab"), "BTLAB_VERSION", None) == m.group(1):
                return
            # v3.2.1: ein Modul, das in der Liste fehlt, blieb sonst in der alten Fassung (bases → 0 Signale) → zuerst neu laden
            rest = tuple(x for x in list(sys.modules) if x.startswith("btlab.") and x not in _BTLAB_MODS)
            for name in rest + _BTLAB_MODS[1:] + _BTLAB_MODS[:1]:      # paket en son: sürüm ancak hepsi yüklenince değişir
                mod = sys.modules.get(name)
                if mod is not None:
                    importlib.reload(mod)
    except Exception:
        pass


_btlab_hot_reload()

from btlab import BTLAB_VERSION  # noqa: E402
from btlab import chartdata as CDT
from btlab import config as C
from btlab import data as D
from btlab import earnings as ern
from btlab import fib as fib_mod
from btlab import own as own_mod
from btlab import public as pub
from btlab import sim
from btlab import store as S
from btlab import traders as trd

st.set_page_config(page_title="Pulse Backtest Lab", page_icon="🧪", layout="wide")
ss = st.session_state

CSS = """<style>
.block-container{padding-top:1.4rem;max-width:1500px}
[data-baseweb="select"]>div,[data-baseweb="select"] input,[data-testid="stSelectbox"] input{cursor:pointer !important}
[data-baseweb="select"] input,[data-testid="stSelectbox"] input{caret-color:transparent !important;user-select:none}
.bt-h{font-size:1.65rem;font-weight:700;letter-spacing:-.01em;margin:0;line-height:1.25}
.bt-sub{color:#9AA3AF;font-size:.86rem;margin:.1rem 0 1rem}
.bt-card{background:#111317;border:1px solid #1F232A;border-radius:14px;padding:12px 14px;margin-bottom:10px}
.bt-badge{display:inline-block;border-radius:999px;padding:2px 10px;margin:2px 6px 2px 0;font-size:.8rem;
  border:1px solid #2A2F37}
.ok{color:#3DDC97;border-color:#1E5A43}.bad{color:#FF6B6B;border-color:#6A2A2A}.warn{color:#F5B544;border-color:#5C4718}
.bt-k{color:#9AA3AF;font-size:.78rem}.bt-v{font-size:1.15rem;font-weight:650}
.bt-mut{color:#9AA3AF;font-size:.85rem}
table.bt{border-collapse:collapse;width:100%;font-size:.9rem}
table.bt th{color:#9AA3AF;font-weight:600;text-align:right;padding:6px 10px;border-bottom:1px solid #1F232A}
table.bt th:first-child,table.bt td:first-child{text-align:left}
table.bt td{text-align:right;padding:6px 10px;border-bottom:1px solid #16191E}
.pos{color:#3DDC97}.neg{color:#FF6B6B}
</style>"""

RO_JS = """<script>
(function(){
  try {
    var D = window.parent.document;
    if (!D || D.getElementById('btlab-ro-js')) return;
    var s = D.createElement('script');
    s.id = 'btlab-ro-js';
    s.textContent = '(' + function(){
      var D = document, t = null;
      function fix(){
        t = null;
        var l = D.querySelectorAll('[data-baseweb="select"] input, [data-testid="stSelectbox"] input');
        for (var i = 0; i < l.length; i++) {
          if (!l[i].readOnly) l[i].readOnly = true;
          if (l[i].getAttribute('inputmode') !== 'none') l[i].setAttribute('inputmode', 'none');
        }
      }
      fix();
      new MutationObserver(function(){ if (!t) t = setTimeout(fix, 40); }).observe(D.body, {childList: true, subtree: true});
    } + ')();';
    D.head.appendChild(s);
  } catch (e) {}
})();
</script>"""

METRIC_ROWS = [("total_return", "Total return", "{:+.1f} %"), ("cagr", "CAGR", "{:+.1f} %"),
               ("max_drawdown", "Max drawdown", "{:.1f} %"), ("sharpe", "Sharpe ratio", "{:.2f}"),
               ("sortino", "Sortino ratio", "{:.2f}"), ("win_rate", "Win rate", "{:.1f} %"),
               ("profit_factor", "Profit factor", "{:.2f}"), ("avg_days", "Avg. trade duration", "{:.1f} days"),
               ("trades", "Total number of trades", "{:,.0f}"),
               ("skipped", "Signals skipped (no room in the account)", "{:,.0f}"),
               ("avg_r", "Avg. result per trade", "{:+.2f} R"),
               ("pnl", "P/L at the amount per trade", "{:+,.0f} $")]
OPTIONAL_ROWS = {"skipped"}     # v1.4: yalnız risk modelinde bir sinyal yer bulamadıysa gösterilir
DELTA_FMT = {"total_return": "{:+.1f} pts", "cagr": "{:+.1f} pts", "max_drawdown": "{:+.1f} pts", "sharpe": "{:+.2f}",
             "sortino": "{:+.2f}", "win_rate": "{:+.1f} pts", "profit_factor": "{:+.2f}", "avg_days": "{:+.1f} days",
             "trades": "{:+,.0f}", "avg_r": "{:+.2f} R", "pnl": "{:+,.0f} $"}
TRADE_VIEW = {"ticker": "Ticker", "entry_date": "Entry date", "entry_time": "Entry time", "entry_price": "Entry price",
              "entry_reason": "Entry reason", "exit_date": "Exit date", "exit_time": "Exit time", "exit_price": "Exit price",
              "exit_reason": "Exit reason", "pnl": "P/L $", "pnl_pct": "P/L %", "r_mult": "R", "days": "Days",
              "setup": "Setup", "qty": "Qty", "stop": "Initial stop", "reg_trend": "Trend (SMA200)",
              "reg_expost": "Phase (ex post)", "reg_vol": "Volatility", "vix": "VIX / vola", "reg_breadth": "Breadth",
              "reg_chop": "Chop", "reg_stock": "Stock vs SMA200", "gap_exit": "Gap through stop", "mae_pct": "MAE %",
              "mfe_pct": "MFE %", "period": "Period", "signal_date": "Signal date", "taken": "Taken by the account",
              "mom_63": "Momentum 63 d %", "rel_vol": "Rel. volume", "vol_entry": "Volatility at entry % p.a."}


# ---------------------------------------------------------------- Speicher, Daten, Zugang
def _secret(section):
    try:
        return dict(st.secrets[section])
    except Exception:
        return {}


LOCAL_ROOT = os.environ.get("BTLAB_STORE", ".btlab_runs")


def get_store():
    """v1.4: önbellek anahtarı secrets'a bağlı — [pulse_store] sonradan eklenince reboot olmadan GitHub'a geçer."""
    s = _secret("pulse_store")
    return _store_for(str(s.get("repo") or ""), str(s.get("branch") or ""), bool(s.get("token")), BTLAB_VERSION)


@st.cache_resource
def _store_for(repo, branch, has_token, _ver):
    if repo and has_token:
        return S.GitHubStore(repo, _secret("pulse_store")["token"], branch, "btlab")
    return S.LocalStore(LOCAL_ROOT)


@st.cache_data(ttl=300, show_spinner=False)
def _pending_local(where, nonce):
    """Bu sunucuda yerel kalmış, data repo'da henüz olmayan çalıştırmalar (GitHub kaydı açıkken)."""
    store = get_store()
    if getattr(store, "kind", "") != "github" or not os.path.exists(os.path.join(LOCAL_ROOT, "ledger.csv")):
        return []
    try:
        return S.pending_runs(S.LocalStore(LOCAL_ROOT), store)
    except Exception:
        return []


def local_copy_box():
    """Yerel çalıştırmaları data repo'ya kopyalama kutusu (secrets eklendikten sonra, reboot'tan önce)."""
    p = os.path.join(LOCAL_ROOT, "ledger.csv")
    nonce = os.path.getmtime(p) if os.path.exists(p) else 0
    todo = _pending_local(get_store().where(), (nonce, ss.get("copy_nonce", 0)))
    if not todo:
        return
    st.warning(f"{len(todo)} run(s) are still only on this Streamlit server and are lost at the next restart.")
    if st.button(f"Copy {len(todo)} run(s) to the data repo", key="copy_local", width="stretch"):
        bar = st.progress(0.0, text="Copying …")
        try:
            n = S.copy_runs(S.LocalStore(LOCAL_ROOT), get_store(), todo,
                            lambda f, rid: bar.progress(min(1.0, f), text=f"Copying {rid}"))
            ss["copy_nonce"] = ss.get("copy_nonce", 0) + 1
            st.cache_data.clear()
            st.success(f"{n} run(s) copied to {get_store().where()}.")
        except Exception as e:
            st.error(f"Copy stopped: {e}")


@st.cache_resource
def _price_box():
    """v2.2: ein gemeinsamer Kursspeicher statt mehrerer Kopien je Aktienliste (st.cache_data legte für jede neue Liste alles
    noch einmal ab — nach vielen Läufen war der Speicher der Cloud-App voll, sie startete neu und verlor die Läufe)."""
    return {"lock": threading.RLock(), "1d": None, "intra": None}


BOX_TTL, BOX_MAX = 6 * 3600, 1000


def _boxed(slot, tag, tickers, start, end, fetch):
    """Kurse je Aktie aus dem Speicher; nur fehlende werden geladen. Ein Slot hält genau einen Stand (tag, Ende)."""
    st_, box = pd.Timestamp(start), _price_box()
    with box["lock"]:
        b = box[slot]
        fits = b is not None and b["tag"] == (tag, str(end)) and time.time() - b["t"] < BOX_TTL
        if fits and st_ < b["start"]:
            fits = False
        if not fits and b is not None and len(tickers) < 20 and time.time() - b["t"] < BOX_TTL:
            return fetch(list(tickers), start, end)            # einzelner Chart mit anderem Zeitraum: Speicher behalten
        if not fits:
            b = box[slot] = {"tag": (tag, str(end)), "t": time.time(), "start": st_, "d": {}, "none": set(), "used": {}}
        miss = [t for t in tickers if t not in b["d"] and t not in b["none"]]
        if miss:
            got, used = fetch(miss, b["start"], end)
            b["d"].update(got)
            b["used"].update(used)
            b["none"].update(t for t in miss if t not in got)
            keep = set(tickers)
            for t in [t for t in b["d"] if t not in keep][:max(0, len(b["d"]) - BOX_MAX)]:
                b["d"].pop(t)
        out = {}
        for t in tickers:
            df = b["d"].get(t)
            if df is not None:
                df = df if st_ <= b["start"] else df[df.index >= st_]
                if len(df):
                    out[t] = df
        return out, {t: b["used"][t] for t in tickers if t in b["used"]}


class CachedYahoo(D.YahooSource):
    def load(self, tickers, start, end, progress=None):
        if progress:
            progress(0.1, f"Prices for {len(tickers)} symbols (Yahoo)")
        ask = sorted(set(tickers))
        out, _ = _boxed("1d", "1d", ask, pd.Timestamp(start).normalize(), pd.Timestamp(end).date(),
                        lambda t, a, b: (D.YahooSource().load(t, a, b), {}))
        if progress:
            progress(1.0, f"Prices loaded ({len(out)} symbols)")
        return out


def get_source():
    p = os.environ.get("BTLAB_PICKLE")
    if p and os.path.exists(p):
        return D.PickleSource(p)
    return CachedYahoo()


def _intraday(tickers, start, end, tf):
    src = D.IntradaySource()
    return src.load(list(tickers), start, end, tf), dict(src.used)


class CachedIntraday:
    """v1.6: gün içi mumlar (Bitstamp → Binance → Yahoo), 6 saat önbellekte — aynı gün tekrar indirilmez."""
    name = "intraday"

    def __init__(self):
        self.used = {}

    def load(self, tickers, start, end, tf, progress=None):
        if progress:
            progress(0.05, f"{D.TF_LABEL.get(tf, tf).capitalize()} candles for {len(tickers)} symbol(s) — the first "
                           "download can take a minute")
        out, used = _boxed("intra", tf, sorted(set(tickers)), pd.Timestamp(start).normalize(), pd.Timestamp(end).date(),
                           lambda t, a, b: _intraday(t, a, b, tf))
        self.used.update(used)
        if progress:
            progress(1.0, f"Candles loaded ({', '.join(f'{k}: {v}' for k, v in used.items()) or 'none'})")
        return out

    def label(self):
        srcs = sorted(set(self.used.values()))
        return " + ".join(srcs) if srcs else "none"


@st.cache_data(ttl=24 * 3600, max_entries=1500, show_spinner=False)
def _earn_dates(sym, start):
    src = _earn_src(start)
    return src.dates(sym), src.used.get(sym)


@st.cache_resource(ttl=6 * 3600, max_entries=4, show_spinner=False)
def _earn_src(start):
    return ern.EarningsSource(start)


class CachedEarnings:
    """v2.1: Bilanztermine (SEC → Yahoo), je Aktie 24 Stunden im Speicher; Fehlschläge werden nicht gemerkt."""

    def __init__(self, start):
        self.start, self.used = start, {}

    def dates(self, sym):
        r, src = _earn_dates(sym, self.start)
        if not r:
            _earn_dates.clear(sym, self.start)
            return None
        self.used[sym] = src
        return r


def get_earnings(cfg):
    if not ern.active(cfg):
        return None
    if os.environ.get("BTLAB_EARN"):
        return ern.default_source()
    y = pd.Timestamp.today().year - int(cfg["years"]) - 1
    return CachedEarnings(f"{y}-01-01")


def get_intraday():
    p = os.environ.get("BTLAB_INTRA_PICKLE")
    if p and os.path.exists(p):
        return D.PickleIntraday(p)
    return CachedIntraday()


def gate():
    want = _secret("btlab").get("password_sha256", "")
    if not want or ss.get("bt_auth"):
        return True
    st.markdown('<div class="bt-h">🧪 Pulse Backtest Lab</div>', unsafe_allow_html=True)
    pw = st.text_input("Password", type="password")
    if pw:
        if hmac.compare_digest(hashlib.sha256(pw.encode()).hexdigest(), str(want).lower()):
            ss.bt_auth = True
            st.rerun()
        st.error("Wrong password")
    return False


# ---------------------------------------------------------------- Formatierung
def fmt(v, f="{:.2f}"):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return "–"
    if v != v:
        return "–"
    if math.isinf(v) or abs(v) >= 1e8:
        return "∞"
    return f.format(v)


def cls(v, good_up=True):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return ""
    if v != v or v == 0:
        return ""
    return "pos" if (v > 0) == good_up else "neg"


def badge(ok, text, warn=False):
    c = "ok" if ok else ("warn" if warn else "bad")
    icon = "✓" if ok else ("!" if warn else "✗")
    return f'<span class="bt-badge {c}">{icon} {text}</span>'


# ---------------------------------------------------------------- Formular
def _opt(label, options, labels, cur, key, help=None):
    keys = list(options)
    idx = keys.index(cur) if cur in keys else 0
    return st.selectbox(label, keys, index=idx, format_func=lambda k: labels.get(k, str(k)) if isinstance(labels, dict)
                        else str(k), key=key, help=help or None)


def _decimals(step):
    t = f"{step:.6f}".rstrip("0").rstrip(".")
    return len(t.split(".")[1]) if "." in t else 0


def group_inputs(spec, cur, crypto, prefix, fv, preset=None):
    """Bir ayar grubunun alanları: seçimler tıklamalı liste, sayılar serbest giriş (sınırlar içinde). Bir alan yalnız
    etkiliyken görünür (ör. VIX eşiği yalnız VIX filtresi açıkken)."""
    vals, sec = dict(preset or {}), None
    for f in spec:
        if f["key"] in (preset or {}):
            continue
        if "fix" in f:                                   # v3.1: fest eingebaut, kein Feld
            vals[f["key"]] = f["fix"]
            continue
        if not C.visible(f, vals, crypto):
            vals[f["key"]] = f["default"]
            continue
        if f.get("sec") and f["sec"] != sec:             # v2.0: Zwischenüberschriften (Chart view, Scan, Setup, …)
            sec = f["sec"]
            st.markdown(f"**{sec}**")
        v = cur.get(f["key"], f["default"])
        key = f"w_{prefix}_{f['key']}_{fv}"
        if f["type"] == "choice":
            vals[f["key"]] = _opt(f["label"], list(f["opts"]), f["opts"], v, key, f.get("help"))
        elif f["type"] == "int":
            vals[f["key"]] = int(st.number_input(f["label"], min_value=int(f["min"]), max_value=int(f["max"]),
                                                 value=int(min(max(int(v), f["min"]), f["max"])), step=int(f["step"]),
                                                 key=key, help=f.get("help") or None))
        else:
            d = _decimals(f["step"])
            vals[f["key"]] = float(st.number_input(f["label"], min_value=float(f["min"]), max_value=float(f["max"]),
                                                   value=float(min(max(float(v), f["min"]), f["max"])),
                                                   step=float(f["step"]), format=f"%.{d}f", key=key,
                                                   help=f.get("help") or None))
    return vals


def _tmpl(rec):
    """v2.5: Vorlage für das Formular. Läufe vor v2.5 kannten den starken Ausbruch nicht als Standard → hier eingeschaltet."""
    old = [int(x) for x in re.findall(r"\d+", str(rec.get("btlab_version") or "0"))[:2]] < [2, 5]
    cfg = C.strong_bo(rec["cfg"]) if old else rec["cfg"]
    ss.strong_on = old and cfg != C.normalize(rec["cfg"])
    return cfg


def form(ledger):
    fv = ss.setdefault("fv", 0)
    cur = C.normalize(ss.get("form_cfg") or C.default_cfg())
    sb = st.sidebar
    with sb:
        st.markdown("### Run setup")
        runs = ledger.sort_values("run_id", ascending=False).head(60) if len(ledger) else ledger
        ids = ["__new__"] + (list(runs["run_id"]) if len(runs) else [])
        lab = {"__new__": "New baseline (no parent)"}
        for _, r in (runs.iterrows() if len(runs) else []):
            ch = r["change"] if isinstance(r["change"], str) and r["change"] else "baseline"
            lab[r["run_id"]] = f"{r['run_id'][:15]} · {C.strat_label(r['strategy'])} · {ch[:40]}"
        pid = ss.get("parent_id") or "__new__"
        sel = st.selectbox("Start from", ids, index=ids.index(pid) if pid in ids else 0, format_func=lambda k: lab.get(k, k),
                           key=f"w_parent_{fv}", help="Pick an earlier run to change exactly one thing against it.")
        if sel != pid:
            ss.parent_id = None if sel == "__new__" else sel
            if sel != "__new__":
                rec = load_rec(sel)
                if rec:
                    ss.form_cfg = _tmpl(rec)
            ss.fv += 1
            st.rerun()
        c = {}
        c["strategy"] = _opt("Strategy", C.STRAT_ORDER, {k: C.strat_label(k) for k in C.STRAT_ORDER}, cur["strategy"],
                             f"w_strategy_{fv}")
        c["universe"] = _opt("Universe", C.UNIVERSES, C.UNIVERSES, cur["universe"], f"w_universe_{fv}")
        if c["universe"] == "custom":
            txt = st.text_area("Tickers (comma or space separated)", ", ".join(cur["tickers"]), key=f"w_tickers_{fv}")
            c["tickers"] = [x for x in txt.replace(",", " ").split() if x]
        c["years"] = _opt("Lookback", C.YEARS, {y: f"{y} year{'s' if y > 1 else ''}" for y in C.YEARS}, cur["years"],
                          f"w_years_{fv}")
        c["holdout"] = _opt("Locked hold-out test", C.HOLDOUT,
                            {h: ("none — use the whole period" if h == 0 else f"last {h} % of the period") for h in C.HOLDOUT},
                            cur["holdout"], f"w_holdout_{fv}")
        sides = C.STRATEGIES[c["strategy"]][1]
        if len(sides) > 1:
            d_ = cur["direction"] if cur["strategy"] == c["strategy"] else C.STRAT_DIR[c["strategy"]]
            c["direction"] = _opt("Direction", C.DIRECTIONS, C.DIRECTIONS, d_, f"w_dir_{c['strategy']}_{fv}")
        else:
            c["direction"] = sides[0]                    # v2.0: Qullamaggie / Luk haben auch reine Short-Strategien
        if ss.get("strong_on") and c["strategy"] == "qm_breakout" and ss.get("parent_id"):
            st.info("**Strong breakout is switched on** (that run had it off): green candle, close at least 0.25 × ADR above the base, "
                    "volume at least average, one more green candle before buying, only from a formation. You can change it in "
                    "Strategy parameters → Entry.")
        fx = C.fixed_now(load_rec(ss.parent_id)["cfg"]) if ss.get("parent_id") and c["strategy"] == "qm_breakout" and \
            load_rec(ss.parent_id) else []
        if fx:                                           # v3.1
            st.info("**Built in now, no longer a choice:** " + " · ".join(C.describe("params." + k, a, b, "qm_breakout")
                                                                         for k, a, b in fx))
        crypto = C.is_crypto(c)
        p_cur = cur["params"] if cur["strategy"] == c["strategy"] else C.PARAM_DEFAULTS.get(c["strategy"], {})
        pre = {}
        if c["strategy"] == "cloud_bo":                  # v2.7.1: 1 Tag, 4 Stunden oder beides direkt wählbar
            f_ = C.field("params", "tf", "cloud_bo")
            pre["tf"] = _opt(f_["label"], list(f_["opts"]), f_["opts"], p_cur.get("tf", f_["default"]), f"w_cloud_tf_{fv}", f_["help"])
        with st.expander("Strategy parameters", expanded=False):
            if c["strategy"] == "crypto_trend":
                st.caption("Zarattini, Pagani & Barbon (2025), 'Catching Crypto Trends': long only, entry when the close "
                           "makes a new N-day closing high, exit on the first close below the trailing channel midpoint "
                           "(only moved up). Paper settings: ensemble of 9 lookbacks + Position size and costs → "
                           "'Volatility target per position' (25 % p.a., 90 days, max. 2×, daily resize, 20 % band), "
                           "costs 0.10 %. The paper trades at the signal close; here at the next open (00:00 UTC for "
                           "crypto, the same moment).")
            if c["strategy"] == "cloud_bo":
                st.caption("Cloud breakout (Senkou A / B): a close above the cloud goes long, a close below it goes short — "
                           "at the next candle's open. Nothing is opened while the price closes inside the cloud. "
                           "Timeframe 'Both' trades the 1-day and the 4-hour cloud side by side, each with its own size "
                           "(1 day larger); a 1-day signal counts at the daily close (00:00 UTC). 'Through only' trades "
                           "just the moves that cross the whole cloud. Optional stage 1 buys a part when a close comes "
                           "back into the cloud. Ichimoku inputs as in TradingView (9 / 26 / 52, Lagging Span 26 = cloud "
                           "drawn 25 candles ahead). Stop-loss: 1 % beyond the cloud edge the price broke through, moved "
                           "with the line. Below: wait for N days outside the cloud, MACD, overbought / oversold and other "
                           "conditions for the entry. Crypto candles: Bitstamp (since 2011), then Binance (since 2017); "
                           "Yahoo only as the last fallback. Regime filters and volatility use the previous daily close.")
                if not C.is_crypto(c):
                    st.warning("Intraday candles for stocks come only from Yahoo: about 60 days of 15 / 30-minute and "
                               "about 2 years of 1-hour candles. Use Bitcoin / crypto or the 1-day candles.")
            if c["strategy"] == "donch_atr":
                st.caption("Poluri (2026): close beyond the N-day channel, with the EMA trend and only while the ATR is at "
                           "least ratio × its average. Stop k × ATR from entry, trailing stop close − k × ATR, reversal on "
                           "an opposite signal. Entry here at the next open (the paper uses the signal close).")
            if c["strategy"] == "vix_etn":           # v1.8
                st.caption("Zarattini, Mele & Aziz (2025), 'Trading Volatility ETNs': eVRP = VIX − realized SPY "
                           "volatility of the last 10 days; contango = VIX below VIX3M. Rule 3: short volatility 20 % "
                           "(half with eVRP ≤ 0) in contango, long volatility 20 % in backwardation with eVRP ≤ 0, else "
                           "cash. Rule 4 sizes by VIX %. The universe above is ignored — the ETNs come from 'Instrument'. "
                           "The paper trades at the 15:45 signal with market-on-close orders; here at the next open. "
                           "A size change is a close + reopen (costs on the whole position). With one ETN, 'Equal' "
                           "sizing invests exactly the rule's size.")
            if c["strategy"] == "orb_retest":
                st.caption("Pineda (2026): opening range from 9:30 New York; the first break of the day must run "
                           "≥ 0.20 % before the price comes back to the level (± 0.05 %) within 120 minutes. Entry at the "
                           "next candle's open, stop at the other side of the range, target at the pre-retest extreme, "
                           "close after 60 minutes and always at 16:00. The paper is descriptive (1-minute bars, 9 years, "
                           "no costs): fast retests continued far more often than late ones.")
                st.warning("Intraday stock candles come only from Yahoo: 5 / 15 / 30 minutes about 60 days, 1 hour about "
                           "2 years. Targets are only 0.2–0.4 % away — set Costs to about 0.01 % per side for QQQ / SPY, "
                           "the default 0.15 % per side eats every trade.")
            if c["strategy"] == "vp_macd":
                st.caption("Wang et al. (2026): MACD on a volume- and volatility-weighted price (VP price), long only. "
                           "Entry when the MACD crosses above λ × signal (λ < 1 enters earlier), exit when it crosses "
                           "below the signal line — both at the next open. Paper: SPY / QQQ / DIA, train 2018–2022, test "
                           "2023–Feb 2026, 4 bps per side. 'Close (classic)' + λ = 1 is the plain MACD crossover.")
            if c["strategy"] == "kama":
                st.caption("Mariani (2025): residual close − KAMA as a z-score; buy far below, sell short far above, "
                           "exit when z returns to the exit level. After a grid search, Bayesian optimisation and White's "
                           "Reality Check the study found no real edge (p ≈ 1) — a control strategy rather than a "
                           "candidate. 'Trend' mode is the classic KAMA crossover for comparison.")
            if c["strategy"] == "bb_open":          # v3.4
                st.caption("Your idea: when both Bollinger bands open and a candle closes outside one of them, trade in that direction until "
                           "a close outside the opposite band. Tested on BTC, ETH, SOL and XRP, daily candles (2023-2026: about 40 % a year, "
                           "largest drop 35 %, win rate 38 %; a few big trades make the profit). Set sizing to risk 2 %, at most 25 % per coin. "
                           "4-hour candles and commodities did not work.")
            if c["strategy"] == "fib_pull":         # v3.5
                st.caption(fib_mod.NOTE)
            if c["strategy"] in pub.NOTES:          # v1.9: öffentlich getestete Strategien
                st.caption(pub.NOTES[c["strategy"]])
            if c["strategy"] in own_mod.NOTES:      # v3.3: eigene Suche
                st.caption(own_mod.NOTES[c["strategy"]])
            if c["strategy"] in trd.NOTES:          # v2.0: Qullamaggie / Martin Luk
                st.caption(trd.NOTES[c["strategy"]] + " " + trd.SRC)
            c["params"] = group_inputs(C.PARAM_SPEC.get(c["strategy"], []), p_cur, crypto, f"p_{c['strategy']}", fv, pre)
        f_spec = [f for f in C.FILTER_SPEC if not (c["direction"] == "long" and f["key"] in ("trend_short", "panic"))]
        with st.expander("Filters (regime and entry)", expanded=False):
            st.caption("VIX filters use the VIX for stocks and the 30-day realized volatility (% p.a.) for crypto. "
                       "All values are known at the signal day's close.")
            c["filters"] = group_inputs(f_spec, cur["filters"], crypto, "f", fv)
        with st.expander("Exits", expanded=False):
            st.caption("“Strategy default” keeps the Pulse bot's rules. Trailing levels are updated after each close and "
                       "apply from the next day; stop and target in the same candle → stop first.")
            c["exits"] = group_inputs(C.EXIT_SPEC, cur["exits"], crypto, "x", fv)
        with st.expander("Position size and costs", expanded=False):
            c["sizing"] = group_inputs(C.SIZING_SPEC, cur["sizing"], crypto, "s", fv)
            c["costs"] = group_inputs(C.COST_SPEC, cur["costs"], crypto, "k", fv)
        cfg = C.normalize(c)
        ss.form_cfg = cfg
        parent = load_rec(ss.parent_id) if ss.get("parent_id") else None
        ok_run = True
        same = [r for r in (ledger["run_id"] if len(ledger) else []) if str(r).endswith("-" + C.cfg_hash(cfg))]
        if same:
            st.warning(f"Exactly this setup already ran ({same[0][:15]}…) — the result will be the same. Every repeat "
                       "counts as one more trial and lowers the deflated Sharpe ratio.")
            ok_dup = st.checkbox("Run it again anyway", key=f"w_dup_{fv}")
        else:
            ok_dup = True
        if parent:
            dd = C.diff(parent["cfg"], cfg)
            if dd and all(k in C.SCOPE_KEYS for k, _, _ in dd):
                st.info("This changes the test period or the universe, not the strategy — the result is a different "
                        "test and is not compared with a verdict. Test rule changes on one fixed period.")
            if not dd:
                st.info("No change yet against the parent run — change exactly one setting.")
                ok_run = False
            elif len(C.primary(parent["cfg"], cfg, dd)) == 1:
                st.success("One change: " + " · ".join(C.describe(*x, cfg["strategy"]) for x in dd))
            else:
                n_ch = len(C.primary(parent['cfg'], cfg, dd))
                st.warning(f"{n_ch} changes against the parent — the comparison will not show which change "
                           "did what:\n\n" + "\n".join("• " + C.describe(*x, cfg["strategy"]) for x in dd))
                ok_run = st.checkbox("Run anyway (marked as not comparable)", key=f"w_force_{fv}")
        if cfg["universe"] == "us_all":                      # v2.2
            if cfg["strategy"] not in C.TRADERS + ("dip_limit",):
                st.error("The whole US market works only with the Qullamaggie and Martin Luk strategies and the strong-stock dip — they "
                         "filter by price and dollar volume every day. Pick one of them or another universe.")
                ok_run = False
            else:
                st.caption("🇺🇸 Every common stock on NYSE, Nasdaq and NYSE American that trades enough on that day (Min. dollar "
                           "volume). Growth rank is among those stocks. Prices come from a file that GitHub refreshes every "
                           "Saturday (history since 2015). Delisted stocks are missing, so results look better than reality.")
        if cfg["strategy"] == "dip_limit" and cfg["universe"] != "us_all":                                    # v3.3
            st.info("This strategy was built for the whole US market. Few large companies move enough — in an index universe expect far "
                    "fewer trades.")
        if cfg["strategy"] == "fib_pull" and not C.is_crypto(cfg):                                            # v3.5
            st.info("The limit version worked only on crypto. Set Universe to Top 20 coins.")
        if cfg["universe"] == "crypto20":
            st.caption("🪙 The 20 coins with the highest Binance spot volume of the last 30 days, chosen again for every day, delisted coins "
                       "included. Prices come from a fixed file (August 2017 to 27 December 2026).")
        if cfg["strategy"] == "trend_duo" and not C.is_crypto(cfg):
            st.info("Tested only on crypto. Set Universe to Crypto majors, Bitcoin or a custom list such as BTC-USD, ETH-USD, SOL-USD.")
        if cfg["strategy"] == "cloud_bo" and cfg["params"].get("tf") == "4h1d" and not C.is_crypto(cfg):      # v2.7
            st.error("Timeframe 'Both' needs crypto. Set Universe to Bitcoin or Crypto majors.")
            ok_run = False
        if cfg["strategy"] == "ai" and cfg["universe"] in ("sp500", "r2000", "ndx100"):
            st.caption("⏱ Pattern breakout checks every candidate day with the full pattern engine — on a large "
                       "universe the first run can take 20–60 minutes. Later runs with only filter or exit changes reuse it.")
        if cfg["strategy"] == "divergence" and cfg["universe"] in ("sp500", "r2000"):
            st.caption("⏱ Divergence scans 12 indicators per stock — expect several minutes on this universe.")
        go = st.button("▶ Run backtest", type="primary", width="stretch", disabled=not (ok_run and ok_dup))
        st.caption(f"Saved to: {get_store().where()}")
        if getattr(get_store(), "kind", "") == "local" and os.path.abspath(".").startswith("/mount/src"):
            st.warning("Runs are only kept on this Streamlit server and are lost at the next restart. Add the "
                       "[pulse_store] block from the Pulse app to this app's secrets to keep them in the data repo. "
                       "Do not reboot before that — then this box offers to copy the runs that are already here.")
        local_copy_box()
    return cfg, parent, go


@st.cache_data(ttl=600, show_spinner=False)
def _load_rec_cached(run_id, nonce):
    r = get_store().load_run(run_id)
    return r["rec"] if r else None


def load_rec(run_id):
    if not run_id:
        return None
    return _load_rec_cached(run_id, ss.get("nonce", 0))


def ledger_df():
    try:
        return get_store().ledger()
    except Exception as ex:
        st.sidebar.error(f"Could not read the run history: {ex}")
        return pd.DataFrame(columns=S.LEDGER_COLS)


# ---------------------------------------------------------------- Ergebnisse
def metrics_table(m, parent_m=None, delta_name="Δ vs parent (all)"):
    cols = [("all", "All trades"), ("long", "Long"), ("short", "Short")]
    head = "<tr><th>Metric</th>" + "".join(f"<th>{n}</th>" for _, n in cols)
    head += f"<th>{delta_name}</th></tr>" if parent_m else "</tr>"
    rows = []
    for k, name, f in METRIC_ROWS:
        if k in OPTIONAL_ROWS and not any((m.get(s) or {}).get(k) for s, _ in cols):
            continue
        tds = []
        for s, _ in cols:
            v = (m.get(s) or {}).get(k)
            good = k != "max_drawdown"
            c_ = cls(v, good) if k in ("total_return", "cagr", "pnl", "avg_r") else ""
            tds.append(f'<td class="{c_}">{fmt(v, f) if (m.get(s) or {}).get("trades") else "–"}</td>')
        dlt = ""
        if parent_m:
            a, b = (m.get("all") or {}).get(k), (parent_m.get("all") or {}).get(k)
            try:
                dv = float(a) - float(b)
                c_ = "" if k in ("trades", "avg_days") else ("pos" if dv > 0 else "neg")
                dlt = f'<td class="{c_}">{fmt(dv, DELTA_FMT.get(k, "{:+.2f}"))}</td>' if abs(dv) > 1e-9 else "<td>0</td>"
            except (TypeError, ValueError):
                dlt = "<td>–</td>"
        rows.append(f"<tr><td>{name}</td>{''.join(tds)}{dlt}</tr>")
    return f'<table class="bt">{head}{"".join(rows)}</table>'


def equity_chart(eq, title):
    import plotly.graph_objects as go
    fig = go.Figure()
    for col, name, color in (("all", "All", "#5B8CFF"), ("long", "Long", "#3DDC97"), ("short", "Short", "#FF8A65")):
        if col in eq and eq[col].nunique() > 1:
            fig.add_trace(go.Scatter(x=eq.index, y=eq[col], name=name, line=dict(color=color, width=2 if col == "all" else 1.3)))
    fig.update_layout(template="plotly_dark", height=330, margin=dict(l=10, r=10, t=44, b=10), title=title,
                      paper_bgcolor="#0A0B0D", plot_bgcolor="#0A0B0D", yaxis_title="Growth of 100",
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
    return fig


def dd_chart(eq):
    import plotly.graph_objects as go
    fig = go.Figure(go.Scatter(x=eq.index, y=eq["drawdown"], fill="tozeroy", line=dict(color="#FF6B6B", width=1),
                               name="Drawdown"))
    if "open_positions" in eq:
        fig.add_trace(go.Scatter(x=eq.index, y=eq["open_positions"], name="Open positions", yaxis="y2",
                                 line=dict(color="#9AA3AF", width=1)))
    fig.update_layout(template="plotly_dark", height=240, margin=dict(l=10, r=10, t=44, b=10),
                      paper_bgcolor="#0A0B0D", plot_bgcolor="#0A0B0D", title="Drawdown (%) and open positions",
                      yaxis2=dict(overlaying="y", side="right", showgrid=False, rangemode="tozero", tickformat=",d"),
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
    return fig


def regime_tables(rec):
    reg = rec.get("regime") or {}
    st.markdown("#### Bull and bear markets — long and short separately")
    bb = pd.DataFrame(reg.get("bull_bear") or [])
    if len(bb):
        bb = bb.rename(columns={"phase": "Phase", "side": "Side", "trades": "Trades", "win_rate": "Win rate %",
                                "profit_factor": "Profit factor", "pnl": "P/L $", "loss_share": "Share of the side's losses %"})
        st.dataframe(bb.style.format({"Win rate %": "{:.1f}", "Profit factor": "{:.2f}", "P/L $": "{:,.0f}",
                                      "Share of the side's losses %": "{:.0f}"}), hide_index=True, width="stretch")
    st.caption("“Known at the signal” uses only data up to the signal day — it can be used as a filter. “Ex post” dates "
               "bull and bear phases with hindsight (peak to trough ≥ 15 %) and is for analysis only.")
    ph = pd.DataFrame(reg.get("phases") or [])
    if len(ph):
        st.markdown("#### Bear phases and how late the SMA200 reacted")
        st.dataframe(ph.rename(columns={"peak": "Peak", "trough": "Trough", "drawdown_pct": "Drop %",
                                        "bear_seen_after_days": "SMA200 showed bear after (days)",
                                        "bull_seen_after_days": "SMA200 showed bull again after (days)"}),
                     hide_index=True, width="stretch")
    from btlab.regime import DIMS
    vname = reg.get("vol_name", "VIX")
    for dim in ("vol", "chop", "breadth", "stock", "gap_entry"):
        mx = (reg.get("matrices") or {}).get(dim) or {}
        rows = []
        for side, lst in mx.items():
            for r in lst:
                if r.get("n"):
                    rows.append({"Side": side, "State": r["label"], "Trades": r["n"], "Win rate %": r["win"],
                                 "Profit factor": r["pf"], "P/L $": r["pnl"], "Share of the side's losses %": r["loss_share"]})
        if rows:
            title = DIMS[dim][0] + (f" — {vname}: calm / elevated / stress" if dim == "vol" else "")
            st.markdown(f"#### {title}")
            st.dataframe(pd.DataFrame(rows).style.format({"Win rate %": "{:.1f}", "Profit factor": "{:.2f}",
                                                          "P/L $": "{:,.0f}", "Share of the side's losses %": "{:.0f}"}),
                         hide_index=True, width="stretch")
    g = reg.get("gaps") or {}
    if g:
        st.markdown("#### Overnight gaps through the stop")
        st.dataframe(pd.DataFrame([{"Side": s, "Stop exits": v["stop_exits"], "Filled at the open (gap)": v["gap_exits"],
                                    "Share %": v["gap_share_pct"], "Loss beyond the stop $": v["gap_extra_loss"],
                                    "Share of the side's losses %": v["gap_extra_share_of_losses"]} for s, v in g.items()])
                     .style.format({"Share %": "{:.1f}", "Loss beyond the stop $": "{:,.0f}",
                                    "Share of the side's losses %": "{:.0f}"}), hide_index=True, width="stretch")
    if rec.get("blocked"):
        names = dict({f["key"]: f["label"] for f in C.FILTER_SPEC}, plan="No valid trade plan (stop / target)",
                     not_in_index="Not in the index on that day", no_free_place="Listed that evening, but no free place for the order")
        st.markdown("#### Signals removed by filters")
        st.dataframe(pd.DataFrame([{"Reason": names.get(k, k), "Signals": v} for k, v in rec["blocked"].items()]),
                     hide_index=True, width="stretch")


def trade_log(t_, side, key):
    """Ein Trade-Log (Long oder Short) mit CSV-Download."""
    t_ = t_[t_["side"] == side] if len(t_) else t_
    if not len(t_):
        st.info(f"No {side.lower()} trades.")
        return
    cols = [k for k in TRADE_VIEW if k in t_.columns]
    if "taken" in t_.columns and not t_["taken"].astype(str).str.lower().isin(("true", "1")).all():
        n_sk = int((~t_["taken"].astype(str).str.lower().isin(("true", "1"))).sum())
        st.caption(f"{n_sk} of {len(t_)} signals found no room in the account (column 'Taken by the account' = "
                   "False). They are listed so you can judge the strategy, but they do not count in the figures above.")
    st.dataframe(t_[cols].rename(columns=TRADE_VIEW), hide_index=True, width="stretch", height=420,
                 column_config={"Entry price": st.column_config.NumberColumn(format="%.2f"),
                                "Exit price": st.column_config.NumberColumn(format="%.2f"),
                                "P/L $": st.column_config.NumberColumn(format="%.0f"),
                                "P/L %": st.column_config.NumberColumn(format="%.2f"),
                                "R": st.column_config.NumberColumn(format="%.2f")})
    st.download_button(f"Download {side.lower()} trades (CSV)", t_.to_csv(index=False).encode(),
                       file_name=f"{key}_{side.lower()}.csv", key=f"dl_{key}_{side}")


def hold_tab(res):
    """Kilitlenmiş hold-out: Ergebnisse werden erst nach dem Klick geladen und angezeigt (Öffnung wird gespeichert)."""
    rec = res["rec"]
    per = rec.get("period") or {}
    rid = rec["run_id"]
    if not per.get("holdout_start"):
        st.info("This run has no hold-out period (set “Locked hold-out test” before running).")
        return
    if not rec.get("holdout_viewed"):
        st.markdown(f"The last {per.get('holdout_pct')} % of the period ({per.get('holdout_start')} → {per.get('end')}) "
                    "is locked so that your iterations cannot fit it. Nothing from it is shown or used anywhere else in "
                    "this run. Open it only for a candidate you would really use — each opening is recorded in the run "
                    "history and in LAB_NOTES.md.")
        if st.button("Open the hold-out test", key=f"hold_{rid}"):
            h = res.get("holdout")
            try:
                if h is None:
                    h = get_store().load_holdout(rid)
                get_store().mark_holdout_viewed(rec, h)
            except Exception as ex:
                st.warning(f"Could not record the opening: {ex}")
                rec["holdout_viewed"] = True
            res["holdout"] = h
            ss.nonce = ss.get("nonce", 0) + 1
            st.rerun()
        return
    h = res.get("holdout")
    if h is None:
        try:
            h = get_store().load_holdout(rid)
        except Exception as ex:
            st.warning(f"Could not load the hold-out results: {ex}")
        res["holdout"] = h
    if not h or not h.get("metrics"):
        st.info("No trades in the hold-out period.")
        return
    st.caption(f"Opened {rec.get('holdout_viewed_at', '')} · hold-out {h.get('start')} → {h.get('end')} · "
               f"{h.get('signals', 0):,} signals · fresh start (no positions carried over from the development period)")
    st.markdown(metrics_table(h["metrics"], rec["metrics"]["dev"], "Δ vs development (all)"), unsafe_allow_html=True)
    st.caption("Δ column: hold-out minus development period. A large drop means the result was fitted to the "
               "development period.")
    eh = h.get("equity")
    if eh is not None and len(eh):
        st.plotly_chart(equity_chart(eh, "Equity — hold-out period"), width="stretch")
    ht = h.get("trades")
    if ht is not None and len(ht):
        a, b = st.tabs(["Hold-out trades · Long", "Hold-out trades · Short"])
        with a:
            trade_log(ht, "Long", f"{rid}_holdout")
        with b:
            trade_log(ht, "Short", f"{rid}_holdout")


@st.cache_data(ttl=6 * 3600, max_entries=24, show_spinner=False)
def _check_data(run_id, sym, _rec, version):
    """Rohkurse eines Symbols für die Trade-Kontrolle (v3.5)."""
    per = _rec["period"]
    a = pd.Timestamp(per["start"]) - pd.Timedelta(days=sim.warm_days("fib_pull"))
    if _rec["cfg"]["universe"] == "crypto20":
        from btlab import coins
        src = coins.CoinSource()
    else:
        src = get_source()
    return src.load([sym], a, pd.Timestamp(per["end"]))[sym]


def check_tab(rec, tr):
    """v3.5: drei zufällige Trades mit Einstiegskerze, Fib-Niveaus, SL und TP, aus den Rohkursen neu gerechnet."""
    st.caption("Three random trades of this run, recomputed from the raw prices: entry candle (yellow), wave (blue), Fib levels (gold), "
               "stop-loss (red) and take-profit (green).")
    t = tr[tr["taken"].fillna(True).astype(bool)] if "taken" in tr.columns else tr
    if not len(t):
        st.info("No trades in the development period.")
        return
    k = f"fibchk_{rec['run_id']}"
    if st.button("🎲 Three other trades", key=k + "_b"):
        ss[k] = ss.get(k, 0) + 1
    P = fib_mod.params(rec["cfg"]["params"])
    for n, (_, row) in enumerate(t.sample(min(3, len(t)), random_state=ss.get(k, 0)).iterrows()):
        try:
            z = fib_mod.check_trade(_check_data(rec["run_id"], row["ticker"], rec, BTLAB_VERSION), P, row)
        except Exception as ex:
            st.warning(f"{row['ticker']} {row['entry_date']}: could not be recomputed ({type(ex).__name__}: {ex}).")
            continue
        st.plotly_chart(fib_mod.check_fig(z), width="stretch", key=f"{k}_{ss.get(k, 0)}_{n}")
        st.markdown("".join(badge(ok, txt) for txt, ok in z["tests"]), unsafe_allow_html=True)


@st.cache_data(ttl=6 * 3600, max_entries=24, show_spinner=False)
def _chart_payload(run_id, sym, _rec, _trades, version):
    return CDT.build(_rec, sym, _trades, get_source(), get_intraday())


def chart_tab(rec, tr):
    """Trade-Chart: Kerzen, Indikatoren der Strategie, Filterstreifen, jeder Kauf / Verkauf und der Stop-Verlauf."""
    if not len(tr):
        st.info("No trades in the development period — nothing to draw.")
        return
    g = tr.groupby("ticker").agg(n=("r_mult", "size"), r=("r_mult", "sum")).sort_values(["n", "r"], ascending=False)
    lab = {s: f"{s} · {int(g.loc[s, 'n'])} trade{'' if int(g.loc[s, 'n']) == 1 else 's'} · {g.loc[s, 'r']:+.1f} R"
           for s in g.index}
    c1, c2 = st.columns([2, 3])
    with c1:
        sym = st.selectbox("Symbol", list(g.index), format_func=lambda s: lab.get(s, s), key=f"w_chart_{rec['run_id']}")
    with c2:
        st.markdown('<div class="bt-mut" style="padding-top:2.1rem">Every buy and sell of this run with the strategy\'s '
                    'indicators and filters, recomputed with the same code. Development period only — the hold-out '
                    'stays locked.</div>', unsafe_allow_html=True)
    try:
        with st.spinner(f"Drawing {sym} …"):
            p = _chart_payload(rec["run_id"], sym, rec, tr, BTLAB_VERSION)
    except Exception as ex:
        st.warning(f"The chart for {sym} could not be drawn ({type(ex).__name__}: {ex}).")
        return
    html, h = CDT.html(p), CDT.frame_height(p)
    if hasattr(st, "iframe"):
        st.iframe(html, height=h)
    else:
        components.html(html, height=h, scrolling=False)


def model_note(c, ex):
    sz = c.get("sizing", {})
    if sz.get("model") == "risk":
        dd = (f" Drawdown control: smaller new positions below the peak (max. {sz.get('dd_max')} %, min. size "
              f"{sz.get('dd_floor')} %)." if sz.get("dd_ctrl") == "on" else "")
        heat = f", max. {sz.get('heat')} % open risk" if float(sz.get("heat") or 0) > 0 else ""
        flo = (f"; sizing uses a stop of at least {sz.get('min_stop_atr')} × ATR"
               if float(sz.get("min_stop_atr") or 0) > 0 else "")
        rk = C.RANKS.get(sz.get("rank") or "alpha", "")
        return (f"Returns: risk-based account like the Pulse bot — {sz.get('risk_pct')} % risk to the stop, max. "
                f"{sz.get('max_pos')} % per position, max. {sz.get('max_gross')} % in total{heat}{flo}; on average "
                f"{fmt(ex.get('avg_gross'), '{:.0f}')} % invested (max. {fmt(ex.get('max_gross'), '{:.0f}')} %). "
                f"Same-day signals: {rk.lower()}. Win rate, profit factor and positions count only the trades the "
                f"account could take.{dd}")
    if sz.get("model") in ("fixed", "pct"):           # v1.7
        how = (f"{fmt(sz.get('amount'), '{:,.0f}')} $ per trade of a {fmt(sz.get('capital'), '{:,.0f}')} $ account "
               f"(profits are not put into bigger positions)" if sz.get("model") == "fixed" else
               f"{sz.get('pos_pct')} % of the account's current value per trade (compounding)")
        rg_ = (" Volatility rule 2026/27: ×1 / ×½, no new longs while the VIX is above the VIX3M."
               if sz.get("volscale") == "regime" else "")
        return (f"Returns: {how}, max. {sz.get('max_gross')} % invested in total; on average "
                f"{fmt(ex.get('avg_gross'), '{:.0f}')} % invested (max. {fmt(ex.get('max_gross'), '{:.0f}')} %). Win rate, "
                f"profit factor and positions count only the trades the account could take.{rg_}")
    if sz.get("model") == "vol":
        rs = (f"resized daily, changes under {sz.get('vt_band')} % skipped" if sz.get("vt_resize") == "daily"
              else "sized at entry only")
        return (f"Returns: volatility target {sz.get('vt_target')} % p.a. per slot ({sz.get('vt_n')}-day volatility, max. "
                f"{sz.get('vt_lev')}× per slot, max. {sz.get('vt_gross')} % in total, {rs}); slots = symbols × "
                f"sub-positions. On average {fmt(ex.get('avg_gross'), '{:.0f}')} % invested (max. "
                f"{fmt(ex.get('max_gross'), '{:.0f}')} %).")
    if c["strategy"] in C.OWN and sz.get("model", "equal") == "equal" and ex.get("avg_gross") is not None:           # v3.3
        w = {"dip_limit": f"each position gets {100 / max(1, c['params'].get('slots', 5)):.0f} % of the account, never more orders than "
                          "free places",
             "nq_trend": "the rule sets the size itself, 100 % at most", "trend_duo": "each coin gets the same share, split between the "
             "two rules"}[c["strategy"]]
        return f"Returns: {w}. On average {fmt(ex.get('avg_gross'), '{:.0f}')} % invested (max. {fmt(ex.get('max_gross'), '{:.0f}')} %)."
    if c["strategy"] == "fib_pull" and c["params"].get("entry", "limit") == "limit" and sz.get("model", "equal") == "equal" and \
            ex.get("avg_gross") is not None:                                                             # v3.5
        return (f"Returns: each position gets {100 / max(1, c['params'].get('slots', 8)):.1f} % of the account, never more orders than free "
                f"places. On average {fmt(ex.get('avg_gross'), '{:.0f}')} % invested (max. {fmt(ex.get('max_gross'), '{:.0f}')} %).")
    if c["strategy"] == "cloud_bo" and sz.get("model", "equal") == "equal" and ex.get("avg_gross") is not None:      # v2.7
        p = c["params"]
        w = (f"a 1-day trade gets {p.get('size_1d', 70):g} % and a 4-hour trade {p.get('size_4h', 30):g} %" if p.get("tf") == "4h1d"
             else "every trade gets 100 %")
        return (f"Returns: {w} of the account (with several coins: of the coin's share), held until the exit. On average "
                f"{fmt(ex.get('avg_gross'), '{:.0f}')} % invested.")
    return ("Returns: capital split equally across all open signals — with a single open signal the whole account is "
            "in it, which makes drawdowns large (try the risk-based model).")


def scan_card(rec):
    """v2.0: Scan-Trichter der Trader-Strategien — wie viele Aktien je Tag bleiben nach jeder Stufe übrig."""
    sc = rec.get("scan") or {}
    if not sc.get("steps"):
        return
    row = " → ".join(f'<b>{fmt(s["per_day"], "{:.0f}" if s["per_day"] >= 10 else "{:.1f}")}</b> '
                     f'<span class="bt-mut">{s["step"][0].lower() + s["step"][1:]}</span>' for s in sc["steps"])
    st.markdown(f'<div class="bt-card"><div class="bt-k">Evening scan — stocks per day (average, development period)</div>'
                f'<div style="margin:6px 0">{row}</div><div class="bt-mut">{sc.get("signals", 0):,} entry signals = '
                f'{fmt(sc.get("signals_per_year"), "{:.0f}")} a year. Too few signals: loosen the scan step with the '
                'biggest drop. The scan runs every day with the data of that evening only.</div></div>',
                unsafe_allow_html=True)


def show_result(res):
    rec, tr, eq = res["rec"], res["trades"], res["equity"]
    if len(tr) and "period" in tr.columns:            # nur Entwicklungszeitraum (Hold-out bleibt verschlossen)
        tr = tr[tr["period"].fillna("dev") == "dev"]
    c = rec["cfg"]
    u = rec.get("universe") or {}
    per = rec.get("period") or {}
    parent = load_rec(rec.get("parent")) if rec.get("parent") else None
    st.markdown(f'<div class="bt-h">{C.strat_label(c["strategy"])} · {u.get("name", "")}</div>', unsafe_allow_html=True)
    dev_txt = f"{per.get('start')} → {per.get('dev_end')}"
    hold_txt = f" · hold-out {per.get('holdout_start')} → {per.get('end')} (locked)" if per.get("holdout_start") else ""
    tf_ = (rec.get("data") or {}).get("timeframe") or "1d"
    tf_txt = f" · {D.TF_LABEL.get(tf_, tf_)} candles ({rec['data'].get('source', '')})" if tf_ != "1d" else ""
    st.markdown(f'<p class="bt-sub">Run {rec["run_id"]} · development period {dev_txt}{hold_txt}{tf_txt} · '
                f'{len(rec.get("tickers_used") or [])} symbols with data · {rec.get("signals", 0):,} signals · '
                f'data {rec["data"]["fingerprint"]} · engine {rec.get("engine_version")} · lab {rec.get("btlab_version")}</p>',
                unsafe_allow_html=True)
    ck = rec.get("checks") or {}
    b = ""
    for k, t in (("lookahead_signals", "Lookahead test (signals)"), ("lookahead_filters", "Lookahead test (filters)"),
                 ("execution", "Execution"), ("holdout_seal", "Hold-out seal"), ("data", "Data"),
                 ("sample", "Sample size")):
        if k not in ck:                                   # ältere Läufe ohne diesen Test
            continue
        v = ck.get(k) or {}
        b += badge(bool(v.get("ok")), v.get("text", t), warn=k in ("sample", "data"))
    for w_ in rec.get("warnings") or []:
        b += badge(False, w_, warn=True)
    st.markdown(f'<div class="bt-card">{b}<div class="bt-mut" style="margin-top:6px">Universe: {u.get("source", "")} · '
                f'{"point-in-time membership" if u.get("pit") else "membership by the volume of each day" if u.get("liq") else "current list only"}. '
                f'{u.get("survivorship", "")}'
                f'{(" · ⚠ " + u["error"]) if u.get("error") else ""}</div></div>', unsafe_allow_html=True)
    if rec.get("change"):
        v = rec.get("verdict", "")
        col = "ok" if v == "better" else ("bad" if v == "worse" else "warn")
        st.markdown(f'<div class="bt-card"><b>Change against {rec["parent"]}:</b> '
                    f'{"; ".join(x["text"] for x in rec["change"])} '
                    f'<span class="bt-badge {col}">verdict: {v}</span></div>', unsafe_allow_html=True)
    m = rec["metrics"]["dev"]
    left, right = st.columns([3, 2])
    with left:
        st.markdown(metrics_table(m, (parent or {}).get("metrics", {}).get("dev") if parent else None),
                    unsafe_allow_html=True)
    with right:
        ex = m.get("exposure") or {}
        dsr = m.get("dsr")
        st.markdown(
            f'<div class="bt-card"><div class="bt-k">Deflated Sharpe ratio</div><div class="bt-v">{fmt(dsr, "{:.0%}")}</div>'
            f'<div class="bt-mut">Probability that the Sharpe ratio is real after {m.get("n_trials", 1)} run(s) of this '
            f'strategy on this universe (> 95 % = solid).</div></div>'
            f'<div class="bt-card"><div class="bt-k">Positions</div><div class="bt-v">max {ex.get("max_open", 0)} · '
            f'avg {fmt(ex.get("avg_open"), "{:.1f}")} open</div><div class="bt-mut">Invested on '
            f'{fmt(ex.get("days_invested"), "{:.0f}")} % of the days. {model_note(c, ex)} P/L $ at '
            f'{fmt(m.get("pnl_per_trade_amount"), "{:,.0f}")} $ per trade.</div></div>', unsafe_allow_html=True)
    scan_card(rec)
    if eq is not None and len(eq):
        st.plotly_chart(equity_chart(eq, "Equity — development period"), width="stretch")
        st.plotly_chart(dd_chart(eq), width="stretch")
    tabs = st.tabs(["Trade chart", "Trade log · Long", "Trade log · Short", "Regime analysis", "Suggestions",
                    "Hold-out test", "Run history"] + (["Check 3 trades"] if c["strategy"] == "fib_pull" else []))
    if c["strategy"] == "fib_pull":                     # v3.5
        with tabs[7]:
            check_tab(rec, tr)
    with tabs[0]:
        chart_tab(rec, tr)
    for tab, side in ((tabs[1], "Long"), (tabs[2], "Short")):
        with tab:
            trade_log(tr, side, rec["run_id"])
    with tabs[3]:
        regime_tables(rec)
    with tabs[4]:
        sugg = rec.get("suggestions") or []
        if not sugg:
            st.info("No clear weak spot found by the rules. Try one exit change (stop, target or trailing).")
        for k, s_ in enumerate(sugg):
            st.markdown(f'<div class="bt-card"><b>{s_["side"]}</b> · {s_["text"]}'
                        f'{("<div class=bt-mut>⚠ " + s_["caution"] + "</div>") if s_.get("caution") else ""}</div>',
                        unsafe_allow_html=True)
            if st.button("Use as next run (one change)", key=f"sug_{rec['run_id']}_{k}"):
                cfg = json.loads(json.dumps(rec["cfg"]))
                for key, val in s_["change"].items():
                    grp, _, sub = key.partition(".")
                    cfg.setdefault(grp, {})[sub] = val
                ss.form_cfg = C.normalize(cfg)
                ss.strong_on = False
                ss.parent_id = rec["run_id"]
                ss.fv = ss.get("fv", 0) + 1
                st.rerun()
        st.caption("Suggestions are hypotheses from this run's losses, not advice. Test them one at a time and keep a "
                   "change only if it also holds in the hold-out test.")
    with tabs[5]:
        hold_tab(res)
    with tabs[6]:
        led = ledger_df()
        if len(led):
            same = led[(led["strategy"] == c["strategy"]) & (led["universe"] == c["universe"])]
            st.dataframe(history_view(same), hide_index=True, width="stretch")
            st.caption("Every run is saved with its settings, figures and trade logs (runs/<run_id>/), plus ledger.csv "
                       "and LAB_NOTES.md — Claude reads these in a new chat.")


def run_now(cfg, parent):
    bar = st.progress(0.0, text="Starting")

    def prog(f, s):
        bar.progress(min(1.0, max(0.0, f)), text=s)
    try:
        out = sim.run(cfg, get_source(), store=get_store(), parent=parent, progress=prog, source_tag="app",
                      intraday=get_intraday(), earnings=get_earnings(cfg))
    except Exception as ex:
        bar.empty()
        st.error(f"The backtest stopped: {type(ex).__name__}: {ex}")
        return None
    bar.empty()
    ss.nonce = ss.get("nonce", 0) + 1
    return out


def intro(led):
    st.markdown('<div class="bt-h">🧪 Pulse Backtest Lab</div>', unsafe_allow_html=True)
    st.markdown(f'<p class="bt-sub">One app for all strategies · every signal is traded · lookahead-checked · '
                f'one change per run · v{BTLAB_VERSION}</p>', unsafe_allow_html=True)
    st.markdown(
        '<div class="bt-card"><b>How it works</b><br>'
        '1. Pick strategy, universe and lookback on the left and run a <b>baseline</b>.<br>'
        '2. Read the trade logs and the regime analysis — where do the losses come from?<br>'
        '3. Start the next run from that run and change <b>exactly one</b> thing (one filter or one exit rule). '
        'The app shows the difference and a verdict.<br>'
        '4. Open the locked <b>hold-out test</b> only for a candidate you would really use.<br>'
        '<span class="bt-mut">Decisions use only data up to the signal day’s close; entries at the next open. Every run '
        're-computes the signals on truncated data to prove that no future data was used.</span></div>',
        unsafe_allow_html=True)
    if len(led):
        st.markdown("#### Recent runs")
        st.dataframe(history_view(led, 25), hide_index=True, width="stretch")


def history_view(led, n=None):
    v = led.sort_values("run_id", ascending=False).copy()
    if n:
        v = v.head(n)
    v["strategy"] = v["strategy"].map(C.strat_label)
    v["universe"] = v["universe"].map(lambda u: C.UNIVERSES.get(u, u))
    v["change"] = v["change"].where(v["change"].notna() & (v["change"].astype(str) != ""), "baseline")
    v["hold"] = [S.hold_txt(r) for _, r in v.iterrows()]
    v = v[["run_id", "strategy", "universe", "change", "trades", "cagr", "max_drawdown", "sharpe", "profit_factor",
           "dsr", "verdict", "hold"]].rename(columns={"run_id": "Run", "strategy": "Strategy", "universe": "Universe",
                                                      "change": "Change", "trades": "Trades", "cagr": "CAGR %",
                                                      "max_drawdown": "Max DD %", "sharpe": "Sharpe",
                                                      "profit_factor": "PF", "dsr": "DSR", "verdict": "Verdict",
                                                      "hold": "Hold-out"})
    return v.style.format({"CAGR %": "{:.1f}", "Max DD %": "{:.1f}", "Sharpe": "{:.2f}", "PF": "{:.2f}", "DSR": "{:.0%}"},
                          na_rep="–")


def run_picker(led, res):
    """Gespeicherte Läufe oben im Hauptbereich. Ein angezeigter Lauf wird automatisch Ausgangspunkt des nächsten Laufs."""
    if not len(led):
        return res
    v = led.sort_values("run_id", ascending=False)
    ids = list(v["run_id"])
    lab = {}
    for _, r in v.iterrows():
        ch = r["change"] if isinstance(r["change"], str) and r["change"] else "baseline"
        lab[r["run_id"]] = (f"{r['run_id'][:15]} · {C.strat_label(r['strategy'])} · {C.UNIVERSES.get(r['universe'], '')}"
                            f" · {ch[:60]}")
    cur = res["rec"]["run_id"] if res else None
    opts = ["—"] + ids
    sel = st.selectbox("Saved runs", opts, index=opts.index(cur) if cur in opts else 0,
                       format_func=lambda k: "— choose a saved run —" if k == "—" else lab.get(k, k),
                       key=f"w_view_{ss.get('fv', 0)}")
    if sel != "—" and sel != cur:
        r = get_store().load_run(sel)
        if r:
            ss.result = r
            ss.parent_id = sel
            ss.form_cfg = _tmpl(r["rec"])
            ss.fv = ss.get("fv", 0) + 1
            st.rerun()
    return res


def main():
    st.markdown(CSS, unsafe_allow_html=True)
    if hasattr(st, "iframe"):
        st.iframe(RO_JS, height=1)
    else:
        components.html(RO_JS, height=0)
    if not gate():
        return
    led = ledger_df()
    cfg, parent, go = form(led)
    if go:
        out = run_now(cfg, parent)
        if out:
            ss.result = out
            ss.parent_id = out["rec"]["run_id"]
            ss.form_cfg = out["rec"]["cfg"]
            ss.strong_on = False
            ss.fv = ss.get("fv", 0) + 1
            st.rerun()
    res = run_picker(led, ss.get("result"))
    if res:
        show_result(res)
    else:
        intro(led)


main()
