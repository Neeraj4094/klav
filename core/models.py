from authentication.models import User
from django.db import models


class ChatUsage(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    message_count = models.PositiveIntegerField(default=0)
    message_limit = models.PositiveIntegerField(default=15)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def remaining_messages(self):
        return max(self.message_limit - self.message_count, 0)

    def is_limit_exceeded(self):
        return self.message_count >= self.message_limit

    def __str__(self):
        return f"{self.user.username} - {self.message_count}/{self.message_limit}"