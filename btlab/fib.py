"""Backtest Lab v3.5 — Fibonacci-Rücksetzer (Regeln aus dem Bild des Besitzers, 1. Jan. 2027, nur im Lab).

  Welle      Swing-High H = höchstes Hoch der letzten `look` Kerzen, Swing-Low L = tiefstes Tief der `look` Kerzen davor (bis H);
             H − L mindestens `imp` × ATR, EMA50 steigt, Schluss darüber. Short = gespiegelt.
  entry      limit    Limit-Order für den nächsten Tag auf dem Retracement `level`, ohne Bestätigungskerze (eigene Variante aus der Suche)
             confirm  Regel aus dem Bild: Tief in der Zone 50–61,8 %, dann Bestätigungskerze → Kauf zur nächsten Eröffnung
  Stop       unter 61,8 %, 78,6 % oder dem Tief, minus Puffer × ATR
  exit       bounce   erster Schluss über dem Vortageshoch → nächste Eröffnung, spätestens nach N Kerzen
             targets  Hälfte am Swing-High (danach Stop auf Einstieg), Rest an der Extension 127,2 / 161,8 %

Alles steht am Schluss von Kerze i fest. Bei Limit-Orders ordnet fib_ctx jeden Abend alle Coins / Aktien nach 90-Kerzen-Momentum; das Konto
gibt nur so viele Orders auf, wie Plätze frei sind (own.take_orders) — auch nicht gefüllte Orders belegen einen Platz."""
import numpy as np
import pandas as pd

from . import strategies as stg

KEYS = ("fib_pull",)
MOM_N = 90
RECENT = 3                          # Bestätigung höchstens so viele Kerzen nach dem Tief des Rücksetzers
LV = {"618": 0.618, "786": 0.786}
NOTE = ("From your picture: pull the Fibonacci tool over the last wave, buy the pullback, stop below the next level. **The rule exactly as in the "
        "picture (buy after a confirmation candle in the 50–61.8 % zone) never got above 14 % a year in any of ten tested universes.** What "
        "worked is a changed version on crypto: a limit order at the 38.2 % level without waiting for a candle, sold after the first close above "
        "the previous day's high. Use Universe 'Top 20 coins' and Position size = Equal (= 100 % ÷ places). Found after more than 50,000 tested variants "
        "and weaker since 2025, so the real test is the time ahead. On stocks the limit version reached at most 17 % a year.")


def params(p):
    ints = ("look", "slots", "max_days")
    out = {}
    for k, v in (p or {}).items():
        out[k] = int(v) if k in ints else v if isinstance(v, str) else float(v)
    return out


def is_limit(P):
    return str((P or {}).get("entry", "limit")) == "limit"


class Fib(stg._Base):
    key, can_short, ichi = "fib_pull", True, None

    def __init__(self, df, P, direction="both", sym="", ctx=None):
        self._arrays(df)
        self.P, self.sym = P, sym
        self.side_long, self.side_short = direction in ("both", "long"), direction in ("both", "short")
        self.lim = is_limit(P)
        self.overlap = self.lim                          # jeder Abend zählt, das Konto entscheidet (own.take_orders)
        self.look = int(P.get("look", 10))
        self.e20, self.e50, self.e200 = (self.ma("ema", n) for n in (20, 50, 200))
        d5 = np.r_[np.full(5, np.nan), self.e50[5:] - self.e50[:-5]] if self.n > 5 else np.full(self.n, np.nan)
        up, dn = (d5 > 0) & (self.c > self.e50), (d5 < 0) & (self.c < self.e50)
        if str(P.get("trend", "ema50")) == "ema200":
            up, dn = up & (self.c > self.e200), dn & (self.c < self.e200)
        ok = np.arange(self.n) >= max(60, 2 * self.look + 2)
        self.up, self.dn = up & ok & self.side_long, dn & ok & self.side_short
        z = (ctx or {}).get("fib")
        self.ord = None if z is None else (z["ord"].get(sym) or {})          # None = ohne Rangliste (Kontrolle, Rangliste selbst)
        self.day = df.index.to_numpy("datetime64[D]").astype("int64")

    # ---------------------------------------------------------------- Welle
    def wave(self, i, lng):
        """Letzte Welle bis Kerze i, gespiegelt gerechnet: dict mit iL, iH, L, H (echte Kurse) oder None."""
        s = 1.0 if lng else -1.0
        hh, ll = (self.h, self.l) if lng else (-self.l, -self.h)
        n = self.look
        w = hh[i - n:i + 1]
        iH = i - int(np.argmax(w[::-1]))                 # jüngstes höchstes Hoch
        k0 = max(0, iH - n)
        seg = ll[k0:iH + 1]
        iL = iH - int(np.argmin(seg[::-1]))
        H, L, a = float(hh[iH]), float(ll[iL]), self.av[i]
        if iH - iL < 3 or not a > 0 or H - L < float(self.P.get("imp", 4.0)) * a or float(hh[iL:i + 1].max()) > H:
            return None
        k1 = max(0, iL - n)
        pm = float(hh[k1:iL].max()) if iL > k1 else -np.inf
        pn = float(ll[k1:iL].min()) if iL > k1 else np.inf
        if str(self.P.get("struct", "off")) == "on" and not (H > pm and L > pn):
            return None
        return {"s": s, "iL": iL, "iH": iH, "L": L, "H": H, "R": H - L, "a": float(a), "pm": pm}

    def level(self, w, x):
        """Kurs des Retracements x (0 = Swing-High, 1 = Swing-Low)."""
        return w["s"] * (w["H"] - x * w["R"])

    def _confl(self, w, i):
        if str(self.P.get("confl", "off")) != "on":
            return True
        lo, hi = w["H"] - 0.618 * w["R"] - 0.25 * w["a"], w["H"] - 0.5 * w["R"] + 0.25 * w["a"]
        return any(lo <= x <= hi for x in (w["s"] * self.e20[i], w["s"] * self.e50[i], w["pm"]))

    def setup(self, i):
        """Signal am Schluss von Kerze i ohne Rangliste → dict oder None."""
        if i < 1 or not (self.up[i] or self.dn[i]):
            return None
        return self._limit(i, bool(self.up[i])) if self.lim else self._confirm(i, bool(self.up[i]), True)

    def _limit(self, i, lng):
        w = self.wave(i, lng)
        if w is None:
            return None
        s, lv = w["s"], float(self.P.get("level", 38.2)) / 100.0
        px, c = w["H"] - lv * w["R"], s * self.c[i]
        ll = self.l if lng else -self.h
        if not px < c or c - px > 3.0 * w["a"] or (i > w["iH"] and float(ll[w["iH"] + 1:i + 1].min()) <= px) or not self._confl(w, i):
            return None
        return self._pack(i, lng, w, px, limit=True)

    def _confirm(self, i, lng, first):
        s = 1.0 if lng else -1.0
        o, c = s * self.o, s * self.c
        hh, ll = (self.h, self.l) if lng else (-self.l, -self.h)
        m = str(self.P.get("candle", "any"))
        brk = c[i] > hh[i - 1] and c[i] > o[i]
        rg, body = hh[i] - ll[i], abs(c[i] - o[i])
        rev = (c[i] > o[i] and c[i - 1] < o[i - 1] and c[i] >= o[i - 1] and o[i] <= c[i - 1]) or \
            (rg > 0 and min(c[i], o[i]) - ll[i] >= 2 * body and c[i] - ll[i] >= 0.6 * rg)
        if not ((brk and m != "rev") or (rev and m != "high")):
            return None
        w = self.wave(i, lng)
        if w is None or w["iH"] >= i:
            return None
        seg = ll[w["iH"] + 1:i + 1]
        k = len(seg) - 1 - int(np.argmin(seg[::-1]))
        pl = float(seg[k])
        if pl > w["H"] - 0.5 * w["R"] or len(seg) - 1 - k > RECENT or pl <= w["L"] or \
                float(c[w["iH"] + 1:i + 1].min()) < w["H"] - 0.618 * w["R"] or not self._confl(w, i):
            return None
        if first:                                        # je Welle nur die erste Bestätigung
            for j in range(w["iH"] + 1, i):
                if (self.up[j] if lng else self.dn[j]):
                    z = self._confirm(j, lng, False)
                    if z and z["fib"]["iH"] == w["iH"]:
                        return None
        w["pl"] = pl
        return self._pack(i, lng, w, c[i], limit=False)

    def _pack(self, i, lng, w, px, limit):
        s, P = w["s"], self.P
        st = str(P.get("stop", "618"))
        base = w["H"] - LV[st] * w["R"] if st in LV else w.get("pl", w["L"])
        if limit and st == "618" and float(P.get("level", 38.2)) >= 60.0:      # Stop muss unter der Order liegen
            base = w["H"] - LV["786"] * w["R"]
        stop = base - float(P.get("buf_atr", 0.5)) * w["a"]
        if not stop < px:
            return None
        ext = w["L"] + float(P.get("ext", 161.8)) / 100.0 * w["R"]
        tg = str(P.get("exit", "bounce")) == "targets"
        d = self.dates
        txt = (f"wave {s * w['L']:,.4g} ({d[w['iL']].date()}) → {s * w['H']:,.4g} ({d[w['iH']].date()}) = {w['R'] / w['a']:.1f} × ATR")
        out = {"long": lng, "stop": float(s * stop), "tp1": float(s * w["H"]) if tg else None, "tp2": float(s * ext) if tg else None, "part1": 0.5,
               "fib": {"iL": w["iL"], "iH": w["iH"], "L": float(s * w["L"]), "H": float(s * w["H"]), "ext": float(s * ext), "targets": tg},
               "kind": "Fib limit" if limit else "Fib confirmation",
               "reason": (f"Limit {s * px:,.4g} at the {float(P.get('level', 38.2)):g} % level · " if limit else "Confirmation candle in the 50–61.8 % zone · ") + txt}
        if limit:
            out["lim"] = float(s * px)
        return out

    # ---------------------------------------------------------------- Schnittstelle des Labs
    def at(self, i):
        i = int(i)
        if self.lim and self.ord is not None:
            z = self.ord.get(int(self.day[i]))
            if z is None:
                return None
            sg = self.setup(i)
            if sg:
                sg.update(ord=z[0], ahead=z[1], kind=f"Fib limit · order {z[0]}")
            return sg
        return self.setup(i)

    def plan(self, sg, px):
        s = 1.0 if sg["long"] else -1.0
        if sg["tp1"] is not None and not s * (sg["tp1"] - px) > 0:                # Eröffnung schon jenseits des ersten Ziels
            return 0.0, None, None
        return float(s * (px - sg["stop"])), sg["tp1"], sg["tp2"]

    def close_exit(self, j, lng, i, sg):
        if str(self.P.get("exit", "bounce")) != "bounce":
            return None
        if (self.c[j] > self.h[j - 1]) if lng else (self.c[j] < self.l[j - 1]):
            return "Bounce"
        n = int(self.P.get("max_days", 10))
        return "MaxDays" if n > 0 and j - i >= n else None

    def chart_lines(self):
        return [("f20", "EMA20", self.e20, "#4FC3F7"), ("f50", "EMA50", self.e50, "#F5B544")]


def fib_ctx(data, have, members, P, direction, progress=None):
    """Rangliste für jeden Abend (nur Limit-Variante) → {"ord": {Symbol: {Tag: (Platz, (Symbole davor …))}}, "tag", "n"}."""
    out = {"ord": {}, "tag": "fib0", "n": 0}
    rows = []
    for k, t in enumerate(have):
        if progress and k % 20 == 0:
            progress(k / max(1, len(have)))
        df = data[t]
        if len(df) < 70:
            continue
        G = Fib(df, P, direction, t)
        m = G.up | G.dn
        if members is not None:
            w = np.zeros(G.n, bool)
            for a, b in members.get(t, ()):
                w |= np.asarray((df.index >= a) if a is not None else np.ones(G.n, bool)) & \
                    np.asarray((df.index < b) if b is not None else np.ones(G.n, bool))
            m &= w
        for i in np.flatnonzero(m):
            sg = G.setup(int(i))
            if sg:
                r = (G.c[i] / G.c[i - MOM_N] - 1.0) * (1.0 if sg["long"] else -1.0) if i >= MOM_N else -9.0
                rows.append((int(G.day[i]), -float(r), k))
    rows.sort()
    by = {}
    for d, _r, k in rows:
        by.setdefault(d, []).append(have[k])
    for d, nm in by.items():
        for q, t in enumerate(nm):
            out["ord"].setdefault(t, {})[d] = (q + 1, tuple(nm[:q]))
    out["n"] = len(rows)
    out["tag"] = f"fib{len(rows)}-{sum(r[0] for r in rows) % 1000003}-{sum(r[2] * (n + 1) for n, r in enumerate(rows)) % 1000003}"
    return out


# ================================================================ Kontrolle: zufällige Trades mit allen Linien
LEVELS = ((0.0, "0 %"), (0.382, "38.2 %"), (0.5, "50 %"), (0.618, "61.8 %"), (0.786, "78.6 %"), (1.0, "100 %"))


def check_trade(df, P, row, before=8, after=6):
    """Ein Trade des Protokolls, aus den Rohkursen neu gerechnet → dict für die Grafik (check_fig). row: Zeile der Trade-Tabelle."""
    G = Fib(df, P, "long" if row["side"] == "Long" else "short", str(row["ticker"]))
    i, e, x = (int(df.index.get_loc(pd.Timestamp(str(row[k])))) for k in ("signal_date", "entry_date", "exit_date"))
    sg = G.setup(i)
    if not sg:
        raise ValueError("signal not found again")
    f, lng = sg["fib"], bool(sg["long"])
    px, o_ = float(row["entry_price"]), float(G.o[e])
    want = (min(o_, sg["lim"]) if lng else max(o_, sg["lim"])) if "lim" in sg else o_
    tests = [("Entry is the candle after the signal", e == i + 1), ("Entry price = limit or open", abs(want - px) <= 1e-6 * abs(px)),
             ("Stop price as in the log", abs(sg["stop"] - float(row["stop"])) <= 1e-6 * abs(px)),
             ("Swing points lie before the signal", f["iL"] < f["iH"] <= i),
             ("Exit price inside that candle", G.l[x] * (1 - 1e-6) <= float(row["exit_price"]) <= G.h[x] * (1 + 1e-6) or f["targets"])]
    a, b = max(0, f["iL"] - before), min(len(df), x + after + 1)
    return {"df": df.iloc[a:b], "row": row, "fib": f, "long": lng, "stop": float(sg["stop"]), "lim": sg.get("lim"), "tests": tests,
            "t": {k: df.index[v] for k, v in (("L", f["iL"]), ("H", f["iH"]), ("sig", i), ("in", e), ("out", x))},
            "levels": [(n, f["H"] - q * (f["H"] - f["L"])) for q, n in LEVELS], "ext": [(n, f["L"] + q * (f["H"] - f["L"]))
                                                                                       for q, n in ((1.272, "127.2 %"), (1.618, "161.8 %"))]}


def check_fig(k):
    """Kerzen mit Welle, Fib-Niveaus, Einstiegskerze, SL und Zielen (Plotly)."""
    import plotly.graph_objects as go
    d, t, row = k["df"], k["t"], k["row"]
    fig = go.Figure(go.Candlestick(x=d.index, open=d["Open"], high=d["High"], low=d["Low"], close=d["Close"], name="Price",
                                   increasing_line_color="#2EBD85", decreasing_line_color="#F6465D", showlegend=False))
    end = d.index[-1]

    def hl(x0, y, txt, col, dash="dot", wd=1.0):
        fig.add_shape(type="line", x0=x0, x1=end, y0=y, y1=y, line=dict(color=col, width=wd, dash=dash))
        fig.add_annotation(x=1.0, xref="paper", y=y, text=txt, showarrow=False, xanchor="left", font=dict(size=11, color=col))
    for n, y in k["levels"]:
        hl(t["L"], y, f"{n} · {y:,.4g}", "#D9B877")
    fig.add_trace(go.Scatter(x=[t["L"], t["H"]], y=[k["fib"]["L"], k["fib"]["H"]], mode="lines+markers", name="Wave", line=dict(color="#4FC3F7", width=2)))
    fig.add_shape(type="line", x0=t["sig"], x1=t["out"], y0=k["stop"], y1=k["stop"], line=dict(color="#F6465D", width=2.5))
    fig.add_annotation(x=t["sig"], y=k["stop"], text=f"SL {k['stop']:,.4g}", showarrow=False, xanchor="right", font=dict(size=12, color="#F6465D"))
    tps = [("TP1 (swing point)", k["fib"]["H"])] + ([("TP2 " + n, y) for n, y in k["ext"] if abs(y - k["fib"]["ext"]) < 1e-9 * max(1.0, abs(y))]
                                                     if k["fib"]["targets"] else [])
    for n, y in tps:
        fig.add_shape(type="line", x0=t["sig"], x1=t["out"], y0=y, y1=y, line=dict(color="#2EBD85", width=2.5))
        fig.add_annotation(x=t["sig"], y=y, text=f"{n if k['fib']['targets'] else 'Swing point (TP1)'} {y:,.4g}", showarrow=False, xanchor="right", yshift=9,
                           font=dict(size=12, color="#2EBD85"))
    half = (d.index[1] - d.index[0]) / 2
    fig.add_vrect(x0=t["in"] - half, x1=t["in"] + half, fillcolor="#F5D547", opacity=0.18, line_width=0)
    up = k["long"]
    fig.add_trace(go.Scatter(x=[t["in"]], y=[float(row["entry_price"])], mode="markers", name=f"Entry {float(row['entry_price']):,.4g}",
                             marker=dict(symbol="triangle-up" if up else "triangle-down", size=14, color="#F5D547", line=dict(color="#000", width=1))))
    fig.add_trace(go.Scatter(x=[t["out"]], y=[float(row["exit_price"])], mode="markers", name=f"Exit {float(row['exit_price']):,.4g}",
                             marker=dict(symbol="x", size=11, color="#FFFFFF", line=dict(color="#000", width=1))))
    fig.update_layout(template="plotly_dark", paper_bgcolor="#000", plot_bgcolor="#000", height=470, margin=dict(l=10, r=110, t=46, b=10),
                      xaxis_rangeslider_visible=False, legend=dict(orientation="h", y=-0.08), dragmode="pan",
                      title=dict(text=f"{row['ticker']} · {row['side']} · in {row['entry_date']} · out {row['exit_date']} · {float(row['pnl_pct']):+.1f} %",
                                 font=dict(size=15)))
    return fig
