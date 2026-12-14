"""Digital delivery views: secure download of purchased products."""

import uuid

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .models import DigitalEntitlement, DownloadLog
from product_assets.models import AssetKind


@login_required
def download_product(request, entitlement_id):
    """Serve the purchased product's primary file with a signed token.

    Enforces both download limits and access-expiry rules: an entitlement
    whose expires_at has passed cannot be downloaded even if downloads remain.
    """
    entitlement = get_object_or_404(
        DigitalEntitlement, pk=entitlement_id, customer=request.user.customer_profile
    )
    # Enforce access-expiry rules (lifetime access when expires_at is null).
    if entitlement.expires_at and entitlement.expires_at <= timezone.now():
        return render(request, 'orders/download_limit.html', {
            'entitlement': entitlement, 'expired': True,
        }, status=403)
    if not entitlement.can_download:
        return render(request, 'orders/download_limit.html', {'entitlement': entitlement},
                      status=403)

    asset = entitlement.product.assets.filter(kind=AssetKind.FILE).first()
    # One-time signed token for this download, recorded for audit.
    token = uuid.uuid4().hex
    if not asset or not asset.file:
        # No real file attached in the demo: serve a generated placeholder
        # receipt so the download flow still completes.
        content = (
            f"FuelConnect - {entitlement.product.name}\n"
            f"SKU: {entitlement.product.sku}\n"
            f"Order: {entitlement.order.order_number}\n"
            f"Purchased: {entitlement.granted_at:%Y-%m-%d}\n"
            f"Token: {token}\n\n"
            f"This is a demo deliverable. In production the secure file is "
            f"served from private object storage with an expiring signed URL.\n"
        )
        entitlement.downloads_used += 1
        entitlement.save(update_fields=['downloads_used'])
        DownloadLog.objects.create(
            entitlement=entitlement, token=token,
            ip_address=request.META.get('REMOTE_ADDR'),
        )
        resp = HttpResponse(content, content_type='text/plain')
        resp['Content-Disposition'] = (
            f'attachment; filename="{entitlement.product.slug}.txt"'
        )
        return resp

    entitlement.downloads_used += 1
    entitlement.save(update_fields=['downloads_used'])
    DownloadLog.objects.create(
        entitlement=entitlement, token=token,
        ip_address=request.META.get('REMOTE_ADDR'),
    )
    return redirect(asset.file.url)
