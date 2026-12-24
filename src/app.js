(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var all = function (sel, root) { return [].slice.call((root || document).querySelectorAll(sel)); };
  var norm = function (s) { return (s || "").normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase(); };
  function readJSON(id) { try { return JSON.parse($(id).textContent); } catch (e) { return null; } }
  function store(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; } }

  /* theme: system by default, remembered per viewer */
  var tb = $("theme-btn"), root = document.documentElement;
  function isDark() { var t = root.dataset.theme; return t ? t === "dark" : window.matchMedia("(prefers-color-scheme: dark)").matches; }
  function label() { if (tb) tb.textContent = isDark() ? "Work lights" : "Blackout"; }
  if (tb) { label(); tb.addEventListener("click", function () { var n = isDark() ? "light" : "dark"; root.dataset.theme = n; store("ghostlight-theme", n); label(); }); }

  /* reading progress */
  var pr = $("progress");
  if (pr) window.addEventListener("scroll", function () {
    var h = document.documentElement, max = h.scrollHeight - h.clientHeight;
    pr.style.width = (max > 0 ? (h.scrollTop / max) * 100 : 0) + "%";
  }, { passive: true });

  /* footnotes: hover or focus shows the source title */
  all("sup.fn a").forEach(function (a) {
    var li = $("src-" + a.dataset.n); if (li) a.title = li.textContent.trim();
  });

  /* chip groups + search filter helper */
  function filter(input, chipsSel, items, attrS, attrK) {
    var q = $(input), k = "", chips = all(chipsSel);
    function go() {
      var t = norm(q ? q.value.trim() : ""), n = 0;
      items.forEach(function (el) {
        var m = (!t || norm(el.dataset[attrS] || el.textContent).indexOf(t) > -1) && (!k || el.dataset[attrK] === k);
        el.classList.toggle("hide", !m); if (m) n++;
      });
      return n;
    }
    chips.forEach(function (b) { b.addEventListener("click", function () { k = b.dataset[attrK]; chips.forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); }); after(go()); }); });
    var cnt = null, after = function (n) { if (cnt) cnt.textContent = n + " of " + items.length; };
    if (q) q.addEventListener("input", function () { after(go()); });
    return function (c) { cnt = c; after(go()); };
  }
  [["su", "#superstitions"], ["fi", "#fires"], ["gh", "#ghosts"]].forEach(function (t) {
    var rows = all("#" + t[0] + "-list tr");
    if (rows.length) filter(t[0] + "-q", t[1] + " .chips button", rows, "s", "k")($(t[0] + "-cnt"));
  });
  var gl = all("#gl-list li");
  if (gl.length) filter("gl-q", "#glossary .chips button", gl, "s", "x")(null);
  var tl = all("#tl-list li");
  if (tl.length) filter(null, "#timeline .chips button", tl, "s", "era")(null);

  /* the stage: carry the light around */
  var st = $("stage"), lamp = $("lamp");
  if (st && lamp) {
    var px, py, props = all(".prop", st), said = $("said"), mac = $("mac"), ac = null;
    var near = function () {
      var r = st.getBoundingClientRect(), R = Math.min(230, r.width * .3);
      props.forEach(function (p) { var b = p.getBoundingClientRect(), dx = b.left + b.width / 2 - r.left - px, dy = b.top + b.height / 2 - r.top - py; p.classList.toggle("near", Math.sqrt(dx * dx + dy * dy) < R); });
    };
    var put = function (x, y) {
      var r = st.getBoundingClientRect(); px = Math.max(24, Math.min(r.width - 24, x)); py = Math.max(50, Math.min(r.height - 60, y));
      st.style.setProperty("--x", px + "px"); st.style.setProperty("--y", py + "px"); near();
    };
    var home = function () { st.style.removeProperty("--x"); st.style.removeProperty("--y"); var r = st.getBoundingClientRect(), l = lamp.getBoundingClientRect(); px = l.left + l.width / 2 - r.left; py = l.top + l.height * .14 - r.top; near(); };
    home(); window.addEventListener("resize", home);
    var drag = false, ox = 0, oy = 0;
    lamp.addEventListener("pointerdown", function (e) { var r = st.getBoundingClientRect(); drag = true; ox = e.clientX - r.left - px; oy = e.clientY - r.top - py; lamp.setPointerCapture(e.pointerId); e.preventDefault(); });
    lamp.addEventListener("pointermove", function (e) { if (!drag) return; var r = st.getBoundingClientRect(); put(e.clientX - r.left - ox, e.clientY - r.top - oy); });
    ["pointerup", "pointercancel"].forEach(function (n) { lamp.addEventListener(n, function () { drag = false; }); });
    lamp.addEventListener("keydown", function (e) { var d = { ArrowLeft: [-28, 0], ArrowRight: [28, 0], ArrowUp: [0, -28], ArrowDown: [0, 28] }[e.key]; if (d) { e.preventDefault(); put(px + d[0], py + d[1]); } });

    /* say it, and you have to go outside */
    var knock = function () {
      try { ac = ac || new (window.AudioContext || window.webkitAudioContext)(); ac.resume(); } catch (e) { return; }
      [0, .22, .44].forEach(function (t) { var o = ac.createOscillator(), g = ac.createGain(), n = ac.currentTime + t + .02; o.frequency.setValueAtTime(150, n); o.frequency.exponentialRampToValueAtTime(60, n + .09); g.gain.setValueAtTime(.5, n); g.gain.exponentialRampToValueAtTime(.001, n + .13); o.connect(g); g.connect(ac.destination); o.start(n); o.stop(n + .15); });
    };
    var STEPS = [["You said it. Get out.", "Turn around"], ["Once.", "Turn around"], ["Twice.", "Turn around"], ["Three times. Now spit.", "Spit"], ["Charming. Ask to come back in.", "Knock"]], step = 0;
    var show = function () {
      said.innerHTML = ""; var p = document.createElement("p"), b = document.createElement("button"); b.type = "button"; p.textContent = STEPS[step][0]; b.textContent = STEPS[step][1];
      b.addEventListener("click", function () { step++; if (step < STEPS.length) return show(); knock(); st.classList.remove("out"); said.innerHTML = ""; lamp.focus({ preventScroll: true }); });
      said.appendChild(p); said.appendChild(b); b.focus({ preventScroll: true });
    };
    if (mac) mac.addEventListener("click", function () { step = 0; st.classList.add("out"); st.scrollIntoView({ block: "start", behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }); show(); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape" && st.classList.contains("out")) { st.classList.remove("out"); said.innerHTML = ""; mac.focus(); } });
  }

/* quiz */
  var qd = readJSON("quiz-data"), qz = $("quiz");
  if (qd && qz) {
    var score = 0, done = 0;
    qd.forEach(function (q, i) {
      var d = document.createElement("div"); d.className = "q";
      d.innerHTML = "<p><b>" + (i + 1) + ".</b> " + q.q.replace(/</g, "&lt;") + "</p>";
      q.options.forEach(function (o, j) {
        var b = document.createElement("button"); b.type = "button"; b.textContent = o;
        b.addEventListener("click", function () {
          if (d.dataset.done) return; d.dataset.done = 1; done++;
          if (j === q.answer) { score++; b.classList.add("right"); } else { b.classList.add("wrong"); d.querySelectorAll("button")[q.answer].classList.add("right"); }
          var w = document.createElement("p"); w.className = "why";
          w.innerHTML = q.why.replace(/</g, "&lt;") + (q.section ? ' <a href="/' + q.section + '/">Read more</a>' : "") + (done === qd.length ? " <b>Score: " + score + " of " + qd.length + ".</b>" : "");
          d.appendChild(w);
        });
        d.appendChild(b);
      });
      qz.appendChild(d);
    });
  }
})();
