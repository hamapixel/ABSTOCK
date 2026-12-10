from django.conf import settings
from django.db import models
from django.db.models import Q

class Unit(models.Model):
    name = models.CharField(max_length=40, unique=True)
    fractional = models.BooleanField(default=False)
    def __str__(self):
        return self.name

class Product(models.Model):
    name = models.CharField(max_length=180)
    reference = models.CharField(max_length=64, unique=True)
    barcode = models.CharField(max_length=80, unique=True, null=True, blank=True)
    category = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)
    unit = models.ForeignKey(Unit, on_delete=models.PROTECT)
    purchase_price = models.DecimalField(max_digits=15, decimal_places=0)
    sale_price = models.DecimalField(max_digits=15, decimal_places=0)
    quantity = models.DecimalField(max_digits=15, decimal_places=3, default=0)
    threshold = models.DecimalField(max_digits=15, decimal_places=3, default=0)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["name", "id"]
        constraints = [
            models.CheckConstraint(condition=Q(quantity__gte=0, threshold__gte=0, purchase_price__gte=0, sale_price__gte=0), name="products_nonnegative"),
            models.UniqueConstraint(models.functions.Lower("name"), name="products_name_ci"),
        ]

class Packaging(models.Model):
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="packagings")
    name = models.CharField(max_length=60)
    factor = models.DecimalField(max_digits=15, decimal_places=3)
    purchase_price = models.DecimalField(max_digits=15, decimal_places=0)
    sale_price = models.DecimalField(max_digits=15, decimal_places=0)
    active = models.BooleanField(default=True)
    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["product", "name"], name="products_package_name"),
            models.CheckConstraint(condition=Q(factor__gt=0, purchase_price__gte=0, sale_price__gte=0), name="products_package_valid"),
        ]

class OpeningMovement(models.Model):
    product = models.OneToOneField(Product, on_delete=models.PROTECT, related_name="opening_movement")
    quantity = models.DecimalField(max_digits=15, decimal_places=3)
    unit_cost = models.DecimalField(max_digits=15, decimal_places=0)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.CheckConstraint(condition=Q(quantity__gt=0, unit_cost__gte=0), name="products_opening_valid")]
