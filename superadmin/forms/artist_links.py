from django import forms
from django.core.exceptions import ValidationError
from superadmin.models import ArtistLink, Artist


class ArtistLinkForm(forms.ModelForm):

    artist = forms.ModelChoiceField(
        queryset=Artist.objects.all(),
        required=False,
        widget=forms.Select(attrs={"class": "form-control"})
    )

    platform = forms.CharField(
        max_length=255,
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Platform (e.g. Spotify, Instagram)"
        })
    )

    url = forms.URLField(
        required=False,
        widget=forms.URLInput(attrs={
            "class": "form-control",
            "placeholder": "https://example.com"
        })
    )

    label = forms.CharField(
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Label"
        })
    )

    class Meta:
        model = ArtistLink
        fields = ["artist", "platform", "url", "label"]

    # ----------------------------
    # VALIDATIONS
    # ----------------------------

    def clean_url(self):
        url = self.cleaned_data.get("url")

        if url and not url.startswith(("http://", "https://")):
            raise ValidationError("URL must start with http:// or https://")

        return url

    def clean(self):
        cleaned_data = super().clean()

        artist = cleaned_data.get("artist")
        platform = cleaned_data.get("platform")
        url = cleaned_data.get("url")

        if not artist or not platform:
            return cleaned_data

        platform = platform.strip().lower()

        if url:
            exists = ArtistLink.objects.filter(
                artist=artist,
                url=url
            ).exclude(pk=self.instance.pk).exists()

            if exists:
                raise ValidationError(
                    f"This URL is already linked to {artist.name}."
                )

        return cleaned_data