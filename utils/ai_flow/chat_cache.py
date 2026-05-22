from __future__ import annotations
import hashlib
import json
from django.core.cache import cache

CACHE_TTL        = 60 * 60 * 24  # 24 hours
MAX_HISTORY      = 15


def _make_key(room_uuid: str, message: str) -> str:
    """Stable cache key: room + normalised message."""
    normalised = message.strip().lower()
    msg_hash   = hashlib.md5(normalised.encode()).hexdigest()
    return f"chat:response:{room_uuid}:{msg_hash}"


def _history_key(room_uuid: str) -> str:
    return f"chat:history:{room_uuid}"


# ── public API ────────────────────────────────────────────────────────────────

def get_cached_response(room_uuid: str, message: str) -> dict | None:
    """Return cached response dict if this message was asked before, else None."""
    return cache.get(_make_key(room_uuid, message))


def set_cached_response(room_uuid: str, message: str, response: dict) -> None:
    """Store response and track it in the room's rolling 15-message history."""
    key = _make_key(room_uuid, message)
    cache.set(key, response, timeout=CACHE_TTL)
    _push_history(room_uuid, key)


def _push_history(room_uuid: str, key: str) -> None:
    """Keep a capped list of the last MAX_HISTORY cache keys for this room."""
    history_key = _history_key(room_uuid)
    history: list = cache.get(history_key) or []

    if key in history:
        # Bump to most-recent position
        history.remove(key)
    history.append(key)

    # Evict oldest entry when over the cap
    if len(history) > MAX_HISTORY:
        oldest = history.pop(0)
        cache.delete(oldest)

    cache.set(history_key, history, timeout=CACHE_TTL)