/* Pulse FX (v6.0, Besitzer) — läuft im Hauptdokument der Streamlit-Seite (eingefügt über app._FX_JS). Aussehen: pulse_ui.py.
 * - GSAP 3.15.1: Seiteneinstieg (Titel-Buchstaben werden breit, Karten kommen nach, Werte steigen von der Unterkante ihrer
 *   Box auf), Scroll-Reveal für Karten und Charts.
 * - Lenis 1.3.30: weiches Scrollen mit Mausrad / Trackpad. Touch (iPad) behält das native Scrollen des Geräts — das ist dort
 *   schon flüssig, Lenis würde es nur verzögern.
 * - React-Bits-Effekte in reinem JS / CSS nachgebaut (React Bits braucht React, das hat eine Streamlit-Seite nicht für uns):
 *   Split Text (Titel), Spotlight-Kante (Karten), Star Border (Hauptknopf, CSS), Magnet-Fadenkreuz auf der Kurslinie im Kopf.
 * Regeln: nur opacity / transform / clip-path animieren (Ausnahme: Schriftbreite im Titel, dessen Kasten feste Höhe hat);
 *   nichts verändern, das React gehört — nur eigene Attribute (data-…), Inline-Stile und der Text der .ph-tip-Knoten;
 *   transform nach jeder Animation wieder entfernen (sonst bricht position:fixed der Großansicht); Zahlen werden nie
 *   hochgezählt — es steht zu keinem Zeitpunkt ein falscher Kurs da; alles, was versteckt wird, kommt spätestens per
 *   Zeitlimit zurück.
 */
(function () {
  var VER = "6.0";
  var W = window, D = document;
  if (W.__pulseFx && W.__pulseFx.v === VER) return;
  if (W.__pulseFx && W.__pulseFx.stop) { try { W.__pulseFx.stop(); } catch (e) {} }
  var FX = { v: VER, obs: [], off: [], lenis: null };
  W.__pulseFx = FX;

  var mm = function (q) { try { return W.matchMedia(q).matches; } catch (e) { return false; } };
  var RM = mm("(prefers-reduced-motion: reduce)");
  var FINE = mm("(hover: hover) and (pointer: fine)");
  var GSAP = "https://cdn.jsdelivr.net/npm/gsap@3.15.1/dist/gsap.min.js";
  var LENIS = "https://cdn.jsdelivr.net/npm/lenis@1.3.30/dist/lenis.min.js";

  function on(t, ev, fn, opt) { t.addEventListener(ev, fn, opt); FX.off.push(function () { t.removeEventListener(ev, fn, opt); }); }
  function all(sel, root) { return Array.prototype.slice.call((root || D).querySelectorAll(sel)); }
  function style(id, css) {
    var s = D.getElementById(id);
    if (!s) { s = D.createElement("style"); s.id = id; D.head.appendChild(s); }
    if (s.textContent !== css) s.textContent = css;
  }

  // ---------- Skripte laden (einmal, mit Zeitlimit)
  function load(src, ok, cb) {
    if (ok()) { cb(); return; }
    var fired = false, s = D.querySelector('script[data-pfx="' + src + '"]');
    function fire() { if (!fired) { fired = true; cb(); } }
    if (!s) {
      s = D.createElement("script"); s.src = src; s.async = true; s.crossOrigin = "anonymous";
      s.setAttribute("data-pfx", src); D.head.appendChild(s);
    }
    s.addEventListener("load", fire); s.addEventListener("error", fire);
    setTimeout(fire, 4000);
  }
  var gq = [], gReady = false;
  function withGsap(fn) { if (gReady) fn(W.gsap || null); else gq.push(fn); }
  function flushG() {
    if (gReady) return;
    gReady = true;
    var q = gq; gq = [];
    q.forEach(function (f) { try { f(W.gsap || null); } catch (e) {} });
  }
  load(GSAP, function () { return !!W.gsap; }, flushG);
  setTimeout(flushG, 1500);            // CDN zu langsam → ohne GSAP weiter statt warten

  // ---------- Valuation-Kopfkarte: Kacheln an den unteren Rand, Name so groß wie möglich
  var fitW = new WeakMap(), rowObs = new WeakSet();
  var ro = ("ResizeObserver" in W) ? new ResizeObserver(function () { schedule(40); }) : null;
  if (ro) FX.obs.push(ro);
  function fitBox(vr) {
    var col = vr.closest('[data-testid="stColumn"]');
    var row = vr.closest('[data-testid="stHorizontalBlock"]') || (col && col.parentElement);
    if (!row) return;
    if (ro && !rowObs.has(row)) {
      rowObs.add(row);
      all('[data-testid="stColumn"]', row).forEach(function (c) {
        if (!c.contains(vr) && c.parentElement === (col && col.parentElement)) ro.observe(c);
      });
    }
    vr.style.minHeight = "";
    var h = Math.floor(row.getBoundingClientRect().bottom - vr.getBoundingClientRect().top);
    if (h > vr.offsetHeight + 2) vr.style.minHeight = h + "px";
  }
  function fitName(hero, nm) {
    var w = hero.clientWidth - 48;
    var key = w + "|" + nm.getAttribute("aria-label") + "|" + (D.fonts && D.fonts.status);
    if (w < 60 || fitW.get(nm) === key) return;
    fitW.set(nm, key);
    var words = (nm.getAttribute("aria-label") || nm.textContent || "").split(/\s+/);
    var longest = Math.max.apply(null, words.map(function (x) { return x.length; }).concat([3]));
    var fs = Math.max(34, Math.min(116, Math.floor(w / (longest * 0.58))));
    nm.style.fontSize = fs + "px";
    var ws = nm.querySelectorAll(".vw");
    function wide() { var m = 0; for (var k = 0; k < ws.length; k++) m = Math.max(m, ws[k].offsetWidth); return m; }
    for (var i = 0; i < 26 && fs > 30 && (wide() > w + 1 || nm.offsetHeight > fs * 2.25); i++) {
      fs -= 4; nm.style.fontSize = fs + "px";
    }
  }
  function heroes() {
    all(".vright").forEach(function (vr) {
      var hero = vr.querySelector(".vhero"), nm = vr.querySelector(".vname");
      fitBox(vr);
      if (!hero || !nm) return;
      fitName(hero, nm);
      fitBox(vr);
    });
  }
  // Werte in Boxen: die längste Zahl eines Rasters bestimmt die Schriftgröße aller Werte darin (CSS --n in pulse_ui.py) — in
  //   einer Reihe sind alle gleich groß und keiner wird gekappt. Einzelne lange Texte („FY26 +57.9% · FY27 +52.1%“) bekommen
  //   data-long und eine eigene, kleinere Größe, statt alle anderen mit zu verkleinern.
  function fitValues() {
    var groups = new Map();
    all(".tile>.v,.kpi>.v,.ks-t>.ks-v").forEach(function (v) {
      var box = v.parentElement;
      var grid = box.classList.contains("kpi") ? box.closest('[data-testid="stHorizontalBlock"]') || box.parentElement : box.parentElement;
      if (!groups.has(grid)) groups.set(grid, []);
      groups.get(grid).push(v);
    });
    groups.forEach(function (vs, grid) {
      var ls = vs.map(function (v) { return Math.max(5, (v.textContent || "").trim().length); });
      var so = ls.slice().sort(function (a, b) { return a - b; });
      var n = so[so.length - 1];
      if (n > 13) n = Math.max(5, so.filter(function (x) { return x <= 13; }).pop() || 13);
      if (so.length >= 5 && n > so[Math.floor(so.length * 0.8) - 1] * 1.45) n = so[Math.floor(so.length * 0.8) - 1];
      vs.forEach(function (v, i) { if (ls[i] > n) v.setAttribute("data-long", ""); else if (v.hasAttribute("data-long")) v.removeAttribute("data-long"); });
      if (grid.style.getPropertyValue("--n") !== String(n)) grid.style.setProperty("--n", n);
    });
  }
  if (D.fonts && D.fonts.ready) D.fonts.ready.then(function () { schedule(0); });

  // ---------- Karten finden: Streamlit gibt umrandeten Containern keinen festen Namen → einmal am berechneten Rand
  //   erkennen und mit data-pcard markieren (eigenes Attribut, React lässt es in Ruhe). "top" = Karte, "in" = Karte in Karte.
  var seen = new WeakSet(), NOCARD = '[data-testid="stSidebar"],[data-testid="stPopoverBody"],.st-key-ai_panel,.st-key-entry_card,' +
    '[data-testid="stForm"],[data-testid="stDialog"]';
  function tagCards() {
    all('[data-testid="stMain"] [data-testid="stVerticalBlock"]').forEach(function (el) {
      if (seen.has(el)) return;
      seen.add(el);
      if (el.closest(NOCARD) || el.querySelector(".entry-mark")) return;
      var cs = W.getComputedStyle(el);
      if (parseFloat(cs.borderTopWidth) < 0.5 || parseFloat(cs.borderBottomWidth) < 0.5 || cs.borderTopStyle === "none") return;
      el.setAttribute("data-pcard", el.parentElement && el.parentElement.closest("[data-pcard]") ? "in" : "top");
    });
  }

  // ---------- Spotlight-Kante: die Ränder der Karten in der Nähe des Zeigers leuchten (nur Maus / Trackpad)
  if (FINE && !RM) {
    var ptr = null, pRaf = 0, litOnes = [];
    var paint = function () {
      pRaf = 0;
      if (!ptr) return;
      var next = [];
      all('[data-pcard="top"],.idx.ix').forEach(function (c) {
        var r = c.getBoundingClientRect();
        if (r.bottom < -60 || r.top > W.innerHeight + 60) return;
        var dx = Math.max(r.left - ptr.x, 0, ptr.x - r.right), dy = Math.max(r.top - ptr.y, 0, ptr.y - r.bottom);
        var d = Math.sqrt(dx * dx + dy * dy);
        if (d > 170) return;
        c.style.setProperty("--mx", (ptr.x - r.left).toFixed(0) + "px");
        c.style.setProperty("--my", (ptr.y - r.top).toFixed(0) + "px");
        c.style.setProperty("--lit", (1 - d / 170).toFixed(2));
        next.push(c);
      });
      litOnes.forEach(function (c) { if (next.indexOf(c) < 0) c.style.setProperty("--lit", "0"); });
      litOnes = next;
    };
    on(D, "pointermove", function (e) { ptr = { x: e.clientX, y: e.clientY }; if (!pRaf) pRaf = W.requestAnimationFrame(paint); },
      { passive: true });
    on(D.documentElement, "pointerleave", function () {
      ptr = null; litOnes.forEach(function (c) { c.style.setProperty("--lit", "0"); }); litOnes = [];
    });
  }

  // ---------- Seitenkopf: Fadenkreuz auf der echten Kurslinie (Maus und Finger)
  var phData = new WeakMap();
  function phSeries(ph) {
    var raw = ph.getAttribute("data-v"), c = phData.get(ph);
    if (!raw) return null;
    if (c && c.raw === raw) return c;
    var v = raw.split(",").map(Number), x = (ph.getAttribute("data-x") || "").split(",");
    c = { raw: raw, v: v, x: x.length === v.length ? x : null, lo: Math.min.apply(null, v), hi: Math.max.apply(null, v),
      dec: parseInt(ph.getAttribute("data-dec") || "2", 10), g: (ph.getAttribute("data-geo") || "70,122").split(",").map(Number) };
    phData.set(ph, c);
    return c;
  }
  var hot = null;
  function cool() { if (hot) { hot.removeAttribute("data-hot"); hot = null; } }
  function setText(el, t) { if (el && el.firstChild && el.firstChild.nodeType === 3 && el.firstChild.nodeValue !== t) el.firstChild.nodeValue = t; }
  function phMove(e) {
    var ph = e.target && e.target.closest ? e.target.closest(".ph[data-v]") : null;
    if (!ph) { cool(); return; }
    var s = phSeries(ph), r = ph.getBoundingClientRect(), n = s.v.length;
    var i = Math.max(0, Math.min(n - 1, Math.round((e.clientX - r.left) / r.width * (n - 1))));
    var px = i / (n - 1) * r.width;
    var py = (s.g[0] + (1 - (s.v[i] - s.lo) / ((s.hi - s.lo) || 1)) * s.g[1]) / 240 * r.height;      // wie pulse_ui.hero (_geo)
    var cx = ph.querySelector(".ph-cx"), dot = cx && cx.firstElementChild, tip = ph.querySelector(".ph-tip");
    if (!cx || !dot || !tip) return;
    setText(tip.children[0], s.v[i].toLocaleString("en-US", { minimumFractionDigits: s.dec, maximumFractionDigits: s.dec }));
    var p = (s.v[i] / s.v[0] - 1) * 100;
    setText(tip.children[1], (s.x ? s.x[i] + ", " : "") + (p >= 0 ? "+" : "−") + Math.abs(p).toFixed(2) + "% " + (ph.getAttribute("data-since") || "since the start"));
    cx.style.transform = "translate3d(" + px.toFixed(1) + "px,0,0)";
    dot.style.transform = "translate3d(0," + py.toFixed(1) + "px,0)";
    var tw = tip.offsetWidth, th = tip.offsetHeight;
    var tx = px + 18 + tw > r.width ? px - 18 - tw : px + 18, ty = Math.max(4, Math.min(r.height - th - 4, py - th - 14));
    tip.style.transform = "translate3d(" + tx.toFixed(1) + "px," + ty.toFixed(1) + "px,0)";
    if (hot !== ph) { cool(); hot = ph; ph.setAttribute("data-hot", ""); }
  }
  on(D, "pointermove", phMove, { passive: true });
  on(D, "pointerdown", phMove, { passive: true });
  on(D, "pointerup", function (e) { if (e.pointerType !== "mouse") setTimeout(cool, 1400); }, { passive: true });
  on(D, "pointercancel", cool, { passive: true });

  // ---------- Bewegung
  var TILES = ".tile,.kpi,.ks-t,.an-t,.idx.ix,.funnel>div";
  var VALS = ".tile>.v,.kpi>.v,.ks-t>.ks-v,.an-t>b,.ix-f,.funnel>div>b";
  var BLOCKS = '[data-pcard="top"],.idx.ix,.kpi,.demo-tiles,.critbar,.opp,.sb-card,.sb-hero,.feat,.eday,.regime,.heat';
  var tracked = new WeakSet(), pend = [];
  var skip = function (el) { return !!el.closest('[data-testid="stSidebar"],[data-testid="stPopoverBody"],.st-key-ai_panel,.pfs'); };
  // nur äußerste Blöcke bewegen — nie Karte und Inhalt gleichzeitig
  function outer(list) {
    return list.filter(function (el) {
      for (var p = el.parentElement; p; p = p.parentElement) if (list.indexOf(p) >= 0) return false;
      return !skip(el);
    });
  }
  function rise(g, root, at, tl) {
    var v = (root.matches(VALS) ? [root] : []).concat(all(VALS, root)).slice(0, 40);
    if (!v.length) return;
    tl.fromTo(v, { yPercent: 125, opacity: 0 }, { yPercent: 0, opacity: 1, duration: 0.75, ease: "expo.out",
      stagger: { amount: Math.min(0.34, v.length * 0.035) }, clearProps: "transform,opacity" }, at);
  }
  // Seiteneinstieg: Titel, dann Karten im sichtbaren Bereich, dann ihre Werte; darunter liegende warten aufs Scrollen
  function enter() {
    if (RM) return;
    tagCards();
    var vh = W.innerHeight || 800, vis = [], below = [];
    outer(all(BLOCKS, D.querySelector('[data-testid="stMain"]') || D)).forEach(function (el) {
      if (tracked.has(el)) return;
      var r = el.getBoundingClientRect();
      if (r.height < 8) return;
      tracked.add(el);
      (r.top < vh * 0.96 ? vis : below).push(el);
    });
    below.forEach(hide);
    all(".ph-s path,.fgx-comb i").forEach(function (p) {              // Linien im Moment des Aufdeckens neu zeichnen
      p.style.animation = "none"; void p.getBoundingClientRect(); p.style.animation = "";
    });
    withGsap(function (g) {
      if (!g) return;
      var tl = g.timeline();
      var ch = all(".ph .pc");
      if (ch.length) {
        tl.fromTo(ch, { opacity: 0, fontStretch: "62%", fontWeight: 200, yPercent: 26 },
          { opacity: 1, fontStretch: "118%", fontWeight: 780, yPercent: 0, duration: 1.05, ease: "expo.out",
            stagger: { amount: Math.min(0.42, ch.length * 0.045) }, clearProps: "transform,opacity,fontStretch,fontWeight" }, 0);
      }
      var sub = all(".ph-d,.ph-k");
      if (sub.length) tl.fromTo(sub, { opacity: 0 }, { opacity: 1, duration: 0.7, ease: "power2.out", clearProps: "opacity" }, 0.3);
      if (vis.length) {
        tl.fromTo(vis, { opacity: 0, y: 22 }, { opacity: 1, y: 0, duration: 0.8, ease: "expo.out",
          stagger: { amount: Math.min(0.36, vis.length * 0.06) }, clearProps: "transform,opacity" }, 0.12);
        vis.forEach(function (el, i) { rise(g, el, 0.24 + Math.min(0.36, vis.length * 0.06) * i / vis.length, tl); });
      }
      setTimeout(function () { if (tl.progress() < 1) tl.progress(1); }, 3200);          // Netz: nichts bleibt halb sichtbar
    });
  }

  // Scroll-Reveal
  var SEL = '[data-testid="stPlotlyChart"],.ltq-box,.an-card';
  var io = ("IntersectionObserver" in W) ? new IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) { io.unobserve(e.target); reveal(e.target); } });
  }, { rootMargin: "0px 0px -5% 0px", threshold: 0.02 }) : null;
  if (io) FX.obs.push(io);
  function hide(el) {
    if (!io) return;
    el.style.animation = "none"; el.style.transition = "none";
    el.style.opacity = "0"; el.style.transform = "translate3d(0,30px,0)";
    io.observe(el); pend.push(el);
  }
  function reveal(el) {
    var plot = el.getAttribute("data-testid") === "stPlotlyChart";
    withGsap(function (g) {
      if (g) {
        var tl = g.timeline();
        var to = { opacity: 1, y: 0, duration: plot ? 1.1 : 0.85, ease: "expo.out", clearProps: "transform,clipPath,transition,opacity,animation" };
        if (plot) { g.set(el, { clipPath: "inset(0% 100% 0% 0%)" }); to.clipPath = "inset(0% 0% 0% 0%)"; to.ease = "power3.inOut"; }
        tl.to(el, to, 0);
        if (!plot) rise(g, el, 0.1, tl);
      } else {
        el.style.transition = "opacity .7s ease, transform .7s cubic-bezier(.2,.7,.2,1)";
        el.style.opacity = "1"; el.style.transform = "";
        setTimeout(function () { el.style.transition = ""; el.style.opacity = ""; }, 800);
      }
    });
  }
  function scanReveal() {
    if (RM || !io || calm.on) return;                                       // während des Aufbaus nichts verstecken
    var vh = W.innerHeight || 800;
    outer(all(SEL + "," + BLOCKS)).forEach(function (el) {
      if (tracked.has(el)) return;
      var r = el.getBoundingClientRect();
      if (r.height < 8) return;
      tracked.add(el);
      if (r.top < vh * 0.97 || el.closest(".vright")) return;               // schon sichtbar: nicht anfassen
      hide(el);
    });
    all('[data-testid="stPlotlyChart"]').forEach(function (el) {            // Charts in Karten: eigener Aufzug beim Reinscrollen
      if (tracked.has(el)) return;
      tracked.add(el);
      var r = el.getBoundingClientRect();
      if (r.height < 8 || r.top < vh * 0.97) return;
      el.style.animation = "none"; el.style.opacity = "0"; io.observe(el); pend.push(el);
    });
  }
  // schnell übersprungene Elemente (Sprung nach unten) gleich zeigen; dazu zieht die Kopf-Linie beim Scrollen leicht nach
  var sT = null, pX = 0;
  function onScroll(e) {
    if (!RM && !pX) {
      pX = W.requestAnimationFrame(function () {
        pX = 0;
        var ph = D.querySelector(".ph"), s = ph && ph.querySelector(".ph-s");
        if (!s) return;
        var t = Math.max(0, 60 - ph.getBoundingClientRect().top);
        s.style.transform = t > 0 && t < 700 ? "translate3d(0," + (t * 0.16).toFixed(1) + "px,0)" : "";
      });
    }
    if (sT) return;
    sT = setTimeout(function () {
      sT = null;
      pend = pend.filter(function (el) {
        if (!el.isConnected) return false;
        if (el.getBoundingClientRect().bottom < 0) { io.unobserve(el); reveal(el); return false; }
        return el.style.opacity === "0";
      });
    }, 120);
  }
  on(D, "scroll", onScroll, { capture: true, passive: true });

  // ---------- Lenis: weiches Scrollen über die ganze Seite (nur Maus / Trackpad)
  function scroller() {
    var c = [D.querySelector('[data-testid="stMain"]'), D.querySelector('[data-testid="stAppViewContainer"]'),
      D.querySelector("section.main")];
    for (var i = 0; i < c.length; i++) {
      var el = c[i];
      if (el && el.scrollHeight > el.clientHeight + 40 && /(auto|scroll)/.test(W.getComputedStyle(el).overflowY)) return el;
    }
    return null;
  }
  // v6.0: ein einziger Wiederholungs-Timer ohne Obergrenze — vorher zählte jede DOM-Änderung während des Seitenaufbaus als
  //   Versuch, nach 40 gab das Skript auf und das weiche Scrollen blieb auf langsam ladenden Seiten ganz aus
  var lT = null;
  function initLenis() {
    if (!FINE || RM || FX.lenis || W.__pulseFx !== FX) return;
    var el = scroller();
    if (!el) { if (!lT) lT = setTimeout(function () { lT = null; initLenis(); }, 700); return; }
    load(LENIS, function () { return !!W.Lenis; }, function () {
      if (!W.Lenis || FX.lenis || W.__pulseFx !== FX) return;
      try {
        FX.lenis = new W.Lenis({
          wrapper: el, content: el.firstElementChild || el, autoRaf: true, lerp: 0.095, smoothWheel: true,
          wheelMultiplier: 1.05, allowNestedScroll: true,
          prevent: function (n) {
            return !!(n && n.closest && n.closest('[data-testid="stDataFrame"],[role="listbox"],[data-baseweb="popover"],' +
              '[data-testid="stPopoverBody"],.st-key-fx_news_list,.st-key-mk_news_list,.st-key-ai_panel'));
          }
        });
      } catch (e) { FX.lenis = null; }
    });
  }
  style("pulse-fx-css", ".lenis.lenis-smooth{scroll-behavior:auto!important}" +
    ".lenis.lenis-smooth [data-lenis-prevent]{overscroll-behavior:contain}.lenis.lenis-stopped{overflow:hidden}");

  // ---------- Seitenwechsel und erster Aufbau (v5.63, Aussehen v6.0): Während Streamlit rechnet, steht an derselben Stelle
  //   und in derselben Größe schon der Name der nächsten Seite, darunter läuft die Pulslinie. Ist der Lauf fertig, tauscht
  //   die Seite in einem Zug: der Titel leuchtet auf, die Karten kommen nach. Sicherheitsnetz: spätestens nach 12 s aufgedeckt.
  var PAGES = { "Markets": ["Markets"], "Stock Brief": ["Search a stock", 1], "Valuation": ["Valuation", 1], "Long Term": ["Long Term"],
    "Short Term": ["Swing & Short Term"], "Demo": ["Demo Account"], "Backtest": ["Strategy Lab"], "Forex & News": ["Forex & News"] };
  function appEl() { return D.querySelector('[data-testid="stApp"]'); }
  function runState() { var a = appEl(); return a ? a.getAttribute("data-test-script-state") : null; }
  var calm = { on: false, t0: 0, veil: null, showT: null, maxT: null };
  function veilEl() {
    if (calm.veil && calm.veil.isConnected) return calm.veil;
    var v = D.getElementById("pulse-veil");
    if (v) v.remove();
    v = D.createElement("div");
    v.id = "pulse-veil";
    v.setAttribute("aria-hidden", "true");
    v.innerHTML = '<div class="ph"><svg class="pv-s" viewBox="0 0 1000 240" preserveAspectRatio="none"><path pathLength="100" ' +
      'd="M0 150 H560 l14 -10 l12 10 h34 l10 14 l18 -112 l22 148 l14 -66 l12 16 h46 l16 -14 l16 14 H1000"></path></svg>' +
      '<div class="ph-c"><div class="ph-t"><span class="pv-t">Pulse</span></div><div class="ph-d pv-d">Loading</div></div></div>' +
      '<div class="pv-g"><b></b><b></b><b></b><b></b></div><div class="pv-g one"><b></b></div>';
    D.body.appendChild(v);
    calm.veil = v;
    return v;
  }
  function placeVeil(v) {
    var h = D.querySelector(".hdr-line"), r = h && h.getBoundingClientRect(), main = D.querySelector('[data-testid="stMain"]');
    if (!r || r.width < 60) { r = main ? main.getBoundingClientRect() : { left: 0, width: W.innerWidth, bottom: 80 }; r = { left: r.left + 20, width: r.width - 40, bottom: 80 }; }
    v.style.top = Math.round(Math.max(0, r.bottom) + 11) + "px";
    v.style.left = Math.round(r.left) + "px";
    v.style.width = Math.round(r.width) + "px";
  }
  function calmLabel(v) {
    var sec = "Markets", sym = "";
    try { var q = new URLSearchParams(W.location.search); sec = q.get("sec") || "Markets"; sym = q.get("sym") || ""; } catch (e) {}
    var p = PAGES[sec] || [sec], ph = v.firstElementChild;
    ph.className = "ph" + (p[1] ? " ph-sm" : "");
    v.querySelector(".ph-t").style.setProperty("--n", Math.max(4, p[0].length));
    v.querySelector(".pv-t").textContent = p[0];
    v.querySelector(".pv-d").textContent = sym && /Valuation|Markets|Stock/.test(sec) ? "Loading " + sym : "Loading";
  }
  function calmStart(src) {
    calm.src = src;
    if (calm.on) return;
    calm.on = true; calm.t0 = Date.now();
    D.body.classList.add("pcalm");
    D.body.classList.remove("preveal");
    clearTimeout(calm.showT); clearTimeout(calm.maxT);
    calm.showT = setTimeout(function () {             // nur wenn der Lauf spürbar dauert
      if (!calm.on) return;
      var v = veilEl(); calmLabel(v); placeVeil(v);
      v.classList.add("on");
    }, 110);
    calm.maxT = setTimeout(calmEnd, 12000);
  }
  function calmEnd() {
    if (!calm.on) return;
    calm.on = false;
    clearTimeout(calm.showT); clearTimeout(calm.maxT);
    // zwei Frames + kurze Pause, damit Charts / iframes ihre Größe haben, dann alles zusammen
    W.requestAnimationFrame(function () {
      W.requestAnimationFrame(function () {
        setTimeout(function () {
          if (calm.on) return;                        // inzwischen schon weitergeklickt
          try { fitValues(); heroes(); enter(); } catch (e) {}
          D.body.classList.add("preveal");
          D.body.classList.remove("pcalm");
          if (calm.veil) calm.veil.classList.remove("on");
          setTimeout(function () { D.body.classList.remove("preveal"); schedule(0); }, 420);
        }, 80);
      });
    });
  }
  var bodyMo = new MutationObserver(function () {
    var nav = D.body.classList.contains("pnav");
    if (nav && !calm.on) calmStart("nav");
    else if (!nav && calm.on && calm.src === "nav") calmEnd();
  });
  bodyMo.observe(D.body, { attributes: true, attributeFilter: ["class"] });
  FX.obs.push(bodyMo);
  // erster Aufbau: läuft das Skript gerade (erste Seite), ruhig verdecken, bis es fertig ist (max. 8 s)
  var bTry = 0;
  (function boot() {
    if (RM || calm.on || runState() !== "running" || D.querySelector(".entry-mark") || W.__pulseFx !== FX) return;
    if (!D.querySelector(".hdr-line,.p-load")) { if (bTry++ < 40) setTimeout(boot, 60); return; }
    calmStart("boot");
    var bootT = setInterval(function () {
      if (calm.src !== "boot") { clearInterval(bootT); return; }
      if (runState() !== "running" || Date.now() - calm.t0 > 8000) { clearInterval(bootT); calmEnd(); }
    }, 90);
    FX.off.push(function () { clearInterval(bootT); });
  })();
  style("pulse-calm-css",
    'body.pcalm [data-testid="stElementContainer"]:has(.hdr-line)~*{opacity:0!important;transition:opacity .16s ease!important;' +
    'pointer-events:none}' +
    'body.preveal [data-testid="stElementContainer"]:has(.hdr-line)~*{transition:opacity .3s ease!important}' +
    '#pulse-veil{position:fixed;z-index:999990;pointer-events:none;opacity:0;transition:opacity .22s ease;font-family:var(--sans)}' +
    '#pulse-veil.on{opacity:1}#pulse-veil .ph{margin-bottom:16px}' +
    '#pulse-veil .ph-t{color:var(--hair2)}#pulse-veil .ph-d{color:var(--mute)}' +
    '#pulse-veil .pv-s{position:absolute;inset:0;width:100%;height:100%;' +
    '-webkit-mask-image:linear-gradient(90deg,transparent 0,rgba(0,0,0,.4) 30%,#000 60%);mask-image:linear-gradient(90deg,transparent 0,rgba(0,0,0,.4) 30%,#000 60%)}' +
    '#pulse-veil .pv-s path{fill:none;stroke:var(--acc);stroke-width:2.4;vector-effect:non-scaling-stroke;stroke-linecap:round;' +
    'stroke-linejoin:round;stroke-dasharray:22 78;stroke-dashoffset:22}' +
    '#pulse-veil.on .pv-s path{animation:pvrun 1.5s linear infinite}@keyframes pvrun{from{stroke-dashoffset:22}to{stroke-dashoffset:-78}}' +
    '#pulse-veil .pv-g{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin-bottom:12px;max-height:188px;overflow:hidden}' +
    '#pulse-veil .pv-g b{display:block;height:188px;border-radius:16px;border:1px solid var(--hair);background:var(--panel)}' +
    '#pulse-veil .pv-g.one{grid-template-columns:1fr;max-height:320px}#pulse-veil .pv-g.one b{height:320px}' +
    '@media (prefers-reduced-motion:reduce){#pulse-veil .pv-s path{animation:none!important;stroke-dasharray:none}}');

  // ---------- Takt: auf DOM-Änderungen von Streamlit reagieren (gebündelt)
  var tmr = null;
  function run() {
    tmr = null;
    try { tagCards(); } catch (e) {}
    try { heroes(); } catch (e) {}
    try { fitValues(); } catch (e) {}
    try { scanReveal(); } catch (e) {}
    initLenis();
  }
  function schedule(ms) { if (tmr) clearTimeout(tmr); tmr = setTimeout(run, ms == null ? 70 : ms); }
  var mo = new MutationObserver(function () { schedule(); });
  mo.observe(D.body, { childList: true, subtree: true });
  FX.obs.push(mo);
  on(W, "resize", function () { schedule(120); }); on(W, "orientationchange", function () { schedule(120); });
  FX.stop = function () {
    FX.obs.forEach(function (o) { try { o.disconnect(); } catch (e) {} });
    FX.off.forEach(function (f) { try { f(); } catch (e) {} });
    if (tmr) clearTimeout(tmr);
    if (FX.lenis) { try { FX.lenis.destroy(); } catch (e) {} FX.lenis = null; }
    pend.forEach(function (el) { el.style.opacity = ""; el.style.transform = ""; el.style.transition = ""; });
  };
  schedule(0);
})();
