# Generated manually to synchronize the improved upload configuration.

import core.models
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("core", "0006_alter_project_file")]

    operations = [
        migrations.AlterField(
            model_name="project",
            name="file",
            field=models.FileField(
                blank=True,
                help_text="Optional MP4 or WebM video, up to 50 MB.",
                upload_to="projects/%Y/%m/",
                validators=[core.models.validate_project_video],
            ),
        ),
        migrations.AlterField(
            model_name="credentials",
            name="image",
            field=models.ImageField(
                help_text="JPG, PNG, or WebP image, up to 5 MB.",
                upload_to="credentials/%Y/%m/",
                validators=[core.models.validate_credential_image],
            ),
        ),
    ]
