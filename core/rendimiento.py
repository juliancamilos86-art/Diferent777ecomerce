"""
Cache de los datos que aparecen en TODAS las paginas (v31): configuracion del
sitio, paginas informativas, categorias del menu y medios de pago.

Antes se consultaban a la base de datos en cada visita; ahora se guardan en
memoria CONTEXTO_CACHE_SEGUNDOS segundos (60 por defecto). Al guardar o borrar
cualquiera de esos registros en el admin, la cache se limpia al momento en el
proceso que hizo el cambio; los demas procesos lo ven en maximo 60 segundos.
Si la cache fallara, se consulta la base de datos como antes.
"""
from django.conf import settings
from django.core.cache import cache
from django.db.models.signals import post_delete, post_save

LLAVE = "d777:contexto-global:v31b"


def datos_globales(cargar):
    segundos = getattr(settings, "CONTEXTO_CACHE_SEGUNDOS", 60)
    if segundos <= 0:
        return cargar()
    try:
        valor = cache.get(LLAVE)
    except Exception:
        return cargar()
    if valor is None:
        valor = cargar()
        try:
            cache.set(LLAVE, valor, segundos)
        except Exception:
            pass
    return valor


def limpiar(**_kwargs):
    try:
        cache.delete(LLAVE)
    except Exception:
        pass


def conectar_senales():
    from catalog.models import Category

    from . import models as m

    modelos = [Category, m.ConfiguracionSitio, m.PaginaInformativa]
    if hasattr(m, "MedioPago"):
        modelos.append(m.MedioPago)
    for modelo in modelos:
        post_save.connect(limpiar, sender=modelo, dispatch_uid="d777-v31-save-" + modelo.__name__)
        post_delete.connect(limpiar, sender=modelo, dispatch_uid="d777-v31-delete-" + modelo.__name__)
