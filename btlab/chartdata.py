"""Trade chart (lab v1.3): bir koşunun tek bir sembolü için grafik verisi.

Mumlar, stratejinin kendi indikatörleri, filtre şeridi (her gün long / short girişe izin var mı, yoksa hangi filtre
engelliyor), alım / satım noktaları, stopun gün gün yolu ve filtrelenen sinyaller. Hepsi koşudaki kodla (strategies /
exits / filters) ve aynı veri aralığıyla yeniden hesaplanır; geleceğe bakmaz. Yalnız geliştirme dönemi gösterilir —
hold-out kilitli kalır. Çizim: assets/trade_chart.html (TradingView Lightweight Charts v5, Apache 2.0, dosyada)."""
import json
import os
import re

import numpy as np
import pandas as pd

from . import config as C
from . import data as D
from . import earnings as ern
from . import exits as ext
from . import filters as flt
from . import sim
from . import strategies as stg

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
MODE_KEYS = ("trend_long", "trend_short", "vol", "vix_rel", "vix_rank", "vix_term", "panic", "breadth", "chop",
             "stock_trend", "atr_regime", "gap")
COL = {"blue": "#5B9CF6", "amber": "#F5B544", "violet": "#A78BFA", "sky": "#4FC3F7", "coral": "#FF8A65",
       "green": "#2EBD85", "red": "#F6465D", "gray": "#6B7280", "mag": "#E879F9", "teal": "#2DD4BF"}
SKIP_TXT = "Skipped — not in the index that day or no valid trade plan"
MAIN_H, PANE_H, STRIP_H = 430, 120, 64
MAX_BARS = 6000            # v1.6: gün içi grafikte en fazla bu kadar mum (geliştirme döneminin sonu)


def _fin(x):
    try:
        return x is not None and x == x and bool(np.isfinite(x))
    except TypeError:
        return False


def _r(x, nd):
    return round(float(x), nd) if _fin(x) else None


def _s(x):
    """Metin alanı — CSV'den gelen NaN boş metin olur."""
    return "" if x is None or (isinstance(x, float) and x != x) else str(x)


class _Win:
    """Grafik penceresi: i0 … i1 (mantıksal indeks 0 = i0). Gün içi (v1.6): zaman = UNIX saniye (UTC), etiket ayrı."""

    def __init__(self, dates, i0, i1, nd, intr=False):
        self.i0, self.i1, self.nd, self.intr = i0, i1, nd, intr
        if intr:
            self.times = [int(d.timestamp()) for d in dates[i0:i1 + 1]]
            self.tlab = [d.strftime("%Y-%m-%d %H:%M") for d in dates[i0:i1 + 1]]
        else:
            self.times = [str(d.date()) for d in dates[i0:i1 + 1]]
            self.tlab = None

    def lab(self, j):
        k = self.li(j)
        if 0 <= k < len(self.times):
            return self.tlab[k] if self.intr else self.times[k]
        return ""

    def ser(self, arr, nd=None):
        nd = self.nd if nd is None else nd
        out = []
        for k, j in enumerate(range(self.i0, self.i1 + 1)):
            v = arr[j] if j < len(arr) else np.nan
            out.append({"time": self.times[k], "value": round(float(v), nd)} if _fin(v) else {"time": self.times[k]})
        return out

    def li(self, j):
        return int(j) - self.i0


def _labels():
    d = {f["key"]: f["label"] for f in C.FILTER_SPEC}
    d.update(plan="No valid trade plan", not_in_index="Not in the index that day", ai_rule="Market rule: SPY and QQQ "
             "above their EMA50 (strategy rule)")
    return d


def _stock_state(G, fl, j):
    st_ = {"above": None, "atr_ratio": None}
    if fl["stock_trend"] != "off":
        m_ = G.ma(fl["stock_trend"], fl["stock_n"])[j]
        st_["above"] = bool(G.c[j] > m_) if m_ == m_ else None
    if fl["atr_regime"] != "off":
        av_ = G.atr_avg(fl["atr_n"], fl["atr_avg_n"])[j]
        st_["atr_ratio"] = float(G.atr_n(fl["atr_n"])[j] / av_) if av_ == av_ and av_ > 0 else None
    return st_


def _decimals(close):
    m = float(np.nanmedian(close)) if len(close) else 1.0
    return 0 if m >= 2000 else (2 if m >= 20 else (3 if m >= 2 else (4 if m >= 0.2 else 6)))


def _cloud_panes(G, P, W, pre=""):
    """v2.8: MACD / RSI / WaveTrend unter dem Chart, sobald eine Regel der Wolken-Strategie sie benutzt — gleiche Werte
    wie im Signal (MACD in % des Kurses)."""
    if getattr(G, "x_rsi", None) is None:
        return []
    md, ob, ind, ie = (str(P.get(k, "off")) for k in ("macd", "obos", "ind", "ind_exit"))
    by, multi, out = (str(P.get("obos_by")) if ob != "off" else ""), ind in ("two3", "all3"), []
    red, green, grey = "rgba(246,70,93,0.6)", "rgba(46,189,133,0.7)", "rgba(154,163,175,0.45)"
    if md != "off" or multi or by in ("macd", "any") or ie == "macd":
        m, sg = G.x_macd / G.c * 100.0, G.x_sig / G.c * 100.0
        h = W.ser(m - sg, 3)
        for x in h:
            if "value" in x:
                x["color"] = "rgba(46,189,133,0.45)" if x["value"] >= 0 else "rgba(246,70,93,0.45)"
        ser = [{"id": "cm_h", "name": "Histogram", "type": "histogram", "color": grey, "data": h},
               {"id": "cm_l", "name": "MACD", "type": "line", "color": COL["sky"], "data": W.ser(m, 3)},
               {"id": "cm_s", "name": "Signal", "type": "line", "color": COL["coral"], "data": W.ser(sg, 3)}]
        if by in ("macd", "any") and G.x_mhi is not None:
            ser += [{"id": "cm_u", "name": "Extreme high", "type": "line", "color": red, "data": W.ser(G.x_mhi, 3)},
                    {"id": "cm_d", "name": "Extreme low", "type": "line", "color": green, "data": W.ser(G.x_mlo, 3)}]
        lv = float(P.get("macd_lv", 0.0) or 0.0) if md in ("zero", "zero_signal") else 0.0
        lev = [{"value": 0.0, "color": grey, "label": ""}]
        if lv:
            lev += [{"value": lv, "color": green, "label": "long"}, {"value": -lv, "color": red, "label": "short"}]
        out.append({"id": "cmacd", "name": f"{pre}MACD {P['macd_f']}/{P['macd_s']}/{P['macd_sg']} in % of the price",
                    "series": ser, "levels": lev})
    if ind == "rsi" or multi or by in ("rsi", "any") or ie == "rsi":
        lev = [{"value": 50.0, "color": grey, "label": ""}]
        if by in ("rsi", "any") or ie == "rsi":
            lev += [{"value": float(P["rsi_ob"]), "color": red, "label": "OB"},
                    {"value": float(P["rsi_os"]), "color": green, "label": "OS"}]
        out.append({"id": "crsi", "name": f"{pre}RSI {P['rsi_len']}", "levels": lev, "series": [
            {"id": "cr_l", "name": "RSI", "type": "line", "color": COL["violet"], "data": W.ser(G.x_rsi, 1)}]})
    if ind == "wt" or multi or by in ("wt", "any") or ie == "wt_ob":
        lev = [{"value": 0.0, "color": grey, "label": ""}]
        if by in ("wt", "any") or ie == "wt_ob":
            lev += [{"value": float(P["wt_ob"]), "color": red, "label": "OB"},
                    {"value": float(P["wt_os"]), "color": green, "label": "OS"}]
        out.append({"id": "cwt", "name": f"{pre}WaveTrend 10/21", "levels": lev, "series": [
            {"id": "cw_1", "name": "WT1", "type": "line", "color": COL["sky"], "data": W.ser(G.x_wt1, 1)},
            {"id": "cw_2", "name": "WT2", "type": "line", "color": COL["coral"], "data": W.ser(G.x_wt2, 1)}]})
    return out


def _indicators(key, G, P, W, fl, day=None):
    """Stratejiye ve filtrelere göre: fiyat üstü çizgiler, bant dolguları, alt paneller."""
    ov, bands, panes = [], [], []

    def line(id_, name, arr, color, width=1.5, style=0, visible=True):
        ov.append({"id": id_, "name": name, "color": color, "width": width, "style": style, "visible": visible,
                   "data": W.ser(arr)})

    if key == "trend_duo":                           # v3.3: beide Regeln übereinander
        a = _indicators("cloud_bo", G["Cloud"], G["Cloud"].P, W, fl)
        b = _indicators("donch_atr", G["Donchian"], G["Donchian"].P, W, dict(fl, stock_trend="off", atr_regime="off"))
        return a[0] + [x for x in b[0] if x["id"] != "sma200"], a[1] + b[1], a[2] + b[2]
    if key in ("dip_limit", "nq_trend", "fib_pull"):
        for id_, nm, arr, col in G.chart_lines():
            line(id_, nm, arr, col, 1.5)
    if key == "dip_limit":
        mx = float(P.get("rsi_max", 10))
        panes.append({"id": "dr", "name": f"RSI(2) — orders need a value below {mx:g}",
                      "series": [{"id": "dr_l", "name": "RSI", "type": "line", "color": COL["sky"], "data": W.ser(G.r2, 1)}],
                      "levels": [{"value": mx, "color": "rgba(46,189,133,0.7)", "label": "order"}]})
    if key == "nq_trend":
        panes.append({"id": "nw", "name": "Target size of this part (% of the account)", "levels": [],
                      "series": [{"id": "nw_l", "name": "Size", "type": "line", "color": COL["sky"], "data": W.ser(G.w * 100.0, 0)}]})
        if G.uc is not None:
            panes.append({"id": "nu", "name": f"{G.und} and its {int(P.get('sma_n', 200))}-day average", "levels": [], "series": [
                {"id": "nu_c", "name": G.und, "type": "line", "color": COL["violet"], "data": W.ser(G.uc, 2)},
                {"id": "nu_m", "name": "Average", "type": "line", "color": COL["amber"], "data": W.ser(G.um, 2)}]})
    if key == "donchian2":
        s = G.s
        ne, nx, nt = int(P["n_entry"]), int(P["n_exit"]), int(P["n_trend"])
        line("hi_e", f"Entry high {ne}", s["hi_e"], COL["blue"])
        line("lo_e", f"Entry low {ne}", s["lo_e"], COL["blue"], 1.5, 2 if not G.side_short else 0)
        if G.side_long:
            line("lo_x", f"Exit low {nx}", s["lo_x"], COL["amber"], 1, 1)
        if G.side_short:
            line("hi_x", f"Exit high {nx}", s["hi_x"], COL["amber"], 1, 1)
        line("hi_t", f"Trend high {nt}", s["hi_t"], COL["violet"], 1, 2, False)
        line("lo_t", f"Trend low {nt}", s["lo_t"], COL["violet"], 1, 2, False)
        bands.append({"id": "chan", "name": "Entry channel", "a": "hi_e", "b": "lo_e",
                      "up": "rgba(91,156,246,0.06)", "dn": "rgba(91,156,246,0.06)"})
    elif key == "crypto_trend":
        n_ = int(P.get("n", 20))
        line("t_hi", f"{n_}-day closing high", G.t_hi, COL["blue"])
        line("t_lo", f"{n_}-day closing low", G.t_lo, COL["blue"], 1, 2)
        line("t_mid", f"Midpoint {n_} (trailing stop basis)", G.t_mid, COL["amber"], 1.5, 1)
        bands.append({"id": "chan", "name": "Closing channel", "a": "t_hi", "b": "t_lo",
                      "up": "rgba(91,156,246,0.06)", "dn": "rgba(91,156,246,0.06)"})
    elif key == "donch_atr":
        ne = int(P["n_entry"])
        line("d_hi", f"{ne}-day high", G.d_hi, COL["blue"])
        line("d_lo", f"{ne}-day low", G.d_lo, COL["blue"])
        if G.d_ema is not None:
            line("d_ema", f"EMA{int(P['ema_n'])}", G.d_ema, COL["amber"])
        bands.append({"id": "chan", "name": "Channel", "a": "d_hi", "b": "d_lo",
                      "up": "rgba(91,156,246,0.06)", "dn": "rgba(91,156,246,0.06)"})
        if G.d_avg is not None:
            with np.errstate(divide="ignore", invalid="ignore"):
                ratio = G.d_atr / G.d_avg
            panes.append({"id": "atr", "name": f"ATR{int(P['atr_n'])} ÷ its {int(P['atr_avg_n'])}-day average "
                          "(entries need ≥ the line)", "series": [
                              {"id": "atr_r", "name": "ATR ratio", "type": "line", "color": COL["violet"],
                               "data": W.ser(ratio, 3)}],
                          "levels": [{"value": float(P["atr_ratio"]), "color": COL["amber"], "label": "min."}]})
    elif key in ("ichimoku", "cloud_bo"):
        ic = G.ichi
        tag = stg.tv_tag(P) if key == "cloud_bo" else f"{P['tenkan']}/{P['kijun']}/{P['senkou']}"
        tv = key == "cloud_bo"           # v1.6.1: TradingView adları ve renkleri
        line("ten", (f"Conversion Line {P['tenkan']}" if tv else f"Tenkan {P['tenkan']}"), ic["ten"],
             "#2962FF" if tv else COL["sky"], visible=not tv)
        line("kij", (f"Base Line {P['kijun']}" if tv else f"Kijun {P['kijun']}"), ic["kij"],
             "#E05252" if tv else COL["coral"], 2, visible=not tv or str(P.get("exit")).startswith("kijun"))
        line("spa", "Leading Span A" if tv else "Senkou A", ic["spa"], "rgba(46,189,133,0.55)", 1)
        line("spb", (f"Leading Span B {P['senkou']}" if tv else f"Senkou B {P['senkou']}"), ic["spb"],
             "rgba(246,70,93,0.55)", 1)
        bands.append({"id": "cloud", "name": f"Cloud ({tag})", "a": "spa", "b": "spb",
                      "up": "rgba(46,189,133,0.16)", "dn": "rgba(246,70,93,0.15)"})
        if day is not None:              # v2.7: Tageswolke dahinter
            bands[-1]["name"] = "4-hour cloud"
            line("spa1", "1-day cloud · Leading Span A", day.show_a, "rgba(46,189,133,0.9)", 2)
            line("spb1", "1-day cloud · Leading Span B", day.show_b, "rgba(246,70,93,0.9)", 2)
            line("kij1", "1-day Base Line", day.ichi["kij"], "#F5B544", 1.5, 0, str(P.get("exit")).startswith("kijun"))
            bands.append({"id": "cloud1", "name": "1-day cloud", "a": "spa1", "b": "spb1",
                          "up": "rgba(46,189,133,0.10)", "dn": "rgba(246,70,93,0.10)"})
        if key == "cloud_bo":            # TradingView'daki gibi Lagging Span (yalnız görüntü — sinyallerde yok)
            line("chikou", f"Lagging Span {P.get('lag', 26)}", ic["chikou"], "rgba(67,160,71,0.85)", 1, 0, False)
            panes.extend(_cloud_panes(G, P, W, "4-hour " if day is not None else ""))      # v2.8
    elif key == "wavetrend":
        w = G.wts
        line("nw_up", "Upper band (target 2)", w["up"], "rgba(246,70,93,0.8)", 1, 2)
        line("nw_mid", "Mid band (target 1)", w["mid"], "rgba(154,163,175,0.8)", 1, 1)
        line("nw_lo", "Lower band", w["lo"], "rgba(46,189,133,0.8)", 1, 2)
        bands.append({"id": "env", "name": "Envelope", "a": "nw_up", "b": "nw_lo",
                      "up": "rgba(167,139,250,0.05)", "dn": "rgba(167,139,250,0.05)"})
        os_ = float(P.get("os", 53))
        panes.append({"id": "wt", "name": f"WaveTrend {P.get('n1', 10)}/{P.get('n2', 21)} — buy: cross up from "
                      f"below −{os_:g}", "series": [
                          {"id": "wt1", "name": "WT1", "type": "line", "color": COL["sky"], "data": W.ser(w["wt1"], 2)},
                          {"id": "wt2", "name": "WT2", "type": "line", "color": COL["coral"], "data": W.ser(w["wt2"], 2)}],
                      "levels": [{"value": os_, "color": "rgba(246,70,93,0.6)", "label": "OB"},
                                 {"value": 0.0, "color": "rgba(154,163,175,0.35)", "label": ""},
                                 {"value": -os_, "color": "rgba(46,189,133,0.7)", "label": "OS"}]})
    elif key == "divergence":
        ind = G.dctx["ind"]
        pick = next((k for k in ("rsi", "macd", "hist", "stoch", "cci", "mom", "vwmacd", "obv") if k in ind), None)
        if pick is not None:
            lv = [{"value": 70.0, "color": "rgba(246,70,93,0.5)", "label": ""},
                  {"value": 30.0, "color": "rgba(46,189,133,0.5)", "label": ""}] if pick == "rsi" else \
                [{"value": 0.0, "color": "rgba(154,163,175,0.35)", "label": ""}]
            panes.append({"id": "div", "name": f"{pick.upper()} — one of {len(ind)} indicators checked for divergences",
                          "series": [{"id": "div_ind", "name": pick.upper(), "type": "line", "color": COL["violet"],
                                      "data": W.ser(np.asarray(ind[pick], float), 3)}], "levels": lv, "pick": pick})
    elif key == "vix_etn":                          # v1.8
        panes.append({"id": "vx", "name": "VIX vs VIX3M (contango: VIX below) and eVRP = VIX − realized SPY vol",
                      "series": [{"id": "vx_v", "name": "VIX", "type": "line", "color": COL["coral"],
                                  "data": W.ser(G.v_vix, 2)},
                                 {"id": "vx_3", "name": "VIX3M", "type": "line", "color": COL["sky"],
                                  "data": W.ser(G.v_v3, 2)},
                                 {"id": "vx_e", "name": "eVRP", "type": "line", "color": COL["amber"],
                                  "data": W.ser(G.v_evrp, 2)}],
                      "levels": [{"value": 0.0, "color": "rgba(154,163,175,0.45)", "label": ""}]})
    elif key == "orb_retest":
        line("or_hi", "Opening range high", G.or_hi_a, COL["blue"], 1.5)
        line("or_lo", "Opening range low", G.or_lo_a, COL["blue"], 1.5)
        bands.append({"id": "orb", "name": "Opening range", "a": "or_hi", "b": "or_lo",
                      "up": "rgba(91,156,246,0.07)", "dn": "rgba(91,156,246,0.07)"})
    elif key == "vp_macd":
        lam = float(P.get("lam", 0.9))
        nm = "VP-MACD" if P.get("price", "vp") == "vp" else "MACD"
        panes.append({"id": "macd", "name": f"{nm} — entry: crosses above λ {lam:g} × signal; exit: below the signal",
                      "series": [{"id": "m_l", "name": nm, "type": "line", "color": COL["sky"],
                                  "data": W.ser(G.m_line, 6)},
                                 {"id": "m_s", "name": "Signal", "type": "line", "color": COL["coral"],
                                  "data": W.ser(G.m_sig, 6)},
                                 {"id": "m_ls", "name": "λ × signal", "type": "line", "color": COL["amber"],
                                  "data": W.ser(lam * G.m_sig, 6)}],
                      "levels": [{"value": 0.0, "color": "rgba(154,163,175,0.35)", "label": ""}]})
    elif key == "bb_open":                          # v3.4
        line("bb_u", f"Bollinger upper ({P.get('bb_n', 20)}, {float(P.get('bb_k', 2)):g})", G.b_up, COL["coral"], 1.5)
        line("bb_m", "Bollinger middle", G.b_mid, COL["blue"], 1)
        line("bb_l", "Bollinger lower", G.b_lo, COL["sky"], 1.5)
        bands.append({"id": "bb", "name": "Bollinger bands", "a": "bb_u", "b": "bb_l", "up": "rgba(91,156,246,0.07)", "dn": "rgba(91,156,246,0.07)"})
    elif key == "kama":
        line("kama", f"KAMA ({P.get('er_n', 10)}, {P.get('fast', 2)}, {P.get('slow', 30)})", G.k_line, COL["amber"], 2)
        if P.get("mode", "revert") == "revert":
            panes.append({"id": "kz", "name": "z-score of close − KAMA (entries beyond ± threshold)",
                          "series": [{"id": "kz_z", "name": "z", "type": "line", "color": COL["violet"],
                                      "data": W.ser(G.k_z, 3)},
                                     {"id": "kz_t", "name": "+threshold", "type": "line", "color": "rgba(246,70,93,0.6)",
                                      "data": W.ser(G.k_thr, 3)},
                                     {"id": "kz_b", "name": "−threshold", "type": "line", "color": "rgba(46,189,133,0.7)",
                                      "data": W.ser(-G.k_thr, 3)}],
                          "levels": [{"value": float(P.get("z_out", 0.0)), "color": "rgba(154,163,175,0.45)",
                                      "label": "exit"}]})
    elif key == "rsi2":                             # v1.9
        line("x_ma", f"SMA{P.get('exit_n', 5)} (exit)", G.x_ma, COL["amber"], 1.5)
        panes.append({"id": "r2", "name": f"RSI({P.get('rsi_n', 2)}) — entry below {float(P.get('buy', 10)):g}",
                      "series": [{"id": "r2_l", "name": "RSI", "type": "line", "color": COL["sky"], "data": W.ser(G.r, 1)}],
                      "levels": [{"value": float(P.get("buy", 10)), "color": "rgba(46,189,133,0.7)", "label": "buy"}]})
    elif key == "double7":
        line("d7_h", f"{P.get('n', 7)}-day highest close (exit)", G.hi_n, COL["amber"], 1)
        line("d7_l", f"{P.get('n', 7)}-day lowest close (entry)", G.lo_n, COL["sky"], 1)
    elif key == "ibs":
        if P.get("rule", "band") == "band":
            line("ib_b", "Range band (entry below)", G.band, COL["sky"], 1.5)
        lv_ = float(P.get("ibs_band", 0.3) if P.get("rule", "band") == "band" else P.get("ibs_in", 0.2))
        panes.append({"id": "ib", "name": "Internal Bar Strength", "levels": [
            {"value": lv_, "color": "rgba(46,189,133,0.7)", "label": "buy"}],
            "series": [{"id": "ib_l", "name": "IBS", "type": "line", "color": COL["violet"], "data": W.ser(G.ib, 3)}]})
    elif key == "sector_trend":
        line("st_u", "Upper band (entry)", G.b_up, COL["sky"], 1.5)
        line("st_d", "Lower band (stop input)", G.b_dn, COL["amber"], 1.5)
    elif key in stg.TRADERS:                        # v2.0
        for id_, nm, arr, col in G.chart_lines():
            line(id_, nm, arr, col, 1.5)
    elif key == "ai":
        line("ema21", "EMA21", G.ma("ema", 21), COL["sky"], 1)
        line("ema50", "EMA50", G.ma("ema", 50), COL["amber"], 1)
    if key == "flag":
        v = G.v
        avg = pd.Series(v).rolling(20, min_periods=20).mean().shift(1).to_numpy(float) * float(P["vol_x"])
        panes.append({"id": "vol", "name": f"Volume — breakout needs ≥ {float(P['vol_x']):g}× the 20-day average",
                      "series": [{"id": "vol_h", "name": "Volume", "type": "histogram", "color": "rgba(154,163,175,0.5)",
                                  "data": W.ser(v, 0)},
                                 {"id": "vol_t", "name": "Threshold", "type": "line", "color": COL["amber"],
                                  "data": W.ser(avg, 0)}], "levels": []})
    line("sma200", "SMA200", G.sma200, "rgba(154,163,175,0.7)", 1, 0, False)
    if fl["stock_trend"] != "off":
        line("f_ma", f"Filter: {fl['stock_trend'].upper()}{int(fl['stock_n'])}", G.ma(fl["stock_trend"], fl["stock_n"]),
             COL["mag"], 1.5, 0)
    if fl["atr_regime"] != "off":
        av_ = G.atr_avg(fl["atr_n"], fl["atr_avg_n"])
        with np.errstate(divide="ignore", invalid="ignore"):
            r_ = G.atr_n(fl["atr_n"]) / av_
        want = "≥" if fl["atr_regime"] == "above" else "<"
        panes.append({"id": "f_atr", "name": f"Filter: ATR{int(fl['atr_n'])} ÷ {int(fl['atr_avg_n'])}-day average "
                      f"(entries need {want} the line)", "series": [
                          {"id": "f_atr_r", "name": "ATR ratio", "type": "line", "color": COL["mag"],
                           "data": W.ser(r_, 3)}],
                      "levels": [{"value": float(fl["atr_ratio"]), "color": COL["amber"], "label": ""}]})
    return ov, bands, panes


def _shapes(key, G, P, i, W, tid):
    """Kuruluma özgü çizimler (sinyal günü i, işlem tid): uyumsuzluk çizgisi, bayrak direği ve kutusu."""
    out = []
    en = stg.en
    try:
        if key == "divergence":
            sg = en.div_signal_at(i, G.dctx, P, G.d_bull, G.d_bear, G.d_det)
            if sg:
                side, hits = sg
                pk = en.div_pack(i, side, hits, G.dctx, G.av)
                col = COL["green"] if side > 0 else COL["red"]
                out.append({"pane": "price", "type": "line", "i1": W.li(pk["p"]), "p1": pk["x1"], "i2": W.li(pk["e"]),
                            "p2": pk["x2"], "color": col, "width": 2})
                pick = next((k for k in ("rsi", "macd", "hist", "stoch", "cci", "mom", "vwmacd", "obv")
                             if k in G.dctx["ind"]), None)
                if pick is not None and pick in [x.get("ind") for x in hits]:   # yalnız bu göstergede uyumsuzluk varsa
                    arr = np.asarray(G.dctx["ind"][pick], float)
                    if _fin(arr[pk["p"]]) and _fin(arr[pk["e"]]):
                        out.append({"pane": "div_ind", "type": "line", "i1": W.li(pk["p"]), "p1": float(arr[pk["p"]]),
                                    "i2": W.li(pk["e"]), "p2": float(arr[pk["e"]]), "color": col, "width": 2})
        elif key == "flag":
            g = en._flag_at(G.h, G.l, G.c, G.v, i - 1, P)
            if g:
                out.append({"pane": "price", "type": "line", "i1": W.li(g["q"]), "p1": g["pole_lo"], "i2": W.li(g["p"]),
                            "p2": float(G.h[g["p"]]), "color": COL["sky"], "width": 2})
                out.append({"pane": "price", "type": "box", "i1": W.li(g["p"]), "i2": W.li(g["e"]), "lo": g["base_lo"],
                            "hi": g["base_hi"], "color": COL["sky"], "fill": "rgba(79,195,247,0.10)"})
        elif key == "fib_pull":                             # v3.5: Welle und Fib-Niveaus bis zum Einstieg
            sg = G.at(i)
            if sg:
                f = sg["fib"]
                a, z = W.li(max(f["iL"], W.i0)), W.li(min(i + 4, G.n - 1))
                out.append({"pane": "price", "type": "line", "i1": a, "p1": f["L"], "i2": W.li(max(f["iH"], W.i0)), "p2": f["H"],
                            "color": COL["sky"], "width": 2})
                for q in (0.0, 0.382, 0.5, 0.618, 0.786):
                    y = f["H"] - q * (f["H"] - f["L"])
                    out.append({"pane": "price", "type": "line", "i1": a, "p1": y, "i2": z, "p2": y, "color": COL["amber"], "width": 1,
                                "dash": [4, 4], "nodot": True})
        elif key in stg.TRADERS:
            b = G.chart_base(i)
            if b:
                q, p, e, lo_, hi_, lq = b
                if q is not None:
                    out.append({"pane": "price", "type": "line", "i1": W.li(q), "p1": lq, "i2": W.li(p),
                                "p2": float(hi_ if key == "qm_breakout" else G.h[p]), "color": COL["sky"], "width": 2})
                out.append({"pane": "price", "type": "box", "i1": W.li(max(p, W.i0)), "i2": W.li(e), "lo": lo_, "hi": hi_,
                            "color": COL["sky"], "fill": "rgba(79,195,247,0.10)"})
                from . import traders
                bf = traders.chart_form(G, i)                       # v3.0: Niveau bis zur Ausbruchskerze, Formationslinien
                if bf:
                    a, z = W.li(max(p, W.i0)), W.li(bf["bk"])
                    out.append({"pane": "price", "type": "line", "i1": a, "p1": bf["lvl"], "i2": z, "p2": bf["lvl"],
                                "color": COL["amber"], "width": 2, "dash": [5, 4], "nodot": True})
                    for y1, y2 in bf["ln"] or []:
                        out.append({"pane": "price", "type": "line", "i1": W.li(bf["p"]), "p1": y1, "i2": W.li(bf["e"] + 1), "p2": y2,
                                    "color": COL["mag"], "width": 1.5, "nodot": True})
    except Exception:
        pass
    for s_ in out:
        s_["tid"] = tid
    return out


def _bar_ts(date_s, time_s):
    """'2024-03-01' + '08:00 UTC (open)' → Timestamp des Mums (gün içi işlem kayıtları, v1.6)."""
    m = re.match(r"\s*(\d{1,2}):(\d{2})", _s(time_s))
    ts = pd.Timestamp(_s(date_s))
    return ts + pd.Timedelta(hours=int(m.group(1)), minutes=int(m.group(2))) if m else ts


def build(rec, sym, trades, source, intraday=None):
    """→ payload (dict) für assets/trade_chart.html. trades: DataFrame der Entwicklungs-Trades dieses Laufs.
    intraday: gün içi kaynak (v1.6, Cloud breakout) — yoksa Bitstamp / Binance / Yahoo."""
    cfg = C.normalize(rec["cfg"])
    key = cfg["strategy"]
    fl = cfg["filters"]
    per = rec.get("period") or {}
    uni = rec.get("universe") or {}
    used = rec.get("tickers_used") or [sym]
    crypto = all(str(t).endswith("-USD") for t in used)
    end = pd.Timestamp(per["end"]).normalize()
    start = end - pd.DateOffset(years=int(cfg["years"]))
    warm = start - pd.Timedelta(days=sim.warm_days(key))
    idx_sym = "BTC-USD" if crypto else (uni.get("index") or "SPY")
    if cfg["universe"] == "us_all":                    # v2.2: gleiche Kurse wie im Lauf
        from . import usmarket as um
        source = um.PackSource()
    if cfg["universe"] == "crypto20":                  # v3.5
        from . import coins
        source = coins.CoinSource()
    extra = [idx_sym] + ([] if crypto else ["^VIX", "SPY"]) + (["QQQ"] if key == "ai" or key in stg.TRADERS else []) + \
        (["^VIX3M"] if (fl["vix_term"] != "off" or key == "vix_etn") and not crypto else [])
    if key == "nq_trend":
        from . import own
        extra += own.nq_under(cfg["params"]) + own.nq_symbols(cfg["params"])
    data = source.load(list(dict.fromkeys([sym] + extra)), warm, end)
    df = data.get(sym)
    if df is None or len(df) < 60:
        raise ValueError(f"No price data for {sym}")
    P = stg.strat_params(key, sym, cfg["params"])
    tf = stg.timeframe(key, cfg["params"])
    intr = tf != "1d"
    if intr:                                # v1.6: sinyal / işlem mumları gün içi
        isrc = intraday if intraday is not None else D.IntradaySource()
        wb = sim.warm_bars(key, P)
        iwarm = (start - pd.Timedelta(seconds=D.TF_SEC[tf] * wb * 1.2)).normalize()
        if key in stg.TRADERS:              # v2.0: 4 Stunden = Sitzungshälften, Fenster wie im Lauf
            from . import traders
            iw = iwarm if crypto else max(iwarm, end - pd.Timedelta(days=D.YH_DAYS.get(tf, 59) + 4))
            df = traders.load_intraday(isrc, [sym], iw, end, tf).get(sym)
        else:
            df = isrc.load([sym], iwarm, end, tf).get(sym)
        if df is None or len(df) < (20 if key in stg.TRADERS else wb + 50):
            raise ValueError(f"No {D.TF_LABEL[tf]} candles for {sym}")
    idx_df = data.get(idx_sym)
    if idx_df is None:
        idx_df = data.get("SPY") if data.get("SPY") is not None else df
    market = flt.Market(idx_df, None if crypto else data.get("^VIX"), None, crypto,
                        data.get("QQQ") if key == "ai" else None, p=fl,
                        vix3m_df=data.get("^VIX3M") if fl["vix_term"] != "off" and not crypto else None)
    ctx = {"ai_regime": market.ai_regime}
    ctx_tag = "" if market.ai_regime is None else f"{len(market.ai_regime)}-{int(market.ai_regime.sum())}"
    if key == "vix_etn":                    # v1.8: eVRP / Terminstruktur wie im Lauf
        from . import paper
        vxc, vx_tag = paper.vix_ctx(data)
        ctx.update(vxc)
        ctx_tag += vx_tag
    if key == "nq_trend":                   # v3.3
        from . import own
        nqc, t_ = own.nq_ctx(data, cfg["params"])
        ctx.update(nqc)
        ctx_tag += t_
    if key == "dip_limit":                  # v3.3: Plätze der Orders stehen im Trade ("Dip · order 2")
        tq = trades[trades["ticker"] == sym]
        dy_ = (lambda x: int(pd.Timestamp(str(x)).to_datetime64().astype("datetime64[D]").astype("int64")))
        ctx["dip"] = {"ord": {sym: {dy_(a): (int(str(b).rsplit(" ", 1)[-1]), ()) for a, b in zip(tq["signal_date"], tq["setup"])}}}
        ctx_tag += "chart-" + str(rec.get("run_id", ""))
    if key == "fib_pull" and str(P.get("entry", "limit")) == "limit":      # v3.5: wie dip_limit
        tq = trades[trades["ticker"] == sym]
        dy_ = (lambda x: int(pd.Timestamp(str(x)).to_datetime64().astype("datetime64[D]").astype("int64")))
        ctx["fib"] = {"ord": {sym: {dy_(a): (int(str(b).rsplit(" ", 1)[-1]), ()) for a, b in zip(tq["signal_date"], tq["setup"])}}}
        ctx_tag += "chart-" + str(rec.get("run_id", ""))
    if key in stg.TRADERS:                  # v2.0: Rang-Schwellen des Laufs, Tageskerzen für Scan und Setup
        from . import traders
        ctx.update(scan=traders.unpack((rec.get("scan") or {}).get("thr"), idx_df if crypto else data.get("QQQ"),
                                        None if crypto else data.get("SPY")),
                   daily=data if intr else None)
        ctx_tag += "chart-" + str(rec.get("run_id", ""))
    i0 = int(df.index.searchsorted(start))
    hold_start = pd.Timestamp(per["holdout_start"]) if per.get("holdout_start") else end + pd.Timedelta(days=1)
    cap = int(df.index.searchsorted(hold_start)) - 1
    G = sim._gen(key, df, sym, P, cfg["direction"], ctx, i0, ctx_tag)
    rep = (rec.get("earnings") or {}).get("dates")          # v2.1: Termine des Laufs
    if rep is not None:
        ern.attach(G, ern.decode(rep.get(sym) or ""))
    subs = {}                               # v1.5: ensemble — her işlem kendi lookback'inin generator'ıyla izlenir
    if key == "crypto_trend":
        for Pv in stg.variants(key, P):
            subs[f"N={int(Pv['n'])}"] = sim._gen(key, df, sym, Pv, cfg["direction"], ctx, i0, ctx_tag)
    if key == "trend_duo":                  # v3.3: Trade-Name endet auf Cloud oder Donchian
        for Pv in stg.variants(key, P):
            subs[sim.SUB_NAME[Pv["sub"]]] = sim._gen(key, df, sym, Pv, cfg["direction"], ctx, i0, ctx_tag)
    if key == "nq_trend":
        for Pv in stg.variants(key, P):
            g_ = sim._gen(key, df, sym, Pv, cfg["direction"], ctx, i0, ctx_tag)
            subs[f"{'Trend' if Pv['sub'] == 'trend' else 'Dip'} · {g_.und}"] = g_
        G = next((g_ for g_ in subs.values() if g_.w.any()), G)
    if key == "cloud_bo" and P.get("mix"):  # v2.7: Trade-Name endet auf 4H oder 1D
        for Pv in stg.variants(key, P):
            subs[Pv["sub"].upper()] = sim._gen(key, df, sym, Pv, cfg["direction"], ctx, i0, ctx_tag)
    i1 = min(cap, G.n - 1)
    if i1 <= i0:
        raise ValueError(f"No bars for {sym} in the development period")
    dates = df.index
    i_all = i0
    if intr and i1 - i0 + 1 > MAX_BARS:     # gün içi: yalnız son MAX_BARS mum (tarayıcı ve veri boyutu)
        i0 = i1 - MAX_BARS + 1
    nd = _decimals(G.c[i0:i1 + 1])
    W = _Win(dates, i0, i1, nd, intr)
    names = _labels()
    ms_c = {}

    def mstate(ts):                         # gün içi: bir önceki günlük kapanışın rejimi (koşudaki gibi)
        dd = sim.mday(ts) if intr else ts
        if dd not in ms_c:
            ms_c[dd] = market.state(dd)
        return ms_c[dd]

    candles = [{"time": W.times[k], "open": _r(G.o[j], nd), "high": _r(G.h[j], nd), "low": _r(G.l[j], nd),
                "close": _r(G.c[j], nd)} for k, j in enumerate(range(i0, i1 + 1))]
    volume = [{"time": W.times[k], "value": float(G.v[j]),
               "color": "rgba(46,189,133,0.28)" if G.c[j] >= G.o[j] else "rgba(246,70,93,0.28)"}
              for k, j in enumerate(range(i0, i1 + 1))]
    ov, bands, panes = _indicators(key, subs if key == "trend_duo" else G, P, W, fl, subs.get("1D"))

    # ---- işlemler (koşunun kayıtları + aynı kodla yeniden hesaplanan yol)
    tt = trades[trades["ticker"] == sym].sort_values("entry_date") if len(trades) else trades
    out_tr, shapes, sig_dates, in_trade, mism = [], [], set(), set(), 0
    for k, row in enumerate(tt.itertuples(index=False)):
        ed = _bar_ts(row.entry_date, row.entry_time) if intr else pd.Timestamp(row.entry_date)
        ei = int(dates.searchsorted(ed))
        if ei >= len(dates) or dates[ei] != ed or ei - 1 < i0:
            continue
        i = ei - 1
        long_ = row.side == "Long"
        sig_dates.add(i)
        parts, stops, tr_ = None, [], {}
        Gt = subs.get(_s(row.setup), subs.get(_s(row.setup).rsplit(" · ", 1)[-1], G))
        sg = Gt.at(i)
        if sg and bool(sg["long"]) == long_:
            px0 = ext.fill_px(Gt, i, sg)
            sd, tp1, tp2 = Gt.plan(sg, px0) if px0 is not None else (0.0, None, None)
            if sd > 0:
                res = ext.simulate(Gt, i, sg, sd, tp1, tp2, cfg["exits"], last=cap,
                                   opp=(lambda j, _l=sg["long"], _g=Gt: _g.opposite(j, _l)), trace=tr_)
                if res is not None and str(dates[res[1]].date()) == str(row.exit_date):
                    parts = res[0]
                    stops = [{"i": W.li(j), "v": _r(v, nd)} for j, v in tr_.get("stops", []) if _fin(v)]
        if parts is None:
            mism += 1
            xd = _bar_ts(row.exit_date, row.exit_time) if intr else pd.Timestamp(row.exit_date)
            xi = int(dates.searchsorted(xd))
            parts = [(min(xi, i1), float(row.exit_price), 1.0, "Exit", False, None)]
            tr_ = {}
        xi = parts[-1][0]
        in_trade.update(range(i + 1, xi - (1 if parts[-1][3] in ext.RESUME else 0)))
        nostop_ = bool(sg and sg.get("nostop")) and cfg["exits"].get("stop", "strategy") == "strategy"      # v3.3: keinen Stop zeichnen
        win = _fin(row.pnl) and float(row.pnl) > 0
        out_tr.append({
            "id": len(out_tr), "side": row.side, "setup": _s(row.setup), "i1": W.li(ei), "i2": W.li(xi),
            "t1": W.lab(ei) or str(row.entry_date), "t2": W.lab(xi) or str(row.exit_date),
            "sig": _s(row.signal_date) or W.lab(i),
            "entry": _r(row.entry_price, nd), "exit": _r(row.exit_price, nd), "stop0": None if nostop_ else _r(row.stop, nd),
            "tp1": _r(tr_.get("tp1"), nd), "tp2": _r(tr_.get("tp2"), nd), "full": _r(tr_.get("full"), nd),
            "parts": [{"i": W.li(j), "p": _r(px, nd), "q": round(float(q), 3), "why": why, "gap": bool(gap)}
                      for (j, px, q, why, gap, _lvl) in parts if why not in ("Trim", "AddTo")],
            "stops": stops, "r": _r(row.r_mult, 2), "pct": _r(row.pnl_pct, 2),
            "days": (_r(row.days, 2) if intr else int(row.days)) if _fin(row.days) else 0, "win": bool(win),
            "et": next((f" at the {x} " for x in ("limit order", "stop order") if x in _s(row.entry_time)), None),
            "er": _s(row.entry_reason), "xr": _s(row.exit_reason), "mae": _r(row.mae_pct, 1),
            "mfe": _r(row.mfe_pct, 1),
            "reg": " · ".join(_s(x) for x in (row.reg_trend, row.reg_vol, row.reg_stock) if _s(x)),
        })
        if key == "qm_breakout" and sg:                         # v3.0: Ausbruchskerze (bei Bestätigung vor dem Signal)
            out_tr[-1]["bk"] = W.li(int(sg.get("bk", i if sg.get("trig") is None else ei)))
        tid = len(out_tr) - 1
        shapes += _shapes(key, G, P, i, W, tid)
        if key == "wavetrend":
            shapes.append({"pane": "wt1", "type": "dot", "i1": W.li(i), "p1": _r(G.wts["wt1"][i], 2),
                           "color": COL["green"], "tid": tid})

    # ---- filtrelenen / atlanan sinyaller (koşu döngüsüyle aynı sırada: açık işlem sırasında sinyal bakılmaz)
    blocked = []
    for i in (range(i0, min(cap, G.n - 1)) if not subs else ()):     # ensemble: alt modeller ayrı — tarama yok
        if i in in_trade or i in sig_dates:
            continue
        sg = G.at(i)
        if not sg or ext.fill_px(G, i, sg) is None:
            continue
        a_i = G.atr_at(i)
        gap_atr = (G.o[i + 1] - G.c[i]) / a_i if a_i > 0 else 0.0
        ok, why, _nd = flt.allow(fl, sg["long"], mstate(dates[i]), _stock_state(G, fl, i), gap_atr, crypto)
        blocked.append({"i": W.li(i), "side": "Long" if sg["long"] else "Short", "kind": "filter" if not ok else "skip",
                        "why": names.get(why, why) if not ok else SKIP_TXT, "setup": sg.get("kind") or "",
                        "er": sg.get("reason") or ""})

    # ---- filtre şeridi + piyasa bilgisi (her gün)
    active = [k for k in MODE_KEYS if fl.get(k, "off") != "off"]
    strip, mkt = [], []
    sides = [s for s, on in (("l", G.side_long), ("s", G.side_short)) if on]
    vlab = "BTC vola" if crypto else ("VIX" if market.vol_name == "VIX" else "index vola")
    for j in range(i0, i1 + 1):
        d = dates[j]
        ms = mstate(d)
        v_ = ms.get("vix")
        mkt.append(f"{ms['trend']} (SMA200) · {vlab} {v_:.1f} ({ms['vol']})" if _fin(v_) else f"{ms['trend']} (SMA200)")
        if active or key == "ai":
            row_ = {}
            sst = _stock_state(G, fl, j)
            for s_ in sides:
                ok, why, _ = flt.allow(fl, s_ == "l", ms, sst, None, crypto)
                if ok and key == "ai" and not stg.asof_true(market.ai_regime, d):
                    ok, why = False, "ai_rule"
                row_[s_] = 1 if ok else 0
                if not ok:
                    row_[s_ + "w"] = names.get(why, why)
            strip.append(row_)
    notes = []
    if "breadth" in active:
        notes.append("The market-breadth filter is not drawn in the filter strip (it needs every stock of the universe).")
    if "gap" in active:
        notes.append("The gap filter is checked at the entry open only, so it is not part of the daily strip.")
    if mism:
        notes.append(f"{mism} trade(s) could not be re-traced exactly (data changed since the run) — drawn from the log.")
    if intr and i0 > i_all:
        notes.append(f"Showing the last {MAX_BARS:,} {D.TF_LABEL[tf]} candles of the development period "
                     f"(from {W.tlab[0]}); earlier trades are in the trade log.")
    if intr:
        notes.append("Times are UTC; a candle's time is its open. Regime filters use the previous daily close.")

    n_ = len(out_tr)
    wins = sum(1 for t in out_tr if t["win"])
    rs = [t["r"] for t in out_tr if t["r"] is not None]
    nb = {}
    for b in blocked:
        nb[b["why"]] = nb.get(b["why"], 0) + 1
    tag = ""
    if key == "ichimoku":
        tag = f" · {P['tenkan']}/{P['kijun']}/{P['senkou']}"
    elif key in ("donchian2", "donch_atr"):
        tag = f" · {int(P['n_entry'])}-day channel"
    elif key == "crypto_trend":
        tag = (" · ensemble of 9 lookbacks (channel lines: 20 days)" if P.get("lookbacks") == "paper"
               else f" · {int(P['n'])}-day closing channel")
    elif key == "cloud_bo":
        tag = (f" · {stg.tv_tag(P)} · " + ("4 hours + 1 day" if P.get("mix") else f"{stg.TF_NAME.get(tf, tf)} candles")
               + (f" · stage 1 {P['stage1']} %" if int(P.get("stage1", 0)) > 0 else ""))
    elif key in stg.TRADERS:
        tag = f" · {stg.TF_NAME.get(tf, tf)} candles"
    payload = {
        "sym": sym, "title": C.strat_label(key) + tag, "key": key, "prec": nd, "times": W.times, "tlab": W.tlab,
        "bpy": int(365 * 86400 / D.TF_SEC[tf]) if intr else 252,
        "candles": candles, "volume": volume, "vol_pane": key == "flag", "overlays": ov, "bands": bands,
        "panes": panes, "trades": out_tr, "blocked": blocked, "shapes": shapes, "mkt": mkt,
        "strip": strip if strip else None, "sides": sides, "active": [names.get(k, k) for k in active],
        "notes": notes,
        "summary": {"n": n_, "wins": wins, "avg_r": float(np.mean(rs)) if rs else None,
                    "sum_r": float(np.sum(rs)) if rs else None, "blocked": nb},
        "period": f"{W.lab(i0)} → {W.lab(i1)}",
        "layout": {"main": MAIN_H, "pane": PANE_H, "strip": STRIP_H},
    }
    return payload


def chart_height(payload):
    lay = payload["layout"]
    return lay["main"] + lay["pane"] * len(payload["panes"]) + (lay["strip"] if payload.get("strip") else 0)


def html(payload):
    """Tek dosyalık HTML (kütüphane gömülü — CDN gerekmez)."""
    with open(os.path.join(ASSETS, "trade_chart.html"), encoding="utf-8") as f:
        tpl = f.read()
    with open(os.path.join(ASSETS, "lightweight-charts.standalone.production.js"), encoding="utf-8") as f:
        lib = f.read()
    js = json.dumps(payload, separators=(",", ":"), allow_nan=False).replace("</", "<\\/")
    return tpl.replace("/*__LWC__*/", lib).replace('"__PAYLOAD__"', js).replace("__CHART_H__", str(chart_height(payload)))


def frame_height(payload):
    """Streamlit iframe yüksekliği: üst çubuk + lejant + grafik + işlem kartı."""
    return chart_height(payload) + 360
