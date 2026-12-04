/* Diferent 777 - v25
 * 1) Boton de modo: el aro de enfoque solo se ve al usar el teclado.
 * 2) Paneles de la portada: luz y profundidad con el mouse, entrada escalonada.
 * 3) Pie de pagina: estrellas que titilan, estrella fugaz, fotos que se funden y parallax.
 * Todo es opcional: si algo no existe en la pagina, simplemente no hace nada. */
(function () {
    'use strict';

    var html = document.documentElement;
    var reduce = false;
    try { reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { reduce = false; }

    /* ---------- 1. Aro del boton de modo ---------- */
    document.addEventListener('pointerdown', function (e) {
        var b = e.target && e.target.closest ? e.target.closest('.d777-modo') : null;
        if (b) b.classList.add('d777-puntero');
    }, true);
    document.addEventListener('keydown', function (e) {
        var b = document.querySelector('.d777-modo.d777-puntero');
        if (b && (e.key === 'Tab' || e.key === 'Enter' || e.key === ' ' || String(e.key).indexOf('Arrow') === 0)) b.classList.remove('d777-puntero');
    }, true);

    function iniciar() {
        paneles();
        pie();
    }

    /* ---------- 2. Paneles de la portada ---------- */
    function paneles() {
        var items = [].slice.call(document.querySelectorAll('.promo-item'));
        if (!items.length) return;

        if (!reduce && 'IntersectionObserver' in window) {
            html.classList.add('d777-v25');
            var io = new IntersectionObserver(function (entradas) {
                entradas.forEach(function (en) {
                    en.target.classList.toggle('is-activa', en.isIntersecting);
                    if (en.isIntersecting) en.target.classList.add('is-vista');
                });
            }, { threshold: 0.22 });
            items.forEach(function (it) { io.observe(it); });
            // Por seguridad: si por algo no se detecta, todo se muestra igual
            setTimeout(function () { items.forEach(function (it) { it.classList.add('is-vista'); }); }, 3000);
        }

        if (reduce) return;
        items.forEach(function (it) {
            var p = it.querySelector('.promo');
            if (!p) return;
            var raf = 0, ev = null;
            function pintar() {
                raf = 0;
                if (!ev) return;
                var r = p.getBoundingClientRect();
                if (!r.width || !r.height) return;
                var x = ev.clientX - r.left, y = ev.clientY - r.top;
                p.style.setProperty('--mx', x.toFixed(1) + 'px');
                p.style.setProperty('--my', y.toFixed(1) + 'px');
                p.style.setProperty('--px', ((x / r.width) * 2 - 1).toFixed(3));
                p.style.setProperty('--py', ((y / r.height) * 2 - 1).toFixed(3));
            }
            p.addEventListener('pointermove', function (e) {
                if (e.pointerType && e.pointerType !== 'mouse') return;
                ev = e;
                p.classList.add('is-luz');
                if (!raf) raf = requestAnimationFrame(pintar);
            });
            p.addEventListener('pointerleave', function () {
                ev = null;
                p.classList.remove('is-luz');
                p.style.setProperty('--px', '0');
                p.style.setProperty('--py', '0');
            });
        });
    }

    /* ---------- 3. Pie de pagina con arte ---------- */
    function pie() {
        var arte = document.querySelector('[data-arte]');
        if (!arte) return;

        var visible = false, raf = 0, fuga = null, proxima = 0;
        var cv = arte.querySelector('canvas');
        var ctx = cv && cv.getContext ? cv.getContext('2d') : null;
        var W = 1, H = 1, estrellas = [];
        var COL = ['255,255,255', '255,150,185', '150,235,245'];

        function crear() {
            var n = Math.round(Math.min(170, Math.max(60, (W * H) / 5200)));
            estrellas = [];
            for (var i = 0; i < n; i++) {
                var azar = Math.random();
                estrellas.push({
                    x: Math.random() * W,
                    y: Math.pow(Math.random(), 0.85) * H * 0.82,
                    r: 0.35 + Math.random() * 1.1,
                    f: 0.5 + Math.random() * 1.7,
                    o: Math.random() * 6.283,
                    a: 0.35 + Math.random() * 0.65,
                    c: azar < 0.14 ? 1 : (azar < 0.26 ? 2 : 0)
                });
            }
        }
        var marca = arte.querySelector('.d777-arte__marca');
        function ajustarMarca() {
            if (!marca) return;
            var r = arte.getBoundingClientRect();
            if (!r.width) return;
            marca.style.fontSize = '100px';
            var rg = document.createRange();
            rg.selectNodeContents(marca);
            var w = rg.getBoundingClientRect().width;
            if (!w) return;
            var px = 100 * (r.width * 0.94) / w;
            marca.style.fontSize = Math.max(44, Math.min(px, r.height * 0.55)).toFixed(1) + 'px';
        }
        function medir() {
            ajustarMarca();
            if (!ctx) return;
            var r = arte.getBoundingClientRect();
            var dpr = Math.min(window.devicePixelRatio || 1, 2);
            W = Math.max(1, Math.round(r.width));
            H = Math.max(1, Math.round(r.height));
            cv.width = Math.round(W * dpr);
            cv.height = Math.round(H * dpr);
            ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
            crear();
            dibujar(performance.now());
        }
        function dibujar(t) {
            if (!ctx) return;
            ctx.clearRect(0, 0, W, H);
            var s = t / 1000;
            for (var i = 0; i < estrellas.length; i++) {
                var e = estrellas[i];
                var tw = reduce ? 1 : 0.5 + 0.5 * Math.sin(s * e.f * 1.35 + e.o);
                ctx.globalAlpha = e.a * (0.25 + 0.75 * tw);
                ctx.fillStyle = 'rgb(' + COL[e.c] + ')';
                ctx.beginPath();
                ctx.arc(e.x, e.y, e.r, 0, 6.2832);
                ctx.fill();
                if (e.r > 1.05 && tw > 0.7) {
                    ctx.globalAlpha = e.a * 0.35 * tw;
                    ctx.fillRect(e.x - e.r * 4, e.y - 0.4, e.r * 8, 0.8);
                    ctx.fillRect(e.x - 0.4, e.y - e.r * 4, 0.8, e.r * 8);
                }
            }
            // estrella fugaz de vez en cuando
            if (!reduce) {
                if (!fuga && t > proxima) {
                    fuga = { x: W * (0.45 + Math.random() * 0.5), y: H * (0.04 + Math.random() * 0.2), vx: -(W * 0.0009 + 0.5), vy: H * 0.0005 + 0.25, vida: 1 };
                    proxima = t + 7000 + Math.random() * 9000;
                }
                if (fuga) {
                    fuga.x += fuga.vx * 12; fuga.y += fuga.vy * 12; fuga.vida -= 0.02;
                    if (fuga.vida <= 0) { fuga = null; }
                    else {
                        var g = ctx.createLinearGradient(fuga.x, fuga.y, fuga.x - fuga.vx * 14, fuga.y - fuga.vy * 14);
                        g.addColorStop(0, 'rgba(255,255,255,' + (0.85 * fuga.vida) + ')');
                        g.addColorStop(1, 'rgba(255,255,255,0)');
                        ctx.globalAlpha = 1;
                        ctx.strokeStyle = g;
                        ctx.lineWidth = 1.4;
                        ctx.beginPath();
                        ctx.moveTo(fuga.x, fuga.y);
                        ctx.lineTo(fuga.x - fuga.vx * 14, fuga.y - fuga.vy * 14);
                        ctx.stroke();
                    }
                }
            }
            ctx.globalAlpha = 1;
        }
        function bucle(t) {
            raf = 0;
            if (!visible) return;
            dibujar(t);
            raf = requestAnimationFrame(bucle);
        }
        function parallax() {
            var r = arte.getBoundingClientRect();
            var vh = window.innerHeight || 800;
            var p = 1 - (r.top + r.height) / (vh + r.height);
            arte.style.setProperty('--p', Math.max(0, Math.min(1, p)).toFixed(3));
        }

        medir();
        if (document.fonts && document.fonts.ready) document.fonts.ready.then(ajustarMarca);
        var rt = 0;
        window.addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(medir, 160); });

        if ('IntersectionObserver' in window) {
            new IntersectionObserver(function (es) {
                visible = es[0].isIntersecting;
                if (visible && !reduce && !raf) raf = requestAnimationFrame(bucle);
                if (visible) parallax();
            }, { threshold: 0.02 }).observe(arte);
        } else {
            visible = true;
            if (!reduce) raf = requestAnimationFrame(bucle);
        }

        if (!reduce) {
            var pend = false;
            window.addEventListener('scroll', function () {
                if (!visible || pend) return;
                pend = true;
                requestAnimationFrame(function () { pend = false; parallax(); });
            }, { passive: true });

            var fotos = [].slice.call(arte.querySelectorAll('.d777-arte__foto'));
            if (fotos.length > 1) {
                var k = 0;
                setInterval(function () {
                    if (!visible) return;
                    fotos[k].classList.remove('is-on');
                    k = (k + 1) % fotos.length;
                    fotos[k].classList.add('is-on');
                }, 7500);
            }
        }
    }

    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', iniciar);
    else iniciar();
})();
