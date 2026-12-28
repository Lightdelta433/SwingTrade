"""Backtest-Forschung — Krypto-Kerzen aus dem öffentlichen Binance-Archiv (data.binance.vision), auch für heute nicht mehr
gelistete Coins (kein Survivorship-Bias), Funding-Raten der Perpetuals und ETF-Tageskurse (Yahoo).
Ausgabe: crypto_1d.pkl.gz {SYM: Open/High/Low/Close/Volume/QuoteVolume}, crypto_4h_XX.pkl.gz (nur Coins, die je Top 30 nach
30-Tage-Umsatz waren), funding.pkl.gz {SYM: Serie}, etf.pkl.gz {SYM: OHLCV + Adj Close}, info.json"""
import gzip, io, json, os, pickle, re, sys, time, zipfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, requests

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"; WEB = "https://data.binance.vision/"
SS = requests.Session(); SS.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=64, max_retries=3))


def get(u, **k):
    for a in range(4):
        try:
            r = SS.get(u, timeout=40, **k)
            if r.status_code == 404:
                return None
            r.raise_for_status(); return r
        except Exception:
            time.sleep(1 + 2 * a)
    return None


def ls(prefix, delim=True):
    out, mk = [], ""
    while True:
        r = get(S3, params=dict(prefix=prefix, marker=mk, **({"delimiter": "/"} if delim else {})))
        if r is None:
            return out
        t = r.text; k = re.findall(r"<Prefix>([^<]+)</Prefix>", t)[1:] if delim else re.findall(r"<Key>([^<]+)</Key>", t)
        if not delim:
            pass
        out += [x for x in k if x != prefix]
        if "<IsTruncated>true" not in t:
            return out
        m = re.findall(r"<NextMarker>([^<]+)</NextMarker>", t); mk = m[0] if m else k[-1]


STABLE = set("USDC BUSD TUSD DAI FDUSD USDP PAX USDS SUSD UST USTC USDE XUSD USD1 BFUSD RLUSD USDSB AEUR EUR EURI GBP AUD TRY BRL RUB UAH BIDR IDRT NGN ZAR BKRW BVND "
             "VAI WBTC WBETH BNSOL PAXG XAUT USDD GUSD FRAX PYUSD USDQ KRW JPY MXN PLN RON ARS CZK COP USD".split())


def ok(s):
    b = s[:-4]
    return s.endswith("USDT") and b not in STABLE and not re.search(r"(UP|DOWN|BULL|BEAR)$", b) or s in ("JUPUSDT", "SYRUPUSDT")


def rd(key):
    r = get(WEB + key)
    if r is None:
        return None
    z = zipfile.ZipFile(io.BytesIO(r.content)); return z.read(z.namelist()[0])


def klines(sym):
    ks = [k for k in ls(f"data/spot/monthly/klines/{sym}/4h/", False) if k.endswith(".zip")]
    last = max((k[-11:-4] for k in ks), default="")
    ks += [k for k in ls(f"data/spot/daily/klines/{sym}/4h/", False) if k.endswith(".zip") and k[-14:-7] > last]
    fr = []
    for k in ks:
        b = rd(k)
        if b is None:
            print("missing", k, flush=True); continue
        d = pd.read_csv(io.BytesIO(b), header=None)
        if not str(d.iloc[0, 0]).isdigit():
            d = d.iloc[1:]
        fr.append(d.iloc[:, [0, 1, 2, 3, 4, 5, 7]].astype(float))
    if not fr:
        return sym, None
    d = pd.concat(fr); t = d.iloc[:, 0].to_numpy(); t = np.where(t > 1e14, t / 1000, t)
    d = pd.DataFrame(d.iloc[:, 1:].to_numpy(), index=pd.to_datetime(t.astype("int64"), unit="ms"),
                     columns=["Open", "High", "Low", "Close", "Volume", "QuoteVolume"])
    return sym, d[~d.index.duplicated()].sort_index()


def funding(sym):
    fr = []
    for k in ls(f"data/futures/um/monthly/fundingRate/{sym}/", False):
        if k.endswith(".zip"):
            b = rd(k)
            if b:
                d = pd.read_csv(io.BytesIO(b)); fr.append(pd.Series(d.iloc[:, 2].to_numpy(float), index=pd.to_datetime(d.iloc[:, 0].astype("int64"), unit="ms")))
    return sym, (pd.concat(fr).sort_index() if fr else None)


def dump(x, name):
    with gzip.open(os.path.join(OUT, name), "wb", compresslevel=6) as f:
        pickle.dump(x, f, protocol=4)
    print(name, round(os.path.getsize(os.path.join(OUT, name)) / 1e6, 1), "MB", flush=True)


t0 = time.time()
sy = sorted(p.rstrip("/").split("/")[-1] for p in ls("data/spot/monthly/klines/")); sy = [s for s in sy if ok(s)]
print(len(sy), "USDT pairs", flush=True)
H = {}
with ThreadPoolExecutor(24) as ex:
    for k, (s, d) in enumerate(ex.map(klines, sy)):
        if d is not None and len(d) > 60:
            H[s] = d
        if k % 50 == 0:
            print(k, s, round(time.time() - t0), "s", flush=True)
D = {s: d.resample("1D").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum", "QuoteVolume": "sum"}).dropna(subset=["Close"]).astype("float32") for s, d in H.items()}
q = pd.DataFrame({s: d.QuoteVolume for s, d in D.items()}).rolling(30, min_periods=10).mean(); rk = q.rank(axis=1, ascending=False)
top = [s for s in D if (rk[s] <= 30).any()]
print(len(D), "coins daily,", len(top), "ever top 30", flush=True); dump(D, "crypto_1d.pkl.gz")
for a in range(0, len(top), 60):
    dump({s: H[s].astype("float32") for s in top[a:a + 60]}, f"crypto_4h_{a // 60:02d}.pkl.gz")
with ThreadPoolExecutor(24) as ex:
    F = {s: f.astype("float32") for s, f in ex.map(funding, top) if f is not None}
dump(F, "funding.pkl.gz")
import yfinance as yf
E = ("SPY QQQ DIA IWM MDY EFA EEM VGK EWJ TLT IEF SHY BIL LQD HYG GLD SLV USO DBC UUP VNQ TQQQ UPRO SSO QLD SOXL SOXX SMH TECL TNA UDOW SPXL FAS ERX CURE "
     "TMF UGL PSQ SH SQQQ SPXU SDS QID XLK XLF XLE XLV XLI XLY XLP XLU XLB XLRE XLC XBI IBB KRE KBE XRT XHB XME XOP OIH ITB IYT IGV HACK ARKK MTUM QUAL USMV SVXY VXX VIXY "
     "UVXY SVIX VXZ ^VIX ^VIX3M ^VIX9D ^IRX GC=F CL=F SI=F HG=F NG=F ZC=F ZS=F ZW=F KC=F SB=F CC=F CT=F ES=F NQ=F ZN=F ZB=F 6E=F 6J=F 6B=F 6A=F BTC=F BTC-USD ETH-USD").split()
X = {}
for s in E:
    for a in range(3):
        try:
            d = yf.Ticker(s).history(period="max", interval="1d", auto_adjust=False)
            if len(d) > 100:
                d.index = pd.DatetimeIndex(d.index).tz_localize(None).normalize()
                X[s] = d[["Open", "High", "Low", "Close", "Adj Close", "Volume"]].astype("float32"); break
        except Exception as e:
            print(s, type(e).__name__, flush=True)
        time.sleep(2)
dump(X, "etf.pkl.gz")
json.dump({"built": time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime()), "coins": len(D), "top30": top, "funding": len(F), "etf": {s: [str(d.index[0].date()), str(d.index[-1].date()), len(d)] for s, d in X.items()}}, open(os.path.join(OUT, "info.json"), "w"))
print("done", round(time.time() - t0), "s", flush=True)
