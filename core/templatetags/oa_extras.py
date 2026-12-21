"""Small display helpers for the v1.2 visual layer (all local, no assets)."""
from django import template

register = template.Library()

# Match ring: r=26 -> circumference 2*pi*26 = 163.36
RING_C = 163.36

FLAGS = [
    ("pakistan", "\U0001F1F5\U0001F1F0"),
    ("qatar", "\U0001F1F6\U0001F1E6"),
    ("hungary", "\U0001F1ED\U0001F1FA"),
    ("united kingdom", "\U0001F1EC\U0001F1E7"),
    ("switzerland", "\U0001F1E8\U0001F1ED"),
    ("germany", "\U0001F1E9\U0001F1EA"),
    ("belgium", "\U0001F1E7\U0001F1EA"),
    ("estonia", "\U0001F1EA\U0001F1EA"),
    ("finland", "\U0001F1EB\U0001F1EE"),
    ("portugal", "\U0001F1F5\U0001F1F9"),
    ("spain", "\U0001F1EA\U0001F1F8"),
    ("italy", "\U0001F1EE\U0001F1F9"),
    ("france", "\U0001F1EB\U0001F1F7"),
    ("austria", "\U0001F1E6\U0001F1F9"),
    ("europe", "\U0001F1EA\U0001F1FA"),
    ("remote", "\U0001F30D"),
    ("global", "\U0001F30D"),
]


@register.filter
def flag(country):
    """Flag emoji for a country string, globe fallback."""
    text = (country or "").lower()
    for key, emoji in FLAGS:
        if key in text:
            return emoji
    return "\U0001F310"


@register.filter
def ring_offset(score):
    """stroke-dashoffset for the match ring (0-100 score)."""
    try:
        value = max(0, min(100, float(score)))
    except (TypeError, ValueError):
        value = 0
    return round(RING_C * (1 - value / 100), 1)
