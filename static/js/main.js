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
