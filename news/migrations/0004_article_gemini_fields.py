from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("news", "0003_usagelog"),
    ]

    operations = [
        migrations.AddField(
            model_name="article",
            name="gemini_summary",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="article",
            name="gemini_risk_level",
            field=models.CharField(max_length=20, blank=True),
        ),
    ]

