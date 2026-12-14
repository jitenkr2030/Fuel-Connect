"""Reviews app: product ratings and feedback."""

from django.db import models


class Review(models.Model):
    product = models.ForeignKey('catalog.Product', on_delete=models.CASCADE, related_name='reviews')
    customer = models.ForeignKey('customers.CustomerProfile', on_delete=models.SET_NULL,
                                 null=True, related_name='reviews')
    rating = models.PositiveSmallIntegerField(default=5, help_text='1 to 5')
    title = models.CharField(max_length=160, blank=True)
    body = models.TextField(blank=True)
    approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('product', 'customer')

    def __str__(self):
        return f'{self.rating}* {self.title} on {self.product.name}'
