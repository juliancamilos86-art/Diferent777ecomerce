/* Diferent 777 - Banners con estela (v23, optimizada).
   Al mover el mouse sobre un banner se dibuja una estela que deja ver otra foto del mismo
   modelo (la "Imagen que se revela" del admin): borde de neon con el color de la tienda,
   cola que se disuelve, trazo suave y chispas. Cada vez que aparece el banner hace una pasada
   sola sobre el modelo (tambien en celular).
   Rendimiento: el halo se difumina a baja resolucion (sin shadowBlur), un solo trazo por tramo,
   la foto oculta se descarga solo cuando el banner esta cerca de la pantalla y en el tamano justo,
   y no dibuja nada cuando no hay estela, la pestana esta oculta o el banner no se ve.
   Respeta "reducir animaciones" y "ahorro de datos". */
(function () {
    "use strict";

    var fuente = document.getElementById("banners-revelar");
    if (!fuente) return;
    if (window.d777Estela) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    if (navigator.connection && navigator.connection.saveData) return;
    var conMouse = window.matchMedia("(hover: hover) and (pointer: fine)").matches;

    var datos;
    try { datos = JSON.parse(fuente.textContent); } catch (e) { return; }
    var raiz = getComputedStyle(document.documentElement);
    var acento = (raiz.getPropertyValue("--accent") || "").trim() || "#ff2e4d";
    var claro = (raiz.getPropertyValue("--accent-hover") || "").trim() || "#ff5470";
    var VIDA = 1150, PASO = 6, MAX_PUNTOS = 420, ESCALA_HALO = 0.18;
    var TRAMOS = [[0.75, 1, 1], [0.5, 0.75, 0.72], [0.25, 0.5, 0.42], [0, 0.25, 0.16]];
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

    /* Pide a Cloudinary la foto oculta en el ancho justo para esta pantalla */
    function urlJusta(url, ancho) {
        var w = Math.min(2000, Math.max(640, Math.ceil(ancho * Math.min(window.devicePixelRatio || 1, 1.5) / 160) * 160));
        return url.replace(/([,/])w_\d+/, "$1w_" + w);
    }

    function montar(el, url) {
        var info = pintor(el);
        var cargada = false;
        function cargar() {
            if (cargada) return;
            cargada = true;
            var foto = new Image();
            foto.decoding = "async";
            foto.onload = function () {
                var listo = foto.decode ? foto.decode() : Promise.resolve();
                listo.catch(function () {}).then(function () { preparar(el, info.host, info, foto); });
            };
            foto.src = urlJusta(url, el.offsetWidth || window.innerWidth);
        }
        if ("IntersectionObserver" in window) {
            var io = new IntersectionObserver(function (ent) {
                if (ent.some(function (x) { return x.isIntersecting; })) { io.disconnect(); cargar(); }
            }, { rootMargin: "300px" });
            io.observe(el);
        } else {
            cargar();
        }
        if (conMouse) el.addEventListener("pointerenter", cargar, { once: true });
    }

    function preparar(el, host, info, foto) {
        if (getComputedStyle(host).position === "static") host.style.position = "relative";
        var lienzo = document.createElement("canvas");
        lienzo.className = "d777-estela";
        lienzo.setAttribute("aria-hidden", "true");
        var st = lienzo.style;
        st.position = "absolute";
        st.pointerEvents = "none";
        st.contain = "strict";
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
        var halo = document.createElement("canvas");
        var hctx = halo.getContext("2d");
        var puntos = [], chispas = [], cuadro = null, W = 0, H = 0, R = 60, caja = null;
        var suave = null, demoActiva = false, visible = true, rect = null, pendientes = [];

        function medir() {
            if (info.img) {
                st.left = info.img.offsetLeft + "px"; st.top = info.img.offsetTop + "px";
                st.width = info.img.offsetWidth + "px"; st.height = info.img.offsetHeight + "px";
            }
            W = lienzo.offsetWidth; H = lienzo.offsetHeight;
            if (!W || !H) return false;
            var dpr = Math.min(window.devicePixelRatio || 1, 1.25);
            lienzo.width = capa.width = Math.round(W * dpr);
            lienzo.height = capa.height = Math.round(H * dpr);
            halo.width = Math.max(1, Math.round(W * ESCALA_HALO));
            halo.height = Math.max(1, Math.round(H * ESCALA_HALO));
            ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
            cctx.setTransform(dpr, 0, 0, dpr, 0, 0);
            hctx.setTransform(ESCALA_HALO, 0, 0, ESCALA_HALO, 0, 0);
            ctx.imageSmoothingQuality = "high";
            R = Math.max(34, Math.min(105, Math.min(W, H) * 0.095));
            var estilo = info.img ? getComputedStyle(info.img) : info.estilo;
            caja = info.img
                ? encaje(W, H, foto.naturalWidth, foto.naturalHeight, estilo.objectFit || "fill", estilo.objectPosition)
                : encaje(W, H, foto.naturalWidth, foto.naturalHeight, estilo.backgroundSize, estilo.backgroundPosition);
            rect = null;
            return true;
        }

        function vidaDe(p, ahora) { return 1 - (ahora - p.t) / VIDA; }
        function radio(v) { return R * (0.3 + 0.7 * Math.pow(v, 0.55)); }

        function silueta(c, lista, extra) {
            c.beginPath();
            for (var i = 0; i < lista.length; i++) {
                var r = lista[i].r + extra;
                c.moveTo(lista[i].x + r, lista[i].y);
                c.arc(lista[i].x, lista[i].y, r, 0, 6.2832);
            }
        }

        function pedirCuadro() { if (!cuadro && visible) cuadro = window.requestAnimationFrame(dibujar); }

        function agregar(x, y, ahora, chispear) {
            if (!suave) suave = { x: x, y: y };
            suave.x += (x - suave.x) * 0.45;
            suave.y += (y - suave.y) * 0.45;
            var ult = puntos[puntos.length - 1];
            if (ult) {
                var dx = suave.x - ult.x, dy = suave.y - ult.y, dist = Math.hypot(dx, dy);
                if (dist < PASO) return;
                for (var k = PASO; k < dist; k += PASO) puntos.push({ x: ult.x + dx * k / dist, y: ult.y + dy * k / dist, t: ahora });
                if (chispear && chispas.length < 60 && Math.random() < Math.min(0.85, dist / 34)) {
                    var a = Math.atan2(dy, dx) + Math.PI + (Math.random() - 0.5) * 1.6;
                    var vel = 0.6 + Math.random() * 1.6;
                    chispas.push({ x: suave.x, y: suave.y, vx: Math.cos(a) * vel, vy: Math.sin(a) * vel - 0.3, t: ahora, vida: 500 + Math.random() * 500, r: 0.8 + Math.random() * 1.6 });
                }
            }
            puntos.push({ x: suave.x, y: suave.y, t: ahora });
            if (puntos.length > MAX_PUNTOS) puntos.splice(0, puntos.length - MAX_PUNTOS);
        }

        function dibujar() {
            cuadro = null;
            var ahora = performance.now();
            /* eventos del mouse acumulados desde el ultimo cuadro (uno solo por cuadro) */
            if (pendientes.length) {
                for (var e = 0; e < pendientes.length; e++) agregar(pendientes[e][0], pendientes[e][1], ahora, true);
                pendientes.length = 0;
            }
            var inicio = 0;
            while (inicio < puntos.length && ahora - puntos[inicio].t >= VIDA) inicio++;
            if (inicio) puntos.splice(0, inicio);
            if (chispas.length) chispas = chispas.filter(function (c) { return ahora - c.t < c.vida; });
            ctx.clearRect(0, 0, W, H);
            if ((!puntos.length && !chispas.length) || !caja) { if (!puntos.length) suave = null; return; }

            /* puntos por tramo de edad, con su radio (se calculan una sola vez por cuadro) */
            var grupos = [[], [], [], []], todos = [];
            for (var i = 0; i < puntos.length; i++) {
                var v = vidaDe(puntos[i], ahora);
                var q = { x: puntos[i].x, y: puntos[i].y, r: radio(v), a: Math.min(1, Math.pow(v, 0.8) * 1.15) };
                todos.push(q);
                grupos[v > 0.75 ? 0 : v > 0.5 ? 1 : v > 0.25 ? 2 : 3].push(q);
            }

            if (todos.length) {
                /* 1) halo: silueta a baja resolucion que al ampliarse queda difuminada (sin shadowBlur) */
                hctx.clearRect(0, 0, W, H);
                hctx.fillStyle = acento;
                for (var g = 0; g < 4; g++) {
                    if (!grupos[g].length) continue;
                    hctx.globalAlpha = TRAMOS[g][2];
                    silueta(hctx, grupos[g], 14); hctx.fill();
                }
                hctx.globalAlpha = 1;
                ctx.globalAlpha = 0.5;
                ctx.drawImage(halo, 0, 0, W, H);
                ctx.globalAlpha = 1;

                /* 2) linea de color y filo claro, por tramos para que el borde se apague con la cola */
                for (var t = 0; t < 4; t++) {
                    if (!grupos[t].length) continue;
                    ctx.globalAlpha = 0.95 * TRAMOS[t][2];
                    ctx.fillStyle = acento; silueta(ctx, grupos[t], 3.2); ctx.fill();
                    ctx.globalAlpha = 0.9 * TRAMOS[t][2];
                    ctx.fillStyle = claro; silueta(ctx, grupos[t], 1.3); ctx.fill();
                }
                ctx.globalAlpha = 1;

                /* 3) la otra foto con la forma de la estela (la cola se disuelve) */
                cctx.globalCompositeOperation = "source-over";
                cctx.clearRect(0, 0, W, H);
                cctx.fillStyle = "#000";
                for (var u = 0; u < 4; u++) {
                    if (!grupos[u].length) continue;
                    cctx.globalAlpha = Math.min(1, TRAMOS[u][2] * 1.1);
                    silueta(cctx, grupos[u], 0); cctx.fill();
                }
                cctx.globalAlpha = 1;
                cctx.globalCompositeOperation = "source-in";
                cctx.drawImage(foto, caja.x, caja.y, caja.w, caja.h);
                ctx.drawImage(capa, 0, 0, W, H);
            }

            /* 4) chispas (sin sombras: un punto suave y uno brillante) */
            if (chispas.length) {
                ctx.globalCompositeOperation = "lighter";
                for (var c = 0; c < chispas.length; c++) {
                    var ch = chispas[c], f = 1 - (ahora - ch.t) / ch.vida;
                    ch.x += ch.vx; ch.y += ch.vy; ch.vy -= 0.01;
                    if (f <= 0) continue;
                    ctx.globalAlpha = f * 0.35; ctx.fillStyle = acento;
                    ctx.beginPath(); ctx.arc(ch.x, ch.y, ch.r * 3, 0, 6.2832); ctx.fill();
                    ctx.globalAlpha = f; ctx.fillStyle = f > 0.6 ? claro : acento;
                    ctx.beginPath(); ctx.arc(ch.x, ch.y, ch.r * (0.5 + f), 0, 6.2832); ctx.fill();
                }
                ctx.globalAlpha = 1;
                ctx.globalCompositeOperation = "source-over";
            }
            pedirCuadro();
        }

        function demo() {
            if (demoActiva || !visible || !lienzo.offsetWidth || document.hidden) return;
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
                pendientes.push([cx + Math.sin(e * Math.PI * 2.2) * amp, H * (0.1 + 0.8 * e)]);
                pedirCuadro();
                if (k < 1 && visible) window.requestAnimationFrame(paso); else demoActiva = false;
            })();
        }

        if (conMouse) {
            el.addEventListener("pointermove", function (ev) {
                if (ev.pointerType !== "mouse") return;
                ultimoMouse = performance.now();
                if (!W && !medir()) return;
                if (!rect) rect = lienzo.getBoundingClientRect();
                var lista = ev.getCoalescedEvents ? ev.getCoalescedEvents() : null;
                if (!lista || !lista.length) lista = [ev];
                for (var i = 0; i < lista.length; i++) pendientes.push([lista[i].clientX - rect.left, lista[i].clientY - rect.top]);
                pedirCuadro();
            }, { passive: true });
            el.addEventListener("pointerleave", function () { suave = null; });
        }
        window.addEventListener("scroll", function () { rect = null; }, { passive: true });
        var esperaResize = null;
        window.addEventListener("resize", function () {
            window.clearTimeout(esperaResize);
            esperaResize = window.setTimeout(function () { W = 0; medir(); }, 150);
        });
        document.addEventListener("visibilitychange", function () {
            if (document.hidden) { puntos.length = 0; chispas.length = 0; pendientes.length = 0; }
        });
        medir();

        /* Pasada al aparecer el banner y cada vez que el carrusel lo muestra; nada si no se ve */
        var item = el.closest(".carousel-item");
        var carrusel = el.closest(".carousel");
        function siVisible() {
            if (item && !item.classList.contains("active")) return;
            window.setTimeout(demo, 450);
        }
        if (carrusel) carrusel.addEventListener("slid.bs.carousel", siVisible);
        if ("IntersectionObserver" in window) {
            var primera = true;
            new IntersectionObserver(function (ent) {
                ent.forEach(function (x) {
                    visible = x.isIntersecting;
                    if (!visible) { puntos.length = 0; chispas.length = 0; pendientes.length = 0; ctx.clearRect(0, 0, W, H); }
                    else if (primera) { primera = false; siVisible(); }
                });
            }, { threshold: 0.35 }).observe(el);
        } else {
            siVisible();
        }
    }

    function escapar(t) { return t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }
    function iniciar() {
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
    }
    if ("requestIdleCallback" in window) window.requestIdleCallback(iniciar, { timeout: 1200 }); else window.setTimeout(iniciar, 200);
})();
