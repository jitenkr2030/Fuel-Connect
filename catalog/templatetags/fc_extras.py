"""FuelConnect template tag library."""

from django import template

register = template.Library()


@register.filter
def lines(value):
    """Split a multi-line text field into a list of non-empty stripped lines."""
    return [line.strip() for line in (value or '').splitlines() if line.strip()]
