# FuelConnect — QR-Powered Digital Marketplace

A runnable **Django + Django REST Framework** implementation of the FuelConnect
platform: a QR-powered digital marketplace that connects petrol-pump customers
with useful digital products, calculators, guides and learning resources.

Every participating petrol pump receives a unique QR code. Customers scan it,
open that pump's FuelConnect marketplace page, explore digital products and
purchase them online. FuelConnect creates and sells its own digital products,
shares eligible sales commission with petrol-pump partners, and (Phase 2) allows
approved creators to sell their products.

> **Disclaimer:** FuelConnect is not affiliated with, and does not imply
> endorsement by, Indian Oil, BPCL, HPCL or any oil marketing company.
> Commission split (80:20), prices and figures are illustrative, before
> applicable taxes, gateway fees, refunds and other agreed adjustments.

---

## Stack

| Layer | Technology |
| --- | --- |
| Backend | Django 5 + Django REST Framework |
| Database | SQLite (PostgreSQL-ready schema) |
| Background tasks | Celery/Redis hooks present (not required for the demo) |
| Object storage | Local media (private object storage in production) |
| Payment | Simulated gateway (UPI flow state machine; no real money) |
| QR codes | `qrcode` + `Pillow` |
| Serve | `runserver` (dev) / `gunicorn` (production) |

## Django app structure (22 apps)

```
accounts        authentication, users and roles (custom User) + OTP rate-limiting
customers       customer profiles, wishlist, referral rewards, data export
partners        petrol-pump registration, locations, agreements + marketing tools
qr_tracking     QR codes, scans and attribution engine
catalog         categories, products, bundles, versions (20 master categories)
product_assets  digital file management + signed download links
cart            shopping cart (anonymous session or customer) + coupons
orders          orders and order items (with partner attribution)
payments        gateway transactions and refunds
digital_delivery  entitlements, secure download links, download logs, expiry
commissions     commission rules + ledger (80:20 split) + reversals
settlements     partner payout batches + partner-initiated requests
subscriptions   partner subscription plans + subscribe/upgrade/renew
creators        Phase 2 creator accounts, products, earnings, payouts
coupons         discounts and promotional codes (percent + flat)
reviews         ratings and feedback (verified-purchaser reviews)
notifications   email / SMS / WhatsApp / in-app (logged, not dispatched)
analytics       daily snapshots + product-view/add-to-cart event tracking
support         customer tickets, refund requests + FAQ
audit           security and activity records
tools           interactive calculator web apps (fuel, mileage, EV, EMI…)
admin_panel     platform KPI dashboard + 8 report types (CSV export)
```

---

## Run locally

```bash
# 1. Create a venv and install dependencies
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt      # Django, DRF, cors-headers, qrcode, Pillow

# 2. Apply migrations + seed demo data
python3 manage.py migrate
python3 manage.py seed_demo        # users, 4 pumps, launch products, plans, coupon
python3 manage.py seed_catalog     # full 20-category / 100-product catalogue + FAQ

# 3. Run the dev server
python3 manage.py runserver
```

Open <http://127.0.0.1:8000/>.

### Demo accounts (seeded)

| Role | Username | Password |
| --- | --- | --- |
| FuelConnect Admin | `admin` | `admin123` |
| Customer | `rahul` | `fuel123` |
| Partner DEL001 | `del001` | `pump123` |
| Partner RNC001 | `rnc001` | `pump123` |
| Partner BLR001 | `blr001` | `pump123` |
| Partner BOM001 | `bom001` | `pump123` |

### Demo data

- 4 sample petrol pumps (Delhi, Ranchi, Bengaluru, Mumbai) with QR codes
- **20 master categories** and **100 published products** (+ 4 bundles)
- 12 FAQ entries, 3 coupons (`WELCOME10`, `FUEL20`, `FLAT50`)
- 4 partner subscription plans (Free / Starter ₹299 / Growth ₹599 / Premium ₹999)
- A global 20% commission rule

---

## Try the core flow

1. **Scan a pump QR** — open <http://127.0.0.1:8000/qr/scan/DEL001/>.
   This records a scan, creates a 7-day attribution session, and redirects to
   the DEL001 pump landing page.
2. **Browse & add to cart** — pick a product, e.g. *Fuel Expense Calculator*,
   and **Add to cart**.
3. **Login as customer** `rahul` / `fuel123`.
4. **Checkout** — a simulated UPI payment is created and marked successful.
5. The order is attributed to **DEL001**, a 20% commission entry is written to
   the partner's ledger, and the product appears in your **Library**.
6. **Partner view** — login as `del001` / `pump123` and open
   <http://127.0.0.1:8000/partner/> to see scans, gross sales, the 30-day
   chart, best sellers and the commission ledger.

Other pumps to try: `/qr/scan/RNC001/`, `/qr/scan/BLR001/`, `/qr/scan/BOM001/`.

---

## Features implemented

**Customer marketplace**
- Browse without registration; category filter, keyword search, recently-added,
  featured and on-discount sections.
- Full product page: features, what-you-receive, instructions, compatibility,
  refund eligibility, ratings, related products, version history, free preview,
  share link, add-to-wishlist, write-a-review (verified purchasers only).
- Cart with quantity update, **coupon application** (percent + flat, min-order),
  GST 18%, total payable; coupon carried into the order at checkout.
- Wishlist, download history, referral codes (5% credit on first paid order).
- Support tickets (with refund-request flag) + threaded replies; public FAQ.
- OTP registration with rate-limited verify/resend.
- Privacy settings: marketing-consent toggle, GDPR-style CSV data export,
  account-deletion request. Public privacy policy page.

**Interactive tools** (`/tools/`)
- Real, working client-side calculators: fuel expense, mileage, EV vs petrol,
  fuel budget, EMI, trip cost. Opened from the library, gated by entitlement.
- Every calculator product maps to a working tool (explicit registry +
  keyword inference).

**Partner portal** (`/partner/`)
- Dashboard with scans, unique visitors, product views, add-to-cart, orders,
  successful, cancelled, conversion, gross, commission earned/pending/approved/
  paid, refund adjustments, 30-day chart, best sellers, monthly breakdown.
- QR management: regenerate artwork, create campaign QR codes (per location),
  download SVG / print-ready PDF standee / printable poster.
- Commission ledger, settlements with partner-initiated payout requests,
  subscribe/upgrade/downgrade subscription plans.
- Monthly reports page, downloadable commission statement (CSV), marketing
  tools page (WhatsApp share, promotional banner).

**Admin panel** (`/panel/`)
- Platform KPI dashboard: customers, new (30d), partners, scans, orders, paid,
  conversion, gross, commission paid/pending, subscription revenue, refunds,
  refund rate, 30-day sales chart, top pumps/products/categories.
- Reports centre with 8 report types, each CSV-exportable: daily/monthly sales,
  partner performance, category performance, product performance, QR-scan
  conversion, customer acquisition, refund rate, subscriptions.

**Creator marketplace (Phase 2)** (`/creator/`)
- Creator registration, product upload for admin review, earnings dashboard,
  earnings ledger, payout requests.

**Security & compliance**
- Role-based access (customer/partner/admin/product-manager/support/creator).
- OTP rate-limiting (5 attempts/10 min, 60s resend cooldown).
- DRF throttling (anon 60/min, user 300/min).
- Signed download tokens + download limits + access-expiry enforcement.
- Audit log helper used by partner/admin actions.
- Privacy policy, marketing consent, data export/deletion request.

---

## REST API (v1)

All under `/api/v1/` (Session auth for write endpoints):

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/v1/pumps/{code}/` | Pump landing data |
| POST | `/api/v1/qr/scan/` | Register QR referral + attribution |
| GET | `/api/v1/categories/` | Product categories |
| GET | `/api/v1/products/` | Product catalogue (filter `?category=` `&q=`) |
| GET | `/api/v1/products/{slug}/` | Product details |
| POST | `/api/v1/cart/items/` | Add cart item |
| POST | `/api/v1/orders/` | Create order |
| POST | `/api/v1/payments/initiate/` | Start payment |
| POST | `/api/v1/payments/webhook/` | Verify gateway event (idempotent) |
| GET | `/api/v1/customer/orders/` | Customer orders |
| GET | `/api/v1/customer/library/` | Purchased products |
| GET | `/api/v1/partner/dashboard/` | Partner analytics |
| GET | `/api/v1/partner/commissions/` | Commission ledger |
| GET | `/api/v1/partner/settlements/` | Payout history |
| GET | `/api/v1/partner/qr/` | QR management |

## Admin

Django admin at <http://127.0.0.1:8000/admin/> (login `admin` / `admin123`)
exposes every model: partners, QR codes, products, orders, payments,
commissions, settlements, subscriptions, coupons, reviews, support, audit, etc.

---

## Attribution & commission rules

- Last eligible FuelConnect QR referral within the **7-day** attribution
  window wins; attribution persists across login and checkout via the session.
- Cancelled and fully-refunded orders are excluded from final commission
  (`reverse_commissions`).
- Commission rules resolve by priority: **partner-specific (per product) >
  partner-specific (global) > product-specific > partner profile default >
  global default (20%)**.
- Commission accrues on the **net product sale** (line total), not on tax.

## Business rules implemented

- Illustrative **80:20** split (₹99 → FuelConnect ₹79.20, partner ₹19.80).
- GST 18% on digital goods (illustrative).
- Minimum payout threshold ₹500.
- Signed, expiring download links + per-product download limits.
- Refund eligibility per product.
- Idempotent payment webhook.

---

## Deploy to ZCode Sites (preview/share link)

A deploy stage is prepared under `.zcode-site/stage/` with `start.sh` and a
`vendor/` of linux x86-64 wheels. To deploy:

```bash
node skills/site-deploy/scripts/zcode-site.mjs deploy .zcode-site/stage \
  --new --name "FuelConnect QR Digital Marketplace" --prefix fuelconnect
```

`start.sh` runs `migrate`, `collectstatic`, `seed_demo` (idempotent) and then
`gunicorn fuelconnect.wsgi` on `0.0.0.0:${PORT:-3000}`. SQLite, media and
static live under `$DATA_DIR` (`/data`), which is writable in the cloud runtime.

> If the deploy returns `UNAUTHENTICATED`, the Sites credentials were rejected —
> sign in again / start a new session and retry once.

---

## Known demo limitations

- **Payment is simulated** (no real gateway). The state machine mirrors a real
  UPI/card flow and a server-side webhook, but no money moves.
- **OTP is simulated** (a 6-digit code is shown in the demo) but the verify and
  resend endpoints are rate-limited (5 attempts / 10 min, 60s resend cooldown).
- **Notifications are logged**, not dispatched to email/SMS/WhatsApp.
- **DEBUG=True** in the demo so static/media are served without extra config.
  Set `FUELCONNECT_DEBUG=0` and add WhiteNoise + a real gateway for production.
- Webhook signature verification, DB backups and fraud detection are scaffolded
  but not enforced in the demo.

## Project layout

```
fuelconnect/
├── manage.py
├── fuelconnect/          # settings, urls, services, api
├── accounts/ ... audit/  # 20 apps
├── templates/            # base + customer + partner pages
├── catalog/management/commands/seed_demo.py
└── .zcode-site/          # deploy stage (gitignored)
```
