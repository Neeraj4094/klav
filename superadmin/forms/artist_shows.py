from django import forms
from django.core.exceptions import ValidationError
from superadmin.models import ArtistShows, Artist
from django.utils import timezone


class ArtistShowsCreationForm(forms.ModelForm):

    artist = forms.ModelChoiceField(
        queryset=Artist.objects.all(),
        required=True,
        widget=forms.Select(attrs={"class": "form-control"})
    )

    venue = forms.CharField(
        max_length=255,
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Enter venue name"
        })
    )

    city = forms.CharField(
        max_length=255,
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Enter city"
        })
    )

    country = forms.CharField(
        max_length=255,
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Enter country"
        })
    )

    event_date = forms.DateField(
        required=True,
        widget=forms.DateInput(attrs={
            "class": "form-control",
            "type": "date",
            "min": timezone.now().date().isoformat()
        })
    )

    description = forms.CharField(
        required=True,
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 4,
            "placeholder": "Event description"
        })
    )

    ticket_url = forms.URLField(
        required=True,
        widget=forms.URLInput(attrs={
            "class": "form-control",
            "placeholder": "https://tickets.example.com"
        })
    )

    image = forms.ImageField(
        required=True,
        widget=forms.ClearableFileInput(attrs={
            "class": "form-control"
        })
    )

    STATUS_CHOICES = [
        ("touring", "Touring"),
        ("day_off", "Day Off"),
        ("cancelled", "Cancelled"),
    ]

    current_status = forms.ChoiceField(
        choices=STATUS_CHOICES,
        widget=forms.Select(attrs={"class": "form-control"})
    )

    class Meta:
        model = ArtistShows
        fields = [
            "artist",
            "venue",
            "city",
            "country",
            "event_date",
            "description",
            "ticket_url",
            "current_status",
            "image",
        ]

    # ----------------------------
    # FIELD VALIDATIONS
    # ----------------------------

    def clean_event_date(self):
        event_date = self.cleaned_data.get("event_date")

        if not event_date:
            raise ValidationError("Event date is required.")

        return event_date


    def clean_ticket_url(self):
        ticket_url = self.cleaned_data.get("ticket_url")

        if ticket_url and not ticket_url.startswith(("http://", "https://")):
            raise ValidationError("Ticket URL must start with http:// or https://")

        return ticket_url


    # ----------------------------
    # FORM LEVEL VALIDATION
    # ----------------------------

    def clean(self):
        cleaned_data = super().clean()

        artist = cleaned_data.get("artist")
        event_date = cleaned_data.get("event_date")

        if not artist or not event_date:
            return cleaned_data

        # If editing, check if date or artist changed
        if self.instance.pk:
            if (
                self.instance.artist == artist
                and self.instance.event_date == event_date
            ):
                # No change → skip validation
                return cleaned_data

        # Check duplicate concert
        exists = ArtistShows.objects.filter(
            artist=artist,
            event_date=event_date
        ).exclude(pk=self.instance.pk).exists()

        if exists:
            raise ValidationError(
                f"{artist.name} already has a concert scheduled on {event_date}."
            )

        return cleaned_data

    def clean_image(self):
        image = self.cleaned_data.get("image")

        # keep old image on edit
        if not image and self.instance.pk:
            return self.instance.image

        return image