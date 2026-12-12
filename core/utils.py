from django.core.paginator import Paginator
from django.shortcuts import redirect
from django.utils.http import url_has_allowed_host_and_scheme


def paginate(request, queryset, per_page):
    return Paginator(queryset, per_page).get_page(request.GET.get("page"))


def redirect_back(request, fallback, anchor=""):
    """Redirect to the ``next`` value, but only if it stays on this site."""
    target = request.POST.get("next", "")
    if target and url_has_allowed_host_and_scheme(
        target, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return redirect(f"{target.split('#')[0]}{anchor}")
    return redirect(fallback)


def wants_json(request):
    return request.headers.get("x-requested-with") == "XMLHttpRequest"
