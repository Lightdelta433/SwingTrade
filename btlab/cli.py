"""Claude için komut satırı (Streamlit gerekmez).

  python -m btlab.cli run --strategy donchian2 --universe sp500 --years 5 [--set filters.trend_short=sma200]
                          [--parent RUN_ID] [--pickle market.pkl] [--intra intraday.pkl] [--store DIR | --github owner/repo]
  python -m btlab.cli ledger [--strategy donchian2]
  python -m btlab.cli show RUN_ID
  python -m btlab.cli compare RUN_A RUN_B
  python -m btlab.cli holdout RUN_ID --yes      # kilitli hold-out'u açar ve kaydeder — YALNIZ sahibi isterse

--github: token GITHUB_TOKEN ortam değişkeninden (veya 'gh auth token'). Kayıt klasörü 'btlab/' (Pulse'un 'pulse/'una
dokunmaz). --parent verilirse ayarlar ebeveynden başlar ve yalnız --set ile verilen değişiklikler uygulanır."""
import argparse
import json
import os
import subprocess
import sys

from . import config as C
from . import data as D
from . import sim
from . import store as S


def _store(a):
    if a.github:
        tok = os.environ.get("GITHUB_TOKEN") or ""
        if not tok:
            try:
                tok = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=20).stdout.strip()
            except Exception:
                tok = ""
        if not tok:
            sys.exit("No GitHub token (set GITHUB_TOKEN or log in with gh)")
        return S.GitHubStore(a.github, tok, a.branch or "")
    return S.LocalStore(a.store or "btlab_runs")


def _set(cfg, items):
    for it in items or []:
        k, _, v = it.partition("=")
        grp, _, sub = k.partition(".")
        try:
            v = json.loads(v)
        except ValueError:
            pass
        if sub:
            cfg.setdefault(grp, {})[sub] = v
        else:
            cfg[grp] = v
    return cfg


def main(argv=None):
    ap = argparse.ArgumentParser(prog="btlab")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("run", "ledger", "show", "compare", "holdout"):
        p = sub.add_parser(name)
        p.add_argument("--store")
        p.add_argument("--github")
        p.add_argument("--branch")
        if name == "run":
            p.add_argument("--strategy")
            p.add_argument("--universe")
            p.add_argument("--years", type=int)
            p.add_argument("--holdout", type=int)
            p.add_argument("--direction")
            p.add_argument("--tickers")
            p.add_argument("--set", action="append")
            p.add_argument("--parent")
            p.add_argument("--pickle", default="/home/claude/lab/data/market.pkl")
            p.add_argument("--yahoo", action="store_true")
            p.add_argument("--intra", help="v1.6: pickle with '<SYM>@<tf>' intraday candles (else Bitstamp / Binance / "
                                           "Yahoo, live)")
            p.add_argument("--no-checks", action="store_true")
            p.add_argument("--workers", type=int, default=1, help="v1.7: build signals in N processes")
        if name == "ledger":
            p.add_argument("--strategy")
        if name in ("show", "compare", "holdout"):
            p.add_argument("ids", nargs="+")
        if name == "holdout":
            p.add_argument("--yes", action="store_true", help="the owner asked to open this run's hold-out")
    a = ap.parse_args(argv)
    st = _store(a)
    if a.cmd == "run":
        parent = st.load_run(a.parent)["rec"] if a.parent else None
        cfg = json.loads(json.dumps(parent["cfg"])) if parent else C.default_cfg()
        if a.strategy and a.strategy != cfg.get("strategy") and a.direction is None:
            cfg["direction"] = "auto"           # yeni stratejinin varsayılan yönü (ör. Divergence: long + short)
        for k in ("strategy", "universe", "years", "holdout", "direction"):
            if getattr(a, k) is not None:
                cfg[k] = getattr(a, k)
        if a.tickers:
            cfg["tickers"] = a.tickers.split(",")
        cfg = C.normalize(_set(cfg, a.set))
        src = D.YahooSource() if a.yahoo else D.PickleSource(a.pickle)
        out = sim.run(cfg, src, store=st, parent=parent, source_tag="claude", fetch_universe=a.yahoo,
                      progress=lambda f, s: print(f"  {f * 100:5.1f} %  {s}", file=sys.stderr),
                      run_checks=not a.no_checks, intraday=D.PickleIntraday(a.intra) if a.intra else None,
                      workers=a.workers)
        r = out["rec"]
        print(json.dumps({"run_id": r["run_id"], "verdict": r["verdict"], "change": [c["text"] for c in r["change"]],
                          "dev": {k: {m: round(v, 3) for m, v in r["metrics"]["dev"][k].items() if isinstance(v, float)}
                                  for k in ("all", "long", "short")},
                          "dsr": r["metrics"]["dev"]["dsr"], "checks": {k: v.get("text") for k, v in r["checks"].items()
                                                                          if isinstance(v, dict)},
                          "suggestions": [s["text"] for s in r["suggestions"]]}, indent=1, default=str))
    elif a.cmd == "ledger":
        led = st.ledger()
        if a.strategy:
            led = led[led["strategy"] == a.strategy]
        cols = ["run_id", "parent", "change", "trades", "cagr", "max_drawdown", "sharpe", "profit_factor", "dsr", "verdict"]
        print(led[cols].to_string(index=False))
    elif a.cmd == "show":
        r = st.load_run(a.ids[0])
        print(json.dumps(r["rec"], indent=1, default=str)[:20000])
    elif a.cmd == "holdout":
        r = st.load_run(a.ids[0])
        if r is None:
            sys.exit("Run not found")
        rec = r["rec"]
        if not rec.get("holdout_viewed") and not a.yes:
            sys.exit("The hold-out is sealed. Open it only when the owner asks for this run (add --yes).")
        h = st.load_holdout(rec["run_id"])
        if not rec.get("holdout_viewed"):
            st.mark_holdout_viewed(rec, h)
        if not h or not h.get("metrics"):
            print("No trades in the hold-out period.")
            return
        for side in ("all", "long", "short"):
            md, mh = rec["metrics"]["dev"][side], h["metrics"][side]
            print(side, {m: (round(md.get(m, 0), 3), round(mh.get(m, 0), 3))
                         for m in ("trades", "cagr", "max_drawdown", "sharpe", "sortino", "win_rate", "profit_factor")},
                  "(development, hold-out)")
    elif a.cmd == "compare":
        x, y = (st.load_run(i)["rec"] for i in a.ids[:2])
        for k, o, n in C.diff(x["cfg"], y["cfg"]):
            print("change:", C.describe(k, o, n, y["cfg"]["strategy"]))
        for side in ("all", "long", "short"):
            mx, my = x["metrics"]["dev"][side], y["metrics"]["dev"][side]
            print(side, {m: (round(mx.get(m, 0), 3), round(my.get(m, 0), 3))
                         for m in ("trades", "cagr", "max_drawdown", "sharpe", "sortino", "win_rate", "profit_factor")})


if __name__ == "__main__":
    main()
