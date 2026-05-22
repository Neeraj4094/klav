from __future__ import annotations
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any, Callable, Dict, List, Optional, Tuple
from uuid import UUID
from superadmin.models import (
    Artist,
    Song,
    Lyrics,
    ArtistShows,
    ArtistLink,
    ArtistMerch,
    Giveaways,
    Video,
)
from django.db.models import Q


def _media_url(request, filefield) -> Any:
    if not filefield:
        return None
    try:
        return request.build_absolute_uri(filefield.url)
    except (ValueError, AttributeError):
        return None


def _parse_date(value: Any) -> Optional[date]:
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    try:
        return date.fromisoformat(s)
    except ValueError:
        return None


def _parse_uuid(value: Any) -> Optional[UUID]:
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    try:
        return UUID(s)
    except ValueError:
        return None


def _parse_bool(value: Any) -> Optional[bool]:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    s = str(value).strip().lower()
    if s in ("true", "1", "yes", "y"):
        return True
    if s in ("false", "0", "no", "n"):
        return False
    return None


def _parse_decimal(value: Any) -> Optional[Decimal]:
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    try:
        return Decimal(s)
    except (InvalidOperation, ValueError):
        return None


# ─────────────────────────────────────────────
# All builder functions now return a consistent
# 3-tuple: (data, note, applied)
# ─────────────────────────────────────────────

def list_artists(request, filters: Optional[Dict[str, Any]] = None) -> Tuple[List[dict], str, List[str]]:
    filters = filters or {}
    qs = Artist.objects.all()
    applied: List[str] = []

    if "uuid" in filters:
        v = _parse_uuid(filters.get("uuid"))
        if v:
            qs = qs.filter(uuid=v)
            applied.append("uuid")
    if "name" in filters:
        v = str(filters.get("name", "")).strip()
        if v:
            qs = qs.filter(name__icontains=v)
            applied.append("name")
    if "age" in filters:
        v = str(filters.get("age", "")).strip()
        if v:
            qs = qs.filter(age__icontains=v)
            applied.append("age")
    if "bio" in filters:
        v = str(filters.get("bio", "")).strip()
        if v:
            qs = qs.filter(bio__icontains=v)
            applied.append("bio")
    if "country" in filters:
        v = str(filters.get("country", "")).strip()
        if v:
            qs = qs.filter(country__icontains=v)
            applied.append("country")
    if "created_at" in filters:
        d = _parse_date(filters.get("created_at"))
        if d:
            qs = qs.filter(created_at__date=d)
            applied.append("created_at")
    if "updated_at" in filters:
        d = _parse_date(filters.get("updated_at"))
        if d:
            qs = qs.filter(updated_at__date=d)
            applied.append("updated_at")

    qs = qs.order_by("name")
    data: List[dict] = []
    for artist in qs:
        data.append(
            {
                "uuid": str(artist.uuid),
                "name": artist.name,
                "age": artist.age,
                "bio": artist.bio,
                "avatar": _media_url(request, artist.avatar),
                "country": artist.country,
                "created_at": artist.created_at,
                "updated_at": artist.updated_at,
            }
        )

    note = "Artist.objects.all().order_by('name')"
    if applied:
        note += f" filters={applied}"
    # FIX: return consistent 3-tuple
    return data, note, applied


def list_songs(request, filters: Optional[Dict[str, Any]] = None) -> Tuple[List[dict], str, List[str]]:
    filters = filters or {}
    qs = Song.objects.select_related("artist")
    applied: List[str] = []

    if "uuid" in filters:
        v = _parse_uuid(filters.get("uuid"))
        if v:
            qs = qs.filter(uuid=v)
            applied.append("uuid")
    if "title" in filters:
        v = str(filters.get("title", "")).strip()
        if v:
            qs = qs.filter(title__icontains=v)
            applied.append("title")
    if "album" in filters:
        v = str(filters.get("album", "")).strip()
        if v:
            qs = qs.filter(album__icontains=v)
            applied.append("album")
    if "release_date" in filters:
        d = _parse_date(filters.get("release_date"))
        if d:
            qs = qs.filter(release_date=d)
            applied.append("release_date")
    if "description" in filters:
        v = str(filters.get("description", "")).strip()
        if v:
            qs = qs.filter(description__icontains=v)
            applied.append("description")
    if "artist_uuid" in filters:
        v = _parse_uuid(filters.get("artist_uuid"))
        if v:
            qs = qs.filter(artist__uuid=v)
            applied.append("artist_uuid")
    if "artist_name" in filters:
        v = str(filters.get("artist_name", "")).strip()
        if v:
            qs = qs.filter(artist__name__icontains=v)
            applied.append("artist_name")
    if "created_at" in filters:
        d = _parse_date(filters.get("created_at"))
        if d:
            qs = qs.filter(created_at__date=d)
            applied.append("created_at")
    if "updated_at" in filters:
        d = _parse_date(filters.get("updated_at"))
        if d:
            qs = qs.filter(updated_at__date=d)
            applied.append("updated_at")

    # search: tries title → album → description
    if "search" in filters:
        v = str(filters.get("search", "")).strip()
        if v:
            title_qs = qs.filter(title__icontains=v)
            if title_qs.exists():
                qs = title_qs
                applied.append("title")
            else:
                album_qs = qs.filter(album__icontains=v)
                if album_qs.exists():
                    qs = album_qs
                    applied.append("album")
                else:
                    desc_qs = qs.filter(description__icontains=v)
                    if desc_qs.exists():
                        qs = desc_qs
                        applied.append("description")
                    else:
                        qs = qs.filter(
                            Q(title__icontains=v) | Q(album__icontains=v) | Q(description__icontains=v)
                        )
                        applied.append("search")

    if "from_date" in filters:
        d = _parse_date(filters.get("from_date"))
        if d:
            qs = qs.filter(release_date__gte=d)
            applied.append("from_date")

    if "to_date" in filters:
        d = _parse_date(filters.get("to_date"))
        if d:
            qs = qs.filter(release_date__lte=d)
            applied.append("to_date")

    # FIX: read "order_by" (what the LLM sends)
    order_by = filters.get("order_by", "-release_date")
    allowed_orderings = ["title", "-title", "release_date", "-release_date", "created_at", "-created_at"]
    if order_by in allowed_orderings:
        qs = qs.order_by(order_by)
    else:
        qs = qs.order_by("-release_date")

    data: List[dict] = []
    for song in qs:
        data.append(
            {
                "uuid": str(song.uuid),
                "title": song.title,
                "artist_uuid": str(song.artist.uuid),
                "artist_name": song.artist.name,
                "album": song.album,
                "release_date": song.release_date,
                "file": _media_url(request, song.file),
                "streaming_links": song.streaming_links,
                "image": _media_url(request, song.image),
                "description": song.description,
                "created_at": song.created_at,
                "updated_at": song.updated_at,
            }
        )
    note = "Song.objects.select_related('artist').all()"
    if applied:
        note += f" filters={applied}"
    return data, note, applied


def list_lyrics(request, filters: Optional[Dict[str, Any]] = None) -> Tuple[List[dict], str, List[str]]:
    filters = filters or {}
    qs = Lyrics.objects.select_related("song", "song__artist")
    applied: List[str] = []

    if "uuid" in filters:
        v = _parse_uuid(filters.get("uuid"))
        if v:
            qs = qs.filter(uuid=v)
            applied.append("uuid")
    if "language" in filters:
        v = str(filters.get("language", "")).strip()
        if v:
            qs = qs.filter(language__icontains=v)
            applied.append("language")
    if "song_uuid" in filters:
        v = _parse_uuid(filters.get("song_uuid"))
        if v:
            qs = qs.filter(song__uuid=v)
            applied.append("song_uuid")
    if "song_title" in filters:
        v = str(filters.get("song_title", "")).strip()
        if v:
            qs = qs.filter(song__title__icontains=v)
            applied.append("song_title")
    if "artist_name" in filters:
        v = str(filters.get("artist_name", "")).strip()
        if v:
            qs = qs.filter(song__artist__name__icontains=v)
            applied.append("artist_name")
    if "content" in filters:
        v = str(filters.get("content", "")).strip()
        if v:
            qs = qs.filter(content__icontains=v)
            applied.append("content")
    if "created_at" in filters:
        d = _parse_date(filters.get("created_at"))
        if d:
            qs = qs.filter(created_at__date=d)
            applied.append("created_at")
    if "updated_at" in filters:
        d = _parse_date(filters.get("updated_at"))
        if d:
            qs = qs.filter(updated_at__date=d)
            applied.append("updated_at")

    # FIX: was missing `qs =`
    if "search" in filters:
        v = str(filters.get("search", "")).strip()
        if v:
            qs = qs.filter(Q(content__icontains=v) | Q(song__title__icontains=v))
            applied.append("search")

    qs = qs.order_by("song__title")
    data: List[dict] = []
    for lyric in qs:
        song = lyric.song
        artist = song.artist
        data.append(
            {
                "uuid": str(lyric.uuid),
                "song_uuid": str(song.uuid),
                "song_title": song.title,
                "artist_name": artist.name,
                "content": lyric.content,
                "language": lyric.language,
                "created_at": lyric.created_at,
                "updated_at": lyric.updated_at,
            }
        )
    note = "Lyrics.objects.select_related('song','song__artist').all().order_by('song__title')"
    if applied:
        note += f" filters={applied}"
    # FIX: return consistent 3-tuple
    return data, note, applied


def list_artist_shows(request, filters: Optional[Dict[str, Any]] = None) -> Tuple[List[dict], str, List[str]]:
    filters = filters or {}
    qs = ArtistShows.objects.select_related("artist")
    applied: List[str] = []

    if "uuid" in filters:
        v = _parse_uuid(filters.get("uuid"))
        if v:
            qs = qs.filter(uuid=v)
            applied.append("uuid")
    if "artist_uuid" in filters:
        v = _parse_uuid(filters.get("artist_uuid"))
        if v:
            qs = qs.filter(artist__uuid=v)
            applied.append("artist_uuid")
    if "artist_name" in filters:
        v = str(filters.get("artist_name", "")).strip()
        if v:
            qs = qs.filter(artist__name__icontains=v)
            applied.append("artist_name")
    if "venue" in filters:
        v = str(filters.get("venue", "")).strip()
        if v:
            qs = qs.filter(venue__icontains=v)
            applied.append("venue")
    if "city" in filters:
        v = str(filters.get("city", "")).strip()
        if v:
            qs = qs.filter(city__icontains=v)
            applied.append("city")
    if "country" in filters:
        v = str(filters.get("country", "")).strip()
        if v:
            qs = qs.filter(country__icontains=v)
            applied.append("country")
    if "event_date" in filters:
        d = _parse_date(filters.get("event_date"))
        if d:
            qs = qs.filter(event_date=d)
            applied.append("event_date")
    if "description" in filters:
        v = str(filters.get("description", "")).strip()
        if v:
            qs = qs.filter(description__icontains=v)
            applied.append("description")
    if "ticket_url" in filters:
        v = str(filters.get("ticket_url", "")).strip()
        if v:
            qs = qs.filter(ticket_url__icontains=v)
            applied.append("ticket_url")
    if "current_status" in filters:
        v = str(filters.get("current_status", "")).strip()
        if v:
            qs = qs.filter(current_status__icontains=v)
            applied.append("current_status")
    if "created_at" in filters:
        d = _parse_date(filters.get("created_at"))
        if d:
            qs = qs.filter(created_at__date=d)
            applied.append("created_at")
    if "updated_at" in filters:
        d = _parse_date(filters.get("updated_at"))
        if d:
            qs = qs.filter(updated_at__date=d)
            applied.append("updated_at")

    # FIX: was missing `qs =`
    if "search" in filters:
        v = str(filters.get("search", "")).strip()
        if v:
            qs = qs.filter(
                Q(venue__icontains=v) | Q(city__icontains=v) |
                Q(country__icontains=v) | Q(description__icontains=v)
            )
            applied.append("search")

    if "from_date" in filters:
        d = _parse_date(filters.get("from_date"))
        if d:
            qs = qs.filter(event_date__gte=d)
            applied.append("from_date")

    if "to_date" in filters:
        d = _parse_date(filters.get("to_date"))
        if d:
            qs = qs.filter(event_date__lte=d)
            applied.append("to_date")

    # FIX: read "order_by" (LLM sends "order_by", not "ordering")
    order_by = filters.get("order_by", "-event_date")
    allowed_orderings = ["event_date", "-event_date", "created_at", "-created_at"]
    if order_by in allowed_orderings:
        qs = qs.order_by(order_by)
    else:
        qs = qs.order_by("-event_date")

    data: List[dict] = []
    for row in qs:
        data.append(
            {
                "uuid": str(row.uuid),
                "artist_uuid": str(row.artist.uuid),
                "artist_name": row.artist.name,
                "venue": row.venue,
                "city": row.city,
                "country": row.country,
                "event_date": row.event_date,
                "description": row.description,
                "ticket_url": row.ticket_url,
                "current_status": row.current_status,
                "image": _media_url(request, row.image),
                "created_at": row.created_at,
                "updated_at": row.updated_at,
            }
        )

    note = "ArtistShows.objects.select_related('artist').all()"
    if applied:
        note += f" filters={applied}"
    # FIX: return consistent 3-tuple
    return data, note, applied


def list_artist_links(request, filters: Optional[Dict[str, Any]] = None) -> Tuple[List[dict], str, List[str]]:
    filters = filters or {}
    qs = ArtistLink.objects.select_related("artist")
    applied: List[str] = []

    if "uuid" in filters:
        v = _parse_uuid(filters.get("uuid"))
        if v:
            qs = qs.filter(uuid=v)
            applied.append("uuid")
    if "artist_uuid" in filters:
        v = _parse_uuid(filters.get("artist_uuid"))
        if v:
            qs = qs.filter(artist__uuid=v)
            applied.append("artist_uuid")
    if "artist_name" in filters:
        v = str(filters.get("artist_name", "")).strip()
        if v:
            qs = qs.filter(artist__name__icontains=v)
            applied.append("artist_name")
    if "platform" in filters:
        v = str(filters.get("platform", "")).strip()
        if v:
            qs = qs.filter(platform__icontains=v)
            applied.append("platform")
    if "url" in filters:
        v = str(filters.get("url", "")).strip()
        if v:
            qs = qs.filter(url__icontains=v)
            applied.append("url")
    if "label" in filters:
        v = str(filters.get("label", "")).strip()
        if v:
            qs = qs.filter(label__icontains=v)
            applied.append("label")
    if "created_at" in filters:
        d = _parse_date(filters.get("created_at"))
        if d:
            qs = qs.filter(created_at__date=d)
            applied.append("created_at")
    if "updated_at" in filters:
        d = _parse_date(filters.get("updated_at"))
        if d:
            qs = qs.filter(updated_at__date=d)
            applied.append("updated_at")

    # FIX: was missing `qs =`
    if "search" in filters:
        v = str(filters.get("search", "")).strip()
        if v:
            qs = qs.filter(Q(platform__icontains=v) | Q(label__icontains=v))
            applied.append("search")

    qs = qs.order_by("-created_at")
    data: List[dict] = []
    for row in qs:
        data.append(
            {
                "uuid": str(row.uuid),
                "artist_uuid": str(row.artist.uuid),
                "artist_name": row.artist.name,
                "platform": row.platform,
                "url": row.url,
                "label": row.label,
                "created_at": row.created_at,
                "updated_at": row.updated_at,
            }
        )
    note = "ArtistLink.objects.select_related('artist').all().order_by('-created_at')"
    if applied:
        note += f" filters={applied}"
    # FIX: return consistent 3-tuple
    return data, note, applied


def list_artist_merch(request, filters: Optional[Dict[str, Any]] = None) -> Tuple[List[dict], str, List[str]]:
    filters = filters or {}
    qs = ArtistMerch.objects.select_related("artist")
    applied: List[str] = []

    if "uuid" in filters:
        v = _parse_uuid(filters.get("uuid"))
        if v:
            qs = qs.filter(uuid=v)
            applied.append("uuid")
    if "artist_uuid" in filters:
        v = _parse_uuid(filters.get("artist_uuid"))
        if v:
            qs = qs.filter(artist__uuid=v)
            applied.append("artist_uuid")
    if "artist_name" in filters:
        v = str(filters.get("artist_name", "")).strip()
        if v:
            qs = qs.filter(artist__name__icontains=v)
            applied.append("artist_name")
    if "title" in filters:
        v = str(filters.get("title", "")).strip()
        if v:
            qs = qs.filter(title__icontains=v)
            applied.append("title")
    if "url" in filters:
        v = str(filters.get("url", "")).strip()
        if v:
            qs = qs.filter(url__icontains=v)
            applied.append("url")
    if "description" in filters:
        v = str(filters.get("description", "")).strip()
        if v:
            qs = qs.filter(description__icontains=v)
            applied.append("description")
    if "price" in filters:
        v = _parse_decimal(filters.get("price"))
        if v is not None:
            qs = qs.filter(price=v)
            applied.append("price")
    if "in_stock" in filters:
        v = _parse_bool(filters.get("in_stock"))
        if v is not None:
            qs = qs.filter(in_stock=v)
            applied.append("in_stock")
    if "created_at" in filters:
        d = _parse_date(filters.get("created_at"))
        if d:
            qs = qs.filter(created_at__date=d)
            applied.append("created_at")
    if "updated_at" in filters:
        d = _parse_date(filters.get("updated_at"))
        if d:
            qs = qs.filter(updated_at__date=d)
            applied.append("updated_at")

    # FIX: was missing `qs =`
    if "search" in filters:
        v = str(filters.get("search", "")).strip()
        if v:
            qs = qs.filter(Q(title__icontains=v) | Q(description__icontains=v))
            applied.append("search")

    # FIX: honour order_by from LLM
    order_by = filters.get("order_by", "-created_at")
    allowed_orderings = ["title", "-title", "price", "-price", "created_at", "-created_at"]
    if order_by in allowed_orderings:
        qs = qs.order_by(order_by)
    else:
        qs = qs.order_by("-created_at")

    data: List[dict] = []
    for row in qs:
        data.append(
            {
                "uuid": str(row.uuid),
                "artist_uuid": str(row.artist.uuid),
                "artist_name": row.artist.name,
                "title": row.title,
                "url": row.url,
                "description": row.description,
                "image": _media_url(request, row.image),
                "price": str(row.price) if row.price is not None else None,
                "in_stock": row.in_stock,
                "created_at": row.created_at,
                "updated_at": row.updated_at,
            }
        )
    note = "ArtistMerch.objects.select_related('artist').all().order_by('-created_at')"
    if applied:
        note += f" filters={applied}"
    # FIX: return consistent 3-tuple
    return data, note, applied


def list_giveaways(request, filters: Optional[Dict[str, Any]] = None) -> Tuple[List[dict], str, List[str]]:
    filters = filters or {}
    qs = Giveaways.objects.select_related("artist")
    applied: List[str] = []

    if "uuid" in filters:
        v = _parse_uuid(filters.get("uuid"))
        if v:
            qs = qs.filter(uuid=v)
            applied.append("uuid")
    if "artist_uuid" in filters:
        v = _parse_uuid(filters.get("artist_uuid"))
        if v:
            qs = qs.filter(artist__uuid=v)
            applied.append("artist_uuid")
    if "artist_name" in filters:
        v = str(filters.get("artist_name", "")).strip()
        if v:
            qs = qs.filter(artist__name__icontains=v)
            applied.append("artist_name")
    if "title" in filters:
        v = str(filters.get("title", "")).strip()
        if v:
            qs = qs.filter(title__icontains=v)
            applied.append("title")
    if "description" in filters:
        v = str(filters.get("description", "")).strip()
        if v:
            qs = qs.filter(description__icontains=v)
            applied.append("description")
    if "url" in filters:
        v = str(filters.get("url", "")).strip()
        if v:
            qs = qs.filter(url__icontains=v)
            applied.append("url")
    if "expiry_date" in filters:
        d = _parse_date(filters.get("expiry_date"))
        if d:
            qs = qs.filter(expiry_date__date=d)
            applied.append("expiry_date")
    # FIX: added missing "active" filter handler (router sends active=true/false)
    if "active" in filters:
        v = _parse_bool(filters.get("active"))
        if v is not None:
            from django.utils import timezone
            now = timezone.now()
            if v:
                qs = qs.filter(expiry_date__gte=now)
            else:
                qs = qs.filter(expiry_date__lt=now)
            applied.append("active")
    if "created_at" in filters:
        d = _parse_date(filters.get("created_at"))
        if d:
            qs = qs.filter(created_at__date=d)
            applied.append("created_at")
    if "updated_at" in filters:
        d = _parse_date(filters.get("updated_at"))
        if d:
            qs = qs.filter(updated_at__date=d)
            applied.append("updated_at")

    # FIX: was missing `qs =`
    if "search" in filters:
        v = str(filters.get("search", "")).strip()
        if v:
            qs = qs.filter(Q(title__icontains=v) | Q(description__icontains=v))
            applied.append("search")

    if "from_date" in filters:
        d = _parse_date(filters.get("from_date"))
        if d:
            qs = qs.filter(expiry_date__gte=d)
            applied.append("from_date")

    if "to_date" in filters:
        d = _parse_date(filters.get("to_date"))
        if d:
            qs = qs.filter(expiry_date__lte=d)
            applied.append("to_date")

    # FIX: read "order_by" (LLM sends "order_by", not "ordering")
    order_by = filters.get("order_by", "-expiry_date")
    allowed_orderings = ["expiry_date", "-expiry_date", "created_at", "-created_at"]
    if order_by in allowed_orderings:
        qs = qs.order_by(order_by)
    else:
        qs = qs.order_by("-expiry_date")

    data: List[dict] = []
    for row in qs:
        data.append(
            {
                "uuid": str(row.uuid),
                "artist_uuid": str(row.artist.uuid),
                "artist_name": row.artist.name,
                "title": row.title,
                "description": row.description,
                "image": _media_url(request, row.image),
                "url": row.url,
                "expiry_date": row.expiry_date,
                "created_at": row.created_at,
                "updated_at": row.updated_at,
            }
        )
    note = "Giveaways.objects.select_related('artist').all()"
    if applied:
        note += f" filters={applied}"
    # FIX: return consistent 3-tuple
    return data, note, applied


def list_videos(request, filters: Optional[Dict[str, Any]] = None) -> Tuple[List[dict], str, List[str]]:
    filters = filters or {}
    qs = Video.objects.select_related("artist")
    applied: List[str] = []

    if "uuid" in filters:
        v = _parse_uuid(filters.get("uuid"))
        if v:
            qs = qs.filter(uuid=v)
            applied.append("uuid")
    if "artist_uuid" in filters:
        v = _parse_uuid(filters.get("artist_uuid"))
        if v:
            qs = qs.filter(artist__uuid=v)
            applied.append("artist_uuid")
    if "artist_name" in filters:
        v = str(filters.get("artist_name", "")).strip()
        if v:
            qs = qs.filter(artist__name__icontains=v)
            applied.append("artist_name")
    if "title" in filters:
        v = str(filters.get("title", "")).strip()
        if v:
            qs = qs.filter(title__icontains=v)
            applied.append("title")
    if "video_type" in filters:
        v = str(filters.get("video_type", "")).strip()
        if v:
            qs = qs.filter(video_type__icontains=v)
            applied.append("video_type")
    if "url" in filters:
        v = str(filters.get("url", "")).strip()
        if v:
            qs = qs.filter(url__icontains=v)
            applied.append("url")
    if "created_at" in filters:
        d = _parse_date(filters.get("created_at"))
        if d:
            qs = qs.filter(created_at__date=d)
            applied.append("created_at")
    if "updated_at" in filters:
        d = _parse_date(filters.get("updated_at"))
        if d:
            qs = qs.filter(updated_at__date=d)
            applied.append("updated_at")

    # FIX: was missing `qs =`
    if "search" in filters:
        v = str(filters.get("search", "")).strip()
        if v:
            qs = qs.filter(Q(title__icontains=v))
            applied.append("search")

    # FIX: honour order_by from LLM
    order_by = filters.get("order_by", "-created_at")
    allowed_orderings = ["title", "-title", "created_at", "-created_at"]
    if order_by in allowed_orderings:
        qs = qs.order_by(order_by)
    else:
        qs = qs.order_by("-created_at")

    data: List[dict] = []
    for row in qs:
        data.append(
            {
                "uuid": str(row.uuid),
                "artist_uuid": str(row.artist.uuid),
                "artist_name": row.artist.name,
                "title": row.title,
                "thumbnail": _media_url(request, row.thumbnail),
                "video_type": row.video_type,
                "url": row.url,
                "video_file": _media_url(request, row.video_file),
                "duration": str(row.duration) if row.duration else None,
                "created_at": row.created_at,
                "updated_at": row.updated_at,
            }
        )
    note = "Video.objects.select_related('artist').all().order_by('-created_at')"
    if applied:
        note += f" filters={applied}"
    # FIX: return consistent 3-tuple
    return data, note, applied


DB_RESOURCE_BUILDERS: Dict[str, Callable[..., Tuple[List[dict], str, List[str]]]] = {
    "artists": list_artists,
    "songs": list_songs,
    "lyrics": list_lyrics,
    "artist_shows": list_artist_shows,
    "artist_links": list_artist_links,
    "artist_merch": list_artist_merch,
    "giveaways": list_giveaways,
    "videos": list_videos,
}