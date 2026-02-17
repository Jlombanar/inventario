from django.contrib import admin
# Register your models here.

from applications.cuentas.models import Usuario

class UsuarioAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'apellido', 'email', 'telefono', 'rol')  # 👈 Campos visibles en la tabla
    search_fields = ('nombre', 'apellido', 'email')                    # 🔍 Campos para buscar
    list_filter = ('rol',)  