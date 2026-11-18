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
