/* Diferent 777 - v28: estela del banner como cinta de humo (reemplaza el dibujo de revelar.js).
   Al mover el mouse sobre un banner aparece la otra foto del modelo dentro de una cinta de bordes
   difuminados y humeantes, recorrida por un filamento de luz que ondula, con brasas que suben y humo
   que se disipa en la cola. Colores de la tienda (--accent y --accent-hover).
   Usa los mismos datos que revelar.js (la "Imagen que se revela" del admin). revelar.js sigue cargando:
   si este archivo falla, revelar.js dibuja la estela de antes.
   Rendimiento: la mascara y el resplandor se pintan a baja resolucion (se difuminan al ampliarse),
   no dibuja nada si no hay estela, la pestana esta oculta o el banner no se ve.
   Respeta "reducir animaciones" y "ahorro de datos". */
(function () {
    "use strict";

    var fuente = document.getElementById("banners-revelar");
    if (!fuente) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    if (navigator.connection && navigator.connection.saveData) return;
    if (typeof Path2D !== "function") return;
    var conMouse = window.matchMedia("(hover: hover) and (pointer: fine)").matches;

    var datos;
    try { datos = JSON.parse(fuente.textContent); } catch (e) { return; }
    window.d777Estela = true;
    var raiz = getComputedStyle(document.documentElement);
    var acento = (raiz.getPropertyValue("--accent") || "").trim() || "#ff2e4d";
    var claro = (raiz.getPropertyValue("--accent-hover") || "").trim() || "#ff5470";
    var VIDA = 1500, PASO = 5, MAX_PUNTOS = 480, ESCALA_M = 0.22, ESCALA_H = 0.16;
    var ultimoMouse = -1e9;

    function rgb(h) {
        var m = /^#([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(h);
        if (!m) return [255, 46, 77];
        var s = m[1]; if (s.length === 3) s = s[0] + s[0] + s[1] + s[1] + s[2] + s[2];
        return [parseInt(s.slice(0, 2), 16), parseInt(s.slice(2, 4), 16), parseInt(s.slice(4, 6), 16)];
    }
    var A = rgb(acento), C = rgb(claro);
    function col(c, a) { return "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + a.toFixed(3) + ")"; }

    /* textura de humo (ruido suave que se repite), se hace una sola vez */
    var RUIDO = null;
    function ruido() {
        if (RUIDO) return RUIDO;
        var N = 128, cv = document.createElement("canvas"); cv.width = cv.height = N;
        var x = cv.getContext("2d"), img = x.createImageData(N, N), d = img.data;
        function h(i, j, s) { var v = Math.sin((i % s) * 127.1 + (j % s) * 311.7 + s * 17.3) * 43758.5453; return v - Math.floor(v); }
        function vn(px, py, s) {
            var i = Math.floor(px), j = Math.floor(py), fx = px - i, fy = py - j;
            fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy);
            var a = h(i, j, s), b = h(i + 1, j, s), c = h(i, j + 1, s), e = h(i + 1, j + 1, s);
            return a + (b - a) * fx + (c - a) * fy + (a - b - c + e) * fx * fy;
        }
        for (var y = 0; y < N; y++) for (var xx = 0; xx < N; xx++) {
            var v = 0, amp = 0.55, f = 4;
            for (var o = 0; o < 4; o++) { v += amp * vn(xx / N * f, y / N * f, f); amp *= 0.5; f *= 2; }
            v = Math.max(0, Math.min(1, (v - 0.38) * 2.1));
            var k = (y * N + xx) * 4; d[k] = d[k + 1] = d[k + 2] = 0; d[k + 3] = Math.round(v * v * 255);
        }
        x.putImageData(img, 0, 0);
        RUIDO = cv;
        return cv;
    }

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
        var capa = document.createElement("canvas"), cctx = capa.getContext("2d");
        var masc = document.createElement("canvas"), mctx = masc.getContext("2d");
        var halo = document.createElement("canvas"), hctx = halo.getContext("2d");
        var patron = null;
        try { patron = mctx.createPattern(ruido(), "repeat"); } catch (e) { patron = null; }
        var puntos = [], brasas = [], humo = [], cuadro = null, W = 0, H = 0, R = 60, caja = null;
        var suave = null, demoActiva = false, visible = true, rect = null, pendientes = [], cuenta = 0;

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
            masc.width = Math.max(1, Math.round(W * ESCALA_M)); masc.height = Math.max(1, Math.round(H * ESCALA_M));
            halo.width = Math.max(1, Math.round(W * ESCALA_H)); halo.height = Math.max(1, Math.round(H * ESCALA_H));
            ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
            cctx.setTransform(dpr, 0, 0, dpr, 0, 0);
            mctx.setTransform(ESCALA_M, 0, 0, ESCALA_M, 0, 0);
            hctx.setTransform(ESCALA_H, 0, 0, ESCALA_H, 0, 0);
            ctx.imageSmoothingQuality = cctx.imageSmoothingQuality = "high";
            R = Math.max(30, Math.min(95, Math.min(W, H) * 0.085));
            var estilo = info.img ? getComputedStyle(info.img) : info.estilo;
            caja = info.img
                ? encaje(W, H, foto.naturalWidth, foto.naturalHeight, estilo.objectFit || "fill", estilo.objectPosition)
                : encaje(W, H, foto.naturalWidth, foto.naturalHeight, estilo.backgroundSize, estilo.backgroundPosition);
            rect = null;
            return true;
        }

        function pedirCuadro() { if (!cuadro && visible) cuadro = window.requestAnimationFrame(dibujar); }

        function agregar(x, y, ahora) {
            if (!suave) suave = { x: x, y: y };
            suave.x += (x - suave.x) * 0.38;
            suave.y += (y - suave.y) * 0.38;
            var ult = puntos[puntos.length - 1];
            if (ult) {
                var dx = suave.x - ult.x, dy = suave.y - ult.y, dist = Math.hypot(dx, dy);
                if (dist < PASO) return;
                for (var k = PASO; k < dist; k += PASO) puntos.push({ x: ult.x + dx * k / dist, y: ult.y + dy * k / dist, t: ahora, n: cuenta++ });
                /* brasas que se desprenden de la cabeza */
                var cuantas = Math.min(3, Math.floor(dist / 14) + (Math.random() < 0.5 ? 1 : 0));
                for (var b = 0; b < cuantas && brasas.length < 90; b++) {
                    var ang = Math.random() * 6.2832, rr = Math.random() * R * 0.8;
                    brasas.push({ x: suave.x + Math.cos(ang) * rr, y: suave.y + Math.sin(ang) * rr, vx: (Math.random() - 0.5) * 0.7 + dx * 0.01, vy: -0.3 - Math.random() * 1.1,
                        t: ahora, vida: 700 + Math.random() * 900, r: 0.6 + Math.random() * 1.5, f: Math.random() * 6.28 });
                }
            }
            puntos.push({ x: suave.x, y: suave.y, t: ahora, n: cuenta++ });
            if (puntos.length > MAX_PUNTOS) puntos.splice(0, puntos.length - MAX_PUNTOS);
        }

        /* traza la estela por tramos: el ancho y la opacidad bajan con la edad (cola afilada) */
        function cinta(c, lista, ancho, extra, alfa, color, recto) {
            c.lineCap = recto ? "butt" : "round"; c.lineJoin = "round";
            var paso = recto ? 6 : 3;
            for (var i = 0; i < lista.length - 1; i += paso) {
                var p = lista[i], j = Math.min(lista.length - 1, i + paso), q = lista[j];
                var v = (p.v + q.v) / 2;
                c.lineWidth = ancho(v) + extra;
                c.strokeStyle = color(alfa(v));
                c.beginPath(); c.moveTo(p.x, p.y);
                for (var k = i + 1; k <= j; k++) c.lineTo(lista[k].x, lista[k].y);
                c.stroke();
            }
            if (lista.length === 1) { var u = lista[0]; c.fillStyle = color(alfa(u.v)); c.beginPath(); c.arc(u.x, u.y, (ancho(u.v) + extra) / 2, 0, 6.2832); c.fill(); }
        }

        function dibujar() {
            cuadro = null;
            var ahora = performance.now();
            if (pendientes.length) {
                for (var e = 0; e < pendientes.length; e++) agregar(pendientes[e][0], pendientes[e][1], ahora);
                pendientes.length = 0;
            }
            var inicio = 0;
            while (inicio < puntos.length && ahora - puntos[inicio].t >= VIDA) inicio++;
            if (inicio) {
                /* humo que queda donde la cola se apaga */
                if (humo.length < 14 && Math.random() < 0.22) {
                    var pc = puntos[inicio - 1];
                    humo.push({ x: pc.x, y: pc.y, t: ahora, vida: 900 + Math.random() * 700, r: R * (0.5 + Math.random() * 0.5), vx: (Math.random() - 0.5) * 0.4, vy: -0.25 - Math.random() * 0.35 });
                }
                puntos.splice(0, inicio);
            }
            if (brasas.length) brasas = brasas.filter(function (c) { return ahora - c.t < c.vida; });
            if (humo.length) humo = humo.filter(function (c) { return ahora - c.t < c.vida; });
            ctx.clearRect(0, 0, W, H);
            if ((!puntos.length && !brasas.length && !humo.length) || !caja) { if (!puntos.length) suave = null; return; }

            var lista = [];
            for (var i = 0; i < puntos.length; i++) lista.push({ x: puntos[i].x, y: puntos[i].y, v: Math.max(0, 1 - (ahora - puntos[i].t) / VIDA), n: puntos[i].n });
            function ancho(v) { return R * 2 * (0.28 + 0.72 * Math.pow(v, 0.5)); }
            var negro = function (a) { return "rgba(0,0,0," + a.toFixed(3) + ")"; };

            hctx.clearRect(0, 0, W, H);
            if (lista.length) {
                /* 1) mascara suave y humeante (baja resolucion: al ampliarse queda difuminada) */
                mctx.globalCompositeOperation = "source-over";
                mctx.clearRect(0, 0, W, H);
                cinta(mctx, lista, ancho, 0, function (v) { return Math.min(1, Math.pow(v, 0.7) * 1.25); }, negro);
                if (patron) {
                    mctx.globalCompositeOperation = "destination-out";
                    var dx = (ahora * 0.018) % 128, dy = (ahora * 0.011) % 128;
                    mctx.save(); mctx.translate(-dx * 2, -dy * 2); mctx.scale(2.2, 2.2);
                    mctx.globalAlpha = 0.62; mctx.fillStyle = patron; mctx.fillRect(-128, -128, W / 2.2 + 512, H / 2.2 + 512);
                    mctx.restore();
                    mctx.globalAlpha = 1; mctx.globalCompositeOperation = "source-over";
                }

                /* 2) resplandor del borde (debajo de la foto) */
                cinta(hctx, lista, ancho, 30, function (v) { return 0.4 * Math.pow(v, 0.8); }, function (a) { return col(A, a); });
            }
            /* humo de la cola */
            for (var s = 0; s < humo.length; s++) {
                var hm = humo[s], fh = (ahora - hm.t) / hm.vida;
                hm.x += hm.vx; hm.y += hm.vy;
                var rad = hm.r * (0.7 + fh * 1.4), gh = hctx.createRadialGradient(hm.x, hm.y, 0, hm.x, hm.y, rad);
                var ah = 0.22 * (1 - fh) * Math.min(1, fh * 4);
                gh.addColorStop(0, col(A, ah)); gh.addColorStop(0.6, col(A, ah * 0.4)); gh.addColorStop(1, col(A, 0));
                hctx.fillStyle = gh; hctx.beginPath(); hctx.arc(hm.x, hm.y, rad, 0, 6.2832); hctx.fill();
            }
            ctx.globalAlpha = 0.85;
            ctx.drawImage(halo, 0, 0, W, H);
            ctx.globalAlpha = 1;

            if (lista.length) {
                /* 3) la otra foto dentro de la cinta */
                cctx.globalCompositeOperation = "source-over";
                cctx.clearRect(0, 0, W, H);
                cctx.drawImage(masc, 0, 0, W, H);
                cctx.globalCompositeOperation = "source-in";
                cctx.drawImage(foto, caja.x, caja.y, caja.w, caja.h);
                cctx.globalCompositeOperation = "source-over";
                ctx.drawImage(capa, 0, 0, W, H);

                /* 4) filamento de luz que ondula por dentro de la cinta */
                ctx.globalCompositeOperation = "lighter";
                ctx.lineCap = "round"; ctx.lineJoin = "round";
                var fil = [];
                for (var f = 0; f < lista.length; f++) {
                    var a0 = lista[Math.max(0, f - 2)], a1 = lista[Math.min(lista.length - 1, f + 2)];
                    var tx = a1.x - a0.x, ty = a1.y - a0.y, tl = Math.hypot(tx, ty) || 1;
                    var off = Math.sin(lista[f].n * 0.07 + ahora * 0.0022) * ancho(lista[f].v) * 0.3;
                    fil.push({ x: lista[f].x - ty / tl * off, y: lista[f].y + tx / tl * off, v: lista[f].v, n: lista[f].n });
                }
                var anchoFil = function (v) { return 0.8 + 2.4 * v; };
                cinta(ctx, fil, anchoFil, 7, function (v) { return 0.16 * v; }, function (a) { return col(A, a); }, true);
                cinta(ctx, fil, anchoFil, 2.2, function (v) { return 0.55 * Math.pow(v, 0.9); }, function (a) { return col(C, a); }, true);
                cinta(ctx, fil, function (v) { return 0.5 + 1.1 * v; }, 0, function (v) { return 0.85 * Math.pow(v, 1.4); }, function (a) { return "rgba(255,240,245," + a.toFixed(3) + ")"; }, true);
                ctx.globalCompositeOperation = "source-over";
            }

            /* 5) brasas que suben y titilan */
            if (brasas.length) {
                ctx.globalCompositeOperation = "lighter";
                for (var c = 0; c < brasas.length; c++) {
                    var br = brasas[c], fb = 1 - (ahora - br.t) / br.vida;
                    br.x += br.vx + Math.sin(ahora * 0.004 + br.f) * 0.25; br.y += br.vy; br.vy *= 0.995;
                    if (fb <= 0) continue;
                    var tit = 0.65 + 0.35 * Math.sin(ahora * 0.02 + br.f * 3);
                    ctx.globalAlpha = fb * 0.3 * tit; ctx.fillStyle = acento;
                    ctx.beginPath(); ctx.arc(br.x, br.y, br.r * 3.2, 0, 6.2832); ctx.fill();
                    ctx.globalAlpha = fb * tit; ctx.fillStyle = fb > 0.55 ? "#fff3f6" : claro;
                    ctx.beginPath(); ctx.arc(br.x, br.y, br.r * (0.45 + 0.55 * fb), 0, 6.2832); ctx.fill();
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
            if (document.hidden) { puntos.length = 0; brasas.length = 0; humo.length = 0; pendientes.length = 0; }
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
                    if (!visible) { puntos.length = 0; brasas.length = 0; humo.length = 0; pendientes.length = 0; ctx.clearRect(0, 0, W, H); }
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
