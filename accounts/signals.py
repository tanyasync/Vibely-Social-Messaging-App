from django.db.models.signals import post_delete
from django.dispatch import receiver

from core.images import delete_file

from .models import User


@receiver(post_delete, sender=User)
def remove_avatar_file(sender, instance, **kwargs):
    delete_file(instance.avatar)
