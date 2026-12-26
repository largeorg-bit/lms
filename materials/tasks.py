from celery import shared_task
from django.conf import settings
from django.core.mail import send_mass_mail

from .models import Course


@shared_task
def notify_course_subscribers(course_id):
    course = Course.objects.filter(pk=course_id).first()
    if not course:
        return 0

    emails = course.subscriptions.filter(user__is_active=True).values_list("user__email", flat=True)
    messages = [
        ("Обновление курса", f"Обновились материалы курса «{course.title}».", settings.DEFAULT_FROM_EMAIL, [email])
        for email in emails
    ]
    return send_mass_mail(messages) if messages else 0
