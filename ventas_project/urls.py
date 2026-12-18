from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Administración de comisiones"
admin.site.site_title = "Comisiones"
admin.site.index_title = "Gestión de vendedores, ventas y reglas"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("comisiones.urls")),
]
