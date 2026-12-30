"""
========================================================================
 PULSE → KENDİ HESABINI BAĞLA  (connect.py)  —  v5.79
========================================================================
Kullanıcı sol menüdeki "Broker account" kartından platformunu ve hesap türünü (Demo / Real) seçer, kendi API anahtarını yazar.
Pulse bakiyeyi ve açık pozisyonları gösterir. Hesap başına bir plan kaydedilir: hangi strateji paranın yüzde kaçını kullanabilir,
bot açık mı. Plan Short Term sayfasında da görünür.

Kurallar (Besitzer, 29.12.2026):
  * Bot yalnızca DEMO hesaplarda işlem açar (users_bot.py, GitHub Action). Gerçek hesap yalnızca GÖSTERİLİR: başkalarının gerçek
    parasıyla otomatik işlem Almanya'da BaFin izni ister. Bu dosyada emir gönderen hiçbir istek yok, yalnızca GET.
  * Gerçek hesap anahtarı ancak platform "yalnızca okuma" olduğunu doğrularsa kaydedilir (OKX, Binance, Bybit); işlem ya da çekim
    yetkisi olan anahtar orada reddedilir. Diğerlerinde (Alpaca, Trading 212, Bitget) yalnızca oturum belleğinde kalır.
  * Demo anahtarı aynı zamanda gerçek hesaba giren platformlar (ör. Capital.com) bilerek eklenmedi.
  * Anahtarlar hiçbir yerde gösterilmez, loglanmaz, tarayıcı yedeğine ve profile yazılmaz. Kalıcı kayıt yalnızca şifreli
    (bkz. _seal; ana anahtar Streamlit Secrets'tan: PULSE_VAULT_KEY, yoksa [pulse_store] token'ından türetilir). İkisi de
    yoksa anahtar yalnızca o oturumun belleğinde kalır.
Yeni platform eklemek: PROVIDERS'a bir kayıt + bir okuma fonksiyonu. Bu dosya Streamlit olmadan da içe aktarılabilir (GitHub Action).
========================================================================
"""

import base64
import hashlib
import hmac
import html
import json
import os
import re
import secrets
import threading
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import requests

try:
    import streamlit as st
except ImportError:          # GitHub Action (users_bot.py): arayüz yok
    st = None

import backend as bk

CONNECT_VERSION = "5.79"
KV, WISH = "brokers", "broker_wish"
STATUS = {"alpaca": "bot_status_alpaca", "okx": "bot_status_okx"}      # yazan: yalnızca users_bot.py
TTL = 60                      # sn: bakiye en fazla bu sıklıkta yenilenir
TRIES, TRIES_SEC = 8, 600     # hesap başına en fazla deneme
_LOCK = globals().get("_LOCK") or threading.RLock()
_SNAP = globals().get("_SNAP", {})        # (uid, pid, iz) → {"ok", "d", "err", "ts", "run"}
_TRY = globals().get("_TRY", {})          # uid → [zaman]
_BOT = globals().get("_BOT", {"ts": 0.0, "d": {}, "run": False})      # users_bot.py'nin durum dosyası
_SLOTS = globals().get("_SLOTS") or threading.BoundedSemaphore(4)


class ConnectError(RuntimeError):
    """Kullanıcıya gösterilebilir, anahtar içermeyen hata metni."""


# ================================================================ istek
def _num(x, d=0.0):
    try:
        v = float(x)
        return v if v == v else d
    except (TypeError, ValueError):
        return d


def _call(method, url, headers=None, name="The platform"):
    """→ (HTTP kodu, JSON | None). Ağ hatası ConnectError olur; yanıt metni hiçbir zaman olduğu gibi gösterilmez."""
    for k in range(2):
        try:
            r = requests.request(method, url, headers=headers or {}, timeout=12, allow_redirects=False)
            break
        except requests.exceptions.RequestException as ex:
            if k:
                raise ConnectError(f"{name} is not answering right now ({type(ex).__name__}). Please try again later.") from None
            time.sleep(1.0)
    try:
        j = r.json()
    except ValueError:
        j = None
    if r.status_code == 429:
        raise ConnectError(f"{name} asks us to slow down. Please try again in a minute.")
    if r.status_code >= 500:
        raise ConnectError(f"{name} has a problem right now (HTTP {r.status_code}). Please try again later.")
    if j is None and r.status_code in (403, 451):
        raise ConnectError(f"{name} does not accept requests from the Pulse server (HTTP {r.status_code}).")
    return r.status_code, j


BAD = ("{} did not accept these details. Check that you copied every field completely and that the key belongs to the account type "
       "you chose.")
RO = "This key may also trade or withdraw. For a real account please create a key that can only read."


def _hmac(secret, text, b64=False):
    m = hmac.new(secret.encode(), text.encode(), hashlib.sha256)
    return base64.b64encode(m.digest()).decode() if b64 else m.hexdigest()


def _snap(value, ccy="USD", cash=None, upl=None, pos=(), acct=""):
    pos = sorted((p for p in pos if p.get("qty")), key=lambda p: -abs(_num(p.get("value"))))
    return {"value": float(value), "ccy": str(ccy or "USD")[:5], "cash": None if cash is None else float(cash),
            "upl": None if upl is None else float(upl), "n": len(pos), "pos": pos[:12], "acct": str(acct or "")[-4:]}


def _pos(sym, qty, value=None, upl=None):
    return {"sym": str(sym)[:24], "qty": _num(qty), "value": None if value is None else _num(value),
            "upl": None if upl is None else _num(upl)}


# ================================================================ platformlar (yalnızca okuma) — [demo, gerçek]
ALPACA = ("https://paper-api.alpaca.markets/v2", "https://api.alpaca.markets/v2")
T212 = ("https://demo.trading212.com/api/v0", "https://live.trading212.com/api/v0")
OKX = ("https://eea.okx.com", "https://www.okx.com")       # demo aynı adreste, "x-simulated-trading: 1" ile
BINANCE = ("https://demo-api.binance.com", "https://api.binance.com")
BYBIT = (("https://api-demo.bybit.com",), ("https://api.bybit.eu", "https://api.bybit.com"))
BITGET = "https://api.bitget.com"                          # demo aynı adreste, "paptrading: 1" ile


def read_alpaca(c):
    real = bool(c.get("_real"))
    if c["key"].startswith("PK") == real:
        raise ConnectError("This is a paper key. Choose Demo, or create a key in your real account." if real else
                           "This is not a paper key. Alpaca paper keys start with PK — switch to Paper Trading and create one there.")
    h, base = {"APCA-API-KEY-ID": c["key"], "APCA-API-SECRET-KEY": c["secret"]}, ALPACA[real]
    code, a = _call("GET", base + "/account", h, "Alpaca")
    if code != 200 or not isinstance(a, dict) or "equity" not in a:
        raise ConnectError(BAD.format("Alpaca"))
    code, p = _call("GET", base + "/positions", h, "Alpaca")
    p = p if code == 200 and isinstance(p, list) else []
    d = _snap(_num(a["equity"]), a.get("currency"), _num(a.get("cash")), sum(_num(x.get("unrealized_pl")) for x in p),
              [_pos(x.get("symbol"), x.get("qty"), x.get("market_value"), x.get("unrealized_pl")) for x in p],
              a.get("account_number"))
    try:                                                    # emirler ek bilgi: okunamazsa hesap yine gösterilir, ord = None
        since = (datetime.now(timezone.utc) - timedelta(days=ORD_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")
        code, o = _call("GET", f"{base}/orders?status=all&limit=200&direction=desc&nested=false&after={since}", h, "Alpaca")
        d["ord"] = _orders(o) if code == 200 and isinstance(o, list) else None
    except ConnectError:
        d["ord"] = None
    return d


ORD_DAYS, ORD_MAX = 5, 12
WAITING = ("new", "accepted", "pending_new", "accepted_for_bidding", "held", "pending_replace", "pending_cancel", "stopped",
           "calculated")


def _orders(rows):
    """Alpaca emirleri → düz kelimeli satırlar: bekleyenler önce, sonra en yeniler. Gerçekleşmeyen satış / stop emirleri gösterilmez."""
    out, sig = [], (lambda x: "_".join(str(x.get("client_order_id") or "").split("_")[:5]))
    rows = [x for x in rows if isinstance(x, dict)]
    n = {}                                              # v5.79 dip_watch: aynı sinyalin limit emri iptal edilip piyasadan alınabilir
    for x in rows:
        n[sig(x)] = n.get(sig(x), 0) + 1
    for x in rows:
        if x.get("side") == "buy" and x.get("status") == "canceled" and not _num(x.get("filled_qty")) \
                and sig(x).startswith("pulse_dip_B_") and n[sig(x)] > 1:
            continue                                    # yerine geçen emir zaten listede
        s, buy, typ = str(x.get("status")), x.get("side") == "buy", str(x.get("type") or "")
        done, lim, stop = _num(x.get("filled_qty")), _num(x.get("limit_price")), _num(x.get("stop_price"))
        px = _num(x.get("filled_avg_price"))
        if done > 0:
            part = s != "filled"
            lab = ("Partly bought" if part else "Bought") if buy else ("Partly sold" if part else "Sold")
            k, note = "good" if buy else "sold", f"{done:g} at ${px:,.2f}"
            if not buy and "stop" in typ:
                note += " (stop-loss)"
        elif s in WAITING:
            k, lab = ("wait", "Waiting") if buy or "stop" not in typ else ("stop", "Stop-loss set")
            note = f"{'buys' if buy else 'sells'} at ${lim:,.2f} or better" if lim else f"at ${stop:,.2f}" if stop else "at the next open"
        elif buy and s in ("expired", "canceled", "done_for_day"):
            k, lab = "none", "Not bought"
            note = f"price did not reach ${lim:,.2f}" if lim and s != "canceled" else "order cancelled"
        elif buy and s == "rejected":
            k, lab, note = "bad", "Refused", "Alpaca did not accept the order"
        else:
            continue
        out.append({"sym": str(x.get("symbol"))[:12], "k": k, "lab": lab, "note": note,
                    "ts": _iso(x.get("filled_at") if done > 0 else x.get("expired_at") or x.get("canceled_at") or x.get("submitted_at"))})
    out.sort(key=lambda o: (o["k"] not in ("wait", "stop"), o["k"] == "stop", -o["ts"]))
    return {"n": len(out), "rows": out[:ORD_MAX]}


def _iso(t):
    try:
        return datetime.fromisoformat(str(t)[:19]).replace(tzinfo=timezone.utc).timestamp()
    except ValueError:
        return 0.0


def read_t212(c):
    h = {"Authorization": "Basic " + base64.b64encode(f"{c['key']}:{c['secret']}".encode()).decode()}
    base = T212[bool(c.get("_real"))]
    code, a = _call("GET", base + "/equity/account/summary", h, "Trading 212")
    if code == 403:
        raise ConnectError("The key works but may not read the account. Create it again and allow “Account data” and “Portfolio”.")
    if code != 200 or not isinstance(a, dict) or "totalValue" not in a:
        raise ConnectError(BAD.format("Trading 212"))
    code, p = _call("GET", base + "/equity/positions", h, "Trading 212")
    out = []
    for x in p if code == 200 and isinstance(p, list) else []:
        w, i = x.get("walletImpact") or {}, x.get("instrument") or {}
        sym = str(i.get("ticker") or x.get("ticker") or "").split("_")[0]
        out.append(_pos(sym, x.get("quantity"), w.get("currentValue"), w.get("unrealizedProfitLoss")))
    inv, cash = a.get("investments") or {}, a.get("cash") or {}
    return _snap(_num(a["totalValue"]), a.get("currency"), _num(cash.get("availableToTrade")),
                 _num(inv.get("unrealizedProfitLoss")), out, a.get("id"))


def _okx(base, path, c):
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    h = {"OK-ACCESS-KEY": c["key"], "OK-ACCESS-SIGN": _hmac(c["secret"], ts + "GET" + path, True), "OK-ACCESS-TIMESTAMP": ts,
         "OK-ACCESS-PASSPHRASE": c["phrase"], "Content-Type": "application/json"}
    if not c.get("_real"):
        h["x-simulated-trading"] = "1"
    _, j = _call("GET", base + path, h, "OKX")
    return str((j or {}).get("code")), (j or {}).get("data") or []


OKX_ERR = {"50105": "The passphrase is wrong. It is the one you chose when you created the key.",
           "50113": "The secret key does not fit the API key. Please copy it again.",
           "50101": "This key belongs to the other account type (demo / real). Change the choice above or create a new key.",
           "50110": "The key only works from certain IP addresses. Create one without an IP address."}


def _okx_home(c, path):
    code, a, base = "", [], ""
    for base in OKX:                       # Avrupa hesabı → eea, diğerleri → www; anahtar yalnızca birinde tanımlıdır
        code, a = _okx(base, path, c)
        if code not in ("50119", "50111"):
            break
    if code != "0" or not a:
        raise ConnectError(OKX_ERR.get(code) or BAD.format("OKX"))
    return base, a[0]


def read_okx(c):
    base, a = _okx_home(c, "/api/v5/account/balance")
    _, p = _okx(base, "/api/v5/account/positions", c)
    free = [_num(x.get("availEq") or x.get("availBal")) for x in a.get("details") or [] if x.get("ccy") in ("USDT", "USDC", "USD", "EUR")]
    return _snap(_num(a.get("totalEq")), "USD", sum(free) if free else None, sum(_num(x.get("upl")) for x in p),
                 [_pos(x.get("instId"), x.get("pos"), x.get("notionalUsd"), x.get("upl")) for x in p], c["key"])


def ro_okx(c):
    perm = {x.strip() for x in str(_okx_home(c, "/api/v5/account/config")[1].get("perm") or "").split(",") if x.strip()}
    return perm == {"read_only"}


STABLE = ("USDT", "USDC", "FDUSD", "USD", "TUSD", "BUSD", "DAI")


def _binance(path, c, **q):
    q = urlencode({**q, "recvWindow": 10000, "timestamp": int(time.time() * 1000)})
    url = f"{BINANCE[bool(c.get('_real'))]}{path}?{q}&signature={_hmac(c['secret'], q)}"
    return _call("GET", url, {"X-MBX-APIKEY": c["key"]}, "Binance")


def read_binance(c):
    code, a = _binance("/api/v3/account", c, omitZeroBalances="true")
    if code != 200 or not isinstance(a, dict) or "balances" not in a:
        raise ConnectError({-1022: "The secret key does not fit the API key. Please copy it again."}.get((a or {}).get("code"))
                           or BAD.format("Binance"))
    code, t = _call("GET", BINANCE[bool(c.get("_real"))] + "/api/v3/ticker/price", None, "Binance")
    px = {x.get("symbol"): _num(x.get("price")) for x in t} if code == 200 and isinstance(t, list) else {}
    cash, rest = 0.0, []
    for b in a["balances"]:
        n = _num(b.get("free")) + _num(b.get("locked"))
        if b.get("asset") in STABLE:
            cash += n
        elif n and px.get(f"{b.get('asset')}USDT"):
            rest.append(_pos(b["asset"], n, n * px[f"{b['asset']}USDT"]))
    return _snap(cash + sum(x["value"] for x in rest), "USD", cash, None, rest, c["key"])


def ro_binance(c):
    code, a = _binance("/sapi/v1/account/apiRestrictions", c)
    if code != 200 or not isinstance(a, dict) or not a.get("enableReading"):
        return False
    return not any(v is True for k, v in a.items() if (k.startswith("enable") and k != "enableReading") or k.startswith("permits"))


def _bybit(path, q, c):
    q, name = urlencode(q), "Bybit"
    j = {}
    for base in BYBIT[bool(c.get("_real"))]:
        ts = str(int(time.time() * 1000))
        h = {"X-BAPI-API-KEY": c["key"], "X-BAPI-TIMESTAMP": ts, "X-BAPI-RECV-WINDOW": "10000",
             "X-BAPI-SIGN": _hmac(c["secret"], ts + c["key"] + "10000" + q)}
        _, j = _call("GET", f"{base}{path}" + (f"?{q}" if q else ""), h, name)
        if (j or {}).get("retCode") not in (10003, 33004):      # anahtar bu bölgede tanımlı değil → sonraki adres
            break
    return (j or {}).get("retCode"), (j or {}).get("result") or {}


def read_bybit(c):
    code, a = _bybit("/v5/account/wallet-balance", {"accountType": "UNIFIED"}, c)
    a = a.get("list") or []
    if code != 0 or not a:
        raise ConnectError({10004: "The secret key does not fit the API key. Please copy it again.",
                            10010: "The key only works from certain IP addresses. Create one without an IP address."}.get(code)
                           or BAD.format("Bybit"))
    _, p = _bybit("/v5/position/list", {"category": "linear", "settleCoin": "USDT"}, c)
    return _snap(_num(a[0].get("totalEquity")), "USD", _num(a[0].get("totalAvailableBalance")), _num(a[0].get("totalPerpUPL")),
                 [_pos(x.get("symbol"), _num(x.get("size")) * (-1 if x.get("side") == "Sell" else 1), x.get("positionValue"),
                       x.get("unrealisedPnl")) for x in p.get("list") or []], c["key"])


def ro_bybit(c):
    code, a = _bybit("/v5/user/query-api", {}, c)
    return code == 0 and int(_num(a.get("readOnly"))) == 1


def _bitget(path, c):
    ts = str(int(time.time() * 1000))
    h = {"ACCESS-KEY": c["key"], "ACCESS-SIGN": _hmac(c["secret"], ts + "GET" + path, True), "ACCESS-TIMESTAMP": ts,
         "ACCESS-PASSPHRASE": c["phrase"], "locale": "en-US", "Content-Type": "application/json"}
    if not c.get("_real"):
        h["paptrading"] = "1"
    _, j = _call("GET", BITGET + path, h, "Bitget")
    return str((j or {}).get("code")), (j or {}).get("data")


def read_bitget(c):
    code, a = _bitget("/api/v2/account/all-account-balance", c)
    if code == "00000" and isinstance(a, list):
        value = sum(_num(x.get("usdtBalance")) for x in a)
    else:
        uta, b = _bitget("/api/v3/account/assets", c) if code in ("40084", "40085") else ("", None)   # "unified" hesap
        if uta != "00000" or not isinstance(b, dict):
            raise ConnectError({"40012": "The passphrase is wrong. It is the one you chose when you created the key.",
                                "40009": "The secret key does not fit the API key. Please copy it again.",
                                "40099": OKX_ERR["50101"],
                                "40018": "The key only works from certain IP addresses. Create one without an IP address."}.get(code)
                               or BAD.format("Bitget"))
        value = _num(b.get("accountEquity") or b.get("usdtEquity"))
    code, p = _bitget("/api/v2/mix/position/all-position?marginCoin=USDT&productType=USDT-FUTURES", c)
    p = p if code == "00000" and isinstance(p, list) else []
    return _snap(value, "USD", None, sum(_num(x.get("unrealizedPL")) for x in p) if p else None,
                 [_pos(x.get("symbol"), _num(x.get("total")) * (-1 if x.get("holdSide") == "short" else 1),
                       _num(x.get("total")) * _num(x.get("markPrice")), x.get("unrealizedPL")) for x in p], c["key"])


_K, _S = ("key", "API key", False), ("secret", "Secret key", True)
_P = ("phrase", "Passphrase (you chose it when creating the key)", True)
STOCKS, CRYPTO = ("dip", "brk"), ("ichi", "donch")
# strats: planlanabilen stratejiler · bot: users_bot.py bu platformun demo hesabında işlem açar · ro: salt-okunur denetimi
PROVIDERS = {
    "alpaca": {"name": "Alpaca", "kind": "US stocks and ETFs", "read": read_alpaca, "fields": (("key", "API key ID", False), _S),
               "strats": STOCKS, "bot": True, "url": "https://app.alpaca.markets/",
               "steps": ("Log in and switch to <b>Paper Trading</b>.", "On the home page open <b>API Keys</b> and generate new keys."),
               "real": ("Log in and stay in your <b>live</b> account.", "On the home page open <b>API Keys</b> and generate new keys.")},
    "t212": {"name": "Trading 212", "kind": "stocks and ETFs, also Europe", "read": read_t212, "fields": (_K, _S), "strats": STOCKS,
             "url": "https://www.trading212.com/",
             "steps": ("In the app switch to <b>Practice</b>.",
                       "Open <b>Settings → API</b> and generate a key. Allow account data and portfolio."),
             "real": ("In the app stay in your <b>real</b> Invest account.",
                      "Open <b>Settings → API</b> and generate a key. Allow <b>only</b> account data and portfolio.")},
    "okx": {"name": "OKX", "kind": "crypto", "read": read_okx, "ro": ro_okx, "fields": (_K, _S, _P), "strats": CRYPTO, "bot": True,
            "url": "https://www.okx.com/",
            "steps": ("Log in and open <b>Trade → Demo Trading</b>.",
                      "Click your profile icon, then <b>Demo Trading API</b>, and create a key.",
                      "For the bot also allow <b>Trade</b> and the market <b>Expiry</b>."),
            "real": ("Log in, click your profile icon and open <b>API</b>.", "Create a key with the permission <b>Read</b> only.")},
    "binance": {"name": "Binance", "kind": "crypto", "read": read_binance, "ro": ro_binance, "fields": (_K, _S), "strats": (),
                "url": "https://www.binance.com/",
                "steps": ("Log in and open <b>Demo Trading</b>.", "Open <b>API Key Management</b> there and create a key."),
                "real": ("Log in and open <b>API Management</b>.", "Create a key and leave only <b>Enable Reading</b> ticked.")},
    "bybit": {"name": "Bybit", "kind": "crypto", "read": read_bybit, "ro": ro_bybit, "fields": (_K, _S), "strats": CRYPTO,
              "url": "https://www.bybit.com/",
              "steps": ("Log in and switch to <b>Demo Trading</b>.", "Move to your profile picture, open <b>API</b> and create a key."),
              "real": ("Log in, move to your profile picture and open <b>API</b>.", "Create a key and choose <b>Read-Only</b>.")},
    "bitget": {"name": "Bitget", "kind": "crypto", "read": read_bitget, "fields": (_K, _S, _P), "strats": CRYPTO,
               "url": "https://www.bitget.com/",
               "steps": ("Log in and switch to <b>Demo Trading</b>.", "Open <b>API Key Management</b> and create a <b>Demo API Key</b>."),
               "real": ("Log in and open <b>API Key Management</b>.", "Create a key with the permission <b>Read-only</b>.")},
}


def split_id(cid):
    """'okx:real' → ('okx', True)"""
    pid, _, m = str(cid).partition(":")
    return pid, m == "real"


def title(cid):
    pid, real = split_id(cid)
    return f"{PROVIDERS[pid]['name']} · {'Real' if real else 'Demo'}"


# ================================================================ stratejiler ve para uygunluğu
#   tab: (stratejiye ayrılan para $, alınabilen sinyal payı, paranın gerçekten kullanılan payı) — Dip 2.514, Breakout 172 sinyal,
#   Ocak 2024 – Aralık 2026, yalnızca tam hisse; kripto OKX sözleşme büyüklükleriyle (hesaplandı 29.12.2026).
#   dd: geriye dönük testteki en büyük düşüş (%), yrs: test süresi.
STRATS = {
    "dip": {"name": "Strong-stock dip", "short": "Dip", "col": "#5B8CFF", "dd": 29, "yrs": 10,
            "txt": "buys strong stocks after a short drop (limit order; if the price only touches it, up to 1% higher)",
            "tab": ((200, .56, .46), (500, .81, .70), (1000, .94, .84), (2000, .99, .92), (5000, 1, .97), (10000, 1, .98), (40000, 1, 1))},
    "brk": {"name": "Breakout", "short": "Breakout", "col": "#A78BFA", "dd": 27, "yrs": 10,
            "txt": "buys stocks that break out of a base",
            "tab": ((200, .47, .38), (500, .76, .64), (1000, .91, .80), (2000, .95, .89), (5000, 1, .96), (10000, 1, .98), (40000, 1, 1))},
    "ichi": {"name": "Ichimoku", "short": "Ichimoku", "col": "#22D3EE", "dd": 35, "yrs": 5,
             "txt": "trades crypto breaking out of the cloud",
             "tab": ((50, .98, .86), (100, 1, .91), (200, 1, .96), (500, 1, .98), (1000, 1, .99))},
    "donch": {"name": "Donchian ATR", "short": "Donchian", "col": "#3DDC97", "dd": 28, "yrs": 5,
              "txt": "trades new highs and lows in crypto",
              "tab": ((50, 1, .85), (100, 1, .92), (200, 1, .96), (500, 1, .98), (1000, 1, .99))},
}


def fit(k, usd):
    """Bu para bu stratejiye yeter mi? → ('good' | 'tight' | 'small' | 'off', etiket, açıklama)"""
    if usd <= 0:
        return "off", "Not used", ""
    t = STRATS[k]["tab"]
    if usd <= t[0][0]:
        got, use = t[0][1] * usd / t[0][0], t[0][2] * usd / t[0][0]
    elif usd >= t[-1][0]:
        got, use = t[-1][1:]
    else:
        (a, g0, u0), (b, g1, u1) = next((x, y) for x, y in zip(t, t[1:]) if x[0] <= usd <= y[0])
        w = (usd - a) / (b - a)
        got, use = g0 + w * (g1 - g0), u0 + w * (u1 - u0)
    i = next(n for n, x in enumerate(t) if x[2] >= .85)                    # ab hier werden 85 % des Geldes benutzt (interpoliert)
    need = t[0][0] if not i else t[i - 1][0] + (.85 - t[i - 1][2]) / (t[i][2] - t[i - 1][2]) * (t[i][0] - t[i - 1][0])
    need = -(-need // 100) * 100 if need >= 100 else need
    txt = ("practically every signal is affordable" if got >= .985 else f"about {got * 100:.0f}% of its signals are affordable") + \
        f", about {use * 100:.0f}% of the money gets used"
    if use >= .85:
        return "good", "Enough money", txt
    lvl = ("tight", "Tight") if use >= .65 else ("small", "Too little")
    return lvl[0], lvl[1], f"{txt}; it works properly from about ${need:,.0f}"


# ================================================================ şifreli kayıt
def _uid(user):
    return hashlib.sha256(("pulse-connect|" + str(user or "").strip().lower()).encode()).hexdigest()[:32]


def _masters():
    """Ana anahtarlar: önce PULSE_VAULT_KEY (kalıcı), sonra depo token'ı. Yazarken ilki, okurken hepsi denenir → PULSE_VAULT_KEY
    sonradan eklense de kayıtlı bağlantılar kaybolmaz (yalnızca token varken token yenilenirse kullanıcı yeniden bağlanır)."""
    v = [str(os.environ.get("PULSE_VAULT_KEY") or "").strip(),
         str(bk.CFG["store"].get("token") or "").strip() if bk.store_mode() == "github" else ""]
    return [x for x in v if len(x) >= 16]


def _derive(master, uid):
    return tuple(hmac.new(master.encode(), f"pulse-connect-v1|{w}|{uid}".encode(), hashlib.sha256).digest() for w in ("enc", "mac"))


def _keys(uid):
    """Bu kullanıcıya özel iki anahtar (şifreleme, imza); ana anahtar yoksa None → yalnızca oturum belleği."""
    m = _masters()
    return _derive(m[0], uid) if m else None


def _xor(k, nonce, data):
    """HMAC-SHA256 sayaç kipi: anahtar akışı = HMAC(k, nonce + sayaç). Her kayıtta yeni rastgele nonce."""
    ks = b"".join(hmac.new(k, nonce + i.to_bytes(4, "big"), hashlib.sha256).digest() for i in range(len(data) // 32 + 1))
    return bytes(x ^ y for x, y in zip(data, ks))


def _seal(keys, obj):
    """Şifrele, sonra imzala. Standart kütüphane yeter: yeni paket kurmak iki uygulamayı da yeniden başlatırdı."""
    nonce = secrets.token_bytes(16)
    ct = _xor(keys[0], nonce, json.dumps(obj).encode())
    return base64.b64encode(nonce + ct + hmac.new(keys[1], nonce + ct, hashlib.sha256).digest()).decode()


def _open(keys, txt):
    raw = base64.b64decode(txt)
    body, tag = raw[:-32], raw[-32:]
    if len(body) < 17 or not hmac.compare_digest(tag, hmac.new(keys[1], body, hashlib.sha256).digest()):
        raise ValueError("seal")
    return json.loads(_xor(keys[0], body[:16], body[16:]).decode())


def _open_any(uid, txt):
    """→ (içerik, ilk ana anahtarla mı mühürlü)"""
    for i, m in enumerate(_masters()):
        try:
            return _open(_derive(m, uid), txt), i == 0
        except ValueError:
            continue
    raise ValueError("seal")


def can_save(user):
    return _keys(_uid(user)) is not None


def _plan(x):
    x = x if isinstance(x, dict) else {}
    al = {k: int(min(100, max(0, _num(v)))) for k, v in (x.get("alloc") or {}).items() if k in STRATS}
    return {"alloc": al, "bot": bool(x.get("bot")), "was": bool(x.get("was") or x.get("bot")), "pv": int(_num(x.get("pv")))}


def _load(uid, renew=False):
    """→ ({cid: alanlar}, {cid: plan}). renew: eski ana anahtarla mühürlü kaydı yenisiyle yazar (yalnızca uygulama, bot değil)."""
    out, plans = {}, {}
    for cid, e in (((bk.kv_get(KV) or {}).get("users") or {}).get(uid) or {}).items():
        pid, real = split_id(cid)
        if pid not in PROVIDERS or not isinstance(e, dict):
            continue
        plans[cid] = _plan(e.get("plan"))
        try:
            c, fresh = _open_any(uid, str(e["enc"])) if e.get("enc") else ({}, True)
            if all(c.get(f[0]) for f in PROVIDERS[pid]["fields"]) and bool(c.get("_real")) == real:
                out[cid] = c
                if renew and not fresh:
                    _store(uid, cid, c)
        except Exception:                 # ana anahtar değişti → kullanıcı yeniden bağlanır
            continue
    return out, plans


def _store(uid, cid, c=None, plan=None, drop=False):
    """Bağlantıyı (şifreli) ve / veya planı kaydeder; drop siler. Depo okunamadıysa yazmaz (başkalarının kaydı ezilmesin)."""
    keys = _keys(uid)
    if c is not None and keys is None:
        return False
    with _LOCK:
        allu = bk.kv_get(KV) or {"v": 1, "users": {}}
        if not bk.kv_loaded(KV):
            return False
        mine = allu.setdefault("users", {}).setdefault(uid, {})
        if drop:
            if mine.pop(cid, None) is None:
                return True
        else:
            e = mine.setdefault(cid, {})
            if c is not None:
                e.update(enc=_seal(keys, c), ts=int(time.time()))
            if plan is not None:
                e["plan"] = plan
        if not mine:
            allu["users"].pop(uid, None)
        return bk.kv_put(KV, allu, sync=True) in ("github", "local")


def forget(user):
    """Hesap silinince bağlantıları da sil."""
    uid = _uid(user)
    with _LOCK:
        allu = bk.kv_get(KV) or {}
        if bk.kv_loaded(KV) and (allu.get("users") or {}).pop(uid, None) is not None:
            bk.kv_put(KV, allu, sync=True)
        for k in [k for k in _SNAP if k[0] == uid]:
            _SNAP.pop(k, None)


def creds(user):
    """Bu oturumun bağlantıları {cid: alanlar} ve planları; cid = platform ya da platform:real. Yalnızca oturum belleğinde
    (STORE / profile / tarayıcı yedeğine gitmez)."""
    uid, m = _uid(user), st.session_state.get("_cn")
    if not isinstance(m, dict) or m.get("u") != uid or "plan" not in m:
        c, plans = _load(uid, renew=True)
        m = {"u": uid, "c": c, "plan": plans, "mem": []}
        st.session_state["_cn"] = m
    return m


# ================================================================ bakiye (arka planda, sayfayı bekletmez)
def _mark(c):
    return hashlib.sha256(json.dumps(c, sort_keys=True).encode()).hexdigest()[:12]


def _refresh(key, pid, c):
    try:
        with _SLOTS:
            d, err = PROVIDERS[split_id(pid)[0]]["read"](c), ""
    except ConnectError as ex:
        d, err = None, str(ex)
    except Exception as ex:
        d, err = None, f"Unexpected answer ({type(ex).__name__})"
    old = _SNAP.get(key) or {}
    _SNAP[key] = {"ok": d is not None, "d": d or old.get("d"), "err": err, "ts": time.time(), "run": False,
                  "ok_ts": time.time() if d else old.get("ok_ts")}
    return _SNAP[key]


def snap(user, pid, c):
    """Son bilinen durum (yoksa None); 60 sn'den eskiyse arka planda yeniler."""
    key = (_uid(user), pid, _mark(c))
    with _LOCK:
        s = _SNAP.get(key)
        if (s is None or time.time() - s["ts"] > TTL) and not (s or {}).get("run"):
            if len(_SNAP) > 600:
                for k in sorted(_SNAP, key=lambda k: _SNAP[k]["ts"])[:200]:
                    _SNAP.pop(k, None)
            _SNAP[key] = {**(s or {"ok": False, "d": None, "err": "", "ok_ts": None}), "ts": (s or {}).get("ts", 0.0), "run": True}
            threading.Thread(target=_refresh, args=(key, pid, c), name="pulse-connect", daemon=True).start()
    return s


def connect(user, cid, c, keep=True):
    """Dener ve başarılıysa bağlar → (anlık durum, kalıcı kaydedildi mi). Hata: ConnectError."""
    uid, (pid, real) = _uid(user), split_id(cid)
    now = time.time()
    with _LOCK:
        _TRY[uid] = [t for t in _TRY.get(uid, []) if now - t < TRIES_SEC]
        if len(_TRY[uid]) >= TRIES:
            raise ConnectError("Too many attempts. Please wait ten minutes.")
        _TRY[uid].append(now)
    c = {f[0]: re.sub(r"\s+", "", str(c.get(f[0]) or "")) if f[0] != "phrase" else str(c.get("phrase") or "").strip()
         for f in PROVIDERS[pid]["fields"]}
    if not all(c.values()):
        raise ConnectError("Please fill in every field.")
    if any(len(v) > 256 or not v.isascii() for v in c.values()):
        raise ConnectError("One field holds characters that do not belong to a key. Please copy it again.")
    if real:
        c["_real"] = True
    s = _refresh((uid, cid, _mark(c)), cid, c)
    if not s["ok"]:
        raise ConnectError(s["err"])
    ro = PROVIDERS[pid].get("ro")
    if real and ro and not ro(c):
        _SNAP.pop((uid, cid, _mark(c)), None)
        raise ConnectError(RO)
    m = creds(user)
    m["c"][cid] = c
    m["plan"].setdefault(cid, _plan(None))
    saved = bool(keep) and (not real or bool(ro)) and _store(uid, cid, c, m["plan"][cid])
    m["mem"] = [x for x in m["mem"] if x != cid] + ([] if saved else [cid])
    return s, saved


def disconnect(user, cid):
    m = creds(user)
    c = m["c"].pop(cid, None)
    m["plan"].pop(cid, None)
    m["mem"] = [x for x in m["mem"] if x != cid]
    if c:
        _SNAP.pop((m["u"], cid, _mark(c)), None)
    return _store(m["u"], cid, drop=True)


def bot_can(user, cid):
    """Bot bu hesapta çalışabilir mi? → '' ya da nedeni."""
    pid, real = split_id(cid)
    if real:
        return "The bot trades demo accounts only. Real money stays in your hands."
    if not PROVIDERS[pid].get("bot"):
        return f"The bot does not trade on {PROVIDERS[pid]['name']} yet. Your plan is saved for later."
    if cid in creds(user)["mem"]:
        return "The bot needs a saved connection. Connect again and tick “Stay connected”."
    return ""


def plan_save(user, cid, alloc, bot):
    """→ '' ya da hata metni."""
    pid, _ = split_id(cid)
    p = _plan({"alloc": {k: v for k, v in alloc.items() if k in PROVIDERS[pid]["strats"]}, "bot": bot and not bot_can(user, cid)})
    if sum(p["alloc"].values()) > 100:
        return "Together the strategies use more than 100% of the account."
    m = creds(user)
    old = m["plan"].get(cid)
    p["pv"], p["was"] = int(time.time()), p["bot"] or bool((old or {}).get("was"))
    m["plan"][cid] = p
    if not _store(m["u"], cid, plan=p):
        m["plan"][cid] = old or _plan(None)
        return "The plan could not be saved right now. Please try again."
    return ""


# ================================================================ bot (users_bot.py) için: bütün demo hesapları + durum dosyası
def bot_accounts(pid):
    """GitHub Action: [(uid, cid, alanlar, plan)] — yalnızca demo ve yalnızca botu açık olan ya da bir kez açılmış hesaplar
    (kapatılınca açık işlemler kurallarına göre kapanana kadar bakılır)."""
    out = []
    for uid in sorted((bk.kv_get(KV) or {}).get("users") or {}):
        cs, plans = _load(uid)
        if pid in cs and plans[pid]["was"]:
            out.append((uid, pid, cs[pid], plans[pid]))
    return out


def _bot_fetch():
    out = dict(_BOT["d"])
    for pid, name in STATUS.items():
        try:
            if bk.store_mode() == "github":
                r = bk._gh("GET", name)
                d = json.loads(base64.b64decode(r.json().get("content") or "").decode("utf-8") or "null") if r.status_code == 200 else None
            else:
                d = bk._local_read(name)
        except Exception:
            d = None
        if isinstance(d, dict):
            out[pid] = d
    _BOT.update(ts=time.time(), run=False, d=out)


def bot_status(user, cid):
    """→ (bu hesabın son durumu | {}, bot hiç çalıştı mı). 3 dk önbellek; ilk okuma bekler, sonrakiler arka planda."""
    pid, real = split_id(cid)
    if real or pid not in STATUS:
        return {}, False
    with _LOCK:
        first, go = not _BOT["ts"], time.time() - _BOT["ts"] > 180 and not _BOT["run"]
        _BOT["run"] = _BOT["run"] or go
    if go and first:
        _bot_fetch()
    elif go:
        threading.Thread(target=_bot_fetch, name="pulse-botstat", daemon=True).start()
    d = _BOT["d"].get(pid) or {}
    return (d.get("users") or {}).get(_uid(user)) or {}, bool(d.get("ts"))


# ================================================================ "platformum listede yok"
def wish_add(name):
    name = re.sub(r"[^\w .&+\-]", "", str(name or "")).strip()[:40]
    if len(name) < 2:
        return False
    with _LOCK:
        w = bk.kv_get(WISH) or {}
        if not bk.kv_loaded(WISH):
            return False
        k = name.lower()
        if k not in w and len(w) >= 300:
            return False
        w[k] = {"name": (w.get(k) or {}).get("name") or name, "n": int((w.get(k) or {}).get("n") or 0) + 1, "ts": int(time.time())}
        bk.kv_put(WISH, w, sync=False)
    return True


def wishes(top=12):
    return sorted((bk.kv_get(WISH) or {}).values(), key=lambda x: -int(x.get("n") or 0))[:top]


# ================================================================ arayüz
# <style> etiketi olmadan: arayüz bunu sol menünün var olan stil bloğuna ekler (ikinci bir blok yazı olarak görünürdü)
CSS = """
.st-key-cn_btn{margin:14px 0 -.65rem}
.st-key-cn_btn button{min-height:42px;border-radius:10px;font-weight:700}
.side-card.ib .cn-t{font-size:15px}
.cn-real{color:#F5B544}
.cn-steps{margin:2px 0 18px !important;padding-left:20px;color:#C4CAD4;font-size:13.5px;line-height:1.6}
.cn-steps b{color:#ECEEF1}
.cn-note{font-size:12.5px;line-height:1.5;color:#A3ABB8;padding-bottom:16px}
.cn-err{font-size:13px;line-height:1.5;color:#F8A5A5;border:1px solid rgba(248,113,113,.4);border-radius:10px;padding:9px 12px;
 margin-bottom:14px}
.cn-row{border:1px solid #22262D;border-radius:12px;background:#111317;padding:11px 13px;margin-bottom:14px}
.cn-row .t{display:flex;justify-content:space-between;gap:10px;align-items:baseline}
.cn-row .t b{font-size:14px;color:#ECEEF1}
.cn-row .t .mono{font-size:15px;font-weight:700}
.cn-row .s{font-size:12px;color:#A3ABB8;margin-top:3px}
.cn-pos{display:flex;justify-content:space-between;gap:10px;font-size:12.5px;padding:5px 0;border-top:1px solid #1C1F25;color:#C4CAD4}
.cn-hd{display:flex;flex-wrap:wrap;justify-content:space-between;gap:4px 14px;align-items:baseline;margin-bottom:10px}
.cn-hd .v{font-size:24px;font-weight:800;color:#ECEEF1;line-height:1.15}
.cn-hd .k{font-size:12.5px;color:#A3ABB8}
.cn-bar{display:flex;height:12px;border-radius:6px;overflow:hidden;background:#22262D;gap:2px}
.cn-bar i{display:block;height:100%}
.cn-lg{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:12.5px;color:#C4CAD4;margin:8px 0 16px}
.cn-lg i{display:inline-block;width:9px;height:9px;border-radius:3px;margin-right:6px}
.cn-st{display:flex;flex-wrap:wrap;justify-content:space-between;gap:2px 10px;align-items:baseline}
.cn-st b{font-size:14.5px;color:#ECEEF1}
.cn-st .m{font-size:14.5px;font-weight:700;color:#ECEEF1}
.cn-ft{font-size:12.5px;line-height:1.45;color:#A3ABB8;padding-bottom:16px;margin-top:-6px}
[class*="st-key-cn_sl_"] [data-testid="stSliderThumbValue"]{display:none}
[class*="st-key-cn_sl_"]{margin-top:-6px}
[class*="st-key-cn_sv_"] button:disabled{opacity:.5}
.cn-od{border-top:1px solid #22262D;padding:12px 0 2px;margin-bottom:16px}
.cn-od h5{margin:0 0 6px;padding:0;font-size:14.5px;font-weight:700;color:#ECEEF1}
.cn-od .o{display:grid;grid-template-columns:62px 104px 1fr auto;gap:10px;align-items:baseline;padding:6px 0;border-top:1px solid #1C1F25;
 font-size:12.5px;color:#C4CAD4}
.cn-od .o b{color:#ECEEF1;font-size:13px}
.cn-od .o span:last-child{color:#A3ABB8}
.cn-od i{font-style:normal;font-weight:700;color:#A3ABB8}
.cn-od i.good{color:#34D399}.cn-od i.wait{color:#F5B544}.cn-od i.stop,.cn-od i.sold{color:#8FB0FF}.cn-od i.bad{color:#F87171}
.cn-od .m{font-size:12.5px;color:#A3ABB8;padding-top:6px}
@media (max-width:640px){.cn-od .o{grid-template-columns:52px 92px 1fr}.cn-od .o span:last-child{display:none}}
.cn-ft b.good{color:#34D399}.cn-ft b.tight{color:#F5B544}.cn-ft b.small{color:#F87171}
"""
FX = globals().get("FX")                 # app.py verir: para birimi → dolar kuru
WHEN = {"alpaca": "after every US trading day", "okx": "every night after 00:00 UTC"}


def _ago(ts):
    m = int(max(0, time.time() - (ts or 0)) // 60)
    return "just now" if m < 1 else f"{m} min ago" if m < 60 else f"{m // 60} h ago" if m < 2880 else f"{m // 1440} days ago"


def _tag(cid):
    """'Alpaca · Demo' — gerçek hesap sarı."""
    pid, real = split_id(cid)
    return f"{html.escape(PROVIDERS[pid]['name'])} · " + ('<span class="cn-real">Real</span>' if real else "Demo")


def cards(user, money, col):
    """Sol menü: bağlı her hesap için bir kart; hiç yoksa davet kartı. money / col: app.py'nin biçim yardımcıları."""
    esc, out, m = html.escape, [], creds(user)
    for cid, c in m["c"].items():
        s = snap(user, cid, c)
        d = (s or {}).get("d")
        if d:
            sub = f"Cash {money(d['cash'], d['ccy'], 0)}" if d["cash"] is not None else f"{d['n']} open positions"
            if d["upl"]:
                sub += (f' · <span style="color:{col(d["upl"])};font-weight:700">{"+" if d["upl"] > 0 else ""}'
                        f'{money(d["upl"], d["ccy"], 0)} open</span>')
            big = f'<b class="mono">{money(d["value"], d["ccy"], 0)}</b>'
            dot, stat = ("on", "Bot on" if (m["plan"].get(cid) or {}).get("bot") else "Connected") if s["ok"] else \
                ("warn", f"Last value {_ago(s.get('ok_ts'))}")
        elif s and s.get("err"):
            big, sub, dot, stat = '<b class="cn-t">Not reachable</b>', esc(s["err"][:110]), "warn", "Check the key"
        else:
            big, sub, dot, stat = '<b class="cn-t">Loading…</b>', "Reading your account", "warn", "Connecting"
        out.append(f'<div class="side-card ib"><span class="sc-k">{_tag(cid)}</span>{big}<span class="sc-sub">{sub}</span>'
                   f'<span class="sc-b"><i class="{dot}"></i>{esc(stat)}</span></div>')
    if not out:
        out.append('<div class="side-card ib"><span class="sc-k">Broker account</span><b class="cn-t">Not connected</b>'
                   '<span class="sc-sub">Link your own demo or real account with an API key.</span></div>')
    return "".join(out)


def _row(user, cid, c, money, col):
    s = snap(user, cid, c) or {}
    d, name = s.get("d"), title(cid)
    h = f'<div class="cn-row"><div class="t"><b>{_tag(cid)}</b>'
    h += f'<span class="mono">{money(d["value"], d["ccy"], 0)}</span></div>' if d else "<span>…</span></div>"
    keep = "only until you reload or sign out" if cid in creds(user)["mem"] else "saved encrypted"
    h += f'<div class="s">Key ending {html.escape(c["key"][-4:])} · {keep}</div>'
    if d:
        for p in d["pos"][:6]:
            u = p.get("upl")
            r = "" if u is None else (f'<span style="color:{col(u)};font-weight:700">{"+" if u > 0 else ""}'
                                      f'{money(u, d["ccy"], 0)}</span>')
            h += f'<div class="cn-pos"><span>{html.escape(p["sym"])} · {p["qty"]:g}</span>{r}</div>'
        if d["n"] > 6:
            h += f'<div class="s">and {d["n"] - 6} more positions</div>'
    if s.get("err"):
        h += f'<div class="s" style="color:#F5B544">{html.escape(s["err"])}</div>'
    st.markdown(h + "</div>", unsafe_allow_html=True)
    if PROVIDERS[split_id(cid)[0]]["strats"]:
        with st.expander("Strategies and bot"):
            plan_ui(user, cid, c, money, "dlg", False)
    if st.button(f"Disconnect {name}", key=f"cn_off_{cid}"):
        was = (creds(user)["plan"].get(cid) or {}).get("was")
        ok = disconnect(user, cid)
        p = PROVIDERS[split_id(cid)[0]]["name"]
        st.session_state["_cn_toast"] = (f"{name} disconnected. You can also delete the key at {p}."
                                         + (" The bot no longer looks after trades that are still open." if was else "") if ok else
                                         f"{name} is disconnected here, but the saved copy could not be deleted. Please try again.")
        st.rerun()


# ---------------------------------------------------------------- strateji payları
def _wait_snap(user, cid, c, sec=5.0):
    """İlk okumayı kısa süre bekler, sayfa boş kalmasın."""
    t = time.time()
    s = snap(user, cid, c)
    while not (s or {}).get("d") and not (s or {}).get("err") and time.time() - t < sec:
        time.sleep(.2)
        s = snap(user, cid, c)
    return s or {}


def _usd(d):
    """Hesap değeri dolar olarak; kur bilinmiyorsa None (o zaman para denetimi gösterilmez)."""
    if d["ccy"] == "USD":
        return d["value"]
    try:
        k = float(FX(d["ccy"]))
    except Exception:
        return None
    return d["value"] * k if k > 0 else None


def _bot_line(user, cid, plan, owner):
    """Botun son durumu, düz cümleyle."""
    pid, real = split_id(cid)
    if real or not PROVIDERS[pid].get("bot"):
        return ""
    s, ran = bot_status(user, cid)
    if not ran:
        t = "The bot has not started for Pulse users yet."
        if owner:
            t += (" Owner: it needs the GitHub secrets <b>PULSE_STORE_REPO</b> and <b>PULSE_STORE_TOKEN</b> "
                  "(the values of [pulse_store] in the Streamlit secrets).")
        return t if plan["bot"] or owner else ""
    if not s:
        return f"The bot looks at this account at its next run ({WHEN[pid]})." if plan["bot"] else ""
    if s.get("err"):
        return f"Last run {_ago(s.get('ts'))}: {html.escape(str(s['err'])[:200])}"
    part = [f"{STRATS[k]['short']}: {int(v.get('open') or 0)} open" + (f", {int(v['new'])} new orders" if v.get("new") else "")
            for k, v in (s.get("strats") or {}).items() if k in STRATS]
    out = f"Last run {_ago(s.get('ts'))}" + (" · " + " · ".join(part) if part else " · nothing to do")
    if s.get("note"):
        out += " · " + html.escape(str(s["note"])[:160])
    if int(_num(s.get("pv"))) != plan["pv"]:
        out += f". Your new plan applies from the next run ({WHEN[pid]})"
    return out + "."


def _orders_html(d):
    """'Orders' bölümü: ne alındı, ne bekliyor, ne alınmadı. ord yoksa (başka platform) boş."""
    if "ord" not in (d or {}):
        return ""
    o, h = d["ord"], f'<div class="cn-od"><h5>Orders, last {ORD_DAYS} days</h5>'
    if o is None:
        return h + '<div class="m">The order list does not answer right now.</div></div>'
    if not o["rows"]:
        return h + '<div class="m">No orders yet. The bot sends new ones after the US market closes, if there is a signal.</div></div>'
    h += "".join(f'<div class="o"><b>{html.escape(x["sym"])}</b><i class="{x["k"]}">{x["lab"]}</i><span>{html.escape(x["note"])}</span>'
                 f'<span>{_ago(x["ts"]) if x["ts"] else ""}</span></div>' for x in o["rows"])
    more = o["n"] - len(o["rows"])
    return h + (f'<div class="m">and {more} older ones</div>' if more > 0 else "") + "</div>"


def plan_ui(user, cid, c, money, where, owner):
    """Hesap değeri, strateji payları, para yeterli mi, bot düğmesi, kaydet. where: 'dlg' | 'st' (iki yerde de aynı kayıt)."""
    pid, real = split_id(cid)
    p, m = PROVIDERS[pid], creds(user)
    plan = m["plan"].setdefault(cid, _plan(None))
    d = _wait_snap(user, cid, c).get("d")
    if where == "st":
        if d:
            st.markdown(f'<div class="cn-hd"><span class="v mono">{money(d["value"], d["ccy"], 0)}</span>'
                        f'<span class="k">{_tag(cid)} · {d["n"]} open position{"" if d["n"] == 1 else "s"}</span></div>',
                        unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="cn-note">{_tag(cid)} does not answer right now. Your plan stays saved.</div>',
                        unsafe_allow_html=True)
    if not p["strats"]:
        st.markdown(f'<div class="cn-note">The Pulse crypto strategies also bet on falling prices. A normal {p["name"]} account '
                    "cannot do that, so Pulse only shows your balance here.</div>", unsafe_allow_html=True)
        return
    top, new, usd = st.empty(), {}, _usd(d) if d else None
    ver = f"{where}_{cid}_{plan['pv']}"                 # kaydedince her iki yerdeki kaydırıcı da yeni değerle başlar
    cols = st.columns(len(p["strats"]), gap="medium") if where == "st" else [st.container() for _ in p["strats"]]
    for k, box in zip(p["strats"], cols):
        x = STRATS[k]
        with box:
            row = st.empty()
            new[k] = st.slider(f"{x['name']}, share in %", 0, 100, int(plan["alloc"].get(k, 0)), 5, key=f"cn_sl_{ver}_{k}",
                               format="%d%%", label_visibility="collapsed")
            amt = d["value"] * new[k] / 100 if d else None
            row.markdown(f'<div class="cn-st"><b>{x["name"]}</b><span class="m mono">{new[k]}%'
                         + (f" · {money(amt, d['ccy'], 0)}" if amt else "") + "</span></div>", unsafe_allow_html=True)
            lvl, lab, why = fit(k, usd * new[k] / 100) if usd else ("off", "", "")
            t = f"It {x['txt']}. " + (f'<b class="{lvl}">{lab}:</b> {why}. ' if why else "")
            if amt:
                t += (f"In the {x['yrs']}-year backtest this strategy was at worst {x['dd']}% below its peak; "
                      f"here that would be {money(amt * x['dd'] / 100, d['ccy'], 0)}.")
            st.markdown(f'<div class="cn-ft">{t}</div>', unsafe_allow_html=True)
    tot = sum(new.values())
    free = max(0, 100 - tot)
    top.markdown('<div class="cn-bar">' + "".join(f'<i style="width:{v / max(tot, 100) * 100:.1f}%;background:{STRATS[k]["col"]}"></i>'
                                                  for k, v in new.items() if v) + '</div><div class="cn-lg">'
                 + "".join(f'<span><i style="background:{STRATS[k]["col"]}"></i>{STRATS[k]["short"]} {v}%</span>' for k, v in new.items())
                 + f'<span><i style="background:#22262D"></i>Not used {free}%</span></div>', unsafe_allow_html=True)
    why = bot_can(user, cid)
    on = st.toggle("Let the bot trade this demo account" if not real else "Let the bot trade this account", value=plan["bot"] and not why,
                   disabled=bool(why), key=f"cn_bt_{ver}")
    txt = why or ("Off means: no new trades. Open trades are still closed by their rules." if not on else
                  f"The bot works {WHEN[pid]} and uses at most the shares above, with demo money only."
                  + (" It switches your OKX demo account to Futures mode." if pid == "okx" else ""))
    line = _bot_line(user, cid, plan, owner)
    st.markdown(f'<div class="cn-note">{html.escape(txt)}' + (f"<br>{line}" if line else "") + "</div>", unsafe_allow_html=True)
    if tot > 100:
        st.markdown(f'<div class="cn-err">Together that is {tot}%. Please stay at or below 100%.</div>', unsafe_allow_html=True)
    elif on and not tot:
        st.markdown('<div class="cn-err">Give at least one strategy a share, otherwise the bot has nothing to do.</div>',
                    unsafe_allow_html=True)
    same = {k: v for k, v in plan["alloc"].items() if v} == {k: v for k, v in new.items() if v} and on == (plan["bot"] and not why)
    if st.button("Saved" if same and plan["pv"] else "Save plan", key=f"cn_sv_{where}_{cid}", type="primary", width="stretch",
                 disabled=same or tot > 100 or (on and not tot)):
        err = plan_save(user, cid, new, on)
        st.session_state["_cn_toast"] = err or f"Plan saved for {title(cid)}"
        st.rerun()
    if where == "st":
        o = _orders_html(d)
        if o:
            st.markdown(o, unsafe_allow_html=True)
        st.markdown('<div class="cn-note">Backtests are not a promise for the future. The money check only looks at share prices and '
                    "order sizes, it is not investment advice.</div>", unsafe_allow_html=True)


def plan_panel(user, owner, money):
    """Short Term sayfası: bağlı hesaplar arasında seçim + plan. Bağlı hesap yoksa kısa davet."""
    m = creds(user)
    if not m["c"]:
        st.markdown('<div class="cn-note">Link a demo or real account in the menu on the left (<b>Connect account</b>). Then you can '
                    "decide here how much of it each strategy may use.</div>", unsafe_allow_html=True)
        return
    ids = list(m["c"])
    if st.session_state.get("cn_acc") not in ids:
        st.session_state["cn_acc"] = next((x for x in ids if m["plan"].get(x, {}).get("bot")), ids[0])
    cid = st.segmented_control("Account", ids, format_func=title, key="cn_acc", label_visibility="collapsed") if len(ids) > 1 else ids[0]
    if cid:
        plan_ui(user, cid, m["c"][cid], money, "st", owner)


# ---------------------------------------------------------------- bağlama penceresi
def _form(user, pid):
    p, have = PROVIDERS[pid], creds(user)["c"]
    kinds = [x for x in ("Demo", "Real") if (pid if x == "Demo" else f"{pid}:real") not in have]
    kind = st.segmented_control("Account type", kinds, default=kinds[0], key=f"cn_kind_{pid}_{len(kinds)}") or kinds[0]
    real = kind == "Real"
    cid = f"{pid}:real" if real else pid
    li = "".join(f"<li>{x}</li>" for x in p["real" if real else "steps"])
    st.markdown(f'<ol class="cn-steps"><li><a href="{p["url"]}" target="_blank" rel="noopener">Open {p["name"]}</a> '
                f'({p["kind"]}).</li>{li}</ol>', unsafe_allow_html=True)
    can = can_save(user) and (not real or bool(p.get("ro")))
    with st.form(f"cn_form_{cid}", border=False):
        v = {f[0]: st.text_input(f[1], key=f"cn_{cid}_{f[0]}", type="password" if f[2] else "default", autocomplete="off", max_chars=256)
             for f in p["fields"]}
        keep = st.checkbox("Stay connected on all my devices", value=True, key=f"cn_keep_{cid}") if can else False
        go = st.form_submit_button(f"Connect {p['name']}", type="primary", width="stretch")
    if go:
        try:
            with st.spinner(f"Asking {p['name']}…"):
                _, saved = connect(user, cid, v, keep)
        except ConnectError as ex:
            st.markdown(f'<div class="cn-err">{html.escape(str(ex))}</div>', unsafe_allow_html=True)
        else:
            for f in p["fields"]:
                st.session_state.pop(f"cn_{cid}_{f[0]}", None)
            st.session_state["_cn_toast"] = f"{title(cid)} connected" + ("" if saved or not keep else " for this session only")
            st.rerun()
    t = ("Pulse only shows a real account and never places orders in it. " if real else
         "Pulse reads your balance and positions. Orders are placed only if you switch the bot on. " if p.get("bot") else
         "Pulse reads your balance and positions and places no orders. ")
    if real and not p.get("ro"):
        t += f"{p['name']} does not tell Pulse whether a key can only read, so this key is kept only until you reload or sign out."
    else:
        t += "Your key is stored encrypted." if can else "Your key is kept only until you reload the page or sign out."
    st.markdown(f'<div class="cn-note">{t}</div>', unsafe_allow_html=True)


IBKR_TXT = ('<div class="cn-note">Interactive Brokers has no simple API key for this. It needs the program <b>IB Gateway</b> running on '
            "your own computer, so it cannot be linked with a form here.</div>")
OTHER_TXT = ('<div class="cn-note">Pulse can link every platform that offers an official API. Some apps, such as Trade '
             "Republic, do not. Until yours is added, use the Pulse demo account in the menu.</div>")


def _other(owner):
    st.markdown(OTHER_TXT, unsafe_allow_html=True)
    if st.session_state.get("_cn_wished", 0) >= 3:
        st.markdown('<div class="cn-note"><b>Thank you, your wish is noted.</b></div>', unsafe_allow_html=True)
    else:
        with st.form("cn_form_other", border=False, clear_on_submit=True):
            n = st.text_input("Which platform do you use?", key="cn_wish", max_chars=40, autocomplete="off")
            if st.form_submit_button("Send wish", width="stretch") and wish_add(n):
                st.session_state["_cn_wished"] = st.session_state.get("_cn_wished", 0) + 1
                st.markdown('<div class="cn-note"><b>Thank you, your wish is noted.</b></div>', unsafe_allow_html=True)
    if owner:
        w = " · ".join(f"{x['name']} ×{x['n']}" for x in wishes())
        st.markdown(f'<div class="cn-note">Owner · wishes so far: {html.escape(w or "none")}</div>', unsafe_allow_html=True)


def body(user, owner, money, col):
    have = creds(user)["c"]
    for cid, c in list(have.items()):
        _row(user, cid, c, money, col)
    names = {p["name"]: k for k, p in PROVIDERS.items() if not (k in have and f"{k}:real" in have)}
    opts = list(names) + ["Interactive Brokers", "Another platform"]
    pick = st.pills("Add another account" if have else "Which platform do you use?", opts, key="cn_pick",
                    default=None if have else opts[0])
    if pick in names:
        _form(user, names[pick])
    elif pick == "Interactive Brokers":
        st.markdown(IBKR_TXT, unsafe_allow_html=True)
    elif pick:
        _other(owner)


def launcher(user, owner, money, col):
    """Kartın altındaki düğme; açılan pencere yalnızca kendini yeniler."""
    t = st.session_state.pop("_cn_toast", None)
    if t:
        st.toast(t)
    linked = bool(creds(user)["c"])
    if st.button("Manage connection" if linked else "Connect account", key="cn_btn", icon=":material/link:", width="stretch"):
        st.dialog("Connect your account")(body)(user, owner, money, col)
