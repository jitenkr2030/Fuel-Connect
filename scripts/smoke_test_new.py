"""Smoke test for all new FuelConnect features.

Uses Django's test client to exercise every new view end-to-end and prints a
PASS/FAIL summary. Run: python manage.py shell < scripts/smoke_test_new.py
"""

from django.test import Client
from django.urls import reverse
from accounts.models import User, Role
from customers.models import CustomerProfile
from catalog.models import Product, ProductFormat
from digital_delivery.models import DigitalEntitlement
from orders.models import Order, OrderItem, OrderStatus
from decimal import Decimal
import uuid

results = []


def check(label, ok, extra=''):
    results.append((label, ok, extra))
    print(('PASS' if ok else 'FAIL'), label, ('— ' + extra) if extra else '')


c = Client()

# ---- Public pages ----
check('home 200', c.get('/').status_code == 200)
check('product list 200', c.get('/products/').status_code == 200)
check('discounted filter 200', c.get('/products/?discounted=1').status_code == 200)
check('FAQ 200', c.get('/faq/').status_code == 200)
check('FAQ search 200', c.get('/faq/?q=refund').status_code == 200)
check('tools index 200', c.get('/tools/').status_code == 200)
check('privacy policy 200', c.get('/privacy/').status_code == 200)
check('partner register GET 200', c.get('/accounts/partner/register/').status_code == 200)

# Product detail (with view tracking)
p = Product.objects.filter(format=ProductFormat.CALCULATOR, status='published').first()
check('product detail 200', c.get(f'/products/{p.slug}/').status_code == 200)

# ---- Customer registration with OTP ----
uname = 'smoke_' + uuid.uuid4().hex[:6]
r = c.post('/accounts/register/', {'username': uname, 'mobile': '9000000123',
                                    'password': 'Test@1234', 'name': 'Smoke', 'email': ''})
check('register -> OTP page', r.status_code == 200 and b'OTP' in r.content)
# Verify the demo code from session
from django.conf import settings  # noqa
# The OTP code is in the session; pull it via the test client session
sess = c.session
code = sess.get('otp_code')
r2 = c.post('/accounts/verify-otp/', {'otp': code})
check('verify OTP -> login', r2.status_code == 302)
check('customer is authenticated', '_auth_user_id' in c.session)

# ---- Wishlist ----
prod = Product.objects.filter(status='published').exclude(pk=p.pk).first()
r = c.post(f'/wishlist/add/{prod.pk}/')
check('wishlist add', r.status_code == 302)
check('wishlist view 200', c.get('/wishlist/').status_code == 200)
check('download history 200', c.get('/download-history/').status_code == 200)
check('privacy settings 200', c.get('/privacy-settings/').status_code == 200)

# Data export CSV
r = c.post('/privacy-settings/', {'action': 'export'})
check('data export CSV', r.status_code == 200 and r['Content-Type'] == 'text/csv')

# Marketing consent toggle
r = c.post('/privacy-settings/', {'action': 'consent', 'marketing_consent': 'on'})
check('marketing consent save', r.status_code == 200)

# ---- Cart + coupon ----
c.post(f'/cart/add/{p.pk}/')
r = c.post('/cart/coupon/apply/', {'coupon_code': 'WELCOME10'})
check('apply coupon WELCOME10', r.status_code == 302)
r = c.get('/cart/')
check('cart shows coupon', b'WELCOME10' in r.content)
check('cart shows discount', b'Coupon discount' in r.content)
c.post('/cart/coupon/remove/')
r = c.post('/cart/coupon/apply/', {'coupon_code': 'BADCODE'})
check('bad coupon 404', r.status_code == 404)

# ---- Checkout (creates entitlement) ----
r = c.post('/checkout/')
check('checkout 302', r.status_code == 302)

# ---- Library + calculator tool (entitlement-gated) ----
profile = User.objects.get(username=uname).customer_profile
ent = DigitalEntitlement.objects.filter(customer=profile).first()
check('entitlement created', ent is not None)
calc = Product.objects.filter(format=ProductFormat.CALCULATOR, status='published').first()
if ent and ent.product.format == ProductFormat.CALCULATOR:
    r = c.get(f'/tools/{ent.product.slug}/')
    check('calculator tool open', r.status_code == 200 and b'Calculate' in r.content)
else:
    # Buy a calculator product to open its tool.
    order = Order.objects.create(order_number='SMOKE'+uuid.uuid4().hex[:6],
                                 customer=profile, status=OrderStatus.PAID, total=calc.effective_price)
    OrderItem.objects.create(order=order, product=calc, product_name=calc.name,
                             quantity=1, unit_price=calc.effective_price,
                             line_total=calc.effective_price)
    DigitalEntitlement.objects.create(customer=profile, product=calc, order=order)
    r = c.get(f'/tools/{calc.slug}/')
    check('calculator tool open', r.status_code == 200 and b'Calculate' in r.content)

# Tool locked for non-owner
c2 = Client()
other = User.objects.create_user(username='other_'+uuid.uuid4().hex[:6], password='x',
                                 role=Role.CUSTOMER, otp_verified=True)
CustomerProfile.objects.create(user=other, name='Other', mobile='9000000999')
c2.force_login(other)
r = c2.get(f'/tools/{calc.slug}/')
check('tool locked for non-owner', r.status_code == 403)

# ---- Write review (owner) ----
r = c.get(f'/reviews/write/{calc.pk}/')
check('write review form (owner)', r.status_code == 200)
r = c.post(f'/reviews/write/{calc.pk}/', {'rating': 5, 'title': 'Great', 'body': 'Works well.'})
check('submit review', r.status_code == 302)

# ---- Support tickets ----
r = c.get('/support/tickets/new/')
check('ticket form 200', r.status_code == 200)
r = c.post('/support/tickets/new/', {'subject': 'Test ticket', 'body': 'Help please'})
check('create ticket', r.status_code == 302)
check('ticket list 200', c.get('/support/tickets/').status_code == 200)

# ---- Partner portal ----
partner_user = User.objects.filter(role=Role.PARTNER).first()
cp = Client()
cp.force_login(partner_user)
check('partner dashboard 200', cp.get('/partner/').status_code == 200)
check('partner QR 200', cp.get('/partner/qr/').status_code == 200)
check('partner reports 200', cp.get('/partner/reports/').status_code == 200)
check('partner marketing 200', cp.get('/partner/marketing/').status_code == 200)
check('partner commissions 200', cp.get('/partner/commissions/').status_code == 200)
check('partner settlements 200', cp.get('/partner/settlements/').status_code == 200)
check('partner subscription 200', cp.get('/partner/subscription/').status_code == 200)
r = cp.get('/partner/statement.csv')
check('partner statement CSV', r.status_code == 200 and r['Content-Type'] == 'text/csv')
qr = partner_user.partner_profile.qr_codes.first()
r = cp.get(f'/partner/qr/{qr.code}/svg/')
check('partner QR SVG', r.status_code == 200 and 'svg' in r['Content-Type'])
r = cp.get(f'/partner/qr/{qr.code}/pdf/')
check('partner QR PDF', r.status_code == 200 and r['Content-Type'] == 'application/pdf')
check('partner poster 200', cp.get(f'/partner/qr/{qr.code}/poster/').status_code == 200)
# Create campaign QR
r = cp.post('/partner/qr/', {'action': 'create_campaign', 'campaign': 'smoke', 'location_label': 'Counter 2'})
check('create campaign QR', r.status_code == 302)

# ---- Admin panel ----
admin_u = User.objects.filter(is_superuser=True).first()
ca = Client()
ca.force_login(admin_u)
check('admin dashboard 200', ca.get('/panel/').status_code == 200)
check('reports index 200', ca.get('/panel/reports/').status_code == 200)
for name in ['report_sales', 'report_partners', 'report_categories', 'report_products',
             'report_qr_conversion', 'report_customers', 'report_refunds', 'report_subscriptions']:
    r = ca.get(reverse(name))
    check(f'{name} 200', r.status_code == 200)
    r = ca.get(reverse(name) + '?export=csv')
    check(f'{name} CSV', r.status_code == 200 and r['Content-Type'] == 'text/csv')

# ---- Creator marketplace ----
cc = Client()
cc.force_login(other)
r = cc.post('/creator/register/', {'display_name': 'Smoke Creator', 'bio': 'I make tools'})
check('creator register', r.status_code == 302)
check('creator dashboard 200', cc.get('/creator/').status_code == 200)
check('creator upload 200', cc.get('/creator/upload/').status_code == 200)
check('creator earnings 200', cc.get('/creator/earnings/').status_code == 200)
check('creator payout 200', cc.get('/creator/payout/').status_code == 200)

# ---- Summary ----
passed = sum(1 for _, ok, _ in results if ok)
failed = sum(1 for _, ok, _ in results if not ok)
print(f'\n=== {passed} passed, {failed} failed of {len(results)} ===')
