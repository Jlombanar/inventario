# compras/models.py
from django.db import models
from applications.proveedores.models import Proveedor
from applications.productos.models import Producto
from django.conf import settings
from django.utils import timezone

class Compra(models.Model):
    TIPO_COMPRA = (
        ('productos', 'Compra de productos'),
        ('activos', 'Compra de activos o muebles'),
    )

    proveedor = models.ForeignKey(Proveedor, on_delete=models.SET_NULL, null=True, blank=True)
    fecha = models.DateTimeField(default=timezone.now)
    tipo = models.CharField(max_length=20, choices=TIPO_COMPRA)
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)


    def __str__(self):
        return f"Compra #{self.id} - {self.fecha.date()}"
    
class CompraDetalle(models.Model):
    compra = models.ForeignKey(Compra, related_name='detalles', on_delete=models.CASCADE)
    producto = models.ForeignKey(Producto, on_delete=models.SET_NULL, null=True, blank=True)
    categoria = models.CharField(max_length=255, blank=True)

    cantidad = models.PositiveIntegerField(default=1)

    # Precio de compra unitario (SIN IVA)
    precio = models.DecimalField(max_digits=10, decimal_places=2)

    # IVA (YA LO TIENES)
    precio_con_iva = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    subtotal_con_iva = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    # 🔥 NUEVO: PRECIO DE VENTA (POR LOTE)
    precio_venta = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    # 🔥 NUEVO: CADUCIDAD
    tiene_caducidad = models.BooleanField(default=False)

    fecha_caducidad = models.DateField(
        null=True,
        blank=True
    )

    def subtotal(self):
        return self.precio * self.cantidad

    def __str__(self):
        return f"{self.producto} x {self.cantidad}"

    

class Activo(models.Model):
    # La clave que vincula el activo a la Compra principal
    compra = models.OneToOneField(
        Compra, 
        related_name='activo_detalle', 
        on_delete=models.CASCADE,
        limit_choices_to={'tipo': 'activos'} # Opcional: solo se relaciona con compras de tipo 'activos'
    )
    
    nombre = models.CharField(max_length=255)
    descripcion = models.TextField(blank=True, null=True)
    # Usamos DecimalField para el valor, al igual que en Compra.total
    valor = models.DecimalField(max_digits=10, decimal_places=2) 
    fecha_adquisicion = models.DateField()

    def __str__(self):
        return f"Activo: {self.nombre} (ID Compra: {self.compra.id})"
    
class Gasto(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='gastos'
    )
    concepto = models.CharField(max_length=150)
    descripcion = models.TextField(blank=True, null=True)
    monto = models.DecimalField(max_digits=12, decimal_places=2)
    fecha = models.DateField(auto_now_add=True)

    def __str__(self):
        return f"{self.concepto} - {self.monto}"



