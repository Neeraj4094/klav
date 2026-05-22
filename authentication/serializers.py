from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.hashers import make_password
from django.contrib.auth import authenticate
from authentication.models import ContactUsEmail, User
# from baseapp.models import Order
# from superadmin.models import ContactSupport
from utils.constants import (
    EMAIL_NOT_EXISTS,
    INCORRECT_EMAIL_PASSWORD,
    OLD_PASSWORD_INCORRECT,
    PROVIDE_LOGIN_DETAILS,
    EMAIL_AND_PASSWORD_REQUIRED,
)
from django.contrib.auth.hashers import check_password
# from cryptography.hazmat.primitives.asymmetric import padding
# from cryptography.hazmat.primitives import hashes
# from cryptography.hazmat.primitives.serialization import load_pem_public_key
# from cryptography.exceptions import InvalidSignature
import base64
from base64 import b64decode
from datetime import date
from datetime import datetime, timezone
from django.utils.timezone import now, localtime
from klav_music import settings
import logging
from django.core.files.storage import default_storage
from django.db.models import Q
import os

logger = logging.getLogger(__name__)

# User Registration Serializer
class UserRegistrationSerializer(serializers.ModelSerializer):
    age  = serializers.SerializerMethodField(read_only=True)
    class Meta:
        model = User
        fields = ("uuid", "name", "email", "dob", "gender", "age", "password", "firebase_token")
        extra_kwargs = {"password": {"write_only": True}}

    def get_age(self, obj):
        if obj.dob:
            today = date.today()
            age = today.year - obj.dob.year - ((today.month, today.day) < (obj.dob.month, obj.dob.day))
            return age
        return None
    
    def validate_dob(self, value):
        if value > date.today():
            raise serializers.ValidationError("Date of birth cannot be in the future.")
        return value
        
    def validate(self, data):
        for field in ['email', 'password', 'dob', 'gender']:
            if field not in data or not data[field]:
                raise serializers.ValidationError(f"{field} field is required or can't be empty.")
            
        if 'email' in data and data['email']:
            data['email'] = data['email'].lower().strip()
            
        return data
    
    def create(self, validated_data):
        # Hash the password
        password = validated_data.pop('password', None)
        if password:
            validated_data['password'] = make_password(password)

        # Create the user
        user = User.objects.create(**validated_data)
        return user
    
    
    
    
# User Login Serializer
class LoginSerializer(serializers.Serializer):
    email = serializers.CharField(required=False)
    password = serializers.CharField(required=False)
    user_uuid = serializers.CharField(required=False)
    signature = serializers.CharField(required=False)
    device_type = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    firebase_token = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    
    
    def validate(self, data):
        email = data.get("email")
        password = data.get("password")
        device_type = data.get("device_type")
        firebase_token = data.get("firebase_token")
        
        if not firebase_token:
            data["firebase_token"] = None
        
        user = None        
        if email and password:
            is_email = "@" in email
            if is_email:
                    try:
                        email = email.lower().strip()
                        user = User.objects.get(email=email)
                        
                    except User.DoesNotExist:
                        raise serializers.ValidationError(EMAIL_NOT_EXISTS)

                    if not check_password(password, user.password):
                        raise serializers.ValidationError(INCORRECT_EMAIL_PASSWORD)
                    
        elif email or password:
            raise serializers.ValidationError(EMAIL_AND_PASSWORD_REQUIRED)

        else:
            raise serializers.ValidationError(PROVIDE_LOGIN_DETAILS)
    
        result = {
            "user": user,
            "firebase_token": firebase_token,
            'device_type':device_type
        }
        return result
        

class UserSerializer(serializers.ModelSerializer):
    # has_subscription = serializers.SerializerMethodField()
    # trail_expired = serializers.SerializerMethodField() 
    # user_subscription = serializers.SerializerMethodField()
    age = serializers.SerializerMethodField(read_only=True)
    class Meta:
        model = User
        fields = ["uuid", "name", "username", "image", "email", "dob", "age", "gender", "phone", "role", "is_active", "email_verified", "firebase_token"]
        extra_kwargs = {
            "password": {"write_only": True},
            "email": {"read_only": True},
            "username": {"read_only": True},
        }
        

    def get_age(self, obj):
        if obj.dob:
            today = date.today()
            age = today.year - obj.dob.year - ((today.month, today.day) < (obj.dob.month, obj.dob.day))
            return age
        return None
        
    def validate_dob(self, value):
        if value > date.today():
            raise serializers.ValidationError("Date of birth cannot be in the future.")
        return value
    
    # def validate_name(self, value):
    #     value = value.strip()
    #     parts = value.split()

    #     if len(parts[0]) > 30:
    #         raise serializers.ValidationError("name must be less than 30 characters.")

    #     if len(" ".join(parts[1:])) > 30:
    #         raise serializers.ValidationError("name must be less than 30 characters.")

    #     return value
    
        
    # def get_has_subscription(self, obj):
    #     return Subscriptions.objects.filter(
    #         Q(user=obj) & (Q(status="complete") | Q(status="active") | Q(status="paid") | Q(status="trialing"))
    #     ).exists()

    # def get_trail_expired(self, obj):
    #     subscription = Subscriptions.objects.filter(
    #         Q(user=obj) & (Q(status="complete") | Q(status="active") | Q(status="paid")| Q(status="trialing"))
    #     ).first()
    #     if subscription:
    #         return subscription.subscription_trial
    #     return False  
    
    # def get_user_subscription(self, obj):
    #     try:
    #         latest_subscription = Subscriptions.objects.filter(user=obj, platform="ios").order_by('-created_at').first()
    #         if latest_subscription:
    #             return UserAppleSubscriptionSerializer(latest_subscription).data
    #     except Exception as ex:
    #         logger.error(f'Error fetching user subscriptions: {str(ex)}')
    #         return []
    
   

        # except Plans.DoesNotExist:
        #     logger.error(f"Plan not found for price_id: {obj.stripe_price_id}")
        #     return None
        # except Exception as e:
        #     logger.error(f"Error in get_plan_permissions for subscription {obj.id}: {str(e)}")
        #     return None
        
    def update(self, instance, validated_data):
        # Update other fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
            
            
        new_image = validated_data.get('image', None)
        if new_image:
            # Delete old image if exists
            if instance.image:
                if default_storage.exists(instance.image.name):
                    default_storage.delete(instance.image.name)
                instance.image = None

        # Update other fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        instance.save()
        return instance
        
    # def validate_public_key(self, value):
    #         user = self.instance
    #         new_key = value.strip()
    #         # Ensure proper PEM formatting
    #         if not new_key.startswith("-----BEGIN PUBLIC KEY-----"):
    #             new_key = "-----BEGIN PUBLIC KEY-----\n" + new_key
    #         if not new_key.endswith("-----END PUBLIC KEY-----"):
    #             new_key += "\n-----END PUBLIC KEY-----"

    #         if user and user.biometric_key:
    #             # Get existing keys as a list
    #             existing_keys = [k.strip() for k in user.biometric_key.split(",") if k.strip()]
    #             if new_key not in existing_keys:
    #                 existing_keys.append(new_key)
    #             return ",".join(existing_keys)  
    #         else:
    #             return new_key   
            
   
    # def to_representation(self, instance):
    #     rep = super().to_representation(instance)

    #     # Convert stored string to list for output
    #     biometic_keys = instance.biometric_key.split(",") if instance.biometric_key else []
    #     formatted_keys = []

    #     for key in biometic_keys:
    #         key = key.strip()
    #         if not key:
    #             continue
    #         if not key.startswith("-----BEGIN PUBLIC KEY-----"):
    #             key = "-----BEGIN PUBLIC KEY-----\n" + key
    #         if not key.endswith("-----END PUBLIC KEY-----"):
    #             key += "\n-----END PUBLIC KEY-----"
    #         formatted_keys.append(key)

    #     rep["biometric_key"] = formatted_keys
    #     return rep        

        
        
# Password Reset
class PasswordResetSerializer(serializers.Serializer):
    email = serializers.EmailField()
    
    def validate_email(self, value):
        return value.lower()
    
# change password
class UserchangedPasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True)
    confirm_password = serializers.CharField(required=False)

    def validate_old_password(self, value):
        user = self.context.get('user')
        if not check_password(value, user.password):
            raise serializers.ValidationError(OLD_PASSWORD_INCORRECT)
        return value
    
    def validate(self, attrs):
        old_password = attrs.get("old_password")
        new_password = attrs.get("new_password")

        if old_password == new_password:
            raise serializers.ValidationError({
                "new_password": "New password cannot be the same as the old password."
            })

        return attrs

    def save(self):
        user = self.context.get('user')
        user.set_password(self.validated_data['new_password'])
        user.save()
        



class ContactUsSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactUsEmail
        fields = ['uuid', 'name', 'email', 'message', 'created_at']