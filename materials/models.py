from decimal import Decimal

from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator


class Course(models.Model):
    updated_at = models.DateTimeField("последняя правка", null=True, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="courses", verbose_name="владелец", blank=True, null=True)
    title = models.CharField("название", max_length=200)
    preview = models.ImageField("превью", upload_to="courses/", blank=True, null=True)
    description = models.TextField("описание", blank=True)
    price = models.DecimalField(
        "цена в рублях",
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    def __str__(self):
        return self.title


class Lesson(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="lessons", verbose_name="владелец", blank=True, null=True)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="lessons", verbose_name="курс")
    title = models.CharField("название", max_length=200)
    description = models.TextField("описание", blank=True)
    preview = models.ImageField("превью", upload_to="lessons/", blank=True, null=True)
    video_url = models.URLField("ссылка на видео", blank=True)
    price = models.DecimalField(
        "цена в рублях",
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    def __str__(self):
        return self.title


class Subscription(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="subscriptions", verbose_name="пользователь")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="subscriptions", verbose_name="курс")

    class Meta:
        constraints = [models.UniqueConstraint(fields=("user", "course"), name="unique_course_subscription")]

    def __str__(self):
        return f"{self.user} — {self.course}"
