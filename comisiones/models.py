from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Vendedor(models.Model):
    """Persona que realiza las ventas."""

    nombre = models.CharField(max_length=120, unique=True)
    email = models.EmailField(blank=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "Vendedor"
        verbose_name_plural = "Vendedores"

    def __str__(self):
        return self.nombre


class Regla(models.Model):
    """Tramo de monto con su porcentaje de comisión.

    Los límites son inclusivos. Si una venta coincide con varias reglas,
    se aplica la primera según el orden de monto_minimo (de menor a mayor).
    """

    nombre = models.CharField(max_length=120)
    monto_minimo = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text="Monto mínimo de la venta (incluido).",
    )
    monto_maximo = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
        help_text="Monto máximo de la venta (incluido). Déjalo vacío para que no tenga límite.",
    )
    porcentaje = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Porcentaje de comisión sobre el monto de la venta. Ejemplo: 5.00",
    )

    class Meta:
        ordering = ["monto_minimo"]
        verbose_name = "Regla"
        verbose_name_plural = "Reglas"

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.monto_maximo is not None and self.monto_maximo < self.monto_minimo:
            raise ValidationError(
                {"monto_maximo": "El monto máximo no puede ser menor que el monto mínimo."}
            )

    def __str__(self):
        maximo = f"{self.monto_maximo}" if self.monto_maximo is not None else "sin límite"
        return f"{self.nombre} ({self.monto_minimo} a {maximo} → {self.porcentaje}%)"


class Venta(models.Model):
    """Venta individual asociada a un vendedor."""

    vendedor = models.ForeignKey(
        Vendedor,
        on_delete=models.CASCADE,
        related_name="ventas",
    )
    fecha = models.DateField()
    monto = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    descripcion = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-fecha", "-id"]
        indexes = [models.Index(fields=["fecha"])]
        verbose_name = "Venta"
        verbose_name_plural = "Ventas"

    def __str__(self):
        return f"{self.fecha} · {self.vendedor} · {self.monto}"
