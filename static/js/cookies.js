/**
 * Aviso de cookies. Guarda la eleccion en localStorage (clave d777_cookies) y
 * la expone en window.d777Cookies para que, si algun dia se activa analitica o
 * publicidad, solo se cargue cuando la persona lo haya aceptado.
 */
(function () {
    var KEY = "d777_cookies";
    var banner = document.getElementById("cookieBanner");
    if (!banner) return;

    function read() {
        try { return JSON.parse(localStorage.getItem(KEY)); } catch (e) { return null; }
    }
    function write(choice) {
        choice.date = new Date().toISOString();
        try { localStorage.setItem(KEY, JSON.stringify(choice)); } catch (e) { /* modo privado: se pregunta de nuevo */ }
        window.d777Cookies.choice = choice;
        document.dispatchEvent(new CustomEvent("d777:cookies", { detail: choice }));
    }
    function show() { banner.hidden = false; }
    function hide() { banner.hidden = true; }

    var prefs = document.getElementById("cookiePrefs");
    var analytics = document.getElementById("cookieAnalytics");
    var marketing = document.getElementById("cookieMarketing");
    var configure = document.getElementById("cookieConfigure");
    var save = document.getElementById("cookieSave");

    window.d777Cookies = {
        choice: read(),
        allows: function (type) { return !!(this.choice && this.choice[type]); },
        open: function () {
            var c = this.choice || {};
            analytics.checked = !!c.analytics;
            marketing.checked = !!c.marketing;
            show();
        }
    };

    banner.querySelectorAll("[data-cookie-accept]").forEach(function (b) {
        b.addEventListener("click", function () { write({ necessary: true, analytics: true, marketing: true }); hide(); });
    });
    banner.querySelectorAll("[data-cookie-necessary]").forEach(function (b) {
        b.addEventListener("click", function () { write({ necessary: true, analytics: false, marketing: false }); hide(); });
    });
    configure.addEventListener("click", function () {
        var open = prefs.hidden;
        prefs.hidden = !open;
        save.hidden = !open;
        configure.setAttribute("aria-expanded", String(open));
    });
    save.addEventListener("click", function () {
        write({ necessary: true, analytics: analytics.checked, marketing: marketing.checked });
        hide();
    });

    // Enlaces "Configuración de cookies" (pie de pagina)
    document.querySelectorAll("[data-cookie-settings]").forEach(function (el) {
        el.addEventListener("click", function () { window.d777Cookies.open(); });
    });

    if (!window.d777Cookies.choice) show();
})();
