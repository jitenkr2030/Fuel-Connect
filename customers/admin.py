from django.contrib import admin
from .models import CustomerProfile, Wishlist, ReferralReward


@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'name', 'mobile', 'email', 'marketing_consent', 'created_at')
    search_fields = ('name', 'mobile', 'email', 'user__username')
    list_filter = ('marketing_consent',)


admin.site.register(Wishlist)
admin.site.register(ReferralReward)
