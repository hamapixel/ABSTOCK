from django.urls import path
from . import views
urlpatterns=[
    path("units/",views.units),
    path("products/",views.products),
    path("products/batch/",views.batch),
    path("products/template/",views.template),
    path("products/export/",views.export),
    path("products/import-preview/",views.preview),
    path("products/<int:pk>/",views.detail),
]
