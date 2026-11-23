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
