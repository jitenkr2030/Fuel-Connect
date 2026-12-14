"""Admin panel views: platform dashboard + report types.

Access is restricted to FuelConnect admin / superuser / product-manager /
support roles. Each report is also exportable as CSV.
"""

import csv
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Sum, Count
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from accounts.models import Role
from catalog.models import Category, Product
from commissions.models import CommissionLedger, CommissionStatus
from customers.models import CustomerProfile
from orders.models import Order, OrderItem, OrderStatus
from partners.models import Partner, PartnerStatus
from qr_tracking.models import QRScan
from subscriptions.models import PartnerSubscription
from analytics.models import ProductEvent


def _is_staff_user(u):
    return u.is_authenticated and (
        u.is_superuser or u.role in (Role.ADMIN, Role.PRODUCT_MANAGER, Role.SUPPORT))


staff_required = user_passes_test(_is_staff_user)


@login_required
@staff_required
def dashboard(request):
    """Platform-wide KPI dashboard."""
    now = timezone.now()
    last30 = now - timedelta(days=30)
    customers = CustomerProfile.objects.count()
    partners = Partner.objects.filter(status=PartnerStatus.ACTIVE).count()
    orders = Order.objects.all()
    paid = orders.filter(status=OrderStatus.PAID)
    gross = paid.aggregate(s=Sum('total'))['s'] or 0
    refunds = orders.filter(status=OrderStatus.REFUNDED).count()
    commission_paid = CommissionLedger.objects.filter(
        status=CommissionStatus.PAID).aggregate(s=Sum('amount'))['s'] or 0
    commission_pending = CommissionLedger.objects.filter(
        status=CommissionStatus.PENDING).aggregate(s=Sum('amount'))['s'] or 0
    sub_revenue = sum(
        s.plan.price for s in PartnerSubscription.objects.filter(status__in=['active', 'trial']))
    scans = QRScan.objects.count()
    conversion = round(paid.count() / scans * 100, 2) if scans else 0
    refund_rate = round(refunds / orders.count() * 100, 2) if orders.count() else 0

    # Top pumps by gross attributed sales.
    top_pumps = (
        paid.values('partner__partner_id', 'partner__pump_name')
        .annotate(gross=Sum('total'), orders=Count('id'))
        .order_by('-gross')[:8])
    # Top products by revenue.
    top_products = (
        OrderItem.objects.filter(order__status=OrderStatus.PAID)
        .values('product_name').annotate(units=Sum('quantity'), revenue=Sum('line_total'))
        .order_by('-revenue')[:8])
    # Top categories.
    top_categories = (
        OrderItem.objects.filter(order__status=OrderStatus.PAID)
        .values('product__category__name').annotate(revenue=Sum('line_total'))
        .order_by('-revenue')[:8])
    # New customers last 30 days.
    new_customers = CustomerProfile.objects.filter(created_at__gte=last30).count()
    # 30-day sales series.
    series = []
    today = now.date()
    for i in range(29, -1, -1):
        d = today - timedelta(days=i)
        total = paid.filter(paid_at__date=d).aggregate(s=Sum('total'))['s'] or 0
        series.append({'date': d.isoformat(), 'sales': float(total)})

    return render(request, 'admin_panel/dashboard.html', {
        'customers': customers, 'partners': partners,
        'orders': orders.count(), 'paid_orders': paid.count(),
        'gross': gross, 'commission_paid': commission_paid,
        'commission_pending': commission_pending, 'sub_revenue': sub_revenue,
        'scans': scans, 'conversion': conversion, 'refunds': refunds,
        'refund_rate': refund_rate, 'new_customers': new_customers,
        'top_pumps': top_pumps, 'top_products': top_products,
        'top_categories': top_categories, 'series': series,
    })


@login_required
@staff_required
def reports_index(request):
    return render(request, 'admin_panel/reports_index.html')


def _csv(filename, header, rows):
    resp = HttpResponse(content_type='text/csv')
    resp['Content-Disposition'] = f'attachment; filename="{filename}"'
    w = csv.writer(resp)
    w.writerow(header)
    for r in rows:
        w.writerow(r)
    return resp


@login_required
@staff_required
def report_sales(request):
    """Daily / monthly sales report."""
    fmt = request.GET.get('fmt', 'daily')
    paid = Order.objects.filter(status=OrderStatus.PAID)
    if fmt == 'monthly':
        rows = []
        for r in paid.values('paid_at__year', 'paid_at__month').annotate(
                gross=Sum('total'), orders=Count('id')).order_by('paid_at__year', 'paid_at__month'):
            rows.append([f"{r['paid_at__year']}-{r['paid_at__month']:02d}", r['orders'], r['gross']])
        header = ['Month', 'Paid orders', 'Gross (INR)']
        if request.GET.get('export') == 'csv':
            return _csv('sales_monthly.csv', header, rows)
        return render(request, 'admin_panel/report_table.html', {
            'title': 'Monthly Sales Report', 'header': header, 'rows': rows, 'fmt': fmt})
    rows = []
    for r in paid.values('paid_at__date').annotate(gross=Sum('total'), orders=Count('id')).order_by('paid_at__date'):
        rows.append([r['paid_at__date'], r['orders'], r['gross']])
    header = ['Date', 'Paid orders', 'Gross (INR)']
    if request.GET.get('export') == 'csv':
        return _csv('sales_daily.csv', header, rows)
    return render(request, 'admin_panel/report_table.html', {
        'title': 'Daily Sales Report', 'header': header, 'rows': rows, 'fmt': fmt})


@login_required
@staff_required
def report_partners(request):
    paid = Order.objects.filter(status=OrderStatus.PAID)
    rows = []
    for r in paid.values('partner__partner_id', 'partner__pump_name').annotate(
            gross=Sum('total'), orders=Count('id')).order_by('-gross'):
        rows.append([r['partner__partner_id'], r['partner__pump_name'], r['orders'], r['gross']])
    header = ['Partner ID', 'Pump', 'Paid orders', 'Gross (INR)']
    if request.GET.get('export') == 'csv':
        return _csv('partner_performance.csv', header, rows)
    return render(request, 'admin_panel/report_table.html', {
        'title': 'Partner Performance Report', 'header': header, 'rows': rows})


@login_required
@staff_required
def report_categories(request):
    rows = []
    for r in OrderItem.objects.filter(order__status=OrderStatus.PAID).values(
            'product__category__name').annotate(units=Sum('quantity'), revenue=Sum('line_total')).order_by('-revenue'):
        rows.append([r['product__category__name'], r['units'], r['revenue']])
    header = ['Category', 'Units sold', 'Revenue (INR)']
    if request.GET.get('export') == 'csv':
        return _csv('category_performance.csv', header, rows)
    return render(request, 'admin_panel/report_table.html', {
        'title': 'Category Performance Report', 'header': header, 'rows': rows})


@login_required
@staff_required
def report_products(request):
    rows = []
    for r in OrderItem.objects.filter(order__status=OrderStatus.PAID).values('product_name').annotate(
            units=Sum('quantity'), revenue=Sum('line_total')).order_by('-revenue'):
        rows.append([r['product_name'], r['units'], r['revenue']])
    header = ['Product', 'Units sold', 'Revenue (INR)']
    if request.GET.get('export') == 'csv':
        return _csv('product_performance.csv', header, rows)
    return render(request, 'admin_panel/report_table.html', {
        'title': 'Product Performance Report', 'header': header, 'rows': rows})


@login_required
@staff_required
def report_qr_conversion(request):
    rows = []
    for p in Partner.objects.filter(status=PartnerStatus.ACTIVE):
        scans = QRScan.objects.filter(qr__partner=p).count()
        paid = Order.objects.filter(partner=p, status=OrderStatus.PAID).count()
        conv = round(paid / scans * 100, 2) if scans else 0
        rows.append([p.partner_id, p.pump_name, scans, paid, f'{conv}%'])
    header = ['Partner ID', 'Pump', 'Scans', 'Paid orders', 'Conversion']
    if request.GET.get('export') == 'csv':
        return _csv('qr_conversion.csv', header, rows)
    return render(request, 'admin_panel/report_table.html', {
        'title': 'QR Scan Conversion Report', 'header': header, 'rows': rows})


@login_required
@staff_required
def report_customers(request):
    rows = []
    for r in CustomerProfile.objects.annotate(
            order_count=Count('orders'),
            spend=Sum('orders__total')).order_by('-spend')[:50]:
        rows.append([r.name or r.user.username, r.mobile, r.order_count, r.spend or 0])
    header = ['Customer', 'Mobile', 'Orders', 'Lifetime spend (INR)']
    if request.GET.get('export') == 'csv':
        return _csv('customer_acquisition.csv', header, rows)
    return render(request, 'admin_panel/report_table.html', {
        'title': 'Customer Acquisition Report', 'header': header, 'rows': rows})


@login_required
@staff_required
def report_refunds(request):
    total = Order.objects.count()
    refunded = Order.objects.filter(status=OrderStatus.REFUNDED).count()
    cancelled = Order.objects.filter(status=OrderStatus.CANCELLED).count()
    rate = round(refunded / total * 100, 2) if total else 0
    rows = [[total, refunded, cancelled, f'{rate}%']]
    header = ['Total orders', 'Refunded', 'Cancelled', 'Refund rate']
    if request.GET.get('export') == 'csv':
        return _csv('refund_rate.csv', header, rows)
    return render(request, 'admin_panel/report_table.html', {
        'title': 'Refund Rate Report', 'header': header, 'rows': rows})


@login_required
@staff_required
def report_subscriptions(request):
    rows = []
    for r in PartnerSubscription.objects.values('plan__name', 'status').annotate(
            count=Count('id'), revenue=Sum('plan__price')).order_by('plan__name'):
        rows.append([r['plan__name'], r['status'], r['count'], r['revenue'] or 0])
    header = ['Plan', 'Status', 'Subscriptions', 'Notional revenue (INR)']
    if request.GET.get('export') == 'csv':
        return _csv('subscriptions.csv', header, rows)
    return render(request, 'admin_panel/report_table.html', {
        'title': 'Subscription Report', 'header': header, 'rows': rows})
