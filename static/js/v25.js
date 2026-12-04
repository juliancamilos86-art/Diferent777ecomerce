/* Diferent 777 - v25
 * 1) Boton de modo: el aro de enfoque solo se ve al usar el teclado.
 * 2) Paneles de la portada: luz y profundidad con el mouse, entrada escalonada.
 * (El pie de pagina animado esta en pie.js desde v26.)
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

    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', iniciar);
    else iniciar();
})();
