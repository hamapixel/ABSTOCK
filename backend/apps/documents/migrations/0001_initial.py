from django.db import migrations,models
from django.db.models import Q
import django.db.models.deletion as d

class Migration(migrations.Migration):
    initial=True
    dependencies=[("sales","0002_salerejection"),("accounts","0002_single_owner")]
    operations=[
        migrations.CreateModel(name="Branding",fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("logo",models.BinaryField(blank=True,editable=False,null=True)),("header",models.BinaryField(blank=True,editable=False,null=True)),
            ("footer",models.CharField(blank=True,max_length=500)),("terms",models.CharField(blank=True,max_length=500)),
        ]),
        migrations.CreateModel(name="Sequence",fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("kind",models.CharField(max_length=12)),("year",models.PositiveIntegerField()),("last",models.PositiveIntegerField(default=0)),
        ]),
        migrations.CreateModel(name="Document",fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("kind",models.CharField(choices=[("INVOICE","Facture"),("QUOTE","Devis"),("PROFORMA","Proforma")],max_length=12)),
            ("reference",models.CharField(max_length=64,unique=True)),
            ("request_id",models.UUIDField(blank=True,null=True,unique=True)),("request_hash",models.CharField(blank=True,max_length=64)),
            ("customer_name",models.CharField(blank=True,max_length=150)),("total",models.DecimalField(decimal_places=0,max_digits=24)),
            ("issued_at",models.DateTimeField()),("snapshot",models.JSONField()),
            ("logo",models.BinaryField(blank=True,editable=False,null=True)),("header",models.BinaryField(blank=True,editable=False,null=True)),
            ("sale",models.OneToOneField(blank=True,null=True,on_delete=d.PROTECT,related_name="invoice",to="sales.sale")),
        ],options={"ordering":["-issued_at","-id"]}),
        migrations.AddConstraint(model_name="sequence",constraint=models.UniqueConstraint(fields=["kind","year"],name="documents_sequence_unique")),
        migrations.AddConstraint(model_name="document",constraint=models.CheckConstraint(condition=(Q(kind="INVOICE",sale__isnull=False,request_id__isnull=True)|Q(kind__in=["QUOTE","PROFORMA"],sale__isnull=True,request_id__isnull=False))&Q(total__gte=0),name="documents_valid_kind")),
    ]
