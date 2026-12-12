from django.db.models import Exists, OuterRef

from .models import Follow, User


def people_for(viewer):
    """Active members, each annotated with whether ``viewer`` follows them."""
    follows = Follow.objects.filter(follower=viewer, following=OuterRef("pk"))
    return User.objects.filter(is_active=True).annotate(is_followed=Exists(follows))


def suggestions_for(viewer, limit=4):
    return (
        people_for(viewer)
        .exclude(pk=viewer.pk)
        .filter(is_followed=False)
        .order_by("-date_joined")[:limit]
    )
