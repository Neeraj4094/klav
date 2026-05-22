from django.db import models
import uuid
from authentication.models import User

# Create your models here.
class ChatRooms(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="chat_room_user"
    )
    title = models.CharField(max_length=255, blank=True, null=True)
    status = models.CharField(max_length=50, default="active")
    last_welcomed_at = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'chat_rooms'
        
    def __str__(self):
        return f"{self.title}"
    
      


class ChatMessage(models.Model):
    SENDER_CHOICES = [
        ("user", "User"),
        ("Jason", "jason"),
    ]

    room = models.ForeignKey(
        ChatRooms, on_delete=models.CASCADE, related_name="chat_room_messages"
    )
    sender_type = models.CharField(max_length=20, choices=SENDER_CHOICES)
    sender = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)  
    message = models.TextField(blank=True, null=True)
    ai_response = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'chat_messages'
        
    def __str__(self):
        return f"{self.sender_type}: {self.message[:20]}"
    
class UserTokenUsage(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    input_token = models.IntegerField(default=0)
    output_token = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)