"""Digital delivery: entitlements, secure download links and download logs.

Automatic delivery happens after confirmed payment: the product becomes
available in the customer account, with download expiry rules and download
limits where appropriate. Re-download is allowed within the permitted policy.
"""

from django.db import models


class DigitalEntitlement(models.Model):
    """Grants a customer access to a purchased product."""

    customer = models.ForeignKey('customers.CustomerProfile', on_delete=models.CASCADE,
                                 related_name='entitlements')
    product = models.ForeignKey('catalog.Product', on_delete=models.PROTECT,
                                related_name='entitlements')
    order = models.ForeignKey('orders.Order', on_delete=models.PROTECT, related_name='entitlements')
    granted_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    downloads_used = models.PositiveIntegerField(default=0)
    max_downloads = models.PositiveIntegerField(default=5)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-granted_at']
        unique_together = ('customer', 'product', 'order')

    def __str__(self):
        return f'{self.customer} -> {self.product.name}'

    @property
    def can_download(self):
        if not self.active:
            return False
        if self.max_downloads and self.downloads_used >= self.max_downloads:
            return False
        return True


class DownloadLog(models.Model):
    entitlement = models.ForeignKey(DigitalEntitlement, on_delete=models.CASCADE,
                                    related_name='downloads')
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    token = models.CharField(max_length=64, blank=True)
    downloaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-downloaded_at']
