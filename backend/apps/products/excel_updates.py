import hashlib
import json
from django.core import signing
from rest_framework import serializers
from .models import Product
from .serializers import ProductSerializer

FIELDS=("name","barcode","purchase_price","sale_price","threshold","category","description")
REQUIRED=("name","reference","unit","purchase_price","sale_price","threshold")
SALT="quincapro.products.excel-update.v1"

def validate_updates(rows,context,lock=False):
    if not isinstance(rows,list) or not 1<=len(rows)<=500:
        raise serializers.ValidationError({"rows":"Entre 1 et 500 produits par opération."})
    refs=sorted({str(r.get("reference") or "").strip().upper() for r in rows if isinstance(r,dict)})
    qs=Product.objects.filter(reference__in=refs).order_by("pk")
    if lock: qs=qs.select_for_update()
    objects={p.reference:p for p in qs}
    validators=[]; errors={}; changes=[]; seen=set(); names=set(); barcodes=set()
    for i,row in enumerate(rows,1):
        key=str(i)
        if not isinstance(row,dict) or any(f not in row for f in REQUIRED):
            errors[key]={"row":"Colonnes obligatoires manquantes."}; continue
        ref=str(row["reference"] or "").strip().upper()
        obj=objects.get(ref)
        if obj is None or ref in seen:
            errors[key]={"reference":"Référence inconnue ou répétée."}; continue
        seen.add(ref)
        if row["unit"]!=obj.unit_id:
            errors[key]={"unit":"L'unité de référence ne peut pas être modifiée."}; continue
        data={f:row[f] for f in FIELDS if f in row}
        ser=ProductSerializer(obj,data=data,partial=True,context=context)
        if not ser.is_valid():
            errors[key]=ser.errors; continue
        name=ser.validated_data["name"].casefold()
        barcode=ser.validated_data.get("barcode")
        if name in names or (barcode and barcode in barcodes):
            errors[key]={"row":"Nom ou code-barres en double dans le fichier."}; continue
        names.add(name)
        if barcode: barcodes.add(barcode)
        validators.append(ser)
        changed=[]
        for field,value in ser.validated_data.items():
            previous=getattr(obj,field)
            if value!=previous:
                changed.append({"field":field,"before":str(previous if previous is not None else ""),"after":str(value if value is not None else "")})
        changes.append({"reference":ref,"name":obj.name,"fields":changed})
    return validators,errors,changes

def digest(rows,validators):
    state=[{"id":s.instance.pk,"reference":s.instance.reference,"unit":s.instance.unit_id,
            "fields":{f:str(getattr(s.instance,f)) for f in FIELDS}} for s in validators]
    return hashlib.sha256(json.dumps({"rows":rows,"state":state},sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def update_token(rows,validators):
    return signing.dumps(digest(rows,validators),salt=SALT)

def verify_update_token(token,rows,validators):
    if not isinstance(token,str): return False
    try: return signing.loads(token,salt=SALT,max_age=900)==digest(rows,validators)
    except signing.BadSignature: return False
