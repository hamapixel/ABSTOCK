from django.http import FileResponse
from tempfile import TemporaryFile
from zipfile import ZipFile, ZIP_STORED
from django.views.decorators.cache import never_cache
from rest_framework.decorators import api_view,permission_classes
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from apps.products.views import OwnerOnly
from apps.accounts.models import SecurityEvent
from .services import BackupError,create,list_backups,lookup,digest,locked

@never_cache
@api_view(["GET","POST"])
@permission_classes([OwnerOnly])
def backups(request):
    if request.method=="POST":
        # Re-authentication for access to full business data.
        password=request.data.get("password") if isinstance(request.data,dict) else None
        from apps.accounts.services import consume_attempt
        if not consume_attempt("backup",str(request.user.pk),5): return Response({"error":"Trop de tentatives. Réessayez dans cinq minutes."},status=429)
        if not isinstance(password,str) or len(password)>256 or not request.user.check_password(password):
            return Response({"error":"Mot de passe incorrect."},status=400)
        try: item=create()
        except BackupError as e: return Response({"error":str(e)},status=409)
        SecurityEvent.objects.create(actor=request.user,action="backup_create",target=item["name"])
        return Response(item,status=201)
    items=list_backups()
    pager=PageNumberPagination()
    return pager.get_paginated_response(pager.paginate_queryset(items,request))

@never_cache
@api_view(["POST"])
@permission_classes([OwnerOnly])
def download(request,name):
    from apps.accounts.services import consume_attempt
    password=request.data.get("password") if isinstance(request.data,dict) else None
    if not consume_attempt("backup_download",str(request.user.pk),5): return Response({"error":"Trop de tentatives."},status=429)
    if not isinstance(password,str) or len(password)>256 or not request.user.check_password(password):
        return Response({"error":"Mot de passe incorrect."},status=400)
    try:
        with locked():
            path,meta=lookup(name)
            if digest(path)!=meta["sha256"]: raise BackupError("Intégrité invalide.")
            stream=TemporaryFile()
            try:
                with ZipFile(stream,"w",compression=ZIP_STORED,allowZip64=True) as archive:
                    archive.write(path,path.name)
                    archive.write(path.with_suffix(".json"),path.with_suffix(".json").name)
                stream.seek(0)
            except Exception:
                stream.close()
                raise
    except (BackupError,OSError): return Response({"error":"Sauvegarde indisponible ou invalide."},status=404)
    try: SecurityEvent.objects.create(actor=request.user,action="backup_download",target=name)
    except Exception: stream.close();raise
    return FileResponse(stream,as_attachment=True,filename=name.removesuffix(".dump")+".zip",content_type="application/zip")

@never_cache
@api_view(["GET"])
@permission_classes([OwnerOnly])
def audit(request):
    qs=SecurityEvent.objects.select_related("actor").order_by("-created_at","-id")
    q=request.query_params.get("q","")[:100].strip()
    if q:
        from django.db.models import Q
        qs=qs.filter(Q(action__icontains=q)|Q(target__icontains=q)|Q(actor__username__icontains=q))
    pager=PageNumberPagination();rows=pager.paginate_queryset(qs,request)
    return pager.get_paginated_response([{"id":x.id,"action":x.action,"target":x.target,"actor":x.actor.username if x.actor else "Système","created_at":x.created_at} for x in rows])
