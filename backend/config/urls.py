from django.urls import include, path

urlpatterns = [
    path("api/v1/", include("apps.core.urls")),
    path("api/v1/", include("apps.accounts.urls")),
    path("api/v1/", include("apps.products.urls")),
    path("api/v1/", include("apps.inventory.urls")),
    path("api/v1/", include("apps.sales.urls")),
    path("api/v1/", include("apps.documents.urls")),
    path("api/v1/", include("apps.receivables.urls")),
    path("api/v1/", include("apps.finance.urls")),
    path("api/v1/", include("apps.dashboard.urls")),
    path("api/v1/", include("apps.backups.urls")),
]
