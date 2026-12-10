from django.conf import settings
from django.db import migrations, models
from django.db.models import Q,F
from django.db.models.functions import Lower
import django.db.models.deletion as d

class Migration(migrations.Migration):
    initial=True
    dependencies=[("products","0002_photo_search"),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[
        migrations.CreateModel(name="Supplier",fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("name",models.CharField(max_length=150)),("phone",models.CharField(blank=True,max_length=40)),
            ("address",models.CharField(blank=True,max_length=240)),("active",models.BooleanField(default=True)),
        ],options={"ordering":["name","id"]}),
        migrations.CreateModel(name="Balance",fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("value",models.DecimalField(decimal_places=0,default=0,max_digits=24)),
            ("product",models.OneToOneField(on_delete=d.PROTECT,related_name="valuation",to="products.product")),
        ]),
        migrations.CreateModel(name="Movement",fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("reference",models.CharField(max_length=64,unique=True)),("request_id",models.UUIDField(unique=True)),
            ("request_hash",models.CharField(max_length=64)),
            ("kind",models.CharField(choices=[("IN","Entrée"),("OUT","Sortie"),("COUNT","Inventaire")],max_length=5)),
            ("reason",models.CharField(max_length=80)),("note",models.CharField(blank=True,max_length=500)),
            ("total",models.DecimalField(decimal_places=0,default=0,max_digits=24)),
            ("paid",models.DecimalField(decimal_places=0,default=0,max_digits=24)),("payment_mode",models.CharField(blank=True,max_length=20)),
            ("created_at",models.DateTimeField(auto_now_add=True)),
            ("actor",models.ForeignKey(on_delete=d.PROTECT,to=settings.AUTH_USER_MODEL)),
            ("supplier",models.ForeignKey(blank=True,null=True,on_delete=d.PROTECT,to="inventory.supplier")),
        ],options={"ordering":["-created_at","-id"]}),
        migrations.CreateModel(name="Line",fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("product_name",models.CharField(max_length=180)),("unit_name",models.CharField(max_length=40)),("package_name",models.CharField(blank=True,max_length=60)),
            ("factor",models.DecimalField(decimal_places=3,max_digits=15)),("quantity",models.DecimalField(decimal_places=3,max_digits=15)),
            ("delta",models.DecimalField(decimal_places=3,max_digits=15)),("before",models.DecimalField(decimal_places=3,max_digits=15)),("after",models.DecimalField(decimal_places=3,max_digits=15)),
            ("unit_cost",models.DecimalField(decimal_places=6,max_digits=24)),("amount",models.DecimalField(decimal_places=0,max_digits=24)),
            ("movement",models.ForeignKey(on_delete=d.PROTECT,related_name="lines",to="inventory.movement")),
            ("product",models.ForeignKey(on_delete=d.PROTECT,to="products.product")),
            ("packaging",models.ForeignKey(blank=True,null=True,on_delete=d.PROTECT,to="products.packaging")),
        ]),
        migrations.AddConstraint(model_name="supplier",constraint=models.UniqueConstraint(Lower("name"),name="inventory_supplier_name_ci")),
        migrations.AddConstraint(model_name="balance",constraint=models.CheckConstraint(condition=Q(value__gte=0),name="inventory_balance_positive")),
        migrations.AddConstraint(model_name="movement",constraint=models.CheckConstraint(condition=Q(total__gte=0,paid__gte=0,paid__lte=F("total")),name="inventory_movement_amounts")),
    ]
