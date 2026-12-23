import time

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core import signing

SAL_REGISTRO = "d777-registro-v30"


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

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Marca de tiempo firmada (v30): la plantilla la manda oculta y clean() la revisa.
        self.marca = signing.dumps(str(time.time()), salt=SAL_REGISTRO)

    def clean(self):
        cleaned = super().clean()
        # Proteccion anti-bots del registro (v30), sin captcha:
        # 1) campo trampa "website": invisible para personas, los bots lo llenan.
        if (self.data.get("website") or "").strip():
            raise forms.ValidationError("No pudimos crear la cuenta. Intenta de nuevo.")
        # 2) la marca de tiempo debe ser autentica, de menos de 2 horas y de hace mas de 3 segundos.
        try:
            creado = float(signing.loads(self.data.get("form_ts", ""), salt=SAL_REGISTRO, max_age=7200))
        except (signing.BadSignature, ValueError, TypeError):
            raise forms.ValidationError("El formulario vencio. Recarga la pagina e intentalo de nuevo.")
        if time.time() - creado < 3:
            raise forms.ValidationError("Fue demasiado rapido. Espera un momento e intentalo de nuevo.")
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.is_staff = False
        user.is_superuser = False
        if commit:
            user.save()
        return user
