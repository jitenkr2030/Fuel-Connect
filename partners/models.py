"""Partners app: petrol pump registration, locations and agreements.

Petrol pumps become the physical distribution network for the digital
marketplace. Each approved partner receives a permanent unique partner ID
(DEL001, RNC001, ...) and one or more QR codes.
"""

from django.conf import settings
from django.db import models


class PartnerStatus(models.TextChoices):
    PENDING = 'pending', 'Pending Verification'
    ACTIVE = 'active', 'Active'
    SUSPENDED = 'suspended', 'Suspended'
    REJECTED = 'rejected', 'Rejected'


class Partner(models.Model):
    """A registered petrol pump partner."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name='partner_profile', null=True, blank=True,
    )
    partner_id = models.CharField(max_length=20, unique=True, db_index=True,
                                  help_text='Permanent unique ID, e.g. DEL001')
    pump_name = models.CharField(max_length=160)
    dealer_business_name = models.CharField(max_length=160, blank=True)
    owner_name = models.CharField(max_length=160)
    mobile = models.CharField(max_length=15, db_index=True)
    email = models.EmailField(blank=True)
    address = models.TextField()
    city = models.CharField(max_length=80)
    state = models.CharField(max_length=80)
    pincode = models.CharField(max_length=10)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    status = models.CharField(
        max_length=20, choices=PartnerStatus.choices, default=PartnerStatus.PENDING
    )
    commission_rate = models.DecimalField(
        max_digits=5, decimal_places=4, default=0.20,
        help_text='Default partner commission rate (0.20 = 20%).'
    )
    bank_account_name = models.CharField(max_length=160, blank=True)
    bank_account_number = models.CharField(max_length=40, blank=True)
    bank_ifsc = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    activated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['partner_id']

    def __str__(self):
        return f'{self.partner_id} - {self.pump_name}'

    @property
    def is_active(self):
        return self.status == PartnerStatus.ACTIVE


class PartnerLocation(models.Model):
    """Multiple QR codes / approved locations for one partner."""

    partner = models.ForeignKey(Partner, on_delete=models.CASCADE, related_name='locations')
    label = models.CharField(max_length=120, help_text='e.g. Counter 1, Highway side')
    address = models.TextField(blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.partner.partner_id} - {self.label}'


class PartnerAgreement(models.Model):
    """Acceptance record of the partner agreement."""

    partner = models.ForeignKey(Partner, on_delete=models.CASCADE, related_name='agreements')
    terms_version = models.CharField(max_length=20, default='1.0')
    accepted_at = models.DateTimeField(auto_now_add=True)
    accepted_by = models.CharField(max_length=160, blank=True)

    class Meta:
        ordering = ['-accepted_at']

    def __str__(self):
        return f'{self.partner.partner_id} v{self.terms_version}'
