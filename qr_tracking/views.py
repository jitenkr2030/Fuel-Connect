"""QR tracking views: scan registration, attribution and pump landing page."""

from io import BytesIO

from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

import qrcode

from partners.models import Partner
from qr_tracking.models import QRCode, AttributionSession

from fuelconnect.services import record_qr_scan, get_or_create_attribution


def _session_key(request):
    if not request.session.session_key:
        request.session.save()
    return request.session.session_key


def qr_scan(request, code):
    """The QR code destination: register a scan + attribution, then redirect.

    fuelconnect.in/pump/DEL001 is the human-readable landing; the QR artwork
    encodes /qr/scan/DEL001/ so every physical scan is tracked and attributed.
    """
    qr = get_object_or_404(QRCode, code=code, status='active')
    sk = _session_key(request)
    record_qr_scan(qr, request, sk)
    attribution = get_or_create_attribution(qr, sk)
    request.session['attribution_id'] = attribution.id
    request.session['partner_id'] = qr.partner.partner_id
    return redirect(reverse('pump_landing', kwargs={'code': code}))


def pump_landing(request, code):
    """A pump's FuelConnect marketplace landing page."""
    qr = get_object_or_404(QRCode, code=code)
    partner = qr.partner
    from catalog.models import Product, Category
    products = Product.objects.filter(status='published').order_by('-featured', '-created_at')[:8]
    categories = Category.objects.all()[:12]
    return render(request, 'qr_tracking/pump_landing.html', {
        'partner': partner,
        'qr': qr,
        'products': products,
        'categories': categories,
    })


def qr_image(request, code):
    """Render the QR PNG on the fly, encoding the correct absolute scan URL.

    The destination URL is permanent; only the artwork is regenerated per
    request so it always points at the current host (localhost in dev, the
    ZCode Sites domain in production).
    """
    qr = get_object_or_404(QRCode, code=code)
    destination = request.build_absolute_uri(reverse('qr_scan', kwargs={'code': code}))
    img = qrcode.make(destination)
    buf = BytesIO()
    img.save(buf, format='PNG')
    return HttpResponse(buf.getvalue(), content_type='image/png')
