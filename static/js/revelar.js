/* Diferent 777 - Banners con estela (v22).
   Al mover el mouse sobre un banner se dibuja una estela que deja ver otra foto del mismo
   modelo (la "Imagen que se revela" del admin): borde de neon con el color de la tienda,
   cola que se disuelve, trazo suave y chispas en la punta. Cada vez que aparece el banner
   hace una pasada sola sobre el modelo (tambien en celular). Respeta "reducir animaciones". */
(function () {
    "use strict";

    var fuente = document.getElementById("banners-revelar");
    if (!fuente) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    var conMouse = window.matchMedia("(hover: hover) and (pointer: fine)").matches;

    var datos;
    try { datos = JSON.parse(fuente.textContent); } catch (e) { return; }
    var raiz = getComputedStyle(document.documentElement);
    var acento = (raiz.getPropertyValue("--accent") || "").trim() || "#ff2e4d";
    var claro = (raiz.getPropertyValue("--accent-hover") || "").trim() || "#ff5470";
    var VIDA = 1150, PASO = 4;
    var ultimoMouse = -1e9;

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
            w = medida(p[0], W, iw); h = medida(p[1], H, ih);
            if (w === null && h === null) { w = iw; h = ih; } else if (w === null) { w = iw * h / ih; } else if (h === null) { h = ih * w / iw; }
        }
        var pp = (pos || "50% 50%").split(",")[0].trim().split(" ");
        return { x: desplazamiento(pp[0], W - w), y: desplazamiento(pp[1] || "50%", H - h), w: w, h: h };
    }

    function montar(el, url) {
        var info = pintor(el);
        var foto = new Image();
        foto.decoding = "async";
        foto.onload = function () { preparar(el, info.host, info, foto); };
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
        ["maskImage", "webkitMaskImage", "maskComposite", "webkitMaskComposite", "maskSize", "webkitMaskSize", "maskPosition", "webkitMaskPosition", "maskRepeat", "webkitMaskRepeat"].forEach(function (k) {
            if (cs[k] && cs[k] !== "none" && cs[k] !== "auto") st[k] = cs[k];
        });
        if (info.img) host.insertBefore(lienzo, info.img.nextSibling);
        else { st.left = "0"; st.top = "0"; st.width = "100%"; st.height = "100%"; host.appendChild(lienzo); }

        var ctx = lienzo.getContext("2d");
        var capa = document.createElement("canvas");
        var cctx = capa.getContext("2d");
        var puntos = [], chispas = [], cuadro = null, W = 0, H = 0, R = 60, caja = null;
        var suave = null, demoActiva = false;

        function medir() {
            if (info.img) {
                st.left = info.img.offsetLeft + "px"; st.top = info.img.offsetTop + "px";
                st.width = info.img.offsetWidth + "px"; st.height = info.img.offsetHeight + "px";
            }
            W = lienzo.offsetWidth; H = lienzo.offsetHeight;
            if (!W || !H) return false;
            var dpr = Math.min(window.devicePixelRatio || 1, 1.5);
            lienzo.width = capa.width = Math.round(W * dpr);
            lienzo.height = capa.height = Math.round(H * dpr);
            ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
            cctx.setTransform(dpr, 0, 0, dpr, 0, 0);
            R = Math.max(34, Math.min(105, Math.min(W, H) * 0.095));
            var estilo = info.img ? getComputedStyle(info.img) : info.estilo;
            caja = info.img
                ? encaje(W, H, foto.naturalWidth, foto.naturalHeight, estilo.objectFit || "fill", estilo.objectPosition)
                : encaje(W, H, foto.naturalWidth, foto.naturalHeight, estilo.backgroundSize, estilo.backgroundPosition);
            return true;
        }

        function vidaDe(p, ahora) { return 1 - (ahora - p.t) / VIDA; }
        function radio(v) { return R * (0.3 + 0.7 * Math.pow(v, 0.55)); }

        /* Silueta de la estela para un tramo de edades (para que el borde tambien se apague) */
        function silueta(c, ahora, extra, desde, hasta) {
            c.beginPath();
            for (var i = 0; i < puntos.length; i++) {
                var v = vidaDe(puntos[i], ahora);
                if (v <= desde || v > hasta) continue;
                var r = radio(v) + extra;
                c.moveTo(puntos[i].x + r, puntos[i].y);
                c.arc(puntos[i].x, puntos[i].y, r, 0, Math.PI * 2);
            }
        }

        function agregar(x, y, ahora, chispear) {
            if (!suave) suave = { x: x, y: y };
            suave.x += (x - suave.x) * 0.45;
            suave.y += (y - suave.y) * 0.45;
            var ult = puntos[puntos.length - 1];
            if (ult) {
                var dx = suave.x - ult.x, dy = suave.y - ult.y, dist = Math.hypot(dx, dy);
                if (dist < PASO) return;
                for (var k = PASO; k < dist; k += PASO) puntos.push({ x: ult.x + dx * k / dist, y: ult.y + dy * k / dist, t: ahora });
                if (chispear && Math.random() < Math.min(0.9, dist / 30)) {
                    var a = Math.atan2(dy, dx) + Math.PI + (Math.random() - 0.5) * 1.6;
                    var vel = 0.6 + Math.random() * 1.6;
                    chispas.push({ x: suave.x, y: suave.y, vx: Math.cos(a) * vel, vy: Math.sin(a) * vel - 0.3, t: ahora, vida: 500 + Math.random() * 500, r: 0.8 + Math.random() * 1.8 });
                }
            }
            puntos.push({ x: suave.x, y: suave.y, t: ahora });
            if (puntos.length > 900) puntos.splice(0, puntos.length - 900);
            if (chispas.length > 80) chispas.splice(0, chispas.length - 80);
            if (!cuadro) cuadro = window.requestAnimationFrame(dibujar);
        }

        function dibujar() {
            cuadro = null;
            var ahora = performance.now();
            puntos = puntos.filter(function (p) { return ahora - p.t < VIDA; });
            chispas = chispas.filter(function (c) { return ahora - c.t < c.vida; });
            ctx.clearRect(0, 0, W, H);
            if ((!puntos.length && !chispas.length) || !caja) { suave = puntos.length ? suave : null; return; }

            /* 1) otra foto con la forma de la estela; la cola se disuelve */
            cctx.globalCompositeOperation = "source-over";
            cctx.clearRect(0, 0, W, H);
            cctx.fillStyle = "#000";
            for (var i = 0; i < puntos.length; i++) {
                var v = vidaDe(puntos[i], ahora);
                cctx.globalAlpha = Math.min(1, Math.pow(v, 0.8) * 1.15);
                cctx.beginPath();
                cctx.arc(puntos[i].x, puntos[i].y, radio(v), 0, Math.PI * 2);
                cctx.fill();
            }
            cctx.globalAlpha = 1;
            cctx.globalCompositeOperation = "source-in";
            cctx.drawImage(foto, caja.x, caja.y, caja.w, caja.h);

            /* 2) borde de neon por tramos: halo, linea de color y filo claro */
            var tramos = [[0.75, 1, 1], [0.5, 0.75, 0.75], [0.25, 0.5, 0.45], [0, 0.25, 0.18]];
            for (var t = 0; t < tramos.length; t++) {
                var a = tramos[t][2];
                ctx.save();
                ctx.globalAlpha = 0.32 * a; ctx.shadowColor = acento; ctx.shadowBlur = 34; ctx.fillStyle = acento;
                silueta(ctx, ahora, 9, tramos[t][0], tramos[t][1]); ctx.fill();
                ctx.restore();
                ctx.save();
                ctx.globalAlpha = 0.95 * a; ctx.shadowColor = acento; ctx.shadowBlur = 14; ctx.fillStyle = acento;
                silueta(ctx, ahora, 3.2, tramos[t][0], tramos[t][1]); ctx.fill();
                ctx.restore();
                ctx.save();
                ctx.globalAlpha = 0.9 * a; ctx.fillStyle = claro;
                silueta(ctx, ahora, 1.3, tramos[t][0], tramos[t][1]); ctx.fill();
                ctx.restore();
            }
            /* 3) la foto revelada encima del borde */
            ctx.drawImage(capa, 0, 0, W, H);

            /* 4) chispas */
            ctx.save();
            ctx.globalCompositeOperation = "lighter";
            ctx.shadowColor = acento; ctx.shadowBlur = 8;
            for (var c = 0; c < chispas.length; c++) {
                var ch = chispas[c], f = 1 - (ahora - ch.t) / ch.vida;
                ch.x += ch.vx; ch.y += ch.vy; ch.vy -= 0.01;
                ctx.globalAlpha = Math.max(0, f);
                ctx.fillStyle = f > 0.6 ? claro : acento;
                ctx.beginPath(); ctx.arc(ch.x, ch.y, ch.r * (0.5 + f), 0, Math.PI * 2); ctx.fill();
            }
            ctx.restore();
            cuadro = window.requestAnimationFrame(dibujar);
        }

        /* Pasada automatica en forma de S sobre la zona del modelo */
        function demo() {
            if (demoActiva || !lienzo.offsetWidth) return;
            if (!W && !medir()) return;
            if (performance.now() - ultimoMouse < 2500) return;
            demoActiva = true;
            suave = null;
            var inicio = performance.now(), dur = 1700;
            var cx = W * (W > 700 ? 0.62 : 0.55), amp = Math.min(W * 0.14, 160);
            (function paso() {
                var ahora = performance.now();
                var k = Math.min(1, (ahora - inicio) / dur);
                var e = k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
                agregar(cx + Math.sin(e * Math.PI * 2.2) * amp, H * (0.1 + 0.8 * e), ahora, true);
                if (k < 1) window.requestAnimationFrame(paso); else demoActiva = false;
            })();
        }

        if (conMouse) {
            el.addEventListener("pointermove", function (ev) {
                if (ev.pointerType !== "mouse") return;
                ultimoMouse = performance.now();
                if (!W && !medir()) return;
                var b = lienzo.getBoundingClientRect();
                agregar(ev.clientX - b.left, ev.clientY - b.top, ultimoMouse, true);
            });
            el.addEventListener("pointerleave", function () { suave = null; });
        }
        window.addEventListener("resize", function () { W = 0; medir(); });
        medir();

        /* La pasada sale al aparecer el banner en pantalla y cada vez que el carrusel lo muestra */
        var item = el.closest(".carousel-item");
        var carrusel = el.closest(".carousel");
        function siVisible() {
            if (item && !item.classList.contains("active")) return;
            window.setTimeout(demo, 450);
        }
        if (carrusel) carrusel.addEventListener("slid.bs.carousel", siVisible);
        if ("IntersectionObserver" in window) {
            var visto = false;
            new IntersectionObserver(function (ent) {
                ent.forEach(function (x) { if (x.isIntersecting && !visto) { visto = true; siVisible(); } });
            }, { threshold: 0.5 }).observe(el);
        } else {
            siVisible();
        }
    }

    function escapar(t) { return t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }
    var candidatos = Array.prototype.slice.call(document.querySelectorAll("[style], img"));
    datos.forEach(function (d) {
        if (!d.id) return;
        var patron = new RegExp(escapar(d.id) + "(?=[.'\")?#\\s&]|$)");
        candidatos.forEach(function (el) {
            if (el.__d777Estela) return;
            var texto = el.tagName === "IMG" ? (el.currentSrc || el.src || "") : (el.getAttribute("style") || "");
            if (patron.test(texto)) { el.__d777Estela = true; montar(el, d.alt); }
        });
    });
})();
