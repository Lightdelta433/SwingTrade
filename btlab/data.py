"""Fiyat verisi. İki kaynak:
  YahooSource   Streamlit Cloud'da (yfinance, günlük mumlar, auto_adjust=False — Pulse ile aynı: Close bölünmeye göre
                düzeltilmiş, temettüye göre değil)
  PickleSource  yerel / Claude: {sembol: DataFrame} sözlüğü (backtest-lab verisi)
Her DataFrame: tarih indeksi (saat dilimi yok, artan, tekrar yok), sütunlar Open High Low Close Volume."""
import hashlib
import pickle
import time

import numpy as np
import pandas as pd

COLS = ("Open", "High", "Low", "Close", "Volume")


def clean(df):
    if df is None or len(df) == 0:
        return None
    df = df.copy()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [c[0] if c[0] in COLS or c[0] == "Adj Close" else c[-1] for c in df.columns]
    keep = [c for c in COLS if c in df.columns]
    if len(keep) < 5:
        return None
    df = df[keep].apply(pd.to_numeric, errors="coerce")
    idx = pd.to_datetime(df.index)
    if getattr(idx, "tz", None) is not None:
        idx = idx.tz_localize(None)
    df.index = idx.normalize()
    df = df[~df.index.duplicated(keep="last")].sort_index()
    df = df.dropna(subset=["Open", "High", "Low", "Close"])
    df = df[(df["Close"] > 0) & (df["High"] >= df["Low"])]
    df["Volume"] = df["Volume"].fillna(0.0)
    return df if len(df) else None


class PickleSource:
    name = "pickle"

    def __init__(self, path):
        self.path = path
        self._d = None

    def _all(self):
        if self._d is None:
            with open(self.path, "rb") as fh:
                self._d = pickle.load(fh)
        return self._d

    def load(self, tickers, start, end, progress=None):
        d, out = self._all(), {}
        st, en_ = pd.Timestamp(start), pd.Timestamp(end)
        for t in tickers:
            df = clean(d.get(t))
            if df is not None:
                df = df[(df.index >= st) & (df.index <= en_)]
                if len(df):
                    out[t] = df
        return out

    def last_date(self):
        d = self._all()
        s = d.get("SPY")
        if s is None:
            s = next(iter(d.values()))
        return pd.Timestamp(s.index[-1]).normalize()


class YahooSource:
    name = "yahoo"

    def __init__(self, chunk=80):
        self.chunk = chunk

    def load(self, tickers, start, end, progress=None):
        import yfinance as yf
        out = {}
        tick = list(dict.fromkeys(tickers))
        st = pd.Timestamp(start).strftime("%Y-%m-%d")
        en_ = (pd.Timestamp(end) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
        for k in range(0, len(tick), self.chunk):
            part = tick[k:k + self.chunk]
            raw = None
            for attempt in range(3):
                try:
                    raw = yf.download(part, start=st, end=en_, interval="1d", auto_adjust=False, actions=False,
                                      group_by="ticker", threads=True, progress=False)
                    break
                except Exception:
                    time.sleep(1.5 * (attempt + 1))
            if raw is not None and len(raw):
                for t in part:
                    try:
                        sub = raw[t] if isinstance(raw.columns, pd.MultiIndex) else raw
                    except KeyError:
                        continue
                    df = clean(sub)
                    if df is not None:
                        out[t] = df
            if progress:
                progress(min(1.0, (k + len(part)) / max(1, len(tick))), f"Prices {min(len(tick), k + len(part))} / {len(tick)}")
        return out

    def last_date(self):
        return pd.Timestamp.today().normalize() - pd.Timedelta(days=1)


# ---------------------------------------------------------------- v1.6: gün içi mumlar (kripto)
TF_SEC = {"5m": 300, "15m": 900, "30m": 1800, "1h": 3600, "4h": 14400}          # v1.8: 5m (ORB retest)
TF_LABEL = {"1d": "daily", "4h": "4-hour", "1h": "1-hour", "30m": "30-minute", "15m": "15-minute", "5m": "5-minute"}
BITSTAMP = {"BTC-USD": "btcusd", "ETH-USD": "ethusd", "SOL-USD": "solusd", "XRP-USD": "xrpusd", "LTC-USD": "ltcusd"}
BINANCE = {"BTC-USD": "BTCUSDT", "ETH-USD": "ETHUSDT", "SOL-USD": "SOLUSDT", "XRP-USD": "XRPUSDT", "BNB-USD": "BNBUSDT",
           "LTC-USD": "LTCUSDT"}
YH_DAYS = {"5m": 59, "15m": 59, "30m": 59, "1h": 729, "4h": 729}      # Yahoo: gün içi geçmiş sınırı


def clean_intraday(df):
    """Gün içi: zaman damgası = mumun AÇILIŞ zamanı (UTC, saat dilimi yok), tarih normalleştirilmez."""
    if df is None or len(df) == 0:
        return None
    df = df.copy()
    keep = [c for c in COLS if c in df.columns]
    if len(keep) < 5:
        return None
    df = df[keep].apply(pd.to_numeric, errors="coerce")
    idx = pd.to_datetime(df.index)
    if getattr(idx, "tz", None) is not None:
        idx = idx.tz_convert("UTC").tz_localize(None)
    df.index = idx
    df = df[~df.index.duplicated(keep="last")].sort_index()
    df = df.dropna(subset=["Open", "High", "Low", "Close"])
    df = df[(df["Close"] > 0) & (df["High"] >= df["Low"])]
    df["Volume"] = df["Volume"].fillna(0.0)
    return df if len(df) else None


class IntradaySource:
    """Gün içi kripto mumları: Bitstamp (ABD'den erişilebilir, 2011'den beri) → Binance kamu piyasa verisi
    (data-api.binance.vision, 2017'den beri) → Yahoo (15 / 30 dk yalnız ~60 gün, 1 saat ~2 yıl; 4 saat 1 saatlikten;
    hisseler yalnız buradan). Hangi kaynağın cevap verdiği `used` içinde durur ve çalıştırma kaydına yazılır."""
    name = "intraday"

    def __init__(self, timeout=25):
        self.timeout = timeout
        self.used = {}

    def load(self, tickers, start, end, tf, progress=None):
        out = {}
        tick = list(dict.fromkeys(tickers))
        st = pd.Timestamp(start)
        en_ = pd.Timestamp(end) + pd.Timedelta(days=1)
        for k, t in enumerate(tick):
            for fn, lab in ((self._bitstamp, "Bitstamp"), (self._binance, "Binance"), (self._yahoo, "Yahoo")):
                try:
                    df = fn(t, st, en_, tf, (lambda f, _k=k: progress((_k + f) / len(tick), f"{t} {tf} ({lab})"))
                            if progress else None)
                except Exception:
                    df = None
                df = clean_intraday(df)
                if df is not None and len(df) > 200:
                    out[t] = df[(df.index >= st) & (df.index < en_)]
                    self.used[t] = lab
                    break
            if progress:
                progress((k + 1) / max(1, len(tick)), f"{t} {tf}: {self.used.get(t, 'no data')}")
        return out

    def label(self):
        srcs = sorted(set(self.used.values()))
        return " + ".join(srcs) if srcs else "none"

    def _get(self, url, params):
        import requests
        err = None
        for k in range(3):                              # kısa kesintilerde iki deneme daha
            try:
                r = requests.get(url, params=params, timeout=self.timeout, headers={"User-Agent": "pulse-backtest-lab"})
                if r.status_code in (403, 404, 451):    # erişim yok / çift yok → hemen bir sonraki kaynak
                    r.raise_for_status()
                r.raise_for_status()
                return r.json()
            except Exception as ex:
                err = ex
                code = getattr(getattr(ex, "response", None), "status_code", None)
                if code in (400, 403, 404, 451):
                    break
                time.sleep(0.8 * (k + 1))
        raise err

    def _chunks(self, fetch, st, en_, step, prog=None, workers=6):
        """Zaman aralığını 1000 mumluk parçalara böl, paralel indir (15 dk × 10 yıl ≈ 350 istek), her parçayı kendi
        aralığına kırp, birleştir. fetch(t0, t1) → [(ts_saniye, o, h, l, c, v), …]."""
        from concurrent.futures import ThreadPoolExecutor, as_completed
        t0, t1 = int(st.timestamp()), int(en_.timestamp())
        starts = list(range(t0 - t0 % step, t1, step * 1000))
        rows, done = [], 0
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(fetch, a, min(t1, a + step * 1000) - step): a for a in starts}
            for f in as_completed(futs):
                a = futs[f]
                part = f.result()                       # bir parça hata verirse kaynak başarısız sayılır
                rows += [r for r in part if a <= r[0] < a + step * 1000]
                done += 1
                if prog:
                    prog(min(0.99, done / max(1, len(starts))))
        if not rows:
            return None
        df = pd.DataFrame(rows, columns=["t", "Open", "High", "Low", "Close", "Volume"])
        df.index = pd.to_datetime(df["t"].astype("int64"), unit="s")
        return df.drop(columns="t")

    def _bitstamp(self, t, st, en_, tf, prog=None):
        pair, step = BITSTAMP.get(t), TF_SEC.get(tf)
        if not pair or not step:
            return None

        def fetch(a, b):
            j = self._get(f"https://www.bitstamp.net/api/v2/ohlc/{pair}/",
                          {"step": step, "limit": 1000, "start": a, "end": b})
            return [(int(r["timestamp"]), r["open"], r["high"], r["low"], r["close"], r["volume"])
                    for r in ((j.get("data") or {}).get("ohlc") or [])]
        return self._chunks(fetch, st, en_, step, prog)

    def _binance(self, t, st, en_, tf, prog=None):
        sym, step = BINANCE.get(t), TF_SEC.get(tf)
        if not sym or not step:
            return None

        def fetch(a, b):
            part = self._get("https://data-api.binance.vision/api/v3/klines",
                             {"symbol": sym, "interval": tf, "startTime": a * 1000, "endTime": b * 1000, "limit": 1000})
            return [(int(r[0]) // 1000, r[1], r[2], r[3], r[4], r[5]) for r in part or []]
        return self._chunks(fetch, st, en_, step, prog)

    def _yahoo(self, t, st, en_, tf, prog=None):
        import yfinance as yf
        lim = pd.Timestamp.now(tz="UTC").tz_localize(None).normalize() - pd.Timedelta(days=YH_DAYS.get(tf, 59))
        s0 = max(st, lim)
        iv = {"5m": "5m", "15m": "15m", "30m": "30m", "1h": "60m", "4h": "60m"}.get(tf)
        if iv is None or s0 >= en_:
            return None
        raw = yf.download(t, start=s0.strftime("%Y-%m-%d"), end=en_.strftime("%Y-%m-%d"), interval=iv,
                          auto_adjust=False, actions=False, progress=False)
        if raw is None or not len(raw):
            return None
        if isinstance(raw.columns, pd.MultiIndex):
            raw.columns = [c[0] for c in raw.columns]
        df = clean_intraday(raw)
        if df is not None and tf == "4h":
            df = df.resample("4h", origin="epoch").agg({"Open": "first", "High": "max", "Low": "min",
                                                        "Close": "last", "Volume": "sum"}).dropna(subset=["Close"])
        return df


class PickleIntraday:
    """Test / Claude: pickle sözlüğünde '<sembol>@<tf>' anahtarları (ör. 'BTC-USD@1h')."""
    name = "pickle-intraday"

    def __init__(self, path):
        self.path, self.used = path, {}

    def load(self, tickers, start, end, tf, progress=None):
        with open(self.path, "rb") as fh:
            d = pickle.load(fh)
        out, st, en_ = {}, pd.Timestamp(start), pd.Timestamp(end) + pd.Timedelta(days=1)
        for t in tickers:
            df = clean_intraday(d.get(f"{t}@{tf}"))
            if df is not None:
                out[t] = df[(df.index >= st) & (df.index < en_)]
                self.used[t] = "pickle"
        return out

    def label(self):
        return "pickle" if self.used else "none"


def fingerprint(data):
    """Veri parmak izi: aynı veriyle aynı sonuç (tekrarlanabilirlik)."""
    h = hashlib.sha1()
    for t in sorted(data):
        df = data[t]
        h.update(f"{t}|{df.index[0].date()}|{df.index[-1].date()}|{len(df)}|{float(df['Close'].iloc[-1]):.4f}".encode())
    return h.hexdigest()[:12]


def calendar(data, start, end, crypto=False):
    """Ortak takvim: tüm sembollerin işlem günleri (aralık içinde)."""
    st, en_ = pd.Timestamp(start), pd.Timestamp(end)
    idx = pd.DatetimeIndex([])
    for df in data.values():
        idx = idx.union(df.index[(df.index >= st) & (df.index <= en_)])
    return idx


def realized_vol(close, n=30, ann=365):
    r = np.log(close).diff()
    return r.rolling(n, min_periods=n).std() * np.sqrt(ann) * 100.0
