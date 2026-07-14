from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('therapy_sessions', '0003_therapysession_language'),
    ]

    operations = [
        migrations.AddField(
            model_name='therapysession',
            name='is_hidden',
            field=models.BooleanField(db_index=True, default=False, help_text="Hidden sessions are excluded from the user's session list."),
        ),
    ]
