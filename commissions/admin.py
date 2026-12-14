from django.contrib import admin
from .models import CommissionRule, CommissionLedger


@admin.register(CommissionRule)
class CommissionRuleAdmin(admin.ModelAdmin):
    list_display = ('scope', 'partner', 'product', 'rate', 'priority', 'active')


@admin.register(CommissionLedger)
class CommissionLedgerAdmin(admin.ModelAdmin):
    list_display = ('partner', 'order_item', 'gross', 'rate', 'amount', 'status', 'created_at')
    list_filter = ('status',)
    search_fields = ('partner__partner_id',)
