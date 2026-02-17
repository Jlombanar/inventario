"""from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Venta
from applications.productos.models import Producto

@receiver(post_save, sender=Venta)
def actualizar_stock_producto(sender, instance, created, **kwargs):
    Descuenta el stock de hasta 5 productos al registrar una venta nueva.
    if not created:
        return  # Solo aplicar al crear

    usuario = instance.usuario

    # Lista de tuplas (producto, cantidad)
    items = [
        (instance.producto_1, instance.cantidad_1),
        (instance.producto_2, instance.cantidad_2),
        (instance.producto_3, instance.cantidad_3),
        (instance.producto_4, instance.cantidad_4),
        (instance.producto_5, instance.cantidad_5),
    ]

    for prod, cant in items:
        if prod and cant:  # Solo si hay producto y cantidad
            try:
                producto = Producto.objects.get(nombre=prod, usuario=usuario)

                if producto.stock >= cant:
                    producto.stock -= cant
                    producto.save()
                else:
                    # Revertir la venta
                    instance.delete()
                    raise ValueError(f"Stock insuficiente para {producto.nombre}.")

            except Producto.DoesNotExist:
                print(f"⚠️ Producto '{prod}' no encontrado para el usuario {usuario}.")"""
