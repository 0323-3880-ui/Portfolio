from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0011_project_category"),
    ]

    operations = [
        migrations.CreateModel(
            name="ProjectComment",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("guest_name", models.CharField(editable=False, max_length=32)),
                ("body", models.TextField(max_length=1000)),
                ("is_approved", models.BooleanField(db_index=True, default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("project", models.ForeignKey(on_delete=models.deletion.CASCADE, related_name="comments", to="core.project")),
            ],
            options={
                "verbose_name": "project comment",
                "verbose_name_plural": "project comments",
                "ordering": ["-created_at"],
            },
        ),
        migrations.AddIndex(
            model_name="projectcomment",
            index=models.Index(fields=["project", "is_approved", "created_at"], name="core_projec_project_c61242_idx"),
        ),
    ]
