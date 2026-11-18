from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("registro/", views.signup, name="signup"),
    path("entrar/", views.CustomerLoginView.as_view(), name="login"),
    path("salir/", views.CustomerLogoutView.as_view(), name="logout"),
]
