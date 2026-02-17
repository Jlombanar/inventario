from django.db import models
from django.conf import settings

class Cliente(models.Model):
    nombre = models.CharField(max_length=150)
    telefono = models.CharField(max_length=20, blank=True, null=True)
    documento = models.CharField(max_length=20, blank=True, null=True)
    activo = models.BooleanField(default=True)
    creado = models.DateTimeField(auto_now_add=True)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        help_text='Usuario que creó/gestiona el cliente (null=global)'
    )

    def __str__(self):
        return self.nombre
    
# Al final del archivo models.py, después del modelo Cliente:

class PlantillaSMS(models.Model):
    """Plantillas predefinidas de mensajes SMS"""
    nombre = models.CharField(max_length=100, help_text='Nombre de la plantilla')
    mensaje = models.TextField(help_text='Usa {nombre} para personalizar')
    activo = models.BooleanField(default=True)
    creado = models.DateTimeField(auto_now_add=True)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )

    def __str__(self):
        return self.nombre

    class Meta:
        verbose_name = 'Plantilla SMS'
        verbose_name_plural = 'Plantillas SMS'


class CampanaSMS(models.Model):
    """Campaña de envío masivo de SMS"""
    nombre = models.CharField(max_length=200)
    mensaje = models.TextField()
    total_clientes = models.IntegerField(default=0)
    enviados_exitosos = models.IntegerField(default=0)
    enviados_fallidos = models.IntegerField(default=0)
    estado = models.CharField(
        max_length=20,
        choices=[
            ('pendiente', 'Pendiente'),
            ('procesando', 'Procesando'),
            ('completado', 'Completado'),
            ('error', 'Error'),
        ],
        default='pendiente'
    )
    creado = models.DateTimeField(auto_now_add=True)
    completado = models.DateTimeField(null=True, blank=True)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    def __str__(self):
        return f"{self.nombre} - {self.creado.strftime('%Y-%m-%d')}"

    class Meta:
        verbose_name = 'Campaña SMS'
        verbose_name_plural = 'Campañas SMS'
        ordering = ['-creado']


class SMSLog(models.Model):
    """Log de cada SMS enviado"""
    campana = models.ForeignKey(CampanaSMS, on_delete=models.CASCADE, related_name='logs')
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE)
    mensaje = models.TextField()
    estado = models.CharField(
        max_length=20,
        choices=[
            ('enviado', 'Enviado'),
            ('fallido', 'Fallido'),
        ],
        default='enviado'
    )
    twilio_sid = models.CharField(max_length=100, blank=True, null=True)
    error_mensaje = models.TextField(blank=True, null=True)
    creado = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.cliente.nombre} - {self.estado}"

    class Meta:
        verbose_name = 'Log SMS'
        verbose_name_plural = 'Logs SMS'
        ordering = ['-creado']
