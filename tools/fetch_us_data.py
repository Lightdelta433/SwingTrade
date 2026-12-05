# -*- coding: utf-8 -*-
"""Pulse v5.25 — US makro verilerini GitHub Actions'ta çeker (FRED, Streamlit Cloud'a yanıt vermiyor).

Workflow `.github/workflows/econ-data.yml` bunu 6 saatte bir çalıştırır ve sonucu `data` dalına
(`econ_us.json`) yazar; Pulse (econ.py) dosyayı raw.githubusercontent.com'dan okur. Yalnızca standart kütüphane.

Seriler (resmi kaynak → FRED): PI (kişisel gelir, BEA) · PCE (tüketim harcaması, BEA) · PSAVERT (tasarruf oranı, BEA).
Değer uydurulmaz: FRED yanıt vermezse betik hata ile biter ve eski dosya olduğu gibi kalır.

Kullanım: python3 tools/fetch_us_data.py ÇIKTI.json
"""
import csv
import io
import json
import sys
import time
import urllib.request

FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv"
SERIES = {"PI": "Personal income (BEA), USD bn SAAR", "PCE": "Personal consumption expenditures (BEA), USD bn SAAR",
          "PSAVERT": "Personal saving rate (BEA), %"}
START = "2000-01-01"
UA = "Mozilla/5.0 (compatible; Pulse-data/1.0; +https://github.com/Lightdelta433/SwingTrade)"


def fetch(ids):
    q = "id={}&cosd={}".format(",".join(ids), ",".join([START] * len(ids)))
    req = urllib.request.Request(FRED + "?" + q, headers={"User-Agent": UA, "Accept": "text/csv"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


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


def main(path):
    ids = list(SERIES)
    text, err = "", ""
    for attempt in range(3):
        try:
            text = fetch(ids)
            break
        except Exception as e:  # ağ hatası → kısa bekleme, yeniden dene
            err = str(e)
            time.sleep(5 * (attempt + 1))
    data = parse(text, ids) if text else {}
    if not data or not all(data.get(k) for k in ids):
        print("FRED did not deliver all series:", err or "incomplete CSV", file=sys.stderr)
        return 1
    doc = {"v": 1, "t": int(time.time()), "src": "FRED (St. Louis Fed) — BEA data",
           "names": SERIES, "series": data}
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, separators=(",", ":"))
    print("ok", {k: v[-1] for k, v in data.items()})
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "econ_us.json"))
