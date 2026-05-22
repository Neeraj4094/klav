from core.models import ChatUsage
from utils.constants import (
    FREE, PRO, PREMIUM,
    FREE_MESSAGE_LIMIT, PRO_MESSAGE_LIMIT, PREMIUM_MESSAGE_LIMIT,
    EMPTY_MESSAGE_COUNT
)
from django.utils import timezone
from datetime import timedelta


def get_user_limit(user):
    plan = getattr(user, "subscription", FREE)

    if plan == PRO:
        return PRO_MESSAGE_LIMIT
    elif plan == PREMIUM:
        return PREMIUM_MESSAGE_LIMIT

    return FREE_MESSAGE_LIMIT

def reset_usage_if_needed(usage):
    now = timezone.now()

    # Check if 30 days have passed since last update
    if now - usage.updated_at >= timedelta(days=30):
        usage.message_count = EMPTY_MESSAGE_COUNT
        usage.save(update_fields=["message_count", "updated_at"])


def can_send_message(user):
    message_limit = get_user_limit(user)

    usage, created = ChatUsage.objects.get_or_create(
        user=user,
        defaults={"message_limit": message_limit}
    )

    if usage.message_limit != message_limit:
        usage.message_limit = message_limit
        usage.save()

    reset_usage_if_needed(usage)

    if usage.remaining_messages() <= EMPTY_MESSAGE_COUNT:
        return False, usage

    return True, usage