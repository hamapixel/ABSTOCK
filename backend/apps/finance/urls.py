from django.urls import path
from . import views
urlpatterns=[
 path("finance/summary/",views.overview),
 path("finance/journal/",views.history),
 path("finance/debts/",views.debts),
 path("finance/entries/",views.entries),
 path("finance/report/",views.report),
 path("finance/entries/<int:pk>/receipt/",views.receipt),
]
