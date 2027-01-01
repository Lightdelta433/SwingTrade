"""Ayarlar v2 (lab v1.1): her alanın tipi (seçim / sayı), sınırları, varsayılanı ve hangi seçimde görüneceği tek tabloda
(SPEC). Arayüz formu, normalleştirme, fark (tek değişiklik kuralı), açıklama ve özet bu tablodan çalışır.

Sahibin isteği (v1.1): sayılar serbestçe girilebilir. Overfitting'e karşı korumalar aynı kalır: tek değişiklik kuralı,
deflated Sharpe (deneme sayısı) ve kilitli hold-out. Görünmeyen alanlar (ör. filtre kapalıyken eşiği) normalleştirmede
varsayılana döner — böylece etkisiz bir sayı "değişiklik" sayılmaz."""
import copy
import hashlib
import json

STRATEGIES = {   # anahtar: (görünen ad, desteklenen yönler)
    # v2.0 — aus den Video-Notizen des Besitzers, je Trader getrennt (btlab/traders.py)
    "qm_breakout": ("Qullamaggie · Breakout", ("long",)),
    "qm_ep": ("Qullamaggie · Earnings gap (EP)", ("long",)),
    "qm_bounce": ("Qullamaggie · Washout bounce", ("long",)),
    "qm_parabolic": ("Qullamaggie · Parabolic short", ("short",)),
    "qm_lostmo": ("Qullamaggie · Lost-momentum short", ("short",)),
    "ml_pullback": ("Martin Luk · Pullback long", ("long",)),
    "ml_bounce": ("Martin Luk · Gap-down bounce (ETFs)", ("long",)),
    "ml_parabolic": ("Martin Luk · Parabolic short", ("short",)),
    "ml_pullshort": ("Martin Luk · Pullback short", ("short",)),
    "ml_fakeout": ("Martin Luk · Fakeout short", ("short",)),
    "ai": ("Pattern breakout", ("long",)),
    "donchian2": ("Double Donchian", ("long", "short")),
    "donch_atr": ("Donchian breakout · ATR regime (Poluri)", ("long", "short")),
    "flag": ("Flag", ("long",)),
    "ichimoku": ("Ichimoku Kumo breakout", ("long", "short")),
    "wavetrend": ("WaveTrend", ("long",)),
    "divergence": ("Divergence", ("long", "short")),
    "crypto_trend": ("Crypto trend ensemble (Zarattini 2025)", ("long",)),
    "cloud_bo": ("Cloud breakout · only Leading Span A / B", ("long", "short")),
    # v1.8 — aus den Studien des Besitzers (nur im Lab)
    # v3.3 — eigene Suche (btlab/own.py)
    "dip_limit": ("Strong-stock dip · limit orders", ("long",)),
    "fib_pull": ("Fibonacci pullback (your picture)", ("long", "short")),     # v3.5
    "nq_trend": ("Nasdaq trend + dip (3× ETF)", ("long",)),
    "trend_duo": ("Ichimoku cloud + Donchian ATR in one account", ("long", "short")),
    "vix_etn": ("VIX ETN · eVRP + term structure (Zarattini 2025)", ("long", "short")),
    "orb_retest": ("Opening-range retest (Pineda 2026, intraday)", ("long", "short")),
    "vp_macd": ("VP-MACD · volume-price MACD + λ (Wang 2026)", ("long",)),
    "kama": ("KAMA z-score (Mariani 2025)", ("long", "short")),
    "bb_open": ("Bollinger bands open (your idea)", ("long", "short")),     # v3.4
    # v1.9 — öffentlich getestete Strategien (btlab/public.py)
    "rsi2": ("RSI(2) pullback (Connors)", ("long", "short")),
    "double7": ("Double 7 (Connors)", ("long",)),
    "ibs": ("Internal Bar Strength", ("long",)),
    "turn_month": ("Turn of the month (McConnell & Xu)", ("long",)),
    "sector_trend": ("Sector trend channels (Zarattini 2024)", ("long",)),
    "ath_trend": ("All-time-high trend (Zarattini 2025)", ("long",)),
}
TRADERS = ("qm_breakout", "qm_ep", "qm_bounce", "qm_parabolic", "qm_lostmo",
           "ml_pullback", "ml_bounce", "ml_parabolic", "ml_pullshort", "ml_fakeout")
OWN = ("dip_limit", "nq_trend", "trend_duo")                 # v3.3
STRAT_ORDER = TRADERS + OWN + ("fib_pull", "bb_open", "donchian2", "donch_atr", "crypto_trend", "ai", "flag", "ichimoku", "cloud_bo", "wavetrend", "divergence",
               "vix_etn", "orb_retest", "vp_macd", "kama",
               "rsi2", "double7", "ibs", "turn_month", "sector_trend", "ath_trend")
# Pulse botundaki yönler; Poluri ve Cloud breakout: long + short
STRAT_DIR = {"donchian2": "long", "donch_atr": "both", "ai": "long", "flag": "long", "ichimoku": "both",
             "wavetrend": "long", "divergence": "both", "crypto_trend": "long", "cloud_bo": "both",
             "vix_etn": "both", "orb_retest": "both", "vp_macd": "long", "kama": "both", "bb_open": "both", "fib_pull": "both",
             "rsi2": "long", "double7": "long", "ibs": "long", "turn_month": "long", "sector_trend": "long",
             "ath_trend": "long", "dip_limit": "long", "nq_trend": "long", "trend_duo": "both",
             "qm_breakout": "long", "qm_ep": "long", "qm_bounce": "long", "qm_parabolic": "short", "qm_lostmo": "short",
             "ml_pullback": "long", "ml_bounce": "long", "ml_parabolic": "short", "ml_pullshort": "short",
             "ml_fakeout": "short"}

UNIVERSES = {
    "sp500": "S&P 500",
    "us_all": "Whole US market (S&P 500 + Nasdaq + Russell 2000)",
    "ndx100": "Nasdaq-100",
    "r2000": "Russell 2000",
    "pulse175": "Pulse 175 (US large caps)",
    "btc": "Bitcoin",
    "crypto": "Crypto majors (BTC, ETH, SOL, XRP, BNB)",
    "crypto20": "Top 20 coins (by volume, point in time)",        # v3.5
    "etf3": "Index ETFs (SPY, QQQ, DIA)",
    "qqq": "QQQ only",
    "sectors": "Sector ETFs (29 SPDR sectors and industries)",
    "custom": "Custom list",
}
YEARS = (1, 2, 3, 5, 7, 10, 15, 20, 25)      # v1.9: 15–25 Jahre für Index- / Sektor-ETFs (2008 dabei)
HOLDOUT = (0, 10, 20, 30)
DIRECTIONS = {"both": "Long + short", "long": "Long only", "short": "Short only"}
ONOFF = {"off": "Off", "on": "On"}
SCOPE_KEYS = ("years", "universe", "tickers", "holdout")      # test dönemi / evren — strateji değişikliği değil


def _c(key, label, opts, default, show=None, help="", asset=None):
    return {"key": key, "label": label, "type": "choice", "opts": opts, "default": default, "show": show or [],
            "help": help, "asset": asset}


def _n(key, label, lo, hi, step, default, show=None, kind="float", help="", asset=None):
    return {"key": key, "label": label, "type": kind, "min": lo, "max": hi, "step": step, "default": default,
            "show": show or [], "help": help, "asset": asset}


def _i(key, label, lo, hi, step, default, show=None, help="", asset=None):
    return _n(key, label, lo, hi, step, default, show, "int", help, asset)


def _sec(name, *fields):
    """Felder mit Zwischenüberschrift fürs Formular."""
    for f in fields:
        f["sec"] = name
    return list(fields)


# ---------------------------------------------------------------- strateji parametreleri (engine sınırlarıyla aynı)
ICHI_PRESET = {"market": "Pulse bot (BTC 10/30/60, others 9/26/52)", "9/26/52": "9 / 26 / 52", "10/30/60": "10 / 30 / 60",
               "20/60/120": "20 / 60 / 120", "custom": "Custom"}
CT_LOOKBACKS = {"paper": "Ensemble 5 · 10 · 20 · 30 · 60 · 90 · 150 · 250 · 360 (paper)",
                **{str(k): f"{k} days only" for k in (5, 10, 20, 30, 60, 90, 150, 250, 360)}}
CLOUD_TF = {"1d": "1 day only", "4h": "4 hours only", "4h1d": "Both: 1 day + 4 hours (crypto)",
            "1h": "1 hour only", "30m": "30 minutes only", "15m": "15 minutes only"}
CLOUD_IND = {"off": "Off", "rsi": "RSI above 50 (short: below)", "wt": "WaveTrend: wt1 above wt2 (short: below)",
             "two3": "2 of 3: RSI above 50, MACD above its signal, WaveTrend",
             "all3": "All 3: RSI above 50, MACD above its signal, WaveTrend",
             "sma200": "Close above its SMA200 (short: below)", "vol": "Volume at least its 20-candle average"}
CLOUD_MACD = {"off": "Off", "zero": "Above the zero line or a level you set (short: below)",
              "signal": "MACD above its signal line (short: below)",
              "zero_signal": "Above the zero line / level AND above its signal line (short: both below)",
              "early": "Early turn: above its signal line but still below zero (short: mirrored)",
              "cross": "Fresh cross of the signal line in the trade's direction",
              "zcross": "Fresh cross of the zero line in the trade's direction",
              "hist": "Histogram rising (short: falling)"}
CLOUD_OBOS = {"off": "Off", "skip": "Skip stretched entries (long: not while overbought, short: not while oversold)",
              "after": "Only after the opposite extreme (long: was oversold, short: was overbought)",
              "both": "Both: was at the opposite extreme and is not stretched now",
              "only": "Only while stretched — strong momentum (long: overbought, short: oversold)"}
CLOUD_OBBY = {"rsi": "RSI", "wt": "WaveTrend", "macd": "MACD (against its own last 250 candles)", "any": "Any of the three"}
CLOUD_TPS = {"off": "Off", "swing": "Next swing high (short: swing low)", "range": "Height of the last 26 candles",
             "fib": "Fibonacci extension 1.618 of the last 52 candles"}
CLOUD_INDX = {"off": "Off", "macd": "MACD crosses its signal line against the trade",
              "wt_ob": "WaveTrend turns back from overbought (short: from oversold)",
              "rsi": "RSI falls back from overbought (short: rises back from oversold)"}
CLOUD_MODE = {"any": "Any side — the close leaves the cloud after being inside (direction = the side it leaves)",
              "through": "Through only — enters on one side, leaves on the other"}
CLOUD_EXIT = {"kijun": "Close beyond the Kijun (trailing, only moved in the trade's favour)",
              "kijun_stop": "Stop order at the Kijun — exits inside the candle (like the Pulse Ichimoku bot)",
              "inside": "Close back inside the cloud",
              "far": "Close through the far side of the cloud (= opposite breakout)",
              "none": "None — only the stop-loss below"}
CLOUD_STOP = {"near": "X % beyond the cloud edge the price broke through (long: below the top of the cloud)",
              "far": "X % beyond the other side of the cloud (long: below the bottom of the cloud)",
              "off": "Off — no cloud stop"}

VIX_PAIR = {"vixy": "VIXY only — short for short vol, long for long vol (1× both ways, since 2011)",
            "vxx": "VXX only — short for short vol, long for long vol (since Jan 2018)",
            "svxy_vixy": "SVXY for short vol + VIXY for long vol (longs only)",
            "svix_vxx": "SVIX for short vol + VXX for long vol (longs only, since March 2022)"}
VIX_RULE = {"passive": "1 · Passive — always short volatility",
            "evrp": "2 · eVRP — short volatility only while eVRP > 0, else cash",
            "boc": "3 · eVRP + term structure — full / half short vol in contango, long vol in backwardation with eVRP ≤ 0",
            "sized": "4 · As 3, size = VIX % (dynamic)"}
ORB_TF = {"5m": "5 minutes", "15m": "15 minutes", "30m": "30 minutes", "1h": "1 hour"}
ORB_TARGET = {"mfe": "Beyond the pre-retest extreme (paper: Continuation)", "r": "R multiple of the stop distance",
              "none": "None — time / session exit only"}
ORB_STOP = {"or": "Other side of the opening range (paper: Failure)", "level": "X % beyond the broken level"}

_MACD_K, _OBOS_ON, _IND_K = (tuple(k for k in d if k != "off") for d in (CLOUD_MACD, CLOUD_OBOS, CLOUD_IND))


def _uses(ind):
    """Sichtbar, wenn Überkauft / Überverkauft mit diesem Indikator misst (nur solange die Regel an ist)."""
    return lambda v: v.get("obos", "off") != "off" and v.get("obos_by") in (ind, "any")


_MACD_ON = [("macd", _MACD_K), (_uses("macd"), None), ("ind", ("two3", "all3")), ("ind_exit", ("macd",))]
_RSI_LV = [(_uses("rsi"), None), ("ind_exit", ("rsi",))]
_RSI_ON = _RSI_LV + [("ind", ("rsi", "two3", "all3"))]
_WT_LV = [(_uses("wt"), None), ("ind_exit", ("wt_ob",))]
PARAM_SPEC = {
    "donchian2": [
        _i("n_trend", "Trend channel (days)", 40, 300, 5, 120),
        _i("n_entry", "Entry channel (days)", 5, 100, 1, 20),
        _i("n_exit", "Exit channel (days)", 5, 100, 1, 20),
    ],
    "crypto_trend": [      # Zarattini, Pagani & Barbon (2025), "Catching Crypto Trends" — yalnız lab'de
        _c("lookbacks", "Lookback (days)", CT_LOOKBACKS, "paper",
           help="Entry: close at a new N-day closing high. Exit: first close below the trailing stop = channel "
                "midpoint (highest + lowest close of N days) ÷ 2, only moved up. 'Ensemble' runs all nine lookbacks "
                "as separate sub-positions, each with an equal share (the paper's Combo)."),
    ],
    "donch_atr": [
        _i("n_entry", "Breakout channel (days)", 5, 400, 1, 55, help="Close above the highest high of the last N days"),
        _i("ema_n", "Trend EMA (days, 0 = off)", 0, 400, 5, 200, help="Longs only above, shorts only below the EMA"),
        _i("atr_n", "ATR period (days)", 2, 100, 1, 14),
        _i("atr_avg_n", "ATR average (days, 0 = off)", 0, 300, 5, 50,
           help="Volatility regime: trade only while the ATR is at least ratio × its average"),
        _n("atr_ratio", "ATR ≥ ratio × average", 0.3, 3.0, 0.05, 1.0, show=[("atr_avg_n", "nonzero")]),
        _n("stop_k", "Stop-loss (× ATR from entry)", 0.25, 20.0, 0.25, 2.0),
        _n("trail_k", "Trailing stop (close − k × ATR)", 0.25, 20.0, 0.25, 2.5),
        _c("reverse", "Reverse on an opposite signal", {1: "on", 0: "off"}, 1),
    ],
    "flag": [
        _n("min_adv", "Min. pole advance (%)", 10.0, 200.0, 5.0, 30.0),
        _i("pole_max", "Max. pole length (days)", 5, 80, 1, 40),
        _i("flag_min", "Min. flag length (days)", 3, 15, 1, 5),
        _i("flag_max", "Max. flag length (days)", 5, 40, 1, 15),
        _n("max_depth", "Max. flag depth (%)", 5.0, 45.0, 1.0, 25.0),
        _n("max_retr", "Max. retracement of the pole (%)", 20.0, 80.0, 5.0, 50.0),
        _n("vol_x", "Volume vs. 20-day average (×)", 1.0, 5.0, 0.1, 1.5),
        _n("tp1_r", "TP1 (R)", 0.5, 6.0, 0.25, 2.0),
    ],
    "wavetrend": [
        _i("n1", "WaveTrend channel length", 4, 30, 1, 10),
        _i("n2", "WaveTrend average length", 8, 60, 1, 21),
        _i("os", "Oversold level (−)", 30, 80, 1, 53),
        _n("vol_x", "Volume vs. 20-day average (×)", 1.0, 5.0, 0.1, 1.2),
        _n("nw_h", "Nadaraya-Watson bandwidth", 2.0, 20.0, 0.5, 8.0),
        _n("nw_mult", "Nadaraya-Watson band (× MAE)", 1.0, 4.0, 0.1, 2.5),
    ],
    "divergence": [
        _i("prd", "Pivot period (bars)", 2, 20, 1, 5),
        _i("min_n", "Min. indicators with divergence", 1, 12, 1, 3),
        _c("kinds", "Divergence type", {0: "regular", 1: "hidden", 2: "both"}, 2),
        _c("trend", "Only with the 200-day average", {0: "off", 1: "on"}, 0),
        _n("risk_atr", "Max. risk (× ATR)", 0.5, 8.0, 0.25, 3.0),
        _n("tp1_r", "TP1 (R)", 0.5, 6.0, 0.25, 1.5),
        _n("tp2_r", "TP2 (R)", 1.0, 10.0, 0.25, 3.0),
    ],
    "ichimoku": [
        _c("preset", "Tenkan / Kijun / Senkou", ICHI_PRESET, "market"),
        _i("tenkan", "Tenkan", 5, 60, 1, 9, show=[("preset", ("custom",))]),
        _i("kijun", "Kijun", 10, 120, 1, 26, show=[("preset", ("custom",))]),
        _i("senkou", "Senkou B", 20, 240, 1, 52, show=[("preset", ("custom",))]),
        _c("bounce", "Kijun bounce as 2nd entry", {1: "on", 0: "off"}, 1),
        _n("max_atr", "Max. distance to Kijun (× ATR)", 0.5, 6.0, 0.25, 2.0),
        _n("adx_min", "Min. ADX (0 = off)", 0.0, 40.0, 1.0, 0.0),
    ],
    "ai": [_n("min_rr", "Min. reward / risk", 0.5, 5.0, 0.1, 1.5),
           # v1.7 — Pulse-Regeln 2026/27 (Short Term v5.58): 0 = aus (ältere Läufe bleiben gleich)
           _n("buf_atr", "Fakeout buffer · close ≥ line + X × ATR (0 = off)", 0.0, 3.0, 0.05, 0.0,
              help="Fresh breakouts only: the signal close must sit at least X ATR beyond the pattern line. Retests "
                   "are not affected."),
           _n("chase_atr", "Chase guard · close ≤ line + X × ATR (0 = off)", 0.0, 10.0, 0.1, 0.0,
              help="Fresh breakouts only: no entry when the close already sits more than X ATR beyond the line."),
           _n("close_pos", "Breakout close · position in the day's range ≥ (0 = off)", 0.0, 1.0, 0.05, 0.0,
              help="Fresh breakouts on the signal day only: 0.5 = the close sits in the upper half of the candle.")],
    "cloud_bo": [          # v1.6: sahibin stratejisi — Senkou A / B bulutuna giriş, bir yana kırılım (gün içi mumlar)
        _c("tf", "Timeframe", CLOUD_TF, "1d",
           help="Candles that build the cloud and trigger entries and exits. Crypto from Bitstamp (since 2011), else "
                "Binance; Yahoo only as the last fallback (15 / 30 minutes about 60 days, 1 hour about 2 years). "
                "One timeframe: every trade gets the whole account. Both: the two clouds trade side by side with their own size."),
        _n("size_1d", "Size of a 1-day trade (% of the account)", 1.0, 100.0, 5.0, 70.0, show=[("tf", ("4h1d",))],
           help="v2.7: with the model 'Equal split' this is the share of the account (with several coins: of the coin's "
                "share). Other models multiply their own size by it. 1 day + 4 hours ≤ 100 = no leverage."),
        _n("size_4h", "Size of a 4-hour trade (% of the account)", 1.0, 100.0, 5.0, 30.0, show=[("tf", ("4h1d",))]),
        _c("mode", "Breakout", CLOUD_MODE, "any"),
        _i("min_in", "Min. closes inside the cloud before the breakout", 0, 100, 1, 0,
           help="No trade is opened while the price closes inside the cloud. 0 = a candle that jumps through the whole "
                "cloud counts as a breakout too (v2.7)."),
        _i("stage1", "Stage 1 · part bought when the price enters the cloud (%)", 0, 90, 5, 0,
           help="0 = the whole position on the breakout. E.g. 33: a third when a close comes back into the cloud "
                "(direction: through to the other side), the rest at the next open after the breakout close; a close "
                "back out on the entry side closes stage 1. A breakout without stage 1 opens only the rest."),
        _c("exit", "Exit (strategy default)", CLOUD_EXIT, "far",
           help="v2.7.1: the default uses only Leading Span A and B. Close-based exits leave at the "
                "next open. Applies while Exits → Trailing stop is 'Strategy default'."),
        # v1.6.1 (sahip): stop = bulut çizgisinin % 1 ötesi
        _c("stop_line", "Stop-loss · cloud line", CLOUD_STOP, "near",
           help="A stop order (fills inside the candle; a gap through it fills at the open). Stage 1 always uses the "
                "edge on its entry side. Applies while Exits → Stop-loss is 'Strategy default'."),
        _n("stop_pct", "Stop-loss · distance beyond the line (%)", 0.0, 20.0, 0.1, 1.0,
           show=[("stop_line", ("near", "far"))]),
        _c("stop_trail", "Stop-loss · follows the cloud line", {"on": "Yes — moved with the line, only in the trade's favour",
                                                                 "off": "No — fixed at the entry"}, "on",
           show=[("stop_line", ("near", "far"))]),
        # v2.8 (sahip): bekleme, MACD, aşırı alım / satım, diğer indikatörler, yapısal hedef
        *_sec("Entry · breakout",
              _i("conf_n", "Wait for N days outside the cloud before the entry (0 = off)", 0, 30, 1, 0,
                 help="1 = the day after the breakout must also close above (below) the cloud, then the next open buys "
                      "(sells). A close back inside cancels the signal. With 4-hour or smaller candles N counts candles."),
              _n("brk_min", "Min. distance of the close beyond the cloud (%, 0 = off)", 0.0, 20.0, 0.1, 0.0,
                 help="Skips half-hearted breakouts: the signal candle must close at least this far above the top (short: below "
                      "the bottom) of the cloud. With 'Wait at most N candles' above 1, a later close may still reach it."),
              _n("rev_size", "Size of a long that comes up from below the cloud (%)", 0.0, 100.0, 5.0, 100.0,
                 help="100 = like every other trade, 50 = half the position, 0 = skip. Longs that dip into the cloud from "
                      "above and close back above it always get the full size.")),
        *_sec("Entry · MACD",
              _c("macd", "MACD condition", CLOUD_MACD, "off", help="Checked at the close of the signal candle."),
              _n("macd_lv", "MACD level (% of the price, 0 = zero line)", -20.0, 20.0, 0.1, 0.0,
                 show=[("macd", ("zero", "zero_signal"))],
                 help="E.g. 1 = a long needs a MACD above +1 % of the price, a short one below −1 %. Negative values let "
                      "entries in a little before the zero line."),
              _i("macd_n", "The cross is at most N candles old", 1, 60, 1, 5, show=[("macd", ("cross", "zcross"))])),
        *_sec("Entry · overbought / oversold",
              _c("obos", "Overbought / oversold", CLOUD_OBOS, "off"),
              _c("obos_by", "Measured with", CLOUD_OBBY, "rsi", show=[("obos", _OBOS_ON)]),
              _i("obos_n", "… the opposite extreme within the last N candles", 1, 200, 1, 20, show=[("obos", ("after", "both"))])),
        *_sec("Entry · other indicator",
              _c("ind", "Entry only if this indicator agrees", CLOUD_IND, "off"),
              _i("ind_wait", "Wait at most N candles until all conditions above agree", 1, 30, 1, 1,
                 show=[("brk_min", "nonzero"), ("macd", _MACD_K), ("obos", _OBOS_ON), ("ind", _IND_K)],
                 help="1 = they must agree on the signal candle itself, else the breakout is skipped.")),
        *_sec("Exit ideas",
              _c("tp_struct", "Structure-based take-profit", CLOUD_TPS, "off",
                 help="Applies while Exits → Take-profit is 'Strategy default'. No level ahead = the trade runs until the stop."),
              _c("ind_exit", "Exit when the momentum turns", CLOUD_INDX, "off",
                 help="Applies while Exits → Trailing stop is 'Strategy default'; decided at the close, sold at the next open.")),
        *_sec("Indicator lengths and levels",
              _i("macd_f", "MACD fast length", 2, 200, 1, 12, show=_MACD_ON),
              _i("macd_s", "MACD slow length", 3, 400, 1, 26, show=_MACD_ON),
              _i("macd_sg", "MACD signal length", 1, 100, 1, 9, show=_MACD_ON),
              _i("rsi_len", "RSI length", 2, 100, 1, 14, show=_RSI_ON),
              _n("rsi_ob", "RSI overbought from", 50.0, 95.0, 1.0, 70.0, show=_RSI_LV),
              _n("rsi_os", "RSI oversold up to", 5.0, 50.0, 1.0, 30.0, show=_RSI_LV),
              _n("wt_ob", "WaveTrend overbought from", 10.0, 100.0, 1.0, 53.0, show=_WT_LV),
              _n("wt_os", "WaveTrend oversold up to", -100.0, -10.0, 1.0, -53.0, show=_WT_LV),
              _n("macd_x", "MACD extreme: highest / lowest … % of the last 250 candles", 1.0, 40.0, 1.0, 10.0,
                 show=[(_uses("macd"), None)])),
        # v1.6.1 (sahip): TradingView Ichimoku girdileri ve varsayılanları 9 / 26 / 52 / 26
        *_sec("Ichimoku lengths",
              _i("tenkan", "Conversion Line Length", 1, 300, 1, 9),
              _i("kijun", "Base Line Length", 1, 600, 1, 26),
              _i("senkou", "Leading Span B Length", 1, 1200, 1, 52),
              _i("lag", "Lagging Span", 1, 600, 1, 26,
                 help="Displacement like TradingView: the cloud is drawn Lagging Span − 1 candles ahead (26 → 25).")),
    ],
    # ---- v1.8: Zarattini, Mele & Aziz (2025) — VIX-ETNs mit erwarteter Volatilitätsprämie (eVRP) + Terminstruktur
    "vix_etn": [
        _c("pair", "Instrument", VIX_PAIR, "vixy",
           help="Replaces the universe. The paper trades index proxies (VIXSHORT = −1× daily, VIXLONG = 1×); listed "
                "ETNs come closest. SVXY was −1× until 27 Feb 2018 and −0.5× since; SVIX exists since March 2022."),
        _c("rule", "Rule", VIX_RULE, "boc"),
        _n("size_pct", "Position size (% of the account)", 1.0, 100.0, 1.0, 20.0, show=[("rule", ("passive", "evrp", "boc"))],
           help="Paper: 20 %; the caution state (eVRP ≤ 0, VIX < VIX3M) takes half."),
        _n("vix_div", "Size = VIX ÷ X (%)", 25.0, 200.0, 5.0, 100.0, show=[("rule", ("sized",))],
           help="Paper: VIX ÷ 100 (VIX 18 → 18 %); VIX ÷ 75 or ÷ 50 take more risk. Capped at 100 %."),
        _i("evrp_n", "Realized-vol window (days)", 5, 60, 1, 10,
           help="eVRP = VIX − realized SPY vol of the last N daily returns × √252 (paper: 10)."),
        _n("rebal", "Resize when the target moves by more than (% points)", 0.0, 50.0, 0.5, 2.0,
           help="The position is closed and reopened at the new size at the next open (paper: ±2 points)."),
    ],
    # ---- v1.8: Pineda (2026) — QQQ Opening-Range-Breakout, Retest des gebrochenen Niveaus (Intraday)
    "orb_retest": [
        _c("tf", "Candles", ORB_TF, "5m",
           help="Yahoo only: 5 / 15 / 30 minutes about 60 days, 1 hour about 2 years. The paper uses 1-minute bars "
                "over 9 years — results here rest on far fewer days."),
        _i("or_min", "Opening range (minutes from 9:30 New York)", 5, 120, 5, 15,
           help="Rounded up to whole candles (1-hour candles: 60 minutes or more)."),
        _n("min_exc", "Min. excursion before the retest (%)", 0.0, 2.0, 0.05, 0.20,
           help="After the first breakout of the day the price must first run this far beyond the level (paper 0.20 %)."),
        _n("tol", "Retest tolerance around the level (%)", 0.0, 0.5, 0.01, 0.05),
        _i("window", "Retest window after the breakout (minutes)", 5, 390, 5, 120),
        _i("fast_max", "Trade only retests within … minutes (0 = whole window)", 0, 390, 5, 0,
           help="The paper's strongest finding: retests within 10 minutes continued 69 % of the time, after 60 minutes "
                "26 %."),
        _n("max_mfe", "Max. excursion before the retest (%, 0 = off)", 0.0, 3.0, 0.05, 0.0,
           help="Larger pre-retest runs continued less often (paper Table 12)."),
        _c("confirm", "Retest candle must close back beyond the level", {0: "off", 1: "on"}, 0),
        _c("target", "Target (strategy default)", ORB_TARGET, "mfe"),
        _n("tgt_r", "Target (R)", 0.25, 10.0, 0.25, 1.5, show=[("target", ("r",))]),
        _c("stop", "Stop-loss (strategy default)", ORB_STOP, "or"),
        _n("stop_pct", "Stop distance beyond the level (%)", 0.02, 3.0, 0.01, 0.20, show=[("stop", ("level",))]),
        _i("hold_min", "Close after … minutes (0 = at the session close)", 0, 390, 5, 60,
           help="Paper: outcome measured 60 minutes after the retest. Every trade closes at 16:00 New York at the latest."),
    ],
    # ---- v1.8: Wang et al. (2026) — MACD auf volumen-/volatilitätsgewichtetem Preis, Einstieg λ × Signallinie
    "vp_macd": [
        _c("price", "MACD input", {"vp": "VP price (volume × range volatility × candle body)", "close": "Close (classic)"},
           "vp", help="VP price P* = Σ(close × volume × σ × r) ÷ Σ volume over the last N days (not today), "
                      "σ = std. of (high − low) ÷ close, r = |close − open| ÷ (high − low)."),
        _i("vp_n", "VP window N (days)", 2, 120, 1, 20, show=[("price", ("vp",))],
           help="The paper does not state N; 20 is the lab's default."),
        _i("fast", "Fast EMA", 2, 50, 1, 12),
        _i("slow", "Slow EMA", 5, 200, 1, 26),
        _i("sig", "Signal EMA", 2, 50, 1, 9),
        _n("lam", "λ · entry when MACD crosses above λ × signal", 0.5, 1.2, 0.01, 0.90,
           help="λ < 1 enters before the classic crossover (paper range 0.80–1.00; chosen per index: SPY 0.88, "
                "QQQ 0.98, DIA 0.88 for VP-MACD). Exit: classic cross below the signal line, at the next open."),
    ],
    # ---- v1.8: Mariani (2025) — KAMA-Residuum als z-Score (Mean Reversion; Studie: kein Vorteil nach Reality Check)
    "kama": [
        _c("mode", "Mode", {"revert": "Mean reversion — buy z ≤ −entry, sell short z ≥ +entry (paper)",
                            "trend": "Trend — long while the close is above KAMA, short below"}, "revert"),
        _i("er_n", "Efficiency-ratio window n", 2, 100, 1, 10),
        _i("fast", "Fast span", 2, 30, 1, 2),
        _i("slow", "Slow span", 5, 200, 1, 30),
        _i("z_n", "z-score window w (days)", 5, 250, 1, 20, show=[("mode", ("revert",))]),
        _c("thr", "Entry threshold", {"fixed": "Fixed |z|", "dynamic": "Dynamic: C ÷ (1 − e^(−κH)) + R (paper)"},
           "fixed", show=[("mode", ("revert",))]),
        _n("z_in", "Entry |z| ≥", 0.25, 5.0, 0.05, 2.0, show=[("mode", ("revert",)), ("thr", ("fixed",))]),
        _n("c_z", "C · cost term (z units)", 0.0, 3.0, 0.05, 0.25, show=[("mode", ("revert",)), ("thr", ("dynamic",))],
           help="The paper leaves the units of C and R open; here both are in z-score units."),
        _i("h", "H · horizon (days)", 1, 100, 1, 10, show=[("mode", ("revert",)), ("thr", ("dynamic",))]),
        _n("r_z", "R · risk margin (z units)", 0.0, 5.0, 0.05, 1.5, show=[("mode", ("revert",)), ("thr", ("dynamic",))]),
        _i("k_n", "κ window (days, AR(1) of the residual)", 20, 500, 5, 100,
           show=[("mode", ("revert",)), ("thr", ("dynamic",))]),
        _n("z_out", "Exit when z crosses back to", -2.0, 2.0, 0.05, 0.0, show=[("mode", ("revert",))],
           help="Long: first close with z ≥ this value; short: z ≤ −value. Exit at the next open."),
    ],
    # ---- v3.5: Fibonacci-Rücksetzer (Bild des Besitzers)
    "fib_pull": [
        *_sec("Wave",
              _i("look", "Swing window (candles)", 5, 100, 1, 10,
                 help="Swing high = highest high of this window, swing low = lowest low of the same number of candles before it."),
              _n("imp", "Wave at least X × ATR", 1.0, 15.0, 0.5, 4.0),
              _c("trend", "Trend", {"ema50": "Close above a rising EMA50", "ema200": "… and above the EMA200"}, "ema50", help="Mirrored for shorts."),
              _c("struct", "Higher high and higher low than the wave before", ONOFF, "off"),
              _c("confl", "EMA20 / 50 or an old high inside the 50–61.8 % zone", ONOFF, "off")),
        *_sec("Entry",
              _c("entry", "Entry", {"limit": "Limit order at a Fib level (changed version)", "confirm": "Confirmation candle in the 50–61.8 % zone (your picture)"},
                 "limit", help="Ten universes tested: the confirmation candle never came near 25 % a year."),
              _n("level", "Limit order at the … % level", 20.0, 80.0, 0.1, 38.2, show=[("entry", ("limit",))]),
              _i("slots", "Places = max. positions and orders", 1, 30, 1, 8, show=[("entry", ("limit",))],
                 help="Each position gets 100 % ÷ places. An order that is not filled still blocks its place for that day."),
              _c("candle", "Confirmation candle", {"any": "Close above the previous high or reversal candle", "high": "Close above the previous high",
                                                   "rev": "Reversal candle (engulfing / hammer)"}, "any", show=[("entry", ("confirm",))])),
        *_sec("Stop and sale",
              _c("stop", "Stop below", {"618": "the 61.8 % level", "786": "the 78.6 % level", "low": "the low of the pullback / wave"}, "618"),
              _n("buf_atr", "Stop buffer (× ATR)", 0.0, 3.0, 0.05, 0.5),
              _c("exit", "Sale", {"bounce": "Next open after the first close above the previous day's high",
                                  "targets": "Half at the swing high, rest at the extension (your picture)"}, "bounce"),
              _i("max_days", "At the latest after … candles (0 = no limit)", 0, 60, 1, 10, show=[("exit", ("bounce",))]),
              _n("ext", "Extension for the rest (%)", 110.0, 300.0, 0.1, 161.8, show=[("exit", ("targets",))])),
    ],
    # ---- v3.4: Bollinger-Bänder öffnen sich (Idee des Besitzers)
    "bb_open": [
        _i("bb_n", "Bollinger length (candles)", 5, 200, 1, 20),
        _n("bb_k", "Bollinger width (standard deviations)", 0.5, 4.0, 0.25, 2.0),
        _c("opening", "Bands must be opening", {"on": "Yes — upper band rising and lower band falling", "off": "No"}, "on",
           help="4 coins, daily, 2023-2026: about 40 % a year with this condition; entries without opening bands only 15 %."),
        _n("rsi_min", "RSI(14) at least (long; mirrored for shorts, 0 = off)", 0.0, 80.0, 5.0, 0.0),
        _c("exit", "Exit (strategy default)", {"opp": "Close outside the opposite band", "mid": "Close beyond the middle line"}, "opp"),
        _n("stop_k", "Stop (× ATR from the signal close)", 0.5, 8.0, 0.25, 2.0),
    ],
    # ---- v1.9: öffentlich getestete Strategien — Standardwerte = veröffentlichte Regeln
    "rsi2": [
        _i("rsi_n", "RSI length", 2, 30, 1, 2),
        _n("buy", "Buy when RSI is below", 1.0, 50.0, 1.0, 10.0),
        _n("sell", "Short when RSI is above", 50.0, 99.0, 1.0, 90.0, help="Only used with Direction = short or both."),
        _i("trend_n", "Trend average (days, 0 = off)", 0, 400, 5, 200, help="Longs only above it, shorts only below."),
        _i("exit_n", "Exit average (days)", 2, 60, 1, 5, help="Long: first close above it. Exit at the next open."),
    ],
    "double7": [
        _i("n", "N-day low (buy) / high (sell)", 2, 60, 1, 7),
        _i("trend_n", "Trend average (days, 0 = off)", 0, 400, 5, 200),
    ],
    "ibs": [
        _c("rule", "Rule", {"band": "Band — close far below the 10-day high, exit above yesterday's high",
                            "plain": "Plain — buy a low IBS, sell a high IBS"}, "band"),
        _n("ibs_band", "IBS below", 0.05, 1.0, 0.05, 0.30, show=[("rule", ("band",))]),
        _n("k", "Band: high − k × average range", 0.5, 6.0, 0.25, 2.5, show=[("rule", ("band",))]),
        _i("hi_n", "Band: high of the last N days", 2, 60, 1, 10, show=[("rule", ("band",))]),
        _i("rng_n", "Band: average range (days)", 5, 100, 1, 25, show=[("rule", ("band",))]),
        _n("ibs_in", "Buy when IBS is below", 0.05, 0.5, 0.05, 0.20, show=[("rule", ("plain",))]),
        _n("ibs_out", "Sell when IBS is above", 0.5, 0.95, 0.05, 0.80, show=[("rule", ("plain",))]),
        _i("trend_n", "Trend average (days, 0 = off)", 0, 400, 5, 0),
    ],
    "turn_month": [
        _i("d_in", "Hold from the N-th last trading day", 1, 10, 1, 1, help="1 = the last trading day of the month."),
        _i("d_out", "Until trading day N of the new month", 1, 10, 1, 3, help="Sold at the open after this day."),
    ],
    "sector_trend": [
        _i("n_up", "Upper bands (days)", 5, 200, 5, 20),
        _i("n_dn", "Lower bands (days)", 5, 300, 5, 40),
        _n("k", "Keltner width (× 1.4 × average daily move)", 0.5, 6.0, 0.25, 2.0),
    ],
    "ath_trend": [
        _n("k", "Trailing stop: high − k × ATR", 1.0, 20.0, 0.5, 10.0, help="Paper: 10; tested from 8 to 12."),
        _i("atr_n", "ATR period (days)", 5, 200, 1, 42),
        _n("min_px", "Min. price ($)", 0.0, 1000.0, 1.0, 10.0),
    ],
}

# ---------------------------------------------------------------- v2.0: Qullamaggie / Martin Luk (btlab/traders.py)
TRD_TF = {"1d": "1 day — signal at the close, entry at the next open", "4h": "4 hours — 9:30–13:30 and 13:30–16:00 New York",
          "1h": "1 hour", "30m": "30 minutes", "15m": "15 minutes", "5m": "5 minutes"}
TRD_SMALL = ("4h", "1h", "30m", "15m", "5m")
TRD_WIN = {"any": "Best of 1, 3 and 6 months", "all": "In all three windows", "1m": "1 month", "3m": "3 months",
           "6m": "6 months"}
TRD_MKT = {"off": "Off", "up": "Only while the Nasdaq 10-day average is above the 20-day and both rise",
           "half": "Full size then, half size when mixed, none when both fall",
           "not_down": "Only blocked while the 10-day is below the 20-day and both fall",
           "ema50": "Only while SPY and QQQ close above their 50-day EMA"}                            # v3.0
TRD_STOP = {"day": "Low / high of the entry day so far", "candle": "Low / high of the signal candle",
            "adr": "X × ADR from the entry"}
TRD_MA = {"none": "None", "sma10": "10-day SMA", "sma20": "20-day SMA", "sma50": "50-day SMA", "ema9": "9-day EMA",
          "ema21": "21-day EMA", "ema50": "50-day EMA", "wema9": "9-week EMA"}
TRD_PART = {"off": "Off", "days": "After N trading days, if in profit", "r": "At a profit of X R",
            "adr": "At a profit of X × ADR",
            "ma": "When the close reaches an average"}


TRD_TOP = {"off": "Off", "level": "Turned down from the same level on N days", "double": "Double or triple top",
           "hs": "Head and shoulders", "any": "Any of these"}
_TOP_ON = ("level", "double", "hs", "any")
TRD_TOPSIG = {"early": "First red close after the last high", "neck": "Close below the neckline (classic)"}
TRD_FORM = {"any": "Any base", "triangle": "Triangle: higher lows below a flat top", "contract": "Contraction: the range gets narrower",
            "flag": "Flag: small pullback after a strong rise", "one": "Triangle, contraction or flag",
            # v3.0: aus Swing-Hochs und -Tiefs mit zwei Linien (btlab/bases.py)
            "real": "Any real pattern (all below except megaphone)", "bull_flag": "Bull flag (parallel, falling)",
            "pennant": "Pennant (converging, up to 15 days)", "tri_asc": "Ascending triangle", "tri_sym": "Symmetrical triangle",
            "tri_desc": "Descending triangle", "wedge": "Falling wedge", "rectangle": "Rectangle", "dbl_bottom": "Double bottom",
            "tpl_bottom": "Triple bottom", "inv_hs": "Inverse head and shoulders", "cup_handle": "Cup and handle",
            "contract2": "Contraction (second half ≤ 70 % as wide)", "megaphone": "Megaphone (widening)"}
TRD_LVL = {"top": "Highest high of the base", "body": "Highest candle body (wicks ignored)",
           "tested": "Tested resistance (2 or more swing highs)", "pivot": "Pivot: last swing high after the low of the base",
           "line": "Falling formation line"}
TRD_MOM = {"off": "Off", "macd": "MACD histogram above 0", "rsi60": "RSI (14) at 60 or higher", "wt": "WaveTrend line 1 above line 2",
           "all": "All three"}


def _trd(setup, entry=(), rank=0.0, adr=2.4, dv=10.0, mkt="off", tf="1d", weak=False, stop="day", base=False, x_ma=None,
         tgt=None, part="off", part_ma="sma10", part_pct=33.0, part_be="on", part_n=4, part_r=3.0, max_days=0, short=False,
         or_min=0, or_help="", vol=None, fake=False):
    """Gemeinsamer Aufbau: Chart → Scan → Setup → Einstieg → Stop → Ausstieg."""
    word = "weakest" if weak else "strongest"
    out = _sec("Chart view", _c("tf", "Entry candles", TRD_TF, tf,
               help="Scan and setup always use daily candles; this chooses the candles for entry and stop. Smaller stock "
                    "candles come from Yahoo: 1 hour and 4 hours about 2 years, 5 to 30 minutes about 60 days — the test "
                    "period is shortened to that. Crypto has many years. A signal of the second 4-hour candle enters the next morning."))
    scan = [_n("rank_top", f"Growth rank: only the {word} X % of the universe (0 = off)", 0.0, 100.0, 1.0, rank,
               help="Growth = close ÷ lowest low of 1, 3 or 6 months, ranked every day against all stocks of the universe. "
                    "Qullamaggie: top 1–2 % (website), 3 % (2017), 7 % (2020), out of all US stocks. Inside the S&P 500 a "
                    "wider limit is needed. Ignored with fewer than 10 stocks."),
            _c("rank_win", "Growth window", TRD_WIN, "any", show=[("rank_top", "nonzero")]),
            _n("adr_min", "Min. ADR % (average daily range, 20 days)", 0.0, 30.0, 0.1, adr,
               help="Qullamaggie: 2.4 (2017 / 2020 scans), 4 for himself, 5–6 for small accounts. Luk: no minimum."),
            _n("dv_min", "Min. dollar volume a day ($ million, 20-day average)", 0.0, 5000.0, 5.0, dv,
               help="Qullamaggie: 3.5 (2017), 60 (2020), or 50–100 × the account. Luk: 100 and more."),
            _n("px_min", "Min. price ($)", 0.0, 1000.0, 1.0, 1.0),
            _n("ti_min", "Min. Trend Intensity (0 = off)", 0.0, 200.0, 1.0, 0.0,
               help="100 × 7-day average ÷ 65-day average. His scans: above 90 and above 108.")]
    out += _sec("Scan (evening before)", *scan)
    if not short:
        out += _sec("Market", _c("mkt", "Market filter (Nasdaq 100, QQQ)", TRD_MKT, mkt,
                                 help="Qullamaggie trades breakouts only in the first state and none in the last. The mixed "
                                      "state is not defined in the notes; half size is a suggestion."))
    out += _sec("Setup", *setup)
    ent = list(entry)
    if or_min is not None:
        ent.append(_i("or_min", "Opening range (minutes, 0 = none)", 0, 240, 5, or_min, show=[("tf", TRD_SMALL)],
                      help=or_help or "The candle must also close beyond the range of the first X minutes, rounded up to whole "
                                      "candles. Qullamaggie uses the first 1, 5 or 60 minutes."))
    if vol is not None:
        ent.append(_n("vol_x", "Volume ≥ X × the 50-day average (0 = off)", 0.0, 50.0, 0.1, vol,
                      help="Daily candles: the whole day. Smaller candles: volume so far, compared with the same time of day "
                           "(Breakout: average of the last 20 sessions). The number is a suggestion."))
    if ent:
        out += _sec("Entry", *ent)
    so = dict(TRD_STOP, base="Low of the base") if base else TRD_STOP
    out += _sec("Stop", _c("stop", "Stop-loss (strategy default)", so, stop,
                           help="With 1-day candles the first two are the same: low (short: high) of the signal day."),
                _n("stop_k", "Stop distance (× ADR)", 0.1, 10.0, 0.1, 1.0, show=[("stop", ("adr",))]),
                _n("stop_max", "Skip the trade if the stop is wider than X × ADR (0 = off)", 0.0, 10.0, 0.25, 0.0,
                   help="Qullamaggie: 1 × ADR. On daily candles that removes more than half of the breakouts, so it starts "
                        "switched off."),
                _n("stop_adr", "Stop at least X × ADR from the entry (0 = off)", 0.0, 10.0, 0.25, 0.0,
                   help="v2.1: a closer stop is moved out to this distance. ADR is the average daily range, so the distance "
                        "is the same for every candle size (the ATR setting under Exits uses the entry candles)."))
    ex = []
    if x_ma is not None:
        ex.append(_c("x_ma", "Exit on the first close " + ("above" if short else "below"), TRD_MA, x_ma,
                     help="Checked at the daily close, sold at the next open."))
    if tgt is not None:
        ex.append(_c("tgt_ma", "Target: first close that reaches", TRD_MA, tgt,
                     help="Checked at the daily close, closed at the next open. No trade if it is already reached."))
    if not short:
        ex += [_c("top", "Sell when a top forms", TRD_TOP, "off",
                  help="v2.4. All since the entry. Same level: on N days the high came within 0.5 × ADR of the highest "
                       "high and no day closed above it. Double / triple top: the last two swing highs are within 0.5 × ADR "
                       "of each other. Head and shoulders: a higher high "
                       "between two lower ones that are within 1 × ADR of each other. The numbers are suggestions."),
               _c("top_sig", "… sold at", TRD_TOPSIG, "early", show=[("top", _TOP_ON)],
                  help="v2.4: checked at the daily close, sold at the next open. The low between the highs is the neckline."),
               _i("top_days", "… N days at the same level", 2, 20, 1, 3, show=[("top", ("level", "any"))],
                  help="v2.4: the days need not be in a row."),
               _n("top_adr", "… only if the top is at least X × ADR above the entry (0 = always)", 0.0, 20.0, 0.25, 1.0,
                  show=[("top", _TOP_ON)], help="v2.4: a top needs a rise before it. Suggestion."),
               _n("top_sw", "… a high counts after a fall of X × ADR", 0.25, 5.0, 0.25, 0.75,
                  show=[("top", ("double", "hs", "any"))],
                  help="v2.4: smaller = more and earlier tops, also in normal pullbacks. Suggestion.")]
    if fake:
        ex.append(_i("fake_n", "Fake breakout: sell if it closes back below the base top within N days (0 = off)", 0, 60, 1, 0,
                     help="v2.3: trading days since the entry. Checked at the daily close, sold at the next open."))
    ex += [_c("part", "Partial sale" if not short else "Partial cover", TRD_PART, part),
           _i("part_n", "Partial after (trading days)", 1, 60, 1, part_n, show=[("part", ("days",))],
              help="Qullamaggie: 3–5 days."),
           _n("part_r", "Partial at (R)", 0.5, 30.0, 0.5, part_r, show=[("part", ("r",))],
              help="Luk sells about 15 % 'into strength'; 3 R is a suggestion."),
           _n("part_adr", "Partial at (× ADR)", 0.5, 30.0, 0.5, 3.0, show=[("part", ("adr",))],
              help="v2.1: distance from the entry in average daily ranges, independent of the stop. Suggestion."),
           _c("part_ma", "Partial at this average", {k: v for k, v in TRD_MA.items() if k != "none"}, part_ma,
              show=[("part", ("ma",))]),
           _n("part_pct", "Part sold (%)", 5.0, 95.0, 5.0, part_pct, show=[("part", ("days", "r", "ma", "adr"))],
              help="Qullamaggie: 33–50 %. Luk: about 15 %."),
           _c("part_be", "Then move the stop to the entry", ONOFF, part_be, show=[("part", ("days", "r", "ma", "adr"))]),
           _n("tgt_adr", "Sell everything at X × ADR from the entry (0 = off)", 0.0, 50.0, 0.5, 0.0,
              help="v2.1: works inside the candle, only while Exits → Take-profit is 'Strategy default'. Suggestion."),
           _i("max_days", "Close after N trading days (0 = off)", 0, 250, 1, max_days)]
    return out + _sec("Exit", *ex)


def _base_fields(bmin, bmax, move, depth, move_n=63):
    return [_n("move_min", "Prior move (%)", 0.0, 1000.0, 5.0, move, help="Top of the base ÷ lowest low before it. "
               "Qullamaggie: 30–100 % and more within 1–3 months."),
            _i("move_n", "Prior move within (days)", 5, 252, 1, move_n),
            _i("base_min", "Sideways phase, min. days", 1, 120, 1, bmin, help="Trading days since the highest high. "
               "Qullamaggie: two weeks to two months."),
            _i("base_max", "Sideways phase, max. days", 5, 250, 1, bmax),
            _n("depth_max", "Max. depth below the top (%)", 1.0, 90.0, 1.0, depth, help="Suggestion.")]


_CHASE = (lambda: _n("chase", "Skip if the entry is more than X × ADR beyond the level (0 = off)", 0.0, 10.0, 0.25, 0.0))
_GAPUP = (lambda: _c("gap_up", "The day must open with a gap up", ONOFF, "on",
                     help="Luk shorts gap-ups; for Qullamaggie a gap is common but not required."))

TRD_DIV = {"off": "Off", "rsi": "RSI (14)", "macd": "MACD histogram", "wt": "WaveTrend", "any": "Any of the three"}
_CLOSE = [("ent", ("close",))]                                   # v3.1: nur beim Einstieg nach dem Schluss der Ausbruchskerze bekannt

PARAM_SPEC.update({
    "qm_breakout": _trd(
        _base_fields(10, 40, 30.0, 25.0) + [
            _c("tr21", "Price above the rising 21-day EMA", {"off": "Off", "on": "On the evening before the breakout",
                                                              "hold": "On every close of the base"}, "off",
               help="v3.1. Dynamic support for swing continuations. The EMA must be higher than 5 days earlier."),
            _c("tr50", "50-day average as the floor", {"off": "Off", "sma": "50-day SMA", "ema": "50-day EMA"}, "off",
               help="v3.1. The average rises and no close of the base was below it."),
            _n("atr_avg", "Shrinking ATR: ATR 14 ≤ X × its 50-day average (0 = off)", 0.0, 3.0, 0.05, 0.0,
               help="v3.1. Measured on the evening before the breakout. 1.0 = not above its average, 0.8 = clearly quieter."),
            _n("atr_rng", "ATR 14 in the lowest X of its 60-day range (0 = off)", 0.0, 1.0, 0.05, 0.0,
               help="v3.1. 0.25 = the lowest quarter between the smallest and the largest ATR of the last 60 days."),
            _c("div", "Positive divergence in the base", TRD_DIV, "off",
               help="v3.1. Compares two swing lows of the base, one after the other, with the indicator on the same days."),
            _c("div_kind", "… type of divergence", {"both": "Regular or hidden", "regular": "Regular: lower low, indicator higher",
                                                    "hidden": "Hidden: higher low, indicator lower"}, "both",
               show=[("div", ("rsi", "macd", "wt", "any"))],
               help="v3.1. Regular = selling loses power. Hidden = the trend goes on. With 'Last swing low above the one before' the "
                    "newest pair can only be hidden; a regular one must come from an earlier pair."),
            _c("gc", "50-day average above the 200-day average", ONOFF, "off", help="v3.0. Long-term trend of the stock."),
            _c("hl", "Higher lows in the base", ONOFF, "off",
               help="On: lowest low of the second half above the lowest low of the first half."),
            _c("form", "Formation", TRD_FORM, "one",
               help="v2.3. Contraction: the second half of the base is at most 70 % as wide as the first. Triangle: a "
                    "contraction with higher lows and at least 2 days near the top (within 0.5 × ADR). Flag: the base gives back "
                    "at most a third of the rise. v3.0: the entries from 'Any real pattern' on are drawn from confirmed swing highs "
                    "and lows with two lines. The numbers are suggestions."),
            _c("vixfix", "Williams Vix Fix in the base", {"off": "Off", "none": "No panic signal allowed", "has": "Panic signal needed"},
               "off", help="v3.0. Panic signal = green Vix Fix bar (22, 20, 2.0, 0.85 × 50-day high). A base without one was calm. "
                           "In the 10-year test 'none' was the best single base filter."),
            _c("swing", "Last swing low above the one before", {"off": "Off", "hl": "On"}, "hl",
               help="v3.0, on by default since v3.1. Swing low = lower than 2 candles left and right (1 in bases under 12 "
                    "days). Structure turns up."),
            _c("squeeze", "Squeeze in the last 10 days of the base", ONOFF, "off",
               help="v3.0, optional again since v3.2. Bollinger Bands (20, 2) inside the Keltner channel (20, 1.5 × ATR). After a rise "
                    "of 35 % the bands stay wide for weeks, so few bases reach it."),
            _n("dry_x", "Quiet volume: last 5 base days ≤ X × the 50-day average (0 = off)", 0.0, 5.0, 0.05, 0.0,
               help="v3.0. O'Neil / Minervini: volume dries up before the breakout. 0.8 in the 10-year test."),
            _n("tight_max", "Tight: 5-day width ≤ X × ADR (0 = off)", 0.0, 10.0, 0.1, 2.5,
               help="Suggestion. A typical S&P 500 stock has 2.3; test 1.5 and 2.0."),
            _c("near_ma", "Rides the averages", {"1020": "10 or 20-day", "102050": "10, 20 or 50-day"}, "1020"),
            _n("near_max", "Near: close ≤ X × ADR from one of them (0 = off)", 0.0, 10.0, 0.1, 1.5, help="Suggestion.")],
        entry=[_c("ent", "Entry", {"close": "Candle closes above the breakout level (a wick does not count)",
                                   "stop": "Stop order above the level, sold if the day closes back below it"}, "close",
                  help="v3.1. Breakout level = highest high of the base. Close: buys at the next open. Stop order: it is placed on the "
                       "evening before and fills inside the day at the order price, or at the open after a gap; volume and candle "
                       "size are not known then, so those rules do not apply. Strict invalidation: a close back below the level is "
                       "sold at the next open."),
               _n("trig_adr", "Stop order X × ADR above the level", 0.0, 3.0, 0.05, 0.05, show=[("ent", ("stop",))],
                  help="v3.1. A small distance avoids fills by a wick of a few cents. Suggestion."),
               _c("zone", "Close outside the compression zone", {"off": "Off", "bb": "Above the upper Bollinger Band (20, 2)",
                                                                  "kc": "Above the upper Keltner Channel (20, 1.5 × ATR)",
                                                                  "both": "Above both"}, "off",
                  help="v3.1. Bands of the breakout candle itself, on the chosen candle size."),
               _n("tr_atr", "Wide-range candle: true range ≥ X × ATR 14 (0 = off)", 0.0, 10.0, 0.1, 0.0,
                  help="v3.1. High to low, including a gap, against the average range before the breakout. 1.5 = clearly wider."),
               _n("rng_adr", "Range of the day ≥ X × ADR (0 = off)", 0.0, 5.0, 0.05, 0.0,
                  help="His alert during the day: 0.55."), _CHASE(),
               _c("lvl_by", "Breakout level", TRD_LVL, "top",
                  help="v3.0. The candle must CLOSE above this level; a wick alone never counts. Only the first close above it is "
                       "the breakout. Swing highs count only after they are confirmed. In the 10-year test the highest high of the "
                       "base was best."),
               _c("green", "Breakout candle must close green", ONOFF, "on",
                  help="v2.3: close above its open and above the previous close."),
               _n("bo_pos", "Close in the upper part of the breakout candle (0 = off)", 0.0, 1.0, 0.05, 0.0,
                  help="v2.3: 0.7 = in the top 30 % of its range. Long upper wicks are typical for fake breakouts. Suggestion."),
               _n("brk_adr", "Close at least X × ADR above the base top (0 = off)", 0.0, 5.0, 0.05, 0.25,
                  help="v2.3: a breakout of a few cents does not count. Suggestion: 0.25. Measured from the breakout level."),
               _c("sweep", "A wick above the top without a close above it",
                  {"off": "Starts a new base", "on": "Keeps the base (liquidity sweep)"}, "off",
                  help="v3.0. Keeps: a high up to 0.5 × ADR above the older top that closes back below it does not reset the day "
                       "count; the close must then beat the highest wick. 0.5 is a suggestion."),
               _n("body_atr", "Strong candle: body ≥ X × ATR 14 (0 = off)", 0.0, 5.0, 0.05, 0.0,
                  help="v3.0. Displacement: close minus open against the average range before the breakout. 1.0 in the test."),
               _c("mom", "Momentum on the breakout candle", TRD_MOM, "off",
                  help="v3.0. MACD 12 / 26 / 9, RSI 14, WaveTrend 10 / 21 on the chosen candle size."),
               _c("line1", "The falling formation line broke first", ONOFF, "off",
                  help="v3.0. A falling line over the swing highs of the base was broken by a close on or before the breakout."),
               _i("conf_n", "Confirmation: wait for N more green candles above the top (0 = off)", 0, 5, 1, 1,
                  help="v2.3, since v2.5 for all candle sizes (days, 4 hours, 1 hour …): buys at the open after the Nth green candle "
                       "that closes above the base top. Nobody can know at the open how the bought candle will close — this is "
                       "the version that can be traded."),
               _i("conf_wait", "… wait at most X candles for it", 1, 30, 1, 5, show=[("conf_n", "nonzero")],
                  help="v2.6: a red candle is never bought, but the wait goes on while the price stays above the base top. A close "
                       "back inside the base cancels the trade. 1 = only the very next candle. Suggestion.")],
        rank=20.0, mkt="up", base=True, x_ma="sma20", vol=1.0, fake=True) + [
            _c("vol_n", "… average of the last", {"20": "20 days", "50": "50 days"}, "20", show=[("vol_x", "nonzero")],
               help="v3.1. The days before the breakout. Smaller candles always use the same time of day in the last 20 sessions.")],
    "qm_ep": _trd(
        [_n("gap_min", "Gap up at the open (%)", 1.0, 100.0, 0.5, 10.0, help="Qullamaggie: 10 % and more."),
         _i("out_n", "Opens above the high of the last N days (0 = off)", 0, 250, 5, 60, help="Suggestion for 'gaps out of "
            "a long range'."),
         _n("prior_max", "Max. rise above the 6-month low before the gap (%, 0 = off)", 0.0, 1000.0, 5.0, 0.0,
            help="Qullamaggie prefers stocks that did not rally in the 3–6 months before."),
         _i("gap_prior", "Skip after N such gaps within a year (0 = off)", 0, 20, 1, 2,
            help="A third gap in a row rarely follows through."),
         _n("close_pos", "Close in the upper part of the day (0 = off)", 0.0, 1.0, 0.05, 0.5, show=[("tf", ("1d",))],
            help="0.5 = upper half. Suggestion for daily candles, replaces the opening-range high.")],
        entry=[], adr=0.0, x_ma="sma20", vol=3.0, or_min=5),
    "qm_bounce": _trd(
        [_n("drop_min", "Drop from the high (%)", 5.0, 95.0, 1.0, 40.0, help="Notes: 40–60 % and more. Website: 50–60 %."),
         _i("drop_n", "Drop within (days)", 2, 60, 1, 10, help="'A few days' — 10 is a suggestion.")],
        or_min=None, tgt="sma20", part="ma", part_pct=50.0, max_days=5),
    "qm_parabolic": _trd(
        [_n("run_min", "Rise from the low (%)", 10.0, 2000.0, 5.0, 50.0,
            help="Qullamaggie: large caps 50–100 % and more, small caps 300–1000 %."),
         _i("run_n", "Rise within (days)", 3, 120, 1, 15, help="'A few days or weeks' — 15 is a suggestion."),
         _i("up_days", "Higher closes in a row", 0, 20, 1, 3, help="Qullamaggie: 3–5 and more.")],
        short=True, tgt="sma20", part="ma", part_pct=50.0, or_min=5,
        or_help="Entry when a candle closes below the low of the first X minutes, rounded up to whole candles."),
    "qm_lostmo": _trd(_base_fields(15, 40, 50.0, 25.0, 126), short=True, tgt="sma50", or_min=None),
    "ml_pullback": _trd(
        [_n("clu_max", "EMA 9 / 21 / 50 within X × ADR (0 = off)", 0.0, 20.0, 0.1, 1.0, help="Suggestion; 'close together' "
            "in the notes. The order 9 > 21 > 50 and a rising 21 EMA are always required."),
         _n("lb_max", "Big base: range of the year before ≤ X % (0 = off)", 0.0, 1000.0, 10.0, 0.0,
            help="Luk wants a base of 1 to 1.5 years. High ÷ low of the 250 days that end 20 days ago. Suggestion."),
         _c("pull_ma", "Dips below and takes back", {"any": "9 or 21 EMA", "ema9": "9 EMA", "ema21": "21 EMA"}, "any")],
        rank=20.0, dv=100.0, adr=0.0, stop="candle", or_min=None, x_ma="ema9", part="r", part_pct=15.0, part_be="off"),
    "ml_bounce": _trd(
        [_n("gap_min", "Gap down at the open (%)", 0.5, 50.0, 0.5, 3.0, help="His examples: QQQ about 3 %, semiconductors "
            "about 8 %."),
         _i("trend_n", "Uptrend: close above the N-day average (0 = off)", 0, 400, 10, 200, help="Suggestion."),
         _c("reclaim", "Must close back above yesterday's low", ONOFF, "off")],
        dv=100.0, adr=0.0, stop="candle", or_min=None, tgt="ema21", part_be="off"),
    "ml_parabolic": _trd(
        [_n("ext_min", "Distance above the 9-week EMA (× ADR)", 1.0, 50.0, 0.5, 10.0, help="Gold in January: about 10."),
         _i("trend_n", "Long uptrend: close above the N-day average (0 = off)", 0, 400, 10, 200, help="Suggestion."),
         _GAPUP()],
        dv=100.0, adr=0.0, short=True, or_min=None, tgt="ema21", max_days=3, part_be="off"),
    "ml_pullshort": _trd(
        [_c("res_ma", "Rally into this falling average", {"ema9": "9 EMA", "ema21": "21 EMA", "ema50": "50 EMA"}, "ema21"),
         _GAPUP()],
        rank=20.0, dv=100.0, adr=0.0, weak=True, short=True, x_ma="none", max_days=3, part_be="off", or_min=5,
        or_help="Entry when a candle closes below the low of the first X minutes (Luk: the first 5-minute candle)."),
    "ml_fakeout": _trd(
        [_n("run_min", "Earlier run (%)", 20.0, 5000.0, 10.0, 100.0, help="Within 126 days. Suggestion."),
         _n("drop_min", "Drop after the peak (%)", 5.0, 95.0, 5.0, 30.0, help="SanDisk fell more than 50 %. Suggestion."),
         _n("near_pk", "New base within X % of the old peak", 1.0, 90.0, 1.0, 20.0, help="Suggestion.")],
        dv=100.0, adr=0.0, short=True, or_min=None, tgt="ema21", max_days=3, part_be="off"),
})

# v3.1 (Wunsch des Besitzers): Reihenfolge und Überschriften des Breakout-Formulars; "fix" = fest eingebaut, nicht mehr wählbar
BO_FIX = {"lvl_by": "top", "conf_wait": 5, "or_min": 0, "stop_max": 0.0, "stop_adr": 0.0, "hl": "off", "rng_adr": 0.0}
_BO_ORDER = [
    ("Prior move and base", "move_min move_n base_min base_max depth_max sweep"),
    ("Trend alignment", "tr21 tr50 gc near_ma near_max"),
    ("Volatility contraction", "atr_avg atr_rng squeeze tight_max dry_x vixfix"),
    ("Structure of the base", "swing form line1 div div_kind"),
    ("Entry: close or stop order", "ent trig_adr green brk_adr bo_pos zone conf_n chase"),
    ("Expansion on the breakout candle", "vol_x vol_n tr_atr body_atr mom")]


def _bo_form(spec):
    by = {f["key"]: f for f in spec}
    keys = [k for _, ks in _BO_ORDER for k in ks.split()]
    for k, v in BO_FIX.items():
        by[k]["fix"] = v
    for k in ("green", "brk_adr", "bo_pos", "zone", "conf_n", "vol_x", "vol_n", "tr_atr", "body_atr", "mom"):
        by[k]["also"] = _CLOSE
    by["vol_x"].update(label="Breakout RVOL: volume ≥ X × its average (0 = off)",
                       help="Relative volume of the breakout candle. 1.5–2 = clearly more buyers than usual. Daily candles: the whole "
                            "day. Smaller candles: volume so far, against the same time of day.")
    mid = [f for nm, ks in _BO_ORDER for f in _sec(nm, *(by[k] for k in ks.split()))]
    head = [f for f in spec if f["sec"] in ("Chart view", "Scan (evening before)", "Market")]
    tail = [f for f in spec if f["key"] not in keys and f not in head and "fix" not in f]
    return head + mid + tail + [by[k] for k in BO_FIX]


PARAM_SPEC["qm_breakout"] = _bo_form(PARAM_SPEC["qm_breakout"])
# ---------------------------------------------------------------- v3.3: eigene Suche (btlab/own.py)
PARAM_SPEC.update({
    "dip_limit": [
        *_sec("Evening scan",
              _n("rank_top", "12-month return among the best (% of all liquid stocks)", 1.0, 50.0, 1.0, 5.0,
                 help="Compared with every stock that trades at least 10M $ a day on that day (index universe: its members)."),
              _n("min_adr", "Min. ADR (%)", 0.0, 20.0, 0.5, 4.0, help="Average daily range of the last 20 days."),
              _n("min_dv", "Min. dollar volume (M $ a day)", 0.0, 1000.0, 5.0, 20.0),
              _n("min_px", "Min. price ($)", 0.0, 1000.0, 1.0, 5.0),
              _i("trend_n", "Close above its N-day average (0 = off)", 0, 400, 10, 200),
              _n("rsi_max", "RSI(2) below", 1.0, 60.0, 1.0, 10.0, help="A sharp drop of one to three days.")),
        *_sec("Orders for the next day",
              _n("lim_atr", "Limit order X × ATR below the close (0 = buy at the open)", 0.0, 3.0, 0.05, 0.75,
                 help="The heart of the strategy: without the limit it loses its edge."),
              _i("slots", "Places = max. positions and orders", 1, 30, 1, 5,
                 help="Each position gets 100 % ÷ places. More places: smaller drawdown, less return.")),
        *_sec("Sale",
              _c("exit", "Sell at the open after", {"prev_high": "the first close above the previous day's high",
                                                    "sma5": "the first close above the 5-day average"}, "prev_high"),
              _i("max_days", "At the latest after … trading days (0 = no limit)", 0, 60, 1, 10),
              _n("stop_atr", "Emergency stop X × ATR below the entry (0 = off)", 0.0, 10.0, 0.5, 4.0,
                 help="Tight stops cost return here: a dip often goes a little deeper before it turns.")),
    ],
    "nq_trend": [
        *_sec("Instrument",
              _c("etf", "ETFs", {"3x": "3× (TQQQ, UPRO, TNA, SOXL)", "2x": "2× (QLD, SSO, UWM, USD)", "1x": "1× (QQQ, SPY, IWM, SMH)"}, "3x"),
              _c("extra", "More trades: dips in other indices with free cash",
                 {"off": "Off — Nasdaq only", "spy_iwm": "S&P 500 + Russell 2000 (RSI(2) dips)", "smh": "Semiconductors (same dip rule)",
                  "all": "All three"}, "spy_iwm",
                 help="Four to six times as many dip trades. Tested back to 2001: about the same return as Nasdaq only, deeper drawdown.")),
        *_sec("Trend part",
              _c("trend", "Trend part", ONOFF, "on"),
              _i("sma_n", "QQQ above its N-day average", 20, 400, 10, 200, show=[("trend", ("on",))]),
              _n("trend_vol", "Target volatility (% p.a.)", 5.0, 100.0, 5.0, 30.0, show=[("trend", ("on",))],
                 help="Size = target ÷ (leverage × volatility of QQQ), at most 100 %.")),
        *_sec("Dip part",
              _c("dip", "Dip part", ONOFF, "on"),
              _n("dip_vol", "Target volatility in a dip (% p.a.)", 5.0, 150.0, 5.0, 45.0),
              _n("dip_k", "Close below the 10-day high by X average ranges", 0.5, 6.0, 0.25, 2.5, show=[("dip", ("on",))]),
              _n("dip_ibs", "Close in the lowest … of the day's range", 0.05, 1.0, 0.05, 0.3, show=[("dip", ("on",))])),
        *_sec("Size",
              _i("vol_n", "Volatility window (days)", 5, 120, 5, 20),
              _n("step", "Size steps (% points)", 5.0, 50.0, 5.0, 10.0, help="Larger steps = fewer orders.")),
    ],
    "trend_duo": [
        _n("share", "Share of the cloud rule (% of a coin's position, the rest is Donchian)", 5.0, 95.0, 5.0, 50.0),
        *_sec("Cloud breakout (Leading Span A / B)",
              _n("stop_pct", "Stop-loss X % beyond the cloud line", 0.0, 20.0, 0.25, 1.5),
              _i("conf_n", "Wait N days outside the cloud", 0, 10, 1, 1),
              _n("brk_min", "Close at least X % beyond the cloud", 0.0, 20.0, 0.25, 1.5),
              _c("macd", "MACD", {"off": "Off", "zero": "Above the zero line (short: below)"}, "zero")),
        *_sec("Donchian breakout",
              _i("n_entry", "Channel (days)", 5, 250, 1, 55),
              _i("ema_n", "On the right side of the EMA (days, 0 = off)", 0, 400, 5, 50),
              _n("atr_ratio", "ATR at least X × its 50-day average", 0.0, 3.0, 0.05, 0.8),
              _n("stop_k", "Stop-loss X × ATR", 0.5, 10.0, 0.25, 2.0),
              _i("trail_ch", "Trailing stop at the N-day low / high", 2, 200, 1, 20)),
    ],
})

# ---------------------------------------------------------------- filtreler
VOLX = "VIX (crypto: 30-day realized volatility, % p.a.)"
FILTER_SPEC = [
    _c("trend_long", "Trend filter · longs", {"off": "Off", "sma": "Longs only while the index is above its SMA",
                                             "band": "Longs only above the SMA (band + confirmation days)"}, "off"),
    _c("trend_short", "Trend filter · shorts", {"off": "Off", "sma": "Shorts only while the index is below its SMA",
                                               "band": "Shorts only below the SMA (band + confirmation days)"}, "off"),
    _i("trend_n", "Index SMA length (days)", 20, 400, 10, 200,
       show=[("trend_long", ("sma", "band")), ("trend_short", ("sma", "band"))]),
    _n("trend_band", "Band around the SMA (%)", 0.0, 10.0, 0.5, 2.0,
       show=[("trend_long", ("band",)), ("trend_short", ("band",))]),
    _i("trend_confirm", "Confirmation (days in a row)", 1, 20, 1, 3,
       show=[("trend_long", ("band",)), ("trend_short", ("band",))]),
    _c("vol", "Volatility filter — " + VOLX, {"off": "Off", "below": "Only below the upper level",
                                              "above": "Only at or above the lower level",
                                              "between": "Only between the lower and the upper level"}, "off"),
    _n("vix_lo", "Lower VIX level", 5.0, 80.0, 0.5, 20.0, show=[("vol", ("above", "between"))], asset="equity"),
    _n("vix_hi", "Upper VIX level", 5.0, 100.0, 0.5, 30.0, show=[("vol", ("below", "between"))], asset="equity"),
    _n("rv_lo", "Lower volatility level (% p.a.)", 5.0, 300.0, 1.0, 50.0, show=[("vol", ("above", "between"))],
       asset="crypto"),
    _n("rv_hi", "Upper volatility level (% p.a.)", 5.0, 300.0, 1.0, 80.0, show=[("vol", ("below", "between"))],
       asset="crypto"),
    _c("vix_rel", "VIX vs. its own average", {"off": "Off",
                                              "below": "Only when the VIX is below ratio × its average (fear easing)",
                                              "above": "Only when the VIX is at or above ratio × its average (fear spike)"},
       "off"),
    _i("vix_ma_n", "VIX average (days)", 2, 250, 1, 20, show=[("vix_rel", ("below", "above"))]),
    _n("vix_ratio", "Ratio (VIX ÷ average)", 0.5, 3.0, 0.05, 1.0, show=[("vix_rel", ("below", "above"))]),
    _c("vix_rank", "VIX percentile rank", {"off": "Off", "below": "Only when the VIX rank is below the level",
                                           "above": "Only when the VIX rank is at or above the level"}, "off"),
    _i("vix_rank_n", "Rank window (days)", 20, 1260, 10, 252, show=[("vix_rank", ("below", "above"))]),
    _n("vix_rank_cut", "Rank level (%)", 1.0, 99.0, 1.0, 50.0, show=[("vix_rank", ("below", "above"))]),
    _c("vix_term", "VIX term structure (VIX ÷ VIX3M)", {"off": "Off",
                                                        "contango": "Only in contango (VIX below ratio × VIX3M — calm)",
                                                        "backwardation": "Only in backwardation (VIX ≥ ratio × VIX3M — "
                                                                         "stress)"}, "off", asset="equity"),
    _n("term_ratio", "Ratio (VIX ÷ VIX3M)", 0.7, 1.3, 0.01, 1.0, show=[("vix_term", ("contango", "backwardation"))],
       asset="equity"),
    _c("panic", "Panic filter (shorts)", {"off": "Off", "on": "No new shorts in panic phases (index below its SMA, "
                                                              "VIX high, rebound from the low)"}, "off"),
    _i("panic_sma", "Panic · index SMA (days)", 20, 400, 10, 200, show=[("panic", ("on",))]),
    _n("panic_vix", "Panic · VIX above", 10.0, 100.0, 0.5, 30.0, show=[("panic", ("on",))], asset="equity"),
    _n("panic_rv", "Panic · volatility above (% p.a.)", 10.0, 300.0, 1.0, 80.0, show=[("panic", ("on",))],
       asset="crypto"),
    _n("panic_rebound", "Panic · rebound from the low (%)", 0.5, 30.0, 0.5, 5.0, show=[("panic", ("on",))]),
    _i("panic_n", "Panic · low of the last N days", 3, 60, 1, 10, show=[("panic", ("on",))]),
    _c("breadth", "Market breadth", {"off": "Off", "on": "Longs only if more than X % of the universe is above its "
                                                         "SMA200 (shorts: below X %)"}, "off"),
    _n("breadth_cut", "Breadth level X (%)", 5.0, 95.0, 1.0, 50.0, show=[("breadth", ("on",))]),
    _c("chop", "Sideways / choppy filter", {"off": "Off", "on": "No entries while the index efficiency ratio is below "
                                                               "the level"}, "off"),
    _i("chop_n", "Efficiency ratio length (days)", 10, 300, 5, 100, show=[("chop", ("on",))]),
    _n("chop_cut", "Efficiency ratio below", 0.01, 0.9, 0.01, 0.10, show=[("chop", ("on",))]),
    _c("stock_trend", "Stock trend", {"off": "Off", "sma": "Longs only above the stock's own SMA (shorts below)",
                                      "ema": "Longs only above the stock's own EMA (shorts below)"}, "off"),
    _i("stock_n", "Stock MA length (days)", 5, 400, 5, 200, show=[("stock_trend", ("sma", "ema"))]),
    _c("atr_regime", "Stock ATR regime (Poluri)", {"off": "Off",
                                                   "above": "Only when the stock's ATR ≥ ratio × its average "
                                                            "(volatility expanding)",
                                                   "below": "Only when the stock's ATR < ratio × its average"}, "off"),
    _i("atr_n", "ATR period (days)", 2, 100, 1, 14, show=[("atr_regime", ("above", "below"))]),
    _i("atr_avg_n", "ATR average (days)", 5, 300, 5, 50, show=[("atr_regime", ("above", "below"))]),
    _n("atr_ratio", "Ratio (ATR ÷ average)", 0.3, 3.0, 0.05, 1.0, show=[("atr_regime", ("above", "below"))]),
    _c("gap", "Gap filter (entry)", {"off": "Off", "on": "Skip the entry if the opening gap exceeds X × ATR"}, "off"),
    _n("gap_atr", "Max. opening gap (× ATR)", 0.1, 10.0, 0.1, 1.0, show=[("gap", ("on",))]),
    _i("earn_in", "No entry when the earnings report is within X trading days (0 = off)", 0, 30, 1, 0),
]

# ---------------------------------------------------------------- çıkışlar
TRAILS = ("chandelier", "atr_close", "pct", "supertrend", "psar", "ma", "channel")
EXIT_SPEC = [
    _c("stop", "Stop-loss", {"strategy": "Strategy default", "atr": "ATR multiple from entry", "pct": "Percent from entry",
                             "swing": "Swing low / high of the last N bars", "none": "No stop-loss (risky)"},
       "strategy"),
    _n("stop_atr_k", "Stop · × ATR", 0.25, 20.0, 0.25, 2.0, show=[("stop", ("atr",))]),
    _i("stop_atr_n", "Stop · ATR period", 2, 100, 1, 14, show=[("stop", ("atr",))]),
    _n("stop_pct", "Stop · percent", 0.25, 50.0, 0.25, 8.0, show=[("stop", ("pct",))]),
    _i("stop_swing_n", "Stop · swing window (bars)", 2, 250, 1, 10, show=[("stop", ("swing",))]),
    _c("target", "Take-profit", {"strategy": "Strategy default", "r": "R multiple (whole position)",
                                 "atr": "ATR multiple (whole position)", "pct": "Percent (whole position)",
                                 "partial": "Partial: TP1 for a part, then TP2 or the stop / trailing for the rest",
                                 "none": "No target"}, "strategy"),
    _n("tgt_r", "Target · R", 0.25, 50.0, 0.25, 2.0, show=[("target", ("r",))]),
    _n("tgt_atr_k", "Target · × ATR", 0.25, 50.0, 0.25, 3.0, show=[("target", ("atr",))]),
    _i("tgt_atr_n", "Target · ATR period", 2, 100, 1, 14, show=[("target", ("atr",))]),
    _n("tgt_pct", "Target · percent", 0.25, 500.0, 0.25, 10.0, show=[("target", ("pct",))]),
    _c("part_unit", "TP1 / TP2 measured in", {"r": "R (risk to the stop)", "atr": "ATR 14", "pct": "Percent"}, "r",
       show=[("target", ("partial",))]),
    _n("part_r", "TP1 · R / ATR / %", 0.25, 100.0, 0.25, 1.5, show=[("target", ("partial",))]),
    _n("part_pct", "TP1 · share sold (%)", 5.0, 95.0, 5.0, 40.0, show=[("target", ("partial",))]),
    _n("part_r2", "TP2 · R / ATR / % (0 = none, the rest runs)", 0.0, 200.0, 0.25, 3.0, show=[("target", ("partial",))]),
    _c("trail", "Trailing stop", {"strategy": "Strategy default",
                                  "chandelier": "Chandelier: highest high since entry − k × ATR",
                                  "atr_close": "Close − k × ATR (Poluri)", "pct": "Percent below the highest high",
                                  "supertrend": "SuperTrend band: mid-price − k × ATR", "psar": "Parabolic SAR",
                                  "ma": "Exit when the close crosses the moving average",
                                  "channel": "Donchian channel: lowest low of the last N bars",
                                  "none": "No trailing stop"}, "strategy"),
    _n("trail_k", "Trail · k (× ATR)", 0.25, 20.0, 0.25, 3.0, show=[("trail", ("chandelier", "atr_close"))]),
    _i("trail_n", "Trail · ATR period", 2, 100, 1, 14, show=[("trail", ("chandelier", "atr_close"))]),
    _n("trail_pct", "Trail · percent below the high", 0.5, 50.0, 0.5, 10.0, show=[("trail", ("pct",))]),
    _n("st_k", "SuperTrend · multiplier", 0.5, 10.0, 0.25, 3.0, show=[("trail", ("supertrend",))]),
    _i("st_n", "SuperTrend · ATR period", 2, 100, 1, 10, show=[("trail", ("supertrend",))]),
    _n("psar_step", "Parabolic SAR · step", 0.005, 0.2, 0.005, 0.02, show=[("trail", ("psar",))]),
    _n("psar_max", "Parabolic SAR · maximum", 0.05, 1.0, 0.01, 0.2, show=[("trail", ("psar",))]),
    _c("ma_kind", "Moving average type", {"ema": "EMA", "sma": "SMA"}, "ema", show=[("trail", ("ma",))]),
    _i("ma_n", "Moving average length", 2, 400, 1, 20, show=[("trail", ("ma",))]),
    _i("ch_n", "Channel length (bars)", 2, 250, 1, 20, show=[("trail", ("channel",))]),
    _c("trail_start", "Trailing starts", {"now": "From entry", "r": "After the price has reached X R",
                                          "tp1": "After TP1"}, "now", show=[("trail", TRAILS)]),
    _n("trail_after_r", "Trailing starts after (R)", 0.25, 20.0, 0.25, 1.0, show=[("trail_start", ("r",))]),
    _c("breakeven", "Break-even stop", {"strategy": "Strategy default", "off": "Off",
                                        "r": "Move the stop to entry after X R", "tp1": "Move the stop to entry after TP1"},
       "strategy"),
    _n("be_r", "Break-even after (R)", 0.25, 20.0, 0.25, 1.0, show=[("breakeven", ("r",))]),
    _i("time", "Time stop (days, 0 = off)", 0, 1000, 1, 0),
    _c("time_mode", "Time stop applies", {"always": "Always — the whole position leaves after N days",
                                          "no_tp1": "Only while TP1 is not reached (Pulse rule 2026/27)"}, "always",
       show=[("time", "nonzero")]),
    _n("stop_min_atr", "Strategy stop at least (× ATR from entry, 0 = off)", 0.0, 10.0, 0.25, 0.0,
       show=[("stop", ("strategy",))],
       help="v1.7 stop-run guard: a strategy stop closer than X ATR is moved out to X ATR (the risk distance grows, "
            "so the risk-based model buys less)."),
    _n("lock_r", "Profit lock: starts after the price has reached X R (0 = off)", 0.0, 20.0, 0.25, 0.0,
       help="v2.1: from then on the stop follows the best price so that at most the share below is given back."),
    _n("lock_back", "Profit lock · give back at most (% of the best profit)", 5.0, 100.0, 5.0, 50.0,
       show=[("lock_r", "nonzero")]),
    _c("earn", "Earnings report", {"hold": "Hold through", "flat": "Always sell before it",
                                   "cushion": "Sell before it unless the profit is at least X R"}, "hold",
       help="v2.1: sold at the close of the last candle before the report. Qullamaggie and Luk hold only with a cushion."),
    _n("earn_r", "Earnings · needed profit (R)", 0.0, 20.0, 0.25, 1.0, show=[("earn", ("cushion",))]),
    _c("reverse", "Opposite signal", {"strategy": "Strategy default", "on": "Exit (and reverse if allowed)",
                                      "off": "Ignore"}, "strategy"),
]

RANKS = {"mom_vol": "Momentum + volume (average rank)", "momentum": "Strongest 3-month momentum first",
         "volume": "Highest relative volume first (signal day ÷ 20-day average)", "alpha": "Alphabetical (A–Z, before v1.4)"}

SIZING_SPEC = [
    _c("model", "Portfolio model", {"equal": "Equal split across open signals (all-in when only one is open)",
                                    "risk": "Risk-based like the Pulse bot: risk X % of the account to the stop",
                                    "vol": "Volatility target per position (Zarattini 2025)",
                                    "fixed": "Fixed amount per trade (e.g. 10,000 $ of a 100,000 $ account, no compounding)",
                                    "pct": "Percent of the account per trade (compounding)"},
       "equal"),
    _n("capital", "Starting capital ($)", 1000.0, 100_000_000.0, 1000.0, 100000.0, show=[("model", ("fixed",))],
       help="Fixed amount: each trade buys 'Amount per trade' of this account while cash is left; profits are not "
            "reinvested into bigger positions."),
    _n("pos_pct", "Position size (% of the account)", 0.5, 100.0, 0.5, 10.0, show=[("model", ("pct",))],
       help="Each trade gets this share of the account's current value while cash is left (compounding)."),
    _n("vt_target", "Target volatility per position (% p.a.)", 2.0, 200.0, 1.0, 25.0, show=[("model", ("vol",))],
       help="Position = target ÷ the asset's realized volatility, as a share of its slot. Slots = symbols × "
            "sub-positions (ensemble: 9), so every coin and lookback gets an equal capital share."),
    _i("vt_n", "Volatility window (days)", 10, 365, 5, 90, show=[("model", ("vol",))]),
    _n("vt_lev", "Max. size per slot (× its capital share)", 0.1, 5.0, 0.1, 2.0, show=[("model", ("vol",))],
       help="Paper: 2 (= up to 200 %). Above 1 needs margin or futures."),
    _n("vt_gross", "Max. total exposure, vol model (% of the account)", 10.0, 300.0, 5.0, 200.0,
       show=[("model", ("vol",))], help="Paper: 200 %. Set 100 for a spot account without leverage."),
    _c("vt_resize", "Resize open positions", {"daily": "Every day to the target (paper)", "entry": "Only at entry"},
       "daily", show=[("model", ("vol",))]),
    dict(_n("vt_band", "Skip resizes smaller than (%)", 0.0, 100.0, 5.0, 20.0, show=[("model", ("vol",))],
            help="Paper: 20 % — saves trading costs (about 1 % a year at 50 bps)."), also=[("vt_resize", ("daily",))]),
    _n("risk_pct", "Risk per trade (% of the account)", 0.1, 10.0, 0.1, 1.0, show=[("model", ("risk",))]),
    _n("max_pos", "Max. size per position (% of the account)", 1.0, 100.0, 1.0, 10.0, show=[("model", ("risk",))]),
    _n("max_gross", "Max. total exposure (% of the account)", 10.0, 300.0, 5.0, 100.0,
       show=[("model", ("risk", "fixed", "pct"))]),
    _n("heat", "Max. total open risk (% of the account, 0 = off)", 0.0, 50.0, 0.5, 0.0, show=[("model", ("risk",))],
       help="Sum of all open positions' risk to their entry stops. Correlated signals (e.g. 5 coins on the same "
            "day) then share one risk budget instead of each adding a full one."),
    _n("min_stop_atr", "Min. stop distance for sizing (× ATR, 0 = off)", 0.0, 5.0, 0.1, 0.0,
       show=[("model", ("risk",))],
       help="A stop that sits very close to the entry would make the position huge. Sizing then uses at least this "
            "distance; the real stop is unchanged."),
    _c("rank", "Same-day signals — who gets the money first", RANKS, "mom_vol",
       show=[("model", ("risk", "vol", "fixed", "pct"))],
       help="Matters only when the account has no room for every signal. Uses data up to the signal day's close."),
    _c("dd_ctrl", "Drawdown control", {"off": "Off", "on": "Smaller new positions while the account is in a drawdown "
                                                        "(Grossman–Zhou)"}, "off", show=[("model", ("risk",))]),
    _n("dd_max", "Drawdown control · max. drawdown (%)", 5.0, 80.0, 1.0, 30.0, show=[("dd_ctrl", ("on",))]),
    _n("dd_floor", "Drawdown control · min. size (%)", 0.0, 100.0, 5.0, 25.0, show=[("dd_ctrl", ("on",))]),
    _n("amount", "Amount per trade ($)", 100.0, 10_000_000.0, 1000.0, 10000.0),
    _c("volscale", "Volatility sizing", {"off": "Off — full amount on every trade",
                                         "on": "Smaller positions in high volatility (× min(1, target ÷ VIX), rest cash)",
                                         "regime": "Pulse rule 2026/27: VIX < VIX3M and eVRP > 0 → ×1 · eVRP ≤ 0 → ×½ · "
                                                   "VIX ≥ VIX3M → no new longs · VIX > 30 → max ×½ · shorts ×½"},
       "off"),
    _n("vs_target", "Sizing · target VIX", 5.0, 100.0, 0.5, 20.0, show=[("volscale", ("on",))], asset="equity"),
    _n("vs_target_rv", "Sizing · target volatility (% p.a.)", 5.0, 300.0, 1.0, 50.0, show=[("volscale", ("on",))],
       asset="crypto"),
]
COST_SPEC = [
    _n("comm", "Commission per side (%)", 0.0, 5.0, 0.01, 0.10),
    _n("slip", "Slippage per side (%)", 0.0, 5.0, 0.01, 0.05),
]
GROUPS = {"filters": FILTER_SPEC, "exits": EXIT_SPEC, "sizing": SIZING_SPEC, "costs": COST_SPEC}
GROUP_LABELS = {"filters": "Filters", "exits": "Exits", "sizing": "Sizing", "costs": "Costs", "params": "Parameters"}

DEFAULTS = {
    "strategy": "donchian2", "params": {}, "universe": "sp500", "tickers": [], "years": 5, "holdout": 20,
    "direction": "auto",
    "filters": {f["key"]: f["default"] for f in FILTER_SPEC},
    "exits": {f["key"]: f["default"] for f in EXIT_SPEC},
    "sizing": {f["key"]: f["default"] for f in SIZING_SPEC},
    "costs": {f["key"]: f["default"] for f in COST_SPEC},
}
for _f in PARAM_SPEC["kama"]:          # v1.8: "mode = revert" UND Schwellen-Art (show = ODER, also = UND)
    if len(_f["show"]) == 2 and _f["show"][0][0] == "mode":
        _f["also"], _f["show"] = [_f["show"][0]], [_f["show"][1]]
PARAM_DEFAULTS = {k: {f["key"]: f["default"] for f in v} for k, v in PARAM_SPEC.items()}


def strat_label(key):
    return STRATEGIES.get(key, (key,))[0]


def spec_of(grp, strategy=None):
    return PARAM_SPEC.get(strategy, []) if grp == "params" else GROUPS.get(grp, [])


def field(grp, key, strategy=None):
    if grp == "params" and strategy is None:
        for lst in PARAM_SPEC.values():
            for f in lst:
                if f["key"] == key:
                    return f
        return None
    return next((f for f in spec_of(grp, strategy) if f["key"] == key), None)


def is_crypto(cfg):
    u = cfg.get("universe")
    if u in ("btc", "crypto", "crypto20"):
        return True
    t = cfg.get("tickers") or []
    return u == "custom" and bool(t) and all(str(x).upper().endswith("-USD") for x in t)


def visible(f, vals, crypto):
    """Alan bu ayarlarda etkili mi? (varlık sınıfı + 'show' koşullarından biri)"""
    if f.get("asset") == "equity" and crypto or f.get("asset") == "crypto" and not crypto:
        return False
    for k, want in f.get("also") or ():         # v1.5.1: ek koşullar — hepsi sağlanmalı (show'daki VEYA'ya ek olarak)
        if vals.get(k) not in want:
            return False
    if not f["show"]:
        return True
    for k, want in f["show"]:
        if callable(k):                         # v2.8: zusammengesetzte Bedingung
            if k(vals):
                return True
            continue
        v = vals.get(k)
        if want == "nonzero":
            if v not in (0, 0.0, None):
                return True
        elif v in want:
            return True
    return False


def _cast(f, v):
    if f["type"] == "choice":
        keys = list(f["opts"])
        if v in keys:
            return v
        for k in keys:                        # 1 / "1" / 1.0 → aynı seçenek
            if str(k) == str(v) or (isinstance(k, int) and _num(v) is not None and _num(v) == k):
                return k
        return f["default"]
    x = _num(v)
    if x is None:
        return f["default"]
    x = min(max(x, f["min"]), f["max"])
    return int(round(x)) if f["type"] == "int" else round(float(x), 6)


def _num(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return None if x != x else x


def norm_group(spec, src, crypto):
    vals = {}
    for f in spec:
        vals[f["key"]] = _cast(f, (src or {}).get(f["key"], f["default"]))
    for f in spec:                            # etkisiz alanlar varsayılana (fark sayılmasın)
        if not visible(f, vals, crypto):
            vals[f["key"]] = f["default"]
    return vals


# Eski (v1.0) kayıtların seçenek adları → v1.1
_OLD_FILTER = {
    ("trend_long", "sma200"): {"trend_long": "sma"}, ("trend_long", "sma200_band"): {"trend_long": "band"},
    ("trend_short", "sma200"): {"trend_short": "sma"}, ("trend_short", "sma200_band"): {"trend_short": "band"},
    ("vol", "calm"): {"vol": "below", "vix_hi": 20.0, "rv_hi": 50.0}, ("vol", "elevated"): {"vol": "above"},
    ("vol", "no_stress"): {"vol": "below"}, ("chop", "er"): {"chop": "on"}, ("gap", "atr1"): {"gap": "on"},
    ("stock_trend", "sma200"): {"stock_trend": "sma"},
}


# v2.5: starker Ausbruch ist Standard bei qm_breakout; ältere Läufe (ohne diese Felder oder mit "aus") bleiben, wie sie waren
BO_OLD = {"form": "any", "green": "off", "bo_pos": 0.0, "brk_adr": 0.0, "conf_n": 0, "conf_wait": 1,
          "squeeze": "off", "swing": "off", "vol_n": "50"}       # v3.1: Squeeze, letztes Swing-Tief und 20-Tage-Volumen waren neu
BO_V30 = {k: BO_OLD[k] for k in ("squeeze", "swing", "vol_n")}


def strong_bo(cfg):
    """v2.5: Vorlage aus einem Lauf vor v2.5 → Einstellungen mit starkem Ausbruch (für das Formular), sonst unverändert."""
    c = normalize(cfg)
    if c["strategy"] == "qm_breakout" and all(c["params"].get(k) == BO_OLD[k] for k in ("green", "brk_adr", "conf_n")):
        d = PARAM_DEFAULTS["qm_breakout"]
        c["params"].update({k: d[k] for k in ("green", "brk_adr", "conf_n")}, form=d["form"] if c["params"]["form"] == "any"
                           else c["params"]["form"], vol_x=c["params"]["vol_x"] or d["vol_x"])
    return c


def _compat(cfg):
    f = dict(cfg.get("filters") or {})
    for (k, old), new in _OLD_FILTER.items():
        if f.get(k) == old:
            f.update(new)
    x = dict(cfg.get("exits") or {})
    s = str(x.get("stop", ""))
    if s.startswith("atr") and s != "atr":
        x.update(stop="atr", stop_atr_k=_num(s[3:]) or 2.0)
    elif s.startswith("pct") and s != "pct":
        x.update(stop="pct", stop_pct=_num(s[3:]) or 8.0)
    t = str(x.get("target", ""))
    if t.startswith("r") and t not in ("r",):
        x.update(target="r", tgt_r=_num(t[1:]) or 2.0)
    tr = str(x.get("trail", ""))
    if tr.startswith("atr") and tr not in ("atr_close",):
        x.update(trail="chandelier", trail_k=_num(tr[3:]) or 3.0)
    z = dict(cfg.get("sizing") or {})
    if z and "rank" not in z:          # v1.3 ve öncesi: aynı gün sinyalleri alfabetik sırayla açılıyordu
        z["rank"] = "alpha"
    cfg = dict(cfg, filters=f, exits=x, sizing=z)
    p = dict(cfg.get("params") or {})
    if cfg.get("strategy") == "ichimoku" and p.get("preset") not in (None, *ICHI_PRESET):
        p["preset"] = "market"
    if cfg.get("strategy") == "cloud_bo" and "lag" not in p and all(k in p for k in ("tenkan", "kijun", "senkou", "exit")):
        p["lag"] = int(_num(p.get("kijun")) or 30) + 1   # v1.6 kaydı: bulut Kijun kadar kaydırılıyordu → aynı sonuç
    if cfg.get("strategy") == "cloud_bo" and "stop_line" not in p and all(k in p for k in ("tenkan", "kijun", "exit")):
        p["stop_line"] = "off"                           # v1.6 kaydı: bulut stopu yoktu
    if cfg.get("strategy") == "qm_breakout" and "green" not in p and all(k in p for k in ("tf", "rank_win", "near_ma", "tight_max")):
        p.update({k: v for k, v in BO_OLD.items() if k not in BO_V30})      # Lauf vor v2.3
    if cfg.get("strategy") == "qm_breakout" and "conf_wait" not in p and all(k in p for k in ("conf_n", "rank_win", "near_ma")):
        p["conf_wait"] = max(1, int(_num(p["conf_n"]) or 0))     # Lauf vor v2.6: nur die direkt folgenden Kerzen
    if cfg.get("strategy") == "qm_breakout" and "vol_n" not in p and all(k in p for k in ("tf", "rank_win", "near_ma", "tight_max")):
        p.update({k: p.get(k, v) for k, v in BO_V30.items()})    # Lauf vor v3.1: gespeicherte Werte bleiben, fehlende = aus
    cfg["params"] = p
    return cfg


def fixed_now(cfg):
    """v3.1: Einstellungen eines älteren Laufs, die im Formular fehlen und jetzt fest anders sind → [(Name, alt, neu)]."""
    c = normalize(cfg)
    if c["strategy"] != "qm_breakout":
        return []
    return [(k, c["params"].get(k), v) for k, v in BO_FIX.items()
            if c["params"].get(k) != v and not (k == "conf_wait" and not c["params"].get("conf_n"))]


def default_cfg(**over):
    c = copy.deepcopy(DEFAULTS)
    for k, v in over.items():
        if k in GROUPS and isinstance(v, dict):
            c[k] = dict(c[k], **copy.deepcopy(v))
        else:
            c[k] = copy.deepcopy(v)
    return normalize(c)


def normalize(cfg):
    """Eksik alanları doldur, sayıları sınırlara çek, etkisiz alanları varsayılana döndür."""
    cfg = _compat(copy.deepcopy(cfg or {}))
    c = copy.deepcopy(DEFAULTS)
    for k in ("strategy", "universe", "years", "holdout", "direction"):
        if k in cfg:
            c[k] = cfg[k]
    if c["strategy"] not in STRATEGIES:
        c["strategy"] = DEFAULTS["strategy"]
    if c["universe"] not in UNIVERSES:
        c["universe"] = DEFAULTS["universe"]
    c["years"] = int(c["years"]) if _num(c["years"]) in YEARS else DEFAULTS["years"]
    c["holdout"] = int(c["holdout"]) if _num(c["holdout"]) in HOLDOUT else DEFAULTS["holdout"]
    sides = STRATEGIES[c["strategy"]][1]
    if c["direction"] not in DIRECTIONS or (c["direction"] != "long" and "short" not in sides) or \
            (c["direction"] != "short" and "long" not in sides):
        c["direction"] = STRAT_DIR[c["strategy"]]
    c["tickers"] = clean_tickers(cfg.get("tickers") or []) if c["universe"] == "custom" else []
    crypto = is_crypto(c)
    c["params"] = norm_group(PARAM_SPEC.get(c["strategy"], []), cfg.get("params"), crypto)
    for grp, spec in GROUPS.items():
        c[grp] = norm_group(spec, cfg.get(grp), crypto)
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


def primary(parent, child, dd=None):
    """Sayılan değişiklikler: bir ayar ancak her iki tarafta da etkiliyse ayrı sayılır. Bir filtreyi / çıkışı açarken
    girilen sayılar (ör. VIX filtresi açılırken eşiği) o tek değişikliğin parçasıdır."""
    a, b = normalize(parent), normalize(child)
    dd = diff(a, b) if dd is None else dd
    ca, cb = is_crypto(a), is_crypto(b)
    out = []
    for k, o, n in dd:
        grp, _, key = k.partition(".")
        if grp in GROUPS or grp == "params":
            f = field(grp, key, b.get("strategy") if grp == "params" else None)
            if f is not None and (f.get("show") or f.get("also")):
                va = visible(f, a.get(grp, {}), ca)
                vb = visible(f, b.get(grp, {}), cb)
                if not (va and vb):
                    continue
        out.append((k, o, n))
    return out


def describe(key, old, new, strategy=None):
    return f"{nice_key(key, strategy)}: {nice_val(key, old, strategy)} → {nice_val(key, new, strategy)}"


_TOP = {"strategy": "Strategy", "universe": "Universe", "years": "Lookback (years)", "holdout": "Hold-out (%)",
        "direction": "Direction", "tickers": "Tickers"}


def nice_key(key, strategy=None):
    grp, _, k = key.partition(".")
    f = (field(grp, k, strategy) or field(grp, k)) if k else None
    return f["label"] if f else _TOP.get(key, key)


def fmt_num(v):
    x = _num(v)
    if x is None:
        return str(v)
    return f"{x:,.0f}" if abs(x - round(x)) < 1e-9 and abs(x) >= 1000 else f"{x:g}"


def nice_val(key, v, strategy=None):
    grp, _, k = key.partition(".")
    if not k:
        if key == "strategy":
            return strat_label(v)
        if key == "universe":
            return UNIVERSES.get(v, v)
        if key == "direction":
            return DIRECTIONS.get(v, v)
        return v
    f = field(grp, k, strategy) or field(grp, k)
    if f is None:
        return v
    if f["type"] == "choice":
        return f["opts"].get(v, v)
    return fmt_num(v)


_V21 = {"filters": ("earn_in",), "exits": ("lock_r", "lock_back", "earn", "earn_r", "part_unit"),
        "params": ("stop_adr", "part_adr", "tgt_adr", "form", "green", "bo_pos", "brk_adr", "conf_n", "conf_wait", "fake_n",
                   "gc", "vixfix", "swing", "squeeze", "dry_x", "lvl_by", "sweep", "body_atr", "mom", "line1",      # v3.0
                   "tr21", "tr50", "atr_avg", "atr_rng", "div", "div_kind", "ent", "trig_adr", "zone", "tr_atr", "vol_n",      # v3.1
                   "top", "top_sig", "top_adr", "top_sw", "top_days", "size_1d", "size_4h",      # ab "form": v2.3+
                   "brk_min", "rev_size", "ind", "ind_wait", "tp_struct", "ind_exit", "macd", "macd_lv", "macd_n", "macd_f", "macd_s",
                   "macd_sg", "obos", "obos_by", "obos_n", "rsi_len", "rsi_ob", "rsi_os", "wt_ob", "wt_os", "macd_x")}      # v2.8


def cfg_hash(cfg):
    n = normalize(cfg)
    dfl = {"filters": DEFAULTS["filters"], "exits": DEFAULTS["exits"],
           "params": dict(PARAM_DEFAULTS.get(n["strategy"], {}), **(BO_OLD if n["strategy"] == "qm_breakout" else {}))}
    if not n["params"].get("conf_n"):                 # ohne Bestätigung ohne Wirkung
        n["params"].pop("conf_wait", None)
    for grp, keys in _V21.items():     # v2.1 / v2.3: neue Felder auf Standard zählen nicht → alte Läufe werden wiedererkannt
        n[grp] = {k: v for k, v in n[grp].items() if not (k in keys and v == dfl[grp].get(k))}
    s = json.dumps(n, sort_keys=True, default=str)
    return hashlib.sha1(s.encode("utf-8")).hexdigest()[:6]


def _active(grp, vals, crypto, skip_default=True):
    """Bir grubun etkili ve varsayılandan farklı ayarları → ['ad=değer', …] (özet için)."""
    out = []
    for f in GROUPS[grp]:
        if not visible(f, vals, crypto):
            continue
        v = vals.get(f["key"])
        if skip_default and v == f["default"]:
            continue
        out.append(f"{f['key']}={fmt_num(v) if f['type'] != 'choice' else v}")
    return out


def summary(cfg):
    """Tek satırlık özet (ledger / notlar için)."""
    c = normalize(cfg)
    cr = is_crypto(c)
    p = ", ".join(f"{k}={fmt_num(v)}" for k, v in c["params"].items())
    fl = _active("filters", c["filters"], cr)
    ex = _active("exits", c["exits"], cr)
    sz = _active("sizing", c["sizing"], cr) + _active("costs", c["costs"], cr)
    uni_ = UNIVERSES[c['universe']]
    if c["strategy"] == "vix_etn":                    # v1.8: Instrument ersetzt das Universum
        uni_ = "VIX ETNs (" + str(c["params"].get("pair", "vixy")).replace("_", " + ").upper() + ")"
    if c["strategy"] == "nq_trend":                   # v3.3
        from . import own
        uni_ = " + ".join(own.nq_symbols(c["params"]))
    return (f"{strat_label(c['strategy'])} · {uni_} · {c['years']}y · hold-out {c['holdout']} % · "
            f"{c['direction']} · params [{p}] · filters [{', '.join(fl) or 'none'}] · exits [{', '.join(ex) or 'strategy'}]"
            + (f" · sizing/costs [{', '.join(sz)}]" if sz else ""))
