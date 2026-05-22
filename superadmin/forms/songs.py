from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from superadmin.models import Song, Artist
from django.core.files.uploadedfile import UploadedFile
from datetime import date

class SongsCreationForm(forms.ModelForm):
    allowed_types = [
        "audio/mpeg",   # mp3
        "audio/wav",
        "audio/x-wav",
        "audio/flac"
    ]
        
    title = forms.CharField(
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Enter song title"
        })
    )

    artist = forms.ModelChoiceField(
        queryset=Artist.objects.all(),
        required=False,
        widget=forms.Select(attrs={
            "class": "form-control"
        })
    )

    album = forms.CharField(
        required=False,
        max_length=255,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Enter album name"
        })
    )

    file = forms.FileField(
        required=False,
        widget=forms.FileInput(attrs={
            "class": "form-control"
        })
    )

    release_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            "class": "form-control",
            "type": "date",
            "min": date.today().isoformat()
        })
    )

    streaming_links = forms.CharField(
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 3,
            "placeholder": "Enter one streaming link per line"
        }),
        help_text="Add multiple links by pressing Enter. Example: Spotify, YouTube, Apple Music links.",
        required=False
    )

    image = forms.ImageField(
        required=False,
        widget=forms.FileInput(attrs={
            "class": "form-control"
        })
    )

    description = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 4,
            "placeholder": "Enter song description"
        })
    )

    class Meta:
        model = Song
        fields = [
            "title",
            "artist",
            "album",
            "release_date",
            "streaming_links",
            "image",
            'file',
            "description"
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        first_artist = Artist.objects.first()
        if first_artist:
            self.fields['artist'].initial = first_artist.pk

        if self.instance and self.instance.streaming_links:
            self.initial["streaming_links"] = "\n".join(self.instance.streaming_links)
        else:
            self.initial["streaming_links"] = ""
            
    def clean_streaming_links(self):
        links = self.cleaned_data.get("streaming_links")

        if links:
            links = [link.strip() for link in links.split("\n") if link.strip()]
            return links
        else:
            return []
    
    def clean_file(self):
        file = self.cleaned_data.get("file")

        if not file and self.instance and self.instance.file:
            return self.instance.file  # keep old file

        return file


    def clean_image(self):
        image = self.cleaned_data.get("image")

        if not image and self.instance and self.instance.image:
            return self.instance.image  # keep old image

        return image
    
    # def clean_title(self):
    #     title = self.cleaned_data.get("title")

    #     if len(title.strip()) < 2:
    #         raise ValidationError("Song title must be at least 2 characters long.")

    #     return title.strip()


    # def clean_release_date(self):
    #     release_date = self.cleaned_data.get("release_date")

    #     if release_date and release_date > timezone.now().date():
    #         raise ValidationError("Release date cannot be in the future.")

    #     return release_date


    # def clean_image(self):
    #     image = self.cleaned_data.get("image")

    #     if image:

    #         # Only validate if a new file is uploaded
    #         if isinstance(image, UploadedFile):

    #             if image.size > 2 * 1024 * 1024:
    #                 raise ValidationError("Image size must be less than 2MB.")

    #             allowed_types = ["image/jpeg", "image/png", "image/jpg"]

    #             if image.content_type not in allowed_types:
    #                 raise ValidationError("Only JPG, JPEG, and PNG images are allowed.")

    #     return image
    


    # ----------------------------
    # FORM LEVEL VALIDATION
    # ----------------------------

    # def clean(self):
    #     cleaned_data = super().clean()

    #     title = cleaned_data.get("title")
    #     artist = cleaned_data.get("artist")

    #     if title and artist:

    #         queryset = Song.objects.filter(title__iexact=title, artist=artist)

    #         if self.instance.pk:
    #             queryset = queryset.exclude(pk=self.instance.pk)

    #         if queryset.exists():
    #             raise ValidationError(
    #                 "A song with this title already exists for this artist."
    #             )

    #     return cleaned_data

    # def clean_file(self):
    #     file = self.cleaned_data.get("file")

    #     if file:
    #         if isinstance(file, UploadedFile):
    #         # Check file size (optional)
    #             if file.size > 10 * 1024 * 1024:  # 10MB
    #                 raise ValidationError("Audio file must be less than 10MB.")

    #             # Check MIME type
    #             allowed_types = ["audio/mpeg"]  # MP3
    #             if file.content_type not in allowed_types:
    #                 raise ValidationError("Only MP3 files are allowed.")

    #             # Extra safety: check extension
    #             if not file.name.lower().endswith(".mp3"):
    #                 raise ValidationError("File must have .mp3 extension.")

    #     return file