"""FuelConnect URL configuration."""

from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.urls import path

from accounts import views as account_views
from catalog import views as catalog_views
from cart import views as cart_views
from orders import views as order_views
from digital_delivery import views as delivery_views
from qr_tracking import views as qr_views
from partners import views as partner_views
from customers import views as customer_views
from reviews import views as review_views
from support import views as support_views
from tools import views as tool_views
from creators import views as creator_views
from admin_panel import views as admin_views

from fuelconnect import api

urlpatterns = [
    path('admin/', admin.site.urls),

    # Auth
    path('accounts/login/', account_views.login_view, name='login'),
    path('accounts/register/', account_views.register, name='register'),
    path('accounts/verify-otp/', account_views.verify_otp, name='verify_otp'),
    path('accounts/resend-otp/', account_views.resend_otp, name='resend_otp'),
    path('accounts/logout/', account_views.logout_view, name='logout'),
    path('accounts/profile/', account_views.profile, name='profile'),
    path('accounts/partner/register/', account_views.partner_register, name='partner_register'),

    # Marketplace
    path('', catalog_views.marketplace_home, name='home'),
    path('products/', catalog_views.product_list, name='product_list'),
    path('products/<slug:slug>/', catalog_views.product_detail, name='product_detail'),
    path('privacy/', catalog_views.privacy_policy, name='privacy_policy'),

    # Customer account: wishlist, download history, privacy/consent, data export
    path('wishlist/', customer_views.wishlist_view, name='wishlist'),
    path('wishlist/add/<int:product_id>/', customer_views.wishlist_add, name='wishlist_add'),
    path('wishlist/remove/<int:product_id>/', customer_views.wishlist_remove, name='wishlist_remove'),
    path('download-history/', customer_views.download_history, name='download_history'),
    path('privacy-settings/', customer_views.privacy_settings, name='privacy_settings'),

    # Reviews
    path('reviews/write/<int:product_id>/', review_views.write_review, name='write_review'),

    # Support + FAQ
    path('faq/', support_views.faq, name='faq'),
    path('support/tickets/', support_views.ticket_list, name='ticket_list'),
    path('support/tickets/new/', support_views.ticket_create, name='ticket_create'),
    path('support/tickets/<int:pk>/', support_views.ticket_detail, name='ticket_detail'),

    # Interactive tools
    path('tools/', tool_views.tool_index, name='tool_index'),
    path('tools/<slug:slug>/', tool_views.run_tool, name='run_tool'),

    # QR + pump landing
    path('qr/scan/<str:code>/', qr_views.qr_scan, name='qr_scan'),
    path('qr/image/<str:code>/', qr_views.qr_image, name='qr_image'),
    path('pump/<str:code>/', qr_views.pump_landing, name='pump_landing'),

    # Cart + checkout + coupons
    path('cart/', cart_views.cart_view, name='cart_view'),
    path('cart/add/<int:product_id>/', cart_views.add_to_cart, name='add_to_cart'),
    path('cart/remove/<int:item_id>/', cart_views.remove_from_cart, name='remove_from_cart'),
    path('cart/update/<int:item_id>/', cart_views.update_quantity, name='update_quantity'),
    path('cart/coupon/apply/', cart_views.apply_coupon, name='apply_coupon'),
    path('cart/coupon/remove/', cart_views.remove_coupon, name='remove_coupon'),
    path('checkout/', order_views.checkout, name='checkout'),

    # Orders + library
    path('orders/', order_views.order_list, name='order_list'),
    path('orders/<str:order_number>/', order_views.order_receipt, name='order_receipt'),
    path('library/', order_views.library, name='library'),
    path('library/download/<int:entitlement_id>/', delivery_views.download_product,
         name='download_product'),

    # Partner portal
    path('partner/', partner_views.partner_home, name='partner_home'),
    path('partner/qr/', partner_views.partner_qr, name='partner_qr'),
    path('partner/qr/<str:code>/svg/', partner_views.partner_qr_svg, name='partner_qr_svg'),
    path('partner/qr/<str:code>/pdf/', partner_views.partner_qr_pdf, name='partner_qr_pdf'),
    path('partner/qr/<str:code>/poster/', partner_views.partner_poster, name='partner_poster'),
    path('partner/commissions/', partner_views.partner_commissions, name='partner_commissions'),
    path('partner/settlements/', partner_views.partner_settlements, name='partner_settlements'),
    path('partner/subscription/', partner_views.partner_subscription, name='partner_subscription'),
    path('partner/reports/', partner_views.partner_reports, name='partner_reports'),
    path('partner/statement.csv', partner_views.partner_statement_download,
         name='partner_statement_download'),
    path('partner/marketing/', partner_views.partner_marketing, name='partner_marketing'),

    # Creator marketplace (Phase 2)
    path('creator/register/', creator_views.creator_register, name='creator_register'),
    path('creator/', creator_views.creator_dashboard, name='creator_dashboard'),
    path('creator/upload/', creator_views.creator_upload, name='creator_upload'),
    path('creator/earnings/', creator_views.creator_earnings, name='creator_earnings'),
    path('creator/payout/', creator_views.creator_payout_request, name='creator_payout_request'),

    # Admin panel (custom dashboard + reports)
    path('panel/', admin_views.dashboard, name='admin_dashboard'),
    path('panel/reports/', admin_views.reports_index, name='reports_index'),
    path('panel/reports/sales/', admin_views.report_sales, name='report_sales'),
    path('panel/reports/partners/', admin_views.report_partners, name='report_partners'),
    path('panel/reports/categories/', admin_views.report_categories, name='report_categories'),
    path('panel/reports/products/', admin_views.report_products, name='report_products'),
    path('panel/reports/qr/', admin_views.report_qr_conversion, name='report_qr_conversion'),
    path('panel/reports/customers/', admin_views.report_customers, name='report_customers'),
    path('panel/reports/refunds/', admin_views.report_refunds, name='report_refunds'),
    path('panel/reports/subscriptions/', admin_views.report_subscriptions,
         name='report_subscriptions'),

    # REST API v1
    path('api/v1/pumps/<str:code>/', api.pump_detail_api),
    path('api/v1/qr/scan/', api.qr_scan_api),
    path('api/v1/categories/', api.categories_api),
    path('api/v1/products/', api.products_api),
    path('api/v1/products/<slug:slug>/', api.product_detail_api),
    path('api/v1/cart/items/', api.add_cart_item_api),
    path('api/v1/orders/', api.create_order_api),
    path('api/v1/payments/initiate/', api.initiate_payment_api),
    path('api/v1/payments/webhook/', api.payment_webhook_api),
    path('api/v1/customer/orders/', api.customer_orders_api),
    path('api/v1/customer/library/', api.customer_library_api),
    path('api/v1/partner/dashboard/', api.partner_dashboard_api),
    path('api/v1/partner/commissions/', api.partner_commissions_api),
    path('api/v1/partner/settlements/', api.partner_settlements_api),
    path('api/v1/partner/qr/', api.partner_qr_api),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
