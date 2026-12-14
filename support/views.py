"""Support views: customer support tickets and the public FAQ page."""

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from orders.models import Order
from .models import SupportTicket, TicketMessage, TicketStatus, FAQ


def faq(request):
    """Public, searchable FAQ grouped by category."""
    q = request.GET.get('q', '').strip()
    qs = FAQ.objects.filter(published=True)
    if q:
        qs = qs.filter(question__icontains=q) | qs.filter(answer__icontains=q)
    grouped = {}
    for faq_item in qs:
        grouped.setdefault(faq_item.category, []).append(faq_item)
    return render(request, 'support/faq.html', {'grouped': grouped, 'q': q})


@login_required
def ticket_list(request):
    """The customer's support ticket history."""
    profile = request.user.customer_profile
    tickets = profile.tickets.order_by('-created_at')
    return render(request, 'support/ticket_list.html', {'tickets': tickets})


@login_required
def ticket_create(request):
    """Create a new support ticket (optionally a refund request for an order)."""
    profile = request.user.customer_profile
    orders = profile.orders.all()
    if request.method == 'POST':
        subject = request.POST.get('subject', '').strip()
        body = request.POST.get('body', '').strip()
        order_number = request.POST.get('order', '').strip()
        is_refund = request.POST.get('is_refund_request') == 'on'
        order = Order.objects.filter(order_number=order_number, customer=profile).first()
        if subject and body:
            ticket = SupportTicket.objects.create(
                customer=profile, order=order, subject=subject, body=body,
                is_refund_request=is_refund, status=TicketStatus.OPEN,
            )
            TicketMessage.objects.create(ticket=ticket, author=profile.name or profile.user.username,
                                         body=body, staff=False)
            return redirect('ticket_detail', pk=ticket.pk)
        return render(request, 'support/ticket_form.html', {
            'orders': orders, 'error': 'Subject and details are required.'})
    return render(request, 'support/ticket_form.html', {'orders': orders})


@login_required
def ticket_detail(request, pk):
    """View a ticket and append a customer reply."""
    profile = request.user.customer_profile
    ticket = get_object_or_404(SupportTicket, pk=pk, customer=profile)
    if request.method == 'POST':
        body = request.POST.get('body', '').strip()
        if body:
            TicketMessage.objects.create(ticket=ticket, author=profile.name or profile.user.username,
                                         body=body, staff=False)
            if ticket.status == TicketStatus.ANSWERED:
                ticket.status = TicketStatus.OPEN
                ticket.save(update_fields=['status'])
        return redirect('ticket_detail', pk=ticket.pk)
    return render(request, 'support/ticket_detail.html', {'ticket': ticket})
