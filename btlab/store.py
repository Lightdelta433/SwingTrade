"""Kayıt. Her çalıştırma kendi klasöründe (runs/<run_id>/): run.json (ayarlar, kennzahlen, rejim, öneriler, kontroller),
trades_long.csv, trades_short.csv, equity.csv — hepsi YALNIZ geliştirme dönemi. Kilitli hold-out ayrı ve sıkıştırılmış:
holdout.json.gz (kennzahlen, işlemler, eğri); kullanıcı açınca run.json / ledger'a hold-out özet kennzahlen yazılır.
Ayrıca ledger.csv (her çalıştırma bir satır: değişiklik + kennzahlen + ebeveyne göre sonuç) ve LAB_NOTES.md (Claude'un
her yeni sohbette okuduğu özet).

LocalStore   yerel klasör (geliştirme / Claude)
GitHubStore  özel GitHub deposu — Pulse'un [pulse_store] secrets'ı (repo, token, branch), klasör 'btlab' (Pulse'un
             'pulse/' klasörüne dokunmaz). GitHub Contents API, dosya başına bir istek."""
import base64
import gzip
import io
import json
import os
import time

import numpy as np
import pandas as pd

GZ_LIMIT = 900_000
LEDGER_COLS = ["run_id", "created", "source", "strategy", "universe", "years", "holdout", "direction", "parent",
               "change", "n_changes", "trades", "trades_long", "trades_short", "total_return", "cagr", "max_drawdown",
               "sharpe", "sortino", "win_rate", "profit_factor", "avg_days", "dsr", "n_trials", "sr_period",
               "lookahead_ok", "verdict", "holdout_viewed", "h_trades", "h_cagr", "h_max_drawdown", "h_sharpe",
               "h_profit_factor", "summary"]
H_KEYS = ("trades", "total_return", "cagr", "max_drawdown", "sharpe", "sortino", "win_rate", "profit_factor", "avg_days",
          "avg_r", "pnl")


def _jsonable(o):
    if isinstance(o, dict):
        return {str(k): _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating, float)):
        v = float(o)
        return None if v != v else (1e9 if v == float("inf") else (-1e9 if v == float("-inf") else round(v, 6)))
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, pd.Timestamp):
        return str(o)
    return o


def ledger_row(rec):
    m = (rec.get("metrics") or {}).get("dev") or {}
    a, lo, sh = m.get("all", {}), m.get("long", {}), m.get("short", {})
    h = ((rec.get("holdout_metrics") or {}).get("all") or {}) if rec.get("holdout_viewed") else {}
    c = rec["cfg"]
    return {
        "run_id": rec["run_id"], "created": rec["created"], "source": rec.get("source", ""), "strategy": c["strategy"],
        "universe": c["universe"], "years": c["years"], "holdout": c["holdout"], "direction": c["direction"],
        "parent": rec.get("parent", ""), "change": " | ".join(x["text"] for x in rec.get("change", [])),
        "n_changes": rec.get("n_changes", 0), "trades": a.get("trades", 0), "trades_long": lo.get("trades", 0),
        "trades_short": sh.get("trades", 0), "total_return": a.get("total_return"), "cagr": a.get("cagr"),
        "max_drawdown": a.get("max_drawdown"), "sharpe": a.get("sharpe"), "sortino": a.get("sortino"),
        "win_rate": a.get("win_rate"), "profit_factor": a.get("profit_factor"), "avg_days": a.get("avg_days"),
        "dsr": m.get("dsr"), "n_trials": m.get("n_trials"), "sr_period": a.get("sr_period"),
        "lookahead_ok": (rec.get("checks") or {}).get("lookahead_ok", ""), "verdict": rec.get("verdict", ""),
        "holdout_viewed": rec.get("holdout_viewed", False), "h_trades": h.get("trades"), "h_cagr": h.get("cagr"),
        "h_max_drawdown": h.get("max_drawdown"), "h_sharpe": h.get("sharpe"), "h_profit_factor": h.get("profit_factor"),
        "summary": rec.get("summary", ""),
    }


def _csv(df):
    return df.to_csv(index=False, float_format="%.6g").encode("utf-8")


def _dev_only(tr):
    """Eski kayıtlar hold-out işlemlerini de içeriyordu → yalnız geliştirme dönemi gösterilir."""
    if tr is not None and len(tr) and "period" in tr.columns:
        return tr[tr["period"].fillna("dev") == "dev"].reset_index(drop=True)
    return tr


def hold_bytes(h):
    """Hold-out paketini tek sıkıştırılmış dosyaya çevirir (kennzahlen + işlemler + eğri)."""
    tr, eq = h.get("trades"), h.get("equity")
    d = {k: h.get(k) for k in ("start", "end", "signals", "blocked", "metrics")}
    d["trades_csv"] = tr.to_csv(index=False, float_format="%.6g") if tr is not None and len(tr) else ""
    d["equity_csv"] = eq.reset_index().rename(columns={"index": "date"}).to_csv(index=False, float_format="%.3f") \
        if eq is not None and len(eq) else ""
    return gzip.compress(json.dumps(_jsonable(d), ensure_ascii=False).encode("utf-8"), 6)


def hold_load(raw):
    d = json.loads(gzip.decompress(raw).decode("utf-8"))
    tcsv, ecsv = d.pop("trades_csv", ""), d.pop("equity_csv", "")
    d["trades"] = pd.read_csv(io.StringIO(tcsv)) if tcsv else pd.DataFrame()
    d["equity"] = pd.read_csv(io.StringIO(ecsv), index_col=0, parse_dates=True) if ecsv else None
    return d


class _Base:
    def _files(self, out):
        rec = out["rec"]
        tr = _dev_only(out["trades"])
        files = {
            "run.json": json.dumps(_jsonable(rec), indent=1, ensure_ascii=False).encode("utf-8"),
            "equity.csv": out["equity"].reset_index().rename(columns={"index": "date"}).to_csv(
                index=False, float_format="%.3f").encode("utf-8"),
        }
        for side in ("Long", "Short"):
            b = _csv(tr[tr["side"] == side]) if len(tr) else _csv(tr)
            name = f"trades_{side.lower()}.csv"
            if len(b) > GZ_LIMIT:                  # büyük işlem listeleri sıkıştırılır (depo küçük kalır)
                files[name + ".gz"] = gzip.compress(b, 6)
            else:
                files[name] = b
        if out.get("holdout") is not None:
            files["holdout.json.gz"] = hold_bytes(out["holdout"])
        return {f"runs/{rec['run_id']}/{k}": v for k, v in files.items()}

    def save_run(self, out):
        rec = out["rec"]
        for path, data in self._files(out).items():
            self._put(path, data, f"btlab: {rec['run_id']}")
        self._update_ledger(rec)

    def _update_ledger(self, rec, retries=3):
        for _ in range(retries):
            led = self.ledger()
            led = led[led["run_id"] != rec["run_id"]]
            led = pd.concat([led, pd.DataFrame([ledger_row(rec)])], ignore_index=True)[LEDGER_COLS]
            if self._put("ledger.csv", _csv(led), f"btlab: ledger {rec['run_id']}", conflict_ok=False):
                self._put("LAB_NOTES.md", notes(led).encode("utf-8"), "btlab: notes")
                self._led = led
                return True
            time.sleep(1.0)
        return False

    def ledger(self):
        raw = self._get("ledger.csv")
        if not raw:
            return pd.DataFrame(columns=LEDGER_COLS)
        try:
            led = pd.read_csv(io.BytesIO(raw))
        except Exception:
            return pd.DataFrame(columns=LEDGER_COLS)
        for c in LEDGER_COLS:
            if c not in led.columns:
                led[c] = None
        return led[LEDGER_COLS]

    def load_run(self, run_id):
        raw = self._get(f"runs/{run_id}/run.json")
        if not raw:
            return None
        rec = json.loads(raw.decode("utf-8"))
        tr = []
        for side in ("long", "short"):
            b = self._get(f"runs/{run_id}/trades_{side}.csv")
            if not b:
                z = self._get(f"runs/{run_id}/trades_{side}.csv.gz")
                b = gzip.decompress(z) if z else None
            if b:
                try:
                    tr.append(pd.read_csv(io.BytesIO(b)))
                except Exception:
                    pass
        trades = pd.concat(tr, ignore_index=True) if tr else pd.DataFrame()
        if len(trades) and "entry_date" in trades.columns:
            trades = _dev_only(trades.sort_values(["entry_date", "ticker"]).reset_index(drop=True))
        eq = self._get(f"runs/{run_id}/equity.csv")
        equity = pd.read_csv(io.BytesIO(eq), index_col=0, parse_dates=True) if eq else None
        return {"rec": rec, "trades": trades, "equity": equity, "holdout": None}

    def load_holdout(self, run_id):
        """Kilitli hold-out paketi — yalnız kullanıcı 'Open the hold-out test' dediğinde okunur."""
        raw = self._get(f"runs/{run_id}/holdout.json.gz")
        return hold_load(raw) if raw else None

    def mark_holdout_viewed(self, rec, hold=None):
        """Açılışı kaydeder (zaman damgası) ve hold-out özet kennzahlen'i run.json + ledger'a yazar."""
        rec["holdout_viewed"] = True
        rec["holdout_viewed_at"] = pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d %H:%M UTC")
        hm = (hold or {}).get("metrics")
        if hm:
            rec["holdout_metrics"] = {s: {k: v for k, v in (hm.get(s) or {}).items() if k in H_KEYS}
                                      for s in ("all", "long", "short")}
        self._put(f"runs/{rec['run_id']}/run.json", json.dumps(_jsonable(rec), indent=1, ensure_ascii=False).encode(),
                  f"btlab: hold-out viewed {rec['run_id']}")
        self._update_ledger(rec)


class LocalStore(_Base):
    kind = "local"

    def __init__(self, root):
        self.root = root
        os.makedirs(root, exist_ok=True)

    def where(self):
        return os.path.abspath(self.root)

    def _get(self, path):
        p = os.path.join(self.root, path)
        try:
            with open(p, "rb") as fh:
                return fh.read()
        except OSError:
            return None

    def _put(self, path, data, msg="", conflict_ok=True):
        p = os.path.join(self.root, path)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tmp = p + ".tmp"
        with open(tmp, "wb") as fh:
            fh.write(data)
        os.replace(tmp, p)
        return True


class GitHubStore(_Base):
    kind = "github"

    def __init__(self, repo, token, branch="", base="btlab"):
        self.repo, self.token, self.branch, self.base = repo, token, branch or "", base.strip("/")
        self._sha = {}

    def where(self):
        return f"github.com/{self.repo} · {self.base}/" + (f" ({self.branch})" if self.branch else "")

    def _req(self, method, path, **kw):
        import requests
        url = f"https://api.github.com/repos/{self.repo}/contents/{self.base}/{path}"
        h = {"Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github+json",
             "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "pulse-backtest-lab"}
        if method == "GET" and self.branch:
            kw.setdefault("params", {})["ref"] = self.branch
        return requests.request(method, url, headers=h, timeout=30, **kw)

    def _get(self, path):
        r = self._req("GET", path)
        if r.status_code == 404:
            self._sha.pop(path, None)
            return None
        if r.status_code != 200:
            raise RuntimeError(f"GitHub answered HTTP {r.status_code} for {path}")
        j = r.json()
        self._sha[path] = j.get("sha")
        if j.get("content"):
            return base64.b64decode(j["content"])
        return self._raw(path)          # > 1 MB: içerik ayrı (raw) gelir

    def _raw(self, path):
        import requests
        url = f"https://api.github.com/repos/{self.repo}/contents/{self.base}/{path}"
        h = {"Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github.raw",
             "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "pulse-backtest-lab"}
        params = {"ref": self.branch} if self.branch else None
        r = requests.get(url, headers=h, params=params, timeout=60)
        return r.content if r.status_code == 200 else None

    def _put(self, path, data, msg="", conflict_ok=True):
        body = {"message": msg or f"btlab: {path}", "content": base64.b64encode(data).decode()}
        if self.branch:
            body["branch"] = self.branch
        sha = self._sha.get(path)
        if sha is None and (path in ("ledger.csv", "LAB_NOTES.md") or path.endswith("run.json")):
            try:
                self._get(path)
                sha = self._sha.get(path)
            except Exception:
                sha = None
        if sha:
            body["sha"] = sha
        r = self._req("PUT", path, json=body)
        if r.status_code in (200, 201):
            self._sha[path] = (r.json().get("content") or {}).get("sha")
            return True
        if r.status_code in (409, 422) and not conflict_ok:
            self._sha.pop(path, None)
            return False
        if r.status_code in (409, 422):
            self._get(path)
            body["sha"] = self._sha.get(path)
            r = self._req("PUT", path, json=body)
            if r.status_code in (200, 201):
                self._sha[path] = (r.json().get("content") or {}).get("sha")
                return True
        raise RuntimeError(f"GitHub refused the save (HTTP {r.status_code}) — check the token in [pulse_store]")


def pending_runs(src, dst):
    """src'nin ledger'ında olup dst'de olmayan run_id'ler (eski → yeni)."""
    a, b = src.ledger(), dst.ledger()
    have = set(b["run_id"].astype(str))
    return [r for r in sorted(a["run_id"].astype(str)) if r not in have]


def copy_runs(src, dst, run_ids, progress=None):
    """v1.4: yerel (Streamlit sunucusu) çalıştırmaları data repo'ya kopyala — dosyalar olduğu gibi (hold-out paketi
    açılmadan bayt bayt), sonra ledger satırları tek seferde birleştirilir. → kopyalanan çalıştırma sayısı."""
    run_ids = [str(r) for r in run_ids]
    led_src = src.ledger()
    done = []
    for k, rid in enumerate(run_ids):
        folder = os.path.join(src.root, "runs", rid)
        if not os.path.isdir(folder):
            continue
        for name in sorted(os.listdir(folder)):
            if name.endswith(".tmp"):
                continue
            data = src._get(f"runs/{rid}/{name}")
            if data is not None:
                dst._put(f"runs/{rid}/{name}", data, f"btlab: copy {rid} from the Streamlit server")
        done.append(rid)
        if progress:
            progress((k + 1) / max(1, len(run_ids)), rid)
    if not done:
        return 0
    rows = led_src[led_src["run_id"].astype(str).isin(done)]
    for _ in range(3):
        led = dst.ledger()
        led = pd.concat([led[~led["run_id"].astype(str).isin(done)], rows], ignore_index=True)
        led = led.sort_values("run_id", kind="stable").reset_index(drop=True)[LEDGER_COLS]
        if dst._put("ledger.csv", _csv(led), f"btlab: ledger + {len(done)} copied run(s)", conflict_ok=False):
            dst._put("LAB_NOTES.md", notes(led).encode("utf-8"), "btlab: notes")
            dst._led = led
            return len(done)
        time.sleep(1.0)
    raise RuntimeError("the ledger in the data repo changed during the copy — press the button again")


def _f(v, fmt="{:.2f}"):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return "–"
    if v != v:
        return "–"
    if abs(v) >= 1e8:
        return "∞"
    return fmt.format(v)


def _num(v, default=0.0):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return default
    return default if v != v else v


def hold_txt(r):
    if not _num(r.get("holdout")):
        return "none"
    if str(r.get("holdout_viewed")) != "True":
        return "sealed"
    return (f"opened: {int(_num(r.get('h_trades')))} trades, CAGR {_f(r.get('h_cagr'))} %, "
            f"Sharpe {_f(r.get('h_sharpe'))}, PF {_f(r.get('h_profit_factor'))}")


def _effect(r, by_id):
    """Ebeveyne göre etki (Sharpe, PF, Max DD farkı) — Claude hangi değişikliğin ne yaptığını tek bakışta görür."""
    par = by_id.get(r.get("parent")) if isinstance(r.get("parent"), str) else None
    if par is None:
        return "–"
    d = [("Sharpe", "sharpe", "{:+.2f}"), ("PF", "profit_factor", "{:+.2f}"), ("Max DD", "max_drawdown", "{:+.1f} pts"),
         ("CAGR", "cagr", "{:+.1f} pts"), ("trades", "trades", "{:+.0f}")]
    return ", ".join(f"{n} {f.format(_num(r.get(k)) - _num(par.get(k)))}" for n, k, f in d)


def notes(led):
    """LAB_NOTES.md — kısa, Claude için: her strateji + evren zinciri, değişiklik ve etkisi."""
    from .config import UNIVERSES, strat_label
    lines = ["# Backtest Lab — notes (generated after every run)", "",
             "Read this first in a new chat. Every run changes ONE thing against its parent; the verdict compares the "
             "development period (hold-out locked). DSR = deflated Sharpe ratio (probability that the Sharpe is real "
             "after the number of runs tried for this strategy and universe). Details: runs/<run_id>/run.json.",
             "Hold-out results appear only for runs whose hold-out the owner opened in the app — never open "
             "holdout.json.gz yourself unless the owner asks for that run.", ""]
    if led is None or not len(led):
        return "\n".join(lines + ["No runs yet."])
    by_id = {r["run_id"]: r for _, r in led.iterrows()}
    for (s, u), g in led.groupby(["strategy", "universe"], sort=False):
        lines.append(f"## {strat_label(s)} · {UNIVERSES.get(u, u)} — {len(g)} run(s)")
        lines.append("")
        lines.append("| Run | Parent | Change | Trades | CAGR % | Max DD % | Sharpe | PF | DSR | Effect vs parent "
                     "| Lookahead | Verdict | Hold-out |")
        lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for _, r in g.iterrows():
            ch = str(r["change"]) if isinstance(r["change"], str) and r["change"] else "baseline"
            lines.append(f"| {r['run_id']} | {r['parent'] if isinstance(r['parent'], str) and r['parent'] else '–'} | "
                         f"{ch} | {int(r['trades']) if r['trades'] == r['trades'] else 0} | {_f(r['cagr'])} | "
                         f"{_f(r['max_drawdown'])} | {_f(r['sharpe'])} | {_f(r['profit_factor'])} | {_f(r['dsr'])} | "
                         f"{_effect(r, by_id)} | "
                         f"{'ok' if str(r['lookahead_ok']) == 'True' else 'CHECK'} | {r['verdict']} | {hold_txt(r)} |")
        best = g.sort_values("sharpe", ascending=False).iloc[0]
        lines += ["", f"Best Sharpe so far: {best['run_id']} ({_f(best['sharpe'])}). Settings: {best['summary']}", ""]
    return "\n".join(lines)
