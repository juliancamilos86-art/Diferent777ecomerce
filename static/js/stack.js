/**
 * Portada en capas apiladas (efecto "cortina"):
 *  - cada .stack-panel (hijo directo de .home-reveal) se queda fijo cuando su
 *    parte inferior llega al borde de la pantalla y la siguiente capa sube por encima;
 *  - la capa que va quedando cubierta se apaga (variable CSS --cover de 0 a 1).
 * Si una capa es mas alta que la pantalla, "top" es negativo: primero se recorre
 * completa y solo despues queda fija, asi no se pierde nada de su contenido.
 * Sin JavaScript, con pantalla chica o con "reducir animaciones" no se aplica nada.
 */
(function () {
    var root = document.querySelector(".home-reveal");
    if (!root) return;
    var panels = [].slice.call(root.children).filter(function (el) { return el.classList.contains("stack-panel"); });
    if (panels.length < 2) return;

    var mq = window.matchMedia("(min-width: 992px) and (prefers-reduced-motion: no-preference)");
    var header = document.querySelector(".site-header");

    panels.forEach(function (p) {
        var shade = document.createElement("div");
        shade.className = "stack-shade";
        shade.setAttribute("aria-hidden", "true");
        p.appendChild(shade);
    });

    function headerHeight() { return header ? header.offsetHeight : 70; }

    // Cuanto de la capa visible esta tapada por la siguiente (0 = nada, 1 = toda)
    function coverage(rect, nextTop, hh, vh) {
        var visTop = Math.max(rect.top, hh);
        var visBottom = Math.min(rect.bottom, vh);
        var visHeight = Math.max(visBottom - visTop, 1);
        return Math.min(1, Math.max(0, (visBottom - nextTop) / visHeight));
    }

    function update() {
        if (!mq.matches) return;
        var hh = headerHeight(), vh = window.innerHeight;
        for (var i = 0; i < panels.length; i++) {
            var next = panels[i + 1];
            var rect = panels[i].getBoundingClientRect();
            var nextTop = next ? next.getBoundingClientRect().top : Infinity;
            var c = next ? coverage(rect, nextTop, hh, vh) : 0;
            // Pixeles de esta capa que la siguiente ya tapa: se recortan para que la siguiente
            // pueda ser transparente y dejar ver las particulas del fondo.
            var covered = next ? Math.min(rect.height, Math.max(0, rect.bottom - nextTop)) : 0;
            panels[i].style.setProperty("--cover", c.toFixed(3));
            panels[i].style.setProperty("--clip", Math.ceil(covered) + "px");
        }
    }

    function layout() {
        if (!mq.matches) {
            root.classList.remove("stack-ready");
            panels.forEach(function (p) { p.style.top = ""; p.style.removeProperty("--cover"); p.style.removeProperty("--clip"); });
            return;
        }
        var hh = headerHeight(), vh = window.innerHeight;
        panels.forEach(function (p) { p.style.top = Math.min(hh, vh - p.offsetHeight) + "px"; });
        root.classList.add("stack-ready");
        update();
    }

    var ticking = false;
    window.addEventListener("scroll", function () {
        if (!ticking) { ticking = true; window.requestAnimationFrame(function () { ticking = false; update(); }); }
    }, { passive: true });
    window.addEventListener("resize", layout);
    window.addEventListener("load", layout);
    if (mq.addEventListener) mq.addEventListener("change", layout);
    if (window.ResizeObserver) {
        var ro = new ResizeObserver(layout);   // las imagenes al cargar cambian las alturas
        panels.forEach(function (p) { ro.observe(p); });
    }
    layout();

    window.d777Stack = { coverage: coverage };   // expuesto para pruebas
})();
