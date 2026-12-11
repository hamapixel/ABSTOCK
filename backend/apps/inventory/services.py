import hashlib,json
from decimal import Decimal, ROUND_HALF_UP
from uuid import uuid4
from django.db import transaction
from rest_framework.exceptions import ValidationError
from apps.products.models import Product,Packaging,OpeningMovement
from .models import Balance,Movement,Line,Supplier,StockNotice

ZERO=Decimal(0)
QTY=Decimal("0.001")
MAX_QTY=Decimal("999999999999.999")
MAX_VALUE=Decimal("999999999999999999999999")
REASONS={"IN":{"ACHAT","RETOUR","AUTRE"},"OUT":{"CASSE","PERTE","ENDOMMAGE","INTERNE","RETOUR_FOURNISSEUR","AUTRE"},"COUNT":{"INVENTAIRE"}}
def fcfa(value): return value.quantize(Decimal("1"),rounding=ROUND_HALF_UP)
def opening_value(product):
    opening=OpeningMovement.objects.filter(product=product).first()
    return fcfa(product.quantity*(opening.unit_cost if opening else product.purchase_price))

def digest(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,default=str).encode()).hexdigest()

@transaction.atomic
def record(data,actor,*,sale=False,sale_return=False):
    fingerprint=digest(data)
    # Lock the single owner's profile to serialize identical requests, even before product locks.
    from apps.accounts.models import Profile
    Profile.objects.select_for_update().get(user=actor)
    old=Movement.objects.filter(request_id=data["request_id"]).first()
    if old:
        if (old.reason=="VENTE" and not sale) or (old.reason=="RETOUR_VENTE" and not sale_return): raise ValidationError("Opération réservée au POS.")
        if old.request_hash!=fingerprint: raise ValidationError("Identifiant d'opération déjà utilisé avec d'autres données.")
        return old,False
    kind,reason=data["kind"],data["reason"]
    if reason not in REASONS[kind] and not (sale and kind=="OUT" and reason=="VENTE") and not (sale_return and kind=="IN" and reason=="RETOUR_VENTE"): raise ValidationError("Motif invalide.")
    purchase=kind=="IN" and reason=="ACHAT"
    supplier=None
    if data.get("supplier"):
        supplier=Supplier.objects.filter(pk=data["supplier"],active=True).first()
        if not supplier: raise ValidationError("Fournisseur introuvable ou archivé.")
    if not purchase and (data["paid"] or data["payment_mode"]): raise ValidationError("Paiement réservé aux achats.")
    if data["paid"] and not data["payment_mode"]: raise ValidationError("Mode de paiement obligatoire.")
    ids={r["product"] for r in data["lines"]}
    products={p.pk:p for p in Product.objects.select_for_update(of=("self",)).select_related("unit").filter(pk__in=ids).order_by("pk")}
    if len(products)!=len(ids): raise ValidationError("Produit introuvable.")
    if kind=="COUNT" and len(ids)!=len(data["lines"]): raise ValidationError("Un seul comptage par produit.")
    balances={}
    initial_quantities={p.pk:p.quantity for p in products.values()}
    for p in products.values():
        if not p.active: raise ValidationError(p.name+" : produit archivé.")
        balances[p.pk],_=Balance.objects.get_or_create(product=p,defaults={"value":opening_value(p)})
    movement=Movement.objects.create(reference={"IN":"ENT","OUT":"SOR","COUNT":"INV"}[kind]+"-"+uuid4().hex[:16].upper(),request_id=data["request_id"],request_hash=fingerprint,kind=kind,reason=reason,note=data["note"],supplier=supplier,actor=actor)
    total=ZERO
    for r in data["lines"]:
        p=products[r["product"]]; balance=balances[p.pk]; before=p.quantity
        pkg=None; factor=Decimal(1); quantity=r["quantity"]
        if r.get("packaging"):
            if kind=="COUNT": raise ValidationError("Compter dans l'unité de base.")
            pkg=Packaging.objects.filter(pk=r["packaging"],product=p,active=True).first()
            if not pkg: raise ValidationError(p.name+" : conditionnement invalide.")
            factor=pkg.factor
            if quantity!=quantity.to_integral_value(): raise ValidationError("Nombre entier de conditionnements requis.")
        base=quantity*factor
        if base!=base.quantize(QTY) or base>MAX_QTY or (not p.unit.fractional and base!=base.to_integral_value()):
            raise ValidationError(p.name+" : quantité ou conversion invalide.")
        if kind!="COUNT" and base<=0: raise ValidationError("Quantité strictement positive requise.")
        if kind=="COUNT":
            if r.get("expected")!=before: raise ValidationError(p.name+" : le stock a changé, actualisez le comptage.")
            delta=base-before
        else: delta=base if kind=="IN" else -base
        after=before+delta
        if after<0 or after>MAX_QTY: raise ValidationError(p.name+" : stock insuffisant ou quantité trop élevée.")
        average=balance.value/before if before else Decimal(p.purchase_price)
        if sale_return and kind=="IN" and reason=="RETOUR_VENTE":
            amount=r["return_value"]
            cost=amount/base
        elif kind=="IN":
            if "unit_cost" not in r: raise ValidationError("Prix d'achat obligatoire pour chaque entrée.")
            cost=r["unit_cost"]/factor
            amount=fcfa(quantity*r["unit_cost"])
        elif delta<0:
            cost=average
            amount=balance.value if after==0 else min(balance.value,fcfa(-delta*average))
        else:
            cost=average
            amount=fcfa(delta*cost)
        value=balance.value+(amount if delta>=0 else -amount)
        if value>MAX_VALUE or total+amount>MAX_VALUE or cost>=Decimal("1e18"): raise ValidationError("Montant trop élevé.")
        balance.value=value; balance.save(update_fields=["value"])
        p.quantity=after
        if kind=="IN" and after:
            new_price=fcfa(value/after)
            if new_price>=Decimal("1e15"): raise ValidationError("Coût moyen trop élevé.")
            p.purchase_price=new_price
        p.save(update_fields=["quantity","purchase_price"])
        Line.objects.create(movement=movement,product=p,packaging=pkg,product_name=p.name,unit_name=p.unit.name,package_name=pkg.name if pkg else "",factor=factor,quantity=quantity,delta=delta,before=before,after=after,unit_cost=cost.quantize(Decimal("0.000001"),rounding=ROUND_HALF_UP),amount=amount)
        total+=amount
    paid=data["paid"]
    if purchase and (paid>total or (paid<total and not supplier)): raise ValidationError("Montant payé excessif ou fournisseur obligatoire pour un achat à crédit.")
    movement.total=total;movement.paid=paid;movement.payment_mode=data["payment_mode"];movement.save(update_fields=["total","paid","payment_mode"])
    labels={"IN":"Entrée","OUT":"Sortie","COUNT":"Inventaire"}
    StockNotice.objects.create(kind=kind,movement=movement,message=f"{labels[kind]} validé(e) · {movement.reference} · {len(data['lines'])} ligne(s)")
    def stock_state(q, threshold):
        return "OUT_STOCK" if q==0 else "LOW" if q<=threshold else "OK"
    for p in products.values():
        old_state=stock_state(initial_quantities[p.pk],p.threshold)
        new_state=stock_state(p.quantity,p.threshold)
        if new_state!=old_state and new_state in ("LOW","OUT_STOCK"):
            StockNotice.objects.create(kind=new_state,movement=movement,product=p,message=f"{'Rupture' if new_state=='OUT_STOCK' else 'Stock faible'} : {p.name} · {p.quantity:f} {p.unit.name}")
    return movement,True
