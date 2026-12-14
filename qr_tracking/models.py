"""QR tracking and attribution engine.

This is the most important technology connecting petrol pumps with sales.

QR tracking flow:
  1. Customer scans a QR code.
  2. FuelConnect identifies the pump ID.
  3. The platform records a scan event, subject to privacy controls.
  4. A first-party attribution token/session is created.
  5. Customer browses products.
  6. Customer completes a purchase.
  7. The order records the eligible partner attribution.
  8. Commission is calculated after the applicable confirmation/refund rules.
"""

import uuid

from django.conf import settings
from django.db import models


def _new_session_id():
    return uuid.uuid4().hex


class QRStatus(models.TextChoices):
    ACTIVE = 'active', 'Active'
    INACTIVE = 'inactive', 'Inactive'
    SUSPENDED = 'suspended', 'Suspended'


class QRCode(models.Model):
    """A permanent QR code for a partner (or a campaign-specific one)."""

    partner = models.ForeignKey('partners.Partner', on_delete=models.CASCADE, related_name='qr_codes')
    location = models.ForeignKey(
        'partners.PartnerLocation', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='qr_codes',
    )
    code = models.CharField(max_length=40, unique=True, db_index=True,
                            help_text='Landing slug, e.g. DEL001')
    landing_url = models.CharField(max_length=120, default='/pump/DEL001/')
    campaign = models.CharField(max_length=80, blank=True, help_text='Optional campaign tag')
    image = models.ImageField(upload_to='qr/', null=True, blank=True)
    status = models.CharField(max_length=20, choices=QRStatus.choices, default=QRStatus.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'QR {self.code} ({self.partner.partner_id})'


class QRScan(models.Model):
    """A recorded QR scan event (subject to privacy controls)."""

    qr = models.ForeignKey(QRCode, on_delete=models.CASCADE, related_name='scans')
    session_id = models.CharField(max_length=64, db_index=True)
    campaign = models.CharField(max_length=80, blank=True)
    landing_page = models.CharField(max_length=160, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)
    scanned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-scanned_at']

    def __str__(self):
        return f'Scan {self.qr.code} @ {self.scanned_at:%Y-%m-%d %H:%M}'


class AttributionSession(models.Model):
    """First-party attribution session created on QR scan.

    Persisted across login and checkout. The last eligible FuelConnect QR
    referral within the attribution window wins; cancelled and fully refunded
    orders are excluded from final commission.
    """

    session_id = models.CharField(max_length=64, unique=True, db_index=True,
                                  default=_new_session_id)
    qr = models.ForeignKey(QRCode, on_delete=models.CASCADE, related_name='sessions')
    partner = models.ForeignKey('partners.Partner', on_delete=models.CASCADE, related_name='attribution_sessions')
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    status = models.CharField(max_length=20, default='open',
                              choices=[('open', 'Open'), ('converted', 'Converted'),
                                       ('expired', 'Expired')])

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Attr {self.partner.partner_id} {self.status}'
