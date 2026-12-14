"""Catalog app: categories, products, bundles and versions.

FuelConnect should not be limited to downloadable PDFs. The product engine
supports: PDF/eBook, Excel template, Calculator, Web application, Video course,
Audio learning, ZIP bundle, Subscription, Software utility and AI tool.
"""

from django.db import models


class Category(models.Model):
    """One of the 20 master catalogue categories."""

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)
    parent = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True,
                               related_name='children')
    order = models.PositiveIntegerField(default=0)
    icon = models.CharField(max_length=40, blank=True, help_text='Emoji or icon name')
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['order', 'name']
        verbose_name_plural = 'Categories'

    def __str__(self):
        return self.name


class ProductFormat(models.TextChoices):
    PDF = 'pdf', 'PDF / eBook'
    EXCEL = 'excel', 'Excel template'
    CALCULATOR = 'calculator', 'Calculator (interactive)'
    WEBAPP = 'webapp', 'Web application'
    VIDEO = 'video', 'Video course'
    AUDIO = 'audio', 'Audio learning'
    ZIP = 'zip', 'ZIP bundle'
    SUBSCRIPTION = 'subscription', 'Subscription'
    SOFTWARE = 'software', 'Software utility'
    AI = 'ai', 'AI tool'


class ProductStatus(models.TextChoices):
    DRAFT = 'draft', 'Draft'
    PUBLISHED = 'published', 'Published'
    ARCHIVED = 'archived', 'Archived'


class Product(models.Model):
    """A digital product in the FuelConnect catalogue."""

    sku = models.CharField(max_length=40, unique=True, db_index=True)
    slug = models.SlugField(max_length=160, unique=True)
    name = models.CharField(max_length=200)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='products')
    format = models.CharField(max_length=20, choices=ProductFormat.choices, default=ProductFormat.PDF)
    short_description = models.CharField(max_length=240, blank=True)
    description = models.TextField()
    features = models.TextField(blank=True, help_text='One feature per line.')
    what_you_receive = models.TextField(blank=True, help_text='One item per line.')
    instructions = models.TextField(blank=True)
    compatibility = models.CharField(max_length=240, blank=True)
    preview_url = models.URLField(blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    discount_price = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    image = models.ImageField(upload_to='products/', null=True, blank=True)
    is_bundle = models.BooleanField(default=False)
    featured = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=ProductStatus.choices,
                              default=ProductStatus.PUBLISHED)
    access_duration_days = models.PositiveIntegerField(null=True, blank=True,
                                                       help_text='Null = lifetime access')
    download_limit = models.PositiveIntegerField(default=5)
    refund_eligible = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['status', 'featured'])]

    def __str__(self):
        return self.name

    @property
    def effective_price(self):
        return self.discount_price if self.discount_price else self.price


class ProductBundleItem(models.Model):
    """Products that make up a bundle product."""

    bundle = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='bundle_items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='included_in_bundles')
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        unique_together = ('bundle', 'product')

    def __str__(self):
        return f'{self.bundle.name} -> {self.product.name}'


class ProductVersion(models.Model):
    """Versioned file for a product."""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='versions')
    version = models.CharField(max_length=20)
    notes = models.TextField(blank=True)
    file = models.FileField(upload_to='product_files/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('product', 'version')

    def __str__(self):
        return f'{self.product.name} v{self.version}'
