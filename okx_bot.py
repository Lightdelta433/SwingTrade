"""
========================================================================
 PULSE → OKX BOT  (okx_bot.py)  —  v1.2 · nur Demo (Spielgeld)
========================================================================
Handelt die beiden Krypto-Regeln aus dem Backtest Lab auf einem Demo-Konto
von OKX Europe (X-Perps auf BTC, ETH, SOL, XRP, long und short; ein Coin,
den die Demo nicht führt — Ende 2026 SOL —, wird ausgelassen):

  ichimoku  nur Ichimoku-Wolke   · Kasse 1 = halbes Demo-Guthaben
  donchian  nur Donchian ATR     · Kasse 2 = halbes Demo-Guthaben

Signale, Größen und Stops kommen aus kraken_bot.py (dieselben Funktionen
wie im Lab, Tageskerzen der Kraken-Perpetuals). Jeder Lauf nach 00:00 UTC:

  1. Regel ist ausgestiegen        → Position zum Markt schließen
  2. Stop ist nachgezogen          → Stop-Order bei OKX nachziehen
  3. neues Signal von heute        → Marktorder mit angehängtem Stop

Kein eigener Speicher: die offene Stop-Order bei OKX IST der Zustand. Ihr
Name (algoClOrdId) sagt Regel, Coin, Einstiegstag und Richtung; ist sie
weg, wurde der Stop ausgelöst und die Position wird nicht neu eröffnet.
Gegenläufige Signale beider Regeln gehen, weil das Konto Long und Short
getrennt führt (long_short_mode).

NUR DEMO: jede Anfrage trägt x-simulated-trading: 1. Ein echter Schlüssel
wird von OKX damit abgelehnt. Kein Hebel: alle Positionen zusammen höchstens
so groß wie das Demo-Guthaben.

  python okx_bot.py check   Verbindung prüfen, ändert nichts
  python okx_bot.py test    dazu eine kleinste Demo-Order hin und zurück
  python okx_bot.py run     täglicher Lauf
"""
import base64
import hashlib
import hmac
import json
import math
import os
import re
import sys
import time
from datetime import datetime, timezone
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import kraken_bot as K                  # noqa: E402

BOT_VERSION = "1.2"
API = "https://eea.okx.com"             # OKX Europe; my.okx.com ist nur die Webseite
RULES = {"I": "ichimoku", "D": "donchian"}
NAMES = {"I": "Ichimoku", "D": "Donchian"}
LEVER = 3                               # nur für die Sicherheitsleistung; investiert wird höchstens das Guthaben selbst
FULL = 0.97                             # Rest für Gebühren
LATE = 8                                # Stunden nach 00:00 UTC, danach kein Einstieg mehr (Kurs zu weit vom Signal weg)
TAG = re.compile(r"^p([ID])([A-Z]{2,6})(\d{6})([LS])$")

HELP = {                                # häufige Antworten von OKX in Klartext
    "50101": "this is not a demo key — create it under Demo Trading",
    "50105": "the passphrase is wrong (OKX_DEMO_PASSPHRASE)",
    "50110": "the key is tied to an IP address — create it without one",
    "50111": "the key is wrong (OKX_DEMO_KEY)",
    "50113": "the secret is wrong (OKX_DEMO_SECRET)",
    "50119": "OKX Europe does not know this key (OKX_DEMO_KEY) — it must come from my.okx.com, Demo Trading",
    "50120": "the key may only read — create it with the permission Trade",
    "50124": "the key may not trade these contracts — create a new demo key with Trade and the market Expiry ticked",
    "51008": "not enough demo money in the settlement currency",
    "51010": "the demo account is in Spot mode — switch it to Futures mode in the trading settings",
}


class BotError(RuntimeError):
    pass


class OkxError(BotError):
    def __init__(self, code, msg, path=""):
        self.code = str(code)
        what = HELP.get(self.code) or str(msg)[:160] or "no text"
        super().__init__(f"OKX {self.code}: {what} ({path.split('?')[0].rsplit('/', 1)[-1]})")


# ================================================================ Verbindung
def sign(secret, stamp, method, path, body=""):
    mac = hmac.new(secret.encode(), (stamp + method + path + body).encode(), hashlib.sha256)
    return base64.b64encode(mac.digest()).decode()


class Okx:
    def __init__(self, key="", secret="", phrase=""):
        self.key, self.secret, self.phrase = key, secret, phrase

    def req(self, method, path, params=None, body=None, private=True):
        """→ data-Liste. Lesen wird wiederholt, eine Order nie (siehe Desk.market)."""
        import requests
        from urllib.parse import urlencode
        p = path + ("?" + urlencode(params) if params else "")
        b = json.dumps(body, separators=(",", ":")) if body is not None else ""
        last = "no answer"
        for k in range(4 if method == "GET" else 1):
            if k:
                time.sleep(2 * k)
            head = {"x-simulated-trading": "1", "Content-Type": "application/json", "User-Agent": "pulse-paper-bot"}
            if private:
                st = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
                head.update({"OK-ACCESS-KEY": self.key, "OK-ACCESS-SIGN": sign(self.secret, st, method, p, b),
                             "OK-ACCESS-TIMESTAMP": st, "OK-ACCESS-PASSPHRASE": self.phrase})
            try:
                r = requests.request(method, API + p, data=b or None, headers=head, timeout=30)
                j = r.json()
            except ValueError:
                last = f"HTTP {r.status_code}"
                continue
            except Exception as ex:
                last = type(ex).__name__
                continue
            if str(j.get("code")) == "0":
                return j.get("data") or []
            d = (j.get("data") or [{}])[0] if isinstance(j.get("data"), list) else {}
            code, msg = d.get("sCode") or j.get("code"), d.get("sMsg") or j.get("msg")
            if str(code) in ("50001", "50004", "50011", "50013", "50026", "50061") and method == "GET":
                last = f"code {code}"
                continue
            raise OkxError(code, msg, p)
        raise OkxError("no answer", last, p)

    def get(self, path, private=True, **params):
        return self.req("GET", path, params={k: v for k, v in params.items() if v is not None}, private=private)

    def post(self, path, body):
        return self.req("POST", path, body=body)


# ================================================================ Konto
def num(x, d=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return d


def contracts(api, private=True, seen=None):
    """X-Perp je Coin → {coin: Instrument}. Die Demo führt eigene Kennungen, deshalb nie fest eintragen. seen: alle X-Perps."""
    path = "/api/v5/account/instruments" if private else "/api/v5/public/instruments"
    rows = api.get(path, private=private, instType="FUTURES")
    out = {}
    if seen is not None:
        seen += [f"{x.get('instId')} ({x.get('state')})" for x in rows if x.get("ruleType") == "xperp" or "XPERP" in str(x.get("instId"))]
    for t in K.COINS:
        c = t.split("-")[0]
        g = [x for x in rows if x.get("ruleType") == "xperp" and x.get("ctValCcy") == c and x.get("state", "live") == "live"
             and str(x.get("instId", "")).startswith(c + "-USD")]
        if g:
            out[c] = max(g, key=lambda x: num(x.get("expTime")))
    return out


def prepare(api, log, change=False):
    """Kontoeinstellungen: Futures-Modus, Long / Short getrennt. change=True stellt sie um, wenn nichts offen ist."""
    cf = (api.get("/api/v5/account/config") or [{}])[0]
    if str(cf.get("acctLv")) == "1":
        if not change:
            raise OkxError("51010", "", "/config")
        api.post("/api/v5/account/set-account-level", {"acctLv": "2"})
        log.append("Demo account switched to Futures mode.")
        cf["acctLv"] = "2"
    if str(cf.get("acctLv")) == "4":
        raise BotError("The demo account is in Portfolio margin mode — switch it to Futures mode in the trading settings.")
    if cf.get("posMode") != "long_short_mode":
        if not change:
            log.append("Position mode: one-way — the bot switches it to long / short on its first run.")
        else:
            api.post("/api/v5/account/set-position-mode", {"posMode": "long_short_mode"})
            log.append("Position mode set to long / short.")
    return cf


def money(api, cf, log=None):
    """Demo-Guthaben in USD, das als Sicherheit zählt: Futures-Modus = Abrechnungswährung, sonst das ganze Konto."""
    b = (api.get("/api/v5/account/balance") or [{}])[0]
    if str(cf.get("acctLv")) == "3":
        return num(b.get("adjEq")) or num(b.get("totalEq"))
    by = {x.get("ccy"): num(x.get("eqUsd")) for x in b.get("details") or []}
    s = cf.get("settleCcy") or "USD"
    if by.get(s, 0.0) < 100 and log is not None:
        better = [c for c in (cf.get("settleCcyList") or ["USDC", "USD"]) if by.get(c, 0.0) >= 100]
        tip = f" — set USD-M settlement currency to {better[0]}." if better else "."
        log.append(f"The settlement currency {s} holds no demo money" + tip)
    return by.get(s, 0.0)


def settle(api, cf, log):
    """Abrechnungswährung auf die Währung stellen, in der das Demo-Geld liegt (geht nur ohne offene Positionen)."""
    b = (api.get("/api/v5/account/balance") or [{}])[0]
    by = {x.get("ccy"): num(x.get("eqUsd")) for x in b.get("details") or []}
    s, can = cf.get("settleCcy"), [c for c in cf.get("settleCcyList") or [] if by.get(c, 0.0) >= 100]
    if str(cf.get("acctLv")) == "2" and s and by.get(s, 0.0) < 100 and can:
        c = max(can, key=lambda x: by[x])
        api.post("/api/v5/account/set-settle-currency", {"settleCcy": c})
        log.append(f"Settlement currency set to {c}.")
        cf["settleCcy"] = c


def positions(api, ins):
    """{(coin, 'long' | 'short'): Kontrakte}"""
    ids = {x["instId"]: c for c, x in ins.items()}
    out = {}
    for p in api.get("/api/v5/account/positions", instType="FUTURES"):
        if p.get("instId") in ids and num(p.get("pos")):
            out[(ids[p["instId"]], p.get("posSide"))] = abs(num(p["pos"]))
    return out


def stops(api, ins):
    """Offene Stop-Orders des Bots → {Name: {...}}"""
    ids = {x["instId"]: c for c, x in ins.items()}
    out, after = {}, None
    for _ in range(20):
        rows = api.get("/api/v5/trade/orders-algo-pending", ordType="conditional", instType="FUTURES", after=after)
        for a in rows:
            m = TAG.match(str(a.get("algoClOrdId") or ""))
            if m and a.get("instId") in ids:
                out[m.group(0)] = {"rule": m.group(1), "coin": m.group(2), "side": "long" if m.group(4) == "L" else "short",
                                   "sz": num(a.get("sz")), "sl": num(a.get("slTriggerPx")), "id": a.get("algoId"), "inst": a["instId"]}
        if len(rows) < 100:
            break
        after = rows[-1]["algoId"]
    return out


def fmt(x, step, up=False):
    """Auf die Schrittweite runden, als Text ohne Exponent."""
    d = Decimal(str(step))
    n = (Decimal(repr(float(x))) / d).to_integral_value(ROUND_CEILING if up else ROUND_FLOOR) * d
    return format(n.quantize(d) if n else Decimal(0), "f")


# ================================================================ Orders
class Desk:
    def __init__(self, api, ins, log):
        self.api, self.ins, self.log, self.bad = api, ins, log, 0

    def order(self, coin, oid):
        """Order mit diesem Namen oder None."""
        try:
            return (self.api.get("/api/v5/trade/order", instId=self.ins[coin]["instId"], clOrdId=oid) or [None])[0]
        except OkxError as ex:
            if ex.code in ("51603", "51001", "51503", "51000"):
                return None
            raise

    def market(self, coin, side, sz, oid, opening, stop=None, tag=None):
        """Marktorder, genau einmal: gibt es den Namen schon, wird nichts gesendet. → ausgeführte Order."""
        o = self.order(coin, oid)
        if o is None or (o.get("state") == "canceled" and not num(o.get("accFillSz"))):
            x = self.ins[coin]
            body = {"instId": x["instId"], "tdMode": "cross", "side": "buy" if (side == "long") == opening else "sell", "posSide": side,
                    "ordType": "market", "sz": fmt(sz, x["lotSz"]), "clOrdId": oid}
            if stop is not None:
                body["attachAlgoOrds"] = [{"attachAlgoClOrdId": tag, "slTriggerPx": stop, "slOrdPx": "-1", "slTriggerPxType": "last"}]
            try:
                self.api.post("/api/v5/trade/order", body)
            except OkxError as ex:
                if ex.code not in ("no answer", "50001", "50004", "50013", "50026", "51016"):
                    raise                         # klare Ablehnung; sonst kann die Order trotzdem angekommen sein → nachsehen
        for k in range(8):
            o = self.order(coin, oid)
            if o is not None and o.get("state") in ("filled", "canceled"):
                break
            time.sleep(PAUSE)
        if o is None or not num(o.get("accFillSz")):
            raise OkxError("not filled", f"{coin} {side}", "/order")
        return o

    def cancel(self, h):
        try:
            self.api.post("/api/v5/trade/cancel-algos", [{"instId": h["inst"], "algoId": h["id"]}])
        except OkxError as ex:
            if ex.code not in ("51400", "51401", "51402", "51410", "51603", "51503"):     # schon weg
                raise

    def close(self, name, h, pos):
        """Position dieser Regel schließen, danach ihre Stop-Order löschen."""
        have = pos.get((h["coin"], h["side"]), 0.0)
        sz = min(h["sz"], have)
        if sz > 0:
            self.market(h["coin"], h["side"], sz, "x" + name[1:], False)
            pos[(h["coin"], h["side"])] = have - sz
        self.cancel(h)

    def protect(self, name, coin, side, sz, stop):
        """Nach dem Einstieg: hängt der Stop? Sonst einzeln nachreichen."""
        for k in range(6):
            h = stops(self.api, self.ins).get(name)
            if h:
                return h
            time.sleep(PAUSE)
        x = self.ins[coin]
        self.api.post("/api/v5/trade/order-algo", {
            "instId": x["instId"], "tdMode": "cross", "side": "sell" if side == "long" else "buy", "posSide": side,
            "ordType": "conditional", "sz": fmt(sz, x["lotSz"]), "algoClOrdId": name,
            "slTriggerPx": stop, "slOrdPx": "-1", "slTriggerPxType": "last"})
        h = stops(self.api, self.ins).get(name)
        if not h:
            raise BotError(f"{coin} {side}: the stop order is missing at OKX")
        return h

    def move(self, h, stop):
        self.api.post("/api/v5/trade/amend-algos", {"instId": h["inst"], "algoId": h["id"], "newSlTriggerPx": stop})

    def last(self, coin):
        t = (self.api.get("/api/v5/market/ticker", private=False, instId=self.ins[coin]["instId"]) or [{}])[0]
        v = num(t.get("last"))
        if not v:
            raise BotError(f"No price for {coin} at OKX")
        return v


PAUSE = 1.0


# ================================================================ Regeln aus dem Lab
def lab(data, start, fund=None):
    """Offene Trades beider Regeln am letzten Tag → {Name: coin, side, rule, day, w (Anteil der Kasse), stop (heute gültig)}"""
    out, keep = {}, K.S.ext.simulate
    for r, rule in RULES.items():
        path = {}

        def tap(G, i, sg, sd, tp1, tp2, ex, last=None, opp=None, trace=None):
            tr = {} if trace is None else trace
            res = keep(G, i, sg, sd, tp1, tp2, ex, last=last, opp=opp, trace=tr)
            if res is not None and res[0][-1][3] in ("Open", "End"):
                path[(G.dates[i + 1], float(G.o[i + 1]), bool(sg["long"]))] = stop_now(G, i, sg, res[1], tr)
            return res

        K.S.ext.simulate = tap
        try:
            trades, sz = K.raw_trades(data, rule)
        finally:
            K.S.ext.simulate = keep
        days = [d for d in data["BTC-USD"].index if d >= pd.Timestamp(start)]
        if not days:
            continue
        _, op, _, _ = K.account([t for t in trades if t["_entry_ts"] >= days[0]], days, sz, fund)
        for o in op:
            t = o["t"]
            c, lng = t["ticker"].split("-")[0], t["side"] == "Long"
            st = path.get((t["_entry_ts"], float(t["entry_price"]), lng))
            if st is None or not np.isfinite(st):
                raise BotError(f"No stop level for {c} ({rule})")
            out[f"p{r}{c}{t['_entry_ts']:%y%m%d}{'L' if lng else 'S'}"] = {
                "rule": r, "coin": c, "side": "long" if lng else "short", "day": t["_entry_ts"], "w": o["w"], "stop": float(st)}
    return out


def stop_now(G, i, sg, j, tr):
    """Stop, der am Tag j gilt. Wolke: nur die Stop-Order selbst (trace zeigt dort auch die Schlusskurs-Grenze)."""
    if G.key != "cloud_bo":
        return tr["stops"][-1][1]
    lng = bool(sg["long"])
    st = float(sg["stop"])
    for k in range(i + 2, j + 1):
        v = G.cloud_stop(k - 1, lng, 2)
        if v == v:
            st = max(st, v) if lng else min(st, v)
    return st


# ================================================================ Lauf
def run(api, want, cfg, now, stop_buys=False, day=None):
    """→ (Protokoll, Fehlerzahl). want = lab(...) für den laufenden Tag. cfg["share"] = {"I": %, "D": %} des Demo-Guthabens
    (Nutzerkonten, users_bot.py); ohne share bekommt jede Regel die Hälfte, höchstens box_max (Bot des Besitzers)."""
    log = []
    ins = contracts(api)
    miss = [t.split("-")[0] for t in K.COINS if t.split("-")[0] not in ins]
    if len(miss) == len(K.COINS):
        raise OkxError("50124", "", "/instruments")
    if miss:
        log.append("Not offered in the demo: " + ", ".join(miss))
    held = stops(api, ins)
    pos = positions(api, ins)
    cf = prepare(api, log, change=not held and not pos)
    if not held and not pos:
        settle(api, cf, log)
    elif cf.get("posMode") != "long_short_mode":
        raise BotError("The account is in one-way mode and something is open — close it, the bot then switches to long / short.")
    desk = Desk(api, ins, log)
    cnt = {"closed": 0, "moved": 0, "opened": 0}

    def safe(what, fn):
        try:
            return fn()
        except OkxError as ex:
            desk.bad += 1
            log.append(f"{what}: {ex}")

    # 1. Ausstiege
    for name, h in sorted(held.items()):
        if name not in want and safe(f"Close {h['coin']}", lambda: desk.close(name, h, pos) or True):
            cnt["closed"] += 1
    held = {n: h for n, h in held.items() if n in want}

    # 2. Stops nachziehen, nur zugunsten der Position
    for name, h in sorted(held.items()):
        w, tick = want[name], ins[h["coin"]]["tickSz"]
        new = fmt(w["stop"], tick, up=h["side"] == "short")
        if (float(new) - h["sl"]) * (1 if h["side"] == "long" else -1) < float(tick) * 0.5:
            continue
        px = desk.last(h["coin"])
        if (px <= float(new)) if h["side"] == "long" else (px >= float(new)):      # Kurs ist schon jenseits des neuen Stops
            if safe(f"Close {h['coin']}", lambda: desk.close(name, h, pos) or True):
                cnt["closed"] += 1
        elif safe(f"Stop {h['coin']}", lambda: desk.move(h, new) or True):
            cnt["moved"] += 1

    # 3. Einstiege, nur für Signale von heute
    day = pd.Timestamp(day or now.date())
    fresh = {n: w for n, w in want.items() if w["day"] == day and n not in held and w["coin"] in ins}
    if fresh and (stop_buys or now.hour >= LATE):
        why = "new entries are switched off (OKX_STOP)" if stop_buys else "too late in the day"
        log.append(f"{len(fresh)} new signal(s) not traded: {why}")
        fresh = {}
    share = cfg.get("share")
    if share is not None:
        fresh = {n: w for n, w in fresh.items() if num(share.get(w["rule"])) > 0}
    if fresh:
        eq = money(api, cf, log)
        box = {r: min(float(cfg["box_max"]), eq / 2.0) if share is None else eq * min(100.0, num(share.get(r))) / 100.0 for r in RULES}
        val = {c: desk.last(c) * num(x["ctVal"]) for c, x in ins.items()}
        used = sum(q * val[c] for (c, _), q in pos.items())
        for name, w in sorted(fresh.items()):
            if safe(f"Open {w['coin']}", lambda: enter(desk, name, w, box[w["rule"]], eq, used, val)):
                cnt["opened"] += 1
                pos = positions(api, ins)
                used = sum(q * val[c] for (c, _), q in pos.items())

    # 4. Kontrolle: jede Position braucht ihren Stop
    held, pos = stops(api, ins), positions(api, ins)
    for k in sorted(set(pos) | {(h["coin"], h["side"]) for h in held.values()}):
        s = sum(h["sz"] for h in held.values() if (h["coin"], h["side"]) == k)
        if abs(s - pos.get(k, 0.0)) > 1e-9:
            log.append(f"Look at {k[0]} {k[1]}: position and stop orders do not match")
            desk.bad += 1
    gone = [n for n, w in want.items() if n not in held and w["day"] < day and w["coin"] in ins]
    rep = {"open": held, "gone": len(gone), **cnt}
    return log, desk.bad, rep


def enter(desk, name, w, box, eq, used, val):
    c, side, x = w["coin"], w["side"], desk.ins[w["coin"]]
    if desk.order(c, "e" + name[1:]) is not None:
        return False                              # heute schon gehandelt (Stop kam danach) → nicht noch einmal
    px = val[c] / num(x["ctVal"])
    stop = fmt(w["stop"], x["tickSz"], up=side == "short")
    if (px <= float(stop)) if side == "long" else (px >= float(stop)):
        desk.log.append(f"{c} {side}: price is already beyond the stop, no entry")
        return False
    usd = min(w["w"] * box, eq * FULL - used)
    lot = num(x["lotSz"], 1.0)
    n = math.floor(usd / val[c] / lot + 1e-9) * lot
    n = min(n, num(x.get("maxMktSz"), 1e18) or 1e18)
    if n < num(x["minSz"]):
        desk.log.append(f"{c} {side}: not enough demo money for the smallest order")
        return False
    try:
        desk.api.post("/api/v5/account/set-leverage", {"instId": x["instId"], "lever": str(LEVER), "mgnMode": "cross"})
    except OkxError as ex:
        desk.log.append(f"{c}: leverage setting unchanged ({ex.code})")
    o = desk.market(c, side, n, "e" + name[1:], True, stop=stop, tag=name)
    desk.protect(name, c, side, num(o["accFillSz"]), stop)
    return True


# ================================================================ Prüfen
def probe(api, log):
    """Kleinste Demo-Order: öffnen mit Stop, Stop verschieben, schließen."""
    ins = contracts(api)
    if not ins:
        raise OkxError("50124", "", "/instruments")
    c = "BTC" if "BTC" in ins else sorted(ins)[0]
    desk, x = Desk(api, ins, log), ins[c]
    day = datetime.now(timezone.utc).strftime("%y%m%d")
    name, k = f"pI{c}000101L", datetime.now(timezone.utc).strftime("%H%M%S")      # eigener Name, stört keinen echten Trade
    px = desk.last(c)
    old = stops(api, ins).get(name)
    if old:                                       # Rest eines abgebrochenen Tests
        desk.cancel(old)
    stop = fmt(px * 0.90, x["tickSz"])
    o = desk.market(c, "long", num(x["minSz"]), "t" + day + k + "e", True, stop=stop, tag=name)
    log.append(f"Demo order filled: {c}, smallest size.")
    try:
        h = desk.protect(name, c, "long", num(o["accFillSz"]), stop)
        log.append("Stop order is in place.")
        desk.move(h, fmt(px * 0.91, x["tickSz"]))
        log.append("Stop order can be moved.")
    finally:
        desk.market(c, "long", num(o["accFillSz"]), "t" + day + k + "x", False)
        h = stops(api, ins).get(name)
        if h:
            desk.cancel(h)
    log.append("Demo position closed again.")


def keys():
    v = [os.environ.get(k, "").strip() for k in ("OKX_DEMO_KEY", "OKX_DEMO_SECRET", "OKX_DEMO_PASSPHRASE")]
    miss = [k for k, x in zip(("OKX_DEMO_KEY", "OKX_DEMO_SECRET", "OKX_DEMO_PASSPHRASE"), v) if not x]
    return v, miss


def wait_night(now):
    """Geplanter Lauf: GitHub startet oft Stunden zu spät, deshalb sind Läufe schon abends geplant und warten hier auf 00:05 UTC.
    → Sekunden bis dahin; 0 = gleich arbeiten; None = zu früh, ein späterer Lauf übernimmt."""
    if now.hour < 18:
        return 0
    left = 86400 + 300 - (now.hour * 3600 + now.minute * 60 + now.second)
    return left if left <= 5.5 * 3600 else None


def today_data(now):
    """Kraken-Tageskerzen; die Kerze von heute muss schon da sein (Einstieg = Eröffnung von heute)."""
    for k in range(6):
        data = K.load()
        if data["BTC-USD"].index[-1].date() == now.date():
            return data
        time.sleep(60)
    raise BotError("Kraken has no candle for today yet")


def show(title, lines):
    txt = "\n".join(lines)
    print(txt)
    f = os.environ.get("GITHUB_STEP_SUMMARY")
    if f:
        with open(f, "a", encoding="utf-8") as fh:
            fh.write(f"## {title}\n\n" + "\n".join("- " + x for x in lines) + "\n")


def main(argv=None):
    mode = ((argv or sys.argv[1:]) or ["check"])[0]
    if mode not in ("check", "test", "run"):
        sys.exit(__doc__)
    with open(os.path.join(HERE, "okx_bot.json"), encoding="utf-8") as fh:
        cfg = json.load(fh)
    now = datetime.now(timezone.utc)
    (key, sec, phr), miss = keys()
    out = []
    try:
        if mode in ("check", "test"):
            seen = []
            pub = contracts(Okx(), private=False, seen=seen)
            ids = ", ".join(f"{c} ({x['instId']})" for c, x in pub.items())
            out.append("OKX Europe demo answers. Contracts: " + (ids or "none listed"))
            print("All X-Perps in the demo: " + (", ".join(sorted(seen)) or "none"))
        if miss:
            out.append("Not connected yet, missing secret: " + ", ".join(miss))
            show("OKX demo bot", out)
            return 0 if mode != "test" and len(miss) == 3 else 1
        api = Okx(key, sec, phr)
        if mode in ("check", "test"):
            cf = prepare(api, out, change=mode == "test")
            if mode == "test":
                settle(api, cf, out)
            eq = money(api, cf, out)
            rich = "There is demo money to trade with." if eq >= 1000 else "There is almost no demo money in the account."
            out.append("Keys work. " + rich)
            if mode == "test":
                probe(api, out)
                out.append("All good: the bot can trade the demo account.")
            show("OKX demo bot — connection", out)
            return 0
        if os.environ.get("OKX_WAIT", "").strip() == "1":
            left = wait_night(now)
            if left is None:
                show("OKX demo bot", ["Too early — a later run trades after 00:00 UTC."])
                return 0
            time.sleep(left)
            now = datetime.now(timezone.utc)
        data = today_data(now)
        fund = {t: K.funding(c, cfg["start"]) for t, c in K.COINS.items()}
        want = lab(data, cfg["start"], fund)
        log, bad, rep = run(api, want, cfg, now, stop_buys=os.environ.get("OKX_STOP", "").strip() == "1")
        out.append(f"{now:%Y-%m-%d %H:%M} UTC · demo money only")
        out.append(f"Opened {rep['opened']} · closed {rep['closed']} · stops moved {rep['moved']}")
        for r, n in NAMES.items():
            g = [f"{h['coin']} {h['side']}" for k, h in sorted(rep["open"].items()) if h["rule"] == r]
            out.append(f"{n}: " + (", ".join(g) if g else "no open position, waiting for the next signal"))
        if rep["gone"]:
            out.append(f"{rep['gone']} trade(s) of the rules are not held here (stopped out at OKX or older than the connection)")
        show("OKX demo bot", out + log)
        return 1 if bad else 0
    except (BotError, K.BotError) as ex:
        show("OKX demo bot", out + [f"Stopped: {ex}"])
        return 1


if __name__ == "__main__":
    sys.exit(main())
