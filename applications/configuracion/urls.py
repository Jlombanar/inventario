# =========================================================
# configuracion/urls.py (CORREGIDO)
# =========================================================

from django.urls import path
from . import views

app_name = 'configuracion'

urlpatterns = [

    # 🎯 1. RUTA HTML (Muestra el formulario al usuario) 🎯
    path("generar-codigos/", views.vista_generar_codigos, name="generar_codigos_html"),
    # 2. RUTA DE ACCIÓN (Llamada por el botón 'Imprimir' con parámetros GET)
    path("generar-codigos/pdf/", views.generar_codigos_barras_pdf, name="generar_codigos_barras_pdf"),
    # 3. NUEVA RUTA: Genera la imagen PNG para la previsualización en el HTML 
    path("generar-codigos/imagen/", views.generar_imagen_codigo, name="generar_imagen_codigo"),
    
]