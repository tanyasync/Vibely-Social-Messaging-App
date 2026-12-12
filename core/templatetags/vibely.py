from datetime import timedelta

from django import template
from django.utils import timezone
from django.utils.timesince import timesince

register = template.Library()


@register.inclusion_tag("partials/avatar.html")
def avatar(user, size=44):
    """Profile picture, or a coloured initial when none has been uploaded."""
    return {"person": user, "size": size, "tone": (user.pk or 0) % 5}


@register.simple_tag(takes_context=True)
def nav_active(context, *names):
    match = context["request"].resolver_match
    return "active" if match and match.view_name in names else ""


@register.filter
def ago(value):
    """'Just now' for the first minute, then '5 minutes ago', '2 days ago'."""
    if timezone.now() - value < timedelta(minutes=1):
        return "Just now"
    return f"{timesince(value, depth=1)} ago"
