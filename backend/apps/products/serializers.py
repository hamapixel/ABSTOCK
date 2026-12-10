from decimal import Decimal
from uuid import uuid4
from django.db import transaction
from rest_framework import serializers
from .models import Unit, Product, Packaging, OpeningMovement, ProductPhoto

class UnitSerializer(serializers.ModelSerializer):
    class Meta:
        model=Unit
        fields=["id","name","fractional"]
    def validate_name(self, value):
        if Unit.objects.filter(name__iexact=value).exists():
            raise serializers.ValidationError("Cette unité existe déjà.")
        return value

class PackagingSerializer(serializers.ModelSerializer):
    id=serializers.IntegerField(required=False,min_value=1)
    factor=serializers.DecimalField(max_digits=15,decimal_places=3,min_value=Decimal("0.001"))
    purchase_price=serializers.DecimalField(max_digits=15,decimal_places=0,min_value=0)
    sale_price=serializers.DecimalField(max_digits=15,decimal_places=0,min_value=0)
    class Meta:
        model=Packaging
        fields=["id","name","factor","purchase_price","sale_price","active"]

class ProductSerializer(serializers.ModelSerializer):
    reference=serializers.CharField(max_length=64,required=False,allow_blank=True)
    barcode=serializers.CharField(max_length=80,required=False,allow_blank=True,allow_null=True)
    purchase_price=serializers.DecimalField(max_digits=15,decimal_places=0,min_value=0)
    sale_price=serializers.DecimalField(max_digits=15,decimal_places=0,min_value=0)
    quantity=serializers.DecimalField(max_digits=15,decimal_places=3,min_value=0,required=False)
    threshold=serializers.DecimalField(max_digits=15,decimal_places=3,min_value=0,required=False)
    packagings=PackagingSerializer(many=True,required=False)
    unit_name=serializers.CharField(source="unit.name",read_only=True)
    has_photo=serializers.SerializerMethodField()
    def get_has_photo(self,obj):
        if hasattr(obj,"photo_exists"): return obj.photo_exists
        return ProductPhoto.objects.filter(product_id=obj.pk).exists()
    class Meta:
        model=Product
        fields=["id","name","reference","barcode","category","description","unit","unit_name","purchase_price","sale_price","quantity","threshold","active","packagings","created_at","has_photo"]

    def validate(self, attrs):
        obj=self.instance
        name=attrs.get("name",getattr(obj,"name",""))
        ref=attrs.get("reference",getattr(obj,"reference","")).strip().upper()
        barcode=attrs.get("barcode",getattr(obj,"barcode",None)) or None
        qs=Product.objects.all()
        if obj: qs=qs.exclude(pk=obj.pk)
        if qs.filter(name__iexact=name).exists(): raise serializers.ValidationError({"name":"Nom déjà utilisé."})
        if ref and qs.filter(reference=ref).exists(): raise serializers.ValidationError({"reference":"Référence déjà utilisée."})
        if barcode and qs.filter(barcode=barcode).exists(): raise serializers.ValidationError({"barcode":"Code-barres déjà utilisé."})
        if obj and "quantity" in attrs: raise serializers.ValidationError({"quantity":"Utiliser les mouvements de stock."})
        unit=attrs.get("unit",getattr(obj,"unit",None))
        if obj and unit != obj.unit: raise serializers.ValidationError({"unit":"L'unité de référence ne peut pas être changée."})
        if obj and "reference" in attrs and not ref: raise serializers.ValidationError({"reference":"Référence obligatoire."})
        if "reference" in attrs: attrs["reference"]=ref
        if "barcode" in attrs: attrs["barcode"]=barcode
        if not unit.fractional:
            for field in ("quantity","threshold"):
                value=attrs.get(field,getattr(obj,field,Decimal(0)))
                if value != value.to_integral_value(): raise serializers.ValidationError({field:"Quantité entière requise pour cette unité."})
        packages=attrs.get("packagings",[])
        if len(packages)>50: raise serializers.ValidationError({"packagings":"50 conditionnements maximum."})
        names=set(); ids=set()
        existing={p.id:p for p in obj.packagings.all()} if obj else {}
        for p in packages:
            if not {"name","factor","purchase_price","sale_price"}.issubset(p):
                raise serializers.ValidationError({"packagings":"Nom, facteur et prix obligatoires."})
            key=p["name"].casefold()
            if key in names: raise serializers.ValidationError({"packagings":"Conditionnement en double."})
            names.add(key)
            if not unit.fractional and p["factor"] != p["factor"].to_integral_value():
                raise serializers.ValidationError({"packagings":"Facteur entier requis."})
            if "id" in p:
                if p["id"] not in existing or p["id"] in ids: raise serializers.ValidationError({"packagings":"Identifiant de conditionnement invalide."})
                ids.add(p["id"])
                if p["factor"] != existing[p["id"]].factor: raise serializers.ValidationError({"packagings":"Créer un autre conditionnement pour changer le facteur."})
            if any(old.name.casefold()==key and old.id!=p.get("id") for old in existing.values()):
                raise serializers.ValidationError({"packagings":"Nom déjà utilisé par un conditionnement."})
        return attrs

    @transaction.atomic
    def create(self, data):
        packages=data.pop("packagings",[])
        if not data.get("reference"): data["reference"]="PRD-"+uuid4().hex[:16].upper()
        product=Product.objects.create(**data)
        for package in packages: Packaging.objects.create(product=product,**package)
        if product.quantity>0: OpeningMovement.objects.create(product=product,quantity=product.quantity,unit_cost=product.purchase_price,actor=self.context["request"].user)
        return product

    @transaction.atomic
    def update(self, obj, data):
        packages=data.pop("packagings",None)
        obj=super().update(obj,data)
        if packages is not None:
            for package in packages:
                pk=package.pop("id",None)
                if pk: Packaging.objects.filter(product=obj,pk=pk).update(**package)
                else: Packaging.objects.create(product=obj,**package)
        return obj

def validate_batch(rows, context):
    if not isinstance(rows,list) or not 1<=len(rows)<=500:
        raise serializers.ValidationError({"rows":"Entre 1 et 500 produits par opération."})
    validators=[]; errors={}; seen={key:set() for key in ("name","reference","barcode")}
    for i,row in enumerate(rows,1):
        ser=ProductSerializer(data=row,context=context)
        if not ser.is_valid():
            errors[str(i)]=ser.errors
            continue
        for field in seen:
            value=ser.validated_data.get(field)
            if value:
                key=value.casefold()
                if key in seen[field]: errors.setdefault(str(i),{})[field]="Doublon dans le lot."
                seen[field].add(key)
        validators.append(ser)
    return validators,errors
