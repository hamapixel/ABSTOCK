from django.urls import path
from . import views, extras
urlpatterns=[
    path("stock/summary/",views.summary),
    path("stock/purchases/",views.purchases),
    path("stock/purchases/<int:pk>/pdf/",views.purchase_pdf),
    path("stock/notifications/",extras.notices),
    path("stock/notifications/read/",extras.read_notices),
    path("stock/count-template/",extras.count_template),
    path("stock/count-preview/",extras.count_preview),
    path("stock/export/",extras.export_movements),
    path("stock/movements/",views.movements),
    path("stock/movements/<int:pk>/",views.movement_detail),
    path("stock/opening/",views.opening),
    path("suppliers/",views.suppliers),
    path("suppliers/<int:pk>/",views.supplier_detail),
]
