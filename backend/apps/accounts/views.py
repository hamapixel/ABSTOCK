import json
from functools import wraps
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from .models import Profile, SecurityEvent
from .services import (PERMISSIONS, checked_permissions, consume_attempt, create_account, find_username,
                       get_shop, has_permission, normalize_phone, public_user, verify_otp)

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
        if not has_permission(request.user, "users.manage"):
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
    identifier, password, code = data.get("identifier"), data.get("password"), data.get("code")
    if not isinstance(identifier, str) or not isinstance(password, str) or len(identifier) > 150 or len(password) > 256:
        return error("Identifiant, mot de passe ou code incorrect.")
    username = find_username(identifier)
    # The peer address is not taken from a spoofable forwarded header.
    if not consume_attempt("peer", request.META.get("REMOTE_ADDR", "unknown"), 120):
        return error("Trop de tentatives. Réessayez dans quelques minutes.", 429)
    if not consume_attempt("account", username or identifier.strip().lower(), 8):
        return error("Trop de tentatives. Réessayez dans quelques minutes.", 429)
    user = authenticate(request, username=username or "__invalid__", password=password)
    if user is None:
        return error("Identifiant, mot de passe ou code incorrect.")
    with transaction.atomic():
        profile = Profile.objects.select_for_update().filter(user=user).first()
        if profile is None or not verify_otp(profile, code):
            return error("Identifiant, mot de passe ou code incorrect.")
        login(request, user)
        request.session["verified_version"] = profile.session_version
        request.session.set_expiry(7 * 24 * 3600 if data.get("remember") is True else 0)
        SecurityEvent.objects.create(actor=user, action="login")
    return JsonResponse({"user": public_user(profile), "shop": shop_data(get_shop()), "csrf": get_token(request)})

@never_cache
@require_http_methods(["POST"])
def logout_view(request):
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

@never_cache
@require_http_methods(["GET", "POST"])
@owner_required
@validated
def users_view(request):
    if request.method == "GET":
        from django.core.paginator import Paginator
        query = request.GET.get("q", "")[:100]
        qs = Profile.objects.select_related("user").order_by("user__username")
        if query:
            from django.db.models import Q
            qs = qs.filter(Q(user__username__icontains=query) | Q(phone__icontains=query))
        page = Paginator(qs, 25).get_page(request.GET.get("page", 1))
        return JsonResponse({"results": [public_user(p) for p in page], "permissions": PERMISSIONS,
            "page": page.number, "pages": page.paginator.num_pages, "count": page.paginator.count})
    data = body(request)
    # One initial owner is provisioned by a local command; UI creates sellers only.
    with transaction.atomic():
        profile, secret = create_account(data.get("username"), data.get("password"), data.get("phone"),
            Profile.Role.SELLER, data.get("permissions", []))
        SecurityEvent.objects.create(actor=request.user, action="user_create", target=profile.user.username)
    return JsonResponse({"user": public_user(profile), "enrollment_key": secret}, status=201)

@never_cache
@require_http_methods(["PATCH"])
@owner_required
@validated
def user_detail(request, user_id):
    data = body(request)
    with transaction.atomic():
        profile = Profile.objects.select_for_update().select_related("user").filter(user_id=user_id, role=Profile.Role.SELLER).first()
        if profile is None:
            return error("Vendeur introuvable.", 404)
        user = profile.user
        if "phone" in data:
            profile.phone = normalize_phone(data["phone"])
        if "permissions" in data:
            profile.permissions = checked_permissions(data["permissions"])
        if "active" in data:
            if not isinstance(data["active"], bool):
                raise ValidationError("Statut invalide.")
            user.is_active = data["active"]
        if "password" in data:
            password = data["password"]
            if not isinstance(password, str) or len(password) > 256:
                raise ValidationError("Mot de passe invalide.")
            validate_password(password, user)
            user.set_password(password)
        profile.session_version += 1
        user.save()
        profile.save()
        SecurityEvent.objects.create(actor=request.user, action="user_update", target=user.username)
    return JsonResponse(public_user(profile))
