from django.urls import path

from authentication.web import views

urlpatterns = [
    path("admin/login", views.auth_login, name="admin-login"),
    path("admin/logout", views.auth_logout, name="admin-logout"),
    path("profile", views.profile, name="profile"),
]