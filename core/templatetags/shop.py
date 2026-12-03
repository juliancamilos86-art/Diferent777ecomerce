from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()


@register.filter
def cop(value):
    """Formatea un precio en pesos colombianos: 849900 -> $849.900"""
    try:
        n = int(Decimal(str(value)).quantize(Decimal("1")))
    except (InvalidOperation, ValueError, TypeError):
        return ""
    return "$" + f"{n:,}".replace(",", ".")


@register.filter
def cdn(resource, spec="w_640"):
    """Version liviana de una imagen de Cloudinary: {{ foto|cdn:"w_520" }} -> ancho maximo 520 px."""
    try:
        ancho = int(str(spec).replace("w_", ""))
        return resource.build_url(width=ancho, crop="limit", quality="auto", fetch_format="auto")
    except Exception:
        return getattr(resource, "url", "")
