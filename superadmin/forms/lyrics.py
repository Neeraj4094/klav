from django import forms
from django.core.exceptions import ValidationError
from superadmin.models import Lyrics, Song


class LyricsCreationForm(forms.ModelForm):

    song = forms.ModelChoiceField(
        queryset=Song.objects.all(),
        required=True,
        widget=forms.Select(attrs={
            "class": "form-control"
        })
    )

    language = forms.CharField(
        max_length=10,
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Enter language (ex: en, fr, es)"
        })
    )

    content = forms.CharField(
        required=True,
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 10,
            "placeholder": "Enter lyrics here..."
        })
    )

    class Meta:
        model = Lyrics
        fields = ["song", "language", "content"]


    # ----------------------------
    # FIELD VALIDATIONS
    # ----------------------------

    def clean_language(self):
        language = self.cleaned_data.get("language")

        if not language:
            return language

        language = language.strip().lower()

        if len(language) < 2:
            raise ValidationError("Language code must be at least 2 characters.")

        return language


    def clean_content(self):
        content = self.cleaned_data.get("content")

        if content and len(content.strip()) < 10:
            raise ValidationError("Lyrics content must be at least 10 characters.")

        return content.strip()


    # ----------------------------
    # FORM LEVEL VALIDATION
    # ----------------------------

    def clean(self):
        cleaned_data = super().clean()

        song = cleaned_data.get("song")
        language = cleaned_data.get("language")

        if song and language:

            queryset = Lyrics.objects.filter(
                song=song,
                language__iexact=language
            )

            if self.instance.pk:
                queryset = queryset.exclude(pk=self.instance.pk)

            if queryset.exists():
                raise ValidationError(
                    f"Lyrics for '{song.title}' already exist in '{language.upper()}' language."
                )

        return cleaned_data