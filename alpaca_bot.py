"""
========================================================================
 PULSE → ALPACA BOT  (alpaca_bot.py)  —  v1.4 · nur Paper (Spielgeld)
========================================================================
Handelt zwei Strategien aus dem Backtest Lab automatisch auf einem
Alpaca-Paper-Konto:

  dip   Strong-stock dip · limit orders   (btlab/own.py)
  brk   Qullamaggie breakout              (btlab/traders.py)

Jede Strategie hat ihre eigene Kasse (alpaca_bot.json). Gewinn und Verlust
bleiben in der Kasse, Kassen leihen einander nichts.

Ablauf: läuft an jedem Handelstag nach dem US-Schluss (GitHub Action
.github/workflows/alpaca-bot.yml, kein eigener Computer nötig):
  1. Tageskurse aller US-Aktien laden (Alpaca, sonst Yahoo)
  2. Verkäufe beschließen  → Marktorder für die nächste Eröffnung
  3. Schutz-Stops prüfen   → liegen als GTC-Order bei Alpaca
  4. neue Käufe            → Orders für den nächsten Handelstag
Während der Sitzung schaut dip_watch.py nach Dip-Limits, die berührt, aber nicht gefüllt wurden (Marktkauf bis 1 % darüber).

Kein eigener Speicher: Positionen und Kassen werden bei jedem Lauf aus den
Orders bei Alpaca neu berechnet (client_order_id = pulse_<Kasse>_<Art>_
<Signaltag>_<Symbol>). Ein zweiter Lauf am selben Abend ändert nichts.

Sicherheit: die Adresse des Echtgeld-Servers steht nirgends im Programm,
Schlüssel, die nicht mit "PK" (Paper) beginnen, werden abgelehnt.
BOT_STOP=1 → keine neuen Käufe (Verkäufe und Stops laufen weiter).

  python alpaca_bot.py check    Verbindung prüfen, keine Order
  python alpaca_bot.py scan     nur Kurse (Yahoo) und Signale prüfen, ohne Schlüssel, keine Order
  python alpaca_bot.py plan     zeigen, was der Bot tun würde, keine Order
  python alpaca_bot.py run      Orders senden (Paper)
"""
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

from btlab import config as C            # noqa: E402
from btlab import metrics as mt          # noqa: E402
from btlab import own                    # noqa: E402
from btlab import strategies as stg      # noqa: E402
from btlab import traders as trd         # noqa: E402

BOT_VERSION = "1.4"
PAPER = "https://paper-api.alpaca.markets/v2"
DATA = "https://data.alpaca.markets/v2"
NY = "America/New_York"
TAG = "pulse"
NAMES = {"dip": "Strong-stock dip", "brk": "Breakout"}

# Regeln = gespeicherte Läufe im Lab: dip 20261228-163721 (Vorgaben), brk 20261227-210745
DIP = {}
BRK = dict(rank_top=15.0, mkt="not_down", adr_min=3.0, dv_min=10.0, px_min=1.0, move_min=30.0, move_n=21, base_min=5, base_max=40,
           depth_max=35.0, sweep="on", gc="off", swing="off", squeeze="off", form="any", near_max=0.0, tight_max=0.0, vol_x=3.0,
           vol_n="20", tr_atr=2.0, zone="bb", brk_adr=0.25, conf_n=1, stop="day", x_ma="sma20", green="on")
BRK_RISK, BRK_MAX, BRK_TGT_R = 0.015, 0.20, 5.0
BARS = 420                              # Handelstage Rückblick (12 Monate Rang + 200-Tage-Schnitt + Anlauf)
POOL_MIN_DV = 8e6                       # Vorauswahl knapp unter den 10 Mio. $ der Ranglisten


class BotError(RuntimeError):
    pass


def dip_params():
    return stg.strat_params("dip_limit", "", dict(C.PARAM_DEFAULTS["dip_limit"], **DIP))


def brk_params():
    return stg.strat_params("qm_breakout", "", C.normalize(C.default_cfg(strategy="qm_breakout", universe="us_all", params=BRK))["params"])


# ================================================================ Alpaca
class Alpaca:
    """Schmaler REST-Zugang. Nur Paper; GET wird bei Störung wiederholt, eine Order nie blind doppelt gesendet."""

    def __init__(self, key, secret):
        import requests
        if not str(key).startswith("PK"):
            raise BotError("This is not a paper key (paper keys start with PK). The bot trades paper money only.")
        self.s = requests.Session()
        self.s.headers.update({"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret})

    def _get(self, base, path, **params):
        last = ""
        for k in range(6):
            try:
                r = self.s.get(base + path, params=params, timeout=60)
            except Exception as ex:
                last = type(ex).__name__
                time.sleep(3 * (k + 1))
                continue
            if r.status_code == 200:
                return r.json()
            last = f"HTTP {r.status_code}: {r.text[:200]}"
            if r.status_code in (401, 403) and base == PAPER:
                raise BotError("Alpaca did not accept the keys (" + last + ")")
            if r.status_code != 429 and r.status_code < 500:
                break
            time.sleep(15 if r.status_code == 429 else 4 * (k + 1))
        raise BotError(f"Alpaca did not answer ({path}): {last}")

    def account(self):
        return self._get(PAPER, "/account")

    def now(self):
        return pd.Timestamp(self._get(PAPER, "/clock")["timestamp"]).tz_convert(NY)

    def calendar(self, a, b):
        return self._get(PAPER, "/calendar", start=str(a), end=str(b))

    def positions(self):
        return self._get(PAPER, "/positions")

    def orders(self):
        """Alle Orders des Kontos, älteste zuerst, Teil-Orders unter "legs"."""
        out, seen, after = [], set(), "2020-01-01T00:00:00Z"
        while True:
            got = self._get(PAPER, "/orders", status="all", limit=500, direction="asc", nested="true", after=after)
            new = [o for o in got if o["id"] not in seen]
            out += new
            seen |= {o["id"] for o in new}
            if len(got) < 500 or not new:
                return out
            t = pd.Timestamp(got[-1]["submitted_at"]) - pd.Timedelta(milliseconds=1)
            after = t.isoformat().replace("+00:00", "Z")

    def order(self, oid):
        return self._get(PAPER, f"/orders/{oid}", nested="true")

    def submit(self, body):
        """→ (Order | None, Fehlertext). Bei Zeitüberschreitung erst nachsehen, ob die Order angekommen ist."""
        try:
            r = self.s.post(PAPER + "/orders", json=body, timeout=60)
        except Exception as ex:
            time.sleep(4)
            try:
                return self._get(PAPER, "/orders:by_client_order_id", client_order_id=body["client_order_id"]), ""
            except BotError:
                return None, f"no answer ({type(ex).__name__})"
        if r.status_code in (200, 201):
            return r.json(), ""
        return None, f"HTTP {r.status_code}: {r.text[:200]}"

    def cancel(self, oid):
        try:
            self.s.delete(PAPER + f"/orders/{oid}", timeout=60)
        except Exception:
            pass

    def full_tape(self, day):
        """Darf dieses Konto die Kurse aller Börsen (SIP) abrufen? Reine Paper-Konten dürfen es nach Alpacas Angaben nicht."""
        try:
            a, b = ((day - pd.Timedelta(days=k)).strftime("%Y-%m-%d") for k in (12, 2))
            return bool(self.bars(["SPY"], a, b))
        except BotError as ex:
            if "HTTP 403" in str(ex) or "HTTP 401" in str(ex):
                return False
            raise

    def bars(self, symbols, start, end, chunk=180):
        """Tageskerzen {Symbol: DataFrame}, split-bereinigt wie im Lab (Dividenden nicht)."""
        rows = {}
        todo = [symbols[k:k + chunk] for k in range(0, len(symbols), chunk)]
        while todo:
            part, tok = todo.pop(0), None
            while True:
                q = dict(symbols=",".join(part), timeframe="1Day", start=start, end=end, limit=10000, adjustment="split", feed="sip")
                if tok:
                    q["page_token"] = tok
                try:
                    j = self._get(DATA, "/stocks/bars", **q)
                except BotError as ex:                # ein unbekanntes Symbol lässt die ganze Gruppe scheitern → halbieren
                    if "HTTP 400" not in str(ex) and "HTTP 422" not in str(ex):
                        raise
                    if len(part) > 1:
                        todo[:0] = [part[:len(part) // 2], part[len(part) // 2:]]
                    break
                for s, b in (j.get("bars") or {}).items():
                    rows.setdefault(s, []).extend((x["t"][:10], x["o"], x["h"], x["l"], x["c"], x["v"]) for x in b)
                tok = j.get("next_page_token")
                time.sleep(0.32)                     # 200 Anfragen je Minute sind frei
                if not tok:
                    break
        out = {}
        for s, r in rows.items():
            a = np.asarray([x[1:] for x in r], float)
            df = pd.DataFrame(a, index=pd.DatetimeIndex([x[0] for x in r]), columns=["Open", "High", "Low", "Close", "Volume"])
            out[s] = df[~df.index.duplicated(keep="last")].sort_index()
        return out


# ================================================================ Handelstag
def session(api, now):
    """→ (Signaltag D, nächster Handelstag N) oder (None, Grund). Gearbeitet wird nur zwischen Schluss + 25 Min. und Eröffnung."""
    cal = api.calendar((now - pd.Timedelta(days=12)).date(), (now + pd.Timedelta(days=12)).date())
    t = (lambda d, h: pd.Timestamp(f"{d} {h}").tz_localize(NY))
    done = [c for c in cal if t(c["date"], c["close"]) + pd.Timedelta(minutes=25) <= now]
    left = [c for c in cal if t(c["date"], c["close"]) + pd.Timedelta(minutes=25) > now]
    if not done or not left:
        return None, "no trading calendar"
    if now >= t(left[0]["date"], left[0]["open"]) - pd.Timedelta(minutes=8):
        return None, "the US market is open (or opens in a few minutes) — the bot works after the close"
    return pd.Timestamp(done[-1]["date"]), pd.Timestamp(left[0]["date"])


# ================================================================ Kurse
def universe():
    """Stammaktien und ADRs an NYSE, Nasdaq, NYSE American — dieselbe Liste wie im Lab ("Whole US market")."""
    from btlab import universe as U
    from btlab import usmarket as M
    try:
        names = [s for s, _, _ in M.parse_traded(U._get(M.LIST_URL))]
    except Exception:
        names = []
    if len(names) < 3000:                            # Ersatz: Liste aus dem wöchentlichen Kurspaket des Labs
        try:
            names = [x[0] for x in json.loads(U._get(M.PACK_URL + "us_meta.json"))["syms"] if x[0] not in M.INDEX]
        except Exception as ex:
            raise BotError("The list of US stocks did not answer") from ex
    return names


def yahoo_prices(day, held=()):
    """Ersatzquelle: reine Paper-Konten bekommen bei Alpaca nur Kurse einer einzigen Börse (IEX) — deren Umsatz taugt für den Scan
    nicht. Dann Yahoo wie im Lab, vorausgewählt nach dem wöchentlichen Kurspaket (Umsatz), in Runden wegen Yahoos Sperren."""
    from btlab import data as D
    from btlab import usmarket as M
    pk, want = M.pack(), []
    for s in pk.pos:
        if s in M.INDEX:
            continue
        f = pk.frame(s, pk.cal[-1] - np.timedelta64(50, "D"), pk.cal[-1])
        dv = (f["Close"].astype(float) * f["Volume"].astype(float)).rolling(20, min_periods=20).mean().tail(10)
        if len(dv) and np.nanmax(np.r_[0.0, dv.to_numpy(float)]) >= POOL_MIN_DV / 2:
            want.append(s)
    want = ["SPY", "QQQ"] + sorted(set(want) | {s.replace(".", "-") for s in held})
    out, a, t0 = {}, day - pd.Timedelta(days=int(BARS * 1.46) + 12), time.time()
    fresh = (lambda t: t in out and out[t].index[-1] == day)
    for size, pause in ((100, 1.0), (40, 3.0), (20, 3.0), (10, 2.0)):
        left = [t for t in want if not fresh(t)]
        if len(left) < 0.02 * len(want) or time.time() - t0 > 900:
            break
        src = D.YahooSource(chunk=size)
        for k in range(0, len(left), size):
            out.update(src.load(left[k:k + size], a, day))
            time.sleep(pause)
            if time.time() - t0 > 1100:
                break
    res = {}
    for t, df in out.items():
        df = df[df.index <= day].astype(float)
        if len(df):
            res[t.replace("-", ".")] = df if t in ("SPY", "QQQ") else M.scrub(df)
    return res


def load_prices(api, day, now, held=(), names=None):
    """→ {Symbol: DataFrame bis Tag D} für alles, was in den letzten 10 Tagen genug Umsatz hatte, plus gehaltene Aktien."""
    from btlab import usmarket as M
    if not api.full_tape(day):
        return yahoo_prices(day, held)
    names = list(names or universe())
    alp = (lambda s: s.replace("-", "."))
    end = (min(now, pd.Timestamp.now(tz=NY)) - pd.Timedelta(minutes=17)).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")
    a = (day - pd.Timedelta(days=52)).strftime("%Y-%m-%d")
    near = api.bars([alp(s) for s in names], a, end)
    keep = []
    for s, df in near.items():
        dv = (df["Close"] * df["Volume"]).rolling(20, min_periods=20).mean().tail(10)
        if len(dv) and np.nanmax(np.r_[0.0, dv.to_numpy(float)]) >= POOL_MIN_DV:
            keep.append(s)
    want = sorted(set(keep) | {alp(s) for s in held}) + ["SPY", "QQQ"]
    b = (day - pd.Timedelta(days=int(BARS * 1.46) + 12)).strftime("%Y-%m-%d")
    out = {}
    for s, df in api.bars(want, b, end).items():
        df = df[df.index <= day]
        if len(df):
            out[s] = df if s in ("SPY", "QQQ") else M.scrub(df)
    return out


def check_prices(data, day):
    for s in ("SPY", "QQQ"):
        if s not in data or data[s].index[-1] != day:
            raise BotError(f"No closing price for {s} on {day.date()} yet — the next run tries again")
    st = [s for s in data if s not in ("SPY", "QQQ")]
    ok = sum(data[s].index[-1] == day for s in st)
    if len(st) < 1200 or ok < 0.93 * len(st):
        raise BotError(f"Prices of {day.date()} are incomplete ({ok} of {len(st)} stocks) — the next run tries again")
    return len(st)


# ================================================================ Signale (dieselben Funktionen wie der Backtest)
def dip_signals(data, day):
    """Rangliste des Abends → [{sym, lim, atr4, why}], niedrigster RSI(2) zuerst."""
    P = dip_params()
    have = [s for s in sorted(data) if s not in ("SPY", "QQQ")]
    ctx = own.dip_ctx(data, have, None, P)
    d = int(day.to_datetime64().astype("datetime64[D]").astype("int64"))
    hit = sorted((v[d][0], s) for s, v in ctx["ord"].items() if d in v)
    out = []
    for _, s in hit:
        G = own.DipGen(data[s], P, "long", s, {"dip": ctx})
        sg = G.at(G.n - 1) if data[s].index[-1] == day else None
        if sg:
            out.append({"sym": s, "lim": float(sg["lim"]), "sd": float(sg["risk"]), "why": sg["reason"]})
    return out


def brk_signals(data, day, watch=None):
    """Bestätigte Ausbrüche dieses Abends → [{sym, px, stop, …}] in der Reihenfolge, in der das Lab das Geld vergibt.
    watch (Liste, nur fürs Tagebuch): Aktien mit fertiger Basis und ihrem Ausbruchsniveau, noch kein Signal."""
    P = brk_params()
    have = [s for s in sorted(data) if s not in ("SPY", "QQQ")]
    scan = trd.scan_ctx(data, have, None, P, data["QQQ"], liq=True, spy_df=data["SPY"])
    out = []
    for s in have:
        df = data[s]
        if len(df) <= 60 or df.index[-1] != day:
            continue
        G = trd.TraderGen(df, "qm_breakout", P, "long", s, {"scan": scan})
        sg = G.at(G.n - 1)
        if watch is not None:
            _watch(G, s, watch)
        if not sg:
            continue
        px = float(G.c[-1])
        sd, _, _ = G.plan(sg, px)
        if sd > 0:
            from btlab import sim as S
            mom, rv = S._rank_cv(G.c, G.v, G.n - 1, True)
            out.append({"sym": s, "ticker": s, "px": px, "stop": px - sd, "size": float(sg.get("size", 1.0)), "mom_63": mom,
                        "rel_vol": rv, "why": sg["reason"], "lvl": sg.get("lvl")})
    return mt.rank_day(out, "mom_vol")


def _watch(G, s, watch):
    try:                                                             # darf den Handel nie stören
        z, c = G._set(G.n - 1), float(G.c[-1])
        if z and z["lvl"] > c:
            watch.append({"sym": s, "level": cents(z["lvl"], True), "close": cents(c), "away": round((float(z["lvl"]) / c - 1) * 100, 1)})
    except Exception as ex:
        print(f"Watch list: {type(ex).__name__}")


def signals(data, day):
    w = []
    out = {"dip": dip_signals(data, day), "brk": brk_signals(data, day, w)}
    return dict(out, watch=sorted(w, key=lambda x: x["away"])[:10])         # die 10, die ihrem Ausbruchsniveau am nächsten sind


def exit_due(kasse, pos, df):
    """Hat die Regel seit dem Kauf einen Verkauf verlangt? → Grund oder None. Prüft alle Tage seit dem Einstieg, damit ein
    ausgefallener Lauf nachgeholt wird."""
    i = int(df.index.searchsorted(pd.Timestamp(pos["sig"]), side="right")) - 1
    if i < 0 or i >= len(df) - 1:
        return None
    if kasse == "dip":
        G = own.DipGen(df, dip_params(), "long", pos["sym"], None)
    else:
        G = trd.TraderGen(df, "qm_breakout", brk_params(), "long", pos["sym"], {"scan": {}})
    sg = {}
    for j in range(i + 1, G.n):
        why = G.close_exit(j, True, i, sg)
        if why:
            return why
    return None


# ================================================================ Kassenbuch aus den Orders
OPEN = ("new", "accepted", "held", "pending_new", "partially_filled", "accepted_for_bidding", "pending_replace", "pending_cancel",
        "stopped", "suspended", "calculated", "done_for_day")


def fnum(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def cid(kasse, kind, sig, sym, extra=""):
    return "_".join([TAG, kasse, kind, pd.Timestamp(sig).strftime("%Y%m%d"), sym] + ([extra] if extra else []))


def parse(o):
    p = str(o.get("client_order_id") or "").split("_")
    if len(p) < 5 or p[0] != TAG or p[1] not in NAMES:
        return None
    return p[1], p[2], p[3], p[4]


def flat(o):
    yield o
    for q in o.get("legs") or []:
        yield from flat(q)


def ledger(orders):
    """Orders → {(Kasse, Signaltag, Symbol): Position}. Art: B Kauf (Teil-Orders = erster Schutz), S Schutz, X Verkauf."""
    pos = {}
    for o in orders:
        k = parse(o)
        if not k:
            continue
        ks, kind, sig, sym = k
        p = pos.setdefault((ks, sig, sym), {"kasse": ks, "sig": sig, "sym": sym, "bq": 0.0, "bv": 0.0, "sq": 0.0, "sv": 0.0, "stop": None,
                                            "lim": None, "buy": None, "buys": [], "guard": [], "sell": None})
        if kind == "B":
            p["buy"] = o                                             # die letzte zählt; dip_watch.py kann eine zweite / dritte senden
            p["buys"].append(o)
            p["lim"] = fnum(o.get("limit_price")) or None
            for q in o.get("legs") or []:
                if fnum(q.get("stop_price")):
                    p["stop"] = fnum(q["stop_price"])
        elif kind == "S":
            p["guard"].append(o)
        elif kind == "X":
            p["sell"] = o if p["sell"] is None or o["status"] in OPEN or fnum(o.get("filled_qty")) else p["sell"]
        for q in flat(o):
            n, v = fnum(q.get("filled_qty")), fnum(q.get("filled_avg_price"))
            if n > 0:
                a = "b" if q["side"] == "buy" else "s"
                p[a + "q"] += n
                p[a + "v"] += n * v
                if a == "b":
                    p["day"] = pd.Timestamp(q.get("filled_at") or o["submitted_at"]).tz_convert(NY).strftime("%Y-%m-%d")
    for p in pos.values():
        p["qty"] = round(p["bq"] - p["sq"], 6)
        p["entry"] = p["bv"] / p["bq"] if p["bq"] > 0 else None
    return pos


def splits(pos, acct, data, log):
    """Aktiensplit seit dem Kauf: Alpaca passt die Stückzahl an, die Orders im Verlauf aber nicht → Position umrechnen."""
    for p in pos.values():
        if p["qty"] <= 0 or p["sym"] not in data or p["entry"] is None:
            continue
        df = data[p["sym"]]
        bar = df[df.index == pd.Timestamp(p.get("day") or p["sig"])]
        if not len(bar):
            continue
        r = p["entry"] / float((bar["High"].iloc[0] + bar["Low"].iloc[0]) / 2.0)
        if 0.72 < r < 1.38:
            continue
        have = acct.get(p["sym"], 0.0)
        k = have / p["qty"] if p["qty"] else 0.0
        if k > 0 and 0.75 < k / r < 1.33:
            log(f"Split in {p['sym']}: position converted × {k:g}")
            for f in ("bq", "sq", "qty"):
                p[f] *= k
            for f in ("entry", "stop", "lim"):
                p[f] = p[f] / k if p[f] else p[f]
        else:
            log(f"WARNING {p['sym']}: entry price does not fit the price history — please check the position",
                "WARNING one position does not fit the price history (split?) — please check it at Alpaca")


def equity(kasse, start, pos, data):
    """Kassenstand = Startgeld + Verkäufe − Käufe + Wert der offenen Positionen (letzter Schluss)."""
    e = float(start)
    for p in pos.values():
        if p["kasse"] == kasse:
            e += p["sv"] - p["bv"]
            if p["qty"] > 0:
                e += p["qty"] * last_close(p, data)
    return e


def last_close(p, data):
    return float(data[p["sym"]]["Close"].iloc[-1]) if p["sym"] in data else float(p["entry"] or 0.0)


# ================================================================ Orders
def cents(x, up=False):
    n = 2 if x >= 1.0 else 4
    k = 10 ** n
    return (math.ceil(x * k - 1e-6) if up else math.floor(x * k + 1e-6)) / k


def px_s(x):
    return f"{x:.2f}" if x >= 1.0 else f"{x:.4f}"


class Desk:
    """Sendet Orders — oder zeigt sie nur (dry)."""

    def __init__(self, api, log, dry=False):
        self.api, self.log, self.dry, self.n = api, log, dry, {"buy": 0, "sell": 0, "stop": 0}
        self.err, self.rej = 0, 0                    # Fehler bei Verkauf / Stop · abgelehnte Käufe (harmlos)

    def send(self, kind, body, txt):
        if self.dry:
            self.n[kind] += 1
            self.log("PLAN  " + txt)
            return True
        o, why = self.api.submit(body)
        if o is None:
            if "client_order_id must be unique" in why:              # schon von einem früheren Lauf gesendet
                return True
            if kind == "buy":
                self.rej += 1
            else:
                self.err += 1
            self.log(f"ERROR {txt} — {why}", f"{'Buy' if kind == 'buy' else kind.capitalize()} order rejected: {why}")
            return False
        self.n[kind] += 1
        self.log("SENT  " + txt)
        return True

    def cancel(self, orders):
        """Orders stornieren und warten, bis die Stücke wieder frei sind → True, wenn nichts mehr offen ist."""
        left = [o for o in orders if any(q["status"] in OPEN for q in flat(o))]
        if not left or self.dry:
            return True
        for o in left:
            for q in flat(o):
                if q["status"] in OPEN:
                    self.api.cancel(q["id"])
        for _ in range(12):
            left = [o for o in left if any(q["status"] in OPEN for q in flat(self.api.order(o["id"])))]
            if not left:
                return True
            time.sleep(getattr(self.api, "pause", 2.5))
        self.log("ERROR an order could not be cancelled yet — the next run tries again", "An order could not be cancelled yet")
        self.err += 1
        return False


def targets(p):
    """Schutz einer offenen Position → (Stop | None, Ziel | None)."""
    if p["kasse"] == "dip":                                          # Not-Stop 4 × ATR unter dem Einstieg
        if p["stop"] is None or p["lim"] is None:
            return None, None
        s = p["entry"] - (p["lim"] - p["stop"])
        return (cents(s) if s > 0.01 else None), None
    if p["stop"] is None:
        return None, None
    return cents(p["stop"]), cents(p["entry"] + BRK_TGT_R * (p["entry"] - p["stop"]), True)


def protect(desk, p, day):
    """Sorgt dafür, dass der Schutz als GTC-Order bei Alpaca liegt (die Teil-Orders des Kaufs gelten nur am Kauftag)."""
    stop, tgt = targets(p)
    if stop is None:
        return
    q = int(round(p["qty"]))
    for o in p["guard"]:
        live = [x for x in flat(o) if x["status"] in OPEN]
        if live and int(fnum(o["qty"])) == q and any(abs(fnum(x.get("stop_price")) - stop) < 0.0051 for x in flat(o)):
            return                                                   # liegt schon richtig
    if not desk.cancel(p["guard"] + p["buys"]):
        return
    body = {"symbol": p["sym"], "qty": str(q), "side": "sell", "time_in_force": "gtc",
            "client_order_id": cid(p["kasse"], "S", p["sig"], p["sym"], day.strftime("%y%m%d") + f"{len(p['guard'])}")}
    if tgt:
        body.update(type="limit", order_class="oco", take_profit={"limit_price": px_s(tgt)}, stop_loss={"stop_price": px_s(stop)})
    else:
        body.update(type="stop", stop_price=px_s(stop))
    desk.send("stop", body, f"{p['kasse']} {p['sym']}: stop {px_s(stop)}" + (f", target {px_s(tgt)}" if tgt else "") + f" for {q} shares")


def run(api, cfg, log, now=None, dry=False, stop_buys=False, provider=None, names=None):
    """Ein Abend. provider(day, held) → (data, signals): Kurse und Signale von außen (users_bot.py, Tests).
    cfg["kassen"] = feste Startbeträge je Strategie (Bot des Besitzers) oder cfg["share"] = {Strategie: % des heutigen Kontowerts}
    (Nutzerkonten, users_bot.py). Bei Anteilen wird nie mehr gekauft, als das Konto an Geld hat; 0 % = nur noch betreuen."""
    now = now or api.now()
    day, nxt = session(api, now)
    if day is None:
        return {"skip": nxt}
    share = cfg.get("share")
    orders = api.orders()
    pos = ledger(orders)
    if share is None:
        kas = {k: float(v) for k, v in cfg["kassen"].items() if k in NAMES and float(v) > 0}
    else:
        a = api.account()
        kas = {k: fnum(a.get("equity")) * min(100.0, max(0.0, fnum(share.get(k)))) / 100.0 for k in NAMES}
    held = {p["sym"] for p in pos.values() if p["qty"] > 0}
    if provider:
        data, sig = provider(day, held)
        n_st = len(data)
    else:
        data = load_prices(api, day, now, held, names)
        n_st = check_prices(data, day)
        sig = signals(data, day)
    acct = {p["symbol"]: fnum(p["qty"]) for p in api.positions()}
    splits(pos, acct, data, log)
    desk, rep = Desk(api, log, dry), {"day": str(day.date()), "next": str(nxt.date()), "stocks": n_st, "kassen": {}}
    for p in pos.values():                                           # von Hand verkauft → Kasse bucht zum letzten Schluss aus
        if p["qty"] > 0 and acct.get(p["sym"], 0.0) < 1e-6:
            log(f"WARNING {p['sym']}: not in the account any more — booked out of the {NAMES[p['kasse']]} money",
                "WARNING one position is no longer in the account — booked out")
            p["sq"], p["sv"], p["qty"] = p["bq"], p["sv"] + p["qty"] * last_close(p, data), 0.0
    todo = []
    for ks, start in kas.items():
        mine = [p for p in pos.values() if p["kasse"] == ks]
        eq = equity(ks, start, pos, data) if share is None else start
        live = [p for p in mine if p["qty"] > 0]
        keep = []
        for p in live:                                               # 1. Verkäufe
            if p["sell"] is not None and p["sell"]["status"] in OPEN:
                continue                                             # Verkauf liegt schon für die Eröffnung bereit
            why = exit_due(ks, p, data[p["sym"]]) if p["sym"] in data else None
            if why and desk.cancel(p["guard"] + p["buys"]):
                n = sum(1 for o in orders if (parse(o) or ("", "", "", ""))[1:] == ("X", p["sig"], p["sym"]))
                if desk.send("sell", {"symbol": p["sym"], "qty": str(int(round(p["qty"]))), "side": "sell", "type": "market",
                                      "time_in_force": "day", "client_order_id": cid(ks, "X", p["sig"], p["sym"], f"{day:%y%m%d}{n}")},
                             f"{ks} {p['sym']}: sell {p['qty']:g} at the open ({why})"):
                    continue
            keep.append(p)
        for p in keep:                                               # 2. Schutz
            protect(desk, p, day)
        for p in mine:                                               # alte, nicht gefüllte Käufe (sollten verfallen sein)
            if p["buy"] is not None and p["sig"] != f"{day:%Y%m%d}" and p["qty"] <= 0 and p["buy"]["status"] in OPEN:
                desk.cancel([p["buy"]])
        wait = [p for p in mine if p["buy"] is not None and p["sig"] == f"{day:%Y%m%d}" and p["qty"] <= 0 and p["buy"]["status"] in OPEN]
        used = sum(p["qty"] * last_close(p, data) for p in keep) + \
            sum(fnum(p["buy"]["qty"]) * (p["lim"] or last_close(p, data)) for p in wait)
        busy = {p["sym"] for p in keep} | {p["sym"] for p in wait} | {p["sym"] for p in mine if p["sig"] == f"{day:%Y%m%d}"}
        if share is not None:
            out = [p for p in live if all(p is not q for q in keep)]  # Erlös dieser Verkäufe ist zur Eröffnung da
            todo.append((ks, eq, used, len(keep) + len(wait), busy, 0.97 * sum(p["qty"] * last_close(p, data) for p in out)))
        elif not stop_buys:                                          # 3. Käufe
            fn = buy_dip if ks == "dip" else buy_brk
            fn(desk, sig[ks], day, eq, used, len(keep) + len(wait), busy, acct)
        rep["kassen"][ks] = {"start": start, "equity": round(eq, 2), "open": len(live), "selling": len(live) - len(keep),
                             "signals": len(sig[ks]), "waiting": len(wait)}
    if share is not None and not stop_buys:                          # 3. Käufe nach Anteilen: erst wenn alle Verkäufe feststehen
        buy_shares(desk, api, sig, day, todo, pos, acct, data, rep)
    rep.update(public(sig))
    rep.update(sent=desk.n, errors=desk.err, rejected=desk.rej, dry=dry, stop_buys=stop_buys)
    return rep


def buy_dip(desk, sig, day, eq, used, n_open, busy, acct):
    slots = int(dip_params().get("slots", 5))
    free = slots - n_open
    for s in sig:
        if free <= 0:
            break
        if s["sym"] in busy:
            continue
        lim = cents(s["lim"])
        q = int(min(eq / slots, eq - used) // lim) if lim > 0 else 0
        free -= 1                                                    # jede Order reserviert einen Platz, auch eine zu teure Aktie
        if q < 1:
            desk.log(f"dip {s['sym']}: one share costs more than a place — skipped")
            continue
        body = {"symbol": s["sym"], "qty": str(q), "side": "buy", "type": "limit", "limit_price": px_s(lim), "time_in_force": "day",
                "client_order_id": cid("dip", "B", day, s["sym"])}
        st = cents(lim - s["sd"]) if lim - s["sd"] > 0.01 else None
        if st:
            body.update(order_class="oto", stop_loss={"stop_price": px_s(st)})
        if desk.send("buy", body, f"dip {s['sym']}: buy {q} at limit {px_s(lim)}" + (f", stop {px_s(st)}" if st else ", no stop possible")):
            used += q * lim
    return used


def buy_brk(desk, sig, day, eq, used, n_open, busy, acct):
    for s in sig:
        if s["sym"] in busy:
            continue
        px, sd = s["px"], s["px"] - s["stop"]
        w = min(BRK_MAX, BRK_RISK / (sd / px)) * s["size"]
        q = int(min(w * eq, eq - used) // px)
        if q < 1:
            desk.log(f"brk {s['sym']}: no money left or one share is too expensive — skipped")
            continue
        body = {"symbol": s["sym"], "qty": str(q), "side": "buy", "type": "market", "time_in_force": "day", "order_class": "bracket",
                "take_profit": {"limit_price": px_s(cents(px + BRK_TGT_R * sd, True))}, "stop_loss": {"stop_price": px_s(cents(s["stop"]))},
                "client_order_id": cid("brk", "B", day, s["sym"])}
        if desk.send("buy", body, f"brk {s['sym']}: buy {q} at the open, stop {px_s(cents(s['stop']))}"):
            used += q * px
    return used


def buy_shares(desk, api, sig, day, todo, pos, acct, data, rep):
    """Käufe eines Nutzerkontos. Bargeld ist die harte Grenze (kein Kredit): Kontostand + Verkäufe zur Eröffnung − offene Kauforders.
    Aktien, die der Nutzer selbst hält, werden nicht zusätzlich gekauft (sonst ließen sich die Stücke nicht mehr zuordnen)."""
    room = fnum(api.account().get("cash")) + sum(t[5] for t in todo)
    left = {}
    for p in pos.values():
        left[p["sym"]] = left.get(p["sym"], 0.0) + max(0.0, p["qty"])
    foreign = {s for s, q in acct.items() if abs(q - left.get(s, 0.0)) > 1e-6}
    for o in api.orders():                                           # frisch gelesen: auch Kauforders des Nutzers binden Geld
        if o["side"] == "buy" and o["status"] in OPEN:
            px = fnum(o.get("limit_price")) or fnum(o.get("stop_price"))
            if not px and o["symbol"] in data:
                px = float(data[o["symbol"]]["Close"].iloc[-1])
            room -= (fnum(o.get("qty")) - fnum(o.get("filled_qty"))) * px
    for ks, eq, used, n_open, busy, _ in todo:
        if eq <= 0 or room <= 0:
            continue
        n0 = desk.n["buy"]
        lim = max(used, eq - room)                                   # was die Strategie noch darf, höchstens das Bargeld
        end = (buy_dip if ks == "dip" else buy_brk)(desk, sig[ks], day, eq, lim, n_open, busy | foreign, acct)
        room -= max(0.0, end - lim)
        rep["kassen"][ks]["new"] = desk.n["buy"] - n0


# ================================================================ Aufruf
def load_cfg():
    with open(os.path.join(HERE, "alpaca_bot.json"), encoding="utf-8") as fh:
        return json.load(fh)


def summary(rep):
    if "skip" in rep:
        return f"Nothing to do: {rep['skip']}"
    out = [f"**{rep['day']}** → orders for {rep['next']}" + (" · plan only, nothing sent" if rep["dry"] else "") +
           (" · new buys are switched off" if rep["stop_buys"] else ""), "", "| Strategy | Money | Change | Open | Selling | Signals |",
           "|---|---|---|---|---|---|"]
    for k, v in rep["kassen"].items():
        out.append(f"| {NAMES[k]} | {v['equity']:,.0f} $ | {(v['equity'] / v['start'] - 1) * 100:+.1f} % | {v['open']} | {v['selling']} | "
                   f"{v['signals']} |")
    n = rep["sent"]
    return "\n".join(out + ["", f"Orders: {n['buy']} buy, {n['sell']} sell, {n['stop']} stop · rejected buys: {rep['rejected']} · "
                                f"errors: {rep['errors']} · "
                                f"{rep['stocks']} stocks scanned"])


def public(sig):
    """Signale des Abends für die Tagebücher (journal.py): nur Aktie, Kaufniveau und Stop."""
    return {"dip": [{"sym": s["sym"], "limit": cents(s["lim"]), "stop": cents(s["lim"] - s["sd"])} for s in sig.get("dip", ())],
            "brk": [{"sym": s["sym"], "level": cents(s["lvl"], True) if s.get("lvl") else None, "close": cents(s["px"]), "stop": cents(s["stop"])}
                    for s in sig.get("brk", ())],
            "watch": list(sig.get("watch", ()))}


def write_signals(rep, path):
    """Signale des Abends für die Tagebücher: nur Aktie, Limit / Niveau, Stop — kein Kontostand, keine Stückzahl."""
    if not path or "skip" in rep or rep.get("dry"):
        return False
    try:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"day": rep["day"], "next": rep["next"], **{k: rep.get(k, []) for k in ("dip", "brk", "watch")}}, fh, separators=(",", ":"))
        return True
    except Exception as ex:                                          # darf den Handel nie stören
        print(f"Signal file not written ({type(ex).__name__})")
        return False


def scan_only():
    """Probelauf ohne Konto: Kurse laden und Signale rechnen, nur Anzahlen ausgeben."""
    from btlab import data as D
    now, t0 = pd.Timestamp.now(tz=NY), time.time()
    d = now.tz_localize(None).normalize()
    ix = D.YahooSource().load(["SPY"], d - pd.Timedelta(days=12), d)["SPY"].index
    day = ix[-1] if ix[-1] < d or now.hour * 60 + now.minute >= 985 else ix[-2]
    data = yahoo_prices(day)
    n, sig = check_prices(data, day), signals(data, day)
    print(f"Scan OK · {day.date()} · {n} stocks · signals: dip {len(sig['dip'])}, breakout {len(sig['brk'])} · {time.time() - t0:.0f} s")
    return 0


def main(argv=None):
    mode = ((argv or sys.argv[1:]) or ["check"])[0]
    if mode not in ("check", "scan", "plan", "run"):
        sys.exit(__doc__)
    if mode == "scan":
        return scan_only()
    full = os.environ.get("BOT_LOG", "short") == "full"              # öffentliches Protokoll: sonst nur Anzahlen, keine Symbole

    def log(txt, public=""):
        if full or public:
            print(txt if full else public, flush=True)

    key, sec = os.environ.get("ALPACA_KEY_ID", "").strip(), os.environ.get("ALPACA_SECRET_KEY", "").strip()
    if not key or not sec:
        print("No Alpaca keys yet: add the secrets ALPACA_KEY_ID and ALPACA_SECRET_KEY (paper keys). Nothing was done.")
        return 0 if mode == "run" else 1
    try:
        api = Alpaca(key, sec)
        if mode == "check":
            a, now = api.account(), api.now()
            day = now.normalize().tz_localize(None)
            src = "Alpaca" if api.full_tape(day) else "Yahoo (this account gets only part of the prices from Alpaca)"
            print(f"Connection OK · paper account {a.get('status')} · equity {fnum(a.get('equity')):,.0f} $ · prices from {src} · "
                  f"New York time {now:%Y-%m-%d %H:%M}")
            need = sum(float(v) for v in load_cfg()["kassen"].values())
            if fnum(a.get("equity")) < need:
                print(f"The strategies are set to {need:,.0f} $, the account holds less — lower alpaca_bot.json or "
                      "reset the paper account")
                return 1
            return 0
        rep = run(api, load_cfg(), log, dry=mode == "plan", stop_buys=os.environ.get("BOT_STOP", "").strip() in ("1", "true", "yes"))
    except BotError as ex:
        print(f"Stopped: {ex}")
        return 1
    txt = summary(rep)
    print(txt)
    write_signals(rep, os.environ.get("SIGNAL_FILE", "").strip())
    f = os.environ.get("GITHUB_STEP_SUMMARY")
    if f:
        with open(f, "a", encoding="utf-8") as fh:
            fh.write("## Alpaca paper bot\n\n" + txt + "\n")
    return 1 if rep.get("errors") else 0


if __name__ == "__main__":
    sys.exit(main())
