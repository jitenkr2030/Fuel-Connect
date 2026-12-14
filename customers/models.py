"""Customers app: customer profiles and wishlist.

A customer browses without mandatory registration, but to save a wishlist,
checkout and access the purchased-products library they register with a mobile
number and OTP.
"""

import uuid

from django.conf import settings
from django.db import models


def _new_referral_code():
    return 'FC' + uuid.uuid4().hex[:8].upper()


class CustomerProfile(models.Model):
    """Extended profile for a customer-role user."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='customer_profile'
    )
    name = models.CharField(max_length=120, blank=True)
    email = models.EmailField(blank=True)
    mobile = models.CharField(max_length=15, blank=True, db_index=True)
    # Saved payment/order details where appropriate (last-used labels only,
    # never raw card numbers).
    default_city = models.CharField(max_length=80, blank=True)
    # Privacy & consent: marketing communication requires explicit opt-in.
    marketing_consent = models.BooleanField(default=False)
    # Self-service data export / deletion request tracking.
    data_export_requested_at = models.DateTimeField(null=True, blank=True)
    account_deletion_requested_at = models.DateTimeField(null=True, blank=True)
    # Referral: every customer gets a shareable referral code.
    referral_code = models.CharField(max_length=20, unique=True, db_index=True,
                                     default=_new_referral_code)
    referred_by = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='referrals')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.name or self.user.username


class Wishlist(models.Model):
    """A customer's saved products."""

    customer = models.ForeignKey(
        CustomerProfile, on_delete=models.CASCADE, related_name='wishlists'
    )
    name = models.CharField(max_length=80, default='My Wishlist')
    products = models.ManyToManyField('catalog.Product', blank=True, related_name='wishlisted_in')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.customer} - {self.name}'


class ReferralReward(models.Model):
    """Records a successful referral conversion and any reward granted.

    A referral converts when the referred customer places their first paid
    order; both referrer and referee may receive a reward (e.g. a coupon).
    """

    referrer = models.ForeignKey(CustomerProfile, on_delete=models.CASCADE,
                                 related_name='referral_rewards_given')
    referred = models.OneToOneField(CustomerProfile, on_delete=models.CASCADE,
                                    related_name='referral_reward_received')
    order = models.ForeignKey('orders.Order', on_delete=models.SET_NULL, null=True, blank=True,
                              related_name='referral_rewards')
    reward_type = models.CharField(max_length=20, default='coupon',
                                   choices=[('coupon', 'Coupon'), ('credit', 'Wallet credit'),
                                            ('none', 'No reward')])
    reward_value = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    granted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.referrer} -> {self.referred} ({self.reward_type})'
