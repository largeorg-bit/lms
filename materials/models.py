from django.db import models


class Course(models.Model):
    title = models.CharField("название", max_length=200)
    preview = models.ImageField("превью", upload_to="courses/", blank=True, null=True)
    description = models.TextField("описание", blank=True)

    def __str__(self):
        return self.title


class Lesson(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="lessons", verbose_name="курс")
    title = models.CharField("название", max_length=200)
    description = models.TextField("описание", blank=True)
    preview = models.ImageField("превью", upload_to="lessons/", blank=True, null=True)
    video_url = models.URLField("ссылка на видео", blank=True)

    def __str__(self):
        return self.title
