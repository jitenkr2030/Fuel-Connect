"""Shared FuelConnect services.

Holds the cross-app business logic that ties the QR tracking, attribution,
commission, payment and digital-delivery flows together. Keeping it here means
views stay thin and the rules are auditable in one place.
"""

import uuid
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

import qrcode
from io import BytesIO
from django.core.files.base import ContentFile


# --------------------------------------------------------------------------- QR
def generate_qr_image(qr_code, base_url=''):
    """Render a PNG for a QRCode and attach it to the model instance.

    The destination URL is permanent; regenerating the artwork does not change
    where the QR resolves.
    """
    destination = base_url.rstrip('/') + f'/qr/scan/{qr_code.code}/'
    img = qrcode.make(destination)
    buf = BytesIO()
    img.save(buf, format='PNG')
    qr_code.image.save(f'{qr_code.code}.png', ContentFile(buf.getvalue()), save=True)
    return qr_code


# -------------------------------------------------------------- Attribution
def get_client_ip(request):
    xff = request.META.get('HTTP_X_FORWARDED_FOR')
    if xff:
        return xff.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR', '') or None


def record_qr_scan(qr_code, request, session_key, campaign=''):
    """Record a QR scan event subject to privacy controls (no fingerprinting)."""
    from qr_tracking.models import QRScan

    return QRScan.objects.create(
        qr=qr_code,
        session_id=session_key,
        campaign=campaign or qr_code.campaign,
        landing_page=request.path if request else '',
        ip_address=get_client_ip(request) if request else None,
        user_agent=(request.META.get('HTTP_USER_AGENT', '')[:255] if request else ''),
    )


def get_or_create_attribution(qr_code, session_key):
    """Create or refresh an attribution session for this scan.

    Rules:
      - Last eligible FuelConnect QR referral within the attribution window
        wins.
      - Attribution persists across login and checkout via the session key.
      - Expired sessions are not reused.
    """
    from qr_tracking.models import AttributionSession

    now = timezone.now()
    window = timedelta(days=settings.FUELCONNECT_ATTRIBUTION_WINDOW_DAYS)

    existing = AttributionSession.objects.filter(
        session_id=session_key, status='open',
    ).order_by('-created_at').first()
    if existing and existing.expires_at > now:
        # A new scan from a different QR overwrites only if this is a fresh
        # referral; here we keep the existing eligible referral (no overwrite
        # without a defined rule) and just bump the partner if same QR.
        if existing.qr_id == qr_code.id:
            return existing
        # Different QR scan: honour the last-referral rule by replacing.
        existing.status = 'expired'
        existing.save(update_fields=['status'])

    session = AttributionSession.objects.create(
        session_id=session_key,
        qr=qr_code,
        partner=qr_code.partner,
        expires_at=now + window,
        status='open',
    )
    return session


# -------------------------------------------------------------- Commission
def resolve_commission_rate(product, partner):
    """Find the applicable commission rate by priority.

    Partner-specific > product-specific > partner default > global default.
    """
    from commissions.models import CommissionRule

    qs = CommissionRule.objects.filter(active=True)
    # partner-specific for this product
    rule = qs.filter(scope='partner', partner=partner, product=product).first()
    if rule:
        return rule.rate
    # partner-specific global
    rule = qs.filter(scope='partner', partner=partner, product__isnull=True).first()
    if rule:
        return rule.rate
    # product-specific
    rule = qs.filter(scope='product', product=product).first()
    if rule:
        return rule.rate
    # partner profile default
    if partner and partner.commission_rate:
        return partner.commission_rate
    # global default
    rule = qs.filter(scope='global').first()
    if rule:
        return rule.rate
    return settings.FUELCONNECT_DEFAULT_COMMISSION_RATE


def create_commission_for_order(order):
    """Create pending commission ledger entries for a paid order.

    Cancelled and fully refunded orders are excluded from final commission;
    that reversal is handled in reverse_commissions().
    """
    from commissions.models import CommissionLedger

    entries = []
    if not order.partner:
        return entries
    for item in order.items.all():
        rate = resolve_commission_rate(item.product, order.partner)
        gross = item.line_total
        amount = (gross * rate).quantize(gross)
        entries.append(CommissionLedger.objects.create(
            order_item=item,
            partner=order.partner,
            attribution=order.attribution,
            gross=gross,
            rate=rate,
            amount=amount,
            status='pending',
        ))
    return entries


def reverse_commissions(order):
    """Reverse commission for a cancelled / fully refunded order."""
    from commissions.models import CommissionLedger
    CommissionLedger.objects.filter(order_item__order=order).update(status='reversed')


# -------------------------------------------------------------- Payment success
def handle_payment_success(order, payment):
    """Post-payment side effects: mark order paid, grant entitlements, commission."""
    from orders.models import OrderStatus
    from digital_delivery.models import DigitalEntitlement
    from notifications.models import Notification

    order.status = OrderStatus.PAID
    order.paid_at = timezone.now()
    order.save(update_fields=['status', 'paid_at'])

    # Convert the attribution session.
    if order.attribution:
        order.attribution.status = 'converted'
        order.attribution.save(update_fields=['status'])

    # Grant digital entitlements.
    if order.customer:
        for item in order.items.all():
            DigitalEntitlement.objects.get_or_create(
                customer=order.customer,
                product=item.product,
                order=order,
                defaults={'max_downloads': item.product.download_limit or 5},
            )

    # Commission.
    create_commission_for_order(order)

    # Notify customer.
    if order.customer:
        Notification.objects.create(
            user=order.customer.user,
            kind='order_confirmation',
            subject=f'Order {order.order_number} confirmed',
            body=f'Thank you! Your order {order.order_number} for INR {order.total} '
                 f'is confirmed. Your products are now available in your library.',
            channel='inapp',
            sent=True,
        )
    # Notify partner.
    if order.partner and order.partner.user:
        Notification.objects.create(
            user=order.partner.user,
            kind='new_sale',
            subject=f'New attributed sale on {order.partner.partner_id}',
            body=f'Order {order.order_number} (INR {order.total}) was attributed '
                 f'to your pump. Pending commission will appear in your ledger.',
            channel='inapp',
            sent=True,
        )


# -------------------------------------------------------------------- Orders
def generate_order_number():
    return 'FC' + timezone.now().strftime('%Y%m%d') + uuid.uuid4().hex[:6].upper()


# ----------------------------------------------------------------- Referrals
def process_referral_conversion(order):
    """On a customer's first paid order, convert their referral into a reward.

    If the customer was referred by another customer, grant a referral reward
    (here: a 5% credit recorded for both referrer and referee, redeemable on
    future orders). Idempotent: only one reward per referred customer.
    """
    from decimal import Decimal as _D
    from customers.models import ReferralReward

    if not order.customer or not order.customer.referred_by:
        return None
    if ReferralReward.objects.filter(referred=order.customer).exists():
        return None
    reward_value = (order.total * _D('0.05')).quantize(_D('0.01'))
    return ReferralReward.objects.create(
        referrer=order.customer.referred_by,
        referred=order.customer,
        order=order,
        reward_type='coupon',
        reward_value=reward_value,
    )


# ------------------------------------------------------------- Audit logging
def log_audit(user, action, target='', details=None, ip_address=None):
    """Append an entry to the audit log (used by admin/partner actions)."""
    from audit.models import AuditLog

    entry = AuditLog(user=user, action=action, target=target, ip_address=ip_address)
    entry.details = details or {}
    entry.save()
    return entry
