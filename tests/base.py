import shutil
import tempfile
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image

from accounts.models import User

PASSWORD = "Str0ng-Orbit-pass!"


def image_file(name="photo.png", fmt="PNG", size=(20, 20)):
    buffer = BytesIO()
    Image.new("RGB", size, "purple").save(buffer, format=fmt)
    return SimpleUploadedFile(name, buffer.getvalue(), content_type=f"image/{fmt.lower()}")


class VibelyTestCase(TestCase):
    """Two or three members and an isolated, temporary media folder."""

    @classmethod
    def setUpClass(cls):
        cls.media = tempfile.mkdtemp()
        cls._override = override_settings(
            MEDIA_ROOT=cls.media,
            PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
        )
        cls._override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._override.disable()
        shutil.rmtree(cls.media, ignore_errors=True)

    def setUp(self):
        self.asha = User.objects.create_user("asha", "asha@example.com", PASSWORD)
        self.ravi = User.objects.create_user("ravi", "ravi@example.com", PASSWORD)
        self.meera = User.objects.create_user("meera", "meera@example.com", PASSWORD)
