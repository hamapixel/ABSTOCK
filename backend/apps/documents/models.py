from django.db import models
from django.db.models import Q

class Branding(models.Model):
    logo=models.BinaryField(null=True,blank=True,editable=False)
    header=models.BinaryField(null=True,blank=True,editable=False)
    footer=models.CharField(max_length=500,blank=True)
    terms=models.CharField(max_length=500,blank=True)

class Sequence(models.Model):
    kind=models.CharField(max_length=12)
    year=models.PositiveIntegerField()
    last=models.PositiveIntegerField(default=0)
    class Meta:
        constraints=[models.UniqueConstraint(fields=["kind","year"],name="documents_sequence_unique")]

class Document(models.Model):
    kind=models.CharField(max_length=12,choices=[("INVOICE","Facture"),("QUOTE","Devis"),("PROFORMA","Proforma")])
    reference=models.CharField(max_length=64,unique=True)
    sale=models.OneToOneField("sales.Sale",null=True,blank=True,on_delete=models.PROTECT,related_name="invoice")
    request_id=models.UUIDField(null=True,blank=True,unique=True)
    request_hash=models.CharField(max_length=64,blank=True)
    customer_name=models.CharField(max_length=150,blank=True)
    total=models.DecimalField(max_digits=24,decimal_places=0)
    issued_at=models.DateTimeField()
    snapshot=models.JSONField()
    logo=models.BinaryField(null=True,blank=True,editable=False)
    header=models.BinaryField(null=True,blank=True,editable=False)
    class Meta:
        ordering=["-issued_at","-id"]
        constraints=[models.CheckConstraint(condition=(Q(kind="INVOICE",sale__isnull=False,request_id__isnull=True)|Q(kind__in=["QUOTE","PROFORMA"],sale__isnull=True,request_id__isnull=False))&Q(total__gte=0),name="documents_valid_kind")]
