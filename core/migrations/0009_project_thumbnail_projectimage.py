import core.models
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("core", "0008_alter_credentials_options_alter_project_options_and_more")]

    operations = [
        migrations.AddField(
            model_name="project",
            name="thumbnail",
            field=models.ImageField(
                blank=True,
                help_text="Project cover image (JPG, PNG, or WebP; up to 5 MB).",
                upload_to="projects/thumbnails/%Y/%m/",
                validators=[core.models.validate_credential_image],
            ),
        ),
        migrations.CreateModel(
            name="ProjectImage",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("image", models.ImageField(help_text="JPG, PNG, or WebP image, up to 5 MB.", upload_to=core.models.project_image_upload_to, validators=[core.models.validate_credential_image])),
                ("title", models.CharField(blank=True, help_text="Optional label for this screen or page.", max_length=100)),
                ("description", models.TextField(help_text="Describe this screen, page, or design decision.", max_length=500)),
                ("position", models.PositiveSmallIntegerField(default=0, help_text="Lower numbers appear first.")),
                ("project", models.ForeignKey(on_delete=models.deletion.CASCADE, related_name="images", to="core.project")),
            ],
            options={"verbose_name": "project image", "verbose_name_plural": "project images", "ordering": ["position", "id"]},
        ),
    ]
