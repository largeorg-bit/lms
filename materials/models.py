from django.db import models
from django.conf import settings


class Course(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="courses", verbose_name="владелец", blank=True, null=True)
    title = models.CharField("название", max_length=200)
    preview = models.ImageField("превью", upload_to="courses/", blank=True, null=True)
    description = models.TextField("описание", blank=True)

    def __str__(self):
        return self.title


class Lesson(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="lessons", verbose_name="владелец", blank=True, null=True)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="lessons", verbose_name="курс")
    title = models.CharField("название", max_length=200)
    description = models.TextField("описание", blank=True)
    preview = models.ImageField("превью", upload_to="lessons/", blank=True, null=True)
    video_url = models.URLField("ссылка на видео", blank=True)

    def __str__(self):
        return self.title
