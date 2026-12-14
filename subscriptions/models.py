"""Subscriptions app: partner subscription plans and renewals.

Proposed test prices (not validated market prices). The basic QR is free during
the pilot; paid plans charge for measurable additional value.
"""

from django.db import models


class SubscriptionPlan(models.Model):
    name = models.CharField(max_length=80, unique=True)
    price = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    interval = models.CharField(max_length=10, choices=[('monthly', 'Monthly'), ('annual', 'Annual')],
                                default='monthly')
    features = models.TextField(blank=True, help_text='One feature per line.')
    trial_days = models.PositiveIntegerField(default=0)
    active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'price']

    def __str__(self):
        return f'{self.name} (INR {self.price}/{self.interval})'


class PartnerSubscription(models.Model):
    partner = models.ForeignKey('partners.Partner', on_delete=models.CASCADE,
                                related_name='subscriptions')
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.PROTECT, related_name='subscriptions')
    status = models.CharField(max_length=20,
                              choices=[('trial', 'Trial'), ('active', 'Active'),
                                       ('past_due', 'Past due'), ('cancelled', 'Cancelled'),
                                       ('expired', 'Expired')], default='active')
    started_at = models.DateTimeField(auto_now_add=True)
    renews_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-started_at']

    def __str__(self):
        return f'{self.partner.partner_id} - {self.plan.name}'
