from decimal import Decimal

from django.core.management.base import BaseCommand

from materials.models import Course, Lesson
from users.models import Payment, User


class Command(BaseCommand):
    help = "Создает примеры оплат курса и урока"

    def handle(self, *args, **options):
        user, _ = User.objects.get_or_create(
            email="student@example.com",
            defaults={"first_name": "Иван", "last_name": "Студент"},
        )
        if not user.password:
            user.set_unusable_password()
            user.save(update_fields=["password"])

        course, _ = Course.objects.get_or_create(
            title="Учебный курс Django",
            defaults={"description": "Пример курса для учебного проекта", "owner": user},
        )
        if course.owner_id is None:
            course.owner = user
            course.save(update_fields=["owner"])
        lesson, _ = Lesson.objects.get_or_create(
            course=course,
            title="Первый урок",
            defaults={"description": "Пример урока", "video_url": "https://example.com/video", "owner": user},
        )
        if lesson.owner_id is None:
            lesson.owner = user
            lesson.save(update_fields=["owner"])

        Payment.objects.get_or_create(
            user=user,
            course=course,
            lesson=None,
            amount=Decimal("1500.00"),
            payment_method="transfer",
        )
        Payment.objects.get_or_create(
            user=user,
            course=None,
            lesson=lesson,
            amount=Decimal("300.00"),
            payment_method="cash",
        )
        self.stdout.write(self.style.SUCCESS("Примеры оплат курса и урока добавлены."))
