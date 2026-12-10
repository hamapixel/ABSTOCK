from io import BytesIO
from zipfile import ZipFile, BadZipFile
from django.db import IntegrityError, transaction
from django.db.models import Q, F
from django.http import HttpResponse
from openpyxl import Workbook, load_workbook
from rest_framework import status, serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from apps.accounts.services import has_permission
from .models import Product, Unit
from .serializers import ProductSerializer, UnitSerializer, validate_batch

class OwnerOnly(BasePermission):
    def has_permission(self, request, view):
        return has_permission(request.user,"products.create")

def catalog(request):
    qs=Product.objects.select_related("unit").prefetch_related("packagings")
    q=request.query_params.get("q","")[:180].strip()
    if q: qs=qs.filter(Q(name__icontains=q)|Q(reference__icontains=q)|Q(barcode__icontains=q)|Q(category__icontains=q))
    state=request.query_params.get("state","active")
    if state=="archived": qs=qs.filter(active=False)
    elif state!="all":
        qs=qs.filter(active=True)
        if state=="low": qs=qs.filter(quantity__gt=0,quantity__lte=F("threshold"))
        elif state=="out": qs=qs.filter(quantity=0)
        elif state=="available": qs=qs.filter(quantity__gt=0)
    order=request.query_params.get("sort","name")
    if order not in ["name","-name","sale_price","-sale_price","quantity","-quantity"]: order="name"
    return qs.order_by(order,"id")

@api_view(["GET","POST"])
@permission_classes([OwnerOnly])
def units(request):
    if request.method=="GET": return Response(UnitSerializer(Unit.objects.order_by("name"),many=True).data)
    serializer=UnitSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try: serializer.save()
    except IntegrityError: return Response({"error":"Unité déjà existante."},status=409)
    return Response(serializer.data,status=201)

@api_view(["GET","POST"])
@permission_classes([OwnerOnly])
def products(request):
    if request.method=="GET":
        pager=PageNumberPagination()
        page=pager.paginate_queryset(catalog(request),request)
        return pager.get_paginated_response(ProductSerializer(page,many=True).data)
    ser=ProductSerializer(data=request.data,context={"request":request})
    ser.is_valid(raise_exception=True)
    try: ser.save()
    except IntegrityError: return Response({"error":"Produit ou conditionnement déjà existant."},status=409)
    return Response(ser.data,status=201)

@api_view(["GET","PATCH"])
@permission_classes([OwnerOnly])
def detail(request,pk):
    if request.method=="GET":
        obj=Product.objects.select_related("unit").prefetch_related("packagings").filter(pk=pk).first()
        return Response(ProductSerializer(obj).data) if obj else Response({"error":"Produit introuvable."},status=404)
    try:
        with transaction.atomic():
            obj=Product.objects.select_for_update().filter(pk=pk).first()
            if not obj: return Response({"error":"Produit introuvable."},status=404)
            ser=ProductSerializer(obj,data=request.data,partial=True,context={"request":request})
            ser.is_valid(raise_exception=True)
            ser.save()
            return Response(ser.data)
    except IntegrityError: return Response({"error":"Produit ou conditionnement déjà existant."},status=409)

@api_view(["POST"])
@permission_classes([OwnerOnly])
def batch(request):
    if not isinstance(request.data,dict): raise serializers.ValidationError("Objet attendu.")
    validators,errors=validate_batch(request.data.get("rows"),{"request":request})
    if errors: return Response({"error":"Vérifiez les lignes indiquées.","rows":errors},status=400)
    try:
        with transaction.atomic():
            for ser in validators: ser.save()
    except IntegrityError: return Response({"error":"Doublon détecté. Aucun produit enregistré."},status=409)
    return Response({"created":len(validators)},status=201)

HEADERS=["Nom","Référence","Code-barres","Unité","Prix achat","Prix vente","Stock initial","Seuil","Catégorie","Description"]
def workbook_response(rows,filename):
    wb=Workbook(write_only=True); ws=wb.create_sheet("Produits"); ws.append(HEADERS)
    from openpyxl.cell import WriteOnlyCell
    for row in rows:
        cells=[]
        for value in row:
            cell=WriteOnlyCell(ws,value=value)
            if isinstance(value,str): cell.data_type="s"
            cells.append(cell)
        ws.append(cells)
    buf=BytesIO(); wb.save(buf)
    response=HttpResponse(buf.getvalue(),content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"]='attachment; filename="'+filename+'"'
    return response

@api_view(["GET"])
@permission_classes([OwnerOnly])
def template(request):
    return workbook_response([], "modele-produits.xlsx")

@api_view(["GET"])
@permission_classes([OwnerOnly])
def export(request):
    rows=((p.name,p.reference,p.barcode,p.unit.name,p.purchase_price,p.sale_price,p.quantity,p.threshold,p.category,p.description)
          for p in catalog(request).iterator(chunk_size=500))
    return workbook_response(rows,"produits.xlsx")

@api_view(["POST"])
@permission_classes([OwnerOnly])
def preview(request):
    upload=request.FILES.get("file")
    if not upload or upload.size>5*1024*1024 or not upload.name.lower().endswith(".xlsx"):
        return Response({"error":"Fichier .xlsx de 5 Mo maximum."},status=400)
    try:
        with ZipFile(upload) as z:
            if sum(i.file_size for i in z.infolist())>30*1024*1024: raise ValueError()
        upload.seek(0)
        wb=load_workbook(upload,read_only=True,data_only=False,keep_links=False)
        try:
            ws=wb.active
            if ws.max_column and ws.max_column>10: raise ValueError()
            it=ws.iter_rows(max_col=10,values_only=True)
            if list(next(it,()))!=HEADERS:
                return Response({"error":"Utilisez le modèle Excel fourni."},status=400)
            rows=[]; unit_map={u.name.casefold():u.id for u in Unit.objects.all()}
            for index,row in enumerate(it,2):
                if index>501: return Response({"error":"500 lignes maximum par fichier."},status=400)
                if not any(x is not None for x in row): continue
                if any(isinstance(x,str) and x.startswith("=") for x in row):
                    return Response({"error":f"Formules interdites : ligne {index}."},status=400)
                def value(i,default=""):
                    return str(row[i]) if row[i] is not None else default
                rows.append({"name":value(0),"reference":value(1),"barcode":value(2),"unit":unit_map.get(value(3).strip().casefold()),
                    "purchase_price":value(4),"sale_price":value(5),"quantity":value(6,"0"),"threshold":value(7,"0"),"category":value(8),"description":value(9)})
        finally: wb.close()
    except Exception:
        return Response({"error":"Fichier Excel invalide ou trop volumineux."},status=400)
    _,errors=validate_batch(rows,{"request":request})
    return Response({"rows":rows,"errors":errors,"valid":not errors})
