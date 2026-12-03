from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import ReviewForm
from .models import Category, Product, attach_promotions

ORDENES = {
    "nuevos": ("-created_at", "Más nuevos"),
    "precio_asc": ("price", "Precio: menor a mayor"),
    "precio_desc": ("-price", "Precio: mayor a menor"),
    "nombre": ("name", "Nombre A-Z"),
}
POR_PAGINA = 24   # multiplo de 2, 3, 4 y 6: las filas siempre quedan completas


def _paginar(request, queryset):
    orden = request.GET.get("orden", "nuevos")
    if orden not in ORDENES:
        orden = "nuevos"
    queryset = queryset.order_by(ORDENES[orden][0], "id")
    page = Paginator(queryset, POR_PAGINA).get_page(request.GET.get("page"))
    page.object_list = attach_promotions(page.object_list)
    params = request.GET.copy()
    params.pop("page", None)
    return page, orden, params.urlencode()


_ZONAS_FOTO = [
    (r"\b(gorr|cachucha|sombrero|beanie|visera|cap\b|bucket)", (50, 8)),
    (r"\b(gafa|lente|sunglass)", (50, 17)),
    (r"\b(cadena|collar|chain|bufanda)", (50, 30)),
    (r"\b(camiset|camis|polo|hoodie|buzo|saco|chaquet|chompa|top\b|blusa|crop|jersey|chaleco|sueter|t-shirt|tshirt|oversize)", (50, 40)),
    (r"\b(reloj|pulsera|manilla|anillo)", (30, 52)),
    (r"\b(correa|cinturon|rinonera|canguro)", (50, 56)),
    (r"\b(pantal|jean|jogger|cargo|baggy|short|bermuda|falda|sudadera)", (50, 70)),
    (r"\b(media|calcetin)", (50, 88)),
    (r"\b(zapat|tenis|sneaker|bota|botin|calzado|chancla|sandalia|shoe|air ?force|jordan|dunk|yeezy|vans\b|converse|new balance|crocs)", (50, 93)),
]
_DESPLAZAR = [0, -14, 14, -24, 24]


def _pct(valor):
    return f"{float(valor):.2f}"


def _zona_foto(it):
    """Ubica sola una prenda sin numero segun su tipo (gorra arriba, zapatos abajo...)."""
    import re
    import unicodedata

    for texto in (it.label, it.product.name, it.product.category.name, it.product.category.slug):
        plano = unicodedata.normalize("NFKD", (texto or "").lower()).encode("ascii", "ignore").decode()
        for patron, punto in _ZONAS_FOTO:
            if re.search(patron, plano):
                return punto
    return None


def _looks_activos(pk=None):
    """Looks activos con sus prendas, colores, tallas y promociones precargados."""
    from django.db.models import Prefetch

    from .models import Look, LookItem

    prendas = (
        LookItem.objects.filter(product__is_active=True)
        .select_related("product__category")
        .prefetch_related("product__colors", "product__sizes")
    )
    qs = Look.objects.filter(is_active=True).prefetch_related(Prefetch("items", queryset=prendas))
    if pk is not None:
        qs = qs.filter(pk=pk)
    looks = list(qs)
    attach_promotions([it.product for look in looks for it in look.items.all()])
    return looks


def _armar_look(look):
    """Numeros (con su lado y largo de linea) y capas del maniqui de un look."""
    from .maniqui import CENTROS, zona_item

    maniqui = not look.image
    validos = [it for it in look.items.all() if it.product.default_color]
    puntos, capas = [], []
    usadas, ocupadas, libres = {}, set(), 0
    for k, it in enumerate(validos, start=1):
        zona_m = zona_item(it) if maniqui else None
        en_maniqui = bool(zona_m) and zona_m not in ocupadas
        if en_maniqui:
            ocupadas.add(zona_m)
            color = it.product.default_color
            png = getattr(color, "imagen_maniqui", None)
            capas.append({"zona": zona_m, "img": png if png else color.image, "png": bool(png), "nombre": it.product.name})
        if it.pos_x is not None and it.pos_y is not None:
            x, y = float(it.pos_x), float(it.pos_y)
        elif maniqui and en_maniqui:
            x, y = CENTROS[zona_m]
        else:
            zona = None if maniqui else _zona_foto(it)
            if zona:
                veces = usadas.get(zona, 0)
                usadas[zona] = veces + 1
                x = min(95, max(5, zona[0] + _DESPLAZAR[veces % len(_DESPLAZAR)]))
                y = zona[1]
            else:
                x, y = 86, min(92, 14 + 13 * libres)
                libres += 1
        if x < 45:
            lado = "izq"
        elif x > 55:
            lado = "der"
        else:
            lado = "der" if k % 2 else "izq"
        ancho = (97 - x) if lado == "der" else (x - 3)
        puntos.append(
            {
                "n": f"{k:02d}", "p": it.product, "item": it, "label": it.label,
                "x": _pct(x), "y": _pct(y), "lado": lado, "w": _pct(max(ancho, 6)),
            }
        )
    return {"puntos": puntos, "capas": capas, "maniqui": maniqui}


def _escenas_catalogo():
    """
    Escenas del catalogo: una por LOOK (modelo con su ropa) con un numero sobre cada prenda y su "recibo".
    Si todavia no hay looks activos, una por categoria como antes. Se usa en /catalogo/ y en la portada.
    """
    from decimal import Decimal

    from django.urls import reverse

    categorias = list(Category.objects.all())
    escenas = []
    looks = _looks_activos()
    if looks:
        for k, look in enumerate(looks, start=1):
            datos = _armar_look(look)
            puntos = datos["puntos"]
            escenas.append(
                {
                    "titulo": look.title or f"Look {k:02d}",
                    "slug": f"look-{look.pk}",
                    "url": reverse("catalog:look_detail", args=[look.pk]),
                    "look": look,
                    "maniqui": datos["maniqui"],
                    "capas": datos["capas"],
                    "puntos": puntos,
                    "hero": look.image or None,
                    "satelites": puntos[:6],
                    "ticket": puntos[:8],
                    "total": sum((t["p"].current_price for t in puntos[:8]), Decimal("0")),
                    "count": len(puntos),
                    "desde": None,
                }
            )
    else:
        productos = attach_promotions(
            Product.objects.filter(is_active=True).select_related("category").prefetch_related("colors")
        )
        productos.sort(key=lambda p: (not p.destacado, not p.has_discount, -p.created_at.timestamp()))
        por_categoria = {}
        for p in productos:
            if p.default_color:
                por_categoria.setdefault(p.category_id, []).append(p)
        for c in categorias:
            items = por_categoria.get(c.id, [])
            ticket = [{"n": "", "p": p, "label": ""} for p in items[:3]]
            escenas.append(
                {
                    "titulo": c.name,
                    "slug": c.slug,
                    "url": c.get_absolute_url(),
                    "look": None,
                    "maniqui": False,
                    "capas": [],
                    "puntos": [],
                    "hero": c.icon if c.icon else (items[0].default_color.image if items else None),
                    "satelites": [{"n": "", "p": p} for p in (items[:5] if c.icon else items[1:6])],
                    "ticket": ticket,
                    "total": sum((t["p"].current_price for t in ticket), Decimal("0")),
                    "count": len(items),
                    "desde": min((p.current_price for p in items), default=None),
                }
            )
    return categorias, escenas


def category_list(request):
    """Catalogo por escenas (looks). Ver _escenas_catalogo."""
    from .maniqui import MANIQUI_SVG

    categorias, escenas = _escenas_catalogo()
    return render(
        request, "catalog/category_list.html",
        {"categories": categorias, "escenas": escenas, "maniqui_svg": MANIQUI_SVG},
    )


def product_search(request):
    """Buscador y listado de todas las prendas, con orden y paginacion."""
    q = (request.GET.get("q") or "").strip()
    productos = Product.objects.filter(is_active=True).select_related("category").prefetch_related("colors__gallery")
    if q:
        productos = productos.filter(
            Q(name__icontains=q) | Q(description__icontains=q) | Q(category__name__icontains=q)
        )
    page, orden, query_string = _paginar(request, productos)
    return render(
        request,
        "catalog/product_search.html",
        {"q": q, "page": page, "orden": orden, "ordenes": ORDENES, "query_string": query_string, "todas_categorias": Category.objects.all()},
    )


def category_detail(request, slug):
    """Landing page por categoria: muestra todos los productos activos de esa categoria."""
    category = get_object_or_404(Category, slug=slug)
    products = category.products.filter(is_active=True).select_related("category").prefetch_related("colors__gallery")
    page, orden, query_string = _paginar(request, products)
    return render(
        request,
        "catalog/category_detail.html",
        {"category": category, "page": page, "orden": orden, "ordenes": ORDENES, "query_string": query_string, "todas_categorias": Category.objects.all()},
    )


def product_detail(request, slug):
    """
    Ficha de producto. Trae colores (con su imagen y galeria) y tallas; el cambio
    de imagen al elegir color se resuelve en el navegador con JS
    (static/js/color-switch.js), sin recargar la pagina.
    """
    product = get_object_or_404(
        Product.objects.select_related("category").prefetch_related("colors__gallery", "sizes", "reviews__user"),
        slug=slug,
        is_active=True,
    )

    colores = list(product.colors.all())
    default_color = next((c for c in colores if c.is_default), colores[0] if colores else None)
    galerias = {
        str(c.id): [c.image.url] + [g.image.url for g in c.gallery.all()] for c in colores
    }

    review_form = ReviewForm() if request.user.is_authenticated else None
    related_products = (
        Product.objects.filter(category=product.category, is_active=True)
        .exclude(id=product.id)
        .prefetch_related("colors")[:4]
    )

    return render(
        request,
        "catalog/product_detail.html",
        {
            "product": product,
            "colores": colores,
            "default_color": default_color,
            "galerias": galerias,
            "tallas": list(product.sizes.all()),
            "review_form": review_form,
            "related_products": related_products,
        },
    )


@login_required
@require_POST
def add_review(request, slug):
    """Guarda la resena de un cliente logueado."""
    product = get_object_or_404(Product, slug=slug, is_active=True)

    form = ReviewForm(request.POST, request.FILES)
    if form.is_valid():
        review = form.save(commit=False)
        review.product = product
        review.user = request.user
        review.save()
        messages.success(request, "¡Gracias por tu reseña!")
    else:
        messages.error(request, "No se pudo guardar la reseña, revisa los datos.")

    return redirect("catalog:product_detail", slug=slug)


def look_detail(request, pk):
    """Outfit completo de un look: el cliente quita lo que no quiera, elige color y talla y compra todo."""
    from decimal import Decimal

    from django.http import Http404

    from .maniqui import MANIQUI_SVG

    looks = _looks_activos(pk)
    if not looks:
        raise Http404("Look no encontrado")
    look = looks[0]
    datos = _armar_look(look)
    prendas = []
    for pt in datos["puntos"]:
        p = pt["p"]
        prendas.append(
            dict(pt, item_id=pt["item"].pk, colores=list(p.colors.all()), color_def=p.default_color,
                 tallas=list(p.sizes.all()), valor=int(p.current_price))
        )
    titulo = look.title or "Outfit completo"
    escena = {
        "titulo": titulo, "look": look, "maniqui": datos["maniqui"], "capas": datos["capas"],
        "puntos": datos["puntos"], "hero": look.image or None,
    }
    return render(
        request, "catalog/look_detail.html",
        {
            "look": look, "titulo": titulo, "e": escena, "prendas": prendas, "maniqui_svg": MANIQUI_SVG,
            "total": sum((pr["p"].current_price for pr in prendas), Decimal("0")),
        },
    )


@require_POST
def look_add_to_cart(request, pk):
    """Agrega al carrito las prendas que el cliente dejo marcadas en el outfit (todas o ninguna)."""
    from orders.cart import Cart

    from .models import Look

    look = get_object_or_404(Look, pk=pk, is_active=True)
    volver = redirect("catalog:look_detail", pk=look.pk)
    ids = [i for i in request.POST.getlist("incluir") if i.isdigit()]
    items = list(
        look.items.filter(pk__in=ids, product__is_active=True)
        .select_related("product")
        .prefetch_related("product__colors", "product__sizes")
    )
    if not items:
        messages.error(request, "Deja al menos una prenda marcada para agregar al carrito.")
        return volver
    elegidos, faltan = [], []
    for it in items:
        p = it.product
        color_id = request.POST.get(f"color_{it.pk}", "")
        color = next((c for c in p.colors.all() if str(c.pk) == color_id), None) or p.default_color
        tallas = list(p.sizes.all())
        talla = None
        if tallas:
            talla_id = request.POST.get(f"talla_{it.pk}", "")
            talla = next((t for t in tallas if str(t.pk) == talla_id), None)
            if talla is None or not talla.is_available:
                faltan.append(p.name)
                continue
        elegidos.append((p, color, talla))
    if faltan:
        messages.error(request, "Elige una talla disponible para: " + ", ".join(faltan) + ".")
        return volver
    carrito = Cart(request)
    for p, color, talla in elegidos:
        carrito.add(product=p, color=color, size=talla, quantity=1)
    total = len(elegidos)
    messages.success(request, f"Se agreg\u00f3 el outfit al carrito ({total} prenda{'s' if total != 1 else ''}).")
    return redirect("orders:cart_detail")
