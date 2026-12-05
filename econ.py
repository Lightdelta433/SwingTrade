# -*- coding: utf-8 -*-
"""Pulse v5.21 — Macro & Economic Data (Markets sekmesi, Global Macro haritasının hemen altı).

10 konu × 3–5 grafik; seçim tamamen tarayıcıda (konu / alt grafik / zaman aralığı düğmeleri, açılır liste yok).
Kaynaklar (hepsi ücretsiz, anahtarsız, resmi):
  • FRED (St. Louis Fed, fredgraph.csv): ABD verileri (BEA, BLS, Census, Fed, Hazine) ve FRED'in OECD / BIS /
    Eurostat / IMF yansıları (faizler, HICP, konut fiyatları, reel GSYH seviyeleri).
  • OECD KEI: çeyreklik GSYH büyümesi (YoY) — 10 büyük ekonominin ısı haritası; OECD'de olmayan / eski kalan ülke
    için FRED reel GSYH seviyesinden YoY hesaplanır (kaynak ipucunda yazar).
  • ECB Data Portal: 3 aylık Euribor (yoksa FRED'deki OECD euro bölgesi bankalararası faizi).
  • IMF DataMapper (WEO): dünya / gelişmiş / gelişmekte ülke büyümesi ve enflasyonu (projeksiyonlar kesikli),
    ülke bazında GSYH tahmini, cari denge / GSYH, bütçe dengesi / GSYH.
  • Dünya Bankası: kredi faizi (FR.INR.LEND) ve altın rezervlerinin değeri (toplam rezerv − altın hariç rezerv,
    yıl sonu Londra fiyatı).
  • Global Macro anlık görüntüsü (macro.py): ülke karşılaştırmaları (enflasyon, işsizlik, üretim, borç, politika faizi).
Değer UYDURULMAZ: kaynak vermezse grafik / ülke 'n/a' kalır. Ham veri diske yazılır (.pulse_data/econ_snapshot.json),
6 saatten eskiyse arka planda yenilenir. Streamlit içe aktarılmaz. Modül durumu globals().get ile yazılır →
app.py sürüm değişince importlib.reload ile güvenle yeniden yükleyebilir (arka plan iş parçacığı ikilenmez).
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
except Exception:  # pragma: no cover — macro.py yoksa ülke karşılaştırmaları ve OECD ısı haritası boş kalır
    mc = None

ECON_VERSION = "5.23"
DATA_DIR = os.environ.get("PULSE_DATA_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                           ".pulse_data")
SNAP_NAME = "econ_snapshot.json"
TTL = 6 * 3600
RETRY_FAIL = 20 * 60
RETRY_PART = 10 * 60            # başarısız kaynaklar (ör. FRED) bu aralıkla yeniden denenir — 6 saat beklenmez
START = "1990-01-01"            # aylık / çeyreklik / yıllık seriler bu tarihten ('All')
START_W = "2005-01-01"          # haftalık seriler
_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
       "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")

FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"
ECB_URL = "https://data-api.ecb.europa.eu/service/data/{flow}/{key}"
IMF_URL = "https://www.imf.org/external/datamapper/api/v1/"
WB_URL = "https://api.worldbank.org/v2/country/all/indicator/{code}"
WB_URLC = "https://api.worldbank.org/v2/country/{c}/indicator/{code}"
OECD_BASE = "https://sdmx.oecd.org/public/rest/"

# ----------------------------------------------------------------------
# FRED serileri: kimlik → sıklık ('d' = günlük → FRED'den aylık ortalama istenir, 'w' haftalık, 'm', 'q', 'a')
# ----------------------------------------------------------------------
FRED = {
    # Küresel
    "DCOILBRENTEU": "d", "PCOPPUSDM": "m", "DTWEXBGS": "d",
    # Enflasyon
    "CPIAUCSL": "m", "CPILFESL": "m", "PCEPILFE": "m", "PPIFIS": "m", "CP0000EZ19M086NEST": "m",
    "CP0000DEM086NEST": "m", "CP0000FRM086NEST": "m", "CP0000ITM086NEST": "m", "T5YIE": "d", "T10YIE": "d",
    "MICH": "m",
    # İşgücü
    "PAYEMS": "m", "UNRATE": "m", "CES0500000003": "m", "ICSA": "w", "CCSA": "w", "JTSJOL": "m", "JTSQUR": "m",
    # Tüketim
    "PI": "m", "PCE": "m", "PSAVERT": "m", "RSAFS": "m", "UMCSENT": "m", "TOTALSL": "m", "DRCCLACBS": "q",
    # Şirketler / sanayi
    "INDPRO": "m", "TCU": "m", "DGORDER": "m", "NEWORDER": "m", "CP": "q",
    # Kamu
    "GFDEGDQ188S": "q", "FYFSGDA188S": "a", "A091RC1Q027SBEA": "q",
    # Büyüme (+ ısı haritası yedeği: reel GSYH seviyeleri)
    "A191RL1Q225SBEA": "q", "GDPNOW": "q", "SAHMREALTIME": "m", "T10Y3M": "d",
    "GDPC1": "q", "CLVMNACSCAB1GQDE": "q", "CLVMNACSCAB1GQFR": "q", "CLVMNACSCAB1GQIT": "q",
    "NGDPRSAXDCGBQ": "q", "JPNRGDPEXP": "q", "NGDPRSAXDCCAQ": "q", "NGDPRNSAXDCINQ": "q", "NGDPRNSAXDCRUQ": "q",
    # Banka / finans
    "IR3TIB01USM156N": "m", "IR3TIB01EZM156N": "m", "IR3TIB01CNM156N": "m", "DGS10": "d",
    "IRLTLT01DEM156N": "m", "IRLTLT01JPM156N": "m", "IRLTLT01GBM156N": "m", "IRLTLT01ITM156N": "m",
    # Konut
    "HOUST": "m", "PERMIT": "m", "CSUSHPISA": "m", "QDEN628BIS": "q", "QGBN628BIS": "q", "QCNN628BIS": "q",
    "QJPN628BIS": "q", "MORTGAGE30US": "w", "MORTGAGE15US": "w", "HSN1F": "m", "MSACSR": "m",
    # Ticaret / sermaye
    "BOPGSTB": "m", "BOPTEXP": "m", "BOPTIMP": "m", "DEXUSEU": "d", "DEXCHUS": "d", "DEXJPUS": "d",
    "FDHBFIN": "q", "FDHBFRBN": "q",
}
ECB_SER = {"EUR3M": ("FM", "M.U2.EUR.RT.MM.EURIBOR3MD_.HSTA")}       # 3 aylık Euribor, aylık ortalama
ECB_FX = ("EXR", "M.USD+CNY+JPY.EUR.SP00.A")            # EUR referans kurları (aylık ort.) → USD başına EUR / CNY / JPY
# v5.23: FRED Streamlit Cloud'dan yanıt vermezse yedekler — OECD KEI (aylık), BIS konut fiyatları, ECB kurları,
#   Yahoo (Brent, bakır, dolar endeksi). İsteğe bağlı: FRED_API_KEY (ücretsiz) → resmi FRED API'si kullanılır.
OECD_M_AREAS = ("USA", "EA20", "DEU", "FRA", "ITA", "GBR", "JPN", "CHN")
OECD_M_MEAS = ("UNEMP", "IR3TIB", "IRLT", "CP", "PRVM", "TOVM", "CCICP", "H_EARN")
BIS_SPP_URL = "https://stats.bis.org/api/v1/data/WS_SPP/{key}/all"
BIS_SPP = ("US", "DE", "GB", "CN", "JP")
YAHOO = ("BZ=F", "HG=F", "DX-Y.NYB")
FRED_API = "https://api.stlouisfed.org/fred/series/observations"
IMF_CODES = ("NGDP_RPCH", "PCPIPCH", "BCA_NGDPD", "GGXCNL_NGDP")
IMF_GROUPS = ("WEOWORLD", "ADVEC", "OEMDC")
# v5.21b: IMF Streamlit Cloud'dan çoğu zaman erişilemez (bot koruması) → Dünya Bankası yedekleri
WB_AGG = {"NY.GDP.MKTP.KD.ZG": "gdp", "FP.CPI.TOTL.ZG": "infl"}       # WLD / HIC / LMY yıllık seriler
WB_CTRY = {"BN.CAB.XOKA.GD.ZS": "ca", "GC.NLD.TOTL.GD.ZS": "bal"}       # ülke başına en son yıl
WB_GROUPS = ("WLD", "HIC", "LMY")
# Isı haritası: 10 büyük ekonomi (sıra = sütun sırası) → FRED reel GSYH seviyesi (yedek)
HEAT = [("USA", "GDPC1"), ("CHN", None), ("DEU", "CLVMNACSCAB1GQDE"), ("JPN", "JPNRGDPEXP"),
        ("GBR", "NGDPRSAXDCGBQ"), ("IND", "NGDPRNSAXDCINQ"), ("FRA", "CLVMNACSCAB1GQFR"),
        ("RUS", "NGDPRNSAXDCRUQ"), ("ITA", "CLVMNACSCAB1GQIT"), ("CAN", "NGDPRSAXDCCAQ")]
HEAT_START = 2000

# ----------------------------------------------------------------------
# Renkler (TradingView tonları) ve konular / grafikler
# ----------------------------------------------------------------------
TEAL, PINK, AMBER, VIOLET, BLUE, CYAN = "#22AB94", "#F23D8E", "#FFA726", "#9C6ADE", "#2962FF", "#26C6DA"
ORANGE, GOLD, PURPLE, RED, LIME, BROWN = "#FF9800", "#E8B923", "#AB47BC", "#F7525F", "#8BC34A", "#C9773A"

TOPICS = [
    {"k": "gt", "n": "Global Trends"}, {"k": "inf", "n": "Inflation"}, {"k": "lab", "n": "Labor Market"},
    {"k": "con", "n": "Consumer"}, {"k": "biz", "n": "Business & Industrial Production"},
    {"k": "gov", "n": "Government Debt & Budget"}, {"k": "gdp", "n": "Economic Growth"},
    {"k": "bank", "n": "Banking & Finance"}, {"k": "hou", "n": "Housing & Real Estate"},
    {"k": "trd", "n": "Trade & Capital Flows"},
]


def _s(r, n, t, c, a="l", u="%", n2=None):
    """Seri tanımı: r = kaynak referansı ('f:ID[:dönüşüm][/bölen]', 'i:KOD:GRUP', 'w:KOD:GRUP', 'e:ANAHTAR';
    '|' = yedek). n2 = yedek kaynak kullanılırken gösterilen ad."""
    d = {"r": r, "n": n, "t": t, "c": c, "a": a, "u": u}
    if n2:
        d["n2"] = n2
    return d


# kind: ts = zaman serisi (çubuk / çizgi / alan, iki eksen) · xb = ülke çubukları (bayraklı) · hm = ısı haritası
CHARTS = [
    # ---- Global Trends
    {"id": "gt_growth", "tp": "gt", "lab": "World growth", "title": "World GDP Growth",
     "sub": "Real GDP, % change on a year earlier · dashed = IMF projection", "src": "IMF World Economic Outlook",
     "src2": "World Bank (annual data)", "sub2": "Real GDP, % change on a year earlier · World Bank annual data",
     "kind": "ts", "tf": "10Y",
     "ser": [_s("i:NGDP_RPCH:WEOWORLD|w:NY.GDP.MKTP.KD.ZG:WLD", "World", "line", BLUE),
             _s("i:NGDP_RPCH:ADVEC|w:NY.GDP.MKTP.KD.ZG:HIC", "Advanced economies", "line", TEAL, n2="High income"),
             _s("i:NGDP_RPCH:OEMDC|w:NY.GDP.MKTP.KD.ZG:LMY", "Emerging & developing", "line", ORANGE,
                n2="Low & middle income")]},
    {"id": "gt_infl", "tp": "gt", "lab": "World inflation", "title": "World Inflation",
     "sub": "Consumer prices, % change on a year earlier (annual average) · dashed = IMF projection",
     "src": "IMF World Economic Outlook", "kind": "ts", "tf": "10Y", "src2": "World Bank (annual data)",
     "sub2": "Consumer prices, % change on a year earlier · World Bank annual data",
     "ser": [_s("i:PCPIPCH:WEOWORLD|w:FP.CPI.TOTL.ZG:WLD", "World", "line", BLUE),
             _s("i:PCPIPCH:ADVEC|w:FP.CPI.TOTL.ZG:HIC", "Advanced economies", "line", TEAL, n2="High income"),
             _s("i:PCPIPCH:OEMDC|w:FP.CPI.TOTL.ZG:LMY", "Emerging & developing", "line", ORANGE,
                n2="Low & middle income")]},
    {"id": "gt_cmdty", "tp": "gt", "lab": "Oil & copper", "title": "Oil & Copper Prices",
     "sub": "Brent crude, USD per barrel (left) · copper, USD per metric ton (right) · monthly average",
     "src": "EIA · IMF via FRED", "kind": "ts", "tf": "5Y", "src2": "Yahoo Finance (futures, monthly close)",
     "sub2": "Brent crude futures, USD per barrel (left) · COMEX copper, USD per pound (right) · monthly close",
     "ser": [_s("f:DCOILBRENTEU|y:BZ=F", "Brent crude", "line", ORANGE, "l", "$"),
             _s("f:PCOPPUSDM|y:HG=F", "Copper", "line", TEAL, "r", "$")]},
    {"id": "gt_usd", "tp": "gt", "lab": "US dollar", "title": "US Dollar Index (broad)",
     "sub": "Trade-weighted value of the dollar against major trading partners · Jan 2006 = 100 · monthly average",
     "src": "Federal Reserve via FRED", "kind": "ts", "tf": "10Y", "src2": "ICE via Yahoo Finance (monthly close)",
     "sub2": "US Dollar Index (DXY) against six major currencies · 1973 = 100 · monthly close",
     "ser": [_s("f:DTWEXBGS|y:DX-Y.NYB", "Broad dollar index", "area", BLUE, "l", "", n2="US Dollar Index (DXY)")]},
    # ---- Inflation
    {"id": "inf_world", "tp": "inf", "lab": "By country", "title": "Inflation by Country (G20)",
     "sub": "Consumer prices, % change on a year earlier · latest release per country", "src": "OECD · IMF · World Bank",
     "kind": "xb", "x": "macro:infl", "ser": [{"n": "Inflation YoY", "c": AMBER}], "u": "%"},
    {"id": "inf_us", "tp": "inf", "lab": "US CPI & PCE", "title": "US Consumer Prices",
     "sub": "% change on a year earlier · headline CPI, core CPI and core PCE (the Fed's target measure)",
     "src": "BLS · BEA via FRED", "kind": "ts", "tf": "5Y", "src2": "OECD (headline CPI; core series need FRED)",
     "ser": [_s("f:CPIAUCSL:yoy|o:CP:USA:yoy", "CPI", "line", BLUE), _s("f:CPILFESL:yoy", "Core CPI", "line", TEAL),
             _s("f:PCEPILFE:yoy", "Core PCE", "line", PINK)]},
    {"id": "inf_eu", "tp": "inf", "lab": "Europe HICP", "title": "Euro Area Inflation (HICP)",
     "sub": "Harmonised consumer prices, % change on a year earlier", "src": "Eurostat via FRED", "kind": "ts", "tf": "5Y",
     "src2": "OECD", "sub2": "Consumer prices, % change on a year earlier",
     "ser": [_s("f:CP0000EZ19M086NEST:yoy|o:CP:EA20:yoy", "Euro area", "line", BLUE),
             _s("f:CP0000DEM086NEST:yoy|o:CP:DEU:yoy", "Germany", "line", AMBER),
             _s("f:CP0000FRM086NEST:yoy|o:CP:FRA:yoy", "France", "line", VIOLET),
             _s("f:CP0000ITM086NEST:yoy|o:CP:ITA:yoy", "Italy", "line", TEAL)]},
    {"id": "inf_exp", "tp": "inf", "lab": "Expectations", "title": "US Inflation Expectations",
     "sub": "5-year and 10-year breakeven inflation (bond market) · consumers' 1-year expectation (Univ. of Michigan)",
     "src": "Federal Reserve · Univ. of Michigan via FRED", "kind": "ts", "tf": "5Y",
     "ser": [_s("f:T5YIE", "5Y breakeven", "line", BLUE), _s("f:T10YIE", "10Y breakeven", "line", TEAL),
             _s("f:MICH", "Consumers, 1Y ahead", "line", PINK)]},
    {"id": "inf_ppi", "tp": "inf", "lab": "Producer prices", "title": "US Producer vs Consumer Prices",
     "sub": "% change on a year earlier · PPI final demand (bars) and CPI (line)", "src": "BLS via FRED",
     "kind": "ts", "tf": "5Y",
     "src2": "OECD (CPI only; PPI needs FRED)",
     "ser": [_s("f:PPIFIS:yoy", "PPI final demand", "bar", VIOLET), _s("f:CPIAUCSL:yoy|o:CP:USA:yoy", "CPI", "line", AMBER)]},
    # ---- Labor Market
    {"id": "lab_world", "tp": "lab", "lab": "Unemployment by country", "title": "Unemployment Rate by Country (G20)",
     "sub": "% of the labour force · latest release per country", "src": "OECD · IMF · World Bank", "kind": "xb",
     "x": "macro:unemp", "ser": [{"n": "Unemployment rate", "c": VIOLET}], "u": "%"},
    {"id": "lab_nfp", "tp": "lab", "lab": "US payrolls", "title": "US Nonfarm Payrolls",
     "sub": "Monthly change in jobs, thousands (bars) · unemployment rate and average hourly earnings MoM (lines, right)",
     "src": "BLS via FRED", "kind": "ts", "tf": "5Y",
     "ser": [_s("f:PAYEMS:diff", "Payrolls change", "bar", BLUE, "l", "k"),
             _s("f:UNRATE|o:UNEMP:USA", "Unemployment rate", "line", TEAL, "r"),
             _s("f:CES0500000003:mom|o:H_EARN:USA:mom", "Hourly earnings MoM", "line", VIOLET, "r",
                n2="Hourly earnings MoM (manufacturing)")], "src2": "OECD (payrolls need FRED)"},
    {"id": "lab_claims", "tp": "lab", "lab": "Jobless claims", "title": "US Jobless Claims",
     "sub": "Initial claims, thousands per week (bars) · continuing claims, thousands (line, right)",
     "src": "US Dept. of Labor via FRED", "kind": "ts", "tf": "1Y",
     "ser": [_s("f:ICSA/1000", "Initial claims", "bar", BLUE, "l", "k"),
             _s("f:CCSA/1000", "Continuing claims", "line", TEAL, "r", "k")]},
    {"id": "lab_jolts", "tp": "lab", "lab": "Job openings", "title": "US Job Openings & Quits (JOLTS)",
     "sub": "Job openings, millions (bars) · quits rate, % of employment (line, right)", "src": "BLS via FRED",
     "kind": "ts", "tf": "5Y",
     "ser": [_s("f:JTSJOL/1000", "Job openings", "bar", VIOLET, "l", "M"),
             _s("f:JTSQUR", "Quits rate", "line", AMBER, "r")]},
    # ---- Consumer
    {"id": "con_inc", "tp": "con", "lab": "Income & spending", "title": "US Personal Income, Spending & Saving",
     "sub": "Personal income and spending, % change on the month (bars) · personal saving rate, % (line, right)",
     "src": "BEA via FRED", "kind": "ts", "tf": "1Y",
     "ser": [_s("f:PI:mom", "Personal income MoM", "bar", TEAL), _s("f:PCE:mom", "Personal spending MoM", "bar", PINK),
             _s("f:PSAVERT", "Personal saving rate", "line", AMBER, "r")]},
    {"id": "con_retail", "tp": "con", "lab": "Retail sales", "title": "US Retail Sales",
     "sub": "% change on the month (bars) · % change on a year earlier (line, right)", "src": "Census Bureau via FRED",
     "kind": "ts", "tf": "1Y",
     "src2": "OECD (retail trade volume)", "sub2": "Retail trade volume, % change on the month (bars) and on a year earlier (line, right)",
     "ser": [_s("f:RSAFS:mom|o:TOVM:USA:mom", "Retail sales MoM", "bar", BLUE, n2="Retail volume MoM"),
             _s("f:RSAFS:yoy|o:TOVM:USA:yoy", "Retail sales YoY", "line", AMBER, "r", n2="Retail volume YoY")]},
    {"id": "con_sent", "tp": "con", "lab": "Sentiment", "title": "US Consumer Sentiment",
     "sub": "University of Michigan consumer sentiment index (1966 Q1 = 100)", "src": "Univ. of Michigan via FRED",
     "kind": "ts", "tf": "10Y", "src2": "OECD (consumer confidence)",
     "sub2": "OECD consumer confidence indicator for the US (long-term average = 100)",
     "ser": [_s("f:UMCSENT|o:CCICP:USA", "Consumer sentiment", "area", TEAL, "l", "", n2="Consumer confidence")]},
    {"id": "con_credit", "tp": "con", "lab": "Consumer credit", "title": "US Consumer Credit & Card Delinquencies",
     "sub": "Consumer credit outstanding, % change on a year earlier (line) · credit-card delinquency rate, % (bars, right)",
     "src": "Federal Reserve via FRED", "kind": "ts", "tf": "10Y",
     "ser": [_s("f:DRCCLACBS", "Card delinquency rate", "bar", PINK, "r"),
             _s("f:TOTALSL:yoy", "Consumer credit YoY", "line", VIOLET)]},
    # ---- Business & Industrial Production
    {"id": "biz_world", "tp": "biz", "lab": "Production by country", "title": "Industrial Production by Country (G20)",
     "sub": "% change on a year earlier · latest release per country", "src": "OECD · World Bank", "kind": "xb",
     "x": "macro:prod", "ser": [{"n": "Production YoY", "c": BLUE}], "u": "%"},
    {"id": "biz_ip", "tp": "biz", "lab": "US industry", "title": "US Industrial Production & Capacity Use",
     "sub": "Industrial production, % change on a year earlier (bars) · capacity utilization, % (line, right)",
     "src": "Federal Reserve via FRED", "kind": "ts", "tf": "5Y",
     "src2": "OECD (production; capacity use needs FRED)",
     "ser": [_s("f:INDPRO:yoy|o:PRVM:USA:yoy", "Industrial production YoY", "bar", BLUE),
             _s("f:TCU", "Capacity utilization", "line", AMBER, "r")]},
    {"id": "biz_orders", "tp": "biz", "lab": "Durable goods", "title": "US Durable Goods Orders",
     "sub": "Durable goods orders, % change on the month (bars) · core capital goods orders, % YoY (line, right)",
     "src": "Census Bureau via FRED", "kind": "ts", "tf": "1Y",
     "ser": [_s("f:DGORDER:mom", "Durable goods MoM", "bar", TEAL),
             _s("f:NEWORDER:yoy", "Core capex orders YoY", "line", PINK, "r")]},
    {"id": "biz_profits", "tp": "biz", "lab": "Corporate profits", "title": "US Corporate Profits",
     "sub": "Profits after tax, USD bn at an annual rate (bars) · % change on a year earlier (line, right)",
     "src": "BEA via FRED", "kind": "ts", "tf": "10Y",
     "ser": [_s("f:CP", "Profits after tax", "bar", VIOLET, "l", "$bn"), _s("f:CP:yoy", "Profits YoY", "line", AMBER, "r")]},
    # ---- Government Debt & Budget
    {"id": "gov_world", "tp": "gov", "lab": "Debt by country", "title": "Government Debt to GDP (G20)",
     "sub": "General government gross debt, % of GDP · latest available year", "src": "IMF · World Bank", "kind": "xb",
     "x": "macro:debt", "ser": [{"n": "Debt / GDP", "c": PINK}], "u": "%"},
    {"id": "gov_bal", "tp": "gov", "lab": "Budget balance", "title": "Budget Balance by Country (G20)",
     "sub": "General government net lending (+) / borrowing (−), % of GDP · current year, IMF estimate",
     "src": "IMF World Economic Outlook", "kind": "xb", "x": "imf:GGXCNL_NGDP|wb:bal",
     "src2": "World Bank (central government, latest year)",
     "sub2": "Central government net lending (+) / borrowing (−), % of GDP · latest year per country",
     "ser": [{"n": "Budget balance", "c": TEAL}], "u": "%", "signc": [TEAL, BROWN]},
    {"id": "gov_us", "tp": "gov", "lab": "US federal debt", "title": "US Federal Debt",
     "sub": "Total public debt, % of GDP", "src": "US Treasury · OMB via FRED", "kind": "ts", "tf": "All",
     "ser": [_s("f:GFDEGDQ188S", "Federal debt / GDP", "area", PINK)]},
    {"id": "gov_def", "tp": "gov", "lab": "US deficit & interest", "title": "US Budget Deficit & Interest Costs",
     "sub": "Federal surplus / deficit, % of GDP per fiscal year (bars) · interest payments, USD bn annual rate (line, right)",
     "src": "OMB · BEA via FRED", "kind": "ts", "tf": "All",
     "ser": [_s("f:FYFSGDA188S", "Surplus / deficit % GDP", "bar", BROWN),
             _s("f:A091RC1Q027SBEA", "Interest payments", "line", AMBER, "r", "$bn")]},
    # ---- Economic Growth
    {"id": "gdp_heat", "tp": "gdp", "lab": "GDP heatmap", "title": "GDP Growth Heatmap — 10 Largest Economies",
     "sub": "Real GDP, % change on the same quarter a year earlier · newest quarter on top",
     "src": "OECD · FRED · World Bank",
     "kind": "hm", "tf": "1Y"},
    {"id": "gdp_imf", "tp": "gdp", "lab": "IMF forecasts", "title": "GDP Growth Forecasts (G20)",
     "sub": "Real GDP, % change on a year earlier · IMF World Economic Outlook, this year and next year",
     "src": "IMF World Economic Outlook", "kind": "xb", "x": "imf:NGDP_RPCH:2|gep", "ser": [], "u": "%",
     "src2": "World Bank Global Economic Prospects",
     "sub2": "Real GDP, % change on a year earlier · World Bank Global Economic Prospects, this year and next year"},
    {"id": "gdp_us", "tp": "gdp", "lab": "US GDP", "title": "US Real GDP Growth",
     "sub": "% change on the quarter at an annual rate (bars) · Atlanta Fed GDPNow nowcast (line)",
     "src": "BEA · Atlanta Fed via FRED", "kind": "ts", "tf": "5Y",
     "ser": [_s("f:A191RL1Q225SBEA", "Real GDP QoQ (ann.)", "bar", BLUE), _s("f:GDPNOW", "GDPNow", "line", AMBER)]},
    {"id": "gdp_rec", "tp": "gdp", "lab": "Recession signals", "title": "US Recession Signals",
     "sub": "Sahm rule indicator (≥ 0.50 has signalled past recessions) · 10Y minus 3M Treasury spread (< 0 = inverted)",
     "src": "Federal Reserve via FRED", "kind": "ts", "tf": "10Y",
     "src2": "OECD (spread: 10Y yield minus 3M interbank rate)",
     "ser": [_s("f:SAHMREALTIME", "Sahm rule", "line", PINK), _s("f:T10Y3M|o:SPREAD:USA", "10Y − 3M spread", "line", TEAL)]},
    # ---- Banking & Finance
    {"id": "bank_rates", "tp": "bank", "lab": "Policy & lending rates", "title": "Policy Rate vs Lending Rate (G20)",
     "sub": "Central bank policy rate (BIS, latest) vs average bank lending rate (World Bank, latest year), % per year",
     "src": "BIS · World Bank", "kind": "xb", "x": "rates", "u": "%",
     "ser": [{"n": "Policy rate", "c": PINK}, {"n": "Lending rate", "c": VIOLET}]},
    {"id": "bank_gold", "tp": "bank", "lab": "Central bank gold", "title": "Central Bank Gold Reserves",
     "sub": "Value of official gold holdings, USD bn (total reserves minus reserves excl. gold, year-end London price)",
     "src": "World Bank (IMF IFS)", "kind": "xb", "x": "gold", "u": "$bn", "ser": [{"n": "Gold reserves", "c": GOLD}]},
    {"id": "bank_short", "tp": "bank", "lab": "Short-term rates", "title": "Short-Term Interest Rates: US · Euro Area · China",
     "sub": "3-month interbank rates, % per year (monthly average)", "src": "OECD · ECB via FRED / ECB Data Portal",
     "kind": "ts", "tf": "5Y",
     "src2": "OECD · ECB",
     "ser": [_s("f:IR3TIB01USM156N|o:IR3TIB:USA", "United States", "line", ORANGE),
             _s("e:EUR3M|f:IR3TIB01EZM156N|o:IR3TIB:EA20", "Euro area (Euribor)", "line", BLUE),
             _s("f:IR3TIB01CNM156N|o:IR3TIB:CHN", "China (Shibor)", "line", PURPLE)]},
    {"id": "bank_10y", "tp": "bank", "lab": "10Y bond yields", "title": "10-Year Government Bond Yields",
     "sub": "% per year, monthly average", "src": "Federal Reserve · OECD via FRED", "kind": "ts", "tf": "5Y",
     "src2": "OECD",
     "ser": [_s("f:DGS10|o:IRLT:USA", "United States", "line", ORANGE),
             _s("f:IRLTLT01DEM156N|o:IRLT:DEU", "Germany", "line", BLUE),
             _s("f:IRLTLT01GBM156N|o:IRLT:GBR", "United Kingdom", "line", TEAL),
             _s("f:IRLTLT01ITM156N|o:IRLT:ITA", "Italy", "line", VIOLET),
             _s("f:IRLTLT01JPM156N|o:IRLT:JPN", "Japan", "line", PINK)]},
    # ---- Housing & Real Estate
    {"id": "hou_starts", "tp": "hou", "lab": "Starts & permits", "title": "US Housing Starts & Building Permits",
     "sub": "Thousands of units at an annual rate · starts (bars), permits (line)", "src": "Census Bureau via FRED",
     "kind": "ts", "tf": "5Y",
     "ser": [_s("f:HOUST", "Housing starts", "bar", BLUE, "l", "k"), _s("f:PERMIT", "Building permits", "line", AMBER, "l", "k")]},
    {"id": "hou_prices", "tp": "hou", "lab": "House prices", "title": "House Prices: US vs Germany, UK, China, Japan",
     "sub": "Residential property prices, % change on a year earlier · US = Case-Shiller national index",
     "src": "S&P · BIS via FRED", "kind": "ts", "tf": "10Y",
     "src2": "BIS residential property prices", "sub2": "Residential property prices, % change on a year earlier",
     "ser": [_s("f:CSUSHPISA:yoy|b:SPP:US:yoy", "United States", "line", BLUE),
             _s("f:QDEN628BIS:yoy|b:SPP:DE:yoy", "Germany", "line", AMBER),
             _s("f:QGBN628BIS:yoy|b:SPP:GB:yoy", "United Kingdom", "line", TEAL),
             _s("f:QCNN628BIS:yoy|b:SPP:CN:yoy", "China", "line", PURPLE),
             _s("f:QJPN628BIS:yoy|b:SPP:JP:yoy", "Japan", "line", PINK)]},
    {"id": "hou_mort", "tp": "hou", "lab": "Mortgage rates", "title": "US Mortgage Rates",
     "sub": "Average fixed mortgage rate, % per year (weekly)", "src": "Freddie Mac via FRED", "kind": "ts", "tf": "5Y",
     "ser": [_s("f:MORTGAGE30US", "30-year fixed", "line", PINK), _s("f:MORTGAGE15US", "15-year fixed", "line", BLUE)]},
    {"id": "hou_sales", "tp": "hou", "lab": "New home sales", "title": "US New Home Sales & Supply",
     "sub": "New single-family homes sold, thousands at an annual rate (bars) · months of supply (line, right)",
     "src": "Census Bureau via FRED", "kind": "ts", "tf": "5Y",
     "ser": [_s("f:HSN1F", "New home sales", "bar", TEAL, "l", "k"), _s("f:MSACSR", "Months of supply", "line", AMBER, "r", "")]},
    # ---- Trade & Capital Flows
    {"id": "trd_ca", "tp": "trd", "lab": "Current account", "title": "Current Account Balance by Country (G20)",
     "sub": "% of GDP · current year, IMF estimate · surplus (+) / deficit (−)", "src": "IMF World Economic Outlook",
     "kind": "xb", "x": "imf:BCA_NGDPD|wb:ca", "ser": [{"n": "Current account", "c": TEAL}], "u": "%",
     "signc": [TEAL, BROWN], "src2": "World Bank (latest year)",
     "sub2": "% of GDP · latest year per country · surplus (+) / deficit (−)"},
    {"id": "trd_us", "tp": "trd", "lab": "US trade balance", "title": "US Trade in Goods & Services",
     "sub": "Trade balance, USD bn per month (bars) · exports and imports, USD bn (lines, right)",
     "src": "Census Bureau · BEA via FRED", "kind": "ts", "tf": "5Y",
     "ser": [_s("f:BOPGSTB/1000", "Trade balance", "bar", BROWN, "l", "$bn"),
             _s("f:BOPTEXP/1000", "Exports", "line", TEAL, "r", "$bn"),
             _s("f:BOPTIMP/1000", "Imports", "line", BLUE, "r", "$bn")]},
    {"id": "trd_fx", "tp": "trd", "lab": "Dollar vs EUR · CNY · JPY", "title": "Exchange Rates vs the US Dollar",
     "sub": "Indexed to 100 at the start of the selected range · above 100 = currency stronger vs USD · monthly average",
     "src": "Federal Reserve via FRED", "kind": "ts", "tf": "5Y", "idx": 1,
     "src2": "ECB reference rates",
     "ser": [_s("f:DEXUSEU|e:FX_EUR", "Euro (USD per EUR)", "line", BLUE, "l", ""),
             _s("f:DEXCHUS:inv|e:FX_CNY", "Yuan (USD per CNY)", "line", PURPLE, "l", ""),
             _s("f:DEXJPUS:inv|e:FX_JPY", "Yen (USD per JPY)", "line", PINK, "l", "")]},
    {"id": "trd_hold", "tp": "trd", "lab": "Foreign Treasury holdings", "title": "Who Holds US Treasuries",
     "sub": "Federal debt held by foreign & international investors (bars) and by the Federal Reserve (line), USD bn",
     "src": "US Treasury · Federal Reserve via FRED", "kind": "ts", "tf": "10Y",
     "ser": [_s("f:FDHBFIN", "Foreign & international", "bar", VIOLET, "l", "$bn"),
             _s("f:FDHBFRBN", "Federal Reserve", "line", AMBER, "l", "$bn")]},
]
CHART_IDS = [c["id"] for c in CHARTS]


# ----------------------------------------------------------------------
# Yardımcılar
# ----------------------------------------------------------------------
def _now():
    return datetime.now(timezone.utc)


def _num(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    if x != x or x in (float("inf"), float("-inf")):
        return None
    return x


def _get(url, params=None, accept=None, timeout=20):
    """GET → (durum kodu, metin). Ağ / kütüphane yoksa (0, ''). TLS doğrulaması her zaman açık."""
    if requests is None:
        return 0, ""
    h = {"User-Agent": _UA, "Accept": accept or "text/csv, application/json;q=0.9, */*;q=0.5",
         "Accept-Language": "en-US,en;q=0.9"}
    try:
        r = requests.get(url, params=params, headers=h, timeout=timeout)
        return r.status_code, r.text or ""
    except Exception:
        return 0, ""


def _get_retry(url, params=None, accept=None, timeout=20, src=None):
    """Bir kez yeniden dener (429 → 4 sn bekler). src verilirse başarısızlık nedeni _ERR'e yazılır."""
    st_, txt = _get(url, params, accept, timeout)
    if st_ in (0, 429, 500, 502, 503, 504):
        time.sleep(4.0 if st_ == 429 else 1.5)
        st_, txt = _get(url, params, accept, timeout)
    if src and st_ != 200:
        _note(src, st_)
    return st_, txt


_ERR = globals().get("_ERR") or {}      # kaynak → son başarısızlık nedeni (bileşende gösterilir)
_KEYS = globals().get("_KEYS") or {"fred": os.environ.get("FRED_API_KEY", "")}


def set_fred_key(key):
    """Streamlit Secrets'taki FRED_API_KEY (ücretsiz) → fredgraph.csv yerine resmi FRED API'si. Anahtar loglanmaz."""
    k = str(key or "").strip()
    if k != _KEYS.get("fred"):
        _KEYS["fred"] = k
        with _LOCK:
            _ST["last_try"] = 0.0           # yeni anahtar → başarısız FRED hemen yeniden denensin


def _note(src, st_):
    _ERR[src] = "no connection / timeout" if not st_ else ("rate limited (HTTP 429)" if st_ == 429 else f"HTTP {st_}")


def _rnd(x, sig=5):
    return float(f"{x:.{sig}g}")


_DATE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")


def _parse_date(s):
    m = _DATE.match(str(s or "").strip())
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


# ----------------------------------------------------------------------
# FRED
# ----------------------------------------------------------------------
def parse_fred_csv(text):
    """fredgraph.csv → [('YYYY-MM-DD', değer)] (boş / '.' değerler atlanır). Başlık 'observation_date' ya da 'DATE'."""
    out = []
    t = (text or "").lstrip("﻿")
    if not t or "<html" in t[:200].lower():
        return out
    rd = csv.reader(io.StringIO(t))
    head = next(rd, None)
    if not head or len(head) < 2:
        return out
    for row in rd:
        if len(row) < 2:
            continue
        d = _parse_date(row[0])
        v = _num(row[1]) if row[1].strip() not in ("", ".") else None
        if d is not None and v is not None:
            out.append((d.isoformat(), v))
    out.sort()
    return out


def _monthly_avg(obs):
    """Günlük gözlemler → ay ortalaması (FRED 'fq' parametresini yok sayarsa)."""
    acc = {}
    for d, v in obs:
        k = d[:7]
        s, n = acc.get(k, (0.0, 0))
        acc[k] = (s + v, n + 1)
    return [(k + "-01", s / n) for k, (s, n) in sorted(acc.items())]


def _looks_daily(obs):
    if len(obs) < 8:
        return False
    gaps = [(_parse_date(b[0]) - _parse_date(a[0])).days for a, b in zip(obs[-8:-1], obs[-7:])]
    return sorted(gaps)[len(gaps) // 2] <= 4


def parse_fred_json(text):
    """FRED API (series/observations, JSON) → [('YYYY-MM-DD', değer)]."""
    try:
        js = json.loads(text or "")
    except ValueError:
        return []
    out = []
    for o in (js or {}).get("observations") or []:
        d = _parse_date(o.get("date"))
        v = _num(o.get("value")) if str(o.get("value")).strip() not in ("", ".") else None
        if d is not None and v is not None:
            out.append((d.isoformat(), v))
    out.sort()
    return out


def fetch_fred_one(sid, freq):
    key = _KEYS.get("fred")
    if key:                                 # resmi API (anahtarlı) — sunuculardan güvenilir
        prm = {"series_id": sid, "api_key": key, "file_type": "json",
               "observation_start": START_W if freq == "w" else START}
        if freq == "d":
            prm.update({"frequency": "m", "aggregation_method": "avg"})
        st_, txt = _get_retry(FRED_API, params=prm, accept="application/json", timeout=25, src="fred")
        if st_ == 200:
            obs = parse_fred_json(txt)
            if freq == "d" and _looks_daily(obs):
                obs = _monthly_avg(obs)
            return (obs or None), st_
        if st_ in (400, 401, 403):
            _ERR["fred"] = f"FRED API key rejected (HTTP {st_})"
            return None, st_
    prm = {"id": sid, "cosd": START_W if freq == "w" else START}
    if freq == "d":
        prm.update({"fq": "Monthly", "fam": "avg"})
    st_, txt = _get_retry(FRED_URL, params=prm, timeout=25, src="fred")
    if st_ != 200 and st_ not in (0, 403) and freq == "d":
        prm.pop("fq", None)
        prm.pop("fam", None)
        st_, txt = _get_retry(FRED_URL, params=prm, timeout=25, src="fred")
    if st_ != 200:
        return None, st_
    obs = parse_fred_csv(txt)
    if not obs:
        _ERR["fred"] = "unexpected answer (no CSV)"
    if freq == "d" and _looks_daily(obs):
        obs = _monthly_avg(obs)
    return (obs or None), st_


FRED_BATCH = 10


def parse_fred_multi(text):
    """Çok sütunlu fredgraph.csv (id=A,B,C) → {kimlik: [('YYYY-MM-DD', v)]}."""
    out = {}
    t = (text or "").lstrip("\ufeff")
    if not t or "<html" in t[:200].lower():
        return out
    rd = csv.reader(io.StringIO(t))
    head = next(rd, None)
    if not head or len(head) < 2:
        return out
    keys = [h.strip() for h in head[1:]]
    for k in keys:
        out[k] = []
    for row in rd:
        d = _parse_date(row[0]) if row else None
        if d is None:
            continue
        ds = d.isoformat()
        for i, k in enumerate(keys, 1):
            if i < len(row) and row[i].strip() not in ("", "."):
                v = _num(row[i])
                if v is not None:
                    out[k].append((ds, v))
    return out


def _fred_batch(sids, freq):
    """Bir istekte en çok FRED_BATCH seri → ({kimlik: gözlemler}, durum). Başarısızsa (None, durum)."""
    n = len(sids)
    prm = {"id": ",".join(sids), "cosd": ",".join([START_W if freq == "w" else START] * n)}
    if freq == "d":
        prm.update({"fq": ",".join(["Monthly"] * n), "fam": ",".join(["avg"] * n)})
    st_, txt = _get_retry(FRED_URL, params=prm, timeout=45, src="fred")
    if st_ != 200:
        return None, st_
    cols = parse_fred_multi(txt)
    if not cols:
        _ERR["fred"] = "unexpected answer (no CSV)"
        return None, st_
    out = {}
    for sid in sids:
        obs = cols.get(sid) or []
        if freq == "d" and _looks_daily(obs):
            obs = _monthly_avg(obs)
        if obs:
            out[sid] = obs
    return out, st_


def fetch_fred(ids=None):
    """Tüm FRED serileri. Anahtarsız: fredgraph.csv sıklık gruplarına göre toplu (≈ 9 istek yerine 76 değil), eksik
    kalan seri tek tek; FRED bağlantı vermiyor / HTTP 403 ise tek tek denenmez. FRED_API_KEY varsa resmi API (seri
    başına bir istek, 3 paralel; ilk 8 istek başarısızsa kalanlar denenmez)."""
    ids = dict(ids or FRED)
    res = {}
    cnt = {"ok": 0, "bad": 0}
    _ERR.pop("fred", None)

    def put(sid, obs):
        res[sid] = {"f": {"d": "m"}.get(ids[sid], ids[sid]), "o": [[d, _rnd(v)] for d, v in obs]}

    if not _KEYS.get("fred"):
        groups = {}
        for sid, f in ids.items():
            groups.setdefault(f, []).append(sid)
        batches = [(f, l[i:i + FRED_BATCH]) for f, l in groups.items() for i in range(0, len(l), FRED_BATCH)]

        def onebatch(b):
            f, sids = b
            try:
                got, st_ = _fred_batch(sids, f)
            except Exception:
                got, st_ = None, 0
            if got is None and st_ in (0, 403):
                return {}                   # FRED bu sunucuya kapalı → tek tek denemenin anlamı yok
            got = got or {}
            for sid in [x for x in sids if x not in got]:
                try:
                    obs, _ = fetch_fred_one(sid, f)
                except Exception:
                    obs = None
                if obs:
                    got[sid] = obs
            return got

        with ThreadPoolExecutor(max_workers=3) as ex:
            for got in ex.map(onebatch, batches):
                for sid, obs in got.items():
                    put(sid, obs)
        return res, len(res) >= len(ids) - 3

    def one(sid):
        if cnt["ok"] == 0 and cnt["bad"] >= 8:
            return sid, None
        try:
            obs, st_ = fetch_fred_one(sid, ids[sid])
        except Exception:
            obs, st_ = None, 0
        if obs:
            cnt["ok"] += 1
        elif st_ in (0, 403):
            cnt["bad"] += 1
        return sid, obs

    with ThreadPoolExecutor(max_workers=3) as ex:
        for sid, obs in ex.map(one, list(ids)):
            if obs:
                put(sid, obs)
    return res, len(res) >= len(ids) - 3


# ----------------------------------------------------------------------
# ECB Data Portal (SDMX-CSV)
# ----------------------------------------------------------------------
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


def _period_to_date(tp, freq):
    tp = str(tp or "").strip()
    m = re.match(r"^(\d{4})-(\d{2})$", tp)
    if m:
        return f"{m.group(1)}-{m.group(2)}-01"
    m = re.match(r"^(\d{4})-?Q([1-4])$", tp)
    if m:
        return f"{m.group(1)}-{(int(m.group(2)) - 1) * 3 + 1:02d}-01"
    m = re.match(r"^(\d{4})$", tp)
    if m:
        return f"{tp}-01-01"
    d = _parse_date(tp[:10])
    return d.isoformat() if d else None


def fetch_ecb():
    res = {}
    _ERR.pop("ecb", None)
    for k, (flow, key) in ECB_SER.items():
        st_, txt = _get_retry(ECB_URL.format(flow=flow, key=key), params={"format": "csvdata", "startPeriod": START[:7]},
                              accept="text/csv", timeout=25, src="ecb")
        if st_ != 200:
            continue
        obs = []
        for r in _sdmx_rows(txt):
            d = _period_to_date(r.get("TIME_PERIOD"), "m")
            v = _num(r.get("OBS_VALUE"))
            if d and v is not None:
                obs.append([d, _rnd(v)])
        if obs:
            res[k] = {"f": "m", "o": sorted(obs)}
    st_, txt = _get_retry(ECB_URL.format(flow=ECB_FX[0], key=ECB_FX[1]),
                          params={"format": "csvdata", "startPeriod": "1999-01"}, accept="text/csv", timeout=25, src="ecb")
    if st_ == 200:
        per = {}
        for r in _sdmx_rows(txt):
            cur = str(r.get("CURRENCY") or "").upper()
            d = _period_to_date(r.get("TIME_PERIOD"), "m")
            v = _num(r.get("OBS_VALUE"))
            if cur and d and v:
                per.setdefault(cur, {})[d] = v
        usd = per.get("USD") or {}
        if usd:                             # USD başına EUR / CNY / JPY (FRED DEXUSEU, 1/DEXCHUS, 1/DEXJPUS ile aynı yön)
            res["FX_EUR"] = {"f": "m", "o": [[d, _rnd(v)] for d, v in sorted(usd.items())]}
            for c in ("CNY", "JPY"):
                o = [[d, _rnd(usd[d] / v, 6)] for d, v in sorted((per.get(c) or {}).items()) if d in usd]
                if o:
                    res["FX_" + c] = {"f": "m", "o": o}
    return res, ("EUR3M" in res and "FX_EUR" in res)


# ----------------------------------------------------------------------
# IMF DataMapper — bir istek tüm ülke + bölge değerlerini verir
# ----------------------------------------------------------------------
def _imf_alias(iso):
    if mc is not None:
        return mc.IMF_ALIAS.get(iso, iso)
    return iso


def parse_imf_all(js, code, cy):
    """{'g': {grup: {yıl: v}}, 'c': {iso3: {yıl: v}}} — ülkelerde yalnızca cy−2 … cy+1."""
    vals = ((js or {}).get("values") or {}).get(code) or {}
    g, c = {}, {}
    known = mc.COUNTRY if mc is not None else None
    for k, ser in vals.items():
        if not isinstance(ser, dict):
            continue
        if k in IMF_GROUPS:
            g[k] = {str(y): _rnd(v) for y, v in ((y, _num(x)) for y, x in ser.items()) if v is not None
                    and str(y).isdigit()}
            continue
        iso = _imf_alias(k)
        if known is not None and iso not in known:
            continue
        sub = {}
        for y in range(cy - 2, cy + 2):
            v = _num(ser.get(str(y)))
            if v is not None:
                sub[str(y)] = round(v, 2)
        if sub:
            c[iso] = sub
    return {"g": g, "c": c}


def fetch_imf(cy=None):
    cy = cy or _now().year
    res = {}
    _ERR.pop("imf", None)

    def one(code):
        st_, txt = _get_retry(IMF_URL + code, accept="application/json", timeout=30, src="imf")
        if st_ != 200:
            return code, None
        try:
            return code, parse_imf_all(json.loads(txt), code, cy)
        except ValueError:
            return code, None

    with ThreadPoolExecutor(max_workers=4) as ex:
        for code, d in ex.map(one, IMF_CODES):
            if d and (d["g"] or d["c"]):
                res[code] = d
    return res, len(res) == len(IMF_CODES)


# ----------------------------------------------------------------------
# Dünya Bankası — kredi faizi ve altın rezervi değeri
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
        common = sorted((y for y in ys if y in xg.get(iso, {})), reverse=True)
        for y in common:
            g = (ys[y] - xg[iso][y]) / 1e9
            if g > 0.05:
                out[iso] = [round(g, 2), y]
            break
    return out


def parse_wb_agg(rows):
    """Bölge serileri (WLD / HIC / LMY) → {grup: {yıl: v}}."""
    out = {}
    for r in rows:
        g = str((r or {}).get("countryiso3code") or "").upper()
        v = _num((r or {}).get("value"))
        y = str((r or {}).get("date") or "")
        if g in WB_GROUPS and v is not None and y.isdigit():
            out.setdefault(g, {})[y] = round(v, 2)
    return out


def parse_wb_years(rows):
    """Ülke başına yıllar (GEP tahminleri) → {iso3: {yıl: v}}."""
    out = {}
    known = mc.COUNTRY if mc is not None else None
    for r in rows:
        iso = str((r or {}).get("countryiso3code") or "").upper()
        v = _num((r or {}).get("value"))
        y = str((r or {}).get("date") or "")
        if iso and v is not None and y.isdigit() and (known is None or iso in known):
            out.setdefault(iso, {})[y] = round(v, 2)
    return out


def parse_wb_quarters(rows):
    """GEM çeyrekleri ('2026Q2') → {iso3: {'2026-Q2': seviye}}."""
    out = {}
    for r in rows:
        iso = str((r or {}).get("countryiso3code") or "").upper()
        v = _num((r or {}).get("value"))
        m = re.match(r"^(\d{4})Q([1-4])$", str((r or {}).get("date") or ""))
        if iso and v is not None and m:
            out.setdefault(iso, {})[f"{m.group(1)}-Q{m.group(2)}"] = v
    return out


def fetch_wb(cy=None):
    """Kredi faizi, altın değeri + IMF yedekleri: dünya / yüksek gelir / düşük-orta gelir büyüme ve enflasyonu,
    ülke bazında cari denge ve bütçe dengesi (% GSYH), Global Economic Prospects büyüme tahminleri."""
    cy = cy or _now().year
    res = {}
    _ERR.pop("wb", None)
    js = "application/json"
    st_, txt = _get_retry(WB_URL.format(code="FR.INR.LEND"), params={"format": "json", "mrnev": 1, "per_page": 500},
                          accept=js, timeout=25, src="wb")
    if st_ == 200:
        d = parse_wb_latest(_wb_rows(txt))
        if d:
            res["lend"] = d
    prm = {"format": "json", "mrv": 5, "per_page": 2000}
    s1, t1 = _get_retry(WB_URL.format(code="FI.RES.TOTL.CD"), params=prm, accept=js, timeout=30, src="wb")
    s2, t2 = _get_retry(WB_URL.format(code="FI.RES.XGLD.CD"), params=prm, accept=js, timeout=30, src="wb")
    if s1 == 200 and s2 == 200:
        d = parse_wb_gold(_wb_rows(t1), _wb_rows(t2))
        if d:
            res["gold"] = d
    agg = {}
    for code, k in WB_AGG.items():
        st_, txt = _get_retry(WB_URLC.format(c=";".join(WB_GROUPS), code=code),
                              params={"format": "json", "date": f"1980:{cy}", "per_page": 1000}, accept=js, timeout=25,
                              src="wb")
        d = parse_wb_agg(_wb_rows(txt)) if st_ == 200 else {}
        if d:
            agg[k] = d
    if agg:
        res["agg"] = agg
    for code, k in WB_CTRY.items():
        st_, txt = _get_retry(WB_URL.format(code=code), params={"format": "json", "mrnev": 1, "per_page": 500},
                              accept=js, timeout=25, src="wb")
        d = parse_wb_latest(_wb_rows(txt)) if st_ == 200 else {}
        if d:
            res[k] = d
    st_, txt = _get_retry(WB_URL.format(code="NYGDPMKTPKDZ"),
                          params={"format": "json", "source": 27, "date": f"{cy}:{cy + 1}", "per_page": 1000},
                          accept=js, timeout=25, src="wb")
    d = parse_wb_years(_wb_rows(txt)) if st_ == 200 else {}
    if d:
        res["gep"] = d
    st_, txt = _get_retry(WB_URLC.format(c=";".join(i for i, _ in HEAT), code="NYGDPMKTPSAKD"),
                          params={"format": "json", "source": 15, "date": f"{HEAT_START - 1}Q1:{cy}Q4",
                                  "per_page": 3000}, accept=js, timeout=30, src="wb")
    d = parse_wb_quarters(_wb_rows(txt)) if st_ == 200 else {}
    if d:
        res["gemq"] = d
    return res, len(res) >= 6


# ----------------------------------------------------------------------
# OECD — çeyreklik GSYH YoY (ısı haritası)
# ----------------------------------------------------------------------
def parse_oecd_gdpq(rows):
    """OECD KEI satırları → {iso3: {'YYYY-Qn': YoY}} (ülke başına en iyi seri; hazır YoY yoksa seviyeden hesap)."""
    if mc is None:
        return {}
    series = {}
    for r in rows:
        area = str(r.get("REF_AREA") or "").upper()
        if str(r.get("MEASURE") or "").upper() not in ("B1GQ_Q", "B1GQ") or str(r.get("FREQ") or "Q").upper() != "Q":
            continue
        tp = str(r.get("TIME_PERIOD") or "")
        v = _num(r.get("OBS_VALUE"))
        if v is None or not re.match(r"^\d{4}-Q[1-4]$", tp):
            continue
        sk = (area,) + tuple(str(r.get(d) or "") for d in mc.OECD_DIMS[1:])
        ent = series.setdefault(sk, {"d": r, "obs": {}})
        ent["obs"][tp] = v
    best = {}
    for sk, ent in series.items():
        pref = mc._oecd_pref("gdp", ent["d"])
        if pref is None:
            continue
        tr = str(ent["d"].get("TRANSFORMATION") or "").upper()
        yo = {}
        for tp, v in ent["obs"].items():
            if tr == "GY":
                yo[tp] = round(v, 2)
            else:
                b = ent["obs"].get(mc._shift_months(tp, -4))
                if b:
                    yo[tp] = round((v / b - 1) * 100, 2)
        if not yo:
            continue
        rank = (max(yo), pref, len(yo))
        if sk[0] not in best or rank > best[sk[0]][0]:
            best[sk[0]] = (rank, yo)
    return {iso: yo for iso, (_, yo) in best.items()}


def fetch_oecd(dims=None):
    if mc is None:
        return {}, False, dims
    agency, flow, ver = mc.OECD_FLOW
    areas = "+".join(iso for iso, _ in HEAT)
    prm = {"startPeriod": f"{HEAT_START - 1}-01", "dimensionAtObservation": "AllDimensions", "format": "csvfile"}
    _ERR.pop("oecd", None)

    def go(dl):
        sel = {"REF_AREA": areas, "FREQ": "Q", "MEASURE": "B1GQ_Q"}       # KEI'de GSYH kodu B1GQ_Q
        key = ".".join(sel.get(d, "") for d in dl)
        url = f"{OECD_BASE}data/{agency},{flow},{ver}/{key}"
        st_, txt = _get(url, params=prm, timeout=60)
        if st_ in (0, 429, 503):
            time.sleep(6.0)
            st_, txt = _get(url, params=prm, timeout=60)
        if st_ != 200:
            _note("oecd", st_)
            return st_, {}
        d = parse_oecd_gdpq(mc.parse_sdmx(txt))
        if not d:
            _ERR["oecd"] = "no quarterly GDP rows in the answer"
        return st_, d

    if not dims:                        # Global Macro modülü boyut sırasını zaten öğrendiyse onu kullan
        try:
            dims = ((mc._ST.get("snap") or {}).get("oecd_dims")) or None
        except Exception:
            dims = None
    dl = list(dims or mc.OECD_DIMS)
    st_, d = go(dl)
    if not d and st_ in (400, 404):
        s2, xml = _get(f"{OECD_BASE}dataflow/{agency}/{flow}/{ver}", params={"references": "datastructure"},
                       accept="application/xml", timeout=30)
        got = mc._oecd_dims_from_structure(xml) if s2 == 200 else []
        if "MEASURE" in got and "REF_AREA" in got and got != dl:
            st2, d2 = go(got)
            if d2:
                d, dl = d2, got
    res = {"gdpq": d} if d else {}
    m = fetch_oecd_m(dl)                     # aylık yedek seriler (TÜFE, işsizlik, faizler, üretim, perakende …)
    if m:
        res["m"] = m
    return res, bool(d and m), dl


def parse_oecd_m(rows):
    """KEI aylık satırları → {'ÖLÇÜ:BÖLGE:tür': {'f': 'm', 'o': [[tarih, v]]}} (tür: lvl / yoy / mom)."""
    pref_act = {"BTE": 4, "G47": 4, "_T": 3, "_Z": 3, "": 2, "C": 1}
    groups = {}
    for r in rows:
        if str(r.get("FREQ") or "M").upper() != "M":
            continue
        meas = str(r.get("MEASURE") or "").upper()
        area = str(r.get("REF_AREA") or "").upper()
        if meas not in OECD_M_MEAS:
            continue
        kind = {"GY": "yoy", "G1": "mom", "_Z": "lvl", "": "lvl"}.get(str(r.get("TRANSFORMATION") or "").upper())
        if kind is None or (meas in ("UNEMP", "IR3TIB", "IRLT", "CCICP") and kind != "lvl"):
            continue
        d = _period_to_date(r.get("TIME_PERIOD"), "m")
        v = _num(r.get("OBS_VALUE"))
        if not d or v is None:
            continue
        unit, act = str(r.get("UNIT_MEASURE") or "").upper(), str(r.get("ACTIVITY") or "").upper()
        adj = str(r.get("ADJUSTMENT") or "").upper()
        groups.setdefault((meas, area, kind, unit, act, adj), {})[d] = v
    best = {}
    for (meas, area, kind, unit, act, adj), obs in groups.items():
        rank = (pref_act.get(act, 0), adj == "Y", unit in ("IX", "PA", "PT_LF", "PB", "GR"), len(obs))
        k = f"{meas}:{area}:{kind}"
        if k not in best or rank > best[k][0]:
            best[k] = (rank, obs)
    return {k: {"f": "m", "o": [[d, _rnd(v)] for d, v in sorted(obs.items())]} for k, (_, obs) in best.items()}


def fetch_oecd_m(dl):
    if mc is None:
        return {}
    agency, flow, ver = mc.OECD_FLOW
    sel = {"REF_AREA": "+".join(OECD_M_AREAS), "FREQ": "M", "MEASURE": "+".join(OECD_M_MEAS),
           "TRANSFORMATION": "_Z+GY+G1"}
    key = ".".join(sel.get(d, "") for d in dl)
    url = f"{OECD_BASE}data/{agency},{flow},{ver}/{key}"
    prm = {"startPeriod": "2000-01", "dimensionAtObservation": "AllDimensions", "format": "csvfile"}
    st_, txt = _get(url, params=prm, timeout=90)
    if st_ in (0, 429, 503):
        time.sleep(8.0)
        st_, txt = _get(url, params=prm, timeout=90)
    if st_ != 200:
        _note("oecd", st_)
        return {}
    return parse_oecd_m(mc.parse_sdmx(txt))


# ----------------------------------------------------------------------
# BIS — konut fiyatları (FRED yedeği) · Yahoo — Brent, bakır, dolar endeksi (FRED yedeği)
# ----------------------------------------------------------------------
def fetch_bis():
    _ERR.pop("bis", None)
    acc = "application/vnd.sdmx.data+csv;version=1.0.0, text/csv;q=0.9, */*;q=0.5"
    st_, txt = _get_retry(BIS_SPP_URL.format(key="Q." + "+".join(BIS_SPP) + ".N.628"),
                          params={"startPeriod": "1995", "detail": "dataonly"}, accept=acc, timeout=30, src="bis")
    if st_ != 200:
        return {}, False
    per = {}
    for r in _sdmx_rows(txt):
        a = str(r.get("REF_AREA") or "").upper()
        d = _period_to_date(r.get("TIME_PERIOD"), "q")
        v = _num(r.get("OBS_VALUE"))
        if a and d and v is not None:
            per.setdefault(a, {})[d] = v
    spp = {a: {"f": "q", "o": [[d, _rnd(v)] for d, v in sorted(o.items())]} for a, o in per.items()}
    return ({"spp": spp} if spp else {}), bool(spp)


def fetch_yahoo():
    """Aylık kapanışlar (yfinance; uygulama zaten kullanıyor). Kütüphane yoksa boş."""
    try:
        import yfinance as yf
    except Exception:
        _ERR["yahoo"] = "yfinance not installed"
        return {}, False
    _ERR.pop("yahoo", None)
    res = {}
    for t in YAHOO:
        try:
            h = yf.Ticker(t).history(period="max", interval="1mo", auto_adjust=False)
            col = h["Close"].dropna()
            o = {}
            for ts, v in col.items():
                o[f"{ts.year:04d}-{ts.month:02d}-01"] = float(v)
            if o:
                res[t] = {"f": "m", "o": [[d, _rnd(v)] for d, v in sorted(o.items()) if d >= "1990-01-01"]}
        except Exception:
            _ERR["yahoo"] = "no answer from Yahoo"
    return res, len(res) == len(YAHOO)


# ----------------------------------------------------------------------
# Seri dönüşümleri ve kodlama (bileşene giden kompakt biçim)
# ----------------------------------------------------------------------
_LAG = {"m": 12, "q": 4, "a": 1, "w": 52}


def _gidx(d, f):
    y, m = int(d[:4]), int(d[5:7])
    if f == "m":
        return y * 12 + m - 1
    if f == "q":
        return y * 4 + (m - 1) // 3
    return y


def transform(raw, tr="lvl", div=1.0):
    """Ham seri {'f', 'o': [[tarih, v]]} → (f, [(tarih, v')]) — yoy / mom / diff / inv / lvl, bölen uygulanır."""
    f = raw.get("f") or "m"
    obs = [(d, float(v)) for d, v in raw.get("o") or [] if _num(v) is not None]
    out = []
    if tr in ("yoy", "mom", "diff"):
        if f == "w":
            lag = 52 if tr == "yoy" else 1
            for i in range(lag, len(obs)):
                a, b = obs[i - lag][1], obs[i][1]
                if tr == "diff":
                    out.append((obs[i][0], b - a))
                elif a:
                    out.append((obs[i][0], (b / a - 1) * 100))
        else:
            gi = {_gidx(d, f): v for d, v in obs}
            lag = _LAG.get(f, 12) if tr == "yoy" else 1
            for d, v in obs:
                a = gi.get(_gidx(d, f) - lag)
                if a is None:
                    continue
                if tr == "diff":
                    out.append((d, v - a))
                elif a:
                    out.append((d, (v / a - 1) * 100))
    elif tr == "inv":
        out = [(d, 1.0 / v) for d, v in obs if v]
    else:
        out = list(obs)
    if div and div != 1:
        out = [(d, v / div) for d, v in out]
    return f, out


def encode(f, obs, pj=None):
    """Kompakt seri {'f','s','v'}: m/q/a → ızgara başlangıcı (ay / çeyrek / yıl sırası), w → ilk gün (1970'ten beri,
    7 günlük adım; tatil kayması yuvarlanır). Boşluklar null. Değerler 4 anlamlı basamak."""
    if not obs:
        return None
    vals = [_rnd(v, 4) if abs(v) >= 1e-9 else 0.0 for _, v in obs]
    if f == "w":
        days = [(date.fromisoformat(d) - date(1970, 1, 1)).days for d, _ in obs]
        idx = [int(round((x - days[0]) / 7.0)) for x in days]
        s = days[0]
    else:
        idx = [_gidx(d, f) for d, _ in obs]
        s = idx[0]
        idx = [i - s for i in idx]
    grid = [None] * (idx[-1] + 1)
    for i, v in zip(idx, vals):
        grid[i] = v
    out = {"f": f, "s": s, "v": grid}
    if pj is not None:
        out["pj"] = pj
    return out


def _parse_ref(ref):
    """'f:PI:mom' / 'f:ICSA/1000' / 'i:NGDP_RPCH:WEOWORLD' / 'e:EUR3M' → (kaynak, kimlik, dönüşüm, bölen)."""
    div = 1.0
    if "/" in ref:
        ref, d = ref.rsplit("/", 1)
        div = _num(d) or 1.0
    p = ref.split(":")
    src = p[0]
    if src in ("i", "w"):
        return src, p[1] + ":" + (p[2] if len(p) > 2 else ("WEOWORLD" if src == "i" else "WLD")), "lvl", div
    if src in ("o", "b"):                   # 'o:CP:USA:yoy' · 'b:SPP:US:yoy'
        return src, p[1] + ":" + (p[2] if len(p) > 2 else ""), p[3] if len(p) > 3 else "lvl", div
    return src, p[1] if len(p) > 1 else "", p[2] if len(p) > 2 else "lvl", div


def resolve(ref, snap, cy):
    """Referans (yedeklerle, '|') → (kodlanmış seri, kullanılan referans) ya da (None, None)."""
    for alt in str(ref).split("|"):
        src, sid, tr, div = _parse_ref(alt.strip())
        raw = None
        pj = None
        if src == "f":
            raw = ((snap.get("fred") or {}).get("d") or {}).get(sid)
        elif src == "e":
            raw = ((snap.get("ecb") or {}).get("d") or {}).get(sid)
        elif src == "i":
            code, grp = sid.split(":", 1)
            g = ((((snap.get("imf") or {}).get("d") or {}).get(code) or {}).get("g") or {}).get(grp) or {}
            o = sorted([f"{y}-01-01", v] for y, v in g.items() if str(y).isdigit() and int(y) <= cy + 5)
            raw = {"f": "a", "o": o} if o else None
            pj = cy
        elif src == "o":
            meas, area = sid.split(":", 1)
            m = (((snap.get("oecd") or {}).get("d") or {}).get("m")) or {}
            if meas == "SPREAD":            # 10 yıllık − 3 aylık faiz (aynı ay)
                a = dict((d, v) for d, v in (m.get(f"IRLT:{area}:lvl") or {}).get("o") or [])
                b = dict((d, v) for d, v in (m.get(f"IR3TIB:{area}:lvl") or {}).get("o") or [])
                o = [[d, round(a[d] - b[d], 3)] for d in sorted(a) if d in b]
                raw = {"f": "m", "o": o} if o else None
            elif m.get(f"{meas}:{area}:{tr}"):
                raw, tr = m[f"{meas}:{area}:{tr}"], "lvl"
            else:
                raw = m.get(f"{meas}:{area}:lvl")
        elif src == "b":
            raw = ((((snap.get("bis") or {}).get("d") or {}).get("spp")) or {}).get(sid.split(":", 1)[1])
        elif src == "y":
            raw = ((snap.get("yahoo") or {}).get("d") or {}).get(sid)
        elif src == "w":
            code, grp = sid.split(":", 1)
            g = ((((snap.get("wb") or {}).get("d") or {}).get("agg") or {}).get(WB_AGG.get(code, "")) or {}).get(grp) or {}
            o = sorted([f"{y}-01-01", v] for y, v in g.items() if str(y).isdigit())
            raw = {"f": "a", "o": o} if o else None
        if not raw or not raw.get("o"):
            continue
        f, obs = transform(raw, tr, div)
        enc = encode(f, obs, pj=pj)
        if enc:
            return enc, alt.strip()
    return None, None


# ----------------------------------------------------------------------
# Ülke çubukları ve ısı haritası
# ----------------------------------------------------------------------
def _cinfo(iso):
    c = (mc.COUNTRY.get(iso) if mc is not None else None) or {}
    return c.get("a2", ""), c.get("n", iso)


def _g20():
    return list(mc.G20) if mc is not None else []


def _plabel(p, est=False):
    if mc is not None:
        try:
            return mc.period_label(p, est=est)
        except Exception:
            pass
    return str(p)


def xbars(ch, snap, macro, cy):
    """Ülke çubukları (yedeklerle, '|'): ([{'i','a2','n','v':[…],'p':[…]}], kullanılan kaynak)."""
    for alt in str(ch.get("x") or "").split("|"):
        rows = _xbars1(alt.strip(), snap, macro, cy)
        if rows:
            return rows, alt.strip()
    return [], None


def _xbars1(x, snap, macro, cy):
    rows = []
    if x.startswith("macro:"):
        k = x.split(":", 1)[1]
        keys = list((mc.IND_KEYS if mc is not None else []))
        if not macro or k not in keys:
            return []
        j = keys.index(k)
        srcs = (macro or {}).get("src") or {}
        for r in macro.get("c") or []:
            if r.get("g") and r["v"][j] is not None:
                rows.append({"i": r["i"], "a2": r["a2"], "n": r["n"], "v": [r["v"][j]],
                             "p": [r["p"][j] + " · " + str(srcs.get(r["s"][j], r["s"][j]))]})
        return rows
    if x.startswith("imf:"):
        p = x.split(":")
        code, two = p[1], len(p) > 2
        cd = ((((snap.get("imf") or {}).get("d") or {}).get(code) or {}).get("c")) or {}
        for iso in _g20():
            ys = cd.get(iso) or {}
            a2, n = _cinfo(iso)
            if two:
                v = [ys.get(str(cy)), ys.get(str(cy + 1))]
                pp = [f"{cy} IMF est.", f"{cy + 1} IMF projection"]
            else:
                y = str(cy) if str(cy) in ys else str(cy - 1)
                v, pp = [ys.get(y)], [f"{y} IMF" + (" est." if int(y) >= cy else "")]
            if any(z is not None for z in v):
                rows.append({"i": iso, "a2": a2, "n": n, "v": v, "p": pp})
        return rows
    wb = (snap.get("wb") or {}).get("d") or {}
    if x.startswith("wb:"):
        d = wb.get(x.split(":", 1)[1]) or {}
        for iso in _g20():
            if iso in d:
                a2, n = _cinfo(iso)
                rows.append({"i": iso, "a2": a2, "n": n, "v": [d[iso][0]], "p": [d[iso][1] + " · World Bank"]})
        return rows
    if x == "gep":
        d = wb.get("gep") or {}
        for iso in _g20():
            ys = d.get(iso) or {}
            v = [ys.get(str(cy)), ys.get(str(cy + 1))]
            if any(z is not None for z in v):
                a2, n = _cinfo(iso)
                rows.append({"i": iso, "a2": a2, "n": n, "v": v,
                             "p": [f"{cy} World Bank est.", f"{cy + 1} World Bank forecast"]})
        return rows
    if x == "rates":
        keys = list((mc.IND_KEYS if mc is not None else []))
        j = keys.index("rate") if "rate" in keys else -1
        mrow = {r["i"]: r for r in ((macro or {}).get("c") or [])}
        lend = wb.get("lend") or {}
        for iso in _g20():
            a2, n = _cinfo(iso)
            r = mrow.get(iso)
            pol = r["v"][j] if (r is not None and j >= 0) else None
            ppol = (r["p"][j] + " · BIS") if (r is not None and j >= 0 and pol is not None) else ""
            ld = lend.get(iso)
            v = [pol, ld[0] if ld else None]
            if any(z is not None for z in v):
                rows.append({"i": iso, "a2": a2, "n": n, "v": v,
                             "p": [ppol, (ld[1] + " · World Bank") if ld else "no data"]})
        return rows
    if x == "gold":
        for iso, (v, y) in sorted((wb.get("gold") or {}).items(), key=lambda kv: -kv[1][0])[:16]:
            a2, n = _cinfo(iso)
            rows.append({"i": iso, "a2": a2, "n": n, "v": [v], "p": [f"end of {y} · World Bank"]})
        return rows
    return []


def heat(snap):
    """Isı haritası: {'cols': [{'i','a2','n','src'}], 'q': ['2000-Q1', …], 'v': [[ülke değerleri] dönem başına]}."""
    oecd = ((snap.get("oecd") or {}).get("d") or {}).get("gdpq") or {}
    fred = (snap.get("fred") or {}).get("d") or {}
    gem = (((snap.get("wb") or {}).get("d") or {}).get("gemq")) or {}
    per = {}
    cols = []
    for iso, fid in HEAT:
        a = {k: v for k, v in (oecd.get(iso) or {}).items() if int(k[:4]) >= HEAT_START}
        b = {}
        if fid and fred.get(fid):
            f, obs = transform(fred[fid], "yoy")
            for d, v in obs:
                if int(d[:4]) >= HEAT_START:
                    b[f"{d[:4]}-Q{(int(d[5:7]) - 1) // 3 + 1}"] = round(v, 2)
        c = {}                              # Dünya Bankası GEM: reel GSYH seviyesi → aynı çeyreğe göre YoY
        lv = gem.get(iso) or {}
        for q, v in lv.items():
            y, k = int(q[:4]), q[5:]
            base = lv.get(f"{y - 1}-{k}")
            if y >= HEAT_START and base:
                c[q] = round((v / base - 1) * 100, 2)
        cands = [(a, "OECD"), (b, "FRED (" + str(fid) + ", YoY calc.)"), (c, "World Bank GEM (real GDP, YoY calc.)")]
        cands = [x for x in cands if x[0]]
        # en yeni çeyreği olan kaynak kazanır (eşitlikte sıra: OECD, FRED, GEM)
        use, src = max(cands, key=lambda x: max(x[0])) if cands else ({}, "")
        a2, n = _cinfo(iso)
        cols.append({"i": iso, "a2": a2, "n": n, "src": src})
        per[iso] = use
    qs = sorted({q for d in per.values() for q in d})
    if not qs:
        return None
    return {"cols": cols, "q": qs, "v": [[per[iso].get(q) for iso, _ in HEAT] for q in qs]}


# ----------------------------------------------------------------------
# Yük
# ----------------------------------------------------------------------
SRC_NAMES = {"fred": "FRED", "oecd": "OECD", "imf": "IMF", "ecb": "ECB", "wb": "World Bank", "bis": "BIS",
             "yahoo": "Yahoo"}


def meta():
    """Veri olmadan da gösterilebilen tanımlar (konular, grafikler)."""
    return {"v": ECON_VERSION, "topics": TOPICS, "charts": CHARTS}


def build_payload(snap, macro=None, today=None):
    today = today or _now()
    cy = today.year
    snap = snap or {}
    S, used, X, XU = {}, {}, {}, {}
    for chd in CHARTS:
        if chd["kind"] == "ts":
            for s in chd["ser"]:
                if s["r"] in S:
                    continue
                enc, alt = resolve(s["r"], snap, cy)
                if enc:
                    S[s["r"]] = enc
                    used[s["r"]] = alt
        elif chd["kind"] == "xb":
            rows, alt = xbars(chd, snap, macro, cy)
            if rows:
                X[chd["id"]] = rows
                XU[chd["id"]] = alt
    hm = heat(snap)
    status = []
    for k in SRC_NAMES:
        e = snap.get(k) or {}
        status.append({"k": SRC_NAMES[k], "ok": bool(e.get("ok")), "n": len(e.get("d") or {}), "t": e.get("t") or 0,
                       "err": "" if e.get("ok") else str(e.get("err") or ("loading" if not e else ""))})
    if macro:
        status.append({"k": "Global Macro", "ok": True, "n": len(macro.get("c") or []), "t": macro.get("t") or 0})
    xs = {"gdp_imf": [{"n": f"{cy}", "c": BLUE}, {"n": f"{cy + 1}", "c": TEAL}]}
    p = meta()
    p.update({"t": snap.get("t") or 0, "cy": cy, "S": S, "used": used, "X": X, "XU": XU, "xs": xs, "H": hm,
              "status": status})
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
        return js if isinstance(js, dict) and isinstance(js.get("fred"), dict) else None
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
    """Beş kaynağı paralel çeker; biten her kaynakta on_part(ara görüntü). Başarısız kaynakta önceki veri korunur,
    kısmi başarıda eksik seriler eski veriden tamamlanır."""
    prev = prev or {}
    today = today or _now()
    now_t = time.time()
    def fred_job():                     # kısmi yenilemede yalnızca eksik FRED serileri
        have = ((prev.get("fred") or {}).get("d") or {}) if only else {}
        data, _ = fetch_fred({k: v for k, v in FRED.items() if k not in have})
        return data, len(set(have) | set(data)) >= len(FRED) - 3

    jobs = {"fred": fred_job, "imf": lambda: fetch_imf(today.year), "ecb": fetch_ecb,
            "wb": lambda: fetch_wb(today.year), "oecd": lambda: fetch_oecd(prev.get("oecd_dims")),
            "bis": fetch_bis, "yahoo": fetch_yahoo}
    if only:
        jobs = {k: v for k, v in jobs.items() if k in only}
    snap = {k: v for k, v in prev.items() if k in SRC_NAMES}
    dims = prev.get("oecd_dims")
    with ThreadPoolExecutor(max_workers=7) as ex:
        futs = {ex.submit(fn): k for k, fn in jobs.items()}
        for fu in as_completed(futs):
            k = futs[fu]
            try:
                r = fu.result()
            except Exception:
                r = None
            data, ok = (r[0], r[1]) if r else ({}, False)
            if k == "oecd" and r:
                dims = r[2]
            old = (prev.get(k) or {}).get("d") or {}
            err = "" if ok else (_ERR.get(k) or "incomplete answer")
            if data:
                if old:                     # başarısız / eksik parçalar son başarılı veriden kalır
                    m_ = dict(old)
                    m_.update(data)
                    data = m_
                snap[k] = {"d": data, "ok": bool(ok), "t": now_t, "err": err}
            elif old:
                snap[k] = dict(prev[k], ok=False, err=err)
            else:
                snap[k] = {"d": {}, "ok": False, "t": 0, "err": err}
            if on_part is not None:
                try:
                    part = dict(snap)
                    part.update({"v": ECON_VERSION, "t": prev.get("t") if only else now_t, "oecd_dims": dims})
                    on_part(part)
                except Exception:
                    pass
    snap.update({"v": ECON_VERSION, "t": (prev.get("t") or now_t) if only else now_t, "oecd_dims": dims})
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


def get_econ(wait=4.0, macro=None):
    """Bileşen yükü — her zaman tanımları içerir; veri yoksa (ilk açılış) en çok `wait` sn bekler, gelen ilk
    kaynaklarla döner. 6 saatten eski veri arka planda yenilenir."""
    with _LOCK:
        snap = _ST["snap"]
    if not _usable(snap):
        disk = load_snapshot()
        if _usable(disk):
            _set_snap(disk)
            snap = disk
    if not _usable(snap):
        start_refresh(min_gap=300)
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
    elif snap.get("v") != ECON_VERSION:         # yeni sürüm (ör. yeni yedek kaynaklar) → bir kez tam yenile
        start_refresh(min_gap=60)
    elif time.time() - float(snap.get("t") or 0) > TTL:
        start_refresh()
    else:                               # v5.21b: başarısız kaynaklar 10 dakikada bir yeniden denenir
        failed = [k for k in SRC_NAMES if not (snap.get(k) or {}).get("ok")]
        if failed:
            start_refresh(min_gap=RETRY_PART, only=failed)
    mt = (macro or {}).get("t") if macro else None
    key = (id(snap), (snap or {}).get("t"), mt, _now().year)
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
