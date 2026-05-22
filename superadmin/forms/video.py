from django import forms
from django.core.exceptions import ValidationError
from superadmin.models import Video, Artist
from datetime import timedelta


class VideoForm(forms.ModelForm):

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
            "placeholder": "Enter video title"
        })
    )

    thumbnail = forms.ImageField(
        required=False,
        widget=forms.FileInput(attrs={"class": "form-control"})
    )

    # ✅ video_type as radio buttons
    video_type = forms.ChoiceField(
        choices=Video.VIDEO_TYPE_CHOICES,
        required=True,
        initial="url",
        widget=forms.RadioSelect(attrs={"class": "form-check-input"})
    )

    url = forms.URLField(
        required=False,
        widget=forms.URLInput(attrs={
            "class": "form-control",
            "id": "id_url",
            "placeholder": "https://..."
        })
    )

    video_file = forms.FileField(
        required=False,
        widget=forms.FileInput(attrs={
            "class": "form-control",
            "id": "id_video_file"
        })
    )

    duration = forms.CharField(
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "HH:MM:SS (e.g. 00:03:45)"
        })
    )

    class Meta:
        model = Video
        fields = [
            "artist",
            "title",
            "thumbnail",
            "video_type",
            "url",
            "video_file",
            "duration",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance and self.instance.pk:
            # ✅ Edit: set initial based on saved data
            if self.instance.video_file:
                self.fields["video_type"].initial = "file"
                self.initial["video_type"] = "file"
            else:
                self.fields["video_type"].initial = "url"
                self.initial["video_type"] = "url"
        else:
            # ✅ Create: default to url
            self.fields["video_type"].initial = "url"
            self.initial["video_type"] = "url"

    # ----------------------------
    # VALIDATIONS
    # ----------------------------

    def clean(self):
        cleaned_data = super().clean()
        video_type = cleaned_data.get("video_type")
        url = cleaned_data.get("url")
        video_file = cleaned_data.get("video_file")

        # ✅ On edit, fall back to existing saved values if not re-submitted
        if self.instance.pk:
            if not url:
                url = self.instance.url
            if not video_file:
                video_file = self.instance.video_file

        if video_type == "url" and not url:
            self.add_error("url", "Please provide a video URL.")

        if video_type == "file" and not video_file:
            self.add_error("video_file", "Please upload a video file.")

        return cleaned_data

    def clean_url(self):
        url = self.cleaned_data.get("url")

        if url and not url.startswith(("http://", "https://")):
            raise ValidationError("URL must start with http:// or https://")

        return url

    def clean_duration(self):
        duration = self.cleaned_data.get("duration")

        try:
            h, m, s = map(int, duration.split(":"))
            return timedelta(hours=h, minutes=m, seconds=s)
        except Exception:
            raise ValidationError("Invalid duration format. Use HH:MM:SS")

    def clean_thumbnail(self):
        thumbnail = self.cleaned_data.get("thumbnail")

        if not thumbnail and self.instance.pk:
            return self.instance.thumbnail

        return thumbnail
    
    def clean_video_file(self):
        video_file = self.cleaned_data.get("video_file")

        if not video_file and self.instance and self.instance.video_file:
            return self.instance.video_file  # keep old video file
        return video_file
