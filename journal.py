"""
========================================================================
 PULSE → GÜNLÜKLER  (journal.py)  —  v1.1
========================================================================
Ein Tagebuch je Strategie: jedes Signal mit Kauflimit / Kaufniveau und Stop, auch wenn die Order nie gefüllt wurde, dazu
Stand und Ergebnis. Dip: nur Signale, zu denen der Bot eine Order legt (placed). Nur öffentliche Kurse, kein Konto, keine Schlüssel, keine Orders, keine Stückzahlen.

  python journal.py stocks  ORDNER     Dip und Breakout aus ORDNER/dip/<Tag>.json → ORDNER/journal/stocks.json
  python journal.py options ORDNER     Optionsverkauf vor Quartalszahlen (DoltHub) → ORDNER/journal/options.json
  python journal.py edits ORDNER HABEN SEIT   Änderungen für das Sheet "Strateji günlükleri" ausgeben (ORDNER mit stocks.json, crypto.json,
                                       options.json; HABEN / SEIT = JSON je Reiter, siehe edits())

Krypto (Ichimoku, Donchian, Bollinger, Strong / Weak) schreibt kraken_bot.py über crypto() nach journal/crypto.json (Branch "bot-paper").
Jedes Ergebnis wird aus Tageskerzen nachgerechnet, mit denselben Regeln wie die Bots, je Signal für sich: das echte Konto kauft
davon nur so viele, wie Plätze und Geld frei sind. "chg" = Tag der letzten Änderung einer Zeile.
"""
import glob
import json
import math
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

JOURNAL_VERSION = "1.1"
WAIT, MISS, OPEN, DONE = "Bekliyor", "Dolmadı", "Açık", "Kapandı"
THIN = 0.0025                           # Tief weniger als 0,25 % unter dem Limit: am 30.12.2026 blieb TNGX so in Alpaca ungefüllt


def r2(x, n=2):
    """Runden; Preise unter 1 auf vier gültige Stellen."""
    return None if x is None or not np.isfinite(x) else round(float(x), n) if abs(x) >= 1 else float(f"{float(x):.4g}")


def pct(x):
    return None if x is None or not np.isfinite(x) else round(float(x), 2)


def tag(d):
    return f"{pd.Timestamp(d):%d.%m.%Y}"


def dstr(d):
    return str(pd.Timestamp(d).date())


def load(path):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def now_txt():
    return time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime())


def stamp(rows, old, key, made):
    """"upd" = Zeitpunkt der letzten Änderung je Zeile (Vergleich mit der vorigen Datei): daran erkennt edits(), was ins Sheet muss."""
    prev = {tuple(r.get(k) for k in key): r for r in old or []}
    for r in rows:
        o = prev.get(tuple(r.get(k) for k in key))
        same = o is not None and {k: v for k, v in o.items() if k != "upd"} == {k: v for k, v in r.items() if k != "upd"}
        r["upd"] = o.get("upd", made) if same else made
    return rows


def dump(obj, path):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, separators=(",", ":"))


# ================================================================ Aktien: Dip und Breakout
def follow(kind, sig, df, live=None):
    """Ein Signal auf Tageskerzen weiterverfolgen, Stops und Ziel wie alpaca_bot.targets. sig: day, sym, stop, lim (nur dip).
    live = heute, solange die Kerze noch läuft: Käufe, Stops und Ziele zählen schon, Schlusskurs-Regeln und "Dolmadı" erst nach dem Schluss."""
    import alpaca_bot as B
    from btlab import own
    from btlab import traders as trd
    day = pd.Timestamp(sig["day"])
    out = {"st": WAIT, "in": None, "in_day": None, "out": None, "out_day": None, "res": None, "why": "", "chg": sig["day"]}
    i = int(df.index.searchsorted(day, side="right")) - 1
    if i < 0 or df.index[i] != day or i == len(df) - 1:
        return out
    o, h, low, c = (df[k].to_numpy(float) for k in ("Open", "High", "Low", "Close"))
    e, stop, tgt = i + 1, float(sig["stop"]), None
    out["chg"] = dstr(df.index[e])
    note = ""
    if kind == "dip":
        if low[e] > float(sig["lim"]):
            return dict(out, st=MISS, why="Fiyat limite inmedi") if df.index[e] != live else dict(out, why="Bugün henüz limite inmedi")
        if o[e] > float(sig["lim"]) and low[e] > float(sig["lim"]) * (1 - THIN):
            note = "Limite ucu ucuna değdi: gerçek emir dolmayabilir" if sig["day"] < "2026-12-30" else \
                "Limite ucu ucuna değdi: bot piyasadan alır, en çok %1 pahalıya"
        px = min(o[e], float(sig["lim"]))
        later = px - (float(sig["lim"]) - stop)                               # ab dem zweiten Tag: 4 × ATR unter dem echten Kaufkurs
        G = own.DipGen(df, B.dip_params(), "long", sig["sym"], None)
    else:
        px, later = o[e], stop
        tgt = px + B.BRK_TGT_R * (px - stop) if px > stop else None
        G = trd.TraderGen(df, "qm_breakout", B.brk_params(), "long", sig["sym"], {"scan": {}})
    out.update(st=OPEN, **{"in": r2(px)}, in_day=dstr(df.index[e]), why=note)
    sg, n = {}, len(df)

    def close(j, p, why):
        return dict(out, st=DONE, out=r2(p), out_day=dstr(df.index[j]), res=pct((p / px - 1) * 100),
                    why=why + ("; " + note[0].lower() + note[1:] if note else ""), chg=dstr(df.index[j]))

    for j in range(e, n):
        z = stop if j == e else later
        if low[j] <= z:
            return close(j, min(o[j], z) if j > e else min(px, z), "Stop")
        if tgt and h[j] >= tgt:
            return close(j, max(o[j], tgt) if j > e else tgt, "Hedef")
        why = G.close_exit(j, True, i, sg) if df.index[j] != live else None
        if why:
            txt = {"Bounce": "Toparlandı", "MaxDays": "Süre doldu", "Rule": "20 günlük ortalamanın altında kapandı"}
            txt = txt.get(why, "Kural: sat")
            if j + 1 < n:
                return close(j + 1, o[j + 1], txt)
            return dict(out, res=pct((c[j] / px - 1) * 100), why=txt + ", sonraki açılışta satılıyor", chg=dstr(df.index[j]))
    return dict(out, res=pct((c[-1] / px - 1) * 100), chg=dstr(df.index[-1]))


def placed(rows, slots=5):
    """Nur die Dip-Signale, zu denen der Bot eine Order legt (Besitzer, 31.12.2026: "was er nicht kauft, soll nicht im Tagebuch stehen"):
    höchstens slots Aktien zugleich, keine zweite Order in einer gehaltenen Aktie. Gerechnet wie alpaca_bot.run / buy_dip an einem Musterkonto
    aus den Zeilen selbst, nie am echten Konto (öffentliches Repo)."""
    out = []
    for day in sorted({r["day"] for r in rows}):
        new = sorted((r for r in rows if r["day"] == day), key=lambda r: r["rank"])
        held = set()
        for r in out:
            rule = not r["why"].startswith(("Stop", "Hedef"))                 # Regel-Verkauf: am Abend davor schon bekannt, der Platz ist frei
            gone = r["out_day"] and (r["out_day"] <= day or (rule and r["out_day"] == new[0]["next"]))
            soon = not r["out_day"] and "sonraki açılışta satılıyor" in r["why"] and r["chg"] <= day
            real = not (r["why"].startswith("Limite ucu ucuna") and r["day"] < "2026-12-30")       # TNGX am 30.12.: blieb ungefüllt
            if r["in_day"] and r["in_day"] <= day and real and not gone and not soon:
                held.add(r["sym"])
        free = slots - len(held)
        for r in new:
            if free > 0 and r["sym"] not in held:
                out.append(r)
                free -= 1
    return out


def stocks(root, prices=None):
    """prices(symbols, first day) → {Symbol: DataFrame}; Vorgabe Yahoo (nicht dividendenbereinigt, wie im Lab)."""
    rows, watch, last = {"dip": [], "brk": []}, None, ""
    for f in sorted(glob.glob(os.path.join(root, "dip", "*.json"))):
        with open(f, encoding="utf-8") as fh:
            x = json.load(fh)
        last = max(last, x["day"])
        for kind in rows:
            for k, s in enumerate(x.get(kind) or []):
                rows[kind].append({"day": x["day"], "next": x["next"], "rank": k + 1, "sym": s["sym"], "lim": s.get("limit"),
                                   "lvl": s.get("level"), "px": s.get("close"), "stop": s["stop"]})
        if "watch" in x:
            watch = {"day": x["day"], "rows": x["watch"]}
    allr = rows["dip"] + rows["brk"]
    if allr:
        first = pd.Timestamp(min(r["day"] for r in allr)) - pd.Timedelta(days=120)
        live = None if prices else running_day()
        data = prices(sorted({r["sym"] for r in allr}), first) if prices else yahoo(sorted({r["sym"] for r in allr}), first, live)
        for kind, rs in rows.items():
            for r in rs:
                df = data.get(r["sym"])
                r.update(follow(kind, r, df, live) if df is not None and len(df) else {"st": WAIT, "why": "Kurs yok", "chg": r["day"]})
                last = max(last, r["chg"])
        rows["dip"] = placed(rows["dip"])
    path, made = os.path.join(root, "journal", "stocks.json"), now_txt()
    old = load(path)
    out = {"v": 1, "made": made, "day": last, "watch": watch, **{k: stamp(rs, old.get(k), ("day", "sym"), made) for k, rs in rows.items()}}
    dump(out, path)
    return out


def running_day():
    """Heute, solange die US-Tageskerze noch läuft (ab 9:45 New York, wegen Yahoos Verzögerung), sonst None."""
    t = pd.Timestamp.now(tz="America/New_York").tz_localize(None)
    return t.normalize() if t.dayofweek < 5 and 585 <= t.hour * 60 + t.minute < 985 else None


def yahoo(symbols, first, live=None):
    """live: laufende Tageskerze mitnehmen (nur für die Tagebücher der Aktien)."""
    from btlab import data as D
    today = pd.Timestamp.now(tz="America/New_York").tz_localize(None)
    end = today.normalize() if today.hour * 60 + today.minute >= 985 else today.normalize() - pd.Timedelta(days=1)
    end = live if live is not None else end
    out, want = {}, [s.replace(".", "-") for s in symbols]
    for pause in (0, 5, 20):
        left = [s for s in want if s not in out]
        if not left:
            break
        time.sleep(pause)
        out.update(D.YahooSource(chunk=40).load(left, first, end))
    return {s.replace("-", "."): df[df.index <= end].dropna(subset=["Close"]) for s, df in out.items()}


# ================================================================ Krypto
def band_levels(c, n=20, k=2.0):
    """Schlusskurse, ab denen die morgige Kerze außerhalb der Bänder liegt (die Kerze selbst zählt im Schnitt mit)."""
    x = np.asarray(c, float)[-(n - 1):]
    q = (n - 1) / n
    d = k * math.sqrt(q * x.var() / (q * q - k * k * q / n))
    return x.mean() + d, x.mean() - d


def crypto_levels(data, key, now, busy=()):
    """Niveaus für den Schluss der laufenden Tageskerze → {Coin: (long, short, Hinweis)}. data endet mit der laufenden Kerze.
    busy: Coins, in denen die Regel gerade eine Position hat."""
    from btlab import strategies as stg
    out, far = {}, ""
    for t, df in data.items():
        f = df[df.index < now]                                               # nur fertige Kerzen
        c = f["Close"]
        if key == "boll":
            a, b = band_levels(c)
            note = "Bantlar açılıyor olmalı"
        elif key == "donchian":
            a, b = float(f["High"].tail(55).max()), float(f["Low"].tail(55).min())
            e = float(c.ewm(span=50, adjust=False).mean().iloc[-1])
            note = "50 günlük ortalama " + tr(e)
        else:
            ic = stg.ichimoku_tv(pd.concat([f, df[df.index >= now].iloc[:1]]))  # Wolke der laufenden Kerze steht seit 25 Tagen fest
            hi, lo = max(ic["spa"][-1], ic["spb"][-1]), min(ic["spa"][-1], ic["spb"][-1])
            a, b = hi * 1.015, lo * 0.985
            m = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
            note = "MACD şu an " + ("artı" if m.iloc[-1] > 0 else "eksi")
            up, dn = np.fmax(ic["spa"], ic["spb"])[-4:-1], np.fmin(ic["spa"], ic["spb"])[-4:-1]
            z = c.to_numpy(float)[-3:]                                       # schon länger außerhalb: erst nach der Rückkehr in die Wolke
            far = "altında" if (z < dn).all() else "üstünde" if (z > up).all() else ""
        out[t] = (a, b, note + (f"; fiyat zaten bulutun {far}, yeni sinyal için önce buluta dönmeli" if far and t not in busy else ""))
    return out


def tr(x):
    """Zahl in türkischer Schreibweise."""
    if x is None or not np.isfinite(x):
        return ""
    n = 0 if abs(x) >= 1000 else 2 if abs(x) >= 1 or x == 0 else 3 - math.floor(math.log10(abs(x)))
    s = f"{x:,.{n}f}"
    return s.replace(",", " ").replace(".", ",").replace(" ", ".")


def crypto(K, data, cfg, state, path):
    """K = kraken_bot. Schreibt Niveaus und Trades je Regel und die Tagesauswahl von Strong / Weak."""
    from okx_bot import stop_now
    now = data["BTC-USD"].index[-1]
    made, old = now_txt(), load(path)
    out = {"v": 1, "made": made, "day": dstr(now)}
    keep = K.S.ext.simulate
    for key, start in (("ichimoku", cfg["start"]), ("donchian", cfg["start"]), ("boll", cfg["start2"])):
        stops = {}

        def tap(G, i, sg, sd, tp1, tp2, ex, last=None, opp=None, trace=None):
            t = {} if trace is None else trace
            res = keep(G, i, sg, sd, tp1, tp2, ex, last=last, opp=opp, trace=t)
            if res is not None and res[0][-1][3] in ("Open", "End"):
                stops[(G.dates[i + 1], round(float(G.o[i + 1]), 8))] = float(stop_now(G, i, sg, res[1], t))
            return res

        K.S.ext.simulate = tap
        try:
            trades, _ = K.raw_trades(data, key)
        finally:
            K.S.ext.simulate = keep
        live, rows = {}, []
        for t in sorted(trades, key=lambda x: (x["_entry_ts"], x["ticker"])):
            coin, op = t["ticker"].split("-")[0], K.is_open(t)
            st = stops.get((t["_entry_ts"], round(float(t["entry_price"]), 8)))
            if op:
                live[t["ticker"]] = (t["side"], dstr(t["_entry_ts"]), st, t["_entry_ts"] < pd.Timestamp(start))
            if t["_entry_ts"] < pd.Timestamp(start):
                continue
            sgn = 1 if t["side"] == "Long" else -1
            res = sgn * (float(t["exit_price"]) / float(t["entry_price"]) - 1) * 100
            rows.append({"day": dstr(t["_entry_ts"]), "sym": coin, "side": t["side"], "in": r2(t["entry_price"], 4), "stop": r2(t["stop"], 4),
                         "st": OPEN if op else DONE, "out_day": None if op else dstr(t["_exit_ts"]),
                         "out": None if op else r2(t["exit_price"], 4),
                         "res": pct(res), "chg": dstr(now) if op else dstr(t["_exit_ts"])})
        tab = []
        for t, (a, b, note) in crypto_levels(data, key, now, live).items():
            s = live.get(t)
            txt = "Boşta" if s is None else f"{s[0]}, giriş {tag(s[1])}" + (" (test öncesi, bizde yok)" if s[3] else "")
            last = data[t][data[t].index < now]["Close"].iloc[-1]
            tab.append({"sym": t.split("-")[0], "last": r2(last, 4), "state": txt, "long": r2(a, 4), "short": r2(b, 4),
                        "stop": None if s is None else r2(s[2], 4), "note": note})
        out[key] = {"levels": tab, "rows": stamp(rows, old.get(key, {}).get("rows"), ("day", "sym"), made)}
    if state:
        out["rank"] = {"rows": stamp(rank_rows(state), old.get("rank", {}).get("rows"), ("day",), made)}
    elif "rank" in old:                                                       # Binance antwortet heute nicht: alten Stand behalten
        out["rank"] = old["rank"]
    dump(out, path)
    return out


def rank_rows(state):
    """Je Auswahltag eine Zeile: 4 long, 4 short, nach 7 Tagen verkauft. Ergebnis in % des dafür benutzten Geldes, mit Kosten und Funding."""
    import kraken_rank as KR
    days, keys, rows = state["days"], sorted(state["days"]), []
    for i, k in enumerate(keys):
        x, j = days[k], min(i + KR.HOLD, len(keys) - 1)
        end, r = days[keys[j]], 0.0
        for side, s in (("L", 1.0), ("S", -1.0)):
            for c in x[side]:
                p0, p1 = x["px"].get(c), end["px"].get(c)
                r += 0.5 / KR.K * (s * ((p1 / p0 - 1) if p0 and p1 else 0.0) - s * sum(days[q]["f"].get(c, 0.0) for q in keys[i + 1:j + 1]))
        full = j - i == KR.HOLD
        r = (r - KR.COST * (2 if full else 1)) * 100
        rows.append({"day": k, "L": [[c, r2(x["px"].get(c), 4)] for c in x["L"]], "S": [[c, r2(x["px"].get(c), 4)] for c in x["S"]],
                     "end": dstr(pd.Timestamp(k) + pd.Timedelta(days=KR.HOLD)), "st": DONE if full else OPEN, "res": pct(r) if j > i else None,
                     "chg": keys[j]})
    return rows


# ================================================================ Optionen: Call und Put vor Quartalszahlen verkaufen
DOLT = "https://www.dolthub.com/api/v1alpha1/post-no-preference/{}/master"
OPT = dict(px=20.0, dv=300.0, spr=0.20, iv=0.60, vix=20.0, top=5, fill=0.20)      # Regel vom 30.12.2026, nicht ändern, solange der Test läuft
PLAN, OUT = "Plan", "Elendi"


def dolt(db, sql, tries=4):
    import requests
    last = ""
    for k in range(tries):
        try:
            j = requests.get(DOLT.format(db), params={"q": sql}, timeout=120).json()
            if j.get("query_execution_status") in ("Success", "RowLimit"):
                return j.get("rows") or []
            last = str(j.get("query_execution_message", ""))[:80]
        except Exception as ex:
            last = type(ex).__name__
        time.sleep(4 * (k + 1))
    raise RuntimeError(f"DoltHub: {last}")


def sql_sym(s):
    if not s.replace(".", "").replace("-", "").isalnum():
        raise ValueError("symbol")
    return s


def chain(sym, day):
    x = dolt("options", "SELECT expiration, strike, call_put, bid, ask, vol FROM option_chain "
                        f"WHERE date='{dstr(day)}' AND act_symbol='{sql_sym(sym)}'")
    d = pd.DataFrame(x, columns=["expiration", "strike", "call_put", "bid", "ask", "vol"])
    d = pd.DataFrame({"exp": pd.to_datetime(d["expiration"]), "k": d["strike"].astype(float), "cp": d["call_put"].str[0] == "C",
                      "bid": pd.to_numeric(d["bid"]), "ask": pd.to_numeric(d["ask"]), "iv": pd.to_numeric(d["vol"])})
    return d.dropna(subset=["bid", "ask"])


def black(s, k, t, v, call):
    sd = max(v, 1e-4) * math.sqrt(max(t, 1e-6))
    d = (math.log(s / k) + 0.5 * sd * sd) / sd
    cdf = (lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2))))
    c = s * cdf(d) - k * cdf(d - sd)
    return c if call else c - s + k


def surface(d, s, day):
    """Volatilität je Laufzeit aus den Optionen aus dem Geld → [(Jahre, x = log(K/S)/√T, iv)]"""
    out = []
    for e, h in d.groupby("exp"):
        t = (e - pd.Timestamp(day)).days / 365.0
        m = (h["bid"] + h["ask"]) / 2
        h = h[(h["iv"] > 0.03) & (h["iv"] < 6) & (h["bid"] > 0) & (m > 0.02) & np.where(h["cp"], h["k"] >= s * 0.995, h["k"] <= s * 1.005)]
        if t > 0 and len(h) >= 4:
            a = h.groupby("k")["iv"].mean()
            out.append((t, np.log(a.index.to_numpy(float) / s) / math.sqrt(t), a.to_numpy(float)))
    return sorted(out, key=lambda z: z[0])


def iv_at(sf, s, k, t):
    x = math.log(k / s) / math.sqrt(max(t, 1e-4))
    v = [(q, float(np.interp(x, a, b))) for q, a, b in sf]
    if t <= v[0][0]:
        return v[0][1]
    for (t0, a), (t1, b) in zip(v, v[1:]):
        if t <= t1:
            w = (t - t0) / (t1 - t0)
            return math.sqrt(max(1e-6, (a * a * t0 * (1 - w) + b * b * t1 * w) / t))
    return v[-1][1]


def sell_plan(d, s, day, s1):
    """Welche Optionen verkauft werden → dict oder None: erster Verfall nach den Zahlen, Strikes gerade außerhalb der erwarteten Bewegung."""
    sf = surface(d, s, day)
    ex = sorted(e for e in d["exp"].unique() if pd.Timestamp(e) > pd.Timestamp(s1))
    if len(sf) < 2 or not ex:
        return None
    t1, t2 = sf[0][0], sf[1][0]
    i1, i2 = iv_at(sf, s, s, t1), iv_at(sf, s, s, t2)
    fw = max(0.0004, (i2 * i2 * t2 - i1 * i1 * t1) / (t2 - t1))
    em = s * math.sqrt(max(i1 * i1 * t1 - min(fw, i1 * i1) * (t1 - 1 / 365.0), 1e-6)) * 0.798
    h = d[d["exp"] == ex[0]]
    c, p = h[h["cp"] & (h["k"] >= s + em - 1e-6) & (h["ask"] > 0)], h[~h["cp"] & (h["k"] <= s - em + 1e-6) & (h["ask"] > 0)]
    if not len(c) or not len(p):
        return None
    c, p = c.loc[c["k"].idxmin()], p.loc[p["k"].idxmax()]
    mid, sp = (c.bid + c.ask + p.bid + p.ask) / 2, c.ask - c.bid + p.ask - p.bid
    if mid <= 0:
        return None
    return {"px": r2(s), "kc": float(c.k), "kp": float(p.k), "exp": dstr(ex[0]), "prem": r2(mid - OPT["fill"] * sp),
            "cost": round(OPT["fill"] * sp, 3), "em": round(em / s * 100, 1), "iv": round(i1 * 100, 1), "spr": round(sp / mid * 100, 1)}


def buy_back(d, s, day, r):
    """Rückkaufpreis beider Optionen am Schluss von day: echte Notierung (Mitte), sonst aus der Volatilität gerechnet; dazu die Kosten."""
    sf, e, tot = surface(d, s, day), pd.Timestamp(r["exp"]), 0.0
    for k, call in ((r["kc"], True), (r["kp"], False)):
        h = d[(d["exp"] == e) & (d["cp"] == call) & (d["k"] == k) & (d["ask"] > 0)]
        if len(h):
            tot += float((h["bid"] + h["ask"]).iloc[0]) / 2
        elif sf:
            t = (e - pd.Timestamp(day)).days / 365.0
            tot += black(s, k, t, iv_at(sf, s, k, t), call)
        else:
            return None
    return tot + r["cost"]


def sessions(a, b):
    """Börsentage der NYSE für die Zukunft (Regelfeiertage); die Vergangenheit kommt aus den SPY-Kerzen."""
    from btlab.public import _holidays
    d = pd.bdate_range(a, b)
    return d[~d.isin(_holidays(d[0].year, d[-1].year))]


def options(root, first=None, today=None, prices=None):
    """Alle fertigen Tage nachtragen und die Kandidaten des nächsten Börsentags planen. first / today nur für Tests."""
    from concurrent.futures import ThreadPoolExecutor
    prices = prices or yahoo
    path = os.path.join(root, "journal", "options.json")
    st = load(path) or {"rows": []}
    before = json.loads(json.dumps(st["rows"]))
    now = pd.Timestamp(today) if today else pd.Timestamp.now(tz="America/New_York").tz_localize(None).normalize()
    base = prices(["SPY", "^VIX"], now - pd.Timedelta(days=40))
    cal, vix = base["SPY"].index[base["SPY"].index <= now], base["^VIX"]["Close"]
    last = next((d for d in reversed(cal[-5:]) if len(chain("MU", d)) > 20), None)       # letzter Tag, den DoltHub schon hat
    if last is None:
        raise RuntimeError("DoltHub has no option prices for the last five days")
    if st.get("day") == dstr(last):                                               # dieser Tag ist schon fertig, der Plan für morgen auch
        return st
    done = pd.Timestamp(st.get("day") or first or cal[cal < last][-1])
    todo = [d for d in cal if done < d <= last]
    ses = list(cal[cal <= last]) + [d for d in sessions(last + pd.Timedelta(days=1), last + pd.Timedelta(days=12))]
    nxt = (lambda d: next(x for x in ses if x > d))
    rows = {(r["sym"], r["date"]): r for r in st["rows"]}

    def events(d):
        out = []
        for day, word in ((d, "After"), (nxt(d), "Before")):
            for x in dolt("earnings", f"SELECT act_symbol, `when` FROM earnings_calendar WHERE date='{dstr(day)}'"):
                if str(x.get("when") or "").startswith(word):
                    out.append((x["act_symbol"], dstr(day), word))
        return out

    evs = {d: events(d) for d in todo + [nxt(last)]}
    syms = sorted({e[0] for v in evs.values() for e in v if e[0].isalpha()} | {r["sym"] for r in rows.values() if r["st"] == OPEN})
    px = prices(syms, now - pd.Timedelta(days=60)) if syms else {}

    def look(job):
        kind, d, sym, key = job
        try:
            return job, chain(sym, d if kind != "plan" else last)
        except Exception:
            return job, None

    jobs = []
    for d, ev in evs.items():
        kind, ref = ("sell", d) if d in todo else ("plan", last)
        for sym, date, word in ev:
            f = px.get(sym)
            f = f[f.index <= ref].tail(21) if f is not None else []
            if len(f) < 15 or f.index[-1] != ref or f["Close"].iloc[-1] < OPT["px"] or (f["Close"] * f["Volume"]).mean() < OPT["dv"] * 1e6:
                continue
            jobs.append((kind, d, sym, (sym, date, word)))
    with ThreadPoolExecutor(5) as ex:
        got = list(ex.map(look, jobs))
    lost = 0
    for (kind, d, sym, (_, date, word)), ch in got:
        if ch is None:
            lost += 1
            continue
        ref = last if kind == "plan" else d
        s, v = float(px[sym]["Close"][ref]), float(vix.asof(ref))
        s1 = nxt(d)
        p = sell_plan(ch, s, ref, s1) if len(ch) else None
        old = rows.get((sym, date))
        ok = p is not None and p["iv"] >= OPT["iv"] * 100 and p["spr"] <= OPT["spr"] * 100
        if not ok:
            if old and old["st"] == PLAN:
                why = "Fiyat bulunamadı" if p is None else "Oynaklık düşük" if p["iv"] < OPT["iv"] * 100 else "Alış-satış farkı büyük"
                old.update(st=OUT, why=why, chg=dstr(ref))
            continue
        rows[sym, date] = dict({"seq": old["seq"]} if old else {}, **p, sym=sym, date=date, when="Kapanıştan sonra" if word == "After" else "Açılıştan önce", s0=dstr(d),
                               s1=dstr(s1), vix=round(v, 1), rule=bool(v >= OPT["vix"]), st=PLAN if kind == "plan" else OPEN, out=None,
                               res=None, why="", chg=dstr(ref))
    due = [r for r in rows.values() if r["st"] == OPEN and pd.Timestamp(r["s1"]) <= last]
    with ThreadPoolExecutor(5) as ex:
        got = list(ex.map(look, [("back", pd.Timestamp(r["s1"]), r["sym"], (r["sym"], r["date"])) for r in due]))
    for (_, d, sym, key), ch in got:
        r, f = rows[key], px.get(sym)
        s = float(f["Close"].get(d, np.nan)) if f is not None else np.nan
        b = buy_back(ch, s, d, r) if ch is not None and len(ch) and np.isfinite(s) else None
        if b is not None:
            r.update(st=DONE, out=r2(b), move=round((s / r["px"] - 1) * 100, 1), res=pct((r["prem"] - b) / r["px"] * 100), chg=dstr(d))
        elif (last - d).days > 7:
            r.update(st=OUT, why="Geri alış fiyatı bulunamadı", chg=dstr(last))
    for r in rows.values():                                                       # Plan, dessen Tag vorbei ist, ohne neue Daten
        if r["st"] == PLAN and pd.Timestamp(r["s0"]) <= last:
            r.update(st=OUT, why="Bilanço tarihi değişti", chg=dstr(last))
    out, top = list(rows.values()), max([r.get("seq", 0) for r in rows.values()] or [0])
    for r in sorted((r for r in out if "seq" not in r), key=lambda r: (r["s0"], r["iv"], r["sym"])):      # feste Reihenfolge für das Sheet
        top += 1
        r["seq"] = top
    out.sort(key=lambda r: (r["s0"], -r["iv"], r["sym"]))
    for d in {r["s0"] for r in out}:                                              # höchstens 5 am Tag, höchste Volatilität zuerst
        for k, r in enumerate([r for r in out if r["s0"] == d and r["st"] != OUT]):
            r["rank"] = k + 1
    made = now_txt()
    st = {"v": 1, "made": made, "day": dstr(last), "vix": round(float(vix.asof(last)), 1), "next": dstr(nxt(last)), "lost": lost,
          "rows": stamp(out, before, ("sym", "date"), made)}
    dump(st, path)
    return st


# ================================================================ Sheet "Strateji günlükleri"
def _d(x):
    return {"date": x} if x else None


def _p(x):
    return None if x is None else round(x / 100, 6)


def _coins(xs):
    return " · ".join(f"{c} {tr(p)}" for c, p in xs)


# Reiter → (Datei, Schlüssel, erste Zeile der Aufzeichnungen, Zellen einer Zeile). Spalten rechts davon (Dip: M–R Haber) füllt die Claude-Aufgabe.
TABS = {
    "Dip": ("stocks", "dip", 5, lambda r: [
        _d(r["day"]), r["sym"], r["st"], r["lim"], r["stop"], r.get("in"), _p(r.get("res")), r["rank"], _d(r["next"]), _d(r.get("out_day")),
        r.get("out"), r.get("why") or None]),
    "Breakout": ("stocks", "brk", 19, lambda r: [
        _d(r["day"]), r["sym"], r["st"], r["lvl"], r["stop"], r.get("in"), _p(r.get("res")), r["rank"], r["px"], _d(r["next"]),
        _d(r.get("out_day")), r.get("out"), r.get("why") or None]),
    "Güçlü-zayıf": ("crypto", "rank", 5, lambda r: [_d(r["day"]), r["st"], _p(r["res"]), _coins(r["L"]), _coins(r["S"]), _d(r["end"])]),
    "Opsiyon": ("options", None, 6, lambda r: [
        _d(r["s0"]), r["sym"], r["st"], r["kc"], r["kp"], r["prem"], _p(r.get("res")), "Evet" if r["rule"] else "Hayır", r["vix"], r["px"],
        _d(r["date"]), r["when"], _d(r["exp"]), _p(r["em"]), _p(r["iv"]), r.get("out"), _p(r.get("move")), r.get("why") or None]),
}
for _n, _k in (("Ichimoku", "ichimoku"), ("Donchian", "donchian"), ("Bollinger", "boll")):
    TABS[_n] = ("crypto", _k, 13, lambda r: [
        _d(r["day"]), r["sym"], r["st"], r["side"], r["in"], r["stop"], _p(r["res"]), _d(r["out_day"]), r["out"]])
ORDER = ["Dip", "Breakout", "Ichimoku", "Donchian", "Bollinger", "Güçlü-zayıf", "Opsiyon"]            # Zeilen 5 … 11 im Reiter "Özet"


def edits(files, have, since):
    """Änderungen für das Sheet → Liste von applyEdits-Schritten. files: {"stocks": …, "crypto": …, "options": …} (fehlende auslassen),
    have: {Reiter: Zahl der Aufzeichnungen im Sheet}, since: {Reiter: "made" der zuletzt eingetragenen Datei}. Neueste Zeile steht oben."""
    out, info = [], {}
    put = (lambda sheet, cell, rows: out.append({"kind": "writeCells", "sheet": sheet, "topLeft": cell, "rows": rows}))
    for k, name in enumerate(ORDER):
        f, key, first, cells = TABS[name]
        x = files.get(f) or {}
        part = x.get(key) if key else x.get("rows")
        if part is None or x.get("made", "") <= str(since.get(name) or ""):
            continue
        rows = part if isinstance(part, list) else part["rows"]
        if f == "options":
            rows = sorted(rows, key=lambda r: -r["seq"])
        elif f == "stocks":
            rows = sorted(sorted(rows, key=lambda r: r["rank"]), key=lambda r: r["day"], reverse=True)
        else:
            rows = rows[::-1]
        new = len(rows) - int(have.get(name) or 0)
        if new < 0:
            raise SystemExit(f"{name}: the sheet has more rows than the file")
        if new:
            out.append({"kind": "insertRows", "sheet": name, "besideRow": first, "side": "above", "count": new})
        i = 0
        while i < len(rows):                                                  # zusammenhängende geänderte Zeilen als ein Block
            j = i
            while j < len(rows) and (j < new or rows[j]["upd"] > str(since.get(name) or "")):
                j += 1
            if j > i:
                put(name, f"A{first + i}", [cells(r) for r in rows[i:j]])
            i = max(j, i + 1)
        if name == "Breakout" and x.get("watch"):
            w = [[r["sym"], r["close"], r["level"], _p(r["away"])] for r in x["watch"]["rows"][:10]]
            put(name, "B3", [[_d(x["watch"]["day"])]])
            put(name, "A6", w + [[None] * 4] * (10 - len(w)))
        if isinstance(part, dict) and "levels" in part:
            put(name, "B3", [[_d(x["day"])]])
            cols = ("sym", "last", "long", "short", "stop", "state", "note")
            put(name, "A6", [[r[c] for c in cols] for r in part["levels"]])
        if f == "options":
            put(name, "B3", [[_d(x["day"]), "VIX", x["vix"], "İşlem var" if x["vix"] >= OPT["vix"] else "VIX 20'nin altında, işlem yok"]])
        put("Özet", f"I{5 + k}", [[_d(x["day"]), "'" + x["made"]]])
        info[name] = {"new": new, "newest": [r.get("sym") or r["day"] for r in rows[:new]][:12]}
    return {"edits": out, "info": info}


def main(argv=None):
    a = argv or sys.argv[1:]
    if len(a) >= 2 and a[0] == "stocks":
        x = stocks(a[1])
        print(f"Journal stocks {x['day']}: dip {len(x['dip'])}, breakout {len(x['brk'])}, watch list {len((x['watch'] or {}).get('rows', []))}")
    elif len(a) >= 2 and a[0] == "options":
        x = options(a[1], *a[2:4])
        print(f"Journal options {x['day']}: {len(x['rows'])} rows, VIX {x['vix']}, not answered {x.get('lost', 0)}")
    elif len(a) == 4 and a[0] == "edits":                                          # edits ORDNER '{"Dip": 11}' '{"Dip": "2026-…Z"}'
        names = ("stocks", "options", "crypto")
        print(json.dumps(edits({k: load(os.path.join(a[1], k + ".json")) for k in names}, json.loads(a[2]), json.loads(a[3])),
                         ensure_ascii=False, separators=(",", ":")))
    else:
        sys.exit(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
