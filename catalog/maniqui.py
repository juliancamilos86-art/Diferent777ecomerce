"""
Diferent 777 - Maniqui para armar looks desde el admin (gratis, sin IA).

Zonas del cuerpo: gorra, arriba, abajo y zapatos. Cada prenda cae en una zona segun su
nombre o su categoria (o la que elija el administrador). Las cajas estan en % del maniqui.
"""
import re
import unicodedata

ZONAS = [
    ("gorra", "Gorra", r"\b(gorr|cachucha|sombrero|beanie|visera|cap\b|bucket)"),
    ("zapatos", "Zapatos", r"\b(zapat|tenis|sneaker|bota|botin|calzado|chancla|sandalia|shoe|air ?force|jordan|dunk|yeezy|vans\b|converse|new balance|crocs)"),
    ("abajo", "Abajo", r"\b(pantal|jean|jogger|cargo|baggy|short|bermuda|falda|sudadera|legging)"),
    ("arriba", "Arriba", r"\b(camiset|camis|polo|hoodie|buzo|saco|chaquet|chompa|top\b|blusa|crop|jersey|chaleco|sueter|t-shirt|tshirt|oversize|chamarra|abrigo|vestido)"),
]
ACCESORIOS = (
    r"\b(reloj|pulsera|manilla|anillo|cadena|collar|gafa|lente|correa|cinturon|bolso|morral|rinonera"
    r"|canguro|bufanda|media|calcetin|llavero|perfume|billetera)"
)
ORDEN = ["gorra", "arriba", "abajo", "zapatos"]
NOMBRES = {clave: nombre for clave, nombre, _ in ZONAS}
CAJAS = {"gorra": (30, 0, 40, 13), "arriba": (12, 14, 76, 38), "abajo": (24, 46, 52, 43), "zapatos": (22, 86, 56, 12)}
CENTROS = {clave: (l + w / 2, t + h / 2) for clave, (l, t, w, h) in CAJAS.items()}

MANIQUI_SVG = (
    '<svg class="mq__svg" viewBox="0 0 200 400" aria-hidden="true" focusable="false">'
    '<g fill="var(--surface-2, #2a2a36)" stroke="var(--line, rgba(255,255,255,.15))" stroke-width="1.5">'
    '<circle cx="100" cy="34" r="22"></circle>'
    '<rect x="91" y="54" width="18" height="14" rx="5"></rect>'
    '<path d="M56 72 Q100 60 144 72 L150 128 Q146 170 136 196 L64 196 Q54 170 50 128 Z"></path>'
    '<path d="M56 74 L36 150 L30 206 L40 208 L50 156 L62 112 Z"></path>'
    '<path d="M144 74 L164 150 L170 206 L160 208 L150 156 L138 112 Z"></path>'
    '<path d="M64 194 L136 194 L134 236 L118 356 L104 356 L100 250 L96 356 L82 356 L66 236 Z"></path>'
    '<ellipse cx="88" cy="368" rx="16" ry="8"></ellipse>'
    '<ellipse cx="112" cy="368" rx="16" ry="8"></ellipse>'
    "</g></svg>"
)


def _plano(texto):
    return unicodedata.normalize("NFKD", (texto or "").lower()).encode("ascii", "ignore").decode()


def zona_de(producto):
    """'gorra', 'arriba', 'abajo', 'zapatos' o None (accesorios y prendas sin zona)."""
    for texto in (producto.name, producto.category.name, producto.category.slug):
        plano = _plano(texto)
        if re.search(ACCESORIOS, plano):
            return None
        for clave, _, patron in ZONAS:
            if re.search(patron, plano):
                return clave
    return None


def zona_item(item):
    """Zona de una prenda del look: la que eligio el admin o la automatica."""
    elegida = getattr(item, "zona", "auto") or "auto"
    if elegida == "ninguna":
        return None
    if elegida != "auto":
        return elegida
    return zona_de(item.product)
