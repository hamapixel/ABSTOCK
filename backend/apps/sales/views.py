from uuid import UUID
from django.db import IntegrityError,transaction
from rest_framework.exceptions import ValidationError
from apps.accounts.models import Profile
from django.db.models import Q
from rest_framework.decorators import api_view,permission_classes
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from apps.products.views import OwnerOnly
from .models import Sale,SaleRejection
from .serializers import SaleInput,SaleSerializer,SaleSummarySerializer
from .services import checkout

@api_view(["GET","POST"])
@permission_classes([OwnerOnly])
def sales(request):
    if request.method=="POST":
        try: return submit_sale(request)
        except IntegrityError: return Response({"error":"Conflit : vérification nécessaire. Réessayez avec la même référence."},status=409)
    qs=Sale.objects.select_related("actor").prefetch_related("adjustments")
    q=request.query_params.get("q","")[:150].strip()
    if q: qs=qs.filter(Q(reference__icontains=q)|Q(customer_name__icontains=q)|Q(customer_phone__icontains=q))
    pager=PageNumberPagination();page=pager.paginate_queryset(qs.order_by("-created_at","-id"),request)
    return pager.get_paginated_response(SaleSummarySerializer(page,many=True).data)

@api_view(["GET"])
@permission_classes([OwnerOnly])
def detail(request,pk):
    obj=Sale.objects.select_related("actor").prefetch_related("lines__stock_line").filter(pk=pk).first()
    return Response(SaleSerializer(obj).data) if obj else Response({"error":"Vente introuvable."},status=404)

def error_message(value):
    if isinstance(value,dict): return " · ".join(f"{k}: {error_message(v)}" for k,v in value.items())
    if isinstance(value,list): return " · ".join(error_message(v) for v in value)
    return str(value)

@transaction.atomic
def submit_sale(request):
    # A definitive rejection is durable, just like a successful request.
    # Retrying a rejected UUID can never create a sale later.
    Profile.objects.select_for_update().get(user=request.user)
    try: key=UUID(str(request.data.get("request_id")))
    except (ValueError,TypeError,AttributeError):
        return Response({"error":"Identifiant de validation invalide."},status=400)
    rejected=SaleRejection.objects.filter(request_id=key).first()
    if rejected:
        return Response({"error":rejected.message,"rejected":True},status=400)
    try:
        s=SaleInput(data=request.data);s.is_valid(raise_exception=True)
        obj,created=checkout(s.validated_data,request.user)
    except ValidationError as exc:
        message=error_message(exc.detail)
        if Sale.objects.filter(request_id=key).exists():
            return Response({"error":message},status=400)
        SaleRejection.objects.create(request_id=key,message=message)
        return Response({"error":message,"rejected":True},status=400)
    return Response(SaleSerializer(obj).data,status=201 if created else 200)
