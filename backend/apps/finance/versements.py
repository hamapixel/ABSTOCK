from decimal import Decimal
from uuid import UUID,uuid4
from django.db import transaction,IntegrityError
from django.db.models import Q, F, Sum
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import serializers
from rest_framework.decorators import api_view,permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from apps.accounts.models import Profile
from apps.products.views import OwnerOnly
from apps.inventory.services import digest
from apps.sales.models import Sale
from apps.sales.views import error_message
from .models import Versement,Rejection
from .services import period,during
from .pdf import document,money

MODES=["ESPECES","MOBILE","VIREMENT","CHEQUE"]
class Input(serializers.Serializer):
    request_id=serializers.UUIDField()
    kind=serializers.ChoiceField(choices=["DEPOSIT","CANCEL"])
    client_name=serializers.CharField(max_length=150,allow_blank=True,default="")
    client_phone=serializers.CharField(max_length=50,allow_blank=True,default="")
    amount=serializers.DecimalField(max_digits=24,decimal_places=0,min_value=Decimal(0),default=Decimal(0))
    payment_mode=serializers.ChoiceField(choices=["",*MODES],default="")
    note=serializers.CharField(max_length=500,allow_blank=True,default="")
    original=serializers.IntegerField(min_value=1,required=False)
    def validate(self,data):
        if data["kind"]=="DEPOSIT":
            if data["amount"]<=0 or not data["payment_mode"] or "original" in data: raise ValidationError("Montant positif et mode requis.")
        elif not data.get("original") or not data["note"].strip(): raise ValidationError("Versement et motif d’annulation obligatoires.")
        return data

def row(v):
    return {"id":v.id,"reference":v.reference,"client_name":v.client_name,"client_phone":v.client_phone,"amount":str(v.amount),"payment_mode":v.payment_mode,"note":v.note,"original":v.original_id,"original_reference":v.original.reference if v.original_id else None,"cancelled":v.original_id is None and hasattr(v,"cancellation"),"created_at":v.created_at,"actor_name":v.actor.username}

@transaction.atomic
def apply(data,actor):
    fingerprint=digest(data)
    old=Versement.objects.filter(request_id=data["request_id"]).first()
    if old:
        if old.request_hash!=fingerprint: raise ValidationError("Identifiant déjà utilisé.")
        return old,False
    original=None
    if data["kind"]=="CANCEL":
        original=Versement.objects.filter(pk=data["original"],original__isnull=True).first()
        if not original or Versement.objects.filter(original=original).exists(): raise ValidationError("Versement introuvable ou déjà annulé.")
        name,phone,amount,mode=original.client_name,original.client_phone,original.amount,original.payment_mode
    else:
        name=data["client_name"] or "Client indépendant"
        phone=data["client_phone"] if data["client_name"] else ""
        amount,mode=data["amount"],data["payment_mode"]
    prefix="AVD" if original else "VD"
    obj=Versement.objects.create(reference=f"{prefix}-{timezone.localdate().year}-{uuid4().hex[:12].upper()}",request_id=data["request_id"],request_hash=fingerprint,client_name=name,client_phone=phone,amount=amount,payment_mode=mode,note=data["note"],original=original,actor=actor)
    return obj,True

@transaction.atomic
def submit(request):
    Profile.objects.select_for_update().get(user=request.user)
    if not isinstance(request.data,dict): return Response({"error":"Données invalides."},status=400)
    try: key=UUID(str(request.data.get("request_id")))
    except (ValueError,TypeError,AttributeError): return Response({"error":"Identifiant invalide."},status=400)
    old=Rejection.objects.filter(request_id=key).first()
    if old: return Response({"error":old.message,"rejected":True},status=400)
    try:
        ser=Input(data=request.data);ser.is_valid(raise_exception=True)
        obj,created=apply(ser.validated_data,request.user)
    except ValidationError as exc:
        message=error_message(exc.detail)
        if Versement.objects.filter(request_id=key).exists(): return Response({"error":message},status=400)
        Rejection.objects.create(request_id=key,message=message)
        return Response({"error":message,"rejected":True},status=400)
    return Response(row(obj),status=201 if created else 200)

@api_view(["GET","POST"])
@permission_classes([OwnerOnly])
def list_create(request):
    if request.method=="POST":
        try: return submit(request)
        except IntegrityError: return Response({"error":"Conflit. Reprenez la même opération."},status=409)
    start,end=period(request.query_params)
    qs=during(Versement.objects.select_related("actor","original","cancellation"),start,end)
    q=request.query_params.get("q","")[:150].strip()
    if q: qs=qs.filter(Q(client_name__icontains=q)|Q(client_phone__icontains=q)|Q(reference__icontains=q))
    mode=request.query_params.get("mode","")
    if mode:
        if mode not in MODES: raise ValidationError("Mode invalide.")
        qs=qs.filter(payment_mode=mode)
    incoming=qs.filter(original__isnull=True).aggregate(v=Sum("amount"))["v"] or Decimal(0)
    outgoing=qs.filter(original__isnull=False).aggregate(v=Sum("amount"))["v"] or Decimal(0)
    pager=PageNumberPagination();items=pager.paginate_queryset(qs,request)
    result=pager.get_paginated_response([row(v) for v in items])
    result.data["totals"]={"incoming":str(incoming),"outgoing":str(outgoing),"net":str(incoming-outgoing)}
    return result

@api_view(["GET"])
@permission_classes([OwnerOnly])
def clients(request):
    q=request.query_params.get("q","")[:150].strip()
    if not q: return Response([])
    # Suggestions only; no customer account or automatic debt allocation.
    sales=Sale.objects.exclude(customer_name="").filter(Q(customer_name__icontains=q)|Q(customer_phone__icontains=q)).order_by().values("customer_name","customer_phone")
    previous=Versement.objects.filter(original__isnull=True).exclude(client_name="Client indépendant").filter(Q(client_name__icontains=q)|Q(client_phone__icontains=q)).order_by().annotate(customer_name=F("client_name"),customer_phone=F("client_phone")).values("customer_name","customer_phone")
    return Response(list(sales.union(previous).order_by("customer_name","customer_phone")[:20]))

@api_view(["GET"])
@permission_classes([OwnerOnly])
def receipt(request,pk):
    v=Versement.objects.select_related("actor","original","cancellation").filter(pk=pk).first()
    if not v: return Response(status=404)
    paper=request.query_params.get("paper","A5");orientation=request.query_params.get("orientation","portrait")
    if paper not in ("A4","A5") or orientation not in ("portrait","landscape"): raise ValidationError("Format invalide.")
    rows=[("Référence",v.reference),("Client",v.client_name),("Téléphone",v.client_phone),("Date",timezone.localtime(v.created_at).strftime("%d/%m/%Y %H:%M")),("Montant",money(v.amount)),("Mode",{"ESPECES":"Espèces","MOBILE":"Mobile Money","VIREMENT":"Virement","CHEQUE":"Chèque"}.get(v.payment_mode,v.payment_mode)),("Observation",v.note),("Utilisateur",v.actor.username)]
    if v.original_id: rows.append(("Versement annulé",v.original.reference))
    elif hasattr(v,"cancellation"): rows.append(("Statut","ANNULÉ — "+v.cancellation.reference))
    rows=[(k,value) for k,value in rows if value or k not in ("Téléphone","Observation")]
    title="Annulation de versement" if v.original_id else "Reçu de versement"
    response=HttpResponse(document(title,rows,["Encaissement hors vente détaillée. Ne constitue pas une facture ni un règlement de dette."],paper,orientation,receipt_style=True),content_type="application/pdf")
    response["Content-Disposition"]=('attachment' if request.query_params.get("download")=="1" else 'inline')+f'; filename="{v.reference}.pdf"'
    response["Cache-Control"]="private, no-store"
    return response
