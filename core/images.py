"""Image validation, clean-up and storage helpers shared by the apps."""
import uuid
from io import BytesIO

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db import transaction
from PIL import Image, ImageOps

FORMATS = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp", "GIF": "gif"}


def validate_image(upload):
    """Reject files that are too big, not a real image, or an unsupported type."""
    limit = settings.MAX_IMAGE_UPLOAD_MB
    if upload.size > limit * 1024 * 1024:
        raise ValidationError(f"Image must be {limit} MB or smaller.")
    try:
        upload.seek(0)
        with Image.open(upload) as image:
            fmt, (width, height) = image.format, image.size
            if fmt not in FORMATS:
                raise ValidationError("Use a JPG, PNG, WEBP or GIF image.")
            if width * height > settings.MAX_IMAGE_PIXELS:
                raise ValidationError("Image dimensions are too large.")
            image.verify()
    except ValidationError:
        raise
    except Exception as exc:
        raise ValidationError("That file is not a valid image.") from exc
    finally:
        upload.seek(0)


def clean_image(upload):
    """Validate, then re-encode so camera metadata (including GPS) is dropped.

    Returns a new file with a random name. Animated images are kept as they are.
    """
    validate_image(upload)
    with Image.open(upload) as image:
        fmt = image.format
        name = f"{uuid.uuid4().hex}.{FORMATS[fmt]}"
        if getattr(image, "is_animated", False):
            upload.seek(0)
            return ContentFile(upload.read(), name=name)
        try:
            image = ImageOps.exif_transpose(image)
            image.info.pop("exif", None)
            image.info.pop("xmp", None)
            buffer = BytesIO()
            options = {"quality": 90} if fmt in ("JPEG", "WEBP") else {}
            image.save(buffer, format=fmt, **options)
        except Exception as exc:
            raise ValidationError("That image appears to be damaged.") from exc
    return ContentFile(buffer.getvalue(), name=name)


def delete_file(field_file):
    """Delete a stored file once the current transaction has committed."""
    if field_file and field_file.name:
        storage, name = field_file.storage, field_file.name
        transaction.on_commit(lambda: storage.delete(name))
