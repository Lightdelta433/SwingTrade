# -*- coding: utf-8 -*-
"""Pulse v5.25 — Macro & Economic Data (Markets sekmesi, Global Macro haritasının hemen altı).

Sahibin kararı (v5.24): yalnızca 3 ana konu — Banking & Finance · Consumer · Labor Market — ve her konuda TradingView
tarzı alt grafikler. Seçim tamamen tarayıcıda (konu / alt grafik / zaman aralığı düğmeleri, açılır liste yok).

Kaynaklar — yalnızca Streamlit Cloud'dan erişilebilen resmi, ücretsiz arayüzler (FRED ve IMF bu sunucuya yanıt
vermiyor → kullanılmaz):
  • OECD KEI (aylık): ABD / euro bölgesi / Çin / Almanya / İngiltere / İtalya / Japonya — kısa ve uzun vadeli faiz,
    işsizlik, istihdam, saatlik kazanç, perakende satış hacmi, tüketici güveni.
  • BLS Public Data API v1 (anahtarsız): tarım dışı istihdam (payrolls), işsizlik oranı, ortalama saatlik kazanç;
    BLS yanıt vermezse DBnomics'teki BLS yansısı, o da yoksa OECD (hane anketi istihdamı · imalat kazançları).
  • FRED'in günlük GitHub yansısı (v5.25): GitHub Actions FRED'den kişisel gelir / tüketim / tasarruf oranını
    (BEA verisi) 6 saatte bir çeker, 'data' dalına yazar; uygulama raw.githubusercontent.com'dan okur.
  • BEA API (aynı seriler, isteğe bağlı): ücretsiz BEA_API_KEY varsa yedek olarak kullanılır.
  • Dünya Bankası: ticari banka kredi faizi (FR.INR.LEND), altın rezervlerinin değeri (toplam rezerv − altın hariç).
  • ECB Data Portal: 3 aylık Euribor (OECD euro bölgesi faizinin yedeği).
  • Global Macro anlık görüntüsü (macro.py): ülke bazında işsizlik ve politika faizi (OECD · BIS · Dünya Bankası).
Değer UYDURULMAZ: kaynak vermezse grafik / ülke 'n/a' kalır ve nedeni gösterilir. Ham veri diske yazılır
(.pulse_data/econ_snapshot.json), 3 saatte bir arka planda yenilenir; başarısız kaynak 10 dakikada (BLS: 60 dk —
günlük kota) bir yeniden denenir. Streamlit içe aktarılmaz. Modül durumu globals().get ile yazılır → app.py sürüm
değişince importlib.reload ile güvenle yeniden yükleyebilir.
"""
import csv
import io
import json
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timezone

try:
    import requests
except Exception:  # pragma: no cover
    requests = None

try:
    import macro as mc
except Exception:  # pragma: no cover — macro.py yoksa ülke karşılaştırmaları boş kalır
    mc = None

ECON_VERSION = "5.73"
DATA_DIR = os.environ.get("PULSE_DATA_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                           ".pulse_data")
SNAP_NAME = "econ_snapshot.json"
TTL = 3 * 3600
RETRY_FAIL = 20 * 60
RETRY_PART = 10 * 60                    # başarısız kaynaklar bu aralıkla yeniden denenir
RETRY_GAP = {"bls": 60 * 60}            # BLS v1: günlük istek kotası → en çok saatte bir
START = "2000-01"                       # 'All' = 2000'den bugüne (BLS v1: son 10 yıl)
_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
       "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")

OECD_BASE = "https://sdmx.oecd.org/public/rest/"
OECD_AREAS = ("USA", "EA20", "CHN", "DEU", "GBR", "ITA", "JPN")
OECD_MEAS = ("IR3TIB", "IRLT", "UNEMP", "EMP", "H_EARN", "TOVM", "CCICP")
BLS_URL = "https://api.bls.gov/publicAPI/v1/timeseries/data/"
BLS_SER = {"CES0000000001": "ce", "LNS14000000": "ln", "CES0500000003": "ce"}    # kimlik → DBnomics veri kümesi
BLS_GH = {"CES0000000001": "PAYEMS", "LNS14000000": "UNRATE", "CES0500000003": "CES0500000003"}  # → FRED-Mirror
DBN_URL = "https://api.db.nomics.eu/v22/series"
BEA_URL = "https://apps.bea.gov/api/data/"
BEA_SER = ("A065RC", "DPCERC", "A072RC")        # kişisel gelir · tüketim harcaması (PCE) · tasarruf oranı (%)
WB_URL = "https://api.worldbank.org/v2/country/all/indicator/{code}"
ECB_URL = "https://data-api.ecb.europa.eu/service/data/{flow}/{key}"
ECB_SER = {"EUR3M": ("FM", "M.U2.EUR.RT.MM.EURIBOR3MD_.HSTA")}       # 3 aylık Euribor, aylık ortalama
# v5.25: FRED'in GitHub yansısı — .github/workflows/econ-data.yml 6 saatte bir FRED'den çeker ve "data" dalına yazar
GH_DATA_URL = os.environ.get("PULSE_ECON_DATA_URL") or \
    "https://raw.githubusercontent.com/Lightdelta433/SwingTrade/data/econ_us.json"
GH_SER = ("PI", "PCE", "PSAVERT")

SRC_NAMES = {"oecd": "OECD", "bls": "BLS", "gh": "FRED (daily mirror)", "bea": "BEA", "wb": "World Bank", "ecb": "ECB"}

# ----------------------------------------------------------------------
# Renkler (TradingView ekonomi grafikleri) ve konular / grafikler
# ----------------------------------------------------------------------
TEAL, PINK, ORANGE, VIOLET, BLUE = "#22AB94", "#EC407A", "#FF9800", "#9575CD", "#448AFF"
LILAC, GOLD, PURPLE, BROWN, LBLUE = "#7E57C2", "#F9C02F", "#AB47BC", "#6D4422", "#2962FF"
CYAN, RED, AMBER = "#26C6DA", "#F7525F", "#FFB74D"

# v5.30: + Economic Growth (GSYH ısı haritası, getiri eğrisi, resesyon göstergeleri) ve Trade & Capital Flows (sahibin isteği)
TOPICS = [{"k": "bank", "n": "Banking & Finance"}, {"k": "con", "n": "Consumer"}, {"k": "lab", "n": "Labor Market"},
          {"k": "gdp", "n": "Economic Growth"}, {"k": "trade", "n": "Trade & Capital Flows"}]
# ısı haritası: 10 büyük ekonomi (ISO3, FRED yedeği reel GSYH seviyesi; Çin yalnızca OECD)
HEAT = [("USA", "GDPC1"), ("CHN", None), ("DEU", "CLVMNACSCAB1GQDE"), ("JPN", "JPNRGDPEXP"), ("GBR", "NGDPRSAXDCGBQ"),
        ("IND", "NGDPRNSAXDCINQ"), ("FRA", "CLVMNACSCAB1GQFR"), ("RUS", "NGDPRNSAXDCRUQ"), ("ITA", "CLVMNACSCAB1GQIT"),
        ("CAN", "NGDPRSAXDCCAQ")]
HEAT_START = 2010


def _s(r, n, t, c, a="l", u="%", n2=None, **kw):
    """Seri: r = kaynak referansı ('o:ÖLÇÜ:BÖLGE[:yoy|mom|diff]', 'l:BLS-kimliği[:…]', 'a:BEA-kodu[:…]', 'e:ANAHTAR',
    'g:FRED-kimliği[:…]', 'd:REF1,REF2' fark; '|' = sıradaki yedek; '/1000' = bölen). n2 = yedek kaynak kullanılırken
    gösterilen ad. kw: u2 (yedekte birim), neg (sıfırın altı rengi), tag ([pozitif, negatif] KPI etiketi)."""
    d = {"r": r, "n": n, "t": t, "c": c, "a": a, "u": u}
    if n2:
        d["n2"] = n2
    d.update({k: v for k, v in kw.items() if v is not None})
    return d


def _rec(cid, tp):
    """ABD işgücü piyasası resesyon göstergeleri (Labor Market ve Economic Growth'ta aynı grafik)."""
    return {"id": cid, "tp": tp, "lab": "Recession indicators", "title": "US Labor Market Recession Indicators",
            "sub": "Initial claims for unemployment insurance, monthly average of the weekly figures (bars) · unemployment "
                   "rate, % (line, right) · 10Y / All: one point per year (latest month)",
            "src": "US Department of Labor · BLS via FRED", "kind": "ts", "tf": "10Y", "yagg": True,
            "need": ["gh", "bls", "oecd"],
            "ser": [_s("g:ICSA/1000", "Initial jobless claims", "bar", PINK, "l", "k"),
                    _s("g:UNRATE|l:LNS14000000|o:UNEMP:USA", "Unemployment rate", "line", ORANGE, "r")]}


# kind: ts = zaman serisi (çubuk / çizgi / alan, iki eksen) · xb = ülke çubukları (x ekseninde bayraklar)
# need = grafiğin dayandığı kaynaklar (boşsa bileşen nedenini bunlardan gösterir)
CHARTS = [
    # ---- Banking & Finance
    {"id": "bank_rates", "tp": "bank", "lab": "Key rates vs lending rates",
     "title": "Key Interest Rates & Average Lending Rates",
     "sub": "Central bank policy rate vs average lending rate of commercial banks, % per year · latest per country",
     "src": "BIS · World Bank", "kind": "xb", "x": "rates", "u": "%", "need": ["wb"],
     "ser": [{"n": "Policy rate", "c": PINK}, {"n": "Average lending rate", "c": LILAC}]},
    {"id": "bank_gold", "tp": "bank", "lab": "Central bank gold", "title": "Central Bank Gold Reserves",
     "sub": "Value of official gold holdings, USD bn · total reserves minus reserves excl. gold (year-end London price)",
     "src": "World Bank (IMF IFS)", "kind": "xb", "x": "gold", "u": "$bn", "need": ["wb"],
     "ser": [{"n": "Gold reserves", "c": GOLD}]},
    {"id": "bank_short", "tp": "bank", "lab": "Short-term rates US · EU · China",
     "title": "Short-Term Interest Rates: US · Euro Area · China",
     "sub": "3-month interbank rates, % per year · monthly average", "src": "OECD · ECB", "kind": "ts", "tf": "5Y",
     "need": ["oecd", "ecb"],
     "ser": [_s("o:IR3TIB:USA", "United States", "line", ORANGE),
             _s("o:IR3TIB:EA20|e:EUR3M", "Euro area", "line", LBLUE),
             _s("o:IR3TIB:CHN", "China", "line", PURPLE)]},
    {"id": "bank_10y", "tp": "bank", "lab": "10Y bond yields", "title": "10-Year Government Bond Yields",
     "sub": "Long-term government bond yields, % per year · monthly average", "src": "OECD", "kind": "ts", "tf": "5Y",
     "need": ["oecd"],
     "ser": [_s("o:IRLT:USA", "United States", "line", ORANGE), _s("o:IRLT:DEU", "Germany", "line", LBLUE),
             _s("o:IRLT:GBR", "United Kingdom", "line", TEAL), _s("o:IRLT:ITA", "Italy", "line", VIOLET),
             _s("o:IRLT:JPN", "Japan", "line", PINK)]},
    # ---- Consumer
    {"id": "con_inc", "tp": "con", "lab": "US income & spending", "title": "US Personal Income & Consumer Spending",
     "sub": "Personal income and consumer spending, % change on the month (bars) · personal saving rate, % (line, right)",
     "src": "BEA via FRED", "kind": "ts", "tf": "1Y", "need": ["gh", "bea"],
     "ser": [_s("g:PI:mom|a:A065RC:mom", "Personal income, MoM", "bar", TEAL),
             _s("g:PCE:mom|a:DPCERC:mom", "Personal spending, MoM", "bar", PINK),
             _s("g:PSAVERT|a:A072RC", "Personal saving rate", "line", ORANGE, "r")]},
    {"id": "con_retail", "tp": "con", "lab": "US retail sales", "title": "US Retail Sales",
     "sub": "Retail and food services sales, USD bn per month (bars) · % change on a year earlier (blue line, right) · "
            "10Y / All: one bar per year (latest month)",
     "src": "US Census Bureau via FRED", "kind": "ts", "tf": "10Y", "yagg": True, "need": ["gh", "oecd"],
     "src2": "OECD (Census data — FRED mirror not reachable)",
     "sub2": "Retail trade volume excl. motor vehicles, index (bars) · % change on a year earlier (line, right)",
     "ser": [_s("g:RSAFS/1000|o:TOVM:USA", "Retail sales", "bar", BROWN, "l", "$bn", n2="Retail sales volume",
                u2=""),
             _s("g:RSAFS:yoy|o:TOVM:USA:yoy", "Retail sales, YoY", "line", LBLUE, "r")]},
    {"id": "con_conf", "tp": "con", "lab": "Consumer confidence", "title": "Consumer Confidence Index",
     "sub": "Composite consumer confidence — US: University of Michigan survey · euro area: European Commission survey",
     "src": "OECD", "kind": "ts", "tf": "10Y", "need": ["oecd"],
     "ser": [_s("o:CCICP:USA", "United States", "area", TEAL, "l", ""),
             _s("o:CCICP:EA20", "Euro area (balance, right)", "line", LBLUE, "r", "")]},
    # ---- Labor Market
    {"id": "lab_world", "tp": "lab", "lab": "Global unemployment", "title": "Global Unemployment",
     "sub": "Unemployment rate, % of the labour force · latest release per country (G20)",
     "src": "OECD · World Bank", "kind": "xb", "x": "macro:unemp", "u": "%", "need": [],
     "ser": [{"n": "Unemployment rate", "c": VIOLET}]},
    {"id": "lab_nfp", "tp": "lab", "lab": "US jobs & unemployment", "title": "US Jobs Created & Unemployment",
     "sub": "Nonfarm payrolls, monthly change in thousands (bars) · unemployment rate and average hourly earnings MoM, "
            "% (lines, right)",
     "src": "BLS", "kind": "ts", "tf": "1Y", "need": ["bls", "oecd"],
     "src2": "OECD (BLS not reachable)",
     "sub2": "Employment, monthly change in thousands — household survey (bars) · unemployment rate and hourly "
             "earnings in manufacturing MoM, % (lines, right)",
     "ser": [_s("l:CES0000000001:diff|o:EMP:USA:diff", "Nonfarm payrolls", "bar", BLUE, "l", "k",
                n2="Employment change"),
             _s("l:LNS14000000|o:UNEMP:USA", "Unemployment rate", "line", TEAL, "r"),
             _s("l:CES0500000003:mom|o:H_EARN:USA:mom", "Hourly earnings, MoM", "line", VIOLET, "r",
                n2="Hourly earnings (manufacturing), MoM")]},
    _rec("lab_rec", "lab"),
    {"id": "lab_wage", "tp": "lab", "lab": "US hourly earnings YoY", "title": "US Average Hourly Earnings, YoY",
     "sub": "Average hourly earnings of all private employees, % change on a year earlier", "src": "BLS",
     "kind": "ts", "tf": "5Y", "need": ["bls", "oecd"], "src2": "OECD (BLS not reachable)",
     "sub2": "Hourly earnings in manufacturing, % change on a year earlier",
     "ser": [_s("l:CES0500000003:yoy|o:H_EARN:USA:yoy", "Hourly earnings, YoY", "area", VIOLET,
                n2="Hourly earnings (manufacturing), YoY")]},
    {"id": "lab_area", "tp": "lab", "lab": "Unemployment US · EU · Japan", "title": "Unemployment Rate Over Time",
     "sub": "Unemployment rate, % of the labour force · monthly", "src": "OECD", "kind": "ts", "tf": "10Y",
     "need": ["oecd"],
     "ser": [_s("l:LNS14000000|o:UNEMP:USA", "United States", "line", TEAL), _s("o:UNEMP:EA20", "Euro area", "line", LBLUE),
             _s("o:UNEMP:DEU", "Germany", "line", AMBER), _s("o:UNEMP:GBR", "United Kingdom", "line", VIOLET),
             _s("o:UNEMP:JPN", "Japan", "line", PINK)]},
    # ---- Economic Growth (v5.30)
    {"id": "gdp_heat", "tp": "gdp", "lab": "GDP growth heatmap", "title": "GDP Growth Heatmap, YoY",
     "sub": "Real GDP, % change on the same quarter a year earlier · 10 largest economies · teal = faster, brown = "
            "slower growth", "src": "OECD · national statistics via FRED", "kind": "hm", "tf": "1Y",
     "need": ["oecd", "gh"]},
    {"id": "gdp_curve", "tp": "gdp", "lab": "Yield curve inversion", "title": "US Treasury Yield Curve Inversion",
     "sub": "10-year minus 2-year Treasury yield, percentage points, monthly average · below zero (red) = inverted "
            "curve, a classic recession warning", "src": "US Treasury via FRED", "kind": "ts", "tf": "10Y",
     "need": ["gh", "oecd"], "src2": "OECD (FRED mirror not reachable)",
     "sub2": "10-year government bond yield minus 3-month interbank rate, percentage points · below zero = inverted",
     "ser": [_s("g:T10Y2Y|d:o:IRLT:USA,o:IR3TIB:USA", "10Y − 2Y spread", "line", TEAL, n2="10Y − 3M spread",
                neg=RED)]},
    _rec("gdp_rec", "gdp"),
    # ---- Trade & Capital Flows (v5.30)
    {"id": "trade_bal", "tp": "trade", "lab": "US trade balance", "title": "US Trade Balance",
     "sub": "Goods and services, balance-of-payments basis, USD bn per month · balance (bars) · exports and imports "
            "(lines, right)", "src": "US Census Bureau · BEA via FRED", "kind": "ts", "tf": "1Y", "need": ["gh"],
     "ser": [_s("g:BOPGSTB/1000", "Trade balance", "bar", PINK, "l", "$bn"),
             _s("g:BOPTEXP/1000", "US exports", "line", ORANGE, "r", "$bn"),
             _s("g:BOPTIMP/1000", "US imports", "line", CYAN, "r", "$bn")]},
    {"id": "trade_cap", "tp": "trade", "lab": "Foreign debt & capital flows",
     "title": "USA: Foreign Debt & Net Capital Inflows",
     "sub": "Net capital inflows — net increase in US liabilities to foreigners, USD bn per quarter (left; red = net "
            "outflow) · gross external debt position, USD tn at quarter end (right)",
     "src": "BEA (financial account) via FRED · US Treasury TIC (gross external debt) — daily mirror", "kind": "ts",
     "tf": "10Y", "need": ["gh"],
     "ser": [_s("g:IEAI/1000", "Net capital inflows", "line", TEAL, "l", "$bn", neg=RED),
             _s("g:TICEXTDEBT/1000", "Gross external debt", "line", PURPLE, "r", "$bn")]},
    {"id": "trade_ita", "tp": "trade", "lab": "International transactions", "title": "USA: International Transactions",
     "sub": "Current account and its parts, USD bn per quarter · goods, services, primary and secondary income "
            "(stacked bars) · current account balance (line)", "src": "BEA via FRED", "kind": "ts", "tf": "5Y",
     "stack": True, "need": ["gh"],
     "ser": [_s("g:IEABCG/1000", "Goods", "bar", "#81C784", "l", "$bn"),
             _s("g:IEABCS/1000", "Services", "bar", "#4DD0E1", "l", "$bn"),
             _s("g:IEABCPI/1000", "Primary income", "bar", "#CE93D8", "l", "$bn"),
             _s("g:IEABCSI/1000", "Secondary income", "bar", BLUE, "l", "$bn"),
             _s("g:IEABC/1000", "Current account", "line", ORANGE, "l", "$bn")]},
    {"id": "trade_niip", "tp": "trade", "lab": "Net international investment position",
     "title": "US Net International Investment Position",
     "sub": "US assets abroad minus foreign-owned US assets, USD at quarter end · below zero = net debtor to the rest "
            "of the world (bars) · assets and liabilities (lines, right)", "src": "BEA via FRED", "kind": "ts",
     "tf": "10Y", "need": ["gh"],
     "ser": [_s("g:IIPUSNETIQ/1000", "Net position", "bar", TEAL, "l", "$bn", neg=RED,
                tag=["net creditor", "net debtor"]),
             _s("g:IIPUSASSQ/1000", "US assets abroad", "line", TEAL, "r", "$bn"),
             _s("g:IIPUSLIAQ/1000", "US liabilities", "line", AMBER, "r", "$bn")]},
]
CHART_IDS = [c["id"] for c in CHARTS]


# ----------------------------------------------------------------------
# Yardımcılar
# ----------------------------------------------------------------------
def _now():
    return datetime.now(timezone.utc)


def _num(v):
    try:
        x = float(str(v).replace(",", "")) if isinstance(v, str) else float(v)
    except (TypeError, ValueError):
        return None
    if x != x or x in (float("inf"), float("-inf")):
        return None
    return x


def _rnd(x, sig=5):
    return float(f"{x:.{sig}g}")


def _headers(accept=None):
    return {"User-Agent": _UA, "Accept": accept or "text/csv, application/json;q=0.9, */*;q=0.5",
            "Accept-Language": "en-US,en;q=0.9"}


def _get(url, params=None, accept=None, timeout=20):
    """GET → (durum kodu, metin). Ağ / kütüphane yoksa (0, ''). TLS doğrulaması her zaman açık."""
    if requests is None:
        return 0, ""
    try:
        r = requests.get(url, params=params, headers=_headers(accept), timeout=timeout)
        return r.status_code, r.text or ""
    except Exception:
        return 0, ""


def _post(url, body, timeout=30):
    """JSON POST → (durum kodu, metin)."""
    if requests is None:
        return 0, ""
    try:
        h = _headers("application/json")
        h["Content-Type"] = "application/json"
        r = requests.post(url, data=json.dumps(body), headers=h, timeout=timeout)
        return r.status_code, r.text or ""
    except Exception:
        return 0, ""


_ERR = globals().get("_ERR") or {}      # kaynak → son başarısızlık nedeni (bileşende gösterilir)
_KEYS = globals().get("_KEYS") or {"bea": os.environ.get("BEA_API_KEY", "")}


def _note(src, st_):
    _ERR[src] = "no connection / timeout" if not st_ else ("rate limited (HTTP 429)" if st_ == 429 else f"HTTP {st_}")


def _get_retry(url, params=None, accept=None, timeout=20, src=None):
    """Bir kez yeniden dener (429 → 4 sn bekler). src verilirse başarısızlık nedeni _ERR'e yazılır."""
    st_, txt = _get(url, params, accept, timeout)
    if st_ in (0, 429, 500, 502, 503, 504):
        time.sleep(4.0 if st_ == 429 else 1.5)
        st_, txt = _get(url, params, accept, timeout)
    if src and st_ != 200:
        _note(src, st_)
    return st_, txt


def set_keys(bea=None):
    """Streamlit Secrets'taki ücretsiz BEA_API_KEY. Anahtar loglanmaz, diske yazılmaz; değişirse BEA hemen denenir."""
    k = str(bea or "").strip()
    if k != _KEYS.get("bea"):
        _KEYS["bea"] = k
        with _LOCK:
            _ST["last_try"] = 0.0
            snap = _ST.get("snap") or {}
            if isinstance(snap.get("bea"), dict):
                snap["bea"]["tried"] = 0


def _mdate(y, m):
    return f"{int(y):04d}-{int(m):02d}-01"


def _period_to_date(tp):
    tp = str(tp or "").strip()
    m = re.match(r"^(\d{4})-(\d{2})$", tp) or re.match(r"^(\d{4})M(\d{2})$", tp)
    if m:
        return _mdate(m.group(1), m.group(2))
    m = re.match(r"^(\d{4})-?Q([1-4])$", tp)              # v5.30: çeyrek → çeyreğin ilk ayı
    if m:
        return _mdate(m.group(1), (int(m.group(2)) - 1) * 3 + 1)
    m = re.match(r"^(\d{4})-(\d{2})-\d{2}$", tp)
    return _mdate(m.group(1), m.group(2)) if m else None


def _sdmx_rows(text):
    if mc is not None:
        try:
            return mc.parse_sdmx(text)
        except Exception:
            return []
    rows = []
    for r in csv.DictReader(io.StringIO((text or "").lstrip("﻿"))):
        rows.append({str(k).split(":")[0].strip().upper(): v for k, v in r.items() if k})
    return rows


def _series(obs, f="m"):
    """{tarih: v} → kompakt ham seri {'f': 'm' | 'q', 'o': [[tarih, v]]} (START'tan itibaren)."""
    o = [[d, _rnd(v)] for d, v in sorted(obs.items()) if d >= START + "-01"]
    return {"f": f, "o": o} if o else None


def _is_quarterly(dates):
    """Tarihler yalnızca çeyrek başı aylarında ve aralar ≥ 3 ay ise çeyreklik."""
    if len(dates) < 3:
        return False
    ms = [int(d[5:7]) for d in dates]
    gaps = [_gidx(b) - _gidx(a) for a, b in zip(dates, dates[1:])]
    return all(m in (1, 4, 7, 10) for m in ms) and min(gaps) >= 3


# ----------------------------------------------------------------------
# OECD KEI — aylık seriler
# ----------------------------------------------------------------------
def parse_oecd(rows):
    """KEI satırları → {'ÖLÇÜ:BÖLGE:tür': ham seri} (tür: lvl / yoy / mom; ülke-ölçü başına en uygun seri)."""
    pref_act = {"BTE": 4, "G47": 4, "_T": 3, "_Z": 3, "": 2, "C": 1}
    groups = {}
    for r in rows:
        if str(r.get("FREQ") or "M").upper() != "M":
            continue
        meas = str(r.get("MEASURE") or "").upper()
        area = str(r.get("REF_AREA") or "").upper()
        if meas not in OECD_MEAS:
            continue
        kind = {"GY": "yoy", "G1": "mom", "_Z": "lvl", "": "lvl"}.get(str(r.get("TRANSFORMATION") or "").upper())
        if kind is None or (meas in ("UNEMP", "IR3TIB", "IRLT", "CCICP", "EMP") and kind != "lvl"):
            continue
        d = _period_to_date(r.get("TIME_PERIOD"))
        v = _num(r.get("OBS_VALUE"))
        if not d or v is None:
            continue
        unit, act = str(r.get("UNIT_MEASURE") or "").upper(), str(r.get("ACTIVITY") or "").upper()
        adj = str(r.get("ADJUSTMENT") or "").upper()
        groups.setdefault((meas, area, kind, unit, act, adj), {})[d] = v
    best = {}
    for (meas, area, kind, unit, act, adj), obs in groups.items():
        rank = (pref_act.get(act, 0), adj == "Y", unit in ("IX", "PA", "PT_LF", "PB", "GR", "PS"), len(obs))
        k = f"{meas}:{area}:{kind}"
        if k not in best or rank > best[k][0]:
            best[k] = (rank, obs)
    out = {}
    for k, (_, obs) in best.items():
        s = _series(obs)
        if s:
            out[k] = s
    return out


def fetch_oecd():
    """Tek istek: 7 bölge × 7 ölçü, 2000'den bugüne (OECD sınırı: saatte 60 istek)."""
    _ERR.pop("oecd", None)
    if mc is None:
        _ERR["oecd"] = "macro.py missing"
        return {}, False
    agency, flow, ver = mc.OECD_FLOW
    dims = None
    try:                                # Global Macro modülü boyut sırasını öğrendiyse onu kullan
        dims = ((mc._ST.get("snap") or {}).get("oecd_dims")) or None
    except Exception:
        dims = None
    sel = {"REF_AREA": "+".join(OECD_AREAS), "FREQ": "M", "MEASURE": "+".join(OECD_MEAS),
           "TRANSFORMATION": "_Z+GY+G1"}
    key = ".".join(sel.get(d, "") for d in (dims or mc.OECD_DIMS))
    url = f"{OECD_BASE}data/{agency},{flow},{ver}/{key}"
    prm = {"startPeriod": START, "dimensionAtObservation": "AllDimensions", "format": "csvfile"}
    st_, txt = _get(url, params=prm, timeout=90)
    if st_ in (0, 429, 503):
        time.sleep(8.0)
        st_, txt = _get(url, params=prm, timeout=90)
    if st_ != 200:
        _note("oecd", st_)
        return {}, False
    d = parse_oecd(mc.parse_sdmx(txt))
    if not d:
        _ERR["oecd"] = "no monthly rows in the answer"
    try:                                # v5.30: çeyreklik reel GSYH (ısı haritası) — ikinci, küçük istek
        selq = {"REF_AREA": "+".join(iso for iso, _ in HEAT), "FREQ": "Q", "MEASURE": "B1GQ_Q"}
        keyq = ".".join(selq.get(x, "") for x in (dims or mc.OECD_DIMS))
        sq, tq = _get(f"{OECD_BASE}data/{agency},{flow},{ver}/{keyq}", timeout=90,
                      params={"startPeriod": f"{HEAT_START - 1}-Q1", "dimensionAtObservation": "AllDimensions",
                              "format": "csvfile"})
        if sq == 200:
            d.update(parse_oecd_q(mc.parse_sdmx(tq)))
    except Exception:
        pass
    need = ("IR3TIB:USA:lvl", "UNEMP:USA:lvl", "TOVM:USA:lvl", "CCICP:USA:lvl")
    return d, all(k in d for k in need)


def parse_oecd_q(rows):
    """KEI çeyreklik GSYH satırları → {'GDPQ:ISO3': ham çeyreklik YoY serisi} (hazır YoY 'GY' yoksa seviyeden)."""
    groups = {}
    for r in rows:
        if str(r.get("FREQ") or "").upper() != "Q" or str(r.get("MEASURE") or "").upper() not in ("B1GQ_Q", "B1GQ"):
            continue
        d, v = _period_to_date(r.get("TIME_PERIOD")), _num(r.get("OBS_VALUE"))
        if not d or v is None:
            continue
        key = (str(r.get("REF_AREA") or "").upper(), str(r.get("TRANSFORMATION") or "").upper(),
               str(r.get("UNIT_MEASURE") or "").upper(), str(r.get("ADJUSTMENT") or "").upper())
        groups.setdefault(key, {})[d] = v
    best = {}
    for (area, tr, _unit, adj), obs in groups.items():
        if tr == "GY":
            yo = dict(obs)
        elif tr in ("_Z", ""):
            yo = {}
            for d, v in obs.items():
                b = obs.get(f"{int(d[:4]) - 1:04d}{d[4:]}")
                if b:
                    yo[d] = (v / b - 1) * 100
        else:
            continue
        if yo:
            rank = (max(yo), tr == "GY", adj == "Y", len(yo))
            if area not in best or rank > best[area][0]:
                best[area] = (rank, yo)
    out = {}
    for area, (_, yo) in best.items():
        ser = _series(yo, "q")
        if ser:
            out[f"GDPQ:{area}"] = ser
    return out


# ----------------------------------------------------------------------
# BLS (API v1, anahtarsız) → yedek DBnomics
# ----------------------------------------------------------------------
def parse_bls(text):
    """BLS API yanıtı → ({kimlik: ham seri}, hata metni)."""
    try:
        js = json.loads(text or "")
    except ValueError:
        return {}, "unexpected answer"
    if str(js.get("status") or "") != "REQUEST_SUCCEEDED":
        msg = " ".join(str(m) for m in (js.get("message") or []))[:90]
        return {}, msg or "request not processed"
    out = {}
    for s in ((js.get("Results") or {}).get("series") or []):
        obs = {}
        for d in s.get("data") or []:
            per = str(d.get("period") or "")
            if not re.match(r"^M(0[1-9]|1[0-2])$", per):
                continue
            v = _num(d.get("value"))
            if v is not None:
                obs[_mdate(d.get("year"), per[1:])] = v
        ser = _series(obs)
        if ser:
            out[str(s.get("seriesID") or "")] = ser
    return out, ""


def parse_dbnomics(text):
    """DBnomics v22 yanıtı → {kimlik: ham seri} ('BLS/ce/CES…' → 'CES…')."""
    try:
        js = json.loads(text or "")
    except ValueError:
        return {}
    out = {}
    for doc in ((js.get("series") or {}).get("docs") or []):
        code = str(doc.get("series_code") or "")
        obs = {}
        for p, v in zip(doc.get("period") or [], doc.get("value") or []):
            d, x = _period_to_date(p), _num(v)
            if d and x is not None:
                obs[d] = x
        ser = _series(obs)
        if code and ser:
            out[code] = ser
    return out


def fetch_bls(cy=None):
    cy = cy or _now().year
    _ERR.pop("bls", None)
    res = {}
    st_, txt = _post(BLS_URL, {"seriesid": list(BLS_SER), "startyear": str(cy - 9), "endyear": str(cy)}, timeout=40)
    if st_ == 200:
        res, err = parse_bls(txt)
        if err:
            _ERR["bls"] = "BLS: " + err
    else:
        _note("bls", st_)
    miss = [s for s in BLS_SER if s not in res]
    if miss:                            # DBnomics'teki BLS yansısı (günlük güncellenir)
        ids = ",".join(f"BLS/{BLS_SER[s]}/{s}" for s in miss)
        s2, t2 = _get_retry(DBN_URL, params={"series_ids": ids, "observations": 1, "format": "json"},
                            accept="application/json", timeout=30)
        if s2 == 200:
            for k, v in parse_dbnomics(t2).items():
                if k in miss:
                    res[k] = v
        elif "bls" not in _ERR:
            _note("bls", s2)
    miss = [s for s in BLS_SER if s not in res]
    if miss:                            # v5.73: FRED-Mirror (GitHub Action) — dieselben BLS-Reihen über FRED
        s3, t3 = _get_retry(GH_DATA_URL, params={"t": int(time.time() // 600)}, accept="application/json",
                            timeout=25)
        if s3 == 200:
            gd, gt = parse_gh(t3)
            if gd and (not gt or time.time() - gt < 10 * 86400):
                for k in miss:
                    if BLS_GH.get(k) in gd:
                        res[k] = gd[BLS_GH[k]]
    if all(s in res for s in BLS_SER):
        _ERR.pop("bls", None)
    return res, all(s in res for s in BLS_SER)


# ----------------------------------------------------------------------
# BEA (ücretsiz anahtar: BEA_API_KEY) — NIPA tablo 2.6, aylık
# ----------------------------------------------------------------------
def parse_bea(text):
    try:
        js = json.loads(text or "")
    except ValueError:
        return {}, "unexpected answer"
    res = (js.get("BEAAPI") or {}).get("Results") or {}
    if isinstance(res, list):
        res = res[0] if res else {}
    err = res.get("Error") or (js.get("BEAAPI") or {}).get("Error")
    if err:
        return {}, str((err or {}).get("APIErrorDescription") or "API error")[:90]
    per = {}
    for r in res.get("Data") or []:
        code = str(r.get("SeriesCode") or "")
        if code not in BEA_SER:
            continue
        d, v = _period_to_date(r.get("TimePeriod")), _num(r.get("DataValue"))
        if d and v is not None:
            per.setdefault(code, {})[d] = v
    out = {}
    for code, obs in per.items():
        s = _series(obs)
        if s:
            out[code] = s
    return out, ""


def fetch_bea(cy=None):
    cy = cy or _now().year
    _ERR.pop("bea", None)
    key = _KEYS.get("bea")
    if not key:
        _ERR["bea"] = "needs a free BEA_API_KEY"
        return {}, True                 # ohne Schlüssel kein Fehler: der FRED-Spiegel liefert dieselben BEA-Daten
    years = ",".join(str(y) for y in range(int(START[:4]), cy + 1))
    prm = {"UserID": key, "method": "GetData", "DataSetName": "NIPA", "TableName": "T20600", "Frequency": "M",
           "Year": years, "ResultFormat": "JSON"}
    st_, txt = _get_retry(BEA_URL, params=prm, accept="application/json", timeout=60, src="bea")
    if st_ != 200:
        return {}, False
    d, err = parse_bea(txt)
    if err:
        _ERR["bea"] = "BEA: " + err
    return d, all(c in d for c in BEA_SER)


# ----------------------------------------------------------------------
# FRED'in GitHub yansısı (GitHub Actions 6 saatte bir FRED'den çeker; Streamlit Cloud FRED'e ulaşamıyor)
# ----------------------------------------------------------------------
def parse_gh(text):
    """econ_us.json → ({kimlik: ham seri}, dosya zamanı)."""
    try:
        js = json.loads(text or "")
    except ValueError:
        return {}, 0
    out = {}
    fq = (js or {}).get("freq") or {}
    for k, obs in ((js or {}).get("series") or {}).items():
        d = {}
        for row in obs or []:
            if isinstance(row, list) and len(row) == 2:
                dt, v = _period_to_date(str(row[0])), _num(row[1])
                if dt and v is not None:
                    d[dt] = v
        f = fq.get(k) or ("q" if _is_quarterly(sorted(d)) else "m")      # v5.30: çeyreklik seriler
        s = _series(d, "q" if f == "q" else "m")
        if s:
            out[str(k)] = s
    return out, int((js or {}).get("t") or 0)


def fetch_gh():
    _ERR.pop("gh", None)
    st_, txt = _get_retry(GH_DATA_URL, params={"t": int(time.time() // 600)}, accept="application/json", timeout=25,
                          src="gh")
    if st_ != 200:
        if st_ == 404:
            _ERR["gh"] = "mirror not created yet (GitHub Action)"
        return {}, False
    d, t = parse_gh(txt)
    if not d:
        _ERR["gh"] = "unexpected answer"
    elif t and time.time() - t > 3 * 86400:
        # v5.72: der Mirror schreibt den Grund mit (z. B. FRED sperrt GitHub mit HTTP 403) — statt einer Vermutung
        try:
            why = str((json.loads(txt) or {}).get("last_err") or "").strip()
        except (ValueError, AttributeError):
            why = ""
        age = int((time.time() - t) // 86400)
        _ERR["gh"] = (f"mirror {age} days old — {why}" if why else "mirror older than 3 days (GitHub Action failing?)")
        return d, False
    return d, all(k in d for k in GH_SER)


# ----------------------------------------------------------------------
# Dünya Bankası · ECB
# ----------------------------------------------------------------------
def _wb_rows(txt):
    try:
        js = json.loads(txt)
    except ValueError:
        return []
    return js[1] if isinstance(js, list) and len(js) > 1 and isinstance(js[1], list) else []


def parse_wb_latest(rows):
    """{iso3: [değer, yıl]} — ülke başına en son dolu yıl."""
    out = {}
    known = mc.COUNTRY if mc is not None else None
    for r in rows:
        iso = str((r or {}).get("countryiso3code") or "").upper()
        v = _num((r or {}).get("value"))
        y = str((r or {}).get("date") or "")
        if not iso or v is None or not y.isdigit() or (known is not None and iso not in known):
            continue
        if iso not in out or int(y) > int(out[iso][1]):
            out[iso] = [round(v, 3), y]
    return out


def parse_wb_gold(total_rows, xgold_rows):
    """Altın değeri = toplam rezerv − altın hariç rezerv (aynı yıl), USD milyar. {iso3: [v, yıl]}."""
    def by(rows):
        d = {}
        known = mc.COUNTRY if mc is not None else None
        for r in rows:
            iso = str((r or {}).get("countryiso3code") or "").upper()
            v = _num((r or {}).get("value"))
            y = str((r or {}).get("date") or "")
            if iso and v is not None and y.isdigit() and (known is None or iso in known):
                d.setdefault(iso, {})[y] = v
        return d
    tot, xg = by(total_rows), by(xgold_rows)
    out = {}
    for iso, ys in tot.items():
        for y in sorted((y for y in ys if y in xg.get(iso, {})), reverse=True):
            g = (ys[y] - xg[iso][y]) / 1e9
            if g > 0.05:
                out[iso] = [round(g, 2), y]
            break
    return out


def fetch_wb():
    _ERR.pop("wb", None)
    res = {}
    js = "application/json"
    st_, txt = _get_retry(WB_URL.format(code="FR.INR.LEND"), params={"format": "json", "mrnev": 1, "per_page": 500},
                          accept=js, timeout=25, src="wb")
    d = parse_wb_latest(_wb_rows(txt)) if st_ == 200 else {}
    if d:
        res["lend"] = d
    prm = {"format": "json", "mrv": 5, "per_page": 2000}
    s1, t1 = _get_retry(WB_URL.format(code="FI.RES.TOTL.CD"), params=prm, accept=js, timeout=30, src="wb")
    s2, t2 = _get_retry(WB_URL.format(code="FI.RES.XGLD.CD"), params=prm, accept=js, timeout=30, src="wb")
    d = parse_wb_gold(_wb_rows(t1), _wb_rows(t2)) if s1 == 200 and s2 == 200 else {}
    if d:
        res["gold"] = d
    return res, len(res) == 2


def fetch_ecb():
    _ERR.pop("ecb", None)
    res = {}
    for k, (flow, key) in ECB_SER.items():
        st_, txt = _get_retry(ECB_URL.format(flow=flow, key=key), params={"format": "csvdata", "startPeriod": START},
                              accept="text/csv", timeout=25, src="ecb")
        if st_ != 200:
            continue
        obs = {}
        for r in _sdmx_rows(txt):
            d, v = _period_to_date(r.get("TIME_PERIOD")), _num(r.get("OBS_VALUE"))
            if d and v is not None:
                obs[d] = v
        s = _series(obs)
        if s:
            res[k] = s
    return res, len(res) == len(ECB_SER)


# ----------------------------------------------------------------------
# Dönüşümler ve kodlama (bileşene giden kompakt biçim)
# ----------------------------------------------------------------------
def _gidx(d):
    return int(d[:4]) * 12 + int(d[5:7]) - 1


def _qidx(d):
    return int(d[:4]) * 4 + (int(d[5:7]) - 1) // 3


def transform(raw, tr="lvl", div=1.0):
    """Ham aylık / çeyreklik seri → [(tarih, v')] — yoy / mom (çeyrekte qoq) / diff / lvl, bölen uygulanır."""
    obs = [(d, float(v)) for d, v in (raw or {}).get("o") or [] if _num(v) is not None]
    q = (raw or {}).get("f") == "q"
    ix = _qidx if q else _gidx
    out = []
    if tr in ("yoy", "mom", "diff"):
        gi = {ix(d): v for d, v in obs}
        lag = (4 if q else 12) if tr == "yoy" else 1
        for d, v in obs:
            a = gi.get(ix(d) - lag)
            if a is None:
                continue
            if tr == "diff":
                out.append((d, v - a))
            elif a:
                out.append((d, (v / a - 1) * 100))
    else:
        out = list(obs)
    if div and div != 1:
        out = [(d, v / div) for d, v in out]
    return out


def encode(obs, f="m"):
    """Kompakt seri {'f': 'm' | 'q', 's': ay / çeyrek sırası, 'v': [...]} — boşluklar null, 4 anlamlı basamak."""
    if not obs:
        return None
    idx = [(_qidx if f == "q" else _gidx)(d) for d, _ in obs]
    s = idx[0]
    grid = [None] * (idx[-1] - s + 1)
    for i, (_, v) in zip(idx, obs):
        grid[i - s] = _rnd(v, 4) if abs(v) >= 1e-9 else 0.0
    return {"f": f, "s": s, "v": grid}


def _raw_of(ref, snap):
    """Tek referans → (ham seri, dönüşüm, bölen) ya da (None, …)."""
    div, body = 1.0, ref
    if "/" in body:
        body, dv = body.rsplit("/", 1)
        div = _num(dv) or 1.0
    p = body.split(":")
    src, raw, tr = p[0], None, "lvl"
    if src == "o" and len(p) >= 3:
        tr = p[3] if len(p) > 3 else "lvl"
        m = (snap.get("oecd") or {}).get("d") or {}
        if m.get(f"{p[1]}:{p[2]}:{tr}"):
            raw, tr = m[f"{p[1]}:{p[2]}:{tr}"], "lvl"
        else:
            raw = m.get(f"{p[1]}:{p[2]}:lvl")
    elif src in ("l", "a", "e", "g") and len(p) >= 2:
        tr = p[2] if len(p) > 2 else "lvl"
        raw = ((snap.get({"l": "bls", "a": "bea", "e": "ecb", "g": "gh"}[src]) or {}).get("d") or {}).get(p[1])
    return raw, tr, div


def resolve(ref, snap):
    """Referans (yedeklerle, '|') → (kodlanmış seri, kullanılan referans) ya da (None, None).
    v5.30: 'd:REF1,REF2' = REF1 − REF2 (ör. 10 yıllık − 3 aylık faiz); çeyreklik seriler 'q' kodlanır."""
    for alt in str(ref).split("|"):
        alt = alt.strip()
        if alt.startswith("d:") and "," in alt:
            a_ref, b_ref = alt[2:].split(",", 1)
            ra, ta, da = _raw_of(a_ref, snap)
            rb, tb, db = _raw_of(b_ref, snap)
            if not (ra and ra.get("o") and rb and rb.get("o")):
                continue
            bm = dict(transform(rb, tb, db))
            obs = [(d, v - bm[d]) for d, v in transform(ra, ta, da) if d in bm]
            enc = encode(obs, ra.get("f") or "m")
            if enc:
                return enc, alt
            continue
        raw, tr, div = _raw_of(alt, snap)
        if raw and raw.get("o"):
            enc = encode(transform(raw, tr, div), raw.get("f") or "m")
            if enc:
                return enc, alt
    return None, None


# ----------------------------------------------------------------------
# Ülke çubukları
# ----------------------------------------------------------------------
def _cinfo(iso):
    c = (mc.COUNTRY.get(iso) if mc is not None else None) or {}
    return c.get("a2", ""), c.get("n", iso)


def _g20():
    return list(mc.G20) if mc is not None else []


def xbars(ch, snap, macro):
    """Ülke çubukları: ([{'i','a2','n','v':[…],'p':[…]}], kullanılan kaynak)."""
    x = str(ch.get("x") or "")
    rows = []
    wb = (snap.get("wb") or {}).get("d") or {}
    keys = list((mc.IND_KEYS if mc is not None else []))
    if x.startswith("macro:"):
        k = x.split(":", 1)[1]
        if not macro or k not in keys:
            return [], None
        j = keys.index(k)
        srcs = (macro or {}).get("src") or {}
        for r in macro.get("c") or []:
            if r.get("g") and r["v"][j] is not None:
                rows.append({"i": r["i"], "a2": r["a2"], "n": r["n"], "v": [r["v"][j]],
                             "p": [r["p"][j] + " · " + str(srcs.get(r["s"][j], r["s"][j]))]})
    elif x == "rates":
        j = keys.index("rate") if "rate" in keys else -1
        mrow = {r["i"]: r for r in ((macro or {}).get("c") or [])}
        lend = wb.get("lend") or {}
        for iso in _g20():
            a2, n = _cinfo(iso)
            r = mrow.get(iso)
            pol = r["v"][j] if (r is not None and j >= 0) else None
            ppol = (r["p"][j] + " · BIS") if pol is not None else "no data"
            ld = lend.get(iso)
            v = [pol, ld[0] if ld else None]
            if any(z is not None for z in v):
                rows.append({"i": iso, "a2": a2, "n": n, "v": v,
                             "p": [ppol, (ld[1] + " · World Bank") if ld else "no data"]})
    elif x == "gold":
        for iso, (v, y) in sorted((wb.get("gold") or {}).items(), key=lambda kv: -kv[1][0])[:16]:
            a2, n = _cinfo(iso)
            rows.append({"i": iso, "a2": a2, "n": n, "v": [v], "p": [f"end of {y} · World Bank"]})
    return rows, (x if rows else None)


# ----------------------------------------------------------------------
# GSYH ısı haritası (v5.30)
# ----------------------------------------------------------------------
def _qlab(d):
    return f"{d[:4]}-Q{(int(d[5:7]) - 1) // 3 + 1}"


def heat(snap):
    """{'cols': [{'i','a2','n','src'}], 'q': ['2010-Q1', …], 'v': [[ülke değerleri] çeyrek başına]} ya da None.
    Ülke başına en yeni çeyreği olan kaynak: OECD (hazır YoY) ya da FRED yansısındaki reel GSYH seviyesinden YoY."""
    oe = (snap.get("oecd") or {}).get("d") or {}
    gh = (snap.get("gh") or {}).get("d") or {}
    per, cols = {}, []
    for iso, fid in HEAT:
        a = {_qlab(d): round(float(v), 2) for d, v in (oe.get(f"GDPQ:{iso}") or {}).get("o") or []}
        b = {}
        if fid and (gh.get(fid) or {}).get("o"):
            b = {_qlab(d): round(v, 2) for d, v in transform(dict(gh[fid], f="q"), "yoy")}
        cands = [(x, nm_) for x, nm_ in ((a, "OECD"), (b, f"FRED {fid} (YoY calc.)")) if x]
        use, src = max(cands, key=lambda c: max(c[0])) if cands else ({}, "")
        a2, n = _cinfo(iso)
        cols.append({"i": iso, "a2": a2, "n": n, "src": src})
        per[iso] = {q: v for q, v in use.items() if int(q[:4]) >= HEAT_START}
    qs = sorted({q for dd in per.values() for q in dd})
    if not qs:
        return None
    return {"cols": cols, "q": qs, "v": [[per[iso].get(q) for iso, _ in HEAT] for q in qs]}


# ----------------------------------------------------------------------
# Yük
# ----------------------------------------------------------------------
def meta():
    """Veri olmadan da gösterilebilen tanımlar (konular, grafikler)."""
    return {"v": ECON_VERSION, "topics": TOPICS, "charts": CHARTS}


def build_payload(snap, macro=None, today=None):
    today = today or _now()
    snap = snap or {}
    S, used, X, XU = {}, {}, {}, {}
    for chd in CHARTS:
        if chd["kind"] == "ts":
            for s in chd["ser"]:
                if s["r"] in S:
                    continue
                enc, alt = resolve(s["r"], snap)
                if enc:
                    S[s["r"]] = enc
                    used[s["r"]] = alt
        elif chd["kind"] == "xb":
            rows, alt = xbars(chd, snap, macro)
            if rows:
                X[chd["id"]] = rows
                XU[chd["id"]] = alt
    status = []
    for k, nm in SRC_NAMES.items():
        if k == "bea" and not _KEYS.get("bea"):
            continue                    # BEA nur mit Schlüssel (sonst übernimmt der FRED-Spiegel)
        e = snap.get(k) or {}
        status.append({"k": nm, "id": k, "ok": bool(e.get("ok")), "n": len(e.get("d") or {}), "t": e.get("t") or 0,
                       "err": "" if e.get("ok") else str(e.get("err") or ("loading" if not e else ""))})
    if macro:
        status.append({"k": "Global Macro", "id": "macro", "ok": True, "n": len(macro.get("c") or []),
                       "t": macro.get("t") or 0})
    p = meta()
    try:
        hm = heat(snap) if any(c["kind"] == "hm" for c in CHARTS) else None
    except Exception:
        hm = None
    p.update({"t": snap.get("t") or 0, "cy": today.year, "S": S, "used": used, "X": X, "XU": XU, "xs": {},
              "H": hm, "status": status})
    return p


# ----------------------------------------------------------------------
# Önbellek: bellek + disk; eski veri arka planda yenilenir (sayfa beklemez)
# ----------------------------------------------------------------------
_LOCK = globals().get("_LOCK") or threading.Lock()
_ST = globals().get("_ST") or {"snap": None, "busy": False, "payload": None, "pt": None, "last_try": 0.0}


def _snap_path():
    return os.path.join(DATA_DIR, SNAP_NAME)


def load_snapshot():
    try:
        with open(_snap_path(), encoding="utf-8") as fh:
            js = json.load(fh)
        return js if isinstance(js, dict) and js.get("v") == ECON_VERSION else None
    except (OSError, ValueError):
        return None


def save_snapshot(snap):
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = _snap_path() + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(snap, fh, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, _snap_path())
        return True
    except OSError:
        return False


def _usable(snap):
    return bool(snap) and any(((snap.get(k) or {}).get("d")) for k in SRC_NAMES)


def refresh(prev=None, on_part=None, today=None, only=None):
    """Kaynakları paralel çeker; biten her kaynakta on_part(ara görüntü). Başarısız kaynakta önceki veri korunur."""
    prev = prev if (prev or {}).get("v") == ECON_VERSION else {}
    today = today or _now()
    now_t = time.time()
    jobs = {"oecd": fetch_oecd, "bls": lambda: fetch_bls(today.year), "gh": fetch_gh,
            "bea": lambda: fetch_bea(today.year), "wb": fetch_wb, "ecb": fetch_ecb}
    if only:
        jobs = {k: v for k, v in jobs.items() if k in only}
    snap = {k: v for k, v in prev.items() if k in SRC_NAMES}
    t_snap = (prev.get("t") or now_t) if only else now_t
    with ThreadPoolExecutor(max_workers=len(jobs) or 1) as ex:
        futs = {ex.submit(fn): k for k, fn in jobs.items()}
        for fu in as_completed(futs):
            k = futs[fu]
            try:
                data, ok = fu.result()
            except Exception:
                data, ok = {}, False
            old = (prev.get(k) or {}).get("d") or {}
            err = "" if ok else (_ERR.get(k) or "incomplete answer")
            if data:
                merged = dict(old)              # eksik parçalar son başarılı veriden kalır
                merged.update(data)
                snap[k] = {"d": merged, "ok": bool(ok), "t": now_t, "err": err, "tried": now_t}
            elif old:
                snap[k] = dict(prev[k], ok=False, err=err, tried=now_t)
            else:
                snap[k] = {"d": {}, "ok": False, "t": 0, "err": err, "tried": now_t}
            if on_part is not None:
                try:
                    part = dict(snap)
                    part.update({"v": ECON_VERSION, "t": t_snap})
                    on_part(part)
                except Exception:
                    pass
    snap.update({"v": ECON_VERSION, "t": t_snap})
    if _usable(snap):
        save_snapshot(snap)
    return snap


def _set_snap(snap):
    with _LOCK:
        if _usable(snap) or not _usable(_ST["snap"]):
            _ST["snap"], _ST["payload"] = snap, None


def _bg_refresh(only=None):
    try:
        with _LOCK:
            prev = _ST["snap"]
        prev = prev if _usable(prev) else (load_snapshot() or {})
        _set_snap(refresh(prev, on_part=_set_snap, only=only))
    except Exception:
        pass
    finally:
        with _LOCK:
            _ST["busy"] = False


def start_refresh(min_gap=RETRY_FAIL, only=None):
    with _LOCK:
        if _ST["busy"] or (_ST["last_try"] and time.time() - _ST["last_try"] < min_gap):
            return False
        _ST["busy"] = True
        _ST["last_try"] = time.time()
    threading.Thread(target=_bg_refresh, kwargs={"only": only}, name="pulse-econ", daemon=True).start()
    return True


def _due(snap, now=None):
    """Yeniden denenecek başarısız kaynaklar (kaynağa özgü bekleme süresiyle)."""
    now = now or time.time()
    out = []
    for k in SRC_NAMES:
        e = snap.get(k) or {}
        if e.get("ok"):
            continue
        if now - float(e.get("tried") or 0) >= RETRY_GAP.get(k, RETRY_PART):
            out.append(k)
    return out


def get_econ(wait=4.0, macro=None):
    """Bileşen yükü — her zaman tanımları içerir; veri yoksa (ilk açılış) en çok `wait` sn bekler. 3 saatten eski
    veri arka planda yenilenir; başarısız kaynaklar kendi aralığında yeniden denenir."""
    with _LOCK:
        snap = _ST["snap"]
    if not _usable(snap) or (snap or {}).get("v") != ECON_VERSION:
        disk = load_snapshot()
        if _usable(disk):
            _set_snap(disk)
            snap = disk
    if not _usable(snap) or snap.get("v") != ECON_VERSION:
        start_refresh(min_gap=60)
        t0 = time.time()
        while wait > 0:
            with _LOCK:
                snap, busy = _ST["snap"], _ST["busy"]
            el = time.time() - t0
            if not busy or el >= wait or (_usable(snap) and el >= wait * 0.6):
                break
            time.sleep(0.2)
        with _LOCK:
            snap = _ST["snap"]
    elif time.time() - float(snap.get("t") or 0) > TTL:
        start_refresh()
    else:
        due = _due(snap)
        if due:
            start_refresh(min_gap=60, only=due)
    if (snap or {}).get("v") != ECON_VERSION:
        snap = {}                       # eski sürümün verisi yeni grafik tanımlarına uymaz
    mt = (macro or {}).get("t") if macro else None
    key = (id(snap), (snap or {}).get("t"), mt, is_loading())
    with _LOCK:
        if _ST["payload"] is not None and _ST["pt"] == key:
            return _ST["payload"]
    p = build_payload(snap or {}, macro)
    p["loading"] = is_loading()
    with _LOCK:
        _ST["payload"], _ST["pt"] = p, key
    return p


def is_loading():
    with _LOCK:
        return bool(_ST["busy"])


def reset_cache():
    with _LOCK:
        _ST.update({"snap": None, "busy": False, "payload": None, "pt": None, "last_try": 0.0})
