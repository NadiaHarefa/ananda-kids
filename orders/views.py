from django.db import transaction
from .models import OrderItem


@transaction.atomic
def reduce_stock_for_confirmed_order(order):
    """
    Mengurangi stok hanya sekali ketika order dikonfirmasi.
    """

    if order.stock_reduced:
        return

    items = OrderItem.objects.select_related("product").filter(order=order)

    for item in items:
        product = item.product

        if product is None:
            continue

        product.stock = max(0, product.stock - item.quantity)
        product.save(update_fields=["stock"])

    order.stock_reduced = True
    order.save(update_fields=["stock_reduced"])