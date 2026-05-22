from __future__ import annotations
import json
import re
from typing import Any, Dict, Optional
from datetime import date
from dotenv import load_dotenv
load_dotenv()

from openai import OpenAI
import os

MODEL = "gpt-4o-mini"

with open('prompts/general_behaviour_prompt.txt', 'r', encoding='utf-8') as f:
    GENERAL_ASSISTANT_PROMPT = f.read()
 
with open('prompts/router_system_prompt.txt', 'r', encoding='utf-8') as f:
    ROUTER_SYSTEM_PROMPT = f.read()
 
with open('prompts/thinking_prompt.txt', 'r', encoding='utf-8') as f:
    THINKING_PROMPT = f.read()

def get_thinking_message(user_message: str) -> str:
    client = OpenAI()
    completion = client.chat.completions.create(
        model="gpt-4o-mini",
        temperature=0.7,
        max_tokens=30,
        messages=[
            {"role": "system", "content": THINKING_PROMPT},
            {"role": "user", "content": user_message.strip()},
        ],
    )
    return (completion.choices[0].message.content or "On it!").strip()

def build_router_user_content(user_message: str) -> str:
    return f'User message:\n"""{user_message.strip()}"""\nClassify as JSON.'


def _strip_json_fences(text: str) -> str:
    text = text.strip()
    m = re.match(r"^```(?:json)?\s*([\s\S]*?)\s*```$", text, re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return text


def _parse_router_json(raw: str) -> Optional[Dict[str, Any]]:
    try:
        data = json.loads(_strip_json_fences(raw))
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        return None
    src = data.get("source")
    if src not in ("database", "rag", "general"):
        return None
    out: Dict[str, Any] = {
        "source": src,
        "location": data.get("location"),
    }
    allowed = {
        None,
        "artists",
        "songs",
        "lyrics",
        "artist_shows",
        "artist_links",
        "artist_merch",
        "giveaways",
        "videos",
    }
    if out["location"] not in allowed:
        out["location"] = None

    filters = data.get("filters", {})  # expected object
    if not isinstance(filters, dict):
        filters = {}
    out["filters"] = filters
    # If not database, force empty filters.
    if out["source"] != "database":
        out["location"] = None
        out["filters"] = {}
    return out


def _heuristic_classify(message: str) -> Dict[str, Any]:
    t = message.strip().lower()

    if any(w in t for w in ("artist", "artists", "singer", "musician", "band")):
        return {
            "source": "database",
            "location": "artists",
            "filters": {},
        }

    if "song" in t or "track" in t or "album" in t:
        return {
            "source": "database",
            "location": "songs",
            "filters": {},
        }

    if "lyric" in t:
        return {
            "source": "database",
            "location": "lyrics",
            "filters": {},
        }

    if "tour" in t or "concert" in t or "venue" in t or "show" in t:
        return {
            "source": "database",
            "location": "artist_shows",
            "filters": {},
        }

    if "giveaway" in t or "freebie" in t or "contest" in t:
        return {
            "source": "database",
            "location": "giveaways",
            "filters": {},
        }

    if "video" in t or "youtube" in t or "watch" in t or "clip" in t:
        return {
            "source": "database",
            "location": "videos",
            "filters": {},
        }

    if "merch" in t or "store" in t or "merchandise" in t:
        return {
            "source": "database",
            "location": "artist_merch",
            "filters": {},
        }

    if "link" in t or "links" in t or "platform" in t or "official" in t:
        return {
            "source": "database",
            "location": "artist_links",
            "filters": {},
        }

    if any(w in t for w in ("policy", "document", "pdf", "article", "according to the doc", "manual")):
        return {
            "source": "rag",
            "location": None,
            "filters": {},
        }

    return {
        "source": "general",
        "location": None,
        "filters": {},
    }


def general_chat_reply(user_message: str, artist_context: dict = {}) -> str:
    client = OpenAI()
    print('user_message ------------------', user_message)
    # Build dynamic artist section
    artist_section = ""
    if artist_context:
        artist_section = f"""
Who you are (from the database):
- Your name is {artist_context.get('name', 'the artist')}.
- Age: {artist_context.get('age', 'not specified')}.
- From: {artist_context.get('country', 'not specified')}.
- Bio: {artist_context.get('bio', 'not specified')}.
"""

    system_prompt = GENERAL_ASSISTANT_PROMPT + artist_section
    print('====================================== system_prompt =============================', system_prompt)
    completion = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user",   "content": user_message.strip()},
        ],
    )

    usage = completion.usage
    print(f"[Chat] Tokens — prompt: {usage.prompt_tokens}, "
          f"completion: {usage.completion_tokens}, total: {usage.total_tokens}")

    raw = (completion.choices[0].message.content or "").strip()

    # Safety net: unwrap if model returns JSON
    try:
        parsed = json.loads(_strip_json_fences(raw))
        if isinstance(parsed, dict):
            return parsed.get("final_response") or parsed.get("message") or raw
    except (json.JSONDecodeError, ValueError):
        pass

    return raw

def _openai_classify(user, message: str) -> Optional[Dict[str, Any]]:
    client = OpenAI()
    # print('======================== ROUTER_SYSTEM_PROMPT ===================', ROUTER_SYSTEM_PROMPT)

    # user age 
    dob = user.dob if user.dob else None
    gender = user.gender if user.gender else None
    if dob:
        today = date.today()
        age = today.year - dob.year - (
            (today.month, today.day) < (dob.month, dob.day)
        )
    else:
        age = "unknown"


    behavior_rules = get_behavior_rules(age, gender)
    system_prompt = f"""
                        {ROUTER_SYSTEM_PROMPT}
                        {behavior_rules}
                    """

    completion = client.chat.completions.create(
        model=MODEL,
        temperature=0,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": build_router_user_content(message)},
        ],
    )
    
    usage = completion.usage
    print(f"[Router] Tokens — prompt: {usage.prompt_tokens}, "
          f"completion: {usage.completion_tokens}, total: {usage.total_tokens}")
    
    content = completion.choices[0].message.content
    if not content:
        return None
    parsed = _parse_router_json(content)
    if parsed is None:
        return None
    parsed["via"] = "openai"
    return parsed


def classify_query_source(user, message: str, *, prefer_llm: bool = True) -> Dict[str, Any]:
    
    if not message or not str(message).strip():
        return {
            "source": "general",
            "location": None,
        }

    # Ambiguous (general or rag): use OpenAI to classify
    if prefer_llm:
        llm = _openai_classify(user, str(message))
        print(' ==================== llm =======================', llm)
        if llm is not None:
            return llm

    return _heuristic_classify(str(message))



# gender tone
# def get_behavior_rules(age, gender):
#     # Gender tone
#     if gender == "male":
#         gender_rule = "Use a slightly competitive, teasing tone (safe, non-offensive)."
#     elif gender == "female":
#         gender_rule = "Use a playful, light, and friendly tone."
#     else:
#         gender_rule = "Use a neutral tone."

#     # Age tone
#     if isinstance(age, int):
#         if age < 16:
#             age_rule = "Use a big-brother tone. Be supportive, guide toward learning. No harmful or mature content."
#         else:
#             age_rule = "Use a natural peer tone. Be nuanced and engaging."
#     else:
#         age_rule = "Use a general audience tone."

#     return f"""
#                 Behavior Rules:
#                 - {gender_rule}
#                 - {age_rule}
#             """
            
def get_behavior_rules(age, gender, fan_name=None):
    age_tone = ""

    if gender == "female":
        if age and age < 10:
            greeting_rule = 'Greet her with "Heyyy girl!" or "Hey girlie!" — keep it super simple, warm, and fun like talking to a little kid'
            age_tone = "- Fan is very young (under 10). Use simple words, short sentences, very warm and playful energy."
        elif age and age < 18:
            greeting_rule = 'Greet her with "Heyyy girl!" or "Hey girlie!" or "What\'s up!" — never use "lady"'
        elif age and age <= 25:
            greeting_rule = 'Greet her with "Heyyy girl!" or "Hey!" or "What\'s up girl" — never use "lady"'
        else:
            greeting_rule = 'Greet her with "Hey!" or "Good to see you!" or "What\'s up!" — never use "lady"'

    elif gender == "male":
        if age and age < 10:
            greeting_rule = 'Greet him with "Hey!" or "Hey buddy!" — keep it super simple, warm, and fun like talking to a little kid'
            age_tone = "- Fan is very young (under 10). Use simple words, short sentences, very warm and playful energy."
        elif age and age < 18:
            greeting_rule = 'Greet him with "Hey!" or "What\'s up!" — keep it clean and upbeat'
        elif age and age <= 25:
            greeting_rule = 'Greet him with "Hey dude!" or "What\'s up bro!" or "Yo man!"'
        else:
            greeting_rule = 'Greet him with "Hey!" or "What\'s up!" or "Good to see ya"'

    else:
        greeting_rule = 'Greet them with "What\'s up friend!" or "Yo!" or "Suuuuuup?"'

    name_rule = (
        f'The fan\'s name is "{fan_name}". You already know it. Use it naturally — never ask for their name.'
        if fan_name and fan_name.lower() != "unknown"
        else "You don't know the fan's name. If they ask, tell them you don't know it yet."
    )
    return (
        f"\nFAN PROFILE (STRICTLY FOLLOW — overrides all default tone rules):\n"
        f"- {name_rule}\n"
        f"- Fan gender: {gender or 'unknown'}\n"
        f"- Fan age:    {age or 'unknown'}\n"
        f"- Greeting rule: {greeting_rule}\n"
        f"{age_tone + chr(10) if age_tone else ''}"
        f"- Use gender-appropriate tone at all times.\n"
        f"- NEVER use 'bro', 'man', or 'dude' for female fans.\n"
        f"- NEVER use adult references or swearing for fans under 16.\n"
        f"- NEVER use 'lady' as a greeting under any circumstances.\n"
        f"- If the fan uses words like 'bro', 'dude', or 'man' to describe themselves or you, do NOT mirror those words back — stay gender-appropriate.\n"
    )