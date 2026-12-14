"""Catalog views: marketplace home, product list and product detail pages."""

from django.shortcuts import get_object_or_404, redirect, render

from .models import Category, Product, ProductStatus


def _record_view(request, product):
    """Record a product-view engagement event for attribution analytics."""
    try:
        from analytics.models import ProductEvent
        from qr_tracking.models import AttributionSession
        attr_id = request.session.get('attribution_id')
        attr = AttributionSession.objects.filter(id=attr_id).first() if attr_id else None
        ProductEvent.objects.create(
            product=product, partner=attr.partner if attr else None,
            attribution=attr, kind='view',
            session_key=request.session.session_key or '',
        )
    except Exception:
        pass  # analytics must never break browsing


def marketplace_home(request):
    """The main FuelConnect marketplace page (not pump-specific)."""
    categories = Category.objects.all()
    featured = Product.objects.filter(status=ProductStatus.PUBLISHED, featured=True)[:6]
    recent = Product.objects.filter(status=ProductStatus.PUBLISHED).order_by('-created_at')[:8]
    discounted = Product.objects.filter(
        status=ProductStatus.PUBLISHED, discount_price__isnull=False)[:6]
    return render(request, 'catalog/home.html', {
        'categories': categories,
        'featured': featured,
        'recent': recent,
        'discounted': discounted,
    })


def product_list(request):
    """Browse products, optionally filtered by category or search keyword."""
    qs = Product.objects.filter(status=ProductStatus.PUBLISHED)
    category_slug = request.GET.get('category')
    selected_category = None
    if category_slug:
        selected_category = get_object_or_404(Category, slug=category_slug)
        qs = qs.filter(category=selected_category)
    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(name__icontains=q)
    only_discounted = request.GET.get('discounted') == '1'
    if only_discounted:
        qs = qs.filter(discount_price__isnull=False)
    qs = qs.order_by('-featured', '-created_at')
    categories = Category.objects.all()
    return render(request, 'catalog/product_list.html', {
        'products': qs,
        'categories': categories,
        'selected_category': selected_category,
        'q': q,
        'only_discounted': only_discounted,
    })


def product_detail(request, slug):
    """A dedicated product page with all spec-required fields."""
    product = get_object_or_404(Product, slug=slug, status=ProductStatus.PUBLISHED)
    _record_view(request, product)
    related = Product.objects.filter(
        category=product.category, status=ProductStatus.PUBLISHED
    ).exclude(pk=product.pk)[:4]
    reviews = product.reviews.filter(approved=True).order_by('-created_at')
    avg = sum(r.rating for r in reviews) / reviews.count() if reviews else 0
    sample = product.assets.filter(kind='sample').first()
    versions = product.versions.all()

    def _lines(text):
        return [line.strip() for line in (text or '').splitlines() if line.strip()]

    # Can this customer review? (verified purchaser only)
    can_review = False
    owns = False
    if request.user.is_authenticated and hasattr(request.user, 'customer_profile'):
        from digital_delivery.models import DigitalEntitlement
        owns = DigitalEntitlement.objects.filter(
            customer=request.user.customer_profile, product=product).exists()
        can_review = owns

    return render(request, 'catalog/product_detail.html', {
        'product': product,
        'features_list': _lines(product.features),
        'receive_list': _lines(product.what_you_receive),
        'related': related,
        'reviews': reviews,
        'avg_rating': round(avg, 1),
        'sample': sample,
        'versions': versions,
        'owns': owns,
        'can_review': can_review,
        'share_url': request.build_absolute_uri(),
    })


def privacy_policy(request):
    """Public privacy policy page (compliance requirement)."""
    return render(request, 'catalog/privacy_policy.html')
