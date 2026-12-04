from django.conf import settings
from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.urls import reverse
from cloudinary.models import CloudinaryField


class Category(models.Model):
    """Categoria de producto: camisetas, hoodies, pantalones, gorras, accesorios..."""

    name = models.CharField("Nombre", max_length=80)
    slug = models.SlugField("Slug", unique=True)
    description = models.TextField("Descripcion", blank=True)
    order = models.PositiveIntegerField("Orden de aparicion", default=0)
    icon = CloudinaryField("Icono", blank=True, null=True)

    class Meta:
        verbose_name = "Categoria"
        verbose_name_plural = "Categorias"
        ordering = ["order", "name"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("catalog:category_detail", args=[self.slug])


class Product(models.Model):
    """Una prenda del catalogo (ej: 'Camiseta oversize 777')."""

    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name="products", verbose_name="Categoria"
    )
    name = models.CharField("Nombre", max_length=140)
    slug = models.SlugField("Slug", unique=True)
    description = models.TextField("Descripcion", blank=True)
    price = models.DecimalField("Precio", max_digits=12, decimal_places=2)
    is_on_offer = models.BooleanField("En oferta", default=False)
    offer_price = models.DecimalField(
        "Precio de oferta", max_digits=12, decimal_places=2, null=True, blank=True
    )
    is_active = models.BooleanField("Activo", default=True)
    destacado = models.BooleanField(
        "Destacado en la portada", default=False,
        help_text="Aparece en la fila de fichas que sube sobre el banner de la portada.",
    )
    created_at = models.DateTimeField("Creado", auto_now_add=True)

    class Meta:
        verbose_name = "Producto"
        verbose_name_plural = "Productos"
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("catalog:product_detail", args=[self.slug])

    @property
    def best_promotion(self):
        """Mejor promocion vigente (por fechas) que aplica a este producto o a su categoria."""
        if not hasattr(self, "_best_promo"):
            now = timezone.now()
            self._best_promo = (
                Promotion.objects.filter(is_active=True, starts_at__lte=now, ends_at__gte=now)
                .filter(Q(products=self) | Q(categories=self.category_id))
                .distinct()
                .order_by("-percent")
                .first()
            )
        return self._best_promo

    @property
    def current_price(self):
        """El menor entre: precio normal, precio de oferta manual y precio con promocion."""
        candidates = [self.price]
        if self.is_on_offer and self.offer_price:
            candidates.append(self.offer_price)
        promo = self.best_promotion
        if promo:
            candidates.append((self.price * (100 - promo.percent) / 100).quantize(Decimal("1")))
        return min(candidates)

    @property
    def has_discount(self):
        return self.current_price < self.price

    @property
    def discount_percent(self):
        if not self.has_discount:
            return 0
        return int(round((1 - self.current_price / self.price) * 100))

    @property
    def available_sizes(self):
        return [sz for sz in self.sizes.all()]

    @property
    def has_sizes(self):
        return bool(self.available_sizes)

    @property
    def default_color(self):
        colors = list(self.colors.all())  # reutiliza el prefetch cuando existe (evita una consulta por producto)
        return next((c for c in colors if c.is_default), colors[0] if colors else None)

    @property
    def average_rating(self):
        approved = self.reviews.filter(is_approved=True)
        if not approved:
            return None
        return round(sum(r.rating for r in approved) / approved.count(), 1)

    @property
    def approved_reviews(self):
        return self.reviews.filter(is_approved=True)


class ProductColor(models.Model):
    """
    Cada color disponible de un producto, con su propia imagen.
    Al seleccionar el color en la ficha de producto, el JS cambia la
    imagen mostrada por la de este registro (ver static/js/color-switch.js).
    """

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="colors")
    name = models.CharField("Nombre del color", max_length=50)
    hex_code = models.CharField(
        "Codigo hex (para el swatch)", max_length=7, help_text="Ej: #1B2A4A"
    )
    image = CloudinaryField("Imagen", folder="diferent777/productos")
    is_default = models.BooleanField("Color por defecto", default=False)
    imagen_maniqui = CloudinaryField(
        "Foto sin fondo para el maniqu\u00ed (PNG, opcional)", folder="diferent777/maniqui", blank=True, null=True,
        help_text="Si la subes, la prenda se ve puesta sobre el maniqu\u00ed. Sin ella se muestra la foto normal.",
    )
    order = models.PositiveIntegerField("Orden", default=0)

    class Meta:
        verbose_name = "Color de producto"
        verbose_name_plural = "Colores de producto"
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.product.name} - {self.name}"


class ProductSize(models.Model):
    """Talla de una prenda (S, M, L, XL, 28, 30...). Se puede marcar como agotada."""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="sizes")
    name = models.CharField("Talla", max_length=20, help_text="Ej: S, M, L, XL, 30, Única")
    is_available = models.BooleanField("Disponible", default=True)
    order = models.PositiveIntegerField("Orden", default=0)

    class Meta:
        verbose_name = "Talla"
        verbose_name_plural = "Tallas"
        ordering = ["order", "id"]
        unique_together = ("product", "name")

    def __str__(self):
        return f"{self.product.name} - {self.name}"


class ProductGalleryImage(models.Model):
    """Imagenes adicionales de un color especifico (galeria secundaria)."""

    color = models.ForeignKey(ProductColor, on_delete=models.CASCADE, related_name="gallery")
    image = CloudinaryField("Imagen", folder="diferent777/galeria")
    order = models.PositiveIntegerField("Orden", default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"Galeria de {self.color}"


class Banner(models.Model):
    """Banner de oferta llamativo mostrado en el home."""

    title = models.CharField("Titulo", max_length=120)
    subtitle = models.CharField("Subtitulo", max_length=200, blank=True)
    etiqueta = models.CharField("Etiqueta (ej: MÁS VENDIDO, NUEVO)", max_length=30, blank=True, default="OFERTA")
    image = CloudinaryField("Imagen", folder="diferent777/banners")
    imagen_revelar = CloudinaryField(
        "Imagen que se revela con el mouse (opcional)", folder="diferent777/banners", blank=True, null=True,
        help_text="El mismo banner con otro look: mismo modelo, misma pose, mismo encuadre y mismo tama\u00f1o. "
        "Al pasar el mouse se dibuja una estela brillante que la deja ver.",
    )
    link_url = models.CharField("Enlace al hacer click", max_length=200, blank=True)
    is_active = models.BooleanField("Activo", default=True)
    order = models.PositiveIntegerField("Orden", default=0)

    class Meta:
        verbose_name = "Banner"
        verbose_name_plural = "Banners"
        ordering = ["order", "id"]

    def __str__(self):
        return self.title


class Review(models.Model):
    """
    Comentario/resena de un cliente sobre un producto, con calificacion
    de 1 a 5 estrellas. Solo usuarios autenticados (clientes registrados
    via la app accounts) pueden dejar una resena, y solo una por producto.
    """

    RATING_CHOICES = [(i, f"{i} estrella{'s' if i != 1 else ''}") for i in range(1, 6)]

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="reviews")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="product_reviews"
    )
    rating = models.PositiveSmallIntegerField("Calificacion", choices=RATING_CHOICES, default=5)
    comment = models.TextField("Comentario")
    image = models.ImageField(upload_to='reviews/', blank=True, null=True, verbose_name='Imagen de la reseña')
    created_at = models.DateTimeField("Fecha", auto_now_add=True)
    is_approved = models.BooleanField(
        "Aprobado",
        default=True,
        help_text="Desmarca para ocultar un comentario del sitio publico sin borrarlo.",
    )

    class Meta:
        verbose_name = "Reseña"
        verbose_name_plural = "Reseñas"
        ordering = ["-created_at"]
        

    def __str__(self):
        return f"Reseña de {self.user.username} en {self.product.name}"

    @property
    def stars(self):
        return "⭐" * self.rating


class Promotion(models.Model):
    """
    Descuento por porcentaje con fechas de inicio y fin. Aplica a los productos
    elegidos y/o a todos los productos de las categorias elegidas. Una promocion
    sin productos ni categorias no aplica a nada. Si un producto cae en varias
    promociones vigentes, gana la de mayor porcentaje. El precio con descuento
    se usa tambien en el carrito y en el cobro.
    """

    name = models.CharField("Nombre de la promocion", max_length=120)
    percent = models.PositiveSmallIntegerField(
        "Descuento (%)", validators=[MinValueValidator(1), MaxValueValidator(90)]
    )
    products = models.ManyToManyField(
        Product, blank=True, related_name="promotions", verbose_name="Productos"
    )
    categories = models.ManyToManyField(
        Category,
        blank=True,
        related_name="promotions",
        verbose_name="Categorias completas",
        help_text="Todos los productos de estas categorias entran en la promocion.",
    )
    starts_at = models.DateTimeField("Inicio")
    ends_at = models.DateTimeField("Fin")
    is_active = models.BooleanField("Activa", default=True)
    show_countdown = models.BooleanField("Mostrar cuenta regresiva en el inicio", default=True)

    class Meta:
        verbose_name = "Promocion"
        verbose_name_plural = "Promociones"
        ordering = ["-starts_at"]

    def __str__(self):
        return f"{self.name} (-{self.percent}%)"

    @property
    def is_running(self):
        now = timezone.now()
        return self.is_active and self.starts_at <= now <= self.ends_at


def attach_promotions(products):
    """
    Calcula la mejor promocion vigente de TODOS los productos con una sola consulta
    y la deja en cada instancia (la misma que usa Product.best_promotion).
    Se usa en los listados para no hacer una consulta por producto.
    """
    products = list(products)
    now = timezone.now()
    promos = list(
        Promotion.objects.filter(is_active=True, starts_at__lte=now, ends_at__gte=now)
        .prefetch_related("products", "categories")
        .order_by("-percent")
    )
    reach = [({p.id for p in promo.products.all()}, {c.id for c in promo.categories.all()}) for promo in promos]
    for product in products:
        product._best_promo = next(
            (promo for promo, (pids, cids) in zip(promos, reach) if product.id in pids or product.category_id in cids),
            None,
        )
    return products


class Look(models.Model):
    """
    Foto de un modelo vistiendo prendas de la tienda (gorra, pantalon, zapatos...).
    En /catalogo/ reemplaza la foto central de su categoria y muestra un numero
    sobre cada prenda; al hacer clic en el numero se ve la prenda.
    """

    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, related_name="looks", null=True, blank=True,
        verbose_name="Categor\u00eda (opcional)",
    )
    title = models.CharField("T\u00edtulo", max_length=120, blank=True, help_text="Opcional. Ej: Look urbano negro.")
    image = CloudinaryField(
        "Foto del modelo", folder="diferent777/looks", blank=True, null=True,
        help_text="Opcional. Si NO subes foto, el look se arma sobre el maniqu\u00ed con las prendas que elijas abajo.",
    )
    is_active = models.BooleanField("Activo", default=True)
    order = models.PositiveIntegerField(
        "Orden", default=0,
        help_text="Si una categor\u00eda tiene varios looks activos, se muestra el de menor orden.",
    )
    created_at = models.DateTimeField("Creado", auto_now_add=True)

    class Meta:
        verbose_name = "Look (modelo con prendas)"
        verbose_name_plural = "Looks (modelos con prendas)"
        ordering = ["order", "-created_at"]

    def __str__(self):
        return self.title or (f"Look de {self.category}" if self.category_id else f"Look {self.pk}")


class LookItem(models.Model):
    """Una prenda que lleva puesta el modelo y la posicion de su numero sobre la foto (en %)."""

    look = models.ForeignKey(Look, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="look_items", verbose_name="Prenda")
    label = models.CharField("Etiqueta", max_length=40, blank=True, help_text="Ej: Gorra, Pantal\u00f3n, Zapatos.")
    pos_x = models.DecimalField(
        "Horizontal (%)", max_digits=5, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    pos_y = models.DecimalField(
        "Vertical (%)", max_digits=5, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    order = models.PositiveIntegerField("Orden", default=0)

    zona = models.CharField(
        "Zona del maniqu\u00ed", max_length=10, default="auto",
        choices=[
            ("auto", "Autom\u00e1tica"),
            ("gorra", "Gorra"),
            ("arriba", "Arriba"),
            ("abajo", "Abajo"),
            ("zapatos", "Zapatos"),
            ("ninguna", "No va en el maniqu\u00ed (accesorio)"),
        ],
    )

    class Meta:
        verbose_name = "Prenda del look"
        verbose_name_plural = "Prendas del look"
        ordering = ["order", "id"]

    def __str__(self):
        return self.label or self.product.name


class Vitrina(models.Model):
    """
    Vitrina de la portada (efecto del video): el mismo modelo con dos looks. Al pasar el mouse
    se revela el otro look en un circulo; con un clic se queda. Cambian titulo, textos, precios y prendas.
    Las dos fotos salen de los Looks elegidos: mismo modelo, misma pose y mismo encuadre.
    """

    look_a = models.ForeignKey(
        "Look", on_delete=models.CASCADE, related_name="vitrinas_a", verbose_name="Look principal (A)",
        help_text="El que se ve primero. Su foto debe ser del modelo con este outfit (ideal PNG sin fondo, 1200 x 1500).",
    )
    look_b = models.ForeignKey(
        "Look", on_delete=models.CASCADE, related_name="vitrinas_b", verbose_name="Look que se revela (B)",
        help_text="Mismo modelo, misma pose y mismo encuadre que el A, con el otro outfit.",
    )
    titulo_a = models.CharField("T\u00edtulo con el look A", max_length=60, default="Nueva colecci\u00f3n urbana",
                                help_text="La primera palabra sale resaltada. Ej: Nueva colecci\u00f3n urbana")
    titulo_b = models.CharField("T\u00edtulo con el look B", max_length=60, default="Nueva colecci\u00f3n verano")
    etiqueta_a = models.CharField("Etiqueta A", max_length=40, blank=True, default="Edici\u00f3n urbana \u00b7 limitada")
    etiqueta_b = models.CharField("Etiqueta B", max_length=40, blank=True, default="Edici\u00f3n verano \u00b7 limitada")
    descripcion_a = models.CharField("Descripci\u00f3n A", max_length=180, blank=True)
    descripcion_b = models.CharField("Descripci\u00f3n B", max_length=180, blank=True)
    is_active = models.BooleanField("Activa", default=True)
    order = models.PositiveIntegerField("Orden", default=0, help_text="Si hay varias activas, se muestra la de menor orden.")

    class Meta:
        verbose_name = "Vitrina de la portada (modelo con 2 looks)"
        verbose_name_plural = "Vitrinas de la portada (modelo con 2 looks)"
        ordering = ["order", "-id"]

    def __str__(self):
        return f"{self.titulo_a} / {self.titulo_b}"

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.look_a_id and self.look_a_id == self.look_b_id:
            raise ValidationError("Elige dos looks distintos (A y B).")
        for campo in ("look_a", "look_b"):
            look = getattr(self, campo, None) if getattr(self, campo + "_id", None) else None
            if look is not None and not look.image:
                raise ValidationError({campo: "Este look no tiene foto del modelo. Sube la foto en el look."})
