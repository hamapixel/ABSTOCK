from django.db import migrations,models

class Migration(migrations.Migration):
    dependencies=[("sales","0001_initial")]
    operations=[migrations.CreateModel(name="SaleRejection",fields=[
        ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
        ("request_id",models.UUIDField(unique=True)),
        ("message",models.TextField()),
        ("created_at",models.DateTimeField(auto_now_add=True)),
    ])]
