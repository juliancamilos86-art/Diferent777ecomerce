from django.conf import settings
from django.utils.text import slugify

from catalog.models import Category

LEGAL_SLUGS = ("politica-de-privacidad", "politica-de-cookies", "garantias", "terminos-y-condiciones")

from .models import ConfiguracionSitio, PaginaInformativa


def site_settings(request):
    """
    Variables globales para todas las plantillas: la configuracion editable del
    admin (config) y los datos del negocio definidos en settings.py.
    """
    try:
        config = ConfiguracionSitio.objects.first()
        paginas = list(PaginaInformativa.objects.filter(activa=True))
        categorias_nav = list(Category.objects.all()[:6])
    except Exception:
        config, paginas, categorias_nav = None, [], []  # por ejemplo, antes de aplicar migraciones
    texto_pagos = (config.medios_pago if config and config.medios_pago else "Addi, Sistecrédito, Tarjeta crédito / débito, PSE, Pago con asesor")
    medios_pago = [{"nombre": m.strip(), "slug": slugify(m)} for m in texto_pagos.split(",") if m.strip()]
    pagina_credito = next((p for p in paginas if p.slug == "compra-a-credito"), None)
    paginas_legales = [p for p in paginas if p.slug in LEGAL_SLUGS]
    return {
        "config": config,
        "ubicacion": request.session.get("ubicacion"),
        "paginas_legales": paginas_legales,
        "paginas_footer": paginas,
        "nav_categories": categorias_nav,
        "medios_pago": medios_pago,
        "pagina_credito": pagina_credito,
        "site_name": settings.SITE_NAME,
        "site_tagline": settings.SITE_TAGLINE,
        "site_address": settings.SITE_ADDRESS,
        "site_whatsapp_number": settings.SITE_WHATSAPP_NUMBER,
        "site_whatsapp_message": settings.SITE_WHATSAPP_MESSAGE,
        "site_phone": settings.SITE_PHONE,
        "site_facebook_url": settings.SITE_FACEBOOK_URL,
        "site_instagram_url": settings.SITE_INSTAGRAM_URL,
        "site_tiktok_url": settings.SITE_TIKTOK_URL,
        "site_url": settings.SITE_URL,
    }
