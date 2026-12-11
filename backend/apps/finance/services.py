from datetime import timedelta
from decimal import Decimal,localcontext
from uuid import uuid4
from django.db import transaction
from django.db.models import F,Sum,Value,OuterRef,Subquery,DecimalField,CharField,Case,When,Q
from django.db.models.functions import Coalesce,Cast
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework.exceptions import ValidationError
from apps.accounts.models import Profile
from apps.inventory.models import Movement
from apps.inventory.services import digest
from apps.sales.models import Sale
from apps.receivables.models import Adjustment
from .models import Entry,Versement

ZERO=Decimal(0)
money=DecimalField(max_digits=32,decimal_places=0)
def sum_fields(qs,*fields):
    return {k:v or ZERO for k,v in qs.aggregate(**{k:Sum(k) for k in fields}).items()}

def purchases():
    return Movement.objects.filter(kind="IN",reason="ACHAT")

def annotate_purchases(qs):
    sub=Entry.objects.filter(purchase_id=OuterRef("pk"),kind="SUPPLIER").order_by().values("purchase_id").annotate(v=Sum("amount")).values("v")
    return qs.annotate(settled=Coalesce(Subquery(sub,output_field=money),Value(ZERO,output_field=money))).annotate(net_paid=F("paid")+F("settled"),balance=F("total")-F("paid")-F("settled"))

def period(params):
    today=timezone.localdate();p=params.get("period","today")
    if p=="all": return None,None
    if p=="today": return today,today
    if p=="week": return today-timedelta(days=today.weekday()),today
    if p=="month": return today.replace(day=1),today
    if p=="year": return today.replace(month=1,day=1),today
    if p=="custom":
        try: start=parse_date(params.get("start",""));end=parse_date(params.get("end",""))
        except (ValueError,TypeError): raise ValidationError("Dates invalides.")
        if not start or not end or start>end: raise ValidationError("Période invalide.")
        return start,end
    raise ValidationError("Période inconnue.")

def during(qs,start,end):
    return qs.filter(created_at__date__range=(start,end)) if start else qs

def summary(start,end):
    with localcontext() as ctx:
        ctx.prec=60
        s=sum_fields(during(Sale.objects.all(),start,end),"total","paid","cost")
        a=sum_fields(during(Adjustment.objects.all(),start,end),"credit","collected","refunded","cost_reversed")
        p=sum_fields(during(purchases(),start,end),"total","paid")
        e=during(Entry.objects.all(),start,end)
        expense=sum_fields(e.filter(kind="EXPENSE"),"amount")["amount"]
        reversal=sum_fields(e.filter(kind="REVERSAL"),"amount")["amount"]
        supplier=sum_fields(e.filter(kind="SUPPLIER"),"amount")["amount"]
        sales=s["total"]-a["credit"];cost=s["cost"]-a["cost_reversed"]
        gross=sales-cost;expenses=expense-reversal
        v=during(Versement.objects.all(),start,end)
        deposits=sum_fields(v.filter(original__isnull=True),"amount")["amount"]
        deposit_cancellations=sum_fields(v.filter(original__isnull=False),"amount")["amount"]
        incoming=s["paid"]+a["collected"]+reversal+deposits
        outgoing=a["refunded"]+p["paid"]+supplier+expense+deposit_cancellations
        # Outstanding balances are as of today, regardless of the period filter.
        sa=sum_fields(Sale.objects.all(),"total","paid");aa=sum_fields(Adjustment.objects.all(),"credit","collected","refunded")
        pa=sum_fields(purchases(),"total","paid");sp=sum_fields(Entry.objects.filter(kind="SUPPLIER"),"amount")["amount"]
        return {"deposits":deposits,"deposit_cancellations":deposit_cancellations,"sales":sales,"sales_initial":s["total"],"credits":a["credit"],"cost":cost,"gross_profit":gross,"expenses":expenses,"expense_paid":expense,"expense_reversed":reversal,"net_profit":gross-expenses,"sale_paid":s["paid"],"debt_collected":a["collected"],"refunds":a["refunded"],"purchases":p["total"],"purchase_paid":p["paid"],"supplier_paid":supplier,"incoming":incoming,"outgoing":outgoing,"cash_flow":incoming-outgoing,"customer_debt":sa["total"]-sa["paid"]-aa["credit"]-aa["collected"]+aa["refunded"],"supplier_debt":pa["total"]-pa["paid"]-sp}

def serialized(data): return {k:str(v) if isinstance(v,Decimal) else v for k,v in data.items()}

def journal(start,end):
    # UNION ALL of immutable events; DB pagination, no materialization of the complete history.
    def row(qs,kind,ref,mode,desc,amount,direction):
        return during(qs,start,end).order_by().annotate(event_kind=Value(kind,output_field=CharField()),event_ref=ref,event_mode=mode,event_desc=desc,event_amount=amount,event_direction=Value(direction,output_field=CharField()),event_id=F("pk")).values("created_at","event_kind","event_ref","event_mode","event_desc","event_amount","event_direction","event_id")
    def ref(): return Cast("reference",CharField())
    def mode(): return Cast("payment_mode",CharField())
    def desc(field): return Coalesce(Cast(field,CharField()),Value(""))
    def amount(field): return Cast(field,money)
    sources=[
        row(Sale.objects.filter(paid__gt=0),"SALE",ref(),mode(),desc("customer_name"),amount("paid"),"IN"),
        row(Adjustment.objects.filter(collected__gt=0),"COLLECTION",ref(),mode(),desc("sale__customer_name"),amount("collected"),"IN"),
        row(Adjustment.objects.filter(refunded__gt=0),"REFUND",ref(),mode(),desc("sale__customer_name"),amount("refunded"),"OUT"),
        row(purchases().filter(paid__gt=0),"PURCHASE",ref(),mode(),desc("supplier__name"),amount("paid"),"OUT"),
        row(Entry.objects.filter(kind="EXPENSE"),"EXPENSE",ref(),mode(),desc("note"),amount("amount"),"OUT"),
        row(Entry.objects.filter(kind="SUPPLIER"),"SUPPLIER",ref(),mode(),desc("purchase__supplier__name"),amount("amount"),"OUT"),
        row(Entry.objects.filter(kind="REVERSAL"),"REVERSAL",ref(),mode(),desc("note"),amount("amount"),"IN"),
        row(Versement.objects.filter(original__isnull=True),"DEPOSIT",ref(),mode(),desc("client_name"),amount("amount"),"IN"),
        row(Versement.objects.filter(original__isnull=False),"DEPOSIT_CANCEL",ref(),mode(),desc("client_name"),amount("amount"),"OUT"),
    ]
    return sources[0].union(*sources[1:],all=True).order_by("-created_at","event_kind","-event_id")

@transaction.atomic
def apply(data,actor):
    Profile.objects.select_for_update().get(user=actor)
    fingerprint=digest(data)
    old=Entry.objects.filter(request_id=data["request_id"]).first()
    if old:
        if old.request_hash!=fingerprint: raise ValidationError("Identifiant déjà utilisé.")
        return old,False
    kind=data["kind"];purchase=original=None
    amount=data.get("amount",ZERO);mode=data.get("payment_mode","");category=data.get("category","")
    if kind=="SUPPLIER":
        purchase=annotate_purchases(purchases()).filter(pk=data.get("purchase")).first()
        if not purchase or not purchase.supplier_id: raise ValidationError("Achat fournisseur introuvable.")
        if data.get("expected")!=purchase.balance: raise ValidationError("Solde modifié. Actualisez la liste.")
        if amount<=0 or amount>purchase.balance: raise ValidationError("Montant supérieur au reste à payer ou nul.")
        category=""
    elif kind=="REVERSAL":
        original=Entry.objects.filter(pk=data.get("original"),kind="EXPENSE").first()
        if not original or Entry.objects.filter(original=original).exists(): raise ValidationError("Dépense introuvable ou déjà annulée.")
        amount=original.amount;mode=original.payment_mode;category=original.category
    else:
        if amount<=0 or not category: raise ValidationError("Montant positif et catégorie obligatoires.")
    if not mode: raise ValidationError("Mode de paiement obligatoire.")
    obj=Entry.objects.create(reference={"EXPENSE":"DEP","SUPPLIER":"REG","REVERSAL":"ANNDEP"}[kind]+"-"+uuid4().hex[:16].upper(),request_id=data["request_id"],request_hash=fingerprint,kind=kind,amount=amount,payment_mode=mode,category=category,note=data["note"],purchase=purchase,original=original,actor=actor)
    return obj,True
