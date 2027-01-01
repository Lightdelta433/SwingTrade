#!/usr/bin/env python3
"""Pulse — Code-Karte: schreibt CODEMAP.md mit Abschnitten, Funktionen und Zeilennummern aller Module.
Idee wie bei Graphify: Ein Assistent liest zuerst diese Karte und dann gezielt die nötigen Stellen, statt ganze
Dateien zu durchsuchen. Nur Standardbibliothek. Aufruf im Projektordner:  python tools/codemap.py"""
import ast
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAIN = "a" + "pp.py"
FILES = [
    (MAIN, "Streamlit-Oberfläche: Seiten, Panels, Bots, Login, Profil, Browser-Sicherung"),
    ("backend.py", "Speicher (lokal / GitHub [pulse_store]), Logins, Profile, Demo-Konten, Bots, Monitor, Mails"),
    ("engine.py", "Rechnen: Indikatoren, Muster, Strategien, Bot-Regeln, Backtests, Bewertung, Long-Term-Daten"),
    ("mock_data.py", "Daten: Yahoo / SEC / FINRA mit Cache, Testdaten ohne Internet"),
    ("chart.py", "Chart-Komponente (pulse_chart), Browser-Sicherung (Vault), Long-Term-Grafiken"),
    ("macro.py", "Makro-Modul (pulse_macro)"),
    ("econ.py", "Macro & Economic Data (Markets, unter der Global-Macro-Karte): FRED / OECD / IMF / ECB / Weltbank"),
    ("worker.py", "24/7-Worker für einen PC / VPS (Shared mode)"),
    ("broker.py", "Broker-Anbindung"),
    ("connect.py", "Eigenes Demo-Konto verknüpfen: Plattformen, nur lesen, verschlüsselte Schlüssel, Seitenleisten-Kachel, Dialog"),
    ("alpaca_bot.py", "Alpaca-Paper-Bot: Dip + Breakout (GitHub Action, ohne Server)"),
    ("kraken_bot.py", "Kraken-Papierkonto: Ichimoku + Donchian (GitHub Action, nur öffentliche Daten)"),
    ("kraken_rank.py", "Kraken-Papierkonto: Strong / Weak, allein und halb mit Ichimoku"),
    ("journal.py", "Tagebücher je Strategie: Signale mit Kaufniveau, Stand, Ergebnis (GitHub Action)"),
    ("okx_bot.py", "OKX-Demo-Bot: Ichimoku und Donchian auf X-Perps (GitHub Action, nur Spielgeld)"),
    ("users_bot.py", "Bot für die Demo-Konten der Nutzer: Pläne lesen, Alpaca und OKX, Statusdateien (GitHub Action, nur Spielgeld)"),
    ("ai_help.py", "Pulse AI (v5.59): Anbieter Gemini → Groq → OpenRouter mit Ausweichen, Sperrzeiten, Prompt, Glossar"),
    ("backtest_app.py", "Backtest Lab — eigene Streamlit-App (Oberfläche); Rechnen in btlab/"),
    ("btlab/config.py", "Backtest Lab: Einstellungen, Optionen, Ein-Änderung-Regel (diff)"),
    ("btlab/universe.py", "Backtest Lab: Universen (S&P 500 / Nasdaq-100 historisch, Russell 2000, Krypto, eigene Liste)"),
    ("btlab/data.py", "Backtest Lab: Kursdaten (Yahoo / Pickle), Fingerabdruck"),
    ("btlab/strategies.py", "Backtest Lab: Signale 1:1 aus engine.py (Gen.at), Pattern breakout (AIGen)"),
    ("btlab/paper.py", "Backtest Lab v1.8: Studien-Strategien (VIX ETN, ORB-Retest, VP-MACD, KAMA) — PaperGen"),
    ("btlab/public.py", "Backtest Lab v1.9: öffentlich getestete Strategien (RSI(2), Double 7, IBS, …) — PubGen"),
    ("btlab/traders.py", "Backtest Lab v2.0: Qullamaggie / Martin Luk — Scan am Vorabend, Setup, Auslöser — TraderGen"),
    ("btlab/fib.py", "Backtest Lab v3.5: Fibonacci-Rücksetzer (Limit oder Bestätigungskerze), Rangliste der Orders, Trade-Kontrolle"),
    ("btlab/coins.py", "Backtest Lab v3.5: Universum Top 20 Coins je Tag — Kurspaket (Branch btlab-coins), CoinSource"),
    ("btlab/usmarket.py", "Backtest Lab v2.2: ganzer US-Markt — Aktienliste (Nasdaq Trader), Kurspaket (Branch btlab-us), PackSource"),
    ("btlab/earnings.py", "Backtest Lab v2.1: Bilanztermine (SEC 8-K 2.02, Ersatz Yahoo) — EarningsSource, attach"),
    ("btlab/exits.py", "Backtest Lab: Ausstiegsmotor (Strategie-Standard + Stop / Ziel / Trailing / Zeit)"),
    ("btlab/filters.py", "Backtest Lab: Marktregime (nur Vergangenheitsdaten) und Einstiegsfilter"),
    ("btlab/sim.py", "Backtest Lab: ein Lauf (Universum → Daten → Signale → Filter → Ausstieg → Kennzahlen → Regime)"),
    ("btlab/metrics.py", "Backtest Lab: Kennzahlen, Portfoliomodell, Deflated Sharpe"),
    ("btlab/regime.py", "Backtest Lab: Regime-Analyse, Ex-post-Bärenphasen, Vorschläge (je eine Änderung)"),
    ("btlab/checks.py", "Backtest Lab: Lookahead-Test (abgeschnittene Daten), Ausführung, Daten, Stichprobe"),
    ("btlab/chartdata.py", "Backtest Lab: Trade-Chart-Daten (Indikatoren, Filterstreifen, Trades, Stop-Verlauf) → assets/"),
    ("btlab/store.py", "Backtest Lab: Speicher (lokal / GitHub btlab/), ledger.csv, LAB_NOTES.md"),
    ("btlab/cli.py", "Backtest Lab: Kommandozeile für Claude"),
]
BANNER = re.compile(r"^# ?={20,}\s*$")
DASH = re.compile(r"^# ?-{20,}\s*(\S.*)$")
VER = re.compile(r'^([A-Z_]+_VERSION) = "([^"]+)"', re.M)


def sections(lines):
    """[(zeile, titel)] aus Banner-Kommentaren (# ==== / # titel / # ====) und Strich-Zeilen (# ---- titel)."""
    out, i = [], 0
    while i < len(lines):
        if BANNER.match(lines[i]) and i + 2 < len(lines) and BANNER.match(lines[i + 2]) \
                and lines[i + 1].startswith("#"):
            out.append((i + 2, lines[i + 1].lstrip("#").strip()))
            i += 3
            continue
        m = DASH.match(lines[i])
        if m and re.search(r"[A-Za-z0-9ÄÖÜäöüÇĞİÖŞÜçğıöşü]", m.group(1)):
            out.append((i + 1, m.group(1).strip()))
        i += 1
    return out


def defs(tree):
    out = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.append((node.lineno, node.name + (" [class]" if isinstance(node, ast.ClassDef) else "()")))
    return out


def pages(src):
    """Seiten der App (Name → Render-Funktion) aus main()."""
    m = re.search(r'\{"Markets":\s*render_\w+.*?\}', src, re.S)
    return re.findall(r'"([^"]+)":\s*(render_\w+)', m.group(0)) if m else []


def build():
    out = ["# Pulse — Code-Karte (automatisch erzeugt)", "",
           "Erzeugt mit `python tools/codemap.py`. Zeilennummern gelten genau für diesen Stand — nach jeder Änderung "
           "neu erzeugen.", "",
           "So benutzen: Erst hier die Stelle suchen, dann gezielt lesen (`grep -n`, `sed -n 'A,Bp'`). Ganze Dateien "
           "nicht komplett lesen.", ""]
    for fn, what in FILES:
        p = os.path.join(ROOT, fn)
        if not os.path.exists(p):
            continue
        src = open(p, encoding="utf-8").read()
        lines = src.split("\n")
        vers = " · ".join(f"{k} {v}" for k, v in VER.findall(src))
        out.append(f"## {fn} — {len(lines):,} Zeilen".replace(",", ".") + (f" · {vers}" if vers else ""))
        out.append(what)
        if fn == MAIN:
            pg = pages(src)
            if pg:
                out.append("Seiten (main): " + " · ".join(f"{a} → {b}" for a, b in pg))
        secs = [(1, "Anfang")] + sections(lines)
        ds = defs(ast.parse(src))
        for k, (ln, title) in enumerate(secs):
            end = secs[k + 1][0] if k + 1 < len(secs) else len(lines) + 1
            inside = [f"{n}:{l}" for l, n in ds if ln <= l < end]
            if inside:
                out.append(f"- L{ln} {title}: " + " · ".join(inside))
            elif k > 0:
                out.append(f"- L{ln} {title}")
        out.append("")
    return "\n".join(out)


if __name__ == "__main__":
    txt = build()
    with open(os.path.join(ROOT, "CODEMAP.md"), "w", encoding="utf-8") as fh:
        fh.write(txt + "\n")
    print(f"CODEMAP.md geschrieben ({len(txt):,} Zeichen)")
