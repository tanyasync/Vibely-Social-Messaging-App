from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.utils import paginate


@login_required
def notification_list(request):
    items = request.user.notifications.select_related("actor", "post", "comment")
    return render(
        request, "notifications/list.html", {"page_obj": paginate(request, items, 20)}
    )


@login_required
@require_POST
def open_notification(request, pk):
    item = get_object_or_404(request.user.notifications, pk=pk)
    item.is_read = True
    item.save(update_fields=["is_read"])
    return redirect(item.target_url())


@login_required
@require_POST
def mark_all_read(request):
    request.user.notifications.filter(is_read=False).update(is_read=True)
    return redirect("notifications:list")
