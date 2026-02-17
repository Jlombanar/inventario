from django.urls import path
from . import views

# El App Name es crucial para usar la sintaxis 'ventas:nombre_de_ruta' en el reverse()
# que ya estás usando en views.py.
app_name = 'ventas'

urlpatterns = [
    # 1. Rutas de Interfaz de Usuario (HTML/Vistas)
    path('', views.lista_ventas, name='lista_ventas'),
    path('nueva/', views.nueva_venta, name='nueva_venta'),
    path('editar/<int:venta_id>/', views.editar_venta, name='editar_venta'),
    path('eliminar/<int:venta_id>/', views.eliminar_venta, name='eliminar_venta'),

    # 2. Rutas AJAX/API (JSON)
    # Estas se usan principalmente para cargar datos dinámicamente o para el envío de formularios JSON.
    path('api/detalle/<int:venta_id>/', views.obtener_detalle_venta, name='obtener_detalle_venta'),
    path('api/datos-json/<int:venta_id>/', views.detalle_venta_json, name='detalle_venta_json'),
    path('api/buscar-producto/', views.buscar_producto_por_codigo, name='buscar_producto_por_codigo'),
    path('<int:venta_id>/productos/', views.productos_por_venta, name='productos_por_venta'),
    # factura PDF
    path('factura/<int:venta_id>/',views.factura_venta_pdf,name='factura_venta_pdf'),

]