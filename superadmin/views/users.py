from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from ai_flow.models import UserTokenUsage
from superadmin.views.views import superuser_required
from django.shortcuts import render, redirect
from django.contrib import messages
from utils.constants import (ERROR, MESSAGE, SUCCESS, USER_NOT_FOUND, USER_STATUS_CHANGED_SUCCESS)
from django_serverside_datatable.views import ServerSideDatatableView
from authentication.models import User
from django.db.models import F, Value, Q
from django.db.models.functions import Concat
from utils.mixins import SuperuserRequiredMixin
from utils.utils import send_email_to

from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404
from django.db.models import Sum

@login_required(login_url="admin-login")
@superuser_required
def index(request):
    try:
        return render(request, 'superadmin/users/index.html')
    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/users"}
        return render(request, '500.html', context)
    
class UsersListView(SuperuserRequiredMixin, ServerSideDatatableView):
    columns = [
        "uuid",
        "name",
        "username",
        "email",
        "is_active",
        "device_type",
        "date_joined",
        "last_login"
    ]

    def get_queryset(self):
        queryset = User.objects.exclude(is_superuser=True)
        return queryset

@login_required(login_url="admin-login")
@superuser_required
def view(request, uuid):
    try:
        user = User.objects.filter(uuid=uuid).first()
        if not user:
            messages.error(request, USER_NOT_FOUND)
            return redirect('admin-users')
        
        token_usage = UserTokenUsage.objects.filter(user=user)
        token_summary = token_usage.aggregate(
            total_input=Sum('input_token'),
            total_output=Sum('output_token'),
            total_tokens=Sum('input_token') + Sum('output_token')
        )
        total_messages = token_usage.count()

        last_usage = token_usage.order_by('-created_at').first()
        
        last_usage_time = last_usage.created_at if last_usage else None
        
        return render(request, 'superadmin/users/view.html', {
            'user_details': user, 
            'token_summary': token_summary,
            'total_messages': total_messages,
            'last_usage_time': last_usage_time
        })
    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/users"}
        return render(request, '500.html', context)


# Edit Status
@login_required(login_url="admin-login")
@superuser_required
@require_POST
def status(request, uuid):
    try:
        # ✅ Get user safely
        user = get_object_or_404(User, uuid=uuid)

        # ✅ Get status from request
        status_value = request.POST.get("status")

        # Convert string → boolean
        is_block = str(status_value).lower() == "true"

        # ✅ Update user status
        user.is_active = is_block
        user.save()

        # ✅ Email content
        if is_block:
            subject = "Account Blocked"
            message = (
                f"Dear {user.get_full_name()},\n\n"
                "Your account has been temporarily blocked by the administrator.\n"
                "You no longer have access to log in or use the platform.\n\n"
                "If you have any questions, please contact support.\n\n"
                "Regards,\nThe Team"
            )
        else:
            subject = "Account Unblocked"
            message = (
                f"Dear {user.get_full_name()},\n\n"
                "Your account has been successfully unblocked by the administrator.\n"
                "You can now log in and access your account as usual.\n\n"
                "Welcome back!\n\n"
                "Regards,\nThe Team"
            )

        # ✅ Send email
        send_email_to(user.get_full_name(), user.email, subject, message)

        return JsonResponse(
            {
                SUCCESS: True,
                MESSAGE: USER_STATUS_CHANGED_SUCCESS
            },
            status=200
        )

    except Exception as ex:
        print(ex)
        return JsonResponse(
            {
                SUCCESS: False,
                ERROR: str(ex)
            },
            status=500
        )
    except Exception as ex:
        messages.error(request, ex)        
        context = {ERROR: str(ex), "return_url": f"/admin/users"}
        return render(request, "500.html", context)