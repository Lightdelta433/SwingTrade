"""v2.2 — ganzer US-Aktienmarkt (S&P 500 + Nasdaq + Russell 2000 = alle an NYSE, Nasdaq und NYSE American notierten Aktien).

Mehrere tausend Aktien × 12 Jahre lassen sich in der App nicht bei Yahoo laden (Dauer, Sperren, Speicher). Deshalb sammelt
die GitHub Action .github/workflows/btlab-us.yml die Kurse und legt sie als Paket auf den Branch "btlab-us":
  us_meta.json      Stand, Kalender (Tage seit 1970), je Aktie: Symbol, Startzeile, Anzahl Zeilen; fehlende Symbole
  us_00.npz …       x = float32 (Zeilen × Open High Low Close Volume), d = int16 (Kalenderzeile) — Teile < 50 MB
Die App lädt das Paket einmal, entpackt es auf die Festplatte und liest es per memmap: kaum Arbeitsspeicher.

Wer an einem Tag zum Markt gehört, entscheidet der Umsatz DIESES Tages (Preis, Dollar-Umsatz) — nicht eine heutige
Indexliste. Es fehlt nur, was heute nicht mehr notiert ist (Survivorship Bias, im Lauf vermerkt)."""
import hashlib
import json
import os
import re
import tempfile
import threading
import time

import numpy as np
import pandas as pd

LIST_URL = "https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqtraded.txt"
PACK_URL = "https://raw.githubusercontent.com/Lightdelta433/SwingTrade/btlab-us/"
COLS = ("Open", "High", "Low", "Close", "Volume")
INDEX = ("SPY", "QQQ", "IWM", "^VIX", "^VIX3M")
MIN_DV = 5e6                    # ins Paket kommt, wer je einen 20-Tage-Umsatz ≥ 5 Mio. $ hatte (Start-Scan: 10 Mio. $)
EXCH = {"N": "NYSE", "Q": "Nasdaq", "A": "NYSE American"}
_NOT = re.compile(r"warrant|\bright(s)?\b|(?<!common )\bunit(s)?\b|preferred|preference|\bnotes?\b|debenture|\bbonds?\b|subordinated|"
                  r"\betf\b|\betn\b|\bfund\b|% |when.issued|contingent value|depositary shares? representing.*"
                  r"(perpetual|series [a-z])", re.I)
_LOCK = globals().get("_LOCK") or threading.Lock()
_PACK = globals().get("_PACK") or {}


def parse_traded(text):
    """Nasdaq-Trader-Verzeichnis → [(Yahoo-Symbol, Name, Börse)]: nur Stammaktien und ADRs, keine ETFs, Warrants, Units,
    Vorzugsaktien, Anleihen und Testwerte."""
    lines = [ln for ln in text.splitlines() if ln.strip() and not ln.startswith("File Creation")]
    hdr = lines[0].split("|")
    ix = {k: hdr.index(k) for k in ("Symbol", "Security Name", "Listing Exchange", "ETF", "Test Issue")}
    out, seen = [], set()
    for ln in lines[1:]:
        p = ln.split("|")
        if len(p) < len(hdr):
            continue
        s, nm, ex = p[ix["Symbol"]].strip(), p[ix["Security Name"]].strip(), p[ix["Listing Exchange"]].strip()
        if ex not in EXCH or p[ix["ETF"]].strip() == "Y" or p[ix["Test Issue"]].strip() == "Y" or _NOT.search(nm):
            continue
        if not re.fullmatch(r"[A-Z]{1,5}(\.[A-Z])?", s) or s.endswith((".W", ".U", ".R")):
            continue
        y = s.replace(".", "-")
        if y not in seen:
            seen.add(y)
            out.append((y, nm, EXCH[ex]))
    return out


def scrub(df):
    """Einzelne Fehlkurse bei Yahoo entfernen: Schluss über das 3-Fache und innerhalb von 3 Tagen wieder unter die Hälfte
    davon (oder umgekehrt). Echte Sprünge (Übernahme, Studie) bleiben, weil der Kurs dort nicht zurückkommt."""
    c = df["Close"].to_numpy(float)
    bad = np.zeros(len(c), bool)
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.r_[1.0, c[1:] / c[:-1]]
    for i in np.flatnonzero((r > 3.0) | (r < 1 / 3.0)):
        for j in range(i + 1, min(len(c), i + 4)):
            if abs(np.log(c[j] / c[i - 1])) < 0.35 and (c[i] / c[j] > 2.0 or c[i] / c[j] < 0.5):
                bad[i:j] = True
                break
    return df[~bad] if bad.any() else df


def liquid(df, need=MIN_DV):
    dv = (df["Close"].astype(float) * df["Volume"].astype(float)).rolling(20, min_periods=20).mean()
    return bool(len(dv) and np.nanmax(np.r_[0.0, dv.to_numpy(float)]) >= need)


def write_pack(out, data, info, part_rows=1_500_000):
    """{Symbol: DataFrame} → Paketdateien in out."""
    os.makedirs(out, exist_ok=True)
    cal = np.unique(np.concatenate([df.index.to_numpy("datetime64[D]").astype("int64") for df in data.values()]))
    syms, xs, ds, rows, part, parts, off = [], [], [], 0, 0, [], 0

    def flush():
        nonlocal xs, ds, rows, part
        if not rows:
            return
        fn = f"us_{part:02d}.npz"
        np.savez_compressed(os.path.join(out, fn), x=np.concatenate(xs), d=np.concatenate(ds))
        parts.append({"file": fn, "rows": rows})
        xs, ds, rows, part = [], [], 0, part + 1

    for s in sorted(data):
        df = data[s]
        x = df[list(COLS)].to_numpy("float32")
        d = np.searchsorted(cal, df.index.to_numpy("datetime64[D]").astype("int64")).astype("int16")
        if rows + len(x) > part_rows:
            flush()
        xs.append(x)
        ds.append(d)
        syms.append([s, off, len(x)])
        rows += len(x)
        off += len(x)
    flush()
    meta = dict(info, v=1, cal=[int(k) for k in cal], syms=syms, parts=parts, rows=off)
    with open(os.path.join(out, "us_meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, separators=(",", ":"))
    return meta


class Frames:
    """Wie ein dict {Symbol: DataFrame}, erzeugt jeden DataFrame aber erst beim Zugriff aus der memmap."""

    def __init__(self, pack, tickers, start, end, extra=None):
        self.p, self.a, self.b = pack, np.datetime64(pd.Timestamp(start), "D"), np.datetime64(pd.Timestamp(end), "D")
        self.t = [t for t in tickers if t in pack.pos]
        self._s = set(self.t)
        self.x = dict(extra or {})

    def __contains__(self, t):
        return t in self.x or t in self._s

    def __iter__(self):
        return iter(list(self.x) + [t for t in self.t if t not in self.x])

    def __len__(self):
        return len(set(self.x) | self._s)

    keys = __iter__

    def items(self):
        return ((t, self[t]) for t in self)

    def __getitem__(self, t):
        if t in self.x:
            return self.x[t]
        if t not in self._s:
            raise KeyError(t)
        return self.p.frame(t, self.a, self.b)

    def get(self, t, default=None):
        return self[t] if t in self else default

    def __bool__(self):
        return bool(len(self))

    def tag(self):
        return hashlib.sha1(f"{self.p.meta.get('built')}|{self.p.meta.get('rows')}|{self.a}|{self.b}".encode()).hexdigest()[:12]

    def bars(self, t):
        return len(self.x[t]) if t in self.x else self.p.span(t, self.a, self.b)[1]


class Pack:
    def __init__(self, path):
        self.path = path
        with open(os.path.join(path, "us_meta.json"), encoding="utf-8") as fh:
            self.meta = json.load(fh)
        self.cal = np.asarray(self.meta["cal"], "int64").astype("datetime64[D]")
        self.idx = pd.DatetimeIndex(self.cal.astype("datetime64[ns]"))
        self.pos = {s: (int(o), int(n)) for s, o, n in self.meta["syms"]}
        fx, fd, n = os.path.join(path, "us_x.f32"), os.path.join(path, "us_d.i16"), int(self.meta["rows"])
        if not (os.path.exists(fx) and os.path.getsize(fx) == n * 20 and os.path.exists(fd) and os.path.getsize(fd) == n * 2):
            with open(fx + ".tmp", "wb") as a, open(fd + ".tmp", "wb") as b:
                for p in self.meta["parts"]:
                    with np.load(os.path.join(path, p["file"])) as z:
                        a.write(z["x"].astype("float32").tobytes())
                        b.write(z["d"].astype("int16").tobytes())
                    if not os.environ.get("BTLAB_US_PACK"):
                        os.remove(os.path.join(path, p["file"]))       # entpackt genügt
            os.replace(fx + ".tmp", fx)
            os.replace(fd + ".tmp", fd)
        self.x = np.memmap(fx, "float32", "r", shape=(n, 5))
        self.d = np.memmap(fd, "int16", "r", shape=(n,))

    def span(self, t, a, b):
        o, n = self.pos[t]
        d = self.d[o:o + n]
        i, j = np.searchsorted(self.cal[d], a), np.searchsorted(self.cal[d], b, side="right")
        return o + int(i), max(0, int(j - i))

    def frame(self, t, a, b):
        o, n = self.span(t, a, b)
        return pd.DataFrame(np.asarray(self.x[o:o + n]), index=self.idx[np.asarray(self.d[o:o + n], "int64")], columns=list(COLS),
                            copy=False)

    def last(self):
        return pd.Timestamp(self.cal[-1])


def pack(progress=None, max_age=12 * 3600):
    """Paket öffnen: BTLAB_US_PACK (Ordner, Tests / CLI) oder vom Branch "btlab-us" laden (je Stand nur einmal)."""
    loc = os.environ.get("BTLAB_US_PACK")
    with _LOCK:
        hit = _PACK.get("p")
        if hit is not None and (loc == _PACK.get("loc")) and (loc or time.time() - _PACK.get("t", 0) < max_age):
            return hit
        if loc:
            p = Pack(loc)
        else:
            import requests
            try:
                r = requests.get(PACK_URL + "us_meta.json", timeout=40)
                r.raise_for_status()
                meta = r.json()
            except Exception as ex:
                if hit is not None and not loc:                        # GitHub gerade nicht erreichbar → letzter Stand
                    return hit
                raise RuntimeError("The US market price file on GitHub did not answer "
                                   f"({type(ex).__name__}) — try again later or use the S&P 500") from ex
            base = os.path.join(tempfile.gettempdir(), "btlab_us")
            path = os.path.join(base, re.sub(r"[^0-9A-Za-z]", "", str(meta.get("built") or meta.get("asof"))))
            if hit is not None and hit.path == path:
                _PACK["t"] = time.time()
                return hit
            if not os.path.exists(os.path.join(path, "us_x.f32")):
                import shutil
                shutil.rmtree(base, ignore_errors=True)                # alter Stand / abgebrochener Download weg
                os.makedirs(path)
                for k, q in enumerate(meta["parts"]):
                    if progress:
                        progress(k / len(meta["parts"]), f"Loading the US market price file {k + 1} / {len(meta['parts'])}")
                    with requests.get(PACK_URL + q["file"], timeout=180, stream=True) as s:
                        s.raise_for_status()
                        with open(os.path.join(path, q["file"]), "wb") as fh:
                            for b in s.iter_content(1 << 20):
                                fh.write(b)
                with open(os.path.join(path, "us_meta.json"), "w", encoding="utf-8") as fh:
                    json.dump(meta, fh)
            p = Pack(path)
        _PACK.update(p=p, loc=loc, t=time.time())
        return p


class PackSource:
    """Kursquelle für das Universum "us_all": Aktien und Index-Daten aus demselben Paket (gleicher Stand)."""
    name = "us-pack"

    def __init__(self, progress=None):
        self.p = pack(progress)

    def load(self, tickers, start, end, progress=None):
        if progress:
            progress(1.0, f"Prices for {len(tickers)} symbols (US market file, {self.p.meta.get('asof')})")
        return Frames(self.p, list(dict.fromkeys(tickers)), start, end)

    def last_date(self):
        return self.p.last()
