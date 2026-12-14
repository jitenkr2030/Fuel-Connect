"""Notifications app: email, SMS and alerts.

Channels (email, SMS, WhatsApp) are sent through approved providers with the
required customer consent. This demo stores notifications and logs them rather
than dispatching to a real provider.
"""

from django.conf import settings
from django.db import models


class Channel(models.TextChoices):
    EMAIL = 'email', 'Email'
    SMS = 'sms', 'SMS'
    WHATSAPP = 'whatsapp', 'WhatsApp'
    INAPP = 'inapp', 'In-app'


class NotificationTemplate(models.Model):
    kind = models.CharField(max_length=60, unique=True)
    subject = models.CharField(max_length=200, blank=True)
    body = models.TextField()
    channel = models.CharField(max_length=10, choices=Channel.choices, default=Channel.INAPP)

    def __str__(self):
        return self.kind


class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='notifications', null=True, blank=True)
    kind = models.CharField(max_length=60)
    subject = models.CharField(max_length=200, blank=True)
    body = models.TextField(blank=True)
    channel = models.CharField(max_length=10, choices=Channel.choices, default=Channel.INAPP)
    sent = models.BooleanField(default=False)
    read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.kind} -> {self.user}'
