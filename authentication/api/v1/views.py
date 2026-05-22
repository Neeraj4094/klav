import traceback
from django.shortcuts import get_object_or_404, render, redirect
from rest_framework import generics
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
from authentication.models import Otp, User
from django.contrib.auth import get_user_model
from authentication.serializers import ContactUsSerializer, LoginSerializer, PasswordResetSerializer, UserRegistrationSerializer, UserSerializer, UserchangedPasswordSerializer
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
                {SUCCESS: FALSE, MESSAGE: error_message},
                status=status.HTTP_400_BAD_REQUEST,
            )

        except Exception as ex:
            return Response(
                {SUCCESS: FALSE, MESSAGE: str(ex)},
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
                    {SUCCESS: FALSE, MESSAGE: "Email is required."},
                    status=status.HTTP_404_NOT_FOUND,
                )

            # Normalize email early
            email = email.lower().strip()

            # Check if user exists but not verified
            is_exists = is_user_exists_but_not_verified(email)
            if is_exists.get(SUCCESS, False):
                user = User.objects.filter(email=email).first()
                if not user:
                    return Response(
                        {SUCCESS: FALSE, MESSAGE: EMAIL_DOES_NOT_EXIST},
                        status=status.HTTP_404_NOT_FOUND,
                    )

                if user.token_expired and timezone.now() < user.token_expired:
                    return Response(
                        {
                            SUCCESS: FALSE,
                            MESSAGE: OTP_ALREADY_SENT_TO_VERIFY,
                            IS_VERIFIED: FALSE,
                            "user_uuid": user.uuid,
                            DATA: UserRegistrationSerializer(user).data,
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                # otp = generate_otp(6)
                otp = 111111
                otp = auth_generate_otp(user, otp)

                # email otp sent
                is_email_sent = True
                # is_email_sent = send_otp_email(user, otp)
                # if is_email_sent.get('SUCCESS'):
                #     print(f'email sent successfully to {user.email}')
                # else:
                #     print(f'email not sent successfully to {user.email}')

                # if is_email_sent.get(SUCCESS):
                if is_email_sent:
                    user.token_expired = timezone.now() + timedelta(minutes=1)
                    user.save()
                    return Response(
                        {
                            SUCCESS: TRUE,
                            "type": "register",
                            MESSAGE: OTP_SEND_PHONE_SUCCESS,
                            IS_VERIFIED: FALSE,
                            "user_uuid": user.uuid,
                            DATA: UserRegistrationSerializer(user).data,
                        },
                        status=status.HTTP_200_OK,
                    )
                return Response(
                    {SUCCESS: FALSE, MESSAGE: OTP_SEND_FAILED},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # If user exists and is verified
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

            # Proceed with new registration
            serializer = self.get_serializer(data=request.data)

            if not serializer.is_valid():
                error = format_validation_errors(serializer)
                return Response(
                    {SUCCESS: FALSE, MESSAGE: str(error)},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            with transaction.atomic():
                user = serializer.save()
                otp = 111111
                # otp = generate_otp(6)
                device_type = request.data.get('device_type')
                user.device_type = device_type
                user.token_expired = timezone.now() + timedelta(minutes=10)
                user.save()

                # create otp
                otp = auth_generate_otp(user, otp)
                is_email_sent =True
                # is_email_sent = send_otp_email(user, otp)
                # if is_email_sent.get('SUCCESS'):
                #     print(f'email sent successfully to {user.email}')
                # else:
                #     print(f'email not sent successfully to {user.email}')

                return Response(
                    {
                        SUCCESS: TRUE,
                        "type": "register",
                        MESSAGE: OTP_SEND_PHONE_SUCCESS,
                        "user_uuid": user.uuid,
                        DATA: UserRegistrationSerializer(user).data,
                    },
                    status=status.HTTP_200_OK,
                )

        except Exception as ex:
            return Response(
                {SUCCESS: FALSE, MESSAGE: str(ex)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )



class UserVerificationView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request):
        try:
            user_uuid = request.data.get('user_uuid')
            otp_input = request.data.get('otp')

            user = User.objects.filter(uuid=user_uuid).first()
            if not user:
                return Response({SUCCESS: FALSE, MESSAGE: USER_NOT_FOUND}, status=status.HTTP_404_NOT_FOUND)
            
            otp_obj = Otp.objects.filter(user=user, otp=otp_input).first()
            if not otp_obj:
                return Response({SUCCESS: FALSE, MESSAGE: INVALID_OTP}, status=status.HTTP_404_NOT_FOUND)
            
            # check token expire time
            if timezone.now() > user.token_expired:
                return Response(
                    {SUCCESS: FALSE, MESSAGE: OTP_EXPIRED},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            
            if not user.is_active:
                user.is_active = True
                user.email_verified = True
                user.device_token = None
                user.save()  
                # send welcome email 
                # name = f"{user.first_name} {user.last_name}"
                # email = user.email
                
                # try:
                #     is_sent = send_welcome_email(name, email)
                #     if is_sent[SUCCESS]:
                #         logger.info("Welcome email sent successfully.")
                #     else:
                #         logger.error("Welcome email could not be sent.")
                # except Exception as e:
                #     logger.error(f"Error sending welcome email: {str(e)}")
           

            user.token_expired = None
            user.save()
            login(request, user) 
            otp_obj.delete()

            token = generate_token(user)
            serializer = UserSerializer(user, context={'request': request})
            return Response(
                {
                    SUCCESS: TRUE,
                    MESSAGE: OTP_VERIFICATION_SUCCESS, 
                    TOKEN: token.key,
                    DATA: serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        except Exception as ex:
            return Response(
                {SUCCESS: FALSE, MESSAGE: str(ex)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
            
            

   
   
class ResendVerificationView(APIView):
    permission_classes = [AllowAny]
    def post(self, request, *args, **kwargs):
        try:
            user_uuid = request.data.get('user_uuid')
            
            if not user_uuid:
                return Response(
                    {SUCCESS: FALSE, MESSAGE: USER_NOT_FOUND},
                    status=status.HTTP_404_NOT_FOUND,
                )
                
            try:
                user = User.objects.get(uuid=user_uuid)
            except User.DoesNotExist:
                return Response(
                    {SUCCESS: FALSE, MESSAGE: USER_NOT_FOUND},
                    status=status.HTTP_404_NOT_FOUND,
                )
                
            user.token_expired = timezone.now() + timedelta(minutes=10)
            user.save()
            
            # create otp 
            otp = 111111
            # otp = generate_otp(6)
            Otp.objects.create(user=user, otp=otp)
            
            is_email_sent = True
            # is_email_sent = send_otp_email(user, otp)
            # if is_email_sent.get(SUCCESS):
            #     print(f'email sent successfully to {user.email}')
            # else:
            #     print(f'email not sent successfully to {user.email}')
            
            # if is_email_sent.get(SUCCESS):
            if is_email_sent:
                return Response(
                    {SUCCESS: TRUE, MESSAGE: OTP_SEND_PHONE_SUCCESS, "user_uuid":user.uuid},
                    status=status.HTTP_200_OK,
                )
            return Response(
                {SUCCESS: FALSE, MESSAGE: OTP_SEND_FAILED},
                status=status.HTTP_400_BAD_REQUEST,
            )
          
        except Exception as ex:
            return Response(
                {SUCCESS: FALSE, MESSAGE: str(ex)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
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
                    with transaction.atomic():
                        # Generate a unique token
                        token = uuid.uuid4()

                        # Create a Password Reset token
                        PasswordReset.objects.update_or_create(
                            user=user, defaults={"token": token}
                        )
                        
                        # otp = generate_otp(6)
                        otp=111111
                        user.token_expired = timezone.now() + timedelta(minutes=10)
                        user.save()
                        
                        otp = auth_generate_otp(user, otp)
                        is_sent = True
                        # is_sent = send_otp_email(user, otp)
                        print("is_sent ============= ", is_sent)
                    
                        if is_sent:
                            return Response(
                                {SUCCESS: TRUE, MESSAGE: PASSWORD_RESET_EMAIL_SUCCESS, TOKEN:token},
                                status=status.HTTP_200_OK,
                            )
                        return Response(
                            {SUCCESS: TRUE, MESSAGE: TOKEN_SEND_EMAIL_FAILED},
                            status=status.HTTP_400_BAD_REQUEST,
                        )
                else:
                    return Response(
                        {SUCCESS: FALSE, MESSAGE: EMAIL_DOES_NOT_EXIST},
                        status=status.HTTP_404_NOT_FOUND,
                    )

            return Response(
                {
                    SUCCESS: FALSE,
                    MESSAGE: INVALID_EMAIL,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        except Exception as ex:
            return Response(
                {SUCCESS: FALSE, MESSAGE: str(ex)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
            


class ForgetResendVerificationView(APIView):
    permission_classes = [AllowAny]
    def post(self, request, *args, **kwargs):
        try:
            token = request.data.get('token')
            
            if not token:
                return Response(
                    {SUCCESS: FALSE, MESSAGE: INVALID_TOKEN},
                    status=status.HTTP_404_NOT_FOUND,
                )
                
            try:
                password_reset = PasswordReset.objects.get(token=token)
            except PasswordReset.DoesNotExist:
                return Response(
                    {SUCCESS: FALSE, MESSAGE: USER_NOT_FOUND},
                    status=status.HTTP_404_NOT_FOUND,
                )
                
            user = password_reset.user
            user.token_expired = timezone.now() + timedelta(minutes=10)
            user.save()
            
            # otp = generate_otp(6)
            otp=111111
            Otp.objects.create(user=user, otp=otp)
            
            # is_email_sent = send_otp_email(user, otp)
            # if is_email_sent.get(SUCCESS):
            #     print(f'email sent successfully to {user.email}')
            # else:
            #     print(f'email not sent successfully to {user.email}')
            
            is_email_sent = True
            # if is_email_sent.get(SUCCESS):
            if is_email_sent:
                return Response(
                    {SUCCESS: TRUE, MESSAGE: EMAIL_SEND_SUCCESS, TOKEN:token},
                    status=status.HTTP_200_OK,
                )
            return Response(
                {SUCCESS: FALSE, MESSAGE: OTP_SEND_FAILED},
                status=status.HTTP_400_BAD_REQUEST,
            )
          
        except Exception as ex:
            return Response(
                {SUCCESS: FALSE, MESSAGE: str(ex)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )        
            
class ForgetResetPasswordVerifyOtpView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request):
        try:
            
            token = request.data.get('token')
            otp_input = request.data.get('otp')
            
            user_token = PasswordReset.objects.get(token=token)
            user =  User.objects.get(email=user_token.user)
            user_uuid = user.uuid

            user = User.objects.filter(uuid=user_uuid).first()
            if not user:
                return Response({SUCCESS: FALSE, MESSAGE: USER_NOT_FOUND}, status=status.HTTP_404_NOT_FOUND)
            
            otp_obj = Otp.objects.filter(user=user, otp=otp_input).first()
            if not otp_obj:
                return Response({SUCCESS: FALSE, MESSAGE: INVALID_OTP}, status=status.HTTP_404_NOT_FOUND)
            
            # check token expire time
            if timezone.now() > user.token_expired:
                return Response(
                    {SUCCESS: FALSE, MESSAGE: OTP_EXPIRED},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            
            if not user.is_active:
                user.is_active = True
                user.save(update_fields=['is_active'])
                        
            # clean up
            otp_obj.delete()
            return Response(
                {
                    SUCCESS: TRUE,
                    MESSAGE: OTP_VERIFICATION_SUCCESS,
                    TOKEN:token
                },
                status=status.HTTP_200_OK,
            )

        except Exception as ex:
            return Response(
                {SUCCESS: FALSE, MESSAGE: str(ex)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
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
                    {SUCCESS: FALSE, MESSAGE: INVALID_OR_EXPIRED},
                    status=status.HTTP_404_NOT_FOUND
                )

            # 2. Get the user from the token
            user = password_change_token.user
            if not user:
                return Response(
                    {SUCCESS: FALSE, MESSAGE: USER_NOT_FOUND},
                    status=status.HTTP_404_NOT_FOUND
                )

            # 3. Extract new passwords
            new_password = request.data.get("new_password")
            user.set_password(new_password)
            
            user.token_expired = None
            user.save(update_fields=['password', 'token_expired'])

            password_change_token.delete()

            return Response(
                {SUCCESS: TRUE, MESSAGE: PASSWORD_CHANGED_SUCCESS},
                status=status.HTTP_200_OK
            )

        except Exception as ex:
            return Response(
                {SUCCESS: FALSE, MESSAGE: str(ex)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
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
                {SUCCESS: FALSE, MESSAGE: USER_NOT_FOUND},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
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
                        MESSAGE: error_message
                       
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
                
        except Exception as e:
            return Response(
                {SUCCESS: FALSE, MESSAGE: PROFILE_NOT_UPDATED},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
            
    def delete(self, request):

        try:
            user = request.user
            if user:
                user.delete()
            
            return Response({SUCCESS: TRUE, MESSAGE: ACCOUNT_DELETED_SUCCESS}, status=status.HTTP_200_OK)

        except Exception as ex:
            return Response({SUCCESS: FALSE, MESSAGE: str(ex)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        
            
       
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
                
                error_message = format_validation_errors(serializer)
                return Response(
                    {
                        SUCCESS: FALSE,
                        MESSAGE: error_message
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            except Exception as ex:
                return Response(
                    {
                        SUCCESS: FALSE,
                        MESSAGE: str(ex)
                    },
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
                {SUCCESS: FALSE, MESSAGE: str(ex)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
            
            
class ContactUsEmailSendApiView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        try:
            serializer = ContactUsSerializer(data=request.data)
            if serializer.is_valid():
                contact = serializer.save()
                name = contact.name
                email = contact.email
                message = contact.message
                
                admin_email = settings.SENDER_EMAIL
                
                is_sent = send_contact_us_email(name=name,email=email,message=message)
                if is_sent.get(SUCCESS):
                    return Response({
                        SUCCESS: TRUE,
                        MESSAGE: "Thank you for reaching out. Your message has been sent successfully. Our team will respond within 24–48 hours..",
                        }, status=status.HTTP_200_OK)

            return Response({
                SUCCESS: FALSE,
                ERROR: serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as ex:
            return Response({
                SUCCESS: FALSE,
                ERROR: str(ex)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            