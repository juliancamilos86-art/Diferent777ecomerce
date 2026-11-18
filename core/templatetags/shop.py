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
