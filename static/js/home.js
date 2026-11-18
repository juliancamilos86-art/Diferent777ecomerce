/** Portada: zoom de imagenes de inspiracion y cuenta regresiva de la promocion. */
(function () {
    var box = document.getElementById("lightbox");
    if (box) {
        var big = box.querySelector("img");
        var close = function () { box.classList.remove("is-open"); };
        document.querySelectorAll(".inspire").forEach(function (el) {
            var open = function () { big.src = el.dataset.src; box.classList.add("is-open"); };
            el.addEventListener("click", open);
            el.addEventListener("keydown", function (e) { if (e.key === "Enter") open(); });
        });
        box.addEventListener("click", close);
        document.addEventListener("keydown", function (e) { if (e.key === "Escape") close(); });
    }

    var cd = document.querySelector(".countdown");
    if (cd) {
        var end = new Date(cd.dataset.end).getTime();
        var q = function (u) { return cd.querySelector('[data-u="' + u + '"]'); };
        var pad = function (n) { return String(n).padStart(2, "0"); };
        var timer;
        var tick = function () {
            var s = Math.max(0, Math.floor((end - Date.now()) / 1000));
            q("d").textContent = pad(Math.floor(s / 86400));
            q("h").textContent = pad(Math.floor((s % 86400) / 3600));
            q("m").textContent = pad(Math.floor((s % 3600) / 60));
            q("s").textContent = pad(s % 60);
            if (s === 0) clearInterval(timer);
        };
        timer = setInterval(tick, 1000);
        tick();
    }
})();
