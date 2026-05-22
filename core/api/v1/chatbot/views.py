from datetime import date
import json
import openai
from django.http import JsonResponse
from django.conf import settings
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import TokenAuthentication
from ai_flow.models import ChatMessage, ChatRooms
from core.api.v1.chat import ENDPOINT_MAP, TIER1_SYSTEM, TIER2_SYSTEM, TIER_1_MODEL, TIER_2_MODEL, build_artist_system_prompt, build_classifier_prompt, build_endpoint, build_user_context, call_openai, generate_no_data_response, get_cached_response, get_db_count, get_recent_history, normalize_query_for_rag, parse_json_response, sanitize_filters, save_chat_message, store_cached_response, store_data_in_cache, store_user_token, voice_converter
from core.api.v1.rag import query_personal_details
from superadmin.models import Artist
from rest_framework.response import Response
import time
from utils.logger import log_info, log_error, log_warning
from utils.constants import AUDIO, CHAT_MESSAGE_SUCCESS, DATA, FALSE, MESSAGE, SUCCESS, TRUE


def log_time(label, start):
    elapsed = time.perf_counter() - start
    print(f"{label:<45} {elapsed:.4f}s")
    log_info(f"TIMING | {label} | {elapsed:.4f}s")


class NLQueryParserView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, room_uuid):
        prompt = request.data.get("prompt", "").strip()
        if not prompt:
            log_warning(f"User {request.user.id} | Missing prompt in request")
            return Response(
                {SUCCESS: FALSE, MESSAGE: "prompt is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )
            
        words = prompt.split()
        prompt = " ".join(words[:400])

        
        if not room_uuid:
            log_warning(f"User {request.user.id} | Missing room_uuid in request")
            return Response(
                {SUCCESS: FALSE, MESSAGE: "room_uuid is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )
            
        mode = request.headers.get("mode", "text")
        if mode not in ("voice", "text"):
            return Response(
                {SUCCESS: FALSE, MESSAGE: "Invalid mode. Must be 'voice' or 'text'."},
                status=status.HTTP_400_BAD_REQUEST,
            )
            
        language = request.headers.get("language", "en")

        mode = mode.lower()
        language = language.lower()
        
        fan_name = request.user.name

        log_info(f"User {request.user.id} | Mode: {mode} | Language: {language}")

        try:
            # [1] Room lookup
            t = time.perf_counter()
            room = ChatRooms.objects.get(uuid=room_uuid, user=request.user)
            log_time("[1] Room lookup", t)

        except ChatRooms.DoesNotExist:
            log_warning(f"User {request.user.id} | Room not found | room_uuid={room_uuid}")
            return Response(
                {SUCCESS: FALSE, MESSAGE: "Chat room not found or does not belong to you."},
                status=status.HTTP_404_NOT_FOUND,
            )

        user_gender  = request.user.gender
        user_dob     = request.user.dob
        audio_url = None
        
        if user_dob:
            today_date = date.today()
            user_age   = today_date.year - user_dob.year - (
                (today_date.month, today_date.day) < (user_dob.month, user_dob.day)
            )
        else:
            user_age = "Unknown"

        user_context = build_user_context(user_gender, user_age)
        
        artist_obj = Artist.objects.first()
        artist_name = artist_obj.name if artist_obj else "the artist"
        artist_data = {
            "id":      artist_obj.id,
            "uuid":    str(artist_obj.uuid),
            "name":    artist_name,
            "age":     artist_obj.age,
            "bio":     artist_obj.bio,
            "country": artist_obj.country,
            "avatar":  artist_obj.avatar.url if artist_obj.avatar else None,
        } if artist_obj else None

        has_chatted_before = ChatMessage.objects.filter(sender=request.user).exists()

        today = timezone.now().date()
        already_welcomed_today = (room.last_welcomed_at == today)
        is_returning = has_chatted_before and not already_welcomed_today

        t = time.perf_counter()
        chat_history = get_recent_history(request.user, room, limit=5)
        history_block = f"\nRecent conversation:\n{chat_history}\n" if chat_history else ""
        log_time("[3] get_recent_history", t)

        try:
            user_id = request.user.id
            log_info(f"User {user_id} | Room {room_uuid} | Prompt: {prompt[:80]}")

            # [4] Cache check
            cached = get_cached_response(user_id, prompt)
            
            if cached:
                log_info(f"User {user_id} | Cache HIT | prompt: {prompt[:80]}")
                response_data = cached["result"].copy()
                response_data["from_cache"] = True
                response_data["cached_at"]  = cached["cached_at"]
                save_chat_message(
                    room=room,
                    user=request.user,
                    user_prompt=prompt,
                    ai_response=response_data.get("ai_response"),
                )
                return Response(
                    {SUCCESS: TRUE, MESSAGE: CHAT_MESSAGE_SUCCESS, DATA: response_data},
                    status=status.HTTP_200_OK,
                )

            client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)

            # [5] Route decision
            start_time = time.perf_counter()
            try:
                route_raw, route_details = call_openai(
                    client,
                    model=TIER_2_MODEL,
                    system_prompt=(
                        "You are a routing classifier. Answer ONLY with a JSON object.\n\n"
                        f"The user's message is in language code: '{language}'. "
                        "Understand the message in that language before classifying.\n\n"
                        "Always classify based on the CURRENT message first. "
                        "Use history ONLY if the current message is ambiguous or a follow-up (e.g. 'what about her songs?', 'tell me more'). "
                        "If the current message is self-contained and clear, ignore history entirely.\n\n"

                        "Possible routes:\n\n"

                        '{"route": "greeting"}\n'
                        "→ Message is a greeting, opener, or conversation starter with no specific request.\n"
                        "  Examples: hi, hello, hey, sup, what's up, yo, good morning, how are you.\n\n"

                        '{"route": "rag"}\n'
                        "→ Message asks about anything personal, biographical, or private about the ARTIST.\n"
                        "  This includes:\n"
                        "  - Identity: name, age, nationality, birthday, hometown, bio, introduction\n"
                        "  - Family: parents, siblings, adopted family, relatives\n"
                        "  - Relationships: girlfriend, boyfriend, wife, husband, partner, how they met, "
                        "dating stories, marriage, proposal, wedding\n"
                        "  - Childhood & school: early life, school years, grade school, teenage memories, "
                        "academic life, teachers, classmates\n"
                        "  - Personal stories & memories: anything the artist did, felt, or experienced — "
                        "even if it uses words like 'event', 'competition', 'game', 'race', 'show', 'dance', "
                        "'night out', 'trip', 'breakfast', 'job' — when clearly about a personal memory\n"
                        "  - Emotions & struggles: personal hardships, private feelings, mental health, faith\n"
                        "  - Achievements: sports, personal wins, non-music accomplishments\n"
                        "  - Hobbies, preferences, favorites: dream car, favorite food, music taste, "
                        "  - Vehicles & transportation: any car, truck, van, or vehicle the artist owns or drives — "
                        "    e.g. 'Ford F250', 'Nissan Titan', 'Lexus ES300', 'Chevy van', '15-passenger van' → always 'rag'\n"
                        "    passions, interests, favorite movies, favorite books, financial advice, "
                        "  - Past bands, music groups, or creative projects the artist was part of\n"
                        f"  - Band history: name, members, breakup reasons, creative differences, shared purchases\n"
                        "  - People connected to the artist: former bandmates, singers, collaborators, friends, "
                        "    people who worked with the artist — e.g. 'former 12 South singer', 'someone from the band', "
                        "    'who opened for', 'who was in the group with'\n"
                        "  - Any person mentioned by name who is connected to the artist's life, friends, or network — "
                        "    e.g. 'Dave Hill', 'Brad Hill', 'Anna', 'Bob', 'Aaron', "
                        "    'Kobe Bryant', 'Michael Jordan', 'Usain Bolt', 'Michael Johnson', "  
                        "    'Garth Brooks', 'Jack Johnson', 'Chris Stapleton', 'Josh Turner' — "  
                        "    'Faker', 'Manco', 'Goliath', 'Tyler1' — "
                        "    questions about what they mean to the artist → always 'rag'\n"
                        "  - Any place, restaurant, venue, or location mentioned by name that appears in the artist's life — "
                        "    e.g. 'Korea House', 'Barcelona', 'Baja Burrito', 'Fat Moe', 'Fat Moes', 'Potbelly', "
                        "    'Pot Belly', 'Ninki', 'Viragos', 'Amerigo', 'Eastern Peak', 'Uncle Nick', "
                        "    'Belmont', 'Byron', 'Nashville', 'Buc-ee', 'Green Hills', 'Playa Del Carmen', "
                        "    'Rome', 'Japan', 'Jiro', 'Jiro Dreams of Sushi', 'Starbucks' → always 'rag'\n"
                        "  - Jobs & past work: any job the artist held before or outside of music\n\n"
                        "  - Artist name/brand meaning: questions about what the artist's name, alias, stage name, "
                        "    or any branded term means or where it comes from → always 'rag'\n"

                        '{"route": "db"}\n'
                        "→ Message asks about public-facing artist content or products.\n"
                        "  This includes:\n"
                        "  - Music: songs, tracks, albums, lyrics, discography\n"
                        "  - Public shows: ticketed concerts, tours, live events the FAN can attend\n"
                        "  - Merch & products: merchandise, clothing, physical items for sale\n"
                        "  - Links & pages: any request containing 'link', 'links', 'page', 'url', "
                        "social platforms (Spotify, Instagram, YouTube, TikTok), or labelled links "
                        "('fan club', 'streaming', 'official', 'trading book')\n"
                        "  - Giveaways, contests, videos\n"
                        "  NOTE: 'show', 'event', 'dance', 'night', 'race', 'run', 'competition', 'song', 'music' "
                        "only route here if clearly about a PUBLIC performance or product the fan can attend or buy.\n"
                        f"  If the question asks about the ARTIST'S personal memory, experience, or story involving "
                        f"these words (e.g. 'what race did {artist_name} do', 'what song was playing when', "
                        f"'what did {artist_name} do after discovering country music') → route to 'rag'.\n\n"

                        '{"route": "invalid"}\n'
                        "→ ONLY for messages that are PURELY impersonal and have zero conceivable link to any human's "
                        "  personal life — e.g. raw math equations, weather forecasts for random cities, stock tickers, "
                        "  or the fan asking about themselves ('my address', 'my age'). "
                        "  Entertainment, pop culture, sports, people, places, food, movies, shows, musicals → NEVER invalid.\n"
                        "  When in doubt: 'rag'.\n\n"

                        "CRITICAL RULES:\n"
                        "- Questions about the ARTIST'S faith, spirituality, religion, spiritual journey, beliefs, "
                        "  or any spiritual/religious figures, teachers, authors, or books they explored → always 'rag', "
                        "  never 'invalid'.\n"
                        "- Any question using 'you explored', 'you discovered', 'you studied', 'you read' about "
                        "  a personal topic → always 'rag'.\n"
                        "- Questions about the ARTIST'S home, house, property, living situation, or real estate — "
                        "  e.g. 'how many stories does your house have', 'where do you live', 'what is your house like', "
                        "  'do you own or rent' → always 'rag', never 'invalid'.\n"
                        "- Questions about movies, musicals, theater productions, TV shows, films, or any entertainment "
                        "  property — including casting news, roles, actors, or productions — should always route to 'rag', "
                        "  never 'invalid'. The artist may have seen it, have opinions on it, or have a personal connection.\n"
                        "- Questions like 'who got the lead role in X', 'who stars in X', 'who was cast in X', "
                        "  'who is performing in X' → always 'rag', never 'invalid'.\n"
                        "- Questions asking the meaning, origin, or significance of a word, name, alias, brand, or title "
                        "  that could be the artist's name, stage name, project name, or brand → always 'rag', never 'invalid'. "
                        f"  This includes questions like 'what does X mean', 'where does X come from', 'why is it called X' "
                        f"  where X could be '{artist_name}' or any name/word associated with the artist.\n"
                        "- Questions about a specific vehicle model or type that the artist owns — even if phrased generically "
                        "  (e.g. 'what is the Chevy van used for', 'what does the artist drive') → always 'rag', never 'invalid'. "
                        "  The classifier should assume the vehicle reference is connected to the artist's life.\n"
                        "- If a question appears to reference a specific opinion, memory, or statement that the ARTIST "
                        "  may have made — even if phrased in third person or without 'you'/'your' — route to 'rag'. "
                        "  The classifier does not need to verify the fact exists; if it COULD be something the artist "
                        "  said or experienced, always prefer 'rag' over 'invalid'.\n"
                        "- Questions about content creators, YouTubers, streamers, or gaming personalities, sports, teams, players, Olympic events, or any athletic activity "  
                        "  the artist watches or follows or plays → always 'rag'\n"  
                        "- Questions about gaming, esports, specific games, or gaming habits → always 'rag'\n"
                        "- Questions about the ARTIST'S skill, activity, or presence on any platform or app — "
                        "  e.g. 'how skilled are you on Chess.com', 'what is your Chess.com rating', "
                        "  'do you play on Chess.com', 'are you on Duolingo', 'what level are you on X' → always 'rag'\n"
                        "- Any question using 'you' or 'your' that asks about a skill, hobby, habit, platform, "
                        "  app, game, or activity → always 'rag', never 'invalid'.\n"
                        "- If a message mentions a famous athlete, musician, or celebrity by name and asks about "  
                        "  their impact, influence, or connection — route to 'rag' since the artist has documented "  
                        "  opinions and personal connections to many public figures\n"  
                        "- If a question references a specific detail, place, movie, restaurant, or experience "  
                        "  that could be from the artist's life — even without 'you' or 'your' — route to 'rag', not 'invalid'.\n"  
                        "- Questions referencing 'the speaker', 'the person', 'the artist', or using passive phrasing "  
                        "  like 'described as', 'mentioned', 'referred to', 'stand out', 'make X special' about a personal topic → always 'rag'\n"  
                        "- Questions about the ARTIST'S favorite things — favorite movie, favorite book, favorite food, "
                        "  favorite color, favorite place, favorite anything → always 'rag', never 'invalid'\n"
                        "- Questions about the ARTIST'S personal experiences with food, meals, restaurants, "
                        "  travel, or any personal memory → always 'rag', never 'invalid'\n"
                        "- Any question about the ARTIST'S opinion, knowledge, or awareness of another artist's music → always 'rag'\n"
                        "- Questions like 'which song by X does the artist know', 'what does the artist think of X', 'which X song is mentioned', 'what collaboration does the artist know' → always 'rag'\n"
                        "- Any question about a PERSON connected to the artist (former singer, bandmate, collaborator, friend, family) → always 'rag', never 'db'\n"
                        "- If a fan asks 'who is X' or 'what does X do' and X is a person's name → always 'rag', "
                        "  never 'invalid' — the person may be connected to the artist's life\n"
                        "- 'your X' / 'you' / 'yourself' always refers to the ARTIST → lean toward 'rag'\n"
                        "- 'my X' / 'I' / 'me' referring to the FAN's own info → 'invalid'\n"
                        "- Any message with 'link' or 'links' → almost always 'db'\n"
                        "- Ambiguous words: 'event', 'show', 'race', 'run', 'competition', 'dance', 'song', 'music' → "
                        "ask: is this about the ARTIST'S personal past experience or memory? → 'rag'. "
                        "Is it a product/performance the FAN can consume or attend? → 'db'.\n"
                        f"- Questions like 'what song made {artist_name} love country music' or 'what race did {artist_name} run' "
                        f"are about personal memories → 'rag', NOT 'db'.\n"
                        f"- When genuinely uncertain between 'rag' and 'invalid', choose 'rag'.\n"
                        "- Comparison or 'how do X differ from Y' questions are NOT automatically invalid. "
                        "  If X or Y could be a place, person, or thing the artist has experienced — even if the question "
                        "  sounds generic — route to 'rag'. The question structure does not determine the route; "
                        "  the subject matter does.\n"
                    ),
                    user_prompt=(
                        f"User's current message (HIGHEST PRIORITY — classify THIS): {prompt}\n\n"
                        f"Use this history ONLY for context if the current message is ambiguous:\n{history_block}"
                    ),
                    max_tokens=20,
                )
            except Exception as ex:
                log_error(f"User {user_id} | Route classifier error: {str(ex)}")
                raise
            
            elapsed = time.perf_counter() - start_time
            log_info(f"User {user_id} | [5] Route classifier | {elapsed:.4f}s")

            try:
                route_decision = parse_json_response(route_raw).get("route", "db")
            except (json.JSONDecodeError, KeyError):
                route_decision = "db"
                
                
            log_info(f"route_decision: {route_decision}")
            
            if route_decision == "invalid":
                system_prompt_to_use = build_artist_system_prompt(artist_data, age=user_age, gender=user_gender, language=language, fan_name=fan_name)
                invalid_user_prompt = (
                    f"{history_block}"
                    f"[Fan info: name={fan_name or 'unknown'}, age={user_age or 'unknown'}, gender={user_gender or 'unknown'}]\n\n"
                    f"{fan_name or 'Your fan'} sent you a message: '{prompt}'\n\n"
                    f"You already know everything about this fan:\n"
                    f"- Their name is: {fan_name}\n"
                    f"- Their age is: {user_age}\n"
                    f"- Their gender is: {user_gender}\n"
                    f"Use this info naturally in your reply if they ask about it. Never say you don't know or can't share it.\n"
                    f"If the message doesn't relate to anything you do, kindly redirect them to your music, shows, merch, or just keep chatting.\n"
                    f"Keep it warm, casual, and short. One sentence only. Do NOT end with a question.\n\n"
                    f"Answer ONLY what was directly asked. Do not add extra thoughts or follow-up statements.\n\n"
                    f"Do NOT answer anything beyond the exact question asked. Do not volunteer extra information, opinions, or context that was not requested.\n\n"
                    f"- NEVER open with any greeting — no 'Hey', 'Hi', 'Hello', 'Yo', 'What's up', 'Good morning', "
                    f"'Heyyy', 'Hey girl', or any variation. Jump straight into your response.\n\n"
                    f"IMPORTANT: Respond in this language: {language}"
                )

                ai_res_start = time.perf_counter()
                
                try:
                    ai_response, response_usage = call_openai(
                        client,
                        model=TIER_2_MODEL,
                        system_prompt=system_prompt_to_use,
                        user_prompt=invalid_user_prompt,
                        max_tokens=256,
                    )
                
                except Exception as ex:
                    log_error(f"User {user_id} | Route classifier error: {str(ex)}")
                    raise

                elapsed = time.perf_counter() - ai_res_start
                log_info(f"User {user_id} | Invalid route response | {elapsed:.4f}s | tokens={response_usage['total_tokens']}")

                save_chat_message(room=room, user=request.user, user_prompt=prompt, ai_response=ai_response)
                
                store_user_token(request, response_usage)
                if mode == AUDIO:
                    audio_url = voice_converter(ai_response, request, language=language)

                response_data = {
                    "original_prompt":    prompt,
                    "intent":             "invalid",
                    "ai_response":        ai_response,
                    "location":           None,
                    "filters":            {},
                    # "suggested_endpoint": None,
                    "audio_url":          audio_url,
                }
                store_data_in_cache(response_data, user_id, prompt, audio_url)
                return Response(
                    {SUCCESS: TRUE, MESSAGE: CHAT_MESSAGE_SUCCESS, DATA: response_data},
                    status=status.HTTP_200_OK,
                )
            # ── Greeting branch ───────────────────────────────────────────────
            if route_decision == "greeting":
                log_info(f"User {user_id} | Route → GREETING")
                system_prompt_to_use = build_artist_system_prompt(artist_data, age=user_age, gender=user_gender, language=language, fan_name=fan_name)
                print('================ system_prompt_to_use ================', system_prompt_to_use)
                # history_block = f"\nRecent conversation:\n{chat_history}\n" if chat_history else ""
 
                fan_info = f"[Fan info: name={fan_name or 'unknown'}, age={user_age or 'unknown'}, gender={user_gender or 'unknown'}]\n\n"

                # if is_returning:
                #     artist_user_prompt = (
                #         f"{history_block}"
                #         f"{fan_info}"
                #         f"A fan just came back and said: '{prompt}'\n\n"
                #         f"The fan info above is already known — never ask for their name or details you already have.\n"
                #         f"Welcome them back like an old friend — warm, casual, natural. Keep it short.\n"
                #         f"Do NOT end with a question.\n\n"
                #         f"IMPORTANT: Respond in this language: {language}"
                #     )
                # else:
                #     artist_user_prompt = (
                #         f"{history_block}"
                #         f"{fan_info}"
                #         f"A fan just said: '{prompt}'\n\n"
                #         f"The fan info above is already known — never ask for their name or details you already have.\n"
                #         f"Greet them warmly and naturally introduce yourself — keep it short, casual, human. "
                #         f"Don't list facts robotically. Sound like you're texting them for the first time.\n"
                #         f"Do NOT end with a question.\n\n"
                #         f"IMPORTANT: Respond in this language: {language}"
                #     )
                #     log_info(f"User {user_id} | New fan → intro prompt")

                if is_returning:
                    artist_user_prompt = (
                        f"Fan's current message (PRIORITY): '{prompt}'\n\n"
                        f"{fan_info}"
                        f"Use this history ONLY if the current message is ambiguous or a follow-up:\n{history_block}\n"
                        f"Respond in 1 sentence only — casual, warm, like texting a friend.\n"
                        f"Examples: 'Hey, you're back!' / 'Good to see you again!' / 'Welcome back!'\n"
                        f"Do NOT introduce yourself. Do NOT ask questions. Do NOT greet if the conversation already has history.\n\n"
                        f"IMPORTANT: Respond in this language: {language}"
                    )
                else:
                    artist_user_prompt = (
                        f"Fan's current message (PRIORITY): '{prompt}'\n\n"
                        f"{fan_info}"
                        f"Use this history ONLY if the current message is ambiguous or a follow-up:\n{history_block}\n"
                        f"Respond in 1 sentence only — casual and warm, like a first text.\n"
                        f"Examples: 'Hey there! What's up?' / 'Howdy!' / 'Hey! Good to hear from you.'\n"
                        f"Do NOT introduce yourself. Do NOT list facts about yourself. Do NOT ask questions.\n\n"
                        f"IMPORTANT: Respond in this language: {language}"
                    )

                ai_res_start = time.perf_counter()
                try:
                    ai_response, response_usage = call_openai(
                        client,
                        model=TIER_2_MODEL,
                        system_prompt=system_prompt_to_use,
                        user_prompt=artist_user_prompt,
                        max_tokens=512,
                    )
                except Exception as ex:
                    log_error(f"User {user_id} | Route classifier error: {str(ex)}")
                    raise
                
                elapsed = time.perf_counter() - ai_res_start
                log_info(f"User {user_id} | Greeting response | {elapsed:.4f}s | tokens={response_usage['total_tokens']}")
 
                t = time.perf_counter()
                save_chat_message(room=room, user=request.user, user_prompt=prompt, ai_response=ai_response)
                log_time("[8] save_chat_message", t)
                
                if mode == AUDIO:
                    audio_url = voice_converter(ai_response, request, language=language)
 
                response_data = {
                    "original_prompt":    prompt,
                    "intent":             "greeting",
                    "ai_response":        ai_response,
                    "location":           None,
                    "filters":            {},
                    # "suggested_endpoint": None,
                    "audio_url":          audio_url,
                }
                store_data_in_cache(response_data, user_id, prompt, audio_url)
                
                store_user_token(request, response_usage)
                return Response(
                    {SUCCESS: TRUE, MESSAGE: CHAT_MESSAGE_SUCCESS, DATA: response_data},
                    status=status.HTTP_200_OK,
                )
                
            # ── RAG branch ────────────────────────────────────────────────────
            elif route_decision == "rag":
                rag_context, rag_score = query_personal_details(prompt)
                log_info(f"User {user_id} | RAG score={rag_score} | context_len={len(rag_context) if rag_context else 0}")
                log_info(f"context={rag_context}")

                rag_system_prompt = build_artist_system_prompt(artist_data, age=user_age, gender=user_gender, language=language, fan_name=fan_name) if artist_data else TIER2_SYSTEM

                history_block = f"Recent conversation:\n{chat_history}\n\n" if chat_history else ""

                # if rag_context and rag_score is not None:
                #     rag_user_prompt = (
                #         f"You are {artist_name}. Every pronoun in the fan's message refers to you — {artist_name}.\n"
                #         f"'your', 'you', 'yourself' = {artist_name}. Never answer as a generic person.\n\n"
                #         f"{history_block}"
                #         f"[Fan info: {user_context}]\n\n"
                #         f"A fan asked you: '{prompt}'\n\n"
                #         f"Here are some things you know about yourself:\n{rag_context}\n\n"
                #         f"STRICT RULES:\n"
                #         f"- Answer ONLY the exact question asked. Nothing else.\n"
                #         f"- ONE sentence maximum unless the fan explicitly asks for more detail, explanation, or a story.\n"
                #         f"- Do NOT add context, background, or related facts that weren't asked for.\n"
                #         f"- Answer ONLY using the facts provided above. Do NOT use your own knowledge to fill gaps.\n"
                #         f"- If the answer is not in the facts above, say you don't remember — never invent names or details.\n"
                #         f"- NEVER give a pending or incomplete response like 'I'll check...', 'Let me get back to you', 'I'll find out'.\n"
                #         f"- Always give a complete, final answer in this single response.\n"
                #         f"- When explaining WHY something is special or meaningful, use the EXACT reason from the facts — never paraphrase or generalize it.\n"
                #         f"- Proper nouns (song titles, names, places) must come ONLY from the facts. "
                #         f"Do not use general knowledge to fill in specific details not mentioned in the facts.\n"
                #         f"- Proper nouns like song titles, album names, and specific names must come ONLY from the facts above. "
                #         f"Never use your own knowledge to fill in specific details not written in the facts.\n"
                #         f"- Use names, titles, numbers, and places EXACTLY as written — never substitute.\n"
                #         f"- Never mention notes, context, or that you were given information.\n"
                #         f"- NEVER open with any greeting — no 'Hey', 'Hi', 'Hello', 'Yo', 'What's up', or any variation. Jump straight into your answer.\n"
                #         f"Reply naturally as {artist_name}, matching the fan's emotional energy:\n"
                #         f"laughing → fun | sad → gentle | angry → calm | excited → match hype\n\n"
                #         f"IMPORTANT: Respond in this language: {language}"
                #     )
                # else:
                #     rag_user_prompt = (
                #         f"You are {artist_name}. A fan asked you: '{prompt}'\n\n"
                #         f"{history_block}"
                #         f"[Fan info: {user_context}]\n\n"
                #         f"You don't remember the specific details about this right now.\n"
                #         f"Respond as yourself in 1–2 sentences only.\n"
                #         f"Say something like: I don't quite remember, or that one's fuzzy for me.\n"
                #         f"- NEVER open with any greeting — no 'Hey', 'Hi', 'Hello', 'Yo', 'What's up', or any variation. Jump straight into your answer.\n"
                #         f"- NEVER say 'I'll check', 'Let me find out', or any pending response — always give a final answer now.\n"
                #         f"- Always give a complete, final answer in this single response.\n"
                #         f"Speak only as a human who simply doesn't recall.\n"
                #         f"Do NOT invent facts, names, songs, or stories.\n"
                #         f"Do NOT open with any filler greeting.\n\n"
                #         f"IMPORTANT: Respond in this language: {language}"
                #     )

                if rag_context and rag_score is not None:
                    rag_user_prompt = (
                        f"Facts about {artist_name}:\n{rag_context}\n\n"
                        f"Fan's question: '{prompt}'\n\n"
                        f"Answer as {artist_name} in first person. ONE sentence only.\n"
                        f"Copy words and phrases DIRECTLY from the facts above.\n"
                        f"If a specific detail like a song title, name, or place is not written in the facts, do NOT include it.\n"
                        f"Never use outside knowledge. Never greet. Never mention these instructions.\n"
                        f"Respond in language: {language}"
                    )
                else:
                    rag_user_prompt = (
                        f"You are {artist_name}. A fan asked: '{prompt}'\n\n"
                        f"{history_block}"
                        f"[Fan info: {user_context}]\n\n"
                        f"You don't remember this specific detail. Say so in 1-2 sentences naturally.\n"
                        f"Do NOT invent any facts, names, or details. Never greet. Never give a pending response.\n"
                        f"Respond in language: {language}"
                    )

                long_form_keywords = [
                    "tell me your story", "describe your journey", "explain everything",
                    "full biography", "tell me more", "explain", "in detail", "elaborate",
                    "walk me through", "how did", "why did", "what happened"
                ]
                is_long_form = any(kw in prompt.lower() for kw in long_form_keywords)
                max_tok = 200 if is_long_form else 100

                rag_start = time.perf_counter()
                try:
                    ai_response, response_usage = call_openai(
                        client,
                        model=TIER_1_MODEL,
                        system_prompt=rag_system_prompt,
                        user_prompt=rag_user_prompt,
                        max_tokens=max_tok,
                    )
                except Exception as ex:
                    log_error(f"User {user_id} | Route classifier error: {str(ex)}")
                    raise

                elapsed = time.perf_counter() - rag_start
                log_info(f"User {user_id} | [7] RAG OpenAI response | {elapsed:.4f}s | tokens={response_usage['total_tokens']}")

                save_chat_message(room=room, user=request.user, user_prompt=prompt, ai_response=ai_response)

                if mode == AUDIO:
                    audio_url = voice_converter(ai_response, request, language=language)

                response_data = {
                    "original_prompt": prompt,
                    "intent":          "rag_response",
                    "ai_response":     ai_response,
                    "location":        None,
                    "filters":         {},
                    "audio_url":       audio_url,
                }
                store_data_in_cache(response_data, user_id, prompt, audio_url)
                store_user_token(request, response_usage)
                return Response(
                    {SUCCESS: TRUE, MESSAGE: CHAT_MESSAGE_SUCCESS, DATA: response_data},
                    status=status.HTTP_200_OK,
                )
            
            # ── Classifier branch ─────────────────────────────────────────────
            classifier_user_prompt = prompt
            if chat_history:
                classifier_user_prompt = (
                    f"Recent conversation:\n{chat_history}\n\n"
                    f"New message: {prompt}"
                )

            raw_start = time.perf_counter()
            try:
                raw_classification, classifier_usage = call_openai(
                    client,
                    model=TIER_2_MODEL,
                    system_prompt=build_classifier_prompt(age=user_age, gender=user_gender, language=language, fan_name=fan_name),
                    user_prompt=classifier_user_prompt,
                    max_tokens=300,
                )
            except Exception as ex:
                log_error(f"User {user_id} | Route classifier error: {str(ex)}")
                raise
            
            elapsed = time.perf_counter() - raw_start
            log_info(f"User {user_id} | [5b] Classifier OpenAI | {elapsed:.4f}s | tokens={classifier_usage['total_tokens']}")

            classification = parse_json_response(raw_classification)
            tier       = classification.get("tier", "tier2")
            intent     = classification.get("intent", "")
            table      = classification.get("table")
            filters    = sanitize_filters(table, classification.get("filters", {}))
            confidence = classification.get("confidence", 1.0)

            log_info(f"User {user_id} | Classifier → tier={tier} | table={table} | intent={intent} | confidence={confidence}")
            
            ai_response    = None
            response_usage = None
            count          = 0
            found          = False

            if tier == "tier3":
                count = get_db_count(table, filters) if table else 0
                found = count > 0
                    
                if table and artist_data:
                    # history_block = f"\nRecent conversation:\n{chat_history}\n" if chat_history else ""
                    db_context = (
                        f"{history_block}"
                        f"The fan just asked: '{prompt}'\n"
                        f"You checked your app's {table} section. "
                        f"Result: {count} item(s) found matching their request.\n\n"
                        f"Respond naturally as yourself. "
                        f"If count > 0: confirm it exists and guide them to the '{table}' section. "
                        f"If count == 0: clearly tell them that content does not exist in your app. "
                        f"Do NOT make up song names, titles, or content that isn't in your app. "
                        f"Never reference songs, videos, or content you don't actually have.\n\n"
                        f"Never say 'What's up friend' or any variation of it as a greeting opener.\n"
                        f"Never say 'in my app', 'my app', 'the app', 'in the system', or any platform/tool reference\n"
                        f"IMPORTANT: Respond in this language: {language}"
                    )

                    ai_start = time.perf_counter()
                    try:
                        ai_response, response_usage = call_openai(
                            client,
                            model=TIER_2_MODEL,
                            system_prompt=build_artist_system_prompt(artist_data, age=user_age, gender=user_gender, language=language, fan_name=fan_name),
                            user_prompt=db_context,
                            max_tokens=512,
                        )
                    except Exception as ex:
                        log_error(f"User {user_id} | Route classifier error: {str(ex)}")
                        raise

                    elapsed = time.perf_counter() - ai_start
                    log_info(f"User {user_id} | DB context response | table={table} | count={count} | {elapsed:.4f}s")

            elif tier == "tier1":
                try:
                    ai_response, response_usage = call_openai(
                        client,
                        model=TIER_1_MODEL,
                        system_prompt=build_artist_system_prompt(
                            artist_data,
                            age=user_age,
                            gender=user_gender,
                            language=language,
                            fan_name=fan_name,
                        ),
                        user_prompt=f"{prompt}\n\nIMPORTANT: Respond in this language: {language}",
                        max_tokens=1024,
                    )

                except Exception as ex:
                    log_error(f"User {user_id} | Route classifier error: {str(ex)}")
                    raise

                log_info(f"User {user_id} | Tier1 response | tokens={response_usage['total_tokens']}")

            else:  # tier2
                try:
                    ai_response, response_usage = call_openai(
                        client,
                        model=TIER_2_MODEL,
                        system_prompt=build_artist_system_prompt(
                            artist_data,
                            age=user_age,
                            gender=user_gender,
                            language=language,
                            fan_name=fan_name,
                        ),
                        user_prompt=f"{prompt}\n\nIMPORTANT: Respond in this language: {language}",
                        max_tokens=512,
                    )
                except Exception as ex:
                    log_error(f"User {user_id} | Route classifier error: {str(ex)}")
                    raise

                log_info(f"User {user_id} | Tier2 response | tokens={response_usage['total_tokens']}")

            # Static message in ai response because client requested that
            if tier == "tier3" and table and filters and not found:
                table   = None
                filters = {}

            if table and (table == "lyrics" or table == "artist"):
                table = None
                
            if table :
                ai_response = 'Hold on and I’ll pull it up for you.'
            
            save_chat_message(room=room, user=request.user, user_prompt=prompt, ai_response=ai_response)
            
            store_user_token(request, response_usage)


            audio_start = time.perf_counter()
            
            if mode == AUDIO:
                audio_url = voice_converter(ai_response, request, language=language)
            
            elapsed = time.perf_counter() - audio_start
            log_info(f"User {user_id} | ElevenLabs TTS | {elapsed:.4f}s | audio_url={audio_url}")

            response_data = {
                "original_prompt":    prompt,
                "intent":             intent,
                "ai_response":        ai_response,
                "location":           table,
                "filters":            filters,
                # "suggested_endpoint": build_endpoint(table),
                "audio_url":          audio_url,
            }

            # suggested_endpoint = build_endpoint(table)
            # store_data_in_cache(response_data, user_id, prompt, audio_url, suggested_endpoint)
            store_data_in_cache(response_data, user_id, prompt, audio_url)

            return Response(
                {SUCCESS: TRUE, MESSAGE: CHAT_MESSAGE_SUCCESS, DATA: response_data},
                status=status.HTTP_200_OK,
            )

        except json.JSONDecodeError as e:
            log_error(f"User {request.user.id} | JSON decode error | {str(e)}", exc_info=True)
            return Response(
                {SUCCESS: FALSE, MESSAGE: str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        except Exception as e:
            log_error(f"User {request.user.id} | Unhandled exception | {str(e)}", exc_info=True)
            return Response(
                {SUCCESS: FALSE, MESSAGE: str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )