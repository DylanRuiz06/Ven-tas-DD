"""Cálculo de comisiones a partir de las ventas de un rango de fechas."""
from decimal import ROUND_HALF_UP, Decimal

from .models import Regla, Vendedor, Venta

CENTAVOS = Decimal("0.01")


def buscar_regla(monto, reglas):
    """Devuelve la primera regla cuyo rango contiene el monto, o None."""
    for regla in reglas:
        dentro_del_minimo = monto >= regla.monto_minimo
        dentro_del_maximo = regla.monto_maximo is None or monto <= regla.monto_maximo
        if dentro_del_minimo and dentro_del_maximo:
            return regla
    return None


def redondear(valor):
    return valor.quantize(CENTAVOS, rounding=ROUND_HALF_UP)


def calcular_comisiones(desde, hasta):
    """Calcula la comisión por vendedor para las ventas entre desde y hasta.

    - El rango de fechas es inclusivo.
    - La comisión de cada venta se redondea a 2 decimales antes de sumar.
    - Las ventas sin regla aplicable generan comisión 0 y se contabilizan.
    """
    reglas = list(Regla.objects.order_by("monto_minimo"))
    ventas = (
        Venta.objects.filter(fecha__range=(desde, hasta))
        .select_related("vendedor")
        .order_by("fecha", "id")
    )

    resumen = {}
    for vendedor in Vendedor.objects.order_by("nombre"):
        resumen[vendedor.id] = {
            "vendedor_id": vendedor.id,
            "vendedor": vendedor.nombre,
            "num_ventas": 0,
            "total_ventas": Decimal("0.00"),
            "comision": Decimal("0.00"),
            "detalle": [],
        }

    totales = {
        "num_ventas": 0,
        "total_ventas": Decimal("0.00"),
        "comision": Decimal("0.00"),
        "sin_regla": 0,
    }

    for venta in ventas:
        regla = buscar_regla(venta.monto, reglas)
        if regla is None:
            comision = Decimal("0.00")
            totales["sin_regla"] += 1
            nombre_regla = None
            porcentaje = None
        else:
            comision = redondear(venta.monto * regla.porcentaje / Decimal("100"))
            nombre_regla = regla.nombre
            porcentaje = regla.porcentaje

        item = resumen[venta.vendedor_id]
        item["num_ventas"] += 1
        item["total_ventas"] += venta.monto
        item["comision"] += comision
        item["detalle"].append(
            {
                "venta_id": venta.id,
                "fecha": venta.fecha,
                "descripcion": venta.descripcion,
                "monto": venta.monto,
                "regla": nombre_regla,
                "porcentaje": porcentaje,
                "comision": comision,
            }
        )

        totales["num_ventas"] += 1
        totales["total_ventas"] += venta.monto
        totales["comision"] += comision

    vendedores = []
    for item in resumen.values():
        item["total_ventas"] = redondear(item["total_ventas"])
        item["comision"] = redondear(item["comision"])
        vendedores.append(item)

    totales["total_ventas"] = redondear(totales["total_ventas"])
    totales["comision"] = redondear(totales["comision"])

    return {"vendedores": vendedores, "totales": totales}
