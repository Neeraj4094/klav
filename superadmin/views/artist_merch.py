from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from superadmin.forms.artist_merch import ArtistMerchForm
from superadmin.models import ArtistMerch
from superadmin.views.views import superuser_required
from django.shortcuts import get_object_or_404, render, redirect
from django.contrib import messages
from utils.constants import ERROR, MESSAGE, POST, SUCCESS
from django_serverside_datatable.views import ServerSideDatatableView
from utils.mixins import SuperuserRequiredMixin


@login_required(login_url="admin-login")
@superuser_required
def index(request):
    try:
        return render(request, "superadmin/artist_merch/index.html")
    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/artist_merch"}
        return render(request, "500.html", context)


class ArtistMerchListView(SuperuserRequiredMixin, ServerSideDatatableView):

    columns = [
        "uuid",
        "artist__name",
        "title",
        "image",
        "price",
        "in_stock",
        "created_at"
    ]

    def get_queryset(self):
        return ArtistMerch.objects.select_related("artist").all()


@login_required(login_url="admin-login")
@superuser_required
def create(request):
    try:

        if request.method == POST:

            form = ArtistMerchForm(request.POST, request.FILES)

            if form.is_valid():
                obj = form.save(commit=False)

                if 'image' in request.FILES:
                    obj.image = request.FILES['image']

                obj.save()
                messages.success(request, "Artist merch created successfully")
                return redirect("admin-artist_merch")

            else:
                messages.error(request, "Please correct the errors below.")

        else:
            form = ArtistMerchForm()

        return render(request, "superadmin/artist_merch/create.html", {"form": form})

    except Exception as ex:
        messages.error(request, str(ex))
        context = {
            ERROR: str(ex),
            "return_url": "/admin/artist_merch"
        }
        return render(request, "500.html", context)


@login_required(login_url="admin-login")
@superuser_required
def edit(request, uuid):
    try:

        artist_merch = get_object_or_404(ArtistMerch, uuid=uuid)

        if request.method == POST:

            form = ArtistMerchForm(request.POST, request.FILES, instance=artist_merch)

            if form.is_valid():
                obj = form.save(commit=False)

                # ✅ IMPORTANT: ensure image is updated if provided
                if 'image' in request.FILES:
                    obj.image = request.FILES['image']

                obj.save()
                messages.success(request, "Artist merch updated successfully")
                return redirect("admin-artist_merch")

        else:
            form = ArtistMerchForm(instance=artist_merch)

        return render(request, "superadmin/artist_merch/edit.html", {
            "form": form,
            "artist_merch_details": artist_merch
        })

    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/artist_merch"}
        return render(request, "500.html", context)


@login_required(login_url="admin-login")
@superuser_required
def delete(request, uuid):
    try:

        artist_merch = ArtistMerch.objects.filter(uuid=uuid).first()

        if not artist_merch:
            return JsonResponse({
                "success": False,
                "error": "Artist merch not found"
            })

        artist_merch.delete()

        return JsonResponse({
            "success": True,
            "message": "Artist merch deleted successfully"
        })

    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/artist_merch"}
        return render(request, "500.html", context)


@login_required(login_url="admin-login")
@superuser_required
def view(request, uuid):
    try:

        artist_merch = ArtistMerch.objects.select_related("artist").filter(uuid=uuid).first()

        if not artist_merch:
            messages.error(request, "Artist show not found")
            return redirect("admin-artist_merch")

        return render(request, "superadmin/artist_merch/view.html", {
            "artist_merch_details": artist_merch
        })

    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/artist_merch"}
        return render(request, "500.html", context)