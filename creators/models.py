"""Creators app (Phase 2): creator accounts, products and earnings.

Opened once FuelConnect proves demand for its own products. Creator revenue
sharing is a separate split; the existing 80:20 FuelConnect/partner split is
NOT blindly applied to a third-party product sale. The net eligible revenue is
shared between creator, pump partner and FuelConnect per the defined rule.
"""

from django.conf import settings
from django.db import models


class Creator(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                related_name='creator_profile')
    display_name = models.CharField(max_length=160)
    bio = models.TextField(blank=True)
    verified = models.BooleanField(default=False)
    payout_info = models.TextField(blank=True, help_text='Encrypted/stored securely in production.')
    tax_info = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.display_name


class CreatorProduct(models.Model):
    """Links a catalog product to its creator and the creator's revenue share."""

    product = models.OneToOneField('catalog.Product', on_delete=models.CASCADE,
                                   related_name='creator_link')
    creator = models.ForeignKey(Creator, on_delete=models.CASCADE, related_name='products')
    revenue_share = models.DecimalField(max_digits=5, decimal_places=4, default=0.60,
                                        help_text='Creator share of net eligible revenue (0.60 = 60%).')
    status = models.CharField(max_length=20,
                              choices=[('submitted', 'Submitted'), ('approved', 'Approved'),
                                       ('rejected', 'Rejected')], default='submitted')

    def __str__(self):
        return f'{self.product.name} by {self.creator.display_name}'


class CreatorEarning(models.Model):
    creator = models.ForeignKey(Creator, on_delete=models.CASCADE, related_name='earnings')
    order_item = models.ForeignKey('orders.OrderItem', on_delete=models.PROTECT, related_name='creator_earnings')
    gross = models.DecimalField(max_digits=10, decimal_places=2)
    rate = models.DecimalField(max_digits=5, decimal_places=4)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20,
                              choices=[('pending', 'Pending'), ('paid', 'Paid'),
                                       ('reversed', 'Reversed')], default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.creator.display_name} {self.amount}'


class CreatorPayoutRequest(models.Model):
    """A creator's request to withdraw accumulated earnings."""

    creator = models.ForeignKey(Creator, on_delete=models.CASCADE, related_name='payout_requests')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20,
                              choices=[('requested', 'Requested'), ('approved', 'Approved'),
                                       ('paid', 'Paid'), ('rejected', 'Rejected')],
                              default='requested')
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.creator.display_name} {self.amount} ({self.status})'
