from django.urls import path
from . import views

app_name = 'devoluciones'

urlpatterns = [
    path('', views.lista_devoluciones, name='lista'),
    path('crear/', views.crear_devolucion, name='crear'),
    path('<int:id>/', views.detalle_devolucion, name='detalle'),
    path('buscar-ventas/', views.buscar_ventas, name='buscar_ventas'),  # ✅ NUEVA RUTA
]
