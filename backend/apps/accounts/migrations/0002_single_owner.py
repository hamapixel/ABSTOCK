from django.db import migrations, models
from django.db.models import F

def disable_old_accounts(apps, schema_editor):
    Profile = apps.get_model("accounts", "Profile")
    User = apps.get_model("auth", "User")
    db = schema_editor.connection.alias
    users = Profile.objects.using(db)
    User.objects.using(db).filter(pk__in=users.exclude(role="OWNER").values("user_id")).update(is_active=False)
    users.update(session_version=F("session_version") + 1)

class Migration(migrations.Migration):
    dependencies = [("accounts", "0001_initial")]
    operations = [
        migrations.RunPython(disable_old_accounts, migrations.RunPython.noop),
        migrations.RemoveField(model_name="profile", name="otp_secret"),
        migrations.RemoveField(model_name="profile", name="last_otp_step"),
        migrations.AddConstraint(model_name="profile", constraint=models.UniqueConstraint(fields=["role"], condition=models.Q(role="OWNER"), name="accounts_single_owner")),
    ]
