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


def category_list(request):
    """
    Catalogo: una escena por categoria (recorrido al desplazarse) con sus prendas y un "recibo".
    Si la categoria tiene un Look activo, la foto central es el modelo con un numero sobre cada prenda.
    """
    from decimal import Decimal

    from django.db.models import Prefetch

    from .models import Look, LookItem

    categorias = list(Category.objects.all())
    productos = attach_promotions(
        Product.objects.filter(is_active=True).select_related("category").prefetch_related("colors")
    )
    productos.sort(key=lambda p: (not p.destacado, not p.has_discount, -p.created_at.timestamp()))
    por_categoria = {}
    for p in productos:
        if p.default_color:
            por_categoria.setdefault(p.category_id, []).append(p)

    prendas_look = (
        LookItem.objects.filter(product__is_active=True)
        .select_related("product__category")
        .prefetch_related("product__colors")
    )
    looks = {}
    for look in Look.objects.filter(is_active=True).prefetch_related(Prefetch("items", queryset=prendas_look)):
        looks.setdefault(look.category_id, look)
    attach_promotions([it.product for look in looks.values() for it in look.items.all()])

    def pct(valor):
        return f"{float(valor):.2f}"

    escenas = []
    for c in categorias:
        items = por_categoria.get(c.id, [])
        look = looks.get(c.id)
        puntos = []
        if look:
            validos = [it for it in look.items.all() if it.product.default_color]
            for k, it in enumerate(validos, start=1):
                ubicado = it.pos_x is not None and it.pos_y is not None
                puntos.append(
                    {
                        "n": f"{k:02d}",
                        "p": it.product,
                        "label": it.label,
                        "x": pct(it.pos_x) if ubicado else "",
                        "y": pct(it.pos_y) if ubicado else "",
                    }
                )
        if puntos:
            satelites = puntos[:6]
            ticket = puntos[:8]
        else:
            satelites = [{"n": "", "p": p} for p in (items[:5] if c.icon or look else items[1:6])]
            ticket = [{"n": "", "p": p, "label": ""} for p in items[:3]]
        if look:
            hero = look.image
        else:
            hero = c.icon if c.icon else (items[0].default_color.image if items else None)
        escenas.append(
            {
                "category": c,
                "look": look,
                "puntos": puntos,
                "hero": hero,
                "satelites": satelites,
                "ticket": ticket,
                "total": sum((t["p"].current_price for t in ticket), Decimal("0")),
                "count": len(items),
                "desde": min((p.current_price for p in items), default=None),
            }
        )
    return render(request, "catalog/category_list.html", {"categories": categorias, "escenas": escenas})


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
