from django.db.models import Q,F,Sum,Value,DecimalField,OuterRef,Subquery,CharField,Case,When,Min,Count
from django.db.models.functions import Coalesce,Lower,Trim,Cast,Concat
from django.db import IntegrityError,transaction
from rest_framework.exceptions import ValidationError
from apps.accounts.models import Profile
from uuid import UUID
from django.http import HttpResponse
from rest_framework.decorators import api_view,permission_classes
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from apps.products.views import OwnerOnly
from apps.sales.models import Sale
from apps.sales.serializers import SaleSerializer
from .models import Adjustment,Rejection
from .serializers import AdjustmentInput,AdjustmentSerializer
from .services import state,display_state,returned,plan,apply

money=DecimalField(max_digits=30,decimal_places=0)
def sale_query(request):
    qs=Sale.objects.all()
    for field in ("collected","credit","refunded"):
        sub=Adjustment.objects.filter(sale_id=OuterRef("pk")).order_by().values("sale_id").annotate(v=Sum(field)).values("v")
        qs=qs.annotate(**{"adj_"+field:Coalesce(Subquery(sub,output_field=money),Value(0,output_field=money))})
    qs=qs.annotate(net_total=F("total")-F("adj_credit"),net_paid=F("paid")+F("adj_collected")-F("adj_refunded"),balance=F("total")-F("adj_credit")-F("paid")-F("adj_collected")+F("adj_refunded"))
    q=request.query_params.get("q","")[:150].strip()
    if q: qs=qs.filter(Q(customer_name__icontains=q)|Q(customer_phone__icontains=q)|Q(reference__icontains=q))
    # A phone plus normalized name identifies a group; missing phone never merges homonyms.
    qs=qs.annotate(client_key=Case(When(customer_phone="",then=Concat(Value("sale:"),Cast("id",CharField()))),default=Concat(Value("client:"),Lower(Trim("customer_name")),Value("|"),Trim("customer_phone")),output_field=CharField()))
    key=request.query_params.get("client","")[:300]
    if key: qs=qs.filter(client_key=key)
    return qs

def paginate(request,qs,transform):
    pager=PageNumberPagination();page=pager.paginate_queryset(qs,request)
    return pager.get_paginated_response([transform(x) for x in page])

@api_view(["GET"])
@permission_classes([OwnerOnly])
def clients(request):
    qs=sale_query(request).filter(balance__gt=0)
    groups=qs.order_by().values("client_key").annotate(name=Min("customer_name"),phone=Min("customer_phone"),debt=Sum("balance"),count=Count("id")).order_by("name","client_key")
    result=paginate(request,groups,lambda x:{**x,"debt":str(x["debt"])})
    result.data["total_debt"]=str(qs.aggregate(v=Sum("balance"))["v"] or 0)
    return result

@api_view(["GET"])
@permission_classes([OwnerOnly])
def sales(request):
    qs=sale_query(request).order_by("-created_at","-id")
    if request.query_params.get("debt")=="1": qs=qs.filter(balance__gt=0)
    return paginate(request,qs,lambda s:{"id":s.pk,"reference":s.reference,"customer_name":s.customer_name,"customer_phone":s.customer_phone,"created_at":s.created_at,"total":str(s.net_total),"paid":str(s.net_paid),"remaining":str(s.balance)})

def detail_data(s):
    ops=list(s.adjustments.select_related("actor").all())
    result=SaleSerializer(s).data
    result["current"]=display_state(state(s,ops))
    past=returned(ops)
    for line in result["lines"]: line["returned"]=str(past.get(line["id"],0))
    result["operations"]=AdjustmentSerializer(ops,many=True).data
    return result

@api_view(["GET"])
@permission_classes([OwnerOnly])
def detail(request,pk):
    s=Sale.objects.select_related("actor").prefetch_related("lines__stock_line").filter(pk=pk).first()
    return Response(detail_data(s)) if s else Response(status=404)

@api_view(["POST"])
@permission_classes([OwnerOnly])
def preview(request,pk):
    s=Sale.objects.filter(pk=pk).first()
    if not s: return Response(status=404)
    serializer=AdjustmentInput(data=request.data);serializer.is_valid(raise_exception=True)
    return Response(display_state(plan(s,serializer.validated_data,list(s.adjustments.all()),check_mode=False)))

@api_view(["POST"])
@permission_classes([OwnerOnly])
def adjust(request,pk):
    try: return submit(request,pk)
    except IntegrityError: return Response({"error":"Conflit : vérifiez l'opération avec la même référence."},status=409)

@transaction.atomic
def submit(request,pk):
    Profile.objects.select_for_update().get(user=request.user)
    try: key=UUID(str(request.data.get("request_id")))
    except (ValueError,TypeError,AttributeError):
        return Response({"error":"Identifiant invalide."},status=400)
    previous=Rejection.objects.filter(request_id=key).first()
    if previous: return Response({"error":previous.message,"rejected":True},status=400)
    try:
        serializer=AdjustmentInput(data=request.data);serializer.is_valid(raise_exception=True)
        obj,created=apply(pk,serializer.validated_data,request.user)
    except ValidationError as exc:
        from apps.sales.views import error_message
        message=error_message(exc.detail)
        if Adjustment.objects.filter(request_id=key).exists():
            return Response({"error":message},status=400)
        Rejection.objects.create(request_id=key,message=message)
        return Response({"error":message,"rejected":True},status=400)
    return Response(AdjustmentSerializer(obj).data,status=201 if created else 200)

@api_view(["GET"])
@permission_classes([OwnerOnly])
def receipt(request,pk):
    obj=Adjustment.objects.select_related("sale","actor").filter(pk=pk).first()
    if not obj: return Response(status=404)
    from .pdf import render
    response=HttpResponse(render(obj),content_type="application/pdf")
    response["Content-Disposition"]=f'inline; filename="{obj.reference}.pdf"'
    response["Cache-Control"]="private, no-store"
    return response
