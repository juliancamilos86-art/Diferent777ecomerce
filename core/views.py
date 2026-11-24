from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.http import HttpResponse
from django.utils.http import url_has_allowed_host_and_scheme
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from catalog.models import Banner, Category, Product, Promotion, attach_promotions

from .models import BannerPromo, ConfiguracionSitio, PaginaInformativa, Suscriptor, TarjetaGuia


def _promos():
    """Banners promocionales editables; si no hay ninguno, se usan 2 por defecto."""
    items = list(BannerPromo.objects.filter(activo=True)[:2])
    if items:
        return [
            {
                "titulo": b.titulo,
                "texto": b.texto,
                "imagen_url": b.imagen.url if b.imagen else "",
                "boton_texto": b.boton_texto,
                "boton_url": b.boton_url,
            }
            for b in items
        ]
    catalogo = reverse("catalog:category_list")
    return [
        {"titulo": "Nueva colección", "texto": "Prendas con diseño propio y paga en cuotas con Addi o Sistecrédito.",
         "imagen_url": "", "boton_texto": "Ver colección", "boton_url": catalogo},
        {"titulo": "Hechas para durar", "texto": "Telas y acabados elegidos para el uso diario, lavada tras lavada.",
         "imagen_url": "", "boton_texto": "Ver colección", "boton_url": catalogo},
    ]


def _guias():
    """Tarjetas de ideas editables; si no hay ninguna, se usan 3 por defecto."""
    items = list(TarjetaGuia.objects.filter(activo=True)[:3])
    if items:
        return [
            {
                "etiqueta": g.etiqueta,
                "titulo": g.titulo,
                "enlace_texto": g.enlace_texto,
                "enlace_url": g.enlace_url,
                "imagen_url": g.imagen.url if g.imagen else "",
            }
            for g in items
        ]
    catalogo = reverse("catalog:category_list")
    return [
        {"etiqueta": "Camisetas", "titulo": "Básicos con carácter para todos los días", "enlace_texto": "Ver camisetas →", "enlace_url": catalogo, "imagen_url": ""},
        {"etiqueta": "Hoodies", "titulo": "Capuchas y buzos para cualquier clima", "enlace_texto": "Ver hoodies →", "enlace_url": catalogo, "imagen_url": ""},
        {"etiqueta": "Accesorios", "titulo": "El detalle que completa tu outfit", "enlace_texto": "Ver accesorios →", "enlace_url": catalogo, "imagen_url": ""},
    ]


def _destacados(productos):
    """
    Fichas de la fila que sube sobre el banner: primero los marcados como
    "Destacado en la portada", luego los que estan en oferta y luego los mas
    nuevos. Solo productos con foto. Con 4 o mas se muestran filas completas de
    4 (maximo 8); con menos, una fila con tantas fichas como haya.
    """
    con_foto = [p for p in productos if p.default_color]
    orden = sorted(con_foto, key=lambda p: (not p.destacado, not p.has_discount, -p.created_at.timestamp()))
    n = len(orden)
    if n >= 4:
        orden = orden[: min(8, n - n % 4)]
    return orden, min(4, len(orden))


def home(request):
    banners = Banner.objects.filter(is_active=True)
    categories = Category.objects.all()
    config = ConfiguracionSitio.objects.first()

    # Productos con descuento vigente (oferta manual o promocion por fechas)
    productos = attach_promotions(Product.objects.filter(is_active=True).select_related("category").prefetch_related("colors"))
    offers = [p for p in productos if p.has_discount][:8]
    ids_ofertas = {p.id for p in offers}
    nuevos = [p for p in sorted(productos, key=lambda p: p.created_at, reverse=True) if p.id not in ids_ofertas][:8]

    destacados, destacados_cols = _destacados(productos)

    catalogo = sorted(productos, key=lambda p: p.created_at, reverse=True)[:24]
    cats_catalogo = []
    for p_ in catalogo:
        if p_.category not in cats_catalogo:
            cats_catalogo.append(p_.category)

    now = timezone.now()
    countdown_promo = (
        Promotion.objects.filter(is_active=True, show_countdown=True, starts_at__lte=now, ends_at__gte=now)
        .order_by("ends_at")
        .first()
    )

    inspiracion = []
    if config:
        inspiracion = [
            img for img in (config.inspiracion_imagen_1, config.inspiracion_imagen_2, config.inspiracion_imagen_3) if img
        ]

    return render(
        request,
        "core/home.html",
        {
            "banners": banners,
            "categories": categories,
            "offers": offers,
            "destacados": destacados,
            "destacados_cols": destacados_cols,
            "nuevos": nuevos,
            "catalogo": catalogo,
            "cats_catalogo": cats_catalogo,
            "config": config,
            "countdown_promo": countdown_promo,
            "inspiracion": inspiracion,
            "promos": _promos(),
            "guias": _guias(),
        },
    )


@require_POST
def newsletter_subscribe(request):
    """Guarda el correo del formulario del pie (con trampa anti-spam 'website')."""
    if not request.POST.get("website"):
        email = (request.POST.get("email") or "").strip().lower()
        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, "Escribe un correo válido.")
        else:
            _, created = Suscriptor.objects.get_or_create(email=email)
            if created:
                messages.success(request, "¡Listo! Te avisaremos de nuestras ofertas.")
            else:
                messages.info(request, "Ese correo ya está suscrito.")

    destino = request.META.get("HTTP_REFERER", "")
    if destino and url_has_allowed_host_and_scheme(destino, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return redirect(destino)
    return redirect("core:home")


def pagina(request, slug):
    """Pagina informativa editable (politicas, cambios, envios...)."""
    pag = get_object_or_404(PaginaInformativa, slug=slug, activa=True)
    return render(request, "core/pagina.html", {"pagina": pag, "parrafos": [p.strip() for p in pag.contenido.split("\n\n") if p.strip()]})


def robots_txt(request):
    lineas = [
        "User-agent: *",
        "Disallow: /admin/",
        "Disallow: /carrito/",
        "Disallow: /cuenta/",
        f"Sitemap: {request.build_absolute_uri('/sitemap.xml')}",
    ]
    return HttpResponse("\n".join(lineas), content_type="text/plain")


UN_ANIO = 60 * 60 * 24 * 365


def ubicacion(request):
    """Selector de ubicacion de envio (departamento + ciudad), guardado en la sesion."""
    from .colombia import DEPARTAMENTOS

    siguiente = request.POST.get("next") or request.GET.get("next") or ""
    if not url_has_allowed_host_and_scheme(siguiente, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        siguiente = ""
    actual = request.session.get("ubicacion") or {}

    if request.method == "POST":
        departamento = (request.POST.get("departamento") or "").strip()
        ciudad = (request.POST.get("ciudad") or "").strip()[:60]
        if departamento not in DEPARTAMENTOS or not ciudad:
            messages.error(request, "Elige tu departamento y escribe tu ciudad o municipio.")
            actual = {"departamento": departamento, "ciudad": ciudad}
        else:
            request.session["ubicacion"] = {"departamento": departamento, "ciudad": ciudad}
            if request.POST.get("recordar"):
                request.session.set_expiry(UN_ANIO)
            messages.success(request, f"Ubicación guardada: {ciudad}, {departamento}.")
            return redirect(siguiente or "core:home")

    return render(request, "core/ubicacion.html", {"departamentos": DEPARTAMENTOS, "actual": actual, "next": siguiente})


def mapa_del_sitio(request):
    """Mapa del sitio en HTML: enlaces a categorias, prendas y paginas."""
    from catalog.models import Category, Product

    return render(
        request,
        "core/mapa.html",
        {
            "categorias": Category.objects.all(),
            "productos": Product.objects.filter(is_active=True).select_related("category")[:300],
            "paginas": PaginaInformativa.objects.filter(activa=True),
        },
    )
