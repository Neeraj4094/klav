from django.urls import path
from .import views

urlpatterns = [
    
    path("chat-rooms", views.CreateChatRoomView.as_view(), name="chat-rooms-create"),
    path("message-query/<uuid:room_uuid>", views.MessageQueryView.as_view(), name="message-query"),
]
