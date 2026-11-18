from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


class CustomerSignUpForm(UserCreationForm):
    """
    Formulario de registro para CLIENTES del sitio (no confundir con el
    admin). Reutiliza el modelo de usuario estandar de Django, pero estos
    usuarios se crean siempre con is_staff=False, is_superuser=False, asi
    que nunca pueden entrar a /admin/.
    """

    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2"]

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.is_staff = False
        user.is_superuser = False
        if commit:
            user.save()
        return user
