"""Cart views: add, remove, view cart, apply coupon."""

from decimal import Decimal

from django.shortcuts import get_object_or_404, redirect, render

from catalog.models import Product
from coupons.models import Coupon
from .models import Cart, CartItem


def _cart_for_request(request):
    """Get or create the cart for the current customer/session."""
    customer = getattr(request.user, 'customer_profile', None) if request.user.is_authenticated else None
    sk = request.session.session_key or ''
    cart = (
        Cart.objects.filter(customer=customer).first() if customer
        else Cart.objects.filter(session_key=sk).first()
    )
    if not cart:
        cart = Cart.objects.create(customer=customer, session_key=sk)
        request.session.save()  # ensure a session_key exists
        if not customer:
            cart.session_key = request.session.session_key
            cart.save(update_fields=['session_key'])
    # Attach attribution if present in session.
    attr_id = request.session.get('attribution_id')
    if attr_id and cart.attribution_id != attr_id:
        from qr_tracking.models import AttributionSession
        attr = AttributionSession.objects.filter(id=attr_id).first()
        if attr:
            cart.attribution = attr
            cart.save(update_fields=['attribution'])
    return cart


def _resolve_coupon(request):
    """Return the (valid) Coupon currently applied in the session, or None."""
    code = request.session.get('coupon_code', '').strip().upper()
    if not code:
        return None
    coupon = Coupon.objects.filter(code=code).first()
    if not coupon or not coupon.is_valid:
        request.session.pop('coupon_code', None)
        return None
    return coupon


def _discount(subtotal, coupon):
    """Compute the coupon discount for a subtotal."""
    if not coupon:
        return Decimal('0')
    if subtotal < coupon.min_order:
        return Decimal('0')
    if coupon.discount_type == 'percent':
        return (subtotal * coupon.value / Decimal('100')).quantize(subtotal)
    return min(coupon.value, subtotal)


def cart_view(request):
    cart = _cart_for_request(request)
    subtotal = cart.subtotal
    coupon = _resolve_coupon(request)
    discount = _discount(subtotal, coupon)
    coupon_error = ''
    if coupon and discount == 0 and subtotal < coupon.min_order:
        coupon_error = f'Coupon requires a minimum order of INR {coupon.min_order}.'
    taxable = subtotal - discount
    gst = (taxable * Decimal('0.18')).quantize(Decimal('0.01'))
    grand_total = taxable + gst
    return render(request, 'cart/cart.html', {
        'cart': cart,
        'subtotal': subtotal,
        'discount': discount,
        'coupon': coupon,
        'coupon_error': coupon_error,
        'taxable': taxable,
        'gst': gst,
        'total': grand_total,
        'item_count': cart.item_count,
    })


def add_to_cart(request, product_id):
    product = get_object_or_404(Product, pk=product_id, status='published')
    cart = _cart_for_request(request)
    item, created = CartItem.objects.get_or_create(cart=cart, product=product)
    if not created:
        item.quantity += 1
        item.save(update_fields=['quantity'])
    # Record an add-to-cart engagement event for attribution analytics.
    _record_event(request, product, 'add_to_cart')
    return redirect('cart_view')


def remove_from_cart(request, item_id):
    cart = _cart_for_request(request)
    item = get_object_or_404(CartItem, pk=item_id, cart=cart)
    item.delete()
    return redirect('cart_view')


def update_quantity(request, item_id):
    cart = _cart_for_request(request)
    item = get_object_or_404(CartItem, pk=item_id, cart=cart)
    qty = int(request.POST.get('quantity', 1))
    if qty <= 0:
        item.delete()
    else:
        item.quantity = qty
        item.save(update_fields=['quantity'])
    return redirect('cart_view')


def apply_coupon(request):
    """Apply a coupon code to the cart (stored in the session until checkout)."""
    if request.method == 'POST':
        code = request.POST.get('coupon_code', '').strip().upper()
        coupon = Coupon.objects.filter(code=code).first()
        if not coupon:
            return render(request, 'cart/cart_invalid_coupon.html',
                          {'error': f'Coupon "{code}" does not exist.'}, status=404)
        if not coupon.is_valid:
            return render(request, 'cart/cart_invalid_coupon.html',
                          {'error': 'This coupon is no longer valid.'}, status=400)
        request.session['coupon_code'] = code
    return redirect('cart_view')


def remove_coupon(request):
    request.session.pop('coupon_code', None)
    return redirect('cart_view')


def _record_event(request, product, kind):
    """Record a product engagement event (add-to-cart) for attribution."""
    try:
        from analytics.models import ProductEvent
        from qr_tracking.models import AttributionSession
        attr_id = request.session.get('attribution_id')
        attr = AttributionSession.objects.filter(id=attr_id).first() if attr_id else None
        ProductEvent.objects.create(
            product=product, partner=attr.partner if attr else None,
            attribution=attr, kind=kind,
            session_key=request.session.session_key or '',
        )
    except Exception:
        pass  # analytics must never break checkout

