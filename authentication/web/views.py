from django.contrib import messages
import traceback
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render, redirect
from rest_framework import generics
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
from authentication.models import User
from django.contrib.auth import get_user_model
from authentication.serializers import LoginSerializer, PasswordResetSerializer, UserRegistrationSerializer, UserSerializer, UserchangedPasswordSerializer
from django.utils import timezone
from datetime import timedelta
from klav_music import settings
from django.contrib.auth import login
from utils.constants import *
from utils.users import *
from utils.utils import *
from utils.validators import format_validation_errors
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import TokenAuthentication   
import uuid
from authentication.models import PasswordReset
import logging
from django.contrib.auth import logout
from django.db import transaction
from django.contrib.auth.decorators import login_required
from django.core.files.storage import FileSystemStorage
from django.contrib.auth.hashers import check_password


User = get_user_model()

logger = logging.getLogger(__name__)

# User Login View
class UserLoginAPIView(APIView):
    def post(self, request, *args, **kwargs):
        try:
            device_type = request.data.get('device_type')
            firebase_token = request.data.get('firebase_token')

            serializer = LoginSerializer(
                data=request.data,
                context={'request': request, 'device_type': device_type, 'firebase_token': firebase_token}
            )

            if serializer.is_valid():
                validated_data = serializer.validated_data
                user = validated_data.get("user")

                # -------- Save Device Info ----------
                update_fields = []

                if device_type == WEB:
                    if user.firebase_token is not None:
                        user.firebase_token = None
                        update_fields.append("firebase_token")

                else:
                    firebase_token = validated_data.get("firebase_token")
                    if firebase_token is not None:
                        user.firebase_token = firebase_token.strip() if firebase_token else None
                        update_fields.append("firebase_token")

                if device_type:
                    user.device_type = device_type
                    update_fields.append("device_type")

                if update_fields:
                    user.save(update_fields=update_fields)
                login(request, user) 
                token = generate_token(user)
                user_serializer = UserSerializer(user, context={'user': user, 'request': request, 'device_type': device_type})

                return Response(
                    {
                        SUCCESS: TRUE,
                        MESSAGE: LOGIN_SUCCESS,
                        TOKEN: token.key,
                        "type": "login",
                        DATA: user_serializer.data,
                    },
                    status=status.HTTP_200_OK,
                )

            # invalid serializer
            error_message = format_validation_errors(serializer)
            return Response(
                {SUCCESS: FALSE, ERROR: error_message},
                status=status.HTTP_400_BAD_REQUEST,
            )

        except Exception as ex:
            return Response(
                {SUCCESS: FALSE, ERROR: str(ex)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )




# User Register 
class UserRegistrationView(generics.CreateAPIView):
    serializer_class = UserRegistrationSerializer

    def create(self, request, *args, **kwargs):
        try:
            email = request.data.get("email")
            if not email:
                return Response(
                    {SUCCESS: FALSE, ERROR: "Email is required."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # If user exists and verified
            is_exists = is_user_exists_and_verified(email)
            if is_exists.get(SUCCESS, False):
                return Response(
                    {
                        SUCCESS: TRUE,
                        MESSAGE: REGISTER_EMAIL_ALREADY_EXISTS,
                        IS_LOGIN: TRUE,
                        IS_VERIFIED: TRUE,
                    },
                    status=status.HTTP_200_OK,
                )

            serializer = self.get_serializer(data=request.data)

            if not serializer.is_valid():
                error = format_validation_errors(serializer)
                return Response(
                    {SUCCESS: FALSE, ERROR: str(error)},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            with transaction.atomic():
                user = serializer.save()
                device_type = request.data.get('device_type')
                user.device_type = device_type
                user.is_verified = True
                user.is_active = True
                user.email_verified = True
                user.save()
                
                login(request, user) 
                token = generate_token(user)

                return Response(
                    {
                        SUCCESS: TRUE,
                        "type": "register",
                        MESSAGE: USER_REGISTERED_SUCCESS,
                        "user_uuid": user.uuid,
                        TOKEN:token.key,
                        DATA: UserRegistrationSerializer(user).data,
                    },
                    status=status.HTTP_200_OK,
                )

        except Exception as ex:
            return Response(
                {SUCCESS: FALSE, ERROR: str(ex)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

     
# Logout
class LogoutAPIView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        try:
            
            request.auth.delete() 
            logout(request)
            
            return Response(
                {SUCCESS: TRUE, MESSAGE: LOGOUT_SUCCESSFULLY}, status=status.HTTP_200_OK
            )

        except Exception as ex:
            return Response(
                {SUCCESS: FALSE, ERROR: str(ex)},
                status=status.HTTP_404_NOT_FOUND,
            )


# Password Reset View
class ForgetResetRequestView(generics.CreateAPIView):
    serializer_class = PasswordResetSerializer

    def create(self, request):
        try:
            serializer = self.get_serializer(data=request.data)
            if serializer.is_valid():
                email = serializer.validated_data["email"]
                user = get_user_model().objects.filter(email=email).first()
    
                if user:
                    # Generate a unique token
                    token = uuid.uuid4()

                    # Create a Password Reset token
                    PasswordReset.objects.update_or_create(
                        user=user, defaults={"token": token}
                    )
                    is_sent = send_password_reset_token(token, email)
                    if is_sent:
                        return Response(
                            {SUCCESS: TRUE, MESSAGE: TOKEN_SEND_EMAIL_SUCCESS, TOKEN:token},
                            status=status.HTTP_200_OK,
                        )
                    return Response(
                        {SUCCESS: TRUE, ERROR: TOKEN_SEND_EMAIL_FAILED},
                        status=status.HTTP_200_OK,
                    )
                else:
                    return Response(
                        {SUCCESS: FALSE, ERROR: EMAIL_DOES_NOT_EXIST},
                        status=status.HTTP_404_NOT_FOUND,
                    )

            return Response(
                {
                    SUCCESS: FALSE,
                    ERROR: INVALID_EMAIL,
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        except Exception as ex:
            return Response(
                {SUCCESS: FALSE, ERROR: str(ex)},
                status=status.HTTP_404_NOT_FOUND,
            )
           
# reset password 
class ResetPasswordApiView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, token):
        try:
            # 1. Find password reset entry by token
            password_change_token = PasswordReset.objects.filter(token=token).first()
            if not password_change_token:
                return Response(
                    {SUCCESS: FALSE, ERROR: INVALID_OR_EXPIRED},
                    status=status.HTTP_404_NOT_FOUND
                )

            # 2. Get the user from the token
            user = password_change_token.user
            if not user:
                return Response(
                    {SUCCESS: FALSE, ERROR: USER_NOT_FOUND},
                    status=status.HTTP_404_NOT_FOUND
                )

            # 3. Extract new passwords
            new_password = request.data.get("new_password")
            user.set_password(new_password)
            user.save()

            password_change_token.delete()

            return Response(
                {SUCCESS: TRUE, MESSAGE: PASSWORD_CHANGED_SUCCESS},
                status=status.HTTP_200_OK
            )

        except Exception as ex:
            return Response(
                {SUCCESS: FALSE, ERROR: str(ex)},
                status=status.HTTP_404_NOT_FOUND
            )


# user manage profile    
class UserManageProfileApiView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        try:
            user = request.user 
            device_type = request.query_params.get('device_type')
            serializer = UserSerializer(user,context={'user': user, 'request':request , 'device_type':device_type})
            return Response(
                {
                    SUCCESS: TRUE,
                    MESSAGE: PROFILE_DATA_SUCCESS,
                    DATA: serializer.data,
                },
                status=status.HTTP_200_OK,
            )
        except User.DoesNotExist:
            return Response(
                {SUCCESS: FALSE, ERROR: USER_NOT_FOUND},
                status=status.HTTP_404_NOT_FOUND,
            )
            
     # update the user profile  
    def put(self, request):
        try:
            user = request.user
            serializer = UserSerializer(user, data=request.data, context={'request':request} , partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(
                    {
                        SUCCESS: TRUE,
                        MESSAGE: PROFILE_UPDATED_SUCCESS,
                        DATA: serializer.data,
                    },
                    status=status.HTTP_200_OK,
                )
            else:
                error_message = format_validation_errors(serializer)
                return Response(
                    {
                        SUCCESS: FALSE,
                        ERROR: error_message
                       
                    },
                    status=status.HTTP_200_OK,
                )
                
        except Exception as e:
            return Response(
                {SUCCESS: FALSE, ERROR: PROFILE_NOT_UPDATED},
                status=status.HTTP_404_NOT_FOUND,
            )
            
    def delete(self, request):

        try:
            user = request.user
            if user:
                user.delete()
            
            return Response({SUCCESS: TRUE, MESSAGE: ACCOUNT_DELETED_SUCCESS}, status=status.HTTP_200_OK)

        except Exception as ex:
            return Response({SUCCESS: FALSE, ERROR: str(ex)}, status=status.HTTP_404_NOT_FOUND)

        
            
       
# user profile change password     
class UserProfileChangePasswordApiView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    
    
    def put(self, request):
            try:
                user = request.user
                serializer = UserchangedPasswordSerializer(data=request.data, context={'user': user})

                if serializer.is_valid():
                    serializer.save()
                    
                    return Response(
                        {
                            SUCCESS: TRUE,
                            MESSAGE: PASSWORD_CHANGED_SUCCESS
                        },
                        status=status.HTTP_200_OK,
                    )
                else:
                    
                    error_message = format_validation_errors(serializer)
                    return Response(
                        {
                            SUCCESS: FALSE,
                            ERROR: error_message
                        },
                        status=status.HTTP_404_NOT_FOUND,
                    )

            except Exception as ex:
                return Response(
                    {
                        SUCCESS: FALSE,
                        ERROR: str(ex)
                    },
                    status=status.HTTP_404_NOT_FOUND,
                )
   
def auth_login(request):
    try:
        if request.method == POST:
            email = request.POST.get("email")
            password = request.POST.get("password")

            try:
                user = User.objects.get(Q(email=email))
            except User.DoesNotExist:
                return JsonResponse({SUCCESS: FALSE, ERROR: USER_NOT_FOUND})
            
            if user.is_active:
                if user.check_password(password):
                    if user.is_superuser:
                        login(request, user)
                        messages.success(request, LOGIN_SUCCESS)
                        return JsonResponse({SUCCESS: TRUE, MESSAGE: LOGIN_SUCCESS})
                    else:
                        return JsonResponse({SUCCESS: FALSE, ERROR: ACCESS_RESTRICTON})
                else:
                    return JsonResponse({SUCCESS:FALSE, ERROR: PASSWORD_NOT_MATCHED})
            else:
                return JsonResponse({SUCCESS: FALSE, ERROR: USER_NOT_ACTIVE})
        else:
            if request.user.is_authenticated and request.user.is_superuser:
                return redirect('admin-dashboard')
            return render(request, "login.html")
    except Exception as ex:
        return JsonResponse({SUCCESS: FALSE, ERROR: str(ex)})

@login_required(login_url="login")
def auth_logout(request):
    try:
        logout(request)
        messages.success(request, LOGOUT_SUCCESS)
        return redirect("admin-login")
    except Exception as ex:
        messages.error(request, str(ex))        
        context = {ERROR:str(ex),"return_url":"/profile"}
        return render(request,"500.html",context)

# profile
@login_required(login_url="login")
def profile(request):
    try:
        if request.method == "POST" and request.POST.get('type') == "update_info":
            try:
                image = request.FILES.get("image")
                phone = request.POST.get("phone")
                name  = request.POST.get("name", "").strip()
                user  = request.user

                if phone is not None:
                    phone = phone.strip()  # removes spaces

                    if not phone:  # handles "" after strip
                        messages.error(request, "Phone number is required.")
                        return redirect("profile")

                    user.phone = phone
                # ── Full Name ──────────────────────────────────────────────
                if name:
                    parts           = name.split(" ", 1)          # split into max 2 parts
                    user.first_name = parts[0]
                    user.last_name  = parts[1] if len(parts) > 1 else ""
                else:
                    user.first_name = ""
                    user.last_name  = ""

                # ── Phone ──────────────────────────────────────────────────
                user.phone = phone

                # ── Profile Picture ────────────────────────────────────────
                if image is not None:
                    old_image = user.image

                    original_file_name = image.name
                    file_extension     = original_file_name.split(".")[-1].lower()

                    allowed_extensions = ["jpg", "jpeg", "png", "webp", "gif"]
                    if file_extension not in allowed_extensions:
                        messages.error(request, "Invalid image format. Allowed: jpg, jpeg, png, webp, gif.")
                        return redirect("profile")

                    unique_name    = generate_random_string(6)
                    new_image_name = f"{unique_name}.{file_extension}"

                    # ✅ Save inside MEDIA_ROOT so user.image.url works correctly
                    fs = FileSystemStorage(location=os.path.join(settings.MEDIA_ROOT, "uploads/user/"))
                    fs.save(new_image_name, image)
                    user.image = f"uploads/user/{new_image_name}"

                    try:
                        if old_image and os.path.isfile(old_image.path):
                            os.remove(old_image.path)
                    except Exception:
                        pass                               # don't break if old file missing

                user.save()
                messages.success(request, PROFILE_UPDATED_SUCCESS)
                return redirect("profile")

            except Exception as ex:
                messages.error(request, str(ex))
                context = {ERROR: str(ex), "return_url": "/profile"}
                return render(request, "500.html", context)

        elif request.method == "POST" and request.POST.get('type') == "update_password":
            try:
                current_password = request.POST.get("current_password")
                if check_password(current_password, request.user.password):
                    password = request.POST.get("password")
                    if password:
                        user = request.user
                        user.set_password(password)
                        user.save()
                        login(request, user)
                        messages.success(request, PROFILE_UPDATED_SUCCESS)
                        return redirect("profile")
                    messages.error(request, INVALID_PASSWORD)
                    return redirect("profile")
                messages.error(request, INVALID_OLD_PASSWORD)
                return redirect("profile")
            except Exception as ex:
                messages.error(request, str(ex))        
                context = {ERROR:str(ex),"return_url":"/profile"}
                return render(request,"500.html",context)

        if request.user.is_authenticated:
            return render(request,"profile.html")
        else:
            messages.error(request, LOGIN_ACCOUNT)  
            return redirect("admin-login")
    except Exception as ex:
        messages.error(request, str(ex))        
        context = {ERROR:str(ex),"return_url":"/profile"}
        return render(request,"500.html",context)