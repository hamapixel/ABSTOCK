from django.urls import path
from . import views

urlpatterns = [
    path("auth/session/", views.session_view),
    path("auth/login/", views.login_view),
    path("auth/logout/", views.logout_view),
    path("shop/", views.shop_view),
    path("users/", views.users_view),
    path("users/<int:user_id>/", views.user_detail),
]
