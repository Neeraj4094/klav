from rest_framework import serializers
from django.utils import timezone
from superadmin.models import ArtistMerch, ArtistShows, Giveaways, Lyrics, Song, Artist, ArtistLink, Video

class ArtistSerializer(serializers.ModelSerializer):
    avatar = serializers.SerializerMethodField()

    class Meta:
        model = Artist
        fields = ['uuid', 'name', 'age', 'bio', 'avatar', 'country']

    def get_avatar(self,obj):
        if obj.avatar:
            request = self.context.get('request')
            return request.build_absolute_uri(obj.avatar.url) if request else obj.avatar.url
        return None

# class SongDetailSerializer(serializers.ModelSerializer):
#     # artist_name = serializers.SerializerMethodField()
#     artist = ArtistSerializer(read_only=True)
#     lyrics = serializers.SerializerMethodField()
#     image = serializers.SerializerMethodField()

#     class Meta:
#         model = Song
#         fields = [
#             'uuid',
#             'title',
#             'artist',
#             # 'artist_name',
#             'album',
#             'release_date',
#             'streaming_links',
#             'image',
#             'lyrics',
#             'description',
#             'file'
#         ]

#     def get_image(self, obj):
#         if obj.image:
#             request = self.context.get('request')
#             return request.build_absolute_uri(obj.image.url) if request else obj.image.url
#         return None

#     def get_lyrics(self, obj):
#         lyric = Lyrics.objects.filter(song=obj).first()

#         if not lyric:
#             return None

#         return {
#             "uuid": lyric.uuid,
#             "language": lyric.language,
#             "content": lyric.content
#         }
        

class SongSerializer(serializers.ModelSerializer):
    artist = ArtistSerializer(read_only=True)
    lyrics = serializers.SerializerMethodField()
    image = serializers.SerializerMethodField()

    class Meta:
        model = Song
        fields = [
            'uuid',
            'title',
            'artist',
            'album',
            'release_date',
            'streaming_links',
            'image',
            'lyrics',
            'description',
            'file'
        ]

    def get_image(self, obj):
        if obj.image:
            request = self.context.get('request')
            return request.build_absolute_uri(obj.image.url) if request else obj.image.url
        return None

    def get_lyrics(self, obj):
        lyric = Lyrics.objects.filter(song=obj).first()

        if not lyric:
            return {}

        return {
            "uuid": lyric.uuid,
            "language": lyric.language,
            "content": lyric.content
        }
    
class LyricsSerializer(serializers.ModelSerializer):
    song_title = serializers.SerializerMethodField()
    song = SongSerializer(read_only=True)

    class Meta:
        model = Lyrics
        fields = [
            'uuid',
            'song',
            'song_title',
            'content',
            'language'
        ]

    def get_song_title(self, obj):
        return obj.song.title if obj.song else None
    
class ArtistShowsSerializer(serializers.ModelSerializer):
    # artist_name = serializers.SerializerMethodField()
    artist = ArtistSerializer(read_only=True)

    class Meta:
        model = ArtistShows
        fields = [
            'uuid',
            'artist',
            # 'artist_name',
            'venue',
            'city',
            'country',
            'event_date',
            'ticket_url',
            'description',
            'image'
        ]
    
class ArtistLinkSerializer(serializers.ModelSerializer):
    # artist_name = serializers.SerializerMethodField()
    artist = ArtistSerializer(read_only=True)

    class Meta:
        model = ArtistLink
        fields = [
            'uuid',
            # 'artist_name',
            'artist',
            'platform',
            'url',
            'label',
        ]

    # def get_artist_name(self, obj):
    #     return obj.artist.name if obj.artist else None

class ArtistMerchSerializer(serializers.ModelSerializer):
    artist = ArtistSerializer(read_only=True)

    class Meta:
        model = ArtistMerch
        fields = [
            'uuid',
            # 'artist_name',
            'artist',
            'title',
            'url',
            'description',
            'image',
            'price',
            'in_stock',
        ]

    def get_artist_name(self, obj):
        return obj.artist.name if obj.artist else None

class GiveawaySerializer(serializers.ModelSerializer):
    # artist_name = serializers.SerializerMethodField()
    artist = ArtistSerializer(read_only=True)
    format_expiry_date = serializers.SerializerMethodField()

    class Meta:
        model = Giveaways
        fields = [
            'uuid',
            # 'artist_name',
            'artist',
            'title',
            'url',
            'description',
            'image',
            'expiry_date',
            'format_expiry_date',
        ]

    def get_artist_name(self, obj):
        return obj.artist.name if obj.artist else None

    def get_format_expiry_date(self, obj):
        if not obj.expiry_date:
            return None

        now = timezone.now()

        # If already expired
        if obj.expiry_date < now:
            return "Expired"

        diff = obj.expiry_date - now

        days = diff.days
        hours = diff.seconds // 3600

        if days > 0:
            return f"{days} day{'s' if days > 1 else ''}"

        if hours > 0:
            return f"{hours} hour{'s' if hours > 1 else ''}"

        minutes = diff.seconds // 60
        return f"{minutes} min{'s' if minutes > 1 else ''}"

class VideoSerializer(serializers.ModelSerializer):
    # artist_name = serializers.SerializerMethodField()
    artist = ArtistSerializer(read_only=True)
    url = serializers.SerializerMethodField()
    
    class Meta:
        model = Video
        fields = [
            'uuid',
            # 'artist_name',
            'artist',
            'title',
            'thumbnail',
            'url',
            'duration',
        ]

    def get_url(self, obj):
        request = self.context.get("request")

        # If type is URL and url exists
        if obj.video_type == "url" and obj.url:
            return obj.url

        # If type is file and file exists
        if obj.video_type == "file" and obj.video_file:
            file_url = obj.video_file.url
            return request.build_absolute_uri(file_url) if request else file_url

        return None