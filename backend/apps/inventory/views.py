from datetime import timedelta
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.http import HttpResponse
from rest_framework.exceptions import ValidationError
from django.db import IntegrityError
from django.db.models import Sum,F,Q,Value,DecimalField
from django.db.models.functions import Coalesce
from rest_framework.decorators import api_view,permission_classes
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from apps.products.views import OwnerOnly
from apps.products.models import Product,OpeningMovement
from .models import Supplier,Movement,Balance
from .serializers import SupplierSerializer,MovementInput,MovementSerializer,MovementSummarySerializer
from .services import record,fcfa

def paginate(request,qs,serializer):
    pager=PageNumberPagination()
    page=pager.paginate_queryset(qs,request)
    return pager.get_paginated_response(serializer(page,many=True).data)

def supplier_query():
    from apps.finance.models import Entry
    from apps.finance.services import money
    from django.db.models import OuterRef,Subquery
    sub=Entry.objects.filter(kind="SUPPLIER",purchase__supplier_id=OuterRef("pk")).order_by().values("purchase__supplier_id").annotate(v=Sum("amount")).values("v")
    return Supplier.objects.annotate(initial_debt=Coalesce(Sum(F("movement__total")-F("movement__paid"),filter=Q(movement__kind="IN",movement__reason="ACHAT")),Value(0),output_field=money),settled=Coalesce(Subquery(sub,output_field=money),Value(0,output_field=money))).annotate(debt=F("initial_debt")-F("settled"))

@api_view(["GET","POST"])
@permission_classes([OwnerOnly])
def suppliers(request):
    if request.method=="GET":
        qs=supplier_query()
        q=request.query_params.get("q","")[:150]
        if q: qs=qs.filter(Q(name__icontains=q)|Q(phone__icontains=q))
        if request.query_params.get("state")!="all": qs=qs.filter(active=True)
        return paginate(request,qs.order_by("name","id"),SupplierSerializer)
    ser=SupplierSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    try: ser.save()
    except IntegrityError: return Response({"error":"Fournisseur déjà existant."},status=409)
    return Response(ser.data,status=201)

@api_view(["GET","PATCH"])
@permission_classes([OwnerOnly])
def supplier_detail(request,pk):
    supplier=supplier_query().filter(pk=pk).first()
    if not supplier: return Response({"error":"Fournisseur introuvable."},status=404)
    if request.method=="GET": return Response(SupplierSerializer(supplier).data)
    ser=SupplierSerializer(supplier,data=request.data,partial=True)
    ser.is_valid(raise_exception=True)
    try: ser.save()
    except IntegrityError: return Response({"error":"Fournisseur déjà existant."},status=409)
    return Response(ser.data)

@api_view(["GET","POST"])
@permission_classes([OwnerOnly])
def movements(request):
    if request.method=="POST":
        ser=MovementInput(data=request.data);ser.is_valid(raise_exception=True)
        try: obj,created=record(ser.validated_data,request.user)
        except IntegrityError: return Response({"error":"Conflit de données, aucune opération supplémentaire enregistrée."},status=409)
        return Response(MovementSerializer(obj).data,status=201 if created else 200)
    return paginate(request,movement_query(request),MovementSummarySerializer)

def movement_query(request):
    from apps.finance.services import annotate_purchases
    qs=annotate_purchases(Movement.objects.select_related("supplier","actor"))
    kind=request.query_params.get("kind")
    if kind in Movement.Kind.values: qs=qs.filter(kind=kind)
    q=request.query_params.get("q","")[:180]
    if q: qs=qs.filter(Q(reference__icontains=q)|Q(lines__product_name__icontains=q)|Q(supplier__name__icontains=q)).distinct()
    supplier=request.query_params.get("supplier","")
    if supplier.isdecimal(): qs=qs.filter(supplier_id=supplier)
    return qs.order_by("-created_at","-id")

@api_view(["GET"])
@permission_classes([OwnerOnly])
def movement_detail(request,pk):
    from apps.finance.services import annotate_purchases
    obj=annotate_purchases(Movement.objects.select_related("actor","supplier")).prefetch_related("lines").filter(pk=pk).first()
    return Response(MovementSerializer(obj).data) if obj else Response({"error":"Mouvement introuvable."},status=404)

@api_view(["GET"])
@permission_classes([OwnerOnly])
def opening(request):
    qs=OpeningMovement.objects.select_related("product","actor").order_by("-created_at","-id")
    q=request.query_params.get("q","")[:180]
    if q: qs=qs.filter(product__search_text__contains=__import__("apps.products.search",fromlist=["normalize_search"]).normalize_search(q))
    pager=PageNumberPagination();page=pager.paginate_queryset(qs,request)
    return pager.get_paginated_response([{"id":x.pk,"product_name":x.product.name,"quantity":str(x.quantity),"unit_cost":str(x.unit_cost),"actor":x.actor.username,"created_at":x.created_at} for x in page])

@api_view(["GET"])
@permission_classes([OwnerOnly])
def summary(request):
    return Response(stock_summary())

def stock_summary():
    qs=Product.objects.filter(active=True)
    # Existing opening movements retain their original acquisition cost, not later catalog price edits.
    from django.db.models import OuterRef,Subquery,ExpressionWrapper
    money=DecimalField(max_digits=30,decimal_places=3)
    opening_cost=Coalesce(Subquery(OpeningMovement.objects.filter(product_id=OuterRef("pk")).values("unit_cost")[:1]),F("purchase_price"))
    from django.db.models.functions import Round
    value=Coalesce(F("valuation__value"),Round(ExpressionWrapper(F("quantity")*opening_cost,output_field=money)),output_field=money)
    total=qs.aggregate(total=Sum(value))["total"] or 0
    return {"products":qs.count(),"out":qs.filter(quantity=0).count(),"low":qs.filter(quantity__gt=0,quantity__lte=F("threshold")).count(),"value":str(fcfa(__import__("decimal").Decimal(total)))}

def purchases_query(request):
    qs=movement_query(request).filter(kind="IN",reason="ACHAT")
    today=timezone.localdate()
    period=request.query_params.get("period","")
    start=end=None
    if period=="today": start=end=today
    elif period=="week": start=today-timedelta(days=today.weekday());end=today
    elif period=="month": start=today.replace(day=1);end=today
    elif period=="custom":
        try: start=parse_date(request.query_params.get("start",""));end=parse_date(request.query_params.get("end",""))
        except ValueError: raise ValidationError("Dates invalides.")
        if not start or not end or start>end: raise ValidationError("Période invalide.")
    elif period: raise ValidationError("Période inconnue.")
    if start: qs=qs.filter(created_at__date__gte=start,created_at__date__lte=end)
    mode=request.query_params.get("mode","")
    if mode=="credit": qs=qs.filter(paid=0,total__gt=0)
    elif mode in ("ESPECES","MOBILE","VIREMENT","CHEQUE"): qs=qs.filter(payment_mode=mode)
    elif mode: raise ValidationError("Mode de paiement inconnu.")
    return qs

@api_view(["GET"])
@permission_classes([OwnerOnly])
def purchases(request):
    qs=purchases_query(request)
    totals=qs.aggregate(total=Sum("total"),paid=Sum("net_paid"))
    result=paginate(request,qs,MovementSummarySerializer)
    total=totals["total"] or 0;paid=totals["paid"] or 0
    result.data["totals"]={"total":str(total),"paid":str(paid),"remaining":str(total-paid)}
    return result

@api_view(["GET"])
@permission_classes([OwnerOnly])
def purchase_pdf(request,pk):
    obj=Movement.objects.select_related("actor","supplier").prefetch_related("lines").filter(pk=pk,kind="IN",reason="ACHAT").first()
    if not obj: return Response(status=404)
    paper=request.query_params.get("paper","A4");orientation=request.query_params.get("orientation","portrait")
    if paper not in ("A4","A5") or orientation not in ("portrait","landscape"): raise ValidationError("Format PDF invalide.")
    from .purchase_pdf import render
    response=HttpResponse(render(obj,paper,orientation),content_type="application/pdf")
    disposition="attachment" if request.query_params.get("download")=="1" else "inline"
    response["Content-Disposition"]=f'{disposition}; filename="{obj.reference}.pdf"'
    response["Cache-Control"]="private, no-store"
    return response
