from django.urls import path
from . import views
urlpatterns=[
 path("receivables/clients/",views.clients),
 path("receivables/sales/",views.sales),
 path("receivables/sales/<int:pk>/",views.detail),
 path("receivables/sales/<int:pk>/preview/",views.preview),
 path("receivables/sales/<int:pk>/adjust/",views.adjust),
 path("receivables/operations/<int:pk>/receipt/",views.receipt),
]
