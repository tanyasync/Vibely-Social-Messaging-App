from django.db import IntegrityError, transaction
from django.urls import reverse

from accounts.models import Follow, User
from notifications.models import Notification

from .base import PASSWORD, VibelyTestCase, image_file


class AuthTests(VibelyTestCase):
    def register(self, **overrides):
        data = {"username": "newbie", "email": "new@example.com",
                "password1": PASSWORD, "password2": PASSWORD, **overrides}
        return self.client.post(reverse("accounts:register"), data)

    def test_register_hashes_password_and_logs_in(self):
        response = self.register()
        self.assertRedirects(response, reverse("accounts:explore"))
        user = User.objects.get(username="newbie")
        self.assertNotEqual(user.password, PASSWORD)
        self.assertTrue(user.check_password(PASSWORD))
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_register_rejects_bad_input(self):
        for bad in (
            {"username": "ASHA"}, {"username": "a/b"}, {"username": ".."},
            {"email": "Asha@Example.com"}, {"password1": "123", "password2": "123"},
            {"password2": "something-else-1"},
        ):
            with self.subTest(bad=bad):
                self.assertEqual(self.register(**bad).status_code, 200)
        self.assertEqual(User.objects.count(), 3)

    def test_login_and_post_only_logout(self):
        response = self.client.post(reverse("accounts:login"), {"username": "asha", "password": PASSWORD})
        self.assertRedirects(response, reverse("posts:feed"))
        self.assertEqual(self.client.get(reverse("accounts:logout")).status_code, 405)
        self.assertRedirects(self.client.post(reverse("accounts:logout")), reverse("core:landing"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_ignores_external_next(self):
        response = self.client.post(
            reverse("accounts:login") + "?next=https://evil.example/",
            {"username": "asha", "password": PASSWORD},
        )
        self.assertRedirects(response, reverse("posts:feed"))

    def test_private_pages_require_login(self):
        for url in ("/feed/", "/explore/", "/notifications/", "/u/asha/", "/posts/new/", "/settings/profile/"):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn(reverse("accounts:login"), response.url)


class ProfileTests(VibelyTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.asha)

    def edit(self, **data):
        payload = {"username": "asha", "email": "asha@example.com", "bio": "", **data}
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(reverse("accounts:edit_profile"), payload)

    def test_edit_bio_username_and_avatar_lifecycle(self):
        self.assertEqual(self.edit(username="asha.k", bio="hello", avatar=image_file()).status_code, 302)
        self.asha.refresh_from_db()
        self.assertEqual((self.asha.username, self.asha.bio), ("asha.k", "hello"))
        first = self.asha.avatar.name
        storage = self.asha.avatar.storage
        self.assertTrue(storage.exists(first))

        self.edit(username="asha.k", avatar=image_file())
        self.asha.refresh_from_db()
        second = self.asha.avatar.name
        self.assertNotEqual(first, second)
        self.assertFalse(storage.exists(first))

        self.edit(username="asha.k", remove_avatar="on")
        self.asha.refresh_from_db()
        self.assertFalse(self.asha.avatar)
        self.assertFalse(storage.exists(second))

    def test_cannot_take_another_username(self):
        response = self.edit(username="Ravi")
        self.assertContains(response, "already taken")
        self.asha.refresh_from_db()
        self.assertEqual(self.asha.username, "asha")


class FollowAndSearchTests(VibelyTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.asha)

    def act(self, username, action):
        return self.client.post(reverse("accounts:follow", args=[username]), {"action": action})

    def test_follow_is_idempotent_and_notifies_once(self):
        self.act("ravi", "follow")
        self.act("ravi", "follow")
        self.assertEqual(Follow.objects.count(), 1)
        self.assertEqual(Notification.objects.filter(recipient=self.ravi).count(), 1)
        page = self.client.get(reverse("accounts:profile", args=["ravi"]))
        self.assertEqual(page.context["follower_count"], 1)
        self.act("ravi", "unfollow")
        self.assertEqual(Follow.objects.count(), 0)
        self.assertEqual(Notification.objects.count(), 0)

    def test_self_follow_blocked_in_view_and_database(self):
        self.assertEqual(self.act("asha", "follow").status_code, 400)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Follow.objects.create(follower=self.asha, following=self.asha)

    def test_duplicate_follow_blocked_by_database(self):
        Follow.objects.create(follower=self.asha, following=self.ravi)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Follow.objects.create(follower=self.asha, following=self.ravi)

    def test_follow_requires_post(self):
        self.assertEqual(self.client.get(reverse("accounts:follow", args=["ravi"])).status_code, 405)

    def test_follower_lists(self):
        self.act("ravi", "follow")
        followers = self.client.get(reverse("accounts:followers", args=["ravi"]))
        self.assertEqual(list(followers.context["page_obj"]), [self.asha])
        following = self.client.get(reverse("accounts:following", args=["asha"]))
        self.assertEqual(list(following.context["page_obj"]), [self.ravi])

    def test_search_by_username(self):
        response = self.client.get(reverse("accounts:explore"), {"q": "@RAV"})
        self.assertEqual(list(response.context["page_obj"]), [self.ravi])
        response = self.client.get(reverse("accounts:explore"), {"q": "zzz"})
        self.assertContains(response, "No usernames match")
