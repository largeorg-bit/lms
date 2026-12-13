from django.db import migrations


def create_moderator_group(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Group.objects.get_or_create(name="Модераторы")


class Migration(migrations.Migration):
    dependencies = [
        ("auth", "0012_alter_user_first_name_max_length"),
        ("users", "0002_payment"),
    ]

    operations = [migrations.RunPython(create_moderator_group, migrations.RunPython.noop)]
