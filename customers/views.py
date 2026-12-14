"""Customer views: wishlist, download history, privacy/consent, data export.

A customer browses without mandatory registration, but to save a wishlist,
view download history or manage privacy they must be logged in.
"""

import csv
import json

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from catalog.models import Product
from digital_delivery.models import DownloadLog
from .models import CustomerProfile, Wishlist, ReferralReward


def _profile(request):
    return getattr(request.user, 'customer_profile', None)


@login_required
def wishlist_view(request):
    """Show the customer's saved products and allow removing items."""
    profile = _profile(request)
    wl, _ = Wishlist.objects.get_or_create(customer=profile, name='My Wishlist')
    if request.method == 'POST' and request.POST.get('remove_product_id'):
        pid = request.POST.get('remove_product_id')
        wl.products.remove(pid)
        return redirect('wishlist')
    return render(request, 'customers/wishlist.html', {'wishlist': wl, 'products': wl.products.all()})


@login_required
def wishlist_add(request, product_id):
    """Add a product to the customer's wishlist (AJAX-friendly redirect)."""
    profile = _profile(request)
    wl, _ = Wishlist.objects.get_or_create(customer=profile, name='My Wishlist')
    product = get_object_or_404(Product, pk=product_id, status='published')
    wl.products.add(product)
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return HttpResponse(json.dumps({'ok': True, 'count': wl.products.count()}),
                            content_type='application/json')
    return redirect('product_detail', slug=product.slug)


@login_required
def wishlist_remove(request, product_id):
    profile = _profile(request)
    wl, _ = Wishlist.objects.get_or_create(customer=profile, name='My Wishlist')
    wl.products.remove(product_id)
    return redirect('wishlist')


@login_required
def download_history(request):
    """Every download the customer has made, across all entitlements."""
    profile = _profile(request)
    logs = (DownloadLog.objects.filter(entitlement__customer=profile)
            .select_related('entitlement__product').order_by('-downloaded_at')[:200])
    return render(request, 'customers/download_history.html', {'logs': logs})


@login_required
def privacy_settings(request):
    """Marketing-consent toggle and referral overview."""
    profile = _profile(request)
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'consent':
            profile.marketing_consent = request.POST.get('marketing_consent') == 'on'
            profile.save(update_fields=['marketing_consent'])
        elif action == 'export':
            profile.data_export_requested_at = timezone.now()
            profile.save(update_fields=['data_export_requested_at'])
            return _export_data(profile)
        elif action == 'delete':
            # Soft flag only; actual deletion is admin-reviewed in production.
            profile.account_deletion_requested_at = timezone.now()
            profile.save(update_fields=['account_deletion_requested_at'])
            return render(request, 'customers/privacy_settings.html', {
                'profile': profile, 'deletion_requested': True,
            })
    rewards_given = profile.referral_rewards_given.count()
    rewards_received = getattr(profile, 'referral_reward_received', None)
    referred_count = profile.referrals.count()
    return render(request, 'customers/privacy_settings.html', {
        'profile': profile,
        'rewards_given': rewards_given,
        'rewards_received': rewards_received,
        'referred_count': referred_count,
    })


def _export_data(profile):
    """Return a CSV of the customer's personal data (GDPR-style export)."""
    rows = []
    rows.append(['Field', 'Value'])
    rows.append(['Name', profile.name])
    rows.append(['Email', profile.email])
    rows.append(['Mobile', profile.mobile])
    rows.append(['Referral code', profile.referral_code])
    rows.append(['Marketing consent', profile.marketing_consent])
    rows.append(['Joined', profile.created_at.isoformat()])
    rows.append([])
    rows.append(['Order', 'Status', 'Total', 'Date'])
    for o in profile.orders.all():
        rows.append([o.order_number, o.status, str(o.total), o.created_at.isoformat()])
    rows.append([])
    rows.append(['Downloaded product', 'When'])
    for log in DownloadLog.objects.filter(entitlement__customer=profile).select_related(
            'entitlement__product')[:200]:
        rows.append([log.entitlement.product.name, log.downloaded_at.isoformat()])
    resp = HttpResponse(content_type='text/csv')
    resp['Content-Disposition'] = f'attachment; filename="fuelconnect_data_{profile.referral_code}.csv"'
    w = csv.writer(resp)
    for r in rows:
        w.writerow(r)
    return resp
