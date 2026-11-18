"""
Carga lo basico para que la tienda arranque con contenido: configuracion del
sitio, categorias de ropa y paginas informativas (politicas). Es idempotente:
no pisa nada de lo que ya hayas editado en el admin.

    python manage.py seed_tienda
"""

from django.core.management.base import BaseCommand
from django.utils.text import slugify

from catalog.models import Category
from core.models import ConfiguracionSitio, PaginaInformativa

CATEGORIAS = ["Camisetas", "Hoodies", "Pantalones", "Chaquetas", "Gorras", "Accesorios"]

GUIA_TALLAS = """Talla | Pecho (cm) | Largo (cm)
S | 94 | 68
M | 100 | 70
L | 106 | 72
XL | 112 | 74

Medidas de referencia. Reemplázalas por las de tus prendas desde el panel de administración."""

PAGINAS = [
    (
        "Cambios y devoluciones",
        "cambios-y-devoluciones",
        """Si tu prenda no te queda, puedes solicitar un cambio de talla o color dentro de los 8 días siguientes a la entrega, siempre que la prenda esté sin uso, sin lavar, con sus etiquetas y empaque originales.

Para iniciar un cambio escríbenos por WhatsApp con tu número de pedido y una foto de la prenda. El costo del envío del cambio por talla o preferencia lo asume el cliente; si la prenda llegó con defecto o no corresponde a lo pedido, lo asumimos nosotros.

Derecho de retracto: en compras realizadas a distancia (por internet) puedes retractarte dentro de los 5 días hábiles siguientes a la entrega del producto, conforme a la Ley 1480 de 2011. La prenda debe devolverse en las mismas condiciones en que se recibió. Te reintegramos el dinero por el mismo medio de pago dentro de los 30 días calendario siguientes.

No aplican cambios ni retracto en prendas personalizadas o hechas a pedido, ni en ropa interior o accesorios de uso personal por razones de higiene.""",
    ),
    (
        "Garantías",
        "garantias",
        """Todas las prendas cuentan con la garantía legal de calidad e idoneidad establecida en el Estatuto del Consumidor (Ley 1480 de 2011).

Si una prenda presenta un defecto de fabricación, escríbenos dentro del término de garantía con tu número de pedido, fotos del defecto y de la etiqueta. Evaluaremos el caso y, si procede, repararemos, cambiaremos o reintegraremos el valor pagado.

La garantía no cubre daños por mal uso, lavado inadecuado, desgaste normal ni modificaciones hechas a la prenda.""",
    ),
    (
        "Envíos y entregas",
        "envios-y-entregas",
        """Despachamos a todo el país mediante transportadoras aliadas. El costo y el tiempo de entrega dependen de la ciudad de destino y se confirman con un asesor al finalizar tu pedido.

Una vez despachado tu pedido recibirás el número de guía para seguir el envío. Revisa que tu dirección y tu teléfono estén correctos: la transportadora los usará para contactarte.

Si al recibir el paquete notas daños en el empaque, hazlo constar con la transportadora y escríbenos de inmediato.""",
    ),
    (
        "Política de privacidad y tratamiento de datos",
        "politica-de-privacidad",
        """Esta política describe cómo tratamos los datos personales que recopilamos a través de la tienda, en cumplimiento de la Ley 1581 de 2012 y sus decretos reglamentarios (Habeas Data).

Datos que recopilamos: nombre, correo electrónico, teléfono, dirección de entrega e historial de pedidos. Los usamos únicamente para procesar y entregar tus compras, atender solicitudes de soporte, garantías y cambios, y, si te suscribes, enviarte novedades y ofertas.

Tus derechos: puedes conocer, actualizar, rectificar y solicitar la supresión de tus datos, y revocar tu autorización, escribiéndonos por los canales de contacto publicados en el sitio.

No vendemos tus datos. Los compartimos solo con quienes son necesarios para completar tu compra (pasarelas de pago y transportadoras).""",
    ),
    (
        "Términos y condiciones",
        "terminos-y-condiciones",
        """Al comprar en esta tienda aceptas estos términos. Los precios están expresados en pesos colombianos (COP) y pueden cambiar sin previo aviso; el precio que aplica es el vigente al momento de confirmar tu pedido.

La disponibilidad de tallas y colores está sujeta a inventario. Si una prenda no estuviera disponible después de tu pago, te lo informaremos y podrás elegir un cambio o la devolución total del dinero.

Los pagos se procesan a través de pasarelas de terceros (Wompi, Addi, Sistecrédito); no almacenamos datos de tus tarjetas. Para peticiones, quejas, reclamos o sugerencias (PQR) escríbenos por nuestros canales de contacto.""",
    ),
]


class Command(BaseCommand):
    help = "Carga configuracion, categorias y paginas informativas por defecto (idempotente)."

    def handle(self, *args, **options):
        config, created = ConfiguracionSitio.objects.get_or_create(pk=1)
        if created or not config.guia_tallas:
            config.guia_tallas = config.guia_tallas or GUIA_TALLAS
            config.save()
        self.stdout.write(f"Configuración del sitio: {'creada' if created else 'ya existía'}")

        for i, nombre in enumerate(CATEGORIAS):
            _, nueva = Category.objects.get_or_create(slug=slugify(nombre), defaults={"name": nombre, "order": i})
            if nueva:
                self.stdout.write(f"Categoría creada: {nombre}")

        for i, (titulo, slug, contenido) in enumerate(PAGINAS):
            _, nueva = PaginaInformativa.objects.get_or_create(
                slug=slug, defaults={"titulo": titulo, "contenido": contenido, "orden": i}
            )
            if nueva:
                self.stdout.write(f"Página creada: {titulo}")
        self.stdout.write(self.style.SUCCESS("Listo."))
