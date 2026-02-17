from django.urls import path
from . import views

app_name = "reportes"

urlpatterns = [
    path("", views.dashboard_reportes, name="dashboard"),
    path("ventas/", views.reporte_ventas, name="reporte_ventas"),
    path("ventas/pdf/", views.reporte_ventas_pdf, name="reporte_ventas_pdf"),
    path("inventario/", views.reporte_inventario, name="reporte_inventario"),
    path("inventario/pdf/", views.reporte_inventario_pdf, name="reporte_inventario_pdf"),
    # 🎯 NUEVAS RUTAS PARA REPORTES DE COMPRAS 🎯
    # 🎯 NUEVA RUTA PARA EL SUB-MENÚ DE COMPRAS 🎯
    path("compras/", views.submenu_compras, name="submenu_compras"),
    path("compras/mensual/", views.reporte_total_gastado_mensual, name="compras_mensual"),
    path("compras/proveedor/", views.reporte_total_por_proveedor, name="compras_proveedor"),
    path("compras/categoria/", views.reporte_compras_por_categoria, name="compras_categoria"),
    # ⬇️ NUEVAS RUTAS DE DESCARGA PDF ⬇️
    path("compras/mensual/pdf/", views.descargar_gastos_mensuales_pdf, name="descargar_pdf_gastos_mensuales"),
    path("compras/proveedor/pdf/", views.descargar_compras_proveedor_pdf, name="descargar_pdf_proveedor"),
    path("compras/categoria/pdf/", views.descargar_compras_categoria_pdf, name="descargar_pdf_categoria"),
    # ⬇️ NUEVAS RUTAS DE GANANCIAS PDF ⬇️
    path('ganancias/', views.reporte_ganancias, name='ganancias'),
    path('ganancias/pdf/', views.reporte_ganancias_pdf, name='ganancias_pdf'),
    # 🔥 NUEVO REPORTE DE GASTOS
    path('gastos/', views.reporte_gastos, name='reporte_gastos'),
    path('gastos/pdf/', views.reporte_gastos_pdf, name='reporte_gastos_pdf'),
]
