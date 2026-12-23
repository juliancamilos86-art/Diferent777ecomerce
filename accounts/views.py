from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.urls import reverse_lazy

from .forms import CustomerSignUpForm


def signup(request):
    if request.user.is_authenticated:
        return redirect("core:home")

    if request.method == "POST":
        form = CustomerSignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            # v30: con django-axes hay dos backends; se indica cual inicia la sesion
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            messages.success(request, f"Bienvenido, {user.username}. Tu cuenta fue creada.")
            return redirect("core:home")
    else:
        form = CustomerSignUpForm()

    return render(request, "accounts/signup.html", {"form": form})


class CustomerLoginView(LoginView):
    template_name = "accounts/login.html"
    redirect_authenticated_user = True


class CustomerLogoutView(LogoutView):
    next_page = reverse_lazy("core:home")
