from django.urls import path

from . import views

app_name = "comisiones"

urlpatterns = [
    path("", views.index, name="index"),
    path("api/comisiones/", views.api_comisiones, name="api_comisiones"),
]
