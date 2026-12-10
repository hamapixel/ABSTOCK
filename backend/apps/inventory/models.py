from django.conf import settings
from django.db import models
from django.db.models import Q

class Supplier(models.Model):
    name=models.CharField(max_length=150)
    phone=models.CharField(max_length=40,blank=True)
    address=models.CharField(max_length=240,blank=True)
    active=models.BooleanField(default=True)
    class Meta:
        ordering=["name","id"]
        constraints=[models.UniqueConstraint(models.functions.Lower("name"),name="inventory_supplier_name_ci")]

class Balance(models.Model):
    product=models.OneToOneField("products.Product",on_delete=models.PROTECT,related_name="valuation")
    value=models.DecimalField(max_digits=24,decimal_places=0,default=0)
    class Meta:
        constraints=[models.CheckConstraint(condition=Q(value__gte=0),name="inventory_balance_positive")]

class Movement(models.Model):
    class Kind(models.TextChoices):
        IN="IN","Entrée"
        OUT="OUT","Sortie"
        COUNT="COUNT","Inventaire"
    reference=models.CharField(max_length=64,unique=True)
    request_id=models.UUIDField(unique=True)
    request_hash=models.CharField(max_length=64)
    kind=models.CharField(max_length=5,choices=Kind.choices)
    reason=models.CharField(max_length=80)
    note=models.CharField(max_length=500,blank=True)
    supplier=models.ForeignKey(Supplier,on_delete=models.PROTECT,null=True,blank=True)
    total=models.DecimalField(max_digits=24,decimal_places=0,default=0)
    paid=models.DecimalField(max_digits=24,decimal_places=0,default=0)
    payment_mode=models.CharField(max_length=20,blank=True)
    actor=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering=["-created_at","-id"]
        constraints=[models.CheckConstraint(condition=Q(total__gte=0,paid__gte=0,paid__lte=models.F("total")),name="inventory_movement_amounts")]

class Line(models.Model):
    movement=models.ForeignKey(Movement,on_delete=models.PROTECT,related_name="lines")
    product=models.ForeignKey("products.Product",on_delete=models.PROTECT)
    packaging=models.ForeignKey("products.Packaging",on_delete=models.PROTECT,null=True,blank=True)
    product_name=models.CharField(max_length=180)
    unit_name=models.CharField(max_length=40)
    package_name=models.CharField(max_length=60,blank=True)
    factor=models.DecimalField(max_digits=15,decimal_places=3)
    quantity=models.DecimalField(max_digits=15,decimal_places=3)
    delta=models.DecimalField(max_digits=15,decimal_places=3)
    before=models.DecimalField(max_digits=15,decimal_places=3)
    after=models.DecimalField(max_digits=15,decimal_places=3)
    unit_cost=models.DecimalField(max_digits=24,decimal_places=6)
    amount=models.DecimalField(max_digits=24,decimal_places=0)

class StockNotice(models.Model):
    kind=models.CharField(max_length=10)
    message=models.CharField(max_length=300)
    movement=models.ForeignKey(Movement,on_delete=models.PROTECT,related_name="notices")
    product=models.ForeignKey("products.Product",on_delete=models.PROTECT,null=True,blank=True)
    read_at=models.DateTimeField(null=True,blank=True)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering=["-created_at","-id"]
