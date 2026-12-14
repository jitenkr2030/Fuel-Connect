from django.contrib import admin
from .models import Partner, PartnerLocation, PartnerAgreement, PartnerStatus


@admin.register(Partner)
class PartnerAdmin(admin.ModelAdmin):
    list_display = ('partner_id', 'pump_name', 'city', 'state', 'status', 'commission_rate', 'created_at')
    list_filter = ('status', 'state')
    search_fields = ('partner_id', 'pump_name', 'mobile', 'email')
    readonly_fields = ('created_at', 'activated_at')


admin.site.register(PartnerLocation)
admin.site.register(PartnerAgreement)
