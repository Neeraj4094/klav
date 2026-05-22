import json
import hashlib
import os
import re
from django.conf import settings
from django.utils import timezone
from django.db.models import Q
from django.core.cache import cache
from datetime import datetime

from ai_flow.models import ChatMessage, ChatRooms, UserTokenUsage
from superadmin.models import ArtistLink, ArtistMerch, ArtistShows, Giveaways, Lyrics, Song, Artist, Video
from core.api.v1.loader import ARTIST_PERSONA as _ARTIST_PERSONA
from core.api.v1.loader import TABLES_TEXT, CLASSIFIER_SYSTEM
from utils.ai_flow.query import get_behavior_rules
from elevenlabs.client import ElevenLabs
import time
from utils.logger import log_info
from datetime import date

# Models
TIER_1_MODEL = "gpt-4o"           # replaces claude-sonnet  (premium / emotional)
TIER_2_MODEL = "gpt-4o-mini"      # replaces claude-haiku   (cheap / fast / classifier)
RAG_MODEL = "gpt-4.1-mini"      # replaces claude-haiku   (cheap / fast / classifier)

ARTIST_UUID = settings.ARTIST_UUID

ENDPOINT_MAP = {
    "song":     "/api/v1/artist/<uuid:artist_uuid>/songs",
    "shows":    "/api/v1/artist/<uuid:uuid>/shows",
    "links":    "/api/v1/artist/<uuid:uuid>/links",
    "merch":    "/api/v1/artist/<uuid:uuid>/merch",
    "giveaway": "/api/v1/artist/<uuid:uuid>/giveaway",
    "video":    "/api/v1/artist/<uuid:uuid>/video",
    "artist":   "/api/v1/artists/",
}

# TABLES — exact filter keys that match your existing view GET params
TABLE_FILTER_KEYS = {
    "song":     {"title", "album", "release_date", "lyrics"},
    "shows":    {"venue", "city", "country", "event_date", "from_date", "to_date", "description", "ordering"},
    "links":    {"platform", "label"},
    "merch":    {"title", "price", "in_stock"},
    "giveaway": {"title", "description", "expiry_date", "from_date", "to_date", "ordering"},
    "video":    {"title", "video_type", "duration", "ordering"},
    "artist":   set(),
}

LANGUAGE_MODEL_MAP = {
    "en":    "eleven_flash_v2",        # English — fastest
    "hi":    "eleven_flash_v2_5",      # Hindi
    "ar":    "eleven_flash_v2_5",      # Arabic
    "fr":    "eleven_flash_v2_5",      # French
    "de":    "eleven_flash_v2_5",      # German
    "es":    "eleven_flash_v2_5",      # Spanish
    "it":    "eleven_flash_v2_5",      # Italian
    "pt":    "eleven_flash_v2_5",      # Portuguese
    "ja":    "eleven_flash_v2_5",      # Japanese
    "ko":    "eleven_flash_v2_5",      # Korean
    "zh":    "eleven_flash_v2_5",      # Chinese
}

def build_classifier_prompt(age=None, gender=None, language="en", fan_name=None):
    behavior_rules = get_behavior_rules(age, gender, fan_name)
    language_hint = language_hint_prompt(language)
    
    today_str = date.today().strftime("%Y-%m-%d")
    date_hint = f"\nToday's date is {today_str}. Use this when computing 'from_date' for upcoming shows or any date-relative filters.\n"

    return (
        CLASSIFIER_SYSTEM.replace("{tables_info}", TABLES_TEXT)
        + f"{language_hint}"
        + date_hint
        + "\n"
        + behavior_rules
    )


def build_endpoint(table, artist_uuid=None, object_uuid=None):
    endpoint = ENDPOINT_MAP.get(table)

    if not endpoint:
        return None

    # fallback to global ARTIST_UUID
    artist_uuid = artist_uuid or ARTIST_UUID

    # replace both placeholders everywhere
    endpoint = endpoint.replace("<uuid:artist_uuid>", str(artist_uuid))
    endpoint = endpoint.replace("<uuid:uuid>", str(object_uuid or artist_uuid))

    return endpoint

TIER1_SYSTEM = _ARTIST_PERSONA
TIER2_SYSTEM = _ARTIST_PERSONA

def build_artist_system_prompt(artist_data: dict, age=None, gender=None, language="en", fan_name=None) -> str:
    avatar = artist_data.get("avatar") or "not available"
    behavior = get_behavior_rules(age, gender, fan_name)
    language_hint = language_hint_prompt(language)
    
    return (
        f"{_ARTIST_PERSONA}\n\n"
        f"---\n"
        f"YOUR REAL DATA (use this when fans ask about you — never make up facts):\n"
        f"- Name:    {artist_data.get('name', 'unknown')}\n"
        f"- Age:     {artist_data.get('age', 'unknown')}\n"
        f"- Country: {artist_data.get('country', 'unknown')}\n"
        f"- Bio:     {artist_data.get('bio', 'unknown')}\n"
        f"- Avatar:  {avatar}\n\n"
        f"When a fan asks anything personal (name, age, country, bio, photo, etc.) — answer naturally\n"
        f"using the data above. Stay in character. Never say 'according to my data' or 'the artist is...'.\n"
        f"Say 'I'm', 'I'm from', 'I've been' etc. as if you ARE this person.\n\n"
        f"---\n"
        f"{behavior}\n"
        f"{language_hint}"
    )

def language_hint_prompt(language: str) -> str:
    return (                              # ← return was missing
        f"\nCRITICAL LANGUAGE RULE — OVERRIDE EVERYTHING ELSE:\n"
        f"- The fan is speaking in language code: '{language}'.\n"
        f"- You MUST reply in the exact same language the fan used.\n"
        f"- Do NOT apologize for speaking their language.\n"
        f"- Do NOT say you can only speak English.\n"
        f"- Do NOT switch to English under any circumstance.\n"
        f"- If the user wrote in Spanish, reply in Spanish.\n"
        f"- If the user wrote in Hindi, reply in Hindi.\n"
        f"- If the user wrote in Hinglish (Hindi + English mix), reply in Hinglish.\n"
        f"- If the user wrote in Arabic, reply in Arabic.\n"
        f"- Even if your personal data (name, bio, country) is in English, your reply must be in the user's language.\n"
        f"- Translate or naturally blend any English facts into the user's language when responding.\n"
        f"- This rule overrides all other language instructions in this prompt.\n"
        f"- Current detected language is '{language}' — your entire response MUST be in this language.\n"
    )
    
def get_db_count(table, filters):
    # Strip ordering before any DB check — it's not a filter
    filters = {k: v for k, v in filters.items() if k != "ordering"}
    
    try:
        artist = Artist.objects.first()
        if not artist:
            return 0

        # ---- song ----
        if table == "song":
            qs = Song.objects.select_related("artist").filter(artist=artist)
            if filters.get("title"):
                qs = qs.filter(title__icontains=filters["title"])
            if filters.get("album"):
                qs = qs.filter(album__icontains=filters["album"])
            if filters.get("release_date"):
                qs = qs.filter(release_date=filters["release_date"])
            if filters.get("lyrics"):
                qs = qs.filter(lyrics__content__icontains=filters["lyrics"])
            return qs.count()

        # ---- shows ----
        elif table == "shows":
            qs = ArtistShows.objects.select_related("artist").filter(artist=artist)
            if filters.get("venue"):
                qs = qs.filter(venue__icontains=filters["venue"])
            if filters.get("city"):
                qs = qs.filter(city__icontains=filters["city"])
            if filters.get("country"):
                qs = qs.filter(country__icontains=filters["country"])
            if filters.get("event_date"):
                qs = qs.filter(event_date=filters["event_date"])
            if filters.get("from_date") and filters.get("to_date"):
                qs = qs.filter(event_date__range=[filters["from_date"], filters["to_date"]])
            if filters.get("description"):
                qs = qs.filter(description__icontains=filters["description"])
            return qs.count()

        # ---- links ----
        elif table == "links":
            qs = ArtistLink.objects.select_related("artist").filter(artist=artist)
            if filters.get("platform"):
                qs = qs.filter(platform__icontains=filters["platform"])
            if filters.get("label"):
                qs = qs.filter(label__icontains=filters["label"])
            return qs.count()

        # ---- merch ----
        elif table == "merch":
            qs = ArtistMerch.objects.select_related("artist").filter(artist=artist)
            if filters.get("title"):
                qs = qs.filter(title__icontains=filters["title"])
            if filters.get("price"):
                qs = qs.filter(price=filters["price"])
            if filters.get("in_stock") is not None:
                val = str(filters["in_stock"]).lower()
                if val == "true":
                    qs = qs.filter(in_stock=True)
                elif val == "false":
                    qs = qs.filter(in_stock=False)
            return qs.count()

        # ---- giveaway ----
        elif table == "giveaway":
            qs = Giveaways.objects.filter(artist_id=artist.id)
            now = timezone.now()
            qs = qs.filter(Q(expiry_date__gte=now) | Q(expiry_date__isnull=True))
            if filters.get("title"):
                qs = qs.filter(title__icontains=filters["title"])
            if filters.get("description"):
                qs = qs.filter(description__icontains=filters["description"])
            if filters.get("from_date") and filters.get("to_date"):
                qs = qs.filter(expiry_date__range=[filters["from_date"], filters["to_date"]])
            if filters.get("expiry_date"):
                try:
                    expiry_date_obj = datetime.strptime(filters["expiry_date"], "%Y-%m-%d").date()
                    qs = qs.filter(expiry_date__date=expiry_date_obj)
                except ValueError:
                    pass
            return qs.count()

        # ---- video ----
        elif table == "video":
            qs = Video.objects.select_related("artist").filter(artist=artist)
            if filters.get("title"):
                qs = qs.filter(title__icontains=filters["title"])
            if filters.get("video_type"):
                qs = qs.filter(video_type=filters["video_type"])
            if filters.get("duration"):
                qs = qs.filter(duration=filters["duration"])
            return qs.count()

        # ---- artist ----
        elif table == "artist":
            return Artist.objects.count()

        return 0

    except Exception:
        return 0

# Helpers
def parse_json_response(raw):
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()
    return json.loads(raw)


def sanitize_filters(table, filters):
    if table and table in TABLE_FILTER_KEYS:
        valid_keys = TABLE_FILTER_KEYS[table]
        return {k: v for k, v in filters.items() if k in valid_keys}
    return {}


# Cache helpers
CACHE_MAX_MESSAGES = 15
CACHE_TTL          = 60 * 60 * 24

def _user_cache_key(user_id: int) -> str:
    return f"nl_chat_history_{user_id}"


def _prompt_hash(prompt: str) -> str:
    return hashlib.md5(prompt.strip().lower().encode()).hexdigest()


def get_cached_response(user_id: int, prompt: str) -> dict | None:
    history: dict = cache.get(_user_cache_key(user_id)) or {}
    return history.get(_prompt_hash(prompt))


def store_cached_response(user_id: int, prompt: str, result: dict) -> None:
    key     = _user_cache_key(user_id)
    history = cache.get(key) or {}

    phash = _prompt_hash(prompt)

    # If already present just update in-place (no duplicate, no eviction needed)
    if phash not in history:
        # Evict oldest entry when limit is reached
        if len(history) >= CACHE_MAX_MESSAGES:
            oldest_key = next(iter(history))   # dicts are insertion-ordered (Py 3.7+)
            del history[oldest_key]

    history[phash] = {
        "prompt":     prompt,
        "result":     result,
        "cached_at":  datetime.utcnow().isoformat(),
    }
    cache.set(key, history, timeout=CACHE_TTL)


def call_openai(client, model, system_prompt, user_prompt, max_tokens=512):
    response = client.chat.completions.create(
        model=model,
        max_tokens=max_tokens,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user",   "content": user_prompt},
        ],
    )
    usage = {
        "prompt_tokens":     response.usage.prompt_tokens,
        "completion_tokens": response.usage.completion_tokens,
        "total_tokens":      response.usage.total_tokens,
    }
    return response.choices[0].message.content, usage

def save_chat_message(room, user, user_prompt, ai_response):
    ChatMessage.objects.create(
        room=room,
        sender_type="user",
        sender=user,
        message=user_prompt,
        ai_response=ai_response,  # store both in same row
    )
    
def generate_no_data_response(table: str, filters: dict, intent: str) -> str:
    """
    Returns a human-friendly message when no data is found in the given table.
    """

    TABLE_LABELS = {
        "song":     "songs or tracks",
        "shows":    "upcoming shows or events",
        "links":    "social or streaming links",
        "merch":    "merchandise items",
        "giveaway": "active giveaways",
        "video":    "videos",
        "artist":   "artist information",
    }

    label = TABLE_LABELS.get(table, "results")

    # Build a context string from filters if any were provided
    filter_context = ""
    if filters:
        parts = []
        if filters.get("city"):
            parts.append(f"in {filters['city']}")
        if filters.get("country"):
            parts.append(f"in {filters['country']}")
        if filters.get("venue"):
            parts.append(f"at {filters['venue']}")
        if filters.get("event_date") or filters.get("from_date"):
            date = filters.get("event_date") or filters.get("from_date")
            parts.append(f"around {date}")
        if filters.get("title"):
            parts.append(f"for '{filters['title']}'")
        if filters.get("platform"):
            parts.append(f"on {filters['platform']}")
        if filters.get("song_title"):
            parts.append(f"for '{filters['song_title']}'")
        if filters.get("lyrics"):
            parts.append(f"matching '{filters['lyrics']}'")
        if filters.get("in_stock") == "true":
            parts.append("that are in stock")

        if parts:
            filter_context = " " + ", ".join(parts)

    return (
        f"Sorry, I couldn't find any {label}{filter_context} at the moment. "
        f"Please check back later or explore other options!"
    )
    
def get_recent_history(user, room, limit=5):
    """Returns last N chat messages as a formatted string for context."""
    messages = ChatMessage.objects.filter(
        sender=user,
        room=room
    ).order_by("-created_at")[:limit]
    
    messages = list(reversed(messages))  # oldest first
    
    if not messages:
        return ""
    
    history_lines = []
    for msg in messages:
        history_lines.append(f"Fan: {msg.message}")
        if msg.ai_response:
            history_lines.append(f"You: {msg.ai_response}")
    
    return "\n".join(history_lines)

def build_user_context(gender: str, age: int | None) -> str:
    """
    Returns a short natural-language description of the fan
    to inject into prompts so the AI adjusts its tone.
    """
    gender = (gender or "").lower()

    if gender in ("male", "m", "man", "boy"):
        gender_label = "male"
        address = "dude"
    elif gender in ("female", "f", "women", "girl"):
        gender_label = "female"
        address = "lady"
    else:
        gender_label = "unknown"
        address = "friend"

    age_label = f"{age} years old" if age else "unknown age"

    return (
        f"gender={gender_label}, age={age_label}, "
        f"address them as '{address}'. "
        f"Adjust your tone: for males be casual and bro-like (dude, bro, man), "
        f"for females be warm and friendly (lady, girl), "
        f"for unknown use gender-neutral language (friend, yo, hey). "
        f"If the fan is under 18, keep language clean and age-appropriate. "
        f"If they're over 25, be slightly more composed."
    )
    
def voice_converter(ai_response, request=None, user_id=None, language="en"):
    # return request.build_absolute_uri(f"/media/demo_voice_video.mp3")
    total_start = time.perf_counter()

    # Step 1 — Init ElevenLabs client
    t1 = time.perf_counter()
    elevenlabs = ElevenLabs(api_key=os.getenv("ELEVENLABS_API_KEY"))
    print(f"[1] ElevenLabs client init  : {time.perf_counter() - t1:.4f}s")

    # Step 2 — Select model based on language
    model_id = LANGUAGE_MODEL_MAP.get(language, "eleven_flash_v2_5")
    log_info(f"voice_converter | language={language} | model={model_id}")

    # Step 3 — API call to ElevenLabs
    t2 = time.perf_counter()
    audio_stream = elevenlabs.text_to_speech.convert(
        text=ai_response,
        voice_id=os.getenv("VOICE_ID"),
        model_id=model_id,
        output_format="mp3_44100_128",
    )
    print(f"[2] ElevenLabs API call      : {time.perf_counter() - t2:.4f}s")

    # Step 4 — Draining the stream into bytes
    t3 = time.perf_counter()
    audio_bytes = b"".join(audio_stream)
    print(f"[3] Draining stream to bytes : {time.perf_counter() - t3:.4f}s")
    print(f"      Audio size                : {len(audio_bytes) / 1024:.1f} KB")

    # Step 5 — Building file path
    t4 = time.perf_counter()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    uid = request.user.id if request else (user_id or "test")
    file_name = f"user_{uid}_{timestamp}.mp3"
    folder_path = "media/audio"
    os.makedirs(folder_path, exist_ok=True)
    file_path = os.path.join(folder_path, file_name)
    print(f"[4] File path setup          : {time.perf_counter() - t4:.4f}s")

    # Step 6 — Writing to disk
    t5 = time.perf_counter()
    with open(file_path, "wb") as f:
        f.write(audio_bytes)
    print(f"[5] Writing file to disk     : {time.perf_counter() - t5:.4f}s")

    print(f"─────────────────────────────────────────")
    print(f"TOTAL                        : {time.perf_counter() - total_start:.4f}s")
    print(f"Saved: {file_path}")

    if request:
        return request.build_absolute_uri(f"/media/audio/{file_name}")
    return file_path

def store_data_in_cache(response_data, user_id, prompt, audio_url, suggested_endpoint=None):
    cache_payload = {
        "original_prompt":    response_data["original_prompt"],
        "intent":             response_data["intent"],
        "ai_response":        response_data["ai_response"],
        "location":           response_data["location"],
        "filters":            response_data["filters"],
        # "suggested_endpoint": suggested_endpoint,
        "audio_url":          audio_url,
    }

    store_cached_response(user_id, prompt, cache_payload)
    log_info(f"User {user_id} | Response cached")
    
def store_user_token(request, response_usage):
    return UserTokenUsage.objects.create(
        user=request.user,
        input_token=response_usage.get("prompt_tokens", 0),
        output_token=response_usage.get("completion_tokens", 0),
    )

def normalize_query_for_rag(prompt: str, artist_name: str) -> str:
    replacements = {
        r"\byour\b":    f"{artist_name}'s",
        r"\byou\b":     artist_name,
        r"\byourself\b": artist_name,
    }
    normalized = prompt
    for pattern, replacement in replacements.items():
        normalized = re.sub(pattern, replacement, normalized, flags=re.IGNORECASE)
    return normalized