from django.contrib import admin
from .models import Devolucion, DetalleDevolucion


class DetalleDevolucionInline(admin.TabularInline):
    """Inline para editar detalles de devolución dentro de Devolucion."""
    model = DetalleDevolucion
    extra = 1
    fields = ('producto', 'cantidad', 'precio_unitario', 'subtotal')
    readonly_fields = ('subtotal',)
    
    def subtotal(self, obj):
        return f"${obj.subtotal():,.2f}"
    subtotal.short_description = 'Subtotal'


@admin.register(Devolucion)
class DevolucionAdmin(admin.ModelAdmin):
    """Admin para gestionar devoluciones."""
    
    list_display = ('id', 'venta', 'cliente', 'fecha_formateada', 'usuario', 'cantidad_items')
    list_filter = ('fecha', 'usuario', 'cliente')
    search_fields = ('venta__id', 'cliente__nombre', 'motivo')
    readonly_fields = ('fecha', 'total_devolucion')
    
    fieldsets = (
        ('Información de la Devolución', {
            'fields': ('venta', 'cliente', 'usuario', 'fecha')
        }),
        ('Detalles', {
            'fields': ('motivo', 'total_devolucion')
        }),
    )
    
    inlines = [DetalleDevolucionInline]
    
    # 🔥 AQUÍ ESTÁ LA MAGIA - Filtrar ventas según el cliente seleccionado
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "venta":
            # Solo mostrar ventas que tengan cliente_fk (ventas largas)
            kwargs["queryset"] = Devolucion._meta.get_field('venta').related_model.objects.filter(
                cliente_fk__isnull=False
            )
        return super().formfield_for_foreignkey(db_field, request, **kwargs)
    
    def fecha_formateada(self, obj):
        return obj.fecha.strftime('%d/%m/%Y %H:%M')
    fecha_formateada.short_description = 'Fecha'
    
    def cantidad_items(self, obj):
        return obj.detalles.count()
    cantidad_items.short_description = 'Cantidad de items'
    
    def total_devolucion(self, obj):
        total = sum(detalle.subtotal() for detalle in obj.detalles.all())
        return f"${total:,.2f}"
    total_devolucion.short_description = 'Total Devolución'
    
    def get_readonly_fields(self, request, obj=None):
        # Si es una devolución existente, no dejar editar venta ni cliente
        if obj is not None:
            return self.readonly_fields + ('venta', 'cliente', 'usuario')
        return self.readonly_fields