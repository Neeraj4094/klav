from __future__ import annotations

from typing import Any, List, Optional

from dotenv import load_dotenv
from openai import OpenAI
from superadmin.models import Artist
from datetime import date

from utils.ai_flow.query import get_behavior_rules
load_dotenv()

MODEL = "gpt-4o-mini"


def _clean_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _build_artist_full_story(artist: Artist) -> str:
  
    name = _clean_text(artist.name) or "Unknown artist"
    age = _clean_text(artist.age)
    country = _clean_text(artist.country)
    bio = _clean_text(artist.bio)

    lines: List[str] = [f"{name}'s full story."]
    if age:
        lines.append(f"Age: {age}.")
    if country:
        lines.append(f"Country: {country}.")
    if bio:
        lines.append(f"Bio: {bio}")
    return " ".join(lines).strip()


def _build_people_reference(artist: Artist) -> str:
    name = _clean_text(artist.name) or "Unknown artist"
    country = _clean_text(artist.country) or "Unknown"
    bio = _clean_text(artist.bio) or "No biography provided."
    return (
        f"Name: {name}. Relationship: primary artist persona. "
        f"Context: country={country}. Profile: {bio}"
    )


def _build_music_taste(artist: Artist) -> str:
    name = _clean_text(artist.name) or "Unknown artist"
    bio = _clean_text(artist.bio) or "No commentary available."
    return f"Artist: {name}. Opinion level: unknown. Full commentary: {bio}"


def build_artist_rag_message(user, user_query: str, artists: Optional[List[Artist]] = None) -> str:
 
    records = artists if artists is not None else list(Artist.objects.all().order_by("name"))
    if not records:
        return "No artist information is available right now."

    parts: List[str] = []
    for artist in records:
        full_story = _build_artist_full_story(artist)
        people_reference = _build_people_reference(artist)
        music_taste = _build_music_taste(artist)
        parts.append(f"{full_story} {people_reference} {music_taste}")

    context_text = " ".join(parts).strip()
    if not user_query or not str(user_query).strip():
        return context_text

    dob = user.dob if user.dob else None
    gender = user.gender if user.gender else "unknown"

    if dob:
        today = date.today()
        age = today.year - dob.year - (
            (today.month, today.day) < (dob.month, dob.day)
        )
    else:
        age = "unknown"

    behavior_rules = get_behavior_rules(age, gender)
    print('======================== behavior_rules rag ===================', behavior_rules)

    try:
        client = OpenAI()
        completion = client.chat.completions.create(
            model=MODEL,
            temperature=0.2,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a RAG answer writer. {behavior_rules} Use only the provided context. "
                        "Answer the user query in one natural paragraph. "
                        "Focus on the exact asked topic and avoid unrelated details. "
                        "If context is missing for the asked topic, say that briefly."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"User query: {str(user_query).strip()}\n\n"
                        f"Context:\n{context_text}"
                    ),
                },
            ],
        )
        content = (completion.choices[0].message.content or "").strip()
        return content or context_text
    except Exception:
        return context_text
