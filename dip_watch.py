"""
========================================================================
 PULSE → DIP-WÄCHTER  (dip_watch.py)  —  v1.0 · nur Paper (Spielgeld)
========================================================================
Besitzer, 30.12.2026 (TNGX: Limit 23,85 $, Tief 23,82 $, Order nicht gefüllt): "Der Preis war da, dann kann man auch zum
Marktpreis kaufen." Alpaca füllt ein Kauflimit erst, wenn der Verkäuferpreis (Ask) am Limit ist — ein kurzer Kontakt reicht oft nicht.

Während der US-Sitzung wird alle 40 Sekunden geschaut, ob eine offene Dip-Kauforder ihr Limit schon berührt hat, ohne gefüllt zu sein:
  * Kurs höchstens CAP (1 %) über dem Limit → Limit-Order stornieren und zum Marktpreis kaufen, als Order mit Obergrenze
    Limit × 1,01 (eine reine Marktorder könnte teurer werden)
  * Kurs weiter weg, oder die Order zum Marktpreis füllt sich nicht → die Limit-Order bleibt bzw. wird wieder hingelegt

Test (dip_limit, 10 Jahre): Limit allein, knappe Berührungen verpasst 33 %/Jahr; diese knappen Fälle 0,3 % teurer gekauft 39,5 %;
alle Käufe 0,3 % teurer (immer Markt) 33 %. Darum bleibt das Limit die Regel und der Marktkauf die Ausnahme.

Angefasst werden nur eigene Dip-Orders (client_order_id pulse_dip_B_<Tag>_<Symbol>…). Neue Orders heißen gleich, mit Anhang
M<hhmmss> (Marktkauf) oder L<hhmmss> (Limit zurück). Aufruf für die Konten aus Pulse: python users_bot.py watch
"""
import time

import pandas as pd

import alpaca_bot as B

WATCH_VERSION = "1.0"
CAP = 0.01                              # höchstens 1 % über dem Limit kaufen
EVERY = 40                              # Sekunden zwischen zwei Blicken
GRACE = 30                              # Sekunden, die die Limit-Order nach der Berührung noch selbst füllen darf …
UNDER = 5 * 60                          # … und so lange, wenn der Kurs noch am oder unter dem Limit steht (dann füllt sie meist selbst)
FILL = 45                               # Sekunden, die der Marktkauf Zeit hat
STALE = 10 * 60                         # Kurs älter als 10 Min. → nichts tun
TRIES, PAUSE = 4, 20 * 60               # Marktkäufe je Order und Schicht, Pause nach einem Kauf, der sich nicht gefüllt hat


def minutes(symbols, now):
    """Yahoo-Minutenkerzen von heute, nur reguläre Sitzung → {Symbol: DataFrame, Index New Yorker Zeit}."""
    import yfinance as yf
    out = {}
    for s in symbols:
        try:
            df = yf.Ticker(s.replace(".", "-")).history(period="1d", interval="1m", prepost=False, auto_adjust=False)
            df = df[["Low", "Close"]].dropna()
            df.index = df.index.tz_convert(B.NY)
            df = df[df.index >= now.tz_convert(B.NY).normalize()]
        except Exception:
            continue
        if len(df):
            out[s] = df
    return out


def touched(df, lim, since):
    """→ (Limit seit `since` berührt?, letzter Kurs, Zeit der letzten Kerze). Die Minute der Order selbst zählt nicht mit."""
    d = df[df.index >= since]
    if not len(d):
        return False, None, None
    low, px = float(d["Low"].min()), float(d["Close"].iloc[-1])
    return bool(lim * 0.5 < low <= lim), px, d.index[-1]


def ext(o):
    p = str(o.get("client_order_id") or "").split("_")
    return p[5] if len(p) > 5 else ""


class Watch:
    """Ein Konto. look() ist ein Blick; Zustand nur im Speicher, damit nie eine Order verloren geht (limbo)."""

    def __init__(self, api, sleep=time.sleep):
        self.api, self.sleep = api, sleep
        self.seen, self.tries, self.limbo, self.old = {}, {}, {}, set()      # tries: {Signal: [Zahl, Zeit]}
        self.keys, self.hit, self.far, self.bought, self.err = set(), set(), set(), set(), 0

    def open_buys(self):
        rows = self.api._get(B.PAPER, "/orders", status="open", limit=500, nested="true")
        return [o for o in rows if (B.parse(o) or ("", ""))[:2] == ("dip", "B") and o.get("side") == "buy"
                and B.fnum(o.get("limit_price")) > 0]

    def look(self, now, bars, rows=None):
        rows = self.open_buys() if rows is None else rows
        busy = set(self.limbo)                                       # rows ist älter als diese Aufträge → diesmal nicht
        for key in list(self.limbo):                                 # Storno oder Marktkauf war noch unterwegs → jetzt fertig machen
            self.finish(key, now)
        for o in rows:
            _, _, sig, sym = B.parse(o)
            key = (sig, sym)
            if key in busy or o["id"] in self.old or o.get("status") not in B.OPEN:
                continue
            self.keys.add(key)
            lim, sd = B.fnum(o["limit_price"]), dist(o)
            left = B.fnum(o.get("qty")) - B.fnum(o.get("filled_qty"))
            sent = pd.Timestamp(o["submitted_at"]).tz_convert(B.NY)
            if ext(o).startswith("M"):                               # von einem abgebrochenen Lauf liegen geblieben → Limit zurück
                base = self.base(sig, sym) if (now - sent).total_seconds() > FILL else None
                if base:
                    self.swap(key, o, base, sd, 0, now)
                continue
            if sym not in bars:
                continue
            # Nach "L" (Limit zurückgelegt) zählt die Berührung von vorher weiter: ganze Sitzung ansehen
            hit, px, at = touched(bars[sym], lim, now.normalize() if ext(o).startswith("L") else sent.ceil("min"))
            if not hit or (now - at).total_seconds() > STALE:
                continue
            self.hit.add(key)
            if (now - self.seen.setdefault(key, now)).total_seconds() < (GRACE if px > lim else UNDER):
                continue
            if px > lim * (1 + CAP):                                 # zu weit weg: Limit bleibt liegen, beim nächsten Blick neu prüfen
                self.far.add(key)
                continue
            n, last = self.tries.get(key, (0, now))
            if n >= TRIES or (n and (now - last).total_seconds() < PAUSE):
                continue
            q = self.amount(left, lim)
            if q < 1:
                continue
            self.tries[key] = (n + 1, now)
            self.swap(key, o, lim, sd, q, now)

    def amount(self, left, lim):
        """Stückzahl zum höheren Preis, ohne Kredit: alle, wenn das freie Geld reicht, sonst nur so viele, wie das Geld der Limit-Order
        hergibt."""
        cap = B.cents(lim * (1 + CAP))
        rows = self.api._get(B.PAPER, "/orders", status="open", limit=500, nested="true")   # erst Orders, dann Geld: lieber zu wenig
        room = B.fnum(self.api.account().get("cash")) + left * lim
        for o in rows:
            if o.get("side") == "buy":
                px = B.fnum(o.get("limit_price")) or B.fnum(o.get("stop_price"))
                room -= (B.fnum(o.get("qty")) - B.fnum(o.get("filled_qty"))) * px
        room -= sum(j["money"] for j in self.limbo.values())         # angefangene Aufträge: gerade nicht als Order sichtbar
        return int(left) if room >= left * cap else int(left * lim / cap + 1e-9)

    def close(self, now):
        """Ende der Schicht: angefangene Aufträge zu Ende bringen, damit keine Kauforder verloren geht."""
        for _ in range(8):
            for key in list(self.limbo):
                try:
                    self.finish(key, now)
                except Exception:
                    pass
            if not self.limbo:
                return
            self.sleep(4)
        self.err += len(self.limbo)

    def swap(self, key, o, lim, sd, q, now):
        self.old.add(o["id"])
        self.limbo[key] = {"id": o["id"], "lim": lim, "sd": sd, "q": q, "at": "cancel",
                           "money": (B.fnum(o["qty"]) - B.fnum(o.get("filled_qty"))) * lim * (1 + CAP)}
        self.api.cancel(o["id"])
        self.finish(key, now)

    def base(self, sig, sym):
        """Limit der ursprünglichen Order vom Vorabend."""
        try:
            o = self.api._get(B.PAPER, "/orders:by_client_order_id", client_order_id=B.cid("dip", "B", sig, sym))
        except B.BotError:
            return None
        return B.fnum(o.get("limit_price")) or None

    def wait(self, oid, secs):
        """→ Order, sobald sie nicht mehr offen ist, sonst None."""
        for k in range(max(1, int(secs / 3))):
            o = self.api.order(oid)
            if o["status"] not in B.OPEN:
                return o
            self.sleep(3)
        return None

    def send(self, body):
        """→ Order oder None (von Alpaca abgelehnt, oder es liegt schon eine andere Kauforder zu diesem Signal). Ohne Antwort: Fehler, der
        Auftrag bleibt mit demselben Namen in limbo — nie doppelt."""
        if any(B.parse(o) == B.parse(body) and o["client_order_id"] != body["client_order_id"] for o in self.open_buys()):
            return None
        for _ in range(3):
            o, why = self.api.submit(body)
            if o is not None:
                return o
            if "must be unique" in why:                              # war beim ersten Versuch doch angekommen
                return self.api._get(B.PAPER, "/orders:by_client_order_id", client_order_id=body["client_order_id"])
            if "no answer" not in why:
                return None
            self.sleep(3)
        raise B.BotError("no answer to a buy order")

    def finish(self, key, now):
        """Auftrag weiterführen: Storno abwarten → Marktkauf → was übrig bleibt, wieder als Limit hinlegen."""
        job = self.limbo[key]
        lim, sd = job["lim"], job["sd"]
        if job["at"] == "cancel":
            o = self.wait(job["id"], 20)
            if o is None:
                return                                               # beim nächsten Blick weiter
            job["left"] = int(B.fnum(o["qty"]) - B.fnum(o.get("filled_qty")) + 1e-9)
            if job["left"] < 1 or o["status"] != "canceled":         # hat sich doch noch am Limit gefüllt, oder der Tag ist vorbei
                self.limbo.pop(key)
                return
            job["at"] = "buy" if job["q"] >= 1 else "back"
        if job["at"] == "buy":
            job.setdefault("m", self.body(key, min(job["q"], job["left"]), B.cents(lim * (1 + CAP)), sd, "M", now))
            new = self.send(job["m"])
            job.update(at="market", id=new["id"]) if new else job.update(at="back")
            if new:
                self.old.add(new["id"])
        if job["at"] == "market":
            o = self.wait(job["id"], FILL)
            if o is None:
                self.api.cancel(job["id"])
                o = self.wait(job["id"], 20)
                if o is None:
                    return
            n = B.fnum(o.get("filled_qty"))
            if n > 0:
                self.bought.add(key)
            job["left"] = int((job["left"] * lim - n * B.fnum(o.get("filled_avg_price"))) / lim + 1e-9)       # das übrige Geld
            if o["status"] == "filled" or job["left"] < 1:
                self.limbo.pop(key)
                return
            job["at"] = "back"
        job.setdefault("l", self.body(key, job["left"], B.cents(lim), sd, "L", now))
        if self.send(job["l"]) is None:
            self.err += 1
        self.limbo.pop(key)

    @staticmethod
    def body(key, q, lim, sd, kind, now):
        sig, sym = key
        d = {"symbol": sym, "qty": str(int(q)), "side": "buy", "type": "limit", "limit_price": B.px_s(lim), "time_in_force": "day",
             "client_order_id": B.cid("dip", "B", sig, sym, f"{kind}{now.tz_convert(B.NY):%H%M%S}")}
        if sd and lim - sd > 0.01:
            d.update(order_class="oto", stop_loss={"stop_price": B.px_s(B.cents(lim - sd))})
        return d


def dist(o):
    """Abstand Limit → Not-Stop der Order (4 × ATR), 0 ohne Stop."""
    for q in o.get("legs") or []:
        if B.fnum(q.get("stop_price")):
            return B.fnum(o["limit_price"]) - B.fnum(q["stop_price"])
    return 0.0


# ================================================================ Schicht
def shift(watches, clock, say, budget, prices=minutes, sleep=time.sleep, every=EVERY, timer=time.time):
    """Eine Schicht des GitHub-Jobs → True, wenn eine weitere Schicht heute noch gebraucht wird. clock() = Alpacas /clock."""
    t0 = timer()
    left = (lambda: budget - (timer() - t0))

    def at():
        for k in range(10):                                          # eine Störung bei Alpaca beendet die Schicht nicht
            try:
                c = clock()
                return c, pd.Timestamp(c["timestamp"]).tz_convert(B.NY)
            except B.BotError:
                if k == 9:
                    raise
                sleep(30)

    c, now = at()
    if not c["is_open"]:
        wait = (pd.Timestamp(c["next_open"]) - now).total_seconds()
        if wait > left():
            same = pd.Timestamp(c["next_open"]).tz_convert(B.NY).date() == now.date()
            say("The US market opens later today — the next shift watches" if same else "The US market is closed — nothing to watch")
            if not same:
                return False
            sleep(max(0, left()))
            return True
        say(f"Waiting {wait / 60:.0f} minutes for the US market to open")
        sleep(wait + 60)
        c, now = at()
    n, bad = 0, 0
    while c["is_open"] and left() > 150:
        end = (pd.Timestamp(c["next_close"]) - now).total_seconds()
        if end < 180:                                                # die letzten Minuten: nichts mehr umbauen
            return done(watches, say, n, bad, False, now)
        rows = []
        for w in watches:
            try:
                rows.append((w, w.open_buys()))
            except Exception:
                bad += 1
        bars = prices(sorted({B.parse(o)[3] for _, r in rows for o in r} | {k[1] for w in watches for k in w.limbo}), now)
        for w, r in rows:
            try:
                w.look(now, bars, r)
            except Exception:
                bad += 1
        n += 1
        sleep(every if any(r for _, r in rows) or any(w.limbo for w in watches) else 300)
        c, now = at()
    return done(watches, say, n, bad, bool(c["is_open"]), now)


def done(watches, say, n, bad, more, now):
    for w in watches:
        w.close(now)
    t = (lambda f: sum(len(getattr(w, f)) for w in watches))
    say(f"{n} looks · dip limit orders watched: {t('keys')} · limit touched: {t('hit')} · bought at the market price: "
        f"{t('bought')} · price too far away at least once (limit order stays): {t('far')}"
        + (f" · problems: {bad + sum(w.err for w in watches)}" if bad or any(w.err for w in watches) else ""))
    return more
