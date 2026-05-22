from django.contrib.auth.decorators import login_required
from superadmin.models import Artist
from superadmin.views.views import superuser_required
from django.shortcuts import render, redirect
from django.contrib import messages
from utils.constants import (ARTIST_CREATED_SUCCESS, ARTIST_NOT_FOUND, ERROR,)
from django_serverside_datatable.views import ServerSideDatatableView

from django.db.models import F, Value, Q
from django.db.models.functions import Concat

from utils.mixins import SuperuserRequiredMixin

@login_required(login_url="admin-login")
@superuser_required
def index(request):
    try:
        return render(request, 'superadmin/artist/index.html')
    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/artist"}
        return render(request, '500.html', context)
    
class ArtistsListView(SuperuserRequiredMixin, ServerSideDatatableView):
    columns = [
        "uuid",
        "name",
        "bio",
        "avatar",
        "country",
        "created_at"
    ]

    def get_queryset(self):
        queryset = Artist.objects.all().order_by("-created_at")
        return queryset


@login_required(login_url="admin-login")
@superuser_required
def view(request, uuid):
    try:
        artist = Artist.objects.filter(uuid=uuid).first()
        if not artist:
            messages.error(request, ARTIST_NOT_FOUND)
            return redirect('admin-artists')
        return render(request, 'superadmin/artist/view.html', {'artist_details': artist})
    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/artist"}
        return render(request, '500.html', context)