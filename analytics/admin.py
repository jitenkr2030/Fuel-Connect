from django.contrib import admin
from .models import DailyStat, ProductEvent


@admin.register(DailyStat)
class DailyStatAdmin(admin.ModelAdmin):
    list_display = ('partner', 'date', 'qr_scans', 'orders', 'successful_purchases',
                    'gross_sales', 'commission_earned')
    list_filter = ('date',)


admin.site.register(ProductEvent)
