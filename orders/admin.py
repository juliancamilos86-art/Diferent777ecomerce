from django.contrib import admin

from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    fields = ("product", "color", "size_name", "quantity", "unit_price")
    readonly_fields = ("product", "color", "size_name", "quantity", "unit_price")
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "customer_name", "customer_phone", "payment_method", "status", "total", "created_at")
    list_filter = ("status", "payment_method")
    list_editable = ("status",)
    search_fields = ("customer_name", "customer_phone", "customer_email")
    date_hierarchy = "created_at"
    readonly_fields = ("wompi_transaction_id", "accepted_terms", "total", "created_at")
    inlines = [OrderItemInline]
