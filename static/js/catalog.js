/**
 * Listados de categoria: boton "Vista" (- / +) para cambiar cuantas fichas hay por fila.
 * La eleccion se recuerda en el navegador (una para escritorio y otra para celular).
 */
(function () {
    var grid = document.querySelector("[data-tile-grid]");
    var more = document.querySelector("[data-cols-more]");   // "-": mas columnas, fichas mas pequenas
    var less = document.querySelector("[data-cols-less]");   // "+": menos columnas, fichas mas grandes
    if (!grid || !more || !less) return;

    var desktop = window.matchMedia("(min-width: 992px)");
    function limits() { return desktop.matches ? { min: 2, max: 6, def: 4, key: "d777_cols_d" } : { min: 1, max: 3, def: 2, key: "d777_cols_m" }; }
    function saved(key) {
        try { var v = parseInt(localStorage.getItem(key), 10); return isNaN(v) ? null : v; } catch (e) { return null; }
    }
    function current() { return parseInt(grid.dataset.cols, 10) || limits().def; }

    function apply(n, persist) {
        var l = limits();
        n = Math.min(l.max, Math.max(l.min, n));
        grid.dataset.cols = String(n);
        grid.style.setProperty("--cols", String(n));
        more.disabled = n >= l.max;
        less.disabled = n <= l.min;
        if (persist) { try { localStorage.setItem(l.key, String(n)); } catch (e) { /* sin almacenamiento: no pasa nada */ } }
    }

    more.addEventListener("click", function () { apply(current() + 1, true); });
    less.addEventListener("click", function () { apply(current() - 1, true); });
    if (desktop.addEventListener) desktop.addEventListener("change", function () { apply(saved(limits().key) || limits().def, false); });
    apply(saved(limits().key) || limits().def, false);
})();
