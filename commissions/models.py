"""Commissions app: partner commission rules and ledger.

Illustrative 80:20 split: on a ₹99 sale, FuelConnect share ₹79.20, partner
commission ₹19.80, before applicable taxes, gateway costs, refunds and other
agreed adjustments. Commission rules can be global, product-specific or
partner-specific, evaluated by priority.
"""

from django.db import models


class CommissionRuleScope(models.TextChoices):
    GLOBAL = 'global', 'Global default'
    PRODUCT = 'product', 'Product-specific'
    PARTNER = 'partner', 'Partner-specific'


class CommissionRule(models.Model):
    """A commission rate rule. Higher priority wins."""

    scope = models.CharField(max_length=20, choices=CommissionRuleScope.choices,
                             default=CommissionRuleScope.GLOBAL)
    product = models.ForeignKey('catalog.Product', on_delete=models.CASCADE, null=True,
                                blank=True, related_name='commission_rules')
    partner = models.ForeignKey('partners.Partner', on_delete=models.CASCADE, null=True,
                                blank=True, related_name='commission_rules')
    rate = models.DecimalField(max_digits=5, decimal_places=4, default=0.20,
                               help_text='Partner commission rate (0.20 = 20%).')
    priority = models.PositiveIntegerField(default=0,
                                           help_text='Higher priority overrides lower.')
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-priority']

    def __str__(self):
        return f'{self.get_scope_display()} {self.rate}'


class CommissionStatus(models.TextChoices):
    PENDING = 'pending', 'Pending'
    APPROVED = 'approved', 'Approved'
    PAID = 'paid', 'Paid'
    REVERSED = 'reversed', 'Reversed (refund)'


class CommissionLedger(models.Model):
    """A single commission entry tied to an order item."""

    order_item = models.ForeignKey('orders.OrderItem', on_delete=models.PROTECT,
                                   related_name='commissions')
    partner = models.ForeignKey('partners.Partner', on_delete=models.PROTECT,
                                related_name='commission_ledger')
    attribution = models.ForeignKey('qr_tracking.AttributionSession', on_delete=models.SET_NULL,
                                    null=True, blank=True)
    gross = models.DecimalField(max_digits=10, decimal_places=2)
    rate = models.DecimalField(max_digits=5, decimal_places=4, default=0.20)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=CommissionStatus.choices,
                              default=CommissionStatus.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    settled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'Commission ledger'

    def __str__(self):
        return f'{self.partner.partner_id} {self.amount} ({self.status})'
