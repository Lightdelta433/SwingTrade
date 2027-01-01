"""Pulse Backtest Lab — bir uygulama, tüm stratejiler (giriş: backtest_app.py).

Modüller
  config      ayarlar, varsayılanlar, iki çalıştırma arasındaki fark (tek değişiklik kuralı)
  universe    işlem evreni (S&P 500 / Nasdaq-100 tarihsel üyelikle, Russell 2000, kripto, Pulse 175, özel liste)
  data        fiyatlar (Yahoo veya yerel pickle), veri parmak izi
  strategies  sinyaller — engine.py ile birebir (Pulse botu ile aynı kurallar)
  paper       v1.8: Studien-Strategien nur im Lab (VIX ETN, ORB-Retest, VP-MACD, KAMA)
  public      v1.9: öffentlich getestete Strategien (RSI(2), Double 7, IBS, Monatswechsel, Sektor-Trend, Allzeithoch)
  traders     v2.0: Qullamaggie- und Martin-Luk-Strategien aus den Video-Notizen, mit Scan am Vorabend
  own         v3.3: eigene Suche — Dips in starken Aktien mit Limit-Orders, Nasdaq-Trend + Dip, Wolke + Donchian in einem Konto
  fib         v3.5: Fibonacci-Rücksetzer (Bild des Besitzers) + Kontrolle zufälliger Trades
  coins       v3.5: Universum Top 20 Coins je Tag (Kurspaket, Branch btlab-coins)
  earnings    v2.1: Bilanztermine (SEC 8-K Punkt 2.02, Ersatz Yahoo) für "nicht über die Zahlen halten"
  exits       çıkış motoru (strateji varsayılanı + stop / hedef / trailing / süre değişiklikleri)
  filters     piyasa rejimi (yalnız geçmiş veriyle) ve giriş filtreleri
  sim         bir çalıştırma: evren → veri → sinyal → filtre → çıkış → işlemler → kennzahlen → rejim → kontroller
  metrics     Total Return, CAGR, Max Drawdown, Sharpe, Sortino, Win Rate, Profit Factor, DSR …
  regime      rejim analizi (Bull / Bear, volatilite, genişlik, chop, gap), sonradan tarihleme, öneriler
  checks      lookahead testi (kesilmiş veriyle aynı sinyaller mi?), yürütme ve veri kontrolleri
  store       kayıt (yerel klasör veya özel GitHub deposu [pulse_store]), ledger.csv, LAB_NOTES.md
  cli         Claude için komut satırı (python -m btlab.cli …)
"""
BTLAB_VERSION = "3.5"
