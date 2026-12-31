"""
========================================================================
 PULSE → BOT FÜR NUTZERKONTEN  (users_bot.py)  —  v5.77 · nur Demo
========================================================================
Handelt auf den Demo-Konten, die Nutzer in Pulse verbunden haben (connect.py) und bei denen sie den Bot eingeschaltet haben — mit
genau den Anteilen, die im gespeicherten Plan stehen. Läuft als GitHub Action (.github/workflows/users-bot.yml).

  python users_bot.py alpaca    Dip und Breakout        (Regeln und Orders: alpaca_bot.py)
  python users_bot.py okx       Ichimoku und Donchian   (Regeln und Orders: okx_bot.py)
  python users_bot.py watch     während der US-Sitzung: berührte, aber nicht gefüllte Dip-Limits zum Marktpreis kaufen (dip_watch.py)
  python users_bot.py orders    nur nachsehen: wie viele Alpaca-Kauforders der letzten Abende gefüllt sind (keine Orders, nur Anzahlen)

  * Kurse und Signale werden einmal gerechnet und für alle Konten benutzt.
  * Gelesen wird pulse/brokers.json im privaten Datenspeicher; geschrieben wird NUR pulse/bot_status_<Plattform>.json (die App liest
    es für die Statuszeile). So gibt es je Datei genau einen Schreiber.
  * Echte Konten ("…:real") kommen hier nie an: connect.bot_accounts liefert nur Demo-Verbindungen, und alpaca_bot / okx_bot kennen
    nur Demo-Adressen.
  * Das Konto, das schon der Bot des Besitzers handelt, und ein doppelt verbundenes Konto werden ausgelassen. Lehnt Alpaca den Schlüssel
    des Besitzer-Bots ab (HTTP 401, zweimal) oder fehlt er, handelt dieser Bot auch das Besitzer-Konto nach dem Plan aus Pulse und
    übergibt die Dip-Signale an das Nachrichten-Tagebuch (gleiche Order-Namen, offene Trades laufen weiter).
  * Öffentliches Protokoll: nur Anzahlen, keine Schlüssel, Namen, Aktien oder Beträge.

Secrets: PULSE_STORE_REPO und PULSE_STORE_TOKEN (dieselben Werte wie [pulse_store] in den Streamlit Secrets), dazu PULSE_VAULT_KEY,
falls er dort steht. Ohne sie tut das Programm nichts.
"""
import json
import os
import sys
import time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import backend as bk                    # noqa: E402
import connect as cx                    # noqa: E402

USERS_BOT_VERSION = "5.79"
MAX_SEC = 32 * 60                       # danach übernimmt der nächste Lauf den Rest
SHIFT = 338 * 60                        # eine Schicht des Dip-Wächters (GitHub beendet Jobs nach 6 Stunden)
KEY_RETRY = 20                          # Sekunden zwischen zwei Prüfungen des Besitzer-Schlüssels
AGAIN = "The bot could not finish. It tries again at the next run."
OWNER = "This account is already traded by the bot of the Pulse owner."
TWICE = "This account is linked twice. The bot trades it only once."


def configure():
    """Datenspeicher aus der Umgebung → False, wenn noch nichts eingerichtet ist."""
    e = {k: os.environ.get("PULSE_STORE_" + k.upper(), "").strip() for k in ("repo", "token", "branch", "dir")}
    if e["repo"] and e["token"]:
        bk.configure({"store": e})
        return True
    return os.environ.get("PULSE_LOCAL_STORE") == "1"            # Tests, eigener Computer


def read_state(pid):
    try:
        if bk.store_mode() != "github":
            return bk._local_read(cx.STATUS[pid]) or {}
        import base64
        r = bk._gh("GET", cx.STATUS[pid])
        return json.loads(base64.b64decode(r.json().get("content") or "").decode("utf-8") or "{}") if r.status_code == 200 else {}
    except Exception:
        return {}


def write_state(pid, users):
    d = {"v": 1, "ts": int(time.time()), "users": users}
    if bk.store_mode() != "github":
        return bk._local_write(cx.STATUS[pid], d)
    try:
        r = bk._gh("GET", cx.STATUS[pid])
        return bk._gh_put(cx.STATUS[pid], d, r.json().get("sha") if r.status_code == 200 else None)[0]
    except Exception:
        return False


def done(old, plan, day):
    """Heute schon erledigt, mit genau diesem Plan? — oder Bot aus und nichts mehr offen."""
    if not old or old.get("err") or int(old.get("pv") or 0) != plan["pv"]:
        return False
    if old.get("day") == day:
        return True
    return not plan["bot"] and not any(v.get("open") or v.get("waiting") for v in (old.get("strats") or {}).values())


def account_ids(accs, get, mine):
    """Kontonummer je Verbindung lesen → (nutzbare Konten, {uid: Fehlertext}). mine: Nummer des Besitzer-Kontos."""
    good, bad, seen = [], {}, set()
    for uid, cid, c, plan in accs:
        try:
            api, no = get(c)
        except Exception as ex:
            bad[uid] = why(cid, ex)
            continue
        if no and no == mine:
            bad[uid] = OWNER
        elif no and no in seen:
            bad[uid] = TWICE
        else:
            seen.add(no)
            good.append((uid, api, plan))
    return good, bad


def why(pid, ex):
    """Fehler in einem Satz für den Nutzer — nie die Antwort der Plattform selbst."""
    code = getattr(ex, "code", "")
    if pid == "okx":
        if code in ("50119", "50111"):
            return "OKX Europe does not know this key. The bot works with demo accounts of my.okx.com only."
        if code in ("50120", "50124"):
            return "This key may not trade. Create a demo key with the permission Trade and the market Expiry, then connect again."
        if code in ("50101", "50105", "50113", "50110"):
            return "OKX no longer accepts this key. Please connect again."
    if "accept the keys" in str(ex) or "paper key" in str(ex):
        return "Alpaca no longer accepts this key. Please connect again."
    return AGAIN


# ================================================================ Alpaca
def run_alpaca(accs, old, say, now=None, provider=None, api_of=None):
    """→ {uid: Status}. provider und api_of nur für Tests."""
    import alpaca_bot as B
    import pandas as pd
    api_of = api_of or (lambda c: B.Alpaca(c["key"], c["secret"]))
    own_, mine = None, None
    k, s = os.environ.get("ALPACA_KEY_ID", "").strip(), os.environ.get("ALPACA_SECRET_KEY", "").strip()
    for wait in (KEY_RETRY, 0):
        if not (k and s) or mine:
            break
        try:
            own_ = B.Alpaca(k, s)
            mine = own_.account().get("account_number")
        except Exception as ex:
            own_ = None
            if "HTTP 401" not in str(ex):                            # Störung, nicht der Schlüssel → siehe unten
                break
            if wait:
                time.sleep(wait)
                continue
            # Zweimal abgelehnt: mit diesem Schlüssel kann auch der Bot des Besitzers nicht mehr handeln, also keine Doppelsteuerung
            say("The owner's own Alpaca key no longer works — only the accounts linked in Pulse are traded")
            k = s = ""

    def get(c):
        api = api_of(c)
        return api, api.account().get("account_number")

    # Ohne die Nummer des Besitzer-Kontos ließe sich eine Doppelsteuerung nicht ausschließen → dann lieber nicht handeln
    if k and s and not mine:
        say("The owner's account did not answer — nothing was done, the next run tries again")
        return {}
    good, bad = account_ids(accs, get, mine)
    pv = {uid: plan["pv"] for uid, _, _, plan in accs}
    res = {uid: {"ts": int(time.time()), "pv": pv[uid], "err": t} for uid, t in bad.items()}
    if not good:
        return res
    now = now or good[0][1].now()
    day, nxt = B.session(good[0][1], now)
    if day is None:
        say(f"Nothing to do: {nxt}")
        return {}
    d = str(day.date())
    todo = [x for x in good if not done(old.get(x[0]), x[2], d)]
    if not todo:
        say(f"{d}: every account is already done")
        return res
    books, held, t0 = {}, set(), time.time()
    for uid, api, plan in todo:
        try:
            books[uid] = {p["sym"] for p in B.ledger(api.orders()).values() if p["qty"] > 0}
            held |= books[uid]
        except Exception as ex:
            res[uid] = {"ts": int(time.time()), "pv": plan["pv"], "err": why("alpaca", ex)}
    if not provider:
        # Kurse mit dem Schlüssel des Besitzers oder von Yahoo — nie mit den Schlüsseln der Nutzer
        data = B.load_prices(own_, day, now, held) if own_ else B.yahoo_prices(day, held)
        B.check_prices(data, day)
        sig = B.signals(data, day)
        provider = (lambda *_: (data, sig))
    told = False
    for uid, api, plan in todo:
        if uid in res or time.time() - t0 > MAX_SEC:
            continue
        st = {"ts": int(time.time()), "pv": plan["pv"], "day": d}
        try:
            rep = B.run(api, {"share": plan["alloc"]}, lambda *a, **k: None, now=pd.Timestamp(now), stop_buys=not plan["bot"],
                        provider=provider)
            if "skip" in rep:
                continue
            if not (k and s) and not told:                           # Bot des Besitzers ruht → Dip-Signale fürs Nachrichten-Tagebuch
                told = B.write_signals(rep, os.environ.get("SIGNAL_FILE", "").strip())
            st["strats"] = {n: {f: v.get(f, 0) for f in ("open", "selling", "signals", "waiting", "new")}
                            for n, v in rep["kassen"].items() if plan["alloc"].get(n) or v["open"] or v["waiting"]}
            if rep["errors"]:
                st["err"] = AGAIN
            elif rep["rejected"]:
                st["note"] = f"Alpaca refused {rep['rejected']} buy order(s)"
        except Exception as ex:
            st["err"] = why("alpaca", ex)
        res[uid] = st
    return res


def order_counts(accs, say, api_of=None):
    """Kontrolle ohne Handel: Kaufversuche des Bots je Signaltag, über alle Konten zusammen — nur Anzahlen (öffentliches Protokoll).
    Mehrere Orders zu einem Signal (dip_watch.py: Limit → Marktkauf) zählen einmal, mit dem letzten Stand."""
    import alpaca_bot as B
    api_of = api_of or (lambda c: B.Alpaca(c["key"], c["secret"]))
    n, lost = {}, 0
    for _, _, c, _ in accs:
        try:
            rows = api_of(c).orders()
        except Exception:
            lost += 1
            continue
        for p in B.ledger(rows).values():
            o = p["buy"]
            if o is None:
                continue
            st = str(o.get("status"))
            what = "bought" if st == "filled" else "partly bought" if p["bq"] > 0 else "waiting" if st in B.OPEN else \
                "refused" if st == "rejected" else "not bought"
            if p["bq"] > 0 and any(len(z := str(x.get("client_order_id")).split("_")) > 5 and z[5][:1] == "M" and
                                   B.fnum(x.get("filled_qty")) for x in p["buys"]):
                what += " (at the market price)"
            d = n.setdefault((p["sig"], p["kasse"]), {})
            d[what] = d.get(what, 0) + 1
    for (day, ks), d in sorted(n.items())[-8:]:
        say(f"{day} {B.NAMES[ks]}: {sum(d.values())} buy orders · " + " · ".join(f"{v} {w}" for w, v in sorted(d.items())))
    if not n:
        say("No buy orders of the bot found")
    if lost:
        say(f"{lost} account(s) did not answer")


def run_watch(accs, say, api_of=None, budget=SHIFT, **kw):
    """Dip-Wächter für alle Konten mit eingeschaltetem Bot und Dip-Anteil → True, wenn heute noch eine Schicht nötig ist."""
    import alpaca_bot as B
    import dip_watch as W
    api_of = api_of or (lambda c: B.Alpaca(c["key"], c["secret"]))
    w, seen, lost = [], set(), 0
    for _, _, c, plan in accs:
        if not plan["bot"] or not plan["alloc"].get("dip"):
            continue
        try:
            api = api_of(c)
            no = api.account().get("account_number")
        except Exception:
            lost += 1
            continue
        if no not in seen:
            seen.add(no)
            w.append(W.Watch(api, **({"sleep": kw["sleep"]} if "sleep" in kw else {})))
    say(f"Demo accounts with the dip strategy: {len(w)}" + (f" · did not answer: {lost}" if lost else ""))
    if not w:
        return False
    return W.shift(w, lambda: w[0].api._get(B.PAPER, "/clock"), say, budget, **kw)


# ================================================================ OKX
def run_okx(accs, old, say, now=None, want=None, api_of=None):
    import okx_bot as O
    api_of = api_of or (lambda c: O.Okx(c["key"], c["secret"], c["phrase"]))
    now = now or datetime.now(timezone.utc)
    mine = None
    keys, miss = O.keys()
    if not miss:
        try:
            mine = (O.Okx(*keys).get("/api/v5/account/config") or [{}])[0].get("uid")
        except Exception:
            say("The owner's account did not answer — nothing was done, the next run tries again")
            return {}

    def get(c):
        api = api_of(c)
        return api, (api.get("/api/v5/account/config") or [{}])[0].get("uid")

    d, pv, t0 = f"{now:%Y-%m-%d}", {uid: plan["pv"] for uid, _, _, plan in accs}, time.time()
    accs = [a for a in accs if not done(old.get(a[0]), a[3], d)]
    if not accs:
        say(f"{d}: every account is already done")
        return {}
    good, bad = account_ids(accs, get, mine)
    res = {uid: {"ts": int(time.time()), "pv": pv[uid], "err": t} for uid, t in bad.items()}
    if not good:
        return res
    if want is None:
        import kraken_bot as K
        with open(os.path.join(HERE, "okx_bot.json"), encoding="utf-8") as fh:
            start = json.load(fh)["start"]
        want = O.lab(O.today_data(now), start, {t: K.funding(c, start) for t, c in K.COINS.items()})
    for uid, api, plan in good:
        if time.time() - t0 > MAX_SEC:
            break
        st = {"ts": int(time.time()), "pv": plan["pv"], "day": d}
        share = {"I": plan["alloc"].get("ichi", 0), "D": plan["alloc"].get("donch", 0)}
        try:
            _, errs, rep = O.run(api, want, {"share": share}, now, stop_buys=not plan["bot"])
            n = {r: sum(h["rule"] == r for h in rep["open"].values()) for r in O.RULES}
            st["strats"] = {k: {"open": n[r]} for k, r in (("ichi", "I"), ("donch", "D")) if share[r] or n[r]}
            if rep["opened"] or rep["closed"]:
                st["note"] = f"opened {rep['opened']}, closed {rep['closed']}"
            if errs:
                st["err"] = AGAIN
        except Exception as ex:
            st["err"] = why("okx", ex)
        res[uid] = st
    return res


# ================================================================ Aufruf
def main(argv=None):
    pid = ((argv or sys.argv[1:]) or [""])[0]
    look, watch = pid == "orders", pid == "watch"
    pid = "alpaca" if look or watch else pid
    if pid not in cx.STATUS:
        sys.exit(__doc__)
    out = []

    def say(t):
        out.append(t)
        print(t, flush=True)

    bad = 0
    if not configure():
        say("Not set up yet: add the secrets PULSE_STORE_REPO and PULSE_STORE_TOKEN. Nothing was done.")
    else:
        try:
            accs = cx.bot_accounts(pid)
            if not bk.kv_loaded(cx.KV):
                say("The data store did not answer — nothing was done. Check PULSE_STORE_REPO and PULSE_STORE_TOKEN.")
                return 1
            if look:
                order_counts(accs, say)
                return 0
            if watch:
                more, f = run_watch(accs, say), os.environ.get("GITHUB_OUTPUT")
                if f and more:
                    with open(f, "a", encoding="utf-8") as fh:
                        fh.write("again=1\n")
                return note(out)
            if pid == "okx" and accs and os.environ.get("OKX_WAIT", "").strip() == "1":
                import okx_bot as O
                left = O.wait_night(datetime.now(timezone.utc))
                if left is None:
                    say("Too early — a later run trades after 00:00 UTC.")
                    return 0
                if left:
                    time.sleep(left)
                    bk._KV.pop(cx.KV, None)                          # Pläne nach dem Warten neu lesen
                    accs = cx.bot_accounts(pid)
            old = read_state(pid).get("users") or {}
            res = (run_alpaca if pid == "alpaca" else run_okx)(accs, old, say) if accs else {}
            keep = {u: old[u] for u in ((bk.kv_get(cx.KV) or {}).get("users") or {}) if u in old}
            ok = write_state(pid, {**keep, **res})
            bad = sum(bool(x.get("err")) for x in res.values())
            say(f"{cx.PROVIDERS[pid]['name']} demo accounts with the bot: {len(accs)} · worked on now: {len(res) - bad} · problems: {bad}"
                + ("" if ok else " · the status could not be saved"))
            bad = 0 if ok else 1                                     # ein falscher Nutzerschlüssel ist kein Fehler des Laufs
        except Exception as ex:
            say(f"Stopped: {ex}" if type(ex).__name__ == "BotError" else f"Stopped ({type(ex).__name__})")
            bad = 1
    return note(out, bad)


def note(out, code=0):
    f = os.environ.get("GITHUB_STEP_SUMMARY")
    if f:
        with open(f, "a", encoding="utf-8") as fh:
            fh.write("## Bot for user accounts\n\n" + "\n".join("- " + x for x in out) + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
