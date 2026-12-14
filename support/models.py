"""Support app: customer complaints, queries and refund requests."""

from django.db import models


class TicketStatus(models.TextChoices):
    OPEN = 'open', 'Open'
    ANSWERED = 'answered', 'Answered'
    RESOLVED = 'resolved', 'Resolved'
    CLOSED = 'closed', 'Closed'


class SupportTicket(models.Model):
    customer = models.ForeignKey('customers.CustomerProfile', on_delete=models.SET_NULL,
                                 null=True, blank=True, related_name='tickets')
    order = models.ForeignKey('orders.Order', on_delete=models.SET_NULL, null=True, blank=True,
                              related_name='tickets')
    subject = models.CharField(max_length=200)
    body = models.TextField()
    status = models.CharField(max_length=20, choices=TicketStatus.choices, default=TicketStatus.OPEN)
    is_refund_request = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'#{self.id} {self.subject}'


class TicketMessage(models.Model):
    ticket = models.ForeignKey(SupportTicket, on_delete=models.CASCADE, related_name='messages')
    author = models.CharField(max_length=160, blank=True)
    body = models.TextField()
    staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']


class FAQ(models.Model):
    """Frequently asked questions shown on the public FAQ page."""

    category = models.CharField(max_length=80, default='General',
                                help_text='Grouping label, e.g. Orders, Payments, Downloads')
    question = models.CharField(max_length=240)
    answer = models.TextField()
    order = models.PositiveIntegerField(default=0)
    published = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['category', 'order', 'id']
        verbose_name = 'FAQ entry'
        verbose_name_plural = 'FAQ entries'

    def __str__(self):
        return self.question
