from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("news", "0004_article_gemini_fields"),
    ]

    operations = [
        migrations.AddField(
            model_name="article",
            name="gemini_status",
            field=models.CharField(blank=True, max_length=20),
        ),
        migrations.AddField(
            model_name="article",
            name="gemini_error",
            field=models.TextField(blank=True),
        ),
    ]

