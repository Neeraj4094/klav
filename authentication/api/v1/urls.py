from django.contrib import admin
from django.urls import path
from authentication.api.v1 import views


urlpatterns = [
    
    # authentication
    path("auth/login", views.UserLoginAPIView.as_view(), name="login"),
    path("auth/register", views.UserRegistrationView.as_view(), name="register"),
    path("auth/verify-otp", views.UserVerificationView.as_view(), name="verify-otp"),
    path("auth/resend-otp", views.ResendVerificationView.as_view(), name="resend-otp"),
    path("auth/logout", views.LogoutAPIView.as_view(), name="logout"),
    path("auth/forget-password", views.ForgetResetRequestView.as_view(),name="forget-password"),
    path("auth/forget-resend-otp", views.ForgetResendVerificationView.as_view(), name="forget-resend-otp"),
    path("auth/forget/password/verify/otp", views.ForgetResetPasswordVerifyOtpView.as_view(),name="forget-password-verify-otp-view"),
    path("auth/reset-password/<str:token>", views.ResetPasswordApiView.as_view(), name="reset-password-view"),
    
    # contact us email
    path('contact/email/send', views.ContactUsEmailSendApiView.as_view(), name="contact-email-send"),
    
    # user profile settings
    path('manage-profile', views.UserManageProfileApiView.as_view(), name="user-manage-profile"),   
    path('change-password', views.UserProfileChangePasswordApiView.as_view(), name="user-change-profile"),   
    

    
]