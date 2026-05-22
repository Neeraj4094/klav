from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from superadmin.forms.artist_links import ArtistLinkForm
from superadmin.models import ArtistLink
from superadmin.views.views import superuser_required
from django.shortcuts import render, redirect
from django.contrib import messages
from utils.constants import ERROR, FALSE, MESSAGE, POST, SUCCESS, TRUE
from django_serverside_datatable.views import ServerSideDatatableView
from utils.mixins import SuperuserRequiredMixin


@login_required(login_url="admin-login")
@superuser_required
def index(request):
    try:
        return render(request, "superadmin/artist_links/index.html")
    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/artist_links"}
        return render(request, "500.html", context)


class ArtistLinkListView(SuperuserRequiredMixin, ServerSideDatatableView):

    columns = [
        "uuid",
        "artist__name",
        "platform",
        "url",
        "label",
        "created_at"
    ]

    def get_queryset(self):
        return ArtistLink.objects.select_related("artist").all()


@login_required(login_url="admin-login")
@superuser_required
def create(request):
    try:

        if request.method == POST:

            form = ArtistLinkForm(request.POST)

            if form.is_valid():
                form.save()
                messages.success(request, "Artist link created successfully")
                return redirect("admin-artist_links")

            else:
                messages.error(request, "Please correct the errors below.")

        else:
            form = ArtistLinkForm()

        return render(request, "superadmin/artist_links/create.html", {"form": form})

    except Exception as ex:
        messages.error(request, str(ex))
        context = {
            ERROR: str(ex),
            "return_url": "/admin/artist_links"
        }
        return render(request, "500.html", context)


@login_required(login_url="admin-login")
@superuser_required
def edit(request, uuid):
    try:

        artist_links = ArtistLink.objects.select_related("artist").filter(uuid=uuid).first()

        if not artist_links:
            messages.error(request, "Artist Link not found")
            return redirect("admin-artist_links")

        if request.method == POST:

            form = ArtistLinkForm(request.POST, instance=artist_links)

            if form.is_valid():
                form.save()
                messages.success(request, "Artist link updated successfully")
                return redirect("admin-artist_links")

        else:
            form = ArtistLinkForm(instance=artist_links)

        return render(request, "superadmin/artist_links/edit.html", {
            "form": form,
            "artist_links_details": artist_links
        })

    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/artist_links"}
        return render(request, "500.html", context)


@login_required(login_url="admin-login")
@superuser_required
def delete(request, uuid):
    try:

        artist_links = ArtistLink.objects.filter(uuid=uuid).first()

        if not artist_links:
            return JsonResponse({
                SUCCESS: FALSE,
                ERROR: "Artist link not found"
            })

        artist_links.delete()

        return JsonResponse({
            SUCCESS: TRUE,
            MESSAGE: "Artist link deleted successfully"
        })

    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/artist_links"}
        return render(request, "500.html", context)


@login_required(login_url="admin-login")
@superuser_required
def view(request, uuid):
    try:

        artist_links = ArtistLink.objects.select_related("artist").filter(uuid=uuid).first()

        if not artist_links:
            messages.error(request, "Artist show not found")
            return redirect("admin-artist_links")

        return render(request, "superadmin/artist_links/view.html", {
            "artist_links_details": artist_links
        })

    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/artist_links"}
        return render(request, "500.html", context)