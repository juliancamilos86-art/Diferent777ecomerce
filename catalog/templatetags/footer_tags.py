"""Diferent 777 - Arte animado del pie de pagina (v25)."""
from django import template

register = template.Library()


@register.inclusion_tag("catalog/includes/footer_arte.html", takes_context=True)
def footer_arte(context):
    """Usa hasta 3 fotos de los banners activos; si no hay ninguna, el arte sale solo con humo y estrellas."""
    fotos = []
    try:
        from catalog.models import Banner

        for banner in Banner.objects.filter(is_active=True)[:3]:
            try:
                url = banner.image.build_url(width=1800, crop="limit", quality="auto", fetch_format="auto")
            except Exception:
                url = ""
            if url:
                fotos.append(url)
    except Exception:
        fotos = []
    return {"fotos": fotos, "nombre": context.get("site_name") or "Diferent 777"}
