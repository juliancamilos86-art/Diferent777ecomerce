/* Diferent 777 - Lupa para ver las prendas (v24).
   Al pasar el mouse sobre una prenda (o el modelo) aparece una lupa circular que la agranda.
   En celular: mantener el dedo presionado un instante y arrastrar. Se pide una version mas grande
   de la foto solo cuando hace falta. Respeta "reducir animaciones". */
(function () {
    "use strict";

    var SEL = ".scene__sat, .scene__hero, .oitem__img, .pd__main, [data-lupa]";
    var NO = ".look__dot, .look__card, [data-look-card]";
    var ZOOM = 2.2;
    var DIAM = 176, DIAM_TOUCH = 150, SUBE_TOUCH = 96;

    var lente = null, vidrio = null, insignia = null;
    var visible = false, ultX = 0, ultY = 0, tactil = false, pendiente = false;
    var altas = typeof WeakMap === "function" ? new WeakMap() : null;
    var tTimer = null, tInicio = null, tActivo = false;

    function crear() {
        if (lente) return;
        lente = document.createElement("div");
        lente.className = "d777-lupa";
        lente.setAttribute("aria-hidden", "true");
        vidrio = document.createElement("div");
        vidrio.className = "d777-lupa__vidrio";
        insignia = document.createElement("span");
        insignia.className = "d777-lupa__zoom";
        insignia.textContent = String(ZOOM).replace(".", ",") + "x";
        lente.appendChild(vidrio);
        lente.appendChild(insignia);
        document.body.appendChild(lente);
    }

    function medida(v, total, natural) {
        if (!v || v === "auto") return null;
        if (v.indexOf("%") > -1) return total * parseFloat(v) / 100;
        var n = parseFloat(v);
        return isNaN(n) ? natural : n;
    }
    function desplazamiento(v, libre) {
        if (!v) return libre / 2;
        if (v === "left" || v === "top") return 0;
        if (v === "right" || v === "bottom") return libre;
        if (v === "center") return libre / 2;
        if (v.indexOf("%") > -1) return libre * parseFloat(v) / 100;
        return parseFloat(v) || 0;
    }
    /* Donde queda la foto dentro de su caja segun object-fit / object-position */
    function encaje(W, H, iw, ih, ajuste, pos) {
        var w = W, h = H;
        ajuste = ajuste || "fill";
        if (ajuste === "cover" || ajuste === "contain") {
            var s = ajuste === "cover" ? Math.max(W / iw, H / ih) : Math.min(W / iw, H / ih);
            w = iw * s; h = ih * s;
        } else if (ajuste === "none") { w = iw; h = ih; }
        else if (ajuste === "scale-down") { var s2 = Math.min(1, Math.min(W / iw, H / ih)); w = iw * s2; h = ih * s2; }
        var pp = (pos || "50% 50%").split(" ");
        return { x: desplazamiento(pp[0], W - w), y: desplazamiento(pp[1] || "50%", H - h), w: w, h: h };
    }

    /* Posicion, escala, giro y opacidad reales de la foto (las escenas la mueven con transform) */
    function geometria(img) {
        var r = img.getBoundingClientRect();
        var esc = 1, ang = 0, op = 1, p = img;
        while (p && p.nodeType === 1 && p !== document.documentElement) {
            var cs = window.getComputedStyle(p);
            if (cs.transform && cs.transform !== "none") {
                try { var m = new DOMMatrixReadOnly(cs.transform); esc *= Math.hypot(m.a, m.b) || 1; ang += Math.atan2(m.b, m.a); } catch (e) { /* sin matriz */ }
            }
            var o = parseFloat(cs.opacity);
            if (!isNaN(o)) op *= o;
            p = p.parentElement;
        }
        return { cx: r.left + r.width / 2, cy: r.top + r.height / 2, esc: esc, ang: ang, op: op };
    }

    function grande(src) { return src.replace(/([,\/])w_\d+/, "$1w_1500"); }
    function fuente(img) {
        var base = img.currentSrc || img.src || "";
        if (!altas) return base;
        var r = altas.get(img);
        if (!r) {
            r = { url: grande(base), listo: false, base: base };
            altas.set(img, r);
            if (r.url !== base) {
                var pre = new Image();
                pre.onload = function () { r.listo = true; if (visible) pedir(); };
                pre.src = r.url;
            } else r.listo = true;
        }
        return r.listo ? r.url : base;
    }

    /* La foto de arriba bajo el puntero que sea una prenda; null si hay algo que no se debe tapar */
    function candidata(x, y) {
        var lista = document.elementsFromPoint ? document.elementsFromPoint(x, y) : [];
        for (var i = 0; i < lista.length; i++) {
            var el = lista[i];
            if (el === lente || (lente && lente.contains(el))) continue;
            if (el.matches && el.matches(NO)) return null;
            if (el.closest && el.closest(NO)) return null;
            if (el.tagName === "IMG" && el.closest(SEL) && el.naturalWidth) return el;
        }
        return null;
    }

    function ocultar() {
        if (!lente || !visible) return;
        visible = false;
        lente.classList.remove("is-on");
        document.documentElement.classList.remove("d777-lupa-on");
    }

    function mostrar(x, y, esTactil) {
        var img = candidata(x, y);
        if (!img) { ocultar(); return; }
        var g = geometria(img);
        if (g.op < 0.6) { ocultar(); return; }
        var cs = window.getComputedStyle(img);
        var w0 = img.offsetWidth, h0 = img.offsetHeight;
        if (!w0 || !h0) { ocultar(); return; }
        var dx = x - g.cx, dy = y - g.cy;
        var lx = dx * Math.cos(g.ang) + dy * Math.sin(g.ang);
        var ly = -dx * Math.sin(g.ang) + dy * Math.cos(g.ang);
        var ux = lx / g.esc + w0 / 2, uy = ly / g.esc + h0 / 2;
        var caja = encaje(w0, h0, img.naturalWidth, img.naturalHeight, cs.objectFit, cs.objectPosition);
        var u = (ux - caja.x) / caja.w, v = (uy - caja.y) / caja.h;
        if (u < 0 || u > 1 || v < 0 || v > 1) { ocultar(); return; }

        crear();
        var zoom = parseFloat(img.getAttribute("data-zoom") || (img.closest("[data-zoom]") && img.closest("[data-zoom]").getAttribute("data-zoom"))) || ZOOM;
        var d = esTactil ? DIAM_TOUCH : DIAM, r = d / 2;
        var bw = caja.w * g.esc * zoom, bh = caja.h * g.esc * zoom;
        lente.style.width = lente.style.height = d + "px";
        lente.style.transform = "translate3d(" + (x - r).toFixed(1) + "px," + (y - r - (esTactil ? SUBE_TOUCH : 0)).toFixed(1) + "px,0)";
        vidrio.style.backgroundImage = 'url("' + fuente(img) + '")';
        vidrio.style.backgroundSize = bw.toFixed(1) + "px " + bh.toFixed(1) + "px";
        vidrio.style.backgroundPosition = (r - u * bw).toFixed(1) + "px " + (r - v * bh).toFixed(1) + "px";
        insignia.textContent = String(zoom).replace(".", ",") + "x";
        if (!visible) {
            visible = true;
            lente.classList.add("is-on");
            document.documentElement.classList.add("d777-lupa-on");
        }
    }

    function pedir() {
        if (pendiente) return;
        pendiente = true;
        window.requestAnimationFrame(function () {
            pendiente = false;
            if (tactil ? tActivo : true) mostrar(ultX, ultY, tactil);
        });
    }

    /* ---- mouse ---- */
    document.addEventListener("pointermove", function (e) {
        if (e.pointerType !== "mouse") return;
        tactil = false; ultX = e.clientX; ultY = e.clientY;
        pedir();
    }, { passive: true });
    document.addEventListener("pointerleave", ocultar);
    document.addEventListener("mouseleave", ocultar);
    window.addEventListener("blur", ocultar);
    window.addEventListener("scroll", function () { if (visible && !tactil) pedir(); }, { passive: true });
    document.addEventListener("pointerdown", function (e) { if (e.pointerType === "mouse" && e.target.closest && e.target.closest(NO)) ocultar(); });

    /* ---- celular: mantener presionado y arrastrar ---- */
    document.addEventListener("touchstart", function (e) {
        if (e.touches.length !== 1) return;
        var t = e.touches[0];
        if (!candidata(t.clientX, t.clientY)) return;
        tInicio = { x: t.clientX, y: t.clientY };
        window.clearTimeout(tTimer);
        tTimer = window.setTimeout(function () {
            tTimer = null; tActivo = true; tactil = true; ultX = tInicio.x; ultY = tInicio.y;
            pedir();
            if (navigator.vibrate) { try { navigator.vibrate(12); } catch (err) { /* sin vibracion */ } }
        }, 380);
    }, { passive: true });
    document.addEventListener("touchmove", function (e) {
        var t = e.touches[0];
        if (tActivo) {
            e.preventDefault();
            tactil = true; ultX = t.clientX; ultY = t.clientY; pedir();
        } else if (tInicio && Math.hypot(t.clientX - tInicio.x, t.clientY - tInicio.y) > 10) {
            window.clearTimeout(tTimer); tTimer = null; tInicio = null;
        }
    }, { passive: false });
    var sinClic = false;
    function finTactil() {
        window.clearTimeout(tTimer); tTimer = null; tInicio = null;
        if (tActivo) {
            tActivo = false; ocultar(); tactil = false;
            sinClic = true;
            window.setTimeout(function () { sinClic = false; }, 450);
        }
    }
    /* soltar el dedo tras usar la lupa no debe abrir el enlace de la prenda */
    document.addEventListener("click", function (e) { if (sinClic) { e.preventDefault(); e.stopPropagation(); } }, true);
    document.addEventListener("touchend", finTactil, { passive: true });
    document.addEventListener("touchcancel", finTactil, { passive: true });
    document.addEventListener("contextmenu", function (e) { if (tActivo || tTimer) e.preventDefault(); });
})();
