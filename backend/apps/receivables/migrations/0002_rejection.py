from django.db import migrations,models
class Migration(migrations.Migration):
    dependencies=[("receivables","0001_initial")]
    operations=[migrations.CreateModel(name="Rejection",fields=[
        ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
        ("request_id",models.UUIDField(unique=True)),("message",models.TextField()),
        ("created_at",models.DateTimeField(auto_now_add=True)),
    ])]
