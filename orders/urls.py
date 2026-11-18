from django.urls import path

from . import views

app_name = "orders"

urlpatterns = [
    path("", views.cart_detail, name="cart_detail"),
    path("agregar/<int:product_id>/", views.add_to_cart, name="add_to_cart"),
    path("quitar/<str:key>/", views.remove_from_cart, name="remove_from_cart"),
    path("pagar/", views.checkout, name="checkout"),
    path("confirmacion/<int:order_id>/", views.order_confirmation, name="order_confirmation"),
]
