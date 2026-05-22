from django.contrib import admin

# Register your models here.
from .models import Artist, ArtistLink, ArtistMerch, ArtistShows, Giveaways, Lyrics, Song, Video

@admin.register(Artist)
class ArtistAdmin(admin.ModelAdmin):
    list_display = ('name', 'age', 'country', 'created_at')
    search_fields = ('name', 'age', 'country')
    list_filter = ('country',)

@admin.register(Song)
class SongAdmin(admin.ModelAdmin):
    list_display = ('title', 'artist', 'album', 'release_date', 'created_at')
    search_fields = ('title', 'artist__name', 'album')
    list_filter = ('release_date',)

@admin.register(Lyrics)
class LyricsAdmin(admin.ModelAdmin):
    list_display = ('song', 'language', 'created_at')
    search_fields = ('song__title', 'language')
    list_filter = ('language',)

@admin.register(ArtistShows)
class ArtistShowsAdmin(admin.ModelAdmin):
    list_display = ('artist', 'event_date', 'created_at')
    search_fields = ('artist__name',)
    list_filter = ('event_date',)

@admin.register(ArtistLink)
class ArtistLinkAdmin(admin.ModelAdmin):
    list_display = ('artist', 'url', 'created_at')
    search_fields = ('url',)
    list_filter = ('artist',)

@admin.register(ArtistMerch)
class ArtistMerchAdmin(admin.ModelAdmin):
    list_display = ('artist', 'title', 'url', 'created_at')
    search_fields = ('title',)
    list_filter = ('artist',)

@admin.register(Giveaways)
class GiveawayAdmin(admin.ModelAdmin):
    list_display = ('artist', 'title', 'expiry_date')
    search_fields = ('artist', 'title')
    list_filter = ('artist',)

@admin.register(Video)
class GiveawayAdmin(admin.ModelAdmin):
    list_display = ('artist', 'title', 'duration')
    search_fields = ('artist', 'title')
    list_filter = ('artist',)