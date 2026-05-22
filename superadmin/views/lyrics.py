from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from superadmin.forms.lyrics import LyricsCreationForm
from superadmin.models import Lyrics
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
        return render(request, 'superadmin/lyrics/index.html')
    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/lyrics"}
        return render(request, '500.html', context)


class LyricsListView(SuperuserRequiredMixin, ServerSideDatatableView):

    columns = [
        "uuid",
        "song__title",
        "language",
        "created_at"
    ]

    def get_queryset(self):
        return Lyrics.objects.select_related("song").all()


@login_required(login_url="admin-login")
@superuser_required
def create(request):
    try:
        if request.method == POST:
            form = LyricsCreationForm(request.POST)
            if form.is_valid():
                form.save()
                messages.success(request, "Lyrics created successfully")
                return redirect("admin-lyrics")
            else:
                messages.error(request, "Please correct the errors below.")
        else:
            form = LyricsCreationForm()
        return render(request, "superadmin/lyrics/create.html", {"form": form})
    except Exception as ex:
        messages.error(request, str(ex))
        context = {
            ERROR: str(ex),
            "return_url": "/admin/lyrics"
        }
        return render(request, "500.html", context)


@login_required(login_url="admin-login")
@superuser_required
def edit(request, uuid):
    try:

        lyrics = Lyrics.objects.select_related("song").filter(uuid=uuid).first()

        if not lyrics:
            messages.error(request, "Lyrics not found")
            return redirect("admin-lyrics")

        if request.method == POST:

            form = LyricsCreationForm(request.POST, instance=lyrics)

            if form.is_valid():
                form.save()

                messages.success(request, "Lyrics updated successfully")
                return redirect("admin-lyrics")

        else:
            form = LyricsCreationForm(instance=lyrics)

        return render(request, "superadmin/lyrics/edit.html", {
            "form": form,
            "lyrics_details": lyrics
        })

    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/lyrics"}
        return render(request, "500.html", context)


@login_required(login_url="admin-login")
@superuser_required
def delete(request, uuid):
    try:
        lyrics = Lyrics.objects.filter(uuid=uuid).first()
        if not lyrics:
            return JsonResponse(
                {
                    "success": False,
                    "error": "Lyrics not found"
                })
        
        lyrics.delete()
        return JsonResponse(
            {
                "success": True,
                "message": "Lyrics deleted successfully"
            }
        )
    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/lyrics"}
        return render(request, "500.html", context)


@login_required(login_url="admin-login")
@superuser_required
def view(request, uuid):
    try:

        lyrics = Lyrics.objects.select_related("song").filter(uuid=uuid).first()

        if not lyrics:
            messages.error(request, "Lyrics not found")
            return redirect("admin-lyrics")

        return render(request, "superadmin/lyrics/view.html", {
            "lyrics_details": lyrics
        })

    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/lyrics"}
        return render(request, "500.html", context)