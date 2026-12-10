from django.conf import settings
from django.db import models
from django.db.models import Q,F

class Sale(models.Model):
    reference=models.CharField(max_length=64,unique=True)
    request_id=models.UUIDField(unique=True)
    request_hash=models.CharField(max_length=64)
    movement=models.OneToOneField("inventory.Movement",on_delete=models.PROTECT,related_name="sale")
    customer_name=models.CharField(max_length=150,blank=True)
    customer_phone=models.CharField(max_length=40,blank=True)
    payment_mode=models.CharField(max_length=20,blank=True)
    subtotal=models.DecimalField(max_digits=24,decimal_places=0)
    discount=models.DecimalField(max_digits=24,decimal_places=0,default=0)
    total=models.DecimalField(max_digits=24,decimal_places=0)
    paid=models.DecimalField(max_digits=24,decimal_places=0)
    tendered=models.DecimalField(max_digits=24,decimal_places=0)
    cost=models.DecimalField(max_digits=24,decimal_places=0)
    actor=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering=["-created_at","-id"]
        constraints=[models.CheckConstraint(condition=Q(subtotal__gte=0,discount__gte=0,total__gte=0,paid__gte=0,paid__lte=F("total"),tendered__gte=F("paid"),cost__gte=0)&Q(total=F("subtotal")-F("discount")),name="sales_valid_amounts")]

class SaleLine(models.Model):
    sale=models.ForeignKey(Sale,on_delete=models.PROTECT,related_name="lines")
    stock_line=models.OneToOneField("inventory.Line",on_delete=models.PROTECT)
    unit_price=models.DecimalField(max_digits=15,decimal_places=0)
    gross=models.DecimalField(max_digits=24,decimal_places=0)
    discount=models.DecimalField(max_digits=24,decimal_places=0,default=0)
    total=models.DecimalField(max_digits=24,decimal_places=0)
    class Meta:
        ordering=["id"]
        constraints=[models.CheckConstraint(condition=Q(unit_price__gte=0,gross__gte=0,discount__gte=0,total__gte=0)&Q(total=F("gross")-F("discount")),name="sales_line_valid_amounts")]

class SaleRejection(models.Model):
    request_id=models.UUIDField(unique=True)
    message=models.TextField()
    created_at=models.DateTimeField(auto_now_add=True)
