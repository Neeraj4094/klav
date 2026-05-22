from django.urls import path
from core.api.v1 import views
from core.api.v1.chatbot.views import NLQueryParserView

urlpatterns = [
    path('artists', views.ArtistsListView.as_view(), name="artists-list"),
    path("artist/<uuid:artist_uuid>/songs", views.SongsListView.as_view(), name="songs-list"),
    path('song/<uuid:uuid>/detail', views.SongsListView.as_view(), name="song-details"),
    path('lyrics', views.LyricsListView.as_view(), name="lyrics-list"), # Created just for backup purpose & in future can remove this api
    path('song/<uuid:uuid>/lyrics', views.LyricsListView.as_view(), name="lyrics-detail"),
    path('artist/<uuid:uuid>/shows', views.ArtistShowsListView.as_view(), name="artist-tour-status-list"),
    path('artist/<uuid:uuid>/links', views.ArtistLinksListView.as_view(), name="artist-links-list"),
    path('artist/<uuid:uuid>/merch', views.ArtistMerchListView.as_view(), name="artist-merch-list"),
    path('artist/<uuid:uuid>/giveaway', views.GiveawayListView.as_view(), name="giveaway-list"),
    path('artist/<uuid:uuid>/video', views.VideoListView.as_view(), name="giveaway-list"),

    path("chat/<uuid:room_uuid>", NLQueryParserView.as_view(), name='chat'),
]