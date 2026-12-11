from django.conf import settings
from django.db import migrations,models
from django.db.models import Q,F
import django.db.models.deletion as d

class Migration(migrations.Migration):
    initial=True
    dependencies=[("sales","0002_salerejection"),("inventory","0002_stocknotice"),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[
        migrations.CreateModel(name="Adjustment",fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("reference",models.CharField(max_length=64,unique=True)),("request_id",models.UUIDField(unique=True)),("request_hash",models.CharField(max_length=64)),
            ("kind",models.CharField(choices=[("PAYMENT","Encaissement"),("RETURN","Retour"),("CANCEL","Annulation"),("REFUND","Remboursement sans retour")],max_length=10)),
            ("collected",models.DecimalField(decimal_places=0,default=0,max_digits=24)),("credit",models.DecimalField(decimal_places=0,default=0,max_digits=24)),
            ("refunded",models.DecimalField(decimal_places=0,default=0,max_digits=24)),("cost_reversed",models.DecimalField(decimal_places=0,default=0,max_digits=24)),
            ("payment_mode",models.CharField(blank=True,max_length=20)),("reason",models.CharField(max_length=500)),("rows",models.JSONField(blank=True,default=list)),
            ("created_at",models.DateTimeField(auto_now_add=True)),("actor",models.ForeignKey(on_delete=d.PROTECT,to=settings.AUTH_USER_MODEL)),
            ("sale",models.ForeignKey(on_delete=d.PROTECT,related_name="adjustments",to="sales.sale")),
            ("movement",models.OneToOneField(blank=True,null=True,on_delete=d.PROTECT,to="inventory.movement")),
        ],options={"ordering":["-created_at","-id"]}),
        migrations.AddConstraint(model_name="adjustment",constraint=models.CheckConstraint(condition=Q(collected__gte=0,credit__gte=0,refunded__gte=0,cost_reversed__gte=0,refunded__lte=F("credit")),name="receivables_nonnegative")),
        migrations.AddConstraint(model_name="adjustment",constraint=models.CheckConstraint(condition=(Q(kind="PAYMENT",collected__gt=0,credit=0,refunded=0,cost_reversed=0,movement__isnull=True)|Q(kind__in=["RETURN","CANCEL"],collected=0)|Q(kind="REFUND",collected=0,credit=F("refunded"),refunded__gt=0,cost_reversed=0,movement__isnull=True)),name="receivables_valid_kind")),
    ]
