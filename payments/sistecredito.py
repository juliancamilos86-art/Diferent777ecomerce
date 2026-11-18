import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


def _split_name(full_name):
    parts = (full_name or "").split()
    if not parts:
        return "", ""
    return parts[0], " ".join(parts[1:])


class SistecreditoGateway:
    """
    Integracion con Sistecredito.
    OJO: la URL y el payload son un esqueleto. Confirmalos con la documentacion
    y las credenciales de tu convenio con Sistecredito antes de activarlo.
    Sin SISTECREDITO_API_KEY devuelve error y el checkout sigue por WhatsApp.
    El numero de documento hoy no se pide en el checkout (Order no lo guarda).
    """

    BASE_URL = "https://api.sistecredito.com/v1"

    @classmethod
    def crear_pago(cls, order):
        if not settings.SISTECREDITO_API_KEY:
            logger.warning("Sistecredito no configurado: falta SISTECREDITO_API_KEY.")
            return {"error": "Sistecrédito no está disponible en este momento."}

        first_name, last_name = _split_name(order.customer_name)
        headers = {
            "X-Api-Key": settings.SISTECREDITO_API_KEY,
            "Content-Type": "application/json",
        }
        payload = {
            "total": float(order.total),
            "orderId": str(order.id),
            "customer": {
                "document": getattr(order, "document_number", ""),
                "name": first_name,
                "lastName": last_name,
                "email": order.customer_email,
            },
            "callbackUrl": f"{settings.SITE_URL}/pagos/sistecredito/retorno/",
        }
        try:
            response = requests.post(f"{cls.BASE_URL}/payments", json=payload, headers=headers, timeout=10)
            if response.status_code in (200, 201):
                return response.json()
            logger.error("Error Sistecredito %s: %s", response.status_code, response.text)
            return {"error": "No se pudo iniciar el pago con Sistecrédito."}
        except Exception as exc:
            logger.error("Excepcion Sistecredito: %s", exc)
            return {"error": "Error de conexión con Sistecrédito."}
