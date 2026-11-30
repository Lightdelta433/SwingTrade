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
