from django import forms
from django.core.files.uploadedfile import UploadedFile

from core.images import clean_image, delete_file

from .models import Comment, Post


class PostForm(forms.ModelForm):
    image = forms.ImageField(
        required=False,
        widget=forms.FileInput(
            attrs={"accept": "image/jpeg,image/png,image/webp,image/gif", "class": "visually-hidden"}
        ),
    )
    remove_image = forms.BooleanField(
        required=False,
        label="Remove current image",
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )

    class Meta:
        model = Post
        fields = ("text", "image")
        widgets = {
            "text": forms.Textarea(
                attrs={
                    "class": "form-control composer-text",
                    "rows": 3,
                    "maxlength": 1000,
                    "data-counter": "1000",
                    "placeholder": "What's happening in your world?",
                    "aria-label": "Post text",
                }
            )
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._old_image = self.instance.image if self.instance.image else None

    def clean_image(self):
        upload = self.cleaned_data.get("image")
        if isinstance(upload, UploadedFile):
            return clean_image(upload)
        return upload

    def clean(self):
        cleaned = super().clean()
        new_upload = "image" in self.changed_data
        removing = cleaned.get("remove_image") and not new_upload
        has_image = bool(cleaned.get("image")) and not removing
        if not cleaned.get("text") and not has_image and "image" not in self.errors:
            raise forms.ValidationError("Write something or add an image.")
        return cleaned

    def save(self, commit=True):
        post = super().save(commit=False)
        if self.cleaned_data.get("remove_image") and "image" not in self.changed_data:
            post.image = ""
        if commit:
            post.save()
            if self._old_image and post.image.name != self._old_image.name:
                delete_file(self._old_image)
        return post


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ("text",)
        widgets = {
            "text": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "maxlength": 300,
                    "placeholder": "Add a comment",
                    "aria-label": "Comment",
                    "autocomplete": "off",
                }
            )
        }
