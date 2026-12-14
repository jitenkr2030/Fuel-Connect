from django.contrib import admin
from .models import Payment, Refund


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('gateway_txn_id', 'order', 'method', 'amount', 'status', 'created_at')
    list_filter = ('status', 'method')
    search_fields = ('gateway_txn_id', 'order__order_number')


admin.site.register(Refund)
