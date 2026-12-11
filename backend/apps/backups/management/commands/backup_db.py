from django.core.management.base import BaseCommand,CommandError
from apps.backups.services import create,BackupError
class Command(BaseCommand):
    help="Crée une sauvegarde manuelle de la base configurée."
    def handle(self,*args,**options):
        try: self.stdout.write(create()["name"])
        except BackupError as exc: raise CommandError(str(exc)) from exc
