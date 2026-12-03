/* Diferent 777 - Outfit completo (v18): quitar prendas, cambiar color y total en vivo. */
(function () {
    "use strict";

    var form = document.querySelector("[data-outfit]");
    if (!form) return;
    var items = Array.prototype.slice.call(form.querySelectorAll("[data-outfit-item]"));
    var totalEl = form.querySelector("[data-outfit-total]");
    var cuenta = form.querySelector("[data-outfit-count]");
    var boton = form.querySelector("[data-outfit-btn]");
    var escena = document.querySelector(".outfit__foto");

    function pesos(v) { return "$" + String(v).replace(/\B(?=(\d{3})+(?!\d))/g, "."); }

    function actualizar() {
        var suma = 0, n = 0;
        items.forEach(function (li) {
            var check = li.querySelector(".oitem__check");
            var dentro = check.checked;
            li.classList.toggle("is-fuera", !dentro);
            var talla = li.querySelector(".oitem__talla");
            if (talla) { talla.required = dentro; talla.disabled = !dentro; }
            Array.prototype.forEach.call(li.querySelectorAll('input[type="radio"]'), function (r) { r.disabled = !dentro; });
            var num = li.getAttribute("data-look-n");
            if (escena && num) {
                Array.prototype.forEach.call(escena.querySelectorAll('[data-look-dot="' + num + '"]'), function (d) { d.classList.toggle("is-fuera", !dentro); });
            }
            if (dentro) { suma += parseInt(li.getAttribute("data-valor"), 10) || 0; n += 1; }
        });
        totalEl.textContent = pesos(suma);
        if (cuenta) cuenta.textContent = n;
        boton.disabled = n === 0;
        if (n === 0) boton.textContent = "Marca al menos una prenda";
        else if (n === items.length) boton.textContent = "Agregar outfit al carrito";
        else boton.textContent = "Agregar " + n + (n === 1 ? " prenda" : " prendas") + " al carrito";
    }

    form.addEventListener("change", function (ev) {
        var t = ev.target;
        if (t.type === "radio" && t.getAttribute("data-img")) {
            var img = t.closest("[data-outfit-item]").querySelector("[data-oitem-img]");
            if (img) img.src = t.getAttribute("data-img");
        }
        actualizar();
    });

    actualizar();
})();
