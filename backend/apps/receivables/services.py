from decimal import Decimal,localcontext
from uuid import uuid4
from django.db import transaction
from rest_framework.exceptions import ValidationError
from apps.accounts.models import Profile
from apps.sales.models import Sale
from apps.inventory.services import record,fcfa,digest
from .models import Adjustment

ZERO=Decimal(0)
def state(sale,operations=None):
    ops=list(sale.adjustments.all()) if operations is None else operations
    collected=sum((a.collected for a in ops),ZERO)
    credit=sum((a.credit for a in ops),ZERO)
    refunded=sum((a.refunded for a in ops),ZERO)
    cost_reversed=sum((a.cost_reversed for a in ops),ZERO)
    total=sale.total-credit; paid=sale.paid+collected-refunded
    return {"total":total,"paid":paid,"remaining":total-paid,"collected":collected,"credit":credit,"refunded":refunded,"cost":sale.cost-cost_reversed,"profit":total-sale.cost+cost_reversed,"cancelled":any(a.kind=="CANCEL" for a in ops),"version":len(ops)}

def display_state(s):
    return {k:str(v) if isinstance(v,Decimal) else v for k,v in s.items()}

def returned(ops):
    result={}
    for op in ops:
        for r in op.rows:
            key=r["line"]; result[key]=result.get(key,ZERO)+Decimal(r["quantity"])
    return result

def plan(sale,data,ops,*,check_mode=True):
    with localcontext() as ctx:
        ctx.prec=60
        return _plan(sale,data,ops,check_mode=check_mode)

def _plan(sale,data,ops,*,check_mode=True):
    current=state(sale,ops)
    if current["cancelled"]: raise ValidationError("Vente déjà annulée.")
    if data["version"]!=current["version"]: raise ValidationError("Cette vente a changé. Actualisez son détail.")
    kind=data["kind"]; amount=data.get("amount",ZERO); mode=data.get("payment_mode","")
    rows=[]; collected=credit=refunded=cost=ZERO
    if kind=="PAYMENT":
        if amount<=0 or amount>current["remaining"]: raise ValidationError("Montant supérieur à la dette ou nul.")
        collected=amount
    elif kind=="REFUND":
        if amount<=0 or amount>current["paid"] or amount>current["total"]: raise ValidationError("Remboursement supérieur au montant encaissé ou nul.")
        credit=refunded=amount
    else:
        past=returned(ops)
        lines={l.id:l for l in sale.lines.select_related("stock_line","stock_line__product","stock_line__product__unit").order_by("id")}
        requested=data.get("lines",[])
        if kind=="CANCEL":
            requested=[{"line":l.id,"quantity":l.stock_line.quantity-past.get(l.id,ZERO),"restock":data.get("restock",True)} for l in lines.values() if l.stock_line.quantity>past.get(l.id,ZERO)]
        if kind=="RETURN" and not requested: raise ValidationError("Sélectionnez les marchandises retournées.")
        seen=set()
        for item in requested:
            line=lines.get(item["line"]);q=item["quantity"]
            if not line or line.pk in seen: raise ValidationError("Article inconnu ou dupliqué.")
            seen.add(line.pk); stock=line.stock_line; previous=past.get(line.pk,ZERO)
            if q<=0 or previous+q>stock.quantity: raise ValidationError("Quantité retournée supérieure à la quantité vendue.")
            if stock.packaging_id and q!=q.to_integral_value(): raise ValidationError("Nombre entier de conditionnements requis.")
            base=q*stock.factor
            if base!=base.quantize(Decimal(".001")) or (not stock.product.unit.fractional and base!=base.to_integral_value()): raise ValidationError("Quantité de base invalide.")
            # Cumulative proportional rounding makes the last return reverse the exact original value.
            value=fcfa(line.total*(previous+q)/stock.quantity)-fcfa(line.total*previous/stock.quantity)
            original_cost=fcfa(stock.amount*(previous+q)/stock.quantity)-fcfa(stock.amount*previous/stock.quantity)
            restock=item.get("restock",True)
            restored=original_cost if restock else ZERO
            credit+=value;cost+=restored
            rows.append({"line":line.pk,"product":stock.product_id,"name":stock.product_name,"unit":stock.package_name or stock.unit_name,"quantity":str(q),"base_quantity":str(base),"credit":str(value),"cost":str(restored),"restock":restock})
        # A prior commercial refund can reduce the value still available to credit.
        credit=current["total"] if kind=="CANCEL" else min(credit,current["total"])
        refunded=max(ZERO,credit-current["remaining"])
    if check_mode and (collected or refunded) and not mode: raise ValidationError("Mode de paiement obligatoire.")
    if check_mode and not (collected or refunded) and mode: raise ValidationError("Aucun règlement en espèces ou autre mode pour cette opération.")
    return {"rows":rows,"collected":collected,"credit":credit,"refunded":refunded,"cost_reversed":cost,"remaining_after":current["remaining"]-credit+refunded-collected}

@transaction.atomic
def apply(sale_id,data,actor):
    Profile.objects.select_for_update().get(user=actor)
    fingerprint=digest({"sale":sale_id,**data})
    old=Adjustment.objects.filter(request_id=data["request_id"]).first()
    if old:
        if old.request_hash!=fingerprint: raise ValidationError("Identifiant déjà utilisé pour une autre opération.")
        return old,False
    sale=Sale.objects.select_for_update().filter(pk=sale_id).first()
    if not sale: raise ValidationError("Vente introuvable.")
    planned=plan(sale,data,list(sale.adjustments.all()))
    rows=planned["rows"]
    stock_rows=[{"product":r["product"],"quantity":Decimal(r["base_quantity"]),"return_value":Decimal(r["cost"])} for r in rows if r["restock"]]
    movement=None
    if stock_rows:
        movement,_=record({"request_id":uuid4(),"kind":"IN","reason":"RETOUR_VENTE","note":"Retour "+sale.reference,"supplier":None,"paid":ZERO,"payment_mode":"","lines":stock_rows},actor,sale_return=True)
    obj=Adjustment.objects.create(sale=sale,reference={"PAYMENT":"ENC","RETURN":"RET","CANCEL":"ANN","REFUND":"RMB"}[data["kind"]]+"-"+uuid4().hex[:16].upper(),request_id=data["request_id"],request_hash=fingerprint,kind=data["kind"],payment_mode=data.get("payment_mode",""),reason=data["reason"],rows=rows,movement=movement,actor=actor,**{k:planned[k] for k in ("collected","credit","refunded","cost_reversed")})
    return obj,True
