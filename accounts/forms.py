from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.files.uploadedfile import UploadedFile

from core.images import clean_image, delete_file

from .models import User


class StyledFormMixin:
    """Add Bootstrap classes and error states to every widget."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            css = "form-check-input" if isinstance(widget, forms.CheckboxInput) else "form-control"
            widget.attrs["class"] = css

    def full_clean(self):
        super().full_clean()
        for name in self.errors:
            if name in self.fields:
                attrs = self.fields[name].widget.attrs
                attrs["class"] = f"{attrs.get('class', '')} is-invalid"
                attrs["aria-invalid"] = "true"


class UniqueEmailMixin:
    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email


class RegisterForm(StyledFormMixin, UniqueEmailMixin, UserCreationForm):
    email = forms.EmailField(widget=forms.EmailInput(attrs={"autocomplete": "email"}))

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")


class LoginForm(StyledFormMixin, AuthenticationForm):
    pass


class ProfileForm(StyledFormMixin, UniqueEmailMixin, forms.ModelForm):
    email = forms.EmailField()
    avatar = forms.ImageField(
        label="Profile picture",
        required=False,
        widget=forms.FileInput(attrs={"accept": "image/jpeg,image/png,image/webp,image/gif"}),
    )
    remove_avatar = forms.BooleanField(label="Remove current picture", required=False)

    class Meta:
        model = User
        fields = ("avatar", "username", "email", "bio")
        widgets = {"bio": forms.Textarea(attrs={"rows": 3, "data-counter": "160", "maxlength": 160})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Remember the stored file; validation replaces instance.avatar.
        self._old_avatar = self.instance.avatar if self.instance.avatar else None

    def clean_username(self):
        username = self.cleaned_data["username"]
        if User.objects.filter(username__iexact=username).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("That username is already taken.")
        return username

    def clean_avatar(self):
        upload = self.cleaned_data.get("avatar")
        if isinstance(upload, UploadedFile):
            return clean_image(upload)
        return upload

    def save(self, commit=True):
        user = super().save(commit=False)
        new_upload = "avatar" in self.changed_data
        if self.cleaned_data.get("remove_avatar") and not new_upload:
            user.avatar = ""
        if commit:
            user.save()
            if self._old_avatar and user.avatar.name != self._old_avatar.name:
                delete_file(self._old_avatar)
        return user
