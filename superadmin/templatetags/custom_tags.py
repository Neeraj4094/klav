from django import template
from utils.utils import (
    get_settings,
)
from django.utils import timezone
import pytz

register = template.Library()


@register.filter
def get_setting_meta_value_by_meta_key(meta_key):
    try:
        return get_settings(meta_key)
    except Exception as ex:
        return None
    
    
    
@register.filter(name='format_price')
def format_price(value):
    if value % 1 == 0:
        return f"{int(value)}"
    else:
        return f"{value:.2f}"
    
    
@register.filter(name='america_time')
def america_time(value):
    if not value:
        return None
    
    tz = pytz.timezone('America/New_York')
    if timezone.is_naive(value):
        value = timezone.make_aware(value, pytz.UTC)
    
    # Convert to America/New_York timezone
    return value.astimezone(tz)