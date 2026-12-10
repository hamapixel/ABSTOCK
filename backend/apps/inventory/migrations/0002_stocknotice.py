from django.db import migrations,models
import django.db.models.deletion as d

class Migration(migrations.Migration):
    dependencies=[("inventory","0001_initial")]
    operations=[
        migrations.CreateModel(name="StockNotice",fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("kind",models.CharField(max_length=10)),("message",models.CharField(max_length=300)),
            ("read_at",models.DateTimeField(blank=True,null=True)),("created_at",models.DateTimeField(auto_now_add=True)),
            ("movement",models.ForeignKey(on_delete=d.PROTECT,related_name="notices",to="inventory.movement")),
            ("product",models.ForeignKey(blank=True,null=True,on_delete=d.PROTECT,to="products.product")),
        ],options={"ordering":["-created_at","-id"]}),
    ]
