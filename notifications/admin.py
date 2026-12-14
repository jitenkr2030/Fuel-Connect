from django.contrib import admin
from .models import Notification, NotificationTemplate


admin.site.register(NotificationTemplate)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('kind', 'user', 'channel', 'sent', 'read', 'created_at')
    list_filter = ('channel', 'sent', 'read')
