from django.conf import settings
from django.db import models

from catalog.models import Product, ProductColor, ProductSize


class Order(models.Model):
    STATUS_PENDING = "PENDING"
    STATUS_PAID = "PAID"
    STATUS_FAILED = "FAILED"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pendiente"),
        (STATUS_PAID, "Pagado"),
        (STATUS_FAILED, "Fallido"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
        verbose_name="Cliente registrado",
    )
    customer_name = models.CharField("Nombre del cliente", max_length=150)
    customer_phone = models.CharField("Telefono", max_length=20)
    customer_email = models.EmailField("Correo", blank=True)
    address = models.CharField("Direccion de entrega", max_length=250)
    payment_method = models.CharField(
        "Metodo de pago",
        max_length=20,
        choices=[("WOMPI", "Wompi"), ("SISTECREDITO", "Sistecredito"), ("ADDI", "Addi")],
    )
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_PENDING)
    wompi_transaction_id = models.CharField(max_length=100, blank=True)
    accepted_terms = models.BooleanField("Aceptó términos y tratamiento de datos", default=False)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Pedido"
        verbose_name_plural = "Pedidos"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Pedido #{self.pk} - {self.customer_name}"

    def recalculate_total(self):
        self.total = sum(item.subtotal for item in self.items.all())
        self.save(update_fields=["total"])


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    color = models.ForeignKey(ProductColor, on_delete=models.PROTECT, null=True, blank=True)
    size = models.ForeignKey(ProductSize, on_delete=models.SET_NULL, null=True, blank=True)
    size_name = models.CharField("Talla", max_length=20, blank=True)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)

    @property
    def subtotal(self):
        return self.unit_price * self.quantity

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"
