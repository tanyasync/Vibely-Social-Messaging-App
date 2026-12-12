from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.db import IntegrityError, transaction
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.utils import paginate, redirect_back
from notifications import services as notify
from posts.models import Post

from .forms import LoginForm, ProfileForm, RegisterForm
from .models import Follow, User
from .queries import people_for


class VibelyLoginView(LoginView):
    template_name = "registration/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True


class VibelyLogoutView(LogoutView):
    pass  # POST only; redirects to LOGOUT_REDIRECT_URL.


def register(request):
    if request.user.is_authenticated:
        return redirect("posts:feed")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                user = form.save()
        except IntegrityError:
            form.add_error("username", "That username is already taken.")
        else:
            login(request, user)
            messages.success(request, "Welcome to VIBELY. Follow a few people to fill your feed.")
            return redirect("accounts:explore")
    return render(request, "registration/register.html", {"form": form})


@login_required
def profile(request, username):
    person = get_object_or_404(people_for(request.user), username__iexact=username)
    posts = Post.objects.for_viewer(request.user).filter(author=person)
    page = paginate(request, posts, 8)
    return render(
        request,
        "accounts/profile.html",
        {
            "person": person,
            "page_obj": page,
            "post_count": page.paginator.count,
            "follower_count": person.follower_set.count(),
            "following_count": person.following_set.count(),
        },
    )


@login_required
def connections(request, username, kind):
    person = get_object_or_404(User, username__iexact=username, is_active=True)
    people = people_for(request.user)
    if kind == "followers":
        people = people.filter(following_set__following=person).order_by("-following_set__created_at")
    else:
        people = people.filter(follower_set__follower=person).order_by("-follower_set__created_at")
    return render(
        request,
        "accounts/connections.html",
        {"person": person, "kind": kind, "page_obj": paginate(request, people, 20)},
    )


@login_required
def edit_profile(request):
    # Work on a fresh copy so a rejected form never changes request.user in the layout.
    user = User.objects.get(pk=request.user.pk)
    form = ProfileForm(request.POST or None, request.FILES or None, instance=user)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        messages.success(request, "Profile updated.")
        return redirect(user)
    return render(request, "accounts/profile_edit.html", {"form": form})


@login_required
@require_POST
def follow(request, username):
    """Follow or unfollow. The explicit action makes repeat clicks harmless."""
    person = get_object_or_404(User, username__iexact=username, is_active=True)
    action = request.POST.get("action")
    if person == request.user or action not in ("follow", "unfollow"):
        return HttpResponseBadRequest("You can't do that.")
    with transaction.atomic():
        if action == "follow":
            _, created = Follow.objects.get_or_create(follower=request.user, following=person)
            if created:
                notify.followed(request.user, person)
        else:
            Follow.objects.filter(follower=request.user, following=person).delete()
            notify.unfollowed(request.user, person)
    return redirect_back(request, person.get_absolute_url())


@login_required
def explore(request):
    query = request.GET.get("q", "").strip().lstrip("@")[:30]
    people = people_for(request.user).exclude(pk=request.user.pk)
    if query:
        people = people.filter(username__icontains=query).order_by("username")
    else:
        people = people.order_by("-date_joined")
    return render(
        request,
        "accounts/explore.html",
        {"query": query, "page_obj": paginate(request, people, 12)},
    )
