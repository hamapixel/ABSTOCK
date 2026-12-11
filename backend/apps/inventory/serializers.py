from decimal import Decimal
from rest_framework import serializers
from .models import Supplier, Movement, Line

class SupplierSerializer(serializers.ModelSerializer):
    debt=serializers.DecimalField(max_digits=24,decimal_places=0,read_only=True)
    class Meta:
        model=Supplier
        fields=["id","name","phone","address","active","debt"]
    def validate_name(self,value):
        qs=Supplier.objects.filter(name__iexact=value)
        if self.instance: qs=qs.exclude(pk=self.instance.pk)
        if qs.exists(): raise serializers.ValidationError("Fournisseur déjà existant.")
        return value

class InputLine(serializers.Serializer):
    product=serializers.IntegerField(min_value=1)
    packaging=serializers.IntegerField(min_value=1,required=False,allow_null=True)
    quantity=serializers.DecimalField(max_digits=15,decimal_places=3,min_value=Decimal(0))
    unit_cost=serializers.DecimalField(max_digits=15,decimal_places=0,min_value=Decimal(0),required=False)
    expected=serializers.DecimalField(max_digits=15,decimal_places=3,min_value=Decimal(0),required=False)

class MovementInput(serializers.Serializer):
    request_id=serializers.UUIDField()
    kind=serializers.ChoiceField(choices=Movement.Kind.choices)
    reason=serializers.CharField(max_length=80)
    note=serializers.CharField(max_length=500,allow_blank=True,required=False,default="")
    supplier=serializers.IntegerField(min_value=1,required=False,allow_null=True)
    paid=serializers.DecimalField(max_digits=24,decimal_places=0,min_value=Decimal(0),required=False,default=Decimal(0))
    payment_mode=serializers.ChoiceField(choices=["","ESPECES","MOBILE","VIREMENT","CHEQUE"],required=False,default="")
    lines=InputLine(many=True,allow_empty=False,max_length=200)

class LineSerializer(serializers.ModelSerializer):
    class Meta:
        model=Line
        fields=["id","product","product_name","unit_name","package_name","factor","quantity","delta","before","after","unit_cost","amount"]

class MovementSerializer(serializers.ModelSerializer):
    supplier_name=serializers.CharField(source="supplier.name",read_only=True,default="")
    actor_name=serializers.CharField(source="actor.username",read_only=True)
    remaining=serializers.SerializerMethodField()
    paid=serializers.SerializerMethodField()
    initial_paid=serializers.DecimalField(source="paid",max_digits=24,decimal_places=0,read_only=True)
    def get_paid(self,obj): return str(getattr(obj,"net_paid",obj.paid))
    lines=LineSerializer(many=True,read_only=True)
    def get_remaining(self,obj):
        return str(obj.total-getattr(obj,"net_paid",obj.paid)) if obj.kind=="IN" and obj.reason=="ACHAT" else "0"
    class Meta:
        model=Movement
        fields=["id","reference","kind","reason","note","supplier","supplier_name","total","paid","initial_paid","remaining","payment_mode","actor_name","created_at","lines"]

class MovementSummarySerializer(MovementSerializer):
    class Meta(MovementSerializer.Meta):
        fields=[f for f in MovementSerializer.Meta.fields if f!="lines"]
