"""Restore only into an automatically named scratch database, never the live database."""
from uuid import uuid4
import psycopg
from psycopg import sql
from django.core.management.base import BaseCommand,CommandError
from django.db import connection
from apps.backups.services import BackupError,locked,lookup,digest,config,run,migrations

class Command(BaseCommand):
    help="Vérifie une sauvegarde par une vraie restauration PostgreSQL dans une base temporaire isolée."
    def add_arguments(self,parser):
        parser.add_argument("name")
    def handle(self,*args,**options):
        scratch="quincapro_verify_"+uuid4().hex[:16]
        created=False
        try:
            with locked():
                path,meta=lookup(options["name"])
                if digest(path)!=meta["sha256"] or meta.get("migrations")!=migrations() or meta.get("database")!=connection.settings_dict["NAME"]:
                    raise BackupError("Archive altérée ou version/base incompatible.")
                if scratch==connection.settings_dict["NAME"] or connection.in_atomic_block:
                    raise BackupError("Base de contrôle non sûre.")
                dbargs,_=config()
                dbargs[dbargs.index("--dbname")+1]=scratch
                with connection.cursor() as cursor:
                    cursor.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(scratch)))
                created=True
                settings=connection.settings_dict
                def inspect():
                    with psycopg.connect(dbname=scratch,host=settings["HOST"],port=settings["PORT"] or 5432,user=settings["USER"],password=settings["PASSWORD"],connect_timeout=10) as conn:
                        with conn.cursor() as cur:
                            cur.execute("SELECT app,name FROM django_migrations ORDER BY app,name")
                            if sorted([list(row) for row in cur.fetchall()])!=meta["migrations"]:
                                raise BackupError("Migrations restaurées incohérentes.")
                            counts={}
                            for table in ("products_product","sales_sale","finance_versement","documents_document","django_session"):
                                cur.execute(sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(table)))
                                counts[table]=cur.fetchone()[0]
                            if counts["django_session"]!=0: raise BackupError("Des sessions ont été restaurées.")
                            return counts
                common=["pg_restore",*dbargs,"--no-owner","--no-privileges","--single-transaction","--exit-on-error"]
                run([*common,str(path)])
                first=inspect()
                run([*common,"--clean","--if-exists",str(path)])
                if inspect()!=first: raise BackupError("Comptages différents après restauration.")
                self.stdout.write("Restauration isolée réussie : "+", ".join(f"{k}={v}" for k,v in first.items()))
        except (BackupError,psycopg.Error) as exc:
            raise CommandError(str(exc)) from exc
        finally:
            if created:
                with connection.cursor() as cursor:
                    cursor.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(scratch)))
                self.stdout.write("Base temporaire supprimée. Base commerciale inchangée.")
