from django.urls import path

from . import views

app_name = "catalog"

urlpatterns = [
    path("", views.category_list, name="category_list"),
    path("buscar/", views.product_search, name="product_search"),
    path("look/<int:pk>/", views.look_detail, name="look_detail"),
    path("look/<int:pk>/agregar/", views.look_add_to_cart, name="look_add_to_cart"),
    path("producto/<slug:slug>/", views.product_detail, name="product_detail"),
    path("producto/<slug:slug>/resena/", views.add_review, name="add_review"),
    path("<slug:slug>/", views.category_detail, name="category_detail"),
]
