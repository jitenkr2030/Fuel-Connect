"""Product assets: digital file management and signed download links."""

from django.db import models


class AssetKind(models.TextChoices):
    FILE = 'file', 'Primary file'
    SAMPLE = 'sample', 'Preview / sample'
    GALLERY = 'gallery', 'Gallery image'
    EXTRA = 'extra', 'Extra resource'


class ProductAsset(models.Model):
    """A managed digital file attached to a product."""

    product = models.ForeignKey('catalog.Product', on_delete=models.CASCADE, related_name='assets')
    kind = models.CharField(max_length=20, choices=AssetKind.choices, default=AssetKind.FILE)
    label = models.CharField(max_length=120, blank=True)
    file = models.FileField(upload_to='product_assets/', null=True, blank=True)
    external_url = models.URLField(blank=True, help_text='For streaming assets, e.g. video/audio')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.product.name} - {self.get_kind_display()}'


class AssetDownloadLog(models.Model):
    """Audit log of asset downloads (signed, expiring URLs)."""

    asset = models.ForeignKey(ProductAsset, on_delete=models.SET_NULL, null=True, related_name='downloads')
    customer = models.ForeignKey('customers.CustomerProfile', on_delete=models.SET_NULL,
                                 null=True, related_name='asset_downloads')
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    token = models.CharField(max_length=64, blank=True)
    downloaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-downloaded_at']
