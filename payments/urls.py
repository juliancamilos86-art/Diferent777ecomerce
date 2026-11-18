from django.urls import path

from . import views

app_name = "payments"

urlpatterns = [
    path("wompi/eventos/", views.wompi_events, name="wompi_events"),
    path("addi/retorno/", views.retorno_addi, name="addi_retorno"),
    path("sistecredito/retorno/", views.retorno_sistecredito, name="sistecredito_retorno"),
    path("addi/<int:order_id>/", views.iniciar_pago_addi, name="addi"),
    path("sistecredito/<int:order_id>/", views.iniciar_pago_sistecredito, name="sistecredito"),
]
