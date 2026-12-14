"""Accounts app: authentication, users and roles.

FuelConnect has six main platform users:
  1. Customer        - discovers and purchases digital products.
  2. Petrol Pump Partner - shares products through QR codes and earns commission.
  3. FuelConnect Admin   - manages the complete platform.
  4. Product Manager - creates and manages FuelConnect products.
  5. Creator/Vendor  - later uploads and sells approved digital products.
  6. Support Team    - handles customer queries, refunds and complaints.
"""

from django.contrib.auth.models import AbstractUser
from django.db import models


class Role(models.TextChoices):
    CUSTOMER = 'customer', 'Customer'
    PARTNER = 'partner', 'Petrol Pump Partner'
    ADMIN = 'admin', 'FuelConnect Admin'
    PRODUCT_MANAGER = 'product_manager', 'Product Manager'
    CREATOR = 'creator', 'Creator / Vendor'
    SUPPORT = 'support', 'Support Team'


class User(AbstractUser):
    """FuelConnect user. Carries a role and a mobile number for OTP login."""

    role = models.CharField(
        max_length=20, choices=Role.choices, default=Role.CUSTOMER
    )
    mobile = models.CharField(max_length=15, blank=True, db_index=True)
    # OTP verification state for mobile-number registration.
    otp_verified = models.BooleanField(default=False)

    class Meta:
        ordering = ['username']

    def __str__(self):
        return f'{self.get_full_name() or self.username} ({self.get_role_display()})'

    @property
    def is_customer(self):
        return self.role == Role.CUSTOMER

    @property
    def is_partner(self):
        return self.role == Role.PARTNER

    @property
    def is_admin_role(self):
        return self.role == Role.ADMIN or self.is_superuser
