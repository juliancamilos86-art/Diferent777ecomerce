"""Diferent 777 - Efecto de los banners: estela que revela otra foto al pasar el mouse (v21)."""
from django import template

register = template.Library()


@register.inclusion_tag("catalog/includes/banners_revelar.html")
def banners_revelar():
    from catalog.models import Banner

    items = []
    for banner in Banner.objects.filter(is_active=True).exclude(imagen_revelar__isnull=True).exclude(imagen_revelar=""):
        if banner.image and banner.imagen_revelar and getattr(banner.image, "public_id", ""):
            items.append(
                {
                    "id": banner.image.public_id,
                    "alt": banner.imagen_revelar.build_url(width=2000, crop="limit", quality="auto", fetch_format="auto"),
                }
            )
    return {"items": items}
