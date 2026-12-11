from django.urls import path
from . import views,versements
urlpatterns=[
 path('versements/',versements.list_create),
 path('versements/clients/',versements.clients),
 path('versements/<int:pk>/receipt/',versements.receipt),
 path("finance/summary/",views.overview),
 path("finance/journal/",views.history),
 path("finance/debts/",views.debts),
 path("finance/entries/",views.entries),
 path("finance/report/",views.report),
 path("finance/entries/<int:pk>/receipt/",views.receipt),
]
