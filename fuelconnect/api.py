"""FuelConnect REST API (v1).

Implements the endpoints listed in the platform architecture:

  GET  /api/v1/pumps/{code}/                Pump landing data
  POST /api/v1/qr/scan/                     Register QR referral
  GET  /api/v1/categories/                  Product categories
  GET  /api/v1/products/                    Product catalogue
  GET  /api/v1/products/{slug}/             Product details
  POST /api/v1/cart/items/                  Add cart item
  POST /api/v1/orders/                      Create order
  POST /api/v1/payments/initiate/           Start payment
  POST /api/v1/payments/webhook/            Verify gateway event
  GET  /api/v1/customer/orders/             Customer orders
  GET  /api/v1/customer/library/            Purchased products
  GET  /api/v1/partner/dashboard/           Partner analytics
  GET  /api/v1/partner/commissions/         Commission ledger
  GET  /api/v1/partner/settlements/         Payout history
  GET  /api/v1/partner/qr/                  QR management
"""

from rest_framework import serializers, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from django.db.models import Sum
from decimal import Decimal

from catalog.models import Category, Product, ProductStatus
from cart.models import Cart, CartItem
from cart.views import _cart_for_request
from digital_delivery.models import DigitalEntitlement
from orders.models import Order, OrderItem, OrderStatus
from payments.models import Payment, PaymentMethod, PaymentStatus
from partners.models import Partner
from qr_tracking.models import QRCode, QRScan, AttributionSession
from commissions.models import CommissionLedger
from settlements.models import Settlement
from fuelconnect.services import (
    generate_order_number, handle_payment_success,
    record_qr_scan, get_or_create_attribution, get_client_ip,
)


# --------------------------------------------------------------- Serializers
class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'icon', 'description']


class ProductSerializer(serializers.ModelSerializer):
    effective_price = serializers.ReadOnlyField()
    category = serializers.StringRelatedField()

    class Meta:
        model = Product
        fields = ['id', 'sku', 'slug', 'name', 'category', 'format', 'short_description',
                  'price', 'discount_price', 'effective_price', 'image', 'featured', 'is_bundle']


class ProductDetailSerializer(serializers.ModelSerializer):
    effective_price = serializers.ReadOnlyField()
    category = serializers.StringRelatedField()
    features = serializers.SerializerMethodField()
    what_you_receive = serializers.SerializerMethodField()

    def to_list(self, text):
        return [line.strip() for line in (text or '').splitlines() if line.strip()]

    def get_features(self, obj):
        return self.to_list(obj.features)

    def get_what_you_receive(self, obj):
        return self.to_list(obj.what_you_receive)

    class Meta:
        model = Product
        fields = ['id', 'sku', 'slug', 'name', 'category', 'format', 'short_description',
                  'description', 'features', 'what_you_receive', 'instructions', 'compatibility',
                  'preview_url', 'price', 'discount_price', 'effective_price', 'image',
                  'access_duration_days', 'download_limit', 'refund_eligible', 'featured', 'is_bundle']


class PumpSerializer(serializers.ModelSerializer):
    class Meta:
        model = Partner
        fields = ['partner_id', 'pump_name', 'owner_name', 'city', 'state', 'status']


# ----------------------------------------------------------------- Views
@api_view(['GET'])
@permission_classes([AllowAny])
def pump_detail_api(request, code):
    qr = QRCode.objects.filter(code=code).select_related('partner').first()
    if not qr:
        return Response({'detail': 'Pump not found'}, status=404)
    products = Product.objects.filter(status=ProductStatus.PUBLISHED)[:8]
    return Response({
        'pump': PumpSerializer(qr.partner).data,
        'landing_url': qr.landing_url,
        'products': ProductSerializer(products, many=True).data,
    })


@api_view(['POST'])
@permission_classes([AllowAny])
def qr_scan_api(request):
    code = request.data.get('code')
    qr = QRCode.objects.filter(code=code, status='active').first()
    if not qr:
        return Response({'detail': 'Invalid QR code'}, status=404)
    if not request.session.session_key:
        request.session.save()
    sk = request.session.session_key
    record_qr_scan(qr, request, sk)
    attribution = get_or_create_attribution(qr, sk)
    request.session['attribution_id'] = attribution.id
    return Response({
        'partner_id': qr.partner.partner_id,
        'attribution_session': attribution.session_id,
        'expires_at': attribution.expires_at,
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def categories_api(request):
    return Response(CategorySerializer(Category.objects.all(), many=True).data)


@api_view(['GET'])
@permission_classes([AllowAny])
def products_api(request):
    qs = Product.objects.filter(status=ProductStatus.PUBLISHED)
    cat = request.GET.get('category')
    if cat:
        qs = qs.filter(category__slug=cat)
    q = request.GET.get('q')
    if q:
        qs = qs.filter(name__icontains=q)
    return Response(ProductSerializer(qs, many=True).data)


@api_view(['GET'])
@permission_classes([AllowAny])
def product_detail_api(request, slug):
    try:
        p = Product.objects.get(slug=slug, status=ProductStatus.PUBLISHED)
    except Product.DoesNotExist:
        return Response({'detail': 'Not found'}, status=404)
    return Response(ProductDetailSerializer(p).data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_cart_item_api(request):
    product_id = request.data.get('product_id')
    qty = int(request.data.get('quantity', 1))
    p = Product.objects.filter(pk=product_id, status=ProductStatus.PUBLISHED).first()
    if not p:
        return Response({'detail': 'Product not found'}, status=404)
    cart = _cart_for_request(request)
    item, created = CartItem.objects.get_or_create(cart=cart, product=p,
                                                   defaults={'quantity': qty})
    if not created:
        item.quantity += qty
        item.save(update_fields=['quantity'])
    return Response({'cart_id': cart.id, 'item_count': cart.item_count,
                     'subtotal': str(cart.subtotal)}, status=201)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_order_api(request):
    cart = _cart_for_request(request)
    if not cart.items.exists():
        return Response({'detail': 'Cart is empty'}, status=400)
    customer = request.user.customer_profile
    subtotal = cart.subtotal
    tax = (subtotal * Decimal('0.18')).quantize(subtotal)
    total = subtotal + tax
    order = Order.objects.create(
        order_number=generate_order_number(),
        customer=customer, attribution=cart.attribution,
        partner=cart.attribution.partner if cart.attribution else None,
        status=OrderStatus.PENDING, subtotal=subtotal, tax=tax, total=total,
    )
    for item in cart.items.all():
        OrderItem.objects.create(
            order=order, product=item.product, product_name=item.product.name,
            quantity=item.quantity, unit_price=item.product.effective_price,
            line_total=item.line_total,
        )
    return Response({'order_number': order.order_number, 'total': str(total),
                     'status': order.status}, status=201)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def initiate_payment_api(request):
    import uuid as _u
    order_number = request.data.get('order_number')
    order = Order.objects.filter(order_number=order_number,
                                 customer=request.user.customer_profile).first()
    if not order:
        return Response({'detail': 'Order not found'}, status=404)
    payment = Payment.objects.create(
        order=order, method=PaymentMethod.SIMULATED,
        gateway_txn_id='SIM-' + _u.uuid4().hex[:12].upper(),
        amount=order.total, status=PaymentStatus.INITIATED,
    )
    return Response({'gateway_txn_id': payment.gateway_txn_id,
                     'amount': str(order.total), 'status': payment.status})


@api_view(['POST'])
@permission_classes([AllowAny])
def payment_webhook_api(request):
    """Server-side gateway webhook (simulated). Marks payment + order success."""
    txn = request.data.get('gateway_txn_id')
    payment = Payment.objects.filter(gateway_txn_id=txn).first()
    if not payment:
        return Response({'detail': 'Unknown transaction'}, status=404)
    if payment.status == PaymentStatus.SUCCESS:
        return Response({'detail': 'Already processed'})  # idempotent
    payment.status = PaymentStatus.SUCCESS
    payment.save(update_fields=['status', 'updated_at'])
    handle_payment_success(payment.order, payment)
    return Response({'order': payment.order.order_number, 'status': 'success'})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def customer_orders_api(request):
    orders = request.user.customer_profile.orders.all()
    return Response([{
        'order_number': o.order_number, 'status': o.status, 'total': str(o.total),
        'created_at': o.created_at, 'partner': o.partner.partner_id if o.partner else None,
    } for o in orders])


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def customer_library_api(request):
    ents = request.user.customer_profile.entitlements.select_related('product').all()
    return Response([{
        'product': e.product.name, 'sku': e.product.sku,
        'downloads_used': e.downloads_used, 'max_downloads': e.max_downloads,
        'can_download': e.can_download,
    } for e in ents])


def _partner(request):
    p = getattr(request.user, 'partner_profile', None)
    return p


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def partner_dashboard_api(request):
    p = _partner(request)
    if not p:
        return Response({'detail': 'Not a partner'}, status=403)
    scans = QRScan.objects.filter(qr__partner=p).count()
    orders = Order.objects.filter(partner=p, status=OrderStatus.PAID)
    gross = orders.aggregate(s=Sum('total'))['s'] or 0
    ledger = CommissionLedger.objects.filter(partner=p)
    pending = ledger.filter(status='pending').aggregate(s=Sum('amount'))['s'] or 0
    paid = ledger.filter(status='paid').aggregate(s=Sum('amount'))['s'] or 0
    return Response({
        'partner_id': p.partner_id, 'scans': scans, 'orders': orders.count(),
        'gross_sales': str(gross), 'pending_commission': str(pending),
        'paid_commission': str(paid),
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def partner_commissions_api(request):
    p = _partner(request)
    if not p:
        return Response({'detail': 'Not a partner'}, status=403)
    rows = CommissionLedger.objects.filter(partner=p).order_by('-created_at')[:100]
    return Response([{
        'order': c.order_item.order.order_number, 'gross': str(c.gross),
        'rate': str(c.rate), 'amount': str(c.amount), 'status': c.status,
        'created_at': c.created_at,
    } for c in rows])


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def partner_settlements_api(request):
    p = _partner(request)
    if not p:
        return Response({'detail': 'Not a partner'}, status=403)
    rows = Settlement.objects.filter(partner=p).order_by('-created_at')
    return Response([{
        'period': f'{s.period_start} to {s.period_end}', 'amount': str(s.amount),
        'status': s.status, 'bank_reference': s.bank_reference,
    } for s in rows])


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def partner_qr_api(request):
    p = _partner(request)
    if not p:
        return Response({'detail': 'Not a partner'}, status=403)
    codes = QRCode.objects.filter(partner=p)
    return Response([{
        'code': q.code, 'landing_url': q.landing_url, 'status': q.status,
        'campaign': q.campaign,
    } for q in codes])
