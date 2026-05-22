from django.contrib.auth.decorators import login_required
from core.api.v1.rag import rebuild_and_reindex
from klav_music import settings
from superadmin.forms.artist_personal_info import ArtistPersonalInfoForm
from superadmin.models import Artist, PersonalDetails
from superadmin.views.views import superuser_required
from django.shortcuts import render, redirect
from utils.constants import POST
from utils.logger import log_info
from utils.mixins import SuperuserRequiredMixin
from django_serverside_datatable.views import ServerSideDatatableView
from django.contrib import messages
import subprocess

ARTIST_UUID = settings.ARTIST_UUID

# @login_required(login_url="admin-login")
# @superuser_required
# def index(request):
#     try:
#         return render(request, 'superadmin/artist_personal_info/index.html')
#     except Exception as ex:
#         context = {"error": str(ex), 'return_url': "/admin/artist-personal-info"}
#         return render(request, '500.html', context)

# class PersonalDetailsListView(SuperuserRequiredMixin, ServerSideDatatableView):
#     columns = [
#         'uuid',
#         'artist__name',
#         'details',
#         'created_at',
#         'updated_at'
#     ]

#     def get_queryset(self):
#         return PersonalDetails.objects.select_related('artist').order_by('-created_at')
    
@login_required(login_url="admin-login")
@superuser_required
def create(request):
    try:
        artist = Artist.objects.filter(uuid=ARTIST_UUID).first()
        if not artist:
            messages.error(request, "Artist not found")
            return redirect('admin-artist-personal-info')

        form = ArtistPersonalInfoForm(request.POST or None)

        if request.method == "POST":
            if form.is_valid():
                obj = form.save(commit=False)
                obj.artist = artist   # 🔥 REQUIRED
                obj.save()

                rebuild_and_reindex()
                messages.success(request, "Details added successfully")
                return redirect('admin-artist-personal-info')
            else:
                messages.error(request, "Please correct the errors below.")
        return render(request, 'superadmin/artist_personal_info/create.html', {'form': form})

    except Exception as ex:
        context = {"error": str(ex), 'return_url': '/admin/artist-personal-info'}
        return render(request, '500.html', context)
    
@login_required(login_url="admin-login")
@superuser_required
def edit(request, uuid=ARTIST_UUID):
    try:
        artist = Artist.objects.filter(uuid=ARTIST_UUID).first()
        if not artist:
            messages.error(request, "Artist not found")
            return redirect('admin-artist-personal-info-manage')
        
        personal_detail = PersonalDetails.objects.filter(uuid=uuid).first()
        if not personal_detail:
            messages.error(request, "Personal detail not found")
            return redirect('admin-artist-personal-info')

        form = ArtistPersonalInfoForm(request.POST or None, instance=personal_detail)

        if request.method == POST:
            if form.is_valid():
                obj = form.save(commit=False)
                obj.artist = artist   # 🔥 CRITICAL LINE
                obj.save()
                rebuild_and_reindex()
                subprocess.Popen(
                    ["/usr/local/bin/restart_gunicorn.sh"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    close_fds=True
                )
                messages.success(request, "Personal detail updated successfully")
                return redirect('admin-artist-personal-info')
            else:
                messages.error(request, "Please correct the errors below.")

        return render(request, 'superadmin/artist_personal_info/edit.html', {'form': form, 'personal_detail': personal_detail})

    except Exception as ex:
        context = {"error": str(ex), 'return_url': '/admin/artist-personal-info'}
        return render(request, '500.html', context)
    
@login_required(login_url="admin-login")
@superuser_required
def edit_artist_details(request):
    try:
        artist = Artist.objects.filter(uuid=ARTIST_UUID).first()
        if not artist:
            messages.error(request, "Artist not found")
            return redirect('admin-artist-personal-info-manage')
        
        personal_detail = PersonalDetails.objects.filter(artist=artist).first()

        if not personal_detail:
            artist = Artist.objects.filter(uuid=ARTIST_UUID).first()
            personal_detail = PersonalDetails(artist=artist)

        form = ArtistPersonalInfoForm(request.POST or None, instance=personal_detail)

        if request.method == "POST":
            if form.is_valid():
                obj = form.save(commit=False)
                obj.artist = artist   # 🔥 CRITICAL LINE
                obj.save()
                rebuild_and_reindex()
                subprocess.Popen(
                    ["/usr/local/bin/restart_gunicorn.sh"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    close_fds=True
                )
                messages.success(request, "Personal details saved successfully")
                return redirect('admin-artist-personal-info-manage')
            else:
                messages.error(request, "Please correct the errors below.")

        return render(request, 'superadmin/artist_personal_info/edit_single_artist.html', {
            'form': form,
            'personal_detail': personal_detail,
            'is_new': personal_detail.pk is None
        })

    except Exception as ex:
        import traceback
        error_details = traceback.format_exc()  # ← full traceback
        print("=============== ERROR ===============")
        print(error_details)
        print("=====================================")
        log_info(f"Error in edit_artist_details: {error_details}")  # ← log full error
        context = {"error": error_details, 'return_url': '/admin/artist-personal-info/manage'}  # ← show full error
        return render(request, '500.html', context)
    
# @login_required(login_url="admin-login")
# @superuser_required
# def delete(request, uuid):
#     try:
#         personal_detail = PersonalDetails.objects.filter(uuid=uuid).first()
#         if not personal_detail:
#             messages.error(request, "Personal detail not found")
#             return redirect('admin-artist-personal-info')

#         personal_detail.delete()
#         messages.success(request, "Personal detail deleted successfully")
#         return redirect('admin-artist-personal-info')

#     except Exception as ex:
#         context = {"error": str(ex), 'return_url': '/admin/artist-personal-info'}
#         return render(request, '500.html', context)
    
# @login_required(login_url="admin-login")
# @superuser_required
# def view(request, uuid):
#     try:
#         personal_detail = PersonalDetails.objects.filter(uuid=uuid).first()
#         if not personal_detail:
#             messages.error(request, "Personal detail not found")
#             return redirect('admin-artist-personal-info')

#         return render(request, 'superadmin/artist_personal_info/view.html', {'personal_detail': personal_detail})

#     except Exception as ex:
#         context = {"error": str(ex), 'return_url': '/admin/artist-personal-info'}
#         return render(request, '500.html', context)