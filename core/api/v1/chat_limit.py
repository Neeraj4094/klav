# from django.http import JsonResponse
# from utils.chat_limit import can_send_message


# def send_message(request):
#     user = request.user

#     allowed, usage = can_send_message(user)

#     if not allowed:
#         return JsonResponse({
#             "success": False,
#             "message": f"You have reached your limit of {usage.message_limit} messages."
#         }, status=403)

#     # usage.message_count += 1
#     # usage.save()

#     return JsonResponse({
#         "success": True,
#         "message": "Message sent",
#         "remaining": usage.remaining_messages()
#     })