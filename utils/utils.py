from klav_music import settings
from authentication.models import Otp, User
from django.template.loader import render_to_string
from django.utils.timezone import now
from superadmin.models import AdminSettings
from utils.constants import (
    EMAIL_GENERATION_FAILED,
    EMAIL_SEND_FAILED,
    EMAIL_SENT_SUCCESS,
    MESSAGE,
    SUCCESS,
    ERROR,
    FALSE,
    TRUE
)
from django.core.mail import EmailMessage
import logging

import random
import string

logger = logging.getLogger(__name__)


logger = logging.getLogger(__name__)

    
#send invoice email
# def invoice_email_sent(email,invoice_url):
#     try:
#         if email is not None:  
#             app_url = settings.APP_URL
#             user = User.objects.get(email=email)
#             user_subscription = Subscriptions.objects.filter(user=user).order_by('-created_at').first()
#             context = {
#                 "email": email,
#                 "app_url": app_url,
#                 "user": user,
#                 "user_subscription": user_subscription,
#                 "invoice_url": invoice_url
#             }
            
#             subject = "Invoice Sent"
#             html_template = render_to_string("invoice-email-sent.html", context)
#             recipient_list = [email]

#             email_message = EmailMessage(
#                 subject=subject,
#                 body=html_template,
#                 from_email=settings.SENDER_EMAIL,
#                 to=recipient_list,
#             )
#             email_message.content_subtype = "html"
#             email_message.send()

#             return {SUCCESS: True, MESSAGE: EMAIL_SENT_SUCCESS}
        
#         return {SUCCESS: False, ERROR: EMAIL_GENERATION_FAILED}
    
#     except Exception as ex:
#         logger.exception("Failed to send invoice email")
#         return {SUCCESS: False, ERROR: EMAIL_SEND_FAILED}
    
    
# def cancelation_email_sent(email):
#     try:
#         if email is not None:  
#             app_url = settings.APP_URL
#             user = User.objects.get(email=email)
#             user_subscription = Subscriptions.objects.filter(user=user).order_by('-created_at').first()
#             context = {
#                 "email": email,
#                 "app_url": app_url,
#                 "user": user,
#                 "user_subscription": user_subscription,
#             }
            
#             subject = "Your Subscription is Cancelled"
#             html_template = render_to_string("cancel-subscription.html", context)
#             recipient_list = [email]

#             email_message = EmailMessage(
#                 subject=subject,
#                 body=html_template,
#                 from_email=settings.SENDER_EMAIL,
#                 to=recipient_list,
#             )
#             email_message.content_subtype = "html"
#             email_message.send()

#             return {SUCCESS: TRUE, MESSAGE: EMAIL_SENT_SUCCESS}
        
#         return {SUCCESS: FALSE, ERROR: EMAIL_GENERATION_FAILED}
    
#     except Exception as ex:
#         logger.exception("Failed to send cancelation email")
#         return {SUCCESS: FALSE, ERROR: EMAIL_SEND_FAILED}
    
    
# Send password reset token on user email
def send_password_reset_token(token, email):
    try:
        subject = "Password Reset Token"
        app_url = settings.APP_URL
        reset_password_link = f"{settings.RESET_PASSWORD_LINK}/{token}"
        context = {
            "reset_password_link": reset_password_link,
            "email": email,
            "app_url": app_url,
        }
        html_template = render_to_string("password-reset-email.html", context)

        email_message = EmailMessage(
            subject=subject,
            body=html_template,
            from_email=settings.SENDER_EMAIL,
            to=[email],
        )
        
        email_message.content_subtype = "html" 
        is_sent = email_message.send() 
        logger.info(f"method:send_password_reset_token, is_sent:{is_sent}")
        if is_sent:
            return TRUE
        return FALSE
    except Exception as ex:
        logger.info(f"status:failed, method:send_password_reset_token, error:{str(ex)}")
        return FALSE


    
    

def send_welcome_email(name, email):
    try:
        if email is not None:
            app_url = settings.APP_URL
            current_year = now().year

            context = {
                "first_name": name,
                "email": email,
                "app_url": app_url,
                "current_year": current_year,
            }

            subject = "Welcome to TracNest!"
            html_template = render_to_string("welcome-email.html", context)
            recipient_list = [email]

            email_message = EmailMessage(
                subject=subject,
                body=html_template,
                from_email=settings.SENDER_EMAIL,
                to=recipient_list,
            )
            email_message.content_subtype = "html"
            email_message.send()

            return {SUCCESS: TRUE, MESSAGE: EMAIL_SENT_SUCCESS}

        return {SUCCESS: FALSE, ERROR: EMAIL_GENERATION_FAILED}

    except Exception as ex:
        print(f"Error sending welcome email: {ex}")
        return {SUCCESS: FALSE, ERROR: EMAIL_SEND_FAILED}

    
    
# email for subscription billings and other where needs to use
def send_email_to(name, email, subject, message):
    try:
        app_url = settings.APP_URL
        current_year = now().year
        context = {
            "name": name,
            "message":message,
            "app_url": app_url,
            "current_year": current_year
        }
        subject = subject
        html_template = render_to_string("common-email-details.html", context)
        recipient_list = [email]

        email_message = EmailMessage(
            subject=subject,
            body=html_template,
            from_email=settings.SENDER_EMAIL,
            to=recipient_list,
        )
        email_message.content_subtype = "html"
        email_message.send()
        return {SUCCESS: TRUE, MESSAGE: EMAIL_SENT_SUCCESS}
    except Exception as ex:
        logger.error(f"Failed to send device detected email: {str(ex)}")
        return {SUCCESS: FALSE, ERROR: EMAIL_SEND_FAILED}
    
    

# Generate random string
def generate_random_string(length):
    try:
        letters = string.ascii_letters
        code = "".join(random.choice(letters) for i in range(length))
        return code
    except Exception as ex:
        return None
    
# contact us email from page
def send_contact_us_email(name, email, message):
    try:
        app_url = settings.APP_URL
        logo_url = settings.LOGO_URL
        current_year = now().year

        context = {
            "name": name,
            "email": email,
            "message": message,
            "app_url": app_url,
            "logo_url":logo_url,
            "current_year": current_year
        }

        subject = f"New Contact Us Message from {name}"
        html_template = render_to_string("emails/contact-support-email.html", context)

        recipient_list = [email]

        email_message = EmailMessage(
            subject=subject,
            body=html_template,
            from_email=settings.SENDER_EMAIL,
            to=recipient_list,
        )
        email_message.content_subtype = "html"
        email_message.send()


        # admin email
        admin_subject = f"New Contact Request from {name}"
        admin_html = render_to_string("emails/admin-contact-notify-email.html", context)

        admin_email = EmailMessage(
            subject=admin_subject,
            body=admin_html,
            from_email=settings.SENDER_EMAIL,
            to=[settings.SENDER_EMAIL],
        )
        admin_email.content_subtype = "html"
        admin_email.send()
        return {SUCCESS: TRUE, MESSAGE: EMAIL_SENT_SUCCESS}

    except Exception as ex:
        logger.error(f"Failed to send contact us email: {ex}")
        return {SUCCESS: False, MESSAGE: str(ex)}
    
    
def generate_otp(length=6):
    try:
        characters = string.digits
        otp = "".join(random.choice(characters) for _ in range(length))
        # print(f"otp ================ {otp}")
        return otp
    except Exception as ex:
        return None
    
    
def auth_generate_otp(user, otp):
    try:
        Otp.objects.filter(user=user).delete()
        get_otp = Otp.objects.create(user=user, otp=otp)  
        return get_otp
    except Exception as ex:
        None

def get_settings(key):
    try:
        setting = AdminSettings.objects.get(meta_key=key)
        return setting.meta_value
    except Exception as ex:
        return None

def clear_user_cache(user_id):
    cache_key_pattern = f"user_{user_id}_*"
    
    # If using Redis (recommended)
    from django_redis import get_redis_connection
    redis_conn = get_redis_connection("default")
    
    keys = redis_conn.keys(cache_key_pattern)
    if keys:
        redis_conn.delete(*keys)