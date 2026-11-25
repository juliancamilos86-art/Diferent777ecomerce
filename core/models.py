from django.db import models
from cloudinary.models import CloudinaryField

class ConfiguracionSitio(models.Model):
    """
    Configuración global del sitio editable desde el admin.
    Solo debe existir un registro (singleton).
    """
    # --- Logo del Sitio ---
    logo = CloudinaryField('Logo del Sitio', blank=True, null=True)

    # --- Textos del Hero (Banner principal) ---
    hero_titulo = models.CharField("Título del Hero", max_length=200, default="Viste diferente. Viste 777.")
    hero_subtitulo = models.TextField("Subtítulo del Hero", blank=True, default="Camisetas, hoodies, pantalones y accesorios con diseños que no vas a ver en cualquier parte.")
    hero_boton_texto = models.CharField("Texto del botón", max_length=50, default="Ver Catálogo")
    hero_boton_url = models.CharField("URL del botón", max_length=200, default="/catalogo/")
    
    # --- Franja de Beneficios ---
    beneficio_1 = models.CharField("Beneficio 1", max_length=100, default="DISEÑOS DIFERENTES")
    beneficio_2 = models.CharField("Beneficio 2", max_length=100, default="CALIDAD EN CADA PRENDA")
    beneficio_3 = models.CharField("Beneficio 3", max_length=100, default="ENVÍOS A TODO EL PAÍS")
    
    # --- Sección de Categorías ---
    categorias_titulo = models.CharField("Título de Categorías", max_length=100, default="Nuestras Categorías")
    categorias_subtitulo = models.TextField("Subtítulo de Categorías", blank=True, default="Explora cada línea y encuentra tu próximo outfit.")
    
    # --- Sección de Ofertas ---
    ofertas_titulo = models.CharField("Título de Ofertas", max_length=100, default="Ofertas Especiales")
    ofertas_subtitulo = models.TextField("Subtítulo de Ofertas", blank=True, default="Aprovecha nuestros descuentos por tiempo limitado.")
    
    # --- Sección de Confianza (Métodos de pago) ---
    confianza_titulo = models.CharField("Título de Confianza", max_length=100, default="Compra con confianza")
    confianza_subtitulo = models.TextField("Subtítulo de Confianza", blank=True, default="Aceptamos múltiples métodos de pago y financiación.")
    
    # --- Sección de Inspiración ---
    inspiracion_titulo = models.CharField("Título de Inspiración", max_length=100, default="Inspírate")
    inspiracion_texto = models.TextField("Texto de Inspiración", blank=True, default="Outfits reales de nuestra comunidad. Etiqueta tus fotos en Instagram para aparecer aquí.")
    inspiracion_imagen_1 = CloudinaryField("Imagen Inspiración 1", blank=True, null=True)
    inspiracion_imagen_2 = CloudinaryField("Imagen Inspiración 2", blank=True, null=True)
    inspiracion_imagen_3 = CloudinaryField("Imagen Inspiración 3", blank=True, null=True)

    # --- Franja de anuncio superior ---
    anuncio_activo = models.BooleanField("Mostrar franja de anuncio", default=True)
    anuncio_texto = models.CharField(
        "Texto de la franja de anuncio", max_length=150,
        default="Envíos a todo el país · Paga en cuotas con Addi y Sistecrédito",
    )

    # --- Seccion para compras de alto volumen ---
    mayorista_titulo = models.CharField("Titulo alto volumen", max_length=120, default="¿Compras al por mayor o para tu equipo?")
    mayorista_texto = models.TextField(
        "Texto alto volumen", blank=True,
        default="Uniformes, eventos y reventa: te cotizamos por volumen con entrega programada.",
    )
    mayorista_boton = models.CharField("Boton alto volumen", max_length=50, default="Cotizar por WhatsApp")

    # --- Llamado final ---
    cta_titulo = models.CharField("Titulo del llamado final", max_length=120, default="Renueva tu clóset hoy")
    cta_texto = models.TextField(
        "Texto del llamado final", blank=True,
        default="Escríbenos y un asesor te ayuda a elegir tu talla y tu estilo, con envío a todo el país.",
    )

    # --- Frase de confianza (bajo el hero) ---
    stats_texto = models.CharField(
        "Frase de confianza", max_length=160,
        default="Ropa con diseño propio, cambios por talla y financiación para toda Colombia",
    )

    # --- Seccion de productos nuevos ---
    nuevos_titulo = models.CharField("Titulo de nuevos productos", max_length=100, default="Recién llegados")
    nuevos_subtitulo = models.TextField("Subtitulo de nuevos productos", blank=True, default="Las últimas prendas de nuestro catálogo.")

    # --- Testimonio / comunidad ---
    testimonio_texto = models.TextField(
        "Texto destacado", blank=True,
        default="Cada prenda se elige pensando en ti: diseño actual, buen precio y acompañamiento hasta la entrega.",
    )
    testimonio_autor = models.CharField("Firma del texto destacado", max_length=80, blank=True, default="Diferent 777")
    testimonio_dato = models.CharField(
        "Dato opcional (ej: cantidad de clientes)", max_length=80, blank=True, default="",
    )

    # --- Guias ---
    guias_titulo = models.CharField("Titulo de las guias", max_length=100, default="Ideas para armar tu outfit")

    # --- Guia de tallas (se muestra en una ventana en la ficha de producto) ---
    guia_tallas = models.TextField(
        "Guía de tallas", blank=True,
        help_text="Texto libre o tabla simple (una fila por línea). Si lo dejas vacío, el enlace no se muestra.",
    )

    # --- Medios de pago que se muestran (portada y pie), separados por coma ---
    medios_pago = models.TextField(
        "Medios de pago", default="Addi, Sistecrédito, Tarjeta crédito / débito, PSE, Pago con asesor",
        help_text="Separados por coma. Escribe solo los que realmente aceptas.",
    )

    # --- Datos de la empresa (pie de pagina; se muestran solo si los llenas) ---
    empresa_razon_social = models.CharField("Razon social", max_length=150, blank=True)
    empresa_nit = models.CharField("NIT", max_length=30, blank=True)
    empresa_email = models.EmailField("Correo de contacto", blank=True)

    class Meta:
        verbose_name = "Configuración del Sitio"
        verbose_name_plural = "Configuración del Sitio"

    def __str__(self):
        return "Configuración General"


MEDIOS_PAGO_DEFECTO = "Addi, Sistecrédito, Tarjeta crédito / débito, PSE, Pago con asesor"


class BannerPromo(models.Model):
    """Bloque promocional grande del inicio (se muestran los 2 primeros activos)."""

    titulo = models.CharField("Titulo", max_length=120)
    texto = models.CharField("Texto", max_length=220, blank=True)
    imagen = CloudinaryField("Imagen", folder="diferent777/promos", blank=True, null=True)
    boton_texto = models.CharField("Texto del boton", max_length=40, default="Ver colección")
    boton_url = models.CharField("Enlace del boton", max_length=200, default="/catalogo/")
    orden = models.PositiveIntegerField("Orden", default=0)
    activo = models.BooleanField("Activo", default=True)

    class Meta:
        verbose_name = "Banner promocional"
        verbose_name_plural = "Banners promocionales"
        ordering = ["orden", "id"]

    def __str__(self):
        return self.titulo


class TarjetaGuia(models.Model):
    """Tarjeta de 'ideas para armar tu hogar' (se muestran las 3 primeras activas)."""

    etiqueta = models.CharField("Etiqueta corta", max_length=40, blank=True)
    titulo = models.CharField("Titulo", max_length=100)
    enlace_texto = models.CharField("Texto del enlace", max_length=40, default="Ver más →")
    enlace_url = models.CharField("Enlace", max_length=200, default="/catalogo/")
    imagen = CloudinaryField("Imagen", folder="diferent777/guias", blank=True, null=True)
    orden = models.PositiveIntegerField("Orden", default=0)
    activo = models.BooleanField("Activa", default=True)

    class Meta:
        verbose_name = "Tarjeta de guia"
        verbose_name_plural = "Tarjetas de guia"
        ordering = ["orden", "id"]

    def __str__(self):
        return self.titulo


class Suscriptor(models.Model):
    """Correos recogidos por el formulario de newsletter del pie."""

    email = models.EmailField("Correo", unique=True)
    creado = models.DateTimeField("Fecha", auto_now_add=True)

    class Meta:
        verbose_name = "Suscriptor"
        verbose_name_plural = "Suscriptores"
        ordering = ["-creado"]

    def __str__(self):
        return self.email


class PaginaInformativa(models.Model):
    """Paginas editables del pie: politicas, cambios, envios, privacidad, etc."""

    titulo = models.CharField("Título", max_length=120)
    slug = models.SlugField("Slug (URL)", unique=True)
    contenido = models.TextField("Contenido", help_text="Un párrafo por línea en blanco.")
    activa = models.BooleanField("Activa", default=True)
    orden = models.PositiveIntegerField("Orden", default=0)

    class Meta:
        verbose_name = "Página informativa"
        verbose_name_plural = "Páginas informativas"
        ordering = ["orden", "titulo"]

    def __str__(self):
        return self.titulo

    def get_absolute_url(self):
        from django.urls import reverse

        return reverse("core:pagina", args=[self.slug])


class MedioPago(models.Model):
    nombre = models.CharField("Nombre", max_length=50)
    imagen = CloudinaryField("Imagen (Logo)", blank=True, null=True, folder="diferent777/pagos")
    activo = models.BooleanField("Activo", default=True)

    class Meta:
        verbose_name = "Medio de Pago"
        verbose_name_plural = "Medios de Pago"

    def __str__(self):
        return self.nombre
