from django.conf import settings
from django.db import migrations,models
from django.db.models import Q
import django.db.models.deletion as d

class Migration(migrations.Migration):
    dependencies=[("finance","0001_initial"),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[
        migrations.CreateModel(name="Versement",fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("reference",models.CharField(max_length=64,unique=True)),
            ("request_id",models.UUIDField(unique=True)),("request_hash",models.CharField(max_length=64)),
            ("client_name",models.CharField(max_length=150)),("client_phone",models.CharField(blank=True,max_length=50)),
            ("amount",models.DecimalField(max_digits=24,decimal_places=0)),("payment_mode",models.CharField(max_length=20)),
            ("note",models.CharField(blank=True,max_length=500)),("created_at",models.DateTimeField(auto_now_add=True)),
            ("original",models.OneToOneField(blank=True,null=True,on_delete=d.PROTECT,related_name="cancellation",to="finance.versement")),
            ("actor",models.ForeignKey(on_delete=d.PROTECT,to=settings.AUTH_USER_MODEL)),
        ],options={"ordering":["-created_at","-id"]}),
        migrations.AddConstraint(model_name="versement",constraint=models.CheckConstraint(condition=Q(amount__gt=0),name="versement_positive_amount")),
    ]
