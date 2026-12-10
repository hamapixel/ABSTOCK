from getpass import getpass
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction
from apps.accounts.models import Profile, SecurityEvent
from apps.accounts.services import create_account, new_secret
from django.contrib.auth.password_validation import validate_password

class Command(BaseCommand):
    help = "Crée le premier administrateur ou renouvelle ses identifiants depuis un terminal de confiance."

    def add_arguments(self, parser):
        parser.add_argument("--username", default="admin")
        parser.add_argument("--phone", default=None)
        parser.add_argument("--reset", action="store_true")

    def handle(self, *args, **options):
        username = options["username"].strip().lower()
        password = getpass("Mot de passe (8 caractères minimum) : ")
        if password != getpass("Confirmation : "):
            raise CommandError("Les mots de passe ne correspondent pas.")
        try:
            with transaction.atomic():
                owner = Profile.objects.select_for_update().select_related("user").filter(role=Profile.Role.OWNER).first()
                if options["reset"]:
                    if owner is None or owner.user.username != username:
                        raise CommandError("Administrateur introuvable.")
                    validate_password(password, owner.user)
                    owner.user.set_password(password)
                    owner.user.save(update_fields=["password"])
                    secret, owner.otp_secret = new_secret()
                    owner.last_otp_step = -1
                    owner.session_version += 1
                    owner.save()
                    SecurityEvent.objects.create(actor=owner.user, action="owner_reset")
                else:
                    if owner is not None:
                        raise CommandError("Un administrateur existe déjà. Utilisez --reset si nécessaire.")
                    owner, secret = create_account(username, password, options["phone"], Profile.Role.OWNER)
                    SecurityEvent.objects.create(actor=owner.user, action="owner_setup")
        except (ValidationError, IntegrityError) as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(self.style.SUCCESS("Administrateur configuré."))
        self.stdout.write("Dans votre application d'authentification : ajouter une clé de configuration, type temporel (TOTP).")
        self.stdout.write("Compte : QuincaPro / " + username)
        self.stdout.write("Clé confidentielle (affichée une seule fois) : " + secret)
