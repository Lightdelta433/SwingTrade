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
import re
import sys
import time
import urllib.request

FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv"
PREV_URL = "https://raw.githubusercontent.com/Lightdelta433/SwingTrade/data/econ_us.json"
TIC_URL = "https://ticdata.treasury.gov/resource-center/data-chart-center/tic/Documents/{p}{y}q{q}.html"
SERIES = {
    "PI": "Personal income (BEA), USD bn SAAR", "PCE": "Personal consumption expenditures (BEA), USD bn SAAR",
    "PSAVERT": "Personal saving rate (BEA), %", "RSAFS": "Advance retail sales incl. food services (Census), USD mn",
    "BOPGSTB": "Trade balance, goods & services, BOP basis, USD mn", "BOPTEXP": "Exports of goods & services, USD mn",
    "BOPTIMP": "Imports of goods & services, USD mn", "UNRATE": "Unemployment rate (BLS), %",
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
UA = "Mozilla/5.0 (compatible; Pulse-data/1.0; +https://github.com/Lightdelta433/SwingTrade)"


def _get(url, timeout=60, accept="text/csv"):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def fetch(ids):
    q = "id={}&cosd={}".format(",".join(ids), ",".join([START] * len(ids)))
    return _get(FRED + "?" + q)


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
    """Bir grup tek istekte; olmazsa seri seri (tek bozuk kimlik hepsini düşürmesin)."""
    for attempt in range(3):
        try:
            data = parse(fetch(ids), ids)
            if any(data.values()):
                return data
        except Exception as e:  # ağ hatası → kısa bekleme, yeniden dene
            err.append(str(e))
            time.sleep(4 * (attempt + 1))
    data = {}
    for k in ids:
        try:
            data.update(parse(fetch([k]), [k]))
        except Exception as e:
            err.append(f"{k}: {e}")
            data[k] = []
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
        print("FRED did not deliver the required series:", "; ".join(err[-3:]) or "incomplete CSV", file=sys.stderr)
        return 1
    missing = []
    for k in list(SERIES) + list(HIGH_FREQ) + ["TICEXTDEBT"]:
        if not data.get(k):
            if pser.get(k):
                data[k] = pser[k]          # bu çalıştırmada gelmedi → önceki değerler kalır
            missing.append(k)
    names = dict(SERIES, **HIGH_FREQ)
    names["TICEXTDEBT"] = "US gross external debt position (Treasury TIC), USD mn"
    doc = {"v": 2, "t": int(time.time()), "src": "FRED (St. Louis Fed) — BEA, BLS, Census, DOL data · US Treasury TIC",
           "names": names, "freq": {k: ("q" if k in QUARTERLY else "m") for k in names},
           "series": {k: v for k, v in data.items() if v}}
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, separators=(",", ":"))
    print("ok", len(doc["series"]), "series · not refreshed this run:", missing or "none")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "econ_us.json"))
