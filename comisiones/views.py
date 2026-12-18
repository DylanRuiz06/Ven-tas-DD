from datetime import date

from django.http import JsonResponse
from django.shortcuts import render
from django.utils.dateparse import parse_date

from .calculos import calcular_comisiones
from .models import Regla


def index(request):
    """Página principal: plantilla con la aplicación Vue."""
    return render(request, "comisiones/index.html")


def _numero(valor):
    return None if valor is None else float(valor)


def _parsear_fecha(texto):
    """Devuelve una fecha o None si el texto no representa una fecha válida."""
    try:
        return parse_date(texto)
    except ValueError:
        return None


def _serializar_venta(item):
    return {
        "venta_id": item["venta_id"],
        "fecha": item["fecha"].isoformat(),
        "descripcion": item["descripcion"],
        "monto": _numero(item["monto"]),
        "regla": item["regla"],
        "porcentaje": _numero(item["porcentaje"]),
        "comision": _numero(item["comision"]),
    }


def api_comisiones(request):
    """Devuelve el resumen y detalle de comisiones para un rango de fechas.

    Parámetros GET: desde=YYYY-MM-DD y hasta=YYYY-MM-DD (ambos opcionales).
    Si no se envían, se usa el mes en curso hasta la fecha actual.
    """
    hoy = date.today()
    desde_texto = request.GET.get("desde", "").strip()
    hasta_texto = request.GET.get("hasta", "").strip()

    if desde_texto:
        desde = _parsear_fecha(desde_texto)
        if desde is None:
            return JsonResponse(
                {"error": "La fecha 'desde' no es válida. Usa el formato YYYY-MM-DD."},
                status=400,
            )
    else:
        desde = hoy.replace(day=1)

    if hasta_texto:
        hasta = _parsear_fecha(hasta_texto)
        if hasta is None:
            return JsonResponse(
                {"error": "La fecha 'hasta' no es válida. Usa el formato YYYY-MM-DD."},
                status=400,
            )
    else:
        hasta = hoy

    if desde > hasta:
        return JsonResponse(
            {"error": "La fecha 'desde' no puede ser posterior a la fecha 'hasta'."},
            status=400,
        )

    datos = calcular_comisiones(desde, hasta)

    vendedores = [
        {
            "vendedor_id": v["vendedor_id"],
            "vendedor": v["vendedor"],
            "num_ventas": v["num_ventas"],
            "total_ventas": _numero(v["total_ventas"]),
            "comision": _numero(v["comision"]),
            "detalle": [_serializar_venta(d) for d in v["detalle"]],
        }
        for v in datos["vendedores"]
    ]

    reglas = [
        {
            "id": r.id,
            "nombre": r.nombre,
            "monto_minimo": _numero(r.monto_minimo),
            "monto_maximo": _numero(r.monto_maximo),
            "porcentaje": _numero(r.porcentaje),
        }
        for r in Regla.objects.order_by("monto_minimo")
    ]

    return JsonResponse(
        {
            "desde": desde.isoformat(),
            "hasta": hasta.isoformat(),
            "vendedores": vendedores,
            "totales": {
                "num_ventas": datos["totales"]["num_ventas"],
                "total_ventas": _numero(datos["totales"]["total_ventas"]),
                "comision": _numero(datos["totales"]["comision"]),
                "sin_regla": datos["totales"]["sin_regla"],
            },
            "reglas": reglas,
        }
    )
