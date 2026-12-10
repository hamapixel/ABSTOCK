from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
from django.db.models.functions import Lower

def seed_units(apps, schema_editor):
    Unit = apps.get_model("products", "Unit")
    for name, fractional in [("PCS",False),("Kg",True),("Mètre",True),("Litre",True),("Sac",False),("Barre",False),("Pot",False),("Tonne",True),("m²",True),("m³",True)]:
        Unit.objects.using(schema_editor.connection.alias).get_or_create(name=name, defaults={"fractional":fractional})

class Migration(migrations.Migration):
    initial=True
    dependencies=[migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[
        migrations.CreateModel(name="Unit", fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("name",models.CharField(max_length=40,unique=True)),("fractional",models.BooleanField(default=False)),
        ]),
        migrations.CreateModel(name="Product", fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("name",models.CharField(max_length=180)),("reference",models.CharField(max_length=64,unique=True)),
            ("barcode",models.CharField(blank=True,max_length=80,null=True,unique=True)),
            ("category",models.CharField(blank=True,max_length=100)),("description",models.TextField(blank=True)),
            ("purchase_price",models.DecimalField(decimal_places=0,max_digits=15)),("sale_price",models.DecimalField(decimal_places=0,max_digits=15)),
            ("quantity",models.DecimalField(decimal_places=3,default=0,max_digits=15)),("threshold",models.DecimalField(decimal_places=3,default=0,max_digits=15)),
            ("active",models.BooleanField(default=True)),("created_at",models.DateTimeField(auto_now_add=True)),
            ("unit",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to="products.unit")),
        ],options={"ordering":["name","id"]}),
        migrations.CreateModel(name="Packaging",fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("name",models.CharField(max_length=60)),("factor",models.DecimalField(decimal_places=3,max_digits=15)),
            ("purchase_price",models.DecimalField(decimal_places=0,max_digits=15)),("sale_price",models.DecimalField(decimal_places=0,max_digits=15)),
            ("active",models.BooleanField(default=True)),
            ("product",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="packagings",to="products.product")),
        ]),
        migrations.CreateModel(name="OpeningMovement",fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("quantity",models.DecimalField(decimal_places=3,max_digits=15)),("unit_cost",models.DecimalField(decimal_places=0,max_digits=15)),
            ("created_at",models.DateTimeField(auto_now_add=True)),
            ("actor",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to=settings.AUTH_USER_MODEL)),
            ("product",models.OneToOneField(on_delete=django.db.models.deletion.PROTECT,related_name="opening_movement",to="products.product")),
        ]),
        migrations.AddConstraint(model_name="product",constraint=models.CheckConstraint(condition=models.Q(quantity__gte=0,threshold__gte=0,purchase_price__gte=0,sale_price__gte=0),name="products_nonnegative")),
        migrations.AddConstraint(model_name="product",constraint=models.UniqueConstraint(Lower("name"),name="products_name_ci")),
        migrations.AddConstraint(model_name="packaging",constraint=models.UniqueConstraint(fields=["product","name"],name="products_package_name")),
        migrations.AddConstraint(model_name="packaging",constraint=models.CheckConstraint(condition=models.Q(factor__gt=0,purchase_price__gte=0,sale_price__gte=0),name="products_package_valid")),
        migrations.AddConstraint(model_name="openingmovement",constraint=models.CheckConstraint(condition=models.Q(quantity__gt=0,unit_cost__gte=0),name="products_opening_valid")),
        migrations.RunPython(seed_units,migrations.RunPython.noop),
    ]
