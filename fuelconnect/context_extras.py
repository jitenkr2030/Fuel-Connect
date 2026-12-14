"""Custom context processors for FuelConnect templates."""

from django.conf import settings


def platform_context(request):
    """Expose platform-wide constants to every template."""
    return {
        'PLATFORM_NAME': 'FuelConnect',
        'PLATFORM_TAGLINE': 'QR-powered digital marketplace for petrol pump customers',
        'DEFAULT_COMMISSION_RATE': settings.FUELCONNECT_DEFAULT_COMMISSION_RATE,
        'ATTRIBUTION_WINDOW_DAYS': settings.FUELCONNECT_ATTRIBUTION_WINDOW_DAYS,
    }
