# cuentas/urls.py

from django.urls import path, include
from . import views

urlpatterns = [
    path('accounts/3rdparty/signup/', views.redirect_3rdparty_signup, name='allauth_3rdparty_signup_redirect'),
    path('', views.home, name='home'),
    path('sobre-nosotros/', views.sobre_nosotros, name='sobre_nosotros'),
    path('ayuda/', views.ayuda, name='ayuda'),
    path('contactanos/', views.contactanos, name='contactanos'),
    path('registro/', views.registro, name='registro'),
    path('login/', views.login_usuario, name='login'),
    path('logout/', views.logout_usuario, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('perfil/', views.perfil_usuario, name='perfil_usuario'),
    path("perfil/actualizar/", views.actualizar_perfil, name="actualizar_perfil"),
    path('accounts/', include('allauth.urls')),
    #path("google/register/", views.google_register_redirect, name="google_register_redirect"),
    path('after-google-login/', views.after_google_login, name='after_google_login'),
    path('verificar-email/<uidb64>/', views.email_verify, name='email_verify'),
    path('cambiar-password/', views.cambiar_password, name='cambiar_password'),
    path("dashboard/ia/", views.analizar_dashboard_ia, name="dashboard_ia"),



    
    # ==========================================================
    # RUTAS DE RECUPERACIÓN DE CONTRASEÑA PERSONALIZADA
    # ==========================================================
    # 1. Solicitar Correo (Nombre de URL: password_reset_request)
    path('recuperacion/', 
         views.password_reset_request, 
         name='password_reset_request'),
         
    # 2. Verificar Código de 6 dígitos (Nombre de URL: verificar_codigo)
    path('recuperacion/verificar/', 
         views.password_reset_verify, 
         name='verificar_codigo'),
         
    # 3. Establecer Nueva Contraseña (Nombre de URL: establecer_contrasena)
    path('recuperacion/establecer/', 
         views.password_reset_set, 
         name='establecer_contrasena'),
]
