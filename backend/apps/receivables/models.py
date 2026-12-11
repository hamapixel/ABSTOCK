from django.conf import settings
from django.db import models
from django.db.models import Q,F

class Adjustment(models.Model):
    class Kind(models.TextChoices):
        PAYMENT="PAYMENT","Encaissement"
        RETURN="RETURN","Retour"
        CANCEL="CANCEL","Annulation"
        REFUND="REFUND","Remboursement sans retour"
    sale=models.ForeignKey("sales.Sale",on_delete=models.PROTECT,related_name="adjustments")
    reference=models.CharField(max_length=64,unique=True)
    request_id=models.UUIDField(unique=True)
    request_hash=models.CharField(max_length=64)
    kind=models.CharField(max_length=10,choices=Kind.choices)
    collected=models.DecimalField(max_digits=24,decimal_places=0,default=0)
    credit=models.DecimalField(max_digits=24,decimal_places=0,default=0)
    refunded=models.DecimalField(max_digits=24,decimal_places=0,default=0)
    cost_reversed=models.DecimalField(max_digits=24,decimal_places=0,default=0)
    payment_mode=models.CharField(max_length=20,blank=True)
    reason=models.CharField(max_length=500)
    rows=models.JSONField(default=list,blank=True)
    movement=models.OneToOneField("inventory.Movement",on_delete=models.PROTECT,null=True,blank=True)
    actor=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering=["-created_at","-id"]
        constraints=[models.CheckConstraint(condition=Q(collected__gte=0,credit__gte=0,refunded__gte=0,cost_reversed__gte=0,refunded__lte=F("credit")),name="receivables_nonnegative"),models.CheckConstraint(condition=(Q(kind="PAYMENT",collected__gt=0,credit=0,refunded=0,cost_reversed=0,movement__isnull=True)|Q(kind__in=["RETURN","CANCEL"],collected=0)|Q(kind="REFUND",collected=0,credit=F("refunded"),refunded__gt=0,cost_reversed=0,movement__isnull=True)),name="receivables_valid_kind")]

class Rejection(models.Model):
    request_id=models.UUIDField(unique=True)
    message=models.TextField()
    created_at=models.DateTimeField(auto_now_add=True)
