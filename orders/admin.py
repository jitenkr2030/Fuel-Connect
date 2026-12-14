from django.contrib import admin
from .models import Order, OrderItem


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('order_number', 'customer', 'partner', 'status', 'total', 'created_at', 'paid_at')
    list_filter = ('status',)
    search_fields = ('order_number', 'customer__name', 'partner__partner_id')
    readonly_fields = ('created_at', 'paid_at')


admin.site.register(OrderItem)
