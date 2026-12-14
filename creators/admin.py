from django.contrib import admin
from .models import Creator, CreatorProduct, CreatorEarning, CreatorPayoutRequest


admin.site.register(Creator)
admin.site.register(CreatorProduct)
admin.site.register(CreatorEarning)
admin.site.register(CreatorPayoutRequest)
