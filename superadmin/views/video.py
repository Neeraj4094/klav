from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from superadmin.forms.video import VideoForm
from superadmin.models import Giveaways, Video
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
        return render(request, "superadmin/video/index.html")
    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/video"}
        return render(request, "500.html", context)


class VideoListView(SuperuserRequiredMixin, ServerSideDatatableView):

    columns = [
        "uuid",
        "artist__name",
        "title",
        "thumbnail",
        "url",
        "duration",
        "created_at"
    ]

    def get_queryset(self):
        return Video.objects.select_related("artist").all()


@login_required(login_url="admin-login")
@superuser_required
def create(request):
    try:

        if request.method == POST:

            form = VideoForm(request.POST, request.FILES)

            if form.is_valid():
                form.save()
                messages.success(request, "Video created successfully")
                return redirect("admin-video")

            else:
                messages.error(request, "Please correct the errors below.")

        else:
            form = VideoForm()

        return render(request, "superadmin/video/create.html", {"form": form})

    except Exception as ex:
        messages.error(request, str(ex))
        context = {
            ERROR: str(ex),
            "return_url": "/admin/video"
        }
        return render(request, "500.html", context)


@login_required(login_url="admin-login")
@superuser_required
def edit(request, uuid):
    try:
        video = Video.objects.select_related("artist").filter(uuid=uuid).first()

        if not video:
            messages.error(request, "Video not found")
            return redirect("admin-video")

        if request.method == POST:

            form = VideoForm(request.POST, request.FILES, instance=video)

            if form.is_valid():
                video_type = form.cleaned_data.get("video_type")
                if video_type == "url" and video.video_file:
                    video.video_file.delete(save=False)
                    video.video_file = None

                if video_type == "file" and video.url:
                    video.url = None

                form.save()
                messages.success(request, "Video updated successfully")
                return redirect("admin-video")

        else:
            form = VideoForm(instance=video)

        return render(request, "superadmin/video/edit.html", {
            "form": form,
            "video_details": video
        })

    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/video"}
        return render(request, "500.html", context)


@login_required(login_url="admin-login")
@superuser_required
def delete(request, uuid):
    try:

        video = Video.objects.filter(uuid=uuid).first()

        if not video:
           return JsonResponse(
                {
                    "success": False,
                    "error": "Video not found"
                })

        video.delete()

        return JsonResponse(
            {
                "success": True,
                "message": "Video deleted successfully"
            }
        )

    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/video"}
        return render(request, "500.html", context)


@login_required(login_url="admin-login")
@superuser_required
def view(request, uuid):
    try:

        video = Video.objects.select_related("artist").filter(uuid=uuid).first()

        if not video:
            messages.error(request, "Artist show not found")
            return redirect("admin-video")

        return render(request, "superadmin/video/view.html", {
            "video": video
        })

    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/video"}
        return render(request, "500.html", context)