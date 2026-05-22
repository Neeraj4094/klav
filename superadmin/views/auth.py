from django.contrib.auth.decorators import login_required
from ai_flow.models import UserTokenUsage
from superadmin.models import Artist, ArtistLink, ArtistMerch, ArtistShows, Giveaways, Song, Video
from superadmin.views.views import superuser_required
from django.shortcuts import render, redirect
from django.contrib import messages
from utils.constants import (ERROR)
from authentication.models import User
from django.db.models import Sum
from datetime import timedelta
import json
from django.utils import timezone
from django.db.models.functions import TruncDate, TruncWeek, TruncMonth

@login_required(login_url='admin-login')
@superuser_required
def admin_dashboard(request):
    try:
        total_users = User.objects.exclude(is_superuser=True).count()
        total_artists = Artist.objects.count()
        total_songs = Song.objects.count()
        total_shows = ArtistShows.objects.count()
        total_links = ArtistLink.objects.count()
        total_merch = ArtistMerch.objects.count()
        total_giveaways = Giveaways.objects.count()
        total_video = Video.objects.count()
 
        token_usage = UserTokenUsage.objects.all()
        token_summary = token_usage.aggregate(
            total_input=Sum('input_token'),
            total_output=Sum('output_token'),
        )
        token_summary['total_input'] = token_summary['total_input'] or 0
        token_summary['total_output'] = token_summary['total_output'] or 0
        token_summary['total_tokens'] = token_summary['total_input'] + token_summary['total_output']
 
        total_messages = token_usage.count()
 
        now = timezone.now()
 
        # --- Daily: last 14 days ---
        daily_start = now - timedelta(days=13)
        daily_qs = (
            UserTokenUsage.objects
            .filter(created_at__gte=daily_start)
            .annotate(period=TruncDate('created_at'))
            .values('period')
            .annotate(input=Sum('input_token'), output=Sum('output_token'))
            .order_by('period')
        )
        daily_map = {str(r['period']): r for r in daily_qs}
        daily_labels, daily_input, daily_output = [], [], []
        for i in range(14):
            d = (daily_start + timedelta(days=i)).date()
            key = str(d)
            daily_labels.append(d.strftime('%d %b'))
            daily_input.append(daily_map.get(key, {}).get('input', 0) or 0)
            daily_output.append(daily_map.get(key, {}).get('output', 0) or 0)
 
        # --- Weekly: last 12 weeks ---
        weekly_start = now - timedelta(weeks=11)
        weekly_qs = (
            UserTokenUsage.objects
            .filter(created_at__gte=weekly_start)
            .annotate(period=TruncWeek('created_at'))
            .values('period')
            .annotate(input=Sum('input_token'), output=Sum('output_token'))
            .order_by('period')
        )
        weekly_map = {str(r['period'].date()): r for r in weekly_qs}
        weekly_labels, weekly_input, weekly_output = [], [], []
        for i in range(12):
            week_start = (weekly_start + timedelta(weeks=i)).date()
            # align to Monday
            week_start = week_start - timedelta(days=week_start.weekday())
            key = str(week_start)
            weekly_labels.append(week_start.strftime('%d %b'))
            weekly_input.append(weekly_map.get(key, {}).get('input', 0) or 0)
            weekly_output.append(weekly_map.get(key, {}).get('output', 0) or 0)
 
        # --- Monthly: last 12 months ---
        monthly_start = now - timedelta(days=365)
        monthly_qs = (
            UserTokenUsage.objects
            .filter(created_at__gte=monthly_start)
            .annotate(period=TruncMonth('created_at'))
            .values('period')
            .annotate(input=Sum('input_token'), output=Sum('output_token'))
            .order_by('period')
        )
        monthly_map = {r['period'].strftime('%Y-%m'): r for r in monthly_qs}
        monthly_labels, monthly_input, monthly_output = [], [], []
        from dateutil.relativedelta import relativedelta
        for i in range(12):
            m = (now - relativedelta(months=11 - i))
            key = m.strftime('%Y-%m')
            monthly_labels.append(m.strftime('%b %Y'))
            monthly_input.append(monthly_map.get(key, {}).get('input', 0) or 0)
            monthly_output.append(monthly_map.get(key, {}).get('output', 0) or 0)
 
        chart_data = {
            'daily': {
                'labels': daily_labels,
                'input': daily_input,
                'output': daily_output,
            },
            'weekly': {
                'labels': weekly_labels,
                'input': weekly_input,
                'output': weekly_output,
            },
            'monthly': {
                'labels': monthly_labels,
                'input': monthly_input,
                'output': monthly_output,
            },
        }
 
        return render(request, 'superadmin/dashboard.html', {
            'total_users': total_users,
            'total_artists': total_artists,
            'total_songs': total_songs,
            'total_shows': total_shows,
            'total_links': total_links,
            'total_merch': total_merch,
            'total_giveaways': total_giveaways,
            'total_video': total_video,
            'token_usage': token_usage,
            'token_summary': token_summary,
            'total_messages': total_messages,
            'chart_data': json.dumps(chart_data),
        })
 
    except Exception as ex:
        messages.error(request, str(ex))
        context = {ERROR: str(ex), "return_url": "/admin/dashboard"}
        return render(request, '500.html', context)