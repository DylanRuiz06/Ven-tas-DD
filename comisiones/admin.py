from django.contrib import admin

from .models import Regla, Vendedor, Venta


@admin.register(Vendedor)
class VendedorAdmin(admin.ModelAdmin):
    list_display = ("nombre", "email")
    search_fields = ("nombre", "email")


@admin.register(Regla)
class ReglaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "monto_minimo", "monto_maximo", "porcentaje")
    search_fields = ("nombre",)


@admin.register(Venta)
class VentaAdmin(admin.ModelAdmin):
    list_display = ("fecha", "vendedor", "monto", "descripcion")
    list_filter = ("vendedor", "fecha")
    search_fields = ("descripcion", "vendedor__nombre")
    date_hierarchy = "fecha"
    list_select_related = ("vendedor",)
