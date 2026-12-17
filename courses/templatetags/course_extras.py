from django import template

register = template.Library()

@register.filter
def rating_stars(value):
    try:
        rating = max(0, min(5, round(float(value))))
    except (TypeError, ValueError):
        rating = 0
    return "★" * rating + "☆" * (5 - rating)
