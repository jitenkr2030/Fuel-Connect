from django.contrib import admin
from .models import SupportTicket, TicketMessage, FAQ


@admin.register(SupportTicket)
class SupportTicketAdmin(admin.ModelAdmin):
    list_display = ('id', 'customer', 'subject', 'status', 'is_refund_request', 'created_at')
    list_filter = ('status', 'is_refund_request')
    search_fields = ('subject',)


admin.site.register(TicketMessage)


@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):
    list_display = ('category', 'question', 'published', 'order')
    list_filter = ('category', 'published')
    search_fields = ('question', 'answer')
    list_editable = ('published', 'order')
