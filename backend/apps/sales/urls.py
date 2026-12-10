from django.urls import path
from . import views
urlpatterns=[path("sales/",views.sales),path("sales/<int:pk>/",views.detail)]
