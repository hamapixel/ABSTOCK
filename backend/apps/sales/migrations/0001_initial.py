from django.conf import settings
from django.db import migrations,models
from django.db.models import Q,F
import django.db.models.deletion as d

class Migration(migrations.Migration):
    initial=True
    dependencies=[("inventory","0002_stocknotice"),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[
        migrations.CreateModel(name="Sale",fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("reference",models.CharField(max_length=64,unique=True)),("request_id",models.UUIDField(unique=True)),("request_hash",models.CharField(max_length=64)),
            ("customer_name",models.CharField(blank=True,max_length=150)),("customer_phone",models.CharField(blank=True,max_length=40)),("payment_mode",models.CharField(blank=True,max_length=20)),
            ("subtotal",models.DecimalField(decimal_places=0,max_digits=24)),("discount",models.DecimalField(decimal_places=0,default=0,max_digits=24)),
            ("total",models.DecimalField(decimal_places=0,max_digits=24)),("paid",models.DecimalField(decimal_places=0,max_digits=24)),("tendered",models.DecimalField(decimal_places=0,max_digits=24)),("cost",models.DecimalField(decimal_places=0,max_digits=24)),
            ("created_at",models.DateTimeField(auto_now_add=True)),("actor",models.ForeignKey(on_delete=d.PROTECT,to=settings.AUTH_USER_MODEL)),
            ("movement",models.OneToOneField(on_delete=d.PROTECT,related_name="sale",to="inventory.movement")),
        ],options={"ordering":["-created_at","-id"]}),
        migrations.CreateModel(name="SaleLine",fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("unit_price",models.DecimalField(decimal_places=0,max_digits=15)),("gross",models.DecimalField(decimal_places=0,max_digits=24)),("discount",models.DecimalField(decimal_places=0,default=0,max_digits=24)),("total",models.DecimalField(decimal_places=0,max_digits=24)),
            ("sale",models.ForeignKey(on_delete=d.PROTECT,related_name="lines",to="sales.sale")),
            ("stock_line",models.OneToOneField(on_delete=d.PROTECT,to="inventory.line")),
        ],options={"ordering":["id"]}),
        migrations.AddConstraint(model_name="sale",constraint=models.CheckConstraint(condition=Q(subtotal__gte=0,discount__gte=0,total__gte=0,paid__gte=0,paid__lte=F("total"),tendered__gte=F("paid"),cost__gte=0)&Q(total=F("subtotal")-F("discount")),name="sales_valid_amounts")),
        migrations.AddConstraint(model_name="saleline",constraint=models.CheckConstraint(condition=Q(unit_price__gte=0,gross__gte=0,discount__gte=0,total__gte=0)&Q(total=F("gross")-F("discount")),name="sales_line_valid_amounts")),
    ]
