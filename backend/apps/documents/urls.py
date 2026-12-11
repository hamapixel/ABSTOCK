from django.urls import path
from . import views
urlpatterns=[
    path("auth/logo/",views.login_logo),
    path("documents/settings/",views.settings),
    path("documents/settings/<str:field>/",views.branding_image),
    path("documents/",views.documents),
    path("documents/<int:pk>/",views.detail),
    path("documents/<int:pk>/pdf/",views.pdf),
    path("documents/<int:pk>/branding/",views.complete_branding),
    path("sales/<int:pk>/invoice/",views.sale_invoice),
]
