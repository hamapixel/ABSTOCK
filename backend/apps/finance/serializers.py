from decimal import Decimal
from rest_framework import serializers
from .models import Entry
CATEGORIES=["LOYER","SALAIRES","TRANSPORT","ELECTRICITE","EAU","INTERNET","ENTRETIEN","IMPOTS","AUTRE"]
class Input(serializers.Serializer):
    request_id=serializers.UUIDField()
    kind=serializers.ChoiceField(choices=Entry.Kind.choices)
    amount=serializers.DecimalField(max_digits=24,decimal_places=0,min_value=Decimal(0),default=Decimal(0))
    expected=serializers.DecimalField(max_digits=24,decimal_places=0,min_value=Decimal(0),required=False)
    purchase=serializers.IntegerField(min_value=1,required=False)
    original=serializers.IntegerField(min_value=1,required=False)
    payment_mode=serializers.ChoiceField(choices=["","ESPECES","MOBILE","VIREMENT","CHEQUE"],default="")
    category=serializers.ChoiceField(choices=["",*CATEGORIES],default="")
    note=serializers.CharField(max_length=500)
class EntrySerializer(serializers.ModelSerializer):
    actor_name=serializers.CharField(source="actor.username",read_only=True)
    purchase_reference=serializers.CharField(source="purchase.reference",default="",read_only=True)
    supplier_name=serializers.CharField(source="purchase.supplier.name",default="",read_only=True)
    reversed=serializers.SerializerMethodField()
    def get_reversed(self,obj): return obj.kind=="EXPENSE" and hasattr(obj,"reversal")
    class Meta:
        model=Entry
        fields=["id","reference","kind","amount","payment_mode","category","note","purchase","purchase_reference","supplier_name","original","reversed","created_at","actor_name"]
