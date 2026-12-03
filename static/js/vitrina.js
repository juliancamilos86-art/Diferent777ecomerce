/* Diferent 777 - Vitrina de la portada (v20).
   Pasa el mouse por el modelo: el otro look aparece en un circulo que sigue el cursor y
   cambian titulo, textos, precios y prendas. Clic (o toque en celular): te quedas con ese look. */
(function () {
    "use strict";

    var root = document.querySelector("[data-vitrina]");
    if (!root) return;
    var modelo = root.querySelector("[data-vitrina-modelo]");
    var reducir = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var r = 0, objetivo = 0, cuadro = null, fijando = false;

    function otro(e) { return e === "a" ? "b" : "a"; }
    function base() { return root.getAttribute("data-base"); }
    function pintar() { modelo.style.setProperty("--r", r.toFixed(1) + "px"); }

    function terminarFijar() {
        fijando = false;
        root.setAttribute("data-base", otro(base()));
        root.setAttribute("data-estado", base());
        root.classList.remove("is-hover");
        r = 0; objetivo = 0; pintar();
    }

    function animar() {
        var d = objetivo - r;
        if (Math.abs(d) < 0.6) {
            r = objetivo; cuadro = null; pintar();
            if (fijando) terminarFijar();
            return;
        }
        r += d * (fijando ? 0.14 : 0.2);
        pintar();
        cuadro = window.requestAnimationFrame(animar);
    }

    function ir(valor) {
        objetivo = valor;
        if (reducir) { r = valor; pintar(); if (fijando) terminarFijar(); return; }
        if (!cuadro) cuadro = window.requestAnimationFrame(animar);
    }

    function posicion(ev) {
        var b = modelo.getBoundingClientRect();
        modelo.style.setProperty("--mx", (ev.clientX - b.left).toFixed(0) + "px");
        modelo.style.setProperty("--my", (ev.clientY - b.top).toFixed(0) + "px");
    }

    function vistaPrevia(si) {
        root.classList.toggle("is-hover", si);
        root.setAttribute("data-estado", si ? otro(base()) : base());
    }

    function fijar(ev) {
        if (fijando) return;
        fijando = true;
        if (ev && typeof ev.clientX === "number" && (ev.clientX || ev.clientY)) posicion(ev);
        else { modelo.style.setProperty("--mx", "50%"); modelo.style.setProperty("--my", "45%"); }
        root.setAttribute("data-estado", otro(base()));
        var b = modelo.getBoundingClientRect();
        ir(Math.hypot(b.width, b.height) * 1.15);
    }

    modelo.addEventListener("pointerenter", function (ev) {
        if (ev.pointerType !== "mouse" || fijando) return;
        posicion(ev);
        vistaPrevia(true);
        ir(Math.max(110, modelo.clientWidth * 0.3));
    });
    modelo.addEventListener("pointermove", function (ev) { if (ev.pointerType === "mouse" && !fijando) posicion(ev); });
    modelo.addEventListener("pointerleave", function (ev) {
        if (ev.pointerType !== "mouse" || fijando) return;
        vistaPrevia(false);
        ir(0);
    });
    modelo.addEventListener("click", fijar);
    modelo.addEventListener("keydown", function (ev) {
        if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); fijar(); }
    });

    window.d777Vitrina = { otro: otro };
})();
