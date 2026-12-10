from django.urls import path
from . import views
urlpatterns=[
    path("stock/summary/",views.summary),
    path("stock/movements/",views.movements),
    path("stock/movements/<int:pk>/",views.movement_detail),
    path("stock/opening/",views.opening),
    path("suppliers/",views.suppliers),
    path("suppliers/<int:pk>/",views.supplier_detail),
]
