from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Course",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=200, verbose_name="название")),
                ("preview", models.ImageField(blank=True, null=True, upload_to="courses/", verbose_name="превью")),
                ("description", models.TextField(blank=True, verbose_name="описание")),
            ],
        ),
        migrations.CreateModel(
            name="Lesson",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=200, verbose_name="название")),
                ("description", models.TextField(blank=True, verbose_name="описание")),
                ("preview", models.ImageField(blank=True, null=True, upload_to="lessons/", verbose_name="превью")),
                ("video_url", models.URLField(blank=True, verbose_name="ссылка на видео")),
                ("course", models.ForeignKey(on_delete=models.deletion.CASCADE, related_name="lessons", to="materials.course", verbose_name="курс")),
            ],
        ),
    ]
