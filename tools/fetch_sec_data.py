# -*- coding: utf-8 -*-
"""Pulse v5.28 — SEC EDGAR aynası (GitHub Actions).

Streamlit Cloud SEC'e her zaman ulaşamıyor ("SEC EDGAR could not be reached right now"). Bu betik GitHub'ın
sunucusunda çalışır, Pulse'un KENDİ fonksiyonlarıyla (mock_data.get_sec_quarterly · get_revenue_breakdown) her
şirket için çeyrek finansalları (companyfacts) ve gelir kırılımını (10-K / 10-Q XBRL) hesaplar ve
`sec/<TICKER>.json` olarak yazar; workflow `.github/workflows/sec-data.yml` bunları `sec-data` dalına koyar.
Uygulama önce SEC'i doğrudan dener, olmazsa bu dosyaları raw.githubusercontent.com'dan okur.

- Evren: mock_data.NAMES (uygulamanın sembol listesi) + tools/sec_universe.txt (isteğe bağlı, satır başına bir
  sembol) — yalnızca SEC'e rapor verenler (CIK listesi).
- Artımlı: önceki aynadaki 'acc' (son dosyanın numarası) değişmediyse ve dosya 14 günden yeni ise eski kayıt
  kopyalanır — SEC'e şirket başına yalnızca bir küçük istek.
- SEC kuralları: beyan edilmiş User-Agent (SEC_USER_AGENT; sahibin e-postası değil), saniyede ≤ 8 istek.
- Değer uydurulmaz: bir şirket alınamazsa eski kaydı kalır, hiç yoksa dosya yazılmaz.

Kullanım: python3 tools/fetch_sec_data.py ÇIKTI_KLASÖRÜ [ÖNCEKİ_KLASÖR]
"""
import datetime as dt
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ.setdefault("PULSE_NO_MONITOR", "1")

import mock_data as md  # noqa: E402

md.SEC_MIRROR = "http://127.0.0.1:9/"       # burada aynanın kendisi okunmaz — yalnızca doğrudan SEC
MAX_AGE_DAYS = 14
_SYM = __import__("re").compile(r"^[A-Z][A-Z0-9.\-]{0,9}$")


def universe():
    ticks = list(md.NAMES)
    extra = os.path.join(HERE, "sec_universe.txt")
    if os.path.exists(extra):
        with open(extra, encoding="utf-8") as fh:
            ticks += [ln.strip().upper() for ln in fh if ln.strip() and not ln.startswith("#")]
    return list(dict.fromkeys(t for t in ticks if t and _SYM.match(t)))


def _clean(o):
    """JSON için: NaN/inf → None, tuple → list, Timestamp → str."""
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, set)):
        return [_clean(v) for v in o]
    if isinstance(o, float):
        return o if o == o and abs(o) != float("inf") else None
    if isinstance(o, (str, int, bool)) or o is None:
        return o
    try:
        f = float(o)
        return f if f == f else None
    except (TypeError, ValueError):
        return str(o)


def _load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None


def main(out_dir, prev_dir=None):
    sec_out = os.path.join(out_dir, "sec")
    os.makedirs(sec_out, exist_ok=True)
    prev_sec = os.path.join(prev_dir, "sec") if prev_dir else None
    cmap = md._sec_cik_map()
    if not cmap:
        # kein Fehler-Exit (sonst tägliche Fehler-Mails): Spiegel bleibt unverändert, Grund steht im Log
        print("::warning::SEC EDGAR not reachable (%s) — mirror unchanged. SEC needs a declared User-Agent "
              "'Name contact@domain' (Actions secret SEC_USER_AGENT)." % md.sec_status())
        return 0
    with open(os.path.join(sec_out, "cik.json"), "w", encoding="utf-8") as fh:
        json.dump({"t": dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"), "map": cmap}, fh, separators=(",", ":"))
    now = time.time()
    stats = {"new": 0, "kept": 0, "fail": 0, "skip": 0}
    index = {}
    for t in universe():
        cik = md.sec_cik(t)
        if not cik:
            stats["skip"] += 1
            continue
        prev = _load(os.path.join(prev_sec, t + ".json")) if prev_sec else None
        try:
            fl = md._sec_filings(cik)
        except Exception:
            fl = []
        acc = fl[0]["acc"] if fl else None
        age = (now - time.mktime(time.strptime(prev["t"], "%Y-%m-%dT%H:%MZ"))) / 86400 if prev and prev.get("t") else 99
        if prev and acc and prev.get("acc") == acc and age < MAX_AGE_DAYS and prev.get("v", 1) >= 3:   # v5.62: Format 3 (Begriffe zusammengeführt, IFRS)
            rec = prev
            stats["kept"] += 1
        else:
            try:
                md._SEC_ST.update(err=None)          # tek şirketin hatası sonrakileri durdurmasın
                q = md.get_sec_quarterly(t)
                rb = md.get_revenue_breakdown(t)
            except Exception as ex:
                print("fail", t, type(ex).__name__, ex)
                q, rb = {}, {}
            if (q or {}).get("src") != "real" and (rb or {}).get("src") != "real":
                stats["fail"] += 1
                if prev:
                    rec = prev
                else:
                    continue
            else:
                rec = {"v": 3, "t": dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"), "ticker": t, "cik": cik,
                       "acc": acc, "q": _clean(md.sec_pack(q)) if (q or {}).get("src") == "real" else None,
                       "rb": _clean(rb) if (rb or {}).get("src") == "real" else None}
                stats["new"] += 1
        with open(os.path.join(sec_out, t + ".json"), "w", encoding="utf-8") as fh:
            json.dump(rec, fh, separators=(",", ":"))
        index[t] = rec.get("t")
    with open(os.path.join(sec_out, "index.json"), "w", encoding="utf-8") as fh:
        json.dump({"t": dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"), "tickers": index}, fh,
                  separators=(",", ":"))
    print("SEC mirror:", stats, "· files:", len(index), "· status:", md.sec_status())
    return 0 if index else 1


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
