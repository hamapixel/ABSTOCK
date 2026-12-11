from django.core.management.base import BaseCommand,CommandError
from apps.backups.services import restore,BackupError
from apps.accounts.models import SecurityEvent
class Command(BaseCommand):
    help="Maintenance hors ligne uniquement. Restaure une archive locale de même version après sauvegarde de sécurité."
    def add_arguments(self,parser):
        parser.add_argument("name")
        parser.add_argument("--confirm",required=True)
    def handle(self,*args,**options):
        if options["confirm"]!="RESTAURER": raise CommandError("Confirmation RESTAURER obligatoire.")
        try: safety=restore(options["name"])
        except BackupError as exc: raise CommandError(str(exc)) from exc
        SecurityEvent.objects.create(action="backup_restore",target=options["name"])
        self.stdout.write("Restauration terminée. Copie de sécurité : "+safety)
