from django.urls import path
from . import views



urlpatterns = [
    path('', views.lista_productos, name='productos_lista'),
    path('nuevo/', views.crear_producto, name='producto_crear'),
    path('editar/<int:id>/', views.editar_producto, name='producto_editar'),
    path('eliminar/<int:id>/', views.eliminar_producto, name='producto_eliminar'),
]
