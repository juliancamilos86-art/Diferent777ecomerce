from django.conf import settings
from django.utils.text import slugify
from catalog.models import Category
from .models import ConfiguracionSitio, PaginaInformativa, MedioPago
from .rendimiento import conectar_senales, datos_globales

conectar_senales()

LEGAL_SLUGS = ("politica-de-privacidad", "politica-de-cookies", "garantias", "terminos-y-condiciones")

def site_settings(request):
    try:
        config, paginas, categorias_nav, medios_pago = datos_globales(lambda: (
            ConfiguracionSitio.objects.first(),
            list(PaginaInformativa.objects.filter(activa=True)),
            list(Category.objects.all()[:6]),
            list(MedioPago.objects.filter(activo=True)),
        ))
    except Exception:
        config, paginas, categorias_nav, medios_pago = None, [], [], []
        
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
        "site_tagline": getattr(settings, "SITE_TAGLINE", ""),
        "site_address": getattr(settings, "SITE_ADDRESS", ""),
        "site_phone": getattr(settings, "SITE_PHONE", ""),
        "site_email": getattr(settings, "SITE_EMAIL", ""),
        "site_whatsapp_number": getattr(settings, "SITE_WHATSAPP_NUMBER", ""),
        "site_social_facebook": getattr(settings, "SITE_SOCIAL_FACEBOOK", ""),
        "site_social_instagram": getattr(settings, "SITE_SOCIAL_INSTAGRAM", ""),
        "site_social_tiktok": getattr(settings, "SITE_SOCIAL_TIKTOK", ""),
        "site_social_youtube": getattr(settings, "SITE_SOCIAL_YOUTUBE", ""),
    }
