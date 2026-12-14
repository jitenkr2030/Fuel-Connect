"""Seed the FuelConnect demo database.

Creates admin / partner / customer users, four sample petrol pump partners
with QR codes, the launch catalogue (8 products + 4 bundles), subscription
plans, a coupon, a global commission rule and a couple of reviews. Idempotent:
safe to run repeatedly.
"""

import os

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import User, Role
from customers.models import CustomerProfile
from partners.models import Partner, PartnerAgreement, PartnerStatus, PartnerLocation
from qr_tracking.models import QRCode
from catalog.models import Category, Product, ProductBundleItem, ProductStatus, ProductFormat
from commissions.models import CommissionRule, CommissionRuleScope
from subscriptions.models import SubscriptionPlan
from coupons.models import Coupon, DiscountType
from reviews.models import Review
from fuelconnect.services import generate_qr_image


PARTNERS = [
    dict(partner_id='DEL001', pump_name='Pump Petrol — Connaught Place',
         owner_name='Rakesh Sharma', mobile='9810000001', city='New Delhi',
         state='Delhi', pincode='110001', address='12 CP Inner Circle, New Delhi',
         lat=28.6315, lng=77.2167, username='del001'),
    dict(partner_id='RNC001', pump_name='Highway Fuel Stop — Ranchi',
         owner_name='Sunita Verma', mobile='9200000002', city='Ranchi',
         state='Jharkhand', pincode='834001', address='Main Road, Ranchi',
         lat=23.3441, lng=85.3096, username='rnc001'),
    dict(partner_id='BLR001', pump_name='City Pump — Koramangala',
         owner_name='Anil Reddy', mobile='9300000003', city='Bengaluru',
         state='Karnataka', pincode='560034', address='5th Block, Koramangala',
         lat=12.9352, lng=77.6245, username='blr001'),
    dict(partner_id='BOM001', pump_name='Marine Drive Fuel — Mumbai',
         owner_name='Imran Khan', mobile='9400000004', city='Mumbai',
         state='Maharashtra', pincode='400020', address='Marine Lines, Mumbai',
         lat=18.9430, lng=72.8235, username='bom001'),
]

CATEGORIES = [
    ('fuel-expense-management', 'Fuel & Expense Management', '⛽',
     'Fuel, mileage and running-cost calculators and trackers.'),
    ('car-owner', 'Car Owner', '🚗',
     'Maintenance, service records and document organizers for car owners.'),
    ('bike-two-wheeler', 'Bike & Two-Wheeler', '🏍️',
     'Mileage, service and expense tools for bike owners.'),
    ('road-trip-travel', 'Road Trip & Travel', '🛣️',
     'Planners, budgets and checklists for road trips.'),
    ('truck-taxi-commercial', 'Truck, Taxi & Commercial', '🚚',
     'Fleet, driver and profitability tools for commercial operators.'),
    ('electric-vehicle', 'Electric Vehicle', '⚡',
     'EV running cost, charging and ownership calculators.'),
    ('vehicle-documentation', 'Vehicle Documentation & Compliance', '📋',
     'Document checklists, renewal reminders and compliance trackers.'),
    ('personal-finance', 'Personal Finance & Lifestyle', '💰',
     'Budget planners, EMI calculators and household finance tools.'),
    ('digital-bundles', 'Digital Bundles', '🎁',
     'Higher-value product packs combining several tools.'),
    ('technology-ai', 'Technology & AI', '🤖',
     'AI prompt libraries, productivity guides and automation templates.'),
]

# Launch catalogue: the 8 initial products + 4 bundles.
LAUNCH = [
    dict(sku='FUEL-CALC-001', slug='fuel-expense-calculator', name='Fuel Expense Calculator',
         cat='fuel-expense-management', fmt=ProductFormat.CALCULATOR, price=29,
         short='Enter fuel price, litres and distance to get total expense and cost per km.',
         desc='A web-based calculator that lets you enter the current fuel price, litres filled '
              'and distance travelled, then instantly computes your total fuel expense and cost '
              'per kilometre. Save your calculation history to track running costs over time.',
         features='Enter fuel price, litres and distance\nCalculate total fuel expense\nCalculate cost per kilometre\nSave calculation history',
         receive='Interactive web calculator access\nSaved calculation history (account-bound)\nHow-to guide',
         instructions='Open the tool from your library, enter the three values and click Calculate.',
         compat='Any modern mobile or desktop browser'),
    dict(sku='MILEAGE-CALC-002', slug='vehicle-mileage-calculator', name='Vehicle Mileage Calculator',
         cat='fuel-expense-management', fmt=ProductFormat.CALCULATOR, price=29,
         short='Enter distance travelled and fuel consumed to get km/litre.',
         desc='Calculate your vehicle mileage (km/litre) from distance travelled and fuel '
              'consumed, and compare it against your previous records to spot drops in efficiency.',
         features='Enter distance travelled\nEnter fuel consumed\nCalculate km/litre\nCompare previous mileage records',
         receive='Interactive calculator access\nMileage history comparison',
         instructions='Enter distance and fuel, then compare with previous entries.',
         compat='Any modern browser'),
    dict(sku='FUEL-BUDGET-003', slug='monthly-fuel-budget-planner', name='Monthly Fuel Budget Planner',
         cat='fuel-expense-management', fmt=ProductFormat.EXCEL, price=49,
         short='Plan monthly fuel budget from travel distance, mileage and price.',
         desc='A downloadable Excel template that estimates your monthly fuel budget from '
              'expected travel distance, vehicle mileage and fuel price, then tracks actual '
              'vs planned expense so you stay on budget.',
         features='Monthly travel distance input\nExpected mileage\nFuel price input\nEstimated monthly fuel budget\nActual vs planned expense',
         receive='Excel (.xlsx) template\nFilling instructions',
         instructions='Download the template, fill the yellow cells.',
         compat='Microsoft Excel, Google Sheets, LibreOffice Calc'),
    dict(sku='CAR-MAINT-004', slug='car-maintenance-tracker', name='Car Maintenance Tracker',
         cat='car-owner', fmt=ProductFormat.EXCEL, price=99,
         short='Service history, maintenance expense and next-service reminders.',
         desc='Track your car service history, maintenance expenses, next service reminder and '
              'insurance / document expiry reminders in one Excel workbook.',
         features='Service history log\nMaintenance expense tracker\nNext service reminder\nInsurance and document expiry reminders',
         receive='Excel template with formulas\nReminder setup guide',
         instructions='Download and fill the workbook.',
         compat='Microsoft Excel, Google Sheets'),
    dict(sku='BIKE-MAINT-005', slug='bike-maintenance-tracker', name='Bike Maintenance Tracker',
         cat='bike-two-wheeler', fmt=ProductFormat.EXCEL, price=99,
         short='Bike details, fuel and mileage log, service and repair expenses.',
         desc='Maintain your bike details, fuel and mileage log, service history and repair '
              'expense tracking in a single Excel workbook.',
         features='Bike details sheet\nFuel and mileage log\nService history\nRepair expense tracking',
         receive='Excel template\nUsage guide',
         instructions='Download and fill the workbook.',
         compat='Microsoft Excel, Google Sheets'),
    dict(sku='ROAD-TRIP-006', slug='road-trip-planner', name='Road Trip Planner',
         cat='road-trip-travel', fmt=ProductFormat.EXCEL, price=99,
         short='Plan a road trip: distance, fuel, cost, food and accommodation.',
         desc='Plan your road trip end-to-end: start and destination, estimated distance, fuel '
              'requirement, travel cost estimation and food & accommodation budget.',
         features='Start and destination\nEstimated distance\nFuel requirement\nTravel cost estimation\nFood and accommodation budget',
         receive='Excel template\nSample filled example',
         instructions='Download and fill the trip sheet.',
         compat='Microsoft Excel, Google Sheets'),
    dict(sku='DOC-ORG-007', slug='vehicle-document-organizer', name='Vehicle Document Organizer',
         cat='vehicle-documentation', fmt=ProductFormat.EXCEL, price=49,
         short='Document checklist with registration, insurance, PUC and licence reminders.',
         desc='Keep your vehicle documents organized: registration and insurance records, PUC '
              'and licence reminders, and private document storage with security controls.',
         features='Vehicle document checklist\nRegistration and insurance records\nPUC and licence reminders\nPrivate document storage with security controls',
         receive='Excel template\nSecurity guide',
         instructions='Download and set your reminders.',
         compat='Microsoft Excel, Google Sheets'),
    dict(sku='EV-CALC-008', slug='ev-vs-petrol-cost-calculator', name='EV vs Petrol Cost Calculator',
         cat='electric-vehicle', fmt=ProductFormat.CALCULATOR, price=49,
         short='Compare electricity vs petrol running cost over distance.',
         desc='Compare EV and petrol running costs: electricity and petrol costs, distance-based '
              'running cost, maintenance assumptions and an estimated long-term comparison.',
         features='Electricity and petrol costs\nDistance-based running cost\nMaintenance assumptions\nEstimated long-term comparison',
         receive='Interactive calculator access\nAssumptions reference',
         instructions='Open the tool and enter your costs.',
         compat='Any modern browser'),
]

BUNDLES = [
    dict(sku='BND-FUEL-SMART', slug='fuel-smart-pack', name='Fuel Smart Pack', price=49,
         includes=['fuel-expense-calculator', 'vehicle-mileage-calculator']),
    dict(sku='BND-VEH-CARE', slug='vehicle-care-pack', name='Vehicle Care Pack', price=149,
         includes=['car-maintenance-tracker', 'bike-maintenance-tracker', 'vehicle-document-organizer']),
    dict(sku='BND-ROAD-TRIP', slug='road-trip-pack', name='Road Trip Pack', price=99,
         includes=['road-trip-planner', 'monthly-fuel-budget-planner']),
    dict(sku='BND-DRIVER-ALL', slug='complete-driver-pack', name='Complete Driver Pack', price=299,
         includes=['fuel-expense-calculator', 'vehicle-mileage-calculator',
                   'monthly-fuel-budget-planner', 'car-maintenance-tracker',
                   'bike-maintenance-tracker', 'road-trip-planner',
                   'vehicle-document-organizer', 'ev-vs-petrol-cost-calculator']),
]


def _get_or_create_user(username, password, role, mobile='', email='', is_staff=False,
                        is_superuser=False, first_name=''):
    user, created = User.objects.get_or_create(
        username=username,
        defaults={'role': role, 'mobile': mobile, 'email': email, 'first_name': first_name,
                  'is_staff': is_staff, 'is_superuser': is_superuser, 'otp_verified': True},
    )
    if created:
        user.set_password(password)
        user.save()
    return user, created


class Command(BaseCommand):
    help = 'Seed the FuelConnect demo database'

    def handle(self, *args, **options):
        base_url = os.environ.get('FUELCONNECT_BASE_URL', 'http://127.0.0.1:8000')

        # Users
        admin_u, _ = _get_or_create_user('admin', 'admin123', Role.ADMIN,
                                         mobile='9000000000', email='admin@fuelconnect.in',
                                         is_staff=True, is_superuser=True)
        rahul, _ = _get_or_create_user('rahul', 'fuel123', Role.CUSTOMER,
                                       mobile='9876543210', email='rahul@example.com',
                                       first_name='Rahul')
        CustomerProfile.objects.get_or_create(user=rahul, defaults={
            'name': 'Rahul Mehta', 'mobile': '9876543210', 'email': 'rahul@example.com'})

        # Partners + QR
        for p in PARTNERS:
            user, _ = _get_or_create_user(p['username'], 'pump123', Role.PARTNER,
                                          mobile=p['mobile'], email=f"{p['username']}@fuelconnect.in",
                                          first_name=p['owner_name'])
            partner, created = Partner.objects.update_or_create(
                partner_id=p['partner_id'],
                defaults={
                    'user': user, 'pump_name': p['pump_name'], 'owner_name': p['owner_name'],
                    'mobile': p['mobile'], 'address': p['address'], 'city': p['city'],
                    'state': p['state'], 'pincode': p['pincode'],
                    'latitude': p['lat'], 'longitude': p['lng'],
                    'status': PartnerStatus.ACTIVE, 'commission_rate': 0.20,
                    'activated_at': timezone.now(),
                },
            )
            PartnerAgreement.objects.get_or_create(partner=partner, terms_version='1.0')
            PartnerLocation.objects.get_or_create(partner=partner, label='Main counter')
            qr, qrc = QRCode.objects.update_or_create(
                code=p['partner_id'], partner=partner,
                defaults={'landing_url': f"/pump/{p['partner_id']}/", 'status': 'active'},
            )
            if not qr.image:
                generate_qr_image(qr, base_url)

        # Categories
        cat_map = {}
        for slug, name, icon, desc in CATEGORIES:
            cat, _ = Category.objects.get_or_create(
                slug=slug, defaults={'name': name, 'icon': icon, 'description': desc})
            cat_map[slug] = cat

        # Launch products
        for item in LAUNCH:
            Product.objects.update_or_create(
                sku=item['sku'],
                defaults={
                    'slug': item['slug'], 'name': item['name'], 'category': cat_map[item['cat']],
                    'format': item['fmt'], 'short_description': item['short'],
                    'description': item['desc'], 'features': item['features'],
                    'what_you_receive': item['receive'], 'instructions': item['instructions'],
                    'compatibility': item['compat'], 'price': item['price'],
                    'status': ProductStatus.PUBLISHED, 'featured': item['sku'] in
                    ('FUEL-CALC-001', 'CAR-MAINT-004', 'EV-CALC-008'),
                },
            )

        # Bundles
        for b in BUNDLES:
            bundle, _ = Product.objects.update_or_create(
                sku=b['sku'],
                defaults={
                    'slug': b['slug'], 'name': b['name'], 'category': cat_map['digital-bundles'],
                    'format': ProductFormat.ZIP, 'short_description': 'Bundle of several products.',
                    'description': b['name'] + ' — a curated bundle of FuelConnect digital products.',
                    'price': b['price'], 'is_bundle': True, 'featured': b['sku'] == 'BND-DRIVER-ALL',
                    'status': ProductStatus.PUBLISHED,
                },
            )
            for inc_slug in b['includes']:
                inc = Product.objects.filter(slug=inc_slug).first()
                if inc:
                    ProductBundleItem.objects.update_or_create(bundle=bundle, product=inc)

        # Commission rule
        CommissionRule.objects.update_or_create(
            scope=CommissionRuleScope.GLOBAL, partner=None, product=None,
            defaults={'rate': settings.FUELCONNECT_DEFAULT_COMMISSION_RATE, 'priority': 0,
                      'active': True},
        )

        # Subscription plans
        for name, price, feats in [
            ('Free', 0, 'QR code\nLanding page\nBasic dashboard'),
            ('Starter', 299, 'Basic analytics\nMonthly reports\nQR code'),
            ('Growth', 599, 'Advanced analytics\nMultiple QR campaigns\nMonthly reports'),
            ('Premium', 999, 'Custom landing page\nAdvanced campaigns\nPriority support'),
        ]:
            SubscriptionPlan.objects.update_or_create(
                name=name,
                defaults={'price': price, 'interval': 'monthly', 'features': feats,
                          'trial_days': 0, 'active': True},
            )

        # Coupon
        Coupon.objects.update_or_create(
            code='WELCOME10',
            defaults={'discount_type': DiscountType.PERCENT, 'value': 10, 'min_order': 0,
                      'max_uses': 1000, 'active': True},
        )

        # A couple of reviews
        fec = Product.objects.filter(slug='fuel-expense-calculator').first()
        if fec and not Review.objects.filter(product=fec).exists():
            rahul_profile = CustomerProfile.objects.get(user=rahul)
            Review.objects.create(product=fec, customer=rahul_profile, rating=5,
                                  title='Exactly what I needed',
                                  body='Quick and clear. Calculated my cost per km in seconds.',
                                  approved=True)

        self.stdout.write(self.style.SUCCESS(
            'Seed complete. Users: admin/admin123, rahul/fuel123, del001/pump123 (also rnc001, blr001, bom001). '
            '4 pumps, 8 products + 4 bundles, plans, coupon WELCOME10 created.'
        ))
