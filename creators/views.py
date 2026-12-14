"""Creators views (Phase 2): registration, product upload, earnings, payouts.

A creator registers, submits a digital product (which becomes a draft
catalog Product linked to the creator), is reviewed by FuelConnect admin, and
earns a revenue share on attributed sales. Creator revenue sharing is a
separate split from the 80:20 FuelConnect/partner split.
"""

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.db.models import Sum

from accounts.models import User, Role
from catalog.models import Category, Product, ProductStatus, ProductFormat
from orders.models import OrderStatus
from .models import Creator, CreatorProduct, CreatorEarning, CreatorPayoutRequest


def _creator_or_403(request):
    c = getattr(request.user, 'creator_profile', None)
    if not c:
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied
    return c


@login_required
def creator_register(request):
    """A customer/user becomes a creator by setting a display name + bio."""
    if hasattr(request.user, 'creator_profile'):
        return redirect('creator_dashboard')
    if request.method == 'POST':
        display_name = request.POST.get('display_name', '').strip()
        bio = request.POST.get('bio', '').strip()
        if display_name:
            request.user.role = Role.CREATOR
            request.user.save(update_fields=['role'])
            Creator.objects.create(user=request.user, display_name=display_name, bio=bio)
            return redirect('creator_dashboard')
    return render(request, 'creators/register.html')


@login_required
def creator_dashboard(request):
    """Creator home: products, earnings summary, payout requests."""
    creator = _creator_or_403(request)
    products = CreatorProduct.objects.filter(creator=creator).select_related('product')
    earnings = CreatorEarning.objects.filter(creator=creator)
    pending = earnings.filter(status='pending').aggregate(s=Sum('amount'))['s'] or 0
    paid = earnings.filter(status='paid').aggregate(s=Sum('amount'))['s'] or 0
    payouts = CreatorPayoutRequest.objects.filter(creator=creator)
    return render(request, 'creators/dashboard.html', {
        'creator': creator, 'products': products,
        'pending': pending, 'paid': paid, 'payouts': payouts,
        'total': pending + paid,
    })


@login_required
def creator_upload(request):
    """Submit a new digital product for admin review."""
    creator = _creator_or_403(request)
    categories = Category.objects.exclude(slug='digital-bundles')
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        slug = request.POST.get('slug', '').strip().lower() or name.lower().replace(' ', '-')
        cat_id = request.POST.get('category')
        fmt = request.POST.get('format', ProductFormat.PDF)
        price = request.POST.get('price', '99')
        short = request.POST.get('short_description', '').strip()
        desc = request.POST.get('description', '').strip()
        share = request.POST.get('revenue_share', '0.60')
        if name and cat_id:
            cat = get_object_or_404(Category, pk=cat_id)
            product = Product.objects.create(
                sku=f'CR-{slug[:24].upper()}-{creator.id}', slug=slug[:60],
                name=name, category=cat, format=fmt, short_description=short,
                description=desc, price=price, status=ProductStatus.DRAFT,
                what_you_receive='Submitted by creator: ' + (short or name),
            )
            CreatorProduct.objects.create(
                product=product, creator=creator, revenue_share=share, status='submitted')
            return redirect('creator_dashboard')
    return render(request, 'creators/upload.html', {
        'creator': creator, 'categories': categories,
        'formats': ProductFormat.choices,
    })


@login_required
def creator_earnings(request):
    """Detailed earnings ledger for the creator."""
    creator = _creator_or_403(request)
    earnings = CreatorEarning.objects.filter(creator=creator).select_related(
        'order_item', 'order_item__order').order_by('-created_at')[:200]
    return render(request, 'creators/earnings.html', {
        'creator': creator, 'earnings': earnings})


@login_required
def creator_payout_request(request):
    """Request a payout of pending earnings."""
    creator = _creator_or_403(request)
    pending = CreatorEarning.objects.filter(
        creator=creator, status='pending').aggregate(s=Sum('amount'))['s'] or 0
    if request.method == 'POST':
        amount = request.POST.get('amount', pending)
        if pending > 0:
            CreatorPayoutRequest.objects.create(
                creator=creator, amount=min(amount, pending), status='requested')
            return redirect('creator_dashboard')
    return render(request, 'creators/payout_request.html', {
        'creator': creator, 'pending': pending})
