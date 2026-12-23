from django.conf import settings
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.contrib.staticfiles.storage import staticfiles_storage
from django.shortcuts import redirect
from django.urls import include, path

from core import views as core_views
from core.sitemaps import SITEMAPS

admin.site.site_header = "Diferent 777 · Panel de administración"
admin.site.site_title = "Diferent 777"
admin.site.index_title = "Gestiona tu tienda"



def favicon(request):
    return redirect(staticfiles_storage.url("img/favicon.svg"), permanent=True)


urlpatterns = [
    path("favicon.ico", favicon, name="favicon"),
    path("pagos/", include("payments.urls")),
    path("newsletter/", core_views.newsletter_subscribe, name="newsletter_subscribe"),
    path(settings.ADMIN_URL, admin.site.urls),
    path("sitemap.xml", sitemap, {"sitemaps": SITEMAPS}, name="sitemap"),
    path("robots.txt", core_views.robots_txt, name="robots_txt"),
    path("", include("core.urls")),
    path("catalogo/", include("catalog.urls")),
    path("carrito/", include("orders.urls")),
    path("cuenta/", include("accounts.urls")),
]
