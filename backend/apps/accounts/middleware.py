from django.contrib.auth import logout
from .models import Profile

class VerifiedSessionMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            try:
                profile = request.user.profile
                verified = profile.role == Profile.Role.OWNER and request.session.get("verified_version") == profile.session_version
            except Profile.DoesNotExist:
                verified = False
            if not verified:
                logout(request)
        return self.get_response(request)
