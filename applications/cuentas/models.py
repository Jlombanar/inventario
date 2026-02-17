# cuentas/models.py

from django.db import models
from django.contrib.auth.models import AbstractUser
from django.conf import settings
from datetime import timedelta
from django.utils import timezone
import random

class Usuario(AbstractUser):

    # 🎯 CORRECCIÓN CLAVE: Redefinir el campo email para hacerlo obligatorio
    email = models.EmailField(
        'email address', # Mantenemos el verbose_name estándar
        unique=True,
        blank=False, # <-- ¡CLAVE! No permite dejarlo vacío en el formulario/modelo
        null=False   # <-- ¡CLAVE! No permite valores NULL en la base de datos
    )

    ROLES = (
        ('admin', 'Administrador'),
        ('vendedor', 'Vendedor'),
    )

    rol = models.CharField(max_length=20, choices=ROLES, default='admin')
    nombre = models.CharField(max_length=100, null=True, blank=True)
    apellido = models.CharField(max_length=100, null=True, blank=True)
    telefono = models.CharField(max_length=20, null=True, blank=True)

    # 🔹 Nuevo campo para vincular vendedor con su administrador
    creado_por = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='vendedores_creados'
    )

    debe_cambiar_password = models.BooleanField(default=True)  # 👈 CLAVE

    # 🔹 Nuevo campo para verificación de correo
    email_verified = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.username} ({self.get_rol_display()})"


# ==========================================================
# NUEVO MODELO PARA EL CÓDIGO DE RECUPERACIÓN (6 DÍGITOS)
# ==========================================================

class PasswordResetCode(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    code = models.CharField(max_length=6, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    def save(self, *args, **kwargs):
        if not self.code:
            self.code = str(random.randint(100000, 999999))
        if not self.pk: 
            self.expires_at = timezone.now() + timedelta(minutes=10)
        super().save(*args, **kwargs)

    def is_valid(self):
        return timezone.now() < self.expires_at

    def __str__(self):
        return f"Code {self.code} for {self.user.email}"


# ==========================================================
# NUEVO MODELO PARA VERIFICACIÓN DE EMAIL
# ==========================================================

class EmailVerification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    token = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    def save(self, *args, **kwargs):
        if not self.token:
            self.token = ''.join(random.choices('abcdefghijklmnopqrstuvwxyz0123456789', k=64))
        if not self.pk:
            self.expires_at = timezone.now() + timedelta(hours=24)  # token válido 24h
        super().save(*args, **kwargs)

    def is_valid(self):
        return timezone.now() < self.expires_at

    def __str__(self):
        return f"EmailVerification token for {self.user.email}"
