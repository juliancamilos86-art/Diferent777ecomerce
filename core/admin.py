from django.contrib import admin

from .models import BannerPromo, ConfiguracionSitio, PaginaInformativa, Suscriptor, TarjetaGuia


@admin.register(ConfiguracionSitio)
class ConfiguracionSitioAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        # Solo permitir un registro (singleton)
        return not ConfiguracionSitio.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(BannerPromo)
class BannerPromoAdmin(admin.ModelAdmin):
    list_display = ("titulo", "orden", "activo")
    list_editable = ("orden", "activo")


@admin.register(TarjetaGuia)
class TarjetaGuiaAdmin(admin.ModelAdmin):
    list_display = ("titulo", "etiqueta", "orden", "activo")
    list_editable = ("orden", "activo")


@admin.register(PaginaInformativa)
class PaginaInformativaAdmin(admin.ModelAdmin):
    list_display = ("titulo", "slug", "orden", "activa")
    list_editable = ("orden", "activa")
    prepopulated_fields = {"slug": ("titulo",)}


@admin.register(Suscriptor)
class SuscriptorAdmin(admin.ModelAdmin):
    list_display = ("email", "creado")
    search_fields = ("email",)
    readonly_fields = ("creado",)


from .models import MedioPago

@admin.register(MedioPago)
class MedioPagoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "activo", "imagen")
    list_editable = ("activo",)
