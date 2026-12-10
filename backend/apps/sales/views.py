from django.db import IntegrityError
from django.db.models import Q
from rest_framework.decorators import api_view,permission_classes
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from apps.products.views import OwnerOnly
from .models import Sale
from .serializers import SaleInput,SaleSerializer,SaleSummarySerializer
from .services import checkout

@api_view(["GET","POST"])
@permission_classes([OwnerOnly])
def sales(request):
    if request.method=="POST":
        s=SaleInput(data=request.data);s.is_valid(raise_exception=True)
        try: obj,created=checkout(s.validated_data,request.user)
        except IntegrityError: return Response({"error":"Conflit : vente non enregistrée. Réessayez."},status=409)
        return Response(SaleSerializer(obj).data,status=201 if created else 200)
    qs=Sale.objects.select_related("actor")
    q=request.query_params.get("q","")[:150].strip()
    if q: qs=qs.filter(Q(reference__icontains=q)|Q(customer_name__icontains=q)|Q(customer_phone__icontains=q))
    pager=PageNumberPagination();page=pager.paginate_queryset(qs.order_by("-created_at","-id"),request)
    return pager.get_paginated_response(SaleSummarySerializer(page,many=True).data)

@api_view(["GET"])
@permission_classes([OwnerOnly])
def detail(request,pk):
    obj=Sale.objects.select_related("actor").prefetch_related("lines__stock_line").filter(pk=pk).first()
    return Response(SaleSerializer(obj).data) if obj else Response({"error":"Vente introuvable."},status=404)
