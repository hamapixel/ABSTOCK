from django.db import transaction,IntegrityError
from django.db.models import Q
from django.http import HttpResponse
from django.views.decorators.http import require_safe
from rest_framework.decorators import api_view,permission_classes
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from rest_framework import serializers
from apps.products.views import OwnerOnly
from apps.products.photos import prepare_photo
from apps.accounts.models import Profile, SecurityEvent
from .models import Document,Branding
from .serializers import OfferInput,DocumentDetail,DocumentSummary
from .services import branding,issue_offer

def image_response(content):
    if not content: return Response({"error":"Image introuvable."},status=404)
    r=HttpResponse(bytes(content),content_type="image/jpeg")
    r["Cache-Control"]="private, no-store";r["X-Content-Type-Options"]="nosniff"
    return r

# The company logo is intentionally public on the sign-in screen.
# Read only, no creation on anonymous requests, no header or other business data.
@require_safe
def login_logo(request):
    content=Branding.objects.filter(pk=1).values_list("logo",flat=True).first()
    if not content:
        response=HttpResponse(status=404)
        response["Cache-Control"]="no-store"
        return response
    return image_response(content)

@api_view(["GET","PATCH"])
@permission_classes([OwnerOnly])
def settings(request):
    b=branding()
    if request.method=="PATCH":
        class Input(serializers.Serializer):
            footer=serializers.CharField(max_length=500,allow_blank=True,required=False)
            terms=serializers.CharField(max_length=500,allow_blank=True,required=False)
        s=Input(data=request.data);s.is_valid(raise_exception=True)
        with transaction.atomic():
            Profile.objects.select_for_update().get(user=request.user)
            b=branding()
            for k,v in s.validated_data.items(): setattr(b,k,v)
            b.save(update_fields=list(s.validated_data))
    return Response({"footer":b.footer,"terms":b.terms,"has_logo":bool(b.logo),"has_header":bool(b.header)})

@api_view(["GET","POST","DELETE"])
@permission_classes([OwnerOnly])
def branding_image(request,field):
    if field not in ("logo","header"): return Response(status=404)
    if request.method=="GET": return image_response(getattr(branding(),field))
    content=None
    if request.method=="POST":
        f=request.FILES.get("file")
        if not f or f.size>5*1024*1024: return Response({"error":"Image de 5 Mo maximum."},status=400)
        try: content=prepare_photo(f)
        except ValueError as e: return Response({"error":str(e)},status=400)
    with transaction.atomic():
        Profile.objects.select_for_update().get(user=request.user)
        b=branding();setattr(b,field,content);b.save(update_fields=[field])
    return Response({"ok":True})

@api_view(["GET","POST"])
@permission_classes([OwnerOnly])
def documents(request):
    if request.method=="POST":
        s=OfferInput(data=request.data);s.is_valid(raise_exception=True)
        try: obj,created=issue_offer(s.validated_data,request.user)
        except IntegrityError: return Response({"error":"Conflit, réessayez avec la même référence."},status=409)
        return Response(DocumentDetail(obj).data,status=201 if created else 200)
    qs=Document.objects.defer("snapshot","logo","header")
    kind=request.query_params.get("kind","")
    if kind in ("INVOICE","QUOTE","PROFORMA"): qs=qs.filter(kind=kind)
    q=request.query_params.get("q","")[:150].strip()
    if q: qs=qs.filter(Q(reference__icontains=q)|Q(customer_name__icontains=q))
    sale=request.query_params.get("sale","")
    if sale.isdecimal(): qs=qs.filter(sale_id=sale)
    pager=PageNumberPagination();page=pager.paginate_queryset(qs.order_by("-issued_at","-id"),request)
    return pager.get_paginated_response(DocumentSummary(page,many=True).data)

@api_view(["GET"])
@permission_classes([OwnerOnly])
def detail(request,pk):
    obj=Document.objects.filter(pk=pk).first()
    return Response(DocumentDetail(obj).data) if obj else Response(status=404)

@api_view(["GET"])
@permission_classes([OwnerOnly])
def sale_invoice(request,pk):
    obj=Document.objects.filter(sale_id=pk).first()
    return Response(DocumentDetail(obj).data) if obj else Response(status=404)

@api_view(["GET"])
@permission_classes([OwnerOnly])
def pdf(request,pk):
    obj=Document.objects.filter(pk=pk).first()
    if not obj: return Response(status=404)
    paper=request.query_params.get("paper","A4");orientation=request.query_params.get("orientation","portrait")
    if paper not in ("A4","A5") or orientation not in ("portrait","landscape"): return Response({"error":"Format invalide."},status=400)
    from .pdf import render
    result=HttpResponse(render(obj,paper,orientation,printed_by=request.user.get_full_name() or request.user.username),content_type="application/pdf")
    disposition="attachment" if request.query_params.get("download")=="1" else "inline"
    result["Content-Disposition"]=f'{disposition}; filename="{obj.reference}.pdf"'
    result["Cache-Control"]="private, no-store"
    return result

@api_view(["POST"])
@permission_classes([OwnerOnly])
def complete_branding(request,pk):
    if not isinstance(request.data,dict) or request.data.get("confirm") is not True:
        return Response({"error":"Confirmation obligatoire."},status=400)
    with transaction.atomic():
        Profile.objects.select_for_update().get(user=request.user)
        obj=Document.objects.select_for_update().filter(pk=pk).first()
        if obj is None: return Response({"error":"Document introuvable."},status=404)
        b=branding()
        fields=[]
        for field in ("logo","header"):
            if not getattr(obj,field) and getattr(b,field):
                setattr(obj,field,getattr(b,field))
                fields.append(field)
        if fields:
            obj.save(update_fields=fields)
            SecurityEvent.objects.create(actor=request.user,action="document_branding_complete",target=obj.reference+":"+",".join(fields))
    return Response(DocumentDetail(obj).data)
