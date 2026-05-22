from django.db import models
from django.contrib.auth.models import AbstractUser
import uuid
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.conf import settings


# User Model
class User(AbstractUser):
    USER_ROLE_CHOICES = (
        ('user', 'User'),
        ('admin', 'Admin'),
    )

    DEVICE_CHOICES = (
        ('ios', 'Ios'),
        ('android', 'Android'),
        ('web', 'Web'),
    )

    GENDER_CHOICES = (
        ('male', 'Male'),           
        ('female', 'Female'),
        ('other', 'Other'),
    )

    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    name = models.CharField(max_length=255, null=True, blank=True)
    email = models.EmailField(unique=True, max_length=254, db_index=True)
    username = models.CharField(max_length=150, unique=False, db_index=True)
    role = models.CharField(max_length=30,choices=USER_ROLE_CHOICES,null=True,blank=True,default="user")
    phone = models.CharField(unique=True, max_length=20, blank=True, null=True)
    dob = models.DateField(null=True, blank=True) 
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, null=True, blank=True)
    image = models.ImageField(null=True, upload_to="users", blank=True)
    change_password_token = models.CharField(max_length=250, null=True, blank=True)
    email_verified = models.BooleanField(default=False)
    is_active = models.BooleanField(default=False)
    device_type = models.CharField(max_length=20, choices=DEVICE_CHOICES, null=True, blank=True)
    device_token = models.TextField(null=True, blank=True)
    token_expired = models.DateTimeField(null=True, blank=True)
    firebase_token = models.TextField(null=True, blank=True)
    is_blocked = models.BooleanField(default=False)
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    def save(self, *args, **kwargs):
        if not self.username:
            self.username = self.email.split("@")[0]

        self.username = self.username.replace(" ", "").lower()

        if self.role:
            self.role = self.role.lower()

        if self.is_superuser:
            self.role = "admin"

        super().save(*args, **kwargs)

        
        
        
# Reset Password
class PasswordReset(models.Model):
    user = models.ForeignKey(get_user_model(), on_delete=models.CASCADE)
    token = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Password reset for {self.user.username}"
    
    
class Otp(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='auth_otp' )
    otp = models.CharField(max_length=6, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True)  
    
    def __str__(self):
        return f"{self.otp}"
    
    
    
class ContactUsEmail(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    name = models.CharField(max_length=255)
    email = models.EmailField()
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = "contact_us_email"
    
    def __str__(self):
        return self.name