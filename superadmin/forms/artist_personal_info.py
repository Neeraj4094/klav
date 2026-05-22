from django import forms
from superadmin.models import Artist, PersonalDetails
from klav_music import settings

ARTIST_UUID = settings.ARTIST_UUID  # or wherever you import it from


class ArtistPersonalInfoForm(forms.ModelForm):

    details = forms.CharField(
        required=True,
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 20,
            "placeholder": "Enter details"
        })
    )

    class Meta:
        model = PersonalDetails
        fields = ["details"]  # artist removed from form fields

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Auto-assign the artist before saving
        self.artist_instance = Artist.objects.filter(uuid=ARTIST_UUID).first()

    def save(self, commit=True):
        instance = super().save(commit=False)
        if not instance.artist_id:
            instance.artist = self.artist_instance
        if commit:
            instance.save()
        return instance