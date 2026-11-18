import json
import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import redirect
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from orders.models import Order

from . import wompi
from .addi import AddiGateway
from .sistecredito import SistecreditoGateway

logger = logging.getLogger(__name__)

WOMPI_ESTADOS_FALLIDOS = {"DECLINED", "ERROR", "VOIDED"}


@csrf_exempt
@require_POST
def wompi_events(request):
    """Webhook de Wompi: unico punto que marca pedidos como pagados o fallidos."""
    try:
        event = json.loads(request.body or b"{}")
    except ValueError:
        return HttpResponseBadRequest("JSON invalido")

    if not wompi.verify_event_signature(event):
        logger.warning("Evento de Wompi con firma invalida")
        return HttpResponse(status=403)

    if event.get("event") != "transaction.updated":
        return HttpResponse(status=200)

    tx = (event.get("data") or {}).get("transaction") or {}
    order_id = wompi.order_id_from_reference(tx.get("reference"))
    order = Order.objects.filter(id=order_id).first() if order_id else None
    if order is None:
        return HttpResponse(status=200)

    if int(order.total * 100) != tx.get("amount_in_cents"):
        logger.error("Monto no coincide en pedido %s (evento %s)", order.id, tx.get("amount_in_cents"))
        return HttpResponse(status=200)

    estado = tx.get("status")
    if estado == "APPROVED":
        order.status = Order.STATUS_PAID
    elif estado in WOMPI_ESTADOS_FALLIDOS and order.status != Order.STATUS_PAID:
        order.status = Order.STATUS_FAILED
    else:
        return HttpResponse(status=200)

    order.wompi_transaction_id = str(tx.get("id", ""))[:100]
    order.save(update_fields=["status", "wompi_transaction_id"])
    logger.info("Pedido %s actualizado a %s por Wompi", order.id, order.status)
    return HttpResponse(status=200)


def _pedido_del_usuario(request, order_id):
    return Order.objects.filter(id=order_id, user=request.user).first()


@login_required
@require_POST
def iniciar_pago_addi(request, order_id):
    order = _pedido_del_usuario(request, order_id)
    if order is None:
        messages.error(request, "Pedido no encontrado.")
        return redirect("orders:cart_detail")

    resultado = AddiGateway.crear_pago(order)
    if "error" in resultado:
        messages.error(request, resultado["error"])
        return redirect("orders:checkout")
    if "redirect_url" in resultado:
        return redirect(resultado["redirect_url"])
    messages.error(request, "No se pudo redirigir a Addi.")
    return redirect("orders:checkout")


@login_required
@require_POST
def iniciar_pago_sistecredito(request, order_id):
    order = _pedido_del_usuario(request, order_id)
    if order is None:
        messages.error(request, "Pedido no encontrado.")
        return redirect("orders:cart_detail")

    resultado = SistecreditoGateway.crear_pago(order)
    if "error" in resultado:
        messages.error(request, resultado["error"])
        return redirect("orders:checkout")
    if "redirectUrl" in resultado:
        return redirect(resultado["redirectUrl"])
    messages.error(request, "No se pudo redirigir a Sistecrédito.")
    return redirect("orders:checkout")


def retorno_addi(request):
    messages.success(request, "Recibimos tu solicitud con Addi. Te confirmaremos el estado del pedido por WhatsApp.")
    return redirect("core:home")


def retorno_sistecredito(request):
    messages.success(request, "Recibimos tu solicitud con Sistecrédito. Te confirmaremos el estado del pedido por WhatsApp.")
    return redirect("core:home")
