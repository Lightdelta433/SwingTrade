/* Pulse FX (v5.57, Besitzer) — läuft im Hauptdokument der Streamlit-Seite (eingefügt über app._FX_JS).
 * - GSAP (cdn.jsdelivr.net, gsap 3.15.1): Intro des Firmennamens in der Valuation-Kopfkarte (Buchstaben steigen
 *   mit Unschärfe auf), Kacheln gestaffelt, Magnet-Effekt unter der Maus, Scroll-Reveal für Charts und Karten.
 * - Lenis (lenis 1.3.30): weiches Scrollen mit Mausrad / Trackpad am Desktop. Touch (iPad) bleibt das native
 *   Scrollen des Geräts — das ist dort schon flüssig und Lenis würde es nur verzögern.
 * Regeln: nur opacity / transform / filter / clip-path animieren; nichts verändern, das React gehört (keine
 * Kindknoten einfügen oder entfernen); alles, was versteckt wird, kommt spätestens über den CSS-Rückfall zurück.
 */
(function () {
  var VER = "5.57";
  var W = window, D = document;
  if (W.__pulseFx && W.__pulseFx.v === VER) return;
  if (W.__pulseFx && W.__pulseFx.stop) { try { W.__pulseFx.stop(); } catch (e) {} }
  var FX = { v: VER, obs: [], lenis: null };
  W.__pulseFx = FX;

  var mm = function (q) { try { return W.matchMedia(q).matches; } catch (e) { return false; } };
  var RM = mm("(prefers-reduced-motion: reduce)");
  var FINE = mm("(hover: hover) and (pointer: fine)");
  var GSAP = "https://cdn.jsdelivr.net/npm/gsap@3.15.1/dist/gsap.min.js";
  var LENIS = "https://cdn.jsdelivr.net/npm/lenis@1.3.30/dist/lenis.min.js";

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
  function flushG() { if (gReady) return; gReady = true; var q = gq; gq = []; q.forEach(function (f) { try { f(W.gsap || null); } catch (e) {} }); }
  load(GSAP, function () { return !!W.gsap; }, flushG);
  setTimeout(flushG, 1200);            // CDN zu langsam → CSS-Rückfall statt Warten

  // ---------- Valuation-Kopfkarte
  var seen = new WeakMap(), hov = new WeakSet(), fitW = new WeakMap(), rowObs = new WeakSet();
  var ro = ("ResizeObserver" in W) ? new ResizeObserver(function () { schedule(40); }) : null;
  if (ro) FX.obs.push(ro);

  // Kacheln an den unteren Rand: .vright so hoch wie die Zeile (linke Spalte) ab seiner Oberkante
  function fitBox(vr) {
    var col = vr.closest('[data-testid="stColumn"]');
    var row = vr.closest('[data-testid="stHorizontalBlock"]') || (col && col.parentElement);
    if (!row) return;
    if (ro && !rowObs.has(row)) {
      rowObs.add(row);
      Array.prototype.forEach.call(row.querySelectorAll('[data-testid="stColumn"]'), function (c) {
        if (!c.contains(vr) && c.parentElement === (col && col.parentElement)) ro.observe(c);
      });
    }
    vr.style.minHeight = "";
    var h = Math.floor(row.getBoundingClientRect().bottom - vr.getBoundingClientRect().top);
    if (h > vr.offsetHeight + 2) vr.style.minHeight = h + "px";
  }

  // Schriftgröße: so groß wie möglich, längstes Wort passt in eine Zeile, höchstens zwei Zeilen
  function fitName(hero, nm) {
    var w = hero.clientWidth - 48;
    var key = w + "|" + nm.getAttribute("aria-label");
    if (w < 60 || fitW.get(nm) === key) return;
    fitW.set(nm, key);
    var words = (nm.getAttribute("aria-label") || nm.textContent || "").split(/\s+/);
    var longest = Math.max.apply(null, words.map(function (x) { return x.length; }).concat([3]));
    var fs = Math.max(34, Math.min(104, Math.floor(w / (longest * 0.62))));
    nm.style.fontSize = fs + "px";
    var ws = nm.querySelectorAll(".vw");        // offsetWidth / offsetHeight ignorieren Transforms des Intros
    function wide() { var m = 0; for (var k = 0; k < ws.length; k++) m = Math.max(m, ws[k].offsetWidth); return m; }
    for (var i = 0; i < 24 && fs > 30 && (wide() > w + 1 || nm.offsetHeight > fs * 2.25); i++) {
      fs -= 4; nm.style.fontSize = fs + "px";
    }
  }

  function show(els) { Array.prototype.forEach.call(els, function (e) { e.style.animation = "none"; e.style.opacity = "1"; }); }

  function intro(vr, nm) {
    var words = nm.querySelectorAll(".vw"), chars = nm.querySelectorAll(".vc");
    var grid = vr.querySelector(".vgrid"), tiles = vr.querySelectorAll(".vgrid .tile");
    var sub = vr.querySelector(".vsub"), aur = vr.querySelector(".vaur");
    if (RM) { show(words); if (grid) show([grid]); return; }
    withGsap(function (g) {
      if (!g) {                        // ohne GSAP: dieselbe Bewegung als CSS-Keyframes
        Array.prototype.forEach.call(chars, function (c, i) {
          c.style.animation = "vcin .95s cubic-bezier(.16,1,.3,1) " + (i * 45) + "ms both, vshine 7s ease-in-out " +
            (2.6 + i * 0.09).toFixed(2) + "s infinite";
        });
        show(words); if (grid) show([grid]);
        return;
      }
      g.set(chars, { opacity: 0, yPercent: 85, rotateX: -78, filter: "blur(12px)" });
      if (tiles.length) g.set(tiles, { opacity: 0, y: 18, transition: "none" });
      show(words); if (grid) show([grid]);
      var tl = g.timeline({ defaults: { ease: "expo.out" } });
      tl.to(chars, { opacity: 1, yPercent: 0, rotateX: 0, filter: "blur(0px)", duration: 1.15,
        stagger: { each: 0.045 }, clearProps: "transform,filter" }, 0);
      if (aur) tl.fromTo(aur, { opacity: 0, scale: 0.82 }, { opacity: 1, scale: 1, duration: 1.8, ease: "power2.out",
        clearProps: "transform" }, 0);
      if (sub) tl.fromTo(sub, { opacity: 0, y: 10 }, { opacity: 1, y: 0, duration: 0.9, clearProps: "transform" }, 0.35);
      if (tiles.length) tl.to(tiles, { opacity: 1, y: 0, duration: 0.75, stagger: 0.035, ease: "power3.out",
        clearProps: "transform,transition" }, 0.2);
    });
  }

  // Desktop: Buchstaben heben sich unter der Maus an, Lichtkegel folgt dem Zeiger
  function bindHover(hero) {
    if (!FINE || RM || hov.has(hero)) return;
    hov.add(hero);
    var qs = new WeakMap(), cs = [];
    function q(c) {
      var g = W.gsap; if (!g) return null;
      var f = qs.get(c);
      if (!f) { f = g.quickTo(c, "y", { duration: 0.45, ease: "power3.out" }); qs.set(c, f); }
      return f;
    }
    hero.addEventListener("pointerenter", function () {
      cs = Array.prototype.map.call(hero.querySelectorAll(".vc"), function (c) {
        var r = c.getBoundingClientRect(); return { c: c, x: r.left + r.width / 2, y: r.top + r.height / 2 };
      });
    });
    hero.addEventListener("pointermove", function (e) {
      var r = hero.getBoundingClientRect();
      hero.style.setProperty("--mx", (e.clientX - r.left) + "px");
      hero.style.setProperty("--my", (e.clientY - r.top) + "px");
      cs.forEach(function (o) {
        var d = Math.hypot(e.clientX - o.x, (e.clientY - o.y) * 0.6), f = q(o.c);
        if (f) f(-Math.max(0, 1 - d / 140) * 12);
      });
    });
    hero.addEventListener("pointerleave", function () {
      hero.style.setProperty("--mx", "-999px");
      cs.forEach(function (o) { var f = q(o.c); if (f) f(0); });
    });
  }

  function heroes() {
    Array.prototype.forEach.call(D.querySelectorAll(".vright"), function (vr) {
      var hero = vr.querySelector(".vhero"), nm = vr.querySelector(".vname");
      fitBox(vr);
      if (!hero || !nm) return;
      fitName(hero, nm);
      var key = nm.getAttribute("aria-label") || nm.textContent;
      if (seen.get(nm) !== key) { seen.set(nm, key); intro(vr, nm); }
      bindHover(hero);
      fitBox(vr);                      // Schriftgröße kann die Höhe ändern
    });
  }

  // ---------- Scroll-Reveal: Charts und Karten, die beim ersten Erscheinen unterhalb des Bildschirms liegen
  var tracked = new WeakSet();
  var SEL = '[data-testid="stPlotlyChart"], .ltq-box, .an-card, .tile';
  var io = ("IntersectionObserver" in W) ? new IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) { io.unobserve(e.target); reveal(e.target); } });
  }, { rootMargin: "0px 0px -4% 0px", threshold: 0.02 }) : null;
  if (io) FX.obs.push(io);

  function reveal(el) {
    var plot = el.getAttribute("data-testid") === "stPlotlyChart";
    withGsap(function (g) {
      if (g) {
        var to = { opacity: 1, y: 0, duration: plot ? 1.1 : 0.8, ease: "power3.out", clearProps: "transform,clipPath,transition" };
        if (plot) { g.set(el, { clipPath: "inset(0% 100% 0% 0%)" }); to.clipPath = "inset(0% 0% 0% 0%)"; }
        g.to(el, to);
      } else {
        el.style.transition = "opacity .7s ease, transform .7s cubic-bezier(.2,.7,.2,1), clip-path 1s ease";
        el.style.opacity = "1"; el.style.transform = ""; el.style.clipPath = "";
      }
    });
  }

  function scanReveal() {
    if (RM || !io) return;
    var vh = W.innerHeight || 800;
    Array.prototype.forEach.call(D.querySelectorAll(SEL), function (el) {
      if (tracked.has(el)) return;
      tracked.add(el);
      var r = el.getBoundingClientRect();
      if (r.height < 8 || r.top < vh * 0.97 || el.closest(".vright")) return;   // sichtbar / versteckt: nicht anfassen
      el.style.animation = "none"; el.style.transition = "none";
      el.style.opacity = "0"; el.style.transform = "translate3d(0,28px,0)";
      io.observe(el); pend.push(el);
    });
  }
  // schnell übersprungene Elemente (Sprung nach unten) gleich zeigen, statt sie oberhalb versteckt zu lassen
  var pend = [], sT = null;
  function onScroll() {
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
  D.addEventListener("scroll", onScroll, { capture: true, passive: true });

  // ---------- Lenis: weiches Scrollen (nur Maus / Trackpad)
  function scroller() {
    var c = [D.querySelector('[data-testid="stMain"]'), D.querySelector('[data-testid="stAppViewContainer"]'),
      D.querySelector("section.main")];
    for (var i = 0; i < c.length; i++) {
      var el = c[i];
      if (el && el.scrollHeight > el.clientHeight + 40 && /(auto|scroll)/.test(W.getComputedStyle(el).overflowY)) return el;
    }
    return null;
  }
  var lTry = 0;
  function initLenis() {
    if (!FINE || RM || FX.lenis || lTry > 40) return;
    var el = scroller();
    if (!el) { lTry++; setTimeout(initLenis, 1000); return; }
    load(LENIS, function () { return !!W.Lenis; }, function () {
      if (!W.Lenis || FX.lenis || W.__pulseFx !== FX) return;
      try {
        FX.lenis = new W.Lenis({
          wrapper: el, content: el.firstElementChild || el, autoRaf: true, lerp: 0.11, smoothWheel: true,
          wheelMultiplier: 1, allowNestedScroll: true,
          prevent: function (n) {
            return !!(n && n.closest && n.closest('[data-testid="stDataFrame"],[role="listbox"],[data-baseweb="popover"],' +
              '.st-key-fx_news_list,.st-key-mk_news_list'));
          }
        });
      } catch (e) { FX.lenis = null; }
    });
  }
  if (!D.getElementById("pulse-fx-css")) {
    var st = D.createElement("style"); st.id = "pulse-fx-css";
    st.textContent = ".lenis.lenis-smooth{scroll-behavior:auto!important}" +
      ".lenis.lenis-smooth [data-lenis-prevent]{overscroll-behavior:contain}.lenis.lenis-stopped{overflow:hidden}";
    D.head.appendChild(st);
  }

  // ---------- Takt: auf DOM-Änderungen von Streamlit reagieren (gebündelt)
  var tmr = null;
  function run() { tmr = null; try { heroes(); } catch (e) {} try { scanReveal(); } catch (e) {} initLenis(); }
  function schedule(ms) { if (tmr) clearTimeout(tmr); tmr = setTimeout(run, ms == null ? 70 : ms); }
  var mo = new MutationObserver(function () { schedule(); });
  mo.observe(D.body, { childList: true, subtree: true });
  FX.obs.push(mo);
  var onR = function () { schedule(120); };
  W.addEventListener("resize", onR); W.addEventListener("orientationchange", onR);
  FX.stop = function () {
    FX.obs.forEach(function (o) { try { o.disconnect(); } catch (e) {} });
    D.removeEventListener("scroll", onScroll, true);
    W.removeEventListener("resize", onR); W.removeEventListener("orientationchange", onR);
    if (FX.lenis) { try { FX.lenis.destroy(); } catch (e) {} FX.lenis = null; }
  };
  schedule(0);
})();
