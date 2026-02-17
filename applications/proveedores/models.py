from django.db import models
from django.conf import settings


class Proveedor(models.Model):
    """Modelo para registrar los proveedores del usuario logueado."""
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='proveedores',
        verbose_name='Usuario propietario'
    )
    nombre = models.CharField(max_length=100)
    empresa = models.CharField(max_length=150)
    telefono = models.CharField(max_length=20)
    correo = models.EmailField()
    direccion = models.CharField(max_length=200)
    fecha_registro = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Proveedor'
        verbose_name_plural = 'Proveedores'
        ordering = ['nombre']

    def __str__(self):
        return f"{self.nombre} ({self.empresa})"
