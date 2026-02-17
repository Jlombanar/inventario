from django.db import models
from django.conf import settings


class Producto(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='productos',
        verbose_name='Usuario propietario'
    )

    codigo_de_barras = models.CharField(
        max_length=50,
        # unique=True se ELIMINA de aquí
        blank=True,
        null=True,
        verbose_name='Código de Barras'
    )
    
    nombre = models.CharField(max_length=100)
    categoria = models.CharField(max_length=50, blank=True, null=True)

    precio_compra = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        default=0
    )

    precio = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        null=True,
        blank=True,
        default=0
    )
    stock = models.PositiveIntegerField(default=0)

    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Producto'
        verbose_name_plural = 'Productos'
        ordering = ['nombre']
        
        # 🔑 LA CLAVE: Hace que la combinación de ambos campos sea única
        unique_together = ('codigo_de_barras', 'usuario',) 

    def __str__(self):
        return f"{self.nombre} (Stock: {self.stock})"