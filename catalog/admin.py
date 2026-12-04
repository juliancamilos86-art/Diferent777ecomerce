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


# --- Armar looks sobre el maniqui desde el admin (v16, gratis, sin IA) ---
from django.utils.safestring import mark_safe as _mark_safe_v16  # noqa: E402

from .models import Look as _LookV16  # noqa: E402

_BaseLookV16 = admin.site._registry[_LookV16].__class__
_BaseInlineV16 = _BaseLookV16.inlines[0]


class LookItemManiquiInline(_BaseInlineV16):
    fields = tuple(_BaseInlineV16.fields) + ("zona",)


def _campos_v16(campos):
    campos = [c for c in campos if c != "armar_maniqui"]
    pos = campos.index("order") + 1 if "order" in campos else len(campos)
    return tuple(campos[:pos] + ["armar_maniqui"] + campos[pos:])


admin.site.unregister(_LookV16)


@admin.register(_LookV16)
class LookManiquiAdmin(_BaseLookV16):
    fields = _campos_v16(_BaseLookV16.fields)
    readonly_fields = tuple(_BaseLookV16.readonly_fields) + ("armar_maniqui",)
    inlines = [LookItemManiquiInline]

    class Media:
        css = {"all": ("css/admin-maniqui.css",)}
        js = ("js/admin-maniqui.js",)

    @admin.display(description="Armar el look sobre el maniqu\u00ed")
    def armar_maniqui(self, obj):
        from django.utils.html import json_script

        from .maniqui import CAJAS, MANIQUI_SVG, NOMBRES, ORDEN, zona_de
        from .models import Product

        productos = {}
        for p in Product.objects.filter(is_active=True).select_related("category").prefetch_related("colors"):
            color = p.default_color
            if not color:
                continue
            png = getattr(color, "imagen_maniqui", None)
            productos[str(p.pk)] = {
                "nombre": p.name,
                "zona": zona_de(p) or "",
                "img": (png or color.image).build_url(width=600, crop="limit"),
                "mini": color.image.build_url(width=160, crop="limit"),
                "png": bool(png),
            }
        datos = {
            "productos": productos,
            "zonas": [{"clave": z, "nombre": NOMBRES[z], "caja": CAJAS[z]} for z in ORDEN],
        }
        if obj and obj.pk and obj.image:
            aviso = "Este look usa la foto del modelo. Para armarlo sobre el maniqu\u00ed, borra la foto (casilla Limpiar) y guarda."
        else:
            aviso = "Elige una prenda por zona. Se agrega sola en la tabla de abajo; luego pulsa Guardar."
        return format_html(
            '<div class="mqa" data-maniqui>'
            '<div class="mqa__escena"><div class="mqa__maniqui">{}<div class="mqa__capas" data-mqa-capas></div></div></div>'
            '<div class="mqa__panel"><p class="mqa__aviso" data-mqa-aviso>{}</p>'
            '<div class="mqa__tabs" data-mqa-tabs></div><div class="mqa__galeria" data-mqa-galeria></div></div>'
            "</div>{}",
            _mark_safe_v16(MANIQUI_SVG),
            aviso,
            json_script(datos, "maniqui-productos"),
        )


# --- Vitrina de la portada: modelo con 2 looks (v20) ---
from .models import Vitrina  # noqa: E402


@admin.register(Vitrina)
class VitrinaAdmin(admin.ModelAdmin):
    list_display = ("__str__", "look_a", "look_b", "is_active", "order")
    list_editable = ("is_active", "order")
    fieldsets = (
        ("Looks (mismo modelo, misma pose)", {"fields": ("look_a", "look_b", "vista_previa")}),
        ("Textos del look A", {"fields": ("titulo_a", "etiqueta_a", "descripcion_a")}),
        ("Textos del look B", {"fields": ("titulo_b", "etiqueta_b", "descripcion_b")}),
        ("Publicaci\u00f3n", {"fields": ("is_active", "order")}),
    )
    readonly_fields = ("vista_previa",)

    @admin.display(description="Vista previa")
    def vista_previa(self, obj):
        if not obj or not obj.pk:
            return "Guarda para ver las dos fotos lado a lado."
        partes = []
        for etiqueta, look in (("A", obj.look_a), ("B", obj.look_b)):
            if look and look.image:
                partes.append(format_html(
                    '<figure style="display:inline-block;margin:0 12px 0 0;text-align:center">'
                    '<img src="{}" style="height:220px;border-radius:8px;background:#101018"><figcaption>Look {}</figcaption></figure>',
                    look.image.build_url(height=440, crop="limit"), etiqueta,
                ))
        from django.utils.safestring import mark_safe

        return mark_safe("".join(str(p) for p in partes)) if partes else "Los looks no tienen foto."


# --- Banner: imagen que se revela con el mouse (v21) ---
from .models import Banner as _BannerV21  # noqa: E402

_banner_admin_v21 = admin.site._registry.get(_BannerV21)
if _banner_admin_v21 is not None:
    _clase_v21 = _banner_admin_v21.__class__
    if _clase_v21.fieldsets:
        _clase_v21.fieldsets = tuple(_clase_v21.fieldsets) + (
            ("Efecto al pasar el mouse", {"fields": ("imagen_revelar",)}),
        )
    elif _clase_v21.fields and "imagen_revelar" not in _clase_v21.fields:
        _clase_v21.fields = tuple(_clase_v21.fields) + ("imagen_revelar",)
