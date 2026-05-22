from django import forms
from django.core.exceptions import ValidationError
from superadmin.models import ArtistMerch, Artist


class ArtistMerchForm(forms.ModelForm):

    artist = forms.ModelChoiceField(
        queryset=Artist.objects.all(),
        required=True,
        widget=forms.Select(attrs={"class": "form-control"})
    )

    title = forms.CharField(
        max_length=255,
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Enter title"
        })
    )

    url = forms.URLField(
        required=True,
        widget=forms.URLInput(attrs={
            "class": "form-control",
            "placeholder": "https://example.com"
        })
    )

    image = forms.ImageField(
        required=True,  # ✅ important for edit
        widget=forms.ClearableFileInput(attrs={
            "class": "form-control"
        })
    )

    price = forms.DecimalField(
        required=True,
        max_digits=10,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            "class": "form-control",
            "placeholder": "Enter price"
        })
    )

    description = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 4,
            "placeholder": "Enter description"
        })
    )

    in_stock = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={
            "class": "form-check-input"  # ✅ better for checkbox
        })
    )

    class Meta:
        model = ArtistMerch
        fields = [
            "artist",
            "title",
            "url",
            "image",
            "price",
            "description",
            "in_stock"
        ]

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
        title = cleaned_data.get("title")

        if not artist or not title:
            return cleaned_data

        # Prevent duplicate merch title per artist
        exists = ArtistMerch.objects.filter(
            artist=artist,
            title__iexact=title
        ).exclude(pk=self.instance.pk).exists()

        if exists:
            raise ValidationError(
                f"{artist.name} already has merch with title '{title}'."
            )

        return cleaned_data

    def clean_image(self):
        image = self.cleaned_data.get("image")

        # If editing and no new image uploaded → keep old image
        if not image and self.instance.pk:
            return self.instance.image

        return image