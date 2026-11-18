/** Login / registro: autocompletado correcto y boton mostrar/ocultar contrasena. */
(function () {
    var card = document.querySelector(".auth-card");
    if (!card) return;
    var isLogin = card.getAttribute("data-mode") === "login";
    card.querySelectorAll("input").forEach(function (el) {
        if (el.type === "hidden") return;
        if (el.name === "username") el.setAttribute("autocomplete", "username");
        if (el.name === "email") el.setAttribute("autocomplete", "email");
        if (el.type === "password") {
            el.setAttribute("autocomplete", isLogin ? "current-password" : "new-password");
            var wrap = document.createElement("div");
            wrap.className = "auth-pass";
            el.parentNode.insertBefore(wrap, el);
            wrap.appendChild(el);
            var btn = document.createElement("button");
            btn.type = "button";
            btn.className = "auth-pass__toggle";
            btn.textContent = "Mostrar";
            btn.setAttribute("aria-label", "Mostrar u ocultar contraseña");
            btn.addEventListener("click", function () {
                var show = el.type === "password";
                el.type = show ? "text" : "password";
                btn.textContent = show ? "Ocultar" : "Mostrar";
            });
            wrap.appendChild(btn);
        }
    });
    var first = card.querySelector("input:not([type=hidden])");
    if (first) first.focus();
})();
