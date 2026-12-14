from django.contrib import admin
from .models import Settlement, SettlementItem


@admin.register(Settlement)
class SettlementAdmin(admin.ModelAdmin):
    list_display = ('partner', 'period_start', 'period_end', 'amount', 'status', 'created_at')
    list_filter = ('status',)
    search_fields = ('partner__partner_id',)


admin.site.register(SettlementItem)
