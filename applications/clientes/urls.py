from django.urls import path
from . import views
from .views import obtener_plantillas_sms, enviar_sms_clientes

app_name = 'clientes'  # 👈 ESTO ES CLAVE

urlpatterns = [
    path('crear/ajax/', views.crear_cliente_ajax, name='crear_cliente_ajax'),
    path('', views.cliente_list, name='lista'),
    path('nuevo/', views.cliente_create, name='crear'),
    path('editar/<int:pk>/', views.cliente_update, name='editar'),
    path('eliminar/<int:pk>/', views.cliente_delete, name='eliminar'),
    # URLs para SMS
    path('plantillas-sms/', obtener_plantillas_sms, name='plantillas_sms'),
    path('enviar-sms/', enviar_sms_clientes, name='enviar_sms'),
]
