"""Orders views: checkout, order list and purchased-products library."""

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from decimal import Decimal

from cart.views import _cart_for_request, _resolve_coupon, _discount
from digital_delivery.models import DigitalEntitlement
from .models import Order, OrderItem, OrderStatus
from payments.models import Payment, PaymentStatus, PaymentMethod
from coupons.models import CouponRedemption

from fuelconnect.services import generate_order_number, handle_payment_success, process_referral_conversion


@login_required
def checkout(request):
    """Create an order from the cart and a (simulated) payment in one step.

    A real gateway would redirect to an offsite page and back to a webhook;
    this demo simulates an immediate successful UPI payment so the full
    attribution -> commission -> delivery flow can be exercised end-to-end.
    Coupon discounts applied in the cart are carried into the order here.
    """
    cart = _cart_for_request(request)
    if not cart.items.exists():
        return redirect('cart_view')

    customer = request.user.customer_profile
    subtotal = cart.subtotal
    coupon = _resolve_coupon(request)
    discount = _discount(subtotal, coupon)
    taxable = subtotal - discount
    # GST 18% on digital goods (illustrative), applied after discount.
    tax = (taxable * Decimal('0.18')).quantize(subtotal)
    total = taxable + tax

    order = Order.objects.create(
        order_number=generate_order_number(),
        customer=customer,
        attribution=cart.attribution,
        partner=cart.attribution.partner if cart.attribution else None,
        status=OrderStatus.PENDING,
        subtotal=subtotal,
        discount=discount,
        tax=tax,
        total=total,
        coupon=coupon,
    )
    for item in cart.items.all():
        OrderItem.objects.create(
            order=order,
            product=item.product,
            product_name=item.product.name,
            quantity=item.quantity,
            unit_price=item.product.effective_price,
            line_total=item.line_total,
        )

    # Redeem the coupon (increment uses + record redemption).
    if coupon and discount > 0:
        coupon.uses = (coupon.uses or 0) + 1
        coupon.save(update_fields=['uses'])
        CouponRedemption.objects.create(coupon=coupon, order=order)

    # Simulated successful payment.
    import uuid as _uuid
    payment = Payment.objects.create(
        order=order,
        method=PaymentMethod.SIMULATED,
        gateway_txn_id='SIM-' + _uuid.uuid4().hex[:12].upper(),
        amount=total,
        status=PaymentStatus.SUCCESS,
    )

    handle_payment_success(order, payment)

    # Clear the cart and any applied coupon.
    cart.items.all().delete()
    request.session.pop('coupon_code', None)

    # Referral conversion: first paid order triggers a reward.
    process_referral_conversion(order)

    return redirect('order_receipt', order_number=order.order_number)


@login_required
def order_list(request):
    orders = request.user.customer_profile.orders.all()
    return render(request, 'orders/order_list.html', {'orders': orders})


@login_required
def order_receipt(request, order_number):
    order = get_object_or_404(Order, order_number=order_number,
                              customer=request.user.customer_profile)
    return render(request, 'orders/receipt.html', {'order': order})


@login_required
def library(request):
    """Purchased products library: entitlements with secure download access."""
    entitlements = request.user.customer_profile.entitlements.select_related('product').all()
    return render(request, 'orders/library.html', {'entitlements': entitlements})
