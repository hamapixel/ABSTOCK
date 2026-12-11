from django.conf import settings
from django.db import models
from django.db.models import Q

class Entry(models.Model):
    class Kind(models.TextChoices):
        EXPENSE="EXPENSE","Dépense"
        SUPPLIER="SUPPLIER","Règlement fournisseur"
        REVERSAL="REVERSAL","Annulation de dépense"
    reference=models.CharField(max_length=64,unique=True)
    request_id=models.UUIDField(unique=True)
    request_hash=models.CharField(max_length=64)
    kind=models.CharField(max_length=10,choices=Kind.choices)
    amount=models.DecimalField(max_digits=24,decimal_places=0)
    payment_mode=models.CharField(max_length=20)
    category=models.CharField(max_length=30,blank=True)
    note=models.CharField(max_length=500)
    purchase=models.ForeignKey("inventory.Movement",on_delete=models.PROTECT,null=True,blank=True,related_name="settlements")
    original=models.OneToOneField("self",on_delete=models.PROTECT,null=True,blank=True,related_name="reversal")
    actor=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering=["-created_at","-id"]
        constraints=[models.CheckConstraint(condition=Q(amount__gt=0),name="finance_positive_amount"),models.CheckConstraint(condition=Q(kind="EXPENSE",purchase__isnull=True,original__isnull=True)|Q(kind="SUPPLIER",purchase__isnull=False,original__isnull=True)|Q(kind="REVERSAL",purchase__isnull=True,original__isnull=False),name="finance_entry_links")]

class Rejection(models.Model):
    request_id=models.UUIDField(unique=True)
    message=models.TextField()
    created_at=models.DateTimeField(auto_now_add=True)

class Versement(models.Model):
    reference=models.CharField(max_length=64,unique=True)
    request_id=models.UUIDField(unique=True)
    request_hash=models.CharField(max_length=64)
    client_name=models.CharField(max_length=150)
    client_phone=models.CharField(max_length=50,blank=True)
    amount=models.DecimalField(max_digits=24,decimal_places=0)
    payment_mode=models.CharField(max_length=20)
    note=models.CharField(max_length=500,blank=True)
    original=models.OneToOneField("self",on_delete=models.PROTECT,null=True,blank=True,related_name="cancellation")
    actor=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering=["-created_at","-id"]
        constraints=[models.CheckConstraint(condition=Q(amount__gt=0),name="versement_positive_amount")]
