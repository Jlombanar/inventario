from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import CompraDetalle


@receiver(post_save, sender=CompraDetalle)
def actualizar_stock_y_precio(sender, instance, created, **kwargs):
    if instance.producto:
        prod = instance.producto
        
        # Si es creación, actualizar stock
        if created:
            prod.stock += instance.cantidad
        
        # Actualizar el precio de venta del producto con el precio_venta de la compra
        if instance.precio_venta:
            prod.precio = instance.precio_venta
        
        prod.save()

