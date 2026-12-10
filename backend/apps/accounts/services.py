import re
from datetime import timedelta
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac
from .models import AttemptBucket, Profile, Shop

PERMISSIONS = {
    "products.create": "Créer des produits",
    "stock.receive": "Approvisionner",
    "products.price": "Modifier les prix",
    "products.cost": "Voir les prix d'achat",
    "sales.cancel": "Annuler une vente",
    "sales.refund": "Rembourser",
    "debts.collect": "Encaisser les dettes",
    "expenses.manage": "Gérer les dépenses",
}
OWNER_PERMISSIONS = set(PERMISSIONS) | {"pos.access", "sales.create", "dashboard.full", "profits.view", "shop.manage", "backups.manage"}

def effective_permissions(profile):
    if profile.role == Profile.Role.OWNER:
        return sorted(OWNER_PERMISSIONS)
    return []

def has_permission(user, permission):
    if not user.is_authenticated or not user.is_active:
        return False
    try:
        return permission in effective_permissions(user.profile)
    except Profile.DoesNotExist:
        return False

def normalize_phone(value):
    value = re.sub(r"[\s().-]", "", str(value or ""))
    if not value:
        return None
    if re.fullmatch(r"[0-9]{8}", value):
        value = "+223" + value
    elif re.fullmatch(r"223[0-9]{8}", value):
        value = "+" + value
    if not re.fullmatch(r"\+[1-9][0-9]{7,14}", value):
        raise ValidationError("Numéro de téléphone invalide.")
    return value

def find_username(identifier):
    identifier = str(identifier or "").strip().lower()
    if len(identifier) > 150:
        return None
    if re.fullmatch(r"[+0-9 () .-]+", identifier):
        try:
            phone = normalize_phone(identifier)
        except ValidationError:
            return None
        return Profile.objects.filter(phone=phone, role=Profile.Role.OWNER).values_list("user__username", flat=True).first()
    return identifier

def consume_attempt(scope, value, limit):
    key = salted_hmac("quincapro-login-" + scope, value, algorithm="sha256").hexdigest()
    now = timezone.now()
    with transaction.atomic():
        bucket, _ = AttemptBucket.objects.select_for_update().get_or_create(key=key, defaults={"window_started": now})
        if now - bucket.window_started >= timedelta(minutes=5):
            bucket.window_started, bucket.count = now, 0
        if bucket.count >= limit:
            return False
        bucket.count += 1
        bucket.save(update_fields=["window_started", "count"])
    return True

@transaction.atomic
def create_account(username, password, phone=None):
    username = str(username or "").strip().lower()
    if not re.fullmatch(r"[a-z][a-z0-9_.-]{2,49}", username):
        raise ValidationError("Identifiant : 3 à 50 caractères, commence par une lettre.")
    if Profile.objects.filter(role=Profile.Role.OWNER).exists():
        raise ValidationError("Un propriétaire existe déjà.")
    if not isinstance(password, str) or len(password) > 256:
        raise ValidationError("Mot de passe invalide.")
    user = User(username=username)
    validate_password(password, user)
    user.set_password(password)
    user.save()
    return Profile.objects.create(user=user, phone=normalize_phone(phone), role=Profile.Role.OWNER)

def get_shop():
    return Shop.objects.get_or_create(pk=1)[0]

def public_user(profile):
    return {"id": profile.user_id, "username": profile.user.username, "phone": profile.phone,
        "role": profile.role, "permissions": effective_permissions(profile),
        "active": profile.user.is_active}
