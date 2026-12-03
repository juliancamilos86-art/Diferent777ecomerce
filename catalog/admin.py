from django.contrib import admin
from django.utils.html import format_html
from django.utils import timezone

from .models import Category, Product, ProductColor, ProductGalleryImage, Banner, Review, Promotion, ProductSize


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "order", "icon_preview")
    list_editable = ("order",)
    prepopulated_fields = {"slug": ("name",)}

    def icon_preview(self, obj):
        if obj.icon:
            return format_html('<img src="{}" style="width: 50px; height: 50px; object-fit: cover; border-radius: 8px;" />', obj.icon.url)
        return "-"
    icon_preview.short_description = "Icono"


class ProductColorInline(admin.TabularInline):
    model = ProductColor
    extra = 1


class ProductSizeInline(admin.TabularInline):
    model = ProductSize
    extra = 3


class GalleryInline(admin.TabularInline):
    model = ProductGalleryImage
    extra = 2


@admin.register(ProductColor)
class ProductColorAdmin(admin.ModelAdmin):
    """Aqui se agregan las fotos extra (galeria) de cada color."""

    list_display = ("product", "name", "hex_code", "is_default")
    list_filter = ("product__category",)
    search_fields = ("product__name", "name")
    inlines = [GalleryInline]


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price", "is_on_offer", "destacado", "is_active", "image_preview")
    list_filter = ("category", "is_on_offer", "destacado", "is_active")
    list_editable = ("is_on_offer", "destacado", "is_active")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [ProductColorInline, ProductSizeInline]
    search_fields = ("name", "description")

    def image_preview(self, obj):
        if obj.default_color:
            return format_html('<img src="{}" style="width: 50px; height: 50px; object-fit: cover; border-radius: 8px;" />', obj.default_color.image.url)
        return "-"
    image_preview.short_description = "Imagen"


@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display = ("title", "subtitle", "is_active", "order", "image_preview")
    list_editable = ("is_active", "order")
    list_filter = ("is_active",)
    search_fields = ("title", "subtitle")

    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="width: 120px; height: 60px; object-fit: cover; border-radius: 8px;" />', obj.image.url)
        return "-"
    image_preview.short_description = "Vista previa"


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("product", "user", "rating", "is_approved", "created_at")
    list_filter = ("is_approved", "rating")
    search_fields = ("product__name", "user__username", "comment")


@admin.register(Promotion)
class PromotionAdmin(admin.ModelAdmin):
    list_display = ("name", "percent", "starts_at", "ends_at", "is_active", "estado")
    list_editable = ("is_active",)
    list_filter = ("is_active",)
    search_fields = ("name",)
    filter_horizontal = ("products", "categories")

    def estado(self, obj):
        now = timezone.now()
        if not obj.is_active:
            return "Pausada"
        if now < obj.starts_at:
            return "Programada"
        if now > obj.ends_at:
            return "Terminada"
        return "En curso"
    estado.short_description = "Estado"


# --- Looks: foto del modelo con un numero sobre cada prenda (v13) ---
from django.db.models import Count  # noqa: E402

from .models import Look, LookItem  # noqa: E402


class LookItemInline(admin.TabularInline):
    model = LookItem
    extra = 3
    fields = ("product", "label", "pos_x", "pos_y", "order")


@admin.register(Look)
class LookAdmin(admin.ModelAdmin):
    list_display = ("miniatura", "__str__", "category", "num_prendas", "is_active", "order")
    list_display_links = ("miniatura", "__str__")
    list_editable = ("is_active", "order")
    list_filter = ("category", "is_active")
    list_select_related = ("category",)
    fields = ("category", "title", "image", "is_active", "order", "ubicar_numeros")
    readonly_fields = ("ubicar_numeros",)
    inlines = [LookItemInline]

    class Media:
        css = {"all": ("css/admin-look.css",)}
        js = ("js/admin-look.js",)

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_n=Count("items"))

    @admin.display(description="Foto")
    def miniatura(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="width:48px;height:60px;object-fit:cover;border-radius:6px;">',
                obj.image.build_url(width=120, crop="limit"),
            )
        return "-"

    @admin.display(description="Prendas", ordering="_n")
    def num_prendas(self, obj):
        return getattr(obj, "_n", 0)

    @admin.display(description="Ubicar los n\u00fameros")
    def ubicar_numeros(self, obj):
        if not obj or not obj.pk or not obj.image:
            return (
                "Primero sube la foto del modelo, agrega las prendas abajo y pulsa "
                "\u00abGuardar y continuar editando\u00bb. Luego ubicas cada n\u00famero con un clic sobre la foto."
            )
        return format_html(
            '<div class="lookpick" data-lookpick><img src="{}" alt="Foto del look" draggable="false">'
            '<div class="lookpick__dots" data-lookpick-dots></div></div>'
            '<p class="lookpick__help" data-lookpick-help>1) Haz clic en la fila de una prenda (tabla de abajo). '
            '2) Haz clic en la foto justo sobre esa prenda: su n\u00famero queda ah\u00ed. '
            '3) Repite con cada prenda y pulsa Guardar. Puedes volver a hacer clic para moverlo.</p>',
            obj.image.build_url(width=900, crop="limit"),
        )
