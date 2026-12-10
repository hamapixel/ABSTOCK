from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name="Profile", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("phone", models.CharField(blank=True, max_length=16, null=True, unique=True)),
            ("role", models.CharField(choices=[("OWNER", "Administrateur"), ("SELLER", "Vendeur")], max_length=12)),
            ("permissions", models.JSONField(blank=True, default=list)),
            ("otp_secret", models.TextField()),
            ("last_otp_step", models.BigIntegerField(default=-1)),
            ("session_version", models.PositiveIntegerField(default=1)),
            ("user", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="profile", to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name="Shop", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("name", models.CharField(default="QuincaPro", max_length=120)),
            ("phone", models.CharField(blank=True, max_length=40)),
            ("address", models.CharField(blank=True, max_length=240)),
            ("email", models.EmailField(blank=True, max_length=254)),
            ("nif", models.CharField(blank=True, max_length=60)),
            ("rccm", models.CharField(blank=True, max_length=60)),
            ("slogan", models.CharField(blank=True, max_length=160)),
        ]),
        migrations.CreateModel(name="AttemptBucket", fields=[
            ("key", models.CharField(max_length=64, primary_key=True, serialize=False)),
            ("window_started", models.DateTimeField()),
            ("count", models.PositiveIntegerField(default=0)),
        ]),
        migrations.CreateModel(name="SecurityEvent", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("action", models.CharField(max_length=40)),
            ("target", models.CharField(blank=True, max_length=150)),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("actor", models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
        ]),
    ]
