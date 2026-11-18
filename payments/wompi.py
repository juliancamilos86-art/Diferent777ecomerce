"""
Integracion con Wompi (checkout hospedado + webhook de eventos).

Flujo: se arma la URL del checkout de Wompi con una firma de integridad, el
cliente paga alli y Wompi (1) lo redirige de vuelta al sitio y (2) envia un
evento firmado a /pagos/wompi/eventos/. SOLO el evento firmado marca el pedido
como pagado: nunca se confia en la redireccion del navegador.

Wompi usa dos secretos distintos (dashboard.wompi.co > Desarrolladores):
  - Secreto de integridad -> WOMPI_INTEGRITY_SECRET (firma del checkout)
  - Secreto de eventos    -> WOMPI_EVENTS_SECRET    (verifica los webhooks)

Documentacion oficial: https://docs.wompi.co/
"""

import hashlib
import hmac
from urllib.parse import urlencode

from django.conf import settings

REFERENCE_PREFIX = "diferent777-"
CURRENCY = "COP"


def build_reference(order) -> str:
    return f"{REFERENCE_PREFIX}{order.id}"


def order_id_from_reference(reference: str):
    if not reference or not reference.startswith(REFERENCE_PREFIX):
        return None
    suffix = reference[len(REFERENCE_PREFIX):]
    return int(suffix) if suffix.isdigit() else None


def _integrity_signature(reference: str, amount_in_cents: int, currency: str) -> str:
    raw = f"{reference}{amount_in_cents}{currency}{settings.WOMPI_INTEGRITY_SECRET}"
    return hashlib.sha256(raw.encode()).hexdigest()


def build_checkout_url(order) -> str:
    if not settings.WOMPI_PUBLIC_KEY or not settings.WOMPI_INTEGRITY_SECRET:
        raise RuntimeError("Wompi no está configurado (faltan WOMPI_PUBLIC_KEY / WOMPI_INTEGRITY_SECRET).")

    amount_in_cents = int(order.total * 100)
    reference = build_reference(order)
    params = {
        "public-key": settings.WOMPI_PUBLIC_KEY,
        "currency": CURRENCY,
        "amount-in-cents": amount_in_cents,
        "reference": reference,
        "signature:integrity": _integrity_signature(reference, amount_in_cents, CURRENCY),
        "redirect-url": f"{settings.SITE_URL}/carrito/confirmacion/{order.id}/",
    }
    return f"https://checkout.wompi.co/p/?{urlencode(params)}"


def _dig(data: dict, dotted: str):
    value = data
    for part in dotted.split("."):
        if not isinstance(value, dict) or part not in value:
            return None
        value = value[part]
    return value


def verify_event_signature(event: dict) -> bool:
    """
    Valida el checksum de un evento de Wompi: concatena los valores de
    signature.properties (tomados de event['data']), luego el timestamp y el
    secreto de eventos, y compara el SHA256 con signature.checksum.
    """
    secret = settings.WOMPI_EVENTS_SECRET
    signature = event.get("signature") or {}
    properties = signature.get("properties") or []
    checksum = signature.get("checksum") or ""
    timestamp = event.get("timestamp")
    if not secret or not properties or not checksum or timestamp is None:
        return False

    values = []
    for prop in properties:
        value = _dig(event.get("data") or {}, prop)
        if value is None:
            return False
        values.append(str(value))
    raw = "".join(values) + str(timestamp) + secret
    expected = hashlib.sha256(raw.encode()).hexdigest()
    return hmac.compare_digest(expected, checksum.lower())
