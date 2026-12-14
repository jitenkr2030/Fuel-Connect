"""Admin for the accounts app (custom user model)."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class FuelConnectUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'mobile', 'role', 'is_active', 'is_staff')
    list_filter = ('role', 'is_active', 'is_staff')
    fieldsets = UserAdmin.fieldsets + (
        ('FuelConnect', {'fields': ('role', 'mobile', 'otp_verified')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('FuelConnect', {'fields': ('role', 'mobile', 'otp_verified')}),
    )
    search_fields = ('username', 'email', 'mobile')
