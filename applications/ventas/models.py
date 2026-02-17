from django.db import models
from django.conf import settings
from applications.productos.models import Producto
from django.utils import timezone
from django.db.models import Sum # Necesario para calcular el total
from decimal import Decimal # Importante para cálculos monetarios precisos
from applications.clientes.models import Cliente

# Definición de la constante de IVA
IVA_RATE = Decimal('0.19') # 19% como objeto Decimal para precisión

class Venta(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='ventas_usuario'
    )
    # ventas rápidas
    cliente = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )

    # ventas con cliente registrado
    cliente_fk = models.ForeignKey(
        Cliente,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    FORMAS_PAGO = [
        ('Efectivo', 'Efectivo'),
        ('Transferencia', 'Transferencia'),
    ]
    forma_pago = models.CharField(max_length=20, choices=FORMAS_PAGO, default='Efectivo')

    banco = models.CharField(max_length=50, blank=True, null=True)
    referencia = models.CharField(max_length=100, blank=True, null=True)

    fecha_venta = models.DateTimeField(default=timezone.now)

    vendedor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='ventas_realizadas'
    )
    
    # ----------------------------------------------------
    # ✅ CAMPO Y MÉTODOS DEL TOTAL (Colocados correctamente)
    # ----------------------------------------------------
    total_venta = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00')) 
    
    # Se recomienda renombrar el viejo método 'total' a 'get_total'
    def get_total(self): 
        # Muestra el total persistente (con IVA)
        return self.total_venta
    
    def actualizar_total(self):
        # Función para recalcular y actualizar el total_venta en la DB
        suma = self.detalles.aggregate(total_sum=Sum('subtotal'))
        self.total_venta = suma.get('total_sum') or Decimal('0.00')
        self.save()
    
    # El método __str__ debe ir al final
    def __str__(self):
        return f"Venta #{self.id} - {self.cliente}"

class DetalleVenta(models.Model):
    venta = models.ForeignKey(Venta, on_delete=models.CASCADE, related_name='detalles')
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)
    cantidad = models.PositiveIntegerField(default=1)
    
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2) # PRECIO BASE
    monto_iva = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    precio_unitario_final = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00')) 
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    costo_compra = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="Costo del producto en el momento de la venta.")

    def save(self, *args, **kwargs):
        
        # 1. PRE-CÁLCULOS y LÓGICA DE STOCK
        # Obtener el costo de compra
        if not self.pk or self.costo_compra == 0:
            self.costo_compra = self.producto.precio_compra 
        
        # Calcular la diferencia de stock antes de modificar el objeto
        diferencia = self.cantidad
        if self.pk:
            old = DetalleVenta.objects.get(pk=self.pk)
            diferencia = self.cantidad - old.cantidad
        
        # 2. CÁLCULO DE IVA y SUBTOTAL
        base = Decimal(self.precio_unitario)
        self.monto_iva = (base * IVA_RATE).quantize(Decimal('0.01'))
        self.precio_unitario_final = (base + self.monto_iva).quantize(Decimal('0.01'))
        self.subtotal = self.cantidad * self.precio_unitario_final

        # 3. 💾 GUARDAR EL DETALLE EN LA BASE DE DATOS (CRÍTICO)
        super().save(*args, **kwargs)

        # 4. POST-GUARDADO: ACTUALIZAR STOCK Y TOTAL DE VENTA
        
        # Actualizar el stock del producto
        producto = self.producto
        producto.stock -= diferencia
        if producto.stock < 0:
            producto.stock = 0
        producto.save()

        # Actualizar el total de la Venta principal (Se llama a la función en el modelo Venta)
        self.venta.actualizar_total()


    def delete(self, *args, **kwargs):
        """Cuando se elimina un detalle, se devuelve la cantidad al stock y se actualiza el total."""
        
        # Guardamos la referencia a la venta antes de borrar el detalle
        venta_obj = self.venta
        
        # Devolver stock
        producto = self.producto
        producto.stock += self.cantidad
        producto.save()
        
        super().delete(*args, **kwargs)
        
        # Actualizar el total de la Venta principal DESPUÉS de borrar el detalle
        venta_obj.actualizar_total()

    def __str__(self):
        return f"{self.producto.nombre} x {self.cantidad} (Venta {self.venta.id})"
    


