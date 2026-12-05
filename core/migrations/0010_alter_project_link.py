import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("core", "0009_project_thumbnail_projectimage")]

    operations = [
        migrations.AlterField(
            model_name="project",
            name="link",
            field=models.URLField(
                blank=True,
                help_text="Optional link to the live project or repository.",
                validators=[django.core.validators.URLValidator(schemes=["http", "https"])],
            ),
        ),
    ]
