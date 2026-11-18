/**
 * Ficha de producto: selector de color (cambia la foto y la galeria sin recargar),
 * miniaturas, visor ampliado y guia de tallas. Lee solo data-attributes y el
 * JSON de galerias que entrega el template (#gallery-data).
 */
(function () {
    var app = document.querySelector("[data-product-app]");
    if (!app) return;

    var main = app.querySelector("[data-product-image]");
    var thumbsBox = app.querySelector("[data-thumbs]");
    var nameEl = app.querySelector("[data-selected-color-name]");
    var colorInput = app.querySelector("[data-selected-color-input]");
    var swatches = app.querySelectorAll(".color-swatch");
    var dataEl = document.getElementById("gallery-data");
    var galleries = dataEl ? JSON.parse(dataEl.textContent) : {};

    function setMain(url, alt) {
        if (!main || !url) return;
        main.classList.add("is-swapping");
        window.setTimeout(function () {
            main.src = url;
            if (alt) main.alt = alt;
            main.classList.remove("is-swapping");
        }, 150);
    }

    function renderThumbs(colorId) {
        if (!thumbsBox) return;
        var imgs = galleries[colorId] || [];
        thumbsBox.innerHTML = "";
        if (imgs.length < 2) return;
        imgs.forEach(function (url, i) {
            var b = document.createElement("button");
            b.type = "button";
            b.className = "pd__thumb" + (i === 0 ? " is-active" : "");
            b.setAttribute("aria-label", "Ver foto " + (i + 1));
            var im = document.createElement("img");
            im.src = url; im.alt = ""; im.loading = "lazy";
            b.appendChild(im);
            b.addEventListener("click", function () {
                thumbsBox.querySelectorAll(".pd__thumb").forEach(function (t) { t.classList.remove("is-active"); });
                b.classList.add("is-active");
                setMain(url);
            });
            thumbsBox.appendChild(b);
        });
    }

    function selectColor(sw) {
        swatches.forEach(function (s) {
            s.classList.remove("color-swatch--active");
            s.setAttribute("aria-checked", "false");
        });
        sw.classList.add("color-swatch--active");
        sw.setAttribute("aria-checked", "true");
        if (nameEl) nameEl.textContent = sw.dataset.colorName;
        if (colorInput) colorInput.value = sw.dataset.colorId;
        setMain(sw.dataset.colorImage, sw.dataset.colorName);
        renderThumbs(sw.dataset.colorId);
    }

    swatches.forEach(function (sw) { sw.addEventListener("click", function () { selectColor(sw); }); });
    var active = app.querySelector(".color-swatch--active");
    if (active) renderThumbs(active.dataset.colorId);

    // Visor ampliado
    var modal = document.getElementById("imageModal");
    if (modal && main) {
        var modalImg = modal.querySelector("img");
        var closeM = function () { modal.classList.remove("is-open"); };
        main.addEventListener("click", function () { modalImg.src = main.src; modal.classList.add("is-open"); });
        modal.addEventListener("click", closeM);
        document.addEventListener("keydown", function (e) { if (e.key === "Escape") closeM(); });
    }

    // Guia de tallas
    var guideLink = app.querySelector("[data-size-guide]");
    var guideModal = document.getElementById("sizeGuideModal");
    if (guideLink && guideModal) {
        guideLink.addEventListener("click", function (e) {
            e.preventDefault();
            if (window.bootstrap) window.bootstrap.Modal.getOrCreateInstance(guideModal).show();
        });
    }
})();
