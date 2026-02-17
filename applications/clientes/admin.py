from django.contrib import admin
from .models import Cliente, PlantillaSMS, CampanaSMS, SMSLog


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ['id', 'nombre', 'telefono', 'documento', 'activo', 'creado', 'usuario']
    list_filter = ['activo', 'creado', 'usuario']
    search_fields = ['nombre', 'telefono', 'documento']
    readonly_fields = ['creado']
    list_per_page = 20
    
    fieldsets = (
        ('Información del Cliente', {
            'fields': ('nombre', 'telefono', 'documento')
        }),
        ('Estado', {
            'fields': ('activo', 'usuario')
        }),
        ('Fechas', {
            'fields': ('creado',)
        }),
    )


@admin.register(PlantillaSMS)
class PlantillaSMSAdmin(admin.ModelAdmin):
    list_display = ['id', 'nombre', 'preview_mensaje', 'activo', 'creado', 'usuario']
    list_filter = ['activo', 'creado', 'usuario']
    search_fields = ['nombre', 'mensaje']
    readonly_fields = ['creado']
    list_per_page = 20
    
    fieldsets = (
        ('Información de la Plantilla', {
            'fields': ('nombre', 'mensaje')
        }),
        ('Configuración', {
            'fields': ('activo', 'usuario')
        }),
        ('Fechas', {
            'fields': ('creado',)
        }),
    )
    
    def preview_mensaje(self, obj):
        """Muestra una vista previa corta del mensaje"""
        if len(obj.mensaje) > 50:
            return obj.mensaje[:50] + '...'
        return obj.mensaje
    preview_mensaje.short_description = 'Vista Previa'


@admin.register(CampanaSMS)
class CampanaSMSAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'nombre', 'total_clientes', 'enviados_exitosos', 
        'enviados_fallidos', 'tasa_exito', 'estado', 'creado', 'usuario'
    ]
    list_filter = ['estado', 'creado', 'usuario']
    search_fields = ['nombre', 'mensaje']
    readonly_fields = [
        'total_clientes', 'enviados_exitosos', 'enviados_fallidos',
        'tasa_exito', 'creado', 'completado'
    ]
    date_hierarchy = 'creado'
    list_per_page = 20
    
    fieldsets = (
        ('Información de la Campaña', {
            'fields': ('nombre', 'mensaje', 'usuario')
        }),
        ('Resultados', {
            'fields': (
                'total_clientes', 'enviados_exitosos', 
                'enviados_fallidos', 'tasa_exito', 'estado'
            )
        }),
        ('Fechas', {
            'fields': ('creado', 'completado')
        }),
    )
    
    def tasa_exito(self, obj):
        """Calcula y muestra la tasa de éxito"""
        if obj.total_clientes == 0:
            return '0%'
        tasa = (obj.enviados_exitosos / obj.total_clientes) * 100
        return f'{tasa:.1f}%'
    tasa_exito.short_description = 'Tasa de Éxito'
    
    def has_add_permission(self, request):
        """No permitir crear campañas manualmente desde el admin"""
        return False


@admin.register(SMSLog)
class SMSLogAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'campana', 'cliente', 'telefono_cliente', 
        'preview_mensaje', 'estado', 'creado'
    ]
    list_filter = ['estado', 'creado', 'campana']
    search_fields = ['cliente__nombre', 'mensaje', 'twilio_sid']
    readonly_fields = ['campana', 'cliente', 'mensaje', 'twilio_sid', 'error_mensaje', 'creado']
    date_hierarchy = 'creado'
    list_per_page = 50
    
    fieldsets = (
        ('Información del SMS', {
            'fields': ('campana', 'cliente', 'mensaje')
        }),
        ('Estado', {
            'fields': ('estado', 'twilio_sid', 'error_mensaje')
        }),
        ('Fecha', {
            'fields': ('creado',)
        }),
    )
    
    def telefono_cliente(self, obj):
        """Muestra el teléfono del cliente"""
        return obj.cliente.telefono if obj.cliente else 'N/A'
    telefono_cliente.short_description = 'Teléfono'
    
    def preview_mensaje(self, obj):
        """Muestra una vista previa corta del mensaje"""
        if len(obj.mensaje) > 40:
            return obj.mensaje[:40] + '...'
        return obj.mensaje
    preview_mensaje.short_description = 'Mensaje'
    
    def has_add_permission(self, request):
        """No permitir crear logs manualmente desde el admin"""
        return False
    
    def has_change_permission(self, request, obj=None):
        """Solo lectura"""
        return False


# Personalizar el título del admin
admin.site.site_header = "INVENTORY - Administración"
admin.site.site_title = "INVENTORY Admin"
admin.site.index_title = "Panel de Administración"