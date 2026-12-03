/* Diferent 777 - Armar looks sobre el maniqui desde el admin (v16, sin IA). */
(function () {
    "use strict";

    function ready(fn) {
        if (document.readyState !== "loading") fn(); else document.addEventListener("DOMContentLoaded", fn);
    }

    ready(function () {
        var box = document.querySelector("[data-maniqui]");
        var fuente = document.getElementById("maniqui-productos");
        if (!box || !fuente) return;
        var datos = JSON.parse(fuente.textContent);
        var capas = box.querySelector("[data-mqa-capas]");
        var tabs = box.querySelector("[data-mqa-tabs]");
        var galeria = box.querySelector("[data-mqa-galeria]");
        var aviso = box.querySelector("[data-mqa-aviso]");
        var zonaActiva = datos.zonas[0].clave;

        function el(tag, cls, texto) {
            var n = document.createElement(tag);
            if (cls) n.className = cls;
            if (texto) n.textContent = texto;
            return n;
        }
        function f(row, name) { return row.querySelector('[name$="-' + name + '"]'); }
        function filas() {
            return Array.prototype.filter.call(document.querySelectorAll("tr.form-row"), function (row) {
                var p = row.querySelectorAll('select[name$="-product"]');
                return p.length === 1 && p[0].name.indexOf("__prefix__") === -1 && !row.classList.contains("empty-form");
            });
        }
        function borrada(row) { var d = f(row, "DELETE"); return !!(d && d.checked); }
        function vivas() { return filas().filter(function (r) { return !borrada(r) && f(r, "product").value; }); }
        function nombreZona(clave) {
            for (var i = 0; i < datos.zonas.length; i++) if (datos.zonas[i].clave === clave) return datos.zonas[i].nombre;
            return "";
        }
        function zonaFila(row) {
            var z = f(row, "zona");
            var v = z ? z.value : "auto";
            if (v === "ninguna") return "";
            if (v && v !== "auto") return v;
            var p = datos.productos[f(row, "product").value];
            return p ? p.zona : "";
        }
        function caja(clave, nodo) {
            for (var i = 0; i < datos.zonas.length; i++) {
                if (datos.zonas[i].clave !== clave) continue;
                var c = datos.zonas[i].caja;
                nodo.style.left = c[0] + "%"; nodo.style.top = c[1] + "%";
                nodo.style.width = c[2] + "%"; nodo.style.height = c[3] + "%";
                nodo.style.zIndex = String(i === 0 ? 4 : (i === 1 ? 3 : (i === 2 ? 2 : 1)));
            }
        }

        function pintar() {
            capas.innerHTML = "";
            var usadas = {};
            vivas().forEach(function (row, i) {
                var zona = zonaFila(row);
                var p = datos.productos[f(row, "product").value];
                if (!zona || usadas[zona] || !p) return;
                usadas[zona] = true;
                var marco = el("div", "mqa__marco" + (p.png ? "" : " is-foto"));
                caja(zona, marco);
                var img = el("img");
                img.src = p.img;
                img.alt = p.nombre;
                marco.appendChild(img);
                marco.appendChild(el("span", "mqa__n", (i < 9 ? "0" : "") + (i + 1)));
                marco.title = p.nombre + " (clic para quitarla)";
                marco.addEventListener("click", function () { quitar(row); });
                capas.appendChild(marco);
            });
            pintarGaleria();
        }

        function quitar(row) {
            var d = f(row, "DELETE");
            if (d) d.checked = true; else f(row, "product").value = "";
            aviso.textContent = "Prenda quitada. Pulsa Guardar para confirmar.";
            pintar();
        }

        function pintarTabs() {
            tabs.innerHTML = "";
            datos.zonas.forEach(function (z, i) {
                var b = el("button", "mqa__tab" + (z.clave === zonaActiva ? " is-activa" : ""), "0" + (i + 1) + " " + z.nombre);
                b.type = "button";
                b.addEventListener("click", function () { zonaActiva = z.clave; pintarTabs(); pintarGaleria(); });
                tabs.appendChild(b);
            });
        }

        function pintarGaleria() {
            galeria.innerHTML = "";
            var elegidos = {};
            vivas().forEach(function (r) { elegidos[f(r, "product").value] = true; });
            var ids = Object.keys(datos.productos).filter(function (id) { return datos.productos[id].zona === zonaActiva; });
            if (!ids.length) {
                galeria.appendChild(el("p", "mqa__vacio", "No hay prendas disponibles para esta zona. Revisa el nombre o la categor\u00eda de tus productos."));
                return;
            }
            ids.forEach(function (id) {
                var p = datos.productos[id];
                var b = el("button", "mqa__item" + (elegidos[id] ? " is-sel" : ""));
                b.type = "button";
                var im = el("img");
                im.src = p.mini; im.alt = ""; im.loading = "lazy";
                b.appendChild(im);
                b.appendChild(el("span", "", p.nombre));
                b.addEventListener("click", function () { asignar(id, zonaActiva); });
                galeria.appendChild(b);
            });
        }

        function asignar(id, zona) {
            var fila = vivas().filter(function (r) { return zonaFila(r) === zona; })[0];
            if (!fila) fila = filas().filter(function (r) { return !borrada(r) && !f(r, "product").value; })[0];
            if (!fila) {
                var mas = document.querySelector(".inline-group .add-row a");
                if (mas) {
                    mas.click();
                    fila = filas().filter(function (r) { return !borrada(r) && !f(r, "product").value; })[0];
                }
            }
            if (!fila) { aviso.textContent = "No hay filas libres: pulsa Guardar y vuelve a intentar."; return; }
            var sel = f(fila, "product");
            sel.value = id;
            sel.dispatchEvent(new Event("change", { bubbles: true }));
            var z = f(fila, "zona");
            if (z) z.value = datos.productos[id].zona === zona ? "auto" : zona;
            var etiqueta = f(fila, "label");
            if (etiqueta && !etiqueta.value) etiqueta.value = nombreZona(zona);
            aviso.textContent = "Listo: " + datos.productos[id].nombre + " en " + nombreZona(zona) + ". Pulsa Guardar cuando termines.";
            pintar();
        }

        document.addEventListener("change", function (ev) {
            if (/-(product|zona|DELETE)$/.test(ev.target.name || "")) pintar();
        });
        document.addEventListener("formset:added", function () { setTimeout(pintar, 0); });

        pintarTabs();
        pintar();
    });
})();
