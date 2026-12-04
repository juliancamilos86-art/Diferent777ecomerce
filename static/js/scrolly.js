/* Diferent 777 - Catalogo por escenas (v12, looks en columnas v17).
   Cada categoria es una escena: una prenda al centro, la coleccion se abre alrededor,
   transicion con desenfoque, indice lateral y "recibo" a la derecha.
   Solo en escritorio (>= 992px) y si el usuario no pidio reducir el movimiento;
   en movil se ve como bloques normales. */
(function () {
    "use strict";

    var root = document.querySelector("[data-scrolly]");
    if (!root) return;

    var mq = window.matchMedia("(min-width: 992px) and (prefers-reduced-motion: no-preference)");
    var header = document.querySelector(".site-header");
    var scenes = Array.prototype.slice.call(root.querySelectorAll("[data-scene]"));
    var links = Array.prototype.slice.call(root.querySelectorAll("[data-scene-link]"));
    var SCENE_VH = 1.5;
    var SLOTS = [
        { x: -27, y: 12, s: .82, b: 1.6, r: -4 },
        { x: -16, y: -10, s: .9, b: 0, r: -2 },
        { x: 15, y: -9, s: .9, b: 0, r: 2 },
        { x: 21, y: 14, s: .82, b: 1.8, r: 4 },
        { x: -33, y: -16, s: .62, b: 3, r: -2 },
        { x: 27, y: -22, s: .6, b: 3, r: 2 }
    ];
    var ticking = false;
    var medidas = [];

    /* Looks: las prendas van en dos columnas a los lados del modelo, nitidas y sin taparlo */
    function lookSlots(n) {
        var izq = Math.ceil(n / 2), der = n - izq, out = [];
        function columna(m, lado) {
            var gap = m >= 3 ? 24 : 37, s = m >= 3 ? 0.52 : (m === 2 ? 0.8 : 0.85);
            for (var k = 0; k < m; k++) out.push({ lado: lado, y: (k - (m - 1) / 2) * gap + (m > 1 ? 0 : 3), s: s, b: 0, r: lado * 1.5 });
        }
        columna(izq, -1);
        columna(der, 1);
        return out;
    }

    function medir() {
        var stage = root.querySelector(".scrolly__stage");
        var stageW = stage ? stage.clientWidth : window.innerWidth;
        medidas = scenes.map(function (scene) {
            if (!scene.hasAttribute("data-look")) return null;
            var hero = scene.querySelector("[data-hero]");
            var sat = scene.querySelector("[data-sat]");
            var ticket = scene.querySelector("[data-ticket]");
            var cx = stageW * 0.39;
            return {
                cx: cx,
                hw: hero ? hero.offsetWidth : 0,
                sw: sat ? sat.offsetWidth : 0,
                libreIzq: cx - 120,
                libreDer: (ticket && ticket.offsetLeft ? ticket.offsetLeft : stageW) - cx - 12,
                slots: lookSlots(scene.querySelectorAll("[data-sat]").length)
            };
        });
    }

    function clamp(v, a, b) { return Math.min(b === undefined ? 1 : b, Math.max(a === undefined ? 0 : a, v)); }
    function ease(v) { v = clamp(v); return v * v * (3 - 2 * v); }

    /* t = avance dentro de la escena i (0 = entra, 1 = sale) */
    function frame(t, i, n) {
        var enter = i === 0 ? 1 : ease((t + .2) / .2);
        var exit = i === n - 1 ? 0 : ease((t - .8) / .2);
        return {
            enter: enter,
            exit: exit,
            vis: enter * (1 - exit),
            spread: ease((t - .15) / .45),
            tags: clamp((t - .55) / .15),
            ticket: ease((t - .05) / .25)
        };
    }

    function headerHeight() { return header ? header.offsetHeight : 70; }
    function sceneHeight() { return window.innerHeight * SCENE_VH; }

    function clearInline(scene) {
        scene.classList.remove("is-on", "is-front");
        Array.prototype.forEach.call(scene.querySelectorAll("[data-hero],[data-ticket],[data-sat],.scene__title,.scene__meta"), function (el) {
            el.style.transform = "";
            el.style.opacity = "";
            el.style.filter = "";
            el.style.removeProperty("--tag");
        });
    }

    function render() {
        ticking = false;
        if (!root.classList.contains("is-live")) return;
        var n = scenes.length;
        var p = (headerHeight() - root.getBoundingClientRect().top) / sceneHeight();
        var active = clamp(Math.floor(p + .2), 0, n - 1);

        links.forEach(function (a, k) { a.classList.toggle("is-active", k === active); });

        scenes.forEach(function (scene, i) {
            var t = p - i;
            var on = t > -.3 && t < 1.3;
            if (!on) { clearInline(scene); return; }
            var f = frame(t, i, n);
            scene.classList.add("is-on");
            scene.classList.toggle("is-front", f.vis > .5);

            var blur = (1 - f.vis) * 14;
            var hero = scene.querySelector("[data-hero]");
            if (hero) {
                hero.style.opacity = f.vis.toFixed(3);
                hero.style.transform = "translate(-50%, -50%) scale(" + (.9 + .1 * f.enter + .06 * f.exit).toFixed(3) + ")";
                hero.style.filter = blur > .2 ? "blur(" + blur.toFixed(1) + "px)" : "";
            }

            ["scene__title", "scene__meta"].forEach(function (cls, k) {
                var el = scene.querySelector("." + cls);
                if (!el) return;
                var dy = (1 - f.enter) * (k ? 30 : 60) - f.exit * (k ? 30 : 60);
                el.style.opacity = f.vis.toFixed(3);
                el.style.transform = "translateY(" + dy.toFixed(1) + "px)";
                el.style.filter = blur > .2 ? "blur(" + blur.toFixed(1) + "px)" : "";
            });

            var tk = scene.querySelector("[data-ticket]");
            if (tk) {
                var show = f.ticket * (1 - f.exit);
                tk.style.opacity = show.toFixed(3);
                tk.style.transform = "translateX(" + ((1 - show) * 60).toFixed(1) + "px) rotate(" + ((1 - show) * 3).toFixed(2) + "deg)";
            }

            var sp = f.spread * (1 - f.exit * .4);
            var md = medidas[i];
            Array.prototype.forEach.call(scene.querySelectorAll("[data-sat]"), function (sat, k) {
                var s = md ? md.slots[k] : SLOTS[k % SLOTS.length];
                var o = f.spread * f.vis;
                var b = s.b + (1 - f.spread) * 8 + (1 - f.vis) * 10;
                var dx;
                if (md) {
                    var media = md.sw * s.s / 2;
                    var dist = md.hw / 2 + 24 + media;
                    var tope = (s.lado < 0 ? md.libreIzq : md.libreDer) - media;
                    dx = s.lado * Math.max(Math.min(dist, tope), 0) * sp;
                }
                sat.style.opacity = o.toFixed(3);
                sat.style.transform = "translate(-50%, -50%) translate(" + (md ? dx.toFixed(1) + "px" : (s.x * sp).toFixed(2) + "vw") + ", " + (s.y * sp).toFixed(2) + "vh) scale(" + (s.s * (.6 + .4 * f.spread)).toFixed(3) + ") rotate(" + (s.r * sp).toFixed(2) + "deg)";
                sat.style.filter = b > .2 ? "blur(" + b.toFixed(1) + "px)" : "";
                sat.style.setProperty("--tag", (f.tags * f.vis).toFixed(3));
            });
        });
    }

    function request() {
        if (!ticking) { ticking = true; window.requestAnimationFrame(render); }
    }

    function sync() {
        root.style.setProperty("--hh", headerHeight() + "px");
        var live = mq.matches;
        root.classList.toggle("is-live", live);
        if (live) medir();
        if (!live) { scenes.forEach(clearInline); links.forEach(function (a) { a.classList.remove("is-active"); }); }
        request();
    }

    links.forEach(function (a) {
        a.addEventListener("click", function (ev) {
            if (!root.classList.contains("is-live")) return;
            ev.preventDefault();
            var i = parseInt(a.getAttribute("data-scene-link"), 10) || 0;
            var start = window.pageYOffset + root.getBoundingClientRect().top - headerHeight();
            window.scrollTo({ top: start + (i + .45) * sceneHeight(), behavior: "smooth" });
        });
    });

    Array.prototype.forEach.call(root.querySelectorAll("[data-hero] img, [data-sat] img"), function (img) {
        if (!img.complete) img.addEventListener("load", function () { if (root.classList.contains("is-live")) { medir(); request(); } });
    });

    window.addEventListener("scroll", request, { passive: true });
    window.addEventListener("resize", sync);
    if (mq.addEventListener) mq.addEventListener("change", sync); else if (mq.addListener) mq.addListener(sync);
    sync();

    window.d777Scrolly = { frame: frame };
})();
