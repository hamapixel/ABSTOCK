from uuid import UUID
from django.db import transaction,IntegrityError
from django.db.models import Q
from django.http import HttpResponse
from rest_framework.decorators import api_view,permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from apps.accounts.models import Profile
from apps.products.views import OwnerOnly
from apps.sales.views import error_message
from .models import Entry,Rejection
from .serializers import Input,EntrySerializer
from .services import period,summary,serialized,journal,during,purchases,annotate_purchases,apply

def page(request,qs,transform):
    pager=PageNumberPagination();items=pager.paginate_queryset(qs,request)
    return pager.get_paginated_response([transform(x) for x in items])

@api_view(["GET"])
@permission_classes([OwnerOnly])
@transaction.atomic
def overview(request):
    Profile.objects.select_for_update().get(user=request.user)
    start,end=period(request.query_params)
    return Response({"start":start,"end":end,**serialized(summary(start,end))})

@api_view(["GET"])
@permission_classes([OwnerOnly])
def history(request):
    start,end=period(request.query_params)
    return page(request,journal(start,end),serialized)

@api_view(["GET"])
@permission_classes([OwnerOnly])
def debts(request):
    qs=annotate_purchases(purchases().select_related("supplier")).filter(balance__gt=0,supplier__isnull=False)
    q=request.query_params.get("q","")[:150].strip()
    if q: qs=qs.filter(Q(reference__icontains=q)|Q(supplier__name__icontains=q))
    return page(request,qs.order_by("supplier__name","-created_at","-id"),lambda x:{"id":x.id,"reference":x.reference,"supplier_name":x.supplier.name,"created_at":x.created_at,"total":str(x.total),"paid":str(x.net_paid),"remaining":str(x.balance)})

@api_view(["GET","POST"])
@permission_classes([OwnerOnly])
def entries(request):
    if request.method=="GET":
        start,end=period(request.query_params)
        qs=during(Entry.objects.select_related("actor","purchase__supplier","reversal"),start,end)
        kind=request.query_params.get("kind","")
        if kind=="expense": qs=qs.filter(kind__in=["EXPENSE","REVERSAL"])
        elif kind=="supplier": qs=qs.filter(kind="SUPPLIER")
        q=request.query_params.get("q","")[:150]
        if q: qs=qs.filter(Q(note__icontains=q)|Q(reference__icontains=q)|Q(purchase__supplier__name__icontains=q))
        return page(request,qs,lambda x:EntrySerializer(x).data)
    try: return submit(request)
    except IntegrityError: return Response({"error":"Conflit. Reprenez la même opération."},status=409)

@transaction.atomic
def submit(request):
    Profile.objects.select_for_update().get(user=request.user)
    try: key=UUID(str(request.data.get("request_id")))
    except (ValueError,TypeError,AttributeError): return Response({"error":"Identifiant invalide."},status=400)
    old=Rejection.objects.filter(request_id=key).first()
    if old: return Response({"error":old.message,"rejected":True},status=400)
    try:
        ser=Input(data=request.data);ser.is_valid(raise_exception=True)
        obj,created=apply(ser.validated_data,request.user)
    except ValidationError as exc:
        message=error_message(exc.detail)
        if Entry.objects.filter(request_id=key).exists(): return Response({"error":message},status=400)
        Rejection.objects.create(request_id=key,message=message)
        return Response({"error":message,"rejected":True},status=400)
    return Response(EntrySerializer(obj).data,status=201 if created else 200)

@api_view(["GET"])
@permission_classes([OwnerOnly])
@transaction.atomic
def report(request):
    Profile.objects.select_for_update().get(user=request.user)
    start,end=period(request.query_params)
    paper=request.query_params.get("paper","A4");orientation=request.query_params.get("orientation","portrait")
    if paper not in ("A4","A5") or orientation not in ("portrait","landscape"): raise ValidationError("Format invalide.")
    from .pdf import render
    response=HttpResponse(render(summary(start,end),start,end,paper,orientation),content_type="application/pdf")
    response["Content-Disposition"]=('attachment' if request.query_params.get("download")=="1" else 'inline')+'; filename="rapport-finances.pdf"'
    response["Cache-Control"]="private, no-store"
    return response

@api_view(["GET"])
@permission_classes([OwnerOnly])
def receipt(request,pk):
    obj=Entry.objects.select_related("actor","purchase__supplier").filter(pk=pk).first()
    if not obj: return Response(status=404)
    from .pdf import render_entry
    response=HttpResponse(render_entry(obj),content_type="application/pdf")
    response["Content-Disposition"]=('attachment' if request.query_params.get("download")=="1" else 'inline')+f'; filename="{obj.reference}.pdf"'
    response["Cache-Control"]="private, no-store"
    return response
