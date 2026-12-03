/* Diferent 777 - Looks del catalogo (v13).
   Numeros sobre las prendas que lleva el modelo: al hacer clic se abre una ficha
   con la foto, el nombre, el precio y el enlace a la prenda. */
(function () {
    "use strict";

    var root = document.querySelector("[data-scrolly]");
    if (!root) return;

    function each(list, fn) { Array.prototype.forEach.call(list, fn); }

    function hot(scene, n, on) {
        if (!scene || !n) return;
        each(scene.querySelectorAll('[data-look-dot="' + n + '"], [data-look-n="' + n + '"]'), function (el) {
            el.classList.toggle("is-hot", on);
        });
    }

    function closeAll() {
        each(root.querySelectorAll("[data-look-card]"), function (card) { card.hidden = true; card.innerHTML = ""; });
        each(root.querySelectorAll(".look__dot.is-open"), function (dot) {
            dot.classList.remove("is-open");
            dot.setAttribute("aria-expanded", "false");
            hot(dot.closest("[data-scene]"), dot.getAttribute("data-look-dot"), false);
        });
    }

    function el(tag, cls, text) {
        var node = document.createElement(tag);
        if (cls) node.className = cls;
        if (text) node.textContent = text;
        return node;
    }

    function open(dot) {
        var hero = dot.closest("[data-hero]");
        var card = hero && hero.querySelector("[data-look-card]");
        if (!card) return;
        var wasOpen = dot.classList.contains("is-open");
        closeAll();
        if (wasOpen) return;

        var n = dot.getAttribute("data-look-dot");
        var label = dot.getAttribute("data-label");
        var close = el("button", "look__close", "\u00d7");
        close.type = "button";
        close.setAttribute("data-look-close", "");
        close.setAttribute("aria-label", "Cerrar");

        var img = el("img");
        img.src = dot.getAttribute("data-img") || "";
        img.alt = "";

        var info = el("div", "look__info");
        info.appendChild(el("span", "look__n", n + (label ? " \u00b7 " + label : "")));
        info.appendChild(el("strong", "look__name", dot.getAttribute("data-name")));
        var price = el("span", "look__price", dot.getAttribute("data-price"));
        if (dot.getAttribute("data-old")) price.appendChild(el("s", "", dot.getAttribute("data-old")));
        info.appendChild(price);
        var cta = el("a", "look__cta", "Ver prenda");
        cta.href = dot.getAttribute("data-url");
        info.appendChild(cta);

        card.appendChild(close);
        card.appendChild(img);
        card.appendChild(info);
        card.hidden = false;
        dot.classList.add("is-open");
        dot.setAttribute("aria-expanded", "true");
        hot(dot.closest("[data-scene]"), n, true);
    }

    root.addEventListener("click", function (ev) {
        var dot = ev.target.closest("[data-look-dot]");
        if (dot) { ev.preventDefault(); open(dot); return; }
        if (ev.target.closest("[data-look-close]")) { closeAll(); return; }
        if (!ev.target.closest("[data-look-card]")) closeAll();
    });

    /* Pasar el mouse por el recibo o por una prenda ilumina su numero en la foto */
    root.addEventListener("mouseover", function (ev) {
        var item = ev.target.closest("[data-look-n]");
        if (item) hot(item.closest("[data-scene]"), item.getAttribute("data-look-n"), true);
    });
    root.addEventListener("mouseout", function (ev) {
        var item = ev.target.closest("[data-look-n]");
        if (!item || item.contains(ev.relatedTarget)) return;
        var scene = item.closest("[data-scene]");
        var n = item.getAttribute("data-look-n");
        var dot = scene && scene.querySelector('[data-look-dot="' + n + '"]');
        if (!(dot && dot.classList.contains("is-open"))) hot(scene, n, false);
    });

    document.addEventListener("keydown", function (ev) { if (ev.key === "Escape") closeAll(); });

    /* Al pasar a otra escena se cierra la ficha abierta */
    window.addEventListener("scroll", function () {
        var abierto = root.querySelector(".look__dot.is-open");
        if (abierto && root.classList.contains("is-live") && !abierto.closest(".is-front")) closeAll();
    }, { passive: true });
})();
