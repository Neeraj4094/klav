from django.http import JsonResponse
from rest_framework import status
from rest_framework.parsers import JSONParser
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import TokenAuthentication
from ai_flow.models import ChatMessage, ChatRooms
from superadmin.models import Artist
from utils.ai_flow.chat_cache import get_cached_response, set_cached_response
from utils.ai_flow.query import classify_query_source, general_chat_reply, get_thinking_message
from utils.ai_flow.db_list_builders import DB_RESOURCE_BUILDERS
from utils.ai_flow.query_rag import build_artist_rag_message
from utils.constants import DATA, FALSE, IS_ACTIVE, MESSAGE, SUCCESS, TRUE
from rest_framework.response import Response
from django.utils import timezone

from utils.utils import clear_user_cache
# from elevenlabs.client import ElevenLabs
# from elevenlabs.play import play
# from dotenv import load_dotenv
# import os
# import base64
# from datetime import datetime

class CreateChatRoomView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]

    def post(self, request):
        try:
            body = request.data
            title = body.get("title")
            today = timezone.now().date()
            if ChatRooms.objects.filter(user=request.user).delete():
                clear_user_cache(request.user.id)
                room = ChatRooms.objects.create(
                    user=request.user,
                    title=title,
                    last_welcomed_at = today
                )

            data = {
                "room_uuid": str(room.uuid),
                "title": room.title,
                IS_ACTIVE: room.status,
                "created_at": room.created_at
            }
            return Response(
                {
                    SUCCESS: TRUE,
                    DATA:data
                },
                status=status.HTTP_200_OK,
            )
        except Exception as ex:
            return Response(
                {SUCCESS: FALSE, MESSAGE: str(ex)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
            


class MessageQueryView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]

    def post(self, request, room_uuid=None):

        try:
            body = request.data if isinstance(request.data, dict) else {}
            message = body.get("message")

            if room_uuid is None or (isinstance(room_uuid, str) and not room_uuid.strip()):
                return Response(
                    {SUCCESS: TRUE, MESSAGE: "No room found."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if message is None or (isinstance(message, str) and not message.strip()):
                return Response(
                    {SUCCESS: FALSE, MESSAGE: "No message found."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            message   = str(message).strip()
            room_uuid = str(room_uuid).strip()
            room = ChatRooms.objects.filter(uuid=room_uuid, user=request.user).first()
            if room is None:
                return Response(
                    {"success": False, "error": "room_not_found"},
                    status=status.HTTP_404_NOT_FOUND,
                )

            # cached = get_cached_response(room_uuid, message)
            # if cached is not None:
            #     cached["from_cache"] = True
            #     return Response({SUCCESS: TRUE, DATA: cached}, status=status.HTTP_200_OK)

            router = classify_query_source(request.user, message)
            ai_response = get_thinking_message(message)
            print("ROUTER RESULT: ===================================== ", router)

            if router.get("source") == "database":
                source   = router.get("source")
                location = router.get("location")
                filters  = router.get("filters") or {}
                builder  = DB_RESOURCE_BUILDERS.get(location)

                count   = 0
                applied = []

                if builder is not None:
                    db_data, _, applied = builder(request, filters)
                    count = len(db_data)

                # Build matched_filters: {actual_db_field: value_used_to_match}
                #
                # Two cases:
                #   1. field exists directly in filters  → use that value
                #      e.g. applied=["city"], filters={"city": "London"}
                #           → matched_filters={"city": "London"}
                #
                #   2. field does NOT exist in filters but "search" does
                #      → the search value matched against that real column
                #      e.g. applied=["title"], filters={"search": "Voluptas..."}
                #           → matched_filters={"title": "Voluptas..."}
                #
                search_value = filters.get("search", "")
                matched_filters = {}
                for field in applied:
                    if field in filters:
                        matched_filters[field] = filters[field]
                    elif search_value:
                        matched_filters[field] = search_value

                data = {
                    "is_router":       True,
                    "ai_response":     ai_response,
                    "source":          source,
                    "location":        location,
                    "count":           count,
                    "filters":         filters,
                    "matched_filters": matched_filters,
                    "from_cache":      False,
                }

                # set_cached_response(room_uuid, message, data)
                return Response(
                    {SUCCESS: TRUE, DATA: data},
                    status=status.HTTP_200_OK,
                )
                
            if router.get("source") == "rag":
                rag_message = build_artist_rag_message(request.user, message)
                data = {
                    "is_router": False,
                    "ai_response": ai_response,
                    "source": "rag",
                    "location": "artists",
                    "message": rag_message,
                    # "audio":audio_url,
                    "from_cache": False,
                }
                # set_cached_response(room_uuid, message, data)
                return Response(
                    {SUCCESS: TRUE, DATA: data},
                    status=status.HTTP_200_OK,
                )


            # ── General / RAG path ──────────────────────────────────────────
            ChatMessage.objects.create(
                room=room,
                sender_type="user",
                sender=request.user,
                message=message,
            )

            artist = Artist.objects.first()
            artist_context = {
                "name":    artist.name    if artist else "the artist",
                "bio":     artist.bio     if artist else "",
                "country": artist.country if artist else "",
                "age":     artist.age     if artist else "",
            } if artist else {}

            try:
                message_output = general_chat_reply(message, artist_context=artist_context)
            except Exception:
                message_output = "I couldn't generate a reply right now."

            ChatMessage.objects.create(
                room=room,
                sender_type="jason",
                sender=None,
                message=message_output,
            )
            
            # elevenlabs = ElevenLabs(
            #         api_key=os.getenv("ELEVENLABS_API_KEY"),
            #     )
                
            # audio_stream = elevenlabs.text_to_speech.convert(
            #         text=rag_message,
            #         voice_id=os.getenv("VOICE_ID"),  # "George" - browse voices at elevenlabs.io/app/voice-library
            #         model_id="eleven_v3",
            #         output_format="mp3_44100_128",
            #     )
            
            # audio_bytes = b"".join(audio_stream)

            # # ✅ SAVE FILE
            # timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            # user_id = request.user.id
            # file_name = f"user_{user_id}_{timestamp}.mp3"

            # folder_path = "media/audio"
            # os.makedirs(folder_path, exist_ok=True)

            # file_path = os.path.join(folder_path, file_name)

            # with open(file_path, "wb") as f:
            #     f.write(audio_bytes)

            # audio_url = request.build_absolute_uri(f"/media/audio/{file_name}")

            data = {
                "is_router":      False,
                "ai_response": ai_response,
                "message_output": message_output,
                "router":         router,
                # "audio":           audio_url,
                "from_cache":     False,
            }
            # set_cached_response(room_uuid, message, data)
            return Response(
                {SUCCESS: TRUE, DATA: data},
                status=status.HTTP_200_OK,
            )

        except Exception as ex:
            return Response(
                {SUCCESS: FALSE, MESSAGE: str(ex)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )