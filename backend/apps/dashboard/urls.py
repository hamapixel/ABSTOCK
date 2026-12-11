from django.urls import path
from . import views
urlpatterns=[
 path("dashboard/",views.overview),
 path("dashboard/alerts/",views.alerts),
 path("dashboard/report/",views.report),
]
