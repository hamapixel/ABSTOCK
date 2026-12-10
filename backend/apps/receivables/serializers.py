from decimal import Decimal
from rest_framework import serializers
from .models import Adjustment

class ReturnLine(serializers.Serializer):
    line=serializers.IntegerField(min_value=1)
    quantity=serializers.DecimalField(max_digits=15,decimal_places=3,min_value=Decimal(".001"))
    restock=serializers.BooleanField(default=True)

class AdjustmentInput(serializers.Serializer):
    request_id=serializers.UUIDField()
    version=serializers.IntegerField(min_value=0)
    kind=serializers.ChoiceField(choices=Adjustment.Kind.choices)
    amount=serializers.DecimalField(max_digits=24,decimal_places=0,min_value=Decimal(0),default=Decimal(0))
    payment_mode=serializers.ChoiceField(choices=["","ESPECES","MOBILE","VIREMENT","CHEQUE"],default="")
    reason=serializers.CharField(max_length=500)
    lines=ReturnLine(many=True,required=False,max_length=200)
    restock=serializers.BooleanField(default=True)

class AdjustmentSerializer(serializers.ModelSerializer):
    actor_name=serializers.CharField(source="actor.username",read_only=True)
    class Meta:
        model=Adjustment
        fields=["id","reference","sale","kind","collected","credit","refunded","cost_reversed","payment_mode","reason","rows","movement","actor_name","created_at"]
