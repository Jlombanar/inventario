from django.urls import path
from . import views

app_name = 'compras'

urlpatterns = [
    path('', views.compras_list, name='lista'),
    path('crear/', views.compras_create, name='crear'),
    path('detalle/<int:pk>/', views.compras_detalle, name='detalle'),
    path('eliminar/<int:pk>/', views.compras_delete, name='eliminar'),
    # 🎯 RUTA AJAX para obtener datos del producto (Resuelve NoReverseMatch) 🎯
    path('ajax/obtener-producto-datos/', views.obtener_datos_producto, name='obtener_datos_producto'),
    path('gastos/', views.lista_gastos, name='lista_gastos'),
    path('gastos/nuevo/', views.crear_gasto, name='crear_gasto'),
    path('gastos/editar/<int:pk>/', views.editar_gasto, name='editar_gasto'),
    path('gastos/eliminar/<int:pk>/', views.eliminar_gasto, name='eliminar_gasto'),
]
