# PIA prototype: memory is off until the user turns it on (privacy by default, GDPR Art. 25(2)).
# Changes only the default values for new rows; existing settings are kept.

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("database", "0099_usermemory"),
    ]

    operations = [
        migrations.AlterField(
            model_name="userconversationconfig",
            name="enable_memory",
            field=models.BooleanField(default=False),
        ),
        migrations.AlterField(
            model_name="serverchatsettings",
            name="memory_mode",
            field=models.CharField(
                choices=[
                    ("disabled", "Disabled"),
                    ("enabled_default_off", "Enabled, default off"),
                    ("enabled_default_on", "Enabled, default on"),
                ],
                default="enabled_default_off",
                help_text="Server-level memory feature configuration. Disabled overrides user preference.",
                max_length=20,
            ),
        ),
    ]
