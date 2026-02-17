from django.contrib import admin

# Register your models here.

from .models import Compra, CompraDetalle
class CompraDetalleInline(admin.TabularInline):
    model = CompraDetalle
    extra = 1   
class CompraAdmin(admin.ModelAdmin):
    list_display = ('id', 'fecha', 'usuario', 'total')
    inlines = [CompraDetalleInline] 
admin.site.register(Compra, CompraAdmin)
admin.site.register(CompraDetalle)


