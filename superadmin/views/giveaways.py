from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from superadmin.forms.giveaway import GiveawayForm
from superadmin.models import Giveaways
from superadmin.views.views import superuser_required
from django.shortcuts import render, redirect
from django.contrib import messages
from utils.constants import ERROR, POST
from django_serverside_datatable.views import ServerSideDatatableView

from utils.mixins import SuperuserRequiredMixin


@login_required(login_url="admin-login")
@superuser_required
def index(request):
    try:
        return render(request, "superadmin/giveaway/index.html")
    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/giveaway"}
        return render(request, "500.html", context)


class GiveawayListView(SuperuserRequiredMixin, ServerSideDatatableView):

    columns = [
        "uuid",
        "artist__name",
        "title",
        "image",
        "url",
        "expiry_date",
        "created_at"
    ]

    def get_queryset(self):
        return Giveaways.objects.select_related("artist").all()


@login_required(login_url="admin-login")
@superuser_required
def create(request):
    try:

        if request.method == POST:

            form = GiveawayForm(request.POST, request.FILES)

            if form.is_valid():
                form.save()
                messages.success(request, "Giveaway created successfully")
                return redirect("admin-giveaway")

            else:
                messages.error(request, "Please correct the errors below.")

        else:
            form = GiveawayForm()

        return render(request, "superadmin/giveaway/create.html", {"form": form})

    except Exception as ex:
        messages.error(request, str(ex))
        context = {
            ERROR: str(ex),
            "return_url": "/admin/giveaway"
        }
        return render(request, "500.html", context)


@login_required(login_url="admin-login")
@superuser_required
def edit(request, uuid):
    try:

        giveaway = Giveaways.objects.select_related("artist").filter(uuid=uuid).first()

        if not giveaway:
            messages.error(request, "Giveaway not found")
            return redirect("admin-giveaway")

        if request.method == POST:

            form = GiveawayForm(request.POST, request.FILES, instance=giveaway)

            if form.is_valid():
                form.save()
                messages.success(request, "Giveaway updated successfully")
                return redirect("admin-giveaway")

        else:
            form = GiveawayForm(instance=giveaway)

        return render(request, "superadmin/giveaway/edit.html", {
            "form": form,
            "giveaway_details": giveaway
        })

    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/giveaway"}
        return render(request, "500.html", context)


@login_required(login_url="admin-login")
@superuser_required
def delete(request, uuid):
    try:

        giveaway = Giveaways.objects.filter(uuid=uuid).first()

        if not giveaway:
            return JsonResponse(
                {
                    "success": False,
                    "error": "Giveaway not found"
                }
            )

        giveaway.delete()

        return JsonResponse(
            {
                "success": True,
                "message": "Giveaway deleted successfully"
            }
        )   

    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/giveaway"}
        return render(request, "500.html", context)


@login_required(login_url="admin-login")
@superuser_required
def view(request, uuid):
    try:

        giveaway = Giveaways.objects.select_related("artist").filter(uuid=uuid).first()

        if not giveaway:
            messages.error(request, "Artist show not found")
            return redirect("admin-giveaway")

        return render(request, "superadmin/giveaway/view.html", {
            "giveaway": giveaway
        })

    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/giveaway"}
        return render(request, "500.html", context)