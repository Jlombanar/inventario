"""
URL configuration for inventario project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include


urlpatterns = [
    path('admin/', admin.site.urls),
    path('usuarios/', include('applications.usuarios.urls')),
    path('', include('applications.cuentas.urls')),
    path('proveedores/', include('applications.proveedores.urls')),
    path('productos/', include('applications.productos.urls')),
    path('ventas/', include('applications.ventas.urls')),
    path('reportes/', include('applications.reportes.urls')),
    # Paths de Allauth
    path('accounts/', include('allauth.urls')),
    path('compras/', include('applications.compras.urls')),
    path('configuracion/', include('applications.configuracion.urls')),
    path('clientes/', include('applications.clientes.urls')),
    path('devoluciones/', include('applications.devoluciones.urls')),

]

