/** Fondo de particulas (tsParticles). Se omite si el usuario prefiere menos movimiento. */
(function () {
    if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    var host = document.getElementById("tsparticles");
    if (!host) return;
    function start() {
        try {
            if (typeof tsParticles === "undefined") return;
            var opts = {
                background: { color: "transparent" },
                fpsLimit: 60,
                interactivity: {
                    detectsOn: "window",
                    events: { onHover: { enable: true, mode: "repulse" }, onClick: { enable: true, mode: "push" } },
                    modes: { repulse: { distance: 100, duration: 0.4 }, push: { quantity: 3 } }
                },
                particles: {
                    color: { value: ["#ff2e4d", "#7c3aed", "#06d6d0"] },
                    links: { color: "#7c3aed", distance: 150, enable: true, opacity: 0.18, width: 1 },
                    move: { enable: true, outModes: { default: "bounce" }, speed: 0.8 },
                    number: { density: { enable: true, area: 900 }, value: window.innerWidth < 768 ? 18 : 34 },
                    opacity: { value: 0.3 },
                    shape: { type: "circle" },
                    size: { value: { min: 1, max: 3 } }
                },
                detectRetina: true
            };
            if (typeof loadSlim === "function") {
                Promise.resolve(loadSlim(tsParticles)).then(function () { return tsParticles.load({ id: "tsparticles", options: opts }); });
            } else {
                tsParticles.load({ id: "tsparticles", options: opts });
            }
        } catch (e) { /* el fondo es decorativo: si falla, la tienda sigue funcionando */ }
    }
    window.addEventListener("load", start);
})();
