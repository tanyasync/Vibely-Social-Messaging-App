from django.shortcuts import redirect, render


def landing(request):
    if request.user.is_authenticated:
        return redirect("posts:feed")
    return render(request, "core/landing.html")
