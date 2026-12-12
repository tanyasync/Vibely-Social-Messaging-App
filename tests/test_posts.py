from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.urls import reverse
from PIL import Image

from accounts.models import Follow
from notifications.models import Notification
from posts.models import Comment, Like, Post

from .base import VibelyTestCase, image_file


class PostTests(VibelyTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.asha)

    def create(self, **data):
        return self.client.post(reverse("posts:create"), data)

    def test_create_text_and_image_posts(self):
        self.assertRedirects(self.create(text="hello"), reverse("posts:feed"))
        self.assertRedirects(self.create(text="", image=image_file()), reverse("posts:feed"))
        self.assertEqual(Post.objects.filter(author=self.asha).count(), 2)

    def test_rejects_empty_and_invalid_uploads(self):
        fake = SimpleUploadedFile("x.png", b"not an image", content_type="image/png")
        for data in ({"text": "   "}, {"text": "hi", "image": fake},
                     {"text": "hi", "image": image_file("x.bmp", "BMP")},
                     {"text": "x" * 1001}):
            with self.subTest(data=str(data)[:60]):
                self.assertEqual(self.create(**data).status_code, 200)
        with self.settings(MAX_IMAGE_UPLOAD_MB=0):
            self.assertContains(self.create(image=image_file()), "MB or smaller")
        self.assertEqual(Post.objects.count(), 0)

    def test_upload_gets_random_name_and_loses_metadata(self):
        exif = Image.Exif()
        exif[0x010E] = "secret location"
        buffer = BytesIO()
        Image.new("RGB", (10, 10)).save(buffer, format="JPEG", exif=exif)
        self.create(image=SimpleUploadedFile("my home.jpg", buffer.getvalue()))
        post = Post.objects.get()
        self.assertNotIn("home", post.image.name)
        with Image.open(post.image.path) as stored:
            self.assertEqual(dict(stored.getexif()), {})

    def test_owner_edits_and_deletes_and_files_are_removed(self):
        self.create(text="v1", image=image_file())
        post = Post.objects.get()
        storage, old = post.image.storage, post.image.name
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse("posts:edit", args=[post.pk]), {"text": "v2", "remove_image": "on"})
        post.refresh_from_db()
        self.assertEqual(post.text, "v2")
        self.assertIsNotNone(post.edited_at)
        self.assertFalse(post.image)
        self.assertFalse(storage.exists(old))

        self.assertContains(self.client.get(reverse("posts:delete", args=[post.pk])), "for good")
        self.assertTrue(Post.objects.filter(pk=post.pk).exists())  # GET never deletes
        self.client.post(reverse("posts:delete", args=[post.pk]))
        self.assertFalse(Post.objects.exists())

    def test_others_cannot_edit_or_delete(self):
        post = Post.objects.create(author=self.ravi, text="ravi's")
        for name in ("posts:edit", "posts:delete"):
            url = reverse(name, args=[post.pk])
            self.assertEqual(self.client.get(url).status_code, 403)
            self.assertEqual(self.client.post(url, {"text": "hacked"}).status_code, 403)
        post.refresh_from_db()
        self.assertEqual(post.text, "ravi's")

    def test_text_is_escaped(self):
        post = Post.objects.create(author=self.asha, text="<script>alert(1)</script>")
        response = self.client.get(post.get_absolute_url())
        self.assertNotContains(response, "<script>alert(1)</script>")
        self.assertContains(response, "&lt;script&gt;")


class FeedTests(VibelyTestCase):
    def test_followed_and_own_posts_newest_first_with_pagination(self):
        Follow.objects.create(follower=self.asha, following=self.ravi)
        for i in range(9):
            Post.objects.create(author=self.ravi, text=f"ravi {i}")
        mine = Post.objects.create(author=self.asha, text="mine")
        Post.objects.create(author=self.meera, text="not followed")
        self.client.force_login(self.asha)

        first = self.client.get(reverse("posts:feed")).context["page_obj"]
        self.assertEqual(first.paginator.count, 10)
        self.assertEqual(len(first), 8)
        self.assertEqual(first[0], mine)
        self.assertEqual(first[1].text, "ravi 8")
        second = self.client.get(reverse("posts:feed"), {"page": 2}).context["page_obj"]
        self.assertEqual([p.text for p in second], ["ravi 1", "ravi 0"])
        self.assertEqual(self.client.get(reverse("posts:feed"), {"page": "junk"}).status_code, 200)

    def test_query_count_does_not_grow_with_posts(self):
        self.client.force_login(self.asha)
        Post.objects.create(author=self.asha, text="one")
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        with CaptureQueriesContext(connection) as one:
            self.client.get(reverse("posts:feed"))
        for i in range(6):
            Post.objects.create(author=self.asha, text=str(i))
        with CaptureQueriesContext(connection) as many:
            self.client.get(reverse("posts:feed"))
        self.assertEqual(len(one), len(many))


class LikeAndCommentTests(VibelyTestCase):
    def setUp(self):
        super().setUp()
        self.post = Post.objects.create(author=self.ravi, text="hi")
        self.client.force_login(self.asha)

    def like(self, action="like", **extra):
        return self.client.post(reverse("posts:like", args=[self.post.pk]), {"action": action}, **extra)

    def test_like_unlike_counts(self):
        ajax = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}
        self.assertEqual(self.like(**ajax).json(), {"liked": True, "count": 1})
        self.assertEqual(self.like(**ajax).json(), {"liked": True, "count": 1})
        self.assertEqual(Notification.objects.count(), 1)
        self.assertEqual(self.like("unlike", **ajax).json(), {"liked": False, "count": 0})
        self.assertEqual(Notification.objects.count(), 0)

    def test_like_works_without_javascript_and_stays_on_site(self):
        url = reverse("posts:like", args=[self.post.pk])
        response = self.client.post(url, {"action": "like", "next": "https://evil.example/"})
        self.assertTrue(response.url.startswith(self.post.get_absolute_url()))
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self.like("bogus").status_code, 400)

    def test_duplicate_like_blocked_by_database(self):
        Like.objects.create(user=self.asha, post=self.post)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Like.objects.create(user=self.asha, post=self.post)

    def test_counts_are_not_multiplied_by_joins(self):
        Like.objects.create(user=self.asha, post=self.post)
        Like.objects.create(user=self.meera, post=self.post)
        for i in range(3):
            Comment.objects.create(post=self.post, author=self.asha, text=str(i))
        post = Post.objects.for_viewer(self.asha).get(pk=self.post.pk)
        self.assertEqual((post.like_count, post.comment_count, post.liked), (2, 3, True))

    def test_comment_add_and_permissions_to_delete(self):
        self.client.post(self.post.get_absolute_url(), {"text": "nice"})
        comment = Comment.objects.get()
        self.assertEqual(Notification.objects.get().comment, comment)
        url = reverse("posts:delete_comment", args=[comment.pk])

        self.client.force_login(self.meera)  # neither writer nor post owner
        self.assertEqual(self.client.post(url).status_code, 403)
        self.client.force_login(self.asha)
        self.assertEqual(self.client.get(url).status_code, 405)
        self.client.post(url)
        self.assertFalse(Comment.objects.exists())
        self.assertFalse(Notification.objects.exists())

    def test_post_owner_can_remove_a_comment(self):
        comment = Comment.objects.create(post=self.post, author=self.asha, text="x")
        self.client.force_login(self.ravi)
        self.client.post(reverse("posts:delete_comment", args=[comment.pk]))
        self.assertFalse(Comment.objects.exists())

    def test_blank_and_long_comments_rejected(self):
        for text in ("   ", "x" * 301):
            self.assertEqual(self.client.post(self.post.get_absolute_url(), {"text": text}).status_code, 200)
        self.assertFalse(Comment.objects.exists())
