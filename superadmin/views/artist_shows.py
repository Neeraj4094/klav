from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from superadmin.forms.artist_shows import ArtistShowsCreationForm
from superadmin.models import ArtistShows
from superadmin.views.views import superuser_required
from django.shortcuts import render, redirect
from django.contrib import messages
from utils.constants import ERROR, POST
from django_serverside_datatable.views import ServerSideDatatableView

from utils.mixins import SuperuserRequiredMixin
from django.db.models import Case, When, Value, CharField
from django.utils import timezone

@login_required(login_url="admin-login")
@superuser_required
def index(request):
    try:
        return render(request, "superadmin/artist_shows/index.html")
    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/artist_shows"}
        return render(request, "500.html", context)


class ArtistShowsListView(SuperuserRequiredMixin, ServerSideDatatableView):

    columns = [
        "uuid",
        "artist__name",
        "venue",
        "city",
        "country",
        "event_date",
        "current_status",
        "image",
        "created_at",
        "expired_status",
    ]

    def get_queryset(self):
        now = timezone.now()

        return ArtistShows.objects.select_related("artist").annotate(
            expired_status=Case(
                When(event_date__lt=now, then=Value("Expired")),
                default=Value("Upcoming"),
                output_field=CharField(),
            )
        )


@login_required(login_url="admin-login")
@superuser_required
def create(request):
    try:

        if request.method == POST:

            form = ArtistShowsCreationForm(request.POST, request.FILES)

            if form.is_valid():
                form.save()
                messages.success(request, "Artist show created successfully")
                return redirect("admin-artist_shows")

            else:
                messages.error(request, "Please correct the errors below.")

        else:
            form = ArtistShowsCreationForm()

        return render(request, "superadmin/artist_shows/create.html", {"form": form})

    except Exception as ex:
        messages.error(request, str(ex))
        context = {
            ERROR: str(ex),
            "return_url": "/admin/artist_shows"
        }
        return render(request, "500.html", context)


@login_required(login_url="admin-login")
@superuser_required
def edit(request, uuid):
    try:

        artist_shows = ArtistShows.objects.select_related("artist").filter(uuid=uuid).first()

        if not artist_shows:
            messages.error(request, "Artist show not found")
            return redirect("admin-artist_shows")

        if request.method == POST:

            form = ArtistShowsCreationForm(request.POST, request.FILES, instance=artist_shows)

            if form.is_valid():
                form.save()
                messages.success(request, "Artist show updated successfully")
                return redirect("admin-artist_shows")

        else:
            form = ArtistShowsCreationForm(instance=artist_shows)

        return render(request, "superadmin/artist_shows/edit.html", {
            "form": form,
            "artist_shows_details": artist_shows
        })

    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/artist_shows"}
        return render(request, "500.html", context)


@login_required(login_url="admin-login")
@superuser_required
def delete(request, uuid):
    try:

        artist_shows = ArtistShows.objects.filter(uuid=uuid).first()

        if not artist_shows:
            return JsonResponse({
                "success": False,
                "error": "Artist show not found"
            })

        artist_shows.delete()
        return JsonResponse({
            "success": True,
            "message": "Artist show deleted successfully"
        })

    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/artist_shows"}
        return render(request, "500.html", context)


@login_required(login_url="admin-login")
@superuser_required
def view(request, uuid):
    try:

        artist_shows = ArtistShows.objects.select_related("artist").filter(uuid=uuid).first()

        if not artist_shows:
            messages.error(request, "Artist show not found")
            return redirect("admin-artist_shows")

        return render(request, "superadmin/artist_shows/view.html", {
            "artist_shows_details": artist_shows
        })

    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/artist_shows"}
        return render(request, "500.html", context)