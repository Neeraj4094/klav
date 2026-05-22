from django.db import models
import uuid

# Create your models here.
class AdminSettings(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    meta_key = models.CharField(max_length=255)
    meta_value = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'account_settings'

class Artist(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    name = models.CharField(max_length=255, db_index=True)
    age = models.CharField(max_length=255, db_index=True)
    bio = models.TextField(blank=True)
    avatar = models.ImageField(upload_to="media/artist_avatars/")
    country = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
 
    class Meta:
        indexes = [
            models.Index(fields=["name"]),
        ]
 
    def __str__(self):
        return self.name
 
class Song(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255, db_index=True)
    artist = models.ForeignKey(Artist, on_delete=models.CASCADE, related_name='songs')
    album = models.CharField(max_length=255, blank=True, null=True)
    release_date = models.DateField(blank=True, null=True)
    file = models.FileField(null=True, blank=True)
    streaming_links = models.JSONField(blank=True, null=True)
    image = models.ImageField(upload_to="media/song_images/")
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["title"]),
            models.Index(fields=["release_date"]),
        ]

    def __str__(self):
        return self.title

class Lyrics(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False)
    song = models.ForeignKey(Song, on_delete=models.CASCADE, related_name='lyrics', db_index=True)
    content = models.TextField()
    language = models.CharField(max_length=10)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("song", "language")
        indexes = [
            models.Index(fields=["language"]),
            models.Index(fields=["song"]),
        ]

        def __str__(self):
            return f"Lyrics for {self.song.title} ({self.language})"


class ArtistShows(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False)
    artist = models.ForeignKey(Artist, on_delete=models.CASCADE, related_name='tour_status', db_index=True)
    venue = models.CharField(max_length=255, blank=True, null=True)
    city = models.CharField(max_length=255, blank=True, null=True)
    country = models.CharField(max_length=255, blank=True, null=True)
    event_date = models.DateField(blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    ticket_url = models.URLField(blank=True, null=True)
    current_status = models.CharField(max_length=50, default="day_off")
    image = models.ImageField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-event_date"]
        indexes = [
            models.Index(fields=["current_status"]),
            models.Index(fields=["event_date"]),
            models.Index(fields=["artist"]),
        ]

    def __str__(self):
        return f"{self.artist.name} - {self.current_status}"
    
class ArtistLink(models.Model):

    uuid = models.UUIDField(default=uuid.uuid4, editable=False)
    artist = models.ForeignKey(Artist, on_delete=models.CASCADE, related_name='links', db_index=True)
    platform = models.CharField(max_length=255, null=True, blank=True)
    url = models.URLField()
    label = models.CharField(max_length=255, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['artist']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.artist.name} - {self.platform}"
    
class ArtistMerch(models.Model):

    uuid = models.UUIDField(default=uuid.uuid4, editable=False)
    artist = models.ForeignKey(Artist, on_delete=models.CASCADE, related_name='merch', db_index=True)
    title = models.CharField(max_length=255, help_text="Example: Official Merch Store")
    url = models.URLField()
    description = models.TextField(blank=True, null=True)
    image = models.ImageField(upload_to="media/artist_merch/")
    price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    in_stock = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['artist']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.artist.name} - {self.title}"

class Giveaways(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False)
    artist = models.ForeignKey(Artist, on_delete=models.CASCADE, related_name="giveaway", db_index=True)
    title = models.CharField(max_length=255)
    description = models.TextField()
    image = models.ImageField(upload_to="media/giveaways/")
    url = models.URLField()
    expiry_date = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title

class Video(models.Model):
    VIDEO_TYPE_CHOICES = [
        ("url", "URL"),
        ("file", "File"),
    ]
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    artist = models.ForeignKey(Artist, on_delete=models.CASCADE, related_name="videos", db_index=True)
    title = models.CharField(max_length=255)
    thumbnail = models.ImageField(upload_to="video/")
    video_type = models.CharField(max_length=10, choices=VIDEO_TYPE_CHOICES, default="url")
    url = models.URLField(blank=True, null=True)
    video_file = models.FileField(upload_to="videos/", blank=True, null=True)
    duration = models.DurationField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.artist} - {self.title}"
    
class PersonalDetails(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    artist = models.ForeignKey(Artist, on_delete=models.CASCADE, related_name="personal_details", db_index=True)
    details = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Personal Details for {self.artist.name}"