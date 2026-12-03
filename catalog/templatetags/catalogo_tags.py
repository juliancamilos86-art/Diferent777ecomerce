"""Diferent 777 - Catalogo de looks dentro de otras paginas (portada): {% load catalogo_tags %}{% catalogo_inicio %}."""
from django import template

register = template.Library()


@register.inclusion_tag("catalog/includes/catalogo_inicio.html", takes_context=True)
def catalogo_inicio(context):
    from catalog.maniqui import MANIQUI_SVG
    from catalog.views import _escenas_catalogo

    categorias, escenas = _escenas_catalogo()
    return {
        "escenas": escenas,
        "categories": categorias,
        "maniqui_svg": MANIQUI_SVG,
        "site_name": context.get("site_name", "Diferent 777"),
        "request": context.get("request"),
    }
