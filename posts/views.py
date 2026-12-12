from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.queries import suggestions_for
from core.utils import paginate, redirect_back, wants_json
from notifications import services as notify

from .forms import CommentForm, PostForm
from .models import Comment, Like, Post

FEED_PAGE_SIZE = 8


def _own_post(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if post.author_id != request.user.pk:
        raise PermissionDenied
    return post


@login_required
def feed(request):
    """Posts by people you follow, plus your own, newest first."""
    following = request.user.following_set.values("following_id")
    posts = Post.objects.for_viewer(request.user).filter(
        Q(author__in=following) | Q(author=request.user)
    )
    return render(
        request,
        "posts/feed.html",
        {
            "page_obj": paginate(request, posts, FEED_PAGE_SIZE),
            "form": PostForm(),
            "suggestions": suggestions_for(request.user),
        },
    )


@login_required
def create_post(request):
    form = PostForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        messages.success(request, "Post published.")
        return redirect("posts:feed")
    return render(request, "posts/post_form.html", {"form": form})


@login_required
def edit_post(request, pk):
    post = _own_post(request, pk)
    form = PostForm(request.POST or None, request.FILES or None, instance=post)
    if request.method == "POST" and form.is_valid():
        post = form.save(commit=False)
        post.edited_at = timezone.now()
        form.save()
        messages.success(request, "Changes saved.")
        return redirect(post)
    # A rejected upload must not replace the preview of the stored image.
    current = Post.objects.get(pk=pk)
    return render(request, "posts/post_form.html", {"form": form, "post": current})


@login_required
def delete_post(request, pk):
    post = _own_post(request, pk)
    if request.method == "POST":
        post.delete()
        messages.success(request, "Post deleted.")
        return redirect("posts:feed")
    return render(request, "posts/post_confirm_delete.html", {"post": post})


@login_required
def post_detail(request, pk):
    post = get_object_or_404(Post.objects.for_viewer(request.user), pk=pk)
    form = CommentForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            comment = form.save(commit=False)
            comment.author = request.user
            comment.post = post
            comment.save()
            notify.commented(comment)
        messages.success(request, "Comment added.")
        return redirect(f"{post.get_absolute_url()}#comment-{comment.pk}")
    comments = post.comments.select_related("author", "post")
    return render(
        request,
        "posts/post_detail.html",
        {
            "post": post,
            "form": form,
            "comments": [(c, c.can_delete(request.user)) for c in comments],
        },
    )


@login_required
@require_POST
def delete_comment(request, pk):
    comment = get_object_or_404(Comment.objects.select_related("post"), pk=pk)
    if not comment.can_delete(request.user):
        raise PermissionDenied
    post = comment.post
    comment.delete()
    messages.success(request, "Comment deleted.")
    return redirect(f"{reverse('posts:detail', args=[post.pk])}#comments")


@login_required
@require_POST
def like_post(request, pk):
    """Like or unlike. The explicit action makes repeat clicks harmless."""
    post = get_object_or_404(Post, pk=pk)
    action = request.POST.get("action")
    if action not in ("like", "unlike"):
        return HttpResponseBadRequest("Unknown action.")
    with transaction.atomic():
        if action == "like":
            _, created = Like.objects.get_or_create(user=request.user, post=post)
            if created:
                notify.liked(request.user, post)
        else:
            Like.objects.filter(user=request.user, post=post).delete()
            notify.unliked(request.user, post)
    if wants_json(request):
        return JsonResponse({"liked": action == "like", "count": post.likes.count()})
    return redirect_back(request, post.get_absolute_url(), anchor=f"#post-{post.pk}")
