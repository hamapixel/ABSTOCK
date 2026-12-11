from django.conf import settings
from django.db import migrations,models
from django.db.models import Q
import django.db.models.deletion as d

class Migration(migrations.Migration):
    initial=True
    dependencies=[("inventory","0002_stocknotice"),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[
        migrations.CreateModel(name="Entry",fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("reference",models.CharField(max_length=64,unique=True)),("request_id",models.UUIDField(unique=True)),("request_hash",models.CharField(max_length=64)),
            ("kind",models.CharField(choices=[("EXPENSE","Dépense"),("SUPPLIER","Règlement fournisseur"),("REVERSAL","Annulation de dépense")],max_length=10)),
            ("amount",models.DecimalField(max_digits=24,decimal_places=0)),("payment_mode",models.CharField(max_length=20)),("category",models.CharField(max_length=30,blank=True)),("note",models.CharField(max_length=500)),("created_at",models.DateTimeField(auto_now_add=True)),
            ("purchase",models.ForeignKey(blank=True,null=True,on_delete=d.PROTECT,related_name="settlements",to="inventory.movement")),
            ("original",models.OneToOneField(blank=True,null=True,on_delete=d.PROTECT,related_name="reversal",to="finance.entry")),
            ("actor",models.ForeignKey(on_delete=d.PROTECT,to=settings.AUTH_USER_MODEL)),
        ],options={"ordering":["-created_at","-id"]}),
        migrations.AddConstraint(model_name="entry",constraint=models.CheckConstraint(condition=Q(amount__gt=0),name="finance_positive_amount")),
        migrations.AddConstraint(model_name="entry",constraint=models.CheckConstraint(condition=Q(kind="EXPENSE",purchase__isnull=True,original__isnull=True)|Q(kind="SUPPLIER",purchase__isnull=False,original__isnull=True)|Q(kind="REVERSAL",purchase__isnull=True,original__isnull=False),name="finance_entry_links")),
        migrations.CreateModel(name="Rejection",fields=[("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),("request_id",models.UUIDField(unique=True)),("message",models.TextField()),("created_at",models.DateTimeField(auto_now_add=True))]),
    ]
