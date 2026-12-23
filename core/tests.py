import hashlib
import json
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from catalog.models import Category, Product, ProductColor, ProductSize
from orders.models import Order, OrderItem


def make_product(name="Camiseta 777", price="80000", sizes=("S", "M", "L"), colors=2):
    cat, _ = Category.objects.get_or_create(slug="camisetas", defaults={"name": "Camisetas"})
    p = Product.objects.create(category=cat, name=name, slug=name.lower().replace(" ", "-"), price=Decimal(price), description="Algodón.")
    for i in range(colors):
        ProductColor.objects.create(product=p, name=f"Color{i}", hex_code="#111111", image=f"img{i}", is_default=(i == 0))
    for i, s in enumerate(sizes):
        ProductSize.objects.create(product=p, name=s, order=i)
    return p


@override_settings(SITE_WHATSAPP_NUMBER="")
class StorefrontTests(TestCase):
    def test_home_renders_empty(self):
        r = self.client.get("/")
        self.assertContains(r, "DIFERENT")
        self.assertNotContains(r, "Family")

    def test_seed_and_legal_pages(self):
        call_command("seed_tienda")
        call_command("seed_tienda")  # idempotente
        self.assertEqual(Category.objects.count(), 6)
        r = self.client.get("/p/cambios-y-devoluciones/")
        self.assertContains(r, "retracto")
        self.assertContains(self.client.get("/"), "Cambios y devoluciones")

    def test_catalog_pages_and_search(self):
        p = make_product()
        self.assertContains(self.client.get("/"), "Camiseta 777")
        self.assertContains(self.client.get("/catalogo/"), "Camisetas")
        self.assertContains(self.client.get("/catalogo/camisetas/?orden=precio_asc"), "$80.000")
        self.assertContains(self.client.get("/catalogo/buscar/?q=camiseta"), "Camiseta 777")
        self.assertNotContains(self.client.get("/catalogo/buscar/?q=zapato"), "Camiseta 777")
        r = self.client.get(p.get_absolute_url())
        self.assertContains(r, 'name="size_id"')
        self.assertContains(r, "gallery-data")

    def test_product_without_colors_does_not_crash(self):
        p = make_product(name="Gorra", colors=0, sizes=())
        self.assertEqual(self.client.get(p.get_absolute_url()).status_code, 200)

    def test_sitemap_and_robots(self):
        make_product()
        self.assertContains(self.client.get("/sitemap.xml"), "camiseta-777")
        self.assertContains(self.client.get("/robots.txt"), "Sitemap")


class ZonaGamerStructureTests(TestCase):
    def test_nav_categories_credit_link_and_payment_methods(self):
        call_command("seed_tienda")
        r = self.client.get("/")
        self.assertContains(r, "Compra a crédito")
        self.assertContains(r, "/catalogo/camisetas/")
        self.assertContains(r, "chip--addi")
        self.assertContains(r, 'id="navMenu"')  # menu movil

    def test_hero_tabs_and_label(self):
        from catalog.models import Banner
        Banner.objects.create(title="Pantalon Baggy", subtitle="x", etiqueta="MÁS VENDIDO", image="b1")
        Banner.objects.create(title="Camisetas", image="b2", etiqueta="")
        r = self.client.get("/")
        self.assertContains(r, 'data-bs-slide-to="1"')
        self.assertContains(r, "MÁS VENDIDO")
        self.assertContains(r, "hero-tab")

    def test_catalog_tabs_by_category(self):
        make_product("Camiseta A")
        cat2 = Category.objects.create(name="Hoodies", slug="hoodies")
        p2 = Product.objects.create(category=cat2, name="Hoodie B", slug="hoodie-b", price=Decimal("120000"))
        ProductColor.objects.create(product=p2, name="Negro", hex_code="#000", image="h", is_default=True)
        r = self.client.get("/")
        self.assertContains(r, 'data-cat-tab="hoodies"')
        self.assertContains(r, 'data-cat="camisetas"')
        self.assertContains(r, "Comprar")

    def test_custom_payment_methods(self):
        from core.models import ConfiguracionSitio
        ConfiguracionSitio.objects.create(medios_pago="Addi, Mercado Pago")
        r = self.client.get("/")
        self.assertContains(r, "chip--mercado-pago")
        self.assertNotContains(r, "Pago con asesor")


@override_settings(SITE_WHATSAPP_NUMBER="")
class ExtrasTests(TestCase):
    def test_location_selector_saves_and_shows_in_header(self):
        r = self.client.post("/ubicacion/", {"departamento": "Cundinamarca", "ciudad": "Facatativá", "recordar": "on", "next": "/catalogo/"})
        self.assertRedirects(r, "/catalogo/", fetch_redirect_response=False)
        self.assertEqual(self.client.session["ubicacion"], {"departamento": "Cundinamarca", "ciudad": "Facatativá"})
        self.assertContains(self.client.get("/"), "Enviar a Facatativá")

    def test_location_rejects_invalid_and_unsafe_next(self):
        r = self.client.post("/ubicacion/", {"departamento": "Narnia", "ciudad": "X"})
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("ubicacion", self.client.session)
        r = self.client.post("/ubicacion/", {"departamento": "Meta", "ciudad": "Villavicencio", "next": "https://malo.example/robo"})
        self.assertRedirects(r, "/", fetch_redirect_response=False)

    def test_location_page_renders(self):
        r = self.client.get("/ubicacion/")
        self.assertContains(r, "Selecciona tu ubicación")
        self.assertContains(r, "Recordar mi selección")
        self.assertContains(r, "Bogotá D.C.")

    def test_cookie_banner_legal_bar_and_cookie_page(self):
        call_command("seed_tienda")
        r = self.client.get("/")
        self.assertContains(r, 'id="cookieBanner"')
        self.assertContains(r, "Configuración de cookies")
        self.assertContains(r, "Mapa del sitio")
        self.assertContains(r, "/p/politica-de-cookies/")
        self.assertContains(self.client.get("/p/politica-de-cookies/"), "Cookies necesarias")

    def test_sitemap_html_page(self):
        make_product("Hoodie Neon")
        r = self.client.get("/mapa-del-sitio/")
        self.assertContains(r, "Hoodie Neon")

    def test_home_stacked_layers_layout(self):
        from catalog.models import Banner
        call_command("seed_tienda")
        Banner.objects.create(title="A", image="b1")
        h = self.client.get("/").content.decode()
        self.assertIn('class="home-reveal"', h)
        inner = h.split('class="home-reveal"')[1].split("/home-reveal")[0]
        # varias capas apiladas, la primera es el banner
        self.assertGreaterEqual(inner.count("stack-panel"), 5)
        self.assertIn('class="hero-slider stack-panel"', inner)
        # position-relative de Bootstrap anularia el sticky
        self.assertNotIn("position-relative", inner.split("stack-panel")[1].split("</section>")[0])
        # el visor ampliado queda fuera del contenedor para que tape el encabezado
        self.assertGreater(h.index('id="lightbox"'), h.index("/home-reveal"))
        # contenedores balanceados
        self.assertEqual(h.count("<div"), h.count("</div>"))
        self.assertEqual(h.count("<section"), h.count("</section>"))
        self.assertIn("js/stack.js", h)

    def test_featured_product_tiles_row(self):
        call_command("seed_tienda")
        self.assertNotIn("feature-tiles", self.client.get("/").content.decode())  # sin productos no hay fila
        make_product("Camiseta A")
        make_product("Camiseta B")
        c = make_product("Camiseta C")
        make_product("Sin foto", colors=0)          # sin foto no entra
        c.destacado = True
        c.save()
        h = self.client.get("/").content.decode()
        fila = h[h.index("feature-tiles"):h.index("/capa 2")]
        self.assertIn("feature-tiles cols-3", h)
        self.assertNotIn("Sin foto", fila)
        self.assertLess(fila.index("Camiseta C"), fila.index("Camiseta A"))   # destacado primero
        # la fila va justo despues del banner: antes de beneficios y de las categorias
        self.assertLess(h.index("feature-tiles"), h.index('class="benefits"'))
        self.assertLess(h.index("feature-tiles"), h.index("cat-tile"))

    def test_featured_tiles_use_complete_rows_of_four(self):
        for i in range(5):
            make_product(f"Prenda {i}")
        h = self.client.get("/").content.decode()
        fila = h[h.index("feature-tiles"):h.index("/capa 2")]
        self.assertIn("feature-tiles cols-4", h)
        self.assertEqual(fila.count('class="feature-tile"'), 4)   # 5 productos -> una fila completa de 4

    def test_category_page_full_width_grid_and_bar(self):
        call_command("seed_tienda")
        make_product("Camiseta Uno")
        make_product("Camiseta Dos", price="90000")
        r = self.client.get("/catalogo/camisetas/")
        h = r.content.decode()
        self.assertContains(r, "tile-grid")
        self.assertContains(r, "cat-bar")
        self.assertContains(r, "data-cols-more")
        self.assertContains(r, "data-cols-less")
        self.assertContains(r, 'class="is-active" aria-current="page">Camisetas')   # categoria activa en la barra
        self.assertContains(r, "Ver todo")
        self.assertContains(r, "Hoodies")                                            # las demas categorias tambien
        self.assertEqual(h.count('class="ptile"'), 2)
        self.assertContains(r, "$90.000")
        self.assertContains(r, "#comprar")                                            # icono rapido a la ficha
        self.assertContains(self.client.get("/catalogo/buscar/?q=uno"), "Camiseta Uno")

    def test_tile_shows_discount_and_alt_photo(self):
        from catalog.models import ProductGalleryImage
        p = make_product("Hoodie Oferta", price="100000")
        p.is_on_offer = True
        p.offer_price = Decimal("70000")
        p.save()
        ProductGalleryImage.objects.create(color=p.default_color, image="alt1")
        h = self.client.get("/catalogo/camisetas/").content.decode()
        self.assertIn("-30%", h)
        self.assertIn("$70.000", h)
        self.assertIn("ptile__img--alt", h)

    def test_listing_does_not_query_per_product(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        for i in range(12):
            make_product(f"Prenda {i}")
        with CaptureQueriesContext(connection) as q:
            self.client.get("/catalogo/camisetas/")
        self.assertLess(len(q), 25, f"demasiadas consultas: {len(q)}")

    def test_attach_promotions_matches_property(self):
        from datetime import timedelta
        from django.utils import timezone
        from catalog.models import Promotion, attach_promotions
        a = make_product("Con promo")
        b = Product.objects.create(category=Category.objects.create(name="Otra", slug="otra"), name="Sin promo", slug="sin-promo", price=Decimal("50000"))
        now = timezone.now()
        promo = Promotion.objects.create(name="Semana", percent=20, starts_at=now - timedelta(days=1), ends_at=now + timedelta(days=1), is_active=True)
        promo.categories.add(a.category)
        esperado = {p.id: (Product.objects.get(id=p.id).best_promotion) for p in (a, b)}
        for p in attach_promotions(Product.objects.all()):
            self.assertEqual(p.best_promotion, esperado[p.id])
        self.assertEqual(Product.objects.get(id=a.id).current_price, Decimal("64000"))   # 80.000 con 20% de descuento

    def test_particles_and_back_to_top(self):
        h = self.client.get("/").content.decode()
        self.assertIn('id="tsparticles"', h)
        self.assertIn("@tsparticles/slim@3.9.1/tsparticles.slim.bundle.min.js", h)   # version fija que existe
        self.assertIn("data-back-top", h)
        self.assertIn("js/particles.js", h)

    def test_stacked_layers_are_transparent_so_particles_show(self):
        import pathlib
        css = pathlib.Path("static/css/main.css").read_text(encoding="utf-8")
        self.assertNotIn(":where(.home-reveal.stack-ready > .stack-panel) { background-color", css)
        self.assertIn("clip-path: inset(-80px 0 var(--clip, 0px) 0)", css)
        self.assertIn("--clip", pathlib.Path("static/js/stack.js").read_text(encoding="utf-8"))

    def test_catalog_scrolly_scenes(self):
        call_command("seed_tienda")
        html = self.client.get("/catalogo/").content.decode()
        self.assertEqual(html.count("data-scene>"), 6)
        self.assertIn('data-scene-link="5"', html)
        self.assertIn("ticket__cta", html)
        self.assertIn("Playfair+Display", html)
        self.assertIn("js/scrolly.js", html)
        bloque = html[html.index('<section class="scrolly"'):html.index('<section class="scrolly-end"')]
        for tag in ("div", "section", "article"):
            self.assertEqual(bloque.count("<" + tag + " ") + bloque.count("<" + tag + ">"), bloque.count("</" + tag + ">"), tag)

    def test_catalog_scrolly_hero_and_ticket_values(self):
        for i, precio in enumerate(["50000", "30000", "20000", "10000"]):
            make_product(name=f"Camiseta {i}", price=precio, colors=1)
        Category.objects.create(name="Hoodies", slug="hoodies")
        html = self.client.get("/catalogo/").content.decode()
        self.assertEqual(html.count('<li><a href="/catalogo/producto/'), 3)
        self.assertIn("Total del look", html)
        self.assertIn("4 prendas", html)
        self.assertIn("Desde $10.000", html)
        self.assertEqual(html.count('class="scene__sat"'), 3)
        self.assertIn("Muy pronto nuevas prendas.", html)
        self.assertIn("scene__ph", html)

    def test_cdn_filter(self):
        from cloudinary import CloudinaryResource

        from core.templatetags.shop import cdn

        url = cdn(CloudinaryResource("demo/foto"), "w_520")
        self.assertIn("w_520", url)
        self.assertIn("c_limit", url)
        self.assertEqual(cdn(None), "")

    def test_look_hotspots_and_ticket(self):
        from catalog.models import Look, LookItem

        gorra = make_product(name="Gorra 777", price="40000", colors=1)
        pantalon = make_product(name="Pantalon Cargo", price="90000", colors=1)
        zapatos = make_product(name="Zapatos Run", price="150000", colors=1)
        oculto = make_product(name="Prenda Oculta", price="10000", colors=1)
        oculto.is_active = False
        oculto.save()
        look = Look.objects.create(category=gorra.category, title="Look urbano", image="demo/look1")
        LookItem.objects.create(look=look, product=gorra, label="Gorra", pos_x=Decimal("50"), pos_y=Decimal("8.5"), order=1)
        LookItem.objects.create(look=look, product=pantalon, label="Pantalon", pos_x=Decimal("48.25"), pos_y=Decimal("62"), order=2)
        LookItem.objects.create(look=look, product=zapatos, label="Zapatos", order=3)
        LookItem.objects.create(look=look, product=oculto, label="X", pos_x=Decimal("1"), pos_y=Decimal("1"), order=4)
        html = self.client.get("/catalogo/").content.decode()
        self.assertEqual(html.count("data-look-dot="), 3)
        self.assertIn("left: 48.25%; top: 62.00%;", html)
        self.assertIn("demo/look1", html)
        self.assertIn("Look urbano", html)
        self.assertIn("$280.000", html)
        self.assertIn('data-look-n="03"', html)
        self.assertNotIn("Prenda Oculta", html)
        self.assertIn("js/look.js", html)
        bloque = html[html.index('<section class="scrolly"'):html.index('<section class="scrolly-end"')]
        for tag in ("div", "section", "article", "button"):
            self.assertEqual(bloque.count("<" + tag + " ") + bloque.count("<" + tag + ">"), bloque.count("</" + tag + ">"), tag)

    def test_look_inactive_uses_normal_scene(self):
        from catalog.models import Look

        p = make_product(name="Camiseta Normal", price="50000", colors=1)
        Look.objects.create(category=p.category, image="demo/look2", is_active=False)
        html = self.client.get("/catalogo/").content.decode()
        self.assertNotIn("demo/look2", html)
        self.assertNotIn("data-look-dot=", html)

    def test_look_admin_pages(self):
        from catalog.models import Look

        jefe = User.objects.create_superuser("jefe777", "jefe@x.co", "clave-segura-777")
        self.client.force_login(jefe)
        self.assertEqual(self.client.get("/admin/catalog/look/add/").status_code, 200)
        p = make_product(name="Gorra Admin", price="30000", colors=1)
        look = Look.objects.create(category=p.category, image="demo/look3")
        r = self.client.get(f"/admin/catalog/look/{look.pk}/change/")
        self.assertContains(r, "data-lookpick")
        self.assertContains(r, "js/admin-look.js")
        self.assertEqual(self.client.get("/admin/catalog/look/").status_code, 200)

    def test_maniqui_en_catalogo(self):
        from catalog.models import Look, LookItem

        gorra = make_product(name="Gorra Maniqui", price="40000", colors=1)
        camiseta = make_product(name="Camiseta Maniqui", price="60000", colors=1)
        jean = make_product(name="Jean Maniqui", price="100000", colors=1)
        tenis = make_product(name="Tenis Maniqui", price="200000", colors=1)
        reloj = make_product(name="Reloj Maniqui", price="90000", colors=1)
        color = camiseta.default_color
        color.imagen_maniqui = "demo/camiseta-png"
        color.save()
        look = Look.objects.create(category=camiseta.category, title="Look maniqui")
        for k, p in enumerate([gorra, camiseta, jean, tenis, reloj], start=1):
            LookItem.objects.create(look=look, product=p, order=k)
        html = self.client.get("/catalogo/").content.decode()
        self.assertIn("scene__hero--maniqui", html)
        self.assertEqual(html.count('class="mq__capa'), 4)
        self.assertIn('class="mq__capa mq--arriba"', html)
        self.assertIn('class="mq__capa mq--gorra is-foto"', html)
        self.assertIn("demo/camiseta-png", html)
        self.assertIn("left: 50.00%; top: 6.50%;", html)
        self.assertIn("left: 50.00%; top: 67.50%;", html)
        self.assertIn("left: 86.00%; top: 14.00%;", html)
        self.assertEqual(html.count("data-look-dot="), 5)
        self.assertIn("$490.000", html)

    def test_maniqui_zona_elegida_por_admin(self):
        from catalog.models import Look, LookItem

        camiseta = make_product(name="Camiseta Base", price="50000", colors=1)
        rara = make_product(name="Prenda Rara", price="10000", colors=1)
        rara.category = Category.objects.create(name="Varios", slug="varios")
        rara.save()
        look = Look.objects.create(category=camiseta.category)
        LookItem.objects.create(look=look, product=rara, zona="abajo")
        html = self.client.get("/catalogo/").content.decode()
        self.assertIn('class="mq__capa mq--abajo is-foto"', html)
        self.assertIn("left: 50.00%; top: 67.50%;", html)

    def test_maniqui_admin(self):
        from catalog.models import Look

        jefe = User.objects.create_superuser("jefe_mq", "mq@x.co", "clave-mq-777")
        self.client.force_login(jefe)
        make_product(name="Gorra Admin MQ", price="30000", colors=1)
        r = self.client.get("/admin/catalog/look/add/")
        self.assertContains(r, "data-maniqui")
        self.assertContains(r, 'id="maniqui-productos"')
        self.assertContains(r, "js/admin-maniqui.js")
        self.assertContains(r, '"zona": "gorra"')
        look = Look.objects.create(category=Category.objects.get(slug="camisetas"))
        self.assertContains(self.client.get(f"/admin/catalog/look/{look.pk}/change/"), "data-maniqui")
        self.assertEqual(self.client.get("/admin/catalog/look/").status_code, 200)

    def test_look_numeros_al_lado(self):
        from catalog.models import Look, LookItem

        a = make_product(name="Camiseta Lado", price="50000", colors=1)
        b = make_product(name="Jean Lado", price="90000", colors=1)
        c = make_product(name="Gorra Lado", price="30000", colors=1)
        look = Look.objects.create(category=a.category, image="demo/look-lado")
        LookItem.objects.create(look=look, product=a, pos_x=Decimal("20"), pos_y=Decimal("30"), order=1)
        LookItem.objects.create(look=look, product=b, pos_x=Decimal("80"), pos_y=Decimal("40"), order=2)
        LookItem.objects.create(look=look, product=c, pos_x=Decimal("50"), pos_y=Decimal("8"), order=3)
        html = self.client.get("/catalogo/").content.decode()
        self.assertIn('class="look__dot look__dot--izq" style="left: 20.00%; top: 30.00%; width: 17.00%;"', html)
        self.assertIn('class="look__dot look__dot--der" style="left: 80.00%; top: 40.00%; width: 17.00%;"', html)
        self.assertIn('class="look__dot look__dot--der" style="left: 50.00%; top: 8.00%; width: 47.00%;"', html)
        self.assertIn('<span class="look__tag">01</span>', html)
        self.assertIn('class="scene" data-look id="col-look-', html)
        self.assertIn("data-scene>", html)

    def test_catalogo_por_looks(self):
        from catalog.models import Look, LookItem

        camiseta = make_product(name="Camiseta Look", price="80000", colors=1)
        jean = make_product(name="Jean Look", price="120000", colors=1)
        azul = Look.objects.create(title="Look Azul", image="demo/azul", order=1)
        negro = Look.objects.create(title="Look Negro", order=2)
        LookItem.objects.create(look=azul, product=camiseta, order=1)
        LookItem.objects.create(look=negro, product=jean, order=1)
        html = self.client.get("/catalogo/").content.decode()
        self.assertEqual(html.count("data-scene>"), 2)
        self.assertLess(html.index("Look Azul"), html.index("Look Negro"))
        self.assertIn(f'href="/catalogo/look/{azul.pk}/"', html)
        self.assertIn(f'id="col-look-{negro.pk}"', html)
        self.assertIn("scene__hero--maniqui", html)
        self.assertIn("Outfit $80.000", html)
        self.assertIn('href="/catalogo/camisetas/"', html)

    def test_outfit_detalle_y_compra(self):
        from catalog.models import Look, LookItem

        camiseta = make_product(name="Camiseta Outfit", price="80000", sizes=("S", "M"), colors=1)
        jean = make_product(name="Jean Outfit", price="120000", sizes=(), colors=2)
        gorra = make_product(name="Gorra Outfit", price="40000", sizes=(), colors=1)
        look = Look.objects.create(title="Outfit Calle", image="demo/calle")
        it_cam = LookItem.objects.create(look=look, product=camiseta, order=1)
        it_jean = LookItem.objects.create(look=look, product=jean, order=2)
        LookItem.objects.create(look=look, product=gorra, order=3)
        url = f"/catalogo/look/{look.pk}/"
        r = self.client.get(url)
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Outfit Calle")
        self.assertContains(r, 'name="incluir"', count=3)
        self.assertContains(r, f'name="talla_{it_cam.pk}"')
        self.assertContains(r, f'name="color_{it_jean.pk}"', count=2)
        self.assertContains(r, "$240.000")
        self.assertContains(r, "js/outfit.js")
        talla_m = camiseta.sizes.get(name="M")
        color_2 = jean.colors.exclude(is_default=True).first()
        r = self.client.post(url + "agregar/", {
            "incluir": [it_cam.pk, it_jean.pk],
            f"talla_{it_cam.pk}": talla_m.pk,
            f"color_{it_jean.pk}": color_2.pk,
        })
        self.assertRedirects(r, "/carrito/", fetch_redirect_response=False)
        lineas = list(self.client.session["cart"].values())
        self.assertEqual(len(lineas), 2)
        self.assertIn({"product_id": camiseta.pk, "color_id": camiseta.default_color.pk, "size_id": talla_m.pk, "quantity": 1}, lineas)
        self.assertIn({"product_id": jean.pk, "color_id": color_2.pk, "size_id": None, "quantity": 1}, lineas)

    def test_outfit_sin_talla_no_agrega_nada(self):
        from catalog.models import Look, LookItem

        camiseta = make_product(name="Camiseta Talla", price="80000", sizes=("S",), colors=1)
        gorra = make_product(name="Gorra Talla", price="40000", sizes=(), colors=1)
        look = Look.objects.create(title="Sin talla")
        a = LookItem.objects.create(look=look, product=camiseta, order=1)
        b = LookItem.objects.create(look=look, product=gorra, order=2)
        r = self.client.post(f"/catalogo/look/{look.pk}/agregar/", {"incluir": [a.pk, b.pk]})
        self.assertRedirects(r, f"/catalogo/look/{look.pk}/", fetch_redirect_response=False)
        self.assertFalse(self.client.session.get("cart"))
        r = self.client.post(f"/catalogo/look/{look.pk}/agregar/", {"incluir": []})
        self.assertFalse(self.client.session.get("cart"))
        self.assertEqual(self.client.get("/catalogo/look/999999/").status_code, 404)

    def test_inicio_muestra_catalogo_bajo_medios_de_pago(self):
        from catalog.models import Look, LookItem

        camiseta = make_product(name="Camiseta Portada", price="80000", colors=1)
        look = Look.objects.create(title="Look Portada", image="demo/portada")
        LookItem.objects.create(look=look, product=camiseta, order=1)
        html = self.client.get("/").content.decode()
        self.assertIn('class="stack-panel home-catalogo"', html)
        self.assertLess(html.index("/capa 3"), html.index("home-catalogo"))
        self.assertIn("data-scrolly", html)
        self.assertIn("Look Portada", html)
        self.assertIn(f'href="/catalogo/look/{look.pk}/"', html)
        self.assertIn("js/scrolly.js", html)
        self.assertIn("css/catalogo.css", html)
        self.assertEqual(html.count("data-scrolly"), 1)

    def test_inicio_sin_productos_no_muestra_catalogo(self):
        html = self.client.get("/").content.decode()
        self.assertNotIn("home-catalogo", html)

    def _vitrina(self, activa=True):
        from catalog.models import Look, LookItem, Vitrina

        cam = make_product(name="Camiseta Vitrina", price="80000", colors=1)
        jean = make_product(name="Jean Vitrina", price="120000", colors=1)
        a = Look.objects.create(title="Urbano", image="demo/modelo-a", is_active=False)
        b = Look.objects.create(title="Verano", image="demo/modelo-b", is_active=False)
        LookItem.objects.create(look=a, product=cam, label="Camiseta", order=1)
        LookItem.objects.create(look=b, product=jean, label="Jean", order=1)
        return Vitrina.objects.create(
            look_a=a, look_b=b, titulo_a="Nueva coleccion urbana", titulo_b="Nueva coleccion verano", is_active=activa
        )

    def test_vitrina_en_portada_despues_de_banners(self):
        v = self._vitrina()
        html = self.client.get("/").content.decode()
        self.assertIn("data-vitrina", html)
        self.assertLess(html.index("home-vitrina"), html.index("Capa 3"))
        self.assertIn("demo/modelo-a", html)
        self.assertIn("demo/modelo-b", html)
        self.assertIn("<b>Nueva</b> coleccion urbana", html)
        self.assertIn("<b>Nueva</b> coleccion verano", html)
        self.assertIn(f'href="/catalogo/look/{v.look_a_id}/"', html)
        self.assertIn(f'href="/catalogo/look/{v.look_b_id}/"', html)
        self.assertIn("$80.000", html)
        self.assertIn("$120.000", html)
        self.assertEqual(html.count('class="vchip '), 2)
        self.assertIn("js/vitrina.js", html)
        self.assertIn("css/vitrina.css", html)

    def test_vitrina_inactiva_o_invalida(self):
        from django.core.exceptions import ValidationError

        from catalog.models import Look, Vitrina

        v = self._vitrina(activa=False)
        self.assertNotIn("data-vitrina", self.client.get("/").content.decode())
        with self.assertRaises(ValidationError):
            Vitrina(look_a=v.look_a, look_b=v.look_a, titulo_a="x", titulo_b="y").full_clean()
        sin_foto = Look.objects.create(title="Sin foto")
        with self.assertRaises(ValidationError):
            Vitrina(look_a=v.look_a, look_b=sin_foto, titulo_a="x", titulo_b="y").full_clean()

    def test_vitrina_admin(self):
        v = self._vitrina()
        jefe = User.objects.create_superuser("jefe_vt", "vt@x.co", "clave-vt-777")
        self.client.force_login(jefe)
        self.assertEqual(self.client.get("/admin/catalog/vitrina/add/").status_code, 200)
        r = self.client.get(f"/admin/catalog/vitrina/{v.pk}/change/")
        self.assertContains(r, "Look A")
        self.assertEqual(self.client.get("/admin/catalog/vitrina/").status_code, 200)

    def test_banner_estela_revelar(self):
        from catalog.models import Banner

        Banner.objects.create(title="Camisetas unicas", image="diferent777/banners/base1", imagen_revelar="diferent777/banners/otro1")
        Banner.objects.create(title="Sin efecto", image="diferent777/banners/base2")
        html = self.client.get("/").content.decode()
        self.assertIn('id="banners-revelar"', html)
        self.assertIn('"id": "diferent777/banners/base1"', html)
        self.assertIn("diferent777/banners/otro1", html)
        self.assertNotIn('"id": "diferent777/banners/base2"', html)
        self.assertIn("js/revelar.js", html)
        self.assertIn("diferent777/banners/base1", html.split('id="banners-revelar"')[0])

    def test_v28_estela_de_humo_carga_antes_que_revelar(self):
        from pathlib import Path

        from django.conf import settings

        from catalog.models import Banner

        Banner.objects.create(title="Con efecto", image="diferent777/banners/base9", imagen_revelar="diferent777/banners/otro9")
        html = self.client.get("/").content.decode()
        self.assertIn("js/estela.js", html)
        self.assertIn("js/revelar.js", html)
        self.assertLess(html.index("js/estela.js"), html.index("js/revelar.js"))
        carpeta = Path(settings.BASE_DIR) / "static" / "js"
        self.assertIn("window.d777Estela", (carpeta / "revelar.js").read_text(encoding="utf-8"))
        self.assertIn("window.d777Estela = true", (carpeta / "estela.js").read_text(encoding="utf-8"))

    def test_v29_login_bloquea_tras_cinco_intentos_fallidos(self):
        from django.contrib.auth import get_user_model
        from django.test import override_settings
        from django.urls import reverse

        get_user_model().objects.create_user(username="ana29", password="Clave-segura-29!")
        url = reverse("accounts:login")
        with override_settings(AXES_ENABLED=True):
            for _ in range(4):
                r = self.client.post(url, {"username": "ana29", "password": "mala"})
                self.assertEqual(r.status_code, 200)
            r = self.client.post(url, {"username": "ana29", "password": "mala"})
            self.assertEqual(r.status_code, 429)
            r = self.client.post(url, {"username": "ana29", "password": "Clave-segura-29!"})
            self.assertEqual(r.status_code, 429)
            self.assertContains(r, "Acceso bloqueado temporalmente", status_code=429)
            self.assertNotIn("_auth_user_id", self.client.session)

    def test_v29_login_correcto_sigue_funcionando_y_otro_usuario_no_se_bloquea(self):
        from django.contrib.auth import get_user_model
        from django.test import override_settings
        from django.urls import reverse

        User = get_user_model()
        User.objects.create_user(username="ana29b", password="Clave-segura-29!")
        User.objects.create_user(username="luis29", password="Clave-segura-29!")
        url = reverse("accounts:login")
        with override_settings(AXES_ENABLED=True):
            for _ in range(6):
                self.client.post(url, {"username": "luis29", "password": "mala"})
            r = self.client.post(url, {"username": "ana29b", "password": "Clave-segura-29!"})
            self.assertEqual(r.status_code, 302)
            self.assertIn("_auth_user_id", self.client.session)

    def test_v29_admin_tambien_queda_protegido(self):
        from django.contrib.auth import get_user_model
        from django.test import override_settings

        get_user_model().objects.create_superuser(username="jefe29", email="j@x.co", password="Clave-segura-29!")
        with override_settings(AXES_ENABLED=True):
            for _ in range(5):
                self.client.post("/admin/login/", {"username": "jefe29", "password": "mala"})
            r = self.client.post("/admin/login/", {"username": "jefe29", "password": "Clave-segura-29!"})
            self.assertEqual(r.status_code, 429)
            self.assertNotIn("_auth_user_id", self.client.session)

    def test_v30_registro_rechaza_bots_y_acepta_personas(self):
        import time

        from django.contrib.auth import get_user_model
        from django.core import signing
        from django.urls import reverse

        from accounts.forms import SAL_REGISTRO

        url = reverse("accounts:signup")
        self.assertContains(self.client.get(url), 'name="form_ts"')
        base = {"username": "nuevo30", "email": "n30@x.co", "password1": "Clave-Segura-30!", "password2": "Clave-Segura-30!"}
        vieja = signing.dumps(str(time.time() - 10), salt=SAL_REGISTRO)
        User = get_user_model()
        self.client.post(url, dict(base, form_ts=vieja, website="http://spam"))
        self.assertFalse(User.objects.filter(username="nuevo30").exists())
        self.client.post(url, dict(base, form_ts=signing.dumps(str(time.time()), salt=SAL_REGISTRO)))
        self.assertFalse(User.objects.filter(username="nuevo30").exists())
        self.client.post(url, dict(base, form_ts="falsa"))
        self.assertFalse(User.objects.filter(username="nuevo30").exists())
        r = self.client.post(url, dict(base, form_ts=vieja))
        self.assertEqual(r.status_code, 302)
        u = User.objects.get(username="nuevo30")
        self.assertFalse(u.is_staff or u.is_superuser)

    def test_v30_cabeceras_de_seguridad_y_ruta_del_admin(self):
        from django.conf import settings

        r = self.client.get("/")
        self.assertIn("camera=()", r["Permissions-Policy"])
        self.assertEqual(r["X-Permitted-Cross-Domain-Policies"], "none")
        self.assertTrue(settings.ADMIN_URL.endswith("/"))
        self.assertIn(self.client.get("/" + settings.ADMIN_URL + "login/").status_code, (200, 302))

    def test_v30_estela_sin_linea_blanca(self):
        from pathlib import Path

        from django.conf import settings

        js = (Path(settings.BASE_DIR) / "static" / "js" / "estela.js").read_text(encoding="utf-8")
        self.assertIn("window.d777Estela = true", js)
        self.assertNotIn("filamento de luz", js)

    def test_v31_cache_del_contexto_se_limpia_al_editar(self):
        from django.core.cache import cache
        from django.db import connection
        from django.test import override_settings
        from django.test.utils import CaptureQueriesContext

        from catalog.models import Category

        cache.clear()
        with override_settings(CONTEXTO_CACHE_SEGUNDOS=60):
            with CaptureQueriesContext(connection) as primera:
                self.client.get("/carrito/")
            with CaptureQueriesContext(connection) as segunda:
                r = self.client.get("/carrito/")
            self.assertLess(len(segunda.captured_queries), len(primera.captured_queries))
            self.assertIn("nav_categories", r.context)
            Category.objects.create(name="Categoria v31", slug="categoria-v31")
            r = self.client.get("/carrito/")
            self.assertIn("Categoria v31", [c.name for c in r.context["nav_categories"]])
        cache.clear()

    def test_v31_gunicorn_y_conexiones(self):
        from pathlib import Path

        from django.conf import settings

        conf = (Path(settings.BASE_DIR) / "gunicorn.conf.py").read_text(encoding="utf-8")
        self.assertIn('worker_class = "gthread"', conf)
        self.assertTrue(settings.DATABASES["default"].get("CONN_HEALTH_CHECKS"))

    def test_banner_sin_efecto_no_carga_nada(self):
        from catalog.models import Banner

        Banner.objects.create(title="Normal", image="diferent777/banners/base3")
        html = self.client.get("/").content.decode()
        self.assertNotIn("banners-revelar", html)
        self.assertNotIn("js/revelar.js", html)

    def test_banner_admin_tiene_campo_revelar(self):
        jefe = User.objects.create_superuser("jefe_bn", "bn@x.co", "clave-bn-777")
        self.client.force_login(jefe)
        self.assertContains(self.client.get("/admin/catalog/banner/add/"), 'name="imagen_revelar"')

    def test_modo_claro_enlazado_en_todas_las_paginas(self):
        html = self.client.get("/").content.decode()
        self.assertIn("css/tema.css", html)
        self.assertIn("js/tema.js", html)
        self.assertIn("js/lupa.js", html)
        self.assertIn("data-tema-toggle", html)
        self.assertIn('data-bs-theme="dark"', html)  # el oscuro sigue siendo el modo de siempre
        self.assertIn("d777-tema", html)
        self.assertIn("data-tema-toggle", self.client.get("/catalogo/").content.decode())

    def test_modo_claro_css_no_toca_el_oscuro(self):
        import re
        from pathlib import Path

        from django.conf import settings

        css = (Path(settings.BASE_DIR) / "static" / "css" / "tema.css").read_text(encoding="utf-8")
        self.assertIn("/* MODO CLARO", css)
        bloque = css.split("/* MODO CLARO", 1)[1]
        bloque = re.sub(r"/\*.*?\*/", "", bloque, flags=re.S)
        selectores = re.findall(r"(?m)^([^\s}@][^{]*)\{", bloque)
        self.assertGreater(len(selectores), 20)
        for grupo in selectores:
            for sel in grupo.split(","):
                self.assertTrue(sel.strip().startswith('html[data-theme="light"]'), sel.strip())

    def test_v26_pie_noche_en_todas_las_paginas(self):
        from django.urls import reverse

        for url in ("/", "/catalogo/"):
            html = self.client.get(url).content.decode()
            self.assertIn('class="footer pie-noche"', html)
            self.assertIn("data-pie-arte", html)
            self.assertIn("css/pie.css", html)
            self.assertIn("js/pie.js", html)
            self.assertNotIn("d777-arte__marca", html)
            self.assertLess(html.index("data-pie-arte"), html.index("</footer>"))
            # todo lo que ya tenia el pie sigue ahi
            self.assertIn(reverse("newsletter_subscribe"), html)
            self.assertIn('name="website"', html)
            self.assertIn("footer-payment-marquee", html)
            self.assertIn("Superintendencia de Industria y Comercio", html)
            self.assertIn("Todas las prendas", html)
            self.assertIn("data-cookie-settings", html)
            self.assertIn("data-luna", html)

    def test_v26_pie_sin_imagen_propia_usa_la_escena(self):
        html = self.client.get("/").content.decode()
        self.assertIn('class="pie-noche__cielo"', html)
        self.assertNotIn("data-imagen", html)

    def test_v26_css_modo_claro_solo_con_prefijo(self):
        import re
        from pathlib import Path

        from django.conf import settings

        css = (Path(settings.BASE_DIR) / "static" / "css" / "pie.css").read_text(encoding="utf-8")
        self.assertIn("/* MODO CLARO v26", css)
        bloque = css.split("/* MODO CLARO v26", 1)[1]
        bloque = re.sub(r"/\*.*?\*/", "", bloque, flags=re.S)
        selectores = re.findall(r"(?m)^([^\s}@][^{]*)\{", bloque)
        self.assertGreaterEqual(len(selectores), 2)
        for grupo in selectores:
            for sel in grupo.split(","):
                self.assertTrue(sel.strip().startswith('html[data-theme="light"]'), sel.strip())

    def test_v27_boton_pixel_y_estilos_enlazados(self):
        html = self.client.get("/").content.decode()
        self.assertIn("css/v27.css", html)
        self.assertIn("js/v27.js", html)
        self.assertIn("js/tema-pixel.js", html)
        self.assertLess(html.index("js/tema-pixel.js"), html.index("js/tema.js"))
        self.assertIn("data-tema-toggle", html)
        self.assertIn("d777-tema", html)
        self.assertIn("data-tema-toggle", self.client.get("/catalogo/").content.decode())

    def test_v27_tema_js_conserva_el_interruptor_anterior(self):
        from pathlib import Path

        from django.conf import settings

        carpeta = Path(settings.BASE_DIR) / "static" / "js"
        tema = (carpeta / "tema.js").read_text(encoding="utf-8")
        self.assertIn("function Interruptor(btn)", tema)
        self.assertIn("d777TemaPixel", tema)
        pixel = (carpeta / "tema-pixel.js").read_text(encoding="utf-8")
        self.assertIn("window.d777TemaPixel", pixel)
        self.assertIn("d777:tema", pixel)

    def test_v27_tarjetas_y_franjas_del_inicio_siguen_con_su_contenido(self):
        from core.models import TarjetaGuia

        TarjetaGuia.objects.create(etiqueta="Camisetas", titulo="Basicos con caracter", enlace_texto="Ver camisetas", enlace_url="/catalogo/")
        html = self.client.get("/").content.decode()
        self.assertIn('class="guia d-flex"', html)
        self.assertIn("Basicos con caracter", html)
        self.assertIn("Ver camisetas", html)
        self.assertIn('class="bulk"', html)
        self.assertIn('class="cta-final"', html)
        self.assertIn("Renueva tu", html)

    def test_v27_css_modo_claro_solo_con_prefijo(self):
        import re
        from pathlib import Path

        from django.conf import settings

        css = (Path(settings.BASE_DIR) / "static" / "css" / "v27.css").read_text(encoding="utf-8")
        self.assertIn(".guia::before", css)
        self.assertIn("/* MODO CLARO v27", css)
        bloque = css.split("/* MODO CLARO v27", 1)[1]
        bloque = re.sub(r"/\*.*?\*/", "", bloque, flags=re.S)
        selectores = re.findall(r"(?m)^([^\s}@][^{]*)\{", bloque)
        self.assertGreaterEqual(len(selectores), 4)
        for grupo in selectores:
            for sel in grupo.split(","):
                self.assertTrue(sel.strip().startswith('html[data-theme="light"]'), sel.strip())

    def test_v25_paneles_tienen_la_capa_de_efectos(self):
        html = self.client.get("/").content.decode()
        self.assertIn('class="promo__fx"', html)
        self.assertIn("promo__luz", html)
        self.assertIn("promo__aura--a", html)

    def test_v25_portada_con_tildes_bien(self):
        from pathlib import Path

        from django.conf import settings

        txt = (Path(settings.BASE_DIR) / "core" / "templates" / "core" / "home.html").read_text(encoding="utf-8")
        self.assertNotIn("Reci?n", txt)
        self.assertNotIn("cat?logo", txt)
        self.assertNotIn("categor?a", txt)
        self.assertNotIn("?ltimas", txt)

    def test_v25_css_modo_claro_solo_con_prefijo(self):
        import re
        from pathlib import Path

        from django.conf import settings

        css = (Path(settings.BASE_DIR) / "static" / "css" / "v25.css").read_text(encoding="utf-8")
        self.assertIn("/* MODO CLARO v25", css)
        bloque = css.split("/* MODO CLARO v25", 1)[1]
        bloque = re.sub(r"/\*.*?\*/", "", bloque, flags=re.S)
        selectores = re.findall(r"(?m)^([^\s}@][^{]*)\{", bloque)
        self.assertGreaterEqual(len(selectores), 2)
        for grupo in selectores:
            for sel in grupo.split(","):
                self.assertTrue(sel.strip().startswith('html[data-theme="light"]'), sel.strip())

    def test_desktop_header_is_original(self):
        call_command("seed_tienda")
        h = self.client.get("/").content.decode()
        header = h[h.index("<header"):h.index("</header>")]
        self.assertIn("Catálogo", header)
        self.assertIn(">Todo<", header)
        self.assertNotIn("Compra a crédito", header)
        self.assertNotIn("Enviar a", header)
        self.assertNotIn("Elige tu ubicación", header)
        self.assertIn("Buscar prendas", header)
        # el menu movil existe pero fuera del encabezado y solo con boton < lg
        self.assertIn("nav-toggle d-lg-none", header)
        self.assertIn('id="navMenu"', h)

    def test_favicon_redirect(self):
        r = self.client.get("/favicon.ico")
        self.assertEqual(r.status_code, 301)
        self.assertIn("favicon.svg", r["Location"])

    def test_custom_404(self):
        r = self.client.get("/esto-no-existe/")
        self.assertEqual(r.status_code, 404)
        self.assertContains(r, "No encontramos esa página", status_code=404)

    @override_settings(SITE_WHATSAPP_NUMBER="573001234567")
    def test_ask_whatsapp_button_on_product(self):
        p = make_product("Camiseta Ask")
        r = self.client.get(p.get_absolute_url())
        self.assertContains(r, "https://wa.me/573001234567?text=Hola%2C%20quiero%20informaci%C3%B3n")
        self.assertContains(r, "Preguntar por esta prenda")


class CartAndCheckoutTests(TestCase):
    def setUp(self):
        self.p = make_product()
        self.user = User.objects.create_user("ana", "ana@x.co", "pass12345!")
        self.s = self.p.sizes.first()

    def add(self, **extra):
        data = {"quantity": "2", "color_id": self.p.default_color.id, **extra}
        return self.client.post(reverse("orders:add_to_cart", args=[self.p.id]), data, follow=True)

    def test_size_required(self):
        r = self.add()
        self.assertContains(r, "Elige una talla")
        self.assertEqual(self.client.get(reverse("orders:cart_detail")).context["cart"].__len__(), 0)

    def test_sold_out_size_rejected(self):
        self.s.is_available = False
        self.s.save()
        self.assertContains(self.add(size_id=self.s.id), "agotada")

    @override_settings(SITE_WHATSAPP_NUMBER="")
    def test_add_and_checkout_without_whatsapp(self):
        r = self.add(size_id=self.s.id)
        self.assertContains(r, "$160.000")
        self.client.login(username="ana", password="pass12345!")
        # sin aceptar terminos no crea pedido
        data = {"customer_phone": "3001112233", "address": "Calle 1", "payment_method": "ADDI"}
        r = self.client.post(reverse("orders:checkout"), data)
        self.assertContains(r, "aceptar los términos")
        self.assertEqual(Order.objects.count(), 0)
        r = self.client.post(reverse("orders:checkout"), {**data, "accept_terms": "on"})
        order = Order.objects.get()
        self.assertRedirects(r, reverse("orders:order_confirmation", args=[order.id]))
        item = order.items.get()
        self.assertEqual((item.size_name, item.quantity, order.total), ("S", 2, Decimal("160000")))
        self.assertContains(self.client.get(r.url), "Pedido")

    @override_settings(SITE_WHATSAPP_NUMBER="573001234567")
    def test_checkout_whatsapp_redirect_has_size(self):
        self.add(size_id=self.s.id)
        self.client.login(username="ana", password="pass12345!")
        r = self.client.post(reverse("orders:checkout"), {"customer_phone": "300", "address": "x", "payment_method": "SISTECREDITO", "accept_terms": "on"})
        self.assertTrue(r.url.startswith("https://wa.me/573001234567"))
        self.assertIn("talla%20S", r.url)

    def test_confirmation_is_private(self):
        order = Order.objects.create(user=self.user, customer_name="Ana", customer_phone="1", address="x", payment_method="WOMPI", total=1)
        User.objects.create_user("otro", password="pass12345!")
        self.client.login(username="otro", password="pass12345!")
        self.assertEqual(self.client.get(reverse("orders:order_confirmation", args=[order.id])).status_code, 404)


@override_settings(WOMPI_EVENTS_SECRET="secreto_eventos", WOMPI_INTEGRITY_SECRET="secreto_int", WOMPI_PUBLIC_KEY="pub_test_x", SITE_URL="https://x.onrender.com")
class WompiTests(TestCase):
    def setUp(self):
        self.order = Order.objects.create(customer_name="Ana", customer_phone="1", address="x", payment_method="WOMPI", total=Decimal("150000"))

    def event(self, status="APPROVED", amount=15000000, secret="secreto_eventos"):
        ts = 1700000000
        tx = {"id": "tx-1", "status": status, "amount_in_cents": amount, "reference": f"diferent777-{self.order.id}"}
        raw = f"tx-1{status}{amount}{ts}{secret}"
        return {"event": "transaction.updated", "data": {"transaction": tx}, "timestamp": ts,
                "signature": {"properties": ["transaction.id", "transaction.status", "transaction.amount_in_cents"],
                              "checksum": hashlib.sha256(raw.encode()).hexdigest()}}

    def post(self, ev):
        return self.client.post("/pagos/wompi/eventos/", json.dumps(ev), content_type="application/json")

    def test_checkout_url_signed(self):
        from payments import wompi
        url = wompi.build_checkout_url(self.order)
        sig = hashlib.sha256(f"diferent777-{self.order.id}15000000COPsecreto_int".encode()).hexdigest()
        self.assertIn(sig, url)
        self.assertIn("https%3A%2F%2Fx.onrender.com%2Fcarrito%2Fconfirmacion", url)

    def test_approved_marks_paid(self):
        self.assertEqual(self.post(self.event()).status_code, 200)
        self.order.refresh_from_db()
        self.assertEqual((self.order.status, self.order.wompi_transaction_id), ("PAID", "tx-1"))

    def test_bad_signature_rejected(self):
        self.assertEqual(self.post(self.event(secret="malo")).status_code, 403)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "PENDING")

    def test_amount_mismatch_ignored(self):
        self.post(self.event(amount=100))
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "PENDING")

    def test_declined_marks_failed_but_never_downgrades_paid(self):
        self.post(self.event("DECLINED"))
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "FAILED")
        self.post(self.event("APPROVED"))
        self.post(self.event("DECLINED"))
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "PAID")
