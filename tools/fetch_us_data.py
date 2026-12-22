# -*- coding: utf-8 -*-
"""Pulse v5.25 → v5.30 — US makro verilerini GitHub Actions'ta çeker (FRED, Streamlit Cloud'a yanıt vermiyor).

Workflow `.github/workflows/econ-data.yml` bunu 6 saatte bir çalıştırır ve sonucu `data` dalına
(`econ_us.json`) yazar; Pulse (econ.py) dosyayı raw.githubusercontent.com'dan okur. Yalnızca standart kütüphane.

Seriler (resmi kaynak → FRED, St. Louis Fed):
- Tüketim: PI · PCE · PSAVERT (BEA) · RSAFS perakende satışlar (Census)
- Ticaret: BOPGSTB dış ticaret dengesi · BOPTEXP ihracat · BOPTIMP ithalat (Census/BEA, aylık)
- Uluslararası işlemler (BEA, çeyreklik): IEABC cari denge · IEABCG mal · IEABCS hizmet · IEABCPI birincil gelir ·
  IEABCSI ikincil gelir · IEAI net yükümlülük artışı (finansal giriş)
- Uluslararası yatırım pozisyonu (BEA, çeyreklik): IIPUSNETIQ net · IIPUSASSQ varlıklar · IIPUSLIAQ yükümlülükler
- İşgücü / getiri eğrisi: UNRATE · ICSA haftalık ilk başvurular → aylık ortalama · T10Y2Y günlük → aylık ortalama
- GSYH (ısı haritası yedeği, reel seviye, çeyreklik): GDPC1 ABD · DEU · JPN · GBR · IND · FRA · RUS · ITA · CAN
Ek: ABD brüt dış borcu (Hazine TIC, çeyreklik, debta*.html) → TICEXTDEBT (milyon $).

Değer uydurulmaz: zorunlu seriler (PI, PCE, PSAVERT) gelmezse betik hata ile biter ve eski dosya olduğu gibi kalır;
diğer seriler eksikse önceki dosyadaki değerleri korunur.

Kullanım: python3 tools/fetch_us_data.py ÇIKTI.json
"""
import csv
import datetime as dt
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv"
FRED_API = "https://api.stlouisfed.org/fred/series/observations"     # v5.72: offizielle API (kostenloser Schlüssel)
FRED_TXT = "https://fred.stlouisfed.org/data/{k}.txt"
FRED_KEY = os.environ.get("FRED_API_KEY", "").strip()
PREV_URL = "https://raw.githubusercontent.com/Lightdelta433/SwingTrade/data/econ_us.json"
TIC_URL = "https://ticdata.treasury.gov/resource-center/data-chart-center/tic/Documents/{p}{y}q{q}.html"
SERIES = {
    "PI": "Personal income (BEA), USD bn SAAR", "PCE": "Personal consumption expenditures (BEA), USD bn SAAR",
    "PSAVERT": "Personal saving rate (BEA), %", "RSAFS": "Advance retail sales incl. food services (Census), USD mn",
    "BOPGSTB": "Trade balance, goods & services, BOP basis, USD mn", "BOPTEXP": "Exports of goods & services, USD mn",
    "BOPTIMP": "Imports of goods & services, USD mn", "UNRATE": "Unemployment rate (BLS), %",
    # v5.73: BLS-Reserve für die App (BLS v1 ohne Schlüssel erschöpft auf Streamlit Cloud oft das Tageskontingent)
    "PAYEMS": "All employees, total nonfarm (BLS), thousands",
    "CES0500000003": "Average hourly earnings, total private (BLS), USD",
    "IEABC": "Balance on current account (BEA), USD mn", "IEABCG": "Balance on goods (BEA), USD mn",
    "IEABCS": "Balance on services (BEA), USD mn", "IEABCPI": "Balance on primary income (BEA), USD mn",
    "IEABCSI": "Balance on secondary income (BEA), USD mn",
    "IEAI": "Net US incurrence of liabilities excl. derivatives — financial inflow (BEA), USD mn",
    "IIPUSNETIQ": "US net international investment position (BEA), USD mn", "IIPUSASSQ": "US assets (BEA), USD mn",
    "IIPUSLIAQ": "US liabilities (BEA), USD mn",
    "GDPC1": "Real GDP, United States", "CLVMNACSCAB1GQDE": "Real GDP, Germany", "JPNRGDPEXP": "Real GDP, Japan",
    "NGDPRSAXDCGBQ": "Real GDP, United Kingdom", "NGDPRNSAXDCINQ": "Real GDP, India",
    "CLVMNACSCAB1GQFR": "Real GDP, France", "NGDPRNSAXDCRUQ": "Real GDP, Russia", "CLVMNACSCAB1GQIT": "Real GDP, Italy",
    "NGDPRSAXDCCAQ": "Real GDP, Canada",
}
HIGH_FREQ = {"T10Y2Y": "10-year minus 2-year Treasury yield, % points (daily → monthly mean)",
             "ICSA": "Initial jobless claims (DOL), weekly → monthly mean"}
QUARTERLY = {"IEABC", "IEABCG", "IEABCS", "IEABCPI", "IEABCSI", "IEAI", "IIPUSNETIQ", "IIPUSASSQ", "IIPUSLIAQ",
             "GDPC1", "CLVMNACSCAB1GQDE", "JPNRGDPEXP", "NGDPRSAXDCGBQ", "NGDPRNSAXDCINQ", "CLVMNACSCAB1GQFR",
             "NGDPRNSAXDCRUQ", "CLVMNACSCAB1GQIT", "NGDPRSAXDCCAQ", "TICEXTDEBT"}
REQUIRED = ("PI", "PCE", "PSAVERT")
START = "2000-01-01"
TIC_START = 2014
# v5.72: seit 19.12.2026 antwortet fredgraph.csv GitHub-Runnern mit HTTP 403 — Browser-Kopfzeilen, andere Pfade und
# (wenn als Secret FRED_API_KEY hinterlegt) die offizielle API; nach einem 403 wird nicht weiter gehämmert.
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 "
      "Safari/537.36")
BLOCKED = {"csv": False, "txt": False}
FAILS = {"csv": 0, "txt": 0}
PATH_USED = {}
T_OUT = 20      # Sekunden je Anfrage — FRED lässt gesperrte Anfragen teils hängen statt sie abzuweisen


def _fail(path, e):
    """403/429 sperrt den Pfad sofort, zwei Fehler hintereinander (Zeitüberschreitung u. a.) ebenfalls."""
    FAILS[path] += 1
    if _is403(e) or FAILS[path] >= 2:
        BLOCKED[path] = True


def _get(url, timeout=60, accept="text/csv"):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept + ",*/*;q=0.5",
                                               "Accept-Language": "en-US,en;q=0.9",
                                               "Referer": "https://fred.stlouisfed.org/"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def fetch(ids):
    q = "id={}&cosd={}".format(",".join(ids), ",".join([START] * len(ids)))
    return _get(FRED + "?" + q, timeout=T_OUT)


def fetch_api(k):
    """Offizielle FRED-API (JSON) — braucht den kostenlosen Schlüssel als GitHub-Secret FRED_API_KEY."""
    url = f"{FRED_API}?series_id={k}&api_key={FRED_KEY}&file_type=json&observation_start={START}"
    js = json.loads(_get(url, timeout=40, accept="application/json"))
    return [[o["date"][:10], round(float(o["value"]), 4)] for o in js.get("observations") or []
            if o.get("value") not in (None, "", ".")]


def fetch_txt(k):
    """Älterer Textpfad fred.stlouisfed.org/data/<ID>.txt (Tabelle „DATE VALUE“)."""
    out = []
    for line in _get(FRED_TXT.format(k=k), timeout=T_OUT, accept="text/plain").splitlines():
        m = re.match(r"^(\d{4}-\d{2}-\d{2})\s+(-?[\d.]+)\s*$", line.strip())
        if m:
            out.append([m.group(1), round(float(m.group(2)), 4)])
    return out


def _is403(e):
    return isinstance(e, urllib.error.HTTPError) and e.code in (401, 403, 429)


def parse(text, ids):
    out = {k: [] for k in ids}
    rd = csv.reader(io.StringIO(text.lstrip("﻿")))
    head = [h.strip() for h in next(rd, [])]
    if len(head) < 2:
        return out
    for row in rd:
        if not row or len(row[0]) < 10:
            continue
        for i, k in enumerate(head[1:], 1):
            if k in out and i < len(row) and row[i].strip() not in ("", "."):
                try:
                    out[k].append([row[0][:10], round(float(row[i]), 4)])
                except ValueError:
                    pass
    return out


def fetch_group(ids, err):
    """v5.72: Reihenfolge je Gruppe — offizielle API (mit Schlüssel) → fredgraph.csv (eine Anfrage, sonst Serie für
    Serie) → Textpfad. Ein 403 sperrt den jeweiligen Pfad für den Rest des Laufs (kein Hämmern)."""
    data = {k: [] for k in ids}
    if FRED_KEY:
        for k in ids:
            try:
                data[k] = fetch_api(k)
                PATH_USED[k] = "api"
            except Exception as e:
                err.append(f"{k} (API): {e}")
            time.sleep(0.25)
        if all(data.values()):
            return data
    todo = [k for k in ids if not data[k]]
    if todo and not BLOCKED["csv"]:
        for attempt in range(2):
            try:
                got = parse(fetch(todo), todo)
                for k, v in got.items():
                    if v:
                        data[k], PATH_USED[k] = v, "csv"
                break
            except Exception as e:
                err.append(f"csv group: {e}")
                _fail("csv", e)
                if BLOCKED["csv"]:
                    break
                time.sleep(3)
    for k in [k for k in ids if not data[k]]:
        for path, fn in (("csv", lambda k_: parse(fetch([k_]), [k_])[k_]), ("txt", fetch_txt)):
            if BLOCKED[path]:
                continue
            try:
                rows = fn(k)
                if rows:
                    data[k], PATH_USED[k] = rows, path
                    FAILS[path] = 0
                    break
            except Exception as e:
                err.append(f"{k} ({path}): {e}")
                _fail(path, e)
            time.sleep(0.6)
    return data


def monthly_mean(rows):
    """Günlük / haftalık gözlemler → aylık ortalama [[YYYY-MM-01, v]]."""
    acc = {}
    for d, v in rows:
        acc.setdefault(d[:7], []).append(v)
    return [[k + "-01", round(sum(v) / len(v), 4)] for k, v in sorted(acc.items())]


def _tic_value(html):
    txt = re.sub(r"<[^>]+>", " ", html or "").replace("&nbsp;", " ")
    txt = re.sub(r"\s+", " ", txt)
    m = re.search(r"Gross External Debt Position\s*\|?\s*([\d,]{6,})", txt)
    return float(m.group(1).replace(",", "")) if m else None


def fetch_tic(prev_rows, err):
    """Hazine TIC brüt dış borç pozisyonu (çeyrek sonu, milyon $). Eski çeyrekler önceki dosyadan; son 6 çeyrek ve
    eksikler yeniden (revizyonlar: deb3a > deb2a > debta)."""
    have = {r[0]: r[1] for r in prev_rows or []}
    today = dt.date.today()
    quarters = [(y, q) for y in range(TIC_START, today.year + 1) for q in range(1, 5)
                if dt.date(y, (q - 1) * 3 + 1, 1) <= today]
    recent = set(quarters[-6:])
    out = dict(have)
    t0, misses = time.time(), 0
    for y, q in reversed(quarters):                 # neueste zuerst; Abbruch, wenn der Server nicht antwortet
        key = f"{y}-{(q - 1) * 3 + 1:02d}-01"
        if key in have and (y, q) not in recent:
            continue
        if time.time() - t0 > 240 or (misses >= 6 and not (set(out) - set(have))):
            err.append("TIC: stopped early (server slow or unreachable)")
            break
        got = None
        for p in ("deb3a", "deb2a", "debta"):
            try:
                got = _tic_value(_get(TIC_URL.format(p=p, y=y, q=q), timeout=12, accept="text/html"))
            except Exception:
                got = None
            if got:
                break
        if got:
            out[key], misses = got, 0
        else:
            misses += 1
        time.sleep(0.25)
    if not out:
        err.append("TIC: no gross external debt figures")
    return [[k, v] for k, v in sorted(out.items())]


def load_prev():
    try:
        return json.loads(_get(PREV_URL + f"?t={int(time.time())}", timeout=30, accept="application/json"))
    except Exception:
        return {}


def main(path):
    err = []
    prev = load_prev()
    pser = (prev or {}).get("series") or {}
    ids = list(SERIES)
    data = {}
    for i in range(0, len(ids), 9):
        data.update(fetch_group(ids[i:i + 9], err))
    hf = fetch_group(list(HIGH_FREQ), err)
    for k, rows in hf.items():
        data[k] = monthly_mean(rows) if rows else []
    data["TICEXTDEBT"] = fetch_tic(pser.get("TICEXTDEBT"), err)
    if not all(data.get(k) for k in REQUIRED):
        why = "; ".join(err[-3:]) or "incomplete CSV"
        if not FRED_KEY:       # Ist der API-Server erreichbar? (ohne Schlüssel → HTTP 400 = erreichbar)
            try:
                _get(f"{FRED_API}?series_id=PSAVERT&file_type=json", timeout=T_OUT, accept="application/json")
                print("FRED API host: answered without key")
            except urllib.error.HTTPError as e:
                print(f"FRED API host reachable (HTTP {e.code} without key) — a FRED_API_KEY secret will work")
            except Exception as e:
                print(f"FRED API host not reachable either: {e}")
        print("FRED did not deliver the required series:", why, file=sys.stderr)
        # v5.72: Werte bleiben die alten (Zeitstempel t unverändert = ehrliches Alter), aber der Grund wird
        # veröffentlicht, damit die App ihn statt „GitHub Action failing?“ zeigen kann.
        if prev and prev.get("series"):
            doc = dict(prev)
            blocked = any("403" in x for x in err)
            doc["last_try"] = int(time.time())
            doc["last_err"] = (("FRED blocks GitHub's servers (HTTP 403)" if blocked else "FRED did not answer")
                               + ("" if FRED_KEY else " — add a free FRED API key as GitHub secret FRED_API_KEY"))
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(doc, fh, separators=(",", ":"))
            print("kept previous values; status:", doc["last_err"])
            return 2
        return 1
    missing = []
    for k in list(SERIES) + list(HIGH_FREQ) + ["TICEXTDEBT"]:
        if not data.get(k):
            if pser.get(k):
                data[k] = pser[k]          # bu çalıştırmada gelmedi → önceki değerler kalır
            missing.append(k)
    names = dict(SERIES, **HIGH_FREQ)
    names["TICEXTDEBT"] = "US gross external debt position (Treasury TIC), USD mn"
    doc = {"v": 2, "t": int(time.time()), "last_try": int(time.time()), "last_err": "",
           "via": sorted(set(PATH_USED.values())),
           "src": "FRED (St. Louis Fed) — BEA, BLS, Census, DOL data · US Treasury TIC",
           "names": names, "freq": {k: ("q" if k in QUARTERLY else "m") for k in names},
           "series": {k: v for k, v in data.items() if v}}
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, separators=(",", ":"))
    print("ok", len(doc["series"]), "series via", doc["via"], "· not refreshed this run:", missing or "none")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "econ_us.json"))
