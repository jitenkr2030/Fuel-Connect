"""Reviews views: customer writes a review for a purchased product."""

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from catalog.models import Product
from digital_delivery.models import DigitalEntitlement
from .models import Review


@login_required
def write_review(request, product_id):
    """Let a customer who owns the product submit a 1-5 star review.

    Only verified purchasers (they have an entitlement for the product) can
    review; this keeps ratings trustworthy. Reviews are auto-approved for
    verified buyers but can be moderated via the admin.
    """
    profile = request.user.customer_profile
    product = get_object_or_404(Product, pk=product_id, status='published')
    owns = DigitalEntitlement.objects.filter(customer=profile, product=product).exists()
    if not owns:
        return render(request, 'reviews/write_review.html', {
            'product': product, 'error': 'You can only review products you have purchased.',
        }, status=403)
    existing = Review.objects.filter(product=product, customer=profile).first()
    if request.method == 'POST':
        rating = int(request.POST.get('rating', 5))
        rating = max(1, min(5, rating))
        title = request.POST.get('title', '').strip()[:160]
        body = request.POST.get('body', '').strip()
        if existing:
            existing.rating, existing.title, existing.body = rating, title, body
            existing.approved = True
            existing.save()
        else:
            Review.objects.create(product=product, customer=profile, rating=rating,
                                  title=title, body=body, approved=True)
        return redirect('product_detail', slug=product.slug)
    return render(request, 'reviews/write_review.html', {
        'product': product, 'existing': existing,
    })
