/* Diferent 777 - Admin de Looks (v13): clic en la foto para ubicar el numero de cada prenda. */
(function () {
    "use strict";

    function ready(fn) {
        if (document.readyState !== "loading") fn(); else document.addEventListener("DOMContentLoaded", fn);
    }

    ready(function () {
        var box = document.querySelector("[data-lookpick]");
        if (!box) return;
        var img = box.querySelector("img");
        var layer = box.querySelector("[data-lookpick-dots]");
        var help = document.querySelector("[data-lookpick-help]");
        var active = null;

        function field(row, name) { return row.querySelector('[name$="-' + name + '"]'); }
        function rows() {
            return Array.prototype.filter.call(document.querySelectorAll("tr.form-row"), function (row) {
                var xs = row.querySelectorAll('[name$="-pos_x"]');
                return xs.length === 1 && xs[0].name.indexOf("__prefix__") === -1 && !row.classList.contains("empty-form");
            });
        }
        function removed(row) { var d = field(row, "DELETE"); return !!(d && d.checked); }
        function hasProduct(row) { var p = field(row, "product"); return !!(p && p.value); }
        function placed(row) { return field(row, "pos_x").value !== "" && field(row, "pos_y").value !== ""; }

        function setActive(row) {
            active = row;
            rows().forEach(function (r) { r.classList.toggle("lookpick-active", r === row); });
            draw();
        }

        function fitLayer() {
            layer.style.left = img.offsetLeft + "px";
            layer.style.top = img.offsetTop + "px";
            layer.style.width = img.offsetWidth + "px";
            layer.style.height = img.offsetHeight + "px";
        }

        function draw() {
            fitLayer();
            layer.innerHTML = "";
            var n = 0;
            rows().forEach(function (row) {
                var badge = row.querySelector(".lookpick__badge");
                if (removed(row) || !hasProduct(row)) { if (badge) badge.textContent = "--"; return; }
                n += 1;
                var num = (n < 10 ? "0" : "") + n;
                if (!badge) {
                    badge = document.createElement("span");
                    badge.className = "lookpick__badge";
                    var cell = field(row, "product").parentNode;
                    cell.insertBefore(badge, cell.firstChild);
                }
                badge.textContent = num;
                if (!placed(row)) return;
                var dot = document.createElement("button");
                dot.type = "button";
                dot.className = "lookpick__dot" + (row === active ? " is-active" : "");
                dot.style.left = field(row, "pos_x").value + "%";
                dot.style.top = field(row, "pos_y").value + "%";
                dot.textContent = num;
                dot.title = "Prenda " + num + " (clic para seleccionarla)";
                dot.addEventListener("click", function (ev) { ev.stopPropagation(); setActive(row); });
                layer.appendChild(dot);
            });
        }

        img.addEventListener("click", function (ev) {
            var rect = img.getBoundingClientRect();
            var x = Math.min(100, Math.max(0, (ev.clientX - rect.left) / rect.width * 100));
            var y = Math.min(100, Math.max(0, (ev.clientY - rect.top) / rect.height * 100));
            var list = rows().filter(function (r) { return !removed(r); });
            var row = active && list.indexOf(active) > -1 ? active : null;
            if (!row) row = list.filter(function (r) { return hasProduct(r) && !placed(r); })[0];
            if (!row) row = list.filter(function (r) { return !placed(r); })[0];
            if (!row) {
                if (help) help.classList.add("is-warn");
                return;
            }
            if (help) help.classList.remove("is-warn");
            field(row, "pos_x").value = x.toFixed(2);
            field(row, "pos_y").value = y.toFixed(2);
            setActive(row);
            /* pasa sola a la siguiente prenda que aun no tiene numero */
            var next = rows().filter(function (r) { return !removed(r) && hasProduct(r) && !placed(r); })[0];
            if (next) setActive(next);
        });

        document.addEventListener("focusin", function (ev) {
            var row = ev.target.closest && ev.target.closest("tr.form-row");
            if (row && rows().indexOf(row) > -1 && row !== active) setActive(row);
        });
        document.addEventListener("change", draw);
        document.addEventListener("input", function (ev) { if (/-(pos_x|pos_y)$/.test(ev.target.name || "")) draw(); });
        document.addEventListener("formset:added", function () { setTimeout(draw, 0); });
        img.addEventListener("load", draw);
        window.addEventListener("resize", draw);

        var first = rows().filter(function (r) { return hasProduct(r) && !placed(r); })[0];
        if (first) setActive(first); else draw();
    });
})();
