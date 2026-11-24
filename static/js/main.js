/** Comportamiento general del sitio. */
(function () {
    // Las alertas (mensajes de Django) se ocultan solas despues de unos segundos.
    document.querySelectorAll(".alert").forEach(function (alert) {
        window.setTimeout(function () {
            alert.style.transition = "opacity 0.4s ease";
            alert.style.opacity = "0";
            window.setTimeout(function () { alert.remove(); }, 400);
        }, 5000);
    });
})();

// Selects con data-autosubmit envian su formulario al cambiar (ordenar listados).
document.querySelectorAll("select[data-autosubmit]").forEach(function (sel) {
    sel.addEventListener("change", function () { sel.form.submit(); });
});

// Boton "volver arriba": aparece al bajar y sube suavemente.
(function () {
    var btn = document.querySelector("[data-back-top]");
    if (!btn) return;
    var onScroll = function () { btn.classList.toggle("is-visible", window.scrollY > 700); };
    window.addEventListener("scroll", onScroll, { passive: true });
    btn.addEventListener("click", function () { window.scrollTo({ top: 0, behavior: "smooth" }); });
    onScroll();
})();
