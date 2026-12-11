import json
from functools import wraps
from django.contrib.auth import authenticate, login, logout
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from .models import Profile, SecurityEvent
from .services import consume_attempt, find_username, get_shop, has_permission, public_user

def error(message, status=400):
    return JsonResponse({"error": message}, status=status)

def body(request):
    try:
        value = json.loads(request.body)
        if not isinstance(value, dict):
            raise ValueError()
        return value
    except (ValueError, UnicodeDecodeError):
        raise ValidationError("Données invalides.")

def validated(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        try:
            return view(*args, **kwargs)
        except ValidationError as exc:
            return error(" ".join(exc.messages))
        except IntegrityError:
            return error("Identifiant ou téléphone déjà utilisé.", 409)
    return wrapped

def owner_required(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return error("Connexion requise.", 401)
        if not has_permission(request.user, "shop.manage"):
            return error("Accès refusé.", 403)
        return view(request, *args, **kwargs)
    return wrapped

def shop_data(shop):
    return {key: getattr(shop, key) for key in ("name", "phone", "address", "email", "nif", "rccm", "slogan")}

@never_cache
@require_http_methods(["GET"])
def session_view(request):
    shop = get_shop()
    return JsonResponse({"user": public_user(request.user.profile) if request.user.is_authenticated else None,
        "shop": shop_data(shop) if request.user.is_authenticated else {"name": shop.name},
        "csrf": get_token(request)})

@never_cache
@require_http_methods(["POST"])
@validated
def login_view(request):
    data = body(request)
    identifier, password = data.get("identifier"), data.get("password")
    if not isinstance(identifier, str) or not isinstance(password, str) or len(identifier) > 150 or len(password) > 256:
        return error("Identifiant ou mot de passe incorrect.")
    username = find_username(identifier)
    # The peer address is not taken from a spoofable forwarded header.
    if not consume_attempt("peer", request.META.get("REMOTE_ADDR", "unknown"), 120):
        return error("Trop de tentatives. Réessayez dans quelques minutes.", 429)
    if not consume_attempt("account", username or identifier.strip().lower(), 8):
        return error("Trop de tentatives. Réessayez dans quelques minutes.", 429)
    user = authenticate(request, username=username or "__invalid__", password=password)
    if user is None:
        return error("Identifiant ou mot de passe incorrect.")
    with transaction.atomic():
        profile = Profile.objects.select_for_update().filter(user=user, role=Profile.Role.OWNER).first()
        if profile is None:
            return error("Identifiant ou mot de passe incorrect.")
        login(request, user)
        request.session["verified_version"] = profile.session_version
        request.session.set_expiry(7 * 24 * 3600 if data.get("remember") is True else 0)
        SecurityEvent.objects.create(actor=user, action="login")
    return JsonResponse({"user": public_user(profile), "shop": shop_data(get_shop()), "csrf": get_token(request)})

@never_cache
@require_http_methods(["POST"])
def logout_view(request):
    if request.user.is_authenticated:
        SecurityEvent.objects.create(actor=request.user, action="logout")
    logout(request)
    return JsonResponse({"ok": True})

@never_cache
@require_http_methods(["GET", "PATCH"])
@owner_required
@validated
def shop_view(request):
    shop = get_shop()
    if request.method == "PATCH":
        data = body(request)
        for key in shop_data(shop):
            if key in data:
                if not isinstance(data[key], str):
                    raise ValidationError("Valeur invalide.")
                setattr(shop, key, data[key].strip())
        shop.full_clean()
        shop.save()
        SecurityEvent.objects.create(actor=request.user, action="shop_update")
    return JsonResponse(shop_data(shop))

