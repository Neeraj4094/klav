from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.utils.decorators import method_decorator
from django.contrib.auth.decorators import login_required
from django.contrib import messages

class SuperuserRequiredMixin:
    """Mixin to restrict access to superusers only."""
    
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("admin-login")
        if not request.user.is_superuser:
            messages.error(request, "You do not have permission to access this page.")
            return redirect("admin-login")
        return super().dispatch(request, *args, **kwargs)