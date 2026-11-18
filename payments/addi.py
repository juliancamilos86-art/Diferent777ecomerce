import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


def _split_name(full_name):
    parts = (full_name or "").split()
    if not parts:
        return "", ""
    return parts[0], " ".join(parts[1:])


class AddiGateway:
    """
    Integracion con Addi.
    OJO: la URL y el payload son un esqueleto. Confirmalos con la documentacion
    y las credenciales de tu convenio con Addi antes de activarlo en produccion.
    Sin ADDI_API_KEY devuelve error y el checkout sigue por WhatsApp con asesor.
    """

    BASE_URL = "https://api.addi.com/v1"

    @classmethod
    def crear_pago(cls, order):
        if not settings.ADDI_API_KEY:
            logger.warning("Addi no configurado: falta ADDI_API_KEY.")
            return {"error": "Addi no está disponible en este momento."}

        first_name, last_name = _split_name(order.customer_name)
        headers = {
            "Authorization": f"Bearer {settings.ADDI_API_KEY}",
            "Content-Type": "application/json",
        }
        payload = {
            "amount": float(order.total),
            "currency": "COP",
            "client": {
                "name": first_name,
                "last_name": last_name,
                "email": order.customer_email,
                "phone": order.customer_phone,
            },
            "order_id": str(order.id),
            "redirect_url": f"{settings.SITE_URL}/pagos/addi/retorno/",
        }
        try:
            response = requests.post(f"{cls.BASE_URL}/transactions", json=payload, headers=headers, timeout=10)
            if response.status_code in (200, 201):
                return response.json()
            logger.error("Error Addi %s: %s", response.status_code, response.text)
            return {"error": "No se pudo iniciar el pago con Addi."}
        except Exception as exc:
            logger.error("Excepcion Addi: %s", exc)
            return {"error": "Error de conexión con Addi."}

    @classmethod
    def verificar_estado(cls, transaction_id):
        if not settings.ADDI_API_KEY:
            return None
        headers = {"Authorization": f"Bearer {settings.ADDI_API_KEY}"}
        try:
            response = requests.get(f"{cls.BASE_URL}/transactions/{transaction_id}", headers=headers, timeout=10)
            return response.json() if response.status_code == 200 else None
        except Exception:
            return None
