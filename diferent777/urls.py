from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path

from core import views as core_views
from core.sitemaps import SITEMAPS

admin.site.site_header = "Diferent 777 · Panel de administración"
admin.site.site_title = "Diferent 777"
admin.site.index_title = "Gestiona tu tienda"

urlpatterns = [
    path("pagos/", include("payments.urls")),
    path("newsletter/", core_views.newsletter_subscribe, name="newsletter_subscribe"),
    path("admin/", admin.site.urls),
    path("sitemap.xml", sitemap, {"sitemaps": SITEMAPS}, name="sitemap"),
    path("robots.txt", core_views.robots_txt, name="robots_txt"),
    path("", include("core.urls")),
    path("catalogo/", include("catalog.urls")),
    path("carrito/", include("orders.urls")),
    path("cuenta/", include("accounts.urls")),
]
