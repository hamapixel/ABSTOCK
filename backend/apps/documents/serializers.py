from rest_framework import serializers
from apps.sales.serializers import SaleInputLine
from .models import Document

class OfferInput(serializers.Serializer):
    request_id=serializers.UUIDField()
    kind=serializers.ChoiceField(choices=["QUOTE","PROFORMA"])
    customer_name=serializers.CharField(max_length=150)
    customer_phone=serializers.CharField(max_length=40,allow_blank=True,required=False,default="")
    note=serializers.CharField(max_length=500,allow_blank=True,required=False,default="")
    valid_until=serializers.DateField(required=False,allow_null=True,default=None)
    lines=SaleInputLine(many=True,allow_empty=False,max_length=200)

class DocumentSummary(serializers.ModelSerializer):
    class Meta:
        model=Document
        fields=["id","kind","reference","sale","customer_name","total","issued_at"]

class DocumentDetail(DocumentSummary):
    has_logo=serializers.SerializerMethodField()
    has_header=serializers.SerializerMethodField()
    def get_has_logo(self,obj): return bool(obj.logo)
    def get_has_header(self,obj): return bool(obj.header)
    class Meta(DocumentSummary.Meta):
        fields=DocumentSummary.Meta.fields+["snapshot","has_logo","has_header"]
