from django.urls import reverse

from notifications import services
from notifications.models import Notification
from posts.models import Post

from .base import VibelyTestCase


class NotificationTests(VibelyTestCase):
    def test_no_notification_for_own_action(self):
        post = Post.objects.create(author=self.asha, text="x")
        services.liked(self.asha, post)
        self.assertFalse(Notification.objects.exists())

    def test_list_open_and_mark_all(self):
        post = Post.objects.create(author=self.asha, text="x")
        services.liked(self.ravi, post)
        services.followed(self.meera, self.asha)
        self.client.force_login(self.asha)
        page = self.client.get(reverse("notifications:list"))
        self.assertEqual(page.context["unread_count"], 2)

        like = Notification.objects.get(kind="like")
        response = self.client.post(reverse("notifications:open", args=[like.pk]))
        self.assertRedirects(response, post.get_absolute_url())
        like.refresh_from_db()
        self.assertTrue(like.is_read)

        self.client.post(reverse("notifications:read_all"))
        self.assertFalse(Notification.objects.filter(is_read=False).exists())

    def test_cannot_open_someone_elses_notification(self):
        services.followed(self.ravi, self.asha)
        item = Notification.objects.get()
        self.client.force_login(self.meera)
        url = reverse("notifications:open", args=[item.pk])
        self.assertEqual(self.client.post(url).status_code, 404)
