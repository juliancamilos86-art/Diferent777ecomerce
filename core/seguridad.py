"""
Cabeceras de seguridad extra (v30).

Django ya pone HSTS, X-Frame-Options, nosniff, Referrer-Policy y
Cross-Origin-Opener-Policy. Este middleware agrega las que Django no trae:
  - Permissions-Policy: la tienda no usa camara, microfono, ubicacion del
    navegador, USB ni la API de pagos del navegador, asi que se apagan.
    Un script ajeno inyectado no podria pedirlas.
  - X-Permitted-Cross-Domain-Policies: impide que Flash/PDF antiguos lean datos.
Si una vista ya puso la cabecera, se respeta la suya.
"""

PERMISOS = "camera=(), microphone=(), geolocation=(), usb=(), payment=(), magnetometer=(), gyroscope=(), accelerometer=()"


class CabecerasSeguridadMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if "Permissions-Policy" not in response:
            response["Permissions-Policy"] = PERMISOS
        if "X-Permitted-Cross-Domain-Policies" not in response:
            response["X-Permitted-Cross-Domain-Policies"] = "none"
        return response
