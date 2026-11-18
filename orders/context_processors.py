from .cart import Cart


def cart_summary(request):
    """Expone {{ cart_items_count }} en cualquier plantilla, para el icono del navbar."""
    try:
        cart = Cart(request)
        return {"cart_items_count": len(cart)}
    except Exception:
        return {"cart_items_count": 0}
