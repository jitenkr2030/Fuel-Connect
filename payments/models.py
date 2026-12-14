"""Payments app: gateway transactions and refunds.

Payments are verified through server-side gateway webhooks and processed
idempotently. This demo uses a simulated gateway (no real money moves), but the
state machine mirrors a real UPI/card flow.
"""

from django.db import models


class PaymentMethod(models.TextChoices):
    UPI = 'upi', 'UPI'
    CARD = 'card', 'Debit / Credit Card'
    NETBANKING = 'netbanking', 'Net Banking'
    WALLET = 'wallet', 'Wallet'
    SIMULATED = 'simulated', 'Simulated (demo)'


class PaymentStatus(models.TextChoices):
    INITIATED = 'initiated', 'Initiated'
    SUCCESS = 'success', 'Success'
    FAILED = 'failed', 'Failed'
    REFUNDED = 'refunded', 'Refunded'


class Payment(models.Model):
    """A gateway transaction for an order."""

    order = models.ForeignKey('orders.Order', on_delete=models.PROTECT, related_name='payments')
    gateway = models.CharField(max_length=40, default='simulated')
    method = models.CharField(max_length=20, choices=PaymentMethod.choices,
                              default=PaymentMethod.SIMULATED)
    gateway_txn_id = models.CharField(max_length=80, unique=True, db_index=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=PaymentStatus.choices,
                              default=PaymentStatus.INITIATED)
    raw_response = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.gateway_txn_id} ({self.status})'


class Refund(models.Model):
    payment = models.ForeignKey(Payment, on_delete=models.PROTECT, related_name='refunds')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    reason = models.CharField(max_length=160, blank=True)
    status = models.CharField(max_length=20,
                              choices=[('initiated', 'Initiated'), ('completed', 'Completed'),
                                       ('failed', 'Failed')], default='initiated')
    gateway_ref = models.CharField(max_length=80, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Refund {self.amount} for {self.payment.gateway_txn_id}'
