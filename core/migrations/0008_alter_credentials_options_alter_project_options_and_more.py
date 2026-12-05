import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("core", "0007_alter_project_file")]

    operations = [
        migrations.AlterModelOptions(name="credentials", options={"ordering": ["-created_at"]}),
        migrations.AlterModelOptions(name="project", options={"ordering": ["-created_at"]}),
        migrations.AlterField(
            model_name="credentials",
            name="link",
            field=models.URLField(validators=[django.core.validators.URLValidator(schemes=["http", "https"])]),
        ),
        migrations.AlterField(
            model_name="project",
            name="link",
            field=models.URLField(validators=[django.core.validators.URLValidator(schemes=["http", "https"])]),
        ),
    ]
