from django.contrib import admin
from .models import Coupon, CouponRedemption


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ('code', 'discount_type', 'value', 'uses', 'max_uses', 'active', 'expires_at')
    list_filter = ('active', 'discount_type')


admin.site.register(CouponRedemption)
