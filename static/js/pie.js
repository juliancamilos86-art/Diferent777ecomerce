/* Diferent 777 - v26: pie de pagina nocturno.
 * Escena original dibujada en un canvas: cielo con estrellas que titilan, luna con la fase real
 * de hoy, nubes que avanzan en dos capas, un velo de estrellas que ondea, palomas que vuelan y
 * polvo de estrellas. Se pausa cuando el pie no esta en pantalla y respeta "reducir movimiento".
 * Si existe static/img/arte-pie.(jpg|webp|png) el pie usa esa imagen y solo anima las estrellas. */
(function () {
    'use strict';

    var pie = document.querySelector('[data-pie]');
    if (!pie) return;
    var cv = pie.querySelector('.pie-noche__cielo');
    var arte = pie.querySelector('[data-pie-arte]');
    var reduce = false;
    try { reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { reduce = false; }

    var PI = Math.PI, TAU = Math.PI * 2;

    /* ---------------- Luna de hoy ---------------- */
    var SINODICO = 29.530588853;
    function faseLunar(fecha) {
        var dias = (fecha.getTime() - Date.UTC(2000, 0, 6, 18, 14)) / 86400000;
        var f = (dias / SINODICO) % 1;
        return f < 0 ? f + 1 : f;
    }
    var fase = faseLunar(new Date());
    var luz = (1 - Math.cos(TAU * fase)) / 2;

    function nombreFase(f) {
        if (f < 0.03 || f >= 0.97) return 'Luna nueva';
        if (f < 0.22) return 'Luna creciente';
        if (f < 0.28) return 'Cuarto creciente';
        if (f < 0.47) return 'Gibosa creciente';
        if (f < 0.53) return 'Luna llena';
        if (f < 0.72) return 'Gibosa menguante';
        if (f < 0.78) return 'Cuarto menguante';
        return 'Luna menguante';
    }
    function enDias(d) {
        var n = Math.round(d);
        if (n <= 0) return 'esta noche';
        return 'en ' + n + (n === 1 ? ' d\u00eda' : ' d\u00edas');
    }

    function dibujarLuna(c, x, y, r, f, giro) {
        var k = Math.cos(TAU * f);
        c.save();
        c.translate(x, y);
        c.rotate(giro);
        c.beginPath();
        c.arc(0, 0, r, 0, TAU);
        c.fillStyle = 'rgba(34, 38, 62, .55)';
        c.fill();
        if (luz > 0.015) {
            c.beginPath();
            if (f < 0.5) {
                c.arc(0, 0, r, -PI / 2, PI / 2, false);
                c.ellipse(0, 0, Math.abs(k) * r, r, 0, PI / 2, -PI / 2, k > 0);
            } else {
                c.arc(0, 0, r, PI / 2, -PI / 2, false);
                c.ellipse(0, 0, Math.abs(k) * r, r, 0, -PI / 2, PI / 2, k > 0);
            }
            c.closePath();
            var g = c.createRadialGradient(-r * 0.25, -r * 0.3, r * 0.1, 0, 0, r);
            g.addColorStop(0, '#fbf7ea');
            g.addColorStop(1, '#d9dbe8');
            c.fillStyle = g;
            c.shadowColor = 'rgba(225, 230, 255, .75)';
            c.shadowBlur = r * 0.9;
            c.fill();
            c.shadowBlur = 0;
            c.save();
            c.clip();
            c.fillStyle = 'rgba(150, 150, 175, .18)';
            [[-0.3, -0.2, 0.28], [0.25, 0.15, 0.22], [-0.05, 0.42, 0.18], [0.38, -0.35, 0.14]].forEach(function (m) {
                c.beginPath(); c.arc(m[0] * r, m[1] * r, m[2] * r, 0, TAU); c.fill();
            });
            c.restore();
        }
        c.restore();
    }

    (function textoLuna() {
        var el = pie.querySelector('[data-luna]');
        if (!el) return;
        var porc = Math.round(luz * 100);
        var falta = fase < 0.5 ? 'llena ' + enDias((0.5 - fase) * SINODICO) : 'nueva ' + enDias((1 - fase) * SINODICO);
        var ico = document.createElement('canvas');
        ico.className = 'pie-noche__luna-ico';
        ico.width = 28; ico.height = 28;
        ico.setAttribute('aria-hidden', 'true');
        var ic = ico.getContext && ico.getContext('2d');
        if (ic) dibujarLuna(ic, 14, 14, 11, fase, 0);
        el.textContent = '';
        el.appendChild(ico);
        el.appendChild(document.createTextNode(nombreFase(fase) + ', ' + porc + '% iluminada \u00b7 luna ' + falta));
    })();

    var ctx = cv && cv.getContext ? cv.getContext('2d') : null;
    if (!ctx || !arte) return;
    var modoImagen = !!arte.getAttribute('data-imagen');

    /* ---------------- utilidades ---------------- */
    function azar(semilla) {
        var s = semilla >>> 0;
        return function () {
            s = (s + 0x6D2B79F5) >>> 0;
            var t = s;
            t = Math.imul(t ^ (t >>> 15), t | 1);
            t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
            return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
        };
    }
    function lienzo(w, h) {
        var c = document.createElement('canvas');
        c.width = Math.max(1, Math.round(w));
        c.height = Math.max(1, Math.round(h));
        return c;
    }
    function mezcla(a, b, t) { return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]; }

    /* ---------------- nubes (ruido fractal, se generan una sola vez) ---------------- */
    function ruido(semilla) {
        var r = azar(semilla), p = new Uint8Array(512), val = new Float32Array(256), i;
        for (i = 0; i < 256; i++) { p[i] = i; val[i] = r(); }
        for (i = 255; i > 0; i--) { var j = Math.floor(r() * (i + 1)), t = p[i]; p[i] = p[j]; p[j] = t; }
        for (i = 0; i < 256; i++) p[i + 256] = p[i];
        function h(x, y) { return val[p[p[x & 255] + (y & 255)]]; }
        return function (x, y, per) {
            var xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi;
            var x0 = ((xi % per) + per) % per, x1 = (x0 + 1) % per;
            var u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
            var a = h(x0, yi), b = h(x1, yi), c = h(x0, yi + 1), d = h(x1, yi + 1);
            return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
        };
    }
    function suave(a, b, x) { var t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); }
    function capaNubes(tw, th, semilla, o) {
        var n = ruido(semilla), d = new Float32Array(tw * th), x, y, k;
        for (y = 0; y < th; y++) {
            var Y = y / tw * o.celdas + 17.3, perfil = (y / th - o.alto) * o.caida;
            for (x = 0; x < tw; x++) {
                var X = x / tw * o.celdas, s = 0, amp = 0.5, f = 1, tot = 0;
                for (k = 0; k < 5; k++) { s += amp * n(X * f, Y * f, o.celdas * f); tot += amp; amp *= 0.48; f *= 2; }
                d[y * tw + x] = s / tot + perfil;
            }
        }
        var c = lienzo(tw, th), g = c.getContext('2d'), img = g.createImageData(tw, th), px = img.data;
        var cl = o.claro, cm = o.medio, co = o.oscuro;
        for (y = 0; y < th; y++) {
            for (x = 0; x < tw; x++) {
                var i = y * tw + x, v = d[i];
                var alfa = suave(o.umbral, o.umbral + 0.16, v);
                if (alfa <= 0) { px[i * 4 + 3] = 0; continue; }
                var arriba = y > 3 ? d[i - 3 * tw] : v - 0.05;
                var tope = Math.max(0, Math.min(1, (v - arriba) * 11));
                var orilla = 1 - suave(o.umbral + 0.02, o.umbral + 0.34, v);
                var luz = Math.max(0, Math.min(1, 0.12 + tope * 0.75 + orilla * 0.5));
                var hondo = suave(0.35, 1, y / th) * 0.55;
                var r1, g1, b1;
                if (luz < 0.5) { var t1 = luz * 2; r1 = co[0] + (cm[0] - co[0]) * t1; g1 = co[1] + (cm[1] - co[1]) * t1; b1 = co[2] + (cm[2] - co[2]) * t1; }
                else { var t2 = (luz - 0.5) * 2; r1 = cm[0] + (cl[0] - cm[0]) * t2; g1 = cm[1] + (cl[1] - cm[1]) * t2; b1 = cm[2] + (cl[2] - cm[2]) * t2; }
                px[i * 4] = r1 * (1 - hondo); px[i * 4 + 1] = g1 * (1 - hondo); px[i * 4 + 2] = b1 * (1 - hondo);
                px[i * 4 + 3] = alfa * 255;
            }
        }
        g.putImageData(img, 0, 0);
        var sv = lienzo(tw, th), sg = sv.getContext('2d');
        try { sg.filter = 'blur(0.7px)'; } catch (e) { /* sin filtro */ }
        sg.drawImage(c, 0, 0);
        return sv;
    }

    /* ---------------- paloma (vista lateral, aleteo en profundidad) ---------------- */
    var ALA = [[0, -0.06], [0.06, -0.14], [0.22, -0.19], [0.42, -0.19], [0.62, -0.15], [0.82, -0.09], [0.97, -0.03], [1, 0.01],
        [0.93, 0.06], [0.84, 0.08], [0.76, 0.14], [0.66, 0.16], [0.57, 0.22], [0.46, 0.23], [0.36, 0.28], [0.24, 0.27], [0.12, 0.26], [0.03, 0.18], [0, 0.08]];
    function ala(c, rx, ry, L, fy, sw, colA, colB, plumas) {
        function P(p) { return [rx + L * (p[1] * 1.3 + p[0] * sw), ry - L * p[0] * fy]; }
        var tip = P([1, 0]);
        var g = c.createLinearGradient(rx, ry, tip[0], tip[1]);
        g.addColorStop(0, colA);
        g.addColorStop(1, colB);
        c.fillStyle = g;
        c.beginPath();
        var a = P(ALA[0]);
        c.moveTo(a[0], a[1]);
        for (var i = 1; i < ALA.length; i++) {
            var q = P(ALA[i - 1]), p = P(ALA[i]);
            if (i <= 7) c.lineTo(p[0], p[1]);
            else c.quadraticCurveTo(q[0] + (p[0] - q[0]) * 0.5 + (p[1] - q[1]) * 0.35 * Math.sign(fy || 1), q[1] + (p[1] - q[1]) * 0.5 - (p[0] - q[0]) * 0.35 * Math.sign(fy || 1), p[0], p[1]);
        }
        c.closePath();
        c.fill();
        if (plumas) {
            c.strokeStyle = 'rgba(110, 116, 140, .22)';
            c.lineWidth = Math.max(0.5, L * 0.01);
            for (var f = 9; f < ALA.length - 2; f += 2) {
                var e = P(ALA[f]), m = P([ALA[f][0] * 0.92, ALA[f][1] * 0.25]);
                c.beginPath(); c.moveTo(m[0], m[1]); c.lineTo(e[0], e[1]); c.stroke();
            }
        }
    }
    function paloma(c, x, y, s, fase, alfa) {
        var sn = Math.sin(fase + 0.4 * Math.sin(fase));
        var beta = 0.3 + 1.0 * sn;
        var fy = Math.sin(beta), sw = 0.16 + 0.1 * Math.cos(fase);
        c.save();
        c.globalAlpha = alfa;
        c.translate(x, y - sn * s * 0.05);
        c.rotate(-0.1);
        c.shadowColor = 'rgba(205, 215, 255, .3)';
        c.shadowBlur = s * 0.2;
        // ala lejana
        ala(c, -0.04 * s, -0.12 * s, s * 1.08, fy * 0.88 + 0.06, sw + 0.03, '#aab0c4', '#7f879e', false);
        // cola en abanico
    c.fillStyle = '#d6d9e4';
    c.beginPath();
    c.moveTo(s * 0.24, -s * 0.06);
    c.quadraticCurveTo(s * 0.5, -s * 0.1, s * 0.76, -s * 0.15);
    c.quadraticCurveTo(s * 0.8, -s * 0.09, s * 0.77, -s * 0.05);
    c.quadraticCurveTo(s * 0.82, s * 0.0, s * 0.78, s * 0.05);
    c.quadraticCurveTo(s * 0.82, s * 0.1, s * 0.76, s * 0.14);
    c.quadraticCurveTo(s * 0.5, s * 0.11, s * 0.24, s * 0.08);
    c.closePath();
    c.fill();
    c.strokeStyle = 'rgba(120, 126, 150, .25)';
    c.lineWidth = Math.max(0.5, s * 0.008);
    [-0.08, -0.02, 0.04, 0.1].forEach(function (k) { c.beginPath(); c.moveTo(s * 0.4, k * s * 0.5); c.lineTo(s * 0.76, k * s); c.stroke(); });
    // cuerpo
        var cg = c.createLinearGradient(0, -s * 0.2, 0, s * 0.18);
        cg.addColorStop(0, '#fbfbfe');
        cg.addColorStop(1, '#aeb3c4');
        c.fillStyle = cg;
        c.beginPath();
        c.moveTo(-s * 0.6, -s * 0.11);
        c.bezierCurveTo(-s * 0.56, -s * 0.22, -s * 0.42, -s * 0.24, -s * 0.36, -s * 0.15);
        c.bezierCurveTo(-s * 0.2, -s * 0.13, s * 0.1, -s * 0.13, s * 0.32, -s * 0.06);
        c.bezierCurveTo(s * 0.36, -s * 0.02, s * 0.36, s * 0.06, s * 0.3, s * 0.08);
        c.bezierCurveTo(s * 0.08, s * 0.19, -s * 0.24, s * 0.17, -s * 0.4, s * 0.05);
        c.bezierCurveTo(-s * 0.48, -s * 0.01, -s * 0.54, -s * 0.06, -s * 0.6, -s * 0.11);
        c.closePath();
        c.fill();
        c.shadowBlur = 0;
        // pico y ojo
        c.fillStyle = '#c7a796';
        c.beginPath();
        c.moveTo(-s * 0.585, -s * 0.135);
        c.lineTo(-s * 0.68, -s * 0.1);
        c.lineTo(-s * 0.58, -s * 0.085);
        c.closePath();
        c.fill();
        c.fillStyle = '#16161f';
        c.beginPath();
        c.arc(-s * 0.5, -s * 0.15, s * 0.016, 0, TAU);
        c.fill();
        // ala cercana
        c.shadowBlur = s * 0.18;
        ala(c, -0.12 * s, -0.1 * s, s * 1.12, fy, sw, fy < 0 ? '#e9ecf3' : '#ffffff', fy < 0 ? '#b4bacb' : '#cdd2df', true);
        c.restore();
    }

    /* ---------------- escena ---------------- */
    var W = 1, H = 1, dpr = 1, ay = 0, ah = 1, movil = false;
    var fondo = null, velo = null, vctx = null, veloSuave = null, vsctx = null;
    var nubesAtras = null, nubesFrente = null;
    var titilan = [], estrellasVelo = [], polvo = [], palomas = [];
    var NU = 120, NV = 8, malla = null;
    var lunaX = 0, lunaY = 0, lunaR = 10, lunaSprite = null;
    var mx = 0, mxS = 0;

    function construirFondo() {
        fondo = lienzo(W * dpr, H * dpr);
        var g = fondo.getContext('2d');
        g.setTransform(dpr, 0, 0, dpr, 0, 0);
        g.fillStyle = '#030306';
        if (modoImagen) {
            // la pintura propia se ve a traves del lienzo; solo se oscurece la parte de arriba
            g.fillRect(0, 0, W, ay);
            var tapa = g.createLinearGradient(0, ay, 0, ay + ah * 0.35);
            tapa.addColorStop(0, 'rgba(3, 3, 6, 1)');
            tapa.addColorStop(1, 'rgba(3, 3, 6, 0)');
            g.fillStyle = tapa;
            g.fillRect(0, ay, W, ah * 0.35);
        } else {
            g.fillRect(0, 0, W, H);
        }
        if (!modoImagen) {
            var cielo = g.createLinearGradient(0, ay - ah * 0.15, 0, H);
            cielo.addColorStop(0, 'rgba(10, 12, 30, 0)');
            cielo.addColorStop(0.45, 'rgba(12, 14, 34, 1)');
            cielo.addColorStop(1, 'rgba(14, 15, 30, 1)');
            g.fillStyle = cielo;
            g.fillRect(0, ay - ah * 0.15, W, H);
            var neb = g.createRadialGradient(W * 0.5, ay + ah * 0.4, 0, W * 0.5, ay + ah * 0.4, W * 0.5);
            neb.addColorStop(0, 'rgba(92, 64, 180, .16)');
            neb.addColorStop(1, 'rgba(92, 64, 180, 0)');
            g.fillStyle = neb;
            g.fillRect(0, 0, W, H);
            var neb2 = g.createRadialGradient(W * 0.12, ay + ah * 0.75, 0, W * 0.12, ay + ah * 0.75, W * 0.35);
            neb2.addColorStop(0, 'rgba(255, 46, 99, .07)');
            neb2.addColorStop(1, 'rgba(255, 46, 99, 0)');
            g.fillStyle = neb2;
            g.fillRect(0, 0, W, H);
            var halo = g.createRadialGradient(lunaX, lunaY, 0, lunaX, lunaY, lunaR * 9);
            halo.addColorStop(0, 'rgba(210, 220, 255, ' + (0.05 + luz * 0.12).toFixed(3) + ')');
            halo.addColorStop(1, 'rgba(210, 220, 255, 0)');
            g.fillStyle = halo;
            g.fillRect(lunaX - lunaR * 9, lunaY - lunaR * 9, lunaR * 18, lunaR * 18);
        }
        // estrellas fijas
        var r = azar(777), n = Math.round(Math.min(900, (W * H) / (movil ? 1500 : 2300)));
        for (var i = 0; i < n; i++) {
            var x = r() * W, y = r() * H;
            var enArte = y > ay;
            var a = (enArte ? 0.25 : 0.12) + r() * (enArte ? 0.55 : 0.35);
            g.globalAlpha = a;
            g.fillStyle = r() < 0.12 ? '#f3d9a8' : '#ffffff';
            g.beginPath();
            g.arc(x, y, 0.3 + r() * (enArte ? 0.8 : 0.55), 0, TAU);
            g.fill();
        }
        g.globalAlpha = 1;
    }

    function construir() {
        var rr = azar(2026);
        titilan = [];
        var n = movil ? 70 : 140;
        for (var i = 0; i < n; i++) {
            var y = rr() * H;
            titilan.push({ x: rr() * W, y: y, r: 0.6 + rr() * 1.3, f: 0.4 + rr() * 1.6, o: rr() * TAU, a: (y > ay ? 0.5 : 0.25) + rr() * 0.5, c: rr() < 0.2 ? '#f3d9a8' : '#ffffff' });
        }
        if (modoImagen) return;
        NU = movil ? 90 : 140; NV = 8;
        malla = new Float32Array((NU + 1) * (NV + 1) * 2);
        estrellasVelo = [];
        var m = movil ? 90 : 190;
        for (var j = 0; j < m; j++) estrellasVelo.push({ u: 0.06 + rr() * 0.9, v: rr() * 2 - 1, r: 0.5 + rr() * 1.5, f: 0.5 + rr() * 2, o: rr() * TAU, oro: rr() < 0.55 });
        palomas = [];
        var cuantas = movil ? 3 : 4;
        for (var p = 0; p < cuantas; p++) {
            palomas.push({ x: 0.82 + rr() * 0.2, y: 0.12 + p * (movil ? 0.22 : 0.16) + rr() * 0.06, s: (movil ? 0.14 : 0.12) + rr() * 0.05, f: TAU * (1.05 + rr() * 0.35), o: rr() * TAU, vel: 0.006 + rr() * 0.006, d: rr() * TAU });
        }
        polvo = [];
        if (!nubesAtras) {
            nubesAtras = capaNubes(movil ? 420 : 640, movil ? 140 : 200, 11, { celdas: 8, alto: 0.42, caida: 0.95, umbral: 0.5, claro: [150, 156, 196], medio: [62, 66, 100], oscuro: [24, 25, 44] });
            nubesFrente = capaNubes(movil ? 420 : 640, movil ? 150 : 220, 29, { celdas: 5, alto: 0.46, caida: 1.05, umbral: 0.5, claro: [176, 180, 214], medio: [54, 55, 84], oscuro: [10, 10, 20] });
        }
        lunaSprite = lienzo(lunaR * 4 * dpr, lunaR * 4 * dpr);
        var ls = lunaSprite.getContext('2d');
        ls.setTransform(dpr, 0, 0, dpr, 0, 0);
        dibujarLuna(ls, lunaR * 2, lunaR * 2, lunaR, fase, -0.45);
    }

    function medir() {
        var r = pie.getBoundingClientRect();
        W = Math.max(1, Math.round(r.width));
        H = Math.max(1, Math.round(r.height));
        movil = W < 760;
        dpr = Math.min(window.devicePixelRatio || 1, movil ? 1.5 : 1.25);
        ay = arte.offsetTop;
        ah = Math.max(1, arte.offsetHeight);
        cv.width = Math.round(W * dpr);
        cv.height = Math.round(H * dpr);
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        lunaR = Math.max(9, Math.min(34, ah * 0.055));
        lunaX = W * (movil ? 0.28 : 0.4);
        lunaY = ay + ah * 0.62;
        if (!modoImagen) {
            velo = lienzo(W * dpr * 0.34, ah * dpr * 0.34);
            vctx = velo.getContext('2d');
            vctx.setTransform(dpr * 0.34, 0, 0, dpr * 0.34, 0, 0);
            veloSuave = lienzo(W * dpr * 0.34, ah * dpr * 0.34);
            vsctx = veloSuave.getContext('2d');
            try { vsctx.filter = 'blur(1.2px)'; } catch (e) { /* sin filtro */ }
        }
        construir();
        construirFondo();
        pintar(ultimo || 0);
    }

    /* velo: curva que sube desde la izquierda, hace una cresta y cae en una cola hacia la derecha */
    var CTRL = [[-0.08, 0.86], [0.05, 0.7], [0.18, 0.48], [0.32, 0.32], [0.46, 0.36], [0.6, 0.5], [0.74, 0.46], [0.88, 0.34], [1.06, 0.28]];
    function espina(t, out) {
        var P = CTRL.map(function (c, i) {
            return [c[0] * W + Math.sin(t * 0.21 + i * 1.3) * W * 0.008 - mxS * 10, ay + (c[1] + Math.sin(t * 0.33 + i * 0.9) * 0.035) * ah];
        });
        var seg = P.length - 1;
        for (var i = 0; i <= NU; i++) {
            var u = i / NU, s = u * seg, k = Math.min(seg - 1, Math.floor(s)), tt = s - k;
            var p0 = P[Math.max(0, k - 1)], p1 = P[k], p2 = P[k + 1], p3 = P[Math.min(seg, k + 2)];
            var t2 = tt * tt, t3 = t2 * tt;
            out[i * 2] = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * tt + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3);
            out[i * 2 + 1] = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * tt + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3);
        }
    }
    var esp = new Float32Array(1024);
    function disp(u, v, t) {
        var a1 = ah * 0.05, a2 = ah * 0.018;
        return a1 * Math.sin(TAU * 1.5 * u - t * 0.85 + v * 1.2) * (0.3 + 0.7 * Math.sin(PI * u)) + a2 * Math.sin(TAU * 4.1 * u + t * 1.25 + v * 2.4);
    }
    function ancho(u, t) { return ah * (0.03 + 0.155 * Math.pow(Math.sin(PI * Math.min(1, u * 1.05)), 0.8)) * (1 + 0.12 * Math.sin(t * 0.5 + u * 5)); }

    var C_SOMBRA = [10, 12, 30], C_MEDIO = [34, 38, 80], C_LUZ = [92, 98, 160], C_BRILLO = [150, 156, 214], C_VIOLETA = [78, 54, 160];
    function tono(br, u) {
        var c = br < 0.5 ? mezcla(C_SOMBRA, C_MEDIO, br * 2) : (br < 0.85 ? mezcla(C_MEDIO, C_LUZ, (br - 0.5) / 0.35) : mezcla(C_LUZ, C_BRILLO, (br - 0.85) / 0.15));
        return mezcla(c, C_VIOLETA, 0.22 * Math.sin(PI * u));
    }
    function css(c) { return 'rgb(' + (c[0] | 0) + ',' + (c[1] | 0) + ',' + (c[2] | 0) + ')'; }
    function brillo(u, v, t) {
        var du = 0.004;
        var pend = (disp(u + du, v, t) - disp(u - du, v, t)) / (2 * du) / (ah * 0.05 * TAU * 1.5) * 0.85;
        var b = Math.max(0, Math.min(1, 0.45 + 0.6 * pend));
        return b * b * (3 - 2 * b);
    }
    function pintarVelo(t) {
        espina(t, esp);
        var i, j, idx;
        for (i = 0; i <= NU; i++) {
            var u = i / NU;
            var x = esp[i * 2], y = esp[i * 2 + 1];
            var a = esp[Math.min(NU, i + 1) * 2] - esp[Math.max(0, i - 1) * 2];
            var b = esp[Math.min(NU, i + 1) * 2 + 1] - esp[Math.max(0, i - 1) * 2 + 1];
            var l = Math.sqrt(a * a + b * b) || 1;
            var nx = -b / l, ny = a / l;
            var w = ancho(u, t);
            for (j = 0; j <= NV; j++) {
                var v = j / NV * 2 - 1;
                var d = w * v + disp(u, v, t);
                idx = (i * (NV + 1) + j) * 2;
                malla[idx] = x + nx * d;
                malla[idx + 1] = y + ny * d - ay;
            }
        }
        vctx.clearRect(0, 0, W, ah);
        vctx.lineWidth = 1.2;
        vctx.lineJoin = 'round';
        for (i = 0; i < NU; i++) {
            var u0 = (i + 0.5) / NU;
            var p0 = (i * (NV + 1)) * 2, p1 = ((i + 1) * (NV + 1)) * 2, q0 = (i * (NV + 1) + NV) * 2, q1 = ((i + 1) * (NV + 1) + NV) * 2;
            var g = vctx.createLinearGradient((malla[p0] + malla[p1]) / 2, (malla[p0 + 1] + malla[p1 + 1]) / 2, (malla[q0] + malla[q1]) / 2, (malla[q0 + 1] + malla[q1 + 1]) / 2);
            for (var e = 0; e <= 4; e++) {
                var vv = e / 2 - 1;
                var c = tono(brillo(u0, vv, t), u0);
                if (e === 0 || e === 4) c = mezcla(c, C_BRILLO, 0.35);
                g.addColorStop(e / 4, css(c));
            }
            vctx.fillStyle = g;
            vctx.strokeStyle = g;
            vctx.beginPath();
            for (j = 0; j <= NV; j++) { idx = (i * (NV + 1) + j) * 2; if (j === 0) vctx.moveTo(malla[idx], malla[idx + 1]); else vctx.lineTo(malla[idx], malla[idx + 1]); }
            for (j = NV; j >= 0; j--) { idx = ((i + 1) * (NV + 1) + j) * 2; vctx.lineTo(malla[idx], malla[idx + 1]); }
            vctx.closePath();
            vctx.fill();
            vctx.stroke();
        }
        // la cola se deshace en estrellas
        vctx.globalCompositeOperation = 'destination-out';
        var fx = vctx.createLinearGradient(W * 0.74, 0, W * 1.0, 0);
        fx.addColorStop(0, 'rgba(0,0,0,0)');
        fx.addColorStop(1, 'rgba(0,0,0,1)');
        vctx.fillStyle = fx;
        vctx.fillRect(W * 0.74, 0, W * 0.3, ah);
        vctx.globalCompositeOperation = 'source-over';

        vsctx.clearRect(0, 0, veloSuave.width, veloSuave.height);
        vsctx.drawImage(velo, 0, 0);
        ctx.globalAlpha = 0.5;
        ctx.drawImage(veloSuave, 0, ay, W, ah);
        ctx.globalCompositeOperation = 'lighter';
        ctx.globalAlpha = 0.16;
        ctx.drawImage(veloSuave, 0, ay, W, ah);
        ctx.globalCompositeOperation = 'source-over';
        // dobladillos nitidos que se apagan hacia la cola
        var dob = ctx.createLinearGradient(0, 0, W, 0);
        dob.addColorStop(0, 'rgba(196, 202, 248, .38)');
        dob.addColorStop(0.7, 'rgba(196, 202, 248, .3)');
        dob.addColorStop(0.95, 'rgba(196, 202, 248, 0)');
        ctx.strokeStyle = dob;
        ctx.lineWidth = 0.9;
        [0, NV].forEach(function (jj) {
            ctx.beginPath();
            for (var ii = 0; ii <= NU; ii++) {
                var k = (ii * (NV + 1) + jj) * 2;
                if (ii === 0) ctx.moveTo(malla[k], malla[k + 1] + ay); else ctx.lineTo(malla[k], malla[k + 1] + ay);
            }
            ctx.stroke();
        });
        ctx.globalAlpha = 1;
    }

    function puntoVelo(u, v) {
        var fi = u * NU, i = Math.min(NU - 1, Math.floor(fi)), tu = fi - i;
        var fj = (v + 1) / 2 * NV, j = Math.min(NV - 1, Math.floor(fj)), tv = fj - j;
        var a = (i * (NV + 1) + j) * 2, b = ((i + 1) * (NV + 1) + j) * 2, c = (i * (NV + 1) + j + 1) * 2, d = ((i + 1) * (NV + 1) + j + 1) * 2;
        var x = (malla[a] * (1 - tu) + malla[b] * tu) * (1 - tv) + (malla[c] * (1 - tu) + malla[d] * tu) * tv;
        var y = (malla[a + 1] * (1 - tu) + malla[b + 1] * tu) * (1 - tv) + (malla[c + 1] * (1 - tu) + malla[d + 1] * tu) * tv;
        return [x, y + ay];
    }
    function estrella5(c, x, y, r) {
        c.beginPath();
        for (var k = 0; k < 10; k++) {
            var rad = k % 2 ? r * 0.42 : r, an = -PI / 2 + k * PI / 5;
            if (k === 0) c.moveTo(x + Math.cos(an) * rad, y + Math.sin(an) * rad);
            else c.lineTo(x + Math.cos(an) * rad, y + Math.sin(an) * rad);
        }
        c.closePath();
        c.fill();
    }
    function pintarEstrellasVelo(t) {
        for (var i = 0; i < estrellasVelo.length; i++) {
            var e = estrellasVelo[i];
            var p = puntoVelo(e.u, e.v * 0.92);
            var tw = reduce ? 0.85 : 0.55 + 0.45 * Math.sin(t * e.f + e.o);
            var fin = e.u > 0.78 ? Math.max(0, 1 - (e.u - 0.78) / 0.2) : 1;
            ctx.globalAlpha = tw * fin * 0.95;
            ctx.fillStyle = e.oro ? '#f0cf8c' : '#e9ecff';
            if (e.r > 1.25) estrella5(ctx, p[0], p[1], e.r * 1.8);
            else { ctx.beginPath(); ctx.arc(p[0], p[1], e.r * 0.7, 0, TAU); ctx.fill(); }
        }
        ctx.globalAlpha = 1;
    }
    function pintarPolvo(t, dt) {
        if (!reduce && polvo.length < (movil ? 40 : 90) && Math.random() < 0.6) {
            var u = 0.72 + Math.random() * 0.24, p = puntoVelo(u, Math.random() * 2 - 1);
            polvo.push({ x: p[0], y: p[1], vx: 6 + Math.random() * 14, vy: -3 - Math.random() * 8, vida: 1, dur: 2.5 + Math.random() * 3.5, r: 0.5 + Math.random() * 1.2, oro: Math.random() < 0.5 });
        }
        for (var i = polvo.length - 1; i >= 0; i--) {
            var q = polvo[i];
            q.x += q.vx * dt; q.y += q.vy * dt; q.vida -= dt / q.dur;
            if (q.vida <= 0) { polvo.splice(i, 1); continue; }
            ctx.globalAlpha = Math.min(1, q.vida * 1.4) * (0.5 + 0.5 * Math.sin(t * 6 + i));
            ctx.fillStyle = q.oro ? '#f0cf8c' : '#ffffff';
            ctx.beginPath(); ctx.arc(q.x, q.y, q.r, 0, TAU); ctx.fill();
        }
        ctx.globalAlpha = 1;
    }
    function pintarNubes(capa, t, y0, alto, vel, par) {
        var esc = alto / capa.height, tw = capa.width * esc;
        var off = -((t * vel + par) % tw + tw) % tw;
        for (var x = off; x < W; x += tw) ctx.drawImage(capa, x, y0, tw, alto);
    }
    function pintarPalomas(t) {
        for (var i = 0; i < palomas.length; i++) {
            var p = palomas[i];
            var vuelta = ((t * p.vel + p.d) % 1 + 1) % 1;
            var x = W * ((movil ? 1.02 : 1.12) - vuelta * (movil ? 0.6 : 0.5)) + Math.sin(t * 0.13 + p.o) * W * 0.02 - mxS * 18;
            var y = ay + (p.y + Math.sin(t * 0.21 + p.o) * 0.035) * ah;
            var alfa = Math.min(1, vuelta / 0.12, (1 - vuelta) / 0.18);
            if (alfa <= 0) continue;
            paloma(ctx, x, y, p.s * ah, reduce ? 1.2 : t * p.f + p.o, alfa);
        }
    }

    var ultimo = 0, visible = false, raf = 0, tAnt = 0;
    function pintar(ms) {
        var t = ms / 1000;
        var dt = tAnt ? Math.min(0.05, t - tAnt) : 0.016;
        tAnt = t;
        mxS += (mx - mxS) * 0.05;
        if (modoImagen) ctx.clearRect(0, 0, W, H);
        ctx.drawImage(fondo, 0, 0, W, H);
        for (var i = 0; i < titilan.length; i++) {
            var s = titilan[i];
            var tw = reduce ? 0.7 : 0.5 + 0.5 * Math.sin(t * s.f + s.o);
            ctx.globalAlpha = s.a * tw;
            ctx.fillStyle = s.c;
            ctx.beginPath(); ctx.arc(s.x, s.y, s.r * (0.6 + 0.4 * tw), 0, TAU); ctx.fill();
            if (s.r > 1.5 && tw > 0.8) { ctx.fillRect(s.x - s.r * 3, s.y - 0.35, s.r * 6, 0.7); ctx.fillRect(s.x - 0.35, s.y - s.r * 3, 0.7, s.r * 6); }
        }
        ctx.globalAlpha = 1;
        if (modoImagen) return;
        pintarNubes(nubesAtras, t, ay + ah * 0.36, ah * 0.52, 5, mxS * 6);
        if (luz > 0.015) {
            ctx.globalCompositeOperation = 'lighter';
            var plata = ctx.createRadialGradient(lunaX, lunaY, lunaR, lunaX, lunaY, lunaR * 14);
            plata.addColorStop(0, 'rgba(150, 160, 210, ' + (0.08 + luz * 0.1).toFixed(3) + ')');
            plata.addColorStop(1, 'rgba(150, 160, 210, 0)');
            ctx.fillStyle = plata;
            ctx.fillRect(lunaX - lunaR * 14, lunaY - lunaR * 14, lunaR * 28, lunaR * 28);
            ctx.globalCompositeOperation = 'source-over';
        }
        ctx.drawImage(lunaSprite, lunaX - lunaR * 2 - mxS * 4, lunaY - lunaR * 2, lunaR * 4, lunaR * 4);
        pintarVelo(t);
        pintarEstrellasVelo(t);
        pintarPolvo(t, dt);
        pintarNubes(nubesFrente, t, ay + ah * 0.6, ah * 0.46, 11, mxS * 14);
        pintarPalomas(t);
        // bruma al pie
        var b = ctx.createLinearGradient(0, ay + ah * 0.8, 0, ay + ah);
        b.addColorStop(0, 'rgba(6, 6, 12, 0)');
        b.addColorStop(1, 'rgba(6, 6, 12, .75)');
        ctx.fillStyle = b;
        ctx.fillRect(0, ay + ah * 0.8, W, ah * 0.2);
    }
    function bucle(ms) {
        raf = 0;
        if (!visible) return;
        ultimo = ms;
        pintar(ms);
        raf = requestAnimationFrame(bucle);
    }

    medir();
    var rt = 0;
    window.addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(medir, 180); });
    if (window.ResizeObserver) {
        var anchoPrevio = W, altoPrevio = H;
        new ResizeObserver(function () {
            var r = pie.getBoundingClientRect();
            if (Math.abs(r.width - anchoPrevio) > 2 || Math.abs(r.height - altoPrevio) > 2) {
                anchoPrevio = r.width; altoPrevio = r.height;
                clearTimeout(rt); rt = setTimeout(medir, 180);
            }
        }).observe(pie);
    }
    pie.addEventListener('pointermove', function (e) {
        if (e.pointerType && e.pointerType !== 'mouse') return;
        var r = pie.getBoundingClientRect();
        mx = ((e.clientX - r.left) / r.width) * 2 - 1;
    });
    pie.addEventListener('pointerleave', function () { mx = 0; });

    if (reduce) { pintar(12000); return; }
    if ('IntersectionObserver' in window) {
        new IntersectionObserver(function (es) {
            visible = es[0].isIntersecting;
            if (visible && !raf) { tAnt = 0; raf = requestAnimationFrame(bucle); }
        }, { rootMargin: '120px 0px' }).observe(pie);
    } else {
        visible = true;
        raf = requestAnimationFrame(bucle);
    }
})();
