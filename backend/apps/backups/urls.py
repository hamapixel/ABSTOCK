from django.urls import path
from . import views
urlpatterns=[path("backups/",views.backups),path("backups/<str:name>/download/",views.download),path("security/audit/",views.audit)]
