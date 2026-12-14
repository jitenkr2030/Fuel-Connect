"""Tools views: interactive calculators opened from the customer library.

A calculator product (ProductFormat.CALCULATOR) maps to one of these working
tools. Access is gated by entitlement, so only customers who purchased (or are
previewing) the product can open the tool.
"""

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render

from catalog.models import Product, ProductFormat
from digital_delivery.models import DigitalEntitlement

# Registry: product slug -> tool key rendered by the calculator template.
TOOLS = {
    'fuel-expense-calculator': 'fuel_expense',
    'vehicle-mileage-calculator': 'mileage',
    'ev-vs-petrol-cost-calculator': 'ev_vs_petrol',
    'monthly-fuel-budget-planner': 'fuel_budget',
    'emi-calculator': 'emi',
    'trip-cost-calculator': 'trip_cost',
}

# Keyword -> tool key, used to infer a working tool for calculator products
# whose exact slug is not in the explicit registry above.
KEYWORD_MAP = [
    ('mileage', 'mileage'),
    ('ev ', 'ev_vs_petrol'), ('electric', 'ev_vs_petrol'), ('charging', 'ev_vs_petrol'),
    ('emi', 'emi'), ('loan', 'emi'),
    ('budget', 'fuel_budget'), ('savings', 'fuel_budget'), ('sip', 'emi'),
    ('break', 'emi'), ('tds', 'emi'), ('net worth', 'emi'), ('roi', 'emi'),
    ('trip', 'trip_cost'), ('travel', 'trip_cost'),
    ('resale', 'fuel_expense'), ('profit', 'fuel_expense'),
    ('fuel', 'fuel_expense'), ('price', 'fuel_expense'), ('cost', 'fuel_expense'),
]


def _infer_tool(product):
    """Pick the best working calculator tool for a product by name keyword."""
    if product.slug in TOOLS:
        return TOOLS[product.slug]
    name = product.name.lower()
    for kw, tool in KEYWORD_MAP:
        if kw in name:
            return tool
    return 'fuel_expense'  # sensible default: enter values, get a result.


def tool_index(request):
    """Public landing page listing all interactive calculator products."""
    products = Product.objects.filter(
        format=ProductFormat.CALCULATOR, status='published')
    return render(request, 'tools/index.html', {'products': products})


@login_required
def run_tool(request, slug):
    """Open a calculator. The customer must own the product (entitlement).

    If the product's exact slug is not in the explicit registry, the best
    matching working tool is inferred from the product name so every calculator
    product opens a real, interactive tool.
    """
    product = get_object_or_404(Product, slug=slug, status='published',
                                format=ProductFormat.CALCULATOR)
    tool = _infer_tool(product)
    owns = DigitalEntitlement.objects.filter(
        customer=request.user.customer_profile, product=product).exists()
    if not owns:
        return render(request, 'tools/locked.html', {'product': product}, status=403)
    return render(request, 'tools/calculator.html', {
        'product': product, 'tool': tool,
    })
