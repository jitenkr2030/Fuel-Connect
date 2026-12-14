"""Cart app: shopping cart for a customer or anonymous session."""

from django.conf import settings
from django.db import models


class Cart(models.Model):
    """A cart belongs to a logged-in customer or an anonymous session key."""

    customer = models.ForeignKey('customers.CustomerProfile', on_delete=models.CASCADE,
                                 null=True, blank=True, related_name='carts')
    session_key = models.CharField(max_length=64, blank=True, db_index=True)
    attribution = models.ForeignKey('qr_tracking.AttributionSession', on_delete=models.SET_NULL,
                                    null=True, blank=True, related_name='carts')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    @property
    def subtotal(self):
        return sum(item.line_total for item in self.items.all())

    @property
    def item_count(self):
        return sum(item.quantity for item in self.items.all())


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('catalog.Product', on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        unique_together = ('cart', 'product')

    @property
    def line_total(self):
        return self.product.effective_price * self.quantity

    def __str__(self):
        return f'{self.quantity} x {self.product.name}'
