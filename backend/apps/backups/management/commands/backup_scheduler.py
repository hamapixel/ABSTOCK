import time
from django.core.management.base import BaseCommand
from django.db import close_old_connections
from apps.backups.services import automatic

class Command(BaseCommand):
    help="Sauvegarde quotidienne, première vérification au démarrage, rétention automatique de 14 copies."
    def handle(self,*args,**options):
        while True:
            try:
                close_old_connections();automatic()
            except Exception as exc:
                self.stderr.write("Sauvegarde automatique non confirmée : "+type(exc).__name__)
            finally: close_old_connections()
            time.sleep(300)
