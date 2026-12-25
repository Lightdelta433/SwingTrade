"""v2.1 — Bilanztermine für die Regeln "Earnings report" (Ausstieg) und "Earnings filter" (kein Kauf kurz davor).

Quelle: SEC, Formular 8-K mit Punkt 2.02 (Results of Operations) — Eingangszeit in New York = Zeitpunkt der Zahlen.
Ab 15:55 Uhr (Code "a") reagiert der Kurs am nächsten Handelstag, sonst (Code "b") am selben. Geprüft an 887 Berichten
2016–2024 (220 S&P-500-Aktien): weniger als 1 % lagen einen Tag daneben. Ersatz: Yahoo (yfinance get_earnings_dates).
Kein Blick in die Zukunft: Unternehmen geben den Termin vorher bekannt; benutzt wird nur das Datum, nie das Ergebnis.
Die Datei BTLAB_EARN (JSON {SYM: "ddd" + Code …}, ddd = Tage seit 2016-01-01 in Basis 36) ersetzt das Netz in Tests."""
import json
import os
import time

import numpy as np
import pandas as pd

E0 = pd.Timestamp("2016-01-01")
_B36 = "0123456789abcdefghijklmnopqrstuvwxyz"
SEC_UA = "PulseApp Lightdelta433@users.noreply.github.com"      # wie mock_data._SEC_UA
CIK_URL = "https://www.sec.gov/files/company_tickers.json"
SUB_URL = "https://data.sec.gov/submissions/"
NY = "America/New_York"


def encode(reports):
    out = []
    for d, c in sorted(set(reports)):
        n = int((pd.Timestamp(d) - E0).days)
        if 0 <= n < 36 ** 3:
            out.append(_B36[n // 1296] + _B36[n // 36 % 36] + _B36[n % 36] + c)
    return "".join(out)


def decode(s):
    return [(E0 + pd.Timedelta(days=int(s[i:i + 3], 36)), s[i + 3]) for i in range(0, len(s or "") - 3, 4)]


def from_filings(recent):
    """SEC-"recent"-Block (Spaltenlisten) → [(New-York-Tag, Code)]."""
    out = []
    for form, items, acc in zip(recent.get("form") or [], recent.get("items") or [], recent.get("acceptanceDateTime") or []):
        if str(form).startswith("8-K") and "2.02" in str(items or ""):
            t = pd.Timestamp(acc)
            t = (t.tz_localize("UTC") if t.tzinfo is None else t).tz_convert(NY)
            out.append((t.tz_localize(None).normalize(), "a" if t.hour * 60 + t.minute >= 955 else "b"))
    return out


class EarningsSource:
    """dates(sym) → [(Tag, Code)] oder None (keine Quelle hat geantwortet). used = {sym: Quelle}."""
    name = "SEC 8-K"

    def __init__(self, start=None, get=None):
        self.start = pd.Timestamp(start) if start is not None else E0
        self.used, self._cik, self._last, self._fail = {}, None, 0.0, 0
        self._get = get or self._http

    def _http(self, url):
        import requests
        w = 0.13 - (time.time() - self._last)                    # SEC erlaubt 10 Anfragen je Sekunde
        if w > 0:
            time.sleep(w)
        self._last = time.time()
        r = requests.get(url, timeout=20, headers={"User-Agent": (os.environ.get("SEC_USER_AGENT") or "").strip() or SEC_UA,
                                                   "Accept-Encoding": "gzip, deflate"})
        r.raise_for_status()
        return r.json()

    def _sec(self, sym):
        if self._fail >= 3:                                      # SEC antwortet nicht → nicht hundertmal warten
            return None
        try:
            if self._cik is None:
                self._cik = {}
                for x in self._get(CIK_URL).values():
                    self._cik.setdefault(str(x["ticker"]).upper(), int(x["cik_str"]))
            cik = self._cik.get(sym.upper())
            if not cik:
                return None
            j = self._get(f"{SUB_URL}CIK{cik:010d}.json")
            out = from_filings(j["filings"]["recent"])
            for f in j["filings"].get("files") or []:
                if pd.Timestamp(f["filingTo"]) >= self.start - pd.Timedelta(days=10):
                    out += from_filings(self._get(SUB_URL + f["name"]))
            self._fail = 0
            return out
        except Exception:
            self._cik = self._cik or None
            self._fail += 1
            return None

    def _yahoo(self, sym):
        try:
            import yfinance as yf
            d = yf.Ticker(sym).get_earnings_dates(limit=60)
            ix = pd.DatetimeIndex(d.index)
            ix = ix.tz_convert(NY) if ix.tz is not None else ix.tz_localize(NY)
            return [(t.tz_localize(None).normalize(), "a" if t.hour >= 16 else "b") for t in ix]
        except Exception:
            return None

    def dates(self, sym):
        for nm, fn in (("SEC", self._sec), ("Yahoo", self._yahoo)):
            r = fn(sym)
            if r:
                self.used[sym] = nm
                return sorted(set(x for x in r if x[0] >= self.start - pd.Timedelta(days=10)))
        return None


class FileEarnings:
    name = "file"

    def __init__(self, path):
        with open(path, encoding="utf-8") as fh:
            self.d, self.used = json.load(fh), {}

    def dates(self, sym):
        if sym not in self.d:
            return None
        self.used[sym] = "file"
        return decode(self.d[sym])


def default_source(start=None):
    p = os.environ.get("BTLAB_EARN")
    return FileEarnings(p) if p and os.path.exists(p) else EarningsSource(start)


def active(cfg):
    return cfg["exits"].get("earn", "hold") != "hold" or int(cfg["filters"].get("earn_in") or 0) > 0


def last_mask(dates, reports):
    """True an der letzten Kerze vor der Kursreaktion (Tages- oder kleinere Kerzen, Zeitachse = Kerzenbeginn)."""
    day = pd.DatetimeIndex(dates).normalize()
    m = np.zeros(len(day), bool)
    for d, c in reports or []:
        k = int(day.searchsorted(d, side="right" if c == "a" else "left")) - 1
        if 0 <= k < len(day) and (d - day[k]).days <= 6:
            m[k] = True
    return m


def attach(G, reports):
    """Generator mit den Terminen versehen: earn_last (Maske), _eix (Indizes), _dno (laufende Nummer des Handelstags)."""
    day = pd.DatetimeIndex(G.dates).normalize().to_numpy()
    G.earn_last = last_mask(G.dates, reports)
    G._eix = np.flatnonzero(G.earn_last)
    G._dno = np.cumsum(np.r_[0, (day[1:] != day[:-1]).astype(int)]) if len(day) else np.zeros(0, int)


def days_to(G, i):
    """Handelstage vom Einstieg (Kerze i) bis zur letzten Kerze vor den nächsten Zahlen; None = kein Termin bekannt."""
    ix = getattr(G, "_eix", None)
    if ix is None or not len(ix):
        return None
    k = int(np.searchsorted(ix, i))
    return int(G._dno[ix[k]] - G._dno[i]) if k < len(ix) else None
