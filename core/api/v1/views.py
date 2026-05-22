from django.http import JsonResponse
from django.shortcuts import render
from django.core.paginator import Paginator
from rest_framework import status
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db.models import Q

from core.serializers import ArtistLinkSerializer, ArtistMerchSerializer, ArtistShowsSerializer, GiveawaySerializer, LyricsSerializer, SongSerializer, ArtistSerializer, VideoSerializer
from superadmin.models import ArtistLink, ArtistMerch, ArtistShows, Giveaways, Lyrics, Song, Artist, Video
from utils.constants import ARTIST_FETCHED_SUCCESS, ARTIST_LINKS_FETCHED_SUCCESS, ARTIST_TOUR_LIST_FETCHED_SUCCESS, DATA, DATA_ERROR, DATA_FETCH_SUCCESS, ERROR, LYRIC_DETAIL_FETCH, LYRICS_FETCHED_SUCCESS, MESSAGE, SONG_DETAIL_FETCH, SONG_FETCHED_SUCCESS, SONG_NOT_FOUND, SUCCESS, TOTAL_PAGE_COUNT
from utils.pagination import CustomPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import TokenAuthentication
from datetime import datetime
from datetime import timedelta

# Create your views here.
class ArtistsListView(APIView):
    authentication_classes = [TokenAuthentication]
    pagination_class = CustomPagination
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            artists_queryset = Artist.objects.first()
            serializer = ArtistSerializer(artists_queryset, context={'request': request})

            # artists_queryset = Artist.objects.all()
            # paginator = self.pagination_class()
            # artists_paginated = paginator.paginate_queryset(artists_queryset, request)
            # serializer = ArtistSerializer(artists_paginated, many=True, context={'request': request})
            # serializer = ArtistSerializer(artists_queryset, many=True, context={'request': request})
            # total_pages = paginator.page.paginator.num_pages if paginator.page else 0


            return JsonResponse({
                SUCCESS: True,
                MESSAGE: ARTIST_FETCHED_SUCCESS,
                # TOTAL_PAGE_COUNT: total_pages,
                DATA: serializer.data
            })
        except Exception as ex:
            print(ex)
            return JsonResponse(
                {ERROR: str(ex)}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class SongsListView(APIView):
    authentication_classes = [TokenAuthentication]
    pagination_class = CustomPagination
    permission_classes = [IsAuthenticated]
    
    def get(self, request, artist_uuid=None, uuid=None):
        try:
            if uuid:
                song = get_object_or_404(Song.objects.select_related("artist"), uuid=uuid)
                serializer = SongSerializer(song, context={'request': request})

                return JsonResponse({
                    SUCCESS: True,
                    MESSAGE: SONG_DETAIL_FETCH,
                    DATA: serializer.data
                }, status=status.HTTP_200_OK)

            if not artist_uuid:
                return JsonResponse({
                    SUCCESS: False,
                    MESSAGE: DATA_ERROR
                }, status=status.HTTP_404_NOT_FOUND)

            get_object_or_404(Artist, uuid=artist_uuid)

            songs_queryset = Song.objects.select_related("artist").filter(
                artist__uuid=artist_uuid
            )

            title = request.GET.get("title")
            album = request.GET.get("album")
            release_date = request.GET.get("release_date")
            lyrics = request.GET.get("lyrics")

            if title:
                songs_queryset = songs_queryset.filter(title__icontains=title)

            if album:
                songs_queryset = songs_queryset.filter(album__icontains=album)

            if release_date:
                songs_queryset = songs_queryset.filter(release_date=release_date)

            if lyrics:
                songs_queryset = songs_queryset.filter(lyrics__content__icontains=lyrics)

            songs_queryset = songs_queryset.order_by('-created_at')
            
            paginator = self.pagination_class()
            songs_paginated = paginator.paginate_queryset(songs_queryset, request)
            serializer = SongSerializer(songs_paginated, many=True, context={'request': request})

            total_pages = paginator.page.paginator.num_pages if hasattr(paginator, 'page') else 0

            return JsonResponse({
                SUCCESS: True,
                MESSAGE: SONG_FETCHED_SUCCESS,
                TOTAL_PAGE_COUNT: total_pages,
                DATA: serializer.data
            }, status=status.HTTP_200_OK)

        except Exception as ex:
            print(ex)
            return JsonResponse(
                {ERROR: str(ex)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class LyricsListView(APIView):
    authentication_classes = [TokenAuthentication]
    pagination_class = CustomPagination
    permission_classes = [IsAuthenticated]
    
    def get(self, request, uuid=None):
        try:
            if uuid:
                lyric = get_object_or_404(
                    Lyrics.objects.select_related('song'),
                    song__uuid=uuid
                )
                serializer = LyricsSerializer(lyric, context={'request': request})

                return JsonResponse({
                    SUCCESS: True,
                    MESSAGE: LYRIC_DETAIL_FETCH,
                    DATA: serializer.data
                }, status=status.HTTP_200_OK)

            lyrics_queryset = Lyrics.objects.select_related('song').all()
            song_title = request.GET.get("song_title")

            if song_title:
                lyrics_queryset = lyrics_queryset.filter(song__title__icontains=song_title)
            

            paginator = self.pagination_class()
            lyrics_paginated = paginator.paginate_queryset(lyrics_queryset, request)
            serializer = LyricsSerializer(lyrics_paginated, many=True, context={'request': request})

            total_pages = paginator.page.paginator.num_pages if hasattr(paginator, 'page') else 0

            return JsonResponse({
                SUCCESS: True,
                MESSAGE: LYRICS_FETCHED_SUCCESS,
                TOTAL_PAGE_COUNT: total_pages,
                DATA: serializer.data
            }, status=status.HTTP_200_OK)

        except Exception as ex:
            print(ex)
            return JsonResponse(
                {ERROR: str(ex)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
class ArtistShowsListView(APIView):
    authentication_classes = [TokenAuthentication]
    pagination_class = CustomPagination
    permission_classes = [IsAuthenticated]
    
    def get(self, request, uuid):
        try:
            get_object_or_404(Artist, uuid=uuid)

            artists_tour_list_queryset = ArtistShows.objects.select_related('artist').filter(
                artist__uuid=uuid
            ).order_by('-created_at')
            
            # now = timezone.now()
            # artists_tour_list_queryset = artists_tour_list_queryset.filter(
            #     event_date__gte=now
            # )

            venue = request.GET.get('venue')
            city = request.GET.get('city')
            country = request.GET.get('country')
            event_date = request.GET.get('event_date')
            from_date = request.GET.get('from_date')
            to_date = request.GET.get('to_date')
            description = request.GET.get('description')
            ordering = request.GET.get('ordering')

            if venue:
                artists_tour_list_queryset = artists_tour_list_queryset.filter(venue__icontains=venue)

            if city:
                artists_tour_list_queryset = artists_tour_list_queryset.filter(city__icontains=city)
            
            if country:
                artists_tour_list_queryset = artists_tour_list_queryset.filter(country__icontains=country)

            if event_date:
                artists_tour_list_queryset = artists_tour_list_queryset.filter(event_date=event_date)

            if from_date and to_date:
                artists_tour_list_queryset = artists_tour_list_queryset.filter(
                    event_date__range=[from_date, to_date]
                )

            if description:
                artists_tour_list_queryset = artists_tour_list_queryset.filter(description__icontains=description)

            if ordering:
                artists_tour_list_queryset = artists_tour_list_queryset.order_by(f"-{ordering}")


            paginator = self.pagination_class()
            artists_tour_paginated = paginator.paginate_queryset(artists_tour_list_queryset, request)
            serializer = ArtistShowsSerializer(artists_tour_paginated, many=True, context={'request': request})
            total_pages = paginator.page.paginator.num_pages if paginator.page else 0

            return JsonResponse({
                SUCCESS: True,
                MESSAGE: ARTIST_TOUR_LIST_FETCHED_SUCCESS,
                TOTAL_PAGE_COUNT: total_pages,
                DATA: serializer.data
            })
        except Exception as ex:
            print(ex)
            return JsonResponse(
                {ERROR: str(ex)}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
      
class ArtistLinksListView(APIView):
    authentication_classes = [TokenAuthentication]
    pagination_class = CustomPagination
    permission_classes = [IsAuthenticated]
    
    def get(self, request, uuid):
        try:
            get_object_or_404(Artist, uuid=uuid)

            artist_links_queryset = ArtistLink.objects.select_related('artist').filter(
                artist__uuid=uuid
            )

            platform = request.GET.get('platform')
            label = request.GET.get('label')

            if platform:
                artist_links_queryset = artist_links_queryset.filter(platform__icontains=platform)

            if label:
                artist_links_queryset = artist_links_queryset.filter(label__icontains=label)


            paginator = self.pagination_class()
            artist_links_paginated = paginator.paginate_queryset(artist_links_queryset, request)
            serializer = ArtistLinkSerializer(artist_links_paginated, many=True, context={'request': request})
            total_pages = paginator.page.paginator.num_pages if paginator.page else 0

            return JsonResponse({
                SUCCESS: True,
                MESSAGE: ARTIST_LINKS_FETCHED_SUCCESS,
                TOTAL_PAGE_COUNT: total_pages,
                DATA: serializer.data
            })
        except Exception as ex:
            print(ex)
            return JsonResponse(
                {ERROR: str(ex)}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
           
class ArtistMerchListView(APIView):
    authentication_classes = [TokenAuthentication]
    pagination_class = CustomPagination
    permission_classes = [IsAuthenticated]
    
    def get(self, request, uuid):
        try:
            get_object_or_404(Artist, uuid=uuid)

            artist_merch_queryset = ArtistMerch.objects.select_related('artist').filter(
                artist__uuid=uuid
            )

            title = request.GET.get('title')
            price = request.GET.get('price')
            in_stock = request.GET.get('in_stock')

            if title:
                artist_merch_queryset = artist_merch_queryset.filter(title__icontains=title)

            if price:
                artist_merch_queryset = artist_merch_queryset.filter(price=price)

            if in_stock is not None:
                if in_stock.lower() == "true":
                    artist_merch_queryset = artist_merch_queryset.filter(in_stock=True)
                elif in_stock.lower() == "false":
                    artist_merch_queryset = artist_merch_queryset.filter(in_stock=False)


            paginator = self.pagination_class()
            artist_merch_paginated = paginator.paginate_queryset(artist_merch_queryset, request)
            serializer = ArtistMerchSerializer(artist_merch_paginated, many=True, context={'request': request})
            total_pages = paginator.page.paginator.num_pages if paginator.page else 0

            return JsonResponse({
                SUCCESS: True,
                MESSAGE: DATA_FETCH_SUCCESS,
                TOTAL_PAGE_COUNT: total_pages,
                DATA: serializer.data
            })
        except Exception as ex:
            print(ex)
            return JsonResponse(
                {ERROR: str(ex)}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
class GiveawayListView(APIView):
    authentication_classes = [TokenAuthentication]
    pagination_class = CustomPagination
    permission_classes = [IsAuthenticated]

    def get(self, request, uuid):
        try:
            get_object_or_404(Artist, uuid=uuid)

            now = timezone.now()

            giveaway_queryset = Giveaways.objects.filter(
                artist__uuid=uuid
            )

            # Default: active giveaways
            active = request.GET.get("active")

            if active is None or active.lower() == "true":
                giveaway_queryset = giveaway_queryset.filter(
                    Q(expiry_date__gte=now) | Q(expiry_date__isnull=True)
                )
            elif active.lower() == "false":
                giveaway_queryset = giveaway_queryset.filter(
                    expiry_date__lt=now
                )

            # Filters
            title = request.GET.get("title")
            expiry_date = request.GET.get("expiry_date")
            from_date = request.GET.get("from_date")
            to_date = request.GET.get("to_date")
            ordering = request.GET.get("ordering")
            description = request.GET.get("description")

            if title:
                giveaway_queryset = giveaway_queryset.filter(title__icontains=title)
            
            if description:
                giveaway_queryset = giveaway_queryset.filter(description__icontains=description)

            if from_date and to_date:
                giveaway_queryset = giveaway_queryset.filter(
                    expiry_date__range=[from_date, to_date]
                )

            if expiry_date:
                try:
                    expiry_date_obj = datetime.strptime(expiry_date, "%Y-%m-%d").date()
                    giveaway_queryset = giveaway_queryset.filter(expiry_date__date=expiry_date_obj)
                except ValueError:
                    pass

            if ordering:
                giveaway_queryset = giveaway_queryset.order_by(ordering)
            else:
                giveaway_queryset = giveaway_queryset.order_by("-created_at")

            paginator = self.pagination_class()
            giveaway_paginated = paginator.paginate_queryset(giveaway_queryset, request)
            serializer = GiveawaySerializer(giveaway_paginated, many=True, context={'request': request})

            total_pages = paginator.page.paginator.num_pages if hasattr(paginator, 'page') else 0

            return JsonResponse({
                SUCCESS: True,
                MESSAGE: DATA_FETCH_SUCCESS,
                TOTAL_PAGE_COUNT: total_pages,
                DATA: serializer.data
            })
        except Exception as ex:
            print(ex)
            return JsonResponse(
                {ERROR: str(ex)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class VideoListView(APIView):
    authentication_classes = [TokenAuthentication]
    pagination_class = CustomPagination
    permission_classes = [IsAuthenticated]

    def get(self, request, uuid):
        try:
            get_object_or_404(Artist, uuid=uuid)

            video_queryset = Video.objects.select_related('artist').filter(
                artist__uuid=uuid
            )

            title = request.GET.get("title")
            video_type = request.GET.get("video_type")
            duration = request.GET.get("duration")
            ordering = request.GET.get("ordering")

            if title:
                video_queryset = video_queryset.filter(title__icontains=title)

            if video_type:
                video_queryset = video_queryset.filter(video_type=video_type)

            if duration:
                video_queryset = video_queryset.filter(duration=duration)

            if ordering:
                video_queryset = video_queryset.order_by(ordering)

            paginator = self.pagination_class()
            video_paginated = paginator.paginate_queryset(video_queryset, request)
            serializer = VideoSerializer(video_paginated, many=True, context={'request': request})
            total_pages = paginator.page.paginator.num_pages if paginator.page else 0

            return JsonResponse({
                SUCCESS: True,
                MESSAGE: DATA_FETCH_SUCCESS,
                TOTAL_PAGE_COUNT: total_pages,
                DATA: serializer.data
            })
        except Exception as ex:
            print(ex)
            return JsonResponse(
                {ERROR: str(ex)}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )