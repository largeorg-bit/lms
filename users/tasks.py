from datetime import timedelta

from celery import shared_task
from django.db.models import Q
from django.utils import timezone

from .models import User


@shared_task
def count_inactive_users():
    cutoff = timezone.now() - timedelta(days=30)
    return User.objects.filter(
        Q(last_login__lt=cutoff) | Q(last_login__isnull=True, date_joined__lt=cutoff),
        is_active=True,
    ).count()
