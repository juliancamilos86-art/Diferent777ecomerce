#!/usr/bin/env bash
# Script de build que Render ejecuta antes de arrancar el servicio.
set -o errexit

pip install -r requirements.txt

python manage.py collectstatic --no-input
python manage.py migrate

# Carga categorias, configuracion y paginas de politicas por defecto (no pisa lo editado).
python manage.py seed_tienda

# Crea el superusuario del admin si no existe todavia, usando variables de
# entorno (DJANGO_SUPERUSER_USERNAME / DJANGO_SUPERUSER_PASSWORD /
# DJANGO_SUPERUSER_EMAIL). Usa el ORM de Django, que genera el hash de la
# contrasena correctamente (pbkdf2_sha256) - nunca se guarda en texto plano.
python manage.py shell -c "
import os
from django.contrib.auth import get_user_model

User = get_user_model()
username = os.environ.get('DJANGO_SUPERUSER_USERNAME')
password = os.environ.get('DJANGO_SUPERUSER_PASSWORD')
email = os.environ.get('DJANGO_SUPERUSER_EMAIL', '')

if username and password:
    if User.objects.filter(username=username).exists():
        print(f'El superusuario {username} ya existe, no se modifica.')
    else:
        User.objects.create_superuser(username=username, email=email, password=password)
        print(f'Superusuario {username} creado correctamente.')
else:
    print('DJANGO_SUPERUSER_USERNAME o DJANGO_SUPERUSER_PASSWORD no estan definidas, se omite.')
"
