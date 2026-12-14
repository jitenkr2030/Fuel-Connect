"""Coupons app: discounts and promotional codes."""

from django.db import models


class DiscountType(models.TextChoices):
    PERCENT = 'percent', 'Percentage'
    FLAT = 'flat', 'Flat amount'


class Coupon(models.Model):
    code = models.CharField(max_length=40, unique=True, db_index=True)
    discount_type = models.CharField(max_length=10, choices=DiscountType.choices,
                                     default=DiscountType.PERCENT)
    value = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    min_order = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    max_uses = models.PositiveIntegerField(default=1000)
    uses = models.PositiveIntegerField(default=0)
    active = models.BooleanField(default=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.code

    @property
    def is_valid(self):
        if not self.active:
            return False
        if self.uses >= self.max_uses:
            return False
        return True


class CouponRedemption(models.Model):
    coupon = models.ForeignKey(Coupon, on_delete=models.PROTECT, related_name='redemptions')
    order = models.ForeignKey('orders.Order', on_delete=models.CASCADE, related_name='coupon_redemptions')
    redeemed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-redeemed_at']
