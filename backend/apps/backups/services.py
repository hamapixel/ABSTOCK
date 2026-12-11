import fcntl
import hashlib
import json
import os
import re
import subprocess
from contextlib import contextmanager
from datetime import datetime,timezone as utc
from pathlib import Path
from uuid import uuid4
from django.conf import settings
from django.db import connection
from django.db.migrations.recorder import MigrationRecorder
from django.utils import timezone

PATTERN=re.compile(r"quincapro-(auto|manual|safety)-\d{8}T\d{6}Z-[a-f0-9]{12}\.dump")
class BackupError(Exception): pass

def directory():
    root=Path(settings.BACKUP_DIR)
    root.mkdir(mode=0o700,parents=True,exist_ok=True)
    return root

@contextmanager
def locked():
    root=directory()
    with open(root/".lock","a+b") as lock:
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: raise BackupError("Une sauvegarde ou restauration est déjà en cours.")
        try: yield
        finally: fcntl.flock(lock,fcntl.LOCK_UN)

def config():
    db=connection.settings_dict
    return ["--host",db["HOST"],"--port",str(db["PORT"] or 5432),"--username",db["USER"],"--dbname",db["NAME"]],{**os.environ,"PGPASSWORD":db["PASSWORD"],"PGCONNECT_TIMEOUT":"10"}

def run(args,timeout=900):
    _,env=config()
    try:
        subprocess.run(args,env=env,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=timeout)
    except (OSError,subprocess.SubprocessError) as exc:
        raise BackupError("Opération PostgreSQL échouée. Vérifiez les journaux et l’espace disque.") from exc

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()

def migrations():
    return sorted([list(x) for x in MigrationRecorder(connection).applied_migrations()])

def metadata(path):
    if not PATTERN.fullmatch(path.name) or path.is_symlink() or not path.is_file():
        raise BackupError("Sauvegarde introuvable.")
    side=path.with_suffix(".json")
    if side.is_symlink(): raise BackupError("Métadonnées invalides.")
    try:
        data=json.loads(side.read_text())
        if data["name"]!=path.name or data["size"]!=path.stat().st_size or not re.fullmatch(r"[a-f0-9]{64}",data["sha256"]): raise ValueError()
        datetime.fromisoformat(data["created_at"])
        return data
    except (OSError,ValueError,KeyError,TypeError) as exc: raise BackupError("Sauvegarde incomplète ou invalide.") from exc

def lookup(name):
    if not isinstance(name,str) or not PATTERN.fullmatch(name): raise BackupError("Nom de sauvegarde invalide.")
    path=directory()/name
    return path,metadata(path)

def list_backups():
    out=[]
    for p in directory().glob("quincapro-*.dump"):
        try:
            m=metadata(p)
            out.append({k:m[k] for k in ("name","kind","size","created_at","sha256")})
        except (BackupError,KeyError): continue
    return sorted(out,key=lambda x:x["created_at"],reverse=True)

def create(kind="manual"):
    with locked(): return create_locked(kind)

def create_locked(kind):
    if kind not in ("manual","auto","safety"): raise BackupError("Type invalide.")
    root=directory()
    stamp=datetime.now(utc.utc).strftime("%Y%m%dT%H%M%SZ")
    name=f"quincapro-{kind}-{stamp}-{uuid4().hex[:12]}.dump"
    path=root/name;tmp=root/(name+".part");side=path.with_suffix(".json");temp_meta=root/(side.name+".part")
    args,_=config()
    try:
        # Reserve mode 0600 before pg_dump opens the file.
        fd=os.open(tmp,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
        run(["pg_dump",*args,"--format=custom","--no-owner","--no-privileges","--exclude-table-data=public.django_session","--file",str(tmp)])
        run(["pg_restore","--list",str(tmp)])
        data={"name":name,"kind":kind,"size":tmp.stat().st_size,"sha256":digest(tmp),"created_at":timezone.now().isoformat(),"database":connection.settings_dict["NAME"],"migrations":migrations()}
        if not data["size"]: raise BackupError("Sauvegarde vide.")
        fd=os.open(temp_meta,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        with os.fdopen(fd,"w") as f: json.dump(data,f);f.flush();os.fsync(f.fileno())
        with tmp.open("rb") as f: os.fsync(f.fileno())
        os.replace(tmp,path);os.replace(temp_meta,side)
        return {k:data[k] for k in ("name","kind","size","created_at","sha256")}
    except OSError as exc: raise BackupError("Écriture de la sauvegarde impossible.") from exc
    finally:
        tmp.unlink(missing_ok=True);temp_meta.unlink(missing_ok=True)

def automatic():
    with locked():
        today=timezone.localdate()
        existing=[x for x in list_backups() if x["kind"]=="auto"]
        if not any(datetime.fromisoformat(x["created_at"]).astimezone(timezone.get_current_timezone()).date()==today for x in existing):
            create_locked("auto")
        # Keep the 14 latest successful automatic copies; never remove manual/safety backups.
        for item in [x for x in list_backups() if x["kind"]=="auto"][14:]:
            path,_=lookup(item["name"]);path.unlink();path.with_suffix(".json").unlink(missing_ok=True)

def restore(name):
    with locked():
        path,meta=lookup(name)
        if meta.get("database")!=connection.settings_dict["NAME"] or meta.get("migrations")!=migrations():
            raise BackupError("Base ou version des migrations différente. Restauration refusée.")
        if digest(path)!=meta["sha256"]: raise BackupError("Intégrité SHA-256 invalide.")
        with connection.cursor() as cur:
            cur.execute("SELECT count(*) FROM pg_stat_activity WHERE datname=current_database() AND pid<>pg_backend_pid() AND backend_type='client backend'")
            if cur.fetchone()[0]: raise BackupError("Des connexions sont actives. Arrêtez frontend, backend et backup.")
        safety=create_locked("safety")
        connection.close()
        args,_=config()
        run(["pg_restore",*args,"--clean","--if-exists","--no-owner","--no-privileges","--single-transaction","--exit-on-error",str(path)])
        # Archives omit session rows, so old sessions cannot be revived.
        return safety["name"]
