/* Diferent 777 - Banners con estela (v21).
   Al mover el mouse sobre un banner se dibuja una estela que deja ver otra foto del mismo
   modelo (la "Imagen que se revela" del admin), con un borde brillante del color de la tienda.
   La estela se desvanece sola. Solo con mouse y si no se pidio reducir animaciones. */
(function () {
    "use strict";

    var fuente = document.getElementById("banners-revelar");
    if (!fuente) return;
    if (!window.matchMedia("(hover: hover) and (pointer: fine)").matches) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    var datos;
    try { datos = JSON.parse(fuente.textContent); } catch (e) { return; }
    var acento = (getComputedStyle(document.documentElement).getPropertyValue("--accent") || "").trim() || "#ff2e4d";
    var VIDA = 950;

    /* Quien pinta la foto del banner: el propio elemento, su ::before o su ::after, o una <img> */
    function pintor(el) {
        if (el.tagName === "IMG") return { host: el.parentNode, estilo: getComputedStyle(el), img: el };
        var capas = [null, "::before", "::after"];
        for (var i = 0; i < capas.length; i++) {
            var cs = getComputedStyle(el, capas[i]);
            if (cs.backgroundImage && cs.backgroundImage.indexOf("url(") > -1) return { host: el, estilo: cs };
        }
        return { host: el, estilo: getComputedStyle(el) };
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

    /* Rectangulo donde va la foto, igual que la pinta el CSS (cover/contain y su posicion) */
    function encaje(W, H, iw, ih, tam, pos) {
        var w, h;
        tam = (tam || "cover").split(",")[0].trim();
        if (tam === "cover" || tam === "contain" || tam === "fill") {
            if (tam === "fill") { w = W; h = H; } else {
                var s = tam === "cover" ? Math.max(W / iw, H / ih) : Math.min(W / iw, H / ih);
                w = iw * s; h = ih * s;
            }
        } else {
            var p = tam.split(" ");
            w = medida(p[0], W, iw);
            h = medida(p[1], H, ih);
            if (w === null && h === null) { w = iw; h = ih; } else if (w === null) { w = iw * h / ih; } else if (h === null) { h = ih * w / iw; }
        }
        var pp = (pos || "50% 50%").split(",")[0].trim().split(" ");
        return { x: desplazamiento(pp[0], W - w), y: desplazamiento(pp[1] || "50%", H - h), w: w, h: h };
    }

    function montar(el, url) {
        var info = pintor(el);
        var host = info.host;
        var foto = new Image();
        foto.decoding = "async";
        foto.onload = function () { preparar(el, host, info, foto); };
        foto.src = url;
    }

    function preparar(el, host, info, foto) {
        if (getComputedStyle(host).position === "static") host.style.position = "relative";
        var lienzo = document.createElement("canvas");
        lienzo.className = "d777-estela";
        lienzo.setAttribute("aria-hidden", "true");
        var st = lienzo.style;
        st.position = "absolute";
        st.pointerEvents = "none";
        var cs = info.estilo;
        var z = parseInt(cs.zIndex, 10);
        st.zIndex = isNaN(z) ? "0" : String(z);
        if (cs.opacity && cs.opacity !== "1") st.opacity = cs.opacity;
        ["maskImage", "webkitMaskImage", "maskComposite", "webkitMaskComposite", "maskSize", "webkitMaskSize", "maskPosition", "webkitMaskPosition", "maskRepeat", "webkitMaskRepeat"].forEach(function (k) {
            if (cs[k] && cs[k] !== "none" && cs[k] !== "auto") st[k] = cs[k];
        });
        if (info.img) {
            host.insertBefore(lienzo, info.img.nextSibling);
        } else {
            st.left = "0"; st.top = "0"; st.width = "100%"; st.height = "100%";
            host.appendChild(lienzo);
        }
        var ctx = lienzo.getContext("2d");
        var capa = document.createElement("canvas");
        var cctx = capa.getContext("2d");
        var puntos = [], cuadro = null, W = 0, H = 0, R = 60, dpr = 1, caja = null;

        function medir() {
            if (info.img) {
                st.left = info.img.offsetLeft + "px"; st.top = info.img.offsetTop + "px";
                st.width = info.img.offsetWidth + "px"; st.height = info.img.offsetHeight + "px";
            }
            W = lienzo.offsetWidth; H = lienzo.offsetHeight;
            if (!W || !H) return;
            dpr = Math.min(window.devicePixelRatio || 1, 1.5);
            lienzo.width = capa.width = Math.round(W * dpr);
            lienzo.height = capa.height = Math.round(H * dpr);
            ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
            cctx.setTransform(dpr, 0, 0, dpr, 0, 0);
            R = Math.max(38, Math.min(115, Math.min(W, H) * 0.1));
            var estilo = info.img ? getComputedStyle(info.img) : info.estilo;
            caja = info.img
                ? encaje(W, H, foto.naturalWidth, foto.naturalHeight, estilo.objectFit || "fill", estilo.objectPosition)
                : encaje(W, H, foto.naturalWidth, foto.naturalHeight, estilo.backgroundSize, estilo.backgroundPosition);
        }

        function circulos(c, extra) {
            var ahora = performance.now();
            for (var i = 0; i < puntos.length; i++) {
                var vida = 1 - (ahora - puntos[i].t) / VIDA;
                if (vida <= 0) continue;
                var r = R * Math.pow(vida, 0.7) + extra;
                c.moveTo(puntos[i].x + r, puntos[i].y);
                c.arc(puntos[i].x, puntos[i].y, r, 0, Math.PI * 2);
            }
        }

        function dibujar() {
            cuadro = null;
            var ahora = performance.now();
            puntos = puntos.filter(function (p) { return ahora - p.t < VIDA; });
            ctx.clearRect(0, 0, W, H);
            if (!puntos.length || !caja) return;
            /* 1) la otra foto, recortada con la forma de la estela */
            cctx.globalCompositeOperation = "source-over";
            cctx.clearRect(0, 0, W, H);
            cctx.fillStyle = "#000";
            cctx.beginPath(); circulos(cctx, 0); cctx.fill();
            cctx.globalCompositeOperation = "source-in";
            cctx.drawImage(foto, caja.x, caja.y, caja.w, caja.h);
            /* 2) borde brillante con el color de la tienda */
            ctx.save();
            ctx.shadowColor = acento;
            ctx.shadowBlur = 26;
            ctx.fillStyle = acento;
            ctx.globalAlpha = 0.9;
            ctx.beginPath(); circulos(ctx, 3); ctx.fill();
            ctx.restore();
            /* 3) la foto revelada encima del brillo */
            ctx.drawImage(capa, 0, 0, W, H);
            cuadro = window.requestAnimationFrame(dibujar);
        }

        el.addEventListener("pointermove", function (ev) {
            if (ev.pointerType !== "mouse") return;
            if (!W) medir();
            var b = lienzo.getBoundingClientRect();
            var x = ev.clientX - b.left, y = ev.clientY - b.top;
            var ahora = performance.now();
            var ult = puntos[puntos.length - 1];
            if (ult) {
                var dx = x - ult.x, dy = y - ult.y, dist = Math.hypot(dx, dy);
                for (var k = 7; k < dist; k += 7) puntos.push({ x: ult.x + dx * k / dist, y: ult.y + dy * k / dist, t: ahora });
            }
            puntos.push({ x: x, y: y, t: ahora });
            if (puntos.length > 600) puntos.splice(0, puntos.length - 600);
            if (!cuadro) cuadro = window.requestAnimationFrame(dibujar);
        });
        el.addEventListener("pointerleave", function () { /* la estela se apaga sola */ });
        window.addEventListener("resize", function () { W = 0; medir(); });
        medir();
    }

    function escapar(t) { return t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }
    var candidatos = Array.prototype.slice.call(document.querySelectorAll("[style], img"));
    datos.forEach(function (d) {
        if (!d.id) return;
        /* el id exacto de la foto (que "banner1" no coincida con "banner10") */
        var patron = new RegExp(escapar(d.id) + "(?=[.'\")?#\\s&]|$)");
        candidatos.forEach(function (el) {
            if (el.__d777Estela) return;
            var texto = el.tagName === "IMG" ? (el.currentSrc || el.src || "") : (el.getAttribute("style") || "");
            if (patron.test(texto)) { el.__d777Estela = true; montar(el, d.alt); }
        });
    });
})();
