from decimal import Decimal
from rest_framework import serializers
from .models import Sale,SaleLine

class SaleInputLine(serializers.Serializer):
    product=serializers.IntegerField(min_value=1)
    packaging=serializers.IntegerField(min_value=1,allow_null=True,required=False,default=None)
    quantity=serializers.DecimalField(max_digits=15,decimal_places=3,min_value=Decimal("0.001"))
    unit_price=serializers.DecimalField(max_digits=15,decimal_places=0,min_value=Decimal(0))
    discount=serializers.DecimalField(max_digits=24,decimal_places=0,min_value=Decimal(0),required=False,default=Decimal(0))

class SaleInput(serializers.Serializer):
    request_id=serializers.UUIDField()
    customer_name=serializers.CharField(max_length=150,allow_blank=True,required=False,default="")
    customer_phone=serializers.CharField(max_length=40,allow_blank=True,required=False,default="")
    payment_mode=serializers.ChoiceField(choices=["","ESPECES","MOBILE","VIREMENT","CHEQUE"],required=False,default="")
    paid=serializers.DecimalField(max_digits=24,decimal_places=0,min_value=Decimal(0))
    tendered=serializers.DecimalField(max_digits=24,decimal_places=0,min_value=Decimal(0))
    lines=SaleInputLine(many=True,allow_empty=False,max_length=200)

class SaleLineSerializer(serializers.ModelSerializer):
    product_name=serializers.CharField(source="stock_line.product_name")
    unit_name=serializers.CharField(source="stock_line.unit_name")
    package_name=serializers.CharField(source="stock_line.package_name")
    quantity=serializers.DecimalField(source="stock_line.quantity",max_digits=15,decimal_places=3)
    base_quantity=serializers.SerializerMethodField()
    cost=serializers.DecimalField(source="stock_line.amount",max_digits=24,decimal_places=0)
    def get_base_quantity(self,obj): return str(-obj.stock_line.delta)
    class Meta:
        model=SaleLine
        fields=["id","product_name","unit_name","package_name","quantity","base_quantity","unit_price","gross","discount","total","cost"]

class SaleSerializer(serializers.ModelSerializer):
    remaining=serializers.SerializerMethodField()
    change=serializers.SerializerMethodField()
    profit=serializers.SerializerMethodField()
    actor_name=serializers.CharField(source="actor.username")
    lines=SaleLineSerializer(many=True)
    net_total=serializers.SerializerMethodField()
    net_paid=serializers.SerializerMethodField()
    cancelled=serializers.SerializerMethodField()
    def current(self,obj):
        from apps.receivables.services import state
        if not hasattr(obj,"_current_receivables"): obj._current_receivables=state(obj)
        return obj._current_receivables
    def get_net_total(self,obj): return str(self.current(obj)["total"])
    def get_net_paid(self,obj): return str(self.current(obj)["paid"])
    def get_cancelled(self,obj): return self.current(obj)["cancelled"]
    def get_remaining(self,obj): return str(self.current(obj)["remaining"])
    def get_change(self,obj): return str(obj.tendered-obj.paid)
    def get_profit(self,obj): return str(self.current(obj)["profit"])
    class Meta:
        model=Sale
        fields=["id","reference","customer_name","customer_phone","payment_mode","subtotal","discount","total","paid","tendered","remaining","change","cost","profit","actor_name","created_at","lines","net_total","net_paid","cancelled"]

class SaleSummarySerializer(SaleSerializer):
    class Meta(SaleSerializer.Meta):
        fields=[f for f in SaleSerializer.Meta.fields if f!="lines"]
