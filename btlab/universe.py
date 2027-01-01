"""İşlem evreni. Her çalıştırma evreni açıkça kaydeder: ad, kaynak, tarih, ticker sayısı, tarihsel üyelik (PIT) var mı,
survivorship-bias uyarısı.

  sp500 / ndx100  Wikipedia: güncel liste + değişiklik tablosu → tarihsel üyelik (yaklaşık; son 10 yılda neredeyse tam)
  r2000           iShares IWM pozisyon listesi (yalnız güncel liste → survivorship bias)
  us_all          v2.2: NYSE + Nasdaq + NYSE American'da işlem gören tüm hisseler (btlab/usmarket.py, "btlab-us" dalı);
                  bir günün evreni o günkü dolar hacminden — bugünkü endeks listesinden değil
  pulse175        Pulse'un 175 ABD hissesi (güncel liste → survivorship bias)
  btc / crypto    Yahoo kripto sembolleri
  custom          kullanıcının listesi
"""
import io
import time

import pandas as pd

PULSE175 = tuple(
    "AAPL,MSFT,NVDA,AMZN,GOOGL,META,TSLA,AVGO,BRK-B,JPM,V,MA,UNH,XOM,LLY,JNJ,PG,HD,COST,ABBV,MRK,CVX,PEP,KO,WMT,BAC,"
    "ADBE,CRM,NFLX,AMD,INTC,CSCO,ORCL,QCOM,TXN,AMAT,MU,IBM,NKE,DIS,MCD,SBUX,BA,CAT,DE,GE,HON,LMT,RTX,UPS,FDX,GS,MS,C,"
    "WFC,AXP,BLK,SCHW,PYPL,T,VZ,TMUS,CMCSA,PFE,ABT,TMO,DHR,MDT,BMY,GILD,AMGN,CVS,CI,ELV,MO,PM,F,GM,UBER,ABNB,SHOP,XYZ,"
    "PLTR,COIN,MSTR,SMCI,ARM,SNOW,CRWD,PANW,NOW,INTU,ISRG,LRCX,KLAC,MRVL,ON,ADI,NXPI,DELL,HPQ,SNAP,ROKU,ZM,DOCU,RIVN,"
    "LCID,NIO,BABA,PDD,JD,SOFI,HOOD,AFRM,DKNG,RBLX,U,NET,DDOG,MDB,TTD,ENPH,FSLR,OXY,SLB,HAL,COP,EOG,DVN,MRNA,BIIB,REGN,"
    "VRTX,NEM,FCX,AAL,DAL,UAL,CCL,RCL,NCLH,MAR,LVS,WYNN,CLF,AA,MARA,RIOT,CVNA,CHWY,ETSY,W,PINS,LYFT,SPOT,TGT,LOW,TJX,"
    "BKNG,CMG,LULU,APA,MGM,EXPE,EBAY,GME,AMC,BBY,KSS,M,GAP,HPE,WDC,STX,ADSK".split(","))
# v1.9: SPDR-Sektor- und Branchen-ETFs (Zarattini & Antonacci 2024 nutzen 31 SSGA-Sektor-ETFs)
SECTORS = tuple("XLB,XLE,XLF,XLI,XLK,XLP,XLU,XLV,XLY,XLRE,XLC,XBI,KBE,KRE,KCE,KIE,XHB,XME,XOP,XES,XRT,XSD,XAR,XPH,XHE,"
                "XHS,XSW,XTN,XTL".split(","))
CRYPTO = ("BTC-USD", "ETH-USD", "SOL-USD", "XRP-USD", "BNB-USD")
INDEX_FOR = {"sp500": "SPY", "us_all": "SPY", "ndx100": "QQQ", "r2000": "IWM", "pulse175": "SPY", "btc": "BTC-USD",
             "crypto": "BTC-USD", "custom": "SPY", "etf3": "SPY", "qqq": "QQQ", "sectors": "SPY", "crypto20": "BTC-USD"}
WIKI = {
    "sp500": ("https://en.wikipedia.org/wiki/List_of_S%26P_500_companies",
              "https://en.wikipedia.org/wiki/Historical_components_of_the_S%26P_500"),
    "ndx100": ("https://en.wikipedia.org/wiki/List_of_NASDAQ-100_companies",
               "https://en.wikipedia.org/wiki/Historical_components_of_the_Nasdaq-100"),
}
IWM_CSV = ("https://www.ishares.com/us/products/239710/ishares-russell-2000-etf/latest-holdings.csv",      # v2.2: neue Adresse
           "https://www.ishares.com/us/products/239710/ishares-russell-2000-etf/1467271812596.ajax"
           "?fileType=csv&fileName=IWM_holdings&dataType=fund")
UA = {"User-Agent": "Mozilla/5.0 (compatible; PulseBacktestLab/1.0)"}
_CACHE = {}
TTL = 12 * 3600


def yahoo_sym(t):
    return str(t).strip().upper().replace(".", "-")


def _get(url):
    import requests
    r = requests.get(url, headers=UA, timeout=25)
    r.raise_for_status()
    return r.text


def _flat_cols(df):
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [" ".join(str(x) for x in col if str(x) != "nan").strip() for col in df.columns]
    return df


def parse_constituents(html):
    """Güncel liste: id='constituents' tablosu, 'Symbol' veya 'Ticker' sütunu."""
    t = _flat_cols(pd.read_html(io.StringIO(html), attrs={"id": "constituents"})[0])
    col = next(c for c in t.columns if c.lower().startswith(("symbol", "ticker")))
    return sorted({yahoo_sym(x) for x in t[col].dropna().astype(str) if x.strip()})


def parse_changes(html):
    """Değişiklik tablosu (id='changes'): tarih, eklenen ticker, çıkarılan ticker → [(Timestamp, added, removed)]."""
    t = _flat_cols(pd.read_html(io.StringIO(html), attrs={"id": "changes"})[0])
    cols = list(t.columns)
    dcol = next(c for c in cols if "date" in c.lower())
    acol = next(c for c in cols if c.lower().startswith("added") and "ticker" in c.lower())
    rcol = next(c for c in cols if c.lower().startswith("removed") and "ticker" in c.lower())
    out = []
    for _, r in t.iterrows():
        d = pd.to_datetime(str(r[dcol]).split("[")[0].strip(), errors="coerce")
        if pd.isna(d):
            continue
        a = str(r[acol]).strip() if pd.notna(r[acol]) else ""
        x = str(r[rcol]).strip() if pd.notna(r[rcol]) else ""
        out.append((pd.Timestamp(d).normalize(), yahoo_sym(a) if a and a.lower() != "nan" else "",
                    yahoo_sym(x) if x and x.lower() != "nan" else ""))
    return sorted(out, key=lambda z: z[0], reverse=True)


def reconstruct(current, changes):
    """Güncel liste + değişiklikler → {ticker: [(başlangıç|None, bitiş|None)]}. Geriye doğru yürür: eklenen ticker o tarihte
    başlamış, çıkarılan ticker o tarihe kadar üyeymiş. None = kayıt öncesi / hâlâ üye."""
    active = {t: None for t in current}          # ticker → üyeliğin bitişi (None = bugün de üye)
    out = {}
    for d, added, removed in changes:              # yeniden eskiye
        if added and added in active:
            out.setdefault(added, []).append((d, active.pop(added)))
        if removed and removed not in active:
            active[removed] = d
    for t, end in active.items():
        out.setdefault(t, []).append((None, end))
    return out


def is_member(members, ticker, date):
    if members is None:
        return True
    d = pd.Timestamp(date)
    for a, b in members.get(ticker, ()):
        if (a is None or d >= a) and (b is None or d < b):
            return True
    return False


def parse_iwm(text):
    lines = text.splitlines()
    hdr = next(i for i, ln in enumerate(lines) if ln.startswith("Ticker,"))
    df = pd.read_csv(io.StringIO("\n".join(lines[hdr:])), on_bad_lines="skip")
    if "Asset Class" in df.columns:
        df = df[df["Asset Class"].astype(str).str.lower() == "equity"]
    out = []
    for t in df["Ticker"].dropna().astype(str):
        t = yahoo_sym(t)
        if t and t != "-" and t.replace("-", "").isalnum() and t not in out:
            out.append(t)
    return out


def _iwm():
    """iShares hat den Link geändert; die alte Adresse liefert nur noch die Produktseite. Beide versuchen."""
    err = None
    for u in IWM_CSV:
        try:
            t = parse_iwm(_get(u))
            if len(t) > 1000:
                return t
            err = RuntimeError(f"only {len(t)} rows")
        except Exception as ex:
            err = ex
    raise err or RuntimeError("no answer")


def offline_lists(key):
    """v1.7: S&P-500- / Nasdaq-100-Listen ohne Netz — aus der Datei in BTLAB_UNIVERSE (universe.json der Action
    .github/workflows/btlab-data.yml: {"sp500": {"cur": [...], "chg": [[datum, added, removed], ...]}, "asof": ...}).
    Döner (cur, chg) oder None."""
    import json
    import os
    path = os.environ.get("BTLAB_UNIVERSE") or ""
    if not path or not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as fh:
            u = json.load(fh).get(key)
        if not u:
            return None
        chg = [(pd.Timestamp(d).normalize(), a or "", r or "") for d, a, r in u["chg"]]
        return list(u["cur"]), sorted(chg, key=lambda z: z[0], reverse=True)
    except Exception:
        return None


def _cached(key, fn):
    hit = _CACHE.get(key)
    if hit and time.time() - hit[0] < TTL:
        return hit[1]
    val = fn()
    _CACHE[key] = (time.time(), val)
    return val


def resolve(key, start, end, tickers=None, fetch=True):
    """Evren bilgisi: {'key','name','tickers','members','pit','survivorship','asof','source','index','n'}.
    start/end: backtest aralığı (üyelik bu aralıkta en az bir gün olan tickerlar alınır)."""
    from .config import UNIVERSES
    st, en_ = pd.Timestamp(start), pd.Timestamp(end)
    info = {"key": key, "name": UNIVERSES.get(key, key), "members": None, "pit": False,
            "asof": pd.Timestamp.today().strftime("%Y-%m-%d"), "index": INDEX_FOR.get(key, "SPY"), "error": ""}
    if key == "us_all":                    # v2.2: ganzer US-Markt aus dem Kurspaket — kein Ersatz-Universum bei Fehlern
        from . import usmarket as um
        m = um.pack().meta
        tick = [s for s, _, _ in m["syms"] if s not in um.INDEX]
        lost = len(m.get("missing_former") or [])
        info.update(tickers=tick, liq=True, asof=m.get("asof", ""), built=m.get("built", ""),
                    source=(f"Nasdaq Trader list: {m.get('listed', 0):,} common stocks and ADRs on NYSE, Nasdaq and NYSE American; "
                            f"{len(tick):,} of them ever traded ≥ {m.get('min_dv', 5e6) / 1e6:g}M $ a day (prices: Yahoo, "
                            f"{m.get('asof', '')})"),
                    survivorship=("Who belongs to the market on a day is decided by that day's price and dollar volume, not by "
                                  "today's index lists. But stocks that are no longer listed today (bankrupt, taken over) are "
                                  f"missing at Yahoo{f' — among them {lost} former index members' if lost else ''}: results "
                                  "look better than reality, most of all for small stocks."))
        return _done(info)
    if key == "crypto20":                  # v3.5: Top 20 Coins je Tag (btlab/coins.py)
        from . import coins
        mem, m = coins.members(), coins.pack()["meta"]
        tick = sorted(t for t, iv in mem.items() if any(a <= en_ and b > st for a, b in iv))
        info.update(tickers=tick, members=mem, pit=True, asof=m["asof"],
                    source=f"Binance spot, the 20 coins with the highest 30-day volume on each day (prices to {m['asof']})",
                    survivorship=("Coins that were delisted later are included. Not every coin can be shorted or even bought at every broker, "
                                  "so check the list of your own platform."))
        return _done(info)
    if key in WIKI:
        try:
            off = None if fetch else offline_lists(key)          # v1.7: Liste aus universe.json (Daten-Action)
            if not fetch and off is None:
                raise RuntimeError("offline")
            cur_url, chg_url = WIKI[key]
            if off is not None:
                cur, chg = off
            else:
                cur = _cached(key + ":cur", lambda: parse_constituents(_get(cur_url)))
                chg = _cached(key + ":chg", lambda: parse_changes(_get(chg_url)))
            mem = reconstruct(cur, chg)
            tick = sorted(t for t, iv in mem.items()
                          if any((a is None or a <= en_) and (b is None or b > st) for a, b in iv))
            first = min((d for d, _, _ in chg), default=None)
            src_ = "Wikipedia" if off is None else "Wikipedia via btlab-data (offline copy)"
            info.update(tickers=tick, members=mem, pit=True, source=f"{src_} ({len(cur)} current, {len(chg)} changes)",
                        survivorship=("Point-in-time membership rebuilt from Wikipedia's change list (nearly complete "
                                      "since about 2011, partial before). Delisted stocks are often missing at Yahoo, "
                                      "so a small survivorship bias remains."),
                        first_change=str(first.date()) if first is not None else "")
            return _done(info)
        except Exception as ex:            # ağ yok / tablo değişti → Pulse 175 yedek
            info["error"] = f"{UNIVERSES.get(key, key)} list not available ({type(ex).__name__}: {str(ex)[:80]})"
            key = "pulse175"
            info["index"] = INDEX_FOR["pulse175"]
    if key == "r2000":
        try:
            if not fetch:
                raise RuntimeError("offline")
            tick = _cached("r2000", _iwm)
            info.update(tickers=tick, source="iShares IWM holdings (current)",
                        survivorship="Current Russell 2000 list only — stocks that left the index or were delisted "
                                     "are missing (survivorship bias: results look better than reality).")
            return _done(info)
        except Exception as ex:
            info["error"] = f"Russell 2000 list not available ({type(ex).__name__})"
            key = "pulse175"
    if key == "pulse175":
        info.update(tickers=list(PULSE175), source="Pulse (175 US stocks, current list)",
                    survivorship="Today's list of 175 large and popular US stocks — survivorship bias: results "
                                 "look better than reality.")
        if info["error"]:
            info["name"] = info["name"] + " → fallback: Pulse 175"
    elif key == "btc":
        info.update(tickers=["BTC-USD"], source="Yahoo BTC-USD", survivorship="Single asset — no survivorship issue.")
    elif key == "crypto":
        info.update(tickers=list(CRYPTO), source="Yahoo crypto majors",
                    survivorship="Today's large coins — coins that collapsed are missing (survivorship bias).")
    elif key in ("etf3", "qqq"):          # v1.8: Index-ETFs (VP-MACD, ORB-Retest)
        info.update(tickers=["SPY", "QQQ", "DIA"] if key == "etf3" else ["QQQ"], source="Yahoo index ETFs",
                    survivorship="Index ETFs — no survivorship issue.")
    elif key == "sectors":                # v1.9: Sektor-Trend
        info.update(tickers=list(SECTORS), source="Yahoo SPDR sector and industry ETFs",
                    survivorship="Sector ETFs that still trade today — closed funds are missing (small survivorship bias).")
    elif key == "custom":
        from .config import clean_tickers
        info.update(tickers=clean_tickers(tickers or []), source="Custom list",
                    survivorship="Your own list — check yourself whether it was chosen with hindsight.")
    return _done(info)


def _done(info):
    info["n"] = len(info.get("tickers") or [])
    info.setdefault("source", "")
    info.setdefault("survivorship", "")
    return info
