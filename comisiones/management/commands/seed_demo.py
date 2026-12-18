"""Crea datos de ejemplo para probar la aplicación rápidamente.

Uso: python manage.py seed_demo
Solo inserta datos si las tres tablas están vacías.
"""
import random
from datetime import date, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand

from comisiones.models import Regla, Vendedor, Venta


class Command(BaseCommand):
    help = "Crea vendedores, reglas y ventas de ejemplo (solo si la base está vacía)."

    def handle(self, *args, **options):
        if Vendedor.objects.exists() or Regla.objects.exists() or Venta.objects.exists():
            self.stdout.write(
                self.style.WARNING(
                    "Ya existen datos en la base. No se insertó nada para no duplicar."
                )
            )
            return

        reglas = [
            Regla(
                nombre="Ventas hasta 1.000",
                monto_minimo=Decimal("0"),
                monto_maximo=Decimal("1000"),
                porcentaje=Decimal("2"),
            ),
            Regla(
                nombre="Ventas de 1.000,01 a 5.000",
                monto_minimo=Decimal("1000.01"),
                monto_maximo=Decimal("5000"),
                porcentaje=Decimal("5"),
            ),
            Regla(
                nombre="Ventas mayores a 5.000",
                monto_minimo=Decimal("5000.01"),
                monto_maximo=None,
                porcentaje=Decimal("8"),
            ),
        ]
        Regla.objects.bulk_create(reglas)

        vendedores = [
            Vendedor(nombre="Ana Torres", email="ana@ejemplo.com"),
            Vendedor(nombre="Carlos Ruiz", email="carlos@ejemplo.com"),
            Vendedor(nombre="María Gómez", email="maria@ejemplo.com"),
            Vendedor(nombre="Diego Pérez", email="diego@ejemplo.com"),
        ]
        Vendedor.objects.bulk_create(vendedores)

        random.seed(42)
        hoy = date.today()
        descripciones = [
            "Venta de contado",
            "Pedido mayorista",
            "Servicio de instalación",
            "Plan empresarial",
            "Renovación anual",
        ]

        ventas = []
        for vendedor in vendedores:
            for _ in range(8):
                dias_atras = random.randint(0, 75)
                monto = Decimal(random.randint(200, 9500)) + Decimal(
                    random.choice(["0.00", "0.50", "0.99"])
                )
                ventas.append(
                    Venta(
                        vendedor=vendedor,
                        fecha=hoy - timedelta(days=dias_atras),
                        monto=monto,
                        descripcion=random.choice(descripciones),
                    )
                )
        Venta.objects.bulk_create(ventas)

        self.stdout.write(
            self.style.SUCCESS(
                f"Datos de ejemplo creados: {len(reglas)} reglas, "
                f"{len(vendedores)} vendedores y {len(ventas)} ventas."
            )
        )
