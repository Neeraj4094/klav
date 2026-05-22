from django import forms
from django.core.exceptions import ValidationError
from superadmin.models import Giveaways, Artist


class GiveawayForm(forms.ModelForm):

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
            "placeholder": "Enter giveaway title"
        })
    )

    description = forms.CharField(
        required=True,
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 4,
            "placeholder": "Enter description"
        })
    )

    image = forms.ImageField(
        required=True,
        widget=forms.ClearableFileInput(attrs={
            "class": "form-control"
        })
    )

    url = forms.URLField(
        required=True,
        widget=forms.URLInput(attrs={
            "class": "form-control",
            "placeholder": "https://example.com"
        })
    )

    expiry_date = forms.DateTimeField(
        required=True,
        widget=forms.DateTimeInput(attrs={
            "class": "form-control",
            "type": "datetime-local"
        })
    )

    class Meta:
        model = Giveaways
        fields = [
            "artist",
            "title",
            "description",
            "image",
            "url",
            "expiry_date"
        ]

    # ----------------------------
    # VALIDATIONS
    # ----------------------------

    def clean_url(self):
        url = self.cleaned_data.get("url")

        if url and not url.startswith(("http://", "https://")):
            raise ValidationError("URL must start with http:// or https://")

        return url

    def clean_expiry_date(self):
        expiry_date = self.cleaned_data.get("expiry_date")

        if expiry_date:
            from django.utils import timezone
            if expiry_date < timezone.now():
                raise ValidationError("Expiry date cannot be in the past.")

        return expiry_date

    def clean_image(self):
        image = self.cleaned_data.get("image")

        # keep old image on edit
        if not image and self.instance.pk:
            return self.instance.image

        return image