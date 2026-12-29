"""
========================================================================
 PULSE → KENDİ DEMO HESABINI BAĞLA  (connect.py)  —  v5.76
========================================================================
Kullanıcı sol menüdeki "Broker account" kartından bir platform seçer, kendi API anahtarını yazar ve Pulse o hesabın
bakiyesini ve açık pozisyonlarını gösterir.

Kurallar (Besitzer, 29.12.2026):
  * Yalnızca DEMO / kâğıt hesaplar. Her platformun adresi sabittir ve gerçek paraya giden adres bu dosyada yoktur.
    Demo anahtarı aynı zamanda gerçek hesaba giren platformlar (ör. Capital.com) bilerek eklenmedi.
  * Yalnızca OKUR: bu dosyada emir gönderen hiçbir istek yok.
  * Anahtarlar hiçbir yerde gösterilmez, loglanmaz, tarayıcı yedeğine ve profile yazılmaz. Kalıcı kayıt yalnızca şifreli
    (bkz. _seal; ana anahtar Streamlit Secrets'tan: PULSE_VAULT_KEY, yoksa [pulse_store] token'ından türetilir). İkisi de
    yoksa anahtar yalnızca o oturumun belleğinde kalır.
Yeni platform eklemek: PROVIDERS'a bir kayıt + bir okuma fonksiyonu.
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
from datetime import datetime, timezone
from urllib.parse import urlencode

import requests
import streamlit as st

import backend as bk

CONNECT_VERSION = "5.76"
KV, WISH = "brokers", "broker_wish"
TTL = 60                      # sn: bakiye en fazla bu sıklıkta yenilenir
TRIES, TRIES_SEC = 8, 600     # hesap başına en fazla deneme
_LOCK = globals().get("_LOCK") or threading.RLock()
_SNAP = globals().get("_SNAP", {})        # (uid, pid, iz) → {"ok", "d", "err", "ts", "run"}
_TRY = globals().get("_TRY", {})          # uid → [zaman]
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


BAD = "{} did not accept these details. Check that you copied every field completely and that the key belongs to the demo account."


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


# ================================================================ platformlar (yalnızca demo adresleri, yalnızca okuma)
ALPACA = "https://paper-api.alpaca.markets/v2"
T212 = "https://demo.trading212.com/api/v0"
OKX = ("https://eea.okx.com", "https://www.okx.com")       # hep "x-simulated-trading: 1" ile
BINANCE = "https://demo-api.binance.com"
BYBIT = "https://api-demo.bybit.com"
BITGET = "https://api.bitget.com"                          # hep "paptrading: 1" ile


def read_alpaca(c):
    if not c["key"].startswith("PK"):
        raise ConnectError("This is not a paper key. Alpaca paper keys start with PK — switch to Paper Trading and create one there.")
    h = {"APCA-API-KEY-ID": c["key"], "APCA-API-SECRET-KEY": c["secret"]}
    code, a = _call("GET", ALPACA + "/account", h, "Alpaca")
    if code != 200 or not isinstance(a, dict) or "equity" not in a:
        raise ConnectError(BAD.format("Alpaca"))
    code, p = _call("GET", ALPACA + "/positions", h, "Alpaca")
    p = p if code == 200 and isinstance(p, list) else []
    return _snap(_num(a["equity"]), a.get("currency"), _num(a.get("cash")), sum(_num(x.get("unrealized_pl")) for x in p),
                 [_pos(x.get("symbol"), x.get("qty"), x.get("market_value"), x.get("unrealized_pl")) for x in p],
                 a.get("account_number"))


def read_t212(c):
    h = {"Authorization": "Basic " + base64.b64encode(f"{c['key']}:{c['secret']}".encode()).decode()}
    code, a = _call("GET", T212 + "/equity/account/summary", h, "Trading 212")
    if code == 403:
        raise ConnectError("The key works but may not read the account. Create it again and allow “Account data” and “Portfolio”.")
    if code != 200 or not isinstance(a, dict) or "totalValue" not in a:
        raise ConnectError(BAD.format("Trading 212"))
    code, p = _call("GET", T212 + "/equity/positions", h, "Trading 212")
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
         "OK-ACCESS-PASSPHRASE": c["phrase"], "x-simulated-trading": "1", "Content-Type": "application/json"}
    _, j = _call("GET", base + path, h, "OKX")
    return str((j or {}).get("code")), (j or {}).get("data") or []


OKX_ERR = {"50105": "The passphrase is wrong. It is the one you chose when you created the key.",
           "50113": "The secret key does not fit the API key. Please copy it again.",
           "50101": "This key belongs to the real account. Create one under Trade → Demo Trading → Demo Trading API.",
           "50110": "The key only works from certain IP addresses. Create one without an IP address."}


def read_okx(c):
    code, a, base = "", [], ""
    for base in OKX:                       # Avrupa hesabı → eea, diğerleri → www; anahtar yalnızca birinde tanımlıdır
        code, a = _okx(base, "/api/v5/account/balance", c)
        if code not in ("50119", "50111"):
            break
    if code != "0" or not a:
        raise ConnectError(OKX_ERR.get(code) or BAD.format("OKX"))
    _, p = _okx(base, "/api/v5/account/positions", c)
    free = [_num(x.get("availEq") or x.get("availBal")) for x in a[0].get("details") or [] if x.get("ccy") in ("USDT", "USDC", "USD", "EUR")]
    return _snap(_num(a[0].get("totalEq")), "USD", sum(free) if free else None, sum(_num(x.get("upl")) for x in p),
                 [_pos(x.get("instId"), x.get("pos"), x.get("notionalUsd"), x.get("upl")) for x in p], c["key"])


STABLE = ("USDT", "USDC", "FDUSD", "USD", "TUSD", "BUSD", "DAI")


def read_binance(c):
    q = urlencode({"omitZeroBalances": "true", "recvWindow": 10000, "timestamp": int(time.time() * 1000)})
    code, a = _call("GET", f"{BINANCE}/api/v3/account?{q}&signature={_hmac(c['secret'], q)}", {"X-MBX-APIKEY": c["key"]}, "Binance")
    if code != 200 or not isinstance(a, dict) or "balances" not in a:
        raise ConnectError({-1022: "The secret key does not fit the API key. Please copy it again."}.get((a or {}).get("code"))
                           or BAD.format("Binance"))
    code, t = _call("GET", BINANCE + "/api/v3/ticker/price", None, "Binance")
    px = {x.get("symbol"): _num(x.get("price")) for x in t} if code == 200 and isinstance(t, list) else {}
    cash, rest = 0.0, []
    for b in a["balances"]:
        n = _num(b.get("free")) + _num(b.get("locked"))
        if b.get("asset") in STABLE:
            cash += n
        elif n and px.get(f"{b.get('asset')}USDT"):
            rest.append(_pos(b["asset"], n, n * px[f"{b['asset']}USDT"]))
    return _snap(cash + sum(x["value"] for x in rest), "USD", cash, None, rest, c["key"])


def _bybit(path, q, c):
    ts, q = str(int(time.time() * 1000)), urlencode(q)
    h = {"X-BAPI-API-KEY": c["key"], "X-BAPI-TIMESTAMP": ts, "X-BAPI-RECV-WINDOW": "10000",
         "X-BAPI-SIGN": _hmac(c["secret"], ts + c["key"] + "10000" + q)}
    _, j = _call("GET", f"{BYBIT}{path}?{q}", h, "Bybit")
    return (j or {}).get("retCode"), ((j or {}).get("result") or {}).get("list") or []


def read_bybit(c):
    code, a = _bybit("/v5/account/wallet-balance", {"accountType": "UNIFIED"}, c)
    if code != 0 or not a:
        raise ConnectError({10004: "The secret key does not fit the API key. Please copy it again.",
                            10010: "The key only works from certain IP addresses. Create one without an IP address."}.get(code)
                           or BAD.format("Bybit"))
    _, p = _bybit("/v5/position/list", {"category": "linear", "settleCoin": "USDT"}, c)
    return _snap(_num(a[0].get("totalEquity")), "USD", _num(a[0].get("totalAvailableBalance")), _num(a[0].get("totalPerpUPL")),
                 [_pos(x.get("symbol"), _num(x.get("size")) * (-1 if x.get("side") == "Sell" else 1), x.get("positionValue"),
                       x.get("unrealisedPnl")) for x in p], c["key"])


def _bitget(path, c):
    ts = str(int(time.time() * 1000))
    h = {"ACCESS-KEY": c["key"], "ACCESS-SIGN": _hmac(c["secret"], ts + "GET" + path, True), "ACCESS-TIMESTAMP": ts,
         "ACCESS-PASSPHRASE": c["phrase"], "paptrading": "1", "locale": "en-US", "Content-Type": "application/json"}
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
                                "40099": "This key belongs to the real account. Create a Demo API Key instead.",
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
PROVIDERS = {
    "alpaca": {"name": "Alpaca", "kind": "US stocks and ETFs", "read": read_alpaca, "fields": (("key", "API key ID", False), _S),
               "url": "https://app.alpaca.markets/", "steps": ("Log in and switch to <b>Paper Trading</b>.",
                                                               "On the home page open <b>API Keys</b> and generate new keys.")},
    "t212": {"name": "Trading 212", "kind": "stocks and ETFs, also Europe", "read": read_t212, "fields": (_K, _S),
             "url": "https://www.trading212.com/", "steps": ("In the app switch to <b>Practice</b>.",
                                                             "Open <b>Settings → API</b> and generate a key. Allow account data and "
                                                             "portfolio.")},
    "okx": {"name": "OKX", "kind": "crypto", "read": read_okx, "fields": (_K, _S, _P), "url": "https://www.okx.com/",
            "steps": ("Log in and open <b>Trade → Demo Trading</b>.",
                      "Click your profile icon, then <b>Demo Trading API</b>, and create a key.")},
    "binance": {"name": "Binance", "kind": "crypto", "read": read_binance, "fields": (_K, _S), "url": "https://demo.binance.com/",
                "steps": ("Log in and open <b>Demo Trading</b>.", "Open <b>API Key Management</b> there and create a key.")},
    "bybit": {"name": "Bybit", "kind": "crypto", "read": read_bybit, "fields": (_K, _S), "url": "https://www.bybit.com/",
              "steps": ("Log in and switch to <b>Demo Trading</b>.", "Move to your profile picture, open <b>API</b> and create a key.")},
    "bitget": {"name": "Bitget", "kind": "crypto", "read": read_bitget, "fields": (_K, _S, _P), "url": "https://www.bitget.com/",
               "steps": ("Log in and switch to <b>Demo Trading</b>.", "Open <b>API Key Management</b> and create a <b>Demo API Key</b>.")},
}


# ================================================================ şifreli kayıt
def _uid(user):
    return hashlib.sha256(("pulse-connect|" + str(user or "").strip().lower()).encode()).hexdigest()[:32]


def _keys(uid):
    """Bu kullanıcıya özel iki anahtar (şifreleme, imza); ana anahtar yoksa None → yalnızca oturum belleği."""
    master = str(os.environ.get("PULSE_VAULT_KEY") or "").strip()
    if len(master) < 16:
        master = str(bk.CFG["store"].get("token") or "") if bk.store_mode() == "github" else ""
    if len(master) < 16:
        return None
    return tuple(hmac.new(master.encode(), f"pulse-connect-v1|{w}|{uid}".encode(), hashlib.sha256).digest() for w in ("enc", "mac"))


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


def can_save(user):
    return _keys(_uid(user)) is not None


def _load(uid):
    keys, out = _keys(uid), {}
    for pid, e in (((bk.kv_get(KV) or {}).get("users") or {}).get(uid) or {}).items() if keys else ():
        try:
            c = _open(keys, str(e["enc"]))
            if pid in PROVIDERS and all(c.get(f[0]) for f in PROVIDERS[pid]["fields"]):
                out[pid] = c
        except Exception:                 # ana anahtar değişti → kullanıcı yeniden bağlanır
            continue
    return out


def _store(uid, pid, c):
    """c=None siler. Depo okunamadıysa yazmaz (başkalarının kaydı ezilmesin). → kaydedildi mi?"""
    keys = _keys(uid)
    if c is not None and keys is None:
        return False
    with _LOCK:
        allu = bk.kv_get(KV) or {"v": 1, "users": {}}
        if not bk.kv_loaded(KV):
            return False
        mine = allu.setdefault("users", {}).setdefault(uid, {})
        if c is None:
            if mine.pop(pid, None) is None:
                return True
        else:
            mine[pid] = {"enc": _seal(keys, c), "ts": int(time.time())}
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
    """Bu oturumun bağlantıları {pid: alanlar}. Yalnızca oturum belleğinde (STORE / profile / tarayıcı yedeğine gitmez)."""
    uid, m = _uid(user), st.session_state.get("_cn")
    if not isinstance(m, dict) or m.get("u") != uid:
        m = {"u": uid, "c": _load(uid), "mem": []}
        st.session_state["_cn"] = m
    return m


# ================================================================ bakiye (arka planda, sayfayı bekletmez)
def _mark(c):
    return hashlib.sha256(json.dumps(c, sort_keys=True).encode()).hexdigest()[:12]


def _refresh(key, pid, c):
    try:
        with _SLOTS:
            d, err = PROVIDERS[pid]["read"](c), ""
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


def connect(user, pid, c, keep=True):
    """Dener ve başarılıysa bağlar → (anlık durum, kalıcı kaydedildi mi). Hata: ConnectError."""
    uid = _uid(user)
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
    s = _refresh((uid, pid, _mark(c)), pid, c)
    if not s["ok"]:
        raise ConnectError(s["err"])
    m = creds(user)
    m["c"][pid] = c
    saved = bool(keep) and _store(uid, pid, c)
    m["mem"] = [x for x in m["mem"] if x != pid] + ([] if saved else [pid])
    return s, saved


def disconnect(user, pid):
    m = creds(user)
    c = m["c"].pop(pid, None)
    m["mem"] = [x for x in m["mem"] if x != pid]
    if c:
        _SNAP.pop((m["u"], pid, _mark(c)), None)
    return _store(m["u"], pid, None)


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
# <style> etiketi olmadan: arayüz bunu sol menünün var olan stil bloğuna ekler (aynı metinde ikinci bir blok yazı olarak görünürdü)
CSS = """
.st-key-cn_btn{margin:14px 0 -.65rem}
.st-key-cn_btn button{min-height:42px;border-radius:10px;font-weight:700}
.side-card.ib .cn-t{font-size:15px}
.cn-steps{margin:2px 0 18px !important;padding-left:20px;color:#C4CAD4;font-size:13.5px;line-height:1.6}
.cn-steps b{color:#ECEEF1}
.cn-note{font-size:12.5px;line-height:1.5;color:#A3ABB8;padding-bottom:16px}
.cn-err{font-size:13px;line-height:1.5;color:#F8A5A5;border:1px solid rgba(248,113,113,.4);border-radius:10px;padding:9px 12px;margin-bottom:14px}
.cn-row{border:1px solid #22262D;border-radius:12px;background:#111317;padding:11px 13px;margin-bottom:14px}
.cn-row .t{display:flex;justify-content:space-between;gap:10px;align-items:baseline}
.cn-row .t b{font-size:14px;color:#ECEEF1}
.cn-row .t .mono{font-size:15px;font-weight:700}
.cn-row .s{font-size:12px;color:#A3ABB8;margin-top:3px}
.cn-pos{display:flex;justify-content:space-between;gap:10px;font-size:12.5px;padding:5px 0;border-top:1px solid #1C1F25;color:#C4CAD4}
"""


def _ago(ts):
    m = int(max(0, time.time() - (ts or 0)) // 60)
    return "just now" if m < 1 else f"{m} min ago" if m < 60 else f"{m // 60} h ago"


def cards(user, money, col):
    """Sol menü: bağlı her hesap için bir kart; hiç yoksa davet kartı. money / col: app.py'nin biçim yardımcıları."""
    esc, out = html.escape, []
    for pid, c in creds(user)["c"].items():
        s, name = snap(user, pid, c), PROVIDERS[pid]["name"]
        d = (s or {}).get("d")
        if d:
            sub = f"Cash {money(d['cash'], d['ccy'], 0)}" if d["cash"] is not None else f"{d['n']} open positions"
            if d["upl"]:
                sub += (f' · <span style="color:{col(d["upl"])};font-weight:700">{"+" if d["upl"] > 0 else ""}'
                        f'{money(d["upl"], d["ccy"], 0)} open</span>')
            big = f'<b class="mono">{money(d["value"], d["ccy"], 0)}</b>'
            dot, stat = ("on", "Connected") if s["ok"] else ("warn", f"Last value {_ago(s.get('ok_ts'))}")
        elif s and s.get("err"):
            big, sub, dot, stat = '<b class="cn-t">Not reachable</b>', esc(s["err"][:110]), "warn", "Check the key"
        else:
            big, sub, dot, stat = '<b class="cn-t">Loading…</b>', "Reading your account", "warn", "Connecting"
        out.append(f'<div class="side-card ib"><span class="sc-k">{esc(name)} · Demo</span>{big}<span class="sc-sub">{sub}</span>'
                   f'<span class="sc-b"><i class="{dot}"></i>{esc(stat)}</span></div>')
    if not out:
        out.append('<div class="side-card ib"><span class="sc-k">Broker account</span><b class="cn-t">Not connected</b>'
                   '<span class="sc-sub">Link your own demo account with an API key.</span></div>')
    return "".join(out)


def _row(user, pid, c, money, col):
    s = snap(user, pid, c) or {}
    d, name = s.get("d"), PROVIDERS[pid]["name"]
    h = f'<div class="cn-row"><div class="t"><b>{html.escape(name)} · Demo</b>'
    h += f'<span class="mono">{money(d["value"], d["ccy"], 0)}</span></div>' if d else "<span>…</span></div>"
    keep = "only until you reload or sign out" if pid in creds(user)["mem"] else "saved encrypted"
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
    if st.button(f"Disconnect {name}", key=f"cn_off_{pid}"):
        ok = disconnect(user, pid)
        st.session_state["_cn_toast"] = (f"{name} disconnected. You can also delete the key at {name}." if ok else
                                         f"{name} is disconnected here, but the saved copy could not be deleted. Please try again.")
        st.rerun()


def _form(user, pid):
    p = PROVIDERS[pid]
    li = "".join(f"<li>{x}</li>" for x in p["steps"])
    st.markdown(f'<ol class="cn-steps"><li><a href="{p["url"]}" target="_blank" rel="noopener">Open {p["name"]}</a> '
                f'({p["kind"]}).</li>{li}</ol>', unsafe_allow_html=True)
    with st.form(f"cn_form_{pid}", border=False):
        v = {f[0]: st.text_input(f[1], key=f"cn_{pid}_{f[0]}", type="password" if f[2] else "default", autocomplete="off", max_chars=256)
             for f in p["fields"]}
        save = can_save(user)
        keep = st.checkbox("Stay connected on all my devices", value=True, key=f"cn_keep_{pid}") if save else False
        go = st.form_submit_button(f"Connect {p['name']}", type="primary", width="stretch")
    if go:
        try:
            with st.spinner(f"Asking {p['name']}…"):
                _, saved = connect(user, pid, v, keep)
        except ConnectError as ex:
            st.markdown(f'<div class="cn-err">{html.escape(str(ex))}</div>', unsafe_allow_html=True)
        else:
            for f in p["fields"]:
                st.session_state.pop(f"cn_{pid}_{f[0]}", None)
            st.session_state["_cn_toast"] = f"{p['name']} connected" + ("" if saved or not keep else " for this session only")
            st.rerun()
    st.markdown('<div class="cn-note">Demo accounts only. Pulse reads your balance and positions and places no orders. '
                + ("Your key is stored encrypted." if save else "Your key is kept only until you reload the page or sign out.")
                + "</div>", unsafe_allow_html=True)


IBKR_TXT = ('<div class="cn-note">Interactive Brokers has no simple API key for this. It needs the program <b>IB Gateway</b> running on your '
            "own computer, so it cannot be linked with a form here.</div>")
OTHER_TXT = ('<div class="cn-note">Pulse can link every platform that offers an official API and a demo account. Some apps, such as Trade '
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
    for pid, c in list(have.items()):
        _row(user, pid, c, money, col)
    names = {p["name"]: k for k, p in PROVIDERS.items() if k not in have}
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
