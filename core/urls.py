from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("p/<slug:slug>/", views.pagina, name="pagina"),
    path("ubicacion/", views.ubicacion, name="ubicacion"),
    path("mapa-del-sitio/", views.mapa_del_sitio, name="mapa"),
]
