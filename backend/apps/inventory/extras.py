from io import BytesIO
from zipfile import ZipFile
from decimal import Decimal
from django.http import HttpResponse
from django.utils import timezone
from openpyxl import Workbook,load_workbook
from openpyxl.cell import WriteOnlyCell
from rest_framework.decorators import api_view,permission_classes
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from apps.products.models import Product
from apps.products.views import OwnerOnly
from .models import StockNotice
from .serializers import InputLine
from .views import movement_query

COUNT_HEADERS=["Référence","Produit","Unité","Stock théorique","Stock physique"]
def append(ws,values):
    cells=[]
    for v in values:
        cell=WriteOnlyCell(ws,value=v)
        if isinstance(v,str): cell.data_type="s"
        cells.append(cell)
    ws.append(cells)

def download(wb,filename):
    buf=BytesIO();wb.save(buf)
    response=HttpResponse(buf.getvalue(),content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"]='attachment; filename="'+filename+'"'
    response["Cache-Control"]="private, no-store"
    return response

@api_view(["GET"])
@permission_classes([OwnerOnly])
def notices(request):
    qs=StockNotice.objects.all()
    unread=qs.filter(read_at__isnull=True).count()
    pager=PageNumberPagination();page=pager.paginate_queryset(qs,request)
    response=pager.get_paginated_response([{"id":n.id,"kind":n.kind,"message":n.message,"movement":n.movement_id,"read":n.read_at is not None,"created_at":n.created_at} for n in page])
    response.data["unread"]=unread
    return response

@api_view(["POST"])
@permission_classes([OwnerOnly])
def read_notices(request):
    if not isinstance(request.data,dict): return Response({"error":"Requête invalide."},status=400)
    ids=request.data.get("ids")
    if not isinstance(ids,list) or not 1<=len(ids)<=200 or any(type(i) is not int or i<=0 for i in ids):
        return Response({"error":"Sélection invalide."},status=400)
    StockNotice.objects.filter(id__in=ids,read_at__isnull=True).update(read_at=timezone.now())
    return Response({"unread":StockNotice.objects.filter(read_at__isnull=True).count()})

@api_view(["GET"])
@permission_classes([OwnerOnly])
def count_template(request):
    wb=Workbook(write_only=True);ws=wb.create_sheet("Inventaire");append(ws,COUNT_HEADERS)
    for p in Product.objects.filter(active=True).select_related("unit").order_by("name","id").iterator(chunk_size=500):
        append(ws,[p.reference,p.name,p.unit.name,str(p.quantity),None])
    return download(wb,"inventaire.xlsx")

@api_view(["POST"])
@permission_classes([OwnerOnly])
def count_preview(request):
    f=request.FILES.get("file")
    if not f or f.size>5*1024*1024 or not f.name.lower().endswith(".xlsx"):
        return Response({"error":"Fichier Excel .xlsx de 5 Mo maximum."},status=400)
    raw=[]
    try:
        with ZipFile(f) as z:
            if sum(i.file_size for i in z.infolist())>30*1024*1024: raise ValueError()
        f.seek(0);wb=load_workbook(f,read_only=True,data_only=False,keep_links=False)
        try:
            ws=wb.active
            if ws.max_column and ws.max_column>5: raise ValueError()
            rows=ws.iter_rows(max_col=5,values_only=True)
            if list(next(rows,()))!=COUNT_HEADERS: return Response({"error":"Utilisez le modèle d'inventaire."},status=400)
            for i,row in enumerate(rows,2):
                if i>50001: return Response({"error":"Fichier trop volumineux."},status=400)
                if row[4] is None or str(row[4]).strip()=="": continue
                raw.append((i,row))
                if len(raw)>200: return Response({"error":"Comptez au maximum 200 produits par validation."},status=400)
        finally: wb.close()
    except Exception:
        return Response({"error":"Fichier Excel invalide."},status=400)
    if not raw: return Response({"error":"Saisissez au moins un stock physique."},status=400)
    refs={str(row[0] or "").strip().upper() for _,row in raw}
    products={p.reference:p for p in Product.objects.filter(active=True,reference__in=refs).select_related("unit")}
    errors={};result=[];seen=set()
    for i,row in raw:
        ref=str(row[0] or "").strip().upper()
        p=products.get(ref)
        if not p or ref in seen:
            errors[str(i)]="Référence inconnue, archivée ou répétée.";continue
        seen.add(ref)
        if row[2]!=p.unit.name:
            errors[str(i)]="Unité modifiée.";continue
        s=InputLine(data={"product":p.pk,"quantity":str(row[4]),"expected":str(row[3])})
        if not s.is_valid():
            errors[str(i)]="Quantité invalide.";continue
        physical=s.validated_data["quantity"]
        if s.validated_data["expected"]!=p.quantity:
            errors[str(i)]="Stock théorique modifié depuis le téléchargement. Actualisez le fichier.";continue
        if not p.unit.fractional and physical!=physical.to_integral_value():
            errors[str(i)]="Quantité entière requise.";continue
        result.append({"product":p.pk,"name":p.name,"reference":ref,"unit":p.unit.name,"quantity":str(physical),"expected":str(p.quantity),"delta":str(physical-p.quantity)})
    return Response({"valid":not errors,"errors":errors,"lines":result})

@api_view(["GET"])
@permission_classes([OwnerOnly])
def export_movements(request):
    wb=Workbook(write_only=True);ws=wb.create_sheet("Mouvements");details=wb.create_sheet("Articles")
    append(ws,["Référence","Date","Type","Motif","Fournisseur","Utilisateur","Total FCFA","Payé net FCFA","Reste achat FCFA","Observation"])
    append(details,["Mouvement","Produit","Unité","Conditionnement","Facteur","Quantité saisie","Variation base","Avant","Après","Coût unitaire base","Valeur FCFA"])
    for m in movement_query(request).prefetch_related("lines").iterator(chunk_size=200):
        append(ws,[m.reference,timezone.localtime(m.created_at).strftime("%d/%m/%Y %H:%M:%S"),m.get_kind_display(),m.reason,m.supplier.name if m.supplier else "",m.actor.username,str(m.total),str(m.net_paid),str(m.balance if m.kind=="IN" and m.reason=="ACHAT" else 0),m.note])
        for l in m.lines.all():
            append(details,[m.reference,l.product_name,l.unit_name,l.package_name,str(l.factor),str(l.quantity),str(l.delta),str(l.before),str(l.after),str(l.unit_cost),str(l.amount)])
    return download(wb,"mouvements-stock.xlsx")
