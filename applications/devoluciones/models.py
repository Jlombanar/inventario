from django.db import models
from applications.ventas.models import Venta, DetalleVenta
from applications.productos.models import Producto
from applications.clientes.models import Cliente
from django.conf import settings


# Create your models here.

class Devolucion(models.Model):
    venta = models.ForeignKey(
        Venta,
        on_delete=models.SET_NULL,  # ✅ PERMITE ELIMINAR Y MANTIENE EL REGISTRO
        related_name='devoluciones',
        null=True,  # ✅ AGREGAR
        blank=True  # ✅ AGREGAR
    )
    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.PROTECT
    )
    fecha = models.DateTimeField(auto_now_add=True)
    motivo = models.TextField(blank=True, null=True)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT
    )
    total_devuelto = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )
# Añadimos esta propiedad para que sea fácil de llamar desde el HTML
    @property
    def total(self):
        return self.total_devuelto

    def __str__(self):
        return f"Devolución #{self.id} - Venta #{self.venta.id}"

class DetalleDevolucion(models.Model):
    devolucion = models.ForeignKey(
        'Devolucion',
        on_delete=models.CASCADE,
        related_name='detalles'
    )
    producto = models.ForeignKey(
        'productos.Producto',
        on_delete=models.PROTECT
    )
    cantidad = models.PositiveIntegerField()
    precio_unitario = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    @property
    def subtotal(self):
        return self.cantidad * self.precio_unitario
