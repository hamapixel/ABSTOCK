from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from apps.accounts.models import Profile
from apps.accounts.services import get_shop
from apps.accounts.views import shop_data
from apps.inventory.services import fcfa,digest,MAX_VALUE
from apps.products.models import Product,Packaging
from .models import Branding,Sequence,Document

def branding():
    return Branding.objects.get_or_create(pk=1)[0]

def identity(b):
    return {"shop":shop_data(get_shop()),"footer":b.footer,"terms":b.terms}

def next_reference(kind,date):
    year=timezone.localtime(date).year
    seq,_=Sequence.objects.select_for_update().get_or_create(kind=kind,year=year)
    seq.last+=1;seq.save(update_fields=["last"])
    return f"{ {'INVOICE':'FAC','QUOTE':'DEV','PROFORMA':'PRO'}[kind]}-{year}-{seq.last:06d}"

def issue_invoice(sale):
    # Called under the owner lock inside checkout's transaction.
    b=branding()
    rows=[{"name":l.stock_line.product_name,"unit":l.stock_line.package_name or l.stock_line.unit_name,"quantity":str(l.stock_line.quantity),"price":str(l.unit_price),"discount":str(l.discount),"total":str(l.total)} for l in sale.lines.select_related("stock_line").order_by("id")]
    return Document.objects.create(kind="INVOICE",reference=next_reference("INVOICE",sale.created_at),sale=sale,customer_name=sale.customer_name,total=sale.total,issued_at=sale.created_at,logo=b.logo,header=b.header,snapshot={**identity(b),"rows":rows,"customer_phone":sale.customer_phone,"subtotal":str(sale.subtotal),"discount":str(sale.discount),"paid":str(sale.paid),"remaining":str(sale.total-sale.paid),"sale_reference":sale.reference,"payment_mode":sale.payment_mode,"note":"","valid_until":None})

@transaction.atomic
def issue_offer(data,actor):
    Profile.objects.select_for_update().get(user=actor)
    fingerprint=digest(data)
    previous=Document.objects.filter(request_id=data["request_id"]).first()
    if previous:
        if previous.request_hash!=fingerprint: raise ValidationError("Identifiant déjà utilisé pour un autre document.")
        return previous,False
    date=timezone.now()
    if data.get("valid_until") and data["valid_until"]<timezone.localdate(): raise ValidationError("Date de validité passée.")
    rows=[];subtotal=Decimal(0);discount=Decimal(0)
    products={p.pk:p for p in Product.objects.filter(pk__in={l["product"] for l in data["lines"]},active=True).select_related("unit").prefetch_related("packagings")}
    for l in data["lines"]:
        p=products.get(l["product"])
        if not p: raise ValidationError("Produit introuvable ou archivé.")
        pkg=next((v for v in p.packagings.all() if v.pk==l["packaging"] and v.active),None)
        if l["packaging"] and not pkg: raise ValidationError("Conditionnement indisponible.")
        q=l["quantity"]
        if (pkg or not p.unit.fractional) and q!=q.to_integral_value(): raise ValidationError("Quantité entière requise.")
        gross=fcfa(q*l["unit_price"])
        if l["discount"]>gross: raise ValidationError("Remise supérieure au montant.")
        subtotal+=gross;discount+=l["discount"]
        if subtotal>MAX_VALUE: raise ValidationError("Montant trop élevé.")
        rows.append({"name":p.name,"unit":pkg.name if pkg else p.unit.name,"quantity":str(q),"price":str(l["unit_price"]),"discount":str(l["discount"]),"total":str(gross-l["discount"])})
    b=branding();kind=data["kind"]
    obj=Document.objects.create(kind=kind,reference=next_reference(kind,date),request_id=data["request_id"],request_hash=fingerprint,customer_name=data["customer_name"],total=subtotal-discount,issued_at=date,logo=b.logo,header=b.header,snapshot={**identity(b),"rows":rows,"customer_phone":data["customer_phone"],"subtotal":str(subtotal),"discount":str(discount),"paid":None,"remaining":None,"sale_reference":"","payment_mode":"","note":data["note"],"valid_until":str(data["valid_until"]) if data.get("valid_until") else None})
    return obj,True
