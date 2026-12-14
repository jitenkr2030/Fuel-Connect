"""Partner portal views: dashboard, QR management, commissions, settlements,
marketing tools, reports and printable artwork."""

import csv
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from analytics.models import ProductEvent
from commissions.models import CommissionLedger, CommissionStatus
from orders.models import Order, OrderItem, OrderStatus
from qr_tracking.models import QRCode, QRStatus, QRScan
from settlements.models import Settlement, SettlementStatus
from subscriptions.models import SubscriptionPlan, PartnerSubscription

from fuelconnect.services import generate_qr_image, log_audit
from partners.marketing import qr_svg_bytes, qr_pdf_bytes


def _partner_or_403(request):
    if not request.user.is_authenticated or not getattr(request.user, 'partner_profile', None):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied
    return request.user.partner_profile


def _monthly_breakdown(partner, months=6):
    """Return per-month performance for the last `months` months."""
    today = timezone.now().date().replace(day=1)
    out = []
    for i in range(months - 1, -1, -1):
        m_start = (today - timedelta(days=30 * i))
        m_end = (m_start + timedelta(days=31))
        orders = Order.objects.filter(
            partner=partner, status=OrderStatus.PAID,
            paid_at__date__gte=m_start, paid_at__date__lt=m_end)
        gross = orders.aggregate(s=Sum('total'))['s'] or 0
        scans = QRScan.objects.filter(
            qr__partner=partner, scanned_at__date__gte=m_start,
            scanned_at__date__lt=m_end).count()
        commission = (CommissionLedger.objects.filter(
            partner=partner, created_at__date__gte=m_start,
            created_at__date__lt=m_end).aggregate(s=Sum('amount'))['s'] or 0)
        out.append({
            'month': m_start.strftime('%b %Y'),
            'scans': scans, 'orders': orders.count(),
            'gross': gross, 'commission': commission,
        })
    return out


@login_required
def partner_home(request):
    """Partner dashboard: scans, unique visitors, product views, add-to-cart,
    orders, conversions, gross, commission by status, refund adjustments,
    best sellers and a 30-day sales series."""
    partner = _partner_or_403(request)
    scans = QRScan.objects.filter(qr__partner=partner).count()
    # Unique visitors = distinct session_ids among scans (no fingerprinting).
    unique_visitors = (QRScan.objects.filter(qr__partner=partner)
                       .values('session_id').distinct().count())
    orders = Order.objects.filter(partner=partner)
    successful = orders.filter(status=OrderStatus.PAID)
    cancelled = orders.filter(status__in=[OrderStatus.CANCELLED, OrderStatus.REFUNDED])
    gross = successful.aggregate(s=Sum('total'))['s'] or 0

    # Engagement KPIs from attributed product events.
    events = ProductEvent.objects.filter(partner=partner)
    product_views = events.filter(kind='view').count()
    add_to_cart = events.filter(kind='add_to_cart').count()

    ledger = CommissionLedger.objects.filter(partner=partner)
    by_status = {
        s: ledger.filter(status=s).aggregate(s=Sum('amount'))['s'] or 0
        for s, _ in CommissionStatus.choices
    }
    # Refund adjustments = reversed commission total.
    refund_adjustments = by_status.get(CommissionStatus.REVERSED, 0)

    conversion = round(successful.count() / scans * 100, 2) if scans else 0
    best = _best_sellers(partner)
    series = _last_30_days(partner)
    monthly = _monthly_breakdown(partner)
    return render(request, 'partners/dashboard.html', {
        'partner': partner,
        'scans': scans,
        'unique_visitors': unique_visitors,
        'product_views': product_views,
        'add_to_cart': add_to_cart,
        'orders': orders.count(),
        'successful': successful.count(),
        'cancelled': cancelled.count(),
        'gross': gross,
        'by_status': by_status,
        'pending': by_status.get(CommissionStatus.PENDING, 0),
        'approved': by_status.get(CommissionStatus.APPROVED, 0),
        'paid': by_status.get(CommissionStatus.PAID, 0),
        'refund_adjustments': refund_adjustments,
        'commission_total': sum(by_status.values()) - refund_adjustments,
        'best': best,
        'conversion': conversion,
        'series': series,
        'monthly': monthly,
    })


def _best_sellers(partner):
    return (
        OrderItem.objects.filter(order__partner=partner, order__status=OrderStatus.PAID)
        .values('product_name').annotate(units=Sum('quantity'), revenue=Sum('line_total'))
        .order_by('-revenue')[:5]
    )


def _last_30_days(partner):
    today = timezone.now().date()
    days = []
    for i in range(29, -1, -1):
        d = today - timedelta(days=i)
        orders = Order.objects.filter(
            partner=partner, status=OrderStatus.PAID, paid_at__date=d
        )
        total = orders.aggregate(s=Sum('total'))['s'] or 0
        days.append({'date': d.isoformat(), 'sales': float(total), 'count': orders.count()})
    return days


@login_required
def partner_qr(request):
    """List the partner's QR codes; support regenerating artwork and creating
    a campaign-specific QR code."""
    partner = _partner_or_403(request)
    qr_codes = QRCode.objects.filter(partner=partner)
    base_url = request.build_absolute_uri('/').rstrip('/')
    if request.GET.get('regenerate') == '1':
        for q in qr_codes:
            generate_qr_image(q, base_url)
        log_audit(request.user, 'regenerate_qr', target=partner.partner_id,
                  ip_address=request.META.get('REMOTE_ADDR'))
    if request.method == 'POST' and request.POST.get('action') == 'create_campaign':
        campaign = request.POST.get('campaign', '').strip()[:80]
        location_label = request.POST.get('location_label', '').strip()
        code = f"{partner.partner_id}-{campaign.upper().replace(' ', '-')}"[:40] \
            if campaign else partner.partner_id
        if campaign and not QRCode.objects.filter(code=code).exists():
            from partners.models import PartnerLocation
            loc = None
            if location_label:
                loc, _ = PartnerLocation.objects.get_or_create(
                    partner=partner, label=location_label)
            qr = QRCode.objects.create(
                partner=partner, location=loc, code=code,
                landing_url=f'/pump/{partner.partner_id}/', campaign=campaign,
                status=QRStatus.ACTIVE)
            generate_qr_image(qr, base_url)
            log_audit(request.user, 'create_campaign_qr', target=code,
                      details={'campaign': campaign}, ip_address=request.META.get('REMOTE_ADDR'))
            return redirect('partner_qr')
    return render(request, 'partners/qr.html', {
        'partner': partner, 'qr_codes': qr_codes, 'base_url': base_url,
    })


@login_required
def partner_qr_svg(request, code):
    """Download a QR code as vector SVG."""
    partner = _partner_or_403(request)
    qr = get_object_or_404(QRCode, code=code, partner=partner)
    destination = request.build_absolute_uri('/').rstrip('/') + f'/qr/scan/{qr.code}/'
    svg = qr_svg_bytes(destination)
    resp = HttpResponse(svg, content_type='image/svg+xml')
    resp['Content-Disposition'] = f'attachment; filename="{qr.code}.svg"'
    return resp


@login_required
def partner_qr_pdf(request, code):
    """Download a print-ready QR standee as PDF."""
    partner = _partner_or_403(request)
    qr = get_object_or_404(QRCode, code=code, partner=partner)
    destination = request.build_absolute_uri('/').rstrip('/') + f'/qr/scan/{qr.code}/'
    pdf = qr_pdf_bytes(destination, label=partner.pump_name, partner_id=partner.partner_id)
    resp = HttpResponse(pdf, content_type='application/pdf')
    resp['Content-Disposition'] = f'attachment; filename="{qr.code}-standee.pdf"'
    return resp


@login_required
def partner_poster(request, code):
    """A printable HTML standee/poster page for the QR code."""
    partner = _partner_or_403(request)
    qr = get_object_or_404(QRCode, code=code, partner=partner)
    base_url = request.build_absolute_uri('/').rstrip('/')
    return render(request, 'partners/poster.html', {
        'partner': partner, 'qr': qr, 'base_url': base_url,
    })


@login_required
def partner_commissions(request):
    partner = _partner_or_403(request)
    ledger = CommissionLedger.objects.filter(partner=partner).select_related(
        'order_item', 'partner'
    ).order_by('-created_at')[:200]
    by_status = {
        s: CommissionLedger.objects.filter(partner=partner, status=s).aggregate(s=Sum('amount'))['s'] or 0
        for s, _ in CommissionStatus.choices
    }
    return render(request, 'partners/commissions.html', {
        'partner': partner, 'ledger': ledger, 'by_status': by_status,
    })


@login_required
def partner_settlements(request):
    """List settlements and allow a partner to request a new payout."""
    partner = _partner_or_403(request)
    if request.method == 'POST' and request.POST.get('action') == 'request':
        from django.conf import settings
        # Eligible amount = approved commission not yet in a settlement.
        settled_ids = set(CommissionLedger.objects.filter(
            partner=partner, settlement_item__isnull=False).values_list('id', flat=True))
        approved = CommissionLedger.objects.filter(
            partner=partner, status=CommissionStatus.APPROVED).exclude(id__in=settled_ids)
        amount = approved.aggregate(s=Sum('amount'))['s'] or 0
        if amount >= getattr(settings, 'FUELCONNECT_MIN_PAYOUT', 500):
            today = timezone.now().date()
            settlement = Settlement.objects.create(
                partner=partner, period_start=today - timedelta(days=30),
                period_end=today, amount=amount, status=SettlementStatus.PENDING)
            from settlements.models import SettlementItem
            for c in approved:
                SettlementItem.objects.create(settlement=settlement, commission=c)
            log_audit(request.user, 'request_settlement', target=str(settlement.id),
                      details={'amount': str(amount)}, ip_address=request.META.get('REMOTE_ADDR'))
            return redirect('partner_settlements')
    settlements = Settlement.objects.filter(partner=partner).order_by('-created_at')
    return render(request, 'partners/settlements.html', {
        'partner': partner, 'settlements': settlements,
    })


@login_required
def partner_subscription(request):
    partner = _partner_or_403(request)
    plans = SubscriptionPlan.objects.filter(active=True)
    current = PartnerSubscription.objects.filter(partner=partner).order_by('-started_at').first()
    if request.method == 'POST' and request.POST.get('plan_id'):
        plan = get_object_or_404(SubscriptionPlan, pk=request.POST.get('plan_id'), active=True)
        # Subscribe/upgrade/downgrade: cancel current and start new (trial if offered).
        if current and current.status not in ('cancelled', 'expired'):
            current.status = 'cancelled'
            current.cancelled_at = timezone.now()
            current.save(update_fields=['status', 'cancelled_at'])
        status = 'trial' if plan.trial_days else 'active'
        renews = (timezone.now() + timedelta(
            days=plan.trial_days or (30 if plan.interval == 'monthly' else 365)))
        current = PartnerSubscription.objects.create(
            partner=partner, plan=plan, status=status, renews_at=renews)
        log_audit(request.user, 'subscribe', target=plan.name,
                  details={'status': status}, ip_address=request.META.get('REMOTE_ADDR'))
        return redirect('partner_subscription')
    return render(request, 'partners/subscription.html', {
        'partner': partner, 'plans': plans, 'current': current,
    })


@login_required
def partner_reports(request):
    """Monthly performance report + best sellers + refund adjustments."""
    partner = _partner_or_403(request)
    monthly = _monthly_breakdown(partner, months=12)
    best = _best_sellers(partner)
    cancelled = Order.objects.filter(
        partner=partner, status__in=[OrderStatus.CANCELLED, OrderStatus.REFUNDED]).count()
    refund_adj = CommissionLedger.objects.filter(
        partner=partner, status=CommissionStatus.REVERSED).aggregate(s=Sum('amount'))['s'] or 0
    return render(request, 'partners/reports.html', {
        'partner': partner, 'monthly': monthly, 'best': best,
        'cancelled': cancelled, 'refund_adj': refund_adj,
    })


@login_required
def partner_statement_download(request):
    """Download a commission statement as CSV (always available)."""
    partner = _partner_or_403(request)
    ledger = CommissionLedger.objects.filter(partner=partner).select_related(
        'order_item__order').order_by('-created_at')
    resp = HttpResponse(content_type='text/csv')
    resp['Content-Disposition'] = (
        f'attachment; filename="{partner.partner_id}_commission_statement.csv"')
    w = csv.writer(resp)
    w.writerow(['FuelConnect Commission Statement'])
    w.writerow(['Partner', f'{partner.partner_id} - {partner.pump_name}'])
    w.writerow(['Generated', timezone.now().strftime('%Y-%m-%d %H:%M')])
    w.writerow([])
    w.writerow(['Date', 'Order', 'Product', 'Gross (INR)', 'Rate', 'Commission (INR)', 'Status'])
    total = Decimal('0')
    for c in ledger:
        w.writerow([
            c.created_at.strftime('%Y-%m-%d'),
            c.order_item.order.order_number if c.order_item_id else '',
            c.order_item.product_name if c.order_item_id else '',
            c.gross, f'{c.rate * 100:.1f}%', c.amount, c.get_status_display(),
        ])
        if c.status != CommissionStatus.REVERSED:
            total += c.amount
    w.writerow([])
    w.writerow(['Net commission eligible (INR)', total])
    return resp


@login_required
def partner_marketing(request):
    """Marketing tools landing page: artwork downloads, campaign QR, posters."""
    partner = _partner_or_403(request)
    qr_codes = QRCode.objects.filter(partner=partner)
    return render(request, 'partners/marketing.html', {
        'partner': partner, 'qr_codes': qr_codes,
    })
