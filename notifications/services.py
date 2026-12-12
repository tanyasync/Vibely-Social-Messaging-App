"""The one place notifications are created and withdrawn."""
from .models import Notification

Kind = Notification.Kind


def _create(recipient, actor, kind, **extra):
    if recipient.pk != actor.pk:  # never notify people about their own actions
        Notification.objects.create(recipient=recipient, actor=actor, kind=kind, **extra)


def liked(actor, post):
    _create(post.author, actor, Kind.LIKE, post=post)


def unliked(actor, post):
    Notification.objects.filter(actor=actor, post=post, kind=Kind.LIKE).delete()


def commented(comment):
    _create(
        comment.post.author, comment.author, Kind.COMMENT, post=comment.post, comment=comment
    )


def followed(actor, person):
    _create(person, actor, Kind.FOLLOW)


def unfollowed(actor, person):
    Notification.objects.filter(actor=actor, recipient=person, kind=Kind.FOLLOW).delete()
