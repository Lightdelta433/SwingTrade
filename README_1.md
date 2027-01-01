# Pulse — Market Dashboard (Streamlit) · v5.79 · Backtest Lab v3.5

## Neu: Backtest Lab v3.5 (Deutsch) — Fibonacci-Rücksetzer und Universum „Top 20 coins“

- **Strategie „Fibonacci pullback (your picture)“** (`btlab/fib.py`), long und short, zwei Einstiege: Bestätigungskerze in der Zone 50–61,8 % (Regel aus dem Bild)
  oder Limit-Order auf einem Fib-Niveau (geänderte Fassung, Standard 38,2 %, Verkauf nach dem ersten Schluss über dem Vortageshoch).
- **Ergebnis der Regel aus dem Bild:** in zehn Universen (S&P 500, 100 meistgehandelte, stärkste 10 %, alle US-Aktien, ETFs, Futures, Krypto 1D und 4H) bestenfalls
  14 % im Jahr, mit einer festen Einstellung fast überall Verlust; vor allem die Shorts verlieren.
- **Geänderte Fassung, Top 20 Coins, Tageskerzen, 8 Plätze:** Aug. 2017 bis Dez. 2026 42 % im Jahr, größter Rückgang −29 %, 1.202 Trades, Trefferquote 64 %, Profit Factor 1,63
  (ohne Funding). Jahre ab 2018: −7 / 21 / 89 / 157 / 27 / 66 / 71 / 6 / 24.
- **Prüfungen:** 1.182 von 1.202 Trades gleich einem zweiten, getrennt geschriebenen Motor; kein Blick in die Zukunft; alle 1.728 Nachbar-Einstellungen über den ganzen
  Zeitraum positiv (Mitte 28 %); nur auf 2018–2022 ausgewählt, danach 23 % im Jahr; Limit 1 % durchhandelt nötig: 25 %; Kraken-Kurse 2023–2026: 40 %.
- **Vorsicht:** nach mehr als 50.000 getesteten Varianten gefunden, 2025 kaum Gewinn. Auf Aktien schaffte die Limit-Fassung höchstens 17 %.
- **Universum „Top 20 coins“** (`btlab/coins.py`): die 20 umsatzstärksten Coins für jeden Tag neu, auch gestrichene. Feste Kursdatei auf dem Branch `btlab-coins`
  (Stand 27.12.2026), neu bauen mit `tools/make_coin_pack.py`.
- **Neuer Reiter „Check 3 trades“:** drei zufällige Trades mit Einstiegskerze, Welle, Fib-Niveaus, SL und TP, aus den Rohkursen neu gerechnet.

## Neu in v5.79 (Deutsch) — Dip: berührtes Limit zum Marktpreis kaufen

- **Anlass:** TNGX am 30.12.2026, Limit 23,85 $, Tief 23,82 $, Order trotzdem nicht gefüllt (Alpaca füllt erst, wenn der Verkäuferpreis am Limit ist).
- **Neu:** `dip_watch.py` schaut während der US-Sitzung alle 40 Sekunden (GitHub Action `dip-watch.yml`). Hat der Kurs das Limit berührt, ohne dass die
  Order gefüllt wurde, wird zum Marktpreis gekauft, höchstens 1 % über dem Limit. Ist der Kurs weiter weg, bleibt die Limit-Order liegen.
- **Test (10 Jahre):** Limit allein mit verpassten knappen Fällen 33 %/Jahr, knappe Fälle 0,3 % teurer gekauft 39,5 %/Jahr.
- **Short Term → My account:** Die ersetzte Limit-Order steht nicht mehr zusätzlich als „Not bought“ in der Liste.
- **Geprüft:** 1.240 zufällige Handelstage auf einem nachgebauten Konto mit Ausfällen (nie doppelt gekauft, nie über 1 %, nie auf Kredit).
  Abschalten: Workflow „dip-watch“ auf GitHub deaktivieren.

## Neu in v5.78 (Deutsch) — Orders des verbundenen Alpaca-Kontos in einfachen Worten

- **Short Term → My account:** Liste „Orders, last 5 days“ mit Bought, Waiting, Not bought, Sold, Stop-loss set und Refused, dazu Preis und Zeit.
  Nur lesen, vorerst nur Alpaca (Demo und echt). Mit nachgebauten Antworten geprüft.

## Neu in v5.77 (Deutsch) — Demo oder echtes Konto, Anteile je Strategie, Bot auf den Demo-Konten der Nutzer

- **Demo oder echt:** Beim Verbinden wählt der Nutzer die Kontoart; beides geht auch nebeneinander. Auf echten Konten zeigt Pulse nur an. Gespeichert
  wird ein echter Schlüssel nur, wenn die Plattform bestätigt, dass er ausschließlich lesen darf (OKX, Binance, Bybit); darf er mehr, wird er
  abgelehnt. Bei Alpaca, Trading 212 und Bitget lässt sich das nicht prüfen, dort gilt er nur bis zum Neuladen.
- **Plan je Konto** (gespeichert, im Fenster „Manage connection“ und oben auf **Short Term**): Anteil je Strategie in Prozent, Betrag, ob das Geld für
  die Strategie reicht (aus den Signalen seit 2024 gerechnet) und was der größte Rückgang im Backtest hier bedeutet hätte.
- **Bot für Nutzer:** `users_bot.py` handelt auf den Demo-Konten, bei denen der Schalter an ist: Alpaca (Dip, Breakout) und OKX Europe (Ichimoku,
  Donchian). Er läuft auf GitHub (`.github/workflows/users-bot.yml`), nutzt höchstens die gewählten Anteile und nie Kredit. Aus heißt: keine neuen
  Käufe, offene Trades werden noch nach den Regeln geschlossen.
- **Einmal einrichten (Besitzer):** GitHub → Settings → Secrets and variables → Actions: `PULSE_STORE_REPO` und `PULSE_STORE_TOKEN` mit den Werten `repo`
  und `token` aus `[pulse_store]` der Streamlit Secrets. Empfohlen: `PULSE_VAULT_KEY` (mindestens 16 Zeichen) an beiden Stellen gleich, dann bleiben die
  Verbindungen erhalten, wenn der Token erneuert wird.
- **Geprüft:** 18 Monate Aktien und 5 Monate Krypto Tag für Tag auf nachgebauten Konten (Anteile eingehalten, kein Minus auf dem Geldkonto, keine
  doppelten Orders), dazu der ganze Weg vom Verbinden bis zur Statuszeile. Mit echten Demo-Schlüsseln noch nicht.
- Warum kein Bot für echte Konten: automatischer Handel für andere braucht in Deutschland in der Regel eine Erlaubnis der BaFin.

## Neu in v5.76 (Deutsch) — eigenes Demo-Konto mit API-Schlüssel verknüpfen

- **Seitenleiste:** An der Stelle der Interactive-Brokers-Kachel steht jetzt „Broker account“ mit dem Knopf **Connect account**. Der Nutzer wählt
  seine Plattform, folgt drei kurzen Schritten und trägt seinen Schlüssel ein. Danach zeigt die Kachel Kontowert und offenen Gewinn.
- **Plattformen:** Alpaca, Trading 212, OKX, Binance, Bybit, Bitget. Unter „Another platform“ kann man sich eine weitere wünschen; der Besitzer sieht
  dort alle Wünsche.
- **Sicherheit:** nur Demo-Konten, nur lesen, keine Orders. Schlüssel werden je Nutzer verschlüsselt gespeichert (kein neues Paket nötig), nie
  angezeigt und nie in die Browser-Sicherung geschrieben. Ohne dauerhaften Speicher gelten sie nur bis zum Neuladen. Optionales Secret:
  `PULSE_VAULT_KEY` (mindestens 16 Zeichen); ohne es wird der Hauptschlüssel aus dem Speicher-Token abgeleitet.
- **Noch offen:** mit echten Demo-Schlüsseln nicht getestet (nur mit nachgebauten Servern). Die Bots handeln auf diesen Konten nicht.
- Neue Datei: `connect.py`.

## Neu: Alpaca-Bot v1.1 (Deutsch) — Dip-Signale für das Nachrichten-Tagebuch

- Nach jedem Lauf legt der Bot die Dip-Signale des Abends (nur Aktie, Limit, Stop) im Branch `bot-signals` ab (`dip/<Tag>.json`). Eine geplante
  Claude-Aufgabe liest sie vor der US-Eröffnung, prüft Nachrichten und Bilanztermine und trägt das Ergebnis in die Tabelle ein. Am Handel ändert
  sich nichts.

## Neu: OKX-Demo-Bot v1.1 (Deutsch) — Ichimoku und Donchian mit echten Demo-Orders

- **`okx_bot.py`** handelt beide Krypto-Regeln getrennt auf einem Demo-Konto von OKX Europe (X-Perps auf BTC, ETH, XRP, long und short;
  SOL führt die Demo zurzeit nicht).
  Jede Regel bekommt die Hälfte des Demo-Guthabens; zusammen nie mehr als das Guthaben (kein Hebel). Nur Spielgeld.
- **Läuft auf GitHub** (`.github/workflows/okx-bot.yml`) täglich nach 00:05 UTC (abends geplante Läufe warten bis dahin). Braucht drei Secrets: `OKX_DEMO_KEY`, `OKX_DEMO_SECRET`,
  `OKX_DEMO_PASSPHRASE`. Ohne Schlüssel tut der Bot nichts. Pause für neue Einstiege: Variable `OKX_STOP` = 1.
- **Verbindung testen:** Actions → okx-bot → Run workflow → `test` (öffnet und schließt die kleinste Demo-Order).
- **Geprüft:** vier Jahre Tag für Tag gegen ein nachgebautes OKX-Konto, alle vergleichbaren Trades wie im Lab, keine doppelten Orders. Gegen das
  echte OKX-Demo-Konto noch nicht.

## Neu: Tagebücher je Strategie v1.0 (Deutsch) — Kaufniveaus und Limit-Orders, auch nicht gefüllte

- **`journal.py`** schreibt für jede Strategie ein eigenes Tagebuch: Dip, Breakout, Ichimoku, Donchian, Bollinger, Strong / Weak und Optionen vor
  Quartalszahlen. Jedes Signal steht mit Kaufniveau, Stop, Stand und Ergebnis darin, auch wenn die Limit-Order nie gefüllt wurde.
- **Breakout:** dazu jeden Abend die zehn Aktien, die ihrem Kaufniveau am nächsten sind. **Krypto:** die Niveaus für den heutigen Tagesschluss.
- Läuft auf GitHub (Workflow `journal`, für Krypto `kraken-bot`), nur mit öffentlichen Kursen. Kein Konto, keine Stückzahlen, keine Orders.
- **Geprüft:** 835 Dip- und 364 Breakout-Trades aus dem Lab ergeben im Tagebuch denselben Tag und denselben Kurs.

## Neu: Kraken-Papierkonten v1.3 und Backtest Lab v3.4 (Deutsch) — Bollinger, halb und halb mit Strong / Weak

- **Neues Papierkonto** *Half Bollinger, half strong / weak*: 40.000 $ Spielgeld, Start 31.12.2026. Eine Hälfte handelt „Bollinger-Bänder öffnen sich"
  (BTC, ETH, SOL, XRP), die andere Strong / Weak. Die fünf bisherigen Konten laufen unverändert weiter.
- **Test 2023–2026 mit Kraken-Kursen:** etwa 40 % pro Jahr, größter Rückgang etwa −19 %. Bollinger allein: 46 % und −33 %. Beide Signale zu mischen
  (nur handeln, wenn beide dasselbe sagen) war in jedem Versuch schlechter.
- **Backtest Lab:** neue Strategie *Bollinger bands open (your idea)* mit einstellbarer Länge, Breite, RSI-Grenze, Ausstieg und Stop.

## Neu: Kraken-Papierkonten v1.2 (Deutsch) — zweite Krypto-Regel, halb und halb mit Ichimoku

- **Zwei neue Konten** mit je 40.000 $ Spielgeld, Start 31.12.2026: *Half Ichimoku, half strong / weak* (ein gemeinsames Konto) und *Strong / weak only*.
  Die drei bisherigen Konten laufen unverändert weiter.
- **Regel (`kraken_rank.py`):** jeden Tag die 20 meistgehandelten Coins nach der Nähe zum 30-, 60- und 90-Tage-Hoch ordnen, die 4 stärksten long,
  die 4 schwächsten short, jede Auswahl 7 Tage. Kein Hebel, kein Stop.
- Fertige Tage liegen im Branch `bot-paper` (`kraken_rank.json`). Weiterhin kein Konto, kein Schlüssel, keine Orders.

## Neu: Kraken-Papierkonten v1.1 (Deutsch) — Ichimoku, Donchian und beide zusammen, getrennt getestet

- **`kraken_bot.py`** führt drei getrennte Konten mit je 40.000 $ Spielgeld auf den Kursen der Kraken-Perpetuals (BTC, ETH, SOL, XRP): nur Ichimoku,
  nur Donchian, beide zusammen. Long und short, höchstens 100 % investiert (kein Hebel). Start: 29.12.2026 (`kraken_bot.json`).
- **Kein Konto, kein Schlüssel, keine Orders.** Kraken hat für EU-Kunden kein festes Übungskonto. Der Bot rechnet das Papierkonto deshalb bei jedem
  Lauf ab dem Startdatum neu, aus öffentlichen Tageskerzen und Funding-Sätzen. Kosten wie im Lab (0,15 % je Seite) plus Funding.
- **Ansehen:** GitHub → *Actions → kraken-bot* → letzter Lauf → *Summary*. Er läuft täglich kurz nach 00:00 UTC.
- **Geprüft:** Alle drei Kontoverläufe über 5 und 10 Jahre gleich dem Lab. Echte Orders bei Kraken wären ein eigener, späterer Schritt.

## Neu: Alpaca-Bot v1.0 (Deutsch) — Dip und Breakout handeln automatisch mit Spielgeld

- **`alpaca_bot.py`** handelt die Regeln "Strong-stock dip" und "Breakout" (die gespeicherten Läufe aus dem Lab) auf einem
  **Paper-Konto** bei Alpaca. Er läuft als GitHub Action nach dem US-Schluss, ein eigener Computer oder Server ist nicht nötig.
- **Eigene Kasse je Strategie** (`alpaca_bot.json`, je 40.000 $ für Dip und Breakout, vom Paper-Konto mit 100.000 $). Dip: 5 Plätze zu je 20 % der Kasse.
  Breakout: 1,5 % Risiko je Trade, höchstens 20 % je Position.
- **Ablauf:** Kurse laden (Alpaca; bei reinen Paper-Konten Yahoo wie im Lab) → Verkäufe für die nächste Eröffnung → Schutz-Stops als GTC-Order bei Alpaca → neue Käufe. Drei Läufe je Nacht;
  der zweite und dritte holen nur nach, was fehlte. Positionen und Kassen werden jedes Mal aus den Orders bei Alpaca berechnet.
- **Nur Spielgeld:** Die Adresse des Echtgeld-Servers steht nicht im Programm, andere Schlüssel als Paper-Schlüssel (PK…) lehnt er ab.
- **Einrichten:** Paper-Konto bei Alpaca anlegen, API-Schlüssel erzeugen, im Repo unter *Settings → Secrets and variables → Actions* als
  `ALPACA_KEY_ID` und `ALPACA_SECRET_KEY` speichern, dann *Actions → alpaca-bot → Run workflow* mit "check".
- **Pause:** Repo-Variable `BOT_STOP` = 1 (keine neuen Käufe) oder den Workflow abschalten.
- **Geprüft:** 10 Jahre Tag für Tag mit einem nachgebauten Alpaca-Konto gespielt: 822 von 835 Dip-Trades und 361 von 362 Breakout-Trades wie
  im Lab. Unterschiede: Alpaca verbietet Kauf- und Verkaufsorder in derselben Aktie zugleich (38-mal in 10 Jahren), und ein Breakout wird
  auch gekauft, wenn er unter dem Ausbruchsniveau eröffnet (5-mal). Mit echten Alpaca-Daten ist der Bot noch nicht gelaufen.

## Neu in Backtest Lab v3.3 (Deutsch) — drei neue Strategien aus der eigenen Suche

- **Strong-stock dip · limit orders** (Universum "Whole US market"): Abends die 5 % Aktien mit der besten 12-Monats-Rendite, ADR ≥ 4 %,
  über dem 200-Tage-Schnitt, RSI(2) < 10. Für die 5 am stärksten überverkauften eine Limit-Order 0,75 × ATR unter dem Schluss, nie mehr
  Orders als freie Plätze (je 20 %). Verkauf zur Eröffnung nach dem ersten Schluss über dem Vortageshoch, spätestens nach 10 Tagen,
  Not-Stop 4 × ATR. **10 Jahre: 40 % pro Jahr, größter Rückgang −29 %, 835 Trades, Trefferquote 63 %, Profit-Faktor 1,74.**
  Ehrlich dazu: aus rund 3.700 Varianten gewählt; alle 897 Nachbarn verdienten Geld (Median 19 %). Das nicht zur Suche benutzte Jahr 2016
  verlor 27 %. Muss der Kurs 0,5 % unter das Limit fallen, bleiben 29 %. Gelöschte Aktien fehlen: live wird es schlechter.
- **Nasdaq trend + dip (3× ETF)**: TQQQ über dem 200-Tage-Schnitt des QQQ, Größe nach Zielvolatilität; dazu Dip-Käufe. Neu gegenüber der
  ersten Fassung: Dips im S&P 500 und Russell 2000 mit freiem Geld (258 statt 136 Trades). 10 Jahre: 34 % pro Jahr, −40 %. Trend- und
  Dip-Teil stehen als eigene Positionen im Trade-Log. Einen Stop gibt es nicht; jeder getestete Stop kostete Rendite.
- **Ichimoku cloud + Donchian ATR in one account** (Krypto): je Coin eine Netto-Position, jede Regel führt ihre Hälfte. In den Tests
  standen die beiden Regeln nie gegeneinander. Rendite wie Ichimoku allein, etwas kleinerer Rückgang bei 4–5 Coins.
- Der Trade-Chart zeichnet keinen Stop mehr, wenn eine Strategie keinen hat. Alte Läufe bleiben gleich (20 Läufe verglichen).

## Neu in Backtest Lab v3.2 (Deutsch) — Squeeze wieder wählbar; Breakout-Regel mit über 20 % pro Jahr im Test

- **Squeeze in the last 10 days of the base** ist wieder ein Feld (Volatility contraction), anfangs aus. Läufe aus v3.1 bleiben gleich.
- **v3.2.1:** Die Live-App hielt `btlab/bases.py` nach einem Update in der alten Fassung; neue Bedingungen gaben dann still 0 Signale.
  Jetzt werden alle Module neu geladen, und ein Rechenfehler erscheint als Meldung.
- **Gefundene Regel (Qullamaggie · Breakout, ganzer US-Markt, Tageskerzen):** Wachstums-Rang beste 15 %, ADR ≥ 3 %, ≥ 10 Mio. $ pro Tag,
  Markt "Only blocked while …", Anstieg ≥ 30 % in 21 Tagen, Basis 5–40 Tage, höchstens 35 % tief, Docht erhält die Basis, Formation
  "Any base", Near / Tight / Swing-Tief aus · Ausbruch: RVOL ≥ 3 (20 Tage), weite Kerze ≥ 2 ATR, Schluss über dem Bollinger-Band, grün,
  ≥ 0,25 ADR über dem Hoch, 1 grüne Bestätigung · Stop "Low of the entry day so far", Ziel 5R oder Schluss unter dem SMA 20 · Risiko 1,5 %,
  höchstens 20 % je Position, 100 % gesamt.
- **Test 10 Jahre:** 362 Trades, Profit-Faktor 2,41, 25 % pro Jahr, größter Rückgang −27 %. Ohne 2020: 21 %. Ohne die 10 besten Trades: 15 %.
  Bei 0,5 % Kosten je Seite: 22 %.
- **So gesucht:** Regeln auf einer Hälfte (2017–21 oder 2022–26) gewählt und auf der anderen geprüft. Fast alle freien Funde fielen dort auf
  0–6 % pro Jahr; nur diese Familie hielt in beiden Hälften. Nachbarwerte liegen meist bei 18–28 %. Juli 2015 bis Dezember 2016 (nicht zur
  Suche benutzt): 17 Trades, rund 5 % pro Jahr. Mehrere tausend Varianten, ohne gelöschte Aktien: Live wird es schlechter.

## Neu in Backtest Lab v3.1 (Deutsch) — Breakout: Trend, Kontraktion, Divergenz, Expansion; aufgeräumtes Formular

Alles betrifft **Qullamaggie · Breakout**. Gespeicherte Läufe behalten Ergebnis und Lauf-Nummer.

- **Neu wählbar:** Kurs über dem steigenden 21-Tage-EMA · 50-Tage-SMA / -EMA als Boden · schrumpfende ATR (gegen ihren 50-Tage-Schnitt
  oder ihre 60-Tage-Spanne) · positive Divergenz in der Basis (RSI, MACD, WaveTrend; normal oder versteckt) · Schluss über dem oberen
  Bollinger- / Keltner-Band · RVOL gegen 20 oder 50 Tage · weite Kerze (True Range ≥ X × ATR 14) · Einstieg per Stop-Order über dem
  Niveau, verkauft bei einem Schluss zurück darunter.
- **Fest eingebaut, kein Feld mehr:** Squeeze (Bollinger im Keltner-Kanal) in den letzten 10 Tagen der Basis · Ausbruchsniveau = höchstes
  Hoch der Basis · höchstens 5 Kerzen Warten auf die Bestätigung.
- **Entfernt:** Eröffnungsspanne, Stop weiter / näher als X × ADR, "Higher lows in the base" (doppelt mit dem Swing-Tief), "Range of the
  day ≥ X × ADR" (ersetzt durch die weite Kerze).
- **Standardmäßig an:** letztes Swing-Tief höher als das davor.
- Das Formular ist nach Themen sortiert: Trend, Kontraktion, Struktur, Einstieg, Expansion.

Einzeltests (ganzer US-Markt, Tageskerzen, 10 Jahre, Risiko 1 %; Ausgangsregel = v3.0 mit Ausbruchskerzen-Regeln, ohne Squeeze):

| Regel | Trades | Profit-Faktor | 2017–21 | 2022–26 | Konto pro Jahr | Max. Rückgang |
|---|---|---|---|---|---|---|
| Ausgangsregel | 861 | 1,63 | 1,85 | 1,43 | 11,0 % | −21 % |
| + RVOL ≥ 2 (20 Tage) | 428 | 1,85 | 2,19 | 1,56 | 8,9 % | −16 % |
| + ATR ≤ 50-Tage-Schnitt | 225 | 1,92 | 2,30 | 1,55 | 4,4 % | −12 % |
| + normale Divergenz | 114 | 2,17 | 1,82 | 2,39 | 2,3 % | −6 % |
| + 21-EMA, RVOL ≥ 1,5, kein Vix Fix | 322 | 1,94 | 2,20 | 1,72 | 8,2 % | −12 % |
| + Squeeze (fest eingebaut) | 287 | 1,71 | 1,48 | 1,98 | 3,9 % | −15 % |
| + Squeeze und höheres Swing-Tief | 157 | 1,58 | 1,54 | 1,62 | 1,9 % | −8 % |
| Stop-Order statt Schlusskurs | 7.297 | 1,24 | 1,45 | 1,09 | −3,7 % | −66 % |

Rund 300 Varianten auf denselben Daten, ohne gelöschte Aktien: Die echten Zahlen werden schlechter sein.

## Neu in Backtest Lab v3.0 (Deutsch) — Breakout: Struktur, Formationen und die richtige Ausbruchskerze

Alle neuen Felder stehen bei **Qullamaggie · Breakout** und sind anfangs aus (nur der Marktfilter und die Formation haben neue
Auswahlpunkte). Alte Läufe behalten Ergebnis und Lauf-Nummer.

- **Setup:** 50-Tage- über 200-Tage-Durchschnitt · Vix Fix in der Basis (kein Panik-Signal erlaubt / nötig) · letztes Swing-Tief
  höher als das davor · Squeeze (Bollinger im Keltner-Kanal) · ruhiges Volumen am Ende der Basis.
- **Formation:** 13 echte Formationen aus bestätigten Swing-Hochs und -Tiefs (Flagge, Wimpel, Dreiecke, Keil, Rechteck, Doppel- /
  Dreifachboden, umgekehrte SKS, Tasse mit Henkel, Kontraktion, Megafon) oder "Any real pattern".
- **Markt:** "Only while SPY and QQQ close above their 50-day EMA".
- **Ausbruchskerze:** Niveau wählbar (höchstes Hoch, höchster Kerzenkörper, getesteter Widerstand, Pivot, fallende Formationslinie);
  ein Docht über das Hoch kann die Basis erhalten statt sie neu zu beginnen; Körper ≥ X × ATR; MACD / RSI / WaveTrend; fallende
  Linie zuerst gebrochen. Es zählt immer nur der erste **Schluss** über dem Niveau.
- **Trade-Chart:** gelbes Quadrat = Ausbruchskerze, gelbe gestrichelte Linie = Niveau, violette Linien = Formation. Die Trade-Liste
  nennt Datum, Abstand, Körper und Volumen der Ausbruchskerze.

Gemeinsame Einstellungen der Tabelle: ganzer US-Markt, Tageskerzen, 10 Jahre, Anstieg ≥ 35 % in 21 Tagen, Basis 5–40 Tage, höchstens
45 % tief, mindestens 10 Mio. $ pro Tag, Rang / Tight / Near aus, 50 > 200, SPY und QQQ über dem EMA 50, Stop = Tief der Basis, Ziel 3R
oder Schluss unter dem SMA 20, Risiko 1 % / höchstens 20 % je Position.

| Regel | Trades | Profit-Faktor | 2017–21 | 2022–26 | Konto pro Jahr | Max. Rückgang |
|---|---|---|---|---|---|---|
| Grundregel | 963 | 1,54 | 1,87 | 1,27 | 8,6 % | −24 % |
| + Docht erhält die Basis, MACD > 0, Körper ≥ 1 ATR | 861 | 1,63 | 1,85 | 1,43 | 11,0 % | −21 % |
| + kein Vix-Fix-Signal in der Basis | 472 | 1,77 | 2,01 | 1,57 | 9,5 % | −13 % |

Trades und Profit-Faktor der Tabelle zählen alle Signale. Die App zeigt nur die Trades, für die im Konto Platz war: 818 / 1,46,
783 / 1,56 und 457 / 1,75; mit 2 % Risiko und höchstens 25 % je Position 401 / 1,74, 14,8 % pro Jahr, −16 %.

Rund 250 Varianten wurden auf denselben Daten probiert und die Datei enthält keine gelöschten Aktien: Die echten Zahlen werden
schlechter sein.

## Neu in Backtest Lab v2.9 (Deutsch) — Cloud breakout: halbe Ausbrüche auslassen

**Dateien:** `btlab/config.py`, `strategies.py`, `__init__.py`.

- **Min. distance of the close beyond the cloud (%):** Die Signalkerze muss mindestens so weit über (Short: unter) der Wolke schließen.
  0 = aus. Mit „Wait at most N candles“ über 1 darf ein späterer Schluss den Abstand noch erreichen.
- Test (Tageskerzen, Stop 1,5 %, 1 Tag warten, MACD über null): Bei Bitcoin lagen in 5 Jahren 9 Trades unter 1,5 % Abstand, alle verloren.

## Neu in Backtest Lab v2.8 (Deutsch) — Cloud breakout: warten, MACD, überkauft / überverkauft

**Dateien:** `btlab/config.py`, `strategies.py`, `exits.py`, `sim.py`, `chartdata.py`, `__init__.py`, `backtest_app.py`.

Alles unter „Strategy parameters“, Standard ist aus. Shorts gelten immer gespiegelt.

- **Wait for N days outside the cloud:** So viele weitere Tagesschlüsse muss der Kurs außerhalb der Wolke bleiben (0–30). Bei 4 Stunden
  und kleiner zählen Kerzen.
- **MACD condition:** über der Nulllinie oder einem eigenen Niveau (% des Kurses), über der Signallinie, beides zusammen, frühe Wende
  (über der Signallinie, noch unter null), frischer Schnitt der Signal- oder Nulllinie (höchstens N Kerzen alt), steigendes Histogramm.
  Längen frei wählbar (12 / 26 / 9).
- **Overbought / oversold:** überdehnte Einstiege auslassen, nur nach dem Gegenextrem, beides, oder nur bei starkem Schwung. Gemessen mit
  RSI, WaveTrend, MACD (höchste / niedrigste 10 % der letzten 250 Kerzen) oder einem der drei. Grenzen frei wählbar.
- **Entry only if this indicator agrees:** RSI über 50, WaveTrend, 2 von 3, alle 3, SMA200, Volumen. **Wait at most N candles** gibt den
  Bedingungen Zeit.
- **Size of a long that comes up from below the cloud:** kleinere Position für Longs, die von unten durch die Wolke kommen.
- **Exit ideas:** Kursziel aus der Marktstruktur (nächstes Hoch, Spanne, Fibonacci 1,618) und Ausstieg, wenn MACD, WaveTrend oder RSI dreht.
- **Exits → Partial:** Teilziele jetzt in R, ATR oder %. Fehler behoben: Nach einem Teilverkauf führte bei Cloud breakout ein versteckter
  Stop von 2 × ATR den Rest; jetzt führt ihn die Wolke.
- **Chart:** MACD, RSI und WaveTrend erscheinen unter dem Trade-Chart, sobald eine Regel sie benutzt.

## Neu in Backtest Lab v2.7 (Deutsch) — Kumo-Ausbruch mit 4 Stunden und 1 Tag zusammen

**Dateien:** `btlab/config.py`, `strategies.py`, `exits.py`, `metrics.py`, `sim.py`, `chartdata.py`, `__init__.py`, `backtest_app.py`.

- **Timeframe** steht direkt unter der Strategie (v2.7.1): „1 day only“ (Standard), „4 hours only“ oder „Both“.
- **Both** (nur Krypto): Beide Wolken handeln nebeneinander, jede mit
  eigener Position. Schluss über der Wolke = Long, darunter = Short, innerhalb wird nichts eröffnet. Das Tagessignal zählt mit dem
  Tagesschluss (00:00 UTC).
- **Size of a 1-day trade / 4-hour trade:** Anteil am Konto, Vorgabe 70 % und 30 % (Vorschlag, zusammen ohne Hebel).
- **Min. closes inside the cloud = 0** (neuer Standard): Auch eine Kerze, die durch die ganze Wolke springt, ist ein Ausbruch.
- **Ausstieg nur über die Wolke** (v2.7.1): Standard ist der Schluss durch die andere Seite der Wolke, dazu der Stop 1 % jenseits
  der Wolkenlinie. Conversion und Base Line dienen nur noch der Berechnung von Leading Span A.
- **Chart:** 4-Stunden- und Tageswolke zusammen; der Trade-Name endet auf 4H oder 1D.
- **Kontorechnung bei Cloud breakout korrigiert:** „Equal split“ zählte am Tag eines Wechsels Long → Short das Kapital doppelt und
  halbierte so Gewinn und Verlust dieses Tages. Jetzt kauft jeder Trade seinen Anteil und hält ihn. Trades bleiben gleich, die Rendite
  ändert sich (Beispiel Bitcoin 1 Tag, 10 Jahre: +1.324 % statt +781 %).

## Neu in Backtest Lab v2.6 (Deutsch) — auf die grüne Kerze warten statt aufgeben

**Dateien:** `btlab/config.py`, `traders.py`, `__init__.py`.

Mit 1-Stunden-Kerzen blieb von 9 Trades keiner übrig: PLTR und GEN scheiterten an einer roten Kerze von 1 bis 3 Cent, ON und MCHP daran,
dass der Ausbruch in der letzten Stunde kam.

- **… wait at most X candles for it** (5): Eine rote Kerze wird nie gekauft, aber das Warten geht weiter, solange der Kurs über dem
  Basis-Hoch schließt. Ein Schluss zurück in der Basis beendet es. 1 = wie bisher nur die direkt folgende Kerze.
- Ein Ausbruch in der letzten Stunde zählt, die Bestätigung kommt dann am nächsten Morgen.

| Standard, Tageskerzen, 10 Jahre (Trades / Profit Factor) | S&P 500 | ganzer US-Markt |
|---|---|---|
| nur die nächste Kerze | 8 / 9,30 | 70 / 0,91 |
| bis zu 5 Kerzen warten | 11 / 6,68 | 102 / 1,07 |
| bis zu 5 Kerzen warten, ohne Formation | 13 / 8,49 | 138 / 1,13 |

## Neu in Backtest Lab v2.5 (Deutsch) — starker Ausbruch ist jetzt Standard, auch mit 1- und 4-Stunden-Kerzen

**Dateien:** `btlab/config.py`, `traders.py`, `__init__.py`, `backtest_app.py`.

Anlass: Käufe wie UAL (3 Cent über dem Basis-Hoch, 0,75 × Volumen, Tagesschluss wieder darunter) und VIST (8 Cent darüber, nächste
Kerze rot). In diesen Läufen waren alle Filter aus, und die Bestätigung gab es bisher nur mit Tageskerzen.

- **Standard bei „Qullamaggie · Breakout“:** grüne Ausbruchskerze · Schluss mindestens 0,25 × ADR über dem Basis-Hoch · Volumen
  mindestens Durchschnitt · die nächste Kerze schließt auch grün und über dem Hoch, erst dann Kauf · nur aus einer Formation.
- **Confirmation** gilt für jede Kerzengröße (Tag, 4 Stunden, 1 Stunde …). Öffnet die Kaufkerze wieder in der Basis, entfällt der Kauf.
- **Volumen bei kleinen Kerzen** (v2.5.1): verglichen wird mit dem Schnitt der letzten 20 Sitzungen bis zur selben Uhrzeit. Vorher
  war die Regel nachmittags zu streng und morgens zu locker (Yahoos Stundenkerzen enthalten nur 85–95 % des Tagesvolumens).
- **Dreieck** strenger: Es muss auch enger werden (zweite Hälfte höchstens 70 % so breit wie die erste).
- **Start from** mit einem Lauf vor v2.5: Der starke Ausbruch wird eingeschaltet, ein Hinweis steht in der Seitenleiste. Gespeicherte
  Läufe bleiben unverändert und reproduzierbar.

**Test** (Einstellungen aus dem Lauf 20261225-191640, Tageskerzen, 10 Jahre, alle Signale, Trades / Profit Factor):

| Regeln | S&P 500 | ganzer US-Markt |
|---|---|---|
| alles aus | 40 / 1,73 | 430 / 0,83 |
| grün + 0,25 ADR + Bestätigung | 13 / 4,02 | 130 / 0,91 |
| … + Formation | 11 / 3,12 | 95 / 0,85 |
| … + Formation + Volumen ≥ 1,0 × (Standard) | 8 / 9,30 | 70 / 0,91 |
| … + Formation + Volumen ≥ 1,5 × | 4 / 4,33 | 35 / 0,86 |

8 Trades in 10 Jahren sind zu wenig für ein Urteil; im ganzen Markt bleibt die Strategie im Minus. Die Formation allein hilft nicht.

## Neu in Backtest Lab v2.4 (Deutsch) — Verkauf, wenn sich ein Top bildet

**Dateien:** `btlab/config.py`, `traders.py`, `exits.py`, `__init__.py`, `btlab/assets/trade_chart.html`.

Das Feld „No new high for N days“ aus v2.3 ist entfernt. An seiner Stelle steht (alle Long-Strategien der Trader, „aus“ als
Vorgabe, ältere Läufe bleiben gleich):

- **Sell when a top forms:** an N Tagen (3) am selben Niveau abgeprallt (Tageshoch höchstens 0,5 × ADR unter dem höchsten Hoch
  seit dem Einstieg, kein Schluss darüber), Doppel- / Dreifachtop (die letzten Hochs liegen höchstens 0,5 × ADR auseinander),
  Schulter-Kopf-Schulter (höheres Hoch zwischen zwei tieferen, die höchstens 1 × ADR auseinander liegen) oder alles davon.
- **… sold at:** erster roter Schluss nach dem letzten Hoch (früh) oder Schluss unter der Nackenlinie (klassisch). Verkauft wird
  zur nächsten Eröffnung.
- **… only if the top is at least X × ADR above the entry** (1,0) und **… a high counts after a fall of X × ADR** (0,75).
  Die Zahlen sind Vorschläge.

**Test** (Einstellungen aus dem Lauf 20261225-191640, 10 Jahre, alle Signale, Trades / Profit Factor):

| Verkauf | S&P 500 | ganzer US-Markt |
|---|---|---|
| nur festes Ziel 2,5 ADR | 40 / 1,73 | 430 / 0,83 |
| Ziel + 3 Tage am selben Niveau, erster roter Schluss | 40 / 1,91 | 431 / 0,82 |
| Ziel + 3 Tage am selben Niveau, Nackenlinie | 40 / 1,81 | 431 / 0,77 |
| Ziel + Doppel- / Dreifachtop oder SKS, erster roter Schluss | 40 / 1,97 | 431 / 0,82 |
| Ziel + alles, erster roter Schluss | 40 / 1,77 | 431 / 0,80 |
| Filter v2.3 + Ziel | 13 / 4,02 | 130 / 0,91 |
| Filter v2.3 + Ziel + 3 Tage am selben Niveau | 13 / 4,57 | 130 / 0,75 |

Im S&P 500 hilft der frühe Verkauf etwas, im ganzen Markt nicht. Ohne festes Ziel hängt das Ergebnis an ein bis zwei sehr großen
Trades. 13 bis 40 Trades in 10 Jahren sind zu wenig für ein sicheres Urteil.

## Neu in Backtest Lab v2.3 (Deutsch) — Filter gegen Fehlausbrüche, Formationen, Verkauf ohne neues Hoch

**Dateien:** `btlab/config.py`, `traders.py`, `exits.py`, `sim.py`, `__init__.py`, `btlab/assets/trade_chart.html`.

Neue Felder bei „Qullamaggie · Breakout“, alle stehen auf „aus“ (ältere Läufe bleiben gleich):

- **Breakout candle must close green**, **Close in the upper part of the breakout candle**, **Close at least X × ADR above the
  base top** — alles am Schluss der Ausbruchskerze bekannt.
- **Confirmation: the next N days close green above the top** — kauft einen Tag später. Eine rote Folgekerze oder eine
  Eröffnung zurück in der Basis sagt den Kauf ab. Ob der Kauftag selbst rot schließt, weiß man bei der Eröffnung nicht.
- **Formation:** Dreieck, Kontraktion, Flagge oder eine davon (Definition steht im Hilfetext, Zahlen sind Vorschläge).
- **No new high for N days** (alle Trader-Strategien; in v2.4 durch „Sell when a top forms“ ersetzt).
  **Fake breakout:** verkauft, wenn der Kurs in N Tagen wieder unter dem Basis-Hoch schließt.

**Test** (Einstellungen aus dem Lauf 20261225-191640, 10 Jahre bis 24.12.2026, alle Signale, Trades / Profit Factor):

| Regeln | S&P 500 | ganzer US-Markt |
|---|---|---|
| ohne neue Regeln | 40 / 1,73 | 430 / 0,83 |
| grün + 0,25 ADR + 1 Tag Bestätigung | 13 / 4,02 | 130 / 0,91 |
| … und Marktfilter (Nasdaq 10 > 20 Tage) | 11 / 3,76 | 87 / 1,08 |
| … und mindestens 100 Mio. $ Umsatz am Tag | 12 / 3,55 | 39 / 1,24 |
| nur: 3 Tage kein neues Hoch (ab 1 ADR Gewinn) | 40 / 1,59 | 431 / 0,77 |
| nur: Volumen ≥ 1,5 × | 12 / 2,74 | 134 / 0,82 |

Die Bestätigung hilft am meisten, der Verkauf ohne neues Hoch kostet im Schnitt Gewinn. 11 bis 40 Trades in 10 Jahren sind zu
wenig für ein sicheres Urteil.

## Neu in Backtest Lab v2.2 (Deutsch) — ganzer US-Aktienmarkt als Universum, weniger Arbeitsspeicher

**Dateien:** `btlab/usmarket.py` (neu), `tools/fetch_us_market.py` (neu), `.github/workflows/btlab-us.yml` (neu),
`btlab/universe.py`, `config.py`, `sim.py`, `traders.py`, `chartdata.py`, `__init__.py`, `backtest_app.py`, `tools/codemap.py`.

- **Universum „Whole US market (S&P 500 + Nasdaq + Russell 2000)“** für die Qullamaggie- und Luk-Strategien: alle Stammaktien
  und ADRs an NYSE, Nasdaq und NYSE American (5.581 am 24.12.2026), dazu frühere Indexmitglieder. 4.712 davon hatten je
  mindestens 5 Mio. $ Tagesumsatz und sind enthalten.
- **Zugehörigkeit je Tag:** Es zählen Preis und Dollar-Umsatz des jeweiligen Tages, keine heutige Indexliste. Der Growth rank
  vergleicht nur Aktien, die an diesem Tag handelbar waren.
- **Kurse** kommen aus einem Paket (Branch `btlab-us`), das eine GitHub Action jeden Samstag neu schreibt. Die App lädt es
  einmal und liest es von der Festplatte. Ein 10-Jahres-Lauf brauchte im Test 45 Sekunden und 430 MB.
- **Grenze:** Aktien, die heute nicht mehr notiert sind, fehlen (auch 138 frühere Indexmitglieder) — Ergebnisse sehen besser
  aus, als sie waren.
- **Weniger Speicher:** Kurse liegen nur noch einmal im Speicher; bei einer neuen Einstellung werden nur fehlende Aktien
  geladen. Vorher startete die App nach vielen Läufen neu und verlor Läufe, die nur auf dem Server lagen.
- **Russell 2000:** neue Adresse der iShares-Liste, die alte bleibt als Ersatz.

**Test** (10 Jahre bis 24.12.2026, Tageskerzen, Kosten 0,15 % je Seite, alle Signale; PF = Profit Factor):

| Regeln | Trades | PF | 2016–19 / 2020–21 / 2022–24 / 2025–26 |
|---|---|---|---|
| Breakout mit den S&P-Einstellungen (Rang 20, ADR 3, Ziel 8 %) | 1.660 | 0,93 | 0,85 / 1,14 / 0,71 / 1,03 |
| … nur ab 100 Mio. $ Umsatz am Tag | 464 | 1,09 | 0,73 / 1,23 / 0,73 / 1,40 |
| … nur die besten 5 % beim Wachstum | 490 | 0,78 | 0,76 / 0,77 / 0,77 / 0,85 |
| Startversion Qullamaggie · Breakout | 1.956 | 0,88 | 0,93 / 1,06 / 0,61 / 0,94 |
| Startversion Qullamaggie · Earnings gap (EP) | 845 | 1,09 | 1,23 / 0,80 / 1,07 / 1,20 |
| Startversion Martin Luk · Pullback long | 4.905 | 0,94 | 0,82 / 1,26 / 0,85 / 0,88 |

Der Breakout, der auf dem S&P 500 mit denselben Einstellungen PF 1,71 hatte, verdient auf dem ganzen Markt nichts.
Auch die Earnings-gap-Strategie blieb im Konto-Modell (Risiko 0,5–4 %) mit −0,1 bis −2,3 % im Jahr im Minus.

## Neu in Backtest Lab v2.1 (Deutsch) — Bilanz-Regeln, Gewinnmitnahme nach ADR, Gewinnsicherung, Basis im Chart

**Dateien:** `btlab/earnings.py` (neu), `btlab/config.py`, `exits.py`, `sim.py`, `traders.py`, `chartdata.py`, `__init__.py`,
`btlab/assets/trade_chart.html`, `backtest_app.py`.

- **Bilanztermine** (SEC-Formular 8-K, Punkt 2.02; Ersatz Yahoo). Filters → „No entry when the earnings report is within X
  trading days“; Exits → „Earnings report“: halten, immer vorher verkaufen oder nur mit mindestens X R Gewinn halten. Verkauft
  wird zum Schluss der letzten Kerze vor den Zahlen. Fehlen Termine, steht das als Warnung im Lauf.
- **Abstände in ADR** (durchschnittliche Tagesspanne, für jede Kerzengröße gleich) bei allen Trader-Strategien: „Stop at least
  X × ADR“, „Sell everything at X × ADR“, Teilverkauf „At a profit of X × ADR“.
- **Profit lock** (Exits): ab X R wird höchstens der eingestellte Anteil des besten Gewinns wieder abgegeben.
- **Chart:** blaue Basis mit Ausbruchslinie auch auf 1-Stunden-Kerzen, blassrote Fläche = Risiko bis zum ersten Stop.
- Alle neuen Felder stehen auf „aus“; ältere Läufe bleiben gleich und werden wiedererkannt.
- **Test** (Breakout-Startversion, Tageskerzen, Dez. 2016 – Dez. 2024): „vorher verkaufen, außer mit 1 R Gewinn“ senkt den
  größten Verlust von −6,4 R auf −3,1 R, Profit Factor 0,89 → 1,01. 2022–2024 verloren alle getesteten Varianten Geld.

## Neu in Backtest Lab v2.0 (Deutsch) — Qullamaggie und Martin Luk, je Trader getrennt, mit Scan am Vorabend

**Dateien:** `btlab/traders.py` (neu), `btlab/config.py`, `strategies.py`, `exits.py`, `sim.py`, `chartdata.py`, `__init__.py`,
`btlab/assets/trade_chart.html`, `backtest_app.py`, `tools/codemap.py`.

- **Zehn Strategien** aus den Video-Notizen, im Feld „Strategy“ mit dem Namen des Traders davor. Qullamaggie: Breakout,
  Earnings gap (EP), Washout bounce, Parabolic short, Lost-momentum short. Martin Luk: Pullback long, Gap-down bounce
  (ETFs), Parabolic short, Pullback short, Fakeout short.
- **Scan:** läuft im Backtest an jedem Abend über das ganze Universum, nur mit Daten bis zu diesem Abend: Preis,
  Dollar-Volumen, ADR, Trend Intensity, Wachstums-Rang über 1 / 3 / 6 Monate, danach Marktfilter (QQQ 10 / 20 Tage) und
  Setup. Der Einstieg folgt am nächsten Tag. Neue Karte „Evening scan“ im Ergebnis: Aktien je Tag nach jeder Stufe.
- **Chart view:** Einstieg wahlweise auf 1-Tages-, 4-Stunden-, 1-Stunden-, 30-, 15- oder 5-Minuten-Kerzen; Scan und Setup
  bleiben täglich. Aktien-Kerzen kommen von Yahoo (1 / 4 Stunden rund 2 Jahre, 5–30 Minuten rund 60 Tage), der
  Testzeitraum wird dann gekürzt. 4 Stunden = 9:30–13:30 und 13:30–16:00 New York.
- **Neu im Ausstieg:** Teilverkauf nach N Tagen, bei X R oder an einem Durchschnitt, danach Stop auf Einstieg; Ziel-
  Durchschnitt; Höchsthaltedauer.
- **Formular:** Zwischenüberschriften (Chart view, Scan, Market, Setup, Entry, Stop, Exit) und Hilfetexte mit der Quelle.
  Werte, die nicht von den Tradern stammen, heißen dort „suggestion“.

Startversionen, je ein Lauf ohne Anpassung: S&P 500, Dez. 2016 – Dez. 2024 (Hold-out ab Dez. 2024 versiegelt),
Tageskerzen, 0,15 % Kosten je Seite, Ergebnis je Trade nach Kosten:

| Strategie | Trades | Trefferquote | Profit-Faktor | Ø je Trade (R) | Ø je Trade (%) |
|---|---|---|---|---|---|
| Qullamaggie · Breakout | 260 | 24 % | 0,89 | −0,05 R | −0,33 % |
| Qullamaggie · Earnings gap (EP) | 88 | 24 % | 0,54 | −0,42 R | −1,47 % |
| Qullamaggie · Washout bounce | 285 | 52 % | 2,04 | +0,12 R | +4,22 % |
| Qullamaggie · Parabolic short | 121 | 51 % | 1,70 | +0,29 R | +1,73 % |
| Qullamaggie · Lost-momentum short | 399 | 33 % | 0,72 | −0,43 R | −0,48 % |
| Martin Luk · Pullback long | 2.633 | 26 % | 0,94 | −0,30 R | −0,08 % |
| Martin Luk · Parabolic short | 37 | 38 % | 0,32 | −0,32 R | −1,21 % |
| Martin Luk · Pullback short | 3.363 | 34 % | 0,72 | −0,38 R | −0,30 % |
| Martin Luk · Fakeout short | 137 | 37 % | 0,67 | −0,31 R | −0,57 % |

Keine Startversion ist belastbar profitabel. Washout bounce und Parabolic short sind nur wegen März–Juni 2020 im Plus
(247 von 285 bzw. 89 von 121 Trades); ohne diese Monate liegt der Profit-Faktor bei 1,09 bzw. 0,33. Gap-down bounce ist
nicht getestet (keine Sektor-ETF-Kurse in den Testdaten). Grenzen: große US-Aktien statt kleiner Momentum-Werte, keine
Gewinntermine, keine Leihkosten, Einstieg erst am nächsten Morgen statt im Tagesverlauf, 140 frühere Mitglieder ohne Kurse.

## Neu in v5.75 (Deutsch) — Großansicht stabil, Stock-Brief-Chart lesbar, alle Bereiche ziehbar, Assistent ohne Lücke

**Dateien:** `app.py`, `chart.py`, `pulse_chart/index.html`, übrige Module nur Versionsnummer, `CODEMAP.md`, `CLAUDE.md`,
`README_1.md`.

- **Großansicht springt nicht mehr:** Beim Neuberechnen legte Streamlit einen Filter auf die Seite, der den großen Chart
  kurz aus dem Vollbild warf. Der Filter ist weg, und die Großansicht hält ihre Größe, bis „Exit fullscreen“ gedrückt wird.
- **Stock Brief · Price, zones & momentum:** keine Texte mehr auf den Kerzen. Zonen (R1, S1, Retest …) stehen rechts
  neben dem Chart, Breakout / Retest sind kleine Pfeile an der Kerze mit Namen oben neben der Legende.
- **Größe frei ziehbar:** im Stock Brief RSI, MACD und die ganze Chart-Höhe über Griffe; im großen Markets-Chart
  zusätzlich zur Höhe jedes Indikators jetzt auch die Gesamthöhe über den Balken unter dem Chart. Doppeltipp auf einen
  Griff = Standard. Alles wird im Browser gespeichert.
- **Pulse Assistant:** Der leere Streifen rechts daneben ist weg (14 statt 80 px), der Inhalt rechts wird breiter.

## Neu in v5.74 (Deutsch) — Startseite: Hintergrund wie vorher, grüne Linie mit mehr Puls

**Dateien:** `app.py`, übrige Module nur Versionsnummer, `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

- Hintergrund zurück auf den Stand vor v5.73: keine EKG-Linie, keine goldene Linie, keine Punkte und Funken mehr.
- Nur die grüne Kurslinie ist präsenter (eigene, hellere Ebene, gleiche Strichstärke), schlägt sanft wie ein Puls, und
  zwei Lichtpulse laufen schneller durch (alle ~3 s statt 9 s an jeder Stelle).
- Login-Karte wieder in der ursprünglichen Größe; nur bei niedrigem Fenster (≤ 820 px Höhe) kompakter, damit
  Imprint, Disclaimer, Data & Privacy und die ©-Zeile beim Öffnen sichtbar bleiben.

## Neu in v5.73 (Deutsch) — Indikatoren einzeln, Stock Brief bündig, Startseite, Datenquellen

**Dateien:** `app.py`, `engine.py`, `econ.py`, `pulse_chart/index.html`, `tools/fetch_us_data.py`, übrige Module nur
Versionsnummer, `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

- **Indikatoren einzeln ziehen:** Jeder Indikator unter dem Chart (Volumen, RSI, MACD, Stochastic …) hat eine eigene
  Oberkante — ziehen ändert nur diesen einen, der Kurs-Bereich gleicht aus (mindestens 36 px je Indikator, im Browser
  gespeichert). Doppeltipp auf eine innere Kante = Höhen zurücksetzen; Doppeltipp auf den oberen Griff = ausblenden.
- **Stock Brief · Bull vs bear:** „Outlook by horizon“ entfernt, „What to watch“ steht jetzt vor „🔥 In focus“; die drei
  Karten enden auf einer Linie.
- **Patterns spotted:** neben dem stärksten Muster ein zweites, wenn es ein echtes, noch gültiges gibt (etwas älter oder
  knapper, z. B. Divergenz bis 20 Sitzungen, Retest bis 40) — nie erfunden. Der Block geht über die volle Breite und
  endet auf einer Höhe mit Momentum rechts; der Hinweis sitzt unten.
- **Startseite / Login:** Hintergrund lebendiger — durchlaufender EKG-Puls, goldene Zweitlinie, pulsierende Kurspunkte
  mit Ring-Wellen, aufsteigende Funken in Mint / Gold, atmende Balken (nur CSS, ruhig, ohne Ladezeit). Karte kompakter,
  Seite = eine Bildschirmhöhe: Imprint, Disclaimer, Data & Privacy und die ©-Zeile sind beim Öffnen ganz sichtbar
  (iPad quer, Laptop; bei sehr niedrigen Fenstern etwas enger).
- **Datenquellen:** FRED-Mirror läuft wieder über die API (Secret `FRED_API_KEY`) — 31 Reihen aktuell. Neu im Mirror
  `PAYEMS` und `CES0500000003`: Wenn BLS (ohne Schlüssel, Tageskontingent) und DBnomics nicht antworten, kommen
  Beschäftigung, Arbeitslosenquote und Stundenlöhne aus dem Mirror.

## Neu in v5.72 (Deutsch) — Chart wie TradingView, Key stats, Ausblick, schneller

**Dateien:** `app.py`, `engine.py`, `mock_data.py`, `chart.py`, `econ.py`, `pulse_chart/index.html`, `pulse_fx.js`,
`tools/fetch_us_data.py`, `.github/workflows/econ-data.yml`, übrige Module nur Versionsnummer, `CODEMAP.md`, `CLAUDE.md`,
`README_1.md`.

- **Volumen- / RSI-Bereich:** Griff zwischen Chart und Indikatoren ziehen = größer / kleiner; Doppeltipp auf den Griff
  oder in den Indikator-Bereich = ausblenden; Tipp auf „▴ Volume · RSI“ = wieder einblenden (im Browser gespeichert).
- **Doppelklick / Doppeltipp zoomt nicht mehr:** auf den Kerzen öffnet sich „Candles“ — Körper, Rahmen, Docht je
  bullisch / bärisch, „nach dem Vortagesschluss färben“; Farbpalette (Grautöne, Regenbogen, Abstufungen), Deckkraft,
  eigene Farben über „+“ (Farbspektrum + Farbcode, gespeichert). Vorschau sofort, OK speichert im Profil (alle Geräte),
  Abbrechen stellt zurück. Auch über das Kerzentyp-Menü → „Candle colours…“.
- **Vollbild bleibt:** „Fullscreen“ legt den Chart über die ganze Seite (kein Browser-Vollbild mehr, das iPadOS beim
  Herunterwischen beendet); die Seite darunter scrollt nicht, Doppeltipp schließt nichts — nur „Exit fullscreen“.
- **Notizen im Chart:** neues Werkzeug „T“ links — Text, Note, Price Note, Callout; Text-Eingabe im Fenster, Doppeltipp
  zum Bearbeiten; Kästen weichen einander aus.
- **Forex & News:** Abstand unter „Data sources — Live data“ etwas kleiner (16 → 9 px), sonst nichts geändert.
- **FRED-Mirror:** FRED sperrt seit 19.12. GitHubs Server (403 / Zeitüberschreitung). Die Action versucht jetzt die
  offizielle FRED-API (kostenloser Schlüssel als GitHub-Secret `FRED_API_KEY`), andere Pfade, bricht schnell ab und
  veröffentlicht bei Fehlern die alten Werte samt Grund — die App zeigt den echten Grund statt „Action failing?“.
- **Key stats:** fehlende Werte aus weiteren echten Quellen (Bewertung mit SEC-Rückfall, Analysten, Dividenden-
  Historie, Beta aus Tagesrenditen = „calc.“); Kacheln statt Liste, 52-Wochen-Spanne als farbiger Balken mit Markierung.
- **Stock Brief:** „Bull vs bear“ mit „🔥 In focus“ (prägnante aktuelle Signale), „What to watch“ direkt darunter und
  abgegrenztem Block „Outlook by horizon“ (kurz / mittel / lang, nur was die Daten zeigen).
- **Schneller:** Community-Quellen gleichzeitig statt nacheinander, Nachrichten und Community parallel und schon beim
  Vorladen; doppelte Abfragen werden zusammengelegt. Firmenwechsel im Suchfeld mit ruhigem Lade-Übergang.

## Neu in v5.71 (Deutsch) — prägnante Muster, sauberer Chart, nur Unternehmens-News

**Dateien:** `app.py`, `engine.py`, `mock_data.py`, `pulse_chart/index.html`, übrige Module nur Versionsnummer,
`CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

- **Patterns spotted:** höchstens die 2 stärksten Muster statt einer langen Liste — bewertet nach Art, Klarheit und
  Aktualität. Gescheiterte Formationen (z. B. ein Doppelboden, dessen Tiefs schon unterschritten sind), erledigte
  (Kursziel erreicht) und alte fallen weg; je Richtung nur eine Chartformation (Doppeltop und SKS auf denselben Hochs
  wären doppelt). Gibt es nichts Klares, steht nur „No standout chart pattern right now“. Auch „What the chart says“
  nennt nur noch dieses Muster.
- **Technicals bündig:** linke Spalte (Chart + Muster) und rechte Spalte (Levels + Momentum) enden auf gleicher Höhe.
- **Blaue Linie im Chart:** war eine gespeicherte Zeichnung — auf dem iPad wurde bei aktivem Zeichenwerkzeug aus einem
  Wischen eine Trendlinie. Jetzt setzt auf Touch nur ein kurzer Tipp einen Punkt, Wischen verschiebt das Chart. Die
  Linie im EUR/USD-Chart des Besitzers wird einmal entfernt (andere Zeichnungen bleiben). Der blaue iOS-Markier-Griff
  (langes Drücken markierte Text im Chart) erscheint nicht mehr.
- **News nur zum Unternehmen:** jede Nachrichtenquelle (außer SEC-Meldungen) und jeder Beitrag muss das Unternehmen
  nennen (Ticker, Name oder Marke, z. B. Google für Alphabet); Marktberichte („Stock market today …“) und Beiträge, die
  $SPY / $QQQ oder mehrere fremde Ticker mischen, fallen weg. Der Feed rechts heißt „More about <Ticker>“, zeigt zuerst
  Unternehmens-Meldungen und Analysten-Einstufungen und füllt mit weiteren Meldungen der letzten 30 Tage (Google News,
  gefiltert) auf.

## Neu in v5.70 (Deutsch) — Stock Brief: volle Kacheln, Business-Punkte, Feed, Muster

**Dateien:** `app.py`, `engine.py`, `mock_data.py`, übrige Module nur Versionsnummer, `pulse_chart/index.html` (Meta),
`CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

- **Untere Kacheln bei jeder Aktie:** Next earnings, Analyst targets, Insiders · 6 months und Short interest stehen
  immer da. Fehlt der echte Wert, greift ein belegter Rückfall: Termin aus Yahoo, sonst geschätzt (letzter Bericht +
  ein Quartal, mit „~“ und „estimated“ markiert); Insider aus Form-4-Summe, sonst aus den Einzel-Transaktionen der
  letzten 6 Monate, sonst nur der Insider-Anteil; Short Interest aus FINRA, sonst Yahoo. Gibt es gar nichts, steht
  klar „Not reported“ / „No coverage“ / „Not announced“ mit Grund — nie erfundene Zahlen. Datum in einer Zeile, das
  Jahr steht darunter.
- **„In 30 seconds“ → Business:** 3–4 konkrete Punkte (was die Firma ist, ihre Bereiche aus der Beschreibung, sonst
  die größten SEC-Segmente mit Umsatzanteil, sonst Sektor / Mitarbeiter). Die drei Overview-Karten sind gleich hoch,
  Fußzeilen („What to watch“, Hinweis der Factor Grades) sitzen unten; Factor Grades zeigen auch in Simple den
  wichtigsten Grund je Faktor.
- **News & X:** Unter „What X is saying“ füllt „More from the feed“ die rechte Spalte bis zur Höhe der linken —
  weitere Schlagzeilen, Analysten-Einstufungen der letzten 90 Tage (Firma, Rating, Kursziel alt → neu) und weitere
  Beiträge, alles nach Zeit sortiert. Es werden nur ganze Zeilen gezeigt, der Rest-Platz wird verteilt.
- **Watchlist-Stern** sitzt exakt mittig im 44 × 44-Knopf.
- **Technicals → „Patterns spotted · N“:** alle erkannten Muster der letzten 60 Sitzungen statt nur eines — Chart-
  Muster (mit Kursen, Daten, Nackenlinie gebrochen / nicht gebrochen, Kursziel = Musterhöhe), RSI- / MACD-
  Divergenzen (regulär und versteckt, mit Werten), Kerzenmuster, Golden / Death Cross, Ausbruch / Einbruch mit Retest.
  Jede Zeile: bullish / bearish, „vor N Sitzungen“, Details; oben die Bilanz bullish : bearish.

## Neu in v5.69 (Deutsch) — gleiche Anordnung auf Laptop und iPad, schnelleres Laden

**Dateien:** `app.py`, `mock_data.py`, übrige Module nur Versionsnummer, `pulse_chart/index.html` (Meta), `CODEMAP.md`,
`CLAUDE.md`, `README_1.md`.

- **Gleiche Anordnung:** Kartenraster passten sich nur der Breite an — breiter Laptop 4 + 2 Karten, iPad 3 + 3. Jetzt
  feste Höchstzahl: Stock Brief höchstens 3 Karten je Reihe (6 Eigenschaften = 3 + 3), Segment- und Terminkacheln
  so viele Spalten wie Kacheln (6 Segmente = 3 + 3), Nachrichten höchstens 2 nebeneinander; Valuation-Kopfkacheln und
  Profil-Kacheln wählen die Spaltenzahl nach Anzahl (6 → 3 + 3, 8 → 4 + 4). Kopfkarte bleibt auch auf kleineren
  Laptops zweispaltig. Geprüft bei 1920 px, 1290 px (mit Seitenleiste) und iPad 1366 px.
- **Schneller:** Valuation und Stock Brief holten die Daten einer Aktie nacheinander (Firma, Abschlüsse, Kurse,
  Analysten, Peers, SEC, Dividenden …) — die Wartezeit war die Summe. Jetzt laufen alle Abfragen gleichzeitig
  (`md.prefetch_symbol`), die Wartezeit ist ungefähr die der langsamsten. Gleiche Abfragen werden nie doppelt gestellt
  (auch nicht, wenn iPad und Laptop dieselbe Aktie öffnen). Beim Lesen einer Aktie und auf Markets lädt Pulse die
  nächsten Watchlist-Aktien und die gewählte Aktie leise im Hintergrund vor — Öffnen von Valuation und Wechsel des
  Unternehmens kommen dann aus dem Zwischenspeicher.

## Neu in v5.68 (Deutsch) — iPad wie Laptop, Uhr am Laptop, ruhige Valuation-Kopfkarte

**Dateien:** `app.py`, `chart.py`, `pulse_fx.js`, übrige Module nur Versionsnummer, `pulse_chart/index.html` (Meta),
`CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

- **Global Trading Clocks am Laptop:** Die Uhr blieb in Chrome unsichtbar. Grund: eine CSS-Regel versteckt
  iframes mit Höhe 0, die Uhr misst ihre Höhe aber erst im iframe — versteckt hatte sie in Chrome weder Breite noch
  Frames und blieb für immer bei 0 (Safari auf dem iPad war nicht betroffen). Jetzt sind Uhr und Weltuhr von der Regel
  ausgenommen, und die Uhr setzt ihre Höhe auch ohne Animations-Frames (vorläufige Höhe, dann die genaue).
- **Stock Brief auf dem iPad wie am Laptop:** gleiche Spalten (3 Karten nebeneinander bei Overview / Fundamentals),
  Kopfkarte mit Kurs rechts, breitere rechte Spalte bei Technicals, Kursmarken-Tabelle kompakt (Name, Zone darunter,
  Abstand rechts), Vergleichstabelle ohne Abschneiden, Knopf „Ask Pulse AI“ kürzer, Links in einer Zeile. Die Daten
  kommen auf beiden Geräten aus demselben Server-Cache.
- **Valuation-Kopfkarte ruhig:** laufende Welle, Aurora, Punktraster, Lichtstrahl, Glanz-, Intro- und Magnet-Effekt
  entfernt. Es bleiben Firmenname, Kürzel und Sektor · Branche.

## Neu in v5.67 (Deutsch) — neue Seite „Stock Brief“ (Aktie suchen)

**Dateien:** `app.py`, `engine.py`, `mock_data.py`, übrige Module nur Versionsnummer, `pulse_chart/index.html` (Meta),
`CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

- **Neuer Menüpunkt „Stock Brief“** (Main Menu, direkt nach Markets): Aktie per Name oder Ticker suchen → eine Seite
  fasst sie zusammen. Umschalter **Simple / Detailed**: Simple zeigt die Kurzfassung und die wichtigsten Zahlen,
  Detailed zusätzlich Gründe der Noten, mehr Kennzahlen (P/E, ROE, PEG), Firmenbeschreibung, 250 statt 130 Kerzen,
  Berührungen je Zone, ATR / Volumen, bis zu 16 Nachrichten und mehr X-Beiträge.
- **Kopfkarte:** Logo, Name in Markenfarbe, Branche, Eigenschafts-Pillen (z. B. Wide moat, High growth), Kurs mit
  60-Tage-Linie, Börsenwert, Fwd P/E, Gesamtnote, 52-Wochen-Spanne; Buttons „Ask Pulse AI“, Watchlist, Valuation, Chart.
- **Overview:** „in 30 Sekunden“ (Geschäft, Zahlen, Chart, News), **Factor Grades** A+ … F für Valuation, Growth,
  Profitability, Momentum, Revisions — jetzt, vor 3 und vor 6 Monaten, gegen die Peers; Bull vs Bear und „What to
  watch“; was die Firma verkauft (SEC-Segmente als bunte Kacheln mit Symbol, Anteil, Wachstum); Bilanztermin mit
  erwarteter Bewegung aus Optionen, Analystenziele, Insider (Form 4), Short Interest.
- **Fundamentals:** 6 Eigenschaften — Moat, Wachstum, Profitabilität, Bilanz (bei Banken bankgerecht), Bewertung und
  der größte Hebel der Firma (Dividende nur ab 1,5 % Rendite, sonst Verwässerung, Zyklik, Rückkäufe, Volatilität oder
  Cash-Umwandlung); was weggelassen wurde, steht dabei. Vergleichstabelle mit den Peers, Vor- und Nachteile.
- **Technicals:** Kerzen mit Widerstand, Unterstützung und **Retest-Zonen** (alter Widerstand jetzt Unterstützung),
  SMA 50 / 200, darunter **RSI** (mit Divergenz) und **MACD**; Tabelle der Level, Momentum-Tacho, relative Stärke zum
  S&P 500, Trend-Checkliste und eine vereinfachte Prüfung nach den Regeln 2026/27. Beschriftungen überlappen nicht.
- **News & X:** die Woche in 3 Zeilen (Pulse AI, sonst neueste Schlagzeile je Thema), News-Stimmung, Kurs mit
  nummerierten Nachrichten-Punkten, Nachrichten-Karten mit Stimmung und Wirkung. **X:** mit eigenem xAI-Schlüssel
  liest Grok (`x_search`) die Beiträge der letzten 48 h — Stimmung, Themen, meistgeteilte Beiträge (nur Links, die in
  Groks Quellen stehen). Secrets: `XAI_API_KEY` (optional `XAI_MODEL`, `XAI_DAILY_MAX`, Standard 40 Abrufe pro Tag),
  3 h Cache je Aktie; Kosten etwa 5 $ je 1000 gelesene Beiträge plus Tokens. Ohne Schlüssel: Reddit / StockTwits / X-Zahlen.
- Nur echte Daten: was fehlt, wird ausgeblendet; ohne Live-Daten kein Brief.

## Neu in v5.66 (Deutsch) — ohne Cycle Position, Dividenden-Karte nur bei echter Dividende, keine Überlappungen

**Dateien:** `app.py`, übrige Module nur Versionsnummer, `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* „Cycle Position & Timing“ ist entfernt; „Price Cycles“ steht allein in voller Breite.
* „Dividend Yield vs Its History“ nur noch bei echter Dividende an die Aktionäre (Zahlungen in den Kursdaten der
  letzten 24 Monate). Ein Cashflow-Posten allein — z. B. Vorzugsdividenden von CoreWeave vor dem Börsengang — reicht
  nicht mehr; ohne Dividende kein Kasten und kein Hinweistext.
* Keine überlappenden Schriften auf Valuation: Balken-Beschriftungen bekommen Platz und werden bei Platzmangel
  ausgeblendet statt übereinandergelegt, Legenden stehen unter den Charts, Beschriftungen haben einen dunklen
  Hintergrund, die Ticker in der Growth / Multiple Map suchen sich einen freien Platz um den Kreis, die Value-Path-
  Legende hat Abstand zu den Jahreszahlen.

## Neu in v5.65 (Deutsch) — Logos in der Map, nur sinnvolle Blöcke, keine Überlappungen, DCF, Model-Settings-Dropdown

**Dateien:** `app.py`, `engine.py`, übrige Module nur Versionsnummer, `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* Growth / Multiple Map: Firmenlogos in den Kreisen (helle Scheibe); die ausgewählte Firma bleibt blau.
* Nicht mögliche Blöcke verschwinden ganz (z. B. CoreWeave): Value Path samt Überschrift und Model Settings, DCF ohne
  positiven Free Cashflow, Sensitivity ohne Raster, P/E-Band ohne positive Gewinne (EPS-Chart dann volle Breite),
  Checks ohne Daten, Zyklus-Karten ohne genug Kurshistorie. Keine leeren Rahmen oder „nicht möglich“-Texte.
* Keine Überlappungen: Value-Path-Legende unter dem Chart, „earnings peak“ / „today“ / gewählter Punkt als Kästchen;
  Quarter by Quarter mit Tabelle in voller Breite (auf dem iPad waagerecht scrollbar), Chart darunter mit Platz für
  die Beschriftungen.
* DCF realistischer: Startwachstum höchstens 25 %, Diskontsatz mindestens 8 % (und 4 Punkte über dem ewigen
  Wachstum), Wachstum 3 Jahre bei 85 % des Startwerts, dann linear auf das ewige Wachstum; einmalige Cashflow-Spitzen
  werden geglättet, Gewinnwachstum weit über dem Umsatzwachstum wird halbiert. Gilt auch für die DCF-Methoden im
  Fair Value.
* Model Settings: aufklappbares Dropdown direkt über dem Value Path — nur bei Firmen mit Value Path.

## Neu in v5.64 (Deutsch) — Impressum, Fair Value, DCF / Dividende nur wenn sinnvoll, P/E-Historie, Seitenleiste

**Dateien:** `app.py`, `engine.py`, übrige Module nur Versionsnummer, `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* Impressum: beide Telefonnummern (+49 1520 4456427 · +49 163 1389283), antippbar.
* Fair Value: Bei drei oder mehr Methoden zählt jede im Mix höchstens bis zum 1,6-Fachen Abstand vom Median der
  Methoden. Ausreißer verzerren das Ergebnis nicht mehr; ihr Rohwert bleibt in der Liste sichtbar.
* DCF: ohne positiven Free Cashflow (z. B. CoreWeave) kein DCF-Block mehr, Sensitivity nimmt die ganze Breite. Mit
  positivem Free Cashflow nennt die Karte ihn ausdrücklich (letztes Geschäftsjahr, Marge, letzte 12 Monate laut SEC).
* Dividend Yield vs Its History: nur noch, wenn die Firma Dividende zahlt — sonst kein Kasten.
* Historical P/E Band: Kurs ÷ TTM-EPS aus gemeldeten Quartalen (SEC + Yahoo), sonst Jahres-EPS inkl. älterer SEC-Jahre;
  Bandlinien aus derselben Reihe.
* Seitenleiste: Interactive-Brokers-Kachel mit gleichem Abstand (14 px) zur Demo-Kachel und zur Ask-Pulse-AI-Karte.

## Neu in v5.63 (Deutsch) — Value Path findet EPS zuverlässig, ruhiges Umschalten

**Dateien:** `app.py`, `pulse_fx.js`, übrige Module nur Versionsnummer, `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* Value Path (z. B. Amazon): Das EPS des letzten Geschäftsjahres kommt jetzt über eine Kette echter Quellen —
  Yahoo-Analysten, Yahoo-Kursdaten, Jahresabschluss, SEC 10-K, Summe der letzten vier Quartale, Kurs ÷ KGV, SEC
  Nettogewinn ÷ Aktien. Damit erscheinen Model Settings, Value-Path-Chart (Bear / Base / Bull / quarterly / Price),
  Year by Year und EPS (fiscal year) wieder. Der Hinweis „No reported EPS“ kommt nur noch, wenn weder EPS noch
  Jahresabschlüsse vorhanden sind.
* Ruhiges Umschalten: Beim Wechsel über Menü, Watchlist-Chips oder Links (und beim ersten Aufbau) verschwinden alte
  Inhalte sofort; nach 0,14 s zeigt ein schlichter Ladezustand (Skelett-Karten, „Loading Valuation · AMZN“) unter
  dem Header. Ist die Seite fertig, blendet sie als Ganzes ein — keine fremden Symbole, keine halben Zwischenstände.

## Neu in v5.62 (Deutsch) — Value Path & DCF für alle Aktien, mehr Historie, Seasonality immer gefüllt

**Dateien:** `app.py`, `engine.py`, `mock_data.py`, `tools/fetch_sec_data.py`, neu `tools/sec_universe.txt`, übrige
Module nur Versionsnummer, `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* Valuation Model: „Valuation Range by Method“ ist entfernt. An seiner Stelle steht für jede Aktie offen der komplette
  Modellteil „Value Path & DCF“: Model Settings, Value-Path-Chart, Year by Year, EPS, Model Drivers, Quarter by
  Quarter, Sensitivity, DCF, EPS-Historie und P/E-Band. Ohne EPS oder ohne Pfad gibt es einen Hinweis plus DCF.
* Mehr Historie aus SEC: Alle Begriffe einer Kennzahl werden zusammengeführt (Firmen wechseln die Bezeichnung,
  z. B. 2018), und IFRS-Daten von 20-F-Emittenten (z. B. ältere IREN-Jahre) werden gelesen. Fundamentals zeigen bis zu
  10 Jahre statt ~4, Quarterly Results zusätzliche Geschäftsjahre mit gemeldeten Quartalen, Quarter by Quarter
  füllt fehlende Quartale aus SEC. Die Bewertung selbst rechnet unverändert mit denselben Jahreszahlen wie vorher.
* SEC-Spiegel: Format 3, zusätzlich IREN, CoreWeave, Nebius, Strategy und weitere kleinere Werte.
* Seasonality: Bei jungen Aktien (z. B. CoreWeave) statt „Not enough history.“ die eigenen Monate (kleine
  Stichprobe, so beschriftet); fehlende Monate kommen grau vom S&amp;P 500.

## Neu in v5.61 (Deutsch) — zweite Kursquellen: Binance und Finnhub

**Dateien:** `mock_data.py`, `app.py`, alle Module (Version 5.61), `pulse_chart/index.html` (nur Versions-Meta),
`CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* Bisher kam jeder Kurs nur von Yahoo; antwortete Yahoo nicht, zeigte Pulse Beispieldaten. Jetzt fragt `get_quotes`
  vorher eine zweite echte Quelle: **Krypto → Binance** (`binance_daily`, `data-api.binance.vision`, ohne Schlüssel,
  auch von US-Servern erreichbar; `BTC-USD` → `BTCUSDT`, letzte zwei Tageskerzen UTC) und **US-Aktien / ETFs →
  Finnhub** (`finnhub_quote`, Secret `FINNHUB_API_KEY`, Schlüssel im Header). Höchstens 12 Symbole pro Aufruf
  (`ALT_MAX`, Finnhub-Limit), parallel; Fehler / 429 → `_gate_fail` (Pause wächst 5 → 60 min). Solche Kurse tragen
  `src="real"` und `via="Binance" | "Finnhub"`.
* `md.price_check(t)` vergleicht den Yahoo-Kurs mit der zweiten Quelle; Pulse AI bekommt auf Markets / Valuation die
  Zeile „Price check …“ und weist bei > 1,5 % Abweichung darauf hin.
* Charts und Historie kommen weiter von Yahoo (Finnhub-Kerzen sind im Gratis-Tarif nicht enthalten).

## Neu in v5.60 (Deutsch) — Pulse AI liest die ganze Seite

**Dateien:** `app.py`, `ai_help.py`, alle Module (Version 5.60), `pulse_chart/index.html` (nur Versions-Meta),
`CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* Problem (Besitzer): Der Assistent sah nur wenige ausgewählte Werte und sagte z. B. bei Micron „ich sehe keine
  Kursziele“, obwohl „Analyst Ratings & Expectations“ auf der Seite stand.
* `H()` sammelt jetzt während des Seitenaufbaus den Text jeder Karte (ohne CSS / Skript / SVG; `ss["_ai_seen"]`, max.
  ~80 000 Zeichen). `_ai_screen(frage, stufe)` gibt der KI die Karten, die am besten zur Frage passen (Wörter der Frage,
  auch Türkisch / Deutsch → Englisch, z. B. „hedef“ / „Kursziel“ → target; bei Nachfragen zählt die vorige Frage mit),
  bis ~5 000 Zeichen (Detailed ~7 000), dazu die Anfänge aller übrigen Karten. „Explain this page“ bekommt die Karten in
  Seitenreihenfolge. Das Panel selbst wird nie mitgelesen.
* Nicht lesbar bleiben Diagramme (Plotly, Chart-Komponenten) und `st.dataframe`-Tabellen — dort stehen die Werte nur im Bild.

## Neu in v5.59 (Deutsch) — Pulse AI: Assistent für Börsen-Einsteiger

**Dateien:** `ai_help.py` (neu), `app.py`, alle Module (Version 5.59), `pulse_chart/index.html` (nur Versions-Meta),
`tools/codemap.py`, `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* **Panel aus der Seitenleiste:** Karte „New to the market?“ mit dem Knopf **Ask Pulse AI** unter der IBKR-Karte. Das Panel
  öffnet sich direkt neben der Seitenleiste (380 px; auf breiten Bildschirmen rückt der Inhalt nach rechts, auf dem
  Handy füllt es den Bildschirm). Oben „Looking at: …“ (Symbol bzw. Strategie / Paar und Seite), darunter **Simple /
  Detailed** für die Antworttiefe, Verlauf, Vorschläge je Seite („Explain this page“ …), Eingabefeld und Fußzeile mit
  „N of 20 AI answers left today“ und „Educational only – not investment advice“. Das Panel ist ein Fragment: Fragen
  rechnen nur das Panel neu, nicht die Seite.
* **✦ Explain statt „?“:** kleine Text-Knöpfe mit Funkel-Symbol öffnen das Panel mit einer fertigen Frage — Technical
  Summary (Markets), gewählte Strategie (Short Term), Bewertungskopf (Valuation).
* **Weiß, was auf dem Bildschirm steht:** `ai_note()` trägt pro Durchlauf die angezeigten Werte ein (Indexkarten,
  A–Z-Note mit Gruppen, Indikatorliste, Fear & Greed, Bewertungsnote, gewählte Strategie). Dazu kennt der Assistent
  alle Seiten und alle Bots: Name, Kurzbeschreibung und Regelschritte kommen aus `engine.strat_info` (dieselben Texte
  wie in der App); die Regeln der gefragten oder gerade gewählten Strategie gehen vollständig mit, die übrigen als eine Zeile.
* **Mehrere kostenlose KI-Dienste nacheinander:** Gemini → Groq → OpenRouter. Kontingent voll (HTTP 429), Schlüssel
  abgelehnt oder keine Antwort → Sperrzeit für diesen Dienst (Minutenlimit: Retry-After / 60 s, Tageslimit: 1 h,
  Schlüssel: 30 min, Server: 2 min), dann der nächste. Modelle: Gemini sucht das neueste stabile Flash-Lite / Flash
  selbst, OpenRouter die `:free`-Modelle, Groq gpt-oss-120b / 20b / Qwen; ein abgeschaltetes Modell wird übersprungen.
  Gibt keiner Antwort, beantwortet ein eingebautes Glossar (RSI, Stop-Loss, P/E …) die Frage. Gleiche Frage + gleicher
  Bildschirm → Antwort aus dem 6-h-Cache. Antworten in der Sprache der Frage; nie Kauf- / Verkaufsempfehlungen.
* **Secrets (Streamlit Cloud → Settings → Secrets):** `GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY` (jeder
  einzeln optional). Optional `GEMINI_MODEL`, `GROQ_MODEL`, `OPENROUTER_MODEL`, um ein Modell festzulegen. Schlüssel
  werden nie angezeigt oder geloggt; nur der Besitzer sieht in der Fußzeile, welcher Dienst bereit ist oder pausiert.

## Neu in Backtest Lab v1.9 (Deutsch) — sechs öffentlich getestete Strategien

**Dateien:** `btlab/public.py` (neu), `btlab/config.py`, `strategies.py`, `exits.py`, `sim.py`, `chartdata.py`,
`universe.py`, `__init__.py`, `backtest_app.py`, `tools/fetch_btlab_data.py`, `tools/codemap.py`.

Neu unter „Strategy“ (Standardwerte = veröffentlichte Regeln): RSI(2) und Double 7 (Connors), Internal Bar Strength,
Turn of the month (McConnell & Xu, SSRN 917884), Sector trend channels (Zarattini & Antonacci 2024), All-time-high trend
(Zarattini, Pagani & Wilcox 2025, SSRN 5084316). Neues Universum „Sector ETFs“, Lookback 15 / 20 / 25 Jahre.

Einfacher Test, Dez. 2016 – Dez. 2024 (Hold-out ab Dez. 2024 versiegelt), Einstieg zur nächsten Eröffnung, ohne
Dividenden; ETFs = SPY, QQQ, DIA mit 0,02 % Kosten je Seite, Aktien = S&P 500 mit 0,10 % je Seite:

| Strategie | Trades | CAGR | Max. Drawdown | Sharpe | Trefferquote | Profit-Faktor |
|---|---|---|---|---|---|---|
| Kanal-Trend (Sektor-Regel) auf ETFs | 76 | 11,4 % | −19,9 % | 0,92 | 53 % | 2,78 |
| Double 7 auf ETFs | 239 | 7,9 % | −13,9 % | 0,74 | 74 % | 1,97 |
| IBS „Plain“ auf ETFs | 696 | 8,3 % | −22,1 % | 0,64 | 64 % | 1,56 |
| RSI(2) auf ETFs | 205 | 4,4 % | −10,3 % | 0,60 | 71 % | 1,84 |
| Monatswechsel auf ETFs | 288 | 3,9 % | −11,4 % | 0,50 | 62 % | 1,52 |
| IBS „Band“ auf ETFs | 287 | 4,7 % | −26,1 % | 0,43 | 68 % | 1,46 |
| Allzeithoch auf S&P 500 | 1.480 | 7,8 % | −36,0 % | 0,54 | 50 % | 2,20 |
| RSI(2) auf S&P 500 | 23.297 | 1,2 % | −40,6 % | 0,15 | 62 % | 1,08 |
| *Vergleich: Kaufen und Halten, SPY / QQQ / DIA gleich gewichtet* | – | 14,7 % | −33,0 % | 0,82 | – | – |
| *Vergleich: Double Donchian auf ETFs* | 71 | 7,2 % | −21,7 % | 0,75 | 58 % | 2,62 |

Mit den Standardkosten des Labs (0,15 % je Seite) bleiben auf ETFs nur der Kanal-Trend (10,2 %) und Double 7 (3,3 %)
klar im Plus. Die Sektor-Regel ist auf echten Sektor-ETFs noch nicht getestet.

## Neu in Backtest Lab v1.8 (Deutsch) — vier Strategien aus den Studien

**Dateien:** `btlab/paper.py` (neu), `btlab/config.py`, `btlab/strategies.py`, `btlab/exits.py`, `btlab/sim.py`,
`btlab/chartdata.py`, `btlab/data.py`, `btlab/universe.py`, `btlab/__init__.py`, `backtest_app.py`,
`tools/fetch_btlab_data.py`, `.github/workflows/btlab-data.yml`, `CLAUDE.md`, `CODEMAP.md`, `README_1.md`.

* **VIX ETN (Zarattini, Mele & Aziz 2025):** eVRP = VIX − 10-Tage-Vola des SPY, Terminstruktur VIX gegen VIX3M. Regeln
  1–4 (Passiv · eVRP · eVRP + Terminstruktur · Größe = VIX %), Instrument wählbar (VIXY, VXX, SVXY + VIXY, SVIX + VXX),
  Größe in %, VIX-Teiler, Vola-Fenster und Umschicht-Schwelle einstellbar.
* **Opening-Range-Retest (Pineda 2026, intraday):** Kerzen 5 / 15 / 30 Min. oder 1 Std., Länge der Opening Range,
  Mindestlauf, Toleranz, Retest-Fenster, „nur schnelle Retests“, max. Lauf vor dem Retest, Ziel, Stop, Haltedauer;
  Ausstieg spätestens 16:00 New York. Yahoo liefert nur ~60 Tage 5-Min.-Kerzen und ~2 Jahre Stundenkerzen.
* **VP-MACD (Wang 2026):** MACD auf dem volumen-/volatilitätsgewichteten Preis oder dem Schlusskurs, EMA-Längen,
  VP-Fenster und λ einstellbar. **KAMA (Mariani 2025):** z-Score um KAMA mit festem oder dynamischem Schwellwert, oder
  Trendmodus.
* Neue Universen „Index ETFs (SPY, QQQ, DIA)“ und „QQQ only“; Handelsgrafik zeigt Opening Range, KAMA, MACD-Panel
  und VIX/VIX3M/eVRP. Die Daten-Action lädt zusätzlich DIA, VIX-ETNs, Krypto und Intraday-Kerzen.

## Neu in Backtest Lab v1.7 (Deutsch) — Regeln 2026/27 und Anlagemethoden testbar

**Dateien:** `btlab/*.py`, `backtest_app.py`, `tools/btlab_suite.py`, `tools/fetch_btlab_data.py`,
`.github/workflows/btlab-data.yml`, `CLAUDE.md`, `CODEMAP.md`, `README_1.md`.

* Pattern breakout: Fakeout-Puffer, Chase-Guard und Schlusskerze als Parameter (0 = aus). Exits: „Time stop applies:
  only while TP1 is not reached“ und „Strategy stop at least × ATR“. Sizing: Volatility sizing „Pulse rule 2026/27“
  (VIX/VIX3M + eVRP, Shorts ½) und zwei neue Portfolio-Modelle — fester Betrag je Trade (z. B. 10.000 $ von 100.000 $)
  und Prozent vom Konto je Trade. Alle neuen Felder stehen auf dem alten Verhalten, alte Läufe bleiben vergleichbar.
* Daten ohne Yahoo (Claudes Sandbox, Cowork-VM): die Action „btlab-data“ schreibt Kurse + S&P-500-Mitgliedschaft in
  den Branch `btlab-data` (neu holen: Push auf den Branch `btlab-fetch`). `tools/btlab_suite.py` rechnet ganze
  Testreihen in kurzen Schritten (Festplatten-Cache, Zeitbudget, fortsetzbar).
* Erste Testreihe (15.12.2026, S&P 500 point-in-time, Entwicklung 12/2016–12/2024, Hold-out versiegelt): 63 Läufe,
  Ergebnisse und Lauf-Ordner auf dem PC des Besitzers unter „StreamLit Projem/Backtest Lab Ergebnisse 2026-12-15“.

## Neu in v5.58 (Deutsch) — Short Term: Backtest-Regeln 2026/27 aus 11 Studien

**Dateien:** `app.py`, `engine.py`, übrige Module und `pulse_chart/index.html` nur Versionsnummer, `CODEMAP.md`,
`CLAUDE.md`, `README_1.md`.

* Neue Karte „Rules 2026/27“ oben im Short Term (AI-Modus): Live-Status des Volatilitätsregimes (VIX, VIX3M, eVRP =
  VIX − 10-Tage-Vola des SPY), der New-York-Sitzung (Eröffnungsphase / Mittag / Schlussfenster) und der Tageskerze
  (offen = Signale vorläufig). Darunter aufklappbar: die sechs Regeln mit Belegen, Stärken, Schwächen, Fehlsignale,
  Drawdowns, Zeit & Session, verworfene Ideen und die Quellen.
* Pattern breakout (alle Regeln): Volatilitäts-Tor (VIX < VIX3M und eVRP > 0 = volle Größe, eVRP ≤ 0 = ½, VIX ≥ VIX3M =
  keine neuen Longs, VIX > 30 = höchstens ½), Fakeout-Puffer 0,25 ATR und Chase-Guard 1,5 ATR, Ausbruchskerze schließt
  in der oberen Hälfte, 15-Minuten-Timing (Bruch in der ersten Stunde +, nach zwei Stunden −, Retest ≤ 15 Min. ok,
  ≥ 60 Min. = warten), Stop mindestens 1 ATR, Shorts halbe Größe, Zeit-Stop 10 Handelstage ohne TP1.
* Double Donchian, Flag, WaveTrend, Divergence: nur Größe (Volatilität, Shorts ½), Zeit-Stop bei Strategien mit Zielen
  und die Regel „Tageskerze offen = vorläufig“ — Einstieg und Stop der Strategien bleiben. Ichimoku, Pairs, Rotation
  und alle Bots sind unverändert (`ai_evaluate`, `swing_plan`, `confirm_15m` unangetastet).
* Liste: Urteil hinter dem Formationsnamen (Entry · Provisional · Wait · Paused), Zählzeile unter dem Trichter, Score
  mit Zu- und Abschlägen der Regeln. Detail: Positionsgröße, effektives Risiko, Zeit-Stop-Datum und aufklappbare
  Prüfzeilen mit Begründung (auch am iPad lesbar). Kein Alarm für „Wait“ und „Paused“. Trade Journal: Spalte Days
  zeigt „/ 10“ und „time stop“, sobald die Frist ohne Ziel abgelaufen ist.

## Neu in v5.57 (Deutsch) — Namensbühne mit GSAP, Scroll-Reveal, Lenis

**Dateien:** `app.py`, neu `pulse_fx.js`, übrige Module nur Versionsnummer, `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* Valuation-Kopfkarte: Die Kennzahlen-Kacheln sitzen jetzt fest am unteren Rand der Box. Darüber steht eine eigene
  Bühne mit Aurora-Licht, Punktraster, laufendem Lichtstrahl, einer ruhig wandernden Kurslinie und dem großen Firmennamen
  in Markenfarbe. Die Buchstaben steigen beim Öffnen mit GSAP einzeln aus der Unschärfe auf, danach läuft regelmäßig
  ein Lichtschimmer durch den Namen. Am Desktop heben sich die Buchstaben unter der Maus leicht an. Die Kacheln
  blenden gestaffelt ein. Liefert die Quelle nur das Kürzel (z. B. MSTR), steht dort trotzdem der Name („Strategy“).
* Scroll-Reveal: Charts und Karten, die beim Öffnen noch unterhalb des Bildschirms liegen, gleiten beim Scrollen
  herein (Charts mit Wisch-Effekt). Was beim Öffnen schon sichtbar ist, bleibt unverändert, damit nichts springt.
* Lenis: weiches Scrollen mit Mausrad und Trackpad am Desktop. Am iPad bleibt das native Touch-Scrollen.
* React Bits ist eine React-Bibliothek und lässt sich in Streamlit nicht direkt einbinden. Die Effekte (Split Text,
  Shiny Text, Aurora, Magnet) sind deshalb mit GSAP und CSS nachgebaut. Ohne CDN zeigt die Seite alles per CSS.

## Neu in v5.56 (Deutsch) — Valuation-Kopfkarte, Model-Chart, Uhr, ruhiges Öffnen

**Dateien:** `app.py`, `chart.py`, `pulse_chart/index.html`, übrige Module nur Versionsnummer, `CODEMAP.md`, `CLAUDE.md`,
`README_1.md`.

* Valuation-Kopfkarte (alle Unternehmen): Oben rechts steht der ausgeschriebene Firmenname (z. B. „NVIDIA“) in einer
  edlen Serifenschrift und der Unternehmensfarbe (bekannte Markenfarbe, sonst eine feste Farbe aus dem Kürzel), dezent
  leuchtend. Die Kennzahlen-Kacheln verteilen sich gleichmäßig bis unten in die Box.
* Valuation Model: Der Chart „Valuation Range by Method“ ist zurück — je Methode ein Balken low–high, Raute = Base,
  gepunktete Linie = Kurs, gestrichelte Linie = Blended Fair Value, grau = nicht im Mix.
* Trading-Uhr: Das Zifferblatt sitzt auf einem ganzzahligen Pixelraster (auch der Abstand links), und die Uhr wird erst
  eingeblendet, wenn dieses Raster gesetzt ist. Schraffur und Rosette sehen so bei jedem Öffnen gleich aus. Länder,
  Zeiten, Sessions und Berechnungen sind unverändert.
* Öffnen: Uhr, Global-Session-Panel und Chart blenden sich erst ein, wenn Größe und Sichtfenster feststehen.

## Neu in v5.55 (Deutsch) — Yield-Chart, lebendige Equity curve, größeres Zitat, IBKR-Kachel

**Dateien:** `app.py`, `backend.py` (`demo_equity_curve`), `broker.py` (Status-Thread), übrige Module nur Versionsnummer,
`CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* Valuation → Dividend Yield vs Its History (alle Unternehmen): Die Dividendenrendite nutzt die oberen ~76 % des Charts
  allein; die US-10Y-Linie hat ein eigenes schmales Panel darunter (gleiche Zeitachse). Cheap zone, Median und Expensive
  zone werden nicht mehr zusammengedrückt oder von der 10Y-Linie überlagert.
* Demo Account → Equity curve: wird aus der Trade-Historie und den echten Kursverläufen (stündlich, bei älteren Konten
  täglich) Schritt für Schritt nachgerechnet, mit Kauf- ▲ und Verkaufsmarken ▼ auf der Kurve. Ist das nicht verlässlich
  möglich (z. B. Kurse fehlen), bleibt es bei den gespeicherten Snapshots.
* Valuation → Buffett-Zitat „Price is what you pay“: Schrift 22 px statt 17 px, mehr Luft, bleibt im gelben Kasten.
* Sidebar unten links: zweite Kachel „Interactive Brokers“ unter der Demo-Kachel. Der Worker liest (nur lesend, alle
  60 s) die Kontozusammenfassung und legt sie in `ibkr_status` ab; die Kachel zeigt Net Liquidation, verfügbares Geld, offenen
  Gewinn / Verlust und Status. Ohne Verbindung steht „Not linked“ / „Offline“ mit Grund — keine erfundenen Zahlen.

## Neu in v5.54 (Deutsch) — Minutencharts stabil und live

**Dateien:** `pulse_chart/index.html` (Meta pulse-ui 5.54), `app.py` (Live-Takt), übrige Module nur Versionsnummer,
`CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* Markets → 1m / 5m: Das Sichtfenster zeigt nur so viele Kerzen, wie mit ca. 6 px Breite hineinpassen (mind. 60) — nicht
  mehr alle ~2700 Kerzen von 7 Tagen als dichter Strich.
* Vollbild an / aus, Drehen, Seitenleiste: Die Kerzenbreite in Pixeln und der rechte Rand bleiben gleich, es wird nur
  mehr oder weniger Historie gezeigt. Kein Zusammenschieben nach links, kein großes schwarzes Loch rechts; der Platz
  für Preis-Etiketten ist bei Minutenkerzen auf 16 % begrenzt.
* Y-Achse: SMA-Linien zählen nur mit, wenn sie nahe an den Kerzen liegen; Kerzen werden nicht mehr oben abgeschnitten.
* Live: Das Fragment unter dem Chart läuft alle 3 s, die laufende Kerze gleitet 1,4 s weich zum neuen Kurs, neue Minuten
  werden angehängt (nur echte Yahoo-Daten, während der US-Sitzung).

## Neu in v5.53 (Deutsch) — Uhr ohne Glow-Streifen, Watchlist News passen zur Kartenhöhe

**Dateien:** `app.py`, `chart.py` (Uhr, Meta pulse-clock 9), `mock_data.py` (`get_watchlist_news`), übrige Module nur
Versionsnummer, `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* Global Trading Clocks: Die Glow-Ebenen (`.zg`, `.halo`) nutzen kein `mix-blend-mode` / `will-change` mehr und die
  Halos sind per `clip-path` auf das Zifferblatt begrenzt, Pulsieren nur noch über die Deckkraft. Das beseitigt die
  waagerechten Streifen zwischen den Zifferblättern (Safari / iPad) beim Scrollen.
* Markets → Watchlist News: holt bis zu 6 Meldungen je Aktie von bis zu 8 Aktien (vorher 3 von 5) und zeigt davon so
  viele, wie ganz in die Karte passen; Rest-Platz wird verteilt, kein halb abgeschnittener Eintrag (`fitNews` in
  `_NAV_JS`, jetzt für `fx_news_list` und `mk_news_list`).

## Neu in v5.52 (Deutsch) — scharfe Weltuhr, Shareholder Returns 2024–2026, Sidebar, News-Anzahl, Buffett-Karte

**Dateien:** `app.py`, `chart.py` (Uhr, Meta pulse-clock 8), `engine.py` (`sh_returns`), `mock_data.py` (SEC-Konzepte
`buyback` / `divpaid`, `get_latest_basis`), `tools/fetch_sec_data.py` (Spiegel-Format 2), übrige Module nur
Versionsnummer, `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* Global Trading Clocks: Optik unverändert. Das Zifferblatt wird per JS auf gerade ganze Pixel gerastert (`--cs`,
  `--pad`), die iframe-Höhe kommt aus `scrollHeight` (mehrere Nachmessungen, Zwischenwerte < 240 px werden ignoriert) —
  kein Verschwimmen, Verrutschen oder Abschneiden beim Scrollen, Drehen oder Wechseln.
* Valuation → Shareholder Returns: Lücken der Yahoo-Jahre werden aus SEC-Jahreswerten gefüllt, neuere Geschäftsjahre
  und die letzten 12 Monate („2026 TTM“) kommen aus den SEC-Quartalen (`en.sh_returns`). Der tägliche SEC-Spiegel
  baut dafür einmalig alle Dateien neu auf (Format 2); bis dahin gilt der direkte SEC-Abruf.
* Sidebar: „N bots running“ in der Demo-Karte entfernt.
* Forex & News: Die rechte Schlagzeilenliste zeigt so viele Einträge, wie ganz in das Kästchen passen; der Rest-Platz
  wird gleichmäßig auf die Zeilen verteilt (kein Scrollen, keine Lücke).
* Valuation: Die Buffett-Karte unter „<Aktie> and S&P 500“ nutzt das Zitat-Design der übrigen Karten (Gelb #F5B544,
  Anführungszeichen, Pills), größer und mit mittig gesetztem Inhalt.

## Neu in v5.51 (Deutsch) — Live-Kerzen, Buffett-Zitat unter dem S&P-Vergleich, Versus Peers mit Nachladen

**Dateien:** `app.py`, `mock_data.py` (`get_live_tail`, `peer_refill`, `_val_disk`), `pulse_chart/index.html`
(Meta 5.51), übrige Module nur Versionsnummer, `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* Markets-Chart (1m bis 1h): Ein 5-s-Fragment holt nur die letzten Kerzen über die Yahoo-Chart-API (4 s gemeinsamer
  Cache) und schickt sie per postMessage ins laufende Chart. Die aktuelle Kerze gleitet weich zum neuen Kurs, neue
  Minuten werden angehängt, die Ansicht läuft am rechten Rand mit; SMA und RSI werden im Browser fortgeschrieben.
  Unter dem Kursetikett steht die Restzeit der Kerze (mm:ss) wie bei TradingView. US-Werte während der regulären
  Sitzung (inkl. Eröffnung), Krypto / FX / Futures / Auslandsbörsen immer. Zoom und Verschiebung bleiben erhalten.
* Valuation: Das Buffett-Zitat „wonderful company at a fair price“ steht ruhig in der Karte „<Aktie> and S&P 500“
  (dünne Goldkante) statt als eigener Block vor dem Forward-P/E-Vergleich.
* Versus Peers: Leere Peers werden ein zweites Mal abgerufen (am Cache vorbei, höchstens alle 5 min je Symbol), sonst
  zeigt Pulse die letzte gespeicherte Kopie (`.pulse_data/vals/`, im Legendentext erwähnt). Karte und Tabelle stehen
  wieder nebeneinander, sobald Daten da sind. Kommt nichts Belastbares zusammen, entfällt der ganze Abschnitt samt
  „Edit peers“; eine eigene Peer-Liste ohne Daten wird auf die automatischen Peers zurückgesetzt.

## Neu in v5.50 (Deutsch) — ruhiges Logo, Dividendenrendite-Chart voll ausgefahren, keine leeren Peer-Kästen

**Dateien:** `app.py`, übrige Module nur Versionsnummer, `pulse_chart/index.html` (Meta 5.50), `CODEMAP.md`,
`CLAUDE.md`, `README_1.md`.

* Startseite: Die nach außen laufenden Ring-Wellen am Logo sind entfernt. Kreis, grüne Puls-Linie innen und die grüne
  PULSE-Schrift bleiben; der Glow atmet nur noch ruhig (ohne Größenänderung).
* „Dividend Yield vs Its History“: Die Dividendenrendite hat die rechte Achse für sich (Bereich = eigene Werte +
  Zonen), die US-10Y-Rendite läuft auf einer eigenen linken Achse. Die Kurve füllt so den Chart bei jeder Aktie
  (vorher z. B. META 0,3 % gegen 4–5 % 10Y unten eingeklemmt).
* Versus Peers: Growth / Multiple Map und Multiples Comparison erscheinen nur mit genug Werten; steht nur eine,
  nimmt sie die volle Breite, sonst bleibt nur die Peer-Zeile mit „Edit peers“. Firmen ganz ohne Kennzahl fallen aus
  der Tabelle, „n/a“ in Zellen und der Satz „Not enough peer multiples…“ entfallen.

## Neu in v5.49 (Deutsch) — Reiterwechsel ohne Reload, grüner PULSE-Schriftzug, Fair Value für Verlustfirmen

**Dateien:** `app.py`, `engine.py` (`core_inputs`, `core_models`, `merge_methods`, `blend`, `pb_roe`,
`capital_models`), übrige Module nur Versionsnummer, `pulse_chart/index.html` (Meta 5.49), `CODEMAP.md`, `CLAUDE.md`,
`README_1.md`.

* Reiterwechsel: Interne Links laden die Seite nicht mehr neu (kein schwarzer Ladebildschirm, keine neue
  Verbindung). `_NAV_JS` fängt den Klick ab, setzt die URL per `history.pushState` und löst Streamlits eigenen
  popstate-Rerun aus; die Sitzung bleibt erhalten, Zurück / Vor im Browser funktioniert. Während des Laufs weicht der
  alte Inhalt unter dem Header ruhig aus, oben läuft eine feine Mint-Linie, neue Elemente blenden ein. Kommt nach
  2,5 s kein Lauf zustande, lädt die Seite klassisch neu. Buttons / Segment-Schalter mit ruhigem Hover.
* Startseite: Schriftzug PULSE in Mint-/Signalgrün mit langsam durchlaufendem Lichtschimmer; Lichtkegel langsamer,
  linear und schwächer, die Fläche unter der Linie atmet flacher. Formular und Footer unverändert.
* Fair Value: Ohne positiven Gewinn und freien Cashflow (z. B. IREN) greifen DCF / Forward-P/E / PEG nicht — dann
  bewerten „EV/Sales · revenue multiple“ (Peer-Median auf Forward-Basis × Umsatz der nächsten 12 Monate, höchstens
  2× TTM angerechnet, minus Nettoschulden) und „Book value (asset backing)“. P/B × ROE entfällt bei negativer
  Median-ROE (lief in die 0,3x-Untergrenze), ROIC-vs-WACC bei ROIC ≤ 0. Analysten-Kursziel darf bis 6× vom Kurs
  liegen (Markt-Anker), der Ausreißerfilter gilt weiter. Kopfkacheln blenden negative P/E / Fwd P/E / EV/EBITDA / PEG
  aus; keine „—“-Platzhalter mehr in Eingaben, Peer-Zeilen und Quartalswerten.

## Neu in v5.48 (Deutsch) — mehr Bewegung, weichere Übergänge, Cheap Companies ohne „None“

**Dateien:** `app.py`, `mock_data.py` (`get_value_stocks`), übrige Module nur Versionsnummer, `pulse_chart/index.html`
(Meta 5.48), `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* Startseite: um den Logo-Ring läuft ein feiner Licht-Schimmer, ein schräger Lichtkegel gleitet langsam durch den
  Raum, die Fläche unter der grünen Linie atmet, die Linie selbst glüht leicht auf und ab. Formular und Footer
  bleiben ruhig.
* Übergänge: Beim Reiterwechsel / Neuladen werden alte Inhalte nur leicht gedimmt (statt fast grau); Lade-Platzhalter
  schimmern weich statt grauer Blöcke; neue Zeilen, Charts und Komponenten blenden sanft ein.
* Mikro-Interaktionen: „live data“-Punkt pulsiert; KPI-/Kennzahl-Karten, Analysten-Karten, Index-Kacheln u. a.
  heben sich mit Maus leicht an (goldener Glow), auf dem iPad gibt es beim Tippen ein kurzes Eindrück-Feedback.
  Animiert werden nur Deckkraft und Transform (kein Ruckeln), `prefers-reduced-motion` wird beachtet.
* Long Term – Cheap Companies: EPS-Wachstum aus Forward-/TTM-EPS des Screeners, fehlende Marge / Wachstum / PEG aus
  der Peer-Bewertung (Yahoo → SEC), PEG notfalls Forward-P/E ÷ Wachstum. Was dann noch fehlt, bleibt eine leere Zelle
  statt „None“; ganz leere Spalten fallen weg.
* Fair Value (IREN u. a.): die robuste Blend-Logik aus v5.47 bleibt die Grundlage.

## Neu in v5.47 (Deutsch) — englische Startseite, lebendiger Hintergrund, robuster Fair Value, World Clock

**Dateien:** `app.py`, `engine.py` (`blend`), `chart.py` (World Clock, Meta 4), übrige Module nur Versionsnummer,
`pulse_chart/index.html` (Meta 5.47), `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* Startseite: Footer auf Englisch (Imprint, Disclaimer, Data & Privacy; Kontaktangaben und § 5 DDG / § 18 MStV
  bleiben). Logo exakt mittig, EKG-Linie kräftig grün mit Glow und durchlaufendem hellen Schimmer. Hintergrund deutlich
  lebendiger: Volumenbalken und eine zweite Kurslinie laufen endlos weiter, die große Aufwärtslinie schwebt mit
  Lichtpunkt, zwei weiche Licht-Orbs (Mint / Gold) geben Tiefe — reines CSS, prefers-reduced-motion = still.
* Markets: rechts neben der Uhr nur noch die World Clock — 23 Städte in vier Regionen (Americas, Europe, Middle East &
  Africa, Asia-Pacific) mit Flagge, Land, Live-Zeit, Wochentag, Abstand zu deiner Zeit und ☀ / ☾. Keine Wiederholung
  von London / Frankfurt / New York / Tokio, kein „Next up“ / „Today's sessions“ mehr.
* Valuation – Blended Fair Value: Methoden, die mehr als 4× vom Kurs (vorher 6×) oder mehr als 2,5× vom gewichteten
  Median der anderen Methoden abweichen, fallen heraus (mit Grund in „Left out“). Neue Methode „Analyst price
  targets“ (Konsens-Kursziel, nur mit ≥ 3 Analysten) als Markt-Anker.
* Valuation – Lücken: Ratios and quality rechnet Cash flow / net income, Buybacks und Dividends aus den Jahreszahlen
  nach; was dann noch fehlt, wird ausgeblendet. Forward P/E Comparison zeigt nur Firmen mit Wert (Rest als kurze
  Notiz). Multiples Comparison: leere Zellen bleiben leer statt „n/a“ (Gründe wie „loss“ bleiben). „Where the Revenue
  Comes From“ erscheint nur mit SEC-Segmentdaten.

## Neu in v5.46 (Deutsch)

* Global Session: lädt eine Flagge nicht, bleibt der Platz leer statt eines kaputten Bildsymbols; Overlap-Ereignisse
  heißen kurz „LDN × NY overlap“ / „… overlap ends“ (passt auf schmale Spalten).

## Neu in v5.45 (Deutsch) — Global Session, saubere IPOs, Valuation ohne Lücken, animierte Startseite

**Dateien:** `app.py`, `chart.py` (Radar-Meta 2), `mock_data.py` (Rating-Reserve), übrige Module nur Versionsnummer,
`pulse_chart/index.html` (Meta 5.45), `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* Markets: Quick Inspect unter den Top Movers ist wieder entfernt. Uhr und „Global Session“ stehen jetzt in einer
  eigenen Zeile unter Top Movers / Watchlist — beide beginnen auf exakt derselben Höhe. Das Panel heißt „Global
  Session“ (statt „European session“) und zeigt zusätzlich 15 Weltstädte mit Flagge, Live-Uhrzeit, Abstand zu deiner
  Zeit und ☀ / ☾ (Singapur, Hongkong, Dubai, Chicago, Mumbai, Seoul, Johannesburg, Mexiko-Stadt, São Paulo, Buenos
  Aires, Bogotá, Istanbul, Athen, Helsinki, Sydney — nach Zeitzone sortiert).
* Upcoming IPOs: nur echte Unternehmens-IPOs (ETFs, Fonds, Trusts, Notes, strukturierte Produkte, SPACs und Zeilen
  ohne Börse fliegen raus), höchstens 8, leere Preis-/Aktienfelder leer statt „—“.
* Demo: die Active-Bots-Karten unter „Open positions“ sind wieder entfernt.
* Valuation: Latest rating changes = 8 gleich hohe Einträge. Kennzahlen ohne belastbaren Wert werden ausgeblendet
  (Kopfkacheln, Cyclicality-Kacheln, leere Spalten der Multiples Comparison); bei Banken / Fintechs (z. B. SoFi)
  fallen EV/EBITDA, FCF-Rendite und Debt/Equity weg. Fair Value für Banken / Fintechs ohne EV/EBITDA, EV/Sales,
  FCF-DCF und ROIC-Modelle — dafür Gewinn-Multiples, P/B × ROE und Dividenden. Buffett-Zitat sitzt mittig direkt vor
  „Forward P/E Comparison“.
* Startseite: die EKG-Linie im Logo läuft endlos mit sanftem Mint-Glow und Ring-Impuls; Hintergrund-Balken atmen
  leicht, die grüne Linie schwebt und ein heller Lichtpunkt läuft sie entlang — reines CSS, ohne Reruns, mit
  prefers-reduced-motion.

## Neu in v5.44 (Deutsch) — Radar, Quick Inspect, Peers, IPO-Watch, Active Bots

**Dateien:** `app.py`, `chart.py` (Uhr-Meta 7, neuer Radar), `mock_data.py` (P/S, ROE, Yahoo-IPO-Kalender), übrige
Module nur Versionsnummer, `pulse_chart/index.html` (Meta 5.44), `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* Weltzeituhr: Mitte zeigt mitteleuropäische Zeit (Europe/Berlin, Label CET bzw. im Sommer CEST) statt UTC.
* Session & Liquidity Radar rechts neben der ausgeklappten Uhr (unten bündig): Handelsphase, Liquiditätsstufe,
  die nächsten vier Ereignisse (Eröffnungen, Schlüsse, Overlaps) mit Live-Countdown, heutige Handelszeiten in
  Ortszeit — gleiche Börsen- und Feiertagslogik wie die Uhr.
* Top Movers: dritter Umschalter „Volume“ (höchste relative Volumen) und darunter „Quick inspect“ — Ticker per
  Tippen wählen (keine Tastatur), Vorschau mit Preis, Änderung, rel. Volumen, Größe, Markt; „Open chart“ und
  „+ Watchlist“.
* Valuation: Multiples Comparison mit P/E · Fwd P/E · EV/EBITDA · P/S · ROE · Fwd EPS growth; P/S und ROE aus
  Yahoo, sonst aus SEC (Marktwert ÷ Umsatz, Gewinn ÷ Eigenkapital), P/S notfalls EV/Umsatz (†). Growth / Multiple
  Map weicht auf Umsatzwachstum × P/S aus, wenn zu wenige EPS-Prognosen da sind. Analyst Ratings & Expectations
  wird ohne Daten ganz ausgeblendet.
* Upcoming IPOs: keine Beispiel-IPOs mehr. Neue Quelle Yahoo-IPO-Kalender; ohne bestätigte Termine erscheint
  „IPO & Catalyst Watch“ mit den nächsten wichtigen US-/EU-Terminen aus dem Wirtschaftskalender.
* Demo: unter „Open positions“ kompakte Active-Bots-Karten (Strategie, Running / Paused, zugeteiltes Kapital =
  Strategie-Anteil × Kontowert, Trefferquote, P/L) mit Link zur Bot-Verwaltung.

## Neu in Backtest Lab v1.6 (Deutsch) — „Cloud breakout“ mit Intraday-Kerzen (15 min · 30 min · 1 h · 4 h)

**Dateien:** `backtest_app.py`, `btlab/__init__.py`, `btlab/config.py`, `btlab/data.py`, `btlab/strategies.py`,
`btlab/exits.py`, `btlab/sim.py`, `btlab/metrics.py`, `btlab/checks.py`, `btlab/chartdata.py`, `btlab/cli.py`,
`btlab/assets/trade_chart.html`, `CODEMAP.md`, `CLAUDE.md`, `README_1.md`. Pulse selbst ist unverändert (v5.44).

* Neue Lab-Strategie „Cloud breakout · Senkou A / B (intraday)“ (Ardas Strategie): Nach einem oder mehreren
  Schlusskursen in der Wolke (Senkou A / B) eröffnet ein Schluss über der Wolke Long, unter der Wolke Short — zum
  Open der nächsten Kerze. Long und Short.
* Kerzen wählbar: 15 Minuten, 30 Minuten, 1 Stunde, 4 Stunden (Standard) oder 1 Tag. Wolke 10 / 30 / 60 Kerzen
  (frei änderbar).
* Ausbruch wählbar: „Any side“ (Richtung = Seite, auf der der Kurs die Wolke verlässt) oder „Through only“ (nur wenn
  der Kurs auf der einen Seite hinein- und auf der anderen herausgeht). Dazu „Min. closes inside the cloud“.
* Gestaffelter Einstieg mit wählbarem Anteil (0–90 %, z. B. 33): Teil 1 beim Schluss zurück in die Wolke, der Rest
  zum nächsten Open nach dem Ausbruchsschluss; Schluss wieder auf der Eintrittsseite draußen → Teil 1 wird
  geschlossen. Ein Ausbruch ohne Teil 1 öffnet nur den Rest. 0 = alles beim Ausbruch.
* Ausstieg wählbar: Schluss jenseits der Kijun (Standard, nur in Trade-Richtung nachgezogen), Stop-Order an der Kijun
  (wie der Pulse-Ichimoku-Bot), Schluss zurück in der Wolke oder Schluss durch die ganze Wolke. Die übrigen
  Exit-Optionen des Labs funktionieren weiterhin.
* Datenquellen für Intraday: Bitstamp (seit 2011) → Binance-Marktdaten (seit 2017) → Yahoo (nur ~60 Tage 15/30 min,
  ~2 Jahre 1 h). Die genutzte Quelle steht im Run. Regime-Filter, Volatilität und Kalender kommen aus den
  Tageskerzen des Vortags (kein Blick in die Zukunft). Lookahead-Test und Ausführungsprüfung laufen auf den
  Intraday-Kerzen.
* Kennzahlen bleiben Tageswerte; mehrere Trades am selben Tag im selben Symbol zählen nicht doppelt als Kapital.
* Trade-Chart mit Uhrzeit (UTC), Wolke, Kijun, „Add“-Markierung für Teil 2; bei Intraday die letzten 6 000 Kerzen
  der Entwicklungsperiode.
* v1.6.1: Ichimoku-Eingaben wie in TradingView — Conversion Line Length 9, Base Line Length 26, Leading Span B
  Length 52, Lagging Span 26 (Wolke wie bei TradingView 25 Kerzen nach vorn verschoben; Lagging Span im Chart
  zuschaltbar). Neuer Stop-Loss: 1 % jenseits der Wolkenlinie (Standard: die durchbrochene Kante; wählbar: andere
  Wolkenseite oder aus), Abstand einstellbar, wandert mit der Linie nur in Trade-Richtung (oder fest ab Einstieg).
  Neuer Exit „None — only the stop-loss“. Ältere v1.6-Runs rechnen unverändert weiter.

## Neu in Backtest Lab v1.5 (Deutsch) — „Catching Crypto Trends“ als Strategie und Volatilitätsziel als Sizing

**Dateien:** `backtest_app.py`, `btlab/__init__.py`, `btlab/config.py`, `btlab/strategies.py`, `btlab/exits.py`,
`btlab/sim.py`, `btlab/metrics.py`, `btlab/checks.py`, `btlab/chartdata.py`, `CODEMAP.md`, `CLAUDE.md`,
`README_1.md`. Pulse selbst ist unverändert (v5.43).

* Neue Lab-Strategie „Crypto trend ensemble (Zarattini 2025)“ nach Zarattini, Pagani & Barbon: Long, Einstieg wenn
  der Schlusskurs ein neues N-Tage-Schlusshoch macht, Ausstieg beim ersten Schluss unter dem Trailing-Stop =
  Mittelpunkt des Schlusskurs-Kanals (nur nach oben). „Ensemble“ = alle neun Lookbacks (5 … 360 Tage) als eigene
  Teilpositionen; einzelne Lookbacks wählbar. Lookahead-Test prüft jedes Teilmodell, der Trade-Chart zeigt Kanal und
  Mittelpunkt.
* Neues Portfolio-Modell „Volatility target per position“: Position = Zielvola ÷ realisierte Vola, geteilt durch die
  Slots (Symbole × Teilmodelle). Standardwerte wie im Paper: 25 % p.a., 90 Tage, max. 2× je Slot, max. 200 % gesamt,
  tägliches Nachjustieren, Änderungen unter 20 % werden übersprungen (Umschichtungskosten werden berechnet).
  Für ein Spot-Konto ohne Hebel „Max. total exposure“ auf 100 % setzen.
* v1.5.1: „Skip resizes smaller than (%)“ erscheint nur noch beim Volatilitätsziel mit täglichem Nachjustieren
  (Einstellungen können jetzt zusätzliche UND-Bedingungen haben, `also` in `config.py`).

## Neu in Backtest Lab v1.4 (Deutsch) — ehrliche Kennzahlen im Risikomodell, neue Sizing-Regeln, Runs sichern

**Dateien:** `backtest_app.py`, `btlab/__init__.py`, `btlab/config.py`, `btlab/metrics.py`, `btlab/sim.py`,
`btlab/store.py`, `CODEMAP.md`, `CLAUDE.md`, `README_1.md`. Pulse selbst ist unverändert (v5.43).

* Fehler behoben: Im risikobasierten Modell zählten Win rate, Profit factor, Ø R, P/L und „Positions“ auch Signale,
  für die das Konto gar keinen Platz mehr hatte. Jetzt nur noch die wirklich eröffneten Trades; neue Zeile
  „Signals skipped (no room in the account)“, im Trade-Log die Spalte „Taken by the account“.
* Neue Sizing-Regeln (nur Risikomodell): „Max. total open risk“ (gemeinsames Risikobudget für korrelierte Signale,
  0 = aus), „Min. stop distance for sizing (× ATR)“ (sehr nahe Stops blähen die Position nicht mehr auf, 0 = aus) und
  „Same-day signals — who gets the money first“: Momentum + Volumen (Standard), nur Momentum, nur relatives Volumen
  oder alphabetisch (altes Verhalten — ältere Runs bleiben so, damit Vergleiche stimmen). Trade-Logs zeigen dazu
  „Momentum 63 d %“ und „Rel. volume“ (nur Daten bis zum Signal-Schluss).
* Runs sichern: Sobald der `[pulse_store]`-Block in den Secrets der Backtest-App steht, speichert sie ohne Reboot ins
  Daten-Repo; Runs, die noch nur auf dem Streamlit-Server liegen, lassen sich per Knopf „Copy … run(s) to the data
  repo“ übernehmen. Neue Lab-Versionen laden sich nach einem Push selbst neu (kein Reboot nötig).

## Neu in v5.43 (Deutsch) — rechte Spalte scrollt wieder normal

* Auf Wunsch zurückgenommen: Indicators + Watchlist bleiben nicht mehr neben der Uhr stehen, beide Spalten scrollen
  wieder synchron mit der Seite (Leerraum rechts neben der Uhr ist gewollt). Alles andere aus v5.42 bleibt.

## Neu in v5.42 (Deutsch) — Weltzeituhr: größer, mittig, Gold-Akzente, rechte Spalte läuft mit

**Dateien:** `app.py` (Leiste, rechte Spalte), `chart.py` (Uhr, Meta `pulse-clock` 6), übrige Module nur
Versionsnummer, `pulse_chart/index.html` (Meta 5.42), `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* Uhr größer: Rand links/rechts im Uhr-Container von 20 auf 10 px, Höchstbreite 720 px (Karten wachsen mit);
  oben und unten je 16 px, gleicher Abstand zwischen Uhr und Karten.
* Leiste „Global Trading Clocks“ über die ganze Spaltenbreite, Text exakt mittig, gleicher Abstand zu Top Movers
  und Uhr.
* Städtenamen in Gold: im Zifferblatt (dezent, Deckkraft 0,45) und in der Leiste.
* Rechter Leerraum: Indicators + Watchlist bleiben beim Scrollen neben der Uhr stehen (sticky); ist die Spalte
  höher als der Bildschirm, scrollt sie innen.

## Neu in v5.41 (Deutsch) — Weltzeituhr aktualisiert sich nach Updates wieder

**Dateien:** `chart.py` (`_clock_component`), übrige Module nur Versionsnummer, `pulse_chart/index.html`
(Meta 5.41), `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* Fehler behoben: Nach einem Update zeigte die laufende App weiter die alte Uhr, egal wie oft man neu lud
  (`st.cache_resource` lieferte die alte Komponente). Jetzt steckt der Inhalts-Hash im Komponenten-Namen und im
  Cache-Schlüssel — neue Uhr-Versionen erscheinen ohne Reboot. Damit werden v5.39 (ohne Balken-Zeitleiste) und
  v5.40 (Bronze-Lünette, Städtenamen) sichtbar.

## Neu in v5.40 (Deutsch) — Weltzeituhr: Vintage-Lünette in Bronze/Champagner-Gold

**Dateien:** `chart.py` (Uhr, Meta `pulse-clock` 5), `app.py` und übrige Module nur Versionsnummer,
`pulse_chart/index.html` (Meta 5.40), `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* Der äußere Rahmen ist jetzt eine warme, gebürstete Bronze-/Champagner-Gold-Lünette statt kühlem Grau: feine
  Coin-Edge-Riffelung, eingravierte Stundenkerben, Lichtreflex oben links, Schatten unten rechts, goldene
  Innenkante zum Zifferblatt — wirkt wie ein schweres mechanisches Gehäuse.
* In den vier Sub-Uhren steht oben klein und halbtransparent (Deckkraft 0,32) der Städtename als Wasserzeichen;
  die Zeiger laufen darüber hinweg.
* Zifferblätter, Zeiger, Farben, Prozentwerte, Karten und Statuszeile unverändert.

## Neu in v5.39 (Deutsch) — Weltzeituhr ohne Balken-Zeitleiste

**Dateien:** `chart.py` (Uhr, Meta `pulse-clock` 4), `app.py` und übrige Module nur Versionsnummer,
`pulse_chart/index.html` (Meta 5.39), `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* Die Session-Zeitleiste mit den Balken (London, Tokyo, New York, Frankfurt, FRA × LDN, LDN × NY) samt Kopfzeile
  und Stundenachse ist entfernt.
* Uhr, Hintergrund, die vier Börsen-Karten, Statuszeile, „Overlaps today …“ und der Hinweis darunter bleiben
  unverändert; „Overlaps today“ sitzt jetzt mit gleichmäßigem Abstand direkt unter der Statuszeile, bündig mit
  deren Text.

## Neu in v5.38 (Deutsch) — Weltzeituhr perfektioniert: Zeiten, Overlaps, Clean-Design

**Dateien:** `chart.py` (Uhr, Meta `pulse-clock` 3), `app.py` (Indexliste, Leiste mittig), übrige Module nur
Versionsnummer, `pulse_chart/index.html` (Meta 5.38), `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* Kollisionsfreie Zifferblätter: auf den Sub-Uhren nur noch Striche und Zeiger. Flagge (als SVG, keine Emojis) als
  Medaille über 12 Uhr, Indexwert als Plakette unter 6 Uhr — beide außerhalb der Zeigerreichweite.
* Genau ein Index je Börse: FTSE 100, Nikkei 225, S&P 500, DAX 40 (Nasdaq entfernt).
* Zeiten über IANA-Zeitzonen inkl. Sommer-/Winterzeit (GMT/BST, EST/EDT, CET/CEST, JST); in der Mitte UTC-Referenz
  mit Datum.
* Info-Karten je Börse: Ortszeit + Zeitzone, Status OPEN / LUNCH / CLOSED / HOLIDAY und sekundengenauer Countdown
  („Closes in“ / „Opens in“ / „Reopens in“), der Wochenenden und Feiertage überspringt.
* Offizielle Feiertags- und Frühschluss-Kalender 2026–2027 (NYSE, LSE, JPX, Xetra), z. B. Heiligabend: LSE schließt
  12:30, NYSE 13:00 („½ day“), Xetra geschlossen.
* Zeitleiste in deiner Ortszeit mit eigenen Overlap-Zeilen „FRA × LDN“ und „LDN × NY“ (gold), Jetzt-Linie und
  Infozeile „Overlaps today“.
* Dynamische Statuszeile: laufende Überschneidung mit Restzeit, offene Börsen, nächster Start.
* Klapp-Leiste „Global Trading Clocks“ exakt mittig, Block etwas höher, mehr Innenabstand — nichts klebt am Rand.
  Reiner Klick-Knopf, keine Tastatur auf dem iPad.

## Neu in v5.37 (Deutsch) — Weltzeituhr: sichtbare, schimmernde Zonenfarben

**Dateien:** `chart.py` (Uhr, Meta `pulse-clock` 2), übrige Module nur Versionsnummer, `pulse_chart/index.html`
(Meta 5.37), `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* Jede Börse hat jetzt eine klar erkennbare Zonenfarbe: London Königsblau, Tokio Indigo-Violett, New York Azur,
  Frankfurt Petrol.
* Um jede Sub-Uhr liegt ein leuchtender Lichtschein in ihrer Farbe, der langsam „atmet“ (jede Zone in einem anderen
  Takt); die Ecken-Glows im Hintergrund sind kräftiger und wandern sanft.
* Zifferblätter zum Rand hin in der Zonenfarbe getönt, dazu ein feiner farbiger Zonenring; die Session-Zeitleiste
  nutzt dieselben Farben.
* Nur Transformation/Deckkraft animiert (läuft auf der Grafikkarte, schont den iPad-Akku); bei „Bewegung reduzieren“
  steht alles still.

## Neu in v5.36 (Deutsch) — Mechanische 4-in-1-Weltzeituhr („Global Trading Clocks“)

**Dateien:** `chart.py` (Uhr-Komponente `_CLOCK_HTML`, `world_clock`), `app.py` (Markets: Klapp-Leiste + Fragment),
übrige Module nur Versionsnummer, `pulse_chart/index.html` (Meta 5.36), `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* **Ort:** Markets, linke Spalte direkt unter den Top Movers (die freie Fläche neben der Watchlist).
* **Aufbau wie deine Skizze:** großes rundes Gehäuse mit gebürsteter Stahl-Lünette, Carbon-Zifferblatt, feinem
  Fadenkreuz und vier gleich großen Sub-Uhren — London (oben links), Tokio (oben rechts), New York (unten links),
  Frankfurt (unten rechts); in der Mitte ein Medaillon mit UTC-Zeit.
* **Mechanik:** echte Ortszeit je Zeitzone (sekundengenau, im Browser — Streamlit lädt dafür nichts neu); der rote
  Sekundenzeiger springt im Sekundentakt und federt kurz nach, Minuten- und Stundenzeiger mit Leuchtspitzen.
* **Je Sub-Uhr:** Status-Pille OPEN / CLOSED / LUNCH (Tokio-Mittagspause) mit leuchtendem Statusring, Countdown
  („closes in 45m“ / „opens in 1h 31m“), Stadt + Flagge, Tagesänderung des Leitindex (FTSE 100, Nikkei 225,
  S&P 500 + Nasdaq, DAX) in Grün/Rot — echte Yahoo-Werte, alle 60 s aktualisiert ohne Neuladen der Uhr; fehlt ein
  Wert, steht „n/a“.
* **Überlappungen:** Fußzeile meldet z. B. „London × New York overlap“; darunter eine Session-Zeitleiste des Tages in
  Berliner Zeit mit markierter Überlappung und roter Jetzt-Linie.
* **Hintergrund:** dunkle Glasfläche mit Zonen-Glows (Mitternachtsblau London/New York, Indigo Tokio, Petrol
  Frankfurt), feiner Guilloché-Rosette und langsamem Lichtschimmer.
* **Klapp-Leiste „Global Trading Clocks“** (▾ zu / ▴ offen) mit eigenem Zustand `show_world_clock` — unabhängig von
  Indicators / Why this grade, reiner Klick-Knopf (keine Tastatur auf dem iPad).
* Reguläre Handelszeiten (LSE 08:00–16:30, TSE 09:00–11:30 / 12:30–15:30, NYSE 09:30–16:00, Xetra 09:00–17:30,
  jeweils Ortszeit); Börsenfeiertage werden nicht berücksichtigt (steht klein unter der Uhr).

## Neu in v5.35 (Deutsch) — Flüssiges Verschieben & Zoomen, Abstände, Buffett-Zitat

**Dateien:** `pulse_chart/index.html` (Meta 5.35), `app.py`, `chart.py` (Macro-Kennzahlen, Meta `pulse-econ` 5.35),
`mock_data.py` (Zitattext), übrige Module nur Versionsnummer, `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* **Kurs-Charts (EUR/USD, Markets, Short Term …) — kein Springen mehr:**
  * Ursache des Sprungs: Das Anheben der zwei Pinch-Finger kurz nacheinander galt als „Doppeltipp“ → das Chart sprang
    nach jedem Pinch auf 0,55-fachen Zoom. Jetzt zählen nur kurze Ein-Finger-Taps; ein kurzer Zwei-Finger-Tipp zoomt
    heraus.
  * Pinch hält den Balken unter der Fingermitte fest (Zoomen und Verschieben zugleich); bleibt ein Finger liegen,
    geht es nahtlos als Verschieben weiter.
  * Höchstens ein Neuzeichnen pro Bildschirmbild (vorher jedes einzelne Touch-Ereignis — auf dem 120-Hz-iPad mehrere
    pro Bild).
  * Weiche Y-Achse: Sie gleitet in ~80 ms auf den neuen Bereich statt hart umzuspringen.
  * Schwung nach dem Loslassen (Momentum wie bei TradingView). Verschieben/Zoomen löst nie einen Streamlit-Rerun aus.
* **Plotly-Diagramme:** statt Box-Zoom (jeder Wisch zoomte auf ein Rechteck und die Achsen sprangen) jetzt
  waagerechtes Verschieben bei Zeitreihen mit fester Y-Achse; Doppeltipp setzt zurück. Andere Diagramme zoomen nicht
  mehr versehentlich.
* **Macro & Economic Data:** 5 px Abstand zwischen Prozentwert und Trend-Dreieck (z. B. „4.19% ▲ Nov 2026“).
* **Growth / Multiple Map:** Buffett-Zitat unter dem Erklärungstext — „It’s far better to buy a wonderful company at a
  fair price than a fair company at a wonderful price.“, gelbe Pills WONDERFUL COMPANY | FAIR PRICE.
* **Dividend Yield vs Its History:** 560 statt 430 px hoch, größere Zonen-Beschriftung und größeres Hover-Fenster.

## Neu in v5.34 (Deutsch) — Dividendenchart bei jedem Modelltyp

**Dateien:** `app.py`, übrige Module nur Versionsnummer, `pulse_chart/index.html` (Meta 5.34), `CODEMAP.md`,
`CLAUDE.md`, `README_1.md`.

* **Ursache gefunden:** „Dividend Yield vs Its History“ wurde nur beim Modell „Defensive“ gezeichnet. Apple steht bei
  „Auto“ inzwischen auf „Capital Intensive & Hardware“ (Checks „Debt, Profit Growth & Consistency“) — dort gab es den
  Chart nicht.
* **Fix:** Der Chart steht jetzt bei **jedem** Modelltyp direkt unter den Checks, sobald die Firma Dividende zahlt
  (danach folgt der typeigene Chart, z. B. „Profits vs Debt“ oder „Price Cycles“). Bei „Defensive“ bleibt die Karte
  immer sichtbar.

## Neu in v5.33 (Deutsch) — Dividendenchart: zweiter Datenweg + Kopie auf der Festplatte

**Dateien:** `mock_data.py`, `engine.py`, `app.py`, übrige Module nur Versionsnummer, `pulse_chart/index.html`
(Meta 5.33), `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* **Warum der Chart seit v5.31 fehlte:** Das Update hat das Datenmodul neu geladen und damit dessen Zwischenspeicher
  geleert. Die Dividenden wurden frisch bei Yahoo (über yfinance) abgefragt, die Abfrage schlug fehl, und das leere
  Ergebnis blieb stehen. v5.32 kannte weiterhin nur diesen einen Weg.
* **Neu: zweiter, unabhängiger Weg:** Pulse fragt die Yahoo-Chart-Schnittstelle direkt ab, ohne yfinance (eine kleine
  Anfrage: ganze Historie als Monatskurse plus Dividenden). Der Chart lässt sich damit auch zeichnen, wenn yfinance
  gerade nichts liefert.
* **Neu: Kopie auf der Festplatte:** Die letzte erfolgreiche Dividendenhistorie und die Monatskurse werden je Aktie
  gespeichert (`.pulse_data/divs/`). Fällt Yahoo ganz aus, zeichnet Pulse aus dieser Kopie und fragt alle 10 Minuten neu.
* **Hinweis verständlicher:** Fehlt der Chart trotzdem, steht dort kurz „Yahoo hat gerade nicht geantwortet — erscheint
  in wenigen Minuten“; in Klammern, welcher Teil fehlt (Dividenden oder Kurse).
* Größe wie in v5.31 besprochen: 430 px hoch, volle Breite, Zonen-Beschriftungen überlappen nicht.

## Neu in v5.32 (Deutsch) — Fix: „Dividend Yield vs Its History“ fehlte

**Dateien:** `app.py`, `mock_data.py`, `engine.py`, übrige Module nur Versionsnummer, `pulse_chart/index.html`
(Meta 5.32), `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* **Ursache:** Antwortete Yahoo einmal nicht auf die Dividendenabfrage, blieb das leere Ergebnis **6 Stunden** im
  Zwischenspeicher (eine leere Reihe galt nicht als Fehler) — der Chart verschwand in der Zeit kommentarlos.
* **Fix:** Die Dividenden kommen jetzt aus derselben Max-Kurshistorie, die ohnehin geladen wird (keine zweite
  Yahoo-Abfrage); erst danach `Ticker.dividends` mit zwei Versuchen. Fehlschläge werden nur 10 Minuten gespeichert,
  und die Valuation-Seite fragt am 30-Minuten-Paket vorbei neu nach.
* **Karte immer sichtbar:** Ohne Daten steht dort jetzt der Grund (Yahoo antwortet nicht / keine Dividenden / zu wenig
  Kurshistorie) statt einer leeren Stelle. Die Rendite wird nie aus Beispielkursen berechnet.
* **Dividendenpausen (z. B. Apple 1996–2012):** Der Verlauf beginnt mit der aktuellen Dividendenphase (ab dem ersten
  vollen Jahr), statt die Lücke mit einer erfundenen Linie zu überbrücken; die Zonen cheap / median / expensive
  beziehen sich auf diese Phase. Kurze Lücken bleiben im Chart offen.

## Neu in v5.31 (Deutsch) — Valuation: Dividendenchart, Buffett-Zitat, Distance from Peak

**Dateien:** `app.py`, `mock_data.py` (Zitattext), übrige Module nur Versionsnummer, `pulse_chart/index.html`
(Meta 5.31), `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* **Dividend Yield vs Its History:** Chart deutlich höher (430 statt 260 px) und randlos breit im selben Container. Die
  Zonen-Beschriftungen (cheap / median / expensive) suchen sich je einen freien Platz — über oder unter ihrer Linie,
  links oder rechts — und überlappen auch bei eng beieinanderliegenden Zonen nicht mehr.
* **Estimate Revisions (last 90 days)** komplett entfernt; die Erwartungstabelle daneben steht jetzt allein in voller
  Breite.
* **Buffett-Zitat unter dem Piotroski F-Score:** „Price is what you pay. Value is what you get.“ — Warren Buffett, im
  Design der Long-Term-Zitatkarte (gelber 1-px-Rahmen, Anführungszeichen oben rechts, gelbe Pills PRICE | VALUE).
* **Distance from Peak:** Y-Achse reicht jetzt bis +10 % (z. B. −30 % bis +10 %), die Kurve klebt am Hoch nicht mehr am
  oberen Rand; gestrichelte Nulllinie.

## Neu in v5.30 (Deutsch) — Watchlist-Kanten, Klick → Chart, neue Makro-Charts

**Dateien:** `app.py`, `econ.py`, `chart.py`, `pulse_list/index.html` (Meta 5.30), `tools/fetch_us_data.py`, übrige
Module nur Versionsnummer, `pulse_chart/index.html` (Meta 5.30), `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* **Top Movers:** die Ticker-Badges haben keinen Ring mehr — nur Farbverlauf und Kürzel (Clean-Design).
* **Watchlist:** jede Zeile hat links eine dezente blaue Kante, die gewählte eine kräftige. Beim Antippen oder Greifen
  zum Verschieben leuchtet der Rahmen rundum blau und springt beim Loslassen auf die linke Kante zurück.
* **Klick auf eine Watchlist-Aktie** öffnet sofort ihren vollen Chart: die Seite springt zum großen Markets-Chart. Das
  gilt auch für die Watchlist im Demo-Konto.
* **Neues Thema „Trade & Capital Flows“:** US-Handelsbilanz (Balken + Exporte / Importe), Auslandsverschuldung und
  Netto-Kapitalzuflüsse, internationale Transaktionen (gestapelte Balken: Waren, Dienstleistungen, Primär- und
  Sekundäreinkommen + Leistungsbilanz-Linie) und Netto-Auslandsvermögensstatus (Nettogläubiger / -schuldner).
* **Neues Thema „Economic Growth“:** BIP-Heatmap YoY (10 große Volkswirtschaften, Quartale als Spalten wie bei
  TradingView), Inversion der US-Zinskurve (10 J − 2 J, unter null rot), Arbeitsmarkt-Rezessionsindikatoren.
* **Labor Market:** neu „Recession indicators“ (Erstanträge auf Arbeitslosenhilfe als Balken + Arbeitslosenquote).
* **Konsum – US-Einzelhandelsumsatz:** jetzt Umsatz in Mrd. USD (Census) als Balken und YoY als blaue Linie; bei 10Y
  und All ein Balken pro Jahr statt hunderter schmaler Balken.
* **Daten:** der tägliche FRED-Spiegel (GitHub Action) holt jetzt auch Einzelhandel, Zinskurve, Erstanträge,
  Arbeitslosenquote, Handelsbilanz, Leistungsbilanz-Komponenten, Kapitalzuflüsse, Auslandsvermögensstatus und reales
  BIP von 9 Ländern; dazu die US-Bruttoauslandsverschuldung direkt aus den Tabellen des US-Finanzministeriums (TIC).
  Fehlt eine Reihe einmal, bleibt die letzte gültige stehen.

## Neu in v5.29 (Deutsch) — Logos, Watchlist-Rahmen, Tastatursperren, Analyst Ratings neu

**Dateien:** `app.py`, `mock_data.py`, `chart.py`, `pulse_list/index.html` (Meta 5.29), übrige Module nur
Versionsnummer, `pulse_chart/index.html` (Meta 5.29), `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* **Top Movers ohne „?“:** Safari zeigt ein nicht ladbares Logo als Fragezeichen-Kasten. Pulse prüft jetzt auf dem
  Server, ob es zum Symbol ein Logo gibt (einmal, 7 Tage gemerkt). Gibt es keins, erscheint ein runder Badge mit den
  ersten Buchstaben des Tickers im Farbverlauf.
* **Watchlist:** die gewählte Aktie hat einen feinen blauen Rahmen im Google-Stil (sofort beim Antippen).
* **Keine Bildschirmtastatur mehr** bei: Valuation → „Valuation model“, Quarterly Results (Kennzahlen, rechte Achse,
  Jahre) und Demo → Kontowahl sowie Konto verwalten (Währung, Startguthaben). Umbenennen bleibt ein Textfeld.
* **Analyst Ratings & Expectations neu gestaltet** — gleiche Daten, neu angeordnet in Glas-Karten: Konsens-Tacho mit
  Verteilung (Balken mit Farbverlauf, Anteil, Änderung zu vor 3 Monaten), Kursziele (Spanne mit „Now“ und „Mean“,
  Kacheln Low / Median / Mean / High mit Abstand zum Kurs), letzte Rating-Änderungen mit Upgrade-/Downgrade-Badges,
  Erwartungen (EPS- und Umsatzschätzungen) und Schätzungsrevisionen (90 Tage, Hoch-/Runter-Balken). Auf dem iPad
  ordnen sich die Karten automatisch in zwei Spalten.

## Neu in v5.28 (Deutsch) — Valuation: Datenlücken schließen

**Dateien:** `app.py`, `mock_data.py`, `engine.py`, `tools/fetch_sec_data.py` (neu), `.github/workflows/sec-data.yml`
(neu), übrige Module nur Versionsnummer, `pulse_chart/index.html` (Meta 5.28), `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* **SEC EDGAR („Where the Revenue Comes From“, Quartals-Historie):** Der alte User-Agent hatte keine Kontaktadresse —
  SEC antwortet darauf mit HTTP 403. Neu: deklarierter User-Agent im SEC-Format („PulseApp kontakt@…“, Standard ist die
  GitHub-No-Reply-Adresse des Repos, nie die E-Mail des Owners), höchstens ~8 Anfragen/Sekunde, Pause von 10 Minuten
  nach einem Fehler (keine Wartezeiten auf der Seite) und der Grund steht in der Meldung (z. B. „HTTP 403“).
  Eigene Kontaktadresse optional als Secret `SEC_USER_AGENT` (Streamlit-Secrets und GitHub-Actions-Secrets).
* **SEC-Spiegel per GitHub Action** (`sec-data.yml`, täglich): rechnet mit Pulse' eigenen Funktionen Quartalszahlen und
  Umsatzaufteilung für alle Symbole der App vor und legt sie auf den Branch `sec-data`. Erreicht Streamlit Cloud SEC
  nicht, liest die App von dort. Ohne von SEC akzeptierten User-Agent bleibt der Spiegel leer (Warnung im Log, keine
  Fehler-Mails).
* **Alpha Vantage als weiterer Ersatz** für die Quartals-Historie (nur mit dem kostenlosen `ALPHAVANTAGE_API_KEY`):
  ~20 Jahre Umsatz, Gewinn, Cashflow, EPS und Bilanz pro Quartal; Quelle wird im Chart genannt.
* **Share count change:** wird jetzt aus dem letzten Geschäftsjahr berechnet (z. B. −0.2 %), statt „–%“ (Yahoo lässt
  das älteste Jahr oft leer).
* **Versus Peers:** fehlende PEG-Werte aus Yahoos 5-Jahres-PEG, fehlendes EPS-Wachstum aus den Analystenschätzungen
  (markiert mit †). Wo eine Kennzahl mathematisch keinen Sinn ergibt (Verlust, negatives Wachstum, negatives EBITDA),
  steht statt „—“ der Grund („loss“, „neg. growth“, „neg. EBITDA“).
* **Piotroski F-Score:** jede Zeile zeigt rechts den Wert, z. B. „ROA 17.0% → 16.5%“, „Debt/assets 0.16 → 0.15“,
  „Gross margin 80.8% → 82.0%“, „Asset turnover 0.59 → 0.55“, „Operating cash flow $115.8B“.
* **Analyst Ratings:** die Erwartungstabelle läuft auf dem iPad nicht mehr unter „Latest rating changes“.

## Neu in v5.27 (Deutsch) — Nur noch ein Live-Kurs, Watchlist mit Suchfeld und Löschen

**Dateien:** `app.py`, `mock_data.py`, übrige Module nur Versionsnummer, `pulse_chart/index.html` (Meta 5.27),
`CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* **Keine Pre-Market- / After-Hours-Zeilen mehr (23-Stunden-Handel):** Die ☀️ / 🌙-Zeilen sind überall weg — Watchlist,
  Top Movers, Index-Kacheln, Chart-Kopf, Valuation-Kopf, Swing-Liste, Demo-Konto, Journal und die Spalte
  „Pre / post market“ bei „Cheap Companies“. Angezeigt wird nur noch **ein** Kurs: außerhalb der US-Sitzung ist das
  der letzte außerbörsliche Handelspreis, die Veränderung gilt gegenüber dem letzten offiziellen Schluss (abends
  Tag + Nachbörse zusammen, morgens ab 04:00 New York gegenüber dem Vortagesschluss). Im Chart-Kopf steht „Live · 23:10“.
* **Top Movers:** Der Umschalter „Session / Pre-market / After-hours“ ist entfernt; die Liste sortiert immer nach der
  Live-Veränderung, der Volumen-Filter gilt jederzeit.
* **Watchlist interaktiv:** Direkt unter der Überschrift sitzt ein kompaktes Suchfeld „+ Add ticker…“ — tippen
  (Tastatur öffnet sich normal), Vorschlag antippen oder Enter → der Ticker steht sofort in der Liste. Unbekannte
  Eingaben (z. B. „rheinmetall“ oder „RHM.DE“) werden über die Yahoo-Suche aufgelöst.
* **Löschen mit einem Tipp:** Rechts neben den Pfeilen ↑ ↓ jeder Zeile sitzt ein dezentes ×; ein Tipp entfernt den
  Ticker (Bestätigung als kurze Meldung oben).

## Neu in v5.26 (Deutsch) — Indikatoren einklappbar, Watchlist in voller Länge

**Dateien:** `app.py`, übrige Module nur Versionsnummer, `pulse_chart/index.html` (Meta 5.26), `CODEMAP.md`,
`CLAUDE.md`, `README_1.md`.

* **Markets, rechte Spalte:** Die Kopfzeile „Indicators · … on your chart + … auto-picked“ ist jetzt ein Klapp-Schalter
  mit Pfeil. Standard: eingeklappt — nur die Kopfzeile mit dem Gesamtsignal (Sell / Neutral / Buy) bleibt sichtbar.
* **Eingeklappt** rutscht die Watchlist nach oben und zeigt alle Werte in voller Länge ohne Scrollen; **ausgeklappt**
  erscheinen Sell/Neutral/Buy-Zahlen und alle Indikator-Zeilen wieder, die Watchlist ist wie bisher 300 px hoch.
* Der Schalter ist ein reiner Knopf (kein Eingabefeld, keine Bildschirmtastatur auf dem iPad).

## Neu in v5.25 (Deutsch) — US-Einkommen & Konsum ohne Schlüssel

**Dateien:** `econ.py`, `tools/fetch_us_data.py` (neu), `.github/workflows/econ-data.yml` (neu), übrige Module nur
Versionsnummer, `pulse_chart/index.html` (Meta 5.25), `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* **„US income & spending“ füllt sich jetzt ohne BEA-Schlüssel:** Eine GitHub Action holt alle 6 Stunden persönliches
  Einkommen, Konsumausgaben und Sparquote (BEA-Daten über FRED) und legt sie auf den Branch `data`
  (`econ_us.json`). Pulse liest die Datei von dort — Streamlit Cloud selbst erreicht FRED nicht, GitHub schon.
* Der Branch `data` wird nur von der Action geschrieben (ein Commit, überschrieben) — `main` bleibt unberührt, die App
  startet durch Daten-Updates nicht neu.
* Ein BEA-Schlüssel (`BEA_API_KEY`) ist optional und dient nur noch als Ersatz; ohne Schlüssel erscheint BEA nicht
  mehr in der Statuszeile.

## Neu in v5.24 (Deutsch) — Makro-Modul: Fokus auf Banken, Konsum, Arbeitsmarkt

**Dateien:** `econ.py` (neu aufgebaut), `app.py`, `chart.py`, übrige Module nur Versionsnummer,
`pulse_chart/index.html` (Meta 5.24), `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* **Nur noch 3 Themen-Pills:** Banking & Finance · Consumer · Labor Market — darunter die Unter-Pills der Charts
  (aktiv weiß, inaktiv dunkelgrau, keine Dropdowns):
  * Banking & Finance: Leitzins vs. durchschnittlicher Kreditzins (Länder mit Flaggen) · Goldreserven der Zentralbanken ·
    kurzfristige Zinsen USA (orange) / Euroraum (blau) / China (violett) · 10-jährige Staatsanleihen.
  * Consumer: US-Einkommen & Konsumausgaben (MoM-Balken + Sparquote) · US-Einzelhandel (Volumen + YoY) ·
    Verbrauchervertrauen.
  * Labor Market: globale Arbeitslosigkeit (Flaggen) · US-Jobs & Arbeitslosigkeit (Payrolls-Balken, Arbeitslosenquote,
    Stundenlohn MoM) · US-Stundenlohn YoY · Arbeitslosenquote USA / Euroraum / DE / UK / Japan im Zeitverlauf.
* **Nur Quellen, die Streamlit Cloud tatsächlich bedienen:** OECD, BLS (US-Arbeitsmarkt), BEA (US-Einkommen und
  -Konsum), Weltbank, EZB. FRED (antwortet dem Server nicht) und IMF (gesperrt) sind raus. Fällt BLS aus, springt
  DBnomics bzw. die OECD ein.
* **BEA braucht einen kostenlosen Schlüssel:** `BEA_API_KEY` in den Streamlit-Secrets eintragen
  (Anmeldung: apps.bea.gov/API/signup) — dann füllt sich „US income & spending“ von selbst.
* Aktualisierung alle 3 Stunden automatisch, fehlgeschlagene Quellen alle 10 Minuten (BLS stündlich) neu.

## Neu in v5.23 (Deutsch) — Makro-Daten: schneller und mit Ersatz für FRED

**Dateien:** `econ.py`, `app.py`, `chart.py`, alle übrigen Module nur Versionsnummer, `pulse_chart/index.html`
(Meta 5.23), `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* **FRED in 11 statt 76 Abrufen:** Bis zu 10 Reihen pro Anfrage — die Daten sind in Sekunden da statt nach Minuten.
* **Ersatzquellen, falls FRED den Server nicht bedient:** OECD (VPI USA/Euroraum/DE/FR/IT, Arbeitslosenquote,
  Stundenlöhne, Industrieproduktion, Einzelhandel, Verbrauchervertrauen, 3-Monats- und 10-Jahres-Zinsen, Zinskurve),
  BIS (Hauspreise), EZB (Wechselkurse EUR/CNY/JPY gegen USD), Yahoo Finance (Brent, Kupfer, Dollar-Index).
  Titel, Untertitel und Quelle zeigen dann die Ersatzquelle.
* **BIP-Heatmap:** OECD-Abfrage korrigiert (Kennung `B1GQ_Q`) und zusätzlich die Weltbank (Global Economic Monitor,
  Quartals-BIP) — damit auch China, Indien und Russland. Es zählt jeweils die Quelle mit dem neuesten Quartal.
* **Optional FRED-API-Schlüssel:** Trägt man einen kostenlosen Schlüssel als `FRED_API_KEY` in die Streamlit-Secrets
  ein, nutzt Pulse die offizielle FRED-Schnittstelle. Ohne Schlüssel bleibt alles wie bisher.
* Leere Grafik → klarer Hinweis mit Grund (z. B. „FRED does not answer … (HTTP 403)“) statt nur „No data“.

## Neu in v5.22 (Deutsch) — Makro-Daten füllen sich selbst, Ersatzquellen

**Dateien:** `econ.py`, `app.py`, `chart.py`, alle übrigen Module nur Versionsnummer, `pulse_chart/index.html`
(Meta 5.22), `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* **Füllt sich von selbst:** Solange Daten nachgeladen werden, aktualisiert sich das Modul alle 6 Sekunden selbst — kein
  Neuladen der Seite nötig. Vorher blieb der Stand vom ersten Seitenaufbau stehen.
* **Fehlgeschlagene Quellen werden alle 10 Minuten neu versucht** (vorher erst nach 6 Stunden, sobald irgendeine Quelle
  da war). Bei FRED werden dann nur die fehlenden Reihen geholt.
* **IMF ist von Streamlit Cloud aus gesperrt** (auch die Weltkarte bekommt keine IMF-Daten) → Ersatz durch die
  Weltbank: Weltwachstum und Weltinflation (Welt · hohes Einkommen · niedriges/mittleres Einkommen), Leistungsbilanz und
  Haushaltssaldo je Land, BIP-Prognosen aus den „Global Economic Prospects“. Quelle und Untertitel wechseln automatisch.
* **Ursache sichtbar:** In der Statuszeile steht bei einer fehlenden Quelle der Grund („loading…“, „HTTP 403“,
  „no connection / timeout“ …).
* OECD-Abfrage für die BIP-Heatmap robuster (Dimensions-Reihenfolge der Weltkarte, Wartezeit bei Drosselung).

## Neu in v5.21 (Deutsch) — Macro & Economic Data unter der Weltkarte

**Dateien:** `econ.py` (neu), `app.py`, `chart.py`, `macro.py`, alle übrigen Module nur Versionsnummer,
`pulse_chart/index.html` (Meta 5.21), `tools/codemap.py`, `CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* **Markets → Global Macro:** Direkt unter der Weltkarte und der Top-10-Liste, im selben Rahmen, sitzt jetzt das Modul
  **Macro & Economic Data** — komplett ohne Dropdowns, nur Kachel-Buttons (Pills):
  * **10 Themen** (mehrzeilig; inaktiv `#2A2A2E` mit heller Schrift, aktiv weiß mit schwarzer Schrift): Global Trends ·
    Inflation · Labor Market · Consumer · Business & Industrial Production · Government Debt & Budget · Economic
    Growth · Banking & Finance · Housing & Real Estate · Trade & Capital Flows.
  * **Darunter kompakte Unter-Pills** je Thema (3–5 Grafiken, insgesamt 38), z. B. Banking & Finance: Policy & lending
    rates · Central bank gold · Short-term rates (USA orange, Euroraum blau, China violett) · 10Y bond yields.
  * **Grafiken in TradingView-Farben:** BIP-Heatmap der 10 größten Volkswirtschaften (Quartale, YoY; hoch = türkisblau,
    negativ = braun-orange; Flaggen auf der x-Achse) · Konsum: Einkommen MoM (türkisgrün), Ausgaben MoM (pink),
    Sparquote (gelb-orange Linie) · Arbeitsmarkt: Arbeitslosigkeit je Land (violette Balken mit Flaggen), Nonfarm
    Payrolls (royalblaue Balken) mit Arbeitslosenquote (Türkis) und Stundenlöhnen MoM (Violett) · Leitzins vs.
    Kreditzins (pink / violett), Goldreserven der Zentralbanken (goldgelb) u. v. m.
  * Jede Grafik mit klarem Titel, Untertitel, Kennzahlen (letzter Wert + Periode), Tooltip beim Antippen und
    **Zeitrahmen-Buttons 1Y · 5Y · 10Y · All unten links** (bei Länder-Vergleichen ausgegraut: neuester Stand je Land).
  * Auswahl wechselt sofort im Browser (kein Neuladen der Seite) und bleibt beim nächsten Öffnen erhalten.
* **Daten (nur offizielle Quellen, nichts erfunden):** FRED (BEA, BLS, Census, Fed, US-Treasury, Eurostat-/OECD-/BIS-
  Spiegel), OECD (Quartals-BIP; sonst BIP-Wachstum aus FRED-Reihen berechnet), IMF World Economic Outlook, ECB
  (3-Monats-Euribor), Weltbank (Kreditzinsen; Goldreserven = Gesamtreserven − Reserven ohne Gold) und die Global-Macro-
  Daten. Fehlt ein Wert, steht „n/a“. Alles wird im Hintergrund geladen, auf der Festplatte zwischengespeichert und
  alle 6 Stunden erneuert.
* **Watchlist News** rechts ist jetzt genau so hoch wie die linke Spalte; die Schlagzeilen (bis 30) scrollen darin.
* Nach dem Update laden sich jetzt auch `macro.py` und `econ.py` selbst neu (kein „Reboot app“ nötig).

## Neu in v5.20 (Deutsch) — FX-Pairs-Liste in voller Höhe

**Dateien:** `app.py`, alle übrigen Module nur Versionsnummer, `pulse_chart/index.html` (Meta 5.20), `CODEMAP.md`,
`CLAUDE.md`, `README_1.md`.

* **Forex & News → Forex Market:** Die FX-Pairs-Karte rechts ist jetzt genau so hoch wie die Chart-Karte links und
  endet bündig mit ihr — keine leere schwarze Fläche mehr. Die Liste (20 Paare: Majors, Crosses, Exotics, Metalle,
  Macro) scrollt innerhalb der Karte; vorher war sie fest auf 430 px begrenzt.

## Neu in v5.19 (Deutsch) — Updates ohne „Reboot app“

**Dateien:** `app.py`, `backend.py`, alle übrigen Module nur Versionsnummer, `pulse_chart/index.html` (Meta 5.19),
`CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* **Problem:** Nach einem GitHub-Update lädt Streamlit Cloud nur `app.py` neu; `mock_data`, `engine`, `chart` und
  `backend` bleiben in der alten Version im Speicher → „File versions do not match“, bis man „Reboot app“ klickt (auf
  dem iPad oft nicht erreichbar).
* **Lösung:** Erkennt die App unterschiedliche Versionen, lädt sie die veralteten Module selbst neu (einmal pro
  Server, mit Sperre gegen gleichzeitiges Laden). Vorher werden ungespeicherte Daten gesichert.
* **Sicher für Bots und Konten:** `backend` behält beim Neu-Laden seinen Laufzeit-Zustand — Datenspeicher, Sperren,
  Hintergrund-Monitor (kein zweiter Monitor, also keine doppelten Trades), Einmal-Codes, Posteingang, letzte
  Aufträge, Broker-Verbindung.
* Getestet: Update simuliert (App neue Version, Module alt im Speicher) → Module laden sich selbst neu, Versionen
  stimmen, gespeicherte Daten bleiben erhalten. „Reboot app“ ist nur noch nötig, wenn eine Datei fehlt oder einen
  Fehler hat.

## Neu in v5.18 (Deutsch) — Forex & News mit 3–4 Top-Meldungen · Short-Interest-Auswahl ohne Tastatur · Zitat-Badges

**Dateien:** `app.py`, `mock_data.py` (News), `chart.py` (Tastatur-Sperre), `engine.py`, `backend.py`, `macro.py`,
`worker.py`, `broker.py` (nur Versionsnummer), `pulse_chart/index.html` (nur `<meta name="pulse-ui">` = 5.18),
`CODEMAP.md`, `CLAUDE.md`, `README_1.md`.

* **Forex & News – Top-Meldungen links:** statt einer großen Meldung jetzt 3–4 große Karten untereinander (die erste
  mit großem Bild und „Top story“). Ausgewählt werden echte Schlagzeilen der letzten 36 Stunden nach Marktrelevanz
  (Fed / Zinsen / Inflation, NVIDIA / KI, Rekorde, Öl / Gold / OPEC, Lira …), möglichst aus verschiedenen Bereichen.
  Neue News-Kategorie **Markets** (Wall Street, Big Tech / KI) liefert dafür auch Aktien- und KI-Meldungen.
  Erfundene Meldungen gibt es weiterhin nicht — ohne Quelle bleibt der Hinweis „No data“.
* **Forex & News – rechte Liste in voller Höhe:** Die laufenden Meldungen füllen die rechte Karte bis zum unteren Rand
  der linken Spalte und scrollen darin; die Liste zeigt jetzt bis zu 30 Meldungen statt 8.
* **Long Term – Short Interest:** Das Auswahlfeld (z. B. „SPY — SPDR S&P 500 ETF“) ist jetzt ein reines Klick-Menü —
  readonly, `inputmode="none"`, `pointer-events: none`, keine Tastatur auf dem iPad (`chart.NOKBD_KEYS`).
* **Long Term – Zitat-Karte:** Liquor, Ladies und Leverage leuchten alle drei im gleichen Gelb.

## Neu in v5.17 (Deutsch) — Fear & Greed mit voller Skala · drei Buffett-Zitate im Reiter Long Term

**Dateien:** `app.py`, `mock_data.py` (Zitate), `chart.py`, `engine.py`, `backend.py`, `macro.py`, `worker.py`,
`broker.py` (nur Versionsnummer), `pulse_chart/index.html` (nur `<meta name="pulse-ui">` = 5.17), `CODEMAP.md`,
`CLAUDE.md`, `README_1.md`.

* **Fear-&-Greed-Tacho:** Alle Skalenwerte sind sichtbar — die 50 oben und die 100 rechts waren abgeschnitten. Der
  Tacho behält Größe und Optik; nur der Rand um die Grafik ist größer (die Grafik wird dafür etwas höher). Gilt für
  jeden Tacho mit Skala.
* **Zweites Zitat unter „History“:** „Rule No. 1: Never lose money. Rule No. 2: Never forget Rule No. 1.“ — gleiche Box
  wie unter dem Tacho (gelbe Akzentlinie, kursiv). Beide Karten sind jetzt gleich hoch, die zwei Zitate stehen genau auf
  derselben Höhe.
* **Drittes Zitat unter Short Interest:** eigene Karte mit gelber Kante und Akzentlinie, großem Anführungszeichen und
  den Schlagworten Liquor · Ladies · **Leverage** (hervorgehoben): „My partner Charlie says there is only three ways a
  smart person can go broke: liquor, ladies and leverage.“ — Warren Buffett, dazu seine Pointe aus dem CNBC-Interview
  2018. Die Karte schließt die rechte Spalte ab und endet auf gleicher Höhe wie die VIX-Karte links.
* **Korrektur VIX-Karte (v5.16):** Die Glas-Optik nutzte CSS-Variablen, die die App nicht definiert — der Hintergrund
  und die Kante griffen deshalb nicht. Jetzt mit festen Farben als Ersatz.

## Neu in v5.16 (Deutsch) — Dropdowns ohne Tastatur · Short Interest 2021–2026 lückenlos · Jahres-Drill-down · VIX

**Dateien:** `app.py`, `chart.py`, `engine.py`, `mock_data.py`, `backend.py`, `macro.py`, `worker.py`, `broker.py`
(bei den letzten vier nur die Versionsnummer), `pulse_chart/index.html` (nur `<meta name="pulse-ui">` = 5.16),
`CLAUDE.md`, `CODEMAP.md`, `README_1.md`. Backtest Lab unverändert.

### Tastatur: gesperrt nur bei den Markets-Filtern, sonst normal tippen
* **Ohne Tastatur** (reines Klick-Verhalten): die Filter-Dropdowns im Markets-Bereich — Top Movers „All markets“,
  „All sizes“, „Any volume“ — und „Candle interval“ am Chart. Das innere Eingabefeld ist `readonly`,
  `inputmode="none"` und `pointer-events: none` (kein Textcursor); ein Tipp irgendwo aufs Feld öffnet die Liste.
* **Mit Tastatur** wie gewohnt: alle anderen Auswahl- und Suchfelder — „Company“ im Positionsrechner (neue Ticker
  eintippen), „Symbol“ bei Short Interest, Symbol- / Asset-Suche, Zahlen- und Textfelder.
* Weitere Felder sperren: ihren Streamlit-key in `chart.NOKBD_KEYS` eintragen.
* Hintergrund: Neuere Streamlit-Versionen bauen `st.selectbox` als React-Aria-Combobox statt BaseWeb-Select; die
  Sperre aus v5.12 suchte nur `[data-baseweb="select"]` und griff deshalb nicht mehr (darum ging die Tastatur auf).
  Die neue Sperre findet die Felder über die Klasse `st-key-<key>`.
* Getestet mit Streamlit 1.68 und Touch-Emulation: Markets-Filter öffnen die Liste ohne Fokus auf ein tippbares Feld,
  die Auswahl funktioniert; in „Company“ und „Symbol“ lässt sich tippen.

### Short Interest: 2021–2026 ohne leere Jahre
* Freie Quellen liefern oft nur die letzten 1–2 Stichtage. Fehlende Termine werden jetzt **geschätzt und heller
  gezeichnet** (in der Jahresansicht schraffiert, Tooltip „≈ estimate“). Echte FINRA-Termine ersetzen die Schätzung
  immer; gespeichert werden nur echte Werte, die Kennzahlen-Kacheln zeigen nur echte Stichtage.
* **SPY, QQQ, IWM, DIA, NVDA, AAPL, MSFT, TSLA, META, AMZN:** Basis-Verlauf `SI_BASE` (mock_data.py) mit der ungefähren
  Short-Quote je Stützmonat (z. B. Absicherung 2022, Zoll-Schock April 2025). Die Schwankung von Termin zu Termin kommt
  aus dem echten Volumen, das Niveau wird auf den neuesten echten Stichtag skaliert → nahtloser Übergang.
* **Andere Ticker:** Schätzung aus historischem Volumen und Aktienzahl, ebenfalls auf den echten Wert skaliert.
* **Wichtig:** Das sind Modellwerte, keine FINRA-Historie — gut für Verlauf und Größenordnung, nicht für exakte Zahlen
  einzelner Termine.
* **Split-Bereinigung:** FINRA meldet Stückzahlen wie damals; vor einem Split (z. B. NVDA 10:1 im Juni 2024) werden sie
  in heutige Einheiten umgerechnet, damit Dollarwert und % of float stimmen. Fehlt die Aktienzahl aus der Zeit, nimmt
  „% of float“ die nächste bekannte (≈ markiert).

### Drill-down: Klick auf die Jahreszahl
* Die blauen Jahreszahlen unter dem Short-Interest-Chart sind anklickbar → das Jahr mit allen **24 FINRA-Stichtagen**
  (Monate Jan–Dec, darunter Q1–Q4), für alle drei Tabs. ‹ / › wechselt das Jahr, „← Back to year overview“ führt zur
  Übersicht 2021–2026 zurück.

### VIX-Modul unter dem Halbleiter-Chart (Long Term)
* Großer VIX-Wert, Veränderung (▼ / ▲ in % und Punkten) und Einordnung: unter 15 calm, 15–20 normal, 20–30 elevated,
  über 30 high fear.
* Zeitrahmen **1D · 5D · 1M · 6M · YTD · 1Y · 5Y · Max** (englisch wie die übrige Oberfläche) — Wechsel ohne Neuladen,
  die Auswahl bleibt gespeichert. Linie rot bei Minus, blau bei Plus; 1D zeigt den Vortagesschluss gestrichelt.
* Darunter Open, High, Low, Prev. close, 52-wk high, 52-wk low. Daten: Yahoo `^VIX` (5-Minuten-, Stunden-, Tageskerzen).
* Dunkle Glas-Karte mit 1px-Kante. Linke Spalte (Halbleiter + VIX) und rechte Spalte (Short Interest) enden auf
  gleicher Höhe.

## Neu in Backtest Lab v1.3 (Deutsch) — Trade-Chart

**Dateien:** `backtest_app.py`, `btlab/chartdata.py` (neu), `btlab/assets/` (neu: `trade_chart.html`,
`lightweight-charts.standalone.production.js`, `LIGHTWEIGHT_CHARTS_LICENSE`), `btlab/exits.py`, `btlab/__init__.py`,
`CLAUDE.md`, `CODEMAP.md`, `README_1.md`. Den Ordner `btlab/assets/` bitte komplett hochladen.

* **Neuer erster Tab „Trade chart“** in jedem Lauf: Symbol wählen (sortiert nach Anzahl Trades) und man sieht
  Kerzen, Volumen, die Indikatoren der Strategie und jeden Kauf / Verkauf.
  * Indikatoren je Strategie: Donchian-Kanäle (Einstieg, Ausstieg, Trend) · Ichimoku mit Tenkan, Kijun und farbiger
    Wolke · Poluri-Kanal mit EMA und ATR-Panel · WaveTrend-Panel mit Kreuzungspunkten und Hüllkurve · Divergenz mit
    RSI-Panel und eingezeichneter Divergenzlinie · Flagge mit Fahnenstange, Flaggenbox und Volumen-Schwelle ·
    Pattern breakout mit EMA21 / EMA50.
  * Filter: eingeschaltete Filter erscheinen als Linie (z. B. SMA der Aktie) oder Panel (ATR-Regime) und als
    **Filterstreifen**: grün = Einstieg erlaubt, rot = blockiert (Tooltip nennt den Filter).
  * Jeder Trade als grüne / rote Box von Einstieg bis Ausstieg, mit Anfangsstop (rot gestrichelt), Zielen (grün
    gestrichelt) und dem **Stop-Verlauf Tag für Tag** (gelbe Stufen). Graue Punkte = Signale, die nicht gehandelt
    wurden (Filter oder übersprungen).
  * ◀ ▶ springt von Trade zu Trade (auch Pfeiltasten), die Karte darunter zeigt Einstieg, Ausstieg, Gründe, R und %.
    Tooltip mit Kursen, Indikatorwerten, Marktlage und Filterstatus.
* Alles wird mit demselben Code wie der Lauf neu berechnet und mit dem Trade-Log abgeglichen. Nur der
  Entwicklungszeitraum wird gezeigt — der Hold-out bleibt verschlossen.
* Chart-Bibliothek: TradingView Lightweight Charts v5.3 (Apache 2.0) liegt im Repo, kein CDN nötig.

## Neu in Backtest Lab v1.2 (Deutsch) — Konto wie der Pulse-Bot, Drawdown-Kontrolle, Fehlerkorrekturen

**Dateien:** `backtest_app.py`, `btlab/` (`__init__`, `config`, `metrics`, `sim`, `regime`), `CLAUDE.md`, `CODEMAP.md`,
`README_1.md`. Pulse selbst ist unverändert.

* **Portfolio-Modell wählbar** (*Position size and costs → Portfolio model*):
  * *Equal split* (bisher): Das Kapital wird auf die offenen Signale verteilt — ist nur eine Position offen, steckt das
    ganze Konto darin. Daher die großen Drawdowns.
  * *Risk-based like the Pulse bot* (neu): jede Position riskiert X % des Kontos bis zum Stop, höchstens Y % pro
    Position und Z % insgesamt, der Rest bleibt Cash. Drawdown und Rendite entsprechen dann dem echten Bot.
* **Drawdown-Kontrolle** (nur im risikobasierten Modell, nach Grossman & Zhou): Liegt das Konto unter seinem Hoch,
  werden neue Positionen kleiner — bei der Hälfte des erlaubten Drawdowns halb so groß, nie kleiner als die Mindestgröße.
* **Neuer Vorschlag:** Verdient eine Seite nur in ruhigen Phasen und verliert bei erhöhter Volatilität, schlägt die App
  „nur unter VIX 20 / Krypto-Volatilität 50 %“ vor.
* **Eine Änderung zählt richtig:** Wer einen Filter oder Exit einschaltet und dabei dessen Zahl einstellt, macht eine
  Änderung, nicht zwei.
* **Korrekturen:** Startseite stürzte bei vorhandenen Läufen ab; Änderungen nur am Zeitraum oder Universum bekommen
  kein better/worse mehr („not comparable“); Warnung, wenn genau diese Einstellung schon gelaufen ist; Warnung, wenn die
  Läufe nur auf dem Streamlit-Server liegen (dann `[pulse_store]` in die Secrets).

## Neu in Backtest Lab v1.1 (Deutsch) — Poluri-Strategie, freie Zahlen, VIX-Filter, alle Exit-Methoden

**Dateien:** `backtest_app.py`, Ordner `btlab/` (geändert: `__init__`, `config`, `exits`, `filters`, `strategies`,
`sim`, `checks`, `regime`, `cli`), `CLAUDE.md`, `CODEMAP.md`, `README_1.md`. Pulse selbst ist unverändert.

* **Neue Strategie „Donchian breakout · ATR regime (Poluri)“** nach dem Paper: Schlusskurs über dem 55-Tage-Hoch (Short:
  unter dem Tief), nur mit dem EMA200-Trend und nur solange die ATR(14) mindestens so hoch ist wie ihr 50-Tage-Schnitt.
  Stop 2 × ATR ab Einstieg, Trailing-Stop Schlusskurs − 2,5 × ATR, bei Gegensignal wird gedreht. Alle Zahlen
  einstellbar (EMA und ATR-Filter mit 0 abschaltbar). Einziger Unterschied zum Paper: Einstieg am nächsten Open statt am
  Signal-Schlusskurs (strenger). Test BTC 10 Jahre: 53 Trades, PF 3,39 — die eigene Nachbildung kam auf 59 / 3,5.
* **Freie Zahlen-Eingaben** statt fester Stufen für alle Parameter, Filter-Schwellen, Exits, Positionsgröße und
  Kosten. Ein Feld erscheint nur, wenn es wirkt (z. B. VIX-Schwellen nur bei eingeschaltetem VIX-Filter).
* **VIX-Filter:** Niveau (unter / über / zwischen eigenen Schwellen), VIX im Verhältnis zu seinem Durchschnitt
  (Angst-Spitze / Beruhigung), Perzentil-Rang, Terminstruktur VIX ÷ VIX3M (Contango / Backwardation), Panik-Filter
  mit eigenen Zahlen, Positionsgröße nach Ziel-VIX. Bei Krypto gilt die 30-Tage-Volatilität.
* **Weitere Filter:** Trendfilter mit eigener SMA-Länge, Band und Bestätigungstagen; Aktie über eigener SMA oder EMA;
  ATR-Regime der Aktie (der Poluri-Filter für jede Strategie); Marktbreite, Seitwärts- und Gap-Filter mit eigenen
  Schwellen.
* **Exit-Methoden:** Stop als ATR-Vielfaches, Prozent oder Swing-Tief; Ziel als R, ATR, Prozent oder Teilverkauf
  (TP1 mit eigenem Anteil, dann TP2 oder Trailing); Trailing als Chandelier, Schlusskurs − k × ATR, Prozent, SuperTrend,
  Parabolic SAR, Gleitender Durchschnitt (Schluss darunter → Ausstieg am nächsten Open) oder Donchian-Kanal; Trailing
  ab Einstieg, ab X R oder ab TP1; Break-even nach X R oder nach TP1; Zeitstopp; Ausstieg/Drehen bei Gegensignal.
* **Neuer Vorschlag:** Waren viele Verlust-Trades vorher ≥ 1 R im Plus, schlägt die App „Break-even nach 1 R“ vor.
* **Prüfungen:** jede Exit-Methode wurde mit abgeschnittenen Kursen getestet (identische Ausstiege), die neuen Filter
  laufen durch den Lookahead-Test. Fehlen Daten für einen Filter (z. B. VIX3M), zeigt die App eine Warnung.
* Mehr Stellschrauben heißen mehr Versuche: Die Deflated Sharpe Ratio zählt jeden Lauf, der Hold-out bleibt
  verschlossen — eine Änderung pro Lauf bleibt die Regel.

## Neu: Backtest Lab v1.0 (Deutsch) — eine eigene App für alle Strategien

**Dateien:** neu hochladen — `backtest_app.py` und den ganzen Ordner `btlab/` (13 Dateien); geändert:
`requirements.txt` (+ `lxml` für die Indexlisten von Wikipedia), `.gitignore`, `tools/codemap.py`, `CODEMAP.md`,
`CLAUDE.md`, `README.md`. Die Pulse-App selbst (`app.py` usw.) ist unverändert.

### Einrichten (einmalig)
1. Dateien hochladen (GitHub-Webseite → *Add file → Upload files*; den Ordner `btlab` als Ganzes hineinziehen).
2. share.streamlit.io → **Create app** → Repo `Lightdelta433/SwingTrade`, Branch `main`, *Main file path*
   `backtest_app.py`, eigene URL (z. B. `pulse-backtest`).
3. *Advanced settings → Secrets*: den Block `[pulse_store]` aus den Secrets der Pulse-App kopieren (repo, token,
   branch). Die Läufe werden dann im privaten Daten-Repo unter `btlab/` gespeichert — Pulse nutzt `pulse/`, nichts
   überschneidet sich. Ohne `[pulse_store]` speichert die App nur lokal (geht bei jedem Neustart verloren).
4. Zugang schützen: in den App-Einstellungen *Sharing → Only specific people*, oder ein Passwort in den Secrets:
   `[btlab]` mit `password_sha256 = "<SHA-256 des Passworts>"`.
5. Damit Claude die Läufe in neuen Chats lesen kann: der Claude-GitHub-App Zugriff auf das private Daten-Repo geben
   (github.com → Settings → Applications → Installed GitHub Apps → Claude → Configure → Repository access).

### So arbeitest du damit
1. Strategie, Universum, Lookback (Standard 5 Jahre; 1 / 2 / 3 / 5 / 7 / 10) und Hold-out (Standard: letzte 20 %)
   wählen → **Baseline** laufen lassen.
2. Trade-Logs (Long und Short getrennt) und Regime-Analyse lesen: Wo entstehen die Verluste?
3. Der angezeigte Lauf ist automatisch Ausgangspunkt des nächsten. **Genau eine** Einstellung ändern (ein Filter oder
   eine Exit-Regel) — „Run backtest“ ist erst dann aktiv (mehr Änderungen nur mit „Run anyway“, dann „not comparable“).
4. Die App zeigt die Differenz zu jedem Wert und ein Urteil: *better* (Sharpe +0,05, PF höher, Max DD höchstens
   2 Punkte schlechter), *worse* oder *mixed*. Vorschläge aus der Regime-Analyse übernimmt ein Klick als nächsten Lauf.
5. Den **Hold-out-Test** nur für einen echten Kandidaten öffnen — jede Öffnung wird protokolliert.

### Was ausgegeben wird
* **Universen:** S&P 500 und Nasdaq-100 mit historischer Zusammensetzung (Point-in-Time aus den Änderungslisten von
  Wikipedia: eine Aktie zählt nur an Tagen, an denen sie im Index war), Russell 2000 (aktuelle iShares-IWM-Liste),
  Pulse 175, Bitcoin, Krypto, eigene Ticker. Jede Auswertung nennt Quelle und Survivorship-Bias.
* **Kennzahlen** für alle Trades, Long und Short getrennt: Total Return, CAGR, Max Drawdown, Sharpe, Sortino, Win Rate,
  Profit Factor, Ø Haltedauer, Anzahl Trades (dazu Ø R und G/V in $) — plus *Deflated Sharpe Ratio*: die
  Wahrscheinlichkeit, dass der Sharpe echt ist, nach der Zahl der Versuche mit dieser Strategie auf diesem Universum.
* **Trade-Logs** Long und Short getrennt: Ticker, Einstieg (Datum, Uhrzeit, Kurs, Grund), Ausstieg (Datum, Uhrzeit,
  Kurs, Grund), G/V, R, MAE/MFE und das Regime jedes Trades; CSV-Download.
* **Regime-Analyse** (erst nach den Kennzahlen): Bull/Bear — „am Signaltag bekannt“ (Index vs. SMA200, als Filter
  nutzbar) und „ex post“ (Tief ≥ 15 % unter Hoch, nur Analyse) —, Volatilität (VIX 20 / 30), Marktbreite,
  Seitwärtsmarkt (Efficiency Ratio), Aktie vs. eigene SMA200, Eröffnungs-Gaps, Gaps durch den Stop, Verzögerung der
  SMA200 in jeder Bärenphase. Vorschläge zur Verlustminderung — jeder genau eine Änderung.
* **Filter** (je ein Klick): Trendfilter Long / Short (SMA200, mit Band gegen Hin-und-Her), Volatilität, Panik-Phase,
  Marktbreite, Seitwärtsfilter, Gap-Filter, Aktien-Trend; **Exits**: Stop (ATR / %), Ziel (R / keins), Trailing
  (ATR / keins), Zeitstopp; Positionsgröße kleiner bei hohem VIX.

### Schutz gegen Lookahead und Overfitting
* Entscheidung am Schlusskurs des Signaltags nur mit Daten bis dahin, Einstieg zum nächsten Open; Stop vor Ziel im
  selben Balken; öffnet der Kurs jenseits des Stops, wird zum Open ausgeführt (Gap).
* Jeder Lauf rechnet Signale und Regime-Filter mit abgeschnittenen Daten nach — sie müssen identisch bleiben — und
  prüft Ausführung, Datenqualität und Stichprobengröße. Die Ergebnisse stehen als Häkchen über den Kennzahlen.
* **Hold-out versiegelt:** Trades des Entwicklungszeitraums werden spätestens an dessen letztem Tag zum Schlusskurs
  geschlossen; Kurve, Regime-Tabellen und Signalzahlen nutzen nur Entwicklungsdaten. Die Hold-out-Ergebnisse liegen
  getrennt in `holdout.json.gz` und erscheinen erst nach dem Öffnen.
* Eine Änderung pro Lauf; die Deflated Sharpe Ratio rechnet alle Versuche mit ein.

### Speicher (für Claude)
`btlab/LAB_NOTES.md` (Übersicht: jede Änderung mit ihrer Wirkung auf Sharpe, PF, Max DD, CAGR), `btlab/ledger.csv`
(ein Lauf pro Zeile), `btlab/runs/<run_id>/` mit `run.json` (Einstellungen, Kennzahlen, Regime, Vorschläge, Prüfungen),
`trades_long.csv`, `trades_short.csv`, `equity.csv` und `holdout.json.gz`. In einem neuen Chat genügt: „Lies
btlab/LAB_NOTES.md und analysiere Lauf …“. Gerechnet wird in der App; Claude kann zusätzlich per
`python -m btlab.cli run --parent <run_id> --set filters.vol=calm --github <owner>/<daten-repo> --yahoo` rechnen,
wenn Yahoo in seiner Umgebung erreichbar ist.

### Grenzen
* Pattern breakout ist langsam (≈ 4–5 s pro Aktie): in der Cloud-App nur für kleine Universen sinnvoll. Divergence
  ≈ 1 s pro Aktie (Pulse 175 ≈ 2 Minuten).
* Yahoo hat keine Kurse delisteter Aktien — auch mit Point-in-Time-Liste sind S&P-500- und Nasdaq-Ergebnisse etwas zu
  gut (fehlende Ticker werden im Lauf gezählt). Russell 2000 nur mit heutiger Liste.
* Tageskerzen: Wann im Tag Stop oder Ziel erreicht wurde, ist unbekannt — die App nimmt den Stop zuerst (vorsichtig).
* Kosten Standard 0,10 % Gebühr + 0,05 % Slippage je Seite (einstellbar).

## Neu in v5.15 (Deutsch) — Ichimoku-Bot fest auf Kumo breakout

**Dateien:** hochladen — `app.py`, `backend.py`, `engine.py`, `chart.py`, `mock_data.py`, `macro.py`, `worker.py`,
`broker.py`, `pulse_chart/index.html`, `CLAUDE.md` und `CODEMAP.md` — dann *Reboot app*. `pulse_macro/index.html` (5.9)
und `pulse_list/index.html` (5.3) sind unverändert. Keine neuen Secrets, keine neuen Pakete.

### Was sich ändert
* **Der Ichimoku-Bot handelt immer als Kumo breakout:** Einstieg, wenn der Tagesschluss die Wolke verlässt
  (Bitcoin-Einstellung 10 / 30 / 60), der Stop folgt der Kijun; Long und Short. Der gestaffelte Einstieg (⅓ in der
  Wolke, ⅔ beim Ausbruch) und die automatische Stufen-Wahl sind weg — im Backtest senkte die automatische Wahl den
  Profit-Faktor bei Bitcoin von 3,2 auf 2,0. Der Kijun-Bounce bleibt als zweiter Einstieg (Teil der Strategie).
* Bestehende Ichimoku-Bots werden automatisch umgestellt. Eine noch offene gestaffelte Position wird mit der alten
  Stufen-Logik zu Ende geführt, bis sie geschlossen ist.
* Die Bot-Liste zeigt „Kumo breakout · 10/30/60 (fixed)“, das Formular erklärt die feste Regel.

### 7-Jahres-Backtest ohne Limits (27.11.2019 – 25.11.2026)
* Jedes Signal ein Trade, keine Positionszahl, kein Budget, 10.000 $ je Trade, Gebühren 0,1 % je Seite, Ausstiege nach
  v5.14. Die Liste aller Käufe und Verkäufe (Datum, Kurs, Wert, Gewinn/Verlust, Ausstiegsgrund) liegt als Claude-Sheet
  vor (Link im Chat). Profit-Faktor: Ichimoku BTC 3,49 (davon Kumo breakout 5,54, Kijun-Bounce 1,99),
  Double Donchian 1,90, WaveTrend 1,87, Flagge 1,83, Pattern breakout 1,23, Divergence 0,95 (Long 1,25, Short 0,67),
  Pairs 0,90, Rotation 3,43.

## Neu in v5.14 (Deutsch) — Bots nach dem Backtest: kein 15-Tage-Limit, keine Positionszahl, bessere Pairs

**Dateien:** hochladen — `app.py`, `backend.py`, `engine.py`, `chart.py`, `mock_data.py`, `macro.py`, `worker.py`,
`broker.py`, `pulse_chart/index.html`, `CLAUDE.md` und `CODEMAP.md` — dann *Reboot app*. `pulse_macro/index.html` (5.9)
und `pulse_list/index.html` (5.3) sind unverändert. Keine neuen Secrets, keine neuen Pakete.

Grundlage ist der Backtest aller Short-Term-Strategien mit echten Yahoo-Tageskerzen 2006–11/2026 (175 US-Aktien,
ETFs, Rohstoffe, Bitcoin, UCITS-ETFs; Gebühren 0,1 % je Seite). Alle Tabellen stehen im Branch `backtest-lab`
unter `lab/results/TABELLEN.md`.

### Was sich ändert
* **Kein 15-Tage-Limit mehr.** Positionen enden nur noch an Stop, Zielen oder Trailing-Stop. Das gilt sofort auch für
  offene Positionen. Im Backtest verschenkte das Limit den größten Teil des Gewinns (Flagge: Profit-Faktor 1,24 →
  1,98 ohne Limit; 78 % der Flaggen-Trades endeten vorher durch Zeitablauf).
* **Keine feste Positionsanzahl mehr.** Der Bot nimmt jedes gültige Signal, solange der Strategie-Anteil („Max. size
  of strategy“) Platz hat. Jede Position riskiert höchstens 1 % des Kontos bis zum Stop und ist höchstens **10 %** des
  Kontos groß (getestet: 5 %, 10 %, 20 %, ohne Deckel — 10 % war am besten). Depot-Backtest alt → neu:
  Pattern breakout +1,1 % → +7,3 % pro Jahr, Double Donchian +2,4 % → +7,2 %, Flagge +0,1 % → +2,9 %.
* **Pattern breakout nur Long und nur bei passendem Markt:** gekauft wird nur, wenn SPY und QQQ über ihrer
  50-Tage-EMA liegen. Die Auswahl „Direction“ und der Haken für den Markt-Filter sind weg; bestehende Bots werden
  automatisch umgestellt. Die 15-Minuten-Bestätigung bleibt wählbar.
* **Ichimoku-Bot nur noch Bitcoin.** Gold, Silber und Öl brachten im Backtest kaum etwas (Gold PF 1,18, Silber 1,02);
  Bitcoin PF 3,2. Die Ichimoku-Tafel zeigt weiter alle vier Märkte. Weil der Bot nur eine Position hat, gilt für ihn
  der 10-%-Deckel nicht — die Größe bestimmt das 1-%-Risiko.
* **Pairs trading:** Einstieg erst bei |z| ≥ 2,5 (vorher 2,0) und z-Fenster 120 Tage (vorher 60). Walk-forward
  2008–2026 mit der monatlichen Paarsuche wie im Bot: Profit-Faktor 1,04 → 1,33, seit 2015 0,86 → 1,21. Keine feste
  Paar-Anzahl mehr: jedes Paar bekommt ⅓ des Strategie-Anteils, ein neues Paar öffnet, solange der Anteil Platz hat.
  Gespeicherte Pair-Lab-Werte mit den alten Standardwerten (60 / 2,0) werden einmal auf 120 / 2,5 gehoben, eigene
  Werte bleiben. Bestehende Pairs-Bots werden umgestellt, sobald sie kein Paar mehr offen haben. Getestet und **nicht**
  übernommen: ein zusätzliches „Prüfjahr“ bei der Paarauswahl (verschlechterte das Ergebnis auf PF 1,00).

### Wichtig
* **WaveTrend + NW und Divergence verlieren auch mit den neuen Regeln** (Depot −0,6 % bzw. −9,7 % pro Jahr). Ohne
  Positionslimit kann ein Divergence-Bot fast das ganze Konto in Verlust-Trades binden — diese Bots besser ausschalten.

## Neu in v5.13 (Deutsch) — Long Term: Halbleiter-Gewinne vs. Kurs · Short Interest Overview

**Dateien:** hochladen — `app.py`, `backend.py`, `chart.py`, `engine.py`, `mock_data.py`, `macro.py`, `worker.py`,
`broker.py` und `pulse_chart/index.html` — dann *Reboot app*. `pulse_macro/index.html` (5.9) und
`pulse_list/index.html` (5.3) sind unverändert. Keine neuen Secrets, keine neuen Pakete.

Im Reiter **Long Term** steht direkt unter Fear & Greed eine neue Reihe mit zwei Karten nebeneinander (auf dem Handy
untereinander).

### Links: S&P 500 Semiconductors — Stock Price vs. Forward Earnings (YoY % Change)
* Zwei Linien seit Januar 2005: **Forward EPS** (Veränderung des gewichteten 12-Monats-Konsens zum Vorjahr; im dunklen
  Design hell, im hellen Design dunkelblau) und **Stock price** (hellblau). Graue Flächen = Rezessionen
  (Dez. 2007 – Juni 2009, Feb. – Apr. 2020). Skala −100 % bis +200 % wie im Original; die Spitze 2010 (+953 %) läuft
  oben hinaus und ist beschriftet. Endwerte stehen rechts an den Linien (+160,0 % / +12,2 %).
* Maus oder Finger auf die Grafik: Datum, Forward EPS und Kurs an dieser Stelle.
* Umschalter **Price: live ^SOX / Price: source chart**: die Kurslinie entweder live (PHLX-Halbleiterindex von Yahoo,
  wöchentlich, bis heute) oder genau wie im Quell-Chart. Die Wahl merkt sich der Browser.
* Fußzeile mit der Quelle: *Source: Ritholtz Wealth Management, data via Bloomberg Finance L.P., original idea from
  Yardeni Research*.
* **Ehrlich zu den Daten:** Die Historie der Forward-EPS-Konsensschätzungen gibt es in keiner freien Quelle (nur
  Bloomberg, FactSet, I/B/E/S). Deshalb sind die Forward-EPS-Werte Monat für Monat aus dem Chart gelesen
  (≈ ±3–5 Prozentpunkte, Stand 12.11.2026) und ändern sich erst mit einem App-Update. Yahoo hat keinen
  S&P-500-Halbleiterindex; die Live-Kurslinie nimmt deshalb den sehr ähnlichen PHLX Semiconductor Index (^SOX).

### Rechts: Short Interest Overview (QQQ, andere ETFs und Aktien)
* Auswahl (nur Klick): QQQ, SPY, IWM, DIA, SMH, SOXX, XLK, ARKK, dazu die Aktien und ETFs aus deiner Watchlist und das
  gerade geöffnete Symbol. Die Wahl bleibt im Konto gespeichert.
* Kennzahlen wie bei MarketBeat: aktuelles Short Interest (mit Änderung zum letzten Bericht), Dollarwert, Days to cover,
  % des Floats, letzter Stichtag, heutiges Volumen im Vergleich zum Durchschnitt.
* Drei Tabs ohne Neuladen: **Short Interest Chart** (Dollarwert), **Days to Cover Chart**, **Short Percent of Float
  Chart**. Ein Balken je Stichtag (zweimal im Monat) seit 2021, Achse mit Quartalen (Q1–Q4) und Jahren, Skala passt sich
  an. Der letzte Wert ist hervorgehoben: Punkt, Wert oben (z. B. $57B, 1.91, 12.22%) und Datum unten (z. B. Oct 30).
  Den zuletzt gewählten Tab merkt sich der Browser.
* **Quelle:** FINRA Consolidated Short Interest (offizielle Meldungen aller Broker, börsennotierte Werte und OTC,
  zweimal im Monat, ungefähr 7 Handelstage nach dem Stichtag veröffentlicht; frei, ohne Schlüssel). Dollarwert = Short-
  Aktien × Schlusskurs am Stichtag (Yahoo). Antwortet FINRA nicht, nimmt die App die letzten zwei Meldungen von Yahoo
  bzw. den gespeicherten Verlauf.
* **% of float:** Short-Aktien ÷ Float (bei ETFs: Aktien im Umlauf) aus derselben Zeit. Yahoo liefert für ETFs keinen
  Verlauf der Aktienzahl — die App merkt sich deshalb jeden Tag die aktuelle Zahl (mit `[pulse_store]` dauerhaft).
  Balken erscheinen nur dort, wo eine passende Zahl bekannt ist; die Ansicht füllt sich mit der Zeit (so ist es auch bei
  MarketBeat, dort beginnt sie 2025).
* Der Short-Interest-Verlauf wird pro Symbol gespeichert (Speicher „shortint“) und steht auch dann bereit, wenn FINRA
  einmal nicht erreichbar ist. Testdaten werden nie gespeichert.

*Getestet mit Testdaten; beide Grafiken zusätzlich in einem echten Chromium (Tabs, Umschalter, Hover, 620 px und
380 px Breite). Kein Internet in meiner Testumgebung — die FINRA- und Yahoo-Abrufe sind gegen nachgebaute Antworten
getestet, nicht live.*

## Neu in v5.12 (Deutsch) — einfaches Bot-Formular · Auswahlmenüs nur per Klick · dauerhaft speichern

**Dateien:** hochladen — `app.py`, `backend.py`, `chart.py`, `engine.py`, `mock_data.py`, `macro.py`, `worker.py`,
`broker.py` und `pulse_chart/index.html` — dann *Reboot app*. `pulse_macro/index.html` (5.9) und
`pulse_list/index.html` (5.3) sind unverändert. Keine neuen Secrets, keine neuen Pakete. Läuft der Worker auf dem
VPS, dort dieselben Dateien austauschen und `pulse-worker` neu starten.

### Bot-Formular (Short Term → Bots → ➕ New bot)
* Es bleiben nur **Strategy** und **Max. size of strategy (%)** (vorher „Max. size of one position“) — eine
  Klick-Liste von 5 bis 100 %. Darunter stehen immer der kurze Beschreibungstext und die Regel-Karten 1–5 der
  gewählten Strategie.
* **Weg:** Bot name (wird automatisch vergeben, z. B. „Pattern breakout bot“, „Pattern breakout bot 2“), Risk per
  trade, Max. open positions, Trailing stop, Max. holding time, Minimum reward / risk und Where it looks. Das setzt
  der Bot selbst: ganzer Markt (Ichimoku: Gold, Silber, Öl, Bitcoin), bis zu 5 Positionen, höchstens 1 % des Kontos
  Risiko pro Trade bis zum Stop, Ausstieg nach den Regeln der Strategie (40 % bei TP1, Rest bei TP2 oder per
  2 × ATR-Trailing-Stop, spätestens nach 15 Tagen; Double Donchian und Ichimoku nur an ihrem Trailing-Stop).
* **So rechnet „Max. size of strategy“:** 40 % bei 100.000 $ Konto → der Bot hat nie mehr als 40.000 $ in dieser
  Strategie, verteilt auf bis zu 5 Positionen (je höchstens 8.000 $). Ist das Budget voll, kauft er nichts mehr
  („strategy size reached“), bis eine Position schließt. Bestehende Bots behalten ihr Verhalten
  (alte Positionsgröße × Positionszahl, höchstens 100 %).
* **Pattern Breakout:** zusätzlich Direction, 15-Minuten-Bestätigung und SPY/QQQ-50-Tage-Filter. Der Kerzen-Bonus
  steht jetzt in Karte 3 „Entry“ (immer 5 Karten).
* **Double Donchian, Flag, WaveTrend, Divergence:** Strategie + Größe + Karten 1–5 (Double Donchian hat jetzt auch
  Karte 5 „Targets“: bewusst kein festes Kursziel).
* **Ichimoku:** kein „Stage“-Feld mehr. Der Bot vergleicht jeden Tag pro Markt im Backtest der letzten 3 Jahre beide
  Varianten — Kumo-Ausbruch mit Kijun-Trail oder gestaffelt (⅓ in die Wolke, ⅔ beim Ausbruch) — bei Bitcoin
  zusätzlich 9/26/52, 10/30/60 und 20/60/120, und nimmt die bessere (Rendite ÷ max. Drawdown, mindestens 3 Trades).
  Eine offene Position behält ihren Modus bis zum Schluss. Die Bot-Liste zeigt die gewählte Stage je Markt.
* **Pairs Trading:** keine Paar-Liste, kein „Max. open pairs“, kein „Size per pair“ mehr. Der Bot prüft einmal am
  Tag im Hintergrund alle Kandidaten-Paare (US-Aktien + ETFs) mit denselben Regeln wie das Pair Lab und beobachtet
  die 8 besten nutzbaren; bis zu 3 Paare gleichzeitig, je ein Drittel der Strategie-Größe (beide Beine).
* **Momentum Rotation:** nur der Name fällt weg; die Einstellungen der Rotation-Seite und „Share of the account“
  bleiben.
* Die Auswahl im Formular wird im Konto gespeichert und ist nach F5 wieder da.
* **Autonom:** Ein aktiver Bot sucht alle 15 Minuten selbst nach Einstiegen nach seinen Regeln 1–5, rechnet die
  Größe aus „Max. size of strategy“ und bucht den Trade im Demo-Konto — wie bisher, nur ohne Handarbeit.

### Auswahlmenüs nur per Klick
* In allen Auswahlmenüs (Strategie, Konto, Zeitraum, Sortierung …) gibt es keinen Textcursor mehr, man kann nichts
  hineinschreiben, und auf dem Handy öffnet sich keine Tastatur — nur Klicken / Antippen. Das gilt auch für neue
  Menüs nach jedem Seitenwechsel.
* Ausnahme: „Company“ im Positionsrechner (Demo), weil man dort neue Ticker eintippt. Echte Textfelder (Suche,
  „Add a company“, „Symbol“) bleiben Textfelder.

### Dauerhaft speichern — was geht, was nicht, und die Lösung
* **F5 / neu laden setzt nichts zurück:** Bots, Konten und Einstellungen liegen auf dem Server, nicht im Tab. Die Bots
  laufen dort weiter (Prüfung alle 15 Minuten), solange die App wach ist. Neue, pausierte oder gelöschte Bots
  werden sofort gespeichert — mit `[pulse_store]` sofort auch im GitHub-Datenspeicher.
* **Was ohne Zusatz nicht geht:** Streamlit Community Cloud hat keine dauerhafte Festplatte. Bei jedem Neustart
  (Reboot, neue Dateien, Wartung, Ruhezustand nach längerer Pause) ist alles weg, was nur auf dem Server lag —
  auch die Logins in `.pulse_auth.json`. Das kann keine Web-App von sich aus verhindern.
* **Lösung 1 — wirklich dauerhaft (empfohlen):** privates GitHub-Repo als Datenspeicher, Block `[pulse_store]` in den
  Secrets (Anleitung: v4.0 weiter unten bzw. Account-Menü → Storage & email). Dann übersteht alles jeden Neustart,
  auf jedem Gerät. Die Bot-Liste zeigt „✓ saved permanently“.
* **Lösung 2 — Sicherheitsnetz (neu, automatisch):** Dein Browser bekommt nach jeder Änderung eine Kopie
  (localStorage, nur Demo-Konten mit Bots und Einstellungen — nie Passwörter). War der Server nach einem Neustart
  leer, holt die App beim nächsten Login in diesem Browser alles automatisch zurück. Hat der Server inzwischen
  andere Daten (z. B. schon auf einem anderen Gerät benutzt), fragt die App: **Restore backup** oder
  **Keep server data** — nichts wird still überschrieben. Die App liest die Kopie immer zuerst und schreibt erst
  danach; ist der Datenspeicher gerade nicht lesbar, wartet sie.
* **Grenzen der Kopie:** nur dieser Browser auf diesem Gerät; weg, wenn du die Browserdaten löschst; Logins sind
  nicht drin — anmelden muss also noch klappen (`[pulse_store]` oder `[[pulse_users]]` in den Secrets).
* **Bots rund um die Uhr:** Auf Streamlit Cloud laufen Bots nur, solange die App wach ist. Für echtes 24/7
  `worker.py` auf einem PC / VPS starten (Abschnitt v5.8 → „Rund um die Uhr“).
* In der Bot-Liste zeigt eine Zeile 💾, wo gerade gespeichert wird, und wann die letzte Browser-Kopie gemacht wurde.
* *Ehrlich:* Getestet mit Testdaten; die beiden Browser-Skripte (Klick-Menüs, Kopie inkl. vollem Speicher und neu
  geladener Seite) zusätzlich in einem echten Chromium. Kein Internet in meiner Testumgebung — also kein Live-Test
  gegen Yahoo oder GitHub.

## Neu in v5.11 (Deutsch) — ☀️ Pre-Market / 🌙 After-Hours mit festen Uhrzeiten · Short Term nur mit deinen Mustern

**Dateien:** hochladen — `app.py`, `backend.py`, `chart.py`, `engine.py`, `mock_data.py`, `macro.py`, `worker.py`,
`broker.py` und `pulse_chart/index.html` — dann *Reboot app*. `pulse_macro/index.html` (5.9) und
`pulse_list/index.html` (5.3) sind unverändert. Keine neuen Secrets, keine neuen Pakete. Läuft der Worker auf dem
VPS, dort dieselben Dateien austauschen und `pulse-worker` neu starten.

### ☀️ / 🌙 — warum die Zeilen wieder fehlten
* *Ursache:* Die Minutenkerzen von Yahoo (mit Vor- und Nachbörse) kamen an, aber Pulse hat beim Aufräumen die
  Zeitzone entfernt. Danach war nicht mehr erkennbar, ob eine Kerze vor- oder nachbörslich war — die Zeile blieb leer.
  Im Detailkopf hing sie zusätzlich an Yahoos „info“-Abfrage, die Streamlit Cloud oft bremst.
* *Jetzt:* Die Zeitzone bleibt erhalten, und der Detailkopf nutzt dieselben Minutenkerzen wie Watchlist und Tabellen
  (Yahoo-„info“ nur noch als Reserve). Kommen die Minutenkerzen eines Tages nicht, springt ein Ersatz mit
  5-Minuten-Kerzen der letzten 5 Tage ein.

### Feste deutsche Uhrzeiten (MEZ / MESZ, schaltet automatisch)
| Uhrzeit | Anzeige |
|---|---|
| 10:00 → US-Börsenstart (15:30) | ☀️ vorbörslicher Kurs + % zum letzten Schlusskurs |
| 15:30 → Börsenschluss (22:00) | regulärer Kurs, keine Zusatzzeile |
| 22:00 → 24:00 | offizieller Schlusskurs („At close“), keine Zusatzzeile |
| 00:00 → 10:00 | 🌙 nachbörslicher Kurs + % zum Schlusskurs (bis 02:00 live, danach der letzte Nachbörse-Kurs) |
| Wochenende / US-Feiertag | 🌙 der letzten Sitzung, bis am nächsten Handelstag um 10:00 ☀️ übernimmt |

* *Nahtloser Übergang:* Gab es ab 10:00 noch keinen vorbörslichen Handel, zeigt ☀️ den letzten Nachbörse-Kurs
  (Tooltip: „no pre-market trade yet“), bis der erste Pre-Market-Kurs kommt.
* Die Wochen mit versetzter Zeitumstellung (März, Ende Oktober) sind eingerechnet: Dann startet der US-Handel schon
  um 14:30, und ☀️ endet entsprechend früher. Halbe Handelstage (z. B. 27.11.) und US-Feiertage kommen aus dem
  Börsenkalender in Pulse.
* Nur US-Aktien und ETFs (SPY, QQQ … ja). Reine Indizes (^GSPC, ^VIX …), Devisen, Futures, Krypto und Nicht-US-Börsen
  (.DE …) bekommen keine Zeile.
* Überall gleiches Format **☀️ 126.10 (+0.46%)**: direkt unter dem großen Kurs im Markets- und Valuation-Kopf (dort mit
  „Pre-market · 13:12“, deutsche Uhrzeit), in Watchlists, Indexkarten, Short-Term-Listen, Bot- und Demo-Tabellen, im
  Trade-Journal und bei „Cheap Companies“. Top Movers springen zu denselben Zeiten automatisch auf ☀️ bzw. 🌙.

### Short Term: nur noch deine Chart-Muster (Strategie „Pattern breakout“)
* **Long:** Bull Flag, Bull Pennant (auch in Keilform mit zwei fallenden Linien), symmetrisches Dreieck, Rechteck /
  Range mit Ausbruch nach oben, Ausbruch über eine mehrfach getestete Widerstandslinie (mit kräftiger grüner Kerze).
* **Short:** absteigendes Dreieck (Bruch der Unterstützung), Range-Ausbruch nach unten, Kopf-Schulter (Bruch der
  Nackenlinie).
* **Raus:** Treppe, aufsteigendes Dreieck, 20-/55-Tage-Ausbruch; auch der Bestätigungs-Check „Chart patterns“ nutzt
  nur noch diese Muster.
* **Kerzen vor dem Trade = Bonus:** Hammer, Shooting Star, Bullish / Bearish Engulfing, Morning / Evening Star,
  Dragonfly Doji, Three White Soldiers, Rising / Falling Three Methods — geprüft auf den letzten 3 Tageskerzen und den
  letzten 15-Minuten-Kerzen. Passt eine Kerze zur Trade-Richtung: höherer Score, 🕯 in der Liste, „Candle signal“ ✓
  in den Checks, Markierung im Chart. Keine Kerze: kein Bonus, aber auch kein Abzug.
* **Liste:** Long und Short zusammen (LONG- / SHORT-Chip). Shorts kommen nur aus Aktien mit Tagesminus, unter EMA21 und
  EMA50 und mit einem bärischen Muster. Regime: Longs, wenn S&P 500 und Nasdaq über ihrer 50-Tage-EMA liegen, Shorts,
  wenn beide darunter liegen — sonst nur zur Info.
* **Chart:** Das Muster wird gezeichnet (Fahnenstange grün, Flaggen- und Dreieckslinien, Nackenlinie) plus 🕯-Marke.
* **Bots:** Beim neuen Musterausbruch-Bot gibt es „Direction“: *Long only* (Standard, wie bisher) oder *Long + short*.
  Bestehende Bots bleiben Long only. Ist das Positionslimit knapp, werden Signale mit Kerzen-Bonus zuerst gekauft.
  Mit einem Cash-Konto beim Broker sind keine Leerverkäufe möglich.
* Die anderen Short-Term-Strategien zeigen die Kerzenzeile ebenfalls (nur Bonus). Das Trade-Journal behandelt
  Short-Einträge jetzt richtig (Seite, G/V, Trefferquote).
* *Ehrlich:* In meiner Testumgebung gibt es kein Internet. Geprüft ist alles mit Testdaten (gebaute Muster und Kerzen,
  nachgebaute Yahoo-Minutenkerzen mit Zeitzonen, Wochenende, Feiertag, Zeitumstellung). Die Mustererkennung ist
  regelbasiert: Nicht jedes Muster, das du mit dem Auge siehst, wird erkannt — und umgekehrt.

## Neu in v5.10 (Deutsch) — Reiter „Valuation“: Fair Value und Peer-Vergleich repariert

**Dateien:** hochladen — `app.py`, `backend.py`, `chart.py`, `engine.py`, `mock_data.py`, `macro.py`, `worker.py`,
`broker.py` und `pulse_chart/index.html` — dann *Reboot app*. `pulse_macro/index.html` (5.9) und
`pulse_list/index.html` (5.3) sind unverändert. Keine neuen Secrets, keine neuen Pakete.

### Ratios and quality
* Die drei Zeilen ohne Erklärung haben jetzt eine: **Return on assets** „above 10% shows strong asset efficiency“,
  **Buybacks (last year)** „capital returned via share repurchases“, **Dividends (last year)** „cash distributions
  paid to shareholders“.

### Blended Fair Value — warum „Not enough data“ kam und was jetzt passiert
* *Ursache:* Für „Growth“-Firmen (z. B. GOOGL, MSFT) gab es nur **eine** Methode (EV/Sales gegen Peers). Kamen
  keine Peer-Daten an, blieb nichts übrig.
* *Jetzt:* ein fester Kern aus vier Methoden, gewichtet: **DCF** auf Basis Free Cash Flow mit WACC aus CAPM (35 %),
  **Forward-P/E-Multiple** (30 %), **EV/EBITDA-Multiple** (20 %) und **PEG** (wachstumsbereinigtes KGV, 15 %).
  Die Multiples nehmen den Mittelwert aus Peer-Median und der eigenen Historie der Aktie; fehlt beides, gelten
  Marktdurchschnitte (KGV 18, EV/EBITDA 14, PEG 1,5).
* *Wie die Methoden zusammenkommen:* Bei „Growth“ kommen die vier Kern-Methoden immer dazu. Bei „Capital“
  (z. B. AAPL, NVDA) kommen Forward-KGV und PEG dazu (DCF und EV/EBITDA hat dieser Typ schon). Bei „Defensive“
  und „Cyclical“ springen die Kern-Methoden nur ein, wenn die eigenen Methoden zu wenig liefern.
* *Mehrstufige Daten:* Jede Eingabe hat Ersatzquellen — SEC-Daten der letzten 12 Monate → Yahoo-Finanztabellen
  (letztes Geschäftsjahr) → Yahoo-Basisdaten (TTM-EPS, Forward-EPS) → Analystenkonsens → als letzte Stufe eine
  Schätzung aus dem Gewinntrend (dann steht ein Hinweis auf der Karte).
* Auf der Karte: Fair Value, **Undervalued / Overvalued x %** als farbige Marke, jede Methode mit eigenem Wert und
  Gewicht (Mauszeiger auf die Zeile zeigt die Rechnung), die verwendeten Eingaben mit Quelle.

### Growth / Multiple Map, Multiples Comparison, Forward P/E Comparison
* *Ursache der Striche:* Alle Kennzahlen eines Peers kamen aus **einem** Yahoo-Aufruf. Auf Streamlit Cloud bremst
  Yahoo solche Aufrufe oft (Rate Limit), dann war die ganze Zeile leer.
* *Jetzt:* Yahoo wird bei einer Bremsung einmal kurz erneut gefragt, nur noch mit 3 parallelen Abfragen. Fehlt danach
  etwas, rechnet Pulse selbst aus dem Live-Kurs und den SEC-Daten der letzten 12 Monate: **P/E**, **EV/EBITDA**
  (Börsenwert + Schulden − Cash, geteilt durch EBIT + Abschreibungen), **Net Margin**, **Umsatzwachstum**,
  **Börsenwert** (NASDAQ). Fehlt die Analysten-Prognose, wird Forward-EPS aus dem Trend geschätzt → **Forward P/E**,
  **Forward EPS Growth** und **PEG**. Die letzten guten Yahoo-Werte werden bis zu 2 Tage als Reserve gehalten.
* In der Tabelle: **\*** = von Pulse aus SEC-Daten + Kurs berechnet, **≈** = aus dem Gewinntrend geschätzt (ohne
  Analystenprognose); die Legende steht unter der Tabelle. Zellen sind jetzt farbig hinterlegt: grün = günstiger /
  besser als der Peer-Median, rot = teurer / schwächer (±8 % gilt als gleichauf). Der Peer-Median steht unten.
* Bubble-Chart: x = Forward EPS Growth, y = Forward P/E, Kreisgröße = Börsenwert, Punkte beschriftet, die gewählte
  Aktie blau mit hellem Rand; geschätzte Punkte etwas blasser. Das Balkendiagramm darunter zeigt die gestrichelte
  Peer-Median-Linie.
* Verlustfirmen (z. B. SNAP) haben weiterhin kein KGV / Forward-KGV — dort bleibt der Strich, das ist richtig so.
* *Ehrlich:* In meiner Testumgebung gibt es kein Internet. Ich habe alles mit Testdaten geprüft, auch für den Fall,
  dass Yahoo komplett ausfällt. Ob Yahoo und SEC bei dir antworten, siehst du erst in der App. Ausländische Peers
  (z. B. `005930.KS`) haben keine SEC-Daten; fällt dort Yahoo aus, bleiben sie leer.

## Neu in v5.9 (Deutsch) — Global Macro Overview im Reiter „Markets“

**Dateien:** hochladen — `app.py`, `backend.py`, `chart.py`, `engine.py`, `mock_data.py`, `worker.py`, `broker.py`,
`pulse_chart/index.html` und **neu** `macro.py` sowie der Ordner `pulse_macro/` mit `index.html` — dann
*Reboot app*. `pulse_list/index.html` ist unverändert (5.3). Keine neuen Secrets, keine neuen Pakete.
Der Karten-Baustein steckt zusätzlich eingebettet in `chart.py`: Fehlt der Ordner `pulse_macro/`, läuft die
Karte trotzdem. Nur `macro.py` ist Pflicht für das neue Modul (ohne sie zeigt der Bereich einen Upload-Hinweis,
der Rest der App läuft normal).

### Wo und was
* *Markets → direkt unter „Upcoming IPOs“* (linke Hauptspalte, links neben „Watchlist News“): **Global Macro
  Overview**. Das Modul passt sich der Spaltenbreite an (auch auf dem Handy) und überlappt weder die Tabelle
  darüber noch die News-Spalte.
* **6 Reiter:** GDP Growth YoY (Türkis), Inflation YoY (Hellgelb → Rot), Interest Rates (Hell- → Dunkelgrün),
  Unemployment (Hell- → Dunkelviolett), Debt to GDP (Hellrosa → Magenta), Production YoY (Hell- → Dunkelblau).
  Ein Klick wechselt **sofort** Karte, Farb-Legende und Rangliste — ohne Seiten-Reload (alles läuft im Browser).
* **Weltkarte (Choropleth)** im Pulse-Dark-Design, ohne Zahlen auf der Karte; die Farbtöne sind so gewählt, dass auch
  die dunkelsten Stufen auf dem dunklen Hintergrund sichtbar bleiben. Grau = keine Daten. Beim Überfahren:
  Flagge, Land, Wert, Stichtag und Quelle (z. B. „Denmark · 5.70 % · Sep 2026 · OECD“). Grönland zeigt wie bei
  TradingView die Werte von Dänemark.
* **Farb-Legende** darunter mit Prozentstufen: BIP 0 · 3 · 6 · 8 · 10 %, Inflation 0 · 2 · 4 · 6 · 10 %,
  Leitzins 3 · 5 · 7 · 12 · 25 %, Arbeitslosigkeit 3 · 5 · 7 · 10 · 15 %, Schulden 30 · 50 · 70 · 90 · 110 %,
  Produktion 0 · 3 · 6 · 10 · 15 %.
* **Top 10** direkt unter der Legende im Raster (Flagge + Land links, Wert rechtsbündig — wie bei TradingView),
  umschaltbar **G20 / World** und **▼ Highest / ▲ Lowest**.
* **Länder-Profil:** Klick auf ein Land (Karte *oder* Liste) öffnet „🇮🇳 India — Macro profile“ mit **← Back** und
  **✕** (auch Esc): alle 6 Kennzahlen nebeneinander, jeweils mit Stichtag, Quelle und Rang (z. B. „#2/54 · G20 #1“).
  Klick auf eine Kachel färbt die Karte nach dieser Kennzahl.
* **Merkt sich alles:** gewählter Reiter, G20/World und Sortierung werden im Konto gespeichert — auf jedem Gerät
  öffnet die Karte wieder so, wie du sie verlassen hast.

### Woher die Zahlen kommen (alles offizielle, kostenlose Quellen — nichts wird geschätzt)
* **OECD** (Key Short-Term Economic Indicators): die **neuesten Monats-/Quartalswerte** für BIP-Wachstum YoY,
  Inflation YoY, Arbeitslosenquote und Industrieproduktion YoY — OECD-Länder und mehrere G20-Länder. Diese haben
  Vorrang.
* **BIS:** Leitzinsen von rund 40 Zentralbanken; die **EZB-Rate** gilt für alle 21 Euro-Länder (seit 1.1.2026
  inkl. Bulgarien). Nicht von der BIS erfasste Länder bleiben beim Leitzins grau. Argentinien hat seit Juli 2025 keinen
  offiziellen Leitzins mehr → letzter Wert (29 %) mit Hinweis „last available value“. USA: die BIS nutzt die Mitte
  der Fed-Zielspanne.
* **IMF World Economic Outlook:** wo OECD fehlt, BIP / Inflation / Arbeitslosigkeit als Jahreswert des laufenden
  Jahres (**„2026 est.“** = IMF-Schätzung), Staatsschulden/BIP für das letzte abgeschlossene Jahr — ca. 190 Länder.
* **Weltbank:** letzte Lücken (Jahreswerte); bei der Produktion ersatzweise „Industrie-Wertschöpfung, jährlich“ —
  im Tooltip ausdrücklich so gekennzeichnet.
* Die Daten werden alle 6 Stunden im Hintergrund erneuert (die Seite wartet nicht) und in
  `.pulse_data/macro_snapshot.json` gespeichert. Fällt eine Quelle kurz aus, bleiben ihre letzten Werte stehen.
* *Ehrlich:* Werte können von TradingView abweichen — TradingView nutzt teils nationale Statistikämter und andere
  Abgrenzungen (z. B. Japans Schuldenquote, US-Leitzins als Obergrenze statt Mitte). Bei jedem Wert stehen Stichtag
  und Quelle, damit du siehst, wie aktuell er ist. In meiner Testumgebung gibt es kein Internet: Logik, Karte und
  Klicks sind mit Testdaten geprüft, die echten Abrufe passieren erst in deiner App.
* Die Länderformen (Natural Earth über `world-atlas`) und Flaggen lädt der Browser von cdn.jsdelivr.net. Falls ein
  Netzwerk das blockiert: Karte zeigt einen Hinweis, Rangliste und Profile funktionieren weiter. Optional kannst du
  `countries-110m.json` aus dem npm-Paket `world-atlas` in den Ordner `pulse_macro/` legen — dann wird die Karte von
  dort geladen.

## Neu in v5.8 (Deutsch)

**Dateien:** hochladen — `app.py`, `backend.py`, `chart.py`, `engine.py`, `mock_data.py`,
`pulse_chart/index.html` und **neu** `worker.py`, `broker.py`, der Ordner `deploy/` (`Dockerfile`,
`docker-compose.yml`, zwei `.service`-Dateien, `windows/start_pulse.bat`, `windows/start_worker.bat`),
`.dockerignore` und die geänderte `.gitignore` — dann *Reboot app*. `pulse_list/index.html` ist unverändert (5.3).
Keine neuen Pflicht-Secrets. Auf Streamlit Cloud werden `worker.py`, `broker.py` und `deploy/` nicht benutzt —
sie sind für den Betrieb rund um die Uhr auf PC / VPS / Docker.

### 1) Neue Strategie: Divergence (viele Indikatoren)
* *Swing & Short Term → Strategy → 🔀 Divergence.* Nach der Methode von „Divergence for Many Indicators“
  (LonesomeTheBlue, TradingView): Pulse sucht bestätigte Swing-Tiefs/-Hochs des Kurses und prüft für **12
  Indikatoren**, ob sie dem Kurs widersprechen — RSI, MACD-Linie, MACD-Histogramm, Stochastik, CCI, Momentum,
  OBV, VW-MACD (volumengewichtet), Chaikin Money Flow, MFI, Williams %R und WaveTrend.
* **Regulär** (Kurs tieferes Tief, Indikator höheres Tief → Umkehr) und **versteckt** (Kurs höheres Tief, Indikator
  tieferes Tief → Trendfortsetzung), bullisch und bärisch, also **Long und Short**. Zwischen den beiden Punkten
  darf nichts die Verbindungslinie schneiden („Sichtlinie“). Nur bestätigte Pivots, der Endpunkt ist die Vorkerze
  und auf der letzten Kerze muss Indikator oder Schlusskurs drehen → **kein Repainting, kein Blick in die Zukunft**
  (per Test geprüft: abgeschnittene Daten liefern exakt dieselben Signale).
* **Signal**, wenn mindestens *N* Indikatoren gleichzeitig divergieren (Standard 3 von 12). Stop knapp hinter dem
  Divergenz-Extrem (0,2 ATR Puffer; kein Trade, wenn der Stop weiter als 3 ATR weg wäre), **TP1 = Nackenlinie**
  (das Swing-Hoch zwischen den beiden Tiefs, mindestens 1,5 R; 40 % werden dort verkauft, Stop auf Einstand),
  **TP2 = 3 R**.
* **⚙️ Divergence settings** über der Tabelle: Mindestanzahl, regulär/versteckt, Pivot-Quelle (Close oder
  High/Low), Pivot-Periode, wie viele Pivots / Kerzen zurück, Indikator-Auswahl, Stop-Grenze, TP1/TP2, optional nur
  in Richtung des 200-Tage-Durchschnitts. Unter *Indicator lengths* stehen alle Längen **und eine Tabelle, was
  jeder Indikator misst und warum seine Divergenz zählt**.
* Rechts beim ausgewählten Signal: **Divergence breakdown** — jeder beteiligte Indikator mit Typ und Wert am ersten
  und zweiten Swing, dazu, welche Indikatoren *nicht* divergieren. Die Checkliste hat eigene Zeilen (Anzahl,
  Volumen-Bestätigung durch OBV/VW-MACD/CMF/MFI, Typ, Länge, RSI an der Wende).
* **Chart:** die Divergenz-Linien mit Indikatorliste, Signal-Kerze, Stop / TP1 / TP2. In den Chart-Einstellungen
  (*Indikatoren → Divergence*) gibt es zusätzlich die Quelle **„Many indicators (12)“** mit Mindestanzahl — die
  Labels zeigen dann z. B. „▲×4“.
* **Backtest:** Strategie „🔀 Divergence for many indicators“ mit denselben Einstellungen, Long/Short/Both. Neu:
  Tabelle **„Which indicators worked on this symbol“** — Gewinnquote und Profit-Faktor je Indikator.
* **Bot:** „🔀 Divergence…“ im Bot-Formular nutzt genau die Einstellungen der Divergence-Tabelle.

### 2) Pairs Trading + Pair Lab
* *Strategy → ⚖️ Pairs.* Zwei Werte mit gleichem Geschäft laufen auseinander und wieder zusammen. Ist der
  Spread gedehnt (z-Score jenseits ±2), wird der billige gekauft und der teure leerverkauft — β-gewichtet,
  dollar-neutral. Beide Beine werden zusammen geschlossen, wenn der Spread zurück am Mittelwert ist
  (Stop bei |z| ≥ 3,5, Zeitstopp 30 Tage).
* **Datensatz:** 69 Kandidaten-Paare mit Begründung — US-Aktien gleicher Branche (KO/PEP, V/MA, HD/LOW,
  XOM/CVX, SPGI/MCO, WM/RSG, VMC/MLM …), ETFs (EWA/EWC, GDX/GDXJ, GLD/SLV, HYG/JNK …), Futures (Gold/Silber,
  WTI/Brent, Mais/Weizen, Soja/Sojaschrot), BTC/ETH und deutsche Aktien (BMW/Mercedes, Allianz/Munich Re,
  Deutsche Bank/Commerzbank, RWE/E.ON, Adidas/Puma). Das sind **Hypothesen** — welche Paare wirklich
  funktionieren, entscheidet der Test. Alternativ: alle Kombinationen deiner Watchlist oder eigene Paare.
* **▶ Run analysis** lädt die echten Tageskurse und testet jedes Paar: rollierender Hedge-Faktor und z-Score
  (jeden Tag nur aus vergangenen Daten), Einstieg zum nächsten Eröffnungskurs, Kommission auf beiden Beinen.
  Dazu **Engle-Granger-Kointegrationstest** (p-Werte aus 144 000 Simulationen, deckungsgleich mit MacKinnon:
  1 % −3,90 · 5 % −3,34 · 10 % −3,04), **Halbwertszeit** der Rückkehr und Rendite-Korrelation.
* **Rangliste nach Gewinnquote**, dazu Trades, Profit-Faktor, Ø-Trade, Max-Drawdown, CAGR, p-Wert, Halbwertszeit,
  aktueller z und Signal. **„Usable“** = kointegriert (p ≤ 5 %), Halbwertszeit 2–40 Tage, ≥ 6 Trades,
  Gewinnquote ≥ 60 %, Profit-Faktor ≥ 1,2, Drawdown besser als −25 %. **„Watch“** = Backtest gut, aber die
  statistische Bindung schwach (oder umgekehrt). Gewinnquote der 1. und 2. Testhälfte separat (Stabilität).
* **⬇ Download the full dataset (CSV)** — alle Paare mit allen Kennzahlen. Detailansicht pro Paar: normierte
  Kurse, z-Score mit Ein-/Ausstiegsbändern und Trades, Trade-Liste, Positionsbeispiel.
* *Ehrlich:* Die Gewinnquoten konnte ich vorab nicht ausrechnen — in meiner Umgebung ist Yahoo Finance gesperrt.
  Die App rechnet sie beim ersten Klick mit echten Kursen (ca. 1 Minute, danach 6 h im Cache).

### 3) Momentum-Rotation
* *Strategy → 🔄 Rotation.* Jeden Monat wird die Liste nach 3/6/12-Monats-Rendite gerankt, die stärksten N
  werden gleichgewichtet gehalten, wer herausfällt, wird verkauft. **Absolutes Momentum** (nur positive Werte),
  **Marktfilter** (Benchmark unter dem 200-Tage-Schnitt → alles in den sicheren Hafen), **Puffer** gegen unnötige
  Umschichtungen, optional „letzten Monat überspringen“ und volatilitätsbereinigt.
* Universen: **UCITS-ETFs auf Xetra** (MSCI World, S&P 500, Nasdaq-100, DAX, Euro Stoxx 50, EM, Russell 2000,
  Gold; Hafen: Euro-Staatsanleihen — für EU-Anleger kaufbar), US-Sektor-ETFs, Asset-Klassen, Nasdaq-100-Leader,
  deutsche Large Caps, Watchlist oder eigene Liste.
* Rangliste heute mit Aktion (Buy/Hold/Sell), Risk-on/off-Banner, **Backtest gegen die Benchmark** (CAGR,
  Max-Drawdown, Sharpe, Gewinnmonate, Umschlag, Zeit im Hafen) und Verlauf der Körbe.

### 4) Neue Bots
* **⚖️ Pairs-Bot:** eröffnet beide Beine zusammen (geht das zweite nicht, wird das erste sofort rückgängig
  gemacht), keine Stops auf den Beinen — der Spread entscheidet. Max. offene Paare und Größe pro Paar einstellbar,
  ein Symbol gehört immer nur einem offenen Paar. Der z-Score nutzt den letzten 15-Minuten-Kurs. Schließt du ein
  Bein von Hand, schließt der Bot das andere. Vorbelegt mit den „Usable“-Paaren des letzten Pair-Lab-Laufs
  (Knopf *Create a pairs bot with the usable pairs*).
* **🔄 Rotations-Bot:** kauft den ersten Korb beim nächsten Check, danach zu Monatsbeginn; jede Order, sobald ihre
  Börse offen ist. Anteil am Konto einstellbar. *Rebalance now* in der Bot-Zeile erzwingt eine Umschichtung.
* Bot-Zeilen zeigen offene Paare (mit Einstiegs-z) bzw. den aktuellen Korb.

### 5) Rund um die Uhr: `worker.py`
* Streamlit Community Cloud schläft nach ~12 h ohne Besuch ein — dann laufen keine Bots. Lösung: die App selbst
  hosten und **`worker.py` daneben** starten. Der Worker erledigt Alarme, Bilanz-/Makro-Hinweise, SL/TP und
  Limit-Orders (alle 30 s) und die Bots (15-Minuten-Takt) — auch wenn kein Browser offen ist.
* Beide Prozesse laufen mit **`PULSE_SHARED=1`** und teilen den Datenordner: Lesen erkennt Änderungen des anderen
  Prozesses, jede Lese-Ändern-Schreiben-Aktion ist per Datei-Lock abgesichert (Test: 4 Prozesse × 150 gleichzeitige
  Buchungen → keine verlorene), Benachrichtigungen des Workers erscheinen auch in der Glocke. Läuft ein Worker,
  pausiert der Monitor der Oberfläche automatisch; im Bot-Bereich steht „24/7 worker ✓“.
* Start: **Docker** `docker compose -f deploy/docker-compose.yml up -d --build` · **Linux-VPS** die beiden
  `deploy/*.service`-Dateien (systemd) · **Windows** `deploy\windows\start_pulse.bat` und `start_worker.bat`
  (Autostart über die Aufgabenplanung „Bei Anmeldung“). `python worker.py --check` zeigt die Einstellungen,
  `--once` macht genau einen Durchlauf (für Cron).

### 6) Pulse merkt sich alles
* Neben Watchlist, Alarmen, **Zeichnungen**, Chart-Einstellungen und gespeicherten Filtern landen jetzt auch alle
  Einstellungen der Seiten (Strategie-Auswahl, Divergence-/Pair-Lab-/Rotations-Einstellungen, Backtest-Felder,
  Zeiträume …), das Trade-Journal, die Filterzeilen, der letzte Backtest und die letzten Pair-Lab-/Rotations-Läufe
  im Konto. Beim nächsten Login — auf jedem Gerät — öffnet Pulse die **zuletzt benutzte Seite** mit diesen
  Einstellungen. Dauerhaft über Neustarts hinweg nur mit festem Speicher: selbst gehostet ist das der Datenordner,
  auf Streamlit Cloud das GitHub-Repo aus *Account → Storage & email*.

### 7) IBKR-Brücke (experimentell, standardmäßig aus)
* `broker.py` kopiert Bot-Orders eines bestimmten Demo-Kontos an Interactive Brokers (TWS / IB Gateway,
  `pip install ib_async`). Schutz: nur das per `PULSE_BROKER_ACCOUNT` benannte Demo-Konto, Mengen-Faktor,
  Höchstwert pro Order, max. Orders pro Tag, nur Paper-Port 7497 außer mit `PULSE_BROKER_LIVE=1`, Notbremse
  (Datei `STOP_TRADING` im Datenordner), `PULSE_BROKER=log` als Trockenlauf. Nur US-Aktien/ETFs und Xetra.
  Schritt-für-Schritt-Anleitung im separaten Guide. Erst wochenlang auf Paper laufen lassen.

### 8) Korrekturen
* WaveTrend-Backtest: Die 40-%-Teilmitnahme an der NW-Mittellinie wurde bisher übersprungen — jetzt wie im
  Live-Plan und beim Bot. (Backtest-Ergebnisse dieser Strategie ändern sich dadurch.)
* Backtest-Engine: Kursziele funktionieren jetzt auch für Short-Trades.
* Die Farblegende unter dem Strategie-Chart beschreibt Ichimoku und WaveTrend korrekt (vorher stand dort die
  Flaggen-Legende).

## Neu in v5.7 (Deutsch)

**Dateien:** hochladen — `app.py`, `backend.py`, `chart.py`, `engine.py`, `mock_data.py`,
`pulse_chart/index.html` (außer `app.py` ändert sich überall nur die Versionsnummer, alle müssen aber auf 5.7
stehen) — dann *Reboot app*. `pulse_list/index.html` ist unverändert (5.3). v5.7 enthält alles aus v5.4–v5.6.

### Risk & exposure: UI-Korrekturen
* **Abstand:** Zwischen der Box *Open risk* und der Box *Buying power* liegen jetzt 12 px, die Kästen gehen nicht
  mehr ineinander über.
* **Loss-Limit-Text bleibt in der Spalte:** Der Betrag („$105.00 / $5,000“) steht in einer eigenen Zeile, darunter
  kompakt „2.1 % used“ links und „98 % left“ rechts, dann der Balken. Nichts ist mehr auf eine Zeile gezwungen,
  auch bei schmalen Fenstern ragt nichts ins rechte Panel. Titel „Circuit breaker“ und Status-Badge brechen nicht
  mehr mitten im Wort um; wird es eng, rutscht das Badge als Ganzes in die nächste Zeile.
* **Farben für Realised / Open:** Unter dem Balken gilt jetzt: Gewinn grün mit „+“, Verlust rot mit „−“
  (z. B. „Realised since Mon 16.11. −$120“), exakt null neutral weiß ohne Vorzeichen („$0“). Vorher war auch $0
  und ein Verlust grün eingefärbt. Beträge unter 1 werden mit Cent angezeigt (z. B. „−$0.40“), damit ein kleiner
  Verlust nicht als „$0“ erscheint. Gleiche Regel für den *Open*-Wert daneben. Rot ist das App-weite Rot `#F87171`.

## Neu in v5.6 (Deutsch)

**Dateien:** hochladen — `app.py`, `backend.py`, `chart.py`, `engine.py`, `mock_data.py`,
`pulse_chart/index.html` (bei `chart.py`, `mock_data.py` und `pulse_chart/index.html` ändert sich nur die
Versionsnummer) — dann *Reboot app*. `pulse_list/index.html` ist unverändert (5.3). v5.6 enthält alles aus v5.4
und v5.5; wenn du die noch nicht hochgeladen hast, reicht dieses Paket. Keine neuen Secrets.

### Börsenzeiten: Orders außerhalb der Handelszeit werden vorgemerkt
* Beim Absenden prüft Pulse, ob die **Heimatbörse** des Wertpapiers gerade regulär handelt:
  US-Aktien/ETFs (NYSE / NASDAQ) 15:30–22:00 MEZ, XETRA / Frankfurt 09:00–17:30, Euronext (Paris, Amsterdam,
  Brüssel, Lissabon, Dublin), Mailand, Madrid, Wien, Helsinki jeweils 09:00–17:30 MEZ. Wochenenden und die
  Börsenfeiertage 2026/2027 sind hinterlegt (USA inkl. Halbtage nach Thanksgiving und an Heiligabend, Europa
  inkl. 24.12. und 31.12.). Gerechnet wird in der Ortszeit der Börse, die Wochen mit abweichender Zeitumstellung
  (USA/Europa) stimmen also automatisch. Krypto handelt rund um die Uhr, Gold/Silber/Öl-Futures nach CME-Zeiten
  (So 18:00 – Fr 17:00 New Yorker Zeit, also Mo 0:00 – Fr 23:00 MEZ, mit täglicher Pause 23:00–0:00 MEZ).
* Ist die Börse zu, zeigt das Order Ticket einen gelben Hinweis („NYSE / NASDAQ is closed · opens 15:30 CET“) und
  der Knopf heißt **„Queue for the open“**. Die Order wird **nicht** in *Open positions* gebucht, sondern landet
  in **Pending orders** (über den offenen Positionen) als *BUY AT OPEN* bzw. *SELL AT OPEN* — mit Symbol,
  Stückzahl, Order-Typ (Market), **geplanter Summe** und Status *„Waits for the NYSE / NASDAQ open · 15:30 CET“*.
* Das benötigte Kapital wird als **reservierte Buying Power** geblockt: Die Cash-Kachel zeigt „$2,000 reserved“,
  *Buying power* im Risk-Panel sinkt entsprechend, und neue Käufe können das reservierte Geld nicht nutzen.
  Solange die Börse zu ist, gibt es **keinen Open P/L** — das Geld ist ja noch nicht investiert.
* **× Cancel** storniert die vorgemerkte Order jederzeit vor Börsenstart und gibt das Kapital sofort frei.
* **Bei Börsenöffnung** wird sie automatisch zum aktuellen Eröffnungs-/Marktkurs ausgeführt (Prüfung im Live-Takt
  alle 20 Sekunden, auch beim Seitenaufruf, und bei jedem 15-Minuten-Botlauf), verschwindet aus *Pending orders*
  und steht dann in *Open positions* und der Trade History („Queued at NYSE / NASDAQ open“). Ein beim Absenden
  gesetzter Stop-Loss / Take-Profit wird mit übernommen. Reicht das Cash zum Eröffnungskurs nicht (der Kurs kann
  über Nacht steigen), bleibt die Order mit Hinweis stehen.
* **Limit-Orders** füllen ebenfalls nur noch in der regulären Sitzung (Status außerhalb: „… closed — fills in the
  session“).
* **Bots** prüfen jetzt jedes Symbol gegen seine eigene Börse: Aktien nur in deren Handelszeit, Krypto und Futures
  auch außerhalb der US-Sitzung (vorher waren alle Bots an die US-Sitzung gebunden). Bots nutzen dabei nur freies,
  nicht reserviertes Cash.
* *Grenzen:* Die Feiertagslisten decken 2026 und 2027 ab — danach gelten nur Wochenenden und Uhrzeiten, bis die
  Liste ergänzt wird. „Cover all“ für Short-Positionen und SL/TP-Ausstiege laufen weiter wie bisher (ohne
  Börsenzeiten-Prüfung). Ausgeführt wird, solange Pulse läuft: Schläft die App auf Streamlit Cloud um 15:30
  (niemand hatte sie länger offen), füllt die Order beim ersten Check nach dem Aufwachen — zum dann aktuellen Kurs,
  nicht rückwirkend zum Eröffnungskurs.

### Ichimoku: Frische-Filter & Signal-Abstufung nach Kerzen-Alter
* Das Alter eines Signals zählt jetzt ab dem **initialen Kumo-Ausbruch** — der ersten Tageskerze, deren Schlusskurs
  die Wolke (Senkou A & B) verlässt (= Kerze 1). Kreuzen Tenkan/Kijun oder die Chikou erst später, altert das Signal
  trotzdem ab diesem Ausbruch.
* **Kerze 1–3:** *Strong breakout · armed (candle 2 of 3)* — Chip **STRONG · ARMED**, volle Signalstärke für den
  Neueinstieg. Bots dürfen in diesen drei Kerzen einsteigen (vorher nur Tag 1–2).
* **Kerze 4–10:** *Mature trend · aging (candle 6)* — Chip **AGING** (orange). Kein frisches Einstiegssignal mehr:
  offene Trades halten (Ausstieg bei Schluss jenseits der Kijun) oder auf den Kijun-Pullback warten. Bots steigen
  nicht ein; der Trade-Plan zeigt den Einstieg an der Kijun.
* **Ab Kerze 11:** *Trend above the cloud · no breakout signal* — Chip **NO SIGNAL** (neutral). Als Folge-Setup
  bleibt der **Kijun Bounce (Second Entry)** — er wird unabhängig vom Ausbruchsalter erkannt (Chip **KIJUN BOUNCE**).
* Damit es keine Verwechslung gibt: Der bisherige gelbe Chip „ARMED“ (Signal da, aber Marktregel nicht erfüllt
  oder zu weit von der Kijun) heißt auf dem Ichimoku-Board jetzt **ON HOLD**.
* Gilt für Long und Short, im klassischen Modus und für Stufe 2 im gestaffelten Modus. Der **Backtest** nimmt nur
  noch frische Ausbrüche (Kerze 1–3), die Einstiegspunkte im Chart ebenfalls; die Checkliste zeigt „Age of the
  breakout: candle 2 of 3“. Die Wartezeile ohne Signal nennt ebenfalls das Alter („Above the cloud — no fresh
  signal (candle 14)“).
* Die Ichimoku-Auswertung läuft auf Tageskerzen — „Kerze“ heißt hier also Handelstag.

## Neu in v5.5 (Deutsch)

**Dateien:** hochladen — `app.py`, `backend.py`, `chart.py`, `engine.py`, `mock_data.py`,
`pulse_chart/index.html` und (neu) `pulse_list/index.html` — dann *Reboot app*. v5.5 enthält alles aus v5.4
(Zahnrad, 8 Kacheln, Positionsrechner, Risk-Panel, Circuit Breaker); wenn du v5.4 noch nicht hochgeladen hast,
reicht dieses Paket. `pulse_list/index.html` steckt auch eingebettet in `chart.py` — wer die Datei im Repo nicht
anlegen will, kann sie weglassen. Keine neuen Secrets.

### Loss-Limit-Balken: vierstufige Health-Skala
* **Verbleibende Account Health = 100 % − verbrauchtes Limit.** Der Balken wechselt die Farbe in vier Stufen:
  **100–75 % dunkelgrün** (`#0E9F6E`, optimal) · **75–50 % hellgrün** (`#34D399`) · **50–25 % gelb/amber**
  (`#F5B544`, Warnbereich) · **25–0 % rot** (`#F87171`, kurz vor ACCOUNT BREACHED).
* Das **Status-Badge** oben rechts im Circuit-breaker-Block zeigt dieselbe Stufe samt Prozentwert:
  *HEALTHY · 92 %* → *GOOD · 61 %* → *WARNING · 36 %* → *CRITICAL · 12 %* → *BREACHED*.
* Beide wechseln weich: `transition: background-color .3s ease, width .3s ease` — Breite und Farbe folgen sofort,
  wenn sich offener P/L oder realisierte Verluste ändern (die Seite rechnet den Periodenverlust bei jedem Lauf neu).
* Unter dem Balken steht jetzt „63.7 % used · 36 % left“ in einer Zeile.

### Open-risk-Warnung zentriert
Der gelbe Hinweis („1 position without a stop-loss …“) sitzt jetzt **innerhalb** der Open-risk-Box, über die volle
Breite zentriert (`text-align:center; width:100%; display:block`), ohne linke Einrückung — direkt unter
*$0.00 / 0.00 % of equity*.

### Position size: Unternehmens-Auswahl + heller Live-Kurs
* Neues **Auswahlfeld „Company“** über die ganze Breite der Karte, mit Dropdown-Pfeil. Die Liste enthält das
  Symbol aus dem Order Ticket, deine offenen Positionen und die Demo-Watchlist; in neueren Streamlit-Versionen
  kannst du zusätzlich einen beliebigen Ticker eintippen (ältere Versionen zeigen nur die Liste).
* Auswahl ist **freiwillig**: mit `— no company (manual) —` trägst du Einstieg und Stop weiter komplett von Hand
  ein, genau wie bisher.
* Nach der Auswahl erscheint der **Live-Kurs in hellem Weiß** (`#F8FAFC`, Tagesveränderung in Grün/Rot) statt im
  dunklen Grau, und der Einstiegspreis folgt ihm, solange *„Use live price as entry“* an ist. Der Stop wird vom
  Order Ticket übernommen, wenn dort für dasselbe Symbol ein Stop-Loss gesetzt ist.
* **„Use in order ticket →“** schreibt jetzt auch das gewählte Unternehmen ins Order Ticket (zusätzlich zu
  Stückzahl, Seite *Buy* und Stop-Loss).

### Pending Orders: echte Limit-Orders
* Das Order Ticket hat einen neuen Schalter **Market / Limit**. Bei *Limit* gibst du den Wunschkurs ein; darunter
  steht, wie weit er entfernt ist („Waits until AAPL falls to 190.00 (−5.00 % from 200.00). Good until you cancel
  it.“). Stop-Loss und Take-Profit beziehen sich dann auf den Limitkurs.
* Die Order wandert in die Karte **Pending orders** unter dem Order Ticket: Symbol, BUY/SELL LIMIT, Stückzahl,
  Limit, aktueller Kurs mit Abstand in %, SL/TP, Zeitpunkt, Status und **Cancel**. Pro Konto bis zu 20 Orders,
  sie bleiben liegen, bis sie ausgeführt oder storniert werden (GTC).
* **Ausführung:** Kauf füllt bei Kurs ≤ Limit, Verkauf bei Kurs ≥ Limit — geprüft im Live-Takt des Monitors
  (alle 20 Sekunden, auch beim Seitenaufruf) und zusätzlich bei jedem 15-Minuten-Botlauf. Gefüllt wird zum
  **besseren** Kurs: steht der Markt schon bei 188, während dein Kauflimit 190 ist, bekommst du 188.
  Stop-Loss / Take-Profit werden beim Füllen automatisch gesetzt, und du bekommst eine Push-/E-Mail-Meldung
  (wenn Bot-Benachrichtigungen an sind).
* Reicht beim Füllen das Cash nicht (oder wurde die Position vorher verkauft), bleibt die Order mit rotem
  Hinweistext liegen, statt still zu verschwinden.
* **Circuit Breaker:** Bei *ACCOUNT BREACHED* lassen sich keine neuen Limit-Orders aufgeben, bestehende
  **Kauf-Limits bleiben geparkt** („Blocked — account breached“), **Verkaufs-Limits füllen weiter** — Risiko
  verringern bleibt immer erlaubt.

### Watchlist: Pre-Market & After-Hours
Die vor- und nachbörslichen Kurse stehen in der Watchlist schon seit v5.0 unter der jeweiligen Zeile (rechts
ausgerichtet, ☀️ / 🌙 + Kurs + Veränderung gegenüber dem regulären Schluss, Quelle: 1-Minuten-Kerzen mit
`prepost=True`). Neu ist nur das **Kürzel PRE / AFTER** neben dem Symbol, damit auf einen Blick klar ist, welche
Session gemeint ist. Drag & Drop und die ↑ / ↓-Sortierung bleiben unverändert.
*Grenze:* Die Zeile erscheint nur, wenn es in der laufenden Extended-Hours-Session wirklich einen Handel gab —
ohne vorbörslichen Umsatz liefert Yahoo keinen Kurs, dann bleibt die Zeile leer.

## Neu in v5.4 (Deutsch)

**Dateien:** hochladen — `app.py`, `backend.py`, `engine.py`, `mock_data.py`, `chart.py`,
`pulse_chart/index.html` (bei den letzten vier ändert sich nur die Versionsnummer, sie müssen aber zusammen
mit den anderen auf 5.4 stehen) — dann *Reboot app*. `pulse_list/index.html` ist unverändert (5.2, steckt
außerdem eingebettet in `chart.py`). Keine neuen Secrets.

### Demo: Zahnrad bündig mit der Kontoauswahl
* Das Zahnrad ist jetzt ein **17-px-Symbol** (gezeichnet statt Emoji, übernimmt die Themenfarbe) ohne
  Innenabstand — es wird nicht mehr vom Rand abgeschnitten, der versteckte Aufklapp-Pfeil nimmt keinen Platz
  mehr weg.
* Box und Auswahlfeld „Main account · $25,000“ haben **dieselbe Höhe (44 px), dieselbe Rahmenstärke und
  denselben Radius**; Ober- und Unterkante liegen exakt auf einer Linie.

### Demo: 8 Kennzahlen im festen 4 × 2-Raster
* Raster `repeat(4, 1fr)` mit 12 px Abstand — alle acht Kacheln gleich breit, hoch, gleicher Rahmen und Radius
  (auf dem Handy 2 × 4).
* **Win rate:** profitable geschlossene Trades ÷ alle geschlossenen Trades des Kontos (jeder Verkauf / jede
  Short-Eindeckung mit Ergebnis in der Trade History; Teilverkäufe zählen einzeln). Grün ab 50 %, darunter rot,
  0,0 % ohne Trades. Rechts klein „3 / 5“.
* **Risk-reward:** `1 : X.XX` = durchschnittlicher Gewinner ÷ durchschnittlicher Verlierer (rechts klein
  „Ø $110 / $75“). Ohne geschlossene Trades `1 : 0.00`, nur Gewinner bisher `1 : —`. Grün ab 1,0.
* Beide Werte sind kontoabhängig und ändern sich sofort, wenn ein Trade von Hand, per Stop-Loss oder
  Take-Profit geschlossen wird.

### Demo: linke Spalte unter „Manage bots →“ (zwei Karten, 16 px Abstand)
**Position size (Risiko- & Positionsrechner)**
* Schalter **„Use order-ticket price & stop“** (Standard an): Einstieg = Live-Kurs des Symbols im Order
  Ticket, Stop = dessen Stop-Loss (wenn eingeschaltet) — dann schreibgeschützt. Aus: beide Felder frei.
  Einstieg und Stop stehen nebeneinander, damit die Spalte kurz bleibt.
* **Max. Risiko pro Trade:** `% of equity` (Standard 1,0 %) oder fester Betrag in Kontowährung.
* Ausgabe live: **Positionsgröße** (Stück; Krypto mit 4 Nachkommastellen), **Positionswert**, **Risikobetrag**
  (+ % des Kontos) und Stop-Abstand. Reicht das freie Cash nicht, wird die Größe darauf begrenzt (mit Hinweis).
  EUR-Konten rechnen US-Werte mit dem EUR/USD-Kurs um.
* **„Use in order ticket →“** trägt Stückzahl, Seite *Buy* und den Stop-Loss (Schalter an) ins Order Ticket ein.

**Risk & exposure**
* **Open risk:** um wie viel das Konto fällt, wenn jeder Stop ab dem aktuellen Kurs ausgelöst wird (Betrag und
  % des Kontos). Positionen ohne Stop werden gelb gesondert genannt („ungeschützt“).
* **Buying power:** freies Cash plus Balken „gebunden vs. frei“ (Auslastung in %).

**🚨 Prop-Firm Circuit Breaker (Verlustlimit)**
* Pro Konto: Schalter an/aus, Zeitraum **Weekly** (ab Montag 00:00) oder **Monthly** (ab dem 1.), Limit als
  **fester Betrag** oder **% des Startkapitals**. Jedes Konto — auch jedes neue — startet mit **5.000** in seiner
  Währung, Schalter an.
* **Periodenverlust = realisierte Ergebnisse im Zeitraum + offener P/L aller Positionen.** Fortschrittsbalken
  „$1,240 / $5,000“: grün, ab 70 % gelb/orange, ab 90 % rot.
* Wird das Limit erreicht → **ACCOUNT BREACHED – loss limit exceeded**: rotes Banner im Risk-Panel und über dem
  Order Ticket, **alle Bots des Kontos sofort pausiert** (auch im Hintergrund beim nächsten 15-Minuten-Lauf;
  im Bot-Bereich steht „by circuit breaker“), **Buy/Sell und „Place order“ deaktiviert**, Bots lassen sich nicht
  wieder starten, neue Bots werden pausiert angelegt. Push-/E-Mail-Hinweis, falls Bot-Benachrichtigungen an sind.
* Die Sperre bleibt, auch wenn sich der Kurs erholt — bis du das Limit **ausschaltest**, **erhöhst** (es wird
  sofort neu geprüft) oder **„Account reset / start over“** drückst (Häkchen zur Bestätigung; löscht Positionen
  und Historie, die Limit-Einstellungen bleiben, Bots bleiben pausiert).
* Offene Positionen behalten ihre Stop-Loss-/Take-Profit-Orders und können in der Positionstabelle weiterhin
  geschlossen werden (Risiko verringern bleibt erlaubt).

### Hinweise
* UI-Texte sind wie im Rest der App englisch („Use in order ticket →“, „Account reset / start over“).
* Im Repo liegt die Anleitung derzeit als `README_1.md`; diese `README.md` kann sie ersetzen.

## Neu in v5.3 (Deutsch)

**Dateien:** alle hochladen — `app.py`, `engine.py`, `mock_data.py`, `chart.py`, `backend.py`,
`pulse_chart/index.html`, `pulse_list/index.html` — dann *Reboot app*. Keine neuen Secrets. Die
Drag-&-Drop-Verbesserungen aus v5.2 sind in diesem Paket enthalten (in deinem Repo lag noch 5.1).
Tipp: per *Add file → Upload files* (Drag & Drop) hochladen, nicht in den Web-Editor einfügen.

### Top Movers: breites Screening inkl. Pre-Market, Small-/Mid-Caps und Europa
* **Ganzes handelbares Universum statt nur Large-Caps:** Yahoos Screener *day gainers / losers*, *most
  actives*, *small-cap gainers*, *aggressive small caps*, *growth technology*, *most shorted* plus eigene
  Abfragen **ohne Mindest-Börsenwert und ohne 5-$-Grenze** (USA: NYSE / NASDAQ / AMEX · Europa: DE, GB, FR, NL,
  IT, ES, CH, Skandinavien, BE, AT, IE, PT, PL) plus die Werte, die bei Yahoo gerade *trending* sind.
  Varianten, Rechte, Units und ETFs werden aussortiert.
* **Vor- und nachbörslich:** `preMarketChangePercent` / `postMarketChangePercent` aus den Yahoo-Kursdaten
  (fehlen sie, werden sie aus den 1-Minuten-Kerzen mit Pre/Post-Market ergänzt). Bewegungen wie +20 % bis
  +400 % oder −20 % bis −60 % werden nicht mehr als „Datenfehler“ verworfen.
* **Sortierung strikt nach der größten absoluten Veränderung** der gewählten Sitzung, bei Gleichstand nach
  relativem Volumen (heutiges Volumen ÷ 3-Monats-Schnitt). Umschalter **Session / ☀️ Pre-market / 🌙
  After-hours** — automatisch passend zur Uhrzeit vorausgewählt.
* **Filter:** Markt (alle / USA / Europa), Größe (Small < 2 Mrd. $, Mid 2–10 Mrd. $, Large > 10 Mrd. $) und
  relatives Volumen (≥ 1,5× / 3× / 5×) für echte High-Momentum-Werte. Chips zeigen *small*, *penny* (< 1 $) und
  *EU*; in der Sitzungsansicht steht die vor-/nachbörsliche Bewegung zusätzlich darunter.
* **Live:** Das Panel lädt sich alle 90 Sekunden selbst neu (nur das Panel, nicht die Seite).
* *Ehrliche Grenzen:* Yahoo bietet keinen Screener, der direkt nach Pre-Market-Prozent sucht. Vorbörsliche
  Kandidaten kommen deshalb aus den Screenern (inkl. Small-Caps) und den Trending-Werten — ein Wert, der
  vorbörslich aus dem Nichts explodiert, erscheint, sobald er bei Yahoo trendet. Das Pre-Market-Volumen ist
  nicht Teil der Screener-Daten, der Volumenfilter gilt daher für die reguläre Sitzung.

### Earnings-Kalender: zusätzlich Magnificent 7 + 10 Mega-Caps
Neben deinen Watchlist-Werten (★) erscheinen immer: **Magnificent 7** (AAPL, MSFT, GOOGL, AMZN, NVDA, META,
TSLA — Schildchen *M7*) und **10 weitere Mega-Caps** (AVGO, TSM, BRK-B, LLY, JPM, WMT, V, ORCL, MA, NFLX —
Schildchen *MEGA*). Auch bei leerer Watchlist ist der Kalender damit nie leer.

### Filter nur noch bei Strategie 1
Regime-Filter und alle anderen Zusatzfilter gelten jetzt **nur für die erste Strategie** (🤖 Pattern breakout).
Bei Double Donchian, Flag, Ichimoku und WaveTrend entfallen überall:
* **Short Term:** keine Regime-Box, kein Vorfilter „Kurs ≥ 3 $ / Tagesplus / Börsenwert ≥ 300 Mio. $“, keine
  15-Minuten-Bestätigung. Gescannt werden die 150 liquidesten Aktien (nach Handelsvolumen in $) — die Strategie
  sucht ihr eigenes Setup in allen. Statt der 15-Min-Spalte steht dort die Richtung (LONG / SHORT).
* **Bots:** kein Regime-Filter, keine 15-Min-Bestätigung, kein Mindest-Bestätigungsscore, kein Mindest-
  Chance/Risiko — die Optionen erscheinen im Formular nur noch für die AI-Strategie. Bestehende Bots
  ignorieren alte Einstellungen dazu automatisch.
* **Backtest:** der Block „Confirmations“ (Wochentrend, ADX, Marktregime) ist weg.
* Die Bestätigungs-Checks (Trend, Indikatoren, Formationen) bleiben als **reine Information** sichtbar.

### Ichimoku: nur Gold, Silber, Öl und Bitcoin — Long **und** Short
* **Short Term** zeigt eine feste Marktübersicht: Gold (GC=F), Silber (SI=F), Rohöl WTI (CL=F), Bitcoin
  (BTC-USD). Jeder Markt steht immer in der Liste — ohne Signal mit dem Hinweis, wo der Kurs zur Wolke steht und
  was er für Long bzw. Short bräuchte.
* **Shorts überall:** Scan, Bots und Backtest — gespiegelte Regeln (Schluss unter der Wolke, Tenkan unter Kijun,
  Chikou darunter, Ausstieg beim Schluss über dem Kijun; Kijun-Bounce auch short).
* **Markt-Presets automatisch:** Gold/Silber 9/26/52 mit Wochen-Wolken-Regel (Long nur bei Wochenschluss über,
  Short nur unter der Wochen-Wolke), Öl 9/26/52 mit ADX ≥ 20, Bitcoin mit wählbarer Variante 9/26/52 · 10/30/60 ·
  20/60/120 (Standard 10/30/60). Diese Marktregeln sind jetzt **Teil der Ichimoku-Regeln selbst** (kein
  allgemeiner Filter mehr) und im Backtest abschaltbar. Hinweis: Gold/Silber waren in deiner ursprünglichen
  Vorgabe „nur long“ — jetzt handeln sie beide Richtungen; im Backtest kannst du „Long only“ wählen.
* **Backtest:** Wahl der Ichimoku-Strategie setzt sofort das Gold-Preset inkl. Instrument; jedes Preset
  wechselt das Instrument mit (GC=F, SI=F, CL=F, BTC-USD). Der Bitcoin-Varianten-Vergleich bleibt.

### Neu: deine Variante als zweiter Ichimoku-Modus — „Staged Kumo entry“
1. **Stufe 1 · in die Wolke:** Schluss wieder innerhalb der Wolke, nachdem der Kurs darunter geschlossen hatte
   → **⅓ der Position** (Short: Eintritt in die Wolke von oben).
2. **Stop für Stufe 1:** knapp unter der Wolkenunterkante (Short: über der Oberkante) — raus, wenn ein Schluss
   wieder aus der Wolke fällt.
3. **Stufe 2 · aus der Wolke:** Schluss über der Wolke (Short: darunter) → die **restlichen ⅔** (fehlte Stufe 1,
   werden nur die ⅔ eröffnet).
4. **Trailing:** Nach Stufe 2 laufen beide Teile mit dem Kijun — raus beim ersten Schluss auf der anderen Seite.
Umschaltbar in Short Term, im Bot-Formular und im Backtest. Der Backtest führt beide Teile als eigene Trades
(Seite „LONG · ⅓ / ⅔“), Ausstiegsgrund „Back out of the cloud“ bzw. „Close beyond Kijun“ — so siehst du direkt,
ob deine Staffelung auf Gold, Silber, Öl und Bitcoin besser abschneidet als der klassische Kumo-Breakout.

### Demo-Konto: Shorts, Futures, Bitcoin-Bruchteile
* **Short-Positionen** (für den Ichimoku-Bot): Der Positionswert wird als Sicherheit reserviert, fällt der Kurs,
  steigt der Gewinn. Stop liegt darüber und wird nur **nach unten** nachgezogen (Kijun bzw. Wolkenkante).
  Positionen und Historie zeigen *SHORT* / *COVER*, „Cover all“ schließt eine Short-Position von Hand. Shorts
  werden vom Bot verwaltet (das SL/TP-Formular gilt für Long-Positionen).
* **Stufe 2 wird zur bestehenden Position nachgekauft**, der gemeinsame Stop geht nie zurück.
* **Gold-, Silber- und Öl-Futures** sind handelbar (in Einheiten zum Futures-Preis — keine Kontraktgrößen oder
  Hebel), **Bitcoin in Bruchteilen** (4 Nachkommastellen), damit der Bot bei hohen Kursen überhaupt kaufen kann.
* Für die Wochen-Wolke laden Ichimoku-Bots jetzt 5 Jahre Tagesdaten (1 Jahr reichte dafür nicht).

**Getestet:** Meine frühere Testumgebung war nach einer Pause weg — ich habe sie neu aufgebaut. Streamlit,
Plotly und yfinance laufen dabei als Attrappen; die echte App wird pro Seite komplett durchlaufen (Markets,
Short Term, Demo, Backtest). Geprüft u. a.: Movers-Sortierung strikt nach |%|, automatische Pre-Market-Ansicht,
Markt-/Größen-/RVOL-Filter, Aussortieren von Varianten/Units/ETFs, Duplikate mit Pre-Market-Feld; Earnings mit
M7/MEGA/★ und leerer Watchlist; Ichimoku-Übersicht mit vier Märkten in beiden Modi; Donchian ohne Regime vs. AI
mit Regime; Bot-Formular je Strategie und Anlegen eines Ichimoku-Bots; Demo-Short mit Stufe-2-Nachkauf, Stop nur
nach unten, Eindecken mit korrekter Abrechnung; Backtest beider Modi long/short/beide inkl. Stufen und
Varianten-Vergleich. Ehrliche Grenzen: Die Yahoo-Abfragen sind gegen nachgebildete Antworten getestet (die
Feldnamen gegen die yfinance-Dokumentation geprüft), nicht gegen Live-Daten — Netzwerk ist hier gesperrt. Kurse
in den Tests sind synthetisch. Alle Module kompilieren auf Python 3.11.

---

## Neu in v5.2 (Deutsch)

**Dateien:** alle hochladen — `app.py`, `engine.py`, `mock_data.py`, `chart.py`, `backend.py`,
`pulse_chart/index.html`, **`pulse_list/index.html` (neu, 5.2)** — dann *Reboot app*. Keine neuen Secrets.
Tipp: per *Add file → Upload files* (Drag & Drop) hochladen, nicht in den Web-Editor einfügen.

### Watchlist-Sortierung per Drag & Drop: exakte Verschiebung statt Index-Tausch
Gilt für **beide** sortierbaren Listen — die Watchlist (Markets) und die Demo-Watchlist.

* **Exakte Array-Verschiebung (splice):** Beim Loslassen wird das gezogene Unternehmen an seinem alten
  Index entfernt und genau am Ziel-Index eingefügt —
  `const [moved] = list.splice(fromIndex, 1); list.splice(toIndex, 0, moved);`.
  Steht AAPL unter NVDA und wird eine Position nach oben über NVDA gezogen, rutscht NVDA genau eine Position
  nach unten. Von Platz 5 auf Platz 1 rücken die Plätze 1–4 um genau eine Stelle nach unten, alles danach
  bleibt unverändert. Die ↑/↓-Pfeile und die Tastatur nutzen dieselbe Funktion.
* **Was vorher falsch war:** Das Ziel wurde aus der *Mitte der gezogenen Zeile* berechnet, nicht aus der
  Position des Zeigers. Wer eine Zeile am Rand anfasste, landete eine Position daneben; zusätzlich rutschten
  die anderen Zeilen während des Ziehens weg, sodass die Zeile unter dem Zeiger nicht die Ziel-Zeile war.
  Im Test: 5 → 1 landete auf Platz 2, 1 → 0 bewirkte nichts, 0 → 4 landete auf Platz 3.
* **Jetzt gilt:** Ziel = die Zeile **unter dem Zeiger/Finger** — egal, wo man die Zeile angefasst hat. Die
  anderen Zeilen bleiben beim Ziehen still stehen.
* **Deutliche Drop-Zone-Vorschau:** Eine blaue Einfügelinie zeigt während des Ziehens exakt die Lücke, in die
  das Unternehmen einsortiert wird (beim Hochziehen über der Ziel-Zeile, beim Runterziehen darunter), links
  mit der **neuen Platznummer**. Die gezogene Zeile schwebt mit Schatten am Zeiger, ihr alter Platz bleibt
  blass und gestrichelt sichtbar. Über dem eigenen Platz verschwindet die Linie (= keine Änderung).
* **Abbrechen:** `Esc` während des Ziehens bricht ab, ebenso wenn der Browser die Geste übernimmt
  (z. B. Scrollen auf dem iPad).
* **Lange Listen:** Am oberen/unteren Rand scrollt die Liste von selbst weiter, auch wenn der Zeiger
  stillsteht — gleich schnell auf jedem Gerät.
* **Kein Zurückspringen:** Kommt direkt nach dem Verschieben noch eine verspätete Darstellung mit der alten
  Reihenfolge an (z. B. von einem laufenden Kurs-Update), bleibt die neue Reihenfolge stehen; frische Kurse
  werden trotzdem übernommen. Kurs-Updates, die *während* des Ziehens eintreffen, werden nach dem Loslassen
  angewendet.
* **Gespeichert wird ebenfalls exakt:** Die Verschiebung wird auch auf der gespeicherten Liste per ID
  nachvollzogen. Wurde in der Zwischenzeit (z. B. in einem anderen Tab) ein Unternehmen hinzugefügt oder
  entfernt, bleibt es an seinem Platz — früher wäre es ans Ende gerutscht.
* **Upload-sicher:** Liegt im Repo noch eine ältere `pulse_list/index.html` (z. B. 5.0), nutzt die App
  automatisch die in `chart.py` eingebettete neue Version. Die eingebettete Kopie steht weiterhin in kurzen
  Zeilen (max. 124 Zeichen).

**Getestet:** Im echten Browser alle 64 Start→Ziel-Kombinationen für beide Listen mit gemischten
Zeilenhöhen (☀️/🌙-Zeile), zufälligen Greif- und Ablagepunkten (Rand/Mitte, Logo/Name/Griff) — jede
Verschiebung exakt gleich splice; deine beiden Beispiele; Linie + Platznummer für jede Ziel-Zeile;
Esc und Gesten-Abbruch; 16-Zeilen-Liste mit Auto-Scroll über den sichtbaren Bereich hinaus; Touch
(Gedrückthalten + Ziehen); helles Design; verspätete Darstellungen. Dazu die bisherige Listen-Suite,
66 Szenarien in 4 Modi (u. a. exakte Verschiebung für jede Listenlänge ≤ 7 und jedes Start/Ziel-Paar,
gleichzeitiges Hinzufügen/Entfernen, Haupt- und Demo-Liste, alte Ordner-Datei) und 28 Chart-Schritte.
Alle Module kompilieren auf Python 3.9 und 3.11.

---

## Neu in v5.1 (Deutsch)

**Dateien:** `app.py`, `engine.py`, `mock_data.py`, `chart.py`, `backend.py`, `pulse_chart/index.html`
hochladen, dann *Reboot app*. `pulse_list/index.html` ist unverändert (bleibt auf 5.0). Keine neuen Secrets.

### Zwei neue Strategien — in Short Term, bei den Bots und im Backtest

**☁️ Ichimoku — Kumo-Breakout mit Kijun-Trail (und Kijun-Bounce)**
1. *Einstieg (Breakout, alles auf Schlusskursbasis):* Schlusskurs **über der Wolke** (über Senkou A **und**
   B), **Tenkan über Kijun**, **Chikou-Bestätigung** (heutiger Schluss über dem Schluss vor 26 Kerzen) und
   **nicht hinterherlaufen**: höchstens 2 ATR Abstand zum Kijun.
2. *Stop:* anfangs knapp unter dem Kijun (Kijun − 0,25 ATR).
3. *Trailing/Ausstieg:* Kein Kursziel — raus, **sobald ein Schlusskurs unter dem Kijun liegt** (verkauft wird
   zur nächsten Eröffnung, wie es auf Tageskerzen realistisch ist).
4. *Zweiter Einstieg (Kijun-Bounce):* Läuft der Trend (Kurs über der Wolke, Chikou frei), wird der Rücksetzer
   an den Kijun gekauft, sobald der Kurs **wieder über dem Tenkan schließt**. Abschaltbar.
5. *Markt-Presets* (im Bot-Formular und im Backtest wählbar): **Gold/Silber** 9/26/52, nur long, zusätzlich
   Wochenschluss über der Wochen-Wolke · **Öl** 9/26/52 long **und** short (gespiegelt), ADX > 20 ·
   **Bitcoin**: drei Varianten 9/26/52, 10/30/60, 20/60/120 — der Backtest kann sie **direkt vergleichen**
   (Checkbox „Compare the three Bitcoin variants“): gleiche Regeln, gleicher Zeitraum, eine Tabelle mit
   Trades/Trefferquote/Netto/Buy & Hold/Drawdown/Profitfaktor. Genau das, was deine zitierten Tests sagen:
   das Signal allein reicht nicht, der Vorteil kommt aus Filter, Stop und Trailing — hier sieht man es.
6. *Hinweis zu den Bots:* Der Bot zieht den Stop täglich auf den aktuellen Kijun nach (nur nach oben, nie
   runter) — eine Sicherheits-Vereinfachung der exakten „Schluss unter Kijun“-Regel. Der **Backtest**
   rechnet die exakte Regel.

**🌊 WaveTrend — Crosses + Volumen + Nadaraya-Watson-Envelope** (Design war mir überlassen; so funktioniert
sie am besten):
1. *Ausverkauf:* WaveTrend (10/21) unter −53 — es wird nur der ausgewaschene Rücksetzer gekauft, nicht jedes
   Kreuz.
2. *Am Band:* Der Kurs berührt oder unterschreitet das **untere Nadaraya-Watson-Band** (Gauß-Kernel,
   ±2,5-faches mittleres Fehlerband). Wichtig: **Endpoint-Methode ohne Repainting** — jede Kerze wird nur aus
   ihrer eigenen Vergangenheit gerechnet; das klassische NW-Envelope malt rückwirkend um und würde im
   Backtest schummeln (im Test nachgewiesen: Werte ändern sich nicht, wenn Zukunftsdaten dazukommen).
3. *Auslöser:* WaveTrend kreuzt über seine Signallinie **und** das Volumen liegt mindestens 1,2× über dem
   20-Tage-Schnitt — ohne Volumen kein Kauf.
4. *Ziele:* TP1 an der **NW-Mittellinie** (40 % Verkauf, Stop auf Einstand), Rest läuft zum oberen Band.
5. *Stop:* unter dem Tief des Rücksetzers; Ausstieg außerdem, wenn WaveTrend über null wieder nach unten
   kreuzt.

Beide Strategien haben wie die bisherigen: eigene Erklärkarte mit Regel-Schritten, Scan-Tabelle mit
Status (Breakout/Armed/Kijun-Bounce …), bewertete Bestätigungs-Checks (Multi-Timeframe, Indikatoren,
Formationen, Markt), eigene **Chart-Einzeichnung** (Wolke, Tenkan/Kijun, Breakout-/Bounce-Punkte bzw.
NW-Envelope, Mittellinie, Cross-Punkte, Stop) und volle **Bot**- und **Backtest**-Unterstützung
(im Backtest-Chart inklusive Wolke bzw. NW-Bändern und Exit-Gründen „Close below the Kijun“ /
„WaveTrend cross down“).

### Aufgeräumte, professionellere Charts
* **Kerzen zuerst:** Levels, Zonen und Formations-Flächen liegen jetzt **hinter** den Kerzen (zweistufiges
  Zeichnen) — keine zugedeckten Kerzen mehr. Linien von Formationen sind dünner gedeckelt und leicht
  transparent.
* **Dezentere Levels:** Support/Resistance feiner gestrichelt und blasser, Zonen-Füllungen und
  Stärke-Balken deutlich zurückgenommen.
* **Keine Label-Überlappung:** Alle Beschriftungen (Levels, Formationen, Strategie-Linien) laufen durch
  eine Spur-Verwaltung, die sie automatisch versetzt statt übereinander zu stapeln.
* **Bei aktiver Strategie-Zeichnung** wird zusätzlich entrümpelt: höchstens 3 starke Zonen, nur offene
  Order-Blocks — die Strategie steht im Vordergrund.

**Getestet:** 65 Szenarien in 4 Modi (online/offline × neue/alte Streamlit-Version) — darunter die
Ichimoku-Mathematik gegen Handrechnung (Wolken-Verschiebung ohne Blick in die Zukunft), alle vier
Einstiegsregeln einzeln, Bounce an- und abschaltbar, ATR-Abstandsregel, Presets inkl. automatischem
Umschalten der Felder, der Bitcoin-Varianten-Vergleich, die exakte Kijun-Exit-Regel im Backtest
(Schluss unter Kijun → Verkauf zur nächsten Eröffnung), Short-Spiegelung, Wochen-Wolken-Filter nur mit
abgeschlossenen Wochen, NW-Repaint-Freiheit, Volumen-Pflicht beim WaveTrend-Kauf und die kompletten
Bot-Abläufe (Kauf mit Kijun-Trail, Stop-Anhebung mit Log-Eintrag, Verkauf als „Trailing Stop“).
Dazu 28 Chart-Schritte im echten Browser und Render-Checks der neuen Zeichnungen („label problems:
none“). Ehrliche Einschränkungen: Der Plotly-Backtest-Chart läuft in der Testumgebung nur gegen eine
Attrappe, und die Chart-Screenshots nutzen synthetische Kursdaten.

---

## Neu in v5.0 (Deutsch)

**Dateien:** `app.py`, `engine.py`, `mock_data.py`, `chart.py`, `backend.py`, `pulse_chart/index.html` **und
`pulse_list/index.html`** hochladen (die alte `pulse_list`-Datei unbedingt ersetzen — liegt dort eine alte
Version, wird sie weiter benutzt), dann *Reboot app*. Keine neuen Secrets.
Neu: Die Listen-Komponente ist jetzt zusätzlich **in `chart.py` eingebaut** — fehlt der Ordner `pulse_list`
komplett, schreibt die App sie beim Start selbst. Drag & Drop funktioniert also in jedem Fall, und der alte
Hinweis „Upload pulse_list/index.html …“ ist entfernt.

### Vor- und nachbörsliche Kurse (wie TradingView)
* **Überall:** Markets (Indexkarten, großer Kurs-Kopf, Top Movers, Watchlist), Short Term (Tabelle und
  Detailkarte), Valuation-Kopf, Long Term (neue Spalte „Pre / post market“ bei den Cheap Companies) und
  Demo Account (Demo-Watchlist, Open Positions unter „Last“, Order Ticket neben „Price“).
* **Kennzeichnung:** ☀️ (gelb/orange) = Pre-Market 04:00–09:30 ET · 🌙 (blau/violett) = After-Hours ab
  16:00 ET. Nachts und am Wochenende bleibt der letzte 🌙-Kurs stehen — wie bei TradingView.
* **Darstellung:** Der reguläre Kurs steht groß darüber bzw. daneben (im Kopf mit „At close“, solange die
  Börse zu ist); die ☀️/🌙-Zeile zeigt Kurs + absolute und prozentuale Veränderung **gegenüber dem regulären
  Schlusskurs**, grün bei +, rot bei −, immer einzeilig (kein Umbruch, keine Überlappung, 12 px Abstand,
  in Tabellen rechtsbündig). Fährt man mit der Maus darüber, steht dort auch die Uhrzeit des letzten
  außerbörslichen Trades (ET).
* **Datenquelle:** letzte 1-Minuten-Kerze inklusive Pre/Post (höchstens ~60 s alt). Ausreißer über ±60 %
  werden verworfen; ohne Daten erscheint einfach keine Zeile. Mock-Kurse bekommen nie eine ☀️/🌙-Zeile.
* **Wichtig:** Gehandelt (Demo-Orders, SL/TP) wird weiterhin zum regulären bzw. Live-Kurs — die
  ☀️/🌙-Zeilen sind reine Anzeige.

### Tagesprozente repariert
Bisher konnten Kurs und Tagesprozent aus verschiedenen Quellen stammen — am deutlichsten im großen
Kurs-Kopf: Dort kam der Kurs nachbörslich schon vom After-Hours-Handel, der Prozentsatz aber vom regulären
Tag (oder umgekehrt). Jetzt gilt überall: **Kurs und Prozent sind immer dasselbe Paar** (letzter regulärer
Kurs ÷ Vortagesschluss), auch in den Short-Term-Zeilen (dort kommt das Prozent jetzt aus denselben
Tageskerzen wie der Kurs statt aus dem älteren Börsen-Screener). Alles Außerbörsliche steht getrennt in der
☀️/🌙-Zeile.

### Watchlist: flüssiges Sortieren
* **Ziehen am ganzen Eintrag:** Festhalten direkt auf Logo, Name oder Kurs — mit der Maus beginnt das
  Ziehen nach 6 px Bewegung (ein normaler Klick öffnet weiter den Chart), auf iPad/Handy mit
  **Gedrückthalten (~0,3 s) und Ziehen**; schnelles Wischen scrollt die Liste ganz normal. Der ⋮⋮-Griff
  zieht wie bisher sofort.
* Beim Ziehen hebt sich die Zeile mit Schatten und leichtem Zoom ab, die anderen Einträge weichen per
  Transition aus; am Rand scrollt die Liste automatisch weiter.
* **↑ / ↓ ohne Seiten-Reload:** Die Pfeile (und das Ziehen) sortieren nur noch innerhalb der Liste um und
  speichern die Reihenfolge **still** — die Seite wird nicht mehr neu aufgebaut und springt nicht mehr an
  den Anfang. Gespeichert wird sofort (Profil bzw. Demo-Konto) und bleibt beim Neuladen erhalten.
* Gilt für die Markets-Watchlist und „My demo watchlist“ im Demo Account.

### Demo Account: Zahnrad-Button
Der ⚙-Button neben dem Konto-Dropdown ist jetzt ein sauberes 44 × 44-px-Quadrat auf Höhe des Dropdowns,
das Zahnrad exakt zentriert (kein gequetschter Rand, der Dropdown-Pfeil im Button ist ausgeblendet).

**Getestet:** 63 Szenarien in 4 Modi (online/offline × neue/alte Streamlit-Version) — darunter
Seansphasen-Logik, ☀️/🌙 auf jeder Seite, Prozent-Konsistenz im Kopf und in den Short-Term-Zeilen,
stilles Sortieren ohne Rerun und die Byte-Gleichheit der eingebetteten Komponente; Browser-Test der Liste
(Ziehen am Logo/Namen mit Maus und Touch-Longpress, Wisch-Scroll bleibt erhalten, Klick öffnet weiter,
☀️/🌙-Zeile ohne Überlappung bei 330–760 px); 28 Chart-Schritte; Abstands-Tests. Die ☀️/🌙-Zeilen in den
Screenshots sind simulierte Daten (die Testumgebung hat keinen Live-Pre/Post-Feed).

---

## Neu in v4.9 (Deutsch)

**Dateien:** `app.py`, `engine.py`, `mock_data.py`, `chart.py`, `backend.py`, `pulse_chart/index.html` hochladen,
dann *Reboot app*. `pulse_list/index.html` ist unverändert. Keine neuen Secrets.

### Wählbare Strategien
In **Short Term**, bei den **Bots** und im **Backtest** kann jetzt gewählt werden, welche Strategie läuft:
*Pattern breakout* (die bisherige AI-Suche), **Double Donchian** und **Flag after a strong advance**.

**Doppelter Donchian (120 / 20)**
1. *Richtung:* Ein Schlusskurs über dem 120-Tage-Hoch gibt die Long-Seite frei. Sie bleibt frei, bis der
   Kurs unter dem 120-Tage-Tief schließt.
2. *Einstieg:* Solange die Richtung frei ist, wird jeder Schlusskurs über dem 20-Tage-Hoch gekauft.
3. *Stop:* am 20-Tage-Tief. Er wird täglich auf das neue 20-Tage-Tief angehoben und fällt nie.
4. *Ausstieg:* kein Kursziel – die Position endet, wenn der Kurs auf das nachgezogene 20-Tage-Tief fällt.

**Flagge nach starkem Anstieg**
1. *Anstieg:* mindestens 30 % in höchstens 40 Handelstagen (der „Mast“).
2. *Flagge:* 5 bis 15 enge Kerzen. Von mir ergänzt, weil die Definition das offen ließ: Rücksetzer höchstens
   25 % vom Hoch, höchstens die Hälfte des Anstiegs wird abgegeben, die Kerzen sind kleiner als im Anstieg.
3. *Einstieg:* Schlusskurs über dem Basis-Hoch mit mindestens 1,5-fachem Volumen (20-Tage-Schnitt).
4. *Stop:* knapp unter dem Tief der Flagge.
5. *Ausstieg (von mir ergänzt):* 40 % bei 2R, der Stop geht dann auf den Einstieg; der Rest läuft bis zum
   „Measured Move“ (Höhe des Anstiegs, ab dem Ausbruch gerechnet).

Alle Kanäle und Niveaus werden nur aus *früheren* Kerzen berechnet (kein Blick in die Zukunft).

### Short Term
* Unter „AI Opportunities“ gibt es den Umschalter **Strategy**. Jede Strategie zeigt ihre Regeln als
  nummerierte, farbige Schritte – in denselben Farben wie die Linien im Chart.
* Die Liste zeigt frische Ausbrüche zuerst (BREAKOUT / RETEST), danach Titel, die auf den Auslöser warten
  (ARMED = Richtung frei, 20-Tage-Hoch noch nicht gebrochen; FORMING = Flagge läuft noch) und laufende
  Trend-Trades (IN TREND).
* **Im Chart eingezeichnet:** beim Donchian das 120-Tage-Hoch (violett), das 20-Tage-Hoch (gelb, Kauf-
  Auslöser), das 20-Tage-Tief (rot gestrichelt, Stop), die grün hinterlegte Phase „Richtung frei“ sowie
  Kauf- und Verkaufspunkte der Regel; bei der Flagge der Mast, die Flaggen-Box, die Auslöse-Linie und der
  Stop. Jedes Teil trägt eine Beschriftung.
* **Confirmation checks:** jede Chance bekommt eine Prüfliste mit Punktzahl (0–100). Geprüft werden
  mehrere Zeitebenen (Wochentrend, Lage in der 52-Wochen-Spanne, Tagestrend, 15-Minuten-Chart), Indikatoren
  (ADX, RSI, MACD, Ausbruchs-Volumen, relative Stärke zum S&P 500, Stop-Abstand), Formationen und
  Niveaus (weitere Chartmuster, Platz bis zum nächsten Widerstand, Qualität der Flagge bzw. Alter des
  Trendsignals) und das Marktumfeld. Der Score der Liste = 40 % Setup-Qualität + 60 % Bestätigung.
  Die Prüfliste gibt es auch bei der bisherigen AI-Suche (eingeklappt; deren Score bleibt unverändert).

### Bots
* Im Formular „New bot“ stehen die beiden Strategien zur Auswahl; die Regeln werden direkt angezeigt.
* Neu: **Min. confirmation score** – der Bot kauft nur, wenn die Prüfliste diese Punktzahl erreicht.
* Der Donchian-Bot kauft ohne Kursziel, hebt den Stop täglich auf das neue 20-Tage-Tief an und verkauft
  nur dort (in der History „Trailing Stop triggered“). Mindest-R/R, ATR-Trailing und maximale Haltedauer
  gelten für ihn nicht. Der Flaggen-Bot kauft nur Ausbrüche mit Volumenschub.

### Backtest
* Neuer Schritt **Strategy**: „Custom rules“ (wie bisher), „Double Donchian“ oder „Flag after a strong
  advance“. Alle Parameter sind einstellbar (Kanal-Längen, Mindest-Anstieg, Flaggen-Länge, Volumen, erstes
  Ziel), beim Donchian auch Long / Short / beides.
* **Confirmations** zum Zuschalten: Wochen-Aufwärtstrend, ADX ≥ 20, S&P 500 über dem 50-Tage-EMA – so
  lässt sich prüfen, ob eine Bestätigung das Ergebnis wirklich verbessert.
* Im Preis-Chart werden die Kanäle bzw. Mast und Flagge mitgezeichnet; die Trade-Liste nennt den
  Ausstiegsgrund (Channel stop, Target 1 · 40 %, Target 2, Break-even stop). Gespeicherte Strategien
  merken sich Strategie und Parameter.

**Getestet:** 61 Szenarien in 4 Modi (online/offline × neue/alte Streamlit-Version), darunter Regeln,
Zustände, Stop-Nachziehen, Bot-Kauf und -Verkauf sowie Backtests beider Strategien; die Zeichnungen wurden
im echten Chart im Browser gerendert (keine überlappenden Beschriftungen); Abstands-Test der neuen Blöcke bei
1100 / 420 / 330 px. Nicht im Browser prüfbar war hier das Plotly-Preisdiagramm des Backtests (Plotly ist in
meiner Testumgebung nicht installiert) – es ist nur über die Test-Attrappe abgedeckt.

---

# Pulse — Market Dashboard (Streamlit) · v4.8

## Neu in v4.8 (Deutsch)

**Dateien:** `app.py`, `engine.py`, `mock_data.py`, `chart.py`, `backend.py`, `pulse_chart/index.html` und
**neu: der Ordner `pulse_list` mit der Datei `index.html`** (auf GitHub: *Add file → Create new file*, als Namen
`pulse_list/index.html` eingeben und den Inhalt einfügen, oder den Ordner hochladen) — dann *Reboot app*.
Keine neuen Secrets. Fehlt `pulse_list/index.html`, funktionieren die Watchlists weiter mit ↑ / ↓-Pfeilen
und zeigen einen Hinweis zum Hochladen.

### Watchlist: eigene Reihenfolge
* **Drag & Drop** über den dezenten Griff **⋮⋮** links neben Logo/Ticker – mit der Maus und auf dem Handy
  per Finger. Die anderen Zeilen rücken beim Ziehen sichtbar zur Seite; am oberen/unteren Rand scrollt die
  Liste automatisch weiter.
* **Kompakte Pfeile ↑ / ↓** rechts in jeder Zeile verschieben einen Eintrag um genau eine Position (oben bzw.
  unten ausgegraut). Tastatur: Griff anklicken, dann ↑ / ↓ / Pos1 / Ende.
* Gilt für die **Watchlist in Markets** (Klick auf Name/Preis öffnet weiterhin den Chart) und die
  **Demo-Watchlist** (pro Konto, mit × zum Entfernen).
* **Sofort gespeichert:** Hauptliste im Profil (eingeloggt → dauerhafter GitHub-Speicher, sonst in der
  Sitzung), Demo-Liste im jeweiligen Demo-Konto. Die Reihenfolge bleibt beim Neuladen, beim Wechsel der
  Reiter und beim Wechsel der Demo-Konten exakt erhalten; neu hinzugefügte Ticker landen am Ende.
* Auf schmalen Bildschirmen blendet die Demo-Liste rechte Spalten (z. B. „In account“) aus, statt Zahlen
  abzuschneiden.

### Demo Account: Stop-Loss & Take-Profit
* **Order Ticket (Kauf):** zwei getrennte Schalter **Take profit** und **Stop loss**. Eingeschaltet erscheint
  jeweils ein Preisfeld mit **− / +** (Schrittweite passend zum Kurs) und direkter Eingabe; Vorschlag +5 % bzw.
  −3 %. Direkt darunter steht dynamisch das erwartete Ergebnis **„Result: +$X.XX“ / „Result: −€X.XX“**
  (Stückzahl × Abstand zum aktuellen Kurs, in der Kontowährung, mit Prozent).
* **Stop-Typ:** *Regular* (fester Preis) oder *Trailing* (nachziehender Stop: der Abstand zum Kurs bleibt
  gleich, der Stop steigt mit jedem neuen Hoch und fällt nie). In der Tabelle mit ↗ markiert.
* Ungültige Werte (SL über bzw. TP unter dem aktuellen Kurs) werden direkt am Feld markiert und nicht
  angenommen.
* **Open Positions:** jede Position hat neben „Sell all“ einen Knopf **„SL / TP“**. Er öffnet den Bereich
  *Stop loss / take profit for open positions* mit genau dieser Position: dieselben Schalter, Felder und
  Ergebnis-Zeilen. **Schalter aus = Order sofort gelöscht**; Änderungen mit *Save orders* übernehmen. Das geht
  auch für Bot-Positionen – deine Werte ersetzen dann den Plan des Bots.
* **Automatische Schließung zum Live-Kurs:** Sobald der Kurs das TP- oder SL-Niveau erreicht oder
  überschreitet, wird die Position glattgestellt. Geprüft wird mit dem letzten 1-Minuten-Kurs (höchstens
  ~40 s alt): auf dem Server alle 30 Sekunden, beim Öffnen der Seite und alle 30 Sekunden, solange der Demo-
  Reiter offen ist. (Bisher: alle 15 Minuten auf geschlossenen 15-Minuten-Kerzen.)
* **Trade History** bekommt den Trade sofort, im Feld **WHY** mit „Take Profit hit“, „Stop Loss triggered“
  oder „Trailing Stop triggered“. **Cash** und **Realised P/L** werden im selben Moment aktualisiert; eine
  offene Demo-Seite lädt sich selbst neu und zeigt eine Meldung. Mit aktivierter Benachrichtigung „Demo
  trades“ kommt zusätzlich Push / E-Mail.
* Manuelle Demo-Orders werden jetzt ebenfalls zum 1-Minuten-Kurs ausgeführt.
* Hinweis: Streamlit Cloud legt die App nach längerer Inaktivität schlafen. Solange sie läuft, werden die
  Orders auch ohne geöffnete Seite überwacht; nach dem Aufwachen wird sofort zum aktuellen Kurs geprüft.

**Getestet:** alle 59 Szenarien in 4 Modi (online/offline × neue/alte Streamlit-Version), Browser-Test der
sortierbaren Liste (Maus- und Touch-Drag, Pfeile, Tastatur, Entfernen, Öffnen, Breiten 300–760 px, helles
Theme – keine Überschneidungen) und Abstands-Test der SL/TP-Bereiche bei 760 / 600 / 360 px.

---

# Pulse — Market Dashboard (Streamlit) · v4.7

## Neu in v4.7 (Deutsch)

**Dateien:** `app.py`, `engine.py`, `mock_data.py`, `chart.py`, `backend.py` und `pulse_chart/index.html` —
alle hochladen, dann *Reboot app*. Keine neuen Secrets.

* **Mehrere Demo-Konten.** Im Reiter *Demo* steht links oben die Kontoauswahl *Paper trading account* mit
  allen Konten (Name · aktueller Wert) und als letzter Eintrag **„+ Create account…“**. Dort vergibst du
  einen eigenen Namen (z. B. FundedAccount, Swing-Depot, CFD EUR), wählst die Währung ($ / €) und das
  Startkapital (10.000 / 25.000 / 50.000 / 100.000 / 500.000). Bis zu 12 Konten, Namen sind eindeutig.
* **Kein Datenverlust beim Wechseln.** Jedes Konto hat seinen eigenen Kontostand, offene Positionen,
  Stop-Loss/Take-Profit-Orders, Handelsverlauf, Equity-Kurve, Watchlist **und eigene Bots**. Beim Wechsel
  wird nur das aktive Konto umgestellt – nichts wird zurückgesetzt. Alles liegt im selben dauerhaften
  Speicher wie dein Profil (GitHub-Store aus v4.0) und übersteht Neustarts von Streamlit Cloud.
  Dein bisheriges Demokonto wird automatisch als **„Main account“** übernommen.
* **Zahnrad ⚙ neben der Auswahl:** das aktive Konto **umbenennen**, **zurücksetzen** (mit neuer Währung /
  neuem Startkapital; Name, Watchlist und Bots bleiben, Bots pausiert; andere Konten unberührt) oder
  **dauerhaft löschen** (mit Bestätigung; das letzte Konto lässt sich nicht löschen, nur zurücksetzen).
* **Stop-Loss / Take-Profit für manuelle Orders.** Im Order Ticket beim Kauf optional SL und TP angeben;
  sie werden wie die Bot-Orders alle 15 Minuten auf den geschlossenen 15-Minuten-Kerzen geprüft. Die
  Tabelle *Open positions* zeigt SL / TP, und unter „Stop-loss / take-profit for your manual positions“
  lassen sie sich nachträglich ändern oder entfernen.
* **Bots:** Neue Bots gehören zum aktiven Konto; der 15-Minuten-Lauf bedient alle Konten. Short Term und
  die Karte im Seitenmenü zeigen, welches Konto gerade aktiv ist; Bot-Benachrichtigungen nennen den
  Kontonamen.
* **Spacing:** Kontoauswahl, Zahnrad-Menü und Formular wurden im Browser-Nachbau (mit einem 32 Zeichen
  langen Kontonamen, auch bei schmaler Spalte) auf Überschneidungen geprüft – keine gefunden; „Create
  account“ und „Cancel“ stehen untereinander, damit in der schmalen Spalte nichts abgeschnitten wird.

---

# Pulse — Market Dashboard (Streamlit) · v4.6

## Neu in v4.6 (Deutsch)

**Dateien:** `app.py`, `engine.py`, `mock_data.py`, `chart.py`, `backend.py` und `pulse_chart/index.html` —
alle hochladen, dann *Reboot app*. Keine neuen Secrets.

* **Ursache der „klebenden“ / überlappenden Elemente behoben (alle Seiten).** Streamlit gibt jedem
  Markdown-Block einen negativen unteren Rand (−1 rem), um den Absatzabstand auszugleichen. Pulse baut fast
  alles aus HTML-Blöcken ohne Absatz – dadurch wurde das jeweils nächste Element nach oben gezogen, und mit
  dem engen Abstand aus v4.0 ragte es einige Pixel hinein (Kennzahlen-Leiste in den Tabellenkopf, Banner in
  die Badges, Text in Eingabefelder). Jetzt ist der Rand neutralisiert: Zwischen zwei Elementen liegt überall
  genau der Blockabstand (0,75 rem, auf Laptops 0,65 rem).
  Außerdem entfernt: drei Stellen mit negativem Abstand (Hinweiszeile unter den Wachstums-Eingaben im
  Value-Path, Fear-&-Greed-Beschriftung unter dem Tacho, „Peer source“ in Valuation) und der negative Rand
  unter allen Diagrammen. Lange Texte brechen in schmalen Spalten um, statt in Nachbar-Buttons zu laufen.
* **Demo-Bereich (und Bot-Bereich in Short Term) luftiger:** Abstand zwischen allen Elementen 1,05 rem,
  Beschriftungen haben Abstand zu ihren Feldern, Zeilen in Konto-Box und Tabellen sind höher.
* **Short Term – Regime-Banner:** eigener Block direkt **unter** den Regime-Filter-Badges (S&P 500, Nasdaq),
  16 px Abstand nach unten, Text bricht sauber um und bleibt im Banner.
* **Short Term – Kennzahlen-Leiste:** 16 px Abstand zum Tabellenkopf (SYMBOL, PATTERN, PRICE …).

---

# Pulse — Market Dashboard (Streamlit) · v4.5

## Neu in v4.5 (Deutsch)

**Dateien:** `app.py`, `engine.py`, `mock_data.py`, `chart.py`, `backend.py` und `pulse_chart/index.html` —
alle hochladen, dann *Reboot app*. Keine neuen Secrets.

* **Valuation: Sektion „Methods“ entfernt.** Die ganze Tabelle mit allen Zeilen (EV/EBITDA, Owner-earnings
  DCF, ROIC vs WACC, Mid-cycle earnings, Dividend discount, Market-implied path …) ist aus der Oberfläche
  **und** aus der Render-Logik raus. Die Referenzzeile *Market-implied path* wird gar nicht mehr berechnet.
  Der Prüf-Block (z. B. „Debt, Profit Growth & Consistency“) steht jetzt in voller Breite direkt unter der
  Modellauswahl.
  **Beibehalten:** *Blended Fair Value* samt Gewichtung — dort stehen weiterhin die beitragenden Methoden
  mit ihrem Anteil, weil du dir diese Erklärung in v4.0 ausdrücklich gewünscht hast. Sag Bescheid, wenn
  auch diese Zeilen verschwinden sollen.
* **Short Term, Detailkarte:** Unter „Sell 40 % at TP1 …“ ist jetzt deutlich mehr Abstand. „Why this
  opportunity is listed“ sitzt in einer eigenen, voll breiten Zeile; beim Ausklappen schiebt es den Button
  „Add to trade journal“ sauber nach unten, ohne in den Text darüber zu ragen.

---

# Pulse — Market Dashboard (Streamlit) · v4.4

## Neu in v4.4 (Deutsch)

**Dateien:** `app.py`, `engine.py`, `mock_data.py`, `chart.py`, `backend.py` und `pulse_chart/index.html` —
alle hochladen, dann *Reboot app*. Keine neuen Secrets.

* **Unternehmensübersicht:** Der Aufklapper heißt nur noch „About the company — details“. Die graue
  Quellenzeile („Sources: …“) über „Chart controls · period statistics“ ist entfernt.
* **Valuation:** Entfernt sind das Diagramm *Growth and Net Margin*, das Diagramm *Target-Margin DCF Path*
  und die Methode *Target-margin DCF* samt Erläuterung unter der Methods-Tabelle – aus Layout **und**
  Berechnung. *Forward P/E Comparison* steht jetzt in voller Breite.
  **Folge:** Beim Typ *Growth Tech* kommt der Fair Value nur noch aus „EV/Sales vs growth (peers)“. Gibt es
  zu wenige Vergleichsfirmen, zeigt Pulse dort keinen Mischwert.
* **Short Term – Karte der gewählten Aktie:** Unter Ticker, Firmenname und Status-Badge (z. B. BREAKOUT)
  stehen nur noch zwei Badges: der Formationsname (z. B. „20-day high breakout“) und „15m · confirmed“.
  Die Detailzeilen darunter sind entfernt.
* **Short Term – Filterleiste** (Universe, Price ≥ $3, Daily change +, Market cap ≥ $300M, Above 21 & 50 EMA,
  Top 20 by volume): volle Breite, sechs gleich breite Spalten, bündig mit dem Regime-Banner.
* **Demo:**
  * **Order ticket mit freier Suche:** Ticker oder Firmenname eintippen und direkt handeln – die Watchlist
    ist dafür nicht nötig. Darunter stehen Kurs, Orderwert, Cash danach und der eigene Bestand; „Quick
    pick“ füllt das Feld mit einem Klick aus Bestand oder Watchlist.
  * **Open positions** neu gestaltet: Zahlen rechtsbündig, Gewinn/Verlust grün bzw. rot mit Prozent-Badge,
    Summenzeile, „Sell all“ als dezenter Button in eigener Spalte.
  * **Settings:** Überschrift, „Account currency“ und „Starting balance of the demo account“ sind getrennte
    Blöcke mit festem Abstand; die Überlappung mit den Währungsschaltern ist behoben. Dieselbe Korrektur
    gilt für die anderen Kopfzeilen auf der Demo-Seite und für „Bot Profit“.

---

# Pulse — Market Dashboard (Streamlit) · v4.3

## Neu in v4.3 (Deutsch)

**Dateien:** `app.py`, `engine.py`, `mock_data.py`, `chart.py`, `backend.py` und `pulse_chart/index.html` —
alle hochladen, dann *Reboot app*. Keine neuen Secrets nötig.

* **Neues Design.** Karten haben farbige Verlaufsrahmen (je nach Theme), rundere Ecken und einen leichten
  Schein beim Darüberfahren. Buttons, Eingabefelder, Aufklapper und Umschalter sind abgerundet, der
  Haupt-Button hat einen Farbverlauf, Überschriften einen farbigen Akzent. Das Night-Theme hat jetzt einen
  dezenten farbigen Hintergrund. Alle sechs Themes (auch Weiß) haben eigene Rahmenfarben.
* **Menü links.** Markets, Valuation, Long Term, Short Term, Demo, Backtest und Forex & News stehen
  untereinander in einer Seitenleiste, gruppiert in *Main Menu*, *Trading* und *Other*. Darunter zeigt
  eine kleine Karte den Stand des Demokontos und die Zahl der laufenden Bots. Die Leiste lässt sich
  einklappen; auf schmalen Bildschirmen erscheinen die Reiter zusätzlich oben.
* **Neuer Reiter „Demo“ (Demokonto mit Spielgeld, echte Kurse).**
  * Links **Settings**: Startbetrag 10.000 / 25.000 / 50.000 / 100.000 / 500.000 in **$ oder €**. Ein
    Wechsel startet das Konto neu (Watchlist und Bots bleiben, Bots werden pausiert).
  * **Eigene Watchlist**: Firmen per Ticker oder Namen hinzufügen und entfernen (bis 40). Handelbar sind
    Aktien, ETFs und Krypto in USD oder EUR.
  * **Order ticket**: manuell kaufen und verkaufen, sofort zum letzten echten Kurs. Bei einem €-Konto wird
    mit dem aktuellen EUR/USD-Kurs umgerechnet.
  * Dazu Kontostand, Equity-Kurve, offene Positionen und der Handelsverlauf.
* **Short Term: automatische Trading-Bots.** Der Block ersetzt „My Open Trades“ (das manuelle Journal ist
  darunter eingeklappt noch da).
  * **Active bots**: Tabelle mit Wert, Gesamt-P/L, Tagesschnitt, letzter Prüfung und Status; Pause, Fortsetzen
    und Löschen direkt in der Zeile. Bis zu 8 Bots laufen gleichzeitig, jeder mit eigenen Positionen.
  * **New bot**: Strategie = **AI-Opportunities-Filter** oder **einer deiner eigenen Filter** (der aktuelle
    oder ein gespeicherter); Suchbereich = Demo-Watchlist oder ganzer Markt-Scan. Einstellbar sind Risiko je
    Trade, maximale Positionen, maximale Positionsgröße, Mindest-Chance/Risiko, Trailing-Stop und Haltedauer.
  * **Prüfung alle 15 Minuten**, jeweils kurz nach Schluss der 15-Minuten-Kerze:
    * *Kauf*, wenn die Strategie vollständig erfüllt ist. Beim AI-Filter heißt das: bullische Formation mit
      Ausbruch oder Retest, Kurs über EMA 21 / 50, 15-Minuten-Bestätigung, Chance/Risiko hoch genug, SPY und
      QQQ über ihrer 50-Tage-EMA. Stückzahl = Konto × Risiko % ÷ (Einstieg − Stop).
    * *Verkauf*: Stop-Loss; 40 % bei TP1 (der Stop rückt dann auf den Einstieg); der Rest bei TP2 oder über
      den ATR-Trailing-Stop; spätestens nach der maximalen Haltedauer. Nach einem Stop wartet der Bot einen
      Tag, bevor er dieselbe Aktie wieder kauft.
    * Gekauft wird nur während der US-Handelszeit; offene Positionen werden immer überwacht.
  * **Bot Profit** (Tagesgewinne als Säulen, All / 1w / 1m) und **Asset allocation** (Ring: Cash und
    Positionen) stehen rechts daneben, darunter die offenen Bot-Positionen und das Bot-Protokoll.
  * Neue Benachrichtigung **„Bot trades“**: jeder automatische Kauf und Verkauf, auf Wunsch per Push / E-Mail.

**Wichtig zu den Bots**

* Sie handeln ausschließlich im **Demokonto**. Pulse ist mit keinem Broker verbunden; es wird kein echtes
  Geld bewegt.
* Mit Beispieldaten (wenn Yahoo nicht antwortet) wird nie gehandelt.
* Die Kurse von Yahoo sind bis zu 15 Minuten verzögert; Ausführungen sind deshalb Näherungen ohne Gebühren
  und Slippage.
* **Streamlit Community Cloud legt die App schlafen, wenn sie längere Zeit niemand öffnet.** Dann prüfen
  auch die Bots nicht. Solange die App wach ist (ein Tab offen genügt), laufen sie alle 15 Minuten weiter,
  auch wenn du auf einer anderen Seite bist.

---

# Pulse — Market Dashboard (Streamlit) · v4.2

## Neu in v4.2 (Deutsch)

**Dateien:** `app.py`, `engine.py`, `mock_data.py`, `chart.py`, `backend.py` und `pulse_chart/index.html` —
alle hochladen, dann *Reboot app*. Alle Secrets aus v4.0 / v4.1 gelten weiter; zwei neue sind optional (unten).

* **Fundamentals: Quartale per Klick.** Ein Klick auf ein Geschäftsjahr in *Income Statement*, *Margins*,
  *Cash Flow* oder *Balance Sheet* ersetzt die 4-Jahres-Übersicht an dieser Stelle durch eine große
  Detailansicht: Q1–Q4 dieses Jahres, nur für die angeklickte Kategorie, in voller Breite. Sie enthält ein
  Säulendiagramm (Vorjahresquartal als Raute, noch nicht berichtete Quartale als Schätzbereich), Kacheln mit
  den Jahreswerten und eine Tabelle mit Veränderung zum Vorquartal und zum Vorjahresquartal (Margen in
  Prozentpunkten). Oben kannst du die Kategorie und das Jahr direkt wechseln. **✕ Close** oder ein erneuter
  Klick auf dasselbe Jahr bringt die 4-Jahres-Übersicht zurück. Die Bilanz-Quartale kommen aus den
  SEC-Meldungen (10-Q / 10-K), sonst aus Yahoo.
* **Short Term: keine Überlappungen mehr im Chart.**
  * Level, Stop, TP1 und TP2 stehen als farbige Schilder **direkt auf der Preisachse**. Die Achse wird so
    breit wie das längste Schild, damit nichts abgeschnitten wird.
  * Liegen Preise eng beieinander, werden die Schilder sauber versetzt und mit einer feinen Linie mit ihrem
    Preis verbunden. Das gilt auch für das Schild mit dem letzten Kurs.
  * Order-Block-, Support/Resistance-, Gap-, Dark-Pool- und Alarm-Beschriftungen laufen in einer eigenen
    Spalte am rechten Rand. Dort überlappen sie sich nie und sind jeweils mit ihrer Zone verbunden.
  * In der Standardansicht lässt der Chart rechts so viel Platz frei, dass diese Spalte keine Kerzen
    verdeckt. Wird es eng, nimmt sie automatisch die Kurzform (z. B. „Bull OB 2.4×“).
  * Die Y-Achse bezieht die Plan-Levels, nahe Order Blocks und Dark-Pool-Levels immer mit ein. Am Rand
    bleibt genug Abstand, damit kein Schild halb herausragt. Bei manuell gezoomter Achse wird ein Level
    außerhalb des Bildes mit ▲ / ▼ am Rand angezeigt.
  * Der Short-Term-Chart wächst mit der Bildschirmhöhe (ca. 84 % des sichtbaren Fensters, mindestens 700 px,
    Kursbereich mindestens 470 px). Passen die Beschriftungen trotzdem nicht hinein, wird er automatisch
    höher (bis 1180 px).
  * Formations-Beschriftungen suchen sich einen freien Platz.
* **Sentiment-Modul: Nachrichten + Community → ein Gesamtwert.**
  * **Market Sentiment** fasst Nachrichten und Community zu einem Wert von −100 bis +100 zusammen
    (Bullish ≥ +15, Bearish ≤ −15, sonst Neutral). Gewichtet wird nach Datenmenge. Darunter stehen der
    News- und der Community-Teilwert sowie eine Konfidenz („High“, wenn beide Seiten genug Daten haben und
    übereinstimmen).
  * **Live-News-Scanner** (alle 10 Minuten, auch automatisch, solange die Seite offen ist): Google News
    (Firmensuche, 7 Tage), Yahoo Finance, Seeking Alpha (Analysen / Blogs), Nasdaq und SEC EDGAR 8-K
    (offizielle Firmenmeldungen, nach Item gelesen, z. B. 2.05 Restrukturierung oder 4.02 korrigierte
    Abschlüsse). Optional kommen Finnhub Company News, Alpha Vantage (Nachrichten mit eigenem
    Sentiment-Score) und Brave News Search dazu.
  * Jede Meldung wird als *News*, *Press release*, *Blog / analysis* oder *Filing* markiert und nach
    Formulierungen bewertet, etwa „beats estimates“, „raises guidance“, „downgrade“, „cuts outlook“ oder
    „probe“. Neue Meldungen zählen stärker (Halbwertszeit ≈ 1 Tag), Pressemitteilungen etwas weniger.
    Doppelte Schlagzeilen aus mehreren Quellen werden zusammengelegt.
  * **X ohne X-API:** Ist der X-Zugang gesperrt oder nicht vorhanden, sucht Pulse über die Brave-Websuche
    nach aktuellen X-Posts zum Ticker und bewertet sie. Daneben laufen Finnhub Social Sentiment, Reddit
    (r/wallstreetbets, r/stocks, r/options) und StockTwits wie in v4.1.
  * **Hype-Indikator (getrennt von Bullish / Bearish):** eine Skala von 0–100 mit den Stufen Quiet, Normal,
    Elevated, High und Viral. Er speist sich aus diesen Treibern, die einzeln angezeigt werden:
    * Reddit-Rang und Anstieg der Erwähnungen (ApeWisdom)
    * Top 50 auf r/wallstreetbets (Tradestie)
    * Nachrichtenfluss im Vergleich zum 7-Tage-Schnitt (Google-News-Trend)
    * Tempo der X- und StockTwits-Nachrichten
    * StockTwits-Trendliste

    Bei *High* oder *Viral* erscheint über dem Bereich ein hervorgehobenes Banner.
  * **Im Hintergrund:** Der Monitor scannt die Watchlist-Aktien reihum. Wird eine davon *Viral*, kommt auf
    Wunsch eine Benachrichtigung, höchstens einmal pro Tag. Die neue Option heißt **„Viral buzz“** in den
    Benachrichtigungs-Einstellungen.
  * Unter **Sources & status** siehst du für jede Quelle, ob sie antwortet, wie viele Treffer sie liefert
    und welcher Schlüssel fehlt. Fällt eine Quelle aus, wird sie in wachsenden Abständen automatisch erneut
    versucht; die übrigen liefern weiter.

### Neue optionale Secrets (v4.2)

```toml
ALPHAVANTAGE_API_KEY = "…"   # alphavantage.co → kostenloser Key (25 Abfragen/Tag) — News mit Sentiment-Score
BRAVE_SEARCH_KEY     = "…"   # api-dashboard.search.brave.com — News-Suche + X-Posts per Websuche
# schon aus v4.1: FINNHUB_API_KEY (jetzt auch Company News), X_BEARER_TOKEN
```

Ohne diese Schlüssel funktioniert alles mit Google News, Yahoo, Seeking Alpha, Nasdaq, SEC, Reddit,
StockTwits, ApeWisdom und Tradestie. StockGeist ist **nicht** eingebaut: Die API-Endpunkte ließen sich nicht
öffentlich prüfen. ApeWisdom, Tradestie, Finnhub Social Sentiment und Alpha Vantage decken denselben Zweck ab.

---

# Pulse — Market Dashboard (Streamlit) · v4.1

## Neu in v4.1 (Deutsch)

**Dateien:** `app.py`, `engine.py`, `mock_data.py`, `chart.py`, `backend.py` und `pulse_chart/index.html` —
alle hochladen, dann *Reboot app*. Die Secrets aus v4.0 (unten) gelten unverändert weiter.

* **Earnings-Box unter dem Chart.** Sie steht nicht mehr über dem Chart, sondern direkt darunter, und ist
  deutlich kleiner: eine Zeile je Box statt einer Tabelle. Die Details (Analystenspanne, Anzahl der
  Analysten, Vorjahreswert, Veränderung zum Vorjahr) erscheinen beim Darüberfahren mit der Maus. Bei ≤ 5
  Tagen bleibt die Box rot.
* **Order Blocks haben eigene Farben.** Order Blocks sind jetzt violett (bullish) und pink (bearish) und
  zusätzlich schraffiert; Rechteck-Formationen sind türkis, die übrigen Formationen bleiben gelb,
  Support- und Widerstandszonen grün und rot. Unter dem Short-Term-Chart steht eine kleine Farblegende.
* **Sentiment: X und Ausweichquellen.** Mit `X_BEARER_TOKEN` wird X direkt gelesen. Ist der Zugang
  gesperrt oder das Limit erreicht, sagt die Anzeige das samt nächstem Versuch und probiert es automatisch
  in wachsenden Abständen erneut (5 min → 1 h). Währenddessen liefert **Finnhub Social Sentiment**
  (`FINNHUB_API_KEY`) die X- und Reddit-Zahlen, sodass die Stimmung weiter gemessen wird. Reddit und
  StockTwits laufen wie bisher und werden nach einem Fehler ebenfalls automatisch erneut versucht.
* **Benachrichtigungs-Einstellungen bleiben erhalten.** Jedes Häkchen im Menü (Price Alerts, Earnings
  Ahead, Earnings Results, Economic Data, Impulse Levels sowie Push / E-Mail / Browser) wird sofort im
  Konto gespeichert — auf dem Server und, wenn `[pulse_store]` eingerichtet ist, im privaten GitHub-Repo.
  Nach einem Neuladen, einem Neustart der App oder auf einem anderen Gerät sind sie wieder da. Neu ist
  **Impulse Levels**: frische Ausbrüche aus dem AI-Scan gehen auf Wunsch auch aufs Handy.
* **Quarterly Results als großes Diagramm.** Statt der Tabelle für ein einzelnes Jahr gibt es jetzt ein
  durchgehendes Säulendiagramm über alle Geschäftsjahre (4, 6, 8 Jahre oder alle). Oben wählst du, welche
  Kennzahlen die Säulen zeigen (Umsatz, Bruttogewinn, operatives Ergebnis, Nettogewinn, operativer
  Cashflow, Free Cashflow) und welche Reihe als Linie auf der rechten Achse läuft (EPS oder eine Marge).
  Noch nicht berichtete Quartale sind blass. Ein Klick auf eine Säule öffnet die Detailtabelle dieses
  Geschäftsjahres (aufklappbar unter dem Diagramm).
* **Earnings-Kalender nur mit der Watchlist.** Die Wochenübersicht zeigt ausschließlich Unternehmen von
  deiner Watchlist, mit erwartetem EPS und — bei bereits berichteten Tagen — dem tatsächlichen Wert samt
  Abweichung und ▲ / ▼. Ist die Watchlist leer, sagt der Kalender das.

---

# Pulse — Market Dashboard (Streamlit) · v4.0

## Neu in v4.0 (Deutsch) — bitte zuerst lesen

**Dateien dieser Version (alle hochladen, dann *Reboot app*):** `app.py`, `engine.py`, `mock_data.py`,
`chart.py`, **`backend.py` (neu)** und **`pulse_chart/index.html` (geändert)**. `requirements.txt` bleibt gleich.

### Secrets (Streamlit → App → Settings → Secrets)

Nur der erste Block ist nötig, damit Logins dauerhaft halten. Alles andere ist optional.

```toml
# 1) Dauerhafter Speicher — behebt „Passwort falsch“ nach Neustarts
[pulse_store]
repo  = "DEIN-GITHUB-NAME/pulse-data"     # privates Repository (mit README angelegt)
token = "github_pat_…"                     # Fine-grained Token: nur dieses Repo, Contents: Read and write

# 2) E-Mail (Code bei „Forgot password?“, Benachrichtigungen per E-Mail)
[pulse_mail]
user = "absender@gmail.com"
app_password = "abcd efgh ijkl mnop"       # Google-Konto → 2-Step Verification → App-Passwort

# 3) Owner-Schlüssel (Notfall: Owner-Login zurücksetzen)
[pulse_admin]
key = "mindestens-8-zeichen"

# 4) Impressum: Name und Anschrift (die beiden Kontakt-E-Mails stehen immer im Footer)
[pulse_imprint]
name = "Vorname Nachname"
address = "Straße 1, 12345 Ort"
# phone = "+49 …"

# 5) Optional: bezahlte Datenquellen
UNUSUAL_WHALES_TOKEN = "…"                 # Dark-Pool-Daten im Short-Term-Chart
X_BEARER_TOKEN = "…"                       # X (Twitter) für die Sentiment-Analyse
REDDIT_CLIENT_ID = "…"                     # falls Reddit den Server ohne App-Schlüssel blockiert
REDDIT_CLIENT_SECRET = "…"
```

### Login

* **Ursache des Fehlers „Passwort falsch“:** Streamlit Cloud löscht die Festplatte der App bei jedem Neustart
  und wenn die App einschläft. Logins lagen bisher nur dort (oder als alter Stand in den Secrets). Nach einem
  Neustart galt deshalb wieder ein altes Passwort, oder das Konto war weg. Mit `[pulse_store]` liegen Logins,
  Watchlist, Alarme und Einstellungen in einem privaten GitHub-Repository und überstehen Neustarts.
* Ohne `[pulse_store]` funktioniert alles wie bisher, aber nur bis zum nächsten Neustart. Der Owner sieht
  dazu einen Hinweis unter **A → Storage & email**.
* Die Passwortprüfung akzeptiert dasselbe Passwort auch dann, wenn ein Gerät Umlaute anders kodiert oder ein
  Leerzeichen anhängt. Die Fehlermeldung sagt jetzt, ob die E-Mail unbekannt oder das Passwort falsch ist.
* **Passwort vergessen:** E-Mail eingeben → 6-stelliger Code per E-Mail (15 Minuten gültig, einmal
  verwendbar) → neues Passwort. Den früheren Wiederherstellungscode gibt es nicht mehr.
* Einstellungen gehören jetzt zum Konto (nicht mehr zum Browser-Link): Watchlist, Alarme, Zeichnungen,
  Filter, Theme, Value-Path-Einstellungen, Benachrichtigungen.

### Benachrichtigungen (🔔 → „Send to my device“)

* **Wann:** Kursalarm ausgelöst (Glocken-Werkzeug im Chart) · Earnings einer Watchlist-Aktie in ≤ 5 Tagen und
  am Tag selbst · Earnings veröffentlicht (Beat / Miss mit Zusammenfassung: EPS, Umsatz, Net Income,
  Kursreaktion) · wichtige Wirtschaftsdaten veröffentlicht (Währungen aus dem Kalender).
* **Wohin:** Push aufs Handy / den Computer über die kostenlose App **ntfy** (Topic aus den Einstellungen
  abonnieren), E-Mail (wenn `[pulse_mail]` gesetzt ist), Pop-up im Browser solange Pulse offen ist.
* Geprüft wird alle 2 Minuten auf dem Server. **Grenze:** Streamlit legt die App nach etwa 12 Stunden ohne
  Besuch schlafen, dann wird nichts geprüft, bis jemand die Seite wieder öffnet.

### Earnings

* **Unternehmensübersicht (Markets und Valuation):** nächster Termin mit Tageszeit (vor Börsenöffnung /
  nach Börsenschluss), bestätigt oder erwartet, erwartetes EPS (Spanne, Analystenzahl), erwarteter Net
  Income (EPS-Schätzung × verwässerte Aktien), erwarteter Umsatz. Bei ≤ 5 Tagen ist der ganze Hinweis rot.
  Daneben der letzte Bericht mit **BEAT / MISS / IN LINE**. Quellen: Nasdaq-Earnings-Kalender und Yahoo
  Finance. Es werden keine Beispieldaten angezeigt; fehlt eine Quelle, steht das dort.
* **Earnings Calendar (Markets):** Montag bis Freitag, je Tag „Before Open“ und „After Close“, größte
  Unternehmen zuerst, Watchlist umrandet, Logos farbig, Wochenauswahl oben rechts. Die laufende Woche bleibt
  bis Freitagabend stehen und wechselt am Samstag (US-Zeit).

### Markets, Charts, Support & Resistance

* Der Chart läuft über die volle Breite und ist höher. Die Textzeilen im Chart (OHLC, SMAs, „Ranked S/R“)
  sind aus; im Indikator-Menü lassen sie sich als „Value legend“ wieder einschalten.
* Support & Resistance: nur noch Pivot, R1, S1 und das nächste offene Gap. Im Chart höchstens 4 Zonen
  (die nächste über und unter dem Kurs zuerst) und 2 Gaps.

### Short Term

* Klick auf eine Zeile springt zum **großen Chart** der Aktie. Eingezeichnet werden das Pattern aus der
  Tabelle (Dreieck, Rechteck, Staircase, Breakout) mit seinen Pivot-Punkten, die Plan-Linien (Level, Stop,
  Ziele), **Order Blocks** und **Käufe / Verkäufe mit mindestens doppeltem Durchschnittsvolumen** (▲ / ▼).
* **Unusual Whales:** Mit `UNUSUAL_WHALES_TOKEN` kommen die großen Dark-Pool-Abschlüsse der letzten 5
  Handelstage dazu (Preisniveaus im Chart, Summen am / über dem Ask und am / unter dem Bid). Die Daten gibt
  es bei Unusual Whales nur über eine kostenpflichtige API; ohne Token steht dort „Not connected“.
* **Community Sentiment:** Reddit (Finanz-Subreddits), StockTwits und, mit `X_BEARER_TOKEN`, X. Ergebnis:
  Bullish / Bearish / Neutral mit Score von −100 bis +100, dazu Hype (Reddit-Erwähnungen in 24 h, Veränderung,
  Rang; StockTwits-Beobachter). Aktualisierung alle 10 Minuten.

### Valuation

* **Value Path:** Startwerte kommen aus den neuesten Berichten des Unternehmens (SEC 10-Q / 10-K: letzte
  12 Monate, letzte Bilanz). Unter „Data basis“ stehen Wert, Zeitraum und Quelle jeder Zahl. Die
  Standardwerte für Peak- und Trough-Marge, Umsatzrückgang und Langfrist-Wachstum stammen aus den gemeldeten
  Jahren des Unternehmens. Ist die Datenquelle nicht erreichbar, wird die Bewertung angehalten statt mit
  Beispieldaten zu rechnen.
* Layout: Value-Path-Chart über die volle Breite, die beiden Tabellen darunter nebeneinander.

### Layout und Footer

* Kleinere Abstände zwischen allen Boxen, vor allem auf Laptops; Boxen in einer Zeile enden auf gleicher Höhe.
* Footer mit Impressum, Haftungsausschluss und Datenschutz-Kurzinfo auf jeder Seite, auch auf der Login-Seite.

---

*(Ab hier die bisherige Dokumentation, auf Türkisch.)*


Swing-trade paneli (koyu temalar + **White** açık tema). **Arayüz İngilizce** (v3.5). Bölümler: **Markets · Valuation ·
Long Term · Short Term · Backtest · Forex & News**. Eski Türkçe bağlantılar
(`?sec=Piyasalar` vb.) yeni bölümlere yönlenir.

Sayılar İngilizce biçimde gösterilir (1,234.56 · +6.76%), tarihler "Oct 26, 2026" şeklinde.
Koddaki açıklama satırları Türkçe kaldı; yalnızca ekranda görünen metinler çevrildi.

## Dosyalar — hepsi birlikte yüklenmeli

| Dosya | Görev |
|-------|-------|
| `app.py` | Arayüz |
| `mock_data.py` | Veri katmanı: önce gerçek veri (Yahoo Finance, CNN, ForexFactory, Nasdaq), alınamazsa etiketli örnek veri |
| `engine.py` | İndikatörler, filtre motoru, swing tarayıcı, backtest |
| `chart.py` | Grafik bileşeninin Python tarafı (veri + indikatör hesabı, alarm kontrolü) |
| `pulse_chart/index.html` | Grafik arayüzü: çizim araçları, zoom, indikatör ve alarm panelleri |
| `requirements.txt` | Bağımlılıklar (`yfinance>=0.2.54` önemli) |
| `.streamlit/config.toml` | Koyu tema |

`pulse_chart/index.html` ayrı bir klasörde durmalı. GitHub'da yeni dosya oluştururken
ad kutusuna `pulse_chart/index.html` yazman klasörü de oluşturur.
Dosya sürümleri uyuşmazsa uygulama hangi dosyanın eski kaldığını ekranda söyler — v3.7'den
itibaren `pulse_chart/index.html` de kontrol edilir (dosyanın başında `<meta name="pulse-ui">`).
Grafikte Türkçe yazı görüyorsan sunucudaki `index.html` eskidir.

## Giriş — kimlik doğrulama (v3.8, v3.9'da çok kullanıcılı)

Uygulama her açılışta **Pulse giriş ekranıyla** başlar (tasarım: *Pulse – App Entry*).

**v3.9 — sahip (owner) ve arkadaşlar:** ilk kurulumu yapan hesap **owner** olur. Owner sağ üstteki **A** kutusunda
**Users** bölümünü görür:

* **Add user:** arkadaşın e-postası → tek seferlik **geçici şifre** gösterilir. Arkadaş ilk girişte kendi
  şifresini seçer (ve kendi kurtarma kodunu alır).
* **Reset password:** arkadaş şifresini / kurtarma kodunu unuttuysa listeden seç → *Reset password* → yeni
  geçici şifre. Eski şifre ve eski geçici şifre hemen geçersiz olur; arkadaş geçici şifreyle girer ve
  **New password** ekranında yeni şifresini belirler. Owner hiçbir zaman arkadaşın şifresini görmez.
* **Remove user:** hesabı siler; açık oturumu da kapanır.
* **Owner kendi girişini unuttuysa:** kurtarma koduyla (*Forgot email or password?*) ya da Secrets'a eklenen
  **owner anahtarıyla**: `[pulse_admin]` altında `key = "en-az-8-karakter"` (veya `PULSE_ADMIN_KEY`). Bu
  anahtar sıfırlama ekranındaki "Recovery code (or owner key)" kutusuna yazılınca owner hesabı yeni
  e-posta/şifreyle sıfırlanır.
* Kalıcı saklama için Users altındaki *Keep logins after app restarts* bloğu tüm hesapları
  `[[pulse_users]]` olarak verir (yalnızca karmalar). Eski `[pulse_auth]` bloğu da owner olarak okunur.

* **İlk açılış:** henüz giriş bilgisi yoksa "First start" ekranı çıkar — e-posta ve şifre (en az 8
  karakter, iki kez) **bir kez** belirlenir. Ardından **kurtarma kodu** (ör. `K7QM-4TXR-9WPA-HN3E`)
  yalnızca bir kez gösterilir; indirilebilir. "I have saved my recovery code" işaretlenince uygulama açılır.
* **Sonraki açılışlar:** tam olarak bu e-posta ve şifreyle giriş gerekir (e-posta büyük/küçük harf
  duyarsız). Yeni sekme / yeni açılış her zaman giriş ister; açık oturumda **15 dakika** işlem yapılmazsa
  da yeniden giriş istenir. Oturum tarayıcıya bağlıdır — `?sid=` bağlantısını başka cihaza kopyalamak girişi
  atlatmaz. Çıkış: sağ üstteki **A** kutusunda *Sign out*.
* **Tarayıcıya kaydetme:** alanlar şifre yöneticisi için işaretli (`autocomplete="username"` /
  `current-password` / `new-password`). Başarılı girişten sonra Chrome / Edge "Şifre kaydedilsin mi?" diye
  sorar; sonraki açılışlarda alanlar otomatik dolar. **Giriş yine yalnızca *Sign in* düğmesine (ya da
  Enter'a) basınca olur** — otomatik doldurma uygulamayı kendiliğinden açmaz.
* **Şifremi / e-postamı unuttum:** giriş ekranındaki **Forgot email or password?** → kurtarma kodu + yeni
  e-posta + yeni şifre → *Reset and save*. Yeni bir kurtarma kodu gösterilir, sonra yeni bilgilerle giriş
  yapılır. Kod yanlışsa hiçbir şey değişmez.
* **Güvenlik:** şifre ve kurtarma kodu düz metin saklanmaz (PBKDF2-SHA256, 240.000 tur, rastgele tuz).
  Art arda 5 yanlış denemeden sonra giriş ve sıfırlama giderek uzayan sürelerle (30 sn → 15 dk) kilitlenir.
* **Nerede saklanır:** sunucuda `.pulse_auth.json`. **Streamlit Community Cloud'da bu dosya uygulama yeniden
  başlatılınca / yeniden deploy edilince silinir** — o zaman ilk kurulum ekranı yeniden çıkar. Kalıcı olması
  için kurulumdan sonra gösterilen bloğu (yalnızca karmalar, şifrenin kendisi değil) *App settings → Secrets*
  içine yapıştır:

  ```toml
  [[pulse_users]]
  email = "sen@ornek.com"
  role = "owner"
  password_hash = "pbkdf2_sha256$240000$…"
  recovery_hash = "pbkdf2_sha256$240000$…"

  [[pulse_users]]
  email = "arkadas@ornek.com"
  role = "user"
  password_hash = "pbkdf2_sha256$240000$…"
  recovery_hash = "pbkdf2_sha256$240000$…"

  [pulse_admin]
  key = "sadece-senin-bildigin-anahtar"
  ```

  Secrets doluysa uygulama ilk kurulum istemez. Sıfırlama yapılırsa yeni bilgiler dosyaya yazılır ve
  Secrets'taki bloğu yenisiyle değiştirmen istenir (yoksa yeniden başlatmadan sonra eski giriş geri gelir).
* **Kurtarma kodu da kaybolduysa:** arkadaşlar için owner *Reset password* yapar. Owner için: owner anahtarı;
  o da yoksa Secrets'taki `[[pulse_users]]` / `[pulse_auth]` bloklarını silip uygulamayı *Reboot* et (dosya da
  silinir) → ilk kurulum ekranı yeniden açılır.

Girişten sonra ilk sayfa hesaplanırken açılış ekranı ("Loading market data…") gösterilir.

## Grafik

- **Lookback period ve mum aralığı ayrı.** Üstteki *Lookback period* (1D · 5D · 1M · 3M · 6M ·
  YTD · 1Y · 2Y · 5Y · MAX) grafikte görünen dönemi seçer; yanındaki *Candle interval*
  (1m · 5m · 15m · 30m · 1H · 4H · 1D · 1W · 1M) o dönemin hangi mumlarla çizileceğini.
  Örnek: 1M + 4H = son bir ayın 4 saatlik mumları. Grafik açılışta tam o dönemi gösterir,
  geriye kaydırırsan daha eski veri de vardır. Altta dönemin açılış/yüksek/düşük/kapanışı ve
  **dönem getirisi** yazar. Yahoo'nun gün içi veri sınırı (1m ≈ 7 gün, 5–30m ≈ 60 gün,
  1H/4H ≈ 2 yıl) lookback'ten kısaysa grafik eldeki veriyi gösterir ve bunu bir notla söyler.
  Aynı kontrol Forex grafiğinde de var. Mum aralığı grafiğin içindeki saat ikonundan da seçilebilir.
  4 saatlik mumlar saatlik veriden seans başından itibaren 4'erli toplanır; haftalık ve
  aylık mumlar günlükten türetilir.
- **Çizim araçları** (sol şerit): Trend Tools (Lines, Channels, Pitchfork, Fibonacci),
  Chart Patterns (Elliott, Triangle, Head & Shoulders), Projection (Price/Date Range,
  Forecast, Long/Short Position), Brush (serbest çizim ve geometrik şekiller).
  Projection kutuları yarı saydamdır, altındaki mumlar görünür kalır.
- **Renk**: bir çizimi tamamladığında ya da üstüne tıkladığında renk paleti açılır —
  12 hazır renk, özel renk seçici, kalınlık, düz/kesik çizgi, öne getir, kopyala, sil.
  İndikatörlerin renkleri de Indicators panelinden değiştirilir.
- **Zoom**: fare tekerleği, çift tıklama, tablette iki parmak.
  **Uzaklaştırma**: sağdaki ＋ / − düğmeleri, sağ tık, Shift + çift tık, iki parmakla çift dokunuş.
  ⟲ görünümü sıfırlar. **Kaydırma her yöne**: grafiği sürükle (yukarı/aşağı da), sağdaki
  **▲ / ▼** düğmeleri, klavyede **↑ / ↓**, **Shift + tekerlek**; trackpad'de iki parmak sağa-sola ve
  yukarı-aşağı kaydırır, sıkıştırma (pinch) zoom yapar. Dikey kaydırınca otomatik ölçek kapanır,
  **A** düğmesi geri açar. Sağdaki fiyat ölçeğini dikey sürükleyerek daraltıp genişletebilirsin.
- **Tam ekran**: üst bardaki *Tam ekran* düğmesi (ya da F). Tarayıcı izin vermezse panel
  ekran boyuna büyür.
- **Grafik türleri**: mum, içi boş mum, çubuk, çizgi, alan, Heikin Ashi, hacim mumları.
- **Indicators** (arama kutusu var — isimle bul): SMA 20/50/100/200, Bollinger Bands,
  Supertrend, Volumatic VIDYA, Volatility Stop, Nadaraya-Watson Envelope, Ranked S/R Zones,
  **Price Gaps** (v3.7), Hacim, RSI, Stokastik, MACD, WaveTrend, ATR, Divergence.
- **Price Gaps**: doldurulmamış fiyat boşlukları kesikli kutu olarak çizilir — fiyatın altındaki
  boşluk destek (yeşil), üstündeki direnç (kırmızı). Kısmen dolan boşluk daralır, tamamen dolan
  silinir. Varsayılan: son 260 mum, en az %0,25 boşluk, en fazla 8 kutu. Hepsi gerçek fiyat verisiyle
  hesaplanır; periyot, eşik ve renkleri değiştirilebilir.
- **Alert**: fiyat koşulu (keser / üstüne çıkar / altına iner) ile uygulama içi alarm.
- Çizimler sembol bazında, indikatör ayarları ve grafik türü oturum boyunca saklanır.
- Klavye: Ctrl+Z geri al, Ctrl+Y ileri al, Delete seçili çizimi sil, Esc aracı bırak,
  F tam ekran, ← → kaydır, +/− zoom.

## Teknik Özet — A–Z notu

Piyasalar sayfasındaki Teknik Özet, **seçili grafik zaman dilimine göre** 0–100 arası bir
skor üretir ve bunu **A** (en güçlü alım) … **M/N** (nötr) … **Z** (en güçlü satım) harfine
çevirir. Altı grup, kural tabanlı puanlanır:

| Grup | Ağırlık | Nelere bakar |
|------|---------|--------------|
| Momentum | %25 | RSI(14) seviyesi ve yönü, MACD histogramı + kesişim yaşı, Stokastik %K/%D |
| Formasyon & uyumsuzluk | %20 | Çift dip/tepe, omuz-baş-omuz, üçgenler, bayrak; RSI uyumsuzlukları |
| Hacim | %20 | Göreli hacim, MFI, OBV eğimi |
| Risk / Ödül | %20 | En yakın S/R bandı ve SMA 50/200'e uzaklık; stop 0,5×ATR tabanlı |
| Trend & ortalamalar | %10 | SMA 20/50/100/200 dizilimi, Supertrend yönü, ADX gücü |
| Volatilite & konum | %5 | Bollinger %B, ATR uzaması, 52 haftalık aralıktaki yer |

Altındaki yorum da kural tabanlıdır: cümleler hesaplanan gerçek değerlerden kurulur,
dil modeli kullanılmaz. “Notun gerekçesi” bölümü her grubun neye baktığını ve kaç puan
kattığını gösterir. Yatırım tavsiyesi değildir.

**Yarım mum hacmi (v3.7).** Haftalık/aylık mumda (ve seans içindeki günlük mumda) son mum henüz
bitmediği için hacmi, mumun tamamlanan kısmına bölünerek tahmin edilir ("on pace, the bar is 25%
complete"). Ayın 5'inde aylık hacmin "ortalamanın 0,1 katı" görünmesi bu yüzden düzeldi.

**Indicators tablosu (v3.7) — grafikteki göstergeler değerlendirilir.** Grafikte açık olan her
gösterge kendi ayarlarıyla (periyot, eşik) Buy / Neutral / Sell olarak puanlanır ve yanında kısa
gerekçesi yazar: SMA'lar (fiyat üstünde mi + ortalama yükseliyor mu), Bollinger (%B, bant
daralması), Supertrend / VIDYA / Volatility Stop (yön ve kaç mumdur sürüyor), Nadaraya-Watson
(zarf dışı mı), Ranked S/R (desteğe / dirence yakınlık), RSI, MACD, Stokastik, WaveTrend, ATR
(volatilite, nötr), Divergence (son 15 mum), Hacim. **Varsayılanların dışında bir gösterge
eklemediysen** zaman dilimine göre otomatik bir set eklenir ("auto" etiketli):

| Zaman dilimi | Otomatik set |
|---|---|
| Gün içi (1m–1H) | EMA 9, EMA 21, seans VWAP, RSI 14, Stokastik, MACD, Bollinger, Hacim |
| Swing (4H, 1D) | RSI 14, MACD, Stokastik, Bollinger, ADX 14, SMA 20/50/200, Supertrend, Hacim |
| Pozisyon (1W, 1M) | SMA 10, SMA 40, RSI 14, MACD, ADX 14, Bollinger, Hacim |

**Support & Resistance** paneli klasik pivotların altında günlük grafikteki **doldurulmamış fiyat
boşluklarını** (son 12 ay) da listeler: aralık, fiyata uzaklık, tarih, boyut ve rolü (destek/direnç).

## Değer Analizi

Seçili sembolün değerlemesi; hepsi şirketin **yayımladığı finansal tablolardan** hesaplanır
(yıllık gelir tablosu, bilanço, nakit akışı — Yahoo Finance). ETF, endeks ve pariteler için tablo
yayımlanmadığından o sembollerde yalnızca fiyat tabanlı bölümler çalışır.

**Değer Notu (A–Z).** Teknik Özet'teki mantığın değerleme hâli — A ucuz, Z pahalı:

| Grup | Ağırlık | Nelere bakar |
|------|---------|--------------|
| Rakiplere göre çarpan | %25 | F/K, ileri F/K ve FD/FAVÖK'ün rakip medyanına primi |
| Kendi geçmişine göre | %15 | Son yılların F/K dağılımında bugünkü konum (yüzdelik dilim) |
| Büyüme | %20 | Ciro ve EPS bileşik büyümesi + analistlerin bu mali yıl EPS büyümesi beklentisi |
| Bilanço & kalite | %20 | Piotroski F, Altman Z, süreklilik kontrolleri, borç/özkaynak |
| Nakit üretimi | %20 | Serbest nakit akışı getirisi, nakit akışı/net kâr, hisse adedi değişimi |

**01 Temel Veriler.** Yıl yıl çubuk grafikler: gelir tablosu, marjlar, nakit akışı, bilanço,
büyüme oranları (ciro ve EPS, bir önceki yıla göre), borç ve nakit, hissedar getirisi (geri alım +
temettü). Altında cari oran, net borç/FAVÖK, faiz karşılama, aktif kârlılığı, kazanç kalitesi.

**Quarterly Results (v3.9).** Gelir tablosu / marj / nakit akışı / bilanço grafiklerinde **bir yıla tıklayınca**
(ya da paneldeki yıl seçiciden) o mali yılın **Q1–Q4 sonuçları** açılır: ciro (QoQ, YoY), brüt kâr ve marj,
faaliyet kârı ve marj, net kâr ve marj, seyreltilmiş EPS (YoY), faaliyet nakit akışı, capex, serbest nakit
akışı ve yanında yıllık toplam. Kaynak: **SEC 10-Q / 10-K** (companyfacts — birkaç yıl geriye); 4. çeyrek
10-K'da ayrı yer almadığı için **yıl − ilk üç çeyrek** olarak türetilir, nakit akışları yılbaşından bugüne
(YTD) farklarıyla hesaplanır (Δ işareti). SEC verisi yoksa Yahoo'nun son ~5 çeyreği. İçinde bulunulan yılda
henüz açıklanmamış çeyrekler **expected** (analist EPS/ciro ortalaması, aralık ve analist sayısıyla) ya da
*no estimate* olarak açıkça işaretlenir. Tıklama Streamlit ≥ 1.35 ister; eski sürümde yıl seçici çalışır.

**Analyst Ratings & Expectations (v3.9, Fundamentals'ın en altında).** Konsensüs notu ve dağılımı (Strong Buy …
Strong Sell, 3 ay önceye göre değişim), 12 aylık hedef fiyat aralığı (düşük · ortalama · yüksek, bugünkü fiyatın
yeri, ortalamaya göre potansiyel), beklentiler tablosu (bu çeyrek / gelecek çeyrek / bu mali yıl / gelecek mali
yıl: EPS tahmini ve aralığı, EPS YoY, ciro tahmini, ciro YoY, analist sayısı), son 90 günde tahmin revizyonları
(yukarı/aşağı) ve son not değişiklikleri (kurum, tarih, eski → yeni not, hedef fiyat).

**Where the Revenue Comes From (v3.7).** Gelirin hangi iş kolundan geldiği şirketin SEC'e verdiği
son yıllık raporun (10-K / 20-F) XBRL verisinden okunur: **ürün / hizmet** (ör. Subscription vs
Professional Services), **iş segmentleri** ve **coğrafya** — son mali yıl tutarı, toplam içindeki
payı, yıllık büyümesi; satırın üstüne gelince 3 yıllık geçmişi. Abonelik / tekrarlayan gelir satırı
varsa payı ayrıca yazılır. Yanda **Operating metrics**: şirketin raporlarında etiketlediği müşteri,
abone, üye, mağaza gibi sayılar ve **kalan edim yükümlülükleri (RPO — sözleşmesi yapılmış ama
henüz faturalanmamış gelir)** ile **ertelenmiş gelir**; 10-Q daha yeniyse ondan alınır, yıllık
değişimiyle. Sınırlar: yalnızca SEC'e rapor veren şirketler (yabancı borsalar, ETF'ler yok); pek
çok şirket abone / ARR gibi metrikleri yalnızca bilanço sunumunda verir — XBRL'de etiketli değilse
görünmez, panel bunu söyler. SEC her istekte bir tanıtıcı (User-Agent) ister; istersen Streamlit
*Secrets* içine `SEC_USER_AGENT = "Adın e-posta@adresin"` ekleyebilirsin.

**02 Valuation Model — şirket tipine göre değerleme (v3.6).** Önce şirket dört tipten birine
otomatik atanır; tip panelin başında gerekçeleriyle (endüstri, ciro büyümesi, capex/ciro, Ar-Ge/ciro,
beta, temettü verimi, marj aralığı) yazar ve *Valuation model* kutusundan elle değiştirilebilir
(hisse başına saklanır).

Sınıflandırma sırası: (1) elle derlenmiş rakip grubu — ör. Memory → Cyclical, GPU/foundry/ekipman/
analog → Capital Intensive, bulut-yazılım ve internet → Growth Tech, ilaç → Defensive; (2) Yahoo endüstrisi
(çelik, petrol, kimya, otomotiv, havayolu, banka → Cyclical; içecek, ev ürünleri, tütün, kamu hizmetleri,
REIT, sigorta → Defensive; yazılım, internet → Growth Tech; yarı iletken, donanım, telekom, havacılık-uzay
→ Capital Intensive); (3) ikisi de yoksa finansal ölçütler. Düzeltmeler: büyümesi %25+ ve Ar-Ge'si
%10+ olan "defansif" (ör. LLY) → Growth; betası 1,5+ olan "defansif" endüstri şirketi (ör. SoFi) →
ölçütlere göre; büyümesi %10'un altında, Ar-Ge'si düşük "growth" endüstrisi şirketi → temettü/capex'e göre.

İskonto oranı **CAPM**: ABD 10 yıllık tahvil faizi (canlı, `^TNX`) + beta × %5 hisse risk primi.
Firma düzeyindeki yöntemlerde WACC (özkaynak/borç ağırlığı, borç maliyeti = faiz gideri ÷ borç, %21 vergi).

| Tip | Yöntemler (değer aralığı) | Kontroller |
|-----|---------------------------|------------|
| Cyclical & Commodity | Döngü ortası kâr (medyan net marj × trend ciro × döngü ortası P/E), P/B ↔ döngü ortası ROE | Marjın kendi aralığındaki yeri, 90 günlük tahmin revizyonu, P/B'nin geçmişteki yeri, net borç/FAVÖK, zarar yılları |
| Defensive | 2 aşamalı temettü indirgeme, temettü verimi bandı, P/E'nin kendi geçmişi, serbest nakit akışı DCF | Ciro ve EPS büyümesi hızlanıyor mu, brüt/faaliyet/net marj eğilimi, kâr sürekliliği, dağıtım oranı, FCF'nin temettüyü karşılaması, net borç/FAVÖK, temettü büyümesi |
| Growth Tech | Hedef marj DCF (ciro azalan hızla büyür, FCF marjı hedefe yaklaşır), rakiplerde EV/Satış ~ büyüme doğrusu | Rule of 40, büyüme eğilimi, brüt marj, Ar-Ge, hisse bazlı ödeme, seyreltme, nakit pisti, tekrarlayan gelir göstergesi; ters DCF: fiyatın ima ettiği büyüme |
| Capital Intensive & Hardware | FD/FAVÖK (rakip + kendi geçmişi), ROIC − WACC ekonomik kâr, sahip kazancı DCF (bakım capex'i ≈ amortisman) | Net borç/FAVÖK ve eğilimi, borç/özkaynak, faiz karşılama, **kâr büyümesi vs borç büyümesi**, FCF sürekliliği, FAVÖK marjı istikrarı, capex yoğunluğu, ROIC vs WACC, **tekrarlayan gelir göstergesi** |

*Tekrarlayan gelir göstergesi*: Yahoo abonelik payı vermediği için bilançodaki ertelenmiş gelir
(peşin tahsil edilen abonelik/bakım) ciroya oranlanır ve büyümesi ciro büyümesiyle karşılaştırılır.

**Harman değer**: yöntemlerin ağırlıklı ortalaması (ağırlıklar tabloda). Sonucu bugünkü fiyatın 6
katından uzak olan yöntem bozuk girdiye işaret ettiği için harmana katılmaz ("excluded"). "Market-implied
path" (analist EPS × bugünkü ileri çarpan) yalnızca referanstır. Grafikler: yöntem aralıkları (futbol sahası)
ve tipe özel tek grafik — Cyclical: uzun dönem fiyat döngüleri; Defensive: temettü verimi bandı ve 10Y faiz;
Growth: hedef marj DCF patikası; Capital: FAVÖK, toplam borç ve net borç/FAVÖK.

**Döngü zamanlaması (Cyclical).** İki bağımsız tahmin: (1) fiyat döngüsü — uzun fiyat geçmişinde en az
%25–45'lik (oynaklığa göre) dönüşlerle bulunan tepe/diplerin medyan süresinden sıradaki dönüş penceresi;
(2) kâr döngüsü — analistlerin FY0/FY+1 EPS büyümesi (yavaşlıyorsa kâr zirvesi yakın), marjın kendi
aralığındaki yeri ve tahmin revizyonları; fiyat genelde kâr dönüşünden 3–9 ay önce döner. İki pencere
örtüşürse tek pencere, örtüşmezse ikisi ayrı gösterilir. Aşama: Early/Mid/Late upswing, Early downswing
(fiyat kârdan önce dönmüş), Downswing, Bottoming. Kâr zirvesi tahmini değer patikasının varsayılan zirve
yılı olur. Bu bir tarih kehaneti değil, aralıktır.

**Değer patikası — sürücü modeli (v3.9).** Patika artık yalnızca EPS büyümesiyle değil, şirketin
tablolarından kurulan bir **sürücü modeliyle** hesaplanır (açılır bölüm: *Value path (revenue · margin · debt ·
capex model)*; Cyclical'da açık gelir):

* **Ciro** her yıl önceki yıl × (1 + **YoY büyüme**). Analist yıllarında analist ciro tahmini; sonrasında
  ayarlar. **Model Settings → Revenue growth per year** satırında her mali yıl için büyüme **elle yazılabilir**
  (ör. döngüsel şirkette "FY2028 %35, FY2029 %20"); girilen değer "your input" olarak saklanır, *Reset* ile
  varsayılana döner. Varsayılanlar: döngüselde zirveye kadar **Upswing growth**, zirveden sonra *Revenue drop
  after peak* (iki yılda), sonra **Long-term growth** (dipten sonraki trend büyümesi); döngüsel olmayanda
  Long-term growth.
* **Faaliyet marjı:** analist yıllarında analist EPS'ini veren marj (EPS = konsensüs). Sonra döngüsel olmayanda
  3 yılda **Target op. margin**'e; döngüselde zirveye doğru **Peak op. margin**'e, düşüşte ciro düştükçe
  **Trough op. margin**'e (faaliyet kaldıracı: EPS ciroden daha çok düşer).
* **Faiz:** net borç × borç maliyeti (net nakitte risksiz faizle faiz geliri) · **vergi:** son yılların
  medyanı · **hisse sayısı:** *Shares / yr %* (− = geri alım, + = seyreltme) → **EPS**.
* **Capex % revenue**, D&A ve işletme sermayesi (ciro değişiminin %5'i) → **serbest nakit akışı**; FCF'nin
  dağıtılmayan kısmı **net borcu** azaltır (net borç / FAVÖK tabloda).
* **Valuation lens:** P/E (EPS × F/K), EV/EBIT ((EBIT × çarpan − net borç) ÷ hisse — borç ve nakit doğrudan
  etki eder) ya da **Blend** (ikisinin ortalaması, varsayılan). İki çarpan da bugünkü fiyata FY0 ile
  kalibre edilir → FY0 değeri ≈ bugünkü fiyat.
* **Model Drivers** tablosu her yılı satır satır gösterir: ciro, büyüme ve kaynağı, marj, EBIT, net faiz,
  net kâr, hisse, EPS, EPS YoY, capex, FCF, net borç, net borç/FAVÖK, P/E değeri, EV/EBIT değeri ve sonuç
  (Bear/Base/Bull seçilebilir). Kötümser: en düşük analist tahminleri, büyüme 3 puan (veya %30) düşük,
  model marjları −%10, çarpan −%15; iyimser tersi.
* Döngüsel zirve kuralı aynen geçerli: seçilen *Earnings peak* yılında EPS ve değer tam zirvede.
* Şirketin finansal tabloları yoksa eski EPS modeli (aşağıda) kullanılır.

**EPS modeli (v3.8, tablolar yoksa yedek)** — **mali yıl bazında ve yıllık (YoY) büyümeyle**:

* **Değer_FY = o mali yılın EPS'i × çarpan.** Kâr ve çarpan aynı yıla aittir; grafikte her nokta mali yıl
  sonuna oturur. Çarpan bugünkü fiyata içinde bulunulan mali yılın (FY0) EPS'iyle kalibre edilir, bu yüzden
  FY0 değeri = bugünkü fiyat. Çok yıllık ortalama / "piyasanın ufku" penceresi ve CAGR kaldırıldı;
  tabloda her yıl için **YoY** değişim (EPS ve değer) yazar.
* **EPS:** ilk iki yıl analistlerin mali yıl tahminleri (`0y`, `+1y`; taban = ortalama, kötümser = en düşük,
  iyimser = en yüksek). Sonraki her yıl = önceki yıl × (1 + **Long-term growth (YoY)**). Kaydırıcı artık
  **−%20 … %150** (güçlü büyüme dönemleri için %100 üstü). Varsayılan: son analist yılının YoY büyümesi,
  yoksa son raporlanan yılın EPS büyümesi.
* **Döngüsel mod — zirve tam seçilen yılda:** *Earnings peak* (FY0 … FY0+4) hangi yıl seçilirse değer
  patikasının en yüksek noktası **tam o yıldır** (her üç senaryoda; çeyrek görünümünde o yılın 4. çeyreği).
  Zirveye kadar EPS azalmaz (gerekirse "held" etiketiyle önceki yılın üstünde tutulur), zirveden sonra
  seçilen oranda iki yılda geriler ve ufuk içinde zirvenin altında kalır. Zirveden sonraki yıllar için
  analist tahmini daha yüksek olsa bile düşüş modeli geçerlidir ("post-peak" etiketi; Micron'da zirve FY2028
  seçilince FY2029'dan itibaren değer düşer). Hedef çarpana kayış döngüselde zirveden sonra başlar; bu kayış
  bir yılı zirvenin üstüne itseydi o yıl zirvenin hemen altına çekilir ve not düşülür.
* **Model Settings:** döngüsel mod, kâr zirvesi yılı, zirve sonrası düşüş, uzun vade büyüme (YoY), hedef
  çarpan (v3.9'da + yıl yıl ciro büyümesi, marjlar, yükseliş büyümesi, hisse değişimi, capex, mercek).
  Ayarlar hisse başına saklanır.

**Quarter by Quarter (v3.8).** Değer patikasının altında: önce **mali yılı** seç (FY2026 · reported, FY2027,
FY2028 …), sonra **çeyreği** (Full year · Q1 · Q2 · Q3 · Q4). Seçim değer grafiğinde de vurgulanır (yıl
gölgeli, çeyrek elmas işaretli; noktalı çizgi çeyrek çeyrek değer). Tabloda her çeyrek için: bitiş tarihi,
EPS (tahminlerde kötümser–iyimser aralığı), **QoQ** (önceki çeyreğe göre), **YoY** (geçen yılın aynı
çeyreğine göre), ciro, TTM EPS, değer (TTM EPS × o tarihteki çarpan; 4. çeyrek = yıllık değer; geçmiş
çeyreklerde gerçek hisse fiyatı) ve **kaynak**:

| Kaynak | Ne demek |
|---|---|
| reported | Şirketin açıkladığı EPS (Yahoo `earnings_history`, analist tahminiyle aynı baz; yoksa GAAP) — beklenti ve sürpriz yüzdesiyle |
| analyst | Henüz açıklanmadı: sıradaki iki çeyrek için analist ortalaması (analist sayısı, en düşük–en yüksek, ciro tahmini, sonraki bilanço tarihi) |
| model | Henüz açıklanmadı ve analist çeyrek tahmini yok: o yılın EPS'inden bilinen çeyrekler çıkarılır, kalan geçen yılın aynı çeyrekleri oranında dağıtılır (her çeyrek aynı YoY büyür). Toplam = yıllık EPS |

Gelecek bir çeyrek seçildiğinde ("2027'ye tıklayınca") rakamın bir **beklenti** olduğu ve nereden geldiği
açıkça yazar.

Grafikler: değer patikası (kötümser–iyimser aralığı dolgulu), yıl yıl değer + çarpan tablosu,
mali yıl EPS tablosu (analist / model etiketli), **duyarlılık ızgarası** (döngüselde zirve sonrası
ciro düşüşü × hedef F/K, değilse uzun vade büyüme × hedef F/K; sürücü modeliyle), EPS geçmişi ve projeksiyonu
(kâr zirvesi işaretli), **nakit akışı iskontosu** (10 yıllık DCF + **ters DCF**) ve **tarihsel F/K
bandı**. (v3.7'de *Valuation Range by Method* ve *Building Blocks of the Path* grafikleri kaldırıldı;
yöntem aralıkları Methods tablosunda duruyor.)

**03 Rakiplere Göre Konum.** Rakipler önce elle derlenmiş sektör gruplarından gelir — aynı ürünü
satan, gerçekten rekabet eden şirketler, yabancı borsalardakiler dahil. Örneğin Micron için
SK Hynix (`000660.KS`), Samsung Electronics (`005930.KS`), Nanya (`2408.TW`), SanDisk (`SNDK`),
Kioxia (`285A.T`). Grupta olmayan hisselerde NASDAQ'ın endüstri sınıfı, o da yoksa sektör ETF'i
kullanılır. Kaynak başlığın altında yazar; **Rakipleri düzenle** ile liste değiştirilebilir
(hisse başına saklanır). Yabancı şirketlerin piyasa değeri dolara çevrilir. Borsada işlem görmeyen
şirketler (ör. CXMT) eklenemez.
Büyüme / çarpan haritasında yatay eksen **ileri EPS büyümesi** (önümüzdeki mali yıl tahmini ÷ son
12 ay EPS), dikey eksen ileri F/K, daire büyüklüğü piyasa değeri; kesikli çizgi rakiplerin eğilimi.
Tabloda F/K, ileri F/K, PEG (ileri), FD/FAVÖK, ileri EPS büyümesi ve net marj rakip medyanına göre
renklendirilir. Altında hissenin kendi tarihsel F/K bandındaki yeri, ileri F/K çubukları ve
büyüme / net marj karşılaştırması.

**04 Döngüsellik.** Beta, düşüşte/yükselişte yakalama oranı (SPY referans), yıllık oynaklık,
ciro ve EPS büyümesinin oynaklığı, son %15+ düşüş dönemleri ve toparlanma süreleri.
Grafikler: hisse ile S&P 500'ün son 3 yılı (başlangıç = 100), zirveden uzaklık (hisse ve endeks
yan yana) ve ay bazında ortalama getiri (mevsimsellik). Bunlardan "Savunmacı / Karma / Döngüsel / Yüksek döngüsel"
etiketi çıkar.

**05 Bilanço Sürekliliği.** Piotroski F-skoru (9 kontrol, tek tek sonuçlarıyla), Altman Z-skoru
(bileşenleriyle) ve süreklilik listesi — ciro, net kâr, serbest nakit akışı ve özkaynak kaç yıl
üst üste aynı yönde gitmiş. (v3.7'de kârlılık eğilimi ve Altman Z bileşen katkısı grafikleri kaldırıldı.)

## Short Term — iki mod

Üstteki anahtarla seçilir: **🤖 Yapay Zeka Fırsatları** (hazır strateji, her zaman orada) ya da
**Kendi Filtrem** (kendi koşullarını kurduğun tarayıcı).

### Yapay Zeka Trade Fırsatları — tarama zinciri

1. **Evren.** Nasdaq'ın tarayıcı servisinden tek istekte NASDAQ + NYSE'nin tamamı
   (fiyat, günlük değişim, hacim, piyasa değeri, sektör). S&P 500'ün tamamı bu kümenin içinde.
   Servis kapalıysa sınırlı evrene düşer ve bunu ekranda söyler.
2. **Ucuz filtreler.** Fiyat ≥ 3 $ · günlük değişim > %0,01 (pozitif) · piyasa değeri ≥ 300 M$.
3. **Sırala.** Kalanlar günlük hacme göre azalan sırada; ilk 60'ı için günlük OHLCV çekilir.
4. **Trend kapısı.** Fiyat hem 21 EMA hem 50 EMA üstünde olmalı.
5. **Bölge kapısı.** SPY ve QQQ 50 günlük EMA'nın üstünde olmalı; değilse strateji long aramaz.
6. **İlk 20.** Hacimde ilk 20 hisse formasyon analizine girer.
7. **15 dakikalık teyit.** Günlük kırılım seviyesi 15 dakikalık grafikte hacimle tutuyor mu.

### Formasyon algoritmaları (günlük grafik)

Hepsi pivot noktaları üzerinden çalışır (sol 3 / sağ 3 bar uç değer) ve her biri
**kırılacak seviyeyi** döndürür — 15 dakikalık teyit ve stop/hedef planı aynı seviyeyi kullanır.
Durum üç şekilde raporlanır: `kırılım` (kapanış seviyenin 0,25×ATR üstünde),
`geri test` (±0,35×ATR bandında), `oluşuyor`.

| Formasyon | Nasıl aranıyor |
|-----------|----------------|
| **Üçgen** | Son 3 tepeye ve son 3 dibe en küçük karelerle doğru uydurulur. Eğimler fiyatın yüzdesine çevrilir (%/bar), düzlük eşiği 0,045. Üst eğim negatif + alt eğim pozitif + bant genişliği %22'den fazla daraldıysa **simetrik**; üst düz + alt yükselen ise **yükselen** (boğa); üst alçalan + alt düz ise **alçalan** (ayı). Seviye = o barda üst (ya da alt) doğrunun değeri. |
| **Dikdörtgen** | Son 3 tepe birbirine %2,8 toleransla, son 3 dip de kendi arasında aynı toleransla yakınsa yatay kanal. Yükseklik fiyatın %2,5–%30'u arasında ve en az 15 bar sürmüş olmalı. Seviye = tavan (fiyat ortanın üstündeyse) ya da taban. |
| **Merdiven** | Son 3 tepe üst üste en az %1 artıyor **ve** son 3 dip de en az %1 artıyorsa yükselen merdiven; ikisi de azalıyorsa alçalan. Seviye = son zirve (ya da son dip). Güven üç basamaklık toplam harekete göre artar. |
| **Kırılım** | Önce 20 günlük, sonra 55 günlük zirve denenir. Kapanış zirvenin **0,25×ATR** üstündeyse kırılım sayılır. Güven: hacim ≥ 1,5× ortalama (+0,18), kapanış günün üst %35'inde (+0,12), kırılımdan önceki 11 barın aralığı ≤ 4,5×ATR — yani dar sıkışmadan çıkış (+0,10), 55 günlük zirve (+0,08). Kaç bar önce kırıldığı da hesaplanır; aşağı yönde aynı mantıkla dip kırılımı aranır. |

### 15 dakikalık teyit

`teyitli` = fiyat seviyenin üstünde **ve** seviyeyi kesen barın hacmi 20 barlık ortalamanın
1,3 katından fazla **ve** 15 dakikalık EMA9 > EMA21. Biri eksikse `bekleniyor`,
fiyat seviyenin altına döndüyse `bozuldu`.

### İşlem planı

- **Stop:** son günlük mumun altı, en yakın destek bandının altı ve kırılım seviyesinin
  0,5×ATR altı — hangisi daha aşağıdaysa, 0,08×ATR payla. Stop 3,2×ATR'den genişlerse
  2×ATR'ye çekilir.
- **TP1:** üstteki ilk S/R bandı (çok yakınsa bir sonraki, hiç yoksa 2R). Burada **%40** satılır.
- **TP2:** bir üstteki bant (yoksa 3,5R). Kalan **%60** trendi takip eder.
- TP1 görüldükten sonra kalan %60'ın stopu TP1 seviyesine çekilir.
- Her satır için R/R, risk yüzdesi ve stop/hedefin nereden geldiği yazılır.

### Kendi filtrem

Koşulları satır satır kurarsın; filtreni adlandırıp **kaydedebilir**, listeden geri
yükleyebilir, silebilirsin. Kayıtlar oturumda tutulur — kalıcı olması için JSON olarak
indirip "JSON'dan geri yükle" kutusundan geri verebilirsin.

## Forex & Haberler

Üstteki altı kartın (Dolar Endeksi, ABD 10Y, Altın, Brent, Dolar/TL, Bitcoin) ve sağdaki parite
listesinin tamamı tıklanabilir: tıklayınca sayfa aşağıdaki **Forex Piyasası** grafiğine kayar ve o
sembol açılır, seçili kart vurgulanır. Parite listesinde bu makro semboller için ayrıca bir
**Makro** kategorisi var.

**Ekonomik takvim (v3.8).** Gün ve önem (Impact) filtrelerinin yanında **para birimi seçimi**:
*Currencies* kutusunda USD, EUR, GBP, JPY, CHF, CAD, AUD, NZD, CNY, TRY alt alta, bayrak ve adıyla listelenir;
istediğini işaretle (ör. yalnızca USD), *All / Majors / None* hızlı seçim. Seçim kaydedilir. Açıklanan
değer (**Actual**) yayından sonra kendiliğinden gelir: ForexFactory takvimine TradingView'in ekonomik takvim
akışından açıklanan değer eklenir (aynı para birimi, ±75 dk, başlık / beklenti eşleşmesi); bölüm açıkken
2 dakikada bir yenilenir. Actual **yeşil** = beklentiden iyi, **kırmızı** = kötü (işsizlik oranı ve
işsizlik başvurularında düşük değer iyidir). Yayın saati geçmiş ama değer henüz yoksa *pending…*.
TradingView akışı resmi bir API değildir; ulaşılamazsa takvim yine görünür, yalnızca Actual boş kalır.

**Haber görselleri (v3.7).** Haberin kaynağı bir görsel veriyorsa (Yahoo haber küçük resmi, RSS
`media:content`) öne çıkan haberde ve listede gösterilir. Görsel yoksa ya da yüklenemezse yer
tutucu konmaz: öne çıkan haberde görsel alanı hiç çıkmaz, listede paritenin mini grafiği görünür.

## Hesap, tema ve bildirimler

Sağ üstteki **A** düğmesi hesap/ayar kutusunu açar: oturum bilgisi, *Sign out*, **arka plan
teması** (Night · Space · Forest · Ocean · Sunset · **White**) ve önbellek temizleme.
**White** açık temadır: sayfa, paneller, yazılar, Plotly grafikleri ve fiyat grafiği (mumlar,
eksenler, menüler) açık renge geçer; yeşil/kırmızı tonlar beyaz zeminde okunacak şekilde
koyulaşır. Tablolar (st.dataframe) renk tersine çevrilerek açık gösterilir.
Solundaki **🔔** bildirim kutusudur: yapay zeka taraması taze ve teyitli bir kırılım
bulduğunda oraya düşer, rozet okunmamış sayısını gösterir.
"Gün içi tazele" açıkken sayfa 3 dakikada bir yenilenip taramayı tekrarlar —
uygulama açıkken çalışır, kapalıyken tarama yapılmaz ve telefona bildirim gitmez.

## Veri

- **Haberler yalnızca gerçek kaynaklardan gelir.** Zincir: yfinance → Yahoo Finance RSS →
  Google News RSS. Üçü de boş dönerse uydurma başlık üretilmez, "haber bulunamadı" yazar.
  Habere tıklayınca kaynağın sitesi yeni sekmede açılır.
- Her panelde kaynak etiketi var: **● canlı veri**, **örnek veri** ya da **veri yok**.
  Etiket yoksa veri gerçektir.
- Gerçek veri gelmezse (ör. Yahoo geçici olarak yanıt vermiyorsa) kısa süre sonra yeniden denenir.
- Gerçek çekilenler: fiyat/OHLCV ve tüm grafikler, gün içi mumlar, şirket künyesi, haberler,
  endeksler, sektör performansı ve ısı haritası, yükselen/düşenler, değer taraması (Yahoo);
  gelir kırılımı ve operasyonel göstergeler (SEC EDGAR XBRL);
  Fear & Greed (CNN); ekonomik takvim (ForexFactory); IPO ve bilanço takvimi (Nasdaq).
  Bütün indikatörler, swing taraması, backtest ve pozisyon hesabı bu gerçek fiyatlardan hesaplanır.
- Kalıcı olarak örnek olan tek yer: Short Term → Açık İşlemlerim tablosunun başlangıçtaki
  üç satırı (“örnek” rozetli demo işlemler). Fiyatları canlıdır, giriş/stop/hedef uydurmadır.
- Short Term filtresi ve backtest kuralları örnek kurallardır; değerlendirme gerçek fiyatlarla yapılır.
- İsteğe bağlı: Streamlit Cloud → *Settings → Secrets* içine `FINNHUB_API_KEY = "..."` eklenirse
  IPO ve bilanço takvimi Finnhub'dan çekilir.

## Yerelde çalıştırma

```bash
pip install -r requirements.txt
streamlit run app.py
```
