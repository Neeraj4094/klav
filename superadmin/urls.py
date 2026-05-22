from django.urls import path

from superadmin.views import artist_links, artist_merch, artist_shows, auth, giveaways, lyrics, personal_info, songs, users, artists, video

urlpatterns = [
    # Dashboard
    path("dashboard", auth.admin_dashboard, name="admin-dashboard"),
    
    # Users
    path("users", users.index, name="admin-users"),
    path("users/list", users.UsersListView.as_view(), name="admin-users-list"),
    path("users/<uuid:uuid>", users.view, name="admin-users-view"),
    path("users/status/<uuid:uuid>", users.status, name="admin-users-status"),

    # Artists
    path("artists", artists.index, name="admin-artists"),
    path("artists/list", artists.ArtistsListView.as_view(), name="admin-artists-list"),
    path("artists/<uuid:uuid>", artists.view, name="admin-artists-view"),

    # Songs
    path("songs", songs.index, name="admin-songs"),
    path("songs/list", songs.SongsListView.as_view(), name="admin-songs-list"),
    path("songs/<uuid:uuid>", songs.view, name="admin-songs-view"),
    path("songs/create", songs.create, name="admin-songs-create"),
    path("songs/<uuid:uuid>/edit", songs.edit, name="admin-songs-edit"),
    path("songs/<uuid:uuid>/delete", songs.delete, name="admin-songs-delete"),

    # Lyrics
    path("lyrics", lyrics.index, name="admin-lyrics"),
    path("lyrics/list", lyrics.LyricsListView.as_view(), name="admin-lyrics-list"),
    path("lyrics/create", lyrics.create, name="admin-lyrics-create"),
    path("lyrics/<uuid:uuid>", lyrics.view, name="admin-lyrics-view"),
    path("lyrics/<uuid:uuid>/edit", lyrics.edit, name="admin-lyrics-edit"),
    path("lyrics/<uuid:uuid>/delete", lyrics.delete, name="admin-lyrics-delete"),

    # Artist Shows
    path("artist-shows", artist_shows.index, name="admin-artist_shows"),
    path('artist-shows/list', artist_shows.ArtistShowsListView.as_view(), name="admin-artist_shows-list"),
    path('artist-shows/create', artist_shows.create, name="admin-artist_shows-create"),
    path('artist-shows/<uuid:uuid>', artist_shows.view, name="admin-artist_shows-view"),
    path('artist-shows/<uuid:uuid>/edit', artist_shows.edit, name="admin-artist_shows-edit"),
    path('artist-shows/<uuid:uuid>/delete', artist_shows.delete, name="admin-artist_shows-delete"),

    # Artist Links
    path('artist-links', artist_links.index, name='admin-artist_links'),
    path('artist-links/list', artist_links.ArtistLinkListView.as_view(), name="admin-artist_links-list"),
    path('artist-links/create', artist_links.create, name="admin-artist_links-create"),
    path('artist-links/<uuid:uuid>', artist_links.view, name="admin-artist_links-view"),
    path('artist-links/<uuid:uuid>/edit', artist_links.edit, name="admin-artist_links-edit"),
    path('artist-links/<uuid:uuid>/delete', artist_links.delete, name="admin-artist_links-delete"),

    # Artist Merch
    path('artist-merch', artist_merch.index, name='admin-artist_merch'),
    path('artist-merch/list', artist_merch.ArtistMerchListView.as_view(), name="admin-artist_merch-list"),
    path('artist-merch/create', artist_merch.create, name="admin-artist_merch-create"),
    path('artist-merch/<uuid:uuid>', artist_merch.view, name="admin-artist_merch-view"),
    path('artist-merch/<uuid:uuid>/edit', artist_merch.edit, name="admin-artist_merch-edit"),
    path('artist-merch/<uuid:uuid>/delete', artist_merch.delete, name="admin-artist_merch-delete"),

    # Giveaway
    path('giveaway', giveaways.index, name='admin-giveaway'),
    path('giveaway/list', giveaways.GiveawayListView.as_view(), name="admin-giveaway-list"),
    path('giveaway/create', giveaways.create, name="admin-giveaway-create"),
    path('giveaway/<uuid:uuid>', giveaways.view, name="admin-giveaway-view"),
    path('giveaway/<uuid:uuid>/edit', giveaways.edit, name="admin-giveaway-edit"),
    path('giveaway/<uuid:uuid>/delete', giveaways.delete, name="admin-giveaway-delete"),

    # Video
    path('video', video.index, name='admin-video'),
    path('video/list', video.VideoListView.as_view(), name="admin-video-list"),
    path('video/create', video.create, name="admin-video-create"),
    path('video/<uuid:uuid>', video.view, name="admin-video-view"),
    path('video/<uuid:uuid>/edit', video.edit, name="admin-video-edit"),
    path('video/<uuid:uuid>/delete', video.delete, name="admin-video-delete"),

    # Artist Personal Info
    # path('artist-personal-info', personal_info.index, name='admin-artist-personal-info'),
    # path('artist-personal-info/list', personal_info.PersonalDetailsListView.as_view(), name='admin-artist-personal-info-list'),
    path('artist-personal-info/create', personal_info.create, name='admin-artist-personal-info-create'),
    path('artist-personal-info/<uuid:uuid>/edit', personal_info.edit, name='admin-artist-personal-info-edit'),
    path('artist-personal-info/manage', personal_info.edit_artist_details, name='admin-artist-personal-info-manage'),
    # path('artist-personal-info/<uuid:uuid>', personal_info.view, name='admin-artist-personal-info-view'),
    # path('artist-personal-info/<uuid:uuid>/delete', personal_info.delete, name='admin-artist-personal-info-delete'),
]