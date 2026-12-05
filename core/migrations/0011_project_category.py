from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0010_alter_project_link"),
    ]

    operations = [
        migrations.AddField(
            model_name="project",
            name="category",
            field=models.CharField(
                choices=[("development", "Development"), ("video-editing", "Video editing")],
                db_index=True,
                default="development",
                help_text="Choose where this project appears in the public work collection.",
                max_length=20,
            ),
        ),
    ]
