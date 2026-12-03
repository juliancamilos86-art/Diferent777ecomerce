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


@register.inclusion_tag("catalog/includes/vitrina_inicio.html")
def vitrina_inicio():
    """Vitrina de la portada (modelo con 2 looks que se revelan al pasar el mouse)."""
    from decimal import Decimal

    from django.db.models import Prefetch
    from django.urls import reverse

    from catalog.models import LookItem, Vitrina, attach_promotions
    from catalog.views import _armar_look

    vitrina = Vitrina.objects.filter(is_active=True).select_related("look_a", "look_b").first()
    if not vitrina or not vitrina.look_a.image or not vitrina.look_b.image:
        return {"vitrina": None}
    prendas = (
        LookItem.objects.filter(product__is_active=True)
        .select_related("product__category")
        .prefetch_related("product__colors")
    )
    from catalog.models import Look

    looks = {
        lk.pk: lk
        for lk in Look.objects.filter(pk__in=[vitrina.look_a_id, vitrina.look_b_id]).prefetch_related(
            Prefetch("items", queryset=prendas)
        )
    }
    attach_promotions([it.product for lk in looks.values() for it in lk.items.all()])
    estados = []
    for clave, look, titulo, etiqueta, descripcion in (
        ("a", looks[vitrina.look_a_id], vitrina.titulo_a, vitrina.etiqueta_a, vitrina.descripcion_a),
        ("b", looks[vitrina.look_b_id], vitrina.titulo_b, vitrina.etiqueta_b, vitrina.descripcion_b),
    ):
        puntos = _armar_look(look)["puntos"]
        if not descripcion:
            descripcion = " \u00b7 ".join((p["label"] or p["p"].name) for p in puntos[:4])
        palabras = (titulo or "").split(" ", 1)
        estados.append(
            {
                "clave": clave,
                "look": look,
                "imagen": look.image,
                "resaltado": palabras[0],
                "resto": palabras[1] if len(palabras) > 1 else "",
                "etiqueta": etiqueta,
                "nombre": look.title or titulo,
                "descripcion": descripcion,
                "puntos": puntos,
                "total": sum((p["p"].current_price for p in puntos), Decimal("0")),
                "url": reverse("catalog:look_detail", args=[look.pk]),
            }
        )
    return {"vitrina": vitrina, "estados": estados}
