/* Diferent 777 - Modo claro / oscuro (v24).
   Interruptor de fluido negro (ferrofluido): al pasar a oscuro el fluido se estira, deja gotas y llena
   el riel de luz violeta hasta quedar con puas; al volver a claro se recoge en una esfera.
   Se puede hacer clic o arrastrar la bolita. La eleccion se guarda en este navegador.
   El modo oscuro es el de siempre (por defecto); el claro solo se activa con este boton. */
(function () {
    "use strict";

    var LLAVE = "d777-tema";
    var html = document.documentElement;
    var reducir = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);

    function leer() { try { return window.localStorage.getItem(LLAVE); } catch (e) { return null; } }
    function guardar(m) { try { window.localStorage.setItem(LLAVE, m); } catch (e) { /* sin almacenamiento: solo dura esta visita */ } }
    function modoActual() { return html.getAttribute("data-theme") === "light" ? "light" : "dark"; }

    function atributos(m) {
        html.setAttribute("data-theme", m);
        html.setAttribute("data-bs-theme", m);
        var meta = document.querySelector('meta[name="theme-color"]');
        if (meta) meta.setAttribute("content", m === "light" ? "#f4f4f8" : "#07070b");
        try { window.dispatchEvent(new CustomEvent("d777:tema", { detail: { modo: m } })); } catch (e) { /* navegador muy viejo */ }
    }

    /* Cambia la pagina de modo. Con View Transitions se abre un circulo desde el boton; si no, un fundido corto. */
    function cambiar(m, origen) {
        if (modoActual() === m) return;
        guardar(m);
        if (reducir) { atributos(m); return; }
        if (typeof document.startViewTransition === "function" && origen) {
            var r = origen.getBoundingClientRect();
            var x = r.left + r.width / 2, y = r.top + r.height / 2;
            var fin = Math.hypot(Math.max(x, window.innerWidth - x), Math.max(y, window.innerHeight - y));
            var t;
            try { t = document.startViewTransition(function () { atributos(m); }); } catch (e) { atributos(m); return; }
            if (t && t.ready) {
                t.ready.then(function () {
                    html.animate(
                        { clipPath: ["circle(0px at " + x + "px " + y + "px)", "circle(" + fin + "px at " + x + "px " + y + "px)"] },
                        { duration: 700, easing: "cubic-bezier(.4, 0, .2, 1)", pseudoElement: "::view-transition-new(root)" }
                    );
                }).catch(function () { /* sin animacion: el cambio ya se hizo */ });
            }
            return;
        }
        html.classList.add("tema-fundido");
        atributos(m);
        window.setTimeout(function () { html.classList.remove("tema-fundido"); }, 520);
    }

    /* ---------- utilidades de color ---------- */
    function aRgb(txt, resp) {
        txt = (txt || "").trim();
        var m = /^#([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(txt);
        if (!m) return resp;
        var h = m[1];
        if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
        return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
    }
    function mezcla(a, b, t) { return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]; }
    function rgba(c, a) { return "rgba(" + Math.round(c[0]) + "," + Math.round(c[1]) + "," + Math.round(c[2]) + "," + (a === undefined ? 1 : Math.max(0, Math.min(1, a)).toFixed(3)) + ")"; }
    function clamp(v, a, b) { return Math.min(b === undefined ? 1 : b, Math.max(a === undefined ? 0 : a, v)); }
    function lerp(a, b, t) { return a + (b - a) * t; }

    /* ---------- el interruptor ---------- */
    function Interruptor(btn) {
        var cv = btn.querySelector("canvas");
        if (!cv) { cv = document.createElement("canvas"); btn.appendChild(cv); }
        cv.setAttribute("aria-hidden", "true");
        var ctx = cv.getContext("2d");
        if (!ctx) return;

        var raiz = window.getComputedStyle(html);
        var VIOLETA = aRgb(raiz.getPropertyValue("--accent-2"), [139, 92, 246]);
        var LILA = mezcla(VIOLETA, [255, 255, 255], 0.55);
        var BLANCO = [255, 255, 255];
        var PUAS = 13;
        var alturas = [0.9, 0.62, 1, 0.7, 0.95, 0.58, 0.84, 1, 0.66, 0.92, 0.6, 0.98, 0.74];
        var LUNA = typeof Path2D === "function" ? new Path2D("M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z") : null;

        var W = 0, H = 0, dpr = 1, x0 = 0, anchoRiel = 0, altoRiel = 0, cy = 0, R = 0, xL = 0, xR = 0;
        var oscuro = modoActual() === "dark";
        var xh = 0, vh = 0, xt = 0, vt = 0, sA = oscuro ? 1 : 0, xObj = 0;
        var gotas = [];
        var raf = null, ultimo = 0, reloj = 0, encima = false, arrastra = false, presion = null, quieto = false;

        function medir() {
            var w = btn.clientWidth, h = btn.clientHeight;
            if (!w || !h) return false;
            W = w; H = h;
            dpr = Math.min(window.devicePixelRatio || 1, 2);
            cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
            altoRiel = Math.round(H * 0.6); anchoRiel = W - 14; x0 = 7; cy = H / 2;
            R = altoRiel / 2 - 3;
            xL = x0 + altoRiel / 2; xR = x0 + anchoRiel - altoRiel / 2 - 4;
            xObj = oscuro ? xR : xL;
            xh = xt = xObj; vh = vt = 0;
            sA = oscuro ? 1 : 0;
            return true;
        }

        function riel(c, x, y, w, h) {
            var r = h / 2;
            c.beginPath();
            c.moveTo(x + r, y); c.lineTo(x + w - r, y); c.arc(x + w - r, y + r, r, -Math.PI / 2, Math.PI / 2);
            c.lineTo(x + r, y + h); c.arc(x + r, y + r, r, Math.PI / 2, Math.PI * 1.5); c.closePath();
        }

        function sol(cx0, cy0, a, color) {
            ctx.save(); ctx.globalAlpha = a; ctx.strokeStyle = color; ctx.fillStyle = color; ctx.lineWidth = 1.2; ctx.lineCap = "round";
            ctx.beginPath(); ctx.arc(cx0, cy0, 2.6, 0, 6.2832); ctx.fill();
            for (var i = 0; i < 8; i++) {
                var an = i * Math.PI / 4;
                ctx.beginPath(); ctx.moveTo(cx0 + Math.cos(an) * 4.6, cy0 + Math.sin(an) * 4.6); ctx.lineTo(cx0 + Math.cos(an) * 6.2, cy0 + Math.sin(an) * 6.2); ctx.stroke();
            }
            ctx.restore();
        }
        function luna(cx0, cy0, a, color) {
            if (!LUNA) return;
            ctx.save(); ctx.globalAlpha = a; ctx.translate(cx0 - 6, cy0 - 6); ctx.scale(0.5, 0.5); ctx.fillStyle = color; ctx.fill(LUNA); ctx.restore();
        }

        function dibujar() {
            ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
            ctx.clearRect(0, 0, W, H);
            var m = clamp((xh - xL) / (xR - xL));
            var ty = cy - altoRiel / 2;

            /* riel: claro a oscuro segun donde va el fluido */
            ctx.save();
            if (m > 0.02) { ctx.shadowColor = rgba(VIOLETA, 0.8 * m); ctx.shadowBlur = 8; }
            var gr = ctx.createLinearGradient(0, ty, 0, ty + altoRiel);
            gr.addColorStop(0, rgba(mezcla([201, 203, 211], [10, 7, 24], m)));
            gr.addColorStop(1, rgba(mezcla([241, 242, 245], [22, 14, 46], m)));
            ctx.fillStyle = gr; riel(ctx, x0, ty, anchoRiel, altoRiel); ctx.fill();
            ctx.restore();

            /* luz violeta que llena el riel por donde paso el fluido */
            ctx.save();
            riel(ctx, x0, ty, anchoRiel, altoRiel); ctx.clip();
            var luz = clamp(m * 1.7);
            if (luz > 0.01) {
                var fin = Math.min(x0 + anchoRiel, xh + R * 0.6 + (x0 + anchoRiel - xR) * m * m * m);
                var gl = ctx.createLinearGradient(x0, 0, Math.max(fin, x0 + 1), 0);
                gl.addColorStop(0, rgba(LILA, luz)); gl.addColorStop(1, rgba(mezcla(VIOLETA, LILA, 0.35), luz));
                ctx.fillStyle = gl; ctx.fillRect(x0, ty, Math.max(0, fin - x0), altoRiel);
                var br = ctx.createLinearGradient(0, ty, 0, ty + altoRiel);
                br.addColorStop(0, "rgba(255,255,255," + (0.4 * luz).toFixed(3) + ")"); br.addColorStop(0.5, "rgba(255,255,255,0)");
                ctx.fillStyle = br; ctx.fillRect(x0, ty, Math.max(0, fin - x0), altoRiel);
            }
            /* sombra interior del riel (efecto hundido) */
            var so = ctx.createLinearGradient(0, ty, 0, ty + altoRiel * 0.5);
            so.addColorStop(0, "rgba(0,0,0," + (0.2 * (1 - m)).toFixed(3) + ")"); so.addColorStop(1, "rgba(0,0,0,0)");
            ctx.fillStyle = so; ctx.fillRect(x0, ty, anchoRiel, altoRiel * 0.5);
            ctx.restore();
            ctx.save();
            riel(ctx, x0 + 0.5, ty + 0.5, anchoRiel - 1, altoRiel - 1);
            ctx.lineWidth = 1; ctx.strokeStyle = m > 0.5 ? rgba(mezcla(VIOLETA, BLANCO, 0.35), 0.35 + 0.4 * m) : "rgba(0,0,0,0.14)"; ctx.stroke();
            ctx.restore();

            /* sol / luna */
            sol(xL, cy, 0.85 * m, "#ffffff");
            luna(xR, cy, 0.5 * (1 - m), "#3a3d4a");

            /* gotas */
            for (var i = 0; i < gotas.length; i++) {
                var g = gotas[i], f = clamp(g.vida / g.dur);
                ctx.save(); ctx.globalAlpha = Math.min(1, f * 1.6);
                ctx.fillStyle = m > 0.5 ? "#150b2a" : "#0b0b0e";
                ctx.beginPath(); ctx.arc(g.x, g.y, g.r * (0.55 + 0.45 * f), 0, 6.2832); ctx.fill();
                ctx.fillStyle = "rgba(255,255,255,0.7)"; ctx.beginPath(); ctx.arc(g.x - g.r * 0.3, g.y - g.r * 0.3, Math.max(0.35, g.r * 0.28), 0, 6.2832); ctx.fill();
                ctx.restore();
            }

            fluido(m);
        }

        function fluido(m) {
            var d = xh - xt, ad = Math.abs(d);
            var rb = R * (1 - 0.1 * sA);
            var estira = clamp(ad / (R * 2.4));
            var rc = [mezcla([53, 53, 61], [64, 44, 112], m), mezcla([10, 10, 13], [20, 11, 38], m), mezcla([0, 0, 0], [5, 2, 11], m)];

            /* sombra sobre el riel */
            ctx.save();
            ctx.fillStyle = "rgba(0,0,0," + (0.22 * (1 - m)).toFixed(3) + ")";
            ctx.beginPath(); ctx.ellipse((xh + xt) / 2, cy + R * 0.92, R * 0.9 + ad / 2, R * 0.2, 0, 0, 6.2832); ctx.fill();
            ctx.restore();

            var gb = ctx.createLinearGradient(0, cy - R, 0, cy + R);
            gb.addColorStop(0, rgba(rc[0])); gb.addColorStop(0.45, rgba(rc[1])); gb.addColorStop(1, rgba(rc[2]));
            ctx.fillStyle = gb;

            /* cuerpo estirado: circulos entre la cola y la cabeza (cintura mas fina al estirarse) */
            var n = Math.max(2, Math.min(30, Math.ceil(ad / 2)));
            ctx.beginPath();
            for (var i = 0; i <= n; i++) {
                var u = i / n, x = lerp(xt, xh, u);
                var rr = lerp(rb * (1 - 0.3 * estira), rb, u) * (1 - 0.3 * Math.sin(Math.PI * u) * estira);
                ctx.moveTo(x + rr, cy); ctx.arc(x, cy, rr, 0, 6.2832);
            }
            ctx.fill();

            /* puas */
            if (sA > 0.01) {
                var pasos = 150, base = rb * 0.95, h0 = R * 0.95 * sA, vibra = quieto ? 0 : 1;
                ctx.beginPath();
                for (var j = 0; j <= pasos; j++) {
                    var th = j / pasos * 6.2832;
                    var k = Math.round(th * PUAS / 6.2832) % PUAS;
                    var pico = Math.pow(Math.abs(Math.cos(th * PUAS / 2)), 4.5);
                    var arriba = 0.5 + 0.5 * Math.max(0, -Math.sin(th));
                    var alt = alturas[k] * (1 + vibra * 0.1 * Math.sin(reloj * 3.2 + k * 1.7));
                    var rr2 = base + h0 * pico * arriba * alt;
                    var px = xh + Math.cos(th) * rr2, py = cy + Math.sin(th) * rr2;
                    if (j) ctx.lineTo(px, py); else ctx.moveTo(px, py);
                }
                ctx.closePath(); ctx.fill();
                ctx.lineJoin = "round"; ctx.lineWidth = 0.7; ctx.strokeStyle = rgba(mezcla(VIOLETA, BLANCO, 0.4), 0.38 * sA); ctx.stroke();
                for (var q = 0; q < PUAS; q++) {
                    if (alturas[q] < 0.8) continue;
                    var tq = q / PUAS * 6.2832;
                    var rt = base + h0 * (0.5 + 0.5 * Math.max(0, -Math.sin(tq))) * alturas[q] * 0.96;
                    ctx.fillStyle = "rgba(235,215,255," + (0.55 * sA).toFixed(3) + ")";
                    ctx.beginPath(); ctx.arc(xh + Math.cos(tq) * rt, cy + Math.sin(tq) * rt, 0.8, 0, 6.2832); ctx.fill();
                }
            }

            /* brillos */
            ctx.save();
            var brillo = 1 - sA * 0.8;
            if (ad > R * 0.5) {
                ctx.globalAlpha = 0.5 * brillo; ctx.fillStyle = "#fff";
                ctx.beginPath(); ctx.ellipse((xh + xt) / 2, cy - R * 0.38, Math.max(R * 0.3, ad * 0.38), R * 0.13, 0, 0, 6.2832); ctx.fill();
            }
            ctx.globalAlpha = 0.78 * brillo; ctx.fillStyle = "#fff";
            ctx.beginPath(); ctx.ellipse(xh - rb * 0.32, cy - rb * 0.42, rb * 0.36, rb * 0.2, -0.45, 0, 6.2832); ctx.fill();
            ctx.globalAlpha = 0.25 * brillo;
            ctx.beginPath(); ctx.arc(xh + rb * 0.35, cy + rb * 0.45, rb * 0.2, 0, 6.2832); ctx.fill();
            ctx.restore();
        }

        function paso(dt) {
            var k1 = arrastra ? 320 : 170, c1 = 2 * Math.sqrt(k1) * (arrastra ? 0.95 : 0.6);
            var k2 = 58, c2 = 2 * Math.sqrt(k2) * 0.85;
            var h = dt / 2;
            for (var s = 0; s < 2; s++) {
                vh += ((xObj - xh) * k1 - vh * c1) * h; xh += vh * h;
                vt += ((xh - xt) * k2 - vt * c2) * h; xt += vt * h;
            }
            xh = clamp(xh, xL - R * 0.3, xR + R * 0.3);
            var rapido = Math.abs(vh) > 40 || Math.abs(xh - xt) > 3;
            var objetivo = (oscuro && !arrastra && !rapido) ? 1 : 0;
            sA += (objetivo - sA) * (1 - Math.exp(-dt * (objetivo ? 7 : 16)));

            /* gotas: salen de la cola mientras se estira */
            if (Math.abs(vh) > 70 && Math.random() < Math.min(0.6, Math.abs(vh) / 700)) {
                var dir = vh > 0 ? 1 : -1;
                gotas.push({ x: xt - dir * R * 0.4, y: cy + (Math.random() - 0.5) * altoRiel * 0.7, vx: -dir * (6 + Math.random() * 30), vy: (Math.random() - 0.5) * 36, r: 0.9 + Math.random() * 2, dur: 0.9, vida: 0.9 });
            }
            for (var i = gotas.length - 1; i >= 0; i--) {
                var g = gotas[i];
                g.vida -= dt; g.x += g.vx * dt; g.y += g.vy * dt; g.vy += 90 * dt; g.vx *= 0.97;
                if (g.vida <= 0 || g.y > H + 4) gotas.splice(i, 1);
            }
        }

        function ciclo(ts) {
            raf = null;
            var dt = Math.min(0.05, (ts - ultimo) / 1000 || 0.016);
            ultimo = ts; reloj += dt;
            paso(dt);
            quieto = !encima;
            dibujar();
            var movimiento = Math.abs(vh) > 0.6 || Math.abs(xObj - xh) > 0.25 || Math.abs(vt) > 0.6 || Math.abs(xh - xt) > 0.25;
            var cambia = Math.abs(sA - (oscuro ? 1 : 0)) > 0.004;
            if (movimiento || cambia || gotas.length || (encima && oscuro && sA > 0.5)) raf = window.requestAnimationFrame(ciclo);
            else { xh = xt = xObj; vh = vt = 0; sA = oscuro ? 1 : 0; quieto = true; dibujar(); }
        }
        function despertar() { if (!raf) { ultimo = performance.now(); raf = window.requestAnimationFrame(ciclo); } }

        function posicionar(inmediato) {
            xObj = oscuro ? xR : xL;
            if (inmediato || reducir) { xh = xt = xObj; vh = vt = 0; sA = oscuro ? 1 : 0; gotas.length = 0; quieto = true; dibujar(); }
            else despertar();
        }

        function marcar() {
            btn.setAttribute("aria-checked", oscuro ? "true" : "false");
            btn.setAttribute("aria-label", oscuro ? "Modo oscuro activado. Cambiar a modo claro" : "Modo claro activado. Cambiar a modo oscuro");
            btn.setAttribute("title", oscuro ? "Cambiar a modo claro" : "Cambiar a modo oscuro");
        }
        function poner(esOscuro, desdeUsuario) {
            oscuro = esOscuro;
            marcar();
            posicionar(false);
            if (desdeUsuario) cambiar(oscuro ? "dark" : "light", btn);
        }

        btn.setAttribute("role", "switch");
        marcar();
        btn.addEventListener("pointerdown", function (e) {
            if (e.button !== 0) return;
            presion = { x: e.clientX, mov: false };
            try { btn.setPointerCapture(e.pointerId); } catch (err) { /* sin captura: sigue funcionando el clic */ }
        });
        btn.addEventListener("pointermove", function (e) {
            if (!presion) return;
            if (!presion.mov && Math.abs(e.clientX - presion.x) > 5) { presion.mov = true; arrastra = true; }
            if (arrastra) {
                var r = cv.getBoundingClientRect();
                xObj = clamp(e.clientX - r.left, xL, xR);
                despertar();
            }
        });
        function soltar() {
            if (!presion) return;
            var movio = presion.mov;
            presion = null;
            if (!arrastra) return;
            arrastra = false;
            btn._sinClic = movio;
            window.setTimeout(function () { btn._sinClic = false; }, 0);
            poner(xObj > (xL + xR) / 2, true);
        }
        btn.addEventListener("pointerup", soltar);
        btn.addEventListener("pointercancel", soltar);
        btn.addEventListener("click", function () {
            if (btn._sinClic) { btn._sinClic = false; return; }
            poner(!oscuro, true);
        });
        btn.addEventListener("pointerenter", function () { encima = true; if (oscuro) despertar(); });
        btn.addEventListener("pointerleave", function () { encima = false; });
        btn.addEventListener("keydown", function (e) {
            if (e.key === "ArrowLeft") { e.preventDefault(); if (oscuro) poner(false, true); }
            else if (e.key === "ArrowRight") { e.preventDefault(); if (!oscuro) poner(true, true); }
        });

        /* otra pestana cambio el modo */
        window.addEventListener("storage", function (e) {
            if (e.key !== LLAVE || !e.newValue) return;
            var m = e.newValue === "light" ? "light" : "dark";
            if (m !== modoActual()) atributos(m);
            oscuro = m === "dark"; marcar(); posicionar(true);
        });

        if (medir()) { btn.classList.add("is-lista"); dibujar(); }
        if (typeof ResizeObserver === "function") {
            var espera = null;
            new ResizeObserver(function () {
                window.clearTimeout(espera);
                espera = window.setTimeout(function () { if (medir()) { btn.classList.add("is-lista"); dibujar(); } }, 80);
            }).observe(btn);
        }
        window.setTimeout(function () { if (!W && medir()) { btn.classList.add("is-lista"); dibujar(); } }, 400);
    }

    function iniciar() {
        var guardado = leer();
        if (guardado === "light" || guardado === "dark") { if (guardado !== modoActual()) atributos(guardado); }
        else if (!html.hasAttribute("data-theme")) { html.setAttribute("data-theme", "dark"); }

        var btn = document.querySelector("[data-tema-toggle]");
        if (!btn) {
            btn = document.createElement("button");
            btn.type = "button";
            btn.className = "d777-modo";
            btn.setAttribute("data-tema-toggle", "");
            var host = document.querySelector(".nav-actions");
            if (host) host.insertBefore(btn, host.firstChild);
            else { btn.classList.add("d777-modo--flota"); document.body.appendChild(btn); }
        }
        if (!(typeof window.d777TemaPixel === "function" && window.d777TemaPixel(btn))) Interruptor(btn);
    }
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar); else iniciar();

    window.d777Tema = { modo: modoActual, poner: function (m) { cambiar(m === "light" ? "light" : "dark", document.querySelector("[data-tema-toggle]")); } };
})();
