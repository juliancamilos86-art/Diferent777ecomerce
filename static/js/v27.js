/* Diferent 777 - v27: tarjetas carpeta con objeto que sube, y aparicion suave de las franjas de abajo.
   No cambia textos ni enlaces. Si falla, las tarjetas y franjas se ven con el CSS solo. */
(function () {
    "use strict";
    var html = document.documentElement;
    var reducir = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);

    var LINEA = 'fill="url(#v27-iri)" stroke="rgba(255,255,255,.78)" stroke-width="2.2" stroke-linejoin="round"';
    var BRILLO = 'fill="url(#v27-brillo)" stroke="none"';
    var TRAZO = 'fill="none" stroke="rgba(40,16,110,.4)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"';
    var FORMAS = {
        camiseta: { v: "0 0 120 100", d: "M32 14 L10 28 L21 48 L31 42 L31 90 L89 90 L89 42 L99 48 L110 28 L88 14 C82 26 38 26 32 14 Z", extra: '<path d="M32 14 C38 26 82 26 88 14" ' + TRAZO + '/>' },
        hoodie: { v: "0 0 120 112", d: "M38 24 L22 30 L6 70 L20 78 L28 60 L28 106 L92 106 L92 60 L100 78 L114 70 L98 30 L82 24 C74 36 46 36 38 24 Z M36 24 C30 2 90 2 84 24 C76 34 44 34 36 24 Z", extra: '<path d="M46 16 C50 28 70 28 74 16 C70 9 50 9 46 16 Z" fill="rgba(36,12,100,.5)" stroke="none"/><path d="M54 33 L52 54 M66 33 L68 54" ' + TRAZO + '/><path d="M40 80 L80 80 L84 102 L36 102 Z" ' + TRAZO + '/>' },
        gorra: { v: "0 0 136 92", d: "M14 68 C10 16 98 6 112 60 L112 68 Z M98 60 C124 54 136 66 128 80 C110 86 90 76 90 66 Z", extra: '<path d="M64 14 C60 34 68 54 80 66" ' + TRAZO + '/><circle cx="64" cy="12" r="4.5" fill="rgba(255,255,255,.85)"/><path d="M20 62 L110 62" ' + TRAZO + '/>' },
        chispa: { v: "0 0 120 120", d: "M60 6 L73 47 L114 60 L73 73 L60 114 L47 73 L6 60 L47 47 Z", extra: "" }
    };
    function quitarTildes(t) {
        t = String(t || "").toLowerCase();
        return typeof t.normalize === "function" ? t.normalize("NFD").replace(/[\u0300-\u036f]/g, "") : t;
    }
    function tipo(card) {
        var partes = ["small", ".link-accent", "h3"].map(function (s) { var e = card.querySelector(s); return e ? e.textContent : ""; });
        var t = quitarTildes(partes.join(" "));
        if (/camis|polo|playera|remera/.test(t)) return "camiseta";
        if (/hood|buzo|capucha|sudadera|chaqueta|chompa/.test(t)) return "hoodie";
        if (/accesor|gorra|\bcap\b|bolso|mochila|cintur/.test(t)) return "gorra";
        return "chispa";
    }
    function definiciones() {
        if (document.querySelector(".v27-defs")) return;
        var s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
        s.setAttribute("class", "v27-defs"); s.setAttribute("width", "0"); s.setAttribute("height", "0"); s.setAttribute("aria-hidden", "true"); s.setAttribute("focusable", "false");
        s.innerHTML = '<defs><linearGradient id="v27-iri" x1="0" y1="0" x2="1" y2="1">' +
            '<stop offset="0" stop-color="#f3e8ff"/><stop offset=".28" stop-color="#a78bfa"/><stop offset=".55" stop-color="#22d3ee"/><stop offset=".8" stop-color="#c084fc"/><stop offset="1" stop-color="#ff5c8a"/></linearGradient>' +
            '<linearGradient id="v27-brillo" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".8"/><stop offset=".45" stop-color="#fff" stop-opacity=".12"/><stop offset=".6" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>';
        document.body.appendChild(s);
    }
    function carpetas() {
        var cards = document.querySelectorAll(".guia");
        if (!cards.length) return;
        definiciones();
        Array.prototype.forEach.call(cards, function (card) {
            if (card.querySelector(".guia__objeto")) return;
            if (!card.classList.contains("has-img")) {
                var f = FORMAS[tipo(card)];
                var o = document.createElement("span");
                o.className = "guia__objeto"; o.setAttribute("aria-hidden", "true");
                o.innerHTML = '<svg viewBox="' + f.v + '" focusable="false"><path d="' + f.d + '" ' + LINEA + '/><path d="' + f.d + '" ' + BRILLO + '/>' + f.extra + '</svg>';
                card.insertBefore(o, card.firstChild);
            }
            if (reducir) return;
            var cuadro = null, px = 0, py = 0;
            card.addEventListener("pointermove", function (e) {
                if (e.pointerType === "touch") return;
                var r = card.getBoundingClientRect();
                px = ((e.clientX - r.left) / r.width - 0.5) * 2; py = ((e.clientY - r.top) / r.height - 0.5) * 2;
                if (!cuadro) cuadro = window.requestAnimationFrame(function () { cuadro = null; card.style.setProperty("--px", px.toFixed(3)); card.style.setProperty("--py", py.toFixed(3)); });
            });
            card.addEventListener("pointerleave", function () { card.style.setProperty("--px", "0"); card.style.setProperty("--py", "0"); });
        });
    }

    function franjas() {
        var cta = document.querySelector(".cta-final");
        if (cta && !cta.querySelector(".cta-final__marca")) {
            var m = document.createElement("div");
            m.className = "cta-final__marca"; m.setAttribute("aria-hidden", "true");
            m.innerHTML = "<span>Estilo</span><span>Actitud</span><span>Diferent</span><span>777</span>";
            cta.insertBefore(m, cta.firstChild);
        }
        if (reducir || typeof IntersectionObserver !== "function") return;
        var cosas = [];
        Array.prototype.forEach.call(document.querySelectorAll(".guia"), function (e, i) { e.style.setProperty("--d", (i * 0.09).toFixed(2) + "s"); cosas.push(e); });
        Array.prototype.forEach.call(document.querySelectorAll(".bulk .container, .cta-final .container"), function (e) { cosas.push(e); });
        if (!cosas.length) return;
        var io = new IntersectionObserver(function (en) {
            en.forEach(function (x) { if (x.isIntersecting) { x.target.classList.add("is-vista"); io.unobserve(x.target); } });
        }, { threshold: 0.12, rootMargin: "0px 0px -6% 0px" });
        cosas.forEach(function (e) { e.classList.add("v27-rev"); io.observe(e); });
        html.classList.add("d777-v27");
        /* por si algun panel nunca llega a verse (por ejemplo, impresion): se muestra todo */
        window.setTimeout(function () { cosas.forEach(function (e) { e.classList.add("is-vista"); }); }, 6000);
    }

    function iniciar() { try { carpetas(); } catch (e) { /* las tarjetas se ven con el CSS solo */ } try { franjas(); } catch (e2) { /* las franjas se ven normales */ } }
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar); else iniciar();
})();
