"""
========================================================================
 VERİ KATMANI  (mock_data.py)  —  v3 · GERÇEK VERİ ÖNCELİKLİ
========================================================================
Her fonksiyon önce gerçek kaynaktan çeker; başarısız olursa yalnızca
"bilinen" semboller için örnek (mock) veriye düşer ve bunu `src`
alanıyla işaretler ("real" | "mock" | "none"). Arayüz bu işarete göre
"örnek veri" etiketi gösterir — gerçek ile mock asla sessizce karışmaz.

Kaynaklar (API anahtarı gerektirmez):
  - yfinance  : fiyatlar (TOPLU indirme — tek istekte çok sembol),
                grafikler, fundamentaller, haberler (Search), tarayıcılar
  - CNN       : Fear & Greed Index
  - ForexFactory haftalık takvim JSON'u : ekonomik takvim
  - Nasdaq    : IPO ve bilanço takvimi (best-effort)
İsteğe bağlı: Streamlit secrets'a FINNHUB_API_KEY eklenirse IPO ve
bilanço takvimi Finnhub'dan çekilir.

Tüm çağrılar süreli önbellekte tutulur; başarısız sonuçlar kısa sürede
yeniden denenir (fail_ttl), böylece Yahoo düzelince gerçek veri geri gelir.
========================================================================
"""

import os
import re
import sys
import time
import functools
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

DATA_VERSION = "5.72"

try:
    import yfinance as yf
    _HAS_YF = True
except Exception:  # pragma: no cover
    yf = None
    _HAS_YF = False

try:
    import requests
    _HAS_REQ = True
except Exception:  # pragma: no cover
    requests = None
    _HAS_REQ = False

TZ = "Europe/Berlin"
_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
       "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
_HEADERS = {"User-Agent": _UA, "Accept": "application/json, text/plain, */*",
            "Accept-Language": "en-US,en;q=0.9"}
_FULL_DAYS = 1300


# ======================================================================
# Önbellek
# ======================================================================
def _degraded(val):
    if val is None:
        return True
    if isinstance(val, pd.DataFrame):
        return val.empty or val.attrs.get("src") in ("mock", "none")
    if isinstance(val, pd.Series):                # v5.32: örn. get_dividends — kaynak cevap vermediyse kısa önbellek
        return val.attrs.get("src") in ("mock", "none") or bool(val.attrs.get("stale"))   # v5.33: diskten = eski
    if isinstance(val, dict):
        return (not val) or val.get("src") in ("mock", "none")
    if isinstance(val, (list, tuple)):
        if not val:
            return True
        first = val[0]
        return isinstance(first, dict) and first.get("src") in ("mock", "none")
    return False


def _ttl_cache(ttl, fail_ttl=None):
    """Zeitlich begrenzter Cache. v5.69: „single flight“ — fragen mehrere Threads / Sitzungen gleichzeitig dasselbe
    an (z. B. Vorladen + Seite, iPad + Laptop), läuft die Abfrage nur einmal; die anderen warten (max. 45 s) und
    bekommen dasselbe Ergebnis."""
    import threading as _thr
    fail_ttl = ttl if fail_ttl is None else fail_ttl

    def deco(fn):
        store, inflight, lk = {}, {}, _thr.Lock()

        def _put(key, val):
            store[key] = (time.time(), val, fail_ttl if _degraded(val) else ttl)
            if len(store) > 600:
                for k in list(store)[:150]:
                    store.pop(k, None)

        @functools.wraps(fn)
        def wrap(*args, **kwargs):
            key = (args, tuple(sorted(kwargs.items())))
            hit = store.get(key)
            if hit is not None and time.time() - hit[0] < hit[2]:
                return hit[1]
            with lk:
                ev = inflight.get(key)
                own = ev is None
                if own:
                    ev = inflight[key] = _thr.Event()
            if not own:
                ev.wait(45)
                hit = store.get(key)
                if hit is not None and time.time() - hit[0] < hit[2]:
                    return hit[1]
                val = fn(*args, **kwargs)          # Erster hängt / ist fehlgeschlagen → selbst holen
                _put(key, val)
                return val
            try:
                val = fn(*args, **kwargs)
                _put(key, val)
                return val
            finally:
                with lk:
                    inflight.pop(key, None)
                ev.set()

        wrap.clear = store.clear
        return wrap
    return deco


def _pmap(fn, items, workers=4):
    """Birkaç bağımsız isteği paralel çalıştırır (sıra korunur)."""
    items = list(items)
    if not items:
        return []
    with ThreadPoolExecutor(max_workers=max(1, min(workers, len(items)))) as ex:
        return list(ex.map(fn, items))


_SF = globals().get("_SF") or {"lk": __import__("threading").Lock(), "ev": {}}


def _safe_call(f):
    try:
        return f()
    except Exception:
        return None


def _sflight(key, fn, cached):
    """v5.72: „single flight“ für Caches ohne _ttl_cache (Stimmung, Nachrichten): läuft dieselbe Abfrage schon (z. B.
    Vorladen + Seite), wartet der Zweite (max. 40 s) und nimmt deren Ergebnis aus dem Cache (cached() → Wert | None)."""
    import threading as _thr
    with _SF["lk"]:
        ev = _SF["ev"].get(key)
        own = ev is None
        if own:
            ev = _SF["ev"][key] = _thr.Event()
    if not own:
        ev.wait(40)
        v = cached()
        return v if v is not None else fn()
    try:
        return fn()
    finally:
        with _SF["lk"]:
            _SF["ev"].pop(key, None)
        ev.set()


def _num(v):
    try:
        v = float(v)
        return None if v != v else v
    except (TypeError, ValueError):
        return None


def _g(info, *keys, default=None):
    for k in keys:
        v = info.get(k) if isinstance(info, dict) else None
        if v not in (None, "", "None"):
            return v
    return default


# ======================================================================
# Sembol evreni
# ======================================================================
COMPANIES = {
    "AAPL":  {"name": "Apple", "domain": "apple.com", "sector": "Technology",
              "desc": "One of the world's most valuable consumer technology companies, with a hardware-software ecosystem of iPhone, Mac and services."},
    "MSFT":  {"name": "Microsoft", "domain": "microsoft.com", "sector": "Technology",
              "desc": "Leader in enterprise software and cloud infrastructure with Windows, Office and the Azure cloud platform."},
    "NVDA":  {"name": "NVIDIA", "domain": "nvidia.com", "sector": "Semiconductors",
              "desc": "Dominant player in AI and data-center GPUs; at the centre of accelerated computing."},
    "AMZN":  {"name": "Amazon", "domain": "amazon.com", "sector": "Consumer",
              "desc": "E-commerce giant and, with AWS, the world's largest cloud service provider."},
    "GOOGL": {"name": "Alphabet", "domain": "google.com", "sector": "Technology",
              "desc": "Google search, advertising, YouTube and cloud; also a pioneer in AI research."},
    "META":  {"name": "Meta Platforms", "domain": "meta.com", "sector": "Technology",
              "desc": "Social media and digital advertising giant operating Facebook, Instagram and WhatsApp."},
    "TSLA":  {"name": "Tesla", "domain": "tesla.com", "sector": "Automotive",
              "desc": "Electric vehicle maker; also active in energy storage and autonomous driving."},
    "AMD":   {"name": "AMD", "domain": "amd.com", "sector": "Semiconductors",
              "desc": "CPU and GPU maker; Intel's and NVIDIA's main rival in the data-center and PC markets."},
    "NFLX":  {"name": "Netflix", "domain": "netflix.com", "sector": "Communication",
              "desc": "Worldwide subscription video streaming platform and content producer."},
    "CRM":   {"name": "Salesforce", "domain": "salesforce.com", "sector": "Software",
              "desc": "Market leader in cloud-based customer relationship management (CRM) software."},
    "ADBE":  {"name": "Adobe", "domain": "adobe.com", "sector": "Software",
              "desc": "Digital media software leader with Photoshop, Acrobat and Creative Cloud tools."},
    "AVGO":  {"name": "Broadcom", "domain": "broadcom.com", "sector": "Semiconductors",
              "desc": "Semiconductor giant making networking, wireless and infrastructure chips, also growing in enterprise software."},
    "COST":  {"name": "Costco", "domain": "costco.com", "sector": "Retail",
              "desc": "Membership-based warehouse retail chain; steady revenue and strong customer loyalty."},
    "PEP":   {"name": "PepsiCo", "domain": "pepsico.com", "sector": "Consumer Staples",
              "desc": "Beverage and snack giant owning global brands such as Pepsi, Lay's and Gatorade."},
    "SHOP":  {"name": "Shopify", "domain": "shopify.com", "sector": "Software",
              "desc": "Cloud-based commerce platform providing e-commerce infrastructure for small and mid-sized businesses."},
    "UBER":  {"name": "Uber", "domain": "uber.com", "sector": "Technology",
              "desc": "Global market-leading platform for ride-hailing and food delivery."},
    "PLTR":  {"name": "Palantir", "domain": "palantir.com", "sector": "Software",
              "desc": "Big-data analytics and AI software platforms for governments and enterprises."},
    "SOFI":  {"name": "SoFi", "domain": "sofi.com", "sector": "Fintech",
              "desc": "Digital finance platform combining lending, investing and banking in one app."},
    "COIN":  {"name": "Coinbase", "domain": "coinbase.com", "sector": "Fintech",
              "desc": "One of the largest US-based crypto exchanges; retail and institutional trading."},
    "SNOW":  {"name": "Snowflake", "domain": "snowflake.com", "sector": "Software",
              "desc": "Cloud-based data warehouse and analytics platform; pay-as-you-go model."},
    "SPY":   {"name": "SPDR S&P 500 ETF", "domain": "ssga.com", "sector": "Index ETF",
              "desc": "The largest and most liquid ETF tracking the S&P 500; covers the 500 largest US public companies."},
    "QQQ":   {"name": "Invesco QQQ Trust", "domain": "invesco.com", "sector": "Index ETF",
              "desc": "ETF tracking the Nasdaq-100; made up mostly of technology and growth companies."},
    "DIA":   {"name": "SPDR Dow Jones Industrial Average ETF", "domain": "ssga.com", "sector": "Index ETF",
              "desc": "ETF tracking the Dow Jones Industrial Average; follows 30 large, established US companies, price-weighted."},
    "IWM":   {"name": "iShares Russell 2000 ETF", "domain": "ishares.com", "sector": "Index ETF",
              "desc": "ETF tracking the Russell 2000; covers small-cap US companies."},
}

# Swing tarayıcının ek evreni (ad, sektör)
SCAN_EXTRA = {
    "MU": ("Micron Technology", "Semiconductors"), "CRWD": ("CrowdStrike", "Software"),
    "LITE": ("Lumentum", "Technology"), "RKLB": ("Rocket Lab", "Aerospace"),
    "MRVL": ("Marvell Technology", "Semiconductors"), "ORCL": ("Oracle", "Software"),
    "QCOM": ("Qualcomm", "Semiconductors"), "TSM": ("Taiwan Semiconductor", "Semiconductors"),
    "ARM": ("Arm Holdings", "Semiconductors"), "PANW": ("Palo Alto Networks", "Software"),
    "NET": ("Cloudflare", "Software"), "JPM": ("JPMorgan Chase", "Financials"),
    "V": ("Visa", "Financials"), "GS": ("Goldman Sachs", "Financials"), "LLY": ("Eli Lilly", "Healthcare"),
    "UNH": ("UnitedHealth", "Healthcare"), "XOM": ("Exxon Mobil", "Energy"),
    "CAT": ("Caterpillar", "Industrials"), "GE": ("GE Aerospace", "Industrials"), "BA": ("Boeing", "Industrials"),
    "WMT": ("Walmart", "Retail"), "HD": ("Home Depot", "Retail"), "NKE": ("Nike", "Consumer"),
    "DIS": ("Disney", "Communication"), "ABNB": ("Airbnb", "Consumer"),
}
SCAN_UNIVERSE = [t for t, c in COMPANIES.items() if c["sector"] != "Index ETF"] + list(SCAN_EXTRA)

DEFAULT_WATCHLIST = ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA", "AMD", "NFLX", "AVGO"]

# Sektör ETF'leri ve en büyük bileşenleri (ticker, kısa ad, yaklaşık ağırlık %)
SECTORS = [
    ("Technology", "XLK", [("NVDA", "NVIDIA", 15.0), ("AAPL", "Apple", 13.0), ("MSFT", "Microsoft", 12.0),
        ("AVGO", "Broadcom", 5.5), ("ORCL", "Oracle", 3.4), ("PLTR", "Palantir", 3.1), ("AMD", "AMD", 2.8),
        ("CSCO", "Cisco", 2.6), ("IBM", "IBM", 2.3), ("CRM", "Salesforce", 2.2), ("MU", "Micron", 2.1),
        ("INTU", "Intuit", 1.9), ("NOW", "ServiceNow", 1.8), ("QCOM", "Qualcomm", 1.6),
        ("AMAT", "Applied Materials", 1.5), ("TXN", "Texas Instruments", 1.5), ("ADBE", "Adobe", 1.4),
        ("LRCX", "Lam Research", 1.3), ("ANET", "Arista Networks", 1.2), ("KLAC", "KLA", 1.1)]),
    ("Semiconductors", "SMH", [("NVDA", "NVIDIA", 20.0), ("TSM", "TSMC", 11.0), ("AVGO", "Broadcom", 8.0),
        ("AMD", "AMD", 5.0), ("ASML", "ASML", 4.5), ("MU", "Micron", 4.5), ("QCOM", "Qualcomm", 4.0),
        ("AMAT", "Applied Materials", 4.0), ("LRCX", "Lam Research", 4.0), ("KLAC", "KLA", 4.0),
        ("TXN", "Texas Instruments", 3.8), ("INTC", "Intel", 3.5), ("ADI", "Analog Devices", 3.3),
        ("MRVL", "Marvell", 2.6), ("ARM", "Arm Holdings", 2.4), ("SNPS", "Synopsys", 2.2), ("CDNS", "Cadence", 2.2)]),
    ("Financials", "XLF", [("BRK-B", "Berkshire Hathaway", 12.0), ("JPM", "JPMorgan Chase", 10.5), ("V", "Visa", 7.8),
        ("MA", "Mastercard", 6.3), ("BAC", "Bank of America", 4.5), ("WFC", "Wells Fargo", 3.6),
        ("GS", "Goldman Sachs", 3.1), ("MS", "Morgan Stanley", 2.6), ("AXP", "American Express", 2.5),
        ("SPGI", "S&P Global", 2.3), ("C", "Citigroup", 2.2), ("SCHW", "Charles Schwab", 2.0),
        ("BLK", "BlackRock", 2.0), ("PGR", "Progressive", 1.9), ("CB", "Chubb", 1.6)]),
    ("Energy", "XLE", [("XOM", "Exxon Mobil", 23.0), ("CVX", "Chevron", 17.0), ("COP", "ConocoPhillips", 7.0),
        ("EOG", "EOG Resources", 4.5), ("WMB", "Williams", 4.5), ("SLB", "Schlumberger", 4.0),
        ("PSX", "Phillips 66", 3.8), ("KMI", "Kinder Morgan", 3.7), ("MPC", "Marathon Petroleum", 3.6),
        ("OKE", "ONEOK", 3.2), ("VLO", "Valero", 3.1), ("OXY", "Occidental", 2.6)]),
    ("Healthcare", "XLV", [("LLY", "Eli Lilly", 13.0), ("JNJ", "Johnson & Johnson", 8.5), ("ABBV", "AbbVie", 7.0),
        ("UNH", "UnitedHealth", 6.0), ("MRK", "Merck", 4.5), ("TMO", "Thermo Fisher", 4.0), ("ABT", "Abbott", 4.0),
        ("ISRG", "Intuitive Surgical", 3.8), ("AMGN", "Amgen", 3.3), ("BSX", "Boston Scientific", 3.0),
        ("DHR", "Danaher", 2.7), ("PFE", "Pfizer", 2.6), ("GILD", "Gilead", 2.5), ("SYK", "Stryker", 2.4)]),
    ("Industrials", "XLI", [("GE", "GE Aerospace", 6.5), ("CAT", "Caterpillar", 5.5), ("RTX", "RTX", 4.8),
        ("UBER", "Uber", 4.0), ("HON", "Honeywell", 3.2), ("BA", "Boeing", 3.1), ("UNP", "Union Pacific", 3.0),
        ("ETN", "Eaton", 3.0), ("DE", "Deere", 2.8), ("LMT", "Lockheed Martin", 2.3), ("ADP", "ADP", 2.3),
        ("GD", "General Dynamics", 1.9), ("WM", "Waste Management", 1.8), ("PH", "Parker-Hannifin", 1.8)]),
    ("Consumer (Discretionary)", "XLY", [("AMZN", "Amazon", 22.0), ("TSLA", "Tesla", 16.0), ("HD", "Home Depot", 6.5),
        ("MCD", "McDonald's", 4.2), ("BKNG", "Booking", 4.0), ("TJX", "TJX", 3.4), ("LOW", "Lowe's", 3.0),
        ("SBUX", "Starbucks", 2.2), ("NKE", "Nike", 2.0), ("ORLY", "O'Reilly", 2.0), ("CMG", "Chipotle", 1.6),
        ("ABNB", "Airbnb", 1.5), ("GM", "General Motors", 1.4), ("MAR", "Marriott", 1.4)]),
    ("Consumer (Staples)", "XLP", [("WMT", "Walmart", 11.0), ("COST", "Costco", 10.0), ("PG", "Procter & Gamble", 8.5),
        ("KO", "Coca-Cola", 6.5), ("PM", "Philip Morris", 6.0), ("PEP", "PepsiCo", 4.5), ("MDLZ", "Mondelez", 3.5),
        ("MO", "Altria", 3.4), ("CL", "Colgate-Palmolive", 3.0), ("KMB", "Kimberly-Clark", 2.0),
        ("TGT", "Target", 2.0), ("KR", "Kroger", 2.0), ("KDP", "Keurig Dr Pepper", 1.8)]),
    ("Utilities", "XLU", [("NEE", "NextEra Energy", 11.0), ("SO", "Southern", 7.5), ("DUK", "Duke Energy", 7.0),
        ("CEG", "Constellation", 6.5), ("VST", "Vistra", 5.0), ("AEP", "AEP", 4.6), ("SRE", "Sempra", 4.0),
        ("D", "Dominion", 3.8), ("EXC", "Exelon", 3.5), ("XEL", "Xcel Energy", 3.3), ("PCG", "PG&E", 3.0),
        ("PEG", "PSEG", 3.0)]),
    ("Materials", "XLB", [("LIN", "Linde", 17.0), ("SHW", "Sherwin-Williams", 7.0), ("ECL", "Ecolab", 6.0),
        ("APD", "Air Products", 5.5), ("NEM", "Newmont", 5.5), ("FCX", "Freeport-McMoRan", 5.0),
        ("CTVA", "Corteva", 4.5), ("MLM", "Martin Marietta", 3.5), ("VMC", "Vulcan Materials", 3.5),
        ("NUE", "Nucor", 3.3), ("DD", "DuPont", 3.0), ("PPG", "PPG", 2.8)]),
    ("Communication", "XLC", [("META", "Meta Platforms", 20.0), ("GOOGL", "Alphabet A", 11.0), ("GOOG", "Alphabet C", 9.0),
        ("NFLX", "Netflix", 7.0), ("TMUS", "T-Mobile", 4.5), ("DIS", "Disney", 4.5), ("T", "AT&T", 4.4),
        ("VZ", "Verizon", 4.3), ("CMCSA", "Comcast", 4.0), ("EA", "Electronic Arts", 3.0),
        ("TTWO", "Take-Two", 2.8), ("CHTR", "Charter", 2.5)]),
    ("Real Estate", "XLRE", [("PLD", "Prologis", 9.0), ("AMT", "American Tower", 8.0), ("WELL", "Welltower", 8.0),
        ("EQIX", "Equinix", 7.0), ("SPG", "Simon Property", 5.0), ("O", "Realty Income", 4.8),
        ("PSA", "Public Storage", 4.3), ("DLR", "Digital Realty", 4.3), ("CCI", "Crown Castle", 4.0),
        ("CBRE", "CBRE", 3.8), ("VICI", "VICI Properties", 3.0), ("EXR", "Extra Space", 2.8)]),
]

_FX_LIST = [
    ("EUR/USD", "EURUSD=X", "Euro / US Dollar", "Majors", 1.16380, 5),
    ("GBP/USD", "GBPUSD=X", "British Pound / US Dollar", "Majors", 1.33520, 5),
    ("USD/JPY", "USDJPY=X", "US Dollar / Japanese Yen", "Majors", 151.284, 3),
    ("USD/CHF", "USDCHF=X", "US Dollar / Swiss Franc", "Majors", 0.79412, 5),
    ("AUD/USD", "AUDUSD=X", "Australian Dollar / US Dollar", "Majors", 0.65518, 5),
    ("USD/CAD", "USDCAD=X", "US Dollar / Canadian Dollar", "Majors", 1.37905, 5),
    ("NZD/USD", "NZDUSD=X", "New Zealand Dollar / US Dollar", "Majors", 0.59840, 5),
    ("EUR/GBP", "EURGBP=X", "Euro / British Pound", "Crosses", 0.87160, 5),
    ("EUR/JPY", "EURJPY=X", "Euro / Japanese Yen", "Crosses", 176.050, 3),
    ("GBP/JPY", "GBPJPY=X", "British Pound / Japanese Yen", "Crosses", 201.980, 3),
    ("AUD/JPY", "AUDJPY=X", "Australian Dollar / Japanese Yen", "Crosses", 99.120, 3),
    ("USD/TRY", "USDTRY=X", "US Dollar / Turkish Lira", "Exotics", 43.1250, 4),
    ("USD/ZAR", "USDZAR=X", "US Dollar / South African Rand", "Exotics", 17.2400, 4),
    ("USD/MXN", "USDMXN=X", "US Dollar / Mexican Peso", "Exotics", 18.3900, 4),
    ("XAU/USD", "GC=F", "Gold / US Dollar", "Metal", 4128.40, 2),
    ("XAG/USD", "SI=F", "Silver / US Dollar", "Metal", 49.880, 3),
]
FX_CATEGORIES = ["All", "Majors", "Crosses", "Exotics", "Metal", "Macro"]

_MACRO = [
    ("Dollar Index", "DXY", "DX-Y.NYB", 98.42, 2),
    ("US 10Y Treasury", "US10Y", "^TNX", 4.38, 2),
    ("Gold", "XAUUSD", "GC=F", 4128.40, 2),
    ("Brent Oil", "UKOIL", "BZ=F", 64.85, 2),
    ("Dollar / TRY", "USDTRY", "USDTRY=X", 43.1250, 4),
    ("Bitcoin", "BTCUSD", "BTC-USD", 108420.0, 0),
]

# Backtest hızlı seçim: (görünen kod, yfinance sembolü, ad)
BT_QUICK = [
    ("AAPL", "AAPL", "Apple Inc."), ("NVDA", "NVDA", "NVIDIA Corp."),
    ("SPX", "^GSPC", "S&P 500"), ("XU100", "XU100.IS", "BIST 100"),
    ("THYAO", "THYAO.IS", "Turkish Airlines"), ("MU", "MU", "Micron Technology"),
    ("EURUSD", "EURUSD=X", "Euro / US Dollar"), ("BTCUSD", "BTC-USD", "Bitcoin"),
]


def _build_names():
    names = {}
    for t, c in COMPANIES.items():
        names[t] = (c["name"], c["sector"])
    for t, (n, s) in SCAN_EXTRA.items():
        names.setdefault(t, (n, s))
    for sname, etf, cons in SECTORS:
        names.setdefault(etf, (f"{sname} sector ETF", "Sector ETF"))
        for t, n, _w in cons:
            names.setdefault(t, (n, sname))
    for p, sym, n, cat, _b, _d in _FX_LIST:
        names.setdefault(sym, (f"{p} · {n}", "Commodities" if cat == "Metal" else "FX"))
    for n, _code, sym, _b, _d in _MACRO:
        names.setdefault(sym, (n, "Macro"))
    for _code, sym, n in BT_QUICK:
        names.setdefault(sym, (n, ""))
    names.setdefault("^VIX", ("CBOE Volatility Index (VIX)", "Index"))
    return names


NAMES = _build_names()
KNOWN = set(NAMES)


def company_name(t):
    return NAMES.get(t, (t, ""))[0]


def company_sector(t):
    return NAMES.get(t, ("", ""))[1]


def logo_url(t):
    """Hisse logoları (Financial Modeling Prep'in açık logo servisi, ticker bazlı).
    Döviz/kripto/endeks sembolleri için boş döner → baş harfler gösterilir."""
    if not t or any(ch in t for ch in "=^") or t.endswith((".IS", "-USD")):
        return ""
    return f"https://financialmodelingprep.com/image-stock/{t.upper()}.png"


# v5.29 — logo var mı? (Safari kırık resmi "?" kutusu olarak gösterir; img::after yedeği orada çalışmaz) → sunucu
# tarafında bir kez denenir, 7 gün saklanır: url = logo var · "" = yok (baş harf rozeti) · kayıt yok = bilinmiyor
_LOGO_ST = globals().get("_LOGO_ST") or {}
_LOGO_LOCK = globals().get("_LOGO_LOCK") or __import__("threading").Lock()
_LOGO_TTL = 7 * 86400


def logo_state(t):
    """Önbellekteki sonuç: logo URL'si (var), "" (yok) ya da None (henüz denenmedi)."""
    r = _LOGO_ST.get(str(t or "").upper())
    if not r or time.time() - r[1] > (_LOGO_TTL if r[0] else 86400):
        return None
    return r[0]


def _logo_probe(t):
    url = logo_url(t)
    ok = ""
    if url and _HAS_REQ:
        try:
            r = requests.get(url, timeout=4, stream=True, headers={"User-Agent": "Mozilla/5.0 (pulse-dashboard)"})
            ct = str(r.headers.get("content-type") or "").lower()
            n = int(r.headers.get("content-length") or 0)
            body = r.raw.read(400, decode_content=True) if r.status_code == 200 else b""
            r.close()
            if r.status_code == 200 and ct.startswith("image") and (n == 0 or n > 200) and len(body) > 100:
                ok = url
        except Exception:
            return None                        # ağ hatası → bilinmiyor kalsın, sonra yeniden denenir
    with _LOGO_LOCK:
        _LOGO_ST[str(t).upper()] = (ok, time.time())
    return ok


def logo_check(tickers, wait=2.5):
    """Bilinmeyen logoları paralel dener (en çok `wait` sn bekler; geç kalanlar arka planda biter)."""
    todo = [t for t in dict.fromkeys(str(x or "").upper() for x in tickers or []) if t and logo_url(t)
            and logo_state(t) is None]
    if not todo:
        return
    ex = _logo_pool()
    futs = [ex.submit(_logo_probe, t) for t in todo[:40]]
    if wait:
        try:
            from concurrent.futures import wait as _fw
            _fw(futs, timeout=wait)
        except Exception:
            pass


def _logo_pool():
    g = globals()
    if g.get("_LOGO_POOL") is None:
        from concurrent.futures import ThreadPoolExecutor
        g["_LOGO_POOL"] = ThreadPoolExecutor(max_workers=8, thread_name_prefix="pulse-logo")
    return g["_LOGO_POOL"]


def _seed(t):
    return sum(ord(c) for c in str(t)) + 7


# ======================================================================
# Sentetik (mock) fiyat — yalnızca bilinen semboller, veri gelmezse
# ======================================================================
_SYN_BASE = {"SPY": 560.0, "QQQ": 485.0, "DIA": 421.0, "IWM": 228.0, "^GSPC": 5600.0,
             "^VIX": 16.0, "XU100.IS": 10842.0, "THYAO.IS": 312.5, "BTC-USD": 108420.0}
for _p, _sym, _n, _c, _b, _d in _FX_LIST:
    _SYN_BASE.setdefault(_sym, _b)
for _n, _code, _sym, _b, _d in _MACRO:
    _SYN_BASE.setdefault(_sym, _b)

_synth_cache = {}


def _syn_vol(t):
    if t.endswith("=X"):
        return 0.004
    if t == "BTC-USD":
        return 0.03
    if t == "^VIX":
        return 0.05
    if t.startswith("^") or t.endswith(".IS"):
        return 0.012
    return 0.018


def _synth(t):
    if t in _synth_cache:
        return _synth_cache[t]
    rng = np.random.default_rng(_seed(t))
    n = _FULL_DAYS
    dates = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=n)
    start = _SYN_BASE.get(t, rng.uniform(40, 420))
    vol = _syn_vol(t)
    rets = rng.normal(rng.uniform(-0.0001, 0.0006), vol, n)
    close = start * np.cumprod(1 + rets)
    close = close / close[-1] * start * rng.uniform(0.9, 1.1)
    open_ = close * (1 + rng.normal(0, vol * 0.25, n))
    high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, vol * 0.35, n)))
    low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, vol * 0.35, n)))
    volume = (rng.integers(2_000_000, 45_000_000, n) if not t.endswith("=X") else np.zeros(n)).astype(float)
    df = pd.DataFrame({"Open": open_, "High": high, "Low": low, "Close": close, "Volume": volume}, index=dates)
    df.index.name = "Date"
    df.attrs["src"] = "mock"
    _synth_cache[t] = df
    return df


# ======================================================================
# Düşük seviye çekiciler
# ======================================================================
def _clean_ohlc(df, keep_tz=False):
    """keep_tz=True (v5.11): saat dilimi korunur — seans dışı barların (☀️ / 🌙) hangi dilime düştüğünü bilmek için.
    Varsayılan: saat dilimi atılır (günlük veride takvim günü, gün içi veride borsanın yerel saati kalır)."""
    if df is None or len(df) == 0:
        return pd.DataFrame(columns=["Open", "High", "Low", "Close", "Volume"])
    out = pd.DataFrame(index=df.index)
    for c in ["Open", "High", "Low", "Close", "Volume"]:
        out[c] = pd.to_numeric(df[c], errors="coerce") if c in df.columns else np.nan
    out = out.dropna(subset=["Close"])
    for c in ["Open", "High", "Low"]:
        out[c] = out[c].fillna(out["Close"])
    out["Volume"] = out["Volume"].fillna(0.0)
    idx = pd.to_datetime(out.index)
    if getattr(idx, "tz", None) is not None and not keep_tz:
        idx = idx.tz_localize(None)
    out.index = idx
    out.index.name = "Date"
    return out


def _split_batch(raw, tickers, keep_tz=False):
    out = {}
    if raw is None or len(raw) == 0:
        return out
    cols = raw.columns
    if isinstance(cols, pd.MultiIndex):
        l0, l1 = set(cols.get_level_values(0)), set(cols.get_level_values(1))
        for t in tickers:
            try:
                if t in l0:
                    sub = raw.xs(t, axis=1, level=0)
                elif t in l1:
                    sub = raw.xs(t, axis=1, level=1)
                else:
                    continue
            except Exception:
                continue
            sub = _clean_ohlc(sub, keep_tz)
            if len(sub):
                out[t] = sub
    elif len(tickers) == 1:
        sub = _clean_ohlc(raw, keep_tz)
        if len(sub):
            out[tickers[0]] = sub
    return out


def _download(tickers, period="5d", interval="1d", prepost=False, keep_tz=False):
    """TEK istekte çok sembol (Yahoo rate-limit'ine karşı en etkili yöntem)."""
    tickers = list(tickers)
    if not (_HAS_YF and tickers):
        return {}
    try:
        raw = yf.download(tickers, period=period, interval=interval, group_by="ticker",
                          auto_adjust=False, progress=False, threads=True, prepost=bool(prepost))
    except Exception:
        return {}
    return _split_batch(raw, tickers, keep_tz)


@_ttl_cache(240, fail_ttl=60)
def _batch_short(tickers, period="5d", interval="1d"):
    return _download(tickers, period, interval)


@_ttl_cache(1800, fail_ttl=120)
def _batch_long(tickers, period="1mo"):
    return _download(tickers, period, "1d")


def _split_map(raw):
    """v5.16: Aktiensplits aus der Yahoo-Historie → {YYYY-MM-DD: Verhältnis} (für die Short-Interest-Bereinigung)."""
    try:
        sp = pd.to_numeric(raw["Stock Splits"], errors="coerce").dropna()
        sp = sp[(sp > 0) & (sp != 1)]
        return {pd.Timestamp(i).strftime("%Y-%m-%d"): float(v) for i, v in sp.items()}
    except Exception:
        return {}


def _div_map(raw):
    """v5.32: Temettüler aynı max-geçmiş isteğinden → {YYYY-MM-DD: tutar}; sütun yoksa None (bilinmiyor)."""
    try:
        if "Dividends" not in raw.columns:
            return None
        dv = pd.to_numeric(raw["Dividends"], errors="coerce").dropna()
        dv = dv[dv > 0]
        return {pd.Timestamp(i).strftime("%Y-%m-%d"): float(v) for i, v in dv.items()}
    except Exception:
        return None


@_ttl_cache(3600, fail_ttl=120)
def get_history_max(t):
    """Tüm günlük geçmiş (lookback = MAX). Gelmezse ~6 yıllık geçmişe düşer."""
    if _HAS_YF:
        try:
            raw = yf.Ticker(t).history(period="max", auto_adjust=False)
            df = _clean_ohlc(raw)
            if len(df) > 30:
                df.attrs["src"] = "real"
                df.attrs["splits"] = _split_map(raw)
                df.attrs["divs"] = _div_map(raw)
                return df
        except Exception:
            pass
    return get_history(t)


@_ttl_cache(1800, fail_ttl=90)
def get_history(t):
    """~6 yıllık günlük OHLCV. Gerçek → bilinen sembolde mock → yoksa boş."""
    if _HAS_YF:
        try:
            df = _clean_ohlc(yf.Ticker(t).history(period="6y", auto_adjust=False))
            if len(df) > 30:
                df.attrs["src"] = "real"
                return df
        except Exception:
            pass
    if t in KNOWN:
        df = _synth(t).copy()
        df.attrs["src"] = "mock"
        return df
    df = pd.DataFrame(columns=["Open", "High", "Low", "Close", "Volume"])
    df.attrs["src"] = "none"
    return df


def get_ohlc(t, days=180):
    df = get_history(t)
    out = df.tail(days).copy()
    out.attrs = dict(df.attrs)
    return out


_INTRA_MIN = {"1m": 1, "2m": 2, "5m": 5, "15m": 15, "30m": 30, "60m": 60, "1h": 60, "90m": 90}
_PERIOD_DAYS = {"1d": 1, "2d": 2, "5d": 5, "7d": 5, "1mo": 22, "60d": 42, "3mo": 66, "6mo": 126, "1y": 252,
                "2y": 504, "730d": 504}


def _synth_intraday(t, period="5d", interval="5m"):
    key = ("intra", t, period, interval)
    if key in _synth_cache:
        return _synth_cache[key]
    mins = _INTRA_MIN.get(interval, 5)
    daily = _synth(t)
    n_days = min(_PERIOD_DAYS.get(period, 5), len(daily))
    allday = t.endswith(("=X", "=F", "-USD"))
    per = (24 * 60 if allday else 390) // mins
    start_h = 0.0 if allday else 9.5
    rng = np.random.default_rng(_seed(t) + mins * 31 + n_days)
    idx = []
    for d in daily.index[-n_days:]:
        base = pd.Timestamp(d).normalize() + pd.Timedelta(hours=start_h)
        idx.extend(base + pd.Timedelta(minutes=mins * k) for k in range(per))
    n = len(idx)
    vol = _syn_vol(t) / np.sqrt(per)
    close = np.cumprod(1 + rng.normal(0, vol, n))
    close = close / close[-1] * float(daily["Close"].iloc[-1])
    open_ = np.r_[close[0], close[:-1]] * (1 + rng.normal(0, vol * 0.2, n))
    high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, vol * 0.4, n)))
    low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, vol * 0.4, n)))
    volume = (np.zeros(n) if t.endswith("=X") else rng.integers(20_000, 900_000, n)).astype(float)
    df = pd.DataFrame({"Open": open_, "High": high, "Low": low, "Close": close, "Volume": volume},
                      index=pd.DatetimeIndex(idx, name="Date"))
    df.attrs["src"] = "mock"
    _synth_cache[key] = df
    return df


@_ttl_cache(180, fail_ttl=60)
def get_intraday(t, period="5d", interval="5m"):
    """Gün içi mumlar (1G / 1H grafikleri için). Gerçek → bilinen sembolde mock → boş."""
    if _HAS_YF:
        try:
            df = _clean_ohlc(yf.Ticker(t).history(period=period, interval=interval, auto_adjust=False))
            if len(df) > 10:
                df.attrs["src"] = "real"
                return df
        except Exception:
            pass
    if t in KNOWN:
        df = _synth_intraday(t, period, interval).copy()
        df.attrs["src"] = "mock"
        return df
    df = pd.DataFrame(columns=["Open", "High", "Low", "Close", "Volume"])
    df.attrs["src"] = "none"
    return df


# v5.51 (Besitzer: 1-Minuten-Kerzen sollen sich live bewegen, auch zur New Yorker Eröffnung) — nur die letzten Kerzen
#   über die Yahoo-Chart-API (eine kleine Anfrage, ohne yfinance), 4 s gemeinsam für alle Nutzer zwischengespeichert.
#   Die laufende Kerze wird mit dem letzten Kurs (meta.regularMarketPrice) nachgezogen. Liefert [[ms, o, h, l, c, v], …]
#   oder [] — nie Beispieldaten.
import threading as _threading  # noqa: E402
_TAIL = globals().get("_TAIL") or {}
_TAIL_LOCK = globals().get("_TAIL_LOCK") or _threading.Lock()


def get_live_tail(t, interval="1m", n=6, ttl=4.0):
    key, now = (t, interval), time.time()
    with _TAIL_LOCK:
        c = _TAIL.get(key)
        if c and now - c[0] < ttl:
            return c[1]
        _TAIL[key] = (now, c[1] if c else [])          # gleichzeitige Aufrufe warten nicht auf dieselbe Anfrage
    out = []
    if _HAS_REQ:
        for host in ("query1", "query2"):
            try:
                r = requests.get(f"https://{host}.finance.yahoo.com/v8/finance/chart/{t}", headers=_HEADERS,
                                 timeout=4, params={"range": "1d", "interval": interval, "includePrePost": "false"})
                res = ((((r.json() or {}).get("chart") or {}).get("result")) or [None])[0]
                if not res or not res.get("timestamp"):
                    continue
                ts = res["timestamp"]
                q = (((res.get("indicators") or {}).get("quote")) or [{}])[0]
                o_, h_, l_, c_, v_ = (q.get(k) or [] for k in ("open", "high", "low", "close", "volume"))
                for i in range(min(len(ts), len(c_)))[-n:]:
                    vals = [o_[i] if i < len(o_) else None, h_[i] if i < len(h_) else None,
                            l_[i] if i < len(l_) else None, c_[i]]
                    if any(x is None for x in vals):
                        continue
                    vol = v_[i] if i < len(v_) and v_[i] is not None else 0
                    out.append([int(ts[i]) * 1000] + [round(float(x), 6) for x in vals] + [float(vol)])
                meta = res.get("meta") or {}
                lp, lt = meta.get("regularMarketPrice"), meta.get("regularMarketTime")
                if out and lp and lt and int(lt) * 1000 >= out[-1][0]:
                    b = out[-1]
                    b[4] = round(float(lp), 6)
                    b[2], b[3] = max(b[2], b[4]), min(b[3], b[4])
                break
            except Exception:
                continue
    with _TAIL_LOCK:
        _TAIL[key] = (time.time(), out)
    return out


def add_emas(df, periods=(20, 50, 100, 200)):
    out = df.copy()
    for p in periods:
        out[f"EMA{p}"] = out["Close"].ewm(span=p, adjust=False).mean()
    out.attrs = dict(df.attrs)
    return out


# ======================================================================
# Fiyat özetleri (toplu)
# ======================================================================
ET = "America/New_York"          # ABD seansı: ☀️ 04:00–09:30 · normal 09:30–16:00 · 🌙 16:00–20:00 (ET)
# v5.11 — Pre-Market / After-Hours satırları SABİT ALMAN SAATİYLE (MEZ / MESZ) açılıp kapanır:
#   ☀️ 10:00 → ABD normal açılışı (genelde 15:30) · normal seans ve kapanış → 24:00: resmî kapanış (satır yok) ·
#   🌙 00:00 → 10:00 ve ABD'de işlem olmayan günlerin tamamı (hafta sonu, ABD tatili) — son seansın 🌙 fiyatı.
DE_TZ = TZ
EXT_PRE_DE = 10 * 60             # ☀️ 10:00 deutscher Zeit
EXT_POST_DE = 0                  # 🌙 00:00 deutscher Zeit (bis 10:00)
EXT_NO_TYPES = ("INDEX", "CURRENCY", "CRYPTOCURRENCY", "FUTURE", "MUTUALFUND", "OPTION")


def _ts_in(now, tz):
    """now (None | unix sn | Timestamp / datetime — saat dilimsizse o dilimin yerel saati) → tz'de Timestamp."""
    if now is None:
        return pd.Timestamp.now(tz=tz)
    if isinstance(now, (int, float, np.integer, np.floating)) and not isinstance(now, bool):
        return pd.Timestamp(float(now), unit="s", tz="UTC").tz_convert(tz)
    t = pd.Timestamp(now)
    return t.tz_localize(tz) if t.tzinfo is None else t.tz_convert(tz)


def us_hours(day):
    """v5.11 — ABD normal seansı o takvim gününde (ET dakika): (açılış, kapanış) · hafta sonu / tatilde None.
    Tatiller ve yarım günler backend'deki borsa takviminden (yüklenemezse yalnızca hafta sonu)."""
    d = pd.Timestamp(day)
    if d.tzinfo is not None:
        d = d.tz_localize(None)
    d = d.normalize()
    if d.weekday() >= 5:
        return None
    try:
        bk_ = sys.modules.get("backend")
        if bk_ is None:
            import backend as bk_          # yalnızca takvim için, tembel (backend mock_data'yı içe aktarmaz)
        return bk_._day_hours("us", d)
    except Exception:
        return (9 * 60 + 30, 16 * 60)


def _prev_session(day, back=12):
    """day'den önceki son ABD işlem günü (takvime göre)."""
    d = pd.Timestamp(day).normalize()
    for i in range(1, back):
        x = d - pd.Timedelta(days=i)
        if us_hours(x):
            return x
    return None


def _et_min_de(day, m):
    """ET'de o günün m. dakikası → Almanya saatiyle aynı takvim gününün dakikası (ABD / AB yaz saati farkı dahil)."""
    d0 = pd.Timestamp(day).normalize()
    t = (d0.tz_localize(ET) + pd.Timedelta(minutes=int(m))).tz_convert(DE_TZ)
    return int((t.tz_localize(None).normalize() - d0).days) * 1440 + t.hour * 60 + t.minute


def ext_window(now=None):
    """v5.11 — feste deutsche Uhrzeiten: welche Zusatzzeile gilt gerade?
    'pre'  ☀️ 10:00 → US-Börsenstart (normal 15:30 MEZ) an US-Handelstagen
    'post' 🌙 00:00 → 10:00 sowie ganztägig an Tagen ohne US-Handel (Wochenende, US-Feiertag) — der letzte
           Nachbörse-Kurs der letzten Sitzung bleibt stehen, bis um 10:00 ☀️ übernimmt
    None   regulärer Handel und Börsenschluss → 24:00: offizieller Schlusskurs, keine Zusatzzeile."""
    try:
        t = _ts_in(now, DE_TZ)
    except Exception:
        return None
    day = t.tz_localize(None).normalize()
    hm = t.hour * 60 + t.minute
    hrs = us_hours(day)
    if hrs is None or hm < EXT_PRE_DE:
        return "post"
    return "pre" if hm < _et_min_de(day, hrs[0]) else None


def live_window(now=None):
    """v5.27 — 23 saatlik işlem: şu an HANGİ fiyat canlı kurstur? (New York saatiyle, ayrı satır yok)
    None   ABD normal seansı açık → günlük kotasyon zaten canlı
    'pre'  ABD işlem günü 04:00 ET → açılış: bugünün seans öncesi fiyatı (yoksa önceki akşamın son fiyatı)
    'post' kapanıştan sonra, gece ve işlem olmayan günler: son seansın kapanış sonrası son fiyatı."""
    try:
        t = _ts_in(now, ET)
    except Exception:
        return None
    h = us_hours(t.tz_localize(None).normalize())
    hm = t.hour * 60 + t.minute
    if h and h[0] <= hm < h[1]:
        return None
    return "pre" if (h and 4 * 60 <= hm < h[0]) else "post"


def live_merge(q, e):
    """v5.27 — normal kotasyon + seans dışı son işlem → TEK canlı kotasyon (ext alanı kalkar).
    Yüzde önceki resmî kapanışa göre: ☀️ önceki seansın kapanışı, 🌙 o seansın önceki kapanışı (gün + akşam)."""
    q = dict(q or {}, ext=None)
    if not e or not e.get("px"):
        return q
    px = float(e["px"])
    base = None
    if e.get("phase") == "post":
        if q.get("day") and q.get("day") == e.get("day") and q.get("prev"):
            base = q["prev"]
        elif q.get("prev_close"):
            base = q["prev_close"]
    if not base:
        base = e.get("ref") or q.get("last")
    q["reg_last"] = q.get("last")
    q["last"] = px
    if base:
        base = float(base)
        q["change_pct"] = (px / base - 1) * 100
        if "change_abs" in q or "prev_close" in q:
            q["change_abs"] = px - base
    q["live"] = e.get("phase")
    q["live_at"] = e.get("at_de")
    return q


def us_regular_open(now=None):
    """ABD normal seansı şu an açık mı (takvim + yarım günler)?"""
    t = _ts_in(now, ET)
    h = us_hours(t.tz_localize(None).normalize())
    return bool(h and h[0] <= t.hour * 60 + t.minute < h[1])


def ext_eligible(sym, qtype=None):
    """Pre-Market / After-Hours yalnızca ABD hisse ve ETF'lerinde — saf endeksler (^GSPC …), döviz, vadeli,
    kripto, fonlar ve ABD dışı borsalar (.DE, .L …) hariç."""
    s_ = str(sym or "").upper().strip()
    if not s_ or s_.startswith("^") or "=" in s_ or "." in s_ or re.search(r"-[A-Z]{3,5}$", s_):
        return False
    return str(qtype or "").upper() not in EXT_NO_TYPES


def market_phase(now=None):
    """ABD hisse seansının anlık evresi: 'pre' | 'regular' | 'post' | 'closed' (New York saatiyle; yalnızca bilgi).
    v5.11: ☀️ / 🌙 satırlarının ne zaman görüneceğine bu değil ext_window (sabit Alman saatleri) karar verir."""
    try:
        t = _ts_in(now, ET)
    except Exception:
        return "closed"
    if t.weekday() >= 5:
        return "closed"
    hm = t.hour * 60 + t.minute
    if 4 * 60 <= hm < 9 * 60 + 30:
        return "pre"
    if 9 * 60 + 30 <= hm < 16 * 60:
        return "regular"
    if 16 * 60 <= hm < 20 * 60:
        return "post"
    return "closed"


def _ext_phase_of(ts):
    """1 dakikalık barın zaman damgası hangi seans dilimine düşüyor? 'pre' | 'post' | None (normal seans).
    v5.11: saat dilimsiz damga borsa (New York) saati sayılır."""
    try:
        t = pd.Timestamp(ts)
        t = t.tz_localize(ET) if t.tzinfo is None else t.tz_convert(ET)
    except Exception:
        return None
    h = us_hours(t.tz_localize(None).normalize())
    if not h:
        return None
    hm = t.hour * 60 + t.minute
    if 4 * 60 <= hm < h[0]:
        return "pre"
    if h[1] <= hm < 20 * 60:
        return "post"
    return None


@_ttl_cache(60, fail_ttl=45)
def _batch_ext(tickers):
    """Seans öncesi / sonrası dahil 1 dakikalık barlar, son işlem günü (≤ 60 sn önbellek).
    v5.11: saat dilimi KORUNUR — eskiden atılıyordu ve barın ☀️ / 🌙 dilimi hiç bulunamıyordu."""
    return _download(tickers, "1d", "1m", prepost=True, keep_tz=True)


@_ttl_cache(120, fail_ttl=60)
def _batch_ext5(tickers):
    """v5.11 yedeği: son 5 işlem günü, 5 dakikalık barlar — 1 günlük veri yetmediğinde (☀️ başında henüz işlem yoksa
    önceki akşamın 🌙 fiyatı, tatil sonrası vb.)."""
    return _download(tickers, "5d", "5m", prepost=True, keep_tz=True)


def _ext_pick(df, win, q, now=None):
    """v5.11 — seans dışı son işlem fiyatı (HANGİ satırın gösterileceğine ext_window karar verir).
    win='pre'  → bugünün ☀️ barları (04:00 – açılış ET); henüz işlem yoksa önceki seansın son 🌙 fiyatı (carry)
    win='post' → son tamamlanmış seansın 🌙 barları (kapanış – 20:00 ET)
    Referans: ilgili NORMAL seansın kapanışı (günlük veriden; yoksa o günün son normal-seans barından)."""
    if df is None or not len(df) or "Close" not in df:
        return None
    c = pd.to_numeric(df["Close"], errors="coerce")
    c = c[np.isfinite(c.to_numpy(float)) & (c.to_numpy(float) > 0)]
    if not len(c):
        return None
    idx = pd.DatetimeIndex(c.index)
    idx = idx.tz_localize(ET) if idx.tz is None else idx.tz_convert(ET)
    vals = c.to_numpy(float)
    hm = np.asarray(idx.hour * 60 + idx.minute)
    days = idx.tz_localize(None).normalize()
    now_et = _ts_in(now, ET)
    today = now_et.tz_localize(None).normalize()
    sess = {}
    for d in sorted(set(days)):
        if d <= today:
            h = us_hours(d)
            if h:
                sess[d] = h

    def part(d, kind):
        if d is None or d not in sess:
            return None
        o, cl = sess[d]
        m = np.asarray(days == d)
        if kind == "pre":
            m = m & (hm >= 4 * 60) & (hm < o)
        elif kind == "reg":
            m = m & (hm >= o) & (hm < cl)
        else:
            m = m & (hm >= cl) & (hm < 20 * 60)
        ii = np.flatnonzero(m)
        return (idx[ii[-1]], float(vals[ii[-1]])) if len(ii) else None

    def ref_close(d):
        ds = d.strftime("%Y-%m-%d") if d is not None else ""
        if ds and q.get("day") == ds and q.get("last"):
            return float(q["last"])
        if ds and q.get("prev_day") == ds and q.get("prev"):
            return float(q["prev"])
        r = part(d, "reg")
        if r:
            return r[1]
        return float(q.get("last") or 0) or None

    carry = False
    if win == "pre":
        ref_d = _prev_session(today)
        hit = part(today, "pre")
        if hit is None:                     # henüz ☀️ işlemi yok → önceki seansın son 🌙 fiyatı (nahtloser Übergang)
            hit, carry = part(ref_d, "post"), True
    else:
        h = us_hours(today)
        ref_d = today if (h and now_et.hour * 60 + now_et.minute >= h[1]) else _prev_session(today)
        hit = part(ref_d, "post")
    if hit is None or ref_d is None:
        return None
    ts, px = hit
    ref = ref_close(ref_d)
    # v5.3: small cap'lerde seans dışı +%400 / −%60 gerçek olabilir — yalnızca bariz veri hatası elenir
    if not (ref and ref > 0 and px > 0) or not (-0.9 < px / ref - 1 < 5.0):
        return None
    return {"phase": win, "px": px, "chg_abs": px - ref, "chg_pct": (px / ref - 1) * 100, "ref": ref,
            "at": ts.strftime("%H:%M"), "at_de": ts.tz_convert(DE_TZ).strftime("%H:%M"),
            "day": ts.strftime("%Y-%m-%d"), "carry": carry}


def get_ext_quotes(tickers, now=None):
    """v5.0 → v5.27 — CANLI kotasyonlar (23 saatlik işlem): seans dışında 'last' / 'change_pct' doğrudan son
    seans dışı işlemin fiyatıdır (live_merge) — ayrı ☀️ / 🌙 satırı yok, q['ext'] her zaman None.
    Hangi fiyatın canlı olduğuna live_window (New York saati) karar verir; fiyat Yahoo'nun seans dışı 1 dakikalık
    barlarından gelir (yetmezse 5 günlük 5 dakikalık yedek). Yalnızca ABD hisse ve ETF'leri; diğerleri günlük kotasyon.
    q['live'] = 'pre' | 'post' | yok, q['reg_last'] = resmî kapanış (yalnızca bilgi)."""
    base = get_quotes(tickers)
    for q in base.values():
        q["ext"] = None
    win = live_window(now)
    if win is None:
        return base
    syms = tuple(sorted(t for t, q in base.items() if q.get("src") == "real" and ext_eligible(t)))
    todo, found = list(syms), {}
    for fn in (_batch_ext, _batch_ext5):
        if not todo:
            break
        try:
            data = fn(tuple(todo))
        except Exception:
            data = {}
        miss = []
        for t in todo:
            e = _ext_pick(data.get(t), win, base[t], now)
            if e:
                found[t] = e
            else:
                miss.append(t)
        todo = miss
    for t, e in found.items():
        base[t] = live_merge(base[t], e)
    return base


def _ext_raw(tickers, win, now=None):
    """v5.27 — seans dışı son işlem (birleştirilmeden): {ticker: ext} — get_ext için."""
    base = get_quotes(tickers)
    out = {}
    for t, q in base.items():
        if q.get("src") != "real" or not ext_eligible(t):
            continue
        for fn in (_batch_ext, _batch_ext5):
            try:
                e = _ext_pick(fn((t,)).get(t), win, q, now)
            except Exception:
                e = None
            if e:
                out[t] = e
                break
    return out


def get_ext(sym, detail=None, now=None):
    """v5.11 → v5.27 — TEK sembolün seans dışı son işlemi (live_window'a göre) — yalnızca live_detail birleştirmek
    için kullanır, ayrı satır olarak gösterilmez.
    Sıra: Yahoo dakika barları (izleme listesi / tablolarla aynı kaynak) → get_company_detail'deki Yahoo kotasyon
    alanları (preMarketPrice / postMarketPrice — yalnızca saate uyuyorsa)."""
    d = detail or {}
    win = live_window(now)
    if win is None or not ext_eligible(sym, d.get("quote_type")) or d.get("src") not in (None, "real"):
        return None
    e = _ext_raw([sym], win, now).get(sym)
    if e:
        return e
    e2 = d.get("ext") or {}
    if e2.get("px"):
        if e2.get("phase") == win:
            return e2
        if win == "pre" and e2.get("phase") == "post":     # henüz ☀️ işlemi yok: son 🌙 fiyatı, nahtlos
            return dict(e2, phase="pre", carry=True)
    return None


def live_detail(sym, d, now=None):
    """v5.27 — detay başlığı için TEK canlı fiyat: seans dışı son işlem 'last' / 'change_*' içine birleştirilir."""
    try:
        e = get_ext(sym, d, now)
    except Exception:
        e = None
    return live_merge(d, e)


# ======================================================================
# v5.60 — İkinci fiyat kaynakları: Binance (kripto, anahtarsız) ve Finnhub (ABD hisse / ETF, FINNHUB_API_KEY).
# Yahoo bir sembol için veri vermezse örnek veriden ÖNCE bunlar denenir (src "real", via "Binance" / "Finnhub").
# price_check(t) aynı fiyatı ikinci kaynaktan doğrular (Pulse AI cevaplarında kullanır). Hiçbir değer üretilmez.
# ======================================================================
_BN_KLINES = "https://data-api.binance.vision/api/v3/klines"   # yalnız piyasa verisi; ABD sunucularından da açık
_FH_QUOTE = "https://finnhub.io/api/v1/quote"
ALT_MAX = 12                     # bir get_quotes çağrısında en fazla bu kadar sembol için ikinci kaynak (Finnhub: 60/dk)


def binance_symbol(t):
    """'BTC-USD' → 'BTCUSDT' (Binance'te USD yerine USDT çifti); kripto değilse None."""
    t = (t or "").upper()
    base = t[:-4] if t.endswith("-USD") else ""
    return base + "USDT" if base.isalnum() and 2 <= len(base) <= 10 else None


def _utc_day(ms):
    try:
        return time.strftime("%Y-%m-%d", time.gmtime(float(ms) / (1000 if float(ms) > 1e11 else 1)))
    except Exception:
        return None


@_ttl_cache(30, fail_ttl=60)
def binance_daily(t):
    """Binance son iki günlük mum (UTC): {last, prev, volume, day, prev_day, via} ya da None."""
    sym = binance_symbol(t)
    if not sym or requests is None or not _gate_ok("binance"):
        return None
    try:
        r = requests.get(_BN_KLINES, params={"symbol": sym, "interval": "1d", "limit": 2}, timeout=8)
        if r.status_code == 400:                     # böyle bir çift yok → yalnız bu sembol
            return None
        if not r.ok:
            _gate_fail("binance")
            return None
        k = r.json()
        _gate_ok_reset("binance")
        if not isinstance(k, list) or len(k) < 2:
            return None
        prev, last = float(k[-2][4]), float(k[-1][4])
        if not (last > 0 and prev > 0):
            return None
        return {"last": last, "prev": prev, "volume": float(k[-1][5]), "day": _utc_day(k[-1][0]),
                "prev_day": _utc_day(k[-2][0]), "via": "Binance"}
    except Exception:
        _gate_fail("binance")
        return None


@_ttl_cache(30, fail_ttl=60)
def finnhub_quote(t):
    """Finnhub /quote (ABD hisse / ETF): {last, prev, day, via} ya da None. Anahtar başlıkta gider, loglanmaz."""
    key = finnhub_key()
    t = (t or "").upper()
    if not key or requests is None or not t or any(c in t for c in "=^.") or t.endswith("-USD"):
        return None
    if not _gate_ok("finnhub_q"):
        return None
    try:
        r = requests.get(_FH_QUOTE, params={"symbol": t}, headers={"X-Finnhub-Token": key}, timeout=8)
        if not r.ok:
            _gate_fail("finnhub_q")              # 429 (60/dk) ya da anahtar hatası → artan bekleme
            return None
        _gate_ok_reset("finnhub_q")
        j = r.json() or {}
        last, prev = float(j.get("c") or 0), float(j.get("pc") or 0)
        if not (last > 0 and prev > 0):          # bilinmeyen sembolde Finnhub 0 döndürür
            return None
        return {"last": last, "prev": prev, "volume": 0.0, "day": _utc_day(j.get("t") or 0), "prev_day": None,
                "via": "Finnhub"}
    except Exception:
        _gate_fail("finnhub_q")
        return None


def alt_quote(t):
    """Yahoo'nun yerine / yanında ikinci kaynak: kripto → Binance, ABD hisse / ETF → Finnhub."""
    return binance_daily(t) if binance_symbol(t) else finnhub_quote(t)


@_ttl_cache(60, fail_ttl=60)
def price_check(t):
    """Yahoo fiyatını ikinci kaynakla karşılaştırır → {main, alt, via, diff_pct} ya da None (ikinci kaynak yok)."""
    q = get_quotes([t]).get(t) or {}
    if q.get("via"):                             # fiyat zaten ikinci kaynaktan geldi
        return {"main": None, "alt": q.get("last"), "via": q["via"], "diff_pct": None}
    a = alt_quote(t)
    if not a:
        return None
    main = q.get("last") if q.get("src") == "real" else None
    diff = (a["last"] / main - 1) * 100 if main else None
    return {"main": main, "alt": a["last"], "via": a["via"], "diff_pct": diff}


def get_quotes(tickers):
    """{ticker: {last, prev, change_pct, src, ...}} — tek toplu istekle.
    v5.11: 'day' / 'prev_day' = son iki günlük mumun tarihi (☀️ / 🌙 yüzdesinin referans kapanışı için)."""
    ticks = tuple(dict.fromkeys(t for t in tickers if t))
    if not ticks:
        return {}
    data = _batch_short(tuple(sorted(ticks)), "5d", "1d")
    # v5.60: Yahoo'nun veremediği semboller → önce ikinci kaynak (Binance / Finnhub), örnek veri ancak sonra
    miss = [t for t in ticks if (data.get(t) is None or len(data.get(t)) < 2) and (binance_symbol(t) or finnhub_key())]
    miss = miss[:ALT_MAX]
    alts = dict(zip(miss, _pmap(alt_quote, miss, workers=6))) if miss else {}
    out = {}
    for t in ticks:
        df = data.get(t)
        day_ = prev_day = via = None
        if df is not None and len(df) >= 2:
            last, prev, src = float(df["Close"].iloc[-1]), float(df["Close"].iloc[-2]), "real"
            vol = float(df["Volume"].iloc[-1]) if "Volume" in df else 0.0
            try:
                day_ = pd.Timestamp(df.index[-1]).strftime("%Y-%m-%d")
                prev_day = pd.Timestamp(df.index[-2]).strftime("%Y-%m-%d")
            except Exception:
                pass
        elif alts.get(t):                            # v5.60: gerçek fiyat, ikinci kaynaktan
            a_ = alts[t]
            last, prev, src, vol = a_["last"], a_["prev"], "real", float(a_.get("volume") or 0.0)
            day_, prev_day, via = a_.get("day"), a_.get("prev_day"), a_["via"]
        elif t in KNOWN:
            s = _synth(t)
            last, prev, src = float(s["Close"].iloc[-1]), float(s["Close"].iloc[-2]), "mock"
            vol = float(s["Volume"].iloc[-1])
        else:
            continue
        name, sector = NAMES.get(t, (t, ""))
        out[t] = {"ticker": t, "name": name, "sector": sector, "last": last, "prev": prev,
                  "volume": vol, "change_pct": (last / prev - 1) * 100 if prev else 0.0, "src": src,
                  "day": day_, "prev_day": prev_day}
        if via:
            out[t]["via"] = via
    return out


@_ttl_cache(40, fail_ttl=30)
def _batch_live(tickers):
    return _download(tickers, "1d", "1m")


def get_live_quotes(tickers):
    """v4.8: Stop-Loss / Take-Profit ve demo emirleri için en taze fiyat — son 1 dakikalık bar (≤ 40 sn önbellek).
    1 dakikalık veri gelmezse (istek hatası, veri yok) get_quotes'taki fiyat kalır. Yalnızca gerçek fiyatlar."""
    base = get_quotes(tickers)
    syms = tuple(sorted(t for t, q in base.items() if q.get("src") == "real"))
    if not syms:
        return base
    try:
        data = _batch_live(syms)
    except Exception:
        data = {}
    for t in syms:
        df = data.get(t)
        try:
            last = float(df["Close"].dropna().iloc[-1]) if df is not None and len(df) else None
        except Exception:
            last = None
        if last and last > 0 and np.isfinite(last):
            q = dict(base[t])
            q["last"], q["live"] = last, True
            if q.get("prev"):
                q["change_pct"] = (last / q["prev"] - 1) * 100
            base[t] = q
    return base


def get_quote(t):
    q = get_quotes([t]).get(t)
    if q:
        return q
    return {"ticker": t, "name": company_name(t), "sector": "", "last": float("nan"),
            "prev": float("nan"), "change_pct": 0.0, "src": "none"}


_INDEX_SPECS = [("SPY", "S&P 500"), ("QQQ", "Nasdaq 100"), ("DIA", "Dow Jones"), ("IWM", "Russell 2000")]


def _mock_index_item(t, sub):
    s = _synth(t)
    series = (s["Close"].iloc[-1] * np.cumprod(1 + np.random.default_rng(_seed(t)).normal(0, 0.0013, 78))).tolist()
    prev = float(s["Close"].iloc[-2])
    return {"ticker": t, "subtitle": sub, "prev_close": prev, "last": float(series[-1]),
            "change_pct": (series[-1] / prev - 1) * 100, "series": series, "src": "mock"}


@_ttl_cache(240, fail_ttl=60)
def get_index_summary():
    ticks = tuple(t for t, _ in _INDEX_SPECS)
    q = get_quotes(ticks)
    intr = _batch_short(tuple(sorted(ticks)), "1d", "5m")
    out = []
    for t, sub in _INDEX_SPECS:
        qq = q.get(t)
        if qq and qq["src"] == "real":
            s = intr.get(t)
            series = [float(x) for x in s["Close"].tolist()][-90:] if s is not None and len(s) > 3 \
                else [qq["prev"], qq["last"]]
            out.append({"ticker": t, "subtitle": sub, "prev_close": qq["prev"], "last": qq["last"],
                        "change_pct": qq["change_pct"], "series": series, "src": "real"})
        else:
            out.append(_mock_index_item(t, sub))
    return out


# ======================================================================
# Şirket / sembol detayı
# ======================================================================
def _fi_get(fi, *names):
    for n in names:
        v = None
        try:
            v = getattr(fi, n)
        except Exception:
            try:
                v = fi[n]
            except Exception:
                v = None
        v2 = _num(v) if not isinstance(v, str) else v
        if v2 not in (None, ""):
            return v2
    return None


def _ts(v):
    if v in (None, "", 0):
        return None
    try:
        f = float(v)
        return pd.Timestamp(f, unit="s") if f > 1e8 else None
    except (TypeError, ValueError):
        try:
            return pd.Timestamp(v)
        except Exception:
            return None


def _type_desc(qt, name):
    qt = (qt or "").upper()
    return {"CURRENCY": f"{name} exchange rate.", "CRYPTOCURRENCY": f"{name} — cryptocurrency.",
            "INDEX": f"{name} index.", "FUTURE": f"{name} — futures contract (commodity/financial).",
            "ETF": f"{name} — exchange-traded fund (ETF).", "MUTUALFUND": f"{name} — investment fund."}.get(qt, "")


def _real_detail(t):
    tk = yf.Ticker(t)
    fi = tk.fast_info
    try:
        info = _info_of(t)              # v5.70: gemeinsamer info-Cache
    except Exception:
        info = {}
    # v5.0: ana fiyat her zaman NORMAL seans fiyatı / kapanışıdır; yüzde aynı çiftten hesaplanır.
    # (Eskiden fast_info.last_price seans dışı fiyatı da içeriyordu → fiyat doğru ama günün yüzdesi yanlış görünüyordu.)
    last = _num(_g(info, "regularMarketPrice", "currentPrice"))
    prev = _num(_g(info, "regularMarketPreviousClose", "previousClose"))
    ext_last = _fi_get(fi, "last_price")
    if last is None:
        last = ext_last
    if prev is None:
        prev = _fi_get(fi, "regular_market_previous_close", "previous_close")
    if last is None or prev is None:
        return None
    ms = str(_g(info, "marketState", default="") or "").upper()
    ext = None
    for ph, states, px_k, ab_k, pc_k in (("pre", ("PRE",), "preMarketPrice", "preMarketChange", "preMarketChangePercent"),
                                         ("post", ("POST", "POSTPOST", "CLOSED", "PREPRE"), "postMarketPrice",
                                          "postMarketChange", "postMarketChangePercent")):
        px = _num(_g(info, px_k))
        if ms in states and px:
            ab = _num(_g(info, ab_k))
            pc = _num(_g(info, pc_k))
            ext = {"phase": ph, "px": float(px),
                   "chg_abs": float(ab) if ab is not None else float(px) - float(last),
                   "chg_pct": float(pc) if pc is not None else (float(px) / float(last) - 1) * 100, "at": ""}
            break
    if ext is None and ext_last and last and abs(float(ext_last) / float(last) - 1) > 0.0005             and market_phase() in ("pre", "post", "closed"):
        ext = {"phase": "pre" if market_phase() == "pre" else "post", "px": float(ext_last),
               "chg_abs": float(ext_last) - float(last), "chg_pct": (float(ext_last) / float(last) - 1) * 100,
               "at": ""}
    base = COMPANIES.get(t, {})
    name = base.get("name") or _g(info, "shortName", "longName") or company_name(t)
    qt = _fi_get(fi, "quote_type") or _g(info, "quoteType", default="")
    pe, fpe = _num(_g(info, "trailingPE")), _num(_g(info, "forwardPE"))
    eps, pt = _num(_g(info, "trailingEps")), _num(_g(info, "targetMeanPrice"))
    div_rate = _num(_g(info, "dividendRate", "trailingAnnualDividendRate")) or 0.0
    nan = float("nan")
    return {
        "ticker": t, "name": name, "sector": base.get("sector") or _g(info, "sector", default="") or company_sector(t),
        "industry": _g(info, "industry", default="") or "", "country": _g(info, "country", default="") or "",
        "website": _g(info, "website", default="") or "", "employees": _g(info, "fullTimeEmployees"),
        "desc": base.get("desc", "") or _type_desc(qt, name),
        "summary_en": _g(info, "longBusinessSummary", "description", default="") or "",
        "quote_type": qt, "currency": _fi_get(fi, "currency") or _g(info, "currency", default="USD"),
        "exchange": _fi_get(fi, "exchange") or _g(info, "exchange", default=""),
        "last": float(last), "prev_close": float(prev), "change_abs": float(last) - float(prev),
        "change_pct": (float(last) / float(prev) - 1) * 100 if prev else 0.0, "ext": ext,
        "market_cap": _fi_get(fi, "market_cap") or _num(_g(info, "marketCap")) or nan,
        "revenue": _num(_g(info, "totalRevenue")) or nan,
        "net_income": _num(_g(info, "netIncomeToCommon")) or nan,
        "eps": eps if eps is not None else nan,
        "shares_out": _fi_get(fi, "shares") or _num(_g(info, "sharesOutstanding")) or nan,
        "pe": pe if pe is not None else nan, "fwd_pe": fpe if fpe is not None else nan,
        "dividend": div_rate, "div_yield": (div_rate / float(last) * 100) if div_rate and last else 0.0,
        "ex_div_date": _ts(_g(info, "exDividendDate")),
        "volume": int(_fi_get(fi, "last_volume") or _num(_g(info, "volume", "regularMarketVolume")) or 0),
        "open": _fi_get(fi, "open") or float(last), "day_low": _fi_get(fi, "day_low") or float(last),
        "day_high": _fi_get(fi, "day_high") or float(last),
        "low_52w": _fi_get(fi, "year_low") or _num(_g(info, "fiftyTwoWeekLow")) or float(last),
        "high_52w": _fi_get(fi, "year_high") or _num(_g(info, "fiftyTwoWeekHigh")) or float(last),
        "beta": _num(_g(info, "beta")) or nan,
        "analysts": str(_g(info, "recommendationKey", default="") or "").replace("_", " ").title() or "—",
        "price_target": pt if pt is not None else nan,
        "target_upside": ((pt / float(last) - 1) * 100) if pt else nan,
        "earnings_date": _ts(_g(info, "earningsTimestamp", "earningsTimestampStart")),
        "src": "real",
    }


def _mock_detail(t):
    s = _synth(t)
    last, prev = float(s["Close"].iloc[-1]), float(s["Close"].iloc[-2])
    rng = np.random.default_rng(_seed(t) + 99)
    shares = rng.uniform(0.2, 16.0) * 1e9
    pe = float(rng.uniform(9, 42))
    has_div = bool(rng.random() < 0.55)
    div = float(rng.uniform(0.4, 3.2)) if has_div else 0.0
    today = pd.Timestamp.today().normalize()
    base = COMPANIES.get(t, {})
    name, sector = NAMES.get(t, (t, ""))
    qt = "CURRENCY" if t.endswith("=X") else "CRYPTOCURRENCY" if t.endswith("-USD") else \
        "INDEX" if t.startswith("^") else "FUTURE" if t.endswith("=F") else "EQUITY"
    mc = last * shares
    return {
        "ticker": t, "name": base.get("name", name), "sector": base.get("sector", sector), "industry": "",
        "country": "", "website": "", "employees": None, "desc": base.get("desc", "") or _type_desc(qt, name),
        "summary_en": "", "quote_type": qt, "currency": "TRY" if t.endswith(".IS") else "USD", "exchange": "",
        "last": last, "prev_close": prev, "change_abs": last - prev, "change_pct": (last / prev - 1) * 100, "ext": None,
        "market_cap": mc, "revenue": mc * rng.uniform(0.08, 0.6), "net_income": mc * rng.uniform(0.01, 0.1),
        "eps": last / pe, "shares_out": shares, "pe": pe, "fwd_pe": pe * rng.uniform(0.82, 0.98),
        "dividend": div, "div_yield": div / last * 100 if div else 0.0,
        "ex_div_date": today - pd.Timedelta(days=int(rng.integers(5, 60))) if has_div else None,
        "volume": int(s["Volume"].iloc[-1]), "open": float(s["Open"].iloc[-1]),
        "day_low": float(s["Low"].iloc[-1]), "day_high": float(s["High"].iloc[-1]),
        "low_52w": float(s["Low"].tail(252).min()), "high_52w": float(s["High"].tail(252).max()),
        "beta": float(rng.uniform(0.55, 1.9)), "analysts": str(rng.choice(["Strong Buy", "Buy", "Hold"])),
        "price_target": last * (1 + rng.uniform(0.05, 0.3)), "target_upside": float(rng.uniform(5, 30)),
        "earnings_date": today + pd.Timedelta(days=int(rng.integers(5, 70))), "src": "mock",
    }


@_ttl_cache(1800, fail_ttl=90)
def get_company_detail(t):
    """Gerçek detay; alınamazsa bilinen sembolde mock; bilinmeyen sembolde None."""
    if _HAS_YF:
        try:
            d = _real_detail(t)
            if d:
                return d
        except Exception:
            pass
    return _mock_detail(t) if t in KNOWN else None


# ======================================================================
# Haberler (gerçek: yfinance) + başlık duyarlılığı
# ======================================================================
_POS = re.compile(r"\b(surg\w*|soar\w*|jump\w*|rall\w*|gain\w*|rise[sn]?|rising|climb\w*|beat[s]?|record|"
                  r"upgrad\w*|bullish|strong\w*|boost\w*|higher|tops?|outperform\w*|rebound\w*|recover\w*)\b", re.I)
_NEG = re.compile(r"\b(plung\w*|slump\w*|fall[s]?|fallen|fell|drop\w*|sink[s]?|sank|tumbl\w*|miss\w*|cut[s]?|"
                  r"downgrad\w*|bearish|weak\w*|lower|loss\w*|slid\w*|warn\w*|fear\w*|crash\w*|declin\w*|"
                  r"pressure|sell-?off)\b", re.I)


def _sentiment(text):
    p, n = len(_POS.findall(text or "")), len(_NEG.findall(text or ""))
    return "Bullish" if p > n else "Bearish" if n > p else "Neutral"


def _age(ts):
    if not ts:
        return 60, "1 h ago", "1 h"
    mins = max(1, int((time.time() - float(ts)) / 60))
    if mins < 60:
        return mins, f"{mins} min ago", f"{mins} min"
    if mins < 1440:
        return mins, f"{mins // 60} h ago", f"{mins // 60} h"
    return mins, f"{mins // 1440} d ago", f"{mins // 1440} d"


def _thumb_url(th):
    try:
        res = sorted(th.get("resolutions") or [], key=lambda r: r.get("width", 0))
        for r in res:
            if r.get("width", 0) >= 300:
                return r.get("url")
        return (res[-1].get("url") if res else None) or th.get("originalUrl")
    except Exception:
        return None


def _parse_news_item(it, ticker=None):
    if not isinstance(it, dict):
        return None
    c = it.get("content") if isinstance(it.get("content"), dict) else None
    try:
        if c:
            title = c.get("title")
            pub_src = (c.get("provider") or {}).get("displayName")
            pub = c.get("pubDate") or c.get("displayTime")
            ts = pd.Timestamp(pub).timestamp() if pub else None
            link = (c.get("canonicalUrl") or {}).get("url") or (c.get("clickThroughUrl") or {}).get("url")
            thumb = _thumb_url(c.get("thumbnail") or {}) if c.get("thumbnail") else None
            summary = c.get("summary") or ""
            related = [x.get("symbol") for x in ((c.get("finance") or {}).get("stockTickers") or [])
                       if isinstance(x, dict) and x.get("symbol")]
        else:
            title = it.get("title")
            pub_src = it.get("publisher")
            ts = it.get("providerPublishTime")
            link = it.get("link")
            thumb = _thumb_url(it.get("thumbnail") or {}) if it.get("thumbnail") else None
            summary = it.get("summary") or ""
            related = list(it.get("relatedTickers") or [])
    except Exception:
        return None
    if not title:
        return None
    mins, when, short = _age(ts)
    return {"ticker": ticker or (related[0] if related else ""), "title": title,
            "source": pub_src or "Yahoo Finance", "when": when, "when_short": short, "age_min": mins,
            "hours_ago": max(1, mins // 60), "sentiment": _sentiment(title + " " + summary),
            "link": link, "thumb": thumb, "summary": summary, "related": related, "src": "real"}


@_ttl_cache(900, fail_ttl=180)
def get_company_news(t, n=6):
    """Yalnızca gerçek kaynaklar: yfinance → Yahoo RSS → Google News RSS."""
    items = []
    if _HAS_YF:
        try:
            raw = yf.Ticker(t).news or []
            items = [p for p in (_parse_news_item(x, t) for x in raw) if p]
        except Exception:
            items = []
    if len(items) < n:
        items = items + _yahoo_rss(t, n * 2)
    if len(items) < n:
        items = items + _google_rss(f'"{company_name(t)}" OR {t} stock', n * 2, t)
    return _dedupe_news(items, n)


def get_watchlist_news(tickers, per_ticker=6, max_tickers=8):   # v5.53: mehr Meldungen für die hohe Karte
    out = []
    for lst in _pmap(lambda t: get_company_news(t, n=per_ticker), list(tickers)[:max_tickers], workers=5):
        out.extend(lst)
    seen, uniq = set(), []
    for x in sorted(out, key=lambda x: x["age_min"]):
        k = x["title"].strip().lower()
        if k not in seen:
            seen.add(k)
            uniq.append(x)
    return uniq


@_ttl_cache(900, fail_ttl=180)
def _search_news(query, n=10):
    """Konu bazlı haber: yfinance araması → Google News RSS."""
    out = []
    if _HAS_YF:
        try:
            raw = yf.Search(query, max_results=1, news_count=n).news or []
            out = [p for p in (_parse_news_item(x) for x in raw) if p]
        except Exception:
            out = []
    if len(out) < max(3, n // 2):
        out = out + _google_rss(query, n)
    return out


NEWS_CATEGORIES = ["All", "Markets", "Forex", "Central Banks", "Commodities", "Turkey"]
# v5.18: „Markets“ = Wall Street, Big Tech / KI (z. B. NVIDIA) — Quelle für die großen Top-Meldungen
_NEWS_Q = {"Markets": ["stock market today Wall Street", "Nvidia AI chips stocks"],
           "Forex": ["forex dollar euro currency"], "Central Banks": ["Federal Reserve ECB central bank rates"],
           "Commodities": ["gold oil prices commodities"], "Turkey": ["Turkey lira Turkish central bank"]}
_YF2PAIR = {"EURUSD=X": "EUR/USD", "GBPUSD=X": "GBP/USD", "USDJPY=X": "USD/JPY", "JPY=X": "USD/JPY",
            "USDCHF=X": "USD/CHF", "AUDUSD=X": "AUD/USD", "USDCAD=X": "USD/CAD", "CAD=X": "USD/CAD",
            "USDTRY=X": "USD/TRY", "TRY=X": "USD/TRY", "GC=F": "XAU/USD", "SI=F": "XAG/USD",
            "CL=F": "WTI", "BZ=F": "UKOIL", "DX-Y.NYB": "DXY", "BTC-USD": "BTC/USD",
            "^GSPC": "S&P 500", "^IXIC": "Nasdaq", "NVDA": "NVDA"}
_CAT_SYM = {"Markets": "^GSPC", "Forex": "EURUSD=X", "Central Banks": "DX-Y.NYB", "Commodities": "GC=F",
            "Turkey": "USDTRY=X"}
# v5.18 — wie marktbewegend eine Schlagzeile ist (Wortliste, Groß-/Kleinschreibung egal) → Auswahl der Top-Meldungen
_TOP_WORDS = (("fed", 3), ("fomc", 3), ("powell", 3), ("rate cut", 3), ("rate hike", 3), ("interest rate", 2),
              ("inflation", 2), ("cpi", 2), ("jobs report", 2), ("payrolls", 2), ("gdp", 2), ("recession", 2),
              ("nvidia", 3), ("ai ", 1), ("earnings", 2), ("record", 2), ("tariff", 2), ("opec", 2), ("ecb", 2),
              ("bank of japan", 2), ("central bank", 2), ("oil", 1), ("gold", 1), ("dollar", 1), ("lira", 1),
              ("surge", 1), ("soar", 1), ("plunge", 2), ("tumble", 1), ("rally", 1), ("sell-off", 2),
              ("selloff", 2), ("crash", 2), ("s&p 500", 1), ("nasdaq", 1), ("dow", 1), ("wall street", 1))


def _top_score(p):
    """Marktbewegende Wörter + Aktualität (bis 24 h) + Bild vorhanden (große Karte)."""
    t = " " + str(p.get("title") or "").lower() + " "
    sc = sum(w for k, w in _TOP_WORDS if k in t)
    age = float(p.get("age_min") or 9999)
    return sc + max(0.0, 3.0 - age / 480.0) + (1.0 if p.get("thumb") else 0.0)


def _top_pick(uniq, n=4):
    """Bis zu n Top-Meldungen: höchste Punktzahl, möglichst aus verschiedenen Kategorien, nur letzte 36 h."""
    pool = [p for p in uniq if float(p.get("age_min") or 9999) <= 36 * 60] or list(uniq)
    ranked = sorted(pool, key=_top_score, reverse=True)
    out, cats = [], set()
    for p in ranked:
        if len(out) >= n:
            break
        if p["category"] in cats and len(cats) < len({q["category"] for q in ranked}):
            continue
        out.append(p)
        cats.add(p["category"])
    for p in ranked:                                   # zu wenige Kategorien → mit den nächstbesten auffüllen
        if len(out) >= n:
            break
        if p not in out:
            out.append(p)
    return out

@_ttl_cache(900, fail_ttl=120)
def get_forex_news(category="All"):
    cats = [c for c in NEWS_CATEGORIES if c != "All"] if category == "All" else [category]
    items = []
    for cat in cats:
        for q in _NEWS_Q.get(cat, []):
            for p in _search_news(q, 8):
                p = dict(p)
                p["category"] = cat
                items.append(p)
    seen, uniq = set(), []
    for p in sorted(items, key=lambda x: x["age_min"]):
        k = p["title"].strip().lower()
        if k not in seen:
            seen.add(k)
            uniq.append(p)
    if not uniq:
        return {"featured": None, "items": [], "src": "none"}
    for p in uniq:
        sym = next((r for r in p.get("related", []) if r in _YF2PAIR), None)
        if not sym and p["category"] == "Markets" and p.get("related"):
            sym = p["related"][0]                      # v5.18: Aktie aus der Meldung (z. B. NVDA) als Mini-Chart
        sym = sym or _CAT_SYM.get(p["category"])
        p["pair"], p["spark_sym"] = _YF2PAIR.get(sym, sym or p["category"]), sym
    syms = tuple(sorted({p["spark_sym"] for p in uniq if p.get("spark_sym")}))
    hist = _batch_long(syms, "1mo") if syms else {}
    for p in uniq:
        h = hist.get(p.get("spark_sym"))
        p["spark"] = [float(x) for x in h["Close"].tolist()][-24:] if h is not None and len(h) > 3 else [1.0, 1.0]
    def _card(f):
        tags = [f["pair"]] + [_YF2PAIR.get(r, r) for r in f.get("related", [])[:3]
                              if _YF2PAIR.get(r, r) != f["pair"]]
        return {"title": f["title"], "summary": f.get("summary") or "", "category": f["category"],
                "sentiment": f["sentiment"], "source": f["source"], "when": f["when_short"],
                "tags": tags[:3], "link": f.get("link"), "thumb": f.get("thumb")}
    # v5.18: 3–4 große Top-Meldungen links (echte Schlagzeilen, nach Marktrelevanz), der Rest rechts als Liste
    tops = _top_pick(uniq, 4)
    tops.sort(key=lambda p: 0 if p.get("thumb") else 1)   # oben die größte Karte mit Bild
    top_ids = {id(p) for p in tops}
    rest = [{"title": p["title"], "pair": p["pair"], "sentiment": p["sentiment"], "category": p["category"],
             "when": p["when_short"], "source": p["source"], "spark": p["spark"], "link": p.get("link"),
             "thumb": p.get("thumb")}
            for p in uniq if id(p) not in top_ids][:30]
    top = [_card(p) for p in tops]
    return {"featured": top[0], "top": top, "items": rest, "src": "real"}


# ======================================================================
# Ekonomik takvim (ForexFactory haftalık JSON → TradingEconomics → mock)
# ======================================================================
CAL_DAYS = ["Yesterday", "Today", "Tomorrow", "This Week"]
CAL_IMPACTS = ["All", "High", "Medium +"]
_TR_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
_TR_MON = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
           "October", "November", "December"]
_IMPACT_N = {"high": 3, "medium": 2, "low": 1}
_COUNTRY_CUR = {"united states": "USD", "euro area": "EUR", "germany": "EUR", "france": "EUR",
                "italy": "EUR", "united kingdom": "GBP", "japan": "JPY", "canada": "CAD",
                "australia": "AUD", "switzerland": "CHF", "china": "CNY", "new zealand": "NZD",
                "turkey": "TRY"}
_CAL_MOCK = [
    ("08:00", "EUR", 2, "Germany GfK Consumer Confidence", "-22.4", "-21.8", "-22.3"),
    ("10:00", "EUR", 3, "Eurozone Manufacturing PMI", "49.9", "49.6", "49.8"),
    ("10:30", "GBP", 3, "UK Services PMI", "50.4", "51.0", "50.8"),
    ("14:00", "TRY", 3, "CBRT Rate Decision", "—", "38.50%", "40.50%"),
    ("14:30", "USD", 3, "Initial Jobless Claims", "—", "232K", "228K"),
    ("16:00", "USD", 1, "Existing Home Sales", "—", "4.06M", "4.00M"),
]


def tr_date_label(ts):
    return f"{_TR_DAYS[ts.weekday()]} · {_TR_MON[ts.month - 1]} {ts.day}"


@_ttl_cache(1800, fail_ttl=300)
def _calendar_all():
    rows = []
    if _HAS_REQ:
        try:
            r = requests.get("https://nfs.faireconomy.media/ff_calendar_thisweek.json",
                             headers=_HEADERS, timeout=12)
            for ev in r.json():
                imp = _IMPACT_N.get(str(ev.get("impact", "")).lower())
                if not imp:
                    continue
                dt = pd.Timestamp(ev.get("date"))
                dt = (dt.tz_localize("UTC") if dt.tzinfo is None else dt).tz_convert(TZ)
                rows.append({"dt": dt, "time": dt.strftime("%H:%M"), "cur": str(ev.get("country", "")).upper(),
                             "impact": imp, "event": ev.get("title", ""),
                             "actual": str(ev.get("actual") or "—"), "forecast": str(ev.get("forecast") or "—"),
                             "previous": str(ev.get("previous") or "—"), "src": "real"})
        except Exception:
            rows = []
    if not rows and _HAS_REQ:
        try:
            today = pd.Timestamp.now(tz=TZ).normalize()
            r = requests.get("https://api.tradingeconomics.com/calendar",
                             params={"c": "guest:guest", "format": "json",
                                     "d1": (today - pd.Timedelta(days=1)).strftime("%Y-%m-%d"),
                                     "d2": (today + pd.Timedelta(days=6)).strftime("%Y-%m-%d")},
                             headers=_HEADERS, timeout=12)
            for ev in r.json():
                cur = _COUNTRY_CUR.get(str(ev.get("Country", "")).lower())
                imp = ev.get("Importance")
                if cur is None or not imp:
                    continue
                dt = pd.Timestamp(ev.get("Date"))
                dt = (dt.tz_localize("UTC") if dt.tzinfo is None else dt).tz_convert(TZ)
                rows.append({"dt": dt, "time": dt.strftime("%H:%M"), "cur": cur, "impact": int(imp),
                             "event": ev.get("Event", ""), "actual": str(ev.get("Actual") or "—"),
                             "forecast": str(ev.get("Forecast") or "—"),
                             "previous": str(ev.get("Previous") or "—"), "src": "real"})
        except Exception:
            rows = []
    if not rows:
        today = pd.Timestamp.now(tz=TZ).normalize()
        for t, cur, imp, ev, a, f, p in _CAL_MOCK:
            hh, mm = map(int, t.split(":"))
            rows.append({"dt": today + pd.Timedelta(hours=hh, minutes=mm), "time": t, "cur": cur,
                         "impact": imp, "event": ev + " (sample)", "actual": a, "forecast": f,
                         "previous": p, "src": "mock"})
    rows.sort(key=lambda x: x["dt"])
    return rows


# --- v3.8: para birimi filtresi + açıklanan değer (Actual) ---------------------------------------
CAL_CCYS = [("USD", "🇺🇸", "US Dollar"), ("EUR", "🇪🇺", "Euro"), ("GBP", "🇬🇧", "British Pound"),
            ("JPY", "🇯🇵", "Japanese Yen"), ("CHF", "🇨🇭", "Swiss Franc"), ("CAD", "🇨🇦", "Canadian Dollar"),
            ("AUD", "🇦🇺", "Australian Dollar"), ("NZD", "🇳🇿", "New Zealand Dollar"), ("CNY", "🇨🇳", "Chinese Yuan"),
            ("TRY", "🇹🇷", "Turkish Lira")]
CAL_MAJORS = ["USD", "EUR", "GBP", "JPY"]
CCY_FLAG = {c: f for c, f, _ in CAL_CCYS}
_TV_CCY = {"US": "USD", "EU": "EUR", "DE": "EUR", "FR": "EUR", "IT": "EUR", "ES": "EUR", "GB": "GBP", "UK": "GBP",
           "JP": "JPY", "CH": "CHF", "CA": "CAD", "AU": "AUD", "NZ": "NZD", "CN": "CNY", "TR": "TRY"}
_TV_URL = "https://economic-calendar.tradingview.com/events"
# FF ile TradingView başlıkları farklı yazılıyor — eşleştirme için ortak sözcüklere çevrilir
_CAL_SYN = [(r"non[\s-]*farm (employment change|payrolls)", "nfp"), (r"\bcpi\b|consumer price index|inflation rate",
            "cpi"), (r"\bppi\b|producer price index", "ppi"), (r"\bgdp\b|gross domestic product", "gdp"),
            (r"\bpmi\b|purchasing managers", "pmi"), (r"\bm/m\b|\bmom\b|month over month", "mom"),
            (r"\by/y\b|\byoy\b|year over year", "yoy"), (r"\bq/q\b|\bqoq\b|quarter over quarter", "qoq"),
            (r"(initial |continuing )?(jobless|unemployment) claims|initial claims", "claims"),
            (r"interest rate decision|rate decision|"
            r"official bank rate|cash rate|federal funds rate|refinancing rate|policy rate", "ratedec"),
            (r"unemployment rate|jobless rate", "unemp"), (r"retail sales", "retail"),
            (r"average hourly earnings", "ahe"), (r"crude oil (inventories|stocks)", "crude")]
_CAL_STOP = {"the", "of", "and", "s", "a", "final", "prelim", "preliminary", "flash", "sa", "nsa", "change", "index",
             "rate", "us", "uk", "eu", "german", "germany", "french", "france", "italian", "euro", "area", "zone",
             "eurozone", "japan", "japanese", "canada", "canadian", "australia", "australian", "chinese", "china",
             "swiss", "new", "zealand", "initial"}
_CAL_INVERSE = re.compile(r"unemploy|jobless|claims|claimant|inventor", re.I)


def _cal_tokens(title):
    t = str(title or "").lower()
    for pat, rep_ in _CAL_SYN:
        t = re.sub(pat, " " + rep_ + " ", t)
    return {w for w in re.findall(r"[a-z0-9]+", t) if w not in _CAL_STOP}


def cal_num(v):
    """'0.3%', '-45.3B', '232K', '<0.10%' → sayı (K/M/B/T çarpanlarıyla). Okunamazsa None."""
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v) if v == v else None
    t = str(v).strip().replace(",", "").replace("−", "-").lstrip("<>~≈ ")
    m = re.match(r"^([+-]?\d*\.?\d+)\s*([KMBT]?)\s*%?$", t, re.I)
    if not m:
        return None
    return float(m.group(1)) * {"": 1, "K": 1e3, "M": 1e6, "B": 1e9, "T": 1e12}[m.group(2).upper()]


def cal_eval(event, actual, forecast):
    """Açıklanan değer beklentiden iyi mi (+1), kötü mü (-1), aynı mı (0)? İşsizlik / başvuru gibi
    göstergelerde düşük değer iyidir. Karşılaştırılamazsa None."""
    a, f = cal_num(actual), cal_num(forecast)
    if a is None or f is None:
        return None
    if abs(a - f) <= 1e-12 * max(1.0, abs(f)):
        return 0
    better = a > f
    if _CAL_INVERSE.search(str(event or "")):
        better = not better
    return 1 if better else -1


def _tv_fmt(v, unit, scale):
    if v is None or v == "" or (isinstance(v, float) and v != v):
        return None
    try:
        x = float(v)
        txt = (f"{x:.2f}".rstrip("0").rstrip(".") if abs(x) < 1000 else f"{x:,.0f}")
    except (TypeError, ValueError):
        txt = str(v)
    sc = str(scale or "").strip().upper()
    sc = sc if sc in ("K", "M", "B", "T") else ""
    un = "%" if str(unit or "").strip() == "%" else ""
    return f"{txt}{sc}{un}"


@_ttl_cache(120, fail_ttl=90)
def _tv_calendar():
    """TradingView ekonomik takvimi (açıklanan değerler dahil) — bu hafta ± 1 gün. Resmi olmayan uç."""
    if not _HAS_REQ:
        return []
    now = pd.Timestamp.now(tz="UTC")
    d1 = (now.normalize() - pd.Timedelta(days=now.weekday() + 1)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    d2 = (now.normalize() + pd.Timedelta(days=8 - now.weekday())).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    try:
        r = requests.get(_TV_URL, params={"from": d1, "to": d2, "countries": ",".join(_TV_CCY)},
                         headers={**_HEADERS, "Origin": "https://www.tradingview.com",
                                  "Referer": "https://www.tradingview.com/"}, timeout=12)
        js = r.json()
    except Exception:
        return []
    items = js.get("result") if isinstance(js, dict) else js
    out = []
    for ev in items or []:
        try:
            cur = str(ev.get("currency") or _TV_CCY.get(str(ev.get("country", "")).upper(), "")).upper()
            if not cur:
                continue
            dt = pd.Timestamp(ev.get("date"))
            dt = (dt.tz_localize("UTC") if dt.tzinfo is None else dt).tz_convert(TZ)
            unit, scale = ev.get("unit"), ev.get("scale")
            out.append({"dt": dt, "cur": cur, "event": str(ev.get("title") or ev.get("indicator") or ""),
                        "actual": _tv_fmt(ev.get("actual"), unit, scale),
                        "forecast": _tv_fmt(ev.get("forecast"), unit, scale),
                        "previous": _tv_fmt(ev.get("previous"), unit, scale),
                        "impact": {1: 3, 0: 2, -1: 1}.get(int(ev.get("importance") or 0), 2) if
                        str(ev.get("importance", "")).lstrip("-").isdigit() else 2})
        except Exception:
            continue
    return out


def _attach_actuals(rows):
    """ForexFactory satırlarına açıklanan değeri ekler: aynı para birimi, ±75 dk, başlık benzerliği
    (ve varsa aynı beklenti). Eşleşme yoksa satır olduğu gibi kalır."""
    tv = _tv_calendar()
    if not tv:
        return rows, False
    used = set()
    for r in rows:
        if r.get("src") != "real":
            continue
        if cal_num(r.get("actual")) is not None:
            continue
        rt = _cal_tokens(r["event"])
        best, bs = None, 0.0
        for j, t in enumerate(tv):
            if j in used or t["cur"] != r["cur"] or abs((t["dt"] - r["dt"]).total_seconds()) > 75 * 60:
                continue
            tt = _cal_tokens(t["event"])
            sc = len(rt & tt) / max(1, len(rt | tt))
            # dönem eki (mom / yoy / qoq) farklıysa eşleşme değil
            per_r, per_t = rt & {"mom", "yoy", "qoq"}, tt & {"mom", "yoy", "qoq"}
            if per_r and per_t and per_r != per_t:
                continue
            fr, ft = cal_num(r.get("forecast")), cal_num(t.get("forecast"))
            if fr is not None and ft is not None and abs(fr - ft) <= max(abs(fr) * 0.02, 1e-9):
                sc += 0.35
            if sc > bs:
                best, bs = j, sc
        if best is not None and bs >= 0.34:
            used.add(best)
            t = tv[best]
            if t.get("actual") is not None:
                r["actual"] = t["actual"]
                r["actual_src"] = "TradingView"
            if r.get("forecast") in ("—", "", None) and t.get("forecast"):
                r["forecast"] = t["forecast"]
    return rows, True


def get_calendar_rows(day="Today", impact="All", ccys=None):
    base = _calendar_all()
    tv_ok = False
    if base and base[0].get("src") == "real":
        rows = [dict(r) for r in base]
        rows, tv_ok = _attach_actuals(rows)
    elif not base or base[0].get("src") == "mock":
        tv = _tv_calendar()
        if tv:                                   # ForexFactory yoksa takvimin kendisi TradingView'den
            rows = [{**t, "time": t["dt"].strftime("%H:%M"), "actual": t["actual"] or "—",
                     "forecast": t["forecast"] or "—", "previous": t["previous"] or "—", "src": "real",
                     "actual_src": "TradingView"} for t in sorted(tv, key=lambda x: x["dt"])]
            tv_ok = True
        else:
            rows = [dict(r) for r in base]
    else:
        rows = [dict(r) for r in base]
    now = pd.Timestamp.now(tz=TZ)
    today = now.normalize()
    target = {"Yesterday": today - pd.Timedelta(days=1), "Today": today, "Tomorrow": today + pd.Timedelta(days=1)}.get(day)
    if target is not None:
        rows = [r for r in rows if r["dt"].normalize() == target]
    if impact == "High":
        rows = [r for r in rows if r["impact"] >= 3]
    elif impact == "Medium +":
        rows = [r for r in rows if r["impact"] >= 2]
    if ccys is not None:
        cs = set(ccys)
        rows = [r for r in rows if r["cur"] in cs or (r["cur"] in ("ALL", "") and cs)]
    nxt = next((r for r in rows if r["dt"] >= now), None)
    out = []
    for r in rows:
        rr = dict(r)
        rr["next"] = r is nxt
        rr["day_label"] = tr_date_label(r["dt"])
        has_a = cal_num(rr.get("actual")) is not None or (rr.get("actual") not in (None, "", "—"))
        if has_a:
            rr["state"] = "released"
            rr["eval"] = cal_eval(rr["event"], rr.get("actual"), rr.get("forecast"))
        elif rr["dt"] <= now:
            rr["state"] = "pending" if (now - rr["dt"]) < pd.Timedelta(hours=3) else "n/a"
        else:
            rr["state"] = "upcoming"
        rr["tv_ok"] = tv_ok
        out.append(rr)
    return out


# ======================================================================
# Makro şerit, pariteler
# ======================================================================
def _series_or_synth(hist, sym, n=40):
    h = hist.get(sym)
    if h is not None and len(h) > 3:
        return [float(x) for x in h["Close"].tolist()][-n:]
    return [float(x) for x in _synth(sym)["Close"].tolist()][-n:]


@_ttl_cache(300, fail_ttl=60)
def get_macro_strip():
    syms = tuple(sorted(sym for _, _, sym, _, _ in _MACRO))
    q = get_quotes(syms)
    hist = _batch_long(syms, "1mo")
    out = []
    for name, code, sym, base, dec in _MACRO:
        qq = q.get(sym) or {"last": base, "change_pct": 0.0, "src": "none"}
        out.append({"name": name, "code": code, "symbol": sym, "value": qq["last"],
                    "change_pct": qq["change_pct"], "series": _series_or_synth(hist, sym), "dec": dec,
                    "src": qq["src"], "pair": fx_pair_for_symbol(sym) or code})
    return out


# Makro şeritte görünen ama parite listesinde olmayan semboller — grafikte açılabilsin diye
_FX_EXTRA = [
    ("DXY", "DX-Y.NYB", "US Dollar Index", "Macro", 98.42, 2),
    ("US10Y", "^TNX", "US 10-Year Treasury Yield", "Macro", 4.38, 3),
    ("UKOIL", "BZ=F", "Brent Oil (futures)", "Macro", 64.85, 2),
    ("BTC/USD", "BTC-USD", "Bitcoin / US Dollar", "Macro", 108420.0, 0),
]


def fx_all():
    return _FX_LIST + _FX_EXTRA


def fx_pairs():
    return [p for p, *_ in fx_all()]


def fx_pair_for_symbol(sym):
    """yfinance sembolünden parite kodu (önce ana listeye bakar)."""
    return next((p for p, s, *_ in fx_all() if s == sym), None)


def fx_symbol(pair):
    return next((sym for p, sym, *_ in fx_all() if p == pair), "EURUSD=X")


def fx_meta(pair):
    for p, sym, n, c, b, d in fx_all():
        if p == pair:
            return {"pair": p, "symbol": sym, "name": n, "category": c, "base": b, "dec": d}
    return {"pair": pair, "symbol": "EURUSD=X", "name": "", "category": "Majors", "base": 1.0, "dec": 5}


def get_fx_list(category="All"):
    q = get_quotes(tuple(sorted(sym for _, sym, *_ in fx_all())))
    out = []
    for p, sym, name, cat, base, dec in fx_all():
        if category != "All" and cat != category:
            continue
        qq = q.get(sym) or {"last": base, "change_pct": 0.0, "src": "none"}
        out.append({"pair": p, "symbol": sym, "name": name, "category": cat, "last": qq["last"],
                    "change_pct": qq["change_pct"], "dec": dec, "src": qq["src"]})
    return out


def get_fx_history(pair, days=120):
    df = add_emas(get_history(fx_symbol(pair)))
    out = df.tail(days).copy()
    out.attrs = dict(df.attrs)
    return out


# ======================================================================
# Sektörler: günlük performans, aylık performans, şirket ısı haritası
# ======================================================================
def sector_by_etf(etf):
    return next((s for s in SECTORS if s[1] == etf), None)


def get_sector_performance():
    q = get_quotes([e for _, e, _ in SECTORS])
    return [{"name": n, "etf": e, "change_pct": q[e]["change_pct"] if e in q else 0.0,
             "src": q.get(e, {}).get("src", "none")} for n, e, _ in SECTORS]


@_ttl_cache(1800, fail_ttl=120)
def get_sector_month_perf():
    etfs = tuple(sorted(e for _, e, _ in SECTORS))
    data = _batch_long(etfs, "1mo")
    out = []
    for name, etf, _ in SECTORS:
        df = data.get(etf)
        if df is not None and len(df) > 5:
            ch, src = (df["Close"].iloc[-1] / df["Close"].iloc[0] - 1) * 100, "real"
        else:
            s = _synth(etf).tail(22)
            ch, src = (s["Close"].iloc[-1] / s["Close"].iloc[0] - 1) * 100, "mock"
        out.append({"name": name, "etf": etf, "change_pct": float(ch), "src": src})
    return out


def get_sector_constituents(etf):
    sec = sector_by_etf(etf)
    if not sec:
        return []
    q = get_quotes([t for t, _, _ in sec[2]])
    out = []
    for t, n, w in sec[2]:
        qq = q.get(t)
        if qq:
            out.append({"ticker": t, "name": n, "weight": w, "last": qq["last"],
                        "change_pct": qq["change_pct"], "src": qq["src"]})
    return out


# ======================================================================
# Swing tarayıcı evreni + bilanço takvimi
# ======================================================================
@_ttl_cache(1800, fail_ttl=120)
def get_universe_history():
    ticks = tuple(sorted(set(SCAN_UNIVERSE + ["SPY"])))
    data = _download(ticks, "1y", "1d") if _HAS_YF else {}
    hist = {}
    for t in ticks:
        df = data.get(t)
        if df is not None and len(df) > 60:
            df = df.copy()
            df.attrs["src"] = "real"
        else:
            df = _synth(t).tail(260).copy()
            df.attrs["src"] = "mock"
        hist[t] = df
    n_real = sum(1 for d in hist.values() if d.attrs.get("src") == "real")
    return {"hist": hist, "fetched": pd.Timestamp.now(tz=TZ), "n": len(hist) - 1, "n_real": n_real,
            "src": "real" if n_real >= len(hist) * 0.5 else "mock"}


@_ttl_cache(21600, fail_ttl=900)
def get_earnings_map(days=21):
    """{ticker: 'YYYY-MM-DD'} — önümüzdeki günlerde bilanço açıklayacaklar (Nasdaq takvimi; yoksa Finnhub)."""
    today = us_today()
    bdays = [today + pd.Timedelta(days=i) for i in range(days + 1)]
    bdays = [d for d in bdays if d.weekday() < 5]
    emap = {}
    res = _pmap(_nasdaq_earn_day, [str(d.date()) for d in bdays], workers=6)
    for d, rows in zip(bdays, res):                       # gün sırası korunur
        for x in rows or []:
            emap.setdefault(x["sym"], str(d.date()))
    if not emap:
        fh = _finnhub_earn(bdays[0], bdays[-1]) or {}
        for d in sorted(fh):
            for x in fh[d]:
                emap.setdefault(x["sym"], d)
    if emap:
        return {"map": emap, "src": "real"}
    return {"map": {}, "src": "none"}


def earnings_days(emap):
    today = pd.Timestamp.now(tz=TZ).normalize().tz_localize(None)
    out = {}
    for t, d in (emap or {}).items():
        try:
            out[t] = float((pd.Timestamp(d) - today).days)
        except Exception:
            pass
    return out


# ======================================================================
# Top movers / losers (Yahoo tarayıcıları)
# ======================================================================
def _screen_quotes(name, n):
    res = yf.screen(name)
    quotes = res.get("quotes", []) if isinstance(res, dict) else []
    out = []
    for q in quotes[:n]:
        sym = q.get("symbol")
        if sym:
            out.append({"ticker": sym, "name": q.get("shortName") or q.get("displayName") or sym,
                        "sector": q.get("sector", "") or "", "last": float(q.get("regularMarketPrice") or 0),
                        "change_pct": float(q.get("regularMarketChangePercent") or 0), "src": "real"})
    return out


def _fallback_movers(reverse, n):
    q = list(get_quotes(SCAN_UNIVERSE).values())
    q.sort(key=lambda x: x["change_pct"], reverse=reverse)
    return q[:n]


@_ttl_cache(300, fail_ttl=90)
def get_top_movers(n=5):
    if _HAS_YF:
        try:
            m = _screen_quotes("day_gainers", n)
            if m:
                return m
        except Exception:
            pass
    return _fallback_movers(True, n)


@_ttl_cache(300, fail_ttl=90)
def get_top_losers(n=5):
    if _HAS_YF:
        try:
            m = _screen_quotes("day_losers", n)
            if m:
                return m
        except Exception:
            pass
    return _fallback_movers(False, n)


# ======================================================================
# v5.3 — Geniş momentum taraması (Top Movers)
#   Evren: Yahoo'nun hazır tarayıcıları (günün kazananları / kaybedenleri, en aktifler, small-cap kazananlar,
#   agresif small cap'ler, büyüme teknolojisi, en çok açığa satılanlar) + piyasa değeri ve fiyat alt sınırı
#   OLMAYAN özel sorgular (ABD: NYSE / NASDAQ / AMEX · Avrupa: DE, GB, FR, NL, IT, ES, CH, İskandinavya, …) +
#   Yahoo'da trend olan semboller. Seans öncesi / sonrası: preMarketChangePercent / postMarketChangePercent.
#   Sıralama: seçilen seans yüzdesinin MUTLAK büyüklüğü, eşitlikte göreli hacim (RVOL).
# ======================================================================
MV_EU_REGIONS = ("de", "gb", "fr", "nl", "it", "es", "ch", "se", "dk", "no", "fi", "be", "at", "ie", "pt", "pl")
MV_PREDEF = ("day_gainers", "day_losers", "most_actives", "small_cap_gainers", "aggressive_small_caps",
             "growth_technology_stocks", "most_shorted_stocks")
_MV_EU_SFX = (".DE", ".F", ".L", ".PA", ".AS", ".MI", ".MC", ".SW", ".ST", ".CO", ".OL", ".HE", ".BR", ".VI",
              ".IR", ".LS", ".WA", ".IL")
_MV_US_EXCH = ("NMS", "NGM", "NCM", "NYQ", "ASE", "PCX", "BTS", "NAS", "NYS")


def _mv_queries():
    """Özel Yahoo sorguları (yfinance EquityQuery): piyasa değeri ve 5 $ fiyat alt sınırı YOK — small cap'ler dahil.
    Döner: [(ad, sorgu, sıralama alanı, artan mı)]."""
    EQ = getattr(yf, "EquityQuery", None) if _HAS_YF else None
    if EQ is None:
        return []
    try:
        us = EQ("eq", ["region", "us"])
        eu = EQ("or", [EQ("eq", ["region", r]) for r in MV_EU_REGIONS])
        liq_us = [EQ("gte", ["intradayprice", 0.5]), EQ("gt", ["dayvolume", 100000])]
        liq_eu = [EQ("gte", ["intradayprice", 0.2]), EQ("gt", ["dayvolume", 20000])]
        return [
            ("us_up", EQ("and", [us, EQ("gt", ["percentchange", 4])] + liq_us), "percentchange", False),
            ("us_down", EQ("and", [us, EQ("lt", ["percentchange", -4])] + liq_us), "percentchange", True),
            ("us_active", EQ("and", [us, EQ("gt", ["dayvolume", 3000000]), EQ("gte", ["intradayprice", 0.5])]),
             "dayvolume", False),
            ("eu_up", EQ("and", [eu, EQ("gt", ["percentchange", 3])] + liq_eu), "percentchange", False),
            ("eu_down", EQ("and", [eu, EQ("lt", ["percentchange", -3])] + liq_eu), "percentchange", True),
        ]
    except Exception:
        return []


def _mv_screen(job):
    """Tek tarayıcı isteği → Yahoo kotasyon listesi (hata = boş liste). Hazır sorguda `count`, özelde `size`."""
    name, q, sort, asc = job
    try:
        if isinstance(q, str):
            try:
                res = yf.screen(q, count=250)
            except TypeError:
                res = yf.screen(q)
        else:
            try:
                res = yf.screen(q, size=250, sortField=sort, sortAsc=bool(asc))
            except TypeError:
                res = yf.screen(q)
        quotes = res.get("quotes", []) if isinstance(res, dict) else []
        return [dict(x, _src=name) for x in quotes if isinstance(x, dict)]
    except Exception:
        return []


def _mv_trending(n=30):
    """Yahoo'da şu an trend olan semboller (seans öncesi koşucular burada erken görünür) — yalnızca semboller."""
    if not _HAS_REQ:
        return []
    out = []
    for reg in ("US",):
        try:
            r = requests.get(f"https://query1.finance.yahoo.com/v1/finance/trending/{reg}", params={"count": n},
                             headers=_HEADERS, timeout=6)
            res = ((((r.json() or {}).get("finance") or {}).get("result")) or [{}])[0]
            out += [str(x.get("symbol")) for x in res.get("quotes", []) if x.get("symbol")]
        except Exception:
            continue
    return [s for s in dict.fromkeys(out) if s and "^" not in s and "=" not in s and not s.endswith("-USD")]


def mv_region(sym, exch=""):
    """'US' | 'EU' | 'Other' — sembol sonekinden ve borsa kodundan."""
    s = str(sym or "").upper()
    if s.endswith(_MV_EU_SFX):
        return "EU"
    if "." not in s and (not exch or str(exch).upper() in _MV_US_EXCH):
        return "US"
    return "Other"


def _mv_row(q):
    """Yahoo kotasyonu → movers satırı (hisse dışı / varant / hak / birim / bozuk veri → None)."""
    sym = str(q.get("symbol") or "").upper().strip()
    if not sym or q.get("quoteType", "EQUITY") not in ("EQUITY", None):
        return None
    exch = str(q.get("exchange") or "")
    if exch in ("NMS", "NGM", "NCM", "NAS") and re.match(r"^[A-Z]{4}[WRUZ]$", sym):      # NASDAQ 5. harf kuralı
        return None
    if re.search(r"(-WT|\.WS|-WS|\.U|-U|\.R|-R|\.RT|-RT)$", sym):
        return None
    px = _num(q.get("regularMarketPrice"))
    if not px or px <= 0:
        return None
    day = _num(q.get("regularMarketChangePercent"))
    pre, post = _num(q.get("preMarketChangePercent")), _num(q.get("postMarketChangePercent"))
    vol = _num(q.get("regularMarketVolume"))
    avg = _num(q.get("averageDailyVolume3Month")) or _num(q.get("averageDailyVolume10Day"))

    def ok(v):
        return v is not None and -97.0 < v < 3000.0
    return {"ticker": sym, "name": str(q.get("shortName") or q.get("longName") or q.get("displayName") or sym)[:60],
            "exch": str(q.get("fullExchangeName") or exch), "region": mv_region(sym, exch),
            "cap": _num(q.get("marketCap")), "last": px, "day_pct": day if ok(day) else None,
            "pre_pct": pre if ok(pre) else None, "pre_px": _num(q.get("preMarketPrice")),
            "post_pct": post if ok(post) else None, "post_px": _num(q.get("postMarketPrice")),
            "vol": vol, "avg_vol": avg, "rvol": (vol / avg) if (vol and avg and avg > 0) else None,
            "state": str(q.get("marketState") or ""), "cur": str(q.get("currency") or ""), "src": "real"}


def _mv_fill_ext(rows, extra_syms, phase):
    """Yahoo kotasyonunda seans dışı alanı yoksa (ya da trend sembolleri için) 1 dakikalık seans dışı mumlardan
    tamamlar — en fazla 60 sembol, yalnızca ABD seans öncesi / sonrası sırasında."""
    if phase not in ("pre", "post"):
        return rows
    key = "pre_pct" if phase == "pre" else "post_pct"
    have = {r["ticker"]: r for r in rows}
    need = [t for t in extra_syms if t not in have]
    need += [r["ticker"] for r in sorted(rows, key=lambda r: -(r.get("vol") or 0))
             if r["region"] == "US" and r.get(key) is None]
    need = list(dict.fromkeys(need))[:60]
    if not need:
        return rows
    try:
        q5 = get_quotes(need)
        data = _batch_ext(tuple(sorted(need)))
    except Exception:
        return rows
    for t in need:
        q = q5.get(t)
        df = data.get(t) if isinstance(data, dict) else None
        if not q or q.get("src") != "real" or df is None or not len(df):
            continue
        try:
            c = df["Close"].dropna()
            ts, px = c.index[-1], float(c.iloc[-1])
        except Exception:
            continue
        ref = float(q.get("last") or 0)
        if not (ref > 0 and px > 0) or _ext_phase_of(ts) != phase or not (-0.97 < px / ref - 1 < 30):
            continue
        pct_ = (px / ref - 1) * 100
        ext_vol = None
        try:
            ph_ = [_ext_phase_of(x) == phase for x in df.index]
            ext_vol = float(df["Volume"][ph_].sum()) if "Volume" in df else None
        except Exception:
            pass
        r = have.get(t)
        if r is None:
            r = {"ticker": t, "name": company_name(t), "exch": "", "region": mv_region(t), "cap": None,
                 "last": ref, "day_pct": float(q.get("change_pct") or 0.0), "pre_pct": None, "pre_px": None,
                 "post_pct": None, "post_px": None, "vol": float(q.get("volume") or 0) or None, "avg_vol": None,
                 "rvol": None, "state": phase.upper(), "cur": "", "src": "real"}
            rows.append(r)
            have[t] = r
        r[key], r[key[:-4] + "_px"] = pct_, px
        r["ext_vol"] = ext_vol
    return rows


def _mv_mock_pool():
    """Çevrimdışı / veri yok: izleme evreninin (mock) günlük değişimi ve sentetik göreli hacmi."""
    rows = []
    for t, q in get_quotes(SCAN_UNIVERSE).items():
        try:
            s = _synth(t)
            v = float(s["Volume"].iloc[-1])
            avg = float(s["Volume"].tail(21).iloc[:-1].mean())
        except Exception:
            v, avg = float(q.get("volume") or 0), 0.0
        rows.append({"ticker": t, "name": q.get("name") or t, "exch": "", "region": mv_region(t), "cap": None,
                     "last": q["last"], "day_pct": q["change_pct"], "pre_pct": None, "pre_px": None, "post_pct": None,
                     "post_px": None, "vol": v, "avg_vol": avg or None, "rvol": (v / avg) if avg else None,
                     "state": "", "cur": "", "src": q.get("src", "mock")})
    return rows


@_ttl_cache(90, fail_ttl=45)
def get_mover_pool():
    """Tüm tarayıcıların birleşik aday havuzu (≤ 90 sn önbellek). Döner: {'rows', 'src', 'n', 'phase', 'at',
    'sources'}. Aynı sembol birden fazla kaynakta varsa en dolu satır (seans dışı alanlı) tutulur."""
    phase = market_phase()
    pool, sources = {}, {}
    if _HAS_YF and hasattr(yf, "screen"):
        jobs = [(n, n, None, None) for n in MV_PREDEF] + _mv_queries()
        for quotes in _pmap(_mv_screen, jobs, workers=6):
            for q in quotes:
                r = _mv_row(q)
                if not r:
                    continue
                sources[q.get("_src")] = sources.get(q.get("_src"), 0) + 1
                old = pool.get(r["ticker"])
                if old is None or sum(v is not None for v in r.values()) > sum(v is not None for v in old.values()):
                    pool[r["ticker"]] = r
        trend = _mv_trending() if pool else []
        rows = _mv_fill_ext(list(pool.values()), trend, phase)
        if len(rows) >= 10:
            return {"rows": rows, "src": "real", "n": len(rows), "phase": phase, "sources": sources,
                    "at": pd.Timestamp.now(tz=TZ).strftime("%H:%M")}
    rows = _mv_mock_pool()
    return {"rows": rows, "src": rows[0]["src"] if rows else "none", "n": len(rows), "phase": phase,
            "sources": {}, "at": pd.Timestamp.now(tz=TZ).strftime("%H:%M")}


MV_CAPS = {"all": (None, None), "small": (None, 2e9), "mid": (2e9, 10e9), "large": (10e9, None)}
MV_SESSIONS = {"day": "day_pct", "pre": "pre_pct", "post": "post_pct"}


def mv_default_session(phase=None, now=None):
    """Varsayılan görünüm. v5.11: ☀️ / 🌙 satırlarıyla aynı SABİT ALMAN SAATLERİ — 10:00 → ABD açılışı ☀️ pre-market ·
    00:00 → 10:00 ve ABD'de işlem olmayan günler 🌙 after-hours · aksi hâlde gün (phase yalnızca geriye uyumluluk)."""
    win = ext_window(now)
    return "pre" if win == "pre" else "post" if win == "post" else "day"


def mv_live(r, win="auto", now=None):
    """v5.27 — Top-Movers satırının TEK canlı kursu: (px, yüzde) önceki resmî kapanışa göre | (None, None).
    ABD dışı satırlar ve normal seans: günlük değişim · ☀️ seans öncesi (yoksa önceki akşamın son fiyatı) ·
    🌙 gün + kapanış sonrası birleşik. Seans dışında henüz işlem görmeyen ABD satırı mover sayılmaz."""
    w = live_window(now) if win == "auto" else win
    day, last = r.get("day_pct"), r.get("last")
    us = r.get("region") == "US" and r.get("src", "real") == "real"
    if us and w == "pre":
        for k in ("pre", "post"):
            v = r.get(k + "_pct")
            if v is not None:
                return (r.get(k + "_px") or (last * (1 + v / 100) if last else None)), float(v)
        return None, None
    if us and w == "post" and r.get("post_pct") is not None and day is not None:
        p = r["post_pct"]
        return (r.get("post_px") or (last * (1 + p / 100) if last else None)), ((1 + day / 100) * (1 + p / 100) - 1) * 100
    return (last, float(day)) if day is not None else (None, None)


def rank_movers(rows, side="up", session="day", region="all", cap="all", min_rvol=0.0, n=15):
    """Havuzu süzer ve sıralar: seçilen seans yüzdesinin MUTLAK büyüklüğüne göre (kazananlarda en büyük artış,
    kaybedenlerde en büyük düşüş), eşitlikte göreli hacme göre. min_rvol yalnızca normal seans hacmine uygulanır.
    v5.27: session='live' → mv_live (tek canlı kurs; satıra 'live_px' eklenir)."""
    key = MV_SESSIONS.get(session, "day_pct")
    win = live_window() if session == "live" else None
    lo_c, hi_c = MV_CAPS.get(cap, (None, None))
    out = []
    for r in rows or []:
        if session == "live":
            lpx, v = mv_live(r, win)
            r = dict(r, live_px=lpx)
        else:
            v = r.get(key)
        if v is None or (side == "up" and v <= 0) or (side != "up" and v >= 0):
            continue
        if region != "all" and r.get("region") != region:
            continue
        cp = r.get("cap")
        if (lo_c is not None or hi_c is not None) and cp is None:
            continue
        if lo_c is not None and cp < lo_c or hi_c is not None and cp >= hi_c:
            continue
        day_based = session == "day" or (session == "live" and (win is None or r.get("region") != "US"))
        if min_rvol and day_based and (r.get("rvol") or 0.0) < float(min_rvol):
            continue
        out.append(dict(r, value=float(v)))
    out.sort(key=lambda r: (-abs(r["value"]), -(r.get("rvol") or 0.0)))
    return out[:int(n)]


def get_movers(side="up", session="live", region="all", cap="all", min_rvol=0.0, n=15):
    """Top Movers paneli: {'rows', 'src', 'session', 'phase', 'n_pool', 'at', 'n_ext'}.
    v5.27: varsayılan 'live' — tek canlı kurs, seans seçimi yok ('auto' = eski sabit saatli görünüm)."""
    pool = get_mover_pool()
    ses = mv_default_session(pool["phase"]) if session == "auto" else session
    rows = rank_movers(pool["rows"], side, ses, region, cap, min_rvol, n)
    n_ext = sum(1 for r in pool["rows"] if r.get("pre_pct") is not None or r.get("post_pct") is not None)
    return {"rows": rows, "src": pool["src"], "session": ses, "phase": pool["phase"], "n_pool": pool["n"],
            "at": pool["at"], "n_ext": n_ext}


# ======================================================================
# v5.3 — Bilanço takvimine her zaman eklenen büyük şirketler
# ======================================================================
MAG7 = ("AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA")
MEGA10 = ("AVGO", "TSM", "BRK-B", "LLY", "JPM", "WMT", "V", "ORCL", "MA", "NFLX")
_EARN_ALIAS = {"GOOG": "GOOGL", "BRK.B": "BRK-B", "BRK/B": "BRK-B", "BRKB": "BRK-B"}


def earn_focus(sym):
    """Takvim satırının etiketi: 'mag7' | 'mega' | None (sembol yazımı farklarına dayanıklı)."""
    s = _EARN_ALIAS.get(str(sym or "").upper(), str(sym or "").upper())
    return "mag7" if s in MAG7 else "mega" if s in MEGA10 else None


# ======================================================================
# Yaklaşan IPO'lar
# ======================================================================
def _mock_ipos():
    today = pd.Timestamp.today().normalize()
    rows = [("NovaAI Systems", "NOVA", "NASDAQ", 4, "$18 – $20", 12.5),
            ("Helios Energy", "HELE", "NYSE", 9, "$22 – $25", 8.0),
            ("Quantio Compute", "QNTO", "NASDAQ", 12, "$30 – $34", 15.2),
            ("Verdant Biotech", "VRDB", "NASDAQ", 16, "$14 – $16", 6.4)]
    df = pd.DataFrame([{"Company": f"{n} (sample)", "Symbol": s, "Exchange": e,
                        "Expected Date": (today + pd.Timedelta(days=d)).strftime("%b %d, %Y"),
                        "Price Range": p, "Shares (M)": sh} for n, s, e, d, p, sh in rows])
    df.attrs["src"] = "mock"
    return df


@_ttl_cache(3600, fail_ttl=600)
def get_upcoming_ipos():
    key = os.environ.get("FINNHUB_API_KEY") or os.environ.get("FINNHUB_KEY")
    today = pd.Timestamp.today().normalize()
    if key and _HAS_REQ:
        try:
            r = requests.get("https://finnhub.io/api/v1/calendar/ipo",
                             params={"from": today.strftime("%Y-%m-%d"),
                                     "to": (today + pd.Timedelta(days=45)).strftime("%Y-%m-%d"), "token": key},
                             timeout=12)
            rows = [{"Company": x.get("name", ""), "Symbol": x.get("symbol", ""), "Exchange": x.get("exchange", ""),
                     "Expected Date": pd.Timestamp(x["date"]).strftime("%b %d, %Y") if x.get("date") else "",
                     "Price Range": f'${x["price"]}' if x.get("price") else "—",
                     "Shares (M)": round(float(x["numberOfShares"]) / 1e6, 2) if x.get("numberOfShares") else np.nan}
                    for x in r.json().get("ipoCalendar", []) if x.get("status") in (None, "expected", "filed", "priced")]
            if rows:
                df = pd.DataFrame(rows[:15])
                df.attrs["src"] = "real"
                return df
        except Exception:
            pass
    if _HAS_REQ:
        try:
            out = []
            for m in (today, today + pd.offsets.MonthBegin(1)):
                r = requests.get("https://api.nasdaq.com/api/ipo/calendar",
                                 params={"date": m.strftime("%Y-%m")}, headers=_HEADERS, timeout=10)
                rows = ((r.json().get("data") or {}).get("upcoming") or {}).get("upcomingTable", {}).get("rows") or []
                for row in rows:
                    try:
                        sh = round(float(str(row.get("sharesOffered", "")).replace(",", "")) / 1e6, 2)
                    except Exception:
                        sh = np.nan
                    out.append({"Company": row.get("companyName", ""), "Symbol": row.get("proposedTickerSymbol", ""),
                                "Exchange": row.get("proposedExchange", ""),
                                "Expected Date": row.get("expectedPriceDate", ""),
                                "Price Range": row.get("proposedSharePrice", ""), "Shares (M)": sh})
            if out:
                df = pd.DataFrame(out[:15])
                df.attrs["src"] = "real"
                return df
        except Exception:
            pass
    if _HAS_YF:      # v5.44: Yahoo IPO-Kalender (yfinance Calendars) — antwortet auf Streamlit Cloud, Nasdaq oft nicht
        try:
            cal = yf.Calendars(start=today, end=today + pd.Timedelta(days=45)).get_ipo_info_calendar(limit=60)
            out = []
            for sym, x in (cal if cal is not None else pd.DataFrame()).iterrows():
                d = pd.to_datetime(x.get("Date"), errors="coerce", utc=True)
                if pd.isna(d) or d.tz_convert(None).normalize() < today:
                    continue
                pf, pt_, pp = x.get("Price From"), x.get("Price To"), x.get("Price")
                if pd.notna(pf) and pd.notna(pt_) and float(pf) > 0 and float(pt_) != float(pf):
                    pr = f"${float(pf):.2f} – ${float(pt_):.2f}"
                elif pd.notna(pp) and float(pp) > 0:
                    pr = f"${float(pp):.2f}"
                elif pd.notna(pf) and float(pf) > 0:
                    pr = f"${float(pf):.2f}"
                else:
                    pr = "—"
                shv = x.get("Shares")
                out.append({"Company": str(x.get("Company") or ""), "Symbol": str(sym or ""),
                            "Exchange": str(x.get("Exchange") or ""), "_d": d,
                            "Expected Date": d.tz_convert(None).strftime("%b %d, %Y"), "Price Range": pr,
                            "Shares (M)": round(float(shv) / 1e6, 2) if pd.notna(shv) and float(shv) > 0 else np.nan})
            if out:
                df = pd.DataFrame(sorted(out, key=lambda r: r["_d"])[:15]).drop(columns="_d")
                df.attrs["src"] = "real"
                return df
        except Exception:
            pass
    # v5.44 (Besitzer): keine Beispiel-IPOs mehr — ohne echte Daten leer (die App zeigt dann „IPO & Catalyst Watch“)
    df = pd.DataFrame(columns=["Company", "Symbol", "Exchange", "Expected Date", "Price Range", "Shares (M)"])
    df.attrs["src"] = "none"
    return df


# ======================================================================
# Fear & Greed (CNN)
# ======================================================================
def _fg_label(v):
    v = float(v)
    return "Extreme Fear" if v < 25 else "Fear" if v < 45 else "Neutral" if v < 55 else \
        "Greed" if v < 75 else "Extreme Greed"


_FG_QUOTE = "Be fearful when others are greedy, and greedy when others are fearful."
# v5.17 — weitere Buffett-Zitate im Reiter Long Term (unter „History“ und unter Short Interest)
LT_QUOTE_RULE1 = "Rule No. 1: Never lose money. Rule No. 2: Never forget Rule No. 1."
# v5.31 — Valuation → Balance-Sheet Consistency, unter dem Piotroski F-Score (Buffett, Aktionärsbrief 2008)
VAL_QUOTE_PRICE = "Price is what you pay. Value is what you get."
# v5.35 — Valuation → Versus Peers, unter der Growth / Multiple Map (Buffett, Aktionärsbrief 1989)
VAL_QUOTE_WONDERFUL = ("It’s far better to buy a wonderful company at a fair price than a fair company at a "
                       "wonderful price.")
LT_QUOTE_LEVERAGE = ("My partner Charlie says there is only three ways a smart person can go broke: liquor, "
                     "ladies and leverage.")


@_ttl_cache(900, fail_ttl=180)
def get_fear_greed():
    if _HAS_REQ:
        try:
            r = requests.get("https://production.dataviz.cnn.io/index/fearandgreed/graphdata",
                             headers=_HEADERS, timeout=10)
            fg = r.json()["fear_and_greed"]
            value = round(float(fg["score"]))
            pairs = [("Previous close", fg.get("previous_close")), ("1 week ago", fg.get("previous_1_week")),
                     ("1 month ago", fg.get("previous_1_month")), ("1 year ago", fg.get("previous_1_year"))]
            hist = [{"when": w, "value": round(float(v)), "label": _fg_label(v)} for w, v in pairs if v is not None]
            if hist:
                return {"value": value, "label": _fg_label(value), "history": hist, "quote": _FG_QUOTE,
                        "quote_author": "Warren Buffett", "src": "real"}
        except Exception:
            pass
    hist = [{"when": w, "value": v, "label": _fg_label(v)}
            for w, v in [("Previous close", 23), ("1 week ago", 44), ("1 month ago", 30), ("1 year ago", 29)]]
    return {"value": 27, "label": _fg_label(27), "history": hist, "quote": _FG_QUOTE,
            "quote_author": "Warren Buffett", "src": "mock"}


# ======================================================================
# Ucuz şirketler (PEG / Forward PE) — Yahoo "undervalued_large_caps"
# ======================================================================
@_ttl_cache(21600, fail_ttl=600)
def get_value_stocks():
    if _HAS_YF:
        try:
            res = yf.screen("undervalued_large_caps")
            quotes = res.get("quotes", []) if isinstance(res, dict) else []
            cands = [q for q in quotes[:12] if q.get("symbol")]

            def info_of(q):
                try:
                    return q, (yf.Ticker(q["symbol"]).get_info() or {})
                except Exception:
                    return q, {}

            rows = []
            for q, info in _pmap(info_of, cands, workers=4):
                sym = q["symbol"]
                fpe = _num(_g(info, "forwardPE")) or _num(q.get("forwardPE"))
                if not fpe or fpe <= 0:
                    continue
                peg = _num(_g(info, "trailingPegRatio", "pegRatio"))
                margin, growth = _num(_g(info, "profitMargins")), _num(_g(info, "earningsGrowth"))
                if growth is None:      # v5.48: Screener-Quote hat Forward- und TTM-EPS → Wachstum ohne Extra-Anfrage
                    ef, et = _num(q.get("epsForward")), _num(q.get("epsTrailingTwelveMonths"))
                    if ef and et and et > 0:
                        growth = ef / et - 1
                if margin is None or growth is None or not peg:
                    try:                # v5.48: Lücken aus der Peer-Bewertung (Yahoo → SEC-Fallback, gecacht)
                        v = get_valuation(sym) or {}
                        if margin is None and _okv(v.get("net_margin")):
                            margin = v["net_margin"] / 100
                        if growth is None and _okv(v.get("growth")):
                            growth = v["growth"] / 100
                        if not peg and _okv(v.get("peg")) and v["peg"] > 0:
                            peg = v["peg"]
                    except Exception:
                        pass
                if not peg and growth and growth > 0:      # PEG = Forward-P/E ÷ EPS-Wachstum in %
                    peg = fpe / (growth * 100)
                rows.append({"Ticker": sym, "Company": q.get("shortName") or sym,
                             "PEG": round(peg, 2) if peg else np.nan, "Forward PE": round(fpe, 1),
                             "Profit Margin %": round(margin * 100, 1) if margin is not None else np.nan,
                             "EPS Growth %": round(growth * 100, 1) if growth is not None else np.nan})
            if len(rows) >= 4:
                df = pd.DataFrame(rows).sort_values("Forward PE").head(10).reset_index(drop=True)
                df.attrs["src"] = "real"
                return df
        except Exception:
            pass
    rows = [("GOOGL", "Alphabet", 1.1, 18.4, 27.0, 14.5), ("META", "Meta Platforms", 0.9, 20.1, 33.2, 16.0),
            ("PEP", "PepsiCo", 1.4, 16.8, 10.1, 7.2), ("CRM", "Salesforce", 1.0, 22.0, 15.6, 18.9),
            ("UBER", "Uber", 0.8, 21.5, 6.2, 30.1), ("ADBE", "Adobe", 1.1, 19.9, 28.5, 13.8)]
    df = pd.DataFrame(rows, columns=["Ticker", "Company", "PEG", "Forward PE", "Profit Margin %", "EPS Growth %"])
    df = df.sort_values("Forward PE").reset_index(drop=True)
    df.attrs["src"] = "mock"
    return df


# ======================================================================
# Sembol arama (yerel + Yahoo Search)
# ======================================================================
_TYPE_TR = {"EQUITY": "Stock", "ETF": "ETF", "INDEX": "Index", "CURRENCY": "FX",
            "CRYPTOCURRENCY": "Crypto", "FUTURE": "Futures", "MUTUALFUND": "Fund"}


def _local_type(t):
    if t.endswith("=X"):
        return "FX"
    if t.endswith("=F"):
        return "Futures"
    if t.endswith("-USD"):
        return "Crypto"
    if t.startswith("^"):
        return "Index"
    if company_sector(t) in ("Index ETF", "Sector ETF"):
        return "ETF"
    return "Stock"


@_ttl_cache(600, fail_ttl=60)
def search_symbols(q):
    q = (q or "").strip()
    if not q:
        return []
    ql = q.lower().replace("/", "")
    res = []
    for t, (name, sector) in NAMES.items():
        tl = t.lower().replace("=x", "").replace("-", "")
        if ql == tl or ql in t.lower() or ql in name.lower().replace("/", ""):
            score = 0 if ql == tl else 1 if t.lower().startswith(ql) else 2
            res.append((score, {"ticker": t, "name": name, "type": _local_type(t), "exchange": "",
                                "sector": sector, "desc": COMPANIES.get(t, {}).get("desc", "")}))
    res = [r for _, r in sorted(res, key=lambda x: (x[0], len(x[1]["ticker"])))][:6]
    if _HAS_YF and len(q) >= 1:
        try:
            for it in (yf.Search(q, max_results=8, news_count=0).quotes or []):
                sym = it.get("symbol")
                if not sym or any(r["ticker"] == sym for r in res):
                    continue
                res.append({"ticker": sym, "name": it.get("shortname") or it.get("longname") or sym,
                            "type": _TYPE_TR.get(str(it.get("quoteType", "")).upper(), it.get("typeDisp") or ""),
                            "exchange": it.get("exchDisp") or it.get("exchange") or "",
                            "sector": it.get("sectorDisp") or it.get("sector") or "",
                            "desc": COMPANIES.get(sym, {}).get("desc", "")})
        except Exception:
            pass
    return res[:10]


# ======================================================================
# Teşhis
# ======================================================================
@_ttl_cache(120, fail_ttl=60)
def get_data_health():
    ver = getattr(yf, "__version__", "") if yf else ""
    h = {"yfinance_installed": _HAS_YF, "yf_version": ver, "yf_ok": False, "yf_msg": "",
         "cnn_ok": False, "cal_ok": False, "src": "real"}
    if _HAS_YF:
        q = get_quotes(["AAPL", "SPY"])
        a = q.get("AAPL")
        if a and a["src"] == "real":
            h["yf_ok"] = True
            h["yf_msg"] = f"yfinance {ver} · AAPL last price {a['last']:.2f}"
        else:
            h["yf_msg"] = f"yfinance {ver} is installed but Yahoo returned no data (could be a temporary rate limit)"
    else:
        h["yf_msg"] = "yfinance could not be imported — the 'yfinance' line is missing from requirements.txt"
    h["cnn_ok"] = get_fear_greed().get("src") == "real"
    cal = _calendar_all()
    h["cal_ok"] = bool(cal) and cal[0].get("src") == "real"
    return h


# ======================================================================
# v3.2 — Piyasa anlık görüntüsü (Nasdaq tarayıcı servisi)
#   Tek istekte NASDAQ + NYSE'nin tamamı: fiyat, günlük değişim, hacim,
#   piyasa değeri, sektör. S&P 500'ün tamamı bunun içindedir.
# ======================================================================
_NQ_SCREENER = "https://api.nasdaq.com/api/screener/stocks"
_SYM_OK = re.compile(r"^[A-Z][A-Z.\-]{0,5}$")


def _num_money(v):
    """'$123.45' · '1,234,567' · '1.23%' → float (boşsa nan)."""
    if v is None:
        return float("nan")
    s = str(v).strip().replace("$", "").replace(",", "").replace("%", "")
    if s in ("", "--", "N/A", "n/a", "NA"):
        return float("nan")
    neg = s.startswith("(") and s.endswith(")")
    s = s.strip("()")
    try:
        f = float(s)
    except ValueError:
        return float("nan")
    return -f if neg else f


def _nasdaq_screener(exchange):
    if not _HAS_REQ:
        return []
    r = requests.get(_NQ_SCREENER, headers=_HEADERS, timeout=25,
                     params={"tableonly": "true", "limit": "10000", "offset": "0",
                             "download": "true", "exchange": exchange})
    if r.status_code != 200:
        return []
    data = (r.json() or {}).get("data") or {}
    rows = data.get("rows")
    if rows is None:
        rows = (data.get("table") or {}).get("rows") or []
    return rows or []


def _snapshot_fallback():
    """Tarayıcı servisi kapalıysa: bilinen evrenin canlı kotasyonları (piyasa değeri yok)."""
    ticks = sorted(set(SCAN_UNIVERSE) | {t for _, _, cs in SECTORS for t, _, _ in cs} | set(DEFAULT_WATCHLIST))
    q = get_quotes(ticks)
    rows = []
    for t in ticks:
        qq = q.get(t)
        if not qq:
            continue
        rows.append({"ticker": t, "name": company_name(t), "last": qq["last"],
                     "change_pct": qq["change_pct"], "volume": float(qq.get("volume") or 0.0),
                     "market_cap": float("nan"), "exchange": "—",
                     "sector": company_sector(t) or ""})
    df = pd.DataFrame(rows)
    df.attrs["src"] = "mock" if (not rows or any(q.get(t, {}).get("src") == "mock" for t in ticks[:5])) else "real"
    df.attrs["capless"] = True
    return df


@_ttl_cache(600, fail_ttl=120)
def get_market_snapshot():
    """NASDAQ + NYSE'deki tüm hisseler: ticker, ad, fiyat, günlük %, hacim, piyasa değeri."""
    rows, got = [], False
    for ex in ("NASDAQ", "NYSE"):
        try:
            raw = _nasdaq_screener(ex)
        except Exception:
            raw = []
        if not raw:
            continue
        got = True
        for r in raw:
            t = str(r.get("symbol") or "").strip().upper()
            if not _SYM_OK.match(t):
                continue
            rows.append({"ticker": t, "name": str(r.get("name") or t)[:60],
                         "last": _num_money(r.get("lastsale")),
                         "change_pct": _num_money(r.get("pctchange")),
                         "volume": _num_money(r.get("volume")),
                         "market_cap": _num_money(r.get("marketCap")),
                         "exchange": ex, "sector": str(r.get("sector") or ""),
                         "industry": str(r.get("industry") or "")})
    if not got or len(rows) < 100:
        return _snapshot_fallback()
    df = pd.DataFrame(rows).drop_duplicates(subset=["ticker"]).reset_index(drop=True)
    df = df[df["last"] == df["last"]]
    df.attrs["src"] = "real"
    df.attrs["capless"] = False
    return df


@_ttl_cache(300, fail_ttl=120)
def get_daily_batch(tickers, period="1y"):
    """Çok sembollü günlük OHLCV — tek toplu istek."""
    ticks = tuple(sorted(set(tickers)))
    if not ticks:
        return {}
    data = _download(ticks, period, "1d") if _HAS_YF else {}
    out = {}
    for t in ticks:
        df = data.get(t)
        if df is not None and len(df) > 60:
            df = df.copy()
            df.attrs["src"] = "real"
            out[t] = df
        elif t in KNOWN:
            df = _synth(t).tail(300).copy()
            df.attrs["src"] = "mock"
            out[t] = df
    return out


@_ttl_cache(180, fail_ttl=60)
def get_intraday_batch(tickers, period="5d", interval="15m"):
    """Çok sembollü gün içi mumlar — 15 dakikalık teyit için."""
    ticks = tuple(sorted(set(tickers)))
    if not ticks:
        return {}
    data = _download(ticks, period, interval) if _HAS_YF else {}
    out = {}
    for t in ticks:
        df = data.get(t)
        if df is not None and len(df) > 10:
            df = df.copy()
            df.attrs["src"] = "real"
            out[t] = df
        elif t in KNOWN:
            df = _synth_intraday(t, period, interval).copy()
            df.attrs["src"] = "mock"
            out[t] = df
    return out


# ======================================================================
# v3.3 — Haberler yalnızca gerçek kaynaklardan
#   yfinance → Yahoo Finance RSS → Google News RSS. Üçü de boşsa haber yok;
#   uydurma başlık üretilmez.
# ======================================================================
_YF_RSS = "https://feeds.finance.yahoo.com/rss/2.0/headline"
_GN_RSS = "https://news.google.com/rss/search"


def _rss_fetch(url, params=None):
    if not _HAS_REQ:
        return []
    r = requests.get(url, params=params, headers=_HEADERS, timeout=12)
    if r.status_code != 200 or not r.content:
        return []
    import xml.etree.ElementTree as ET
    root = ET.fromstring(r.content)
    out = []
    for it in root.iter("item"):
        def _t(tag):
            e = it.find(tag)
            return (e.text or "").strip() if e is not None and e.text else ""
        src = it.find("source")
        thumb = None
        for el in it:                      # media:content / media:thumbnail / enclosure (görsel varsa)
            ln = el.tag.rsplit("}", 1)[-1]
            u = el.get("url") or ""
            if ln in ("content", "thumbnail") and u.startswith("http") and \
                    (el.get("medium", "image") == "image" or re.search(r"\.(jpe?g|png|webp)", u, re.I)):
                thumb = thumb or u
            elif ln == "enclosure" and u.startswith("http") and (el.get("type") or "").startswith("image"):
                thumb = thumb or u
        if not thumb:
            m = re.search(r'<img[^>]+src="(https?://[^"]+)"', _t("description"))
            thumb = m.group(1) if m else None
        out.append({"title": _t("title"), "link": _t("link"), "pub": _t("pubDate"),
                    "desc": _t("description"), "thumb": thumb,
                    "source": (src.text.strip() if src is not None and src.text else "")})
    return out


def _rss_to_items(raw, ticker=None, default_src="Yahoo Finance", limit=12):
    out = []
    for r in raw[:limit]:
        title = re.sub(r"\s+", " ", r.get("title") or "").strip()
        if not title:
            continue
        ts = None
        if r.get("pub"):
            try:
                ts = pd.Timestamp(r["pub"]).timestamp()
            except (ValueError, TypeError):
                ts = None
        mins, when, short = _age(ts)
        # Google News başlıkları "Başlık - Kaynak" biçiminde gelir
        src = r.get("source") or ""
        if not src and " - " in title:
            title, src = title.rsplit(" - ", 1)
        summary = re.sub(r"<[^>]+>", " ", r.get("desc") or "")
        summary = re.sub(r"\s+", " ", summary).strip()[:280]
        out.append({"ticker": ticker or "", "title": title.strip(), "source": src.strip() or default_src,
                    "when": when, "when_short": short, "age_min": mins,
                    "hours_ago": max(1, mins // 60),
                    "sentiment": _sentiment(title + " " + summary), "link": r.get("link") or None,
                    "thumb": r.get("thumb"), "summary": summary, "related": [ticker] if ticker else [],
                    "src": "real"})
    return out


@_ttl_cache(900, fail_ttl=180)
def _yahoo_rss(t, n=10):
    try:
        return _rss_to_items(_rss_fetch(_YF_RSS, {"s": t, "region": "US", "lang": "en-US"}), t,
                             "Yahoo Finance", n)
    except Exception:
        return []


@_ttl_cache(900, fail_ttl=180)
def _google_rss(query, n=10, ticker=None):
    try:
        return _rss_to_items(_rss_fetch(_GN_RSS, {"q": query, "hl": "en-US", "gl": "US", "ceid": "US:en"}),
                             ticker, "Google News", n)
    except Exception:
        return []


def _dedupe_news(items, n):
    seen, out = set(), []
    for p in sorted(items, key=lambda x: x.get("age_min", 10 ** 9)):
        k = re.sub(r"[^a-z0-9]+", "", (p.get("title") or "").lower())[:70]
        if k and k not in seen:
            seen.add(k)
            out.append(p)
    return out[:n]


# ======================================================================
# v3.3 — Finansal tablolar, analist tahminleri ve rakip listesi
# ======================================================================
def _clean_stmt(df, keep=5):
    """yfinance tablosu → sütunlar eskiden yeniye, son `keep` dönem."""
    if df is None or not hasattr(df, "empty") or df.empty:
        return pd.DataFrame()
    out = df.copy()
    try:
        out = out.loc[:, sorted(out.columns)]
    except TypeError:
        pass
    if out.shape[1] > keep:
        out = out.iloc[:, -keep:]
    out = out.dropna(how="all")
    return out


@_ttl_cache(10800, fail_ttl=600)
def get_statements(t):
    """Yıllık gelir tablosu, bilanço ve nakit akışı tablosu (gerçek veri)."""
    out = {"income": pd.DataFrame(), "balance": pd.DataFrame(), "cashflow": pd.DataFrame(), "src": "none"}
    if not _HAS_YF:
        return out
    try:
        tk = yf.Ticker(t)
        inc = _clean_stmt(getattr(tk, "income_stmt", None))
        bal = _clean_stmt(getattr(tk, "balance_sheet", None))
        cfl = _clean_stmt(getattr(tk, "cashflow", None))
    except Exception:
        return out
    if inc is None or inc.empty:
        return out
    out.update({"income": inc, "balance": bal if bal is not None else pd.DataFrame(),
                "cashflow": cfl if cfl is not None else pd.DataFrame(), "src": "real"})
    return out


def _fiscal_year0(info):
    """Analistlerin '0y' satırının ait olduğu mali yıl (ör. Micron Ekim 2026'da → FY2027)."""
    for k in ("nextFiscalYearEnd", "lastFiscalYearEnd"):
        v = _num(_g(info, k))
        if v:
            try:
                y = int(pd.Timestamp(v, unit="s").year)
                return y if k == "nextFiscalYearEnd" else y + 1
            except Exception:
                pass
    return int(pd.Timestamp.now().year)


def _pct_val(v):
    v = _num(v)
    if v is None:
        return None
    return float(v) * (100 if abs(float(v)) < 5 else 1)


@_ttl_cache(10800, fail_ttl=600)
def get_analyst(t):
    """Analist tahminleri: mali yıl bazında EPS (ortalama / en düşük / en yüksek), büyüme, hedef fiyat.

    '0y' = içinde bulunulan mali yıl, '+1y' = bir sonraki mali yıl. Çeyreklik
    `earningsGrowth` (son çeyrek / geçen yılın aynı çeyreği) burada kullanılmaz — o bir
    beklenti değil, geçmiş bir çeyrek kıyası.
    """
    nan = float("nan")
    out = {"growth_next_y": nan, "growth_0y": nan, "growth_1y": nan, "growth_5y": nan,
           "eps_next_y": nan, "eps_last_fy": nan, "fy0": None, "fy0_left": 0.5, "fy0_end": None, "fy": [],
           "rev_fy": [], "rev_growth_0y": nan, "revisions": {}, "trend": {}, "updown": {},
           "fwd_eps": nan, "trailing_eps": nan,
           "target_mean": nan, "target_high": nan, "target_low": nan,
           "n": 0, "src": "none"}
    if not _HAS_YF:
        return out
    tk = yf.Ticker(t)
    try:
        info = _info_of(t)              # v5.70: gemeinsamer info-Cache
    except Exception:
        info = {}
    for k, keys in (("target_mean", ("targetMeanPrice",)), ("target_high", ("targetHighPrice",)),
                    ("target_low", ("targetLowPrice",)), ("fwd_eps", ("forwardEps",)),
                    ("trailing_eps", ("trailingEps", "epsTrailingTwelveMonths"))):
        v = _num(_g(info, *keys))
        if v is not None:
            out[k] = float(v)
    out["n"] = int(_num(_g(info, "numberOfAnalystOpinions")) or 0)
    fy0 = _fiscal_year0(info)
    out["fy0"] = fy0
    nfe = _num(_g(info, "nextFiscalYearEnd"))
    if nfe:
        try:
            left = (pd.Timestamp(nfe, unit="s") - pd.Timestamp.now()).days / 365.25
            out["fy0_left"] = float(min(1.0, max(0.0, left)))
            out["fy0_end"] = str(pd.Timestamp(nfe, unit="s").date())
        except Exception:
            pass
    try:
        ee = getattr(tk, "earnings_estimate", None)
        if ee is not None and hasattr(ee, "empty") and not ee.empty and "avg" in ee.columns:
            for i, idx in enumerate(("0y", "+1y")):
                if idx not in ee.index:
                    continue
                row = ee.loc[idx]
                avg = _num(row.get("avg"))
                if avg is None:
                    continue
                lo, hi = _num(row.get("low")), _num(row.get("high"))
                out["fy"].append({"fy": fy0 + i, "label": f"FY{fy0 + i}", "avg": float(avg),
                                  "low": float(lo) if lo is not None else float(avg),
                                  "high": float(hi) if hi is not None else float(avg),
                                  "n": int(_num(row.get("numberOfAnalysts")) or 0),
                                  "growth": _pct_val(row.get("growth"))})
                if idx == "0y":
                    ya = _num(row.get("yearAgoEps"))
                    if ya is not None:
                        out["eps_last_fy"] = float(ya)
    except Exception:
        pass
    try:
        re_ = getattr(tk, "revenue_estimate", None)
        if re_ is not None and hasattr(re_, "empty") and not re_.empty and "avg" in re_.columns:
            for i, idx in enumerate(("0y", "+1y")):
                if idx not in re_.index:
                    continue
                row = re_.loc[idx]
                avg = _num(row.get("avg"))
                if avg is None or avg <= 0:
                    continue
                lo, hi = _num(row.get("low")), _num(row.get("high"))
                ya = _num(row.get("yearAgoRevenue"))
                g = (avg / ya - 1) * 100 if ya else _pct_val(row.get("growth"))
                out["rev_fy"].append({"fy": fy0 + i, "avg": float(avg), "low": float(lo or avg),
                                      "high": float(hi or avg), "growth": g})
            if out["rev_fy"] and out["rev_fy"][0].get("growth") is not None:
                out["rev_growth_0y"] = float(out["rev_fy"][0]["growth"])
    except Exception:
        pass
    try:
        et = getattr(tk, "eps_trend", None)
        if et is not None and hasattr(et, "empty") and not et.empty and "current" in et.columns:
            for idx in ("0y", "+1y"):
                if idx in et.index:
                    cur_, old_ = _num(et.loc[idx, "current"]), _num(et.loc[idx].get("90daysAgo"))
                    if cur_ is not None and old_ and old_ > 0:
                        out["revisions"][idx] = (cur_ / old_ - 1) * 100
                    # v5.67: Stock Brief — Revisions-Note (Stand jetzt / vor 7 / 30 / 60 / 90 Tagen)
                    row_ = et.loc[idx]
                    out["trend"][idx] = {"cur": cur_, "7": _num(row_.get("7daysAgo")), "30": _num(row_.get("30daysAgo")),
                                         "60": _num(row_.get("60daysAgo")), "90": old_}
    except Exception:
        pass
    try:                                    # v5.67: Anzahl der Schätzungen nach oben / unten (30 Tage)
        er = getattr(tk, "eps_revisions", None)
        if er is not None and hasattr(er, "empty") and not er.empty:
            cols = {str(c).lower(): c for c in er.columns}
            cu, cd = cols.get("uplast30days"), cols.get("downlast30days")
            for idx in ("0y", "+1y"):
                if idx in er.index and (cu or cd):
                    out["updown"][idx] = {"up30": int(_num(er.loc[idx, cu]) or 0) if cu else 0,
                                          "down30": int(_num(er.loc[idx, cd]) or 0) if cd else 0}
    except Exception:
        pass
    try:
        ge = getattr(tk, "growth_estimates", None)
        if ge is not None and hasattr(ge, "empty") and not ge.empty:
            col = ge.columns[0]
            for idx, key in (("0y", "growth_0y"), ("+1y", "growth_1y"), ("+5y", "growth_5y")):
                if idx in ge.index:
                    v = _pct_val(ge.loc[idx, col])
                    if v is not None:
                        out[key] = v
    except Exception:
        pass
    # tahmin tablosundaki büyüme ve EPS'ler birbirini tamamlar
    fys = out["fy"]
    # büyümeyi EPS'lerden kendimiz hesaplarız (Yahoo'nun oran alanı %500 üstünde birim karıştırabiliyor)
    for i, e in enumerate(fys):
        prev = fys[i - 1]["avg"] if i else out["eps_last_fy"]
        if prev == prev and prev and prev > 0:
            e["growth"] = (e["avg"] / prev - 1) * 100
    if fys:
        if fys[0].get("growth") is not None:
            out["growth_0y"] = fys[0]["growth"]
        if len(fys) > 1 and fys[1].get("growth") is not None:
            out["growth_1y"] = fys[1]["growth"]
        if out["growth_0y"] != out["growth_0y"] and out["eps_last_fy"] == out["eps_last_fy"] \
                and out["eps_last_fy"] > 0:
            out["growth_0y"] = (fys[0]["avg"] / out["eps_last_fy"] - 1) * 100
        if len(fys) > 1:
            out["eps_next_y"] = fys[1]["avg"]
            if out["growth_1y"] != out["growth_1y"] and fys[0]["avg"] > 0:
                out["growth_1y"] = (fys[1]["avg"] / fys[0]["avg"] - 1) * 100
    for key in ("growth_0y", "growth_1y"):
        if out[key] == out[key]:
            out["growth_next_y"] = out[key]
            break
    if out["n"] or fys or out["target_mean"] == out["target_mean"] or \
            out["growth_next_y"] == out["growth_next_y"]:
        out["src"] = "real"
    return out


# Sektör ETF'leri çok geniş (MU ile PLTR aynı ETF'de). Burada aynı ürünü satan, gerçekten
# rekabet eden şirketler tutulur — yabancı borsalardakiler dahil. "cyc" döngüsel sektör demek.
# "vtype" değerleme tipi (engine.VTYPES); None ise endüstri ve finansal ölçütlere bakılır.
PEER_GROUPS = [
    {"name": "Memory and storage", "vtype": "cyclical", "cyc": True,
     "syms": ["MU", "000660.KS", "005930.KS", "2408.TW", "SNDK", "285A.T", "WDC", "STX"],
     "core": {"MU": ["000660.KS", "005930.KS", "2408.TW", "SNDK", "285A.T"],
              "SNDK": ["285A.T", "MU", "005930.KS", "000660.KS", "WDC"],
              "WDC": ["STX", "SNDK", "MU", "285A.T"],
              "STX": ["WDC", "SNDK", "MU"]}},
    {"name": "GPUs and accelerators", "vtype": "capital", "cyc": False,
     "syms": ["NVDA", "AMD", "AVGO", "INTC", "MRVL", "QCOM", "ARM"]},
    {"name": "Foundry", "vtype": "capital", "cyc": True, "syms": ["TSM", "INTC", "GFS", "UMC", "005930.KS"]},
    {"name": "Semiconductor equipment", "vtype": "capital", "cyc": True,
     "syms": ["ASML", "AMAT", "LRCX", "KLAC", "8035.T", "TER"]},
    {"name": "Analog and microcontrollers", "vtype": "capital", "cyc": True,
     "syms": ["TXN", "ADI", "NXPI", "MCHP", "ON", "STM", "IFNNY"]},
    {"name": "Cloud and software giants", "vtype": "growth", "cyc": False,
     "syms": ["MSFT", "ORCL", "CRM", "SAP", "ADBE", "NOW"]},
    {"name": "Internet and advertising", "vtype": "growth", "cyc": False, "syms": ["GOOGL", "META", "AMZN", "SNAP", "PINS", "TTD"]},
    {"name": "Smartphones and hardware", "vtype": "capital", "cyc": False, "syms": ["AAPL", "005930.KS", "1810.HK", "DELL", "HPQ"]},
    {"name": "EVs and automotive", "vtype": "cyclical", "cyc": True,
     "syms": ["TSLA", "BYDDY", "TM", "GM", "F", "RIVN", "LI", "NIO", "STLA"]},
    {"name": "Big banks", "vtype": "cyclical", "cyc": True, "syms": ["JPM", "BAC", "C", "WFC", "GS", "MS"]},
    {"name": "Payment networks", "vtype": None, "cyc": False, "syms": ["V", "MA", "AXP", "PYPL", "FI"]},
    {"name": "Oil majors", "vtype": "cyclical", "cyc": True, "syms": ["XOM", "CVX", "SHEL", "BP", "TTE", "COP"]},
    {"name": "Pharma", "vtype": "defensive", "cyc": False, "syms": ["LLY", "NVO", "JNJ", "MRK", "PFE", "ABBV", "AZN"]},
    {"name": "Retail", "vtype": None, "cyc": False, "syms": ["WMT", "COST", "TGT", "AMZN", "HD", "LOW"]},
    {"name": "Streaming and entertainment", "vtype": "growth", "cyc": False, "syms": ["NFLX", "DIS", "WBD", "ROKU", "SPOT"]},
    {"name": "Airlines", "vtype": "cyclical", "cyc": True, "syms": ["DAL", "UAL", "AAL", "LUV", "ALK"]},
    {"name": "Steel and metals", "vtype": "cyclical", "cyc": True, "syms": ["NUE", "STLD", "CLF", "X", "FCX", "AA"]},
    {"name": "Chemicals", "vtype": "cyclical", "cyc": True, "syms": ["DOW", "LYB", "DD", "CE", "EMN"]},
]


@_ttl_cache(21600, fail_ttl=600)
def get_dividends(t):
    """Hisse başı temettü geçmişi (tarih → tutar). Yoksa boş seri.
    v5.32: önce max-geçmiş isteğindeki temettüler (ek Yahoo isteği yok), sonra Ticker.dividends (2 deneme).
    v5.33: sonra yfinance'tan bağımsız Yahoo Chart API (aylık, `_yh_chart_month`), en son diskteki son başarılı geçmiş
    (`_div_disk`, attrs["stale"] → 10 dk sonra yeniden denenir). "Temettü yok" yalnızca üç kaynak da boş cevap verince;
    hiçbiri cevap vermezse boş seri attrs["src"]="none" (10 dk önbellek)."""
    h = get_history_max(t)
    dv = h.attrs.get("divs") if (h is not None and h.attrs.get("src") == "real") else None
    if dv:
        s = pd.Series(list(dv.values()), index=pd.to_datetime(list(dv.keys())), dtype=float).sort_index()
        s.attrs["src"] = "real"
        _div_disk(t, s)
        return s
    yf_empty = False
    if _HAS_YF:
        for i in range(2):
            try:
                s = yf.Ticker(t).dividends
                if s is not None and len(s):
                    s = s.astype(float)
                    try:
                        s.index = pd.DatetimeIndex(s.index).tz_localize(None)
                    except (TypeError, AttributeError):
                        pass
                    s.attrs["src"] = "real"
                    _div_disk(t, s)
                    return s
                yf_empty = s is not None
                break
            except Exception:
                if i == 0:
                    time.sleep(0.8)
    ch = _yh_chart_month(t)
    if ch and len(ch["divs"]):
        s = ch["divs"].copy()
        s.attrs["src"] = "real"
        _div_disk(t, s)
        return s
    disk = _div_disk(t)
    if disk is not None:
        return disk
    out = pd.Series(dtype=float)
    out.attrs["src"] = "real" if (dv is not None and yf_empty and ch) else "none"
    return out


_DIV_DIR = os.path.join(os.environ.get("PULSE_DATA_DIR")
                        or os.path.join(os.path.dirname(os.path.abspath(__file__)), ".pulse_data"), "divs")


def _div_disk(t, s=None, kind=""):
    """v5.33: son başarılı temettü geçmişi diskte (sembol başına; kind="px": aylık kapanışlar). s verilirse yazar,
    verilmezse okur (yoksa None)."""
    import json
    fn = os.path.join(_DIV_DIR, re.sub(r"[^A-Za-z0-9._-]", "_", str(t)) + (f"_{kind}" if kind else "") + ".json")
    if s is None:
        try:
            with open(fn, encoding="utf-8") as fh:
                js = json.load(fh)
            d_ = js.get("d") or {}
            out = pd.Series(list(d_.values()), index=pd.to_datetime(list(d_.keys())), dtype=float).sort_index()
            if not len(out):
                return None
            out.attrs["src"] = "real"
            out.attrs["stale"] = str(js.get("t") or "")
            return out
        except (OSError, ValueError, TypeError):
            return None
    try:
        os.makedirs(_DIV_DIR, exist_ok=True)
        tmp = fn + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"t": time.strftime("%Y-%m-%d"),
                       "d": {pd.Timestamp(i).strftime("%Y-%m-%d"): round(float(v), 6) for i, v in s.items()}}, fh)
        os.replace(tmp, fn)
    except (OSError, ValueError, TypeError):
        pass
    return None


@_ttl_cache(21600, fail_ttl=300)
def _yh_chart_month(t):
    """v5.33: Yahoo Chart API doğrudan (yfinance olmadan): tüm geçmiş aylık kapanış + temettü olayları, tek küçük
    istek. Temettü grafiği için ikinci, bağımsız yol. Dönüş {"divs": Series, "px": DataFrame, "src": "real"} | {}."""
    if not _HAS_REQ:
        return {}
    for host in ("query2", "query1"):
        try:
            r = requests.get(f"https://{host}.finance.yahoo.com/v8/finance/chart/{t}", headers=_HEADERS, timeout=6,
                             params={"range": "max", "interval": "1mo", "events": "div,splits"})
            res = ((((r.json() or {}).get("chart") or {}).get("result")) or [None])[0]
            if not res or not res.get("timestamp"):
                continue
            ts = res["timestamp"]
            cl = (((res.get("indicators") or {}).get("quote") or [{}])[0]).get("close") or []
            n = min(len(ts), len(cl))
            close = pd.Series(cl[:n], index=pd.to_datetime(ts[:n], unit="s"), dtype=float).dropna()
            ev = (res.get("events") or {}).get("dividends") or {}
            dv = {pd.to_datetime(int(e["date"]), unit="s"): float(e["amount"]) for e in ev.values()
                  if isinstance(e, dict) and e.get("date") and e.get("amount")}
            divs = pd.Series(list(dv.values()), index=pd.DatetimeIndex(list(dv.keys())), dtype=float).sort_index()
            px = pd.DataFrame({"Close": close})
            px.attrs["src"] = "real"
            return {"divs": divs, "px": px, "src": "real"}
        except Exception:
            continue
    return {}


def get_yield_px(t):
    """v5.33: Kurse für den Verlauf der Dividendenrendite — Max-Historie (täglich), sonst die Monatsbalken der
    Chart-API, sonst None (nie Beispielkurse)."""
    def _keep(px):                                # aylık kopya diske (Yahoo tamamen susarsa son geçerli kurslar)
        try:
            c = px["Close"].astype(float)
            c.index = pd.DatetimeIndex(c.index).tz_localize(None) if getattr(c.index, "tz", None) else c.index
            _div_disk(t, c.resample("MS").last().dropna(), kind="px")
        except Exception:
            pass
        return px

    h = get_history_max(t)
    if h is not None and h.attrs.get("src") == "real" and len(h) > 300:
        return _keep(h)
    ch = _yh_chart_month(t)
    if ch and len(ch["px"]) > 36:
        return _keep(ch["px"])
    if h is not None and h.attrs.get("src") == "real" and len(h) > 36:
        return h
    old = _div_disk(t, kind="px")
    if old is not None and len(old) > 36:
        px = pd.DataFrame({"Close": old})
        px.attrs["src"], px.attrs["stale"] = "real", old.attrs.get("stale")
        return px
    return None


@_ttl_cache(3600, fail_ttl=300)
def get_risk_free():
    """ABD 10 yıllık tahvil faizi (%) — CAPM'deki risksiz faiz. Gelmezse 4,3."""
    try:
        h = get_history("^TNX")
        if h is not None and len(h) and h.attrs.get("src") == "real":
            v = float(h["Close"].dropna().iloc[-1])
            v = v / 10.0 if v > 20 else v
            if 0.5 < v < 15:
                return round(v, 2), "real"
    except Exception:
        pass
    return 4.3, "default"


def peer_group(t):
    """Seçili hissenin elle derlenmiş rakip grubu (varsa)."""
    for g in PEER_GROUPS:
        if t in g.get("core", {}) or t in g["syms"]:
            return g
    return None


def is_cyclical_industry(t):
    g = peer_group(t)
    return bool(g and g.get("cyc"))


def peer_universe(t):
    """Rakip adayları: önce elle derlenmiş grup, sonra aynı endüstri, en son aynı sektör."""
    g = peer_group(t)
    if g:
        core = g.get("core", {}).get(t)
        if core:
            return list(core)
        return [s for s in g["syms"] if s != t]
    snap = get_market_snapshot()
    if snap is not None and len(snap) and "industry" in snap.columns:
        row = snap[snap["ticker"] == t]
        ind = str(row["industry"].iloc[0]) if len(row) else ""
        if ind:
            same = snap[(snap["industry"] == ind) & (snap["ticker"] != t)]
            if len(same) >= 3:
                return list(same["ticker"])
    for _, _, cons in SECTORS:
        syms = [c[0] for c in cons]
        if t in syms:
            return [s for s in syms if s != t]
    sec = company_sector(t)
    if sec:
        return [x for x, c in COMPANIES.items() if c.get("sector") == sec and x != t][:24]
    return []


def peer_source(t):
    """Rakip listesinin nereden geldiği — arayüzde açıklama için."""
    g = peer_group(t)
    if g:
        return g["name"]
    snap = get_market_snapshot()
    if snap is not None and len(snap) and "industry" in snap.columns:
        row = snap[snap["ticker"] == t]
        if len(row) and str(row["industry"].iloc[0]):
            return f'{row["industry"].iloc[0]} (NASDAQ industry class)'
    return "Sector ETF constituents"


@_ttl_cache(1800, fail_ttl=300)
def get_peers(t, n=5):
    """Rakipler. Elle derlenmiş grupta sıra korunur; diğerlerinde piyasa değeri en yakınlar."""
    cand = peer_universe(t)
    if not cand:
        return []
    if peer_group(t):
        return cand[:int(n)]
    snap = get_market_snapshot()
    caps = {}
    if snap is not None and len(snap):
        caps = dict(zip(snap["ticker"], snap["market_cap"]))
    me = caps.get(t)
    if me is None or me != me:
        d = get_company_detail(t) or {}
        me = d.get("market_cap")
    scored = []
    for s in cand:
        c = caps.get(s)
        if c is None or c != c:
            scored.append((9e18, s))
            continue
        scored.append((abs(np.log(max(c, 1.0)) - np.log(max(me or c, 1.0))), s))
    scored.sort()
    return [s for _, s in scored[:int(n)]]


# Kur bulunamazsa kullanılacak yaklaşık değerler (1 birim = ? USD)
_USD_FALLBACK = {"USD": 1.0, "KRW": 0.00072, "JPY": 0.0066, "TWD": 0.031, "EUR": 1.08, "GBP": 1.27,
                 "HKD": 0.128, "CNY": 0.138, "CHF": 1.13, "CAD": 0.73, "AUD": 0.66, "INR": 0.012,
                 "SEK": 0.095, "DKK": 0.145, "TRY": 0.029}


@_ttl_cache(3600, fail_ttl=300)
def usd_rate(cur):
    """1 birim yerel para kaç dolar (GBp gibi kuruş cinsleri de çevrilir)."""
    cur = str(cur or "USD")
    div = 1.0
    if cur in ("GBp", "GBX"):
        cur, div = "GBP", 100.0
    elif cur == "ZAc":
        cur, div = "ZAR", 100.0
    cur = cur.upper()
    if cur == "USD":
        return 1.0 / div
    rate = None
    if _HAS_YF:
        try:
            h = yf.Ticker(f"{cur}USD=X").history(period="5d")
            if h is not None and len(h):
                rate = float(h["Close"].dropna().iloc[-1])
        except Exception:
            rate = None
    if not rate or rate != rate:
        rate = _USD_FALLBACK.get(cur)
    return (rate / div) if rate else float("nan")


# v5.10: çarpanlar artık TEK bir Yahoo çağrısına bağlı değil. Yahoo (info) boş dönerse ya da alan eksikse
# eksikler resmî verilerden hesaplanır: fiyat (toplu indirme) + SEC dosyaları (son 12 ay: net kâr, ciro, FVÖK,
# amortisman, borç, nakit, hisse adedi) + NASDAQ piyasa değeri. Analist ileri EPS'i de yoksa son çare olarak
# kazanç eğiliminden tahmin edilir. Hesaplanan alanlar 'calc', tahminler 'est' listesinde — arayüz işaretler.
import threading as _threading  # noqa: E402

_VAL_GOOD = {}                       # son başarılı Yahoo çarpanları {sembol: (zaman, alanlar)} — hız sınırına karşı
_VAL_GOOD_TTL = 2 * 86400
_PX_BATCH = {"ticks": (), "px": None, "lock": _threading.Lock()}
_VAL_KEYS = ("market_cap", "pe", "fwd_pe", "peg", "ev_ebitda", "growth", "rev_growth", "net_margin", "ev_sales", "ps", "roe",
             "pb", "price", "shares", "ev", "ebitda", "revenue", "net_income", "eps_ttm", "eps_fwd", "name", "currency")


def _okv(x):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return False
    return x == x and abs(x) != float("inf")


def _info_safe(t, tries=2):
    """yfinance info; hız sınırında (429 / 'rate limit') bir kez kısa beklemeyle yeniden dener. Hata → {}."""
    if not _HAS_YF:
        return {}
    for k in range(tries):
        try:
            info = yf.Ticker(t).get_info() or {}
        except Exception as ex:
            msg = (type(ex).__name__ + " " + str(ex)).lower()
            if k + 1 < tries and ("rate" in msg or "429" in msg or "too many" in msg):
                time.sleep(1.0 + k)
                continue
            return {}
        if isinstance(info, dict) and any(info.get(k) not in (None, "", "None") for k in (
                "regularMarketPrice", "currentPrice", "marketCap", "trailingPE", "forwardPE", "shortName", "longName")):
            return info                 # hız sınırında Yahoo ör. yalnızca {'trailingPegRatio': None} döndürür
        if k + 1 < tries:
            time.sleep(0.6)
    return {}


@_ttl_cache(900, fail_ttl=30)
def info_shared(t):
    """v5.70: Yahoo-„info“ einmal je Aktie und 15 min für alle Nutzer (Firma, Analysten, Peers, Aktienprofil) — vorher
    holte jede Funktion info selbst (bis zu 4 gleiche Anfragen je Aktie, Yahoo drosselt dann mit 429)."""
    info = _info_safe(t)
    return info if info else {"src": "none"}


def _info_of(t):
    """Kopie von info_shared ohne Leer-Markierung (Aufrufer dürfen die Kopie verändern)."""
    i = info_shared(t)
    return {} if i.get("src") == "none" and len(i) == 1 else dict(i)


def _px_for(t):
    """Yedek hesaplar için gerçek son fiyat — get_valuations'taki tüm semboller tek toplu indirmeyle."""
    with _PX_BATCH["lock"]:
        if _PX_BATCH["px"] is None or t not in _PX_BATCH["ticks"]:
            ticks = _PX_BATCH["ticks"] if t in _PX_BATCH["ticks"] else (t,)
            try:
                q = get_quotes(list(ticks))
            except Exception:
                q = {}
            px = {s: float(v["last"]) for s, v in q.items() if v.get("src") == "real" and _okv(v.get("last"))}
            if t in _PX_BATCH["ticks"]:
                _PX_BATCH["px"] = px
            else:
                return px.get(t, float("nan"))
        return _PX_BATCH["px"].get(t, float("nan"))


def _snap_cap(t):
    try:
        snap = get_market_snapshot()
        if snap is None or not len(snap) or snap.attrs.get("capless"):
            return float("nan")
        row = snap[snap["ticker"] == str(t).upper()]
        v = float(row["market_cap"].iloc[0]) if len(row) else float("nan")
        return v if v > 0 else float("nan")
    except Exception:
        return float("nan")


def _val_from_info(t, info, out):
    nan = float("nan")

    def _f(*keys):
        v = _num(_g(info, *keys))
        return float(v) if v is not None else nan
    out["name"] = _g(info, "shortName", "longName") or out["name"]
    cur = _g(info, "currency", default="USD")
    out["currency"] = cur
    rate = 1.0
    if cur not in ("USD", None):
        r = usd_rate(cur)
        rate = r if r == r else nan
    mc = _f("marketCap")
    out["market_cap"] = mc * rate if mc == mc else nan
    out["pe"] = _f("trailingPE")
    out["fwd_pe"] = _f("forwardPE")
    p = _f("currentPrice", "regularMarketPrice")
    te, fe = _f("trailingEps", "epsTrailingTwelveMonths"), _f("forwardEps", "epsForward")
    out.update({"price": p, "eps_ttm": te, "eps_fwd": fe, "shares": _f("sharesOutstanding"),
                "ev": _f("enterpriseValue"), "ebitda": _f("ebitda"), "revenue": _f("totalRevenue"),
                "net_income": _f("netIncomeToCommon"), "pb": _f("priceToBook")})
    out["ps"] = _f("priceToSalesTrailing12Months")          # v5.44: P/S + ROE für Multiples Comparison
    roe_ = _f("returnOnEquity")
    out["roe"] = roe_ * 100 if roe_ == roe_ else nan
    if out["pe"] != out["pe"] and p == p and te == te and te > 0:
        out["pe"] = p / te
    if out["fwd_pe"] != out["fwd_pe"] and p == p and fe == fe and fe > 0:
        out["fwd_pe"] = p / fe
    out["ev_ebitda"] = _f("enterpriseToEbitda")
    out["ev_sales"] = _f("enterpriseToRevenue")
    out["peg_y"] = _f("trailingPegRatio", "pegRatio")      # v5.28: Yahoo'nun 5 yıllık büyümeye göre PEG'i (yedek)
    if te == te and fe == fe and te > 0:
        out["growth"] = (fe / te - 1) * 100
    rg = _f("revenueGrowth")
    out["rev_growth"] = rg * 100 if rg == rg else nan
    m = _f("profitMargins")
    out["net_margin"] = m * 100 if m == m else nan
    g = out["growth"]
    if out["fwd_pe"] == out["fwd_pe"] and g == g and g > 0:
        out["peg"] = out["fwd_pe"] / g
    if any(_okv(out[k]) for k in ("pe", "fwd_pe", "market_cap", "ev_ebitda", "net_margin")):
        out["src"] = "real"


def _val_fill(t, out):
    """Eksik alanları hesapla: fiyat + SEC (son 12 ay) + NASDAQ piyasa değeri; ileri EPS yoksa eğilim tahmini."""
    nan = float("nan")
    want = ("market_cap", "pe", "fwd_pe", "peg", "ev_ebitda", "growth", "rev_growth", "net_margin", "ev_sales", "ps", "roe")
    if all(_okv(out.get(k)) for k in want):
        return
    if str(out.get("currency") or "USD") not in ("USD", "None"):
        return                              # yabancı borsa: SEC verisi yok, para birimleri karışmasın
    calc, est = out["calc"], out["est"]

    sane = {"pe": (0, 1000), "fwd_pe": (0, 1000), "peg": (0, 50), "ev_ebitda": (0, 300), "ev_sales": (0, 200),
            "net_margin": (-300, 100), "growth": (-95, 500), "rev_growth": (-95, 500), "ps": (0, 500), "roe": (-500, 500)}

    def put(k, v, kind="calc"):
        lo, hi = sane.get(k, (-1e18, 1e18))
        if not _okv(out.get(k)) and _okv(v) and lo < float(v) < hi:
            out[k] = float(v)
            (est if kind == "est" else calc).append(k)
    price = out.get("price")
    if not _okv(price):
        price = _px_for(t)
        if _okv(price):
            out["price"] = price
    try:
        basis = get_latest_basis(t) if _HAS_REQ else {}
    except Exception:
        basis = {}
    it = (basis or {}).get("items") or {}
    bv = lambda k: float((it.get(k) or {}).get("val", nan))   # noqa: E731
    sh = next((x for x in (out.get("shares"), bv("shares_out"), bv("dil_shares")) if _okv(x) and x > 0), nan)
    snap_mc = _snap_cap(t)
    if _okv(snap_mc) and _okv(price) and _okv(sh) and not (0.33 < price * sh / snap_mc < 3.0):
        it = {}                     # ADR oranı / para birimi uyuşmazlığı → SEC hisse başı verisine güvenme
        sh = nan
    put("market_cap", snap_mc)
    put("market_cap", price * sh if (_okv(price) and _okv(sh)) else nan)
    mc = out.get("market_cap")
    eps = out.get("eps_ttm")
    if not _okv(eps) and _okv(bv("ni_ttm")) and _okv(bv("dil_shares")) and bv("dil_shares") > 0:
        eps = bv("ni_ttm") / bv("dil_shares")
        out["eps_ttm"] = eps
    if _okv(price) and _okv(eps) and eps > 0:
        put("pe", price / eps)
    ev = out.get("ev")
    if not _okv(ev) and _okv(mc):
        debt, cash = bv("debt"), bv("cash")
        if _okv(debt) or _okv(cash):
            ev = mc + (debt if _okv(debt) else 0.0) - (cash if _okv(cash) else 0.0)
    eb = out.get("ebitda")
    if not _okv(eb) and _okv(bv("op_ttm")):
        eb = bv("op_ttm") + (bv("da_ttm") if _okv(bv("da_ttm")) else 0.0)
    if _okv(ev) and _okv(eb) and eb > 0:
        put("ev_ebitda", ev / eb)
    rev = out.get("revenue") if _okv(out.get("revenue")) else bv("rev_ttm")
    if _okv(ev) and _okv(rev) and rev > 0:
        put("ev_sales", ev / rev)
    ni = out.get("net_income") if _okv(out.get("net_income")) else bv("ni_ttm")
    if _okv(ni) and _okv(rev) and rev > 0:
        put("net_margin", ni / rev * 100)
    if _okv(mc) and _okv(rev) and rev > 0:          # v5.44: P/S aus Marktwert ÷ Umsatz (12 Monate)
        put("ps", mc / rev)
    eq = bv("equity")
    if _okv(ni) and _okv(eq) and eq > 0:             # v5.44: ROE = Nettogewinn (12 Monate) ÷ Eigenkapital
        put("roe", ni / eq * 100)
    ann = list(((basis or {}).get("annual") or {}).get("revenue", {}).values())
    if len(ann) >= 2 and ann[-2] and ann[-2] > 0:
        put("rev_growth", (ann[-1] / ann[-2] - 1) * 100)
    fe = out.get("eps_fwd")
    kind = "calc"
    if not _okv(fe) and _okv(eps) and eps > 0:
        g = out.get("rev_growth")
        g = float(min(40.0, max(-20.0, g))) if _okv(g) else 6.0
        fe, kind = eps * (1 + g / 100.0), "est"            # analist tahmini yok → eğilimden tahmin
        out["eps_fwd"] = fe
    if _okv(price) and _okv(fe) and fe > 0:
        put("fwd_pe", price / fe, kind)
    if _okv(fe) and _okv(eps) and eps > 0:
        put("growth", (fe / eps - 1) * 100, kind)
    if _okv(out.get("fwd_pe")) and _okv(out.get("growth")) and out["growth"] > 0:
        put("peg", out["fwd_pe"] / out["growth"], "est" if ("fwd_pe" in est or "growth" in est) else "calc")
    if out["src"] == "none" and (calc or est):
        out["src"] = "sec" if (basis or {}).get("src") == "sec" else "calc"


@_ttl_cache(1800, fail_ttl=300)
def get_valuation(t):
    """Karşılaştırma tablosu için çarpanlar (önbellekli).

    growth = ileri EPS büyümesi (analistlerin önümüzdeki mali yıl EPS'i ÷ son 12 ay EPS).
    Piyasa değeri dolara çevrilir (Samsung, SK Hynix vb. yerel parayla yayımlanır).
    v5.10: Yahoo boş / eksikse alanlar fiyat + SEC dosyalarından hesaplanır (calc) ya da tahmin edilir (est).
    """
    nan = float("nan")
    out = {"ticker": t, "name": company_name(t), "market_cap": nan, "pe": nan, "fwd_pe": nan,
           "peg": nan, "ev_ebitda": nan, "growth": nan, "rev_growth": nan, "net_margin": nan,
           "ev_sales": nan, "ps": nan, "roe": nan, "pb": nan, "currency": "USD", "price": nan, "shares": nan, "ev": nan, "ebitda": nan,
           "revenue": nan, "net_income": nan, "eps_ttm": nan, "eps_fwd": nan, "calc": [], "est": [],
           "stale": False, "src": "none"}
    info = _info_of(t)                  # v5.70: gemeinsamer info-Cache
    if info:
        try:
            _val_from_info(t, info, out)
        except Exception:
            pass
    if out["src"] == "real":
        _VAL_GOOD[t] = (time.time(), {k: out[k] for k in _VAL_KEYS})
    else:
        lg = _VAL_GOOD.get(t)
        if lg and time.time() - lg[0] < _VAL_GOOD_TTL:      # son başarılı Yahoo değerleri (en çok 2 gün)
            out.update(lg[1])
            out["src"], out["stale"] = "real", True
    try:
        _val_fill(t, out)
    except Exception:
        pass
    try:
        _val_alt(t, out)
    except Exception:
        pass
    if not _val_empty(out) and not out.get("stale"):          # v5.51: letzte gute Kopie für peer_refill
        _val_disk(t, out)
    return out


def _val_alt(t, out):
    """v5.28 — kalan boşluklar (Multiples Comparison'da çizgi kalmasın):
    PEG ← Yahoo'nun 5 yıllık PEG'i (trailingPegRatio / pegRatio) · ileri EPS büyümesi ← analistlerin gelecek yıl
    EPS büyümesi (earnings_estimate '+1y') — ikisi de out['alt'] ('†'). Matematiksel olarak anlamsız alanlar için
    neden out['nm'][alan] ('loss', 'neg. growth', 'neg. EBITDA'); değer uydurulmaz."""
    alt, nm = out.setdefault("alt", []), out.setdefault("nm", {})
    eps = out.get("eps_ttm")
    if not _okv(out.get("growth")) and _HAS_YF:
        try:
            ee = yf.Ticker(t).earnings_estimate
            if ee is not None and hasattr(ee, "index") and "+1y" in ee.index:
                g = _num(ee.loc["+1y"].get("growth"))
                if g is not None and -0.95 < g < 5.0:
                    out["growth"] = float(g) * 100
                    alt.append("growth")
        except Exception:
            pass
    if not _okv(out.get("peg")):
        py = out.get("peg_y")
        if _okv(py) and 0 < float(py) < 50:
            out["peg"] = float(py)
            alt.append("peg")
        elif _okv(out.get("fwd_pe")) and _okv(out.get("growth")) and out["growth"] > 0:
            out["peg"] = out["fwd_pe"] / out["growth"]
            alt.append("peg")
    if not _okv(out.get("pe")) and _okv(eps) and eps <= 0:
        nm["pe"] = "loss"
    if not _okv(out.get("fwd_pe")) and _okv(out.get("eps_fwd")) and out["eps_fwd"] <= 0:
        nm["fwd_pe"] = "loss"
    if not _okv(out.get("growth")) and _okv(eps) and eps <= 0:
        nm["growth"] = "from loss"
    if not _okv(out.get("peg")):
        g = out.get("growth")
        nm["peg"] = "neg. growth" if (_okv(g) and g <= 0) else "loss" if (_okv(eps) and eps <= 0) else "n/a"
    if not _okv(out.get("ev_ebitda")) and _okv(out.get("ebitda")) and out["ebitda"] <= 0:
        nm["ev_ebitda"] = "neg. EBITDA"
    if not _okv(out.get("ps")) and _okv(out.get("ev_sales")):         # v5.44: EV/Umsatz als Ersatz (†)
        out["ps"] = float(out["ev_sales"])
        alt.append("ps")
    for k in ("pe", "fwd_pe", "ev_ebitda", "growth", "net_margin", "ps", "roe"):
        if not _okv(out.get(k)) and k not in nm:
            nm[k] = "n/a"


# v5.51 (Besitzer: Peer-Daten gezielt nachladen, sonst Abschnitt sauber ausblenden) — letzte gute Kennzahlen je
#   Symbol auf der Platte (`.pulse_data/vals/`), zweiter Abruf für leere Peers höchstens alle 5 Minuten je Symbol.
_VAL_DIR = os.path.join(os.path.dirname(_DIV_DIR), "vals")
_VAL_NUM = ("market_cap", "pe", "fwd_pe", "peg", "ev_ebitda", "growth", "rev_growth", "net_margin", "ev_sales", "ps",
            "roe", "eps_ttm", "eps_fwd")
_REFILL_AT = globals().get("_REFILL_AT") or {}


def _val_empty(v):
    return not any(_okv((v or {}).get(k)) for k in ("market_cap", "pe", "fwd_pe", "ps", "ev_sales", "ev_ebitda",
                                                     "growth", "roe"))


def _val_disk(t, v=None):
    import json
    fn = os.path.join(_VAL_DIR, re.sub(r"[^A-Za-z0-9._-]", "_", str(t)) + ".json")
    if v is None:
        try:
            with open(fn, encoding="utf-8") as fh:
                js = json.load(fh)
            return js if isinstance(js, dict) else None
        except (OSError, ValueError, TypeError):
            return None
    try:
        os.makedirs(_VAL_DIR, exist_ok=True)
        keep = {k: float(v[k]) for k in _VAL_NUM if _okv(v.get(k))}
        keep.update({"name": v.get("name") or "", "t": time.strftime("%Y-%m-%d")})
        tmp = fn + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(keep, fh)
        os.replace(tmp, fn)
    except (OSError, ValueError, TypeError):
        pass
    return None


def peer_refill(vals, ticks):
    """Leere Peers erneut abrufen (am 30-min-Cache vorbei, je Symbol höchstens alle 5 min), sonst die letzte gute
    Kopie von der Platte (markiert stale). True, wenn sich etwas geändert hat."""
    now, changed = time.time(), False
    miss = [t for t in dict.fromkeys(ticks) if t and _val_empty(vals.get(t))]
    retry = [t for t in miss if now - _REFILL_AT.get(t, 0) > 300][:6]
    for t in retry:
        _REFILL_AT[t] = now
    fresh = {}
    if retry:
        try:
            fresh = {v["ticker"]: v for v in _pmap(get_valuation.__wrapped__, retry, workers=3)}
        except Exception:
            fresh = {}
    for t in miss:
        v = fresh.get(t)
        if v and not _val_empty(v):
            vals[t], changed = v, True
            continue
        dk = _val_disk(t)
        if dk:
            base = dict(vals.get(t) or v or {"ticker": t, "calc": [], "est": []})
            base.update({k: dk[k] for k in _VAL_NUM if k in dk})
            base["name"] = base.get("name") or dk.get("name") or t
            base["ticker"], base["stale"], base["src"] = t, True, "disk"
            vals[t], changed = base, True
    return changed


def get_valuations(tickers):
    """Birden çok sembol için çarpanlar (paralel; Yahoo'yu boğmamak için 3 iş parçacığı)."""
    ticks = [t for t in dict.fromkeys(tickers) if t]
    with _PX_BATCH["lock"]:
        _PX_BATCH["ticks"], _PX_BATCH["px"] = tuple(ticks), None
    return {v["ticker"]: v for v in _pmap(get_valuation, ticks, workers=3)}


# ======================================================================
# v3.7 — Gelir kırılımı ve operasyonel göstergeler: SEC EDGAR (XBRL)
#   Yahoo segment vermez. Şirketin son 10-K / 20-F dosyasındaki XBRL verisinden
#   ürün-hizmet, iş segmenti ve coğrafya bazında gelir okunur; abone / müşteri / üye
#   sayısı gibi sayılar ve sözleşmeli gelecek gelir (RPO), ertelenmiş gelir ise
#   son 10-K veya 10-Q'dan. Yalnızca SEC'e rapor veren şirketler kapsanır.
# ======================================================================
import xml.etree.ElementTree as _ET  # noqa: E402

# v5.28: SEC yalnızca "Ad iletişim@alan" biçiminde beyan edilmiş User-Agent kabul eder; eski metin (e-posta yok) 403
# alıyordu → "SEC EDGAR could not be reached". Sahibin e-postası KULLANILMAZ: GitHub'ın no-reply takma adı + depo.
# Kendi iletişim adresi isteyen sahip Streamlit secret / ortam değişkeni SEC_USER_AGENT ile değiştirebilir.
_SEC_UA = "PulseApp Lightdelta433@users.noreply.github.com"
# v5.28: GitHub Action aynası (tools/fetch_sec_data.py → dal 'sec-data'): Streamlit Cloud SEC'e ulaşamazsa yedek
SEC_MIRROR = os.environ.get("PULSE_SEC_MIRROR") or \
    "https://raw.githubusercontent.com/Lightdelta433/SwingTrade/sec-data/sec/"
_SEC_ST = globals().get("_SEC_ST") or {"err": None, "at": 0.0, "ok": 0.0, "last": 0.0}
_SEC_LOCK = globals().get("_SEC_LOCK") or _threading.Lock()
_SEC_ANNUAL = ("10-K", "20-F", "40-F")
_SEC_ANY = ("10-K", "20-F", "40-F", "10-Q")
_SEC_STD_NS = ("fasb.org/us-gaap", "fasb.org/srt", "xbrl.ifrs.org", "xbrl.sec.gov/dei", "fasb.org/us-types")
SEC_REV_CONCEPTS = ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues",
                    "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet", "SalesRevenueGoodsNet",
                    "Revenue", "RevenueFromContractsWithCustomers", "RevenuesNetOfInterestExpense"]
SEC_AXES = {"product": ("ProductOrServiceAxis", "ProductsAndServicesAxis"),
            "segment": ("StatementBusinessSegmentsAxis", "SegmentsAxis"),
            "geo": ("StatementGeographicalAxis", "GeographicalAreasAxis")}
SEC_AXIS_NAME = {"product": "Products & services", "segment": "Business segments", "geo": "Geography"}
# sayı birimi olan ama gösterge olmayan kavramlar
_KPI_SKIP = re.compile(r"Segment|Vote|Share|Stock|Option|Warrant|Award|Lease|Propert|Plan\b|Director|Year|Month|"
                       r"Day|Percent|Ratio|Rate|Pension|Tax|Acquisition|Business|Reportable|Employee|Patent|Lawsuit|"
                       r"Claim|Facility|Debt|Note|Loan|Swap|Derivative|Contract(?!WithCustomer)|Hedge", re.I)
_KPI_WORDS = re.compile(r"Subscri|Member|Customer|User|Account|Client|Store|Restaurant|Location|Seat|Device|"
                        r"Vehicle|Deliver|Unit|Household|Policy|Room|Order|Booking|Trip|Transaction|Merchant|Partner|"
                        r"Hotel|Night|Viewer|Listener|Player|Patient|Site|Server|Download|Install|Licens", re.I)
_KPI_MONEY = {"RevenueRemainingPerformanceObligation": "Remaining performance obligations (contracted, not yet billed)",
              "ContractWithCustomerLiability": "Deferred revenue (contract liabilities)",
              "ContractWithCustomerLiabilityCurrent": "Deferred revenue — current"}
_KPI_MONEY_WORDS = re.compile(r"RecurringRevenue|AnnualizedRevenue|Bookings|Backlog|GrossMerchandiseValue|"
                              r"GrossBookings|TotalPaymentVolume|AssetsUnderManagement", re.I)


def sec_ua():
    return (os.environ.get("SEC_USER_AGENT") or "").strip() or _SEC_UA


def sec_status():
    """v5.28 — son SEC hatası (kısa metin, örn. 'HTTP 403') ya da None; ekranda nedeni göstermek için."""
    return _SEC_ST.get("err") if time.time() - float(_SEC_ST.get("at") or 0) < 1800 else None


def _sec_down():
    """Son 10 dakikada SEC hata verdiyse doğrudan denemeyi atla (sayfa zaman aşımı beklemesin) → ayna."""
    return bool(_SEC_ST.get("err")) and time.time() - float(_SEC_ST.get("at") or 0) < 600 \
        and float(_SEC_ST.get("ok") or 0) < float(_SEC_ST.get("at") or 0)


def _sec_get(url, timeout=25, force=False):
    """SEC isteği: beyan edilmiş User-Agent, saniyede en çok ~8 istek (SEC sınırı 10), hata nedeni kaydedilir."""
    if _sec_down() and not force:
        raise RuntimeError("SEC paused after error: " + str(_SEC_ST.get("err")))
    with _SEC_LOCK:
        gap = 0.13 - (time.time() - float(_SEC_ST.get("last") or 0))
        if gap > 0:
            time.sleep(gap)
        _SEC_ST["last"] = time.time()
    try:
        r = requests.get(url, headers={"User-Agent": sec_ua(), "Accept-Encoding": "gzip, deflate",
                                       "Accept": "application/json, application/xml, text/xml, */*"}, timeout=timeout)
        r.raise_for_status()
    except Exception as ex:
        code = getattr(getattr(ex, "response", None), "status_code", None)
        if code == 404:              # dosya yok — bağlantı sağlam
            raise
        _SEC_ST.update(err=("HTTP %s" % code) if code else type(ex).__name__.replace("Error", " error").strip(),
                       at=time.time())
        raise
    _SEC_ST["ok"] = time.time()
    return r


def sec_pack(q):
    """get_sec_quarterly çıktısı → JSON (dönem anahtarları (start, end) → 'start|end')."""
    q = dict(q or {})
    q["series"] = {m: {"%s|%s" % k: v for k, v in ser.items()} for m, ser in (q.get("series") or {}).items()}
    return q


def sec_unpack(d):
    d = dict(d or {})
    d["series"] = {m: {tuple(k.split("|", 1)): float(v) for k, v in ser.items() if "|" in k}
                   for m, ser in (d.get("series") or {}).items()}
    return d


@_ttl_cache(3600, fail_ttl=600)
def _sec_mirror(name):
    """v5.28 — GitHub Action aynasından bir dosya (sec/<TICKER>.json ya da sec/cik.json); yoksa {}."""
    if not _HAS_REQ:
        return {}
    try:
        r = requests.get(SEC_MIRROR + name, timeout=12, headers={"User-Agent": "pulse-dashboard"})
        js = r.json() if r.status_code == 200 else {}
        return js if isinstance(js, dict) else {}
    except Exception:
        return {}


def sec_mirror(t):
    """Aynadaki şirket kaydı: {'t', 'ticker', 'cik', 'acc', 'q', 'rb'} ya da {}."""
    t = str(t or "").upper()
    if not re.match(r"^[A-Z][A-Z0-9.\-]{0,9}$", t):
        return {}
    return _sec_mirror(t + ".json")


@_ttl_cache(86400, fail_ttl=900)
def _sec_cik_map():
    if not _HAS_REQ:
        return {}
    try:
        js = _sec_get("https://www.sec.gov/files/company_tickers.json").json()
        return {str(v.get("ticker", "")).upper(): int(v.get("cik_str")) for v in js.values() if v.get("cik_str")}
    except Exception:
        pass
    try:                                       # v5.28: SEC kapalı → aynadaki tam liste
        m = (_sec_mirror("cik.json") or {}).get("map") or {}
        return {str(k).upper(): int(v) for k, v in m.items()}
    except Exception:
        return {}


def sec_cik(t):
    m = _sec_cik_map()
    t = str(t or "").upper()
    for k in (t, t.replace(".", "-"), t.replace("-", ".")):
        if k in m:
            return m[k]
    return None


@_ttl_cache(21600, fail_ttl=900)
def _sec_filings(cik):
    """Son dosyalar: [{form, acc, doc, report, filed}] — yeni → eski."""
    try:
        js = _sec_get("https://data.sec.gov/submissions/CIK%010d.json" % int(cik)).json()
        rc = (js.get("filings") or {}).get("recent") or {}
        out = []
        for i, form in enumerate(rc.get("form") or []):
            if form not in _SEC_ANY:
                continue
            out.append({"form": form, "acc": rc["accessionNumber"][i], "doc": rc["primaryDocument"][i],
                        "report": (rc.get("reportDate") or [""] * (i + 1))[i],
                        "filed": (rc.get("filingDate") or [""] * (i + 1))[i]})
        return out
    except Exception:
        return []


def _local(tag):
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag.rsplit(":", 1)[-1]


def sec_parse_instance(xml_bytes):
    """XBRL instance → {contexts: id→{dims, start, end, instant}, units: id→measure, facts: [...]}.
    Ad alanı öneklerinden bağımsız (yerel adlarla) çalışır."""
    root = _ET.fromstring(xml_bytes)
    ctx, units, facts = {}, {}, []
    for el in root:
        ln = _local(el.tag)
        if ln == "context":
            dims, start, end, inst, typed = {}, None, None, None, False
            for sub in el.iter():
                sl = _local(sub.tag)
                if sl == "explicitMember":
                    dims[_local(sub.get("dimension") or "")] = (sub.text or "").strip()
                elif sl == "typedMember":
                    typed = True
                elif sl == "startDate":
                    start = (sub.text or "").strip()
                elif sl == "endDate":
                    end = (sub.text or "").strip()
                elif sl == "instant":
                    inst = (sub.text or "").strip()
            ctx[el.get("id")] = {"dims": dims, "typed": typed, "start": start, "end": end or inst,
                                 "instant": inst is not None}
        elif ln == "unit":
            ms = [(m.text or "").strip() for m in el.iter() if _local(m.tag) == "measure"]
            units[el.get("id")] = "/".join(ms)
        elif el.get("contextRef") is not None:
            txt = (el.text or "").strip()
            if not txt:
                continue
            try:
                val = float(txt)
            except ValueError:
                continue
            ns = el.tag[1:].split("}", 1)[0] if el.tag.startswith("{") else ""
            facts.append({"c": _local(el.tag), "std": any(s in ns for s in _SEC_STD_NS),
                          "ctx": el.get("contextRef"), "unit": el.get("unitRef") or "", "v": val})
    return {"contexts": ctx, "units": units, "facts": facts}


def sec_parse_labels(xml_bytes):
    """Etiket linkbase → {'aapl_IPhoneMember': 'iPhone', ...} (standart 'label' rolü öncelikli)."""
    root = _ET.fromstring(xml_bytes)
    XL = "{http://www.w3.org/1999/xlink}"
    loc, lab, arcs = {}, {}, []
    for el in root.iter():
        ln = _local(el.tag)
        if ln == "loc":
            href = el.get(XL + "href") or ""
            loc[el.get(XL + "label")] = href.split("#", 1)[-1]
        elif ln == "label":
            role = (el.get(XL + "role") or "").rsplit("/", 1)[-1]
            lab.setdefault(el.get(XL + "label"), []).append((role, (el.text or "").strip()))
        elif ln == "labelArc":
            arcs.append((el.get(XL + "from"), el.get(XL + "to")))
    out = {}
    rank = {"terseLabel": 0, "label": 1, "verboseLabel": 2}
    for fr, to in arcs:
        cid = loc.get(fr)
        if not cid or to not in lab:
            continue
        best = sorted(lab[to], key=lambda x: rank.get(x[0], 9))[0]
        prev = out.get(cid)
        if prev is None or rank.get(best[0], 9) < prev[0]:
            out[cid] = (rank.get(best[0], 9), best[1])
    return {k: re.sub(r"\s*\[(Member|Axis|Domain|Line Items|Abstract)\]\s*$", "", v[1]) for k, v in out.items()}


_COUNTRY = {"US": "United States", "CN": "China", "JP": "Japan", "GB": "United Kingdom", "DE": "Germany",
            "FR": "France", "CA": "Canada", "TW": "Taiwan", "KR": "South Korea", "IN": "India", "IE": "Ireland",
            "NL": "Netherlands", "SG": "Singapore", "MX": "Mexico", "BR": "Brazil", "AU": "Australia",
            "CH": "Switzerland", "HK": "Hong Kong", "IL": "Israel", "IT": "Italy", "ES": "Spain"}


def _humanize(member):
    pre, _, name = member.rpartition(":")
    if pre == "country":
        return _COUNTRY.get(name, name)
    name = re.sub(r"(Member|Segment)$", "", name) or name
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", name)
    s = re.sub(r"\bNon Us\b", "Non-US", s)
    s = re.sub(r"\bUs\b", "US", s)
    s = re.sub(r"\bNumber Of\b", "Number of", s)
    return re.sub(r"\b(And|Of|The|In|For)\b", lambda m: m.group(1).lower(), s).strip()


def _sec_label(labels, member):
    key = member.replace(":", "_")
    if key in labels:
        return labels[key]
    loc = key.split("_", 1)[-1]
    for k, v in labels.items():          # önek bilinmiyorsa yerel ada göre
        if k.split("_", 1)[-1] == loc:
            return v
    return _humanize(member)


def _days(a, b):
    try:
        return (pd.Timestamp(b) - pd.Timestamp(a)).days
    except Exception:
        return None


def sec_revenue_breakdown(parsed, labels=None):
    """Yıllık gelir: toplam + eksen (ürün/segment/coğrafya) bazında üyeler, son 3 mali yıl."""
    labels = labels or {}
    C = parsed["contexts"]

    def annual(cid):
        c = C.get(cid)
        if not c or c["instant"] or c["typed"]:
            return None
        d = _days(c["start"], c["end"])
        return c if d is not None and 330 <= d <= 380 else None

    totals, cur = {}, {}             # kavram → {bitiş: değer}
    for f in parsed["facts"]:
        if f["c"] not in SEC_REV_CONCEPTS or not f["std"]:
            continue
        c = annual(f["ctx"])
        if c and not c["dims"]:
            totals.setdefault(f["c"], {})[c["end"]] = max(f["v"], totals.get(f["c"], {}).get(c["end"], 0))
            u = (parsed["units"].get(f["unit"]) or "")
            if u.lower().startswith("iso4217:"):
                cur[f["c"]] = u.split(":", 1)[1].upper()
    if not totals:
        return None
    last_end = max(e for v in totals.values() for e in v)
    concept = next((k for k in SEC_REV_CONCEPTS if last_end in totals.get(k, {})), None)
    if not concept:
        return None
    total = totals[concept]
    ends = sorted(total, reverse=True)[:3]
    groups = {}
    for f in parsed["facts"]:
        if f["c"] not in SEC_REV_CONCEPTS or not f["std"]:
            continue
        c = annual(f["ctx"])
        if not c or len(c["dims"]) != 1 or c["end"] not in ends:
            continue
        axis, member = next(iter(c["dims"].items()))
        g = next((k for k, axes in SEC_AXES.items() if axis in axes), None)
        if not g:
            continue
        slot = groups.setdefault(g, {}).setdefault(member, {})
        prev = slot.get(c["end"])
        # aynı üye için tercih: seçili kavram, sonra en büyük değer
        if prev is None or (f["c"] == concept and prev[1] != concept) or \
                (f["c"] == prev[1] and f["v"] > prev[0]):
            slot[c["end"]] = (f["v"], f["c"])
    out_groups = []
    t0 = total.get(ends[0])
    for g in ("product", "segment", "geo"):
        mem = groups.get(g) or {}
        rows = []
        for m, vals in mem.items():
            v0 = (vals.get(ends[0]) or (None,))[0]
            if v0 is None or v0 <= 0:
                continue
            hist = [(vals.get(e) or (None,))[0] for e in ends]
            v1 = hist[1] if len(hist) > 1 else None
            rows.append({"member": m, "label": _sec_label(labels, m), "values": hist,
                         "share": v0 / t0 * 100 if t0 else None,
                         "yoy": (v0 / v1 - 1) * 100 if v1 else None})
        if len(rows) < 2:
            continue
        rows.sort(key=lambda r: -r["values"][0])
        ssum = sum(r["values"][0] for r in rows)
        out_groups.append({"key": g, "name": SEC_AXIS_NAME[g], "rows": rows[:14],
                           "overlap": bool(t0 and ssum > t0 * 1.06)})
    return {"concept": concept, "ends": ends, "total": [total.get(e) for e in ends], "groups": out_groups,
            "currency": cur.get(concept, "USD")}


def sec_kpis(parsed, labels=None, limit=8):
    """Abone / müşteri / üye / mağaza sayısı gibi sayılar + RPO, ertelenmiş gelir. Şirket düzeyi (boyutsuz)."""
    labels = labels or {}
    C, U = parsed["contexts"], parsed["units"]
    by, cur_of = {}, {}
    for f in parsed["facts"]:
        c = C.get(f["ctx"])
        if not c or c["dims"] or c["typed"] or not c["end"]:
            continue
        unit = (U.get(f["unit"]) or f["unit"] or "").lower()
        money = unit.startswith("iso4217:") and "/" not in unit
        name = f["c"]
        if money:
            cur_of[name] = unit.split(":", 1)[1].upper()
            if name in _KPI_MONEY:
                lab, kind = _KPI_MONEY[name], "money"
            elif not f["std"] and _KPI_MONEY_WORDS.search(name):
                lab, kind = None, "money"
            else:
                continue
        else:
            ul = unit.split(":")[-1]
            if ul in ("shares", "pure", "") or "/" in unit or "iso4217" in unit:
                continue
            if _KPI_SKIP.search(name) or not (_KPI_WORDS.search(name) or _KPI_WORDS.search(ul)):
                continue
            lab, kind = None, "count"
        dur = None if c["instant"] else _days(c["start"], c["end"])
        key = (name, kind, "i" if c["instant"] else ("q" if dur and dur < 120 else "y" if dur and dur > 300 else "o"))
        by.setdefault(key, {})[c["end"]] = f["v"]
        by[key]["__lab"] = lab
        by[key]["__std"] = f["std"]
    out = []
    for (name, kind, per), vals in by.items():
        lab = vals.pop("__lab")
        std = vals.pop("__std")
        if not vals:
            continue
        end = max(vals)
        v = vals[end]
        prev = None
        for e, pv in vals.items():
            dd = _days(e, end)
            if dd is not None and 340 <= dd <= 390:
                prev = pv
        label = lab or _sec_label(labels, ("us-gaap:" if std else "x:") + name)
        pri = 0 if kind == "money" and name in _KPI_MONEY else 1
        if (kind == "count" and re.search(r"Subscri|Member|Customer|User|Account|Client", name, re.I)) or \
                re.search(r"Recurring", name, re.I):
            pri = -1
        out.append({"concept": name, "label": label, "kind": kind, "value": v, "end": end, "period": per,
                    "currency": cur_of.get(name, "USD"),
                    "yoy": (v / prev - 1) * 100 if prev else None, "pri": pri})
    out.sort(key=lambda k: (k["pri"], k["end"] == "" , -pd.Timestamp(k["end"]).value if k["end"] else 0))
    # aynı kavramdan tek satır (anlık değer öncelikli)
    seen, res = set(), []
    for k in out:
        if k["concept"] in seen:
            continue
        seen.add(k["concept"])
        res.append(k)
    return res[:int(limit)]


def _sec_folder(cik, acc):
    return "https://www.sec.gov/Archives/edgar/data/%d/%s/" % (int(cik), acc.replace("-", ""))


@_ttl_cache(259200, fail_ttl=1800)
def _sec_filing_data(cik, acc, doc):
    """Bir dosyanın XBRL instance + etiketleri (ayrıştırılmış)."""
    folder = _sec_folder(cik, acc)
    items = _sec_get(folder + "index.json").json().get("directory", {}).get("item", [])
    names = [i.get("name", "") for i in items]
    sizes = {i.get("name", ""): int(i.get("size") or 0) if str(i.get("size") or "").isdigit() else 0 for i in items}
    inst = next((n for n in names if n.endswith("_htm.xml")), None)
    if not inst:
        cand = [n for n in names if n.endswith(".xml") and not re.search(r"_(cal|def|lab|pre)\.xml$", n)
                and n not in ("FilingSummary.xml",)]
        inst = max(cand, key=lambda n: sizes.get(n, 0)) if cand else None
    if not inst:
        return None
    parsed = sec_parse_instance(_sec_get(folder + inst, timeout=40).content)
    lab = next((n for n in names if n.endswith("_lab.xml")), None)
    labels = {}
    if lab:
        try:
            labels = sec_parse_labels(_sec_get(folder + lab, timeout=30).content)
        except Exception:
            labels = {}
    parsed["labels"] = labels
    parsed["url"] = folder + doc
    return parsed


@_ttl_cache(86400, fail_ttl=900)
def get_revenue_breakdown(t):
    """Gelir kırılımı + operasyonel göstergeler. src: real | none (SEC'e rapor vermeyen / erişilemeyen).
    v5.28: önce doğrudan SEC (beyan edilmiş User-Agent); olmazsa GitHub Action aynası (aynı kodla hesaplanmış,
    günlük) — out['mirror'] = aynanın zamanı."""
    out = _rev_breakdown_direct(t)
    if out.get("src") == "real" or out.get("final"):
        out.pop("final", None)
        return out
    m = sec_mirror(t)
    rb = m.get("rb") or {}
    if rb.get("src") == "real":
        rb = dict(rb, mirror=m.get("t"))
        return rb
    err = sec_status()
    if err and not out.get("why_fixed"):
        out["why"] = "SEC EDGAR could not be reached right now (%s)." % err
    return out


def _rev_breakdown_direct(t):
    out = {"src": "none", "ticker": t}
    if not _HAS_REQ or not re.match(r"^[A-Z][A-Z0-9.\-]{0,9}$", str(t or "").upper()):
        out.update(why="Only companies that file with the SEC (US listings) are covered.", final=True)
        return out
    cik = sec_cik(t)
    if not cik:
        if _sec_cik_map():
            out.update(why="No SEC filer found for this symbol — non-US listings, ETFs and funds aren't covered.",
                       final=True)
        else:
            out["why"] = "SEC EDGAR could not be reached right now."
        return out
    fl = _sec_filings(cik)
    if not fl:
        out["why"] = "SEC EDGAR could not be reached right now."
        return out
    ann = next((x for x in fl if x["form"] in _SEC_ANNUAL), None)
    if not ann:
        out.update(why="No annual report (10-K / 20-F) with XBRL data was found.", why_fixed=True)
        return out
    try:
        pa = _sec_filing_data(cik, ann["acc"], ann["doc"])
    except Exception:
        pa = None
    if not pa:
        out["why"] = "The annual report's XBRL data could not be read."
        return out
    out.update({"src": "real", "cik": cik, "form": ann["form"], "filed": ann["filed"], "report": ann["report"],
                "url": pa["url"]})
    out["rev"] = sec_revenue_breakdown(pa, pa["labels"])
    # göstergeler: en yeni dosya (10-Q daha yeniyse onu da tara)
    latest = fl[0] if fl else ann
    kp = sec_kpis(pa, pa["labels"])
    out["kpi_src"] = {"form": ann["form"], "filed": ann["filed"], "url": pa["url"]}
    if latest["acc"] != ann["acc"]:
        try:
            pq = _sec_filing_data(cik, latest["acc"], latest["doc"])
            if pq:
                kq = sec_kpis(pq, pq["labels"] or pa["labels"])
                if kq:
                    known = {k["concept"] for k in kq}
                    kp = kq + [k for k in kp if k["concept"] not in known]
                    kp = kp[:8]
                    out["kpi_src"] = {"form": latest["form"], "filed": latest["filed"], "url": pq["url"]}
        except Exception:
            pass
    out["kpis"] = kp
    return out


# ======================================================================
# v3.8 — Çeyrek verileri: raporlanan çeyrekler + analistlerin çeyrek tahminleri (0q, +1q)
# ======================================================================
@_ttl_cache(21600, fail_ttl=900)
def get_quarterly(t):
    """Çeyreklik EPS/ciro. Raporlananlar: earnings_history (analist tahminiyle aynı baz, düzeltilmiş EPS) +
    quarterly_income_stmt (ciro, GAAP EPS). Tahminler: earnings_estimate / revenue_estimate '0q', '+1q'.
    Döner: {src, q: [{end, eps, eps_gaap, rev, est, surprise}], est: {'0q': {...}, '+1q': {...}}, next_date}"""
    out = {"src": "none", "q": [], "est": {}, "next_date": None}
    if not _HAS_YF:
        return out
    tk = yf.Ticker(t)
    rows = {}

    def _slot(ts):
        ts = pd.Timestamp(ts)
        try:
            ts = ts.tz_localize(None)
        except (TypeError, AttributeError):
            pass
        ts = ts.normalize()
        for k in rows:                       # aynı çeyrek (±25 gün) tek satır
            if abs((k - ts).days) <= 25:
                return k
        rows[ts] = {"end": ts, "eps": float("nan"), "eps_gaap": float("nan"), "rev": float("nan"),
                    "est": float("nan"), "surprise": float("nan")}
        return ts

    try:
        qi = getattr(tk, "quarterly_income_stmt", None)
        if qi is not None and hasattr(qi, "empty") and not qi.empty:
            idx = {str(i).strip().lower(): i for i in qi.index}

            def _row(*names):
                for n in names:
                    if n.lower() in idx:
                        return qi.loc[idx[n.lower()]]
                return None
            eps_r = _row("Diluted EPS", "Basic EPS")
            rev_r = _row("Total Revenue", "Operating Revenue")
            for c in qi.columns:
                k = _slot(c)
                if eps_r is not None and _num(eps_r.get(c)) is not None:
                    rows[k]["eps_gaap"] = float(_num(eps_r.get(c)))
                if rev_r is not None and _num(rev_r.get(c)) is not None:
                    rows[k]["rev"] = float(_num(rev_r.get(c)))
    except Exception:
        pass
    try:
        eh = getattr(tk, "earnings_history", None)
        if eh is not None and hasattr(eh, "empty") and not eh.empty:
            for i, r in eh.iterrows():
                a = _num(r.get("epsActual"))
                if a is None:
                    continue
                k = _slot(i)
                rows[k]["eps"] = float(a)
                e = _num(r.get("epsEstimate"))
                if e is not None:
                    rows[k]["est"] = float(e)
                sp_ = _num(r.get("surprisePercent"))
                if sp_ is not None:
                    rows[k]["surprise"] = float(sp_) * (100 if abs(sp_) < 5 else 1)
    except Exception:
        pass
    for r in rows.values():                  # düzeltilmiş EPS yoksa GAAP EPS
        if r["eps"] != r["eps"] and r["eps_gaap"] == r["eps_gaap"]:
            r["eps"] = r["eps_gaap"]
            r["gaap"] = True
    out["q"] = sorted([r for r in rows.values() if r["eps"] == r["eps"] or r["rev"] == r["rev"]],
                      key=lambda r: r["end"])
    try:
        ee = getattr(tk, "earnings_estimate", None)
        re_ = getattr(tk, "revenue_estimate", None)
        for idx in ("0q", "+1q"):
            if ee is None or not hasattr(ee, "index") or idx not in ee.index:
                continue
            row = ee.loc[idx]
            avg = _num(row.get("avg"))
            if avg is None:
                continue
            lo, hi = _num(row.get("low")), _num(row.get("high"))
            d = {"avg": float(avg), "low": float(lo if lo is not None else avg),
                 "high": float(hi if hi is not None else avg), "n": int(_num(row.get("numberOfAnalysts")) or 0),
                 "year_ago": _num(row.get("yearAgoEps")), "rev": None}
            if re_ is not None and hasattr(re_, "index") and idx in re_.index:
                rv = _num(re_.loc[idx].get("avg"))
                d["rev"] = float(rv) if rv else None
            out["est"][idx] = d
    except Exception:
        pass
    try:
        cal = getattr(tk, "calendar", None)
        ed = (cal or {}).get("Earnings Date") if isinstance(cal, dict) else None
        if ed:
            out["next_date"] = str(pd.Timestamp(ed[0] if isinstance(ed, (list, tuple)) else ed).date())
    except Exception:
        pass
    if out["q"] or out["est"]:
        out["src"] = "real"
    return out


# ======================================================================
# v3.9 — Analist görüşleri ve beklentiler · çeyrek finansallar (SEC companyfacts + Yahoo)
# ======================================================================
@_ttl_cache(21600, fail_ttl=900)
def get_analyst_detail(t):
    """Analist dağılımı, hedef fiyatlar, tahminler (0q/+1q/0y/+1y), revizyonlar, son not değişiklikleri."""
    out = {"src": "none", "dist": None, "dist_3m": None, "targets": {}, "est": [], "trend": {}, "revisions": {},
           "changes": [], "rec_mean": None, "rec_key": None, "n": 0}
    if not _HAS_YF:
        return out
    tk = yf.Ticker(t)
    try:
        info = _info_of(t)              # v5.70: gemeinsamer info-Cache
        out["rec_mean"] = _num(info.get("recommendationMean"))
        out["rec_key"] = str(info.get("recommendationKey") or "").replace("_", " ").title() or None
        out["n"] = int(_num(info.get("numberOfAnalystOpinions")) or 0)
        for k, src in (("mean", "targetMeanPrice"), ("median", "targetMedianPrice"), ("high", "targetHighPrice"),
                       ("low", "targetLowPrice"), ("current", "currentPrice")):
            v = _num(info.get(src))
            if v is not None:
                out["targets"][k] = float(v)
    except Exception:
        pass
    try:
        apt = getattr(tk, "analyst_price_targets", None)
        if isinstance(apt, dict):
            for k in ("mean", "median", "high", "low", "current"):
                v = _num(apt.get(k))
                if v is not None:
                    out["targets"][k] = float(v)
    except Exception:
        pass
    try:
        rs = getattr(tk, "recommendations_summary", None)
        if rs is not None and hasattr(rs, "empty") and not rs.empty:
            cols = ["strongBuy", "buy", "hold", "sell", "strongSell"]

            def _d(row):
                return {c: int(_num(row.get(c)) or 0) for c in cols}
            rows = list(rs.iterrows())
            by = {str(r.get("period", "")): r for _, r in rows}
            cur = by["0m"] if "0m" in by else rows[0][1]
            out["dist"] = _d(cur)
            old = by["-3m"] if "-3m" in by else (rows[-1][1] if len(rows) > 1 else None)
            out["dist_3m"] = _d(old) if old is not None else None
    except Exception:
        pass
    try:
        ee = getattr(tk, "earnings_estimate", None)
        re_ = getattr(tk, "revenue_estimate", None)
        names = {"0q": "Current quarter", "+1q": "Next quarter", "0y": "Current fiscal year", "+1y": "Next fiscal year"}
        for idx in ("0q", "+1q", "0y", "+1y"):
            row = {"period": idx, "name": names[idx]}
            if ee is not None and hasattr(ee, "index") and idx in ee.index:
                e = ee.loc[idx]
                for k, src in (("eps", "avg"), ("eps_low", "low"), ("eps_high", "high"), ("n", "numberOfAnalysts"),
                               ("year_ago", "yearAgoEps"), ("growth", "growth")):
                    v = _num(e.get(src))
                    row[k] = float(v) if v is not None else None
                if row.get("growth") is not None and abs(row["growth"]) < 20:
                    row["growth"] *= 100
            if re_ is not None and hasattr(re_, "index") and idx in re_.index:
                r = re_.loc[idx]
                v, g = _num(r.get("avg")), _num(r.get("growth"))
                ya = _num(r.get("yearAgoRevenue"))
                if g is None and v is not None and ya:
                    g = v / ya - 1
                row["rev"] = float(v) if v is not None else None
                row["rev_growth"] = (float(g) * (100 if abs(g) < 20 else 1)) if g is not None else None
            if row.get("eps") is not None or row.get("rev") is not None:
                out["est"].append(row)
    except Exception:
        pass
    try:
        et = getattr(tk, "eps_trend", None)
        if et is not None and hasattr(et, "index"):
            for idx in ("0q", "0y", "+1y"):
                if idx in et.index:
                    r = et.loc[idx]
                    out["trend"][idx] = {k: _num(r.get(k)) for k in ("current", "7daysAgo", "30daysAgo",
                                                                    "60daysAgo", "90daysAgo")}
        er = getattr(tk, "eps_revisions", None)
        if er is not None and hasattr(er, "index"):
            for idx in ("0q", "0y", "+1y"):
                if idx in er.index:
                    r = er.loc[idx]
                    out["revisions"][idx] = {k: int(_num(r.get(k)) or 0) for k in
                                             ("upLast7days", "upLast30days", "downLast30days", "downLast7Days")}
    except Exception:
        pass
    try:
        ud = getattr(tk, "upgrades_downgrades", None)
        if ud is not None and hasattr(ud, "empty") and not ud.empty:
            for i, r in ud.head(12).iterrows():     # v5.45: Reserve, angezeigt werden 8
                out["changes"].append({"date": str(pd.Timestamp(i).date()), "firm": str(r.get("Firm") or ""),
                                       "to": str(r.get("ToGrade") or ""), "from": str(r.get("FromGrade") or ""),
                                       "action": str(r.get("Action") or ""),
                                       "pt": _num(r.get("currentPriceTarget")),
                                       "pt_prev": _num(r.get("priorPriceTarget"))})
    except Exception:
        pass
    if out["dist"] or out["targets"] or out["est"]:
        out["src"] = "real"
    return out


_SEC_Q_CONCEPTS = {
    "revenue": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet",
                "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueGoodsNet"],
    "gross": ["GrossProfit"],
    "op_income": ["OperatingIncomeLoss"],
    "net_income": ["NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic"],
    "eps": ["EarningsPerShareDiluted", "EarningsPerShareBasicAndDiluted", "EarningsPerShareBasic"],
    "ocf": ["NetCashProvidedByUsedInOperatingActivities",
            "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"],
    "da": ["DepreciationDepletionAndAmortization", "DepreciationAmortizationAndAccretionNet",
           "DepreciationAndAmortization"],
    "dil_shares": ["WeightedAverageNumberOfDilutedSharesOutstanding"],
    # v5.52: Shareholder Returns für die jüngsten Jahre (Yahoo liefert 2024+ oft nicht)
    "buyback": ["PaymentsForRepurchaseOfCommonStock", "PaymentsForRepurchaseOfEquity"],
    "divpaid": ["PaymentsOfDividendsCommonStock", "PaymentsOfDividends", "PaymentsOfOrdinaryDividends"],
}
# Bilanço (an) değerleri: yalnızca "end" tarihi olur
_SEC_INSTANT = {
    "cash": ["CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"],
    "sti": ["ShortTermInvestments", "MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent"],
    "ltd": ["LongTermDebtNoncurrent", "LongTermDebt"],
    "std": ["LongTermDebtCurrent", "DebtCurrent", "ShortTermBorrowings", "CommercialPaper"],
    "equity": ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],   # v5.44
}
# v4.2: çeyrek sonu bilanço serileri (her 10-Q / 10-K bilanço tarihi) — Balance Sheet çeyrek görünümü
_SEC_BS_SERIES = {
    "assets": ["Assets"],
    "equity": ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
    "cash": ["CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"],
    "sti": ["ShortTermInvestments", "MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent"],
    "ltd_nc": ["LongTermDebtNoncurrent"],
    "ltd_all": ["LongTermDebt"],
    "debt_c": ["DebtCurrent"],
    "ltd_c": ["LongTermDebtCurrent"],
    "stb": ["ShortTermBorrowings", "CommercialPaper"],
}


def _sec_instant_series(gaap, spec=None):
    """Bilanço kalemleri: {metric: {end: value}} (aynı tarih için en son dosyalanan değer).
    Borç = uzun vadeli (kısa vadeli kısmı hariç) + kısa vadeli borçlar; nakit = nakit + kısa vadeli yatırımlar.
    v5.62: `spec` = eigene Begriffsliste (IFRS); Begriffe werden zusammengeführt statt nur den längsten zu nehmen."""
    raw = {}
    for m, names in (spec or _SEC_BS_SERIES).items():
        best = {}
        for nm in names:
            arr = (((gaap.get(nm) or {}).get("units") or {}).get("USD")) or []
            cur = {}
            for x in arr:
                e, v = x.get("end"), x.get("val")
                if not e or v is None or x.get("start"):
                    continue
                prev = cur.get(e)
                if prev is None or str(x.get("filed", "")) >= prev[1]:
                    cur[e] = (float(v), str(x.get("filed", "")))
            if len(cur) > len(best):
                best, cur = cur, best
            for e, x in cur.items():            # v5.62: fehlende Stichtage aus den übrigen Begriffen
                best.setdefault(e, x)
        raw[m] = {e: v for e, (v, _) in best.items()}
    out = {}
    if raw.get("assets"):
        out["assets"] = raw["assets"]
    if raw.get("equity"):
        out["equity"] = raw["equity"]
    cash = {}
    for e, v in (raw.get("cash") or {}).items():
        cash[e] = v + (raw.get("sti") or {}).get(e, 0.0)
    if cash:
        out["cash"] = cash
    ends = set(raw.get("ltd_nc") or {}) | set(raw.get("ltd_all") or {}) | set(raw.get("debt_c") or {}) | \
        set(raw.get("ltd_c") or {}) | set(raw.get("stb") or {})
    debt = {}
    for e in ends:
        nc = (raw.get("ltd_nc") or {}).get(e)
        cur_ = (raw.get("debt_c") or {}).get(e)
        if cur_ is None:
            parts = [(raw.get("ltd_c") or {}).get(e), (raw.get("stb") or {}).get(e)]
            cur_ = sum(p for p in parts if p is not None) if any(p is not None for p in parts) else None
        if nc is None and (raw.get("ltd_all") or {}).get(e) is not None:
            nc = raw["ltd_all"][e] - ((raw.get("ltd_c") or {}).get(e) or 0.0)
        if nc is None and cur_ is None:
            continue
        debt[e] = (nc or 0.0) + (cur_ or 0.0)
    if debt:
        out["debt"] = debt
    return out


def _sec_periods(facts):
    """Bir kavramın (start, end) → değer haritası (en son dosyalanan kazanır)."""
    out = {}
    for x in facts:
        s_, e_, v = x.get("start"), x.get("end"), x.get("val")
        if not (s_ and e_) or v is None:
            continue
        k = (s_, e_)
        if k not in out or str(x.get("filed", "")) >= out[k][1]:
            out[k] = (float(v), str(x.get("filed", "")))
    return {k: v[0] for k, v in out.items()}


@_ttl_cache(86400, fail_ttl=1800)
def get_sec_quarterly(t):
    """SEC companyfacts → her kavram için tüm dönemler {metric: {(start, end): value}} — çeyrek tablosu
    engine.fiscal_quarters ile kurulur. Yalnızca 10-Q / 10-K veren şirketler."""
    out = {"src": "none", "series": {}}
    if not _HAS_REQ or not re.match(r"^[A-Z][A-Z0-9.\-]{0,9}$", str(t or "").upper()):
        return out
    cik = sec_cik(t)
    js = None
    if cik:
        try:
            js = _sec_get("https://data.sec.gov/api/xbrl/companyfacts/CIK%010d.json" % int(cik), timeout=40).json()
        except Exception:
            js = None
    if js is None:                            # v5.28: SEC'e ulaşılamadı → GitHub Action aynası → Alpha Vantage
        m = sec_mirror(t)
        if (m.get("q") or {}).get("src") == "real":
            q = sec_unpack(m["q"])
            q["mirror"] = m.get("t")
            q["via"] = "SEC 10-Q / 10-K (daily mirror)"
            return q
        try:
            av = get_av_quarterly(t)
        except Exception:
            av = {}
        if av.get("src") == "real":
            return av
        return out
    out.update(_sec_facts_pack(js, cik))
    return out


# v5.62 (Besitzer: mehr Historie, z. B. IREN): IFRS-Begriffe — ausländische Emittenten (20-F) melden unter „ifrs-full“.
#   Sie füllen nur Zeiträume, die unter US-GAAP fehlen (IREN: ältere Jahre als 20-F, ab FY2025 10-K).
_SEC_Q_IFRS = {
    "revenue": ["Revenue", "RevenueFromContractsWithCustomers"],
    "gross": ["GrossProfit"],
    "op_income": ["ProfitLossFromOperatingActivities"],
    "net_income": ["ProfitLoss", "ProfitLossAttributableToOwnersOfParent"],
    "eps": ["DilutedEarningsLossPerShare", "BasicAndDilutedEarningsLossPerShare", "BasicEarningsLossPerShare"],
    "ocf": ["CashFlowsFromUsedInOperatingActivities"],
    "capex": ["PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities",
              "PurchaseOfPropertyPlantAndEquipment"],
    "da": ["DepreciationAndAmortisationExpense",
           "DepreciationAmortisationAndImpairmentLossReversalOfImpairmentLossRecognisedInProfitOrLoss"],
    "dil_shares": ["AdjustedWeightedAverageShares", "WeightedAverageShares"],
}
_SEC_BS_IFRS = {"assets": ["Assets"], "equity": ["Equity", "EquityAttributableToOwnersOfParent"],
                "cash": ["CashAndCashEquivalents"], "ltd_nc": ["NoncurrentPortionOfNoncurrentBorrowings",
                                                               "LongtermBorrowings"],
                "ltd_c": ["CurrentPortionOfNoncurrentBorrowings", "CurrentBorrowings"]}


def _sec_metric_series(nodes_list, metric):
    """v5.62: alle Begriffe eines Kennzahl-Felds zusammenführen — der Begriff mit dem jüngsten Zeitraum ist die
    Grundlage, ältere Zeiträume aus anderen Begriffen füllen Lücken (Firmen wechseln den Begriff, z. B. „Revenues“ →
    „RevenueFromContractWithCustomer…“ 2018). Nur USD (EPS: USD/shares, Aktien: shares)."""
    def collect(any_unit):
        res = []
        for nodes, names in nodes_list:
            for nm in names:
                node = nodes.get(nm)
                if not node:
                    continue
                units = node.get("units") or {}
                if metric == "eps":
                    arr = units.get("USD/shares")
                elif metric == "dil_shares":
                    arr = units.get("shares")
                else:
                    arr = units.get("USD")
                if not arr and any_unit:
                    arr = next(iter(units.values()), None)
                if not arr:
                    continue
                per = _sec_periods(arr)
                if per:
                    res.append(per)
                    if any_unit:            # fremde Währung: nur ein Begriff, nichts mischen
                        return res
        return res
    pers = collect(False) or collect(True)
    if not pers:
        return None
    pers.sort(key=lambda p: max(e for _, e in p), reverse=True)
    best = dict(pers[0])
    for per in pers[1:]:
        for k, v in per.items():
            if k not in best:
                best[k] = v
    return best


def _sec_facts_pack(js, cik):
    """companyfacts JSON → {'src','series','bs','instant','latest','cik'} (get_sec_quarterly ve ayna için ortak)."""
    out = {"src": "none", "series": {}}
    facts = js.get("facts") or {}
    gaap = facts.get("us-gaap") or {}
    ifrs = facts.get("ifrs-full") or {}
    for metric, names in _SEC_Q_CONCEPTS.items():
        best = _sec_metric_series([(gaap, names), (ifrs, _SEC_Q_IFRS.get(metric) or [])], metric)
        if best:
            out["series"][metric] = best
    try:
        out["bs"] = _sec_instant_series(gaap)
        if ifrs:                              # v5.62: IFRS-Bilanz für Stichtage, die unter US-GAAP fehlen
            ib = _sec_instant_series({("ifrs:" + k): v for k, v in ifrs.items()},
                                     {m: ["ifrs:" + n for n in ns] for m, ns in _SEC_BS_IFRS.items()})
            for m, ser in ib.items():
                cur = out["bs"].setdefault(m, {})
                for e, v in ser.items():
                    cur.setdefault(e, v)
    except Exception:
        out["bs"] = out.get("bs") or {}
    # ---- v4.0: bilanço kalemleri (son değer) + kapak sayfasındaki hisse sayısı + son dosyalama
    inst = {}

    def _latest(node, unit="USD"):
        arr = ((node or {}).get("units") or {}).get(unit) or []
        arr = [x for x in arr if x.get("end") and x.get("val") is not None]
        if not arr:
            return None
        x = max(arr, key=lambda x: (str(x["end"]), str(x.get("filed", ""))))
        return {"val": float(x["val"]), "end": str(x["end"]), "form": str(x.get("form") or ""),
                "filed": str(x.get("filed") or "")}
    for k, names in _SEC_INSTANT.items():
        cands = [c for c in (_latest(gaap.get(nm)) for nm in names) if c]
        if cands:
            inst[k] = max(cands, key=lambda c: c["end"])
    dei = (js.get("facts") or {}).get("dei") or {}
    sh = _latest(dei.get("EntityCommonStockSharesOutstanding"), "shares")
    if sh:
        inst["shares_out"] = sh
    out["instant"] = inst
    try:
        rev_names = [nm for nm in _SEC_Q_CONCEPTS["revenue"] + _SEC_Q_CONCEPTS["net_income"] if gaap.get(nm)]
        allx = [x for nm in rev_names for x in ((gaap[nm].get("units") or {}).get("USD") or []) if x.get("filed")]
        if allx:
            x = max(allx, key=lambda x: (str(x.get("end")), str(x["filed"])))
            out["latest"] = {"form": str(x.get("form") or ""), "filed": str(x["filed"]), "end": str(x.get("end"))}
    except Exception:
        pass
    if out["series"].get("revenue") or out["series"].get("net_income"):
        out["src"] = "real"
        out["cik"] = cik
    return out


_AV_MAP = {"INCOME_STATEMENT": {"revenue": "totalRevenue", "gross": "grossProfit", "op_income": "operatingIncome",
                                 "net_income": "netIncome"},
           "CASH_FLOW": {"ocf": "operatingCashflow", "capex": "capitalExpenditures"},
           "EARNINGS": {"eps": "reportedEPS"}}
_AV_BS = {"assets": ("totalAssets",), "equity": ("totalShareholderEquity",),
          "cash": ("cashAndShortTermInvestments", "cashAndCashEquivalentsAtCarryingValue"),
          "debt": ("shortLongTermDebtTotal",)}


@_ttl_cache(604800, fail_ttl=3600)
def get_av_quarterly(t):
    """v5.28 — Alpha Vantage yedeği (yalnızca sahibin ücretsiz ALPHAVANTAGE_API_KEY'i varsa; 25 istek/gün, sembol başına
    4 istek, 7 gün önbellek): ~20 yıllık ÇEYREK gelir tablosu, nakit akışı, EPS ve bilanço — get_sec_quarterly ile
    aynı biçim ({metric: {(start, end): değer}}, bs {end: değer}). SEC'e ulaşılamadığında çeyrek tablosu dolsun."""
    out = {"src": "none", "series": {}, "bs": {}}
    key = alphavantage_key()
    if not key or not _HAS_REQ or not re.match(r"^[A-Z][A-Z0-9.\-]{0,9}$", str(t or "").upper()):
        return out

    def _get(fn):
        r = requests.get("https://www.alphavantage.co/query", params={"function": fn, "symbol": t, "apikey": key},
                         timeout=20)
        js = r.json() if r.status_code == 200 else {}
        return (js.get("quarterlyEarnings") if fn == "EARNINGS" else js.get("quarterlyReports")) or []

    def _f(x):
        v = _num(x) if x not in (None, "None", "") else None
        return None if v is None else float(v)
    for fn, mp in _AV_MAP.items():
        rows = _get(fn)
        if not rows and fn == "INCOME_STATEMENT":
            return out                         # kota doldu / sembol yok
        for row in rows:
            e = str(row.get("fiscalDateEnding") or "")[:10]
            if not e:
                continue
            st_ = str((pd.Timestamp(e) - pd.DateOffset(months=3) + pd.Timedelta(days=1)).date())
            for m, fld in mp.items():
                v = _f(row.get(fld))
                if v is not None:
                    out["series"].setdefault(m, {})[(st_, e)] = abs(v) if m == "capex" else v
    for row in _get("BALANCE_SHEET"):
        e = str(row.get("fiscalDateEnding") or "")[:10]
        for m, flds in _AV_BS.items():
            v = next((_f(row.get(x)) for x in flds if _f(row.get(x)) is not None), None)
            if e and v is not None:
                out["bs"].setdefault(m, {})[e] = v
    if out["series"].get("revenue") or out["series"].get("net_income"):
        out.update(src="real", via="Alpha Vantage")
    return out


@_ttl_cache(21600, fail_ttl=900)
def get_yf_quarterly_fin(t):
    """Yahoo çeyrek tabloları (son ~5 çeyrek): gelir tablosu + nakit akışı, {metric: {end: value}}."""
    out = {"src": "none", "series": {}}
    if not _HAS_YF:
        return out
    tk = yf.Ticker(t)
    maps = {"revenue": ("Total Revenue", "Operating Revenue"), "gross": ("Gross Profit",),
            "op_income": ("Operating Income", "EBIT"), "net_income": ("Net Income Common Stockholders", "Net Income"),
            "eps": ("Diluted EPS", "Basic EPS")}
    cmaps = {"ocf": ("Operating Cash Flow",), "capex": ("Capital Expenditure",)}
    bmaps = {"assets": ("Total Assets",), "equity": ("Stockholders Equity", "Common Stock Equity"),
             "debt": ("Total Debt",),
             "cash": ("Cash Cash Equivalents And Short Term Investments", "Cash And Cash Equivalents")}
    for attr, mp in (("quarterly_income_stmt", maps), ("quarterly_cashflow", cmaps),
                     ("quarterly_balance_sheet", bmaps)):
        try:
            df = getattr(tk, attr, None)
            if df is None or not hasattr(df, "empty") or df.empty:
                continue
            idx = {str(i).strip().lower(): i for i in df.index}
            for m, names in mp.items():
                row = next((df.loc[idx[n.lower()]] for n in names if n.lower() in idx), None)
                if row is None:
                    continue
                ser = {}
                for c in df.columns:
                    v = _num(row.get(c))
                    if v is not None:
                        ts = pd.Timestamp(c)
                        try:
                            ts = ts.tz_localize(None)
                        except (TypeError, AttributeError):
                            pass
                        ser[ts.normalize()] = float(abs(v) if m == "capex" else v)
                if ser:
                    out["series"][m] = ser
        except Exception:
            continue
    if out["series"]:
        out["src"] = "real"
    return out


# ======================================================================
# v4.0 — Bilanço (earnings) takvimi ve şirket bazında bilanço bilgisi
#   Kaynaklar: Nasdaq günlük bilanço takvimi (tarih, saat dilimi, EPS beklentisi, piyasa değeri),
#   Yahoo (takvim, earnings_dates, earnings_history, tahminler, çeyrek tablolar),
#   isteğe bağlı Finnhub (FINNHUB_API_KEY). Hiçbir alan üretilmez: kaynak vermiyorsa None.
# ======================================================================
US_TZ = "America/New_York"
_EARN_DAY = {}
_WHEN = {"time-pre-market": "bmo", "time-after-hours": "amc", "bmo": "bmo", "amc": "amc"}


def _f_or_none(v):
    f = _num_money(v) if not isinstance(v, (int, float)) else float(v)
    return None if f != f else float(f)


def us_today():
    return pd.Timestamp.now(tz=US_TZ).normalize().tz_localize(None)


def _nasdaq_earn_day(day):
    """Nasdaq bilanço takvimi — tek gün. Döner: [{sym, name, when, cap, eps_est, n, eps, surprise, fq,
    last_year_eps}] ya da None (alınamadı). Geçmiş günler 24 saat, bugün/gelecek 2 saat önbellekte."""
    day = str(pd.Timestamp(day).date())
    now = time.time()
    hit = _EARN_DAY.get(day)
    if hit is not None and now - hit[0] < hit[1]:
        return hit[2]
    rows = None
    if _HAS_REQ:
        try:
            r = requests.get("https://api.nasdaq.com/api/calendar/earnings", params={"date": day},
                             headers=_HEADERS, timeout=8)
            data = (r.json() or {}).get("data") or {}
            raw = data.get("rows")
            if raw is None and isinstance(data, dict) and "rows" in data:
                raw = []
            if raw is not None:
                rows = []
                for x in raw:
                    sym = str(x.get("symbol") or "").strip().upper()
                    if not sym or not re.match(r"^[A-Z][A-Z.\-]{0,6}$", sym):
                        continue
                    n = _f_or_none(x.get("noOfEsts"))
                    rows.append({"sym": sym, "name": str(x.get("name") or "").strip(),
                                 "when": _WHEN.get(str(x.get("time") or "").strip(), ""),
                                 "cap": _f_or_none(x.get("marketCap")), "eps_est": _f_or_none(x.get("epsForecast")),
                                 "n": int(n) if n is not None else None, "eps": _f_or_none(x.get("eps")),
                                 "surprise": _f_or_none(x.get("surprise")),
                                 "fq": str(x.get("fiscalQuarterEnding") or "").strip(),
                                 "last_year_eps": _f_or_none(x.get("lastYearEPS"))})
        except Exception:
            rows = None
    past = pd.Timestamp(day) < us_today()
    _EARN_DAY[day] = (now, (86400 if past else 7200) if rows is not None else 300, rows)
    if len(_EARN_DAY) > 400:
        for k in sorted(_EARN_DAY)[:150]:
            _EARN_DAY.pop(k, None)
    return rows


def _finnhub_earn(d0, d1):
    key = os.environ.get("FINNHUB_API_KEY") or os.environ.get("FINNHUB_KEY")
    if not key or not _HAS_REQ:
        return None
    try:
        r = requests.get("https://finnhub.io/api/v1/calendar/earnings",
                         params={"from": str(d0.date()), "to": str(d1.date()), "token": key}, timeout=12)
        out = {}
        for e in (r.json() or {}).get("earningsCalendar", []):
            if not e.get("symbol") or not e.get("date"):
                continue
            a, est = _num(e.get("epsActual")), _num(e.get("epsEstimate"))
            out.setdefault(e["date"], []).append(
                {"sym": str(e["symbol"]).upper(), "name": "", "when": _WHEN.get(str(e.get("hour") or ""), ""),
                 "cap": None, "eps_est": est, "n": None, "eps": a,
                 "surprise": ((a - est) / abs(est) * 100) if (a is not None and est) else None,
                 "fq": f'Q{e.get("quarter")} {e.get("year")}' if e.get("quarter") else "", "last_year_eps": None})
        return out
    except Exception:
        return None


def earnings_week_start(offset=0, now=None):
    """Gösterilecek haftanın pazartesisi. İçinde bulunulan hafta pazartesiden cuma akşamına kadar
    sabit kalır; cumartesi (ABD saatiyle) gelince bir sonraki haftaya geçer."""
    now = pd.Timestamp(now) if now is not None else pd.Timestamp.now(tz=US_TZ)
    day = now.normalize().tz_localize(None) if now.tzinfo is not None else now.normalize()
    wd = day.weekday()
    monday = day - pd.Timedelta(days=wd) if wd <= 4 else day + pd.Timedelta(days=7 - wd)
    return monday + pd.Timedelta(days=7 * int(offset))


def get_earnings_week(monday):
    """Haftanın 5 işlem günü: {'days': [{'date', 'bmo': [...], 'amc': [...], 'tbd': [...], 'ok'}], 'src'}.
    Satırlar piyasa değerine göre büyükten küçüğe."""
    monday = pd.Timestamp(monday).normalize()
    days = [monday + pd.Timedelta(days=i) for i in range(5)]
    res = _pmap(_nasdaq_earn_day, [str(d.date()) for d in days], workers=5)
    if all(r is None for r in res):
        fh = _finnhub_earn(days[0], days[-1])
        if fh is not None:
            res = [fh.get(str(d.date()), []) for d in days]
    out = []
    for d, rows in zip(days, res):
        slot = {"date": str(d.date()), "bmo": [], "amc": [], "tbd": [], "ok": rows is not None}
        for x in sorted(rows or [], key=lambda x: -(x["cap"] or 0)):
            slot[x["when"] or "tbd"].append(x)
        out.append(slot)
    return {"days": out, "src": "real" if any(s["ok"] for s in out) else "none"}


def _earn_scan(sym, days=12):
    """Önümüzdeki işlem günlerinde Nasdaq takviminde bu sembol var mı? → (tarih, satır) ya da (None, None)."""
    t0 = us_today()
    ds = [t0 + pd.Timedelta(days=i) for i in range(days + 1)]
    ds = [str(d.date()) for d in ds if d.weekday() < 5]
    for d, rows in zip(ds, _pmap(_nasdaq_earn_day, ds, workers=6)):
        for x in rows or []:
            if x["sym"] == sym:
                return d, x
    return None, None


def _yf_earn_dates(tk):
    """Yahoo earnings_dates → [{'date', 'when', 'est', 'eps', 'surprise'}] (yeni → eski)."""
    out = []
    try:
        df = tk.get_earnings_dates(limit=12) if hasattr(tk, "get_earnings_dates") else getattr(tk, "earnings_dates", None)
        if df is None or not hasattr(df, "iterrows") or df.empty:
            return out
        for ts, r in df.iterrows():
            ts = pd.Timestamp(ts)
            if ts.tzinfo is not None:
                ts = ts.tz_convert(US_TZ).tz_localize(None)
            hm = ts.hour + ts.minute / 60.0
            when = "bmo" if 0 < hm < 9.5 else "amc" if hm >= 16 else ""
            sp_ = _num(r.get("Surprise(%)"))
            out.append({"date": str(ts.date()), "when": when, "est": _num(r.get("EPS Estimate")),
                        "eps": _num(r.get("Reported EPS")), "surprise": sp_})
        out.sort(key=lambda x: x["date"], reverse=True)
    except Exception:
        return []
    return out


def earnings_verdict(eps, est):
    """Beat / Miss / In line (sent hassasiyetinde)."""
    if eps is None or est is None:
        return None
    d = float(eps) - float(est)
    if abs(d) < 0.005:
        return "In line"
    return "Beat" if d > 0 else "Miss"


def _earnings_info(t):
    out = {"sym": t, "src": "none", "next": None, "last": None, "sources": [],
           "checked": pd.Timestamp.now(tz=TZ).strftime("%b %d %H:%M")}
    if not _HAS_YF or not t or any(c in t for c in "=^") or t.endswith("-USD"):
        return out
    tk = yf.Ticker(t)
    try:
        qd = get_quarterly.__wrapped__(t)
    except Exception:
        qd = {"q": [], "est": {}, "next_date": None}
    qrows = [r for r in qd.get("q") or [] if r.get("eps") == r.get("eps")]
    today = us_today()
    ed = _yf_earn_dates(tk)
    if ed:
        out["sources"].append("Yahoo earnings dates")
    # ---- seyreltilmiş hisse sayısı: son çeyreğin net kârı ÷ seyreltilmiş EPS (raporlanan değerlerden)
    shares, ni_last, ni_map = None, None, {}
    try:
        qf = get_yf_quarterly_fin.__wrapped__(t)
        ni_map = (qf.get("series") or {}).get("net_income") or {}
        eps_map = (qf.get("series") or {}).get("eps") or {}
        for k in sorted(ni_map, reverse=True):
            e = eps_map.get(k)
            if e and abs(e) > 1e-6 and ni_map[k]:
                sh = ni_map[k] / e
                if sh > 0:
                    shares = sh
                    break
    except Exception:
        pass
    # ---- sıradaki bilanço
    nd, nrow = _earn_scan(t)
    cal = {}
    try:
        c = getattr(tk, "calendar", None)
        cal = c if isinstance(c, dict) else {}
    except Exception:
        cal = {}
    cal_dates = []
    try:
        raw = cal.get("Earnings Date") or []
        raw = raw if isinstance(raw, (list, tuple)) else [raw]
        cal_dates = sorted(str(pd.Timestamp(x).date()) for x in raw)
    except Exception:
        cal_dates = []
    nxt = None
    if nd:
        nxt = {"date": nd, "when": nrow["when"], "confirmed": True, "source": "Nasdaq earnings calendar",
               "eps_est": nrow.get("eps_est"), "n": nrow.get("n")}
        out["sources"].append("Nasdaq earnings calendar")
    else:
        fut = [d for d in cal_dates if pd.Timestamp(d) >= today]
        fut_ed = sorted(x["date"] for x in ed if pd.Timestamp(x["date"]) >= today and x["eps"] is None)
        d0 = fut[0] if fut else (fut_ed[0] if fut_ed else None)
        if d0:
            w = next((x["when"] for x in ed if x["date"] == d0), "")
            nxt = {"date": d0, "when": w, "confirmed": bool(fut) and len(cal_dates) == 1,
                   "source": "Yahoo Finance", "eps_est": None, "n": None}
            out["sources"].append("Yahoo calendar")
    if nxt:
        if not nxt["when"]:
            nxt["when"] = next((x["when"] for x in ed if x["date"] == nxt["date"]), "")
        est = (qd.get("est") or {}).get("0q") or {}
        ya = est.get("year_ago")
        eps_est = est.get("avg")
        if eps_est is None:
            eps_est = _num(cal.get("Earnings Average")) if cal else None
        if eps_est is None:
            eps_est = nxt.get("eps_est")
        rev_est = est.get("rev") or (_num(cal.get("Revenue Average")) if cal else None)
        nxt.update({"eps_est": eps_est, "eps_low": est.get("low"), "eps_high": est.get("high"),
                    "n": est.get("n") or nxt.get("n"), "year_ago_eps": ya, "rev_est": rev_est,
                    "ni_est": (eps_est * shares) if (eps_est is not None and shares) else None,
                    "days": int((pd.Timestamp(nxt["date"]) - today).days), "period": "", "period_end": None})
        out["next"] = nxt
    # ---- son açıklanan bilanço
    rep = next((x for x in ed if x["eps"] is not None), None)
    last = None
    if qrows:
        r = qrows[-1]
        last = {"period_end": str(pd.Timestamp(r["end"]).date()), "eps": float(r["eps"]),
                "eps_est": None if r.get("est") != r.get("est") else float(r["est"]),
                "surprise_pct": None if r.get("surprise") != r.get("surprise") else float(r["surprise"]),
                "rev": None if r.get("rev") != r.get("rev") else float(r["rev"]), "gaap": bool(r.get("gaap")),
                "date": None, "when": ""}
        prev = next((p for p in qrows[:-1] if abs((pd.Timestamp(r["end"]) - pd.Timestamp(p["end"])).days - 365) <= 25), None)
        if prev:
            if prev.get("eps") == prev.get("eps") and abs(prev["eps"]) > 1e-9:
                last["eps_yoy"] = (r["eps"] / prev["eps"] - 1) * 100 if prev["eps"] > 0 else None
            if last["rev"] is not None and prev.get("rev") == prev.get("rev") and prev["rev"]:
                last["rev_yoy"] = (last["rev"] / prev["rev"] - 1) * 100
        out["sources"].append("Yahoo earnings history")
        if rep and abs(rep["eps"] - last["eps"]) < 0.011:
            last["date"], last["when"] = rep["date"], rep["when"]
            if last["eps_est"] is None:
                last["eps_est"] = rep["est"]
        elif rep and pd.Timestamp(rep["date"]) > pd.Timestamp(last["period_end"]) + pd.Timedelta(days=100):
            # tablolar henüz güncellenmedi ama yeni çeyreğin EPS'i açıklandı
            last = {"period_end": rep["date"], "eps": rep["eps"], "eps_est": rep["est"],
                    "surprise_pct": rep["surprise"], "rev": None, "gaap": False, "date": rep["date"],
                    "when": rep["when"], "fresh": True}
    elif rep:
        last = {"period_end": rep["date"], "eps": rep["eps"], "eps_est": rep["est"], "surprise_pct": rep["surprise"],
                "rev": None, "gaap": False, "date": rep["date"], "when": rep["when"], "fresh": True}
    if last:
        if last.get("surprise_pct") is None and last.get("eps_est"):
            last["surprise_pct"] = (last["eps"] - last["eps_est"]) / abs(last["eps_est"]) * 100
        last["verdict"] = earnings_verdict(last["eps"], last.get("eps_est"))
        if not last.get("fresh"):
            k = next((k for k in ni_map if abs((pd.Timestamp(k) - pd.Timestamp(last["period_end"])).days) <= 25), None)
            last["ni"] = float(ni_map[k]) if k is not None else None
        if shares:
            last["ni_adj"] = last["eps"] * shares
            last["ni_est"] = last["eps_est"] * shares if last.get("eps_est") is not None else None
        if last.get("date"):
            try:
                h = get_history(t)
                if h is not None and len(h) > 5 and h.attrs.get("src") != "mock":
                    idx = h.index
                    rd = pd.Timestamp(last["date"])
                    base = h[idx <= rd] if last.get("when") == "amc" else h[idx < rd]
                    if len(base) and len(h[idx > base.index[-1]]):
                        last["reaction_pct"] = (float(h["Close"].iloc[-1]) / float(base["Close"].iloc[-1]) - 1) * 100
            except Exception:
                pass
        out["last"] = last
    # açıklanma günü geçti ama rakam henüz yok
    if out["next"] and out["next"]["days"] < 0:
        out["next"]["overdue"] = True
    if out["next"] or out["last"]:
        out["src"] = "real"
    return out


_EINFO = {}


def get_earnings_info(t):
    """Şirketin sıradaki bilanço tarihi + beklentiler ve son bilançonun beklentiyle karşılaştırması.
    Bilanço yakınken (±2 gün) 10 dakikada, bir hafta içindeyse saatte, değilse 6 saatte bir yenilenir."""
    now = time.time()
    hit = _EINFO.get(t)
    if hit is not None and now - hit[0] < hit[1]:
        return hit[2]
    try:
        val = _earnings_info(t)
    except Exception:
        val = {"sym": t, "src": "none", "next": None, "last": None, "sources": [], "checked": ""}
    ttl = 21600
    if val.get("src") != "real":
        ttl = 600
    else:
        nx, ls = val.get("next"), val.get("last")
        if nx and nx.get("days") is not None and nx["days"] <= 1:
            ttl = 600
        elif ls and ls.get("date") and (us_today() - pd.Timestamp(ls["date"])).days <= 2:
            ttl = 900
        elif nx and nx.get("days") is not None and nx["days"] <= 7:
            ttl = 3600
    _EINFO[t] = (now, ttl, val)
    if len(_EINFO) > 500:
        for k in list(_EINFO)[:150]:
            _EINFO.pop(k, None)
    return val


get_earnings_info.clear = _EINFO.clear


# ======================================================================
# v4.0 — Unusual Whales (kurumsal / dark pool işlemleri)
#   Ücretli API: Secrets'ta UNUSUAL_WHALES_TOKEN olmalı. Token yoksa hiçbir şey üretilmez ("none").
#   GET https://api.unusualwhales.com/api/darkpool/{ticker}   (Authorization: Bearer <token>)
# ======================================================================
_UW = {"err": "", "ok_at": None}


def uw_token():
    return os.environ.get("UNUSUAL_WHALES_TOKEN") or os.environ.get("UW_TOKEN") or ""


def uw_status():
    return {"on": bool(uw_token()), "err": _UW["err"], "ok_at": _UW["ok_at"]}


def _uw_get(path, params=None):
    tok = uw_token()
    if not tok or not _HAS_REQ:
        return None
    try:
        r = requests.get("https://api.unusualwhales.com" + path, params=params or {}, timeout=10,
                         headers={"Authorization": "Bearer " + tok, "Accept": "application/json",
                                  "User-Agent": "pulse-dashboard"})
        if r.status_code in (401, 403):
            _UW["err"] = f"Unusual Whales rejected the token (HTTP {r.status_code})"
            return None
        if r.status_code == 429:
            _UW["err"] = "Unusual Whales rate limit reached — retrying later"
            return None
        if r.status_code != 200:
            _UW["err"] = f"Unusual Whales answered HTTP {r.status_code}"
            return None
        _UW["err"], _UW["ok_at"] = "", time.time()
        return r.json()
    except Exception as ex:
        _UW["err"] = f"Unusual Whales not reachable ({type(ex).__name__})"
        return None


@_ttl_cache(900, fail_ttl=180)
def get_uw_darkpool(t, days=5, min_premium=250000):
    """Son işlem günlerinin büyük dark-pool / borsa dışı işlemleri.
    Döner: {'src': 'uw'|'none'|'error', 'err', 'prints': [...], 'levels': [...], 'by_day': {...}, 'total'}
      prints : {date, ts, price, size, premium, side}   side: buy (≥ en iyi satış), sell (≤ en iyi alış), mid
      levels : fiyat kümeleri — {price, premium, size, n, buy, sell}  (primi en yüksek 6)
      by_day : {'YYYY-MM-DD': {'premium', 'buy', 'sell', 'n'}}"""
    out = {"src": "none", "err": "", "prints": [], "levels": [], "by_day": {}, "total": 0.0}
    if not uw_token():
        return out
    d = us_today()
    dates = []
    while len(dates) < int(days):
        if d.weekday() < 5:
            dates.append(str(d.date()))
        d -= pd.Timedelta(days=1)

    def one(day):
        return _uw_get(f"/api/darkpool/{t}", {"date": day, "limit": 500, "min_premium": int(min_premium),
                                               "order_by": "premium", "cancellation_status": "hide_cancelled"})
    res = _pmap(one, dates, workers=3)
    if all(r is None for r in res):
        out.update({"src": "error", "err": _UW["err"] or "no answer"})
        return out
    prints = []
    for day, r in zip(dates, res):
        rows = (r or {}).get("data") if isinstance(r, dict) else None
        for x in rows or []:
            try:
                if x.get("canceled"):
                    continue
                price, size = float(x.get("price")), float(x.get("size") or 0)
                prem = float(x.get("premium") or price * size)
                ask, bid = _num(x.get("nbbo_ask")), _num(x.get("nbbo_bid"))
                side = "buy" if (ask and price >= ask) else "sell" if (bid and price <= bid) else "mid"
                prints.append({"date": day, "ts": str(x.get("executed_at") or ""), "price": price, "size": size,
                               "premium": prem, "side": side})
            except (TypeError, ValueError):
                continue
    if not prints:
        out["src"] = "uw"
        return out
    px = float(np.median([p["price"] for p in prints]))
    step = max(px * 0.0025, 0.01)
    lv, by_day = {}, {}
    for p_ in prints:
        k = round(p_["price"] / step)
        e = lv.setdefault(k, {"pp": 0.0, "premium": 0.0, "size": 0.0, "n": 0, "buy": 0.0, "sell": 0.0})
        e["pp"] += p_["price"] * p_["premium"]
        e["premium"] += p_["premium"]
        e["size"] += p_["size"]
        e["n"] += 1
        if p_["side"] in ("buy", "sell"):
            e[p_["side"]] += p_["premium"]
        dd = by_day.setdefault(p_["date"], {"premium": 0.0, "buy": 0.0, "sell": 0.0, "n": 0})
        dd["premium"] += p_["premium"]
        dd["n"] += 1
        if p_["side"] in ("buy", "sell"):
            dd[p_["side"]] += p_["premium"]
    levels = [{"price": e["pp"] / e["premium"], "premium": e["premium"], "size": e["size"], "n": e["n"],
               "buy": e["buy"], "sell": e["sell"]} for e in lv.values() if e["premium"] > 0]
    levels.sort(key=lambda e: -e["premium"])
    prints.sort(key=lambda p_: -p_["premium"])
    out.update({"src": "uw", "prints": prints[:60], "levels": levels[:6], "by_day": by_day,
                "total": float(sum(p_["premium"] for p_ in prints))})
    return out


# ======================================================================
# v4.0 — Topluluk duyarlılığı (Reddit · StockTwits · X)
#   Reddit    : finans alt-forumlarında arama (herkese açık JSON; REDDIT_CLIENT_ID/SECRET varsa OAuth)
#               + ApeWisdom'un Reddit anılma sayıları (hype)
#   StockTwits: sembol akışı — kullanıcıların kendi koyduğu Bullish/Bearish etiketi
#   X         : yalnızca X_BEARER_TOKEN varsa (X'in ücretsiz okuma API'si yok)
#   Metin puanı sözlük tabanlıdır (şeffaf, model yok). Hiçbir gönderi / sayı üretilmez.
# ======================================================================
SENT_SUBS = "wallstreetbets+stocks+investing+options+StockMarket+pennystocks+Daytrading+swingtrading"
_BULL_W = {"bull", "bullish", "buy", "buying", "bought", "long", "calls", "call", "moon", "mooning", "rocket",
           "breakout", "breaking", "rally", "rallying", "rip", "ripping", "squeeze", "undervalued", "cheap",
           "beat", "beats", "upgrade", "upgraded", "strong", "growth", "accumulate", "accumulating", "hold",
           "holding", "hodl", "dip", "btfd", "green", "up", "higher", "outperform", "winner", "gains", "gain",
           "profit", "bottomed", "oversold", "support", "loading", "adding", "added", "tendies", "ath", "soar",
           "soaring", "surge", "surging", "pump", "pumping", "yolo", "print", "printing", "upside", "raised"}
_BEAR_W = {"bear", "bearish", "sell", "selling", "sold", "short", "shorting", "puts", "put", "crash", "crashing",
           "dump", "dumping", "drop", "dropping", "tank", "tanking", "overvalued", "expensive", "bubble", "miss",
           "missed", "downgrade", "downgraded", "weak", "red", "down", "lower", "underperform", "loser", "loss",
           "losses", "bagholder", "bagholding", "bag", "rug", "rugpull", "overbought", "resistance", "dilution",
           "diluting", "offering", "bankrupt", "bankruptcy", "fraud", "scam", "plunge", "plunging", "collapse",
           "fall", "falling", "fell", "dead", "top", "topped", "downside", "cut", "warning", "lawsuit", "fade"}
_NEG_W = {"not", "no", "never", "dont", "don't", "isnt", "isn't", "wont", "won't", "cant", "can't", "without",
          "nobody", "stop", "avoid"}
_BULL_E = ("🚀", "📈", "🟢", "💎", "🐂", "🔥", "🌕", "💰")
_BEAR_E = ("📉", "🔻", "🩸", "🐻", "💀", "🤡", "🔴", "⚰")


def text_sentiment(text):
    """Metnin duyarlılığı: −1 … +1 (sözlük + olumsuzlama + emoji). 0 = belirsiz / nötr."""
    txt = str(text or "")
    low = txt.lower()
    toks = re.findall(r"[a-z']+", low)
    b = s = 0.0
    for i, w in enumerate(toks):
        v = 1 if w in _BULL_W else -1 if w in _BEAR_W else 0
        if not v:
            continue
        if any(x in _NEG_W for x in toks[max(0, i - 2):i]):
            v = -v
        if v > 0:
            b += 1
        else:
            s += 1
    b += sum(min(3, txt.count(e)) for e in _BULL_E) * 0.7
    s += sum(min(3, txt.count(e)) for e in _BEAR_E) * 0.7
    if b + s == 0:
        return 0.0
    return float((b - s) / (b + s))


def _mentions(t, name, text):
    """Gönderi gerçekten bu hisseden mi söz ediyor? ($TICKER, büyük harfle TICKER ya da şirket adı)."""
    if not text:
        return False
    if re.search(r"\$" + re.escape(t) + r"\b", text, re.I):
        return True
    if len(t) >= 3 and re.search(r"(?<![A-Za-z])" + re.escape(t) + r"(?![A-Za-z])", text):
        return True
    for al in _ALIAS.get(str(t).upper(), ()):        # v5.71: Marken-/Kurznamen (Google für Alphabet …)
        if re.search(r"\b" + re.escape(al) + r"\b", text, re.I):
            return True
    first = re.sub(r"[^A-Za-z ]", "", str(name or "")).split()
    key = first[0] if first else ""
    return len(key) >= 4 and key.lower() not in ("the", "inc", "corp", "group", "holdings") and \
        re.search(r"\b" + re.escape(key) + r"\b", text, re.I) is not None


# v5.71 (Besitzer): im Stock Brief nur Meldungen / Beiträge, die wirklich dieses Unternehmen betreffen
_ALIAS = {"GOOGL": ("Google", "YouTube", "Waymo"), "GOOG": ("Google", "YouTube", "Waymo"),
          "META": ("Facebook", "Instagram", "WhatsApp"), "BRK-B": ("Berkshire",), "BRK-A": ("Berkshire",),
          "TSM": ("TSMC",), "BABA": ("Alibaba",), "AMZN": ("AWS",), "MSFT": ("Azure",), "NVDA": ("Nvidia",)}
_MKT_WRAP = re.compile(r"^\W*(stock market today|stocks? to watch|stocks making|stock movers|dow( jones)?\b|s&p 500\b|"
                       r"nasdaq (composite|futures|100)\b|wall street\b|(stock )?futures\b|market (wrap|update|movers)|"
                       r"morning (brief|bid|movers)|pre-?market\b|after-?hours movers|top (gainers|losers|movers)|"
                       r"biggest (stock )?movers|midday movers|these \d+|\d+ (stocks|top stocks)|why the stock market|"
                       r"markets? (today|live)|weekly (market )?recap)", re.I)
_IDX_TAGS = {"SPY", "QQQ", "IWM", "DIA", "SPX", "NDX", "VIX", "ES_F", "NQ_F", "YM_F", "RTY_F", "TQQQ", "SQQQ", "SPXL",
             "SPXS", "UVXY", "VXX", "SOXL", "SOXS", "SMH", "XLK", "XLF", "ARKK", "BTC.X", "ETH.X"}
_CASHTAG = re.compile(r"\$([A-Za-z]{1,6}(?:[._][A-Za-z]{1,2})?)\b")


def is_focused(t, name, text, social=False):
    """Meldung / Beitrag wirklich über dieses Unternehmen? Es muss genannt sein (Ticker, $Ticker, Name, Marke) und
    der Text darf kein Marktbericht sein. Beiträge (social=True) fallen zusätzlich weg, wenn sie fremde Index-Ticker
    ($SPY, $QQQ …) oder zwei und mehr andere $Ticker mischen — das sind allgemeine Markt-/Watchlist-Posts."""
    text = str(text or "")
    if not _mentions(t, name, text) or _MKT_WRAP.search(text[:90]):
        return False
    if social:
        base = str(t).upper()
        others = {x.upper() for x in _CASHTAG.findall(text)} - {base, base.replace("-", "."), base.replace("-", "_")}
        if (others & _IDX_TAGS) or len(others) >= 2:
            return False
    return True


_RTOK = {"tok": None, "exp": 0.0}


def _reddit_token():
    cid, sec = os.environ.get("REDDIT_CLIENT_ID"), os.environ.get("REDDIT_CLIENT_SECRET")
    if not (cid and sec and _HAS_REQ):
        return None
    if _RTOK["tok"] and time.time() < _RTOK["exp"]:
        return _RTOK["tok"]
    try:
        r = requests.post("https://www.reddit.com/api/v1/access_token", auth=(cid, sec),
                          data={"grant_type": "client_credentials"},
                          headers={"User-Agent": "pulse-dashboard/4.0"}, timeout=8)
        j = r.json()
        _RTOK["tok"], _RTOK["exp"] = j.get("access_token"), time.time() + float(j.get("expires_in", 3000)) - 120
        return _RTOK["tok"]
    except Exception:
        return None


def _reddit_posts(t, name):
    """(gönderiler | None, hata). Gönderi: {title, text, score, comments, ts, url, sub}."""
    if not _HAS_REQ:
        return None, "offline"
    if not _gate_ok("reddit"):
        return None, _gate_msg("reddit", "Reddit not available")
    q = f'"${t}" OR "{t}"' if len(t) >= 3 else f'"${t}"'
    params = {"q": q, "restrict_sr": 1, "sort": "new", "t": "week", "limit": 100, "raw_json": 1}
    tok = _reddit_token()
    try:
        if tok:
            r = requests.get(f"https://oauth.reddit.com/r/{SENT_SUBS}/search", params=params, timeout=10,
                             headers={"Authorization": "Bearer " + tok, "User-Agent": "pulse-dashboard/4.0"})
        else:
            r = requests.get(f"https://www.reddit.com/r/{SENT_SUBS}/search.json", params=params, timeout=10,
                             headers={"User-Agent": "pulse-dashboard/4.0 (market dashboard)"})
        if r.status_code != 200:
            _gate_fail("reddit")
            return None, _gate_msg("reddit", f"Reddit answered HTTP {r.status_code}" + (
                "" if tok else " — Reddit often blocks cloud servers without an app key"))
        out = []
        for ch_ in ((r.json() or {}).get("data") or {}).get("children") or []:
            x = ch_.get("data") or {}
            title, body = str(x.get("title") or ""), str(x.get("selftext") or "")[:1500]
            if not _mentions(t, name, title + " " + body):
                continue
            out.append({"title": title, "text": body, "score": float(x.get("score") or 0),
                        "comments": float(x.get("num_comments") or 0), "ts": float(x.get("created_utc") or 0),
                        "url": "https://www.reddit.com" + str(x.get("permalink") or ""),
                        "sub": str(x.get("subreddit") or "")})
        _gate_ok_reset("reddit")
        return out, ""
    except Exception as ex:
        _gate_fail("reddit")
        return None, _gate_msg("reddit", f"Reddit not reachable ({type(ex).__name__})")


@_ttl_cache(600, fail_ttl=180)
def get_reddit_trending():
    """ApeWisdom: Reddit'te en çok anılan hisseler → {ticker: {rank, mentions, upvotes, rank_prev, mentions_prev}}."""
    if not _HAS_REQ:
        return {"map": {}, "src": "none"}

    def page(n):
        try:
            r = requests.get(f"https://apewisdom.io/api/v1.0/filter/all-stocks/page/{n}", timeout=8,
                             headers={"User-Agent": "pulse-dashboard/4.0"})
            return (r.json() or {}).get("results") or []
        except Exception:
            return None
    out = {}
    for rows in _pmap(page, [1, 2, 3], workers=3):
        for x in rows or []:
            tk_ = str(x.get("ticker") or "").upper()
            if not tk_:
                continue
            f = lambda k: _num(x.get(k))
            out[tk_] = {"rank": f("rank"), "mentions": f("mentions"), "upvotes": f("upvotes"),
                        "rank_prev": f("rank_24h_ago"), "mentions_prev": f("mentions_24h_ago")}
    return {"map": out, "src": "real" if out else "none"}


def _stocktwits(t):
    if not _HAS_REQ:
        return None, "offline", None
    if not _gate_ok("stocktwits"):
        return None, _gate_msg("stocktwits", "StockTwits not available"), None
    try:
        r = requests.get(f"https://api.stocktwits.com/api/2/streams/symbol/{t}.json", timeout=8,
                         headers={"User-Agent": _HEADERS.get("User-Agent", "Mozilla/5.0"), "Accept": "application/json"})
        if r.status_code != 200:
            _gate_fail("stocktwits")
            return None, _gate_msg("stocktwits", f"StockTwits answered HTTP {r.status_code}"), None
        j = r.json() or {}
        out = []
        for m in j.get("messages") or []:
            lab = (((m.get("entities") or {}).get("sentiment")) or {}).get("basic")
            try:
                ts = pd.Timestamp(m.get("created_at")).timestamp()
            except Exception:
                ts = 0.0
            out.append({"title": str(m.get("body") or "")[:400], "text": "", "label": lab,
                        "score": float(((m.get("likes") or {}).get("total")) or 0), "comments": 0.0, "ts": ts,
                        "url": f"https://stocktwits.com/message/{m.get('id')}" if m.get("id") else "", "sub": ""})
        _gate_ok_reset("stocktwits")
        return out, "", _num((j.get("symbol") or {}).get("watchlist_count"))
    except Exception as ex:
        _gate_fail("stocktwits")
        return None, _gate_msg("stocktwits", f"StockTwits not reachable ({type(ex).__name__})"), None


def x_token():
    return os.environ.get("X_BEARER_TOKEN") or os.environ.get("TWITTER_BEARER_TOKEN") or ""


# --- kaynak erişimi: bir kaynak hata verirse artan aralıklarla yeniden denenir (hiç vazgeçilmez) ---
_GATE = {}
GATE_MIN, GATE_MAX = 300, 3600


def _gate_ok(key):
    g = _GATE.get(key)
    return not g or time.time() >= g["next"]


def _gate_fail(key):
    g = _GATE.setdefault(key, {"wait": GATE_MIN, "next": 0.0, "fails": 0})
    g["fails"] += 1
    g["next"] = time.time() + g["wait"]
    g["wait"] = min(GATE_MAX, g["wait"] * 2)


def _gate_ok_reset(key):
    _GATE.pop(key, None)


def _gate_msg(key, err):
    g = _GATE.get(key)
    if not g:
        return err
    mins = max(1, int((g["next"] - time.time()) / 60 + 0.5))
    return f"{err} — retrying in {mins} min" if g["next"] > time.time() else f"{err} — retrying now"


def _x_posts(t):
    """X (Twitter) resmî API'si. Anahtar yoksa (None, 'not connected'); hata varsa geri çekilme uygulanır."""
    tok = x_token()
    if not tok or not _HAS_REQ:
        return None, "not connected"
    if not _gate_ok("x"):
        return None, _gate_msg("x", "X not available")
    try:
        r = requests.get("https://api.twitter.com/2/tweets/search/recent", timeout=10,
                         headers={"Authorization": "Bearer " + tok},
                         params={"query": f'("${t}" OR #{t}) lang:en -is:retweet', "max_results": 100,
                                 "tweet.fields": "created_at,public_metrics"})
        if r.status_code != 200:
            _gate_fail("x")
            why = {401: "the X token was rejected", 403: "this X plan has no search access",
                   429: "X rate limit reached"}.get(r.status_code, f"X answered HTTP {r.status_code}")
            return None, _gate_msg("x", why)
        out = []
        for x in (r.json() or {}).get("data") or []:
            pm = x.get("public_metrics") or {}
            try:
                ts = pd.Timestamp(x.get("created_at")).timestamp()
            except Exception:
                ts = 0.0
            out.append({"title": str(x.get("text") or "")[:400], "text": "", "ts": ts, "sub": "",
                        "score": float(pm.get("like_count") or 0) + 2 * float(pm.get("retweet_count") or 0),
                        "comments": float(pm.get("reply_count") or 0),
                        "url": f"https://x.com/i/web/status/{x.get('id')}"})
        _gate_ok_reset("x")
        return out, ""
    except Exception as ex:
        _gate_fail("x")
        return None, _gate_msg("x", f"X not reachable ({type(ex).__name__})")


def finnhub_key():
    return os.environ.get("FINNHUB_API_KEY") or os.environ.get("FINNHUB_KEY") or ""


def _finnhub_social(t, days=7):
    """Finnhub Social Sentiment: X (Twitter) ve Reddit için anılma ve olumlu / olumsuz sayıları.
    X'in kendi API'si kapalıyken X duyarlılığına ulaşmanın ikinci yolu.
    Döner: ({'twitter': {...}, 'reddit': {...}} | None, hata)."""
    key = finnhub_key()
    if not key or not _HAS_REQ:
        return None, "not connected"
    if not _gate_ok("finnhub"):
        return None, _gate_msg("finnhub", "Finnhub not available")
    now_utc = pd.Timestamp.now(tz="UTC").tz_localize(None)
    t0 = (now_utc - pd.Timedelta(days=int(days))).strftime("%Y-%m-%d")
    t1 = now_utc.strftime("%Y-%m-%d")
    try:
        r = requests.get("https://finnhub.io/api/v1/stock/social-sentiment", timeout=10,
                         params={"symbol": t, "from": t0, "to": t1, "token": key})
        if r.status_code != 200:
            _gate_fail("finnhub")
            why = {401: "the Finnhub key was rejected", 403: "social sentiment needs a paid Finnhub plan",
                   429: "Finnhub rate limit reached"}.get(r.status_code, f"Finnhub answered HTTP {r.status_code}")
            return None, _gate_msg("finnhub", why)
        j = r.json() or {}
        out = {}
        for plat in ("twitter", "reddit"):
            rows = j.get(plat) or []
            pos = neg = men = 0.0
            last24 = 0.0
            cut = now_utc - pd.Timedelta(hours=24)
            for x in rows:
                p_, n_ = _num(x.get("positiveMention")), _num(x.get("negativeMention"))
                m_ = _num(x.get("mention"))
                if p_ is None and n_ is None and m_ is None:
                    continue
                pos += p_ or 0.0
                neg += n_ or 0.0
                men += m_ or ((p_ or 0.0) + (n_ or 0.0))
                try:
                    at = pd.Timestamp(x.get("atTime"))
                    at = at.tz_convert("UTC").tz_localize(None) if at.tzinfo is not None else at
                    if at >= cut:
                        last24 += m_ or 0.0
                except Exception:
                    pass
            if men > 0:
                out[plat] = {"mentions": men, "pos": pos, "neg": neg, "last24h": last24,
                             "score": ((pos - neg) / (pos + neg) * 100) if (pos + neg) > 0 else 0.0}
        _gate_ok_reset("finnhub")
        return out, ("" if out else "no social data for this symbol")
    except Exception as ex:
        _gate_fail("finnhub")
        return None, _gate_msg("finnhub", f"Finnhub not reachable ({type(ex).__name__})")


def _score_posts(posts):
    """Gönderiler → {'n','bull','bear','neutral','score'} (beğeni/yorumla ağırlıklı, −100 … +100)."""
    b = s = n0 = 0
    wsum = acc = 0.0
    for p_ in posts:
        lab = p_.get("label")
        v = 1.0 if lab == "Bullish" else -1.0 if lab == "Bearish" else text_sentiment(p_["title"] + " " + p_.get("text", ""))
        sgn = 1 if v > 0.15 else -1 if v < -0.15 else 0
        p_["sent"] = sgn
        w = 1.0 + np.log10(1.0 + max(0.0, p_.get("score", 0.0)) + max(0.0, p_.get("comments", 0.0)))
        wsum += w
        acc += w * sgn
        if sgn > 0:
            b += 1
        elif sgn < 0:
            s += 1
        else:
            n0 += 1
    return {"n": len(posts), "bull": b, "bear": s, "neutral": n0,
            "score": float(acc / wsum * 100) if wsum else 0.0}


def sentiment_label(score, n):
    if n < 5:
        return "Not enough posts"
    return "Bullish" if score >= 20 else "Bearish" if score <= -20 else "Neutral"


def hype_level(h):
    m, prev, rank = h.get("mentions"), h.get("mentions_prev"), h.get("rank")
    if m is None:
        return "Unknown"
    ratio = (m / prev) if prev else None
    if (rank is not None and rank <= 10) or (ratio is not None and ratio >= 3 and m >= 50):
        return "Extreme"
    if (rank is not None and rank <= 30) or (ratio is not None and ratio >= 1.6 and m >= 20):
        return "Elevated"
    return "Normal" if m >= 5 else "Low"


_SENT, _SENT_HIST = {}, {}


def _social_sentiment(t):
    """Topluluk duyarlılığı: Reddit · StockTwits · X (resmî API) · Finnhub Social Sentiment (X ve Reddit
    sayıları — X'in kendi API'si kapalıyken ikinci yol). Erişilemeyen kaynak bırakılmaz, artan aralıklarla
    yeniden denenir ve kalan kaynaklarla devam edilir."""
    name = company_name(t)
    # v5.72: die Quellen gleichzeitig abfragen (vorher nacheinander — eine langsame Quelle hielt alles auf)
    jobs = [lambda: _reddit_posts(t, name), lambda: _stocktwits(t), lambda: _x_posts(t), lambda: _finnhub_social(t),
            get_reddit_trending]
    res = _pmap(lambda f: _safe_call(f), jobs, workers=5)
    (red, red_err), (stw, stw_err, watchers), (xp, x_err), (fh, fh_err) = (
        res[0] or (None, "no answer"), res[1] or (None, "no answer", None), res[2] or (None, "no answer"),
        res[3] or (None, "no answer"))
    tr_ = res[4] or {}
    # v4.2: X API kapalı / kısıtlıysa X gönderileri web araması ile süzülür
    xw, xw_err = _x_web(t, name) if xp is None else (None, "")
    ape = (tr_.get("map") or {}).get(t)
    now = time.time()
    src = {}
    total_w = total = 0.0
    n_all = bull = bear = neu = 0
    top = []
    feeds = [("reddit", "Reddit", red, red_err), ("stocktwits", "StockTwits", stw, stw_err),
             ("x", "X (Twitter)", xp, x_err)]
    if xp is None:
        feeds.append(("x_web", "X via web search", xw, xw_err))
    for key, label, posts, err in feeds:
        if posts is None:
            src[key] = {"name": label, "ok": False, "err": err, "n": 0, "kind": "posts"}
            continue
        sc = _score_posts(posts)
        rec = [p_["ts"] for p_ in posts if 0 < now - p_["ts"] <= 86400]
        d24 = len(rec)
        # mesaj hızı (saatte): son 24 saatteki gönderiler / en eskisinin yaşı (API sınırlı sayıda döndürür)
        rate = (d24 / max(0.25, (now - min(rec)) / 3600.0)) if d24 >= 5 else None
        src[key] = {"name": label, "ok": True, "err": "", **sc, "last24h": d24, "kind": "posts",
                    "rate_h": round(rate, 1) if rate is not None else None}
        w = min(sc["n"], 60)
        total_w += w
        total += w * sc["score"]
        n_all += sc["n"]
        bull += sc["bull"]
        bear += sc["bear"]
        neu += sc["neutral"]
        for p_ in posts:
            if not is_focused(t, name or t, p_["title"], social=True):
                continue                    # v5.71: nur Beiträge über dieses Unternehmen (kein $SPY-/Watchlist-Mix)
            top.append({"src": label, "title": p_["title"][:160], "url": p_["url"], "sent": p_["sent"],
                        "eng": p_.get("score", 0) + p_.get("comments", 0), "ts": p_["ts"], "sub": p_.get("sub", "")})
    # ---- Finnhub: hazır sayımlar (gönderi metni yok). X doğrudan gelmiyorsa X boşluğunu bu doldurur.
    fh_used = []
    for plat, label in (("twitter", "X via Finnhub"), ("reddit", "Reddit via Finnhub")):
        key = "fh_" + plat
        if fh is None:
            if plat == "twitter":          # ikinci yol olarak her zaman göster, Reddit'i yalnızca gerekirse
                src[key] = {"name": label, "ok": False, "err": fh_err, "n": 0, "kind": "counts"}
            continue
        agg = fh.get(plat)
        same = src.get({"twitter": "x", "reddit": "reddit"}[plat], {})
        if not agg:
            if plat == "twitter" and not same.get("ok"):
                src[key] = {"name": label, "ok": False, "err": fh_err or "no posts counted", "n": 0,
                            "kind": "counts"}
            continue
        if same.get("ok") and same.get("n", 0) >= 5:
            continue                        # aynı platform zaten gönderilerle ölçüldü
        n_ = int(agg["mentions"])
        src[key] = {"name": label, "ok": True, "err": "", "n": n_, "score": round(agg["score"], 1),
                    "bull": int(agg["pos"]), "bear": int(agg["neg"]),
                    "neutral": max(0, n_ - int(agg["pos"]) - int(agg["neg"])),
                    "last24h": int(agg["last24h"]), "kind": "counts"}
        w = min(n_, 60) * 0.6              # hazır sayımlar gönderilerden biraz daha az ağırlıklı
        total_w += w
        total += w * agg["score"]
        n_all += n_
        bull += int(agg["pos"])
        bear += int(agg["neg"])
        fh_used.append(plat)
    score = total / total_w if total_w else 0.0
    hype = {"mentions": (ape or {}).get("mentions"), "mentions_prev": (ape or {}).get("mentions_prev"),
            "rank": (ape or {}).get("rank"), "rank_prev": (ape or {}).get("rank_prev"),
            "upvotes": (ape or {}).get("upvotes"), "watchers": watchers,
            "tracked": tr_.get("src") == "real"}
    if (fh or {}).get("twitter"):
        hype["x_mentions"] = fh["twitter"]["mentions"]
        hype["x_last24h"] = fh["twitter"]["last24h"]
    if hype["mentions"] is None and hype["tracked"]:
        hype["mentions"] = 0.0            # liste alındı ama hisse ilk 300'de değil → az anılıyor
    if hype["mentions"] is not None and hype["mentions_prev"]:
        hype["change_pct"] = (hype["mentions"] / hype["mentions_prev"] - 1) * 100
    hype["level"] = hype_level(hype)
    top.sort(key=lambda p_: (-(now - p_["ts"] <= 3 * 86400), -p_["eng"]))
    ok_any = any(v.get("ok") for v in src.values()) or hype["tracked"]
    out = {"sym": t, "src": "real" if ok_any else "none", "score": round(score, 1), "n": n_all,
           "label": sentiment_label(score, n_all), "bull": bull, "bear": bear, "neutral": neu,
           "sources": src, "hype": hype, "top": top[:15], "fh": fh_used,
           "checked": pd.Timestamp.now(tz=TZ).strftime("%H:%M")}
    if ok_any and n_all >= 5:
        hist = _SENT_HIST.setdefault(t, [])
        if not hist or now - hist[-1][0] > 540:
            hist.append((now, out["score"]))
            del hist[:-144]
    out["hist"] = [(a_, b_) for a_, b_ in _SENT_HIST.get(t, [])]
    return out


def get_sentiment(t):
    """Topluluk duyarlılığı — 10 dakikada bir yenilenir (sayfa açıkken sürekli tarama)."""
    now = time.time()
    hit = _SENT.get(t)
    if hit is not None and now - hit[0] < hit[1]:
        return hit[2]

    def cached():
        h = _SENT.get(t)
        return h[2] if h is not None and time.time() - h[0] < h[1] else None
    return _sflight(("sent", t), lambda: _sentiment_fetch(t), cached)


def _sentiment_fetch(t):
    now = time.time()
    try:
        val = _social_sentiment(t)
    except Exception:
        val = {"sym": t, "src": "none", "score": 0.0, "n": 0, "label": "Not enough posts", "bull": 0, "bear": 0,
               "neutral": 0, "sources": {}, "hype": {"level": "Unknown"}, "top": [], "checked": "", "hist": []}
    _SENT[t] = (now, 600 if val.get("src") == "real" else 180, val)
    if len(_SENT) > 300:
        for k in list(_SENT)[:100]:
            _SENT.pop(k, None)
    return val


def sentiment_reset():
    """Önbelleği ve yeniden deneme sayaçlarını sıfırlar (testler ve elle yenileme)."""
    _SENT.clear()
    _GATE.clear()


get_sentiment.clear = sentiment_reset


# ======================================================================
# v4.2 — Haber nabzı · birleşik piyasa duyarlılığı · hype göstergesi
#   Haber (sürekli tarama, 10 dk): Google News (şirket araması, son 7 gün → akış hızı = "Google News trend"),
#   Yahoo Finance RSS, Seeking Alpha RSS (analiz / blog), Nasdaq RSS, Finnhub şirket haberleri (FINNHUB_API_KEY),
#   Alpha Vantage NEWS_SENTIMENT (ALPHAVANTAGE_API_KEY, hazır haber skorları), Brave Search haber araması
#   (BRAVE_SEARCH_KEY) ve SEC EDGAR 8-K / 6-K (şirketin resmî bildirimleri).
#   X: resmî API kısıtlıysa Brave web araması x.com gönderilerini süzer (aynı anahtar).
#   Topluluk toplayıcıları: ApeWisdom (Reddit + 4chan sayımları), Tradestie (r/wallstreetbets top-50 + duyarlılık),
#   StockTwits trend listesi, Finnhub Social Sentiment (v4.1).
#   Her kaynak bağımsızdır: hata veren kaynak artan aralıklarla yeniden denenir, kalanlarla devam edilir.
# ======================================================================
_SA_RSS = "https://seekingalpha.com/api/sa/combined/{t}.xml"
_NQ_RSS = "https://www.nasdaq.com/feed/rssoutbound"
_BRAVE_NEWS = "https://api.search.brave.com/res/v1/news/search"
_BRAVE_WEB = "https://api.search.brave.com/res/v1/web/search"
NEWS_PR_RE = re.compile(r"business\s?wire|pr\s?newswire|globe\s?newswire|accesswire|newsfile|ein presswire|"
                        r"cision|press release", re.I)
NEWS_BLOG_RE = re.compile(r"seeking\s?alpha|motley fool|fool\.com|zacks|investorplace|tipranks|simply wall|gurufocus|"
                          r"24/7 wall|247wallst|marketbeat|validea|insider\s?monkey|barchart|stocktwits|"
                          r"benzinga pro|the street pro|substack|medium\.com", re.I)
NEWS_TYPES = ("News", "Press release", "Blog / analysis", "Filing")
NEWS_TYPE_W = {"News": 1.0, "Press release": 0.7, "Blog / analysis": 0.8, "Filing": 0.9}
# başlık ifadeleri (ağırlıklı) — tek kelimelik sözlükten daha isabetli
_NEWS_BULL = [(r"\bbeats?\b.{0,40}\b(estimates|expectations|forecasts?|consensus)|\btops? (estimates|expectations|"
               r"forecasts?)|better[- ]than[- ]expected", 2.0),
              (r"\b(raises?|lifts?|boosts?|hikes?|ups) (its |full[- ]year |annual |fy\d* )?(guidance|outlook|"
               r"forecast)|guidance (raised|above)", 2.0),
              (r"\bupgrade[sd]?\b|raised to (buy|outperform|overweight)", 1.6),
              (r"\b(raises?|lifts?|boosts?|hikes?) (its )?(price )?target|price target (raised|increased|lifted)", 1.4),
              (r"buyback|share repurchase|repurchase program|dividend (increase|hike)|raises? (its )?dividend", 1.2),
              (r"\brecord (revenue|sales|quarter|profit|results|high)|all[- ]time high", 1.3),
              (r"\b(wins?|awarded|secures?|lands?)\b.{0,30}\b(contract|order|deal)|strategic (partnership|deal|"
               r"agreement)|partners? with|collaboration", 0.9),
              (r"\bfda (approval|approves|clears|grants)|receives? approval", 1.5),
              (r"\b(surg|soar|jump|rall|climb|rebound|spike)\w*", 1.0),
              (r"\bstrong (demand|growth|results|quarter|sales)|accelerat\w*", 1.0),
              (r"\b(buy|outperform|overweight) rating|initiat\w* (at|with) (buy|outperform|overweight)", 1.2)]
_NEWS_BEAR = [(r"\bmiss(es|ed)?\b.{0,40}\b(estimates|expectations|forecasts?|consensus)|worse[- ]than[- ]expected|"
               r"falls? short", 2.0),
              (r"\b(cuts?|lowers?|slashes?|reduces?|withdraws?|trims?) (its |full[- ]year |annual |fy\d* )?(guidance|"
               r"outlook|forecast)|weak (guidance|outlook|forecast)", 2.0),
              (r"\bdowngrade[sd]?\b|cut to (sell|underperform|underweight|neutral|hold)", 1.6),
              (r"\b(cuts?|lowers?|slashes?|trims?) (its )?(price )?target|price target (cut|lowered|reduced)", 1.4),
              (r"lawsuit|\bsued\b|class action|investigation|\bprobe\b|subpoena|antitrust|\bfined?\b|penalt", 1.3),
              (r"\brecall|\bhalt(s|ed)?\b|suspend|\bdelay", 1.0),
              (r"layoffs?|job cuts|restructuring|impairment|write[- ]?down", 1.1),
              (r"\b(plung|tumbl|slump|sink|sank|crash|plummet|slid|tank)\w*|sell[- ]?off|\bdrops?\b|\bfalls?\b|\bfell\b",
               1.0),
              (r"short seller|short report|\bfraud|accounting (issue|irregular)|restat(e|ement)", 1.8),
              (r"(stock|share|equity|secondary) offering|dilut|convertible (notes|offering)", 1.1),
              (r"bankrupt|chapter 11|\bdefault|going concern|delist", 2.0),
              (r"\b(sell|underperform|underweight) rating", 1.2)]
_NEWS_BULL_C = [(re.compile(p, re.I), w) for p, w in _NEWS_BULL]
_NEWS_BEAR_C = [(re.compile(p, re.I), w) for p, w in _NEWS_BEAR]
# 8-K maddeleri → (açıklama, duyarlılık)
SEC_8K_ITEMS = {"1.01": ("Material agreement", 0.3), "1.02": ("Agreement terminated", -0.4),
                "1.03": ("Bankruptcy", -1.0), "1.05": ("Cybersecurity incident", -0.6),
                "2.01": ("Acquisition / disposal completed", 0.1), "2.02": ("Results of operations", 0.0),
                "2.03": ("New debt obligation", -0.2), "2.05": ("Restructuring / exit costs", -0.5),
                "2.06": ("Impairment", -0.6), "3.01": ("Listing standards notice", -0.8),
                "3.02": ("Unregistered share sale", -0.3), "4.01": ("Auditor change", -0.4),
                "4.02": ("Prior financials unreliable", -1.0), "5.02": ("Officer / director change", -0.1),
                "5.03": ("Charter / bylaw change", 0.0), "5.07": ("Shareholder vote results", 0.0),
                "7.01": ("Regulation FD disclosure", 0.0), "8.01": ("Other events", 0.0),
                "9.01": ("Financial statements / exhibits", 0.0)}


def news_text_score(text):
    """Haber metni → −1 … +1 (ağırlıklı ifadeler + genel sözlük)."""
    txt = str(text or "")
    if not txt:
        return 0.0
    b = sum(w for rx, w in _NEWS_BULL_C if rx.search(txt))
    s = sum(w for rx, w in _NEWS_BEAR_C if rx.search(txt))
    b += 0.5 * min(3, len(_POS.findall(txt)))       # genel haber sözlüğü (v2) — yön ipucu, düşük ağırlık
    s += 0.5 * min(3, len(_NEG.findall(txt)))
    if b + s == 0:
        return 0.0
    return float(max(-1.0, min(1.0, (b - s) / (b + s) * min(1.0, (b + s) / 1.4))))


def news_type(source, url, title="", provider=""):
    if provider == "sec":
        return "Filing"
    s = f"{source or ''} {url or ''}"
    if NEWS_PR_RE.search(s) or re.search(r"(businesswire|prnewswire|globenewswire|accesswire|newsfilecorp)\.com",
                                         str(url or ""), re.I):
        return "Press release"
    if provider == "seekingalpha" or NEWS_BLOG_RE.search(s):
        return "Blog / analysis"
    return "News"


def _nitem(title, url, source, ts, provider, summary="", av=None):
    title = re.sub(r"\s+", " ", str(title or "")).strip()
    summary = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", str(summary or ""))).strip()[:300]
    lex = news_text_score(title) * 0.75 + (news_text_score(summary) * 0.25 if summary else 0.0)
    if not summary:
        lex = news_text_score(title)
    s = lex if av is None else 0.65 * max(-1.0, min(1.0, av / 0.35)) + 0.35 * lex
    return {"title": title, "url": url or "", "source": str(source or "").strip() or provider, "ts": float(ts or 0),
            "provider": provider, "summary": summary, "type": news_type(source, url, title, provider),
            "s": round(float(s), 3), "av": av}


def alphavantage_key():
    return os.environ.get("ALPHAVANTAGE_API_KEY") or os.environ.get("ALPHA_VANTAGE_KEY") or ""


def brave_key():
    return os.environ.get("BRAVE_SEARCH_KEY") or os.environ.get("BRAVE_API_KEY") or ""


def _rss_news(url, params, provider, default_src):
    raw = _rss_fetch(url, params)
    out = []
    for r in raw:
        title, src = (r.get("title") or ""), (r.get("source") or "")
        if " - " in title and provider == "google":
            head, tail = title.rsplit(" - ", 1)
            title, src = head, (src or tail)
        try:
            ts = pd.Timestamp(r["pub"]).timestamp() if r.get("pub") else 0.0
        except (ValueError, TypeError):
            ts = 0.0
        out.append(_nitem(title, r.get("link"), src or default_src, ts, provider, r.get("desc") or ""))
    return out


def _gated(key, label, fn):
    """Kaynağı geri çekilme kuralıyla çağırır. Döner: (liste | None, hata)."""
    if not _HAS_REQ:
        return None, "offline"
    if not _gate_ok(key):
        return None, _gate_msg(key, f"{label} not available")
    try:
        val = fn()
    except Exception as ex:
        _gate_fail(key)
        return None, _gate_msg(key, f"{label} not reachable ({type(ex).__name__})")
    if isinstance(val, tuple):           # (None, 'neden') → hata
        _gate_fail(key)
        return None, _gate_msg(key, val[1])
    _gate_ok_reset(key)
    return val, ""


def _news_google(t, name):
    q = f'"{name}" when:7d' if name and name.upper() != t else f'"{t}" stock when:7d'
    return _gated("n_google", "Google News", lambda: _rss_news(
        _GN_RSS, {"q": q, "hl": "en-US", "gl": "US", "ceid": "US:en"}, "google", "Google News"))


@_ttl_cache(3600, fail_ttl=600)
def company_news_more(t, name=""):
    """v5.71 (Besitzer): weitere Meldungen NUR über dieses Unternehmen für den Stock-Brief-Feed — Google News der
    letzten 30 Tage zum Firmennamen, gefiltert mit is_focused (keine Marktberichte, keine fremden Firmen)."""
    t = str(t or "").upper()
    name = name or company_name(t) or t
    q = f'"{name}" when:30d' if name and name.upper() != t else f'"{t}" stock when:30d'
    lst, err = _gated("n_google30", "Google News", lambda: _rss_news(
        _GN_RSS, {"q": q, "hl": "en-US", "gl": "US", "ceid": "US:en"}, "google", "Google News"))
    if lst is None:
        return {"src": "none", "items": [], "err": err}
    items = [it for it in lst if it.get("title") and is_focused(t, name, it["title"] + " " + it.get("summary", ""))]
    return {"src": "real", "items": sorted(items, key=lambda x: -x.get("ts", 0))[:30], "err": ""}


def _news_yahoo(t):
    return _gated("n_yahoo", "Yahoo Finance", lambda: _rss_news(
        _YF_RSS, {"s": t, "region": "US", "lang": "en-US"}, "yahoo", "Yahoo Finance"))


def _news_sa(t):
    return _gated("n_sa", "Seeking Alpha", lambda: _rss_news(_SA_RSS.format(t=t), None, "seekingalpha",
                                                            "Seeking Alpha"))


def _news_nasdaq(t):
    return _gated("n_nasdaq", "Nasdaq", lambda: _rss_news(_NQ_RSS, {"symbol": t}, "nasdaq", "Nasdaq"))


def _news_finnhub(t):
    key = finnhub_key()
    if not key:
        return None, "not connected"

    def run():
        now = pd.Timestamp.now(tz="UTC").tz_localize(None)
        r = requests.get("https://finnhub.io/api/v1/company-news", timeout=10,
                         params={"symbol": t, "from": (now - pd.Timedelta(days=7)).strftime("%Y-%m-%d"),
                                 "to": now.strftime("%Y-%m-%d"), "token": key})
        if r.status_code != 200:
            return None, {401: "Finnhub key rejected", 429: "Finnhub rate limit"}.get(
                r.status_code, f"Finnhub HTTP {r.status_code}")
        js = r.json()
        if not isinstance(js, list):
            return None, "unexpected Finnhub answer"
        return [_nitem(x.get("headline"), x.get("url"), x.get("source"), x.get("datetime"), "finnhub",
                       x.get("summary") or "") for x in js[:80] if isinstance(x, dict) and x.get("headline")]
    return _gated("n_finnhub", "Finnhub news", run)


def _news_av(t):
    key = alphavantage_key()
    if not key:
        return None, "not connected"

    def run():
        r = requests.get("https://www.alphavantage.co/query", timeout=15,
                         params={"function": "NEWS_SENTIMENT", "tickers": t, "sort": "LATEST", "limit": 50,
                                 "apikey": key})
        if r.status_code != 200:
            return None, f"Alpha Vantage HTTP {r.status_code}"
        js = r.json() or {}
        if "feed" not in js:             # günlük kota dolunca HTTP 200 + "Information" / "Note" döner
            return None, "Alpha Vantage daily limit reached" if (js.get("Information") or js.get("Note")) \
                else "unexpected Alpha Vantage answer"
        out = []
        for x in js["feed"]:
            av, rel = None, 0.0
            for ts_ in x.get("ticker_sentiment") or []:
                if str(ts_.get("ticker", "")).upper() == t:
                    av, rel = _num(ts_.get("ticker_sentiment_score")), _num(ts_.get("relevance_score")) or 0.0
            if av is None or rel < 0.15:     # hisseyle ilgisi zayıf haber
                continue
            try:
                ts = pd.to_datetime(str(x.get("time_published"))[:15], format="%Y%m%dT%H%M%S",
                                    utc=True).timestamp()
            except Exception:
                ts = 0.0
            out.append(_nitem(x.get("title"), x.get("url"), x.get("source"), ts, "alphavantage",
                              x.get("summary") or "", av=av))
        return out
    return _gated("n_av", "Alpha Vantage", run)


def _brave_get(url, params):
    return requests.get(url, params=params, timeout=10,
                        headers={"Accept": "application/json", "X-Subscription-Token": brave_key()})


def _brave_ts(x):
    for k in ("page_age", "age"):
        v = x.get(k)
        if not v:
            continue
        try:
            return pd.Timestamp(v).tz_localize("UTC").timestamp() if pd.Timestamp(v).tzinfo is None \
                else pd.Timestamp(v).timestamp()
        except (ValueError, TypeError):
            m = re.match(r"(\d+)\s+(minute|hour|day|week)s?\s+ago", str(v))
            if m:
                mult = {"minute": 60, "hour": 3600, "day": 86400, "week": 604800}[m.group(2)]
                return time.time() - int(m.group(1)) * mult
    return 0.0


def _news_brave(t, name):
    if not brave_key():
        return None, "not connected"

    def run():
        r = _brave_get(_BRAVE_NEWS, {"q": f'"{name}" stock' if name else f"{t} stock", "count": 20,
                                     "freshness": "pw", "search_lang": "en"})
        if r.status_code != 200:
            return None, {401: "Brave key rejected", 422: "Brave key rejected", 429: "Brave rate limit"}.get(
                r.status_code, f"Brave HTTP {r.status_code}")
        return [_nitem(x.get("title"), x.get("url"), (x.get("meta_url") or {}).get("hostname") or "Brave",
                       _brave_ts(x), "brave", x.get("description") or "")
                for x in (r.json() or {}).get("results") or [] if x.get("title")]
    return _gated("n_brave", "Brave news", run)


def _x_web(t, name):
    """X-gönderilerini web araması ile süzer (resmî X API kısıtlıyken). Döner: (gönderiler | None, hata)."""
    if not brave_key():
        return None, "not connected"

    def run():
        r = _brave_get(_BRAVE_WEB, {"q": f'"${t}" site:x.com', "count": 20, "freshness": "pd"})
        if r.status_code != 200:
            return None, {401: "Brave key rejected", 422: "Brave key rejected", 429: "Brave rate limit"}.get(
                r.status_code, f"Brave HTTP {r.status_code}")
        out = []
        for x in ((r.json() or {}).get("web") or {}).get("results") or []:
            u = str(x.get("url") or "")
            if not re.search(r"https?://(www\.)?(x|twitter)\.com/", u):
                continue
            txt = re.sub(r"<[^>]+>", "", f"{x.get('title') or ''} {x.get('description') or ''}")
            if not _mentions(t, name, txt):
                continue
            out.append({"title": txt[:400], "text": "", "ts": _brave_ts(x) or time.time() - 6 * 3600, "sub": "",
                        "score": 0.0, "comments": 0.0, "url": u})
        return out
    return _gated("x_web", "X web search", run)


def _sec_8k(t):
    if not _sec_cik_map():
        return None, "SEC EDGAR not reachable"
    cik = sec_cik(t)
    if not cik:
        return [], ""                    # SEC'e rapor vermeyen şirket (ör. yabancı / ETF)

    def run():
        js = _sec_get("https://data.sec.gov/submissions/CIK%010d.json" % int(cik), timeout=15).json()
        rc = (js.get("filings") or {}).get("recent") or {}
        cutoff = pd.Timestamp.now(tz="UTC").tz_localize(None) - pd.Timedelta(days=14)
        out = []
        forms = rc.get("form") or []
        for i, form in enumerate(forms[:400]):
            if form not in ("8-K", "6-K"):
                continue
            filed = (rc.get("filingDate") or [""] * len(forms))[i]
            try:
                fd = pd.Timestamp(filed)
            except (ValueError, TypeError):
                continue
            if fd < cutoff:
                break
            items = [x.strip() for x in str((rc.get("items") or [""] * len(forms))[i] or "").split(",") if x.strip()]
            named = [SEC_8K_ITEMS[x] for x in items if x in SEC_8K_ITEMS and x != "9.01"]
            what = " · ".join(n for n, _ in named) or (rc.get("primaryDocDescription") or [""] * len(forms))[i] \
                or "Current report"
            sv = [v for _, v in named]
            s = (min(sv) if min(sv, default=0) < -0.05 else max(sv, default=0.0)) if sv else 0.0
            acc = str(rc["accessionNumber"][i])
            doc = (rc.get("primaryDocument") or [""] * len(forms))[i]
            url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc.replace('-', '')}/{doc}"
            acc_ts = (rc.get("acceptanceDateTime") or [""] * len(forms))[i]
            try:
                ts = pd.Timestamp(acc_ts).timestamp() if acc_ts else (fd + pd.Timedelta(hours=21)).timestamp()
            except (ValueError, TypeError):
                ts = (fd + pd.Timedelta(hours=21)).timestamp()
            it = _nitem(f"{form}: {what}", url, "SEC EDGAR", ts, "sec")
            it["s"] = float(s)
            it["items"] = items
            out.append(it)
        return out
    return _gated("n_sec", "SEC EDGAR", run)


@_ttl_cache(1800, fail_ttl=600)
def get_wsb_top():
    """Tradestie: r/wallstreetbets'te en çok konuşulan 50 hisse + duyarlılık."""
    if not _HAS_REQ:
        return {"src": "none", "map": {}}
    try:
        r = requests.get("https://tradestie.com/api/v1/apps/reddit", headers=_HEADERS, timeout=10)
        js = r.json() if r.status_code == 200 else []
        m = {}
        for i, x in enumerate(js if isinstance(js, list) else []):
            tk = str(x.get("ticker") or "").upper()
            if tk:
                m[tk] = {"rank": i + 1, "comments": int(_num(x.get("no_of_comments")) or 0),
                         "sentiment": str(x.get("sentiment") or ""), "score": _num(x.get("sentiment_score"))}
        return {"src": "real" if m else "none", "map": m}
    except Exception:
        return {"src": "none", "map": {}}


@_ttl_cache(900, fail_ttl=300)
def get_stocktwits_trending():
    """StockTwits'te şu an trend olan semboller (sıra)."""
    if not _HAS_REQ:
        return {"src": "none", "map": {}}
    try:
        r = requests.get("https://api.stocktwits.com/api/2/trending/symbols.json", headers=_HEADERS, timeout=10)
        js = r.json() if r.status_code == 200 else {}
        m = {str(x.get("symbol") or "").upper(): i + 1 for i, x in enumerate((js or {}).get("symbols") or [])
             if x.get("symbol")}
        return {"src": "real" if m else "none", "map": m}
    except Exception:
        return {"src": "none", "map": {}}


NEWS_SOURCES = [("google", "Google News"), ("yahoo", "Yahoo Finance"), ("sa", "Seeking Alpha"),
                ("nasdaq", "Nasdaq"), ("finnhub", "Finnhub news"), ("av", "Alpha Vantage"),
                ("brave", "Brave news search"), ("sec", "SEC EDGAR (8-K)")]


def _news_scan(t):
    """Tüm haber kaynaklarını paralel tarar → tekilleştirilmiş, ilgili haberler + kaynak durumu."""
    name = company_name(t) or t
    jobs = {"google": lambda: _news_google(t, name), "yahoo": lambda: _news_yahoo(t), "sa": lambda: _news_sa(t),
            "nasdaq": lambda: _news_nasdaq(t), "finnhub": lambda: _news_finnhub(t), "av": lambda: _news_av(t),
            "brave": lambda: _news_brave(t, name), "sec": lambda: _sec_8k(t)}
    keys = [k for k, _ in NEWS_SOURCES]
    res = dict(zip(keys, _pmap(lambda k: jobs[k](), keys, workers=8)))
    src, items = {}, []
    now = time.time()
    for k, label in NEWS_SOURCES:
        lst, err = res.get(k) or (None, "no answer")
        if lst is None:
            src[k] = {"name": label, "ok": False, "err": err, "n": 0}
            continue
        keep = []
        for it in lst:
            if not it["title"] or (it["ts"] and now - it["ts"] > 8 * 86400):
                continue
            # v5.71: jede Quelle (außer SEC-Meldungen) — die Meldung muss wirklich dieses Unternehmen betreffen
            # (vorher nur Google / Brave; Ticker-Feeds brachten Marktberichte und fremde Firmen)
            if k != "sec" and not is_focused(t, name, it["title"] + " " + it["summary"]):
                continue
            keep.append(it)
        src[k] = {"name": label, "ok": True, "err": "", "n": len(keep)}
        items += keep
    # tekilleştir: aynı başlık birden fazla kaynakta → hazır skoru (Alpha Vantage) olan / en yeni tutulur
    best = {}
    for it in items:
        key = re.sub(r"[^a-z0-9]+", "", it["title"].lower())[:64]
        if not key:
            continue
        cur = best.get(key)
        if cur is None or (it["av"] is not None and cur["av"] is None) or \
                (it["av"] is None) == (cur["av"] is None) and it["ts"] > cur["ts"]:
            if cur is not None:
                it.setdefault("also", []).extend([cur["source"]] + cur.get("also", []))
            best[key] = it
        else:
            cur.setdefault("also", []).append(it["source"])
    out = sorted(best.values(), key=lambda x: -x["ts"])
    return out, src


def _news_pulse(t):
    items, src = _news_scan(t)
    now = time.time()
    wsum = acc = 0.0
    bull = bear = neu = 0
    by_type = {k: 0 for k in NEWS_TYPES}
    n24 = nprev = 0
    for it in items:
        age_h = max(0.0, (now - it["ts"]) / 3600) if it["ts"] else 48.0
        if age_h <= 24:
            n24 += 1
        elif age_h <= 7 * 24:
            nprev += 1
        if age_h > 7 * 24:
            continue
        w = NEWS_TYPE_W.get(it["type"], 1.0) * float(np.exp(-age_h / 36.0)) * (1.0 + 0.25 * min(3, len(it.get("also", []))))
        wsum += w
        acc += w * it["s"]
        by_type[it["type"]] = by_type.get(it["type"], 0) + 1
        if it["s"] > 0.15:
            bull += 1
        elif it["s"] < -0.15:
            bear += 1
        else:
            neu += 1
    n7 = bull + bear + neu
    score = float(acc / wsum * 100) if wsum else 0.0
    base = nprev / 6.0
    vel = (n24 / max(base, 0.5)) if (n24 + nprev) else None
    ok_any = any(v["ok"] for v in src.values())
    for it in items:
        it["sent"] = 1 if it["s"] > 0.15 else -1 if it["s"] < -0.15 else 0
        it["age"] = _age(it["ts"])[2] if it["ts"] else ""
    return {"sym": t, "src": "real" if ok_any else "none", "score": round(score, 1), "n": n7,
            "label": ("Not enough news" if n7 < 3 else "Bullish" if score >= 15 else "Bearish" if score <= -15
                      else "Neutral"),
            "bull": bull, "bear": bear, "neutral": neu, "n24": n24, "nprev": nprev,
            "velocity": round(vel, 2) if vel is not None else None, "types": by_type,
            "items": items[:40], "sources": src, "checked": pd.Timestamp.now(tz=TZ).strftime("%H:%M")}


_NEWSP, _PULSE, _HYPE_HIST = {}, {}, {}


def get_news_pulse(t):
    """Haber nabzı — 10 dakikada bir yeniden taranır."""
    now = time.time()
    hit = _NEWSP.get(t)
    if hit is not None and now - hit[0] < hit[1]:
        return hit[2]

    def cached():
        h = _NEWSP.get(t)
        return h[2] if h is not None and time.time() - h[0] < h[1] else None
    return _sflight(("news", t), lambda: _news_pulse_fetch(t), cached)


def _news_pulse_fetch(t):
    now = time.time()
    try:
        val = _news_pulse(t)
    except Exception:
        val = {"sym": t, "src": "none", "score": 0.0, "n": 0, "label": "Not enough news", "bull": 0, "bear": 0,
               "neutral": 0, "n24": 0, "nprev": 0, "velocity": None, "types": {}, "items": [], "sources": {},
               "checked": ""}
    _NEWSP[t] = (now, 600 if val.get("src") == "real" else 180, val)
    if len(_NEWSP) > 300:
        for k in list(_NEWSP)[:100]:
            _NEWSP.pop(k, None)
    return val


def _rate_score(rate):
    """Mesaj / saat → 0 … 100 (logaritmik: 1/sa ≈ 18, 7/sa ≈ 54, 31/sa ≈ 90)."""
    return float(max(0.0, min(100.0, 18.0 * np.log2(1.0 + max(0.0, rate)))))


def hype_index(soc, nw, t=None):
    """Hype göstergesi 0 … 100: Reddit anılma sırası / artışı, WSB top-50, haber akış hızı, X ve StockTwits
    mesaj hızı, StockTwits trend listesi. Döner: {'score','level','viral','drivers':[...], 'parts':{...}}."""
    t = t or soc.get("sym") or nw.get("sym")
    parts, drivers = {}, []
    h = soc.get("hype") or {}
    # Reddit (ApeWisdom)
    if h.get("tracked") and h.get("mentions") is not None:
        r_ = 0.0
        rank, m, prev = h.get("rank"), h.get("mentions") or 0.0, h.get("mentions_prev")
        if rank:
            r_ = next((v for lim, v in ((5, 95), (10, 85), (25, 70), (50, 55), (100, 40), (300, 22)) if rank <= lim), 10)
        if prev and m >= 20 and m > prev:
            r_ = max(r_, min(100.0, 40 + 30 * np.log2(m / prev)))
        parts["reddit"] = r_
        txt = f"Reddit: #{int(rank)} most-mentioned" if rank else "Reddit: barely mentioned"
        if h.get("change_pct") is not None and m >= 5:
            txt += f" · mentions {h['change_pct']:+.0f}% in 24 h"
        drivers.append((r_, txt))
    # r/wallstreetbets top-50 (Tradestie)
    wsb = (get_wsb_top().get("map") or {}).get(t)
    if wsb:
        s_ = min(100.0, 55 + (50 - wsb["rank"]) * 0.9)
        parts["wsb"] = s_
        drivers.append((s_, f"r/wallstreetbets top-50: #{wsb['rank']} · {wsb['comments']:,} comments"
                            + (f" · {wsb['sentiment'].lower()}" if wsb.get("sentiment") else "")))
    # haber akış hızı (Google News + diğerleri)
    vel = nw.get("velocity")
    if vel is not None and (nw.get("n24", 0) + nw.get("nprev", 0)) >= 3:
        s_ = float(max(0.0, min(100.0, 25.0 * vel))) if nw.get("n24", 0) >= 2 else 10.0
        parts["news"] = s_
        drivers.append((s_, f"News flow {vel:.1f}× normal ({nw.get('n24', 0)} articles in 24 h)"))
    # X: doğrudan gönderi hızı ya da Finnhub sayıları
    src = soc.get("sources") or {}
    xs = src.get("x") or {}
    if xs.get("ok") and xs.get("rate_h") is not None:
        s_ = _rate_score(xs["rate_h"])
        parts["x"] = s_
        drivers.append((s_, f"X: {xs['rate_h']:.0f} posts / h"))
    elif h.get("x_mentions"):
        tot, d24 = float(h.get("x_mentions") or 0), float(h.get("x_last24h") or 0)
        base = max(0.5, (tot - d24) / 6.0)
        s_ = float(max(0.0, min(100.0, 25.0 * d24 / base)))
        parts["x"] = s_
        drivers.append((s_, f"X (via Finnhub): {d24:.0f} mentions in 24 h · {d24 / base:.1f}× the weekly pace"))
    xw = src.get("x_web") or {}
    if "x" not in parts and xw.get("ok") and xw.get("n"):
        s_ = min(60.0, 3.0 * xw["n"])
        parts["x"] = s_
        drivers.append((s_, f"X (web search): {xw['n']} posts found in the last day"))
    # StockTwits: mesaj hızı + trend listesi
    sts = src.get("stocktwits") or {}
    if sts.get("ok") and sts.get("rate_h") is not None:
        s_ = _rate_score(sts["rate_h"])
        trank = (get_stocktwits_trending().get("map") or {}).get(t)
        txt = f"StockTwits: {sts['rate_h']:.0f} messages / h"
        if trank:
            s_ = max(s_, min(100.0, 62 + (30 - trank) * 1.2))
            txt += f" · trending #{trank}"
        parts["stocktwits"] = s_
        drivers.append((s_, txt))
    if not parts:
        return {"score": None, "level": "Unknown", "viral": False, "drivers": [], "parts": {}}
    vals = sorted(parts.values(), reverse=True)
    score = 0.55 * vals[0] + 0.45 * (sum(vals[:3]) / len(vals[:3]))
    hot = sum(1 for v in vals if v >= 75)
    level = ("Viral" if score >= 80 or hot >= 3 else "High" if score >= 62 else "Elevated" if score >= 42
             else "Normal" if score >= 22 else "Quiet")
    drivers.sort(key=lambda d: -d[0])
    return {"score": round(float(score)), "level": level, "viral": level == "Viral" or hot >= 2,
            "drivers": [{"score": round(float(a)), "text": b} for a, b in drivers], "parts": parts}


def overall_sentiment(soc, nw):
    """Haber + topluluk → tek skor (−100 … +100) ve Bullish / Bearish / Neutral.
    Ağırlık veri miktarına göre: az haber / az gönderi varsa o taraf daha az sayılır."""
    w_n = min(1.0, nw.get("n", 0) / 12.0) if nw.get("n", 0) >= 3 else 0.0
    w_s = min(1.0, soc.get("n", 0) / 40.0) if soc.get("n", 0) >= 5 else 0.0
    if w_n + w_s == 0:
        return {"score": 0.0, "label": "Not enough data", "conf": "None", "w_news": 0.0, "w_social": 0.0}
    sc = (w_n * nw.get("score", 0.0) + w_s * soc.get("score", 0.0)) / (w_n + w_s)
    lab = "Bullish" if sc >= 15 else "Bearish" if sc <= -15 else "Neutral"
    agree = w_n > 0 and w_s > 0 and np.sign(round(nw.get("score", 0.0) / 15)) == np.sign(round(soc.get("score", 0.0) / 15))
    conf = "High" if (w_n >= 0.5 and w_s >= 0.5 and agree) else "Medium" if (w_n + w_s) >= 0.8 else "Low"
    return {"score": round(float(sc), 1), "label": lab, "conf": conf, "agree": bool(agree),
            "w_news": round(w_n / (w_n + w_s), 2), "w_social": round(w_s / (w_n + w_s), 2)}


def get_market_pulse(t):
    """Short Term ve izleyici için tek giriş noktası: topluluk + haber + genel skor + hype."""
    t = str(t or "").upper()
    soc, nw = _pmap(lambda f: f(t), [get_sentiment, get_news_pulse], workers=2)     # v5.72: gleichzeitig
    ov = overall_sentiment(soc, nw)
    hy = hype_index(soc, nw, t)
    now = time.time()
    if hy.get("score") is not None:
        hist = _HYPE_HIST.setdefault(t, [])
        if not hist or now - hist[-1][0] > 540:
            hist.append((now, hy["score"]))
            del hist[:-144]
        hy["hist"] = list(hist)
    return {"sym": t, "overall": ov, "social": soc, "news": nw, "hype": hy,
            "src": "real" if (soc.get("src") == "real" or nw.get("src") == "real") else "none",
            "checked": pd.Timestamp.now(tz=TZ).strftime("%H:%M")}


def market_pulse_reset():
    sentiment_reset()
    _NEWSP.clear()
    _HYPE_HIST.clear()
    get_wsb_top.clear()
    get_stocktwits_trending.clear()


get_market_pulse.clear = market_pulse_reset



# ======================================================================
# v4.0 — Değer patikasının veri tabanı: şirketin EN SON resmî raporları
#   Akış kalemleri (ciro, faaliyet kârı, capex …): son 12 ay = son mali yıl + bu yılın YTD'si − geçen yılın
#   aynı dönemi (SEC 10-K / 10-Q). Bilanço kalemleri: son çeyrek sonu. Hiçbir değer tahmin edilmez; kaynak
#   vermiyorsa alan boş kalır ve model yıllık tabloya (son 10-K) döner.
# ======================================================================
def _sec_ttm(per):
    """{(start, end): değer} → son 12 ay: {'val', 'end', 'kind'} ya da None."""
    items = []
    for (s_, e_), v in (per or {}).items():
        try:
            items.append((pd.Timestamp(s_), pd.Timestamp(e_), float(v)))
        except (TypeError, ValueError):
            continue
    fy = [x for x in items if 350 <= (x[1] - x[0]).days <= 380]
    if not fy:
        return None
    s0, e0, v0 = max(fy, key=lambda x: x[1])
    base = {"val": v0, "end": str(e0.date()), "kind": "fiscal year"}
    day = pd.Timedelta(days=1)

    def ytd(start, until=None):
        """start'tan başlayan en uzun dönem: doğrudan YTD kaydı ya da art arda çeyreklerin toplamı."""
        direct = [x for x in items if abs((x[0] - start).days) <= 7 and (x[1] - x[0]).days < 350
                  and (until is None or x[1] <= until + pd.Timedelta(days=8))]
        best = max(direct, key=lambda x: x[1]) if direct else None
        cur, tot, end = start, 0.0, None
        while True:
            nx = [x for x in items if abs((x[0] - cur).days) <= 7 and (x[1] - x[0]).days <= 100
                  and (until is None or x[1] <= until + pd.Timedelta(days=8))]
            if not nx:
                break
            x = max(nx, key=lambda x: x[1])
            tot, end, cur = tot + x[2], x[1], x[1] + day
        if end is not None and (best is None or end > best[1] + pd.Timedelta(days=8)):
            return end, tot
        return (best[1], best[2]) if best else (None, None)
    e1, v1 = ytd(e0 + day)
    if e1 is None:
        return base
    ep, vp = ytd(s0, until=e1 - pd.DateOffset(years=1))
    if ep is None or abs((ep - (e1 - pd.DateOffset(years=1))).days) > 8:
        return base
    return {"val": v0 + v1 - vp, "end": str(e1.date()), "kind": "last 12 months"}


def _sec_annual(per):
    """Mali yıl değerleri {yıl sonu: değer} (eski → yeni)."""
    out = {}
    for (s_, e_), v in (per or {}).items():
        try:
            d = (pd.Timestamp(e_) - pd.Timestamp(s_)).days
        except (TypeError, ValueError):
            continue
        if 350 <= d <= 380:
            out[str(pd.Timestamp(e_).date())] = float(v)
    return dict(sorted(out.items()))


@_ttl_cache(21600, fail_ttl=900)
def get_latest_basis(t):
    """Şirketin en güncel resmî verileri → {'src', 'items': {ad: {'val', 'as_of', 'source'}}, 'annual': {...}}.
    items: rev_ttm, op_ttm, ni_ttm, ocf_ttm, capex_ttm, da_ttm, dil_shares, shares_out, cash, debt."""
    out = {"src": "none", "items": {}, "annual": {}, "latest": None}
    sec = get_sec_quarterly(t)
    ser = sec.get("series") or {}
    put = lambda k, v, as_of, source: out["items"].__setitem__(k, {"val": float(v), "as_of": as_of, "source": source})  # noqa: E731
    if sec.get("src") == "real":
        lt = sec.get("latest") or {}
        out["latest"] = lt
        tag = f'SEC {lt.get("form") or "filing"}' + (f', filed {lt["filed"]}' if lt.get("filed") else "")
        if sec.get("via") == "Alpha Vantage":          # v5.28: yedek kaynak adıyla
            tag = "Alpha Vantage quarterly statements"
        for k, m in (("rev_ttm", "revenue"), ("op_ttm", "op_income"), ("ni_ttm", "net_income"), ("ocf_ttm", "ocf"),
                     ("capex_ttm", "capex"), ("da_ttm", "da"), ("bb_ttm", "buyback"), ("div_ttm", "divpaid")):
            x = _sec_ttm(ser.get(m))
            if x:
                put(k, abs(x["val"]) if k in ("capex_ttm", "bb_ttm", "div_ttm") else x["val"],
                    f'{x["kind"]} to {x["end"]}', tag)
        ds = ser.get("dil_shares") or {}
        q = [(pd.Timestamp(e_), v) for (s_, e_), v in ds.items()
             if (pd.Timestamp(e_) - pd.Timestamp(s_)).days <= 100]
        if q:
            e_, v = max(q, key=lambda x: x[0])
            put("dil_shares", v, f"quarter to {e_.date()}", tag)
        inst = sec.get("instant") or {}
        if inst.get("shares_out"):
            x = inst["shares_out"]
            put("shares_out", x["val"], f'as of {x["end"]}', f'SEC {x.get("form") or "filing"} cover page')
        if inst.get("cash"):
            c = inst["cash"]
            sti = inst.get("sti")
            put("cash", c["val"] + (sti["val"] if sti and sti["end"] == c["end"] else 0.0), f'as of {c["end"]}',
                f'SEC {c.get("form") or "filing"} balance sheet')
        if inst.get("equity"):                       # v5.44: für ROE
            put("equity", inst["equity"]["val"], f'as of {inst["equity"]["end"]}',
                f'SEC {inst["equity"].get("form") or "filing"} balance sheet')
        debt = [inst[k] for k in ("ltd", "std") if inst.get(k)]
        if debt:
            end = max(x["end"] for x in debt)
            put("debt", sum(x["val"] for x in debt if x["end"] == end), f"as of {end}",
                f'SEC {debt[0].get("form") or "filing"} balance sheet')
        out["annual"] = {"revenue": _sec_annual(ser.get("revenue")), "op_income": _sec_annual(ser.get("op_income")),
                         "buyback": _sec_annual(ser.get("buyback")), "divpaid": _sec_annual(ser.get("divpaid"))}
        out["src"] = "sec"
    # Yahoo'nun çeyrek bilançosu (şirketin raporundan): toplam borç ve nakit — SEC etiketleri eksikse
    if _HAS_YF and ("debt" not in out["items"] or "cash" not in out["items"]):
        try:
            bs = getattr(yf.Ticker(t), "quarterly_balance_sheet", None)
            if bs is not None and hasattr(bs, "empty") and not bs.empty:
                idx = {str(i).strip().lower(): i for i in bs.index}
                col = max(bs.columns)
                as_of = f"as of {pd.Timestamp(col).date()}"
                for k, names in (("debt", ("total debt",)),
                                 ("cash", ("cash cash equivalents and short term investments",
                                           "cash and cash equivalents"))):
                    if k in out["items"]:
                        continue
                    v = next((_num(bs.loc[idx[n], col]) for n in names if n in idx), None)
                    if v is not None:
                        put(k, v, as_of, "company balance sheet via Yahoo Finance")
                        if out["src"] == "none":
                            out["src"] = "yahoo"
        except Exception:
            pass
    return out


# ======================================================================
# v5.13 — Long Term: Halbleiter-Kurse (PHLX SOX) und Short Interest (FINRA)
# ======================================================================
FINRA_SI_URL = "https://api.finra.org/data/group/otcMarket/name/consolidatedShortInterest"
SI_START = "2021-01-01"
SI_DEFAULT = ["QQQ", "SPY", "IWM", "DIA", "SMH", "SOXX", "XLK", "ARKK"]
SI_NAMES = {"SOXX": "iShares Semiconductor ETF", "ARKK": "ARK Innovation ETF"}
# v5.16 — Basis-Verlauf für die geschätzte Historie (2021–2026): ungefähre Short-Quote in % (ETFs: der Anteile im
# Umlauf, Aktien: des Floats) zu Stützmonaten — Größenordnung und Verlauf (z. B. Absicherung im Bärenmarkt 2022,
# Zoll-Schock April 2025). Keine FINRA-Werte: Die Kurve wird auf den neuesten echten Stichtag skaliert, das
# Volumen gibt die Schwankung von Termin zu Termin. Echte FINRA-Termine ersetzen die Schätzung immer.
SI_BASE = {
    "SPY": (("2021-01", 15), ("2021-07", 14), ("2022-01", 16), ("2022-06", 21), ("2022-10", 23), ("2023-03", 19),
            ("2023-08", 16), ("2024-01", 13.5), ("2024-08", 12.5), ("2025-01", 11.5), ("2025-04", 14),
            ("2025-08", 12), ("2026-03", 11.5), ("2026-11", 11)),
    "QQQ": (("2021-01", 14), ("2021-07", 13), ("2022-01", 15), ("2022-06", 19), ("2022-10", 20), ("2023-03", 17),
            ("2023-08", 14.5), ("2024-01", 13.5), ("2024-08", 13.5), ("2025-01", 12.5), ("2025-04", 15),
            ("2025-08", 13), ("2026-03", 12.5), ("2026-11", 12.2)),
    "IWM": (("2021-01", 17), ("2021-07", 19), ("2022-01", 21), ("2022-06", 25), ("2022-10", 25), ("2023-03", 23),
            ("2023-08", 21), ("2024-01", 18), ("2024-08", 17), ("2025-01", 17), ("2025-04", 20), ("2025-08", 17.5),
            ("2026-03", 16.5), ("2026-11", 16)),
    "DIA": (("2021-01", 4), ("2021-07", 4), ("2022-01", 4.5), ("2022-06", 6), ("2022-10", 6.5), ("2023-03", 5.5),
            ("2023-08", 4.5), ("2024-01", 3.8), ("2024-08", 3.5), ("2025-01", 3.5), ("2025-04", 4.5),
            ("2025-08", 3.8), ("2026-03", 3.6), ("2026-11", 3.5)),
    "NVDA": (("2021-01", 1.4), ("2021-07", 1.2), ("2022-01", 1.1), ("2022-06", 1.4), ("2022-10", 1.5),
             ("2023-03", 1.2), ("2023-08", 1.1), ("2024-01", 1.0), ("2024-08", 1.0), ("2025-01", 0.95),
             ("2025-04", 1.1), ("2025-08", 0.95), ("2026-03", 0.95), ("2026-11", 0.95)),
    "AAPL": (("2021-01", 0.65), ("2021-07", 0.6), ("2022-01", 0.65), ("2022-06", 0.7), ("2022-10", 0.75),
             ("2023-03", 0.7), ("2023-08", 0.65), ("2024-01", 0.7), ("2024-08", 0.8), ("2025-01", 0.75),
             ("2025-04", 0.85), ("2025-08", 0.8), ("2026-03", 0.8), ("2026-11", 0.8)),
    "MSFT": (("2021-01", 0.55), ("2021-07", 0.5), ("2022-01", 0.55), ("2022-06", 0.6), ("2022-10", 0.65),
             ("2023-03", 0.6), ("2023-08", 0.55), ("2024-01", 0.6), ("2024-08", 0.6), ("2025-01", 0.6),
             ("2025-04", 0.7), ("2025-08", 0.65), ("2026-03", 0.65), ("2026-11", 0.65)),
    "TSLA": (("2021-01", 4.5), ("2021-07", 3.8), ("2022-01", 3.2), ("2022-06", 3.0), ("2022-10", 2.8),
             ("2023-03", 3.0), ("2023-08", 3.2), ("2024-01", 3.4), ("2024-08", 3.0), ("2025-01", 2.6),
             ("2025-04", 3.0), ("2025-08", 2.7), ("2026-03", 2.6), ("2026-11", 2.5)),
    "META": (("2021-01", 1.0), ("2021-07", 0.9), ("2022-01", 1.1), ("2022-06", 1.5), ("2022-10", 1.7),
             ("2023-03", 1.4), ("2023-08", 1.2), ("2024-01", 1.2), ("2024-08", 1.1), ("2025-01", 1.1),
             ("2025-04", 1.3), ("2025-08", 1.2), ("2026-03", 1.2), ("2026-11", 1.2)),
    "AMZN": (("2021-01", 0.9), ("2021-07", 0.85), ("2022-01", 0.8), ("2022-06", 0.9), ("2022-10", 1.0),
             ("2023-03", 0.9), ("2023-08", 0.8), ("2024-01", 0.75), ("2024-08", 0.75), ("2025-01", 0.75),
             ("2025-04", 0.9), ("2025-08", 0.8), ("2026-03", 0.8), ("2026-11", 0.8)),
}


@_ttl_cache(3600, fail_ttl=300)
def get_semis_price():
    """PHLX Semiconductor (^SOX): Tagesschlusskurse ab Ende 2003 — für die Vorjahres-Veränderung ab 2005.
    Ohne Yahoo: leer (src 'none') — die App nimmt dann die Kurslinie aus dem Quell-Chart."""
    t = "^SOX"
    if _HAS_YF:
        try:
            df = _clean_ohlc(yf.Ticker(t).history(start="2003-12-01", auto_adjust=False))
            if len(df) > 1000:
                df.attrs["src"] = "real"
                return df
        except Exception:
            pass
    df = pd.DataFrame(columns=["Open", "High", "Low", "Close", "Volume"])
    df.attrs["src"] = "none"
    return df


def _finra_sym(t):
    return re.sub(r"[^A-Z0-9.]", "", str(t or "").upper().replace("-", "."))


def finra_rows(data, fs):
    """FINRA-Antwort → [{date, shares, adv, dtc}] (ein Eintrag je Stichtag, sortiert)."""
    out = {}
    for it in data if isinstance(data, list) else []:
        if not isinstance(it, dict):
            continue
        if str(it.get("symbolCode") or fs).upper() != fs:
            continue
        d = str(it.get("settlementDate") or "")[:10]
        q = _num(it.get("currentShortPositionQuantity"))
        if len(d) != 10 or q is None or q < 0:
            continue
        out[d] = {"date": d, "shares": q, "adv": _num(it.get("averageDailyVolumeQuantity")),
                  "dtc": _num(it.get("daysToCoverQuantity"))}
    rows = [out[k] for k in sorted(out)]
    return rows, ("" if rows else "FINRA has no short interest for " + fs)


def _finra_si(t, start=SI_START):
    """FINRA Query API, Datensatz „Consolidated Short Interest“ (öffentlich, ohne Schlüssel). Döner: (rows, err)."""
    fs = _finra_sym(t)
    if not (_HAS_REQ and fs):
        return [], "no internet library"
    end = pd.Timestamp.now(tz=TZ).strftime("%Y-%m-%d")
    body = {"compareFilters": [{"compareType": "EQUAL", "fieldName": "symbolCode", "fieldValue": fs}],
            "dateRangeFilters": [{"fieldName": "settlementDate", "startDate": start, "endDate": end}],
            "limit": 5000}
    hdr = {"Accept": "application/json", "Content-Type": "application/json", "User-Agent": _UA}
    try:
        r = requests.post(FINRA_SI_URL, json=body, timeout=20, headers=hdr)
        if r.status_code == 400:                 # Datumsfilter abgelehnt → nur nach Symbol fragen
            body.pop("dateRangeFilters", None)
            r = requests.post(FINRA_SI_URL, json=body, timeout=20, headers=hdr)
    except Exception as e:
        return [], f"FINRA not reachable ({type(e).__name__})"
    if r.status_code == 204:
        return [], "FINRA has no short interest for " + fs
    if r.status_code != 200:
        return [], f"FINRA answered HTTP {r.status_code}"
    try:
        data = r.json()
    except ValueError:
        return [], "FINRA sent no readable data"
    rows, err = finra_rows(data, fs)
    return [x for x in rows if x["date"] >= start], err


@_ttl_cache(21600, fail_ttl=900)
def get_share_profile(t):
    """Yahoo: Float (bzw. Aktien im Umlauf), Verlauf der Aktienzahl, Volumen und der letzte Short-Schnappschuss
    (Notfall ohne FINRA). Döner: {float, so, hist{date: n}, vol, avg_vol, snap[], qt, src}."""
    out = {"float": None, "so": None, "hist": {}, "vol": None, "avg_vol": None, "snap": [], "qt": "", "src": "none"}
    if not _HAS_YF:
        return out
    try:
        tk = yf.Ticker(t)
        try:
            info = _info_of(t)          # v5.70: gemeinsamer info-Cache
        except Exception:
            info = {}
        try:
            fi = tk.fast_info
        except Exception:
            fi = None
        out["qt"] = str(_g(info, "quoteType", default="") or "")
        out["float"] = _num(info.get("floatShares"))
        out["so"] = _num(_g(info, "sharesOutstanding", "impliedSharesOutstanding")) or (_fi_get(fi, "shares") if fi else None)
        out["vol"] = _num(_g(info, "regularMarketVolume", "volume")) or (_fi_get(fi, "last_volume") if fi else None)
        out["avg_vol"] = (_num(_g(info, "averageVolume", "averageDailyVolume3Month"))
                          or (_fi_get(fi, "three_month_average_volume") if fi else None))
        try:
            hs = tk.get_shares_full(start="2020-06-01")
            if hs is not None and len(hs):
                hs = pd.Series(hs).dropna()
                hi = pd.DatetimeIndex(hs.index)
                hs.index = (hi.tz_localize(None) if hi.tz is not None else hi).normalize()
                hs = hs[~hs.index.duplicated(keep="last")]
                out["hist"] = {i.strftime("%Y-%m-%d"): float(v) for i, v in hs.items() if v and v > 0}
        except Exception:
            pass
        snap = []
        for dk, sk in (("sharesShortPreviousMonthDate", "sharesShortPriorMonth"), ("dateShortInterest", "sharesShort")):
            d, q = info.get(dk), _num(info.get(sk))
            if d and q:
                try:
                    ds = pd.Timestamp(int(d), unit="s").strftime("%Y-%m-%d")
                except (TypeError, ValueError):
                    continue
                snap.append({"date": ds, "shares": q, "adv": None,
                             "dtc": _num(info.get("shortRatio")) if sk == "sharesShort" else None})
        out["snap"] = snap
        out["src"] = "real" if (out["so"] or out["float"] or snap) else "none"
    except Exception:
        pass
    return out


def si_settlements(start, end):
    """FINRA-Stichtage: Monatsmitte (15., sonst Werktag davor) und Monatsende (letzter Werktag)."""
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    out = []
    for m in pd.period_range(start, end, freq="M"):
        mid = pd.Timestamp(m.year, m.month, 15)
        while mid.dayofweek >= 5:
            mid -= pd.Timedelta(days=1)
        eom = m.end_time.normalize()
        while eom.dayofweek >= 5:
            eom -= pd.Timedelta(days=1)
        out += [mid, eom]
    return [d for d in out if start <= d <= end]


def _mock_si(t):
    """Testdaten (nur ohne Internet): Short Interest zweimal im Monat seit 2021."""
    rng = np.random.default_rng(_seed(t) + 513)
    end = pd.Timestamp.now(tz=TZ).tz_localize(None).normalize() - pd.Timedelta(days=12)
    dates = si_settlements(SI_START, end)
    base = rng.uniform(15e6, 70e6)
    walk = np.cumsum(rng.normal(0.004, 0.06, len(dates)))
    rows = []
    for d, w in zip(dates, walk):
        sh = float(base * np.exp(w))
        adv = float(base / rng.uniform(0.9, 2.2))
        rows.append({"date": d.strftime("%Y-%m-%d"), "shares": round(sh), "adv": round(adv),
                     "dtc": round(sh / adv, 2)})
    return rows


@_ttl_cache(10800, fail_ttl=900)
def get_short_interest(t):
    """Short Interest seit 2021 für Aktien und ETFs: FINRA (zweimal im Monat) + Kurse (Yahoo) + Aktienzahl.
    Döner: {sym, rows, close, counts{date: n}, cnt_now, float, so, vol, avg_vol, src, via, err}."""
    t = str(t or "").upper().strip()
    rows, err = _finra_si(t)
    prof = get_share_profile(t)
    via = "FINRA"
    if not rows and prof.get("snap"):
        rows, via = list(prof["snap"]), "Yahoo"
    close, hist, splits, src = None, None, {}, "none"
    if rows or t in SI_BASE:            # v5.16: Kurse + Volumen auch für die geschätzte Historie
        h = get_history_max(t)
        if h is not None and h.attrs.get("src") == "real" and len(h):
            close, hist, splits = h["Close"], h[["Close", "Volume"]], dict(h.attrs.get("splits") or {})
    if rows:
        src = "real"
    elif hist is None and t in KNOWN:                         # ohne Internet: Testdaten, deutlich markiert
        rows, via, src = _mock_si(t), "sample", "mock"
        h = get_history(t)
        close = h["Close"] if len(h) else None
        fl = float(np.random.default_rng(_seed(t)).uniform(3e8, 9e8))
        last = pd.Timestamp(rows[-1]["date"])
        prof = dict(prof, float=fl, so=fl, hist={d.strftime("%Y-%m-%d"): fl for d in pd.bdate_range(
            last - pd.Timedelta(days=330), last, freq="14D")})
    counts = dict(prof.get("hist") or {})
    cnt_now = prof.get("float") or prof.get("so")
    if cnt_now and src != "none":
        counts[pd.Timestamp.now(tz=TZ).strftime("%Y-%m-%d")] = float(cnt_now)
    return {"sym": t, "rows": rows, "close": close, "counts": counts, "cnt_now": cnt_now,
            "float": prof.get("float"), "so": prof.get("so"), "vol": prof.get("vol"), "avg_vol": prof.get("avg_vol"),
            "src": src, "via": via, "err": err if via != "FINRA" or not rows else "", "hist": hist, "splits": splits}


def si_schedule(rows=None):
    """v5.16: alle FINRA-Stichtage von Januar 2021 bis zum letzten echten Termin (ohne Termin: bis vor 12 Tagen)."""
    end = pd.Timestamp.now(tz=TZ).tz_localize(None).normalize() - pd.Timedelta(days=12)
    ds = [str(r.get("date") or "")[:10] for r in rows or [] if r.get("date")]
    if ds:
        try:
            end = pd.Timestamp(max(ds))
        except (TypeError, ValueError):
            pass
    return si_settlements(SI_START, end)


# ======================================================================
# v5.16 — Long Term: CBOE Volatility Index (VIX) · 1D / 5D / 1M / 6M / YTD / 1Y / 5Y / Max
# ======================================================================
VIX_SYM = "^VIX"


def _mock_vix_daily():
    """Testdaten (nur ohne Internet): VIX-Tagesschlüsse seit 1990, schwankt um ~18 und kehrt dorthin zurück."""
    rng = np.random.default_rng(_seed(VIX_SYM) + 1616)
    idx = pd.bdate_range("1990-01-02", pd.Timestamp.now(tz=TZ).tz_localize(None).normalize())
    x, out = np.log(18.0), []
    for _ in range(len(idx)):
        x += 0.035 * (np.log(18.0) - x) + rng.normal(0, 0.065)
        if rng.random() < 0.004:
            x += rng.uniform(0.25, 0.7)                       # seltene Angst-Spitze
        out.append(float(np.exp(x)))
    c = np.clip(np.array(out), 9.0, 85.0)
    o = c * (1 + rng.normal(0, 0.02, len(c)))
    df = pd.DataFrame({"Open": o, "High": np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.03, len(c)))),
                       "Low": np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.03, len(c)))), "Close": c,
                       "Volume": np.zeros(len(c))}, index=idx)
    df.index.name = "Date"
    return df


def _mock_vix_bars(daily, days, mins):
    """Testdaten: Kerzen im Tagesverlauf (9:30–16:15) für die letzten `days` Handelstage, endend beim Tagesschluss."""
    rng = np.random.default_rng(_seed(VIX_SYM) + days * 7 + mins)
    idx, vals = [], []
    for i, d in enumerate(daily.index[-days:]):
        n = (405 // mins) + 1
        start = float(daily["Close"].iloc[-days + i - 1]) if len(daily) > days else float(daily["Close"].iloc[0])
        end = float(daily["Close"].iloc[-days + i])
        walk = np.cumsum(rng.normal(0, 0.006, n))
        line = np.linspace(np.log(start), np.log(end), n) + walk - np.linspace(0, walk[-1], n)
        idx += [pd.Timestamp(d) + pd.Timedelta(hours=9, minutes=30 + k * mins) for k in range(n)]
        vals += list(np.exp(line))
    v = np.array(vals)
    df = pd.DataFrame({"Open": v, "High": v * 1.002, "Low": v * 0.998, "Close": v, "Volume": np.zeros(len(v))},
                      index=pd.DatetimeIndex(idx, name="Date"))
    return df


@_ttl_cache(180, fail_ttl=60)
def get_vix():
    """VIX für das Long-Term-Modul: Tageskerzen (ganze Historie), 5-Minuten-Kerzen (5 Tage), Stundenkerzen (1 Monat).
    Döner: {daily, intra, hour, src}. Ohne Yahoo: Testdaten (src 'mock')."""
    daily = get_history_max(VIX_SYM)
    if daily is None or daily.attrs.get("src") != "real" or len(daily) < 300:
        d = _mock_vix_daily()
        return {"daily": d, "intra": _mock_vix_bars(d, 5, 5), "hour": _mock_vix_bars(d, 22, 60), "src": "mock"}
    intra = get_intraday(VIX_SYM, "5d", "5m")
    hour = get_intraday(VIX_SYM, "1mo", "60m")
    empty = pd.DataFrame(columns=["Open", "High", "Low", "Close", "Volume"])
    return {"daily": daily, "intra": intra if intra.attrs.get("src") == "real" else empty,
            "hour": hour if hour.attrs.get("src") == "real" else empty, "src": "real"}


# ======================================================================
# v5.67 — Stock Brief: Insider (Form 4 über Yahoo), von Optionen eingepreiste Bewegung, X über Grok (xAI)
# ======================================================================
# Nie erfunden: ohne Antwort der Quelle bleibt der Wert leer und die Karte wird ausgeblendet.
@_ttl_cache(21600, fail_ttl=900)
def get_insiders(t):
    """Insider-Käufe / -Verkäufe der letzten 6 Monate (Yahoo, aus den Form-4-Meldungen).
    Döner: {src, buys, sells, buy_sh, sell_sh, net, net_pct, period}."""
    out = {"src": "none"}
    if not _HAS_YF or not t or any(c in t for c in "=^") or t.endswith("-USD"):
        return out
    try:
        ip = yf.Ticker(t).insider_purchases
        if ip is None or getattr(ip, "empty", True):
            return out
        c0 = ip.columns[0]
        rows = {str(r[c0]).strip().lower(): r for _, r in ip.iterrows()}

        def g(name, col="Shares"):
            r = rows.get(name.lower())
            return _num(r.get(col)) if r is not None else None
        out.update({"buys": g("Purchases", "Trans"), "sells": g("Sales", "Trans"), "buy_sh": g("Purchases"),
                    "sell_sh": g("Sales"), "net": g("Net Shares Purchased (Sold)"), "period": "6 months"})
        pc = g("% Net Shares Purchased (Sold)")
        out["net_pct"] = float(pc) * 100 if pc is not None and abs(pc) < 1 else pc
        if any(out.get(k) is not None for k in ("buys", "sells", "net")):
            out["src"] = "real"
    except Exception:
        pass
    if out["src"] != "real":                      # v5.70: Rückfall — einzelne Form-4-Transaktionen (6 Monate)
        try:
            tx = yf.Ticker(t).insider_transactions
            if tx is not None and not getattr(tx, "empty", True):
                dc = next((c for c in tx.columns if "date" in str(c).lower()), None)
                tc = next((c for c in tx.columns if str(c).lower() in ("text", "transaction")), None)
                sc = next((c for c in tx.columns if str(c).lower() == "shares"), None)
                if dc is not None and tc is not None:
                    d0 = pd.Timestamp.now() - pd.Timedelta(days=183)
                    tx = tx[pd.to_datetime(tx[dc], errors="coerce") >= d0]
                    txt = tx[tc].astype(str).str.lower()
                    sh = (pd.to_numeric(tx[sc], errors="coerce").fillna(0) if sc is not None
                          else pd.Series(0.0, index=tx.index))
                    buy, sell = txt.str.contains("purchase|buy"), txt.str.contains("sale|sold|sell")
                    out.update({"buys": float(buy.sum()), "sells": float(sell.sum()), "buy_sh": float(sh[buy].sum()),
                                "sell_sh": float(sh[sell].sum()), "net": float(sh[buy].sum() - sh[sell].sum()),
                                "period": "6 months", "via": "transactions", "n_tx": int(len(tx))})
                    out["src"] = "real"
        except Exception:
            pass
    try:                                          # v5.70: Anteil der Insider an allen Aktien (Yahoo)
        hp = _num(_info_of(t).get("heldPercentInsiders"))
        if hp is not None and 0 <= hp <= 1:
            out["held_pct"] = hp * 100
            if out["src"] != "real":
                out["src"] = "held"
    except Exception:
        pass
    return out


@_ttl_cache(3600, fail_ttl=900)
def implied_move(t, after=None):
    """Von Optionen eingepreiste Bewegung bis zum ersten Verfall ab `after` (z. B. Bilanztag): ATM-Straddle ÷ Kurs.
    Döner: {pct, exp, strike} | None."""
    if not _HAS_YF or not t or any(c in t for c in "=^"):
        return None
    try:
        tk = yf.Ticker(t)
        exps = list(tk.options or [])
        a = pd.Timestamp(after).normalize() if after else pd.Timestamp.now().normalize()
        exp = next((e for e in exps if pd.Timestamp(e) >= a), None)
        if exp is None or (pd.Timestamp(exp) - a).days > 45:
            return None
        ch = tk.option_chain(exp)
        price = _fi_get(tk.fast_info, "last_price")
        if not price:
            return None
        ks = sorted(set(ch.calls["strike"]).intersection(set(ch.puts["strike"])), key=lambda k: abs(k - price))
        if not ks:
            return None
        k = ks[0]

        def mid(df_):
            r = df_[df_["strike"] == k].iloc[0]
            b, a_ = _num(r.get("bid")) or 0.0, _num(r.get("ask")) or 0.0
            return (b + a_) / 2 if b > 0 and a_ > 0 else (_num(r.get("lastPrice")) or 0.0)
        st_ = mid(ch.calls) + mid(ch.puts)
        if st_ <= 0:
            return None
        return {"pct": st_ / float(price) * 100, "exp": str(exp), "strike": float(k)}
    except Exception:
        return None


def xai_key():
    return os.environ.get("XAI_API_KEY") or os.environ.get("GROK_API_KEY") or ""


# Grok liest X: xAI Responses API + serverseitiges Werkzeug x_search (Stichwort- / semantische Suche, Threads).
# Kosten pro Abruf: gelesene Beiträge (≈ 5 $ je 1000) + Tokens → 3 h Cache je Symbol, höchstens XAI_DAILY_MAX
# Abrufe pro Tag (Standard 40). Läuft im Hintergrund (eine Antwort dauert 10–60 s); die Seite fragt nach.
XAI_URLS = ("https://api.grok.com/v1/responses", "https://api.x.ai/v1/responses")
XAI_MODELS = ("grok-4.7", "grok-4.3", "grok-4")
_GROK = globals().get("_GROK") or {}
_GROK_RUN = globals().get("_GROK_RUN") or set()
_XAI_USE = globals().get("_XAI_USE") or {"day": "", "n": 0}


def _grok_prompt(t, name):
    return (f"Search X for posts from the last 48 hours about the stock ${t}" + (f" ({name})" if name else "") + ". "
            "Read enough posts to judge the mood. Answer ONLY with one JSON object and no other text: "
            '{"bullish": <percent of posts>, "neutral": <percent>, "bearish": <percent>, '
            '"posts_read": <number>, "mentions_vs_usual": "<higher|normal|lower than usual, or empty>", '
            '"themes": [<up to 5 short topics, 1-3 words each>], '
            '"summary": "<two plain sentences: what people discuss and why>", '
            '"top": [<up to 4 objects {"handle": "<@name>", "side": "bullish|bearish|neutral", '
            '"summary": "<one plain sentence>", "url": "<https://x.com/.../status/... link of that post>"}>]} '
            "Use only posts you actually found. Posts are opinions, not facts — do not add your own view.")


def _grok_text(j):
    txt, urls = j.get("output_text") or "", set(str(u) for u in (j.get("citations") or []) if u)
    for it in j.get("output") or []:
        if not isinstance(it, dict) or it.get("type") != "message":
            continue
        for c in it.get("content") or []:
            if isinstance(c, dict) and c.get("type") == "output_text":
                if not j.get("output_text"):
                    txt += c.get("text") or ""
                for a in c.get("annotations") or []:
                    if isinstance(a, dict) and a.get("url"):
                        urls.add(str(a["url"]))
    return txt, urls


def _grok_fetch(t, name):
    import json as _json
    key = xai_key()
    now = pd.Timestamp.now(tz="UTC")
    frm, to = (now - pd.Timedelta(days=2)).strftime("%Y-%m-%d"), (now + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    why = ""
    for url in XAI_URLS:
        for model in ([os.environ.get("XAI_MODEL")] if os.environ.get("XAI_MODEL") else []) + list(XAI_MODELS):
            body = {"model": model, "input": [{"role": "user", "content": _grok_prompt(t, name)}],
                    "tools": [{"type": "x_search", "from_date": frm, "to_date": to}],
                    "include": ["no_inline_citations"]}
            try:
                r = requests.post(url, json=body, timeout=110,
                                  headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
            except Exception as ex:
                why = f"Grok not reachable ({type(ex).__name__})"
                break                                  # nächste Adresse
            if r.status_code in (400, 404) and "model" in (r.text or "").lower():
                why = f"model {model} not available"
                continue                               # nächstes Modell
            if r.status_code != 200:
                why = {401: "the xAI key was rejected", 403: "this xAI key has no access to X search",
                       429: "xAI rate limit or credit limit reached"}.get(r.status_code,
                                                                          f"xAI answered HTTP {r.status_code}")
                return {"src": "none", "why": why, "fail": True}
            j = r.json() or {}
            txt, urls = _grok_text(j)
            m = re.search(r"\{.*\}", txt or "", re.S)
            if not m:
                return {"src": "none", "why": "Grok gave no readable answer", "fail": True}
            try:
                data = _json.loads(m.group(0))
            except Exception:
                return {"src": "none", "why": "Grok gave no readable answer", "fail": True}
            ids = set(re.findall(r"/status/(\d+)", " ".join(urls)))
            top = []
            for p_ in data.get("top") or []:
                if not isinstance(p_, dict):
                    continue
                u = str(p_.get("url") or "")
                sid = re.findall(r"/status/(\d+)", u)
                # nur Beiträge, deren Link Grok wirklich gelesen hat (in den Quellen der Antwort) — nie erfundene Links
                if not (u.startswith(("https://x.com/", "https://twitter.com/")) and sid and sid[0] in ids):
                    continue
                top.append({"handle": str(p_.get("handle") or "")[:40], "side": str(p_.get("side") or "").lower(),
                            "summary": str(p_.get("summary") or "")[:240], "url": u})
            sp = [_num(data.get(k)) or 0.0 for k in ("bullish", "neutral", "bearish")]
            tot = sum(sp)
            sp = [x / tot * 100 for x in sp] if tot > 0 else [None, None, None]
            use = (j.get("usage") or {}).get("server_side_tool_usage_details") or {}
            return {"src": "real", "sym": t, "bull": sp[0], "neutral": sp[1], "bear": sp[2],
                    "read": _num(use.get("x_posts_fetched")) or _num(data.get("posts_read")),
                    "vs_usual": str(data.get("mentions_vs_usual") or "")[:30],
                    "themes": [str(x)[:28] for x in (data.get("themes") or []) if x][:5],
                    "summary": str(data.get("summary") or "")[:420], "top": top[:4], "model": model,
                    "at": time.time()}
    return {"src": "none", "why": why or "Grok not reachable", "fail": True}


def _grok_job(t, name):
    try:
        val = _grok_fetch(t, name)
    except Exception as ex:
        val = {"src": "none", "why": f"Grok error ({type(ex).__name__})", "fail": True}
    if val.get("fail"):
        _gate_fail("xai")
    else:
        _gate_ok_reset("xai")
    _GROK[t] = (time.time(), 10800 if val.get("src") == "real" else 900, val)
    _GROK_RUN.discard(t)


def grok_x(t, name="", start=True):
    """X-Stimmung zu einer Aktie über Grok. Döner: {"src": "real" | "loading" | "none", …}. Startet den Abruf im
    Hintergrund (start=True) und gibt sofort zurück; die Seite fragt alle paar Sekunden nach."""
    t = str(t or "").upper()
    if not xai_key() or not _HAS_REQ:
        return {"src": "none", "why": "not connected"}
    hit = _GROK.get(t)
    if hit is not None and time.time() - hit[0] < hit[1]:
        return hit[2]
    if t in _GROK_RUN:
        return {"src": "loading"}
    if not _gate_ok("xai"):
        return {"src": "none", "why": _gate_msg("xai", "Grok not available")}
    day = time.strftime("%Y-%m-%d", time.gmtime())
    if _XAI_USE.get("day") != day:
        _XAI_USE.update(day=day, n=0)
    try:
        cap = int(os.environ.get("XAI_DAILY_MAX") or 40)
    except ValueError:
        cap = 40
    if _XAI_USE["n"] >= cap:
        return {"src": "none", "why": f"today's Grok limit of {cap} lookups is used up"}
    if not start:
        return {"src": "none", "why": "not loaded"}
    import threading as _th
    _XAI_USE["n"] += 1
    _GROK_RUN.add(t)
    _th.Thread(target=_grok_job, args=(t, name), daemon=True).start()
    return {"src": "loading"}



# ======================================================================
# v5.69 — Schneller laden: alle Daten einer Aktie parallel vorladen, Watchlist im Hintergrund vorwärmen
# ======================================================================
# Valuation / Stock Brief holten ihre Daten nacheinander (Firma, Abschlüsse, Kurse, Analysten, Peers, SEC, Dividenden …)
# — die Wartezeit war die Summe aller Abfragen. prefetch_symbol startet alle zugleich (die Caches oben sind „single
# flight“, abhängige Abfragen warten aufeinander statt doppelt zu laufen), danach treffen die Seiten nur noch Caches.
# prefetch_bg wärmt beim Lesen einer Aktie die nächsten Watchlist-Aktien leise vor (ein Thread, 2 parallel, je Aktie
# höchstens alle 25 min) — der Wechsel zum nächsten Unternehmen kommt dann aus dem Cache.
_PF_BG = globals().get("_PF_BG") or {"busy": False, "last": {}, "lock": None}


def _pf_jobs(t, peers=None, brief=False):
    def _vals():
        pp = [p for p in (peers or get_peers(t, 5)) if p and p != t]
        get_valuations([t] + pp)
        if brief:
            for p in pp:
                get_history(p)
    jobs = [lambda: info_shared(t), lambda: get_company_detail(t), lambda: get_statements(t), lambda: get_history(t),
            lambda: get_history("SPY"), lambda: get_analyst(t), _vals, lambda: get_sec_quarterly(t), lambda: get_latest_basis(t),
            lambda: get_yf_quarterly_fin(t), lambda: get_history_max(t), lambda: get_dividends(t),
            lambda: get_risk_free(), lambda: get_history("^TNX"), lambda: get_revenue_breakdown(t),
            lambda: get_earnings_info(t), lambda: get_analyst_detail(t), lambda: get_quarterly(t)]
    if brief:
        jobs += [lambda: get_share_profile(t), lambda: get_insiders(t), lambda: get_short_interest(t),
                 lambda: company_news_more(t), lambda: get_news_pulse(t), lambda: get_sentiment(t)]
    return jobs


def _pf_run(job):
    try:
        job()
    except Exception:
        pass


def prefetch_symbol(t, peers=None, brief=False, workers=6):
    """Alle Daten einer Aktie gleichzeitig holen (Ergebnis landet in den Caches). Gibt die Dauer in Sekunden zurück."""
    if not t:
        return 0.0
    t0 = time.time()
    _pmap(_pf_run, _pf_jobs(t, peers, brief), workers=workers)
    return time.time() - t0


def prefetch_bg(tickers, brief=False, max_n=6):
    """Nächste Aktien (Watchlist) leise im Hintergrund vorladen — ein Thread für die ganze App, 2 Abfragen parallel."""
    import threading as _th
    if _PF_BG.get("lock") is None:
        _PF_BG["lock"] = _th.Lock()
    now = time.time()
    todo = [t for t in dict.fromkeys(tickers or []) if t and now - _PF_BG["last"].get(t, 0) > 1500
            and not (t.startswith("^") or "=" in t or t.endswith("-USD"))][:max_n]     # nur Aktien (kein Index / FX / Krypto)
    if not todo:
        return
    with _PF_BG["lock"]:
        if _PF_BG["busy"]:
            return
        _PF_BG["busy"] = True

    def run():
        try:
            for t in todo:
                _PF_BG["last"][t] = time.time()
                prefetch_symbol(t, brief=brief, workers=2)
                time.sleep(0.3)
        finally:
            _PF_BG["busy"] = False
    _th.Thread(target=run, daemon=True, name="pulse-prefetch").start()
