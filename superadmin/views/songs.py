from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from superadmin.forms.songs import SongsCreationForm
from superadmin.models import Song
from superadmin.views.views import superuser_required
from django.shortcuts import render, redirect
from django.contrib import messages
from utils.constants import ERROR, FALSE, POST, SONG_NOT_FOUND, SONGS_CREATED_SUCCESS, SONGS_DELETED_SUCCESS, SONGS_UPDATED_SUCCESS, SUCCESS, TRUE
from django_serverside_datatable.views import ServerSideDatatableView

from utils.mixins import SuperuserRequiredMixin


@login_required(login_url="admin-login")
@superuser_required
def index(request):
    try:
        return render(request, 'superadmin/songs/index.html')
    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/songs"}
        return render(request, '500.html', context)


class SongsListView(SuperuserRequiredMixin, ServerSideDatatableView):

    columns = [
        "uuid",
        "title",
        "artist__name",
        "album",
        "release_date",
        "image",
        "created_at",
        'file',
    ]

    def get_queryset(self):
        return Song.objects.select_related("artist").all().order_by("-created_at")


@login_required(login_url="admin-login")
@superuser_required
def create(request):
    try:
        if request.method == POST:
            form = SongsCreationForm(request.POST, request.FILES)
            if form.is_valid():
                form.save()
                messages.success(request, SONGS_CREATED_SUCCESS)
                return redirect('admin-songs')

        else:
            form = SongsCreationForm()

        return render(request, 'superadmin/songs/create.html', {'form': form})
    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/songs"}
        return render(request, '500.html', context)

@login_required(login_url="admin-login")
@superuser_required
def edit(request, uuid):
    try:
        song = Song.objects.filter(uuid=uuid).first()

        if not song:
            messages.error(request, SONG_NOT_FOUND)
            return redirect('admin-songs')

        if request.method == POST:

            form = SongsCreationForm(request.POST, request.FILES, instance=song)

            if form.is_valid():
                form.save()
                messages.success(request, SONGS_UPDATED_SUCCESS)
                return redirect('admin-songs')

        else:
            form = SongsCreationForm(instance=song)

        return render(request, 'superadmin/songs/edit.html', {
            'form': form,
            'song_details': song
        })
    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/songs"}
        return render(request, '500.html', context)
    
@login_required(login_url="admin-login")
@superuser_required
def delete(request, uuid):
    try:
        song = Song.objects.filter(uuid=uuid).first()

        if not song:
           return JsonResponse({
                SUCCESS: FALSE,
                ERROR: SONG_NOT_FOUND
           })

        song.delete()
        return JsonResponse({
            SUCCESS:TRUE, 
            "message": SONGS_DELETED_SUCCESS
            })
    
    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/songs"}
        return render(request, '500.html', context)

@login_required(login_url="admin-login")
@superuser_required
def view(request, uuid):
    try:
        song = Song.objects.select_related("artist").filter(uuid=uuid).first()

        if not song:
            messages.error(request, SONG_NOT_FOUND)
            return redirect('admin-songs')

        return render(request, 'superadmin/songs/view.html', {
            'song_details': song
        })

    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/songs"}
        return render(request, '500.html', context)