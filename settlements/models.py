"""Settlements app: partner payout batches and statements."""

from django.db import models


class SettlementStatus(models.TextChoices):
    PENDING = 'pending', 'Pending Approval'
    APPROVED = 'approved', 'Approved'
    PAID = 'paid', 'Paid'
    FAILED = 'failed', 'Failed'


class Settlement(models.Model):
    """A payout batch for a partner over a period."""

    partner = models.ForeignKey('partners.Partner', on_delete=models.PROTECT,
                                related_name='settlements')
    period_start = models.DateField()
    period_end = models.DateField()
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=SettlementStatus.choices,
                              default=SettlementStatus.PENDING)
    bank_reference = models.CharField(max_length=80, blank=True)
    statement_pdf = models.FileField(upload_to='settlements/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.partner.partner_id} {self.amount} ({self.status})'


class SettlementItem(models.Model):
    """A commission ledger entry included in a settlement."""

    settlement = models.ForeignKey(Settlement, on_delete=models.CASCADE, related_name='items')
    commission = models.OneToOneField('commissions.CommissionLedger', on_delete=models.PROTECT,
                                      related_name='settlement_item')

    class Meta:
        ordering = ['id']
