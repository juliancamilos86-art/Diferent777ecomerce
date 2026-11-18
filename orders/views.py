import logging
import urllib.parse

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from catalog.models import Product, ProductColor, ProductSize
from payments import wompi
from payments.addi import AddiGateway
from payments.sistecredito import SistecreditoGateway

from .cart import MAX_POR_LINEA, Cart
from .models import Order, OrderItem

logger = logging.getLogger(__name__)

METODOS_VALIDOS = {"WOMPI", "ADDI", "SISTECREDITO"}


@require_POST
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)

    color = None
    color_id = request.POST.get("color_id")
    if product.colors.exists():
        color = product.colors.filter(id=color_id).first() if color_id and color_id.isdigit() else None
        if color is None:
            color = product.default_color

    size = None
    if product.sizes.exists():
        size_id = request.POST.get("size_id")
        size = product.sizes.filter(id=size_id).first() if size_id and size_id.isdigit() else None
        if size is None:
            messages.error(request, "Elige una talla antes de agregar al carrito.")
            return redirect(product.get_absolute_url())
        if not size.is_available:
            messages.error(request, f"La talla {size.name} está agotada.")
            return redirect(product.get_absolute_url())

    try:
        quantity = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = 1
    quantity = max(1, min(MAX_POR_LINEA, quantity))

    Cart(request).add(product=product, color=color, size=size, quantity=quantity)
    messages.success(request, f"{product.name} se agregó al carrito.")
    return redirect("orders:cart_detail")


@require_POST
def remove_from_cart(request, key):
    Cart(request).remove(key)
    return redirect("orders:cart_detail")


def cart_detail(request):
    return render(request, "orders/cart.html", {"cart": Cart(request)})


def _whatsapp_url(order):
    """Enlace de WhatsApp con el resumen del pedido (None si no hay numero configurado)."""
    numero = settings.SITE_WHATSAPP_NUMBER
    if not numero:
        return None
    mensaje = f"Hola {settings.SITE_NAME}! Quiero confirmar mi pedido:\n\n"
    mensaje += f"*Pedido:* #{order.id}\n"
    mensaje += f"*Cliente:* {order.customer_name}\n"
    mensaje += f"*Teléfono:* {order.customer_phone}\n"
    mensaje += f"*Dirección:* {order.address}\n"
    mensaje += f"*Método de pago:* {order.get_payment_method_display()}\n"
    mensaje += f"*Total:* ${int(order.total):,}\n\n".replace(",", ".")
    mensaje += "*Prendas:*\n"
    for item in order.items.all():
        extra = ", ".join(x for x in (item.color.name if item.color else "", f"talla {item.size_name}" if item.size_name else "") if x)
        mensaje += f"- {item.quantity}x {item.product.name}" + (f" ({extra})" if extra else "") + "\n"
    mensaje += "\nPor favor, confírmenme la disponibilidad y el envío. ¡Gracias!"
    return f"https://wa.me/{numero}?text={urllib.parse.quote(mensaje)}"


@login_required
def checkout(request):
    """
    Solo clientes con cuenta pueden completar una compra. Si no ha iniciado
    sesion, @login_required lo manda a accounts:login con ?next= de vuelta
    aqui mismo.
    """
    cart = Cart(request)
    items = list(cart)
    if not items:
        messages.info(request, "Tu carrito está vacío.")
        return redirect("catalog:category_list")

    if request.method == "POST":
        nombre = (request.POST.get("customer_name") or request.user.get_full_name() or request.user.username).strip()
        telefono = (request.POST.get("customer_phone") or "").strip()
        direccion = (request.POST.get("address") or "").strip()
        metodo = request.POST.get("payment_method")

        error = None
        if not telefono or not direccion:
            error = "Completa tu teléfono y tu dirección de entrega."
        elif metodo not in METODOS_VALIDOS:
            error = "Elige un método de pago."
        elif not request.POST.get("accept_terms"):
            error = "Debes aceptar los términos y el tratamiento de datos para continuar."
        if error:
            messages.error(request, error)
            return render(request, "orders/checkout.html", {"cart": cart, "post": request.POST})

        order = Order.objects.create(
            user=request.user,
            customer_name=nombre,
            customer_phone=telefono,
            customer_email=request.POST.get("customer_email") or request.user.email,
            address=direccion,
            payment_method=metodo,
            accepted_terms=True,
            total=cart.get_total(),
        )
        for item in items:
            OrderItem.objects.create(
                order=order,
                product=item["product"],
                color=item["color"],
                size=item["size"],
                size_name=item["size"].name if item["size"] else "",
                quantity=item["quantity"],
                unit_price=item["unit_price"],
            )

        # Si la pasarela falla o faltan credenciales, el pedido NO se pierde:
        # se sigue al flujo de WhatsApp con asesor.
        gateway_url = None
        try:
            if metodo == "WOMPI":
                gateway_url = wompi.build_checkout_url(order)
            elif metodo == "ADDI":
                gateway_url = AddiGateway.crear_pago(order).get("redirect_url")
            elif metodo == "SISTECREDITO":
                gateway_url = SistecreditoGateway.crear_pago(order).get("redirectUrl")
        except Exception:
            logger.exception("Fallo al iniciar el pago del pedido %s", order.id)

        cart.clear()
        if gateway_url:
            return redirect(gateway_url)

        wa = _whatsapp_url(order)
        if wa:
            return redirect(wa)
        return redirect("orders:order_confirmation", order_id=order.id)

    return render(request, "orders/checkout.html", {"cart": cart, "post": {}})


@login_required
def order_confirmation(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    if order.user_id and order.user_id != request.user.id and not request.user.is_staff:
        raise Http404
    return render(request, "orders/confirmation.html", {"order": order, "whatsapp_url": _whatsapp_url(order)})
