"""Backtest Lab — Termine von SEC-Einreichungen (nur Datum, Uhrzeit, Formular, Punkte) für die Aktien der Dip-Signale.
Quelle: EDGAR bulk "submissions.zip" (eine Datei, statt tausender Abrufe). Ergebnis: events.json.gz"""
import gzip, json, os, re, sys, time, zipfile
import requests
UA = {"User-Agent": os.environ["SEC_UA"], "Accept-Encoding": "gzip, deflate"}
URL = "https://www.sec.gov/Archives/edgar/daily-index/bulkdata/submissions.zip"
KEEP = re.compile(r"^(8-K|6-K|10-Q|10-K|20-F|40-F|424B\d|S-1|S-3|F-1|F-3|SC 13D|SCHEDULE 13D|NT 10|FWP|15-12)")
want = set(json.load(open(os.path.join(os.path.dirname(__file__), "evsym.json"))))
norm = lambda t: t.upper().replace(".", "-").replace("/", "-")
want = {norm(t): t for t in want}
tick = {}
r = requests.get("https://www.sec.gov/files/company_tickers_exchange.json", headers=UA, timeout=60); r.raise_for_status()
for cik, name, t, ex in r.json()["data"]:
    if norm(t) in want: tick.setdefault(want[norm(t)], (int(cik), name))
print("Symbole", len(want), "mit CIK", len(tick), flush=True)
for k in range(5):
    try:
        with requests.get(URL, headers=UA, stream=True, timeout=120) as r:
            r.raise_for_status()
            with open("sub.zip", "wb") as f:
                for b in r.iter_content(1 << 20): f.write(b)
        break
    except Exception as ex:
        print("Versuch", k, type(ex).__name__, str(ex)[:120], flush=True); time.sleep(20)
z = zipfile.ZipFile("sub.zip"); names = set(z.namelist()); print("Dateien", len(names), flush=True)
def rows(d):
    f = d["filings"]["recent"] if "filings" in d else d
    return [(a, b, c, i) for a, b, c, i in zip(f["filingDate"], f["acceptanceDateTime"], f["form"], f["items"]) if a >= "2015-06-01" and KEEP.match(c)]
# auch Firmen ohne heutigen Ticker (umbenannt, übernommen): Ticker steht noch in der Datei
miss = {norm(t): t for t in want.values() if t not in tick}
out = {}
def take(sym, cik):
    n = f"CIK{cik:010d}.json"
    if n not in names: return
    d = json.loads(z.read(n)); R = rows(d)
    for x in d["filings"].get("files") or []:
        if x["name"] in names and x.get("filingTo", "9") >= "2015-06-01": R += rows(json.loads(z.read(x["name"])))
    out[sym] = {"cik": cik, "name": d.get("name"), "sic": d.get("sic"), "sicd": d.get("sicDescription"), "former": [y.get("name") for y in d.get("formerNames") or []], "f": sorted(set(R))}
for t, (cik, _) in tick.items(): take(t, cik)
print("fertig", len(out), "fehlend", len(miss), flush=True)
if miss:
    for n in sorted(names):
        if not re.match(r"^CIK\d{10}\.json$", n): continue
        raw = z.read(n)[:3000]
        m = re.search(rb'"tickers":\s*\[([^\]]*)\]', raw)
        if m and m.group(1).strip():
            for t in re.findall(rb'"([^"]+)"', m.group(1)):
                k = norm(t.decode())
                if k in miss and miss[k] not in out: take(miss[k], int(n[3:13]))
print("gesamt", len(out), "ohne", sorted(set(want.values()) - set(out))[:60], flush=True)
os.makedirs("out", exist_ok=True)
with gzip.open("out/events.json.gz", "wt") as f: json.dump(out, f, separators=(",", ":"))
print(os.path.getsize("out/events.json.gz") // 1024, "KB")
