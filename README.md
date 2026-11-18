# Diferent 777 - Tienda de ropa en línea

**Autor:** Julián Camilo Quintero Martínez, Ingeniero de Sistemas y Computación (desarrollo web)
**Fecha:** 18 de noviembre de 2026
**Stack:** Django 5.2 LTS, PostgreSQL (Neon), Cloudinary, Render, Wompi / Addi / Sistecrédito

Adaptación de la tienda Family's Day (muebles) a una tienda de ropa. Se conservaron todas las
funciones originales (portada editable, banners, ofertas con cuenta regresiva, categorías,
carrito, checkout, pagos, reseñas, cuentas de cliente, newsletter, botones de contacto) y se
agregaron las propias de una tienda de ropa.

## Qué cambió respecto a Family's Day

| Área | Cambio |
|---|---|
| Marca | Proyecto renombrado a `diferent777`. Ningún dato de Family's Day (teléfonos, dirección, redes) queda en el código; todo sale de variables de entorno. |
| Diseño | Tema oscuro con acento RGB. **Todos los colores están en el bloque `:root` de `static/css/main.css`.** Ya no hay colores escritos dentro de los templates. |
| Tallas | Nuevo modelo `ProductSize` (S, M, L, 30, Única...) con opción "agotada". La talla es obligatoria al comprar y viaja al carrito, al pedido y al mensaje de WhatsApp. |
| Galería | Cada color puede tener fotos extra (admin > Colores de producto). Al cambiar de color cambian la foto principal y las miniaturas. |
| Catálogo | Buscador, orden por precio/nombre/novedad y paginación. |
| Precios | Formato colombiano (`$849.900`) y la ficha muestra también el precio por promoción por fechas (antes solo mostraba la oferta manual). |
| Guía de tallas | Texto editable en Configuración del sitio; aparece como ventana en la ficha. |
| Legal | Páginas editables (cambios y devoluciones, garantías, envíos, privacidad, términos) y casilla obligatoria de aceptación en el checkout. |
| SEO | `sitemap.xml`, `robots.txt`, metaetiquetas Open Graph y favicon. |

## Correcciones a errores del proyecto original

- **Wompi nunca marcaba pedidos como pagados.** Se implementó el webhook firmado `/pagos/wompi/eventos/` (verifica checksum y monto). Es el único punto que cambia el estado a Pagado o Fallido.
- La firma del checkout de Wompi usaba el secreto de eventos; debe usar el **secreto de integridad** (`WOMPI_INTEGRITY_SECRET`). Son dos secretos distintos.
- La URL de retorno de Wompi usaba `ALLOWED_HOSTS[0]`; ahora usa `SITE_URL`.
- Faltaba `SECURE_PROXY_SSL_HEADER`, lo que causa bucle de redirecciones tras el proxy de Render.
- `order_confirmation` no recibía `whatsapp_url` y cualquiera podía ver pedidos ajenos por ID; ahora es privada.
- El checkout fallaba con error 500 si faltaba un campo o el método de pago era inválido; ahora valida.
- La ficha de producto fallaba si el producto no tenía colores.
- Las vistas de Addi/Sistecrédito usaban `request.user` sin exigir sesión.
- Se actualizó a Django 5.2 LTS (5.0 ya no recibe parches de seguridad) usando el nuevo `STORAGES`.
- Se eliminaron los scripts `aplicar_*.ps1/py` (parches de PowerShell, origen del texto literal `` `n ``) y `.env.whatsapp`.

## Colores

La paleta está inspirada en el estilo gamer de zonagamer.co (fondo casi negro, texto blanco y
degradado RGB). **No pude leer el CSS real de ese sitio**, así que los tonos exactos son una
aproximación. Para igualarlos: en zonagamer.co abre las herramientas de desarrollador (F12),
inspecciona el botón principal y el fondo, copia los códigos hex y pégalos en estas variables de
`static/css/main.css`:

```css
--bg: #07070b;       /* fondo */
--surface: #101018;  /* tarjetas y barras */
--accent: #ff2e4d;   /* color principal: botones, precios */
--accent-2: #7c3aed; /* degradado RGB, tono 2 */
--accent-3: #06d6d0; /* degradado RGB, tono 3 */
```

El cambio se propaga a todo el sitio (el fondo de partículas está en `static/js/particles.js`).

## Instalación local

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # completa al menos DJANGO_SECRET_KEY y Cloudinary
python manage.py migrate
python manage.py seed_tienda      # categorías, config y páginas de políticas
python manage.py createsuperuser
python manage.py runserver
```

Sitio: http://127.0.0.1:8000 · Admin: http://127.0.0.1:8000/admin

Pruebas automáticas (15): `DJANGO_DEBUG=True CLOUDINARY_CLOUD_NAME=demo python manage.py test`

## Cargar contenido (todo desde /admin)

1. **Configuración del sitio:** logo, textos de portada, guía de tallas, razón social y NIT.
2. **Categorías:** ya creadas por `seed_tienda`; sube la imagen de cada una.
3. **Productos:** nombre, precio, y en la misma pantalla sus **colores** (con foto) y sus **tallas**.
4. **Colores de producto:** para añadir fotos extra a un color.
5. **Promociones:** descuento por % con fechas; activa la cuenta regresiva en la portada.
6. **Banners / Banners promocionales / Tarjetas de guía:** portada.
7. **Páginas informativas:** revisa y ajusta los textos legales con tus datos reales.

> Los textos legales son una plantilla base conforme a la Ley 1480 de 2011 y la Ley 1581 de 2012.
> Deben ser revisados por quien asesore legalmente al negocio antes de publicar.

## Despliegue en Render

1. Sube el repositorio a GitHub.
2. En Render: New > Blueprint (usa `render.yaml`) o Web Service manual con
   Build `./build.sh` y Start `gunicorn diferent777.wsgi:application`.
3. Variables de entorno (las marcadas `sync: false` se escriben a mano en Render):
   `DATABASE_URL` (cadena de Neon), `SITE_URL` (ej. `https://diferent777.onrender.com`),
   Cloudinary, `SITE_WHATSAPP_NUMBER`, redes sociales, claves de pago y las tres
   `DJANGO_SUPERUSER_*` para crear el administrador en el primer despliegue.
4. `build.sh` instala, recolecta estáticos, migra, ejecuta `seed_tienda` y crea el superusuario.

Sin `SITE_WHATSAPP_NUMBER` los botones de WhatsApp no aparecen y el pedido termina en la página
de confirmación.

## Pagos

- **Wompi:** en el panel de Wompi configura la URL de eventos `https://TU-DOMINIO/pagos/wompi/eventos/`
  y copia el secreto de integridad y el de eventos. Con `WOMPI_SANDBOX=True` usa llaves de pruebas.
- **Addi y Sistecrédito:** `payments/addi.py` y `payments/sistecredito.py` son esqueletos: la URL y el
  payload deben confirmarse con la documentación de tu convenio. Mientras no haya credenciales, el
  pedido queda registrado y se gestiona con un asesor por WhatsApp.

## Estructura

```
diferent777/   configuración (settings, urls)
core/          portada, páginas informativas, sitemap, comando seed_tienda
catalog/       categorías, productos, colores, tallas, galería, reseñas, promociones
orders/        carrito (producto + color + talla) y pedidos
payments/      Wompi (checkout + webhook), Addi, Sistecrédito
accounts/      registro e inicio de sesión de clientes
templates/     base, navbar, footer
static/        css/main.css y js/ (sin JavaScript inline en los templates)
```
