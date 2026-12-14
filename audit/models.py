"""Audit app: security and activity records.

Audit logs capture who did what to which object, so commission attribution,
refunds, payouts and admin actions can be audited after the fact.
"""

import json

from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                             null=True, blank=True, related_name='audit_logs')
    action = models.CharField(max_length=80)
    target = models.CharField(max_length=160, blank=True)
    details_json = models.TextField(blank=True, default='')
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.action} {self.target}'

    @property
    def details(self):
        try:
            return json.loads(self.details_json) if self.details_json else {}
        except json.JSONDecodeError:
            return {}

    @details.setter
    def details(self, value):
        self.details_json = json.dumps(value, default=str)
