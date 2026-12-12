from django.db.models.signals import post_delete
from django.dispatch import receiver

from core.images import delete_file

from .models import Post


@receiver(post_delete, sender=Post)
def remove_post_image(sender, instance, **kwargs):
    delete_file(instance.image)
