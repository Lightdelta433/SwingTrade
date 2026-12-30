"""
========================================================================
 PULSE → KRAKEN BOT  (kraken_bot.py)  —  v1.3 · nur Papierkonto
========================================================================
Drei getrennte Papierkonten auf den Kursen der Kraken-Perpetuals (BTC,
ETH, SOL, XRP, long und short, höchstens 100 % investiert, kein Hebel):

  ichimoku  nur Ichimoku-Wolke        (Lab: cloud_bo)
  donchian  nur Donchian ATR          (Lab: donch_atr)
  duo       beide in einem Konto, je zur Hälfte (Lab: trend_duo)

So zeigt sich, ob jede Regel für sich trägt und ob das Zusammenlegen hilft.

Seit v1.2 dazu zwei Konten mit der zweiten Krypto-Regel (kraken_rank.py),
eigener Start "start2" in kraken_bot.json:

  strength  nur Strong / Weak (4 stärkste Coins long, 4 schwächste short)
  half      ein Konto: zur Hälfte Ichimoku, zur Hälfte Strong / Weak
  bollhalf  v1.3, ein Konto: zur Hälfte Bollinger ("Bänder öffnen sich", btlab bb_open), zur Hälfte Strong / Weak

Kraken hat für EU-Kunden kein festes Übungskonto. Deshalb rechnet der Bot
sein Papierkonto selbst: bei jedem Lauf vom festen Startdatum an neu, aus
den öffentlichen Tageskerzen und Funding-Sätzen von Kraken. Kein Konto,
kein Schlüssel, kein Speicher nötig — und der Bot sendet nirgends Orders.

Regeln, Größen und Kosten sind dieselben Funktionen wie im Backtest Lab;
dazu kommt das Funding, das Kraken stündlich abrechnet. Trades zählen erst
ab dem Startdatum, eine schon laufende Bewegung wird nicht nachgekauft.

  python kraken_bot.py check    Kraken-Daten und Kontraktgrößen prüfen
  python kraken_bot.py run      Papierkonto berechnen und Bericht zeigen
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import kraken_rank as KR                # noqa: E402
from btlab import config as C            # noqa: E402
from btlab import metrics as mt          # noqa: E402
from btlab import sim as S               # noqa: E402

BOT_VERSION = "1.3"
API = "https://futures.kraken.com"
COINS = {"BTC-USD": "PF_XBTUSD", "ETH-USD": "PF_ETHUSD", "SOL-USD": "PF_SOLUSD", "XRP-USD": "PF_XRPUSD"}
SIZING = dict(model="risk", risk_pct=2.0, max_pos=25.0, max_gross=100.0)      # wie im Lab: 2 % Risiko, höchstens 25 % je Position
RULES = {                               # dieselben Einstellungen, die trend_duo für seine beiden Hälften benutzt
    "ichimoku": ("Ichimoku only", "cloud_bo", dict(tf="1d", mode="any", min_in=0, exit="far", stop_line="near", stop_pct=1.5,
                                                   stop_trail="on", conf_n=1, brk_min=1.5, macd="zero"), {}),
    "donchian": ("Donchian only", "donch_atr", dict(n_entry=55, ema_n=50, atr_n=14, atr_avg_n=50, atr_ratio=0.8, stop_k=2.0),
                 dict(trail="channel", ch_n=20)),
    "duo": ("Both together", "trend_duo", {}, {}),
}
BOLL = ("Bollinger", "bb_open", dict(bb_n=20, bb_k=2.0, opening="on", exit="opp", stop_k=2.0), {})
RANK = {"strength": ("Strong / weak only", 1.0, "ichimoku"), "half": ("Half Ichimoku, half strong / weak", 0.5, "ichimoku"),
        "bollhalf": ("Half Bollinger, half strong / weak", 0.5, "boll")}          # Name, Anteil von Strong / Weak, andere Hälfte
YEARS = 2                               # Vorlauf der Simulation, damit laufende Bewegungen erkannt werden
WARM = 470                              # Tage Anlauf für Durchschnitte und Wolke


class BotError(RuntimeError):
    pass


# ================================================================ Kraken (nur öffentliche Daten)
def get(path, **params):
    import requests
    last = ""
    for k in range(5):
        try:
            r = requests.get(API + path, params=params, timeout=40, headers={"User-Agent": "pulse-paper-bot"})
            if r.status_code == 200:
                return r.json()
            last = f"HTTP {r.status_code}"
        except Exception as ex:
            last = type(ex).__name__
        time.sleep(3 * (k + 1))
    raise BotError(f"Kraken did not answer ({path}): {last}")


def candles(contract, start):
    """Tageskerzen (UTC) seit start, die laufende Kerze von heute ist die letzte."""
    rows, a = {}, int(pd.Timestamp(start).timestamp())
    for _ in range(20):
        j = get(f"/api/charts/v1/trade/{contract}/1d", **{"from": a, "to": int(time.time())})
        got = j.get("candles") or []
        for x in got:
            rows[int(x["time"]) // 86400000] = [float(x[k]) for k in ("open", "high", "low", "close", "volume")]
        if not j.get("more_candles") or not got:
            break
        a = int(got[-1]["time"]) // 1000 + 86400
    if not rows:
        raise BotError(f"No candles for {contract}")
    d = sorted(rows)
    df = pd.DataFrame([rows[k] for k in d], index=pd.DatetimeIndex(np.asarray(d, "datetime64[D]").astype("datetime64[ns]")),
                      columns=["Open", "High", "Low", "Close", "Volume"])
    return df[(df["Open"] > 0) & (df["Low"] > 0)]


def funding(contract, start):
    """Summe der stündlichen Funding-Sätze je UTC-Tag (positiv: Longs zahlen an Shorts)."""
    r = get("/derivatives/api/v3/historical-funding-rates", symbol=contract).get("rates") or []
    d = pd.DatetimeIndex([pd.Timestamp(x["timestamp"]).tz_convert("UTC").tz_localize(None).normalize() for x in r])
    s = pd.Series([float(x["relativeFundingRate"]) for x in r], index=d, dtype=float)
    s = s[s.index >= pd.Timestamp(start)]
    return s.groupby(level=0).sum()


class Source:
    """Kursquelle für btlab.sim.run."""
    name = "kraken"

    def __init__(self, data):
        self.data = data

    def load(self, tickers, start, end, progress=None):
        a, b = pd.Timestamp(start), pd.Timestamp(end)
        return {t: df[(df.index >= a) & (df.index <= b)] for t, df in self.data.items() if t in tickers}

    def last_date(self):
        return max(df.index[-1] for df in self.data.values())


# ================================================================ Signale und Papierkonto
def raw_trades(data, rule="duo"):
    """Alle Trades der Regel mit den internen Feldern des Labs (Teilverkäufe, Tageswerte, Stop-Abstand)."""
    got, keep = {}, S.mt.side_returns

    def tap(trades, cal, sz):
        got.update(trades=trades, sz=dict(sz))
        return keep(trades, cal, sz)

    _, key, par, ex = BOLL if rule == "boll" else RULES[rule]
    cfg = C.default_cfg(strategy=key, universe="custom", tickers=list(COINS), years=YEARS, holdout=0, sizing=SIZING, params=par, exits=ex,
                        direction="both")
    S.mt.side_returns = tap
    try:
        S.run(cfg, Source(data), fetch_universe=False, run_checks=False)
    finally:
        S.mt.side_returns = keep
    return got["trades"], got["sz"]


def account(trades, days, sz, fund=None, share=1.0, extra=None):
    """Tagesweises Konto wie metrics.risk_returns (Modell "risk"), dazu Funding → (Kontostand, offene Positionen, Trades, Funding).
    share: Anteil dieser Regel am Konto; extra: zweite Regel im selben Konto (kraken_rank.Book)."""
    risk, mx, gross = (float(sz[k]) / 100.0 * share for k in ("risk_pct", "max_pos", "max_gross"))
    by = {}
    for t in trades:
        by.setdefault(t["_entry_ts"], []).append(t)
    eq, op, out, book, paid = 1.0, [], [], [], 0.0
    for d in days:
        for t in mt.rank_day(by.get(d, []), sz.get("rank", "mom_vol")):
            sd = t["_sd"] / t["entry_price"]
            w = (min(mx, risk / sd) if sd > 0 else mx) * t.get("invest_frac", 1.0)
            w = max(0.0, min(w, gross - sum(o["lab"] for o in op) / eq))
            if w > 1e-6:
                op.append({"t": t, "w": w, "cap": w * eq, "val": w * eq, "lab": w * eq, "path": mt._unit_path(t), "pl": 0.0, "fund": 0.0})
                book.append(op[-1])
        pnl = extra.step(d, eq) if extra is not None else 0.0
        for o in op:
            t, r = o["t"], o["path"].get(d, 0.0)
            x = o["cap"] * r
            f = 0.0
            if fund is not None and not (t["_exit_ts"] == d and t.get("_planned")):      # zur Eröffnung verkauft: kein Funding mehr
                f = -o["val"] * (1.0 if t["side"] == "Long" else -1.0) * float(fund.get(t["ticker"], {}).get(d, 0.0))
            o["pl"] += x + f
            o["fund"] += f
            paid += f
            pnl += x + f
            o["val"] = max(0.0, o["val"] + x * (1.0 if t["side"] == "Long" else -1.0))       # Kontraktwert, Grundlage des Fundings
            o["lab"] += x                                                                   # belegtes Geld, gezählt wie im Lab
        eq = max(1e-9, eq + pnl)
        out.append(eq)
        op = [o for o in op if o["t"]["_exit_ts"] > d or (o["t"]["_exit_ts"] == d and is_open(o["t"]) and d == days[-1])]
    return pd.Series(out, index=pd.DatetimeIndex(days)), op, book, paid


def is_open(t):
    return str(t.get("exit_reason") or "").startswith("Still open")


def report(cfg, data, fund, rule="duo"):
    start, cap = pd.Timestamp(cfg["start"]), float(cfg["capital"])
    trades, sz = raw_trades(data, rule)
    days = [d for d in data["BTC-USD"].index if d >= start]
    now = data["BTC-USD"].index[-1]
    if not days:
        return {"wait": str(start.date())}
    mine = [t for t in trades if t["_entry_ts"] >= start]
    eq, op, book, paid = account(mine, days, sz, fund)
    e = np.r_[1.0, eq.to_numpy()]
    rows = []
    for o in op:
        t = o["t"]
        name = "Donchian" if rule == "donchian" or "Donchian" in t["setup"] else "Ichimoku"
        rows.append({"coin": t["ticker"].split("-")[0], "side": t["side"], "rule": name,
                     "since": str(t["_entry_ts"].date()), "entry": t["entry_price"], "last": float(data[t["ticker"]]["Close"].iloc[-1]),
                     "money": o["val"] * cap, "pl": o["pl"] * cap})
    done = [o for o in book if not is_open(o["t"])]
    return {"day": str(now.date()), "start": str(start.date()), "capital": cap, "equity": float(eq.iloc[-1]) * cap,
            "dd": float((e / np.maximum.accumulate(e)).min() - 1.0) * 100.0, "open": rows, "closed": len(done),
            "won": sum(o["pl"] > 0 for o in done), "funding": paid * cap}


def report_rank(cfg, data, fund, state, live, rule):
    """Konto mit der Strong/Weak-Regel, allein oder zur Hälfte mit Ichimoku bzw. Bollinger."""
    start, cap, (_, share, other) = pd.Timestamp(cfg["start2"]), float(cfg["capital"]), RANK[rule]
    days = [d for d in data["BTC-USD"].index if d >= start]
    if not days:
        return {"wait": str(start.date())}
    trades, sz = raw_trades(data, other)
    mine = [t for t in trades if t["_entry_ts"] >= start] if share < 1 else []
    bk = KR.Book(state, share, live)
    eq, op, book, paid = account(mine, days, sz, fund, 1.0 - share, bk)
    e = np.r_[1.0, eq.to_numpy()]
    rows = [{"coin": o["t"]["ticker"].split("-")[0], "side": o["t"]["side"], "rule": other.replace("boll", "Bollinger").replace("ichi", "Ichi"),
             "since": str(o["t"]["_entry_ts"].date()), "entry": o["t"]["entry_price"], "last": float(data[o["t"]["ticker"]]["Close"].iloc[-1]), "money": o["val"] * cap, "pl": o["pl"] * cap}
            for o in op]
    rows += [{"coin": c, "side": o["side"], "rule": "Strong / weak", "since": o["since"], "entry": o["entry"], "last": o.get("last") or o["entry"],
              "money": abs(bk.val.get(c, 0.0)) * cap, "pl": o["pl"] * cap} for c, o in sorted(bk.pos.items(), key=lambda x: x[1]["side"])]
    done = [o["pl"] for o in book if not is_open(o["t"])] + [o["pl"] for o in bk.done]
    return {"day": str(days[-1].date()), "start": str(start.date()), "capital": cap, "equity": float(eq.iloc[-1]) * cap,
            "dd": float((e / np.maximum.accumulate(e)).min() - 1.0) * 100.0, "open": rows, "closed": len(done), "won": sum(x > 0 for x in done),
            "funding": (paid + bk.paid) * cap, "curve": eq}


def text(reps):
    """Bericht: Vergleich der Konten, darunter die offenen Positionen je Konto."""
    first = next(iter(reps.values()))
    if "wait" in first:
        return f"The paper accounts start on {first['wait']} (UTC) — nothing to report yet."
    px = (lambda x: f"{x:,.0f}" if x >= 1000 else f"{x:,.2f}" if x >= 10 else f"{x:,.4f}")
    out = [f"**{first['day']}** · paper accounts, {first['capital']:,.0f} $ each · Kraken prices, no real orders",
           "",
           "| Account | Since | Money | Change | Largest drop | Closed trades | Winners | Open | Funding |",
           "|---|---|---|---|---|---|---|---|---|"]
    names = {k: v[0] for k, v in (RULES | RANK).items()}
    for k, r in reps.items():
        if "wait" in r or "error" in r:
            out.append(f"| {names[k]} | {r.get('wait') or r['error']} | – | – | – | – | – | – | – |")
            continue
        out.append(f"| {names[k]} | {r['start']} | {r['equity']:,.0f} $ | {(r['equity'] / r['capital'] - 1) * 100:+.1f} % | {r['dd']:.1f} % | "
                   f"{r['closed']} | {r['won']} | {len(r['open'])} | {r['funding']:+,.0f} $ |")
    for k, r in reps.items():
        if "open" not in r:
            continue
        out += ["", f"**{names[k]} — open positions**", ""]
        if not r["open"]:
            out.append("None — waiting for the next signal.")
            continue
        out += ["| Coin | Direction | Rule | Since | Entry | Now | Size | Profit |", "|---|---|---|---|---|---|---|---|"]
        for x in r["open"]:
            out.append(f"| {x['coin']} | {x['side']} | {x['rule']} | {x['since']} | {px(x['entry'])} | {px(x['last'])} | "
                       f"{x['money']:,.0f} $ | {x['pl']:+,.0f} $ |")
    return "\n".join(out)


def load():
    a = pd.Timestamp.now(tz="UTC").tz_localize(None).normalize() - pd.DateOffset(years=YEARS) - pd.Timedelta(days=WARM)
    data = {t: candles(c, a) for t, c in COINS.items()}
    today = pd.Timestamp.now(tz="UTC").tz_localize(None).normalize()      # fehlt eine Kerze: abbrechen statt falsch rechnen
    late = [t for t, df in data.items() if (today - df.index[-1]).days > 1 or len(df) < 560]
    if late:
        raise BotError("Candles are missing or old: " + ", ".join(late))
    end = min(df.index[-1] for df in data.values())
    return {t: df[df.index <= end] for t, df in data.items()}


def main(argv=None):
    mode = ((argv or sys.argv[1:]) or ["run"])[0]
    if mode not in ("check", "run"):
        sys.exit(__doc__)
    with open(os.path.join(HERE, "kraken_bot.json"), encoding="utf-8") as fh:
        cfg = json.load(fh)
    try:
        data = load()
        back = data["BTC-USD"].index[-1] - pd.Timedelta(days=270)            # Rückblick zur Kontrolle der Daten (check)
        fund = {t: funding(c, back if mode == "check" else cfg["start"]) for t, c in COINS.items()}
        if mode == "check":
            ins = {x["symbol"]: x for x in get("/derivatives/api/v3/instruments").get("instruments", [])}
            for t, c in COINS.items():
                df, x = data[t], ins.get(c, {})
                lot = 10.0 ** -float(x.get("contractValueTradePrecision", 0))
                last = float(df["Close"].iloc[-1])
                print(f"{t}: {len(df)} days {df.index[0].date()} – {df.index[-1].date()} · price {last:,.4f} · smallest order {lot:g} = "
                      f"{lot * last:,.2f} $ · funding last 30 days {fund[t].tail(30).sum() * 100:+.2f} %")
            print("Look back only, not the paper accounts:")
            for k in RULES:
                r = report(dict(cfg, start=str(back.date())), data, fund, k)
                print(f"  {RULES[k][0]}: since {r['start']} {(r['equity'] / r['capital'] - 1) * 100:+.1f} %, largest drop {r['dd']:.1f} %, "
                      f"{r['closed']} closed trades, {len(r['open'])} open, funding {r['funding']:+,.0f} $")
            state, live = KR.build(sys.modules[__name__], str(back.date()), {"days": {}})
            for k in RANK:
                r = report_rank(dict(cfg, start2=str(back.date())), data, fund, state, live, k)
                print(f"  {RANK[k][0]}: since {r['start']} {(r['equity'] / r['capital'] - 1) * 100:+.1f} %, largest drop {r['dd']:.1f} %, "
                      f"{r['closed']} closed trades, {r['won']} won, {len(r['open'])} open, funding {r['funding']:+,.0f} $")
                m = r["curve"].resample("ME").last()
                print("    by month:", ((m / m.shift(1).fillna(1.0) - 1) * 100).round(1).tolist())
            end = state["days"][max(state["days"])]
            print("  last choice:", max(state["days"]), "long", ", ".join(end["L"]), "· short", ", ".join(end["S"]))
            return 0
        reps = {k: report(cfg, data, fund, k) for k in RULES}
        path, state = os.environ.get("RANK_STATE", ""), None
        try:                                                                  # fällt Binance aus, laufen die anderen Konten normal weiter
            state, live = KR.build(sys.modules[__name__], cfg["start2"], KR.read(path))
            reps.update({k: report_rank(cfg, data, fund, state, live, k) for k in RANK})
            if path:
                KR.write(state, path)
        except Exception as ex:
            print(f"Strong / weak accounts not updated today: {type(ex).__name__}: {str(ex)[:200]}")
            reps.update({k: {"error": "data missing today, the next run catches up"} for k in RANK})
        if path:                                                              # Tagebuch je Regel (journal.py), darf die Konten nie stören
            try:
                import journal
                journal.crypto(sys.modules[__name__], data, cfg, state, os.path.join(os.path.dirname(path), "journal", "crypto.json"))
            except Exception as ex:
                print(f"Journal not written today: {type(ex).__name__}: {str(ex)[:200]}")
    except BotError as ex:
        print(f"Stopped: {ex}")
        return 1
    txt = text(reps)
    print(txt)
    f = os.environ.get("GITHUB_STEP_SUMMARY")
    if f:
        with open(f, "a", encoding="utf-8") as fh:
            fh.write("## Kraken paper accounts\n\n" + txt + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
