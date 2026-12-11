from django.db import transaction
from django.http import HttpResponse
from rest_framework.decorators import api_view,permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from apps.accounts.models import Profile
from apps.products.views import OwnerOnly
from apps.finance.services import period
from .services import snapshot,alert_query,alert_row

@api_view(["GET"])
@permission_classes([OwnerOnly])
@transaction.atomic
def overview(request):
    Profile.objects.select_for_update().get(user=request.user)
    start,end=period(request.query_params)
    days=request.query_params.get("days","7")
    if days not in ("7","30"): raise ValidationError("Choisissez 7 ou 30 jours.")
    return Response(snapshot(start,end,int(days)))

@api_view(["GET"])
@permission_classes([OwnerOnly])
def alerts(request):
    kind=request.query_params.get("kind","all")
    if kind not in ("all","out","low"): raise ValidationError("Filtre invalide.")
    qs=alert_query(kind,request.query_params.get("q","")[:150])
    pager=PageNumberPagination();page=pager.paginate_queryset(qs,request)
    return pager.get_paginated_response([alert_row(p) for p in page])

@api_view(["GET"])
@permission_classes([OwnerOnly])
@transaction.atomic
def report(request):
    Profile.objects.select_for_update().get(user=request.user)
    start,end=period(request.query_params)
    paper=request.query_params.get("paper","A4");orientation=request.query_params.get("orientation","portrait")
    if paper not in ("A4","A5") or orientation not in ("portrait","landscape"): raise ValidationError("Format invalide.")
    from .pdf import render
    response=HttpResponse(render(snapshot(start,end),paper,orientation),content_type="application/pdf")
    response["Content-Disposition"]=('attachment' if request.query_params.get("download")=="1" else 'inline')+'; filename="rapport-commercial.pdf"'
    response["Cache-Control"]="private, no-store"
    return response
