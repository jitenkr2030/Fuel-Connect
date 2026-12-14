"""Analytics app: daily performance snapshots.

Most analytics are computed live from QR scans, orders and commissions, but a
rolled-up DailyStat makes partner dashboards and reports fast and cheap.
"""

from django.db import models


class DailyStat(models.Model):
    """One row per partner per day."""

    partner = models.ForeignKey('partners.Partner', on_delete=models.CASCADE,
                                related_name='daily_stats')
    date = models.DateField(db_index=True)
    qr_scans = models.PositiveIntegerField(default=0)
    unique_visitors = models.PositiveIntegerField(default=0)
    product_views = models.PositiveIntegerField(default=0)
    add_to_cart = models.PositiveIntegerField(default=0)
    orders = models.PositiveIntegerField(default=0)
    successful_purchases = models.PositiveIntegerField(default=0)
    cancelled_orders = models.PositiveIntegerField(default=0)
    gross_sales = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    commission_earned = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta:
        ordering = ['-date']
        unique_together = ('partner', 'date')

    def __str__(self):
        return f'{self.partner.partner_id} {self.date}'

    @property
    def conversion_rate(self):
        if not self.qr_scans:
            return 0
        return round(self.successful_purchases / self.qr_scans * 100, 2)


class EventType(models.TextChoices):
    VIEW = 'view', 'Product view'
    ADD_TO_CART = 'add_to_cart', 'Add to cart'


class ProductEvent(models.Model):
    """A single product-level engagement event, attributed to a pump partner.

    Powers the partner dashboard's product-views and add-to-cart KPIs without
    fingerprinting the visitor: only the attribution session (first-party QR
    referral) is recorded.
    """

    product = models.ForeignKey('catalog.Product', on_delete=models.CASCADE,
                                related_name='events')
    partner = models.ForeignKey('partners.Partner', on_delete=models.SET_NULL, null=True,
                                blank=True, related_name='product_events')
    attribution = models.ForeignKey('qr_tracking.AttributionSession', on_delete=models.SET_NULL,
                                    null=True, blank=True, related_name='product_events')
    kind = models.CharField(max_length=20, choices=EventType.choices)
    session_key = models.CharField(max_length=64, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['product', 'kind'])]

    def __str__(self):
        return f'{self.kind} {self.product_id}'
