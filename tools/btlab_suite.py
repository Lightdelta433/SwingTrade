"""Backtest Lab v1.7 — Testreihe „Pulse-Regeln 2026/27 + Anlagemethoden“ in EINEM Prozess (der Signal-Cache wird
geteilt: Pattern breakout rechnet die teuren Formations-Kandidaten nur einmal, auch wenn Puffer / Chase / Schlusskerze
wechseln).

Lab-Regeln bleiben: jeder Lauf hat genau EINE Änderung gegenüber seinem Eltern-Lauf (Kette), der Hold-out bleibt
versiegelt (nur Entwicklungszeitraum in der Ausgabe), jeder Lauf zählt als Versuch im deflated Sharpe.

  python tools/btlab_suite.py --pickle market.pkl --universe-file universe.json --store runs --years 10 --workers 4
         [--only ai,flag] [--out suite_results.json]

Ergebnis: eine Zeile je Lauf (stdout + JSON-Datei)."""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

BASE_SIZING = {"model": "risk", "risk_pct": 1.0, "max_pos": 10.0, "max_gross": 100.0}
REGIME = ("+ volatility regime (VIX/VIX3M + eVRP, shorts ½)", {"sizing.volscale": "regime"})
TIME = ("+ time stop 10 trading days without TP1", {"exits.time": 14, "exits.time_mode": "no_tp1"})
CHAINS = {
    "ai": [("+ fakeout buffer 0.25 ATR", {"params.buf_atr": 0.25}),
           ("+ chase guard 1.5 ATR", {"params.chase_atr": 1.5}),
           ("+ breakout close in the upper half", {"params.close_pos": 0.5}),
           ("+ stop at least 1 ATR", {"exits.stop_min_atr": 1.0}),
           TIME],
    "donchian2": [],
    "flag": [TIME],
    "wavetrend": [TIME],
    "divergence": [TIME],
}
SIZING = [("Fixed 10,000 $ per trade (100,000 $ account)",
           {"sizing.model": "fixed", "sizing.amount": 10000, "sizing.capital": 100000}),
          ("10 % of the account per trade", {"sizing.model": "pct", "sizing.pos_pct": 10}),
          ("Equal split across all open signals", {"sizing.model": "equal"})]
KPIS = ("trades", "win_rate", "profit_factor", "total_return", "cagr", "max_drawdown", "sharpe", "sortino", "avg_r",
        "avg_days")


def apply(cfg, changes):
    import copy
    c = copy.deepcopy(cfg)
    for k, v in changes.items():
        grp, _, sub = k.partition(".")
        c.setdefault(grp, {})[sub] = v
    return c


def row(out, strategy, step, kind):
    r = out["rec"]
    m = r["metrics"]["dev"]
    ck = r.get("checks") or {}
    res = {"strategy": strategy, "step": step, "kind": kind, "run_id": r["run_id"], "parent": r.get("parent", ""),
           "verdict": r.get("verdict"), "change": [c["text"] for c in r.get("change") or []],
           "dsr": m.get("dsr"), "n_trials": m.get("n_trials"), "signals": r.get("signals"),
           "blocked": r.get("blocked"), "period": r.get("period"),
           "lookahead_ok": ck.get("lookahead_ok"), "sample": (ck.get("sample") or {}).get("text"),
           "exposure": m.get("exposure"), "seconds": (r.get("timing") or {}).get("total_s"),
           "universe": {k: r["universe"].get(k) for k in ("name", "source", "pit", "n", "error")},
           "tickers_used": len(r.get("tickers_used") or [])}
    for side in ("all", "long", "short"):
        res[side] = {k: m[side].get(k) for k in KPIS + ("skipped", "signals")}
    sz = r["cfg"]["sizing"]
    if sz.get("model") == "fixed":
        tr = m["all"].get("total_return") or 0.0
        res["end_value"] = float(sz.get("capital", 100000)) * (1 + tr / 100.0)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pickle", required=True)
    ap.add_argument("--universe-file", default="")
    ap.add_argument("--store", default="btlab_runs")
    ap.add_argument("--universe", default="sp500")
    ap.add_argument("--years", type=int, default=10)
    ap.add_argument("--holdout", type=int, default=20)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--only", default="")
    ap.add_argument("--tickers", default="", help="only with --universe custom (smoke tests)")
    ap.add_argument("--no-sizing", action="store_true")
    ap.add_argument("--prewarm", action="store_true", help="only build signals (disk cache), then stop")
    ap.add_argument("--budget", type=float, default=140.0, help="seconds for --prewarm")
    ap.add_argument("--max-runs", type=int, default=0, help="stop after N new runs (0 = all)")
    ap.add_argument("--cache", default="", help="disk cache folder for signals (BTLAB_CACHE_DIR)")
    ap.add_argument("--solo", action="store_true", help="each rule alone, parent = baseline (no chain)")
    ap.add_argument("--base-sizing", action="store_true", help="sizing methods on the baseline (rules off)")
    ap.add_argument("--best", default="", help="strategy:step1|step2 — baseline + only these rules (one per run)")
    ap.add_argument("--out", default="suite_results.json")
    a = ap.parse_args()
    if a.universe_file:
        os.environ["BTLAB_UNIVERSE"] = os.path.abspath(a.universe_file)
    if a.cache:
        os.environ["BTLAB_CACHE_DIR"] = os.path.abspath(a.cache)
    from btlab import config as C
    from btlab import data as D
    from btlab import sim
    from btlab import store as S
    st = S.LocalStore(a.store)
    src = D.PickleSource(a.pickle)
    rows = []
    if os.path.exists(a.out):
        with open(a.out, encoding="utf-8") as fh:
            rows = json.load(fh)
    done = {(x["strategy"], x["step"]) for x in rows}
    only = [s for s in a.only.split(",") if s] or list(CHAINS)
    if a.prewarm:                               # nur Signale vorberechnen (Zeitbudget), dann Ende
        for key in only:
            cfg = C.default_cfg(strategy=key, universe=a.universe, years=a.years, holdout=a.holdout, sizing=BASE_SIZING,
                                tickers=[t for t in a.tickers.split(",") if t])
            r = sim.run(cfg, src, store=None, fetch_universe=False, run_checks=False, workers=a.workers,
                        prewarm_only=True, budget=a.budget)
            print(f"prewarm {key}: {r['symbols']} symbols, {r['prewarm_left']} left", flush=True)
            if r["prewarm_left"]:
                return
        print("prewarm complete", flush=True)
        return
    new_runs = [0]

    class Stop(Exception):
        pass

    def run(cfg, parent, strategy, step, kind):
        if (strategy, step) in done:            # Wiederaufnahme: schon gerechnete Läufe nicht doppelt zählen
            prev = next(x for x in rows if x["strategy"] == strategy and x["step"] == step)
            return st.load_run(prev["run_id"])["rec"]
        h, pid = C.cfg_hash(cfg), (parent or {}).get("run_id", "")
        same = next((x for x in rows if x["run_id"].endswith("-" + h) and (x.get("parent") or "") == pid), None)
        if same is not None:                    # gleiche Einstellungen + gleicher Eltern-Lauf schon gerechnet → kein
            return st.load_run(same["run_id"])["rec"]   # zweiter Versuch (zählt sonst doppelt im deflated Sharpe)
        if a.max_runs and new_runs[0] >= a.max_runs:
            raise Stop()
        new_runs[0] += 1
        t0 = time.time()
        out = sim.run(cfg, src, store=st, parent=parent, source_tag="claude-suite", fetch_universe=False,
                      run_checks=True, workers=a.workers,
                      progress=lambda f, s: print(f"    {f * 100:5.1f} %  {s}", file=sys.stderr, flush=True))
        rr = row(out, strategy, step, kind)
        rows.append(rr)
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(rows, fh, indent=1, default=str)
        al = rr["all"]
        print(f"[{strategy}] {step}: trades {al.get('trades')} · win {fmt(al.get('win_rate'))} % · PF "
              f"{fmt(al.get('profit_factor'), 2)} · CAGR {fmt(al.get('cagr'))} % · maxDD {fmt(al.get('max_drawdown'))} % · "
              f"Sharpe {fmt(al.get('sharpe'), 2)} · {rr['verdict']} · {time.time() - t0:.0f} s", flush=True)
        return out["rec"]

    rules = {lab: ch for lab, ch in [REGIME] + [x for v in CHAINS.values() for x in v]}
    try:
        for key in only:
            cfg = C.default_cfg(strategy=key, universe=a.universe, years=a.years, holdout=a.holdout,
                                sizing=BASE_SIZING, tickers=[t for t in a.tickers.split(",") if t])
            base = run(cfg, None, key, "Baseline (strategy as in Pulse, 1 % risk per trade)", "rules")
            if a.solo or a.base_sizing or a.best:
                if a.solo:                      # jede Regel allein gegen die Basis
                    for label, ch in CHAINS[key]:
                        if "fakeout buffer" in label:      # in der Formationserkennung schon enthalten → identisch
                            continue
                        run(C.normalize(apply(base["cfg"], ch)), base, key, "Solo: " + label, "solo")
                if a.base_sizing:               # Anlagemethoden auf der Strategie wie in Pulse
                    for label, ch in SIZING:
                        run(C.normalize(apply(base["cfg"], ch)), base, key, "Base sizing: " + label, "base_sizing")
                if a.best:
                    pick = dict(x.split(":", 1) for x in a.best.split(";") if ":" in x).get(key)
                    if pick:
                        rec = base
                        for label in pick.split("|"):
                            rec = run(C.normalize(apply(rec["cfg"], rules[label])), rec, key, "Best: " + label, "best")
                        for label, ch in SIZING:
                            run(C.normalize(apply(rec["cfg"], ch)), rec, key, "Best sizing: " + label, "best_sizing")
                continue
            rec = base
            steps = [REGIME] + CHAINS[key]
            for label, ch in steps:
                rec = run(C.normalize(apply(rec["cfg"], ch)), rec, key, label, "rules")
            if a.no_sizing:
                continue
            final = rec
            for label, ch in SIZING:
                run(C.normalize(apply(final["cfg"], ch)), final, key, "Sizing: " + label, "sizing")
    except Stop:
        print("paused (max runs)", flush=True)
        return
    print("done", flush=True)


def fmt(v, d=1):
    try:
        return f"{float(v):,.{d}f}"
    except (TypeError, ValueError):
        return "n/a"


if __name__ == "__main__":
    main()
