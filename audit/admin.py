from django.contrib import admin
from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('action', 'target', 'user', 'created_at')
    search_fields = ('action', 'target')
    readonly_fields = ('created_at',)
