from authentication.models import User
from utils.constants import (
    SUCCESS,
    ERROR,
    DATA,
    TOKEN,
    TRUE,
    FALSE,
    USER,
    USER_NOT_FOUND,
)
import os
from rest_framework.authtoken.models import Token
from django.db import IntegrityError
from django.db.models import Q
import os
import logging
# import jwt
import requests
# from cryptography import x509
# from cryptography.hazmat.backends import default_backend
# import base64
from klav_music import settings
from django.utils.timezone import now
from django.template.loader import render_to_string
from django.core.mail import EmailMessage

logger = logging.getLogger(__name__)


# Generate User Token
def generate_token(user):
    try:
        Token.objects.filter(user=user).delete()  # Delete old token
        token = Token.objects.create(user=user)
        return token
    except Exception as ex:
        None
        
# Login Admin User
def login_user_via_phone(phone):
    try:
        user = User.objects.filter(phone=phone).exists()
        if user:
            user = User.objects.get(phone=phone)
            token = generate_token(user)
            return {SUCCESS: TRUE, TOKEN: token.key, USER: user}
        else:
            try:
                create_user = User.objects.create(
                    phone=phone, username=phone, email=phone
                )
                token = generate_token(create_user)
                return {SUCCESS: TRUE, TOKEN: token.key, USER: create_user}
            except (AttributeError, FileNotFoundError, IntegrityError, Exception) as ex:
                # except IntegrityError as ex:
                return {SUCCESS: FALSE, ERROR: str(ex)}

    except Exception as ex:
        return {SUCCESS: FALSE, ERROR: str(ex)}


# Check if user exists
def is_user_exists(key, value):
    try:
        filter = {f"{key}__exact": value}
        is_exists = User.objects.filter(**filter).exists()
        return {SUCCESS: is_exists}
    except Exception as ex:
        return {SUCCESS: FALSE}


def is_user_exists_but_not_verified(email):
    try:
        is_exists = User.objects.filter(email=email, is_active=False).exists()
        return {SUCCESS: is_exists}
    except Exception as ex:
        return {SUCCESS: FALSE}

# Check if user exists and verified
def is_user_exists_and_verified(email):
    try:
        is_exists = User.objects.filter(email=email, is_active=False).exists()
        return {SUCCESS: is_exists}
    except Exception as ex:
        return {SUCCESS: FALSE}



# Get User Profile Info
def get_profile_info(request):
    try:
        user_data = {
            "username": request.user.username,
            "first_name": request.user.first_name,
            "last_name": request.user.last_name,
            "email": request.user.email,
            "phone": request.user.phone,
            "country": request.user.country,
            "image": request.user.image.url if request.user.image is not None else None,
        }
        return {SUCCESS: TRUE, DATA: user_data}
    except Exception as ex:
        return {SUCCESS: FALSE, ERROR: str(ex)}


# Get All Users List
def get_users():
    try:
        users = User.objects.exclude(is_superuser=True)
        if len(users) > 0:
            return {SUCCESS: TRUE, DATA: users}
        return {SUCCESS: FALSE}
    except Exception as ex:
        return {SUCCESS: FALSE, ERROR: str(ex)}


# Get User Info
def get_user(uuid):
    try:
        user = User.objects.get(uuid=uuid)
        return {SUCCESS: TRUE, DATA: user}
    except User.DoesNotExist:
        return {SUCCESS: FALSE, ERROR: USER_NOT_FOUND}



def send_otp_email(user, otp):
    try:
        frontend_url = settings.APP_URL
        app_url = settings.APP_URL
        current_year = now().year
        email = user.email

        # Context for rendering HTML template
        name = f"{user.first_name} {user.last_name}"
        context = {
            "name": name,
            "otp": otp,
            "frontend_url": frontend_url,
            "app_url": app_url,
            "current_year": current_year
        }
        

        subject = f"Your OTP Code for TracNest"
        html_template = render_to_string("emails/email-otp.html", context)

        # Recipient list
        recipient_list = [email]

        # Create and send email
        email_message = EmailMessage(
            subject=subject,
            body=html_template,
            from_email=settings.SENDER_EMAIL,
            to=recipient_list,
        )
        email_message.content_subtype = "html"
        email_message.send()

        logger.info(f"OTP email sent successfully to {email}")
        return {"SUCCESS": True, "MESSAGE": "OTP email sent successfully."}

    except Exception as ex:
        logger.error(f"Failed to send OTP email to {email}: {ex}")
        return {"SUCCESS": False, "MESSAGE": str(ex)}


# def verify_ios_receipt(receipt: str):
#     payload = {
#         "receipt-data": receipt,
#         "password": os.environ.get("APPLE_SHARED_SECRET"),
#         "exclude-old-transactions": True
#     }

#     response = requests.post(
#         "https://buy.itunes.apple.com/verifyReceipt",
#         json=payload
#     ).json()

#     if response.get("status") == 21007:
#         response = requests.post(
#             "https://sandbox.itunes.apple.com/verifyReceipt",
#             json=payload
#         ).json()

#     return response



# def decode_apple_jws(signed_jws: str) -> dict:
#     logger.info("decode_apple_jws() called")

#     # 1️⃣ Read header
#     try:
#         header = jwt.get_unverified_header(signed_jws)
#         # logger.info("JWS header: %s", header)
#     except Exception as ex:
#         logger.error("Failed to parse JWS header: %s", str(ex))
#         raise Exception("Invalid JWS format")

    
#     cert_chain = header.get("x5c")
#     if not cert_chain:
#         # logger.error("Missing x5c in JWS header")
#         raise Exception("Missing x5c in JWS header")

#     try:
#         leaf_cert_der = base64.b64decode(cert_chain[0])
#         cert = x509.load_der_x509_certificate(
#             leaf_cert_der,
#             default_backend()
#         )
#         public_key = cert.public_key()
#         logger.info("Extracted public key from Apple certificate")
#     except Exception as ex:
#         logger.error("Failed to parse Apple certificate: %s", str(ex))
#         raise Exception("Invalid Apple certificate")

#     # 4️⃣ Verify & decode payload
#     try:
#         payload = jwt.decode(
#             signed_jws,
#             public_key,
#             algorithms=["ES256"],
#             options={
#                 "verify_aud": False,
#                 "verify_iss": False
#             }
#         )
#         logger.info("Apple JWS decoded successfully")
#         return payload
#     except Exception as ex:
#         logger.error("Failed to verify Apple JWS signature: %s", str(ex))
#         raise Exception("Invalid Apple signature")
