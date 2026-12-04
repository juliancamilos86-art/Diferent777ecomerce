"""Diferent 777 - Arte del pie de pagina (v26).

La escena nocturna la dibuja static/js/pie.js. Si guardas tu propia pintura como
static/img/arte-pie.jpg (o .webp / .png), el pie la usa en lugar de la escena.
"""
from functools import lru_cache

from django import template
from django.templatetags.static import static

register = template.Library()

NOMBRES = ("img/arte-pie.jpg", "img/arte-pie.jpeg", "img/arte-pie.webp", "img/arte-pie.png")


@lru_cache(maxsize=1)
def _imagen_propia():
    try:
        from django.contrib.staticfiles import finders

        for nombre in NOMBRES:
            if finders.find(nombre):
                return static(nombre)
    except Exception:
        return ""
    return ""


@register.inclusion_tag("catalog/includes/footer_arte.html")
def footer_arte():
    return {"imagen": _imagen_propia()}
