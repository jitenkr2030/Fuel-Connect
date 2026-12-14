from django.contrib import admin
from .models import QRCode, QRScan, AttributionSession


@admin.register(QRCode)
class QRCodeAdmin(admin.ModelAdmin):
    list_display = ('code', 'partner', 'campaign', 'status', 'created_at')
    list_filter = ('status',)
    search_fields = ('code', 'partner__partner_id')


admin.site.register(QRScan)
admin.site.register(AttributionSession)
