"""Orders app: orders and order items.

An order records the eligible partner attribution so commission can be audited.
Cancelled and fully refunded orders are excluded from final commission.
"""

from django.db import models


class OrderStatus(models.TextChoices):
    CREATED = 'created', 'Created'
    PENDING = 'pending', 'Awaiting Payment'
    PAID = 'paid', 'Paid'
    FAILED = 'failed', 'Payment Failed'
    CANCELLED = 'cancelled', 'Cancelled'
    REFUNDED = 'refunded', 'Refunded'


class Order(models.Model):
    """A customer order with partner attribution."""

    order_number = models.CharField(max_length=24, unique=True, db_index=True)
    customer = models.ForeignKey('customers.CustomerProfile', on_delete=models.PROTECT,
                                 related_name='orders', null=True, blank=True)
    guest_mobile = models.CharField(max_length=15, blank=True)
    attribution = models.ForeignKey('qr_tracking.AttributionSession', on_delete=models.PROTECT,
                                    null=True, blank=True, related_name='orders')
    partner = models.ForeignKey('partners.Partner', on_delete=models.PROTECT,
                                null=True, blank=True, related_name='orders')
    status = models.CharField(max_length=20, choices=OrderStatus.choices,
                              default=OrderStatus.CREATED)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tax = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    coupon = models.ForeignKey('coupons.Coupon', on_delete=models.SET_NULL,
                               null=True, blank=True, related_name='orders')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.order_number

    @property
    def is_commission_eligible(self):
        return self.status == OrderStatus.PAID


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('catalog.Product', on_delete=models.PROTECT)
    product_name = models.CharField(max_length=200)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=8, decimal_places=2)
    line_total = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f'{self.order.order_number} - {self.product_name}'
