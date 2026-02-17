from django.shortcuts import render, redirect, get_object_or_404 # Agregado get_object_or_404
from django.contrib.auth import authenticate, login, logout, get_user_model # Agregado get_user_model
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .forms import RegistroForm, LoginForm
from django.core.mail import send_mail
from django.conf import settings
from django.http import JsonResponse
# Importamos Forms y Models personalizados
from .forms import RegistroForm, LoginForm
from .models import Usuario, PasswordResetCode # Importamos el nuevo modelo
from .decorators import admin_required
# --- Importaciones Adicionales para el flujo personalizado ---
# ¡Necesitas crear este archivo forms.py si aún no lo tienes!
from .forms import EmailForm, CodeVerificationForm, CustomSetPasswordForm
from allauth.socialaccount.models import SocialAccount
from django.contrib.auth.tokens import default_token_generator
from django.template.loader import render_to_string
from django.contrib.sites.shortcuts import get_current_site
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from datetime import timedelta
import pandas as pd
from django.db.models import Sum, F, ExpressionWrapper, DecimalField # Necesario para sumar las ganancias
# Importa los modelos de tu app de ventas
from applications.ventas.models import Venta, DetalleVenta
from applications.compras.models import Gasto
from django.utils import timezone
from applications.cuentas.decorators import no_cache
from .utils import get_subordinate_ids
import datetime
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
# Asumiendo que forms.py tiene:
# --- FIN Imports adicionales ---
from applications.cuentas.services.ia_openai import generar_resumen_ia
from applications.cuentas.services.ia_dashboard import generar_insights_dashboard
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from applications.productos.services.estadisticas import (
    ventas_por_categoria,
    ingresos_por_producto,
    productos_por_caducidad
)

from django.core.mail import EmailMessage

def redirect_3rdparty_signup(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    return redirect("login")

def home(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        email = request.POST.get('email')
        mensaje = request.POST.get('mensaje')

        if nombre and email and mensaje:
            asunto = f"Nuevo mensaje de contacto de {nombre}"
            cuerpo = f"Nombre: {nombre}\nEmail: {email}\n\nMensaje:\n{mensaje}"

            try:
                email_msg = EmailMessage(
                    subject=asunto,
                    body=cuerpo,
                    from_email=email,
                    to=['davidnoguera2202@gmail.com'],
                    reply_to=[email],  # ✅ aquí funciona correctamente
                )
                email_msg.send(fail_silently=False)
                
                messages.success(request, 'Tu mensaje fue enviado correctamente. ¡Gracias por contactarnos!')
                return redirect('home')
            except Exception as e:
                print("Error enviando correo:", e)
                messages.error(request, 'No se pudo enviar el mensaje. Revisa la consola para más información.')
        else:
            messages.error(request, 'Por favor, completa todos los campos.')

    return render(request, 'home.html')


def sobre_nosotros(request):
    return render(request, 'sobre_nosotros.html')

def ayuda(request):
    return render(request, 'ayuda.html')

from django.core.mail import EmailMessage

def contactanos(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        email = request.POST.get('email')
        mensaje = request.POST.get('mensaje')

        if nombre and email and mensaje:
            asunto = f"Nuevo mensaje de contacto de {nombre}"
            cuerpo = f"Nombre: {nombre}\nEmail: {email}\n\nMensaje:\n{mensaje}"

            try:
                email_msg = EmailMessage(
                    subject=asunto,
                    body=cuerpo,
                    from_email=email,
                    to=['davidnoguera2202@gmail.com'],
                    reply_to=[email],  # ✅ aquí funciona correctamente
                )
                email_msg.send(fail_silently=False)
                
                messages.success(request, 'Tu mensaje fue enviado correctamente. ¡Gracias por contactarnos!')
                return redirect('home')
            except Exception as e:
                print("Error enviando correo:", e)
                messages.error(request, 'No se pudo enviar el mensaje. Revisa la consola para más información.')
        else:
            messages.error(request, 'Por favor, completa todos los campos.')

    return render(request, 'home.html')





def registro(request):
    if request.method == "POST":
        form = RegistroForm(request.POST)
        if form.is_valid():
            # 1. 🛑 NO GUARDAMOS el usuario aún, solo capturamos los datos
            # Serializamos los datos limpios para guardarlos en la sesión (excluyendo la confirmación de contraseña)
            datos_registro = {k: v for k, v in form.cleaned_data.items() if k != 'confirmar_password'}
            
            # 2. Guardamos los datos del formulario y la contraseña sin hashear en la sesión
            # La contraseña limpia es necesaria para el hash en el paso de activación
            request.session['registro_data'] = datos_registro
            
            # 3. Necesitamos el UID y Token para el enlace. Usaremos un UID y Token ficticios
            # hasta que el usuario exista, o mejor, simplemente enviamos los datos por el enlace.
            # Dado que el token depende de un usuario existente, usaremos una lógica simplificada
            # de envío de datos seguros. OJO: Debemos adaptar la lógica de tokens.
            # Para mantener la estructura, usaremos el email como proxy del UID en la sesión.
            
            email_usuario = form.cleaned_data['email']
            
            # 💡 Generaremos un Token ÚNICO para la verificación, ya que no hay PK del usuario.
            # Puedes usar una combinación de timestamp y hash para generar un token único y temporal.
            # Sin embargo, la forma más limpia es usar la estructura que ya tienes (UID/TOKEN)
            # y cambiar la lógica de check_token. Simplificaremos el envío por ahora.

            # Usaremos el email como UID provisional (debes asegurarte de que email sea único antes de enviar el form, lo cual hace Django por defecto si el campo es único)
            uid = urlsafe_base64_encode(force_bytes(email_usuario))
            
            # 🚩 Como el token requiere un objeto User (pk), usaremos un token genérico temporal.
            # Para simplificar y mantener el flujo, enviaremos solo el uid (email codificado).
            # Necesitaríamos una estructura custom para el token, pero simplificaremos el envío:

            dominio = get_current_site(request).domain
            protocolo = 'https' if request.is_secure() else 'http'
            
            # 4. Enviar email con el enlace. El enlace usará 'email_verify' en lugar de 'activar_cuenta'
            # (Asumiendo que has modificado la URL en urls.py para apuntar a la misma vista 'activar_cuenta' o una nueva llamada 'email_verify')
            
            # Adaptamos la plantilla para que el enlace final sea:
            # {protocolo}://{dominio}{reverse('email_verify', args=[uid])}

            mensaje = render_to_string('cuentas/email_confirmacion.html', {
                'email_enviado': email_usuario, # Usamos esto en la plantilla para mostrar el correo
                'uid': uid, # Email codificado
                'dominio': dominio,
                'protocolo': protocolo,
                # NOTA: Debes modificar la plantilla 'email_confirmacion.html' para que el enlace NO requiera 'token'
            })

            email_msg = EmailMessage(
                'Confirma tu correo para validar tu cuenta',
                mensaje,
                to=[email_usuario]
            )
            email_msg.content_subtype = 'html'
            email_msg.send()
            
            messages.info(request, '¡Registro en proceso! Por favor, revisa tu correo para verificar tu dirección. Una vez verificado, un administrador activará tu cuenta.')
            return render(request, 'cuentas/registro_exitoso.html') 

    else:
        form = RegistroForm()
    return render(request, 'registro.html', {'form': form})



def login_usuario(request):
    if request.method == 'POST':
        # Permitir login con email o username
        data = request.POST.copy()
        username_input = data.get('username', '')
        User = get_user_model()
        user_obj = None

        if '@' in username_input:
            try:
                user_obj = User.objects.get(email__iexact=username_input)
                data['username'] = user_obj.username
            except User.DoesNotExist:
                user_obj = None

        form = LoginForm(request, data=data)

        username = data.get('username')
        password = request.POST.get('password')

        # --- VERIFICACIÓN DE ESTADO ANTES DE form.is_valid() ---
        try:
            if user_obj is None:
                user_obj = User.objects.get(username=username)
            if not user_obj.is_active:
                messages.error(request, '❌ La cuenta no ha sido activada por el administrador.')
                return render(request, 'login.html', {'form': form})
        except User.DoesNotExist:
            # Si no existe simplemente continuará a is_valid() y marcará credenciales inválidas
            user_obj = None

        # Ahora sí validamos el formulario
        if form.is_valid():
            usuario = authenticate(username=username, password=password)

            if usuario:
                login(request, usuario)
                messages.success(request, f'Bienvenido {usuario.username}')

                if usuario.rol == 'admin':
                    return redirect('dashboard')
                elif usuario.rol == 'vendedor':
                    return redirect('ventas:lista_ventas')
                return redirect('home')
            else:
                # 🔹 CORRECCIÓN: Agregar return después del mensaje de error
                messages.error(request, '❌ Usuario o contraseña incorrectos.')
                return render(request, 'login.html', {'form': form})
        else:
            # 🔹 NUEVO: Si el formulario no es válido, también mostrar mensaje
            messages.error(request, '❌ Usuario o contraseña incorrectos.')
    else:
        form = LoginForm()

    return render(request, 'login.html', {'form': form})



def logout_usuario(request):
    logout(request)
    messages.info(request, 'Sesión cerrada correctamente.')
    return redirect('login')

@admin_required
@login_required
@no_cache
def dashboard(request):

    # =========================
    # 🔹 FILTRO DE PERÍODO
    # =========================
    periodo = request.GET.get("periodo", "7d")
    ahora = timezone.now()

    if periodo == "7d":
        inicio = ahora.replace(hour=0, minute=0, second=0, microsecond=0)
        etiqueta_periodo = "Hoy"
    elif periodo == "30d":
        # Soporta seleccionar mes específico via ?mes=YYYY-MM
        mes_param = request.GET.get('mes')
        tz = timezone.get_current_timezone()
        if mes_param:
            try:
                year, month = [int(x) for x in mes_param.split('-')]
                inicio_naive = datetime.datetime(year, month, 1)
                inicio = timezone.make_aware(inicio_naive, tz)
            except Exception:
                # fallback: mes anterior por defecto
                first_day_this_month = ahora.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
                inicio = first_day_this_month - timedelta(days=1)
                inicio = inicio.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        else:
            # mes pasado por defecto (primer día del mes anterior)
            first_day_this_month = ahora.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            last_day_prev_month = first_day_this_month - timedelta(days=1)
            inicio = last_day_prev_month.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        # calcular primer día del mes siguiente para usar como límite (exclusive)
        y = inicio.year
        m = inicio.month
        if m == 12:
            next_first = timezone.make_aware(datetime.datetime(y + 1, 1, 1), tz)
        else:
            next_first = timezone.make_aware(datetime.datetime(y, m + 1, 1), tz)

        fin = next_first
        etiqueta_periodo = inicio.strftime('%B %Y')
    elif periodo == "mes":
        inicio = ahora.replace(day=1)
        etiqueta_periodo = "Este mes"
    elif periodo == "anio":
        inicio = ahora.replace(month=1, day=1)
        etiqueta_periodo = "Este año"
    else:
        inicio = ahora - timedelta(days=7)
        etiqueta_periodo = "Últimos 7 días"

    # =========================
    # 🔹 FILTRO JERÁRQUICO
    # =========================
    usuarios_ids = get_subordinate_ids(request.user)

    # =========================
    # 📊 DETALLES DE VENTA
    # =========================
    if 'fin' in locals() and fin is not None:
        detalles = DetalleVenta.objects.filter(
            venta__fecha_venta__gte=inicio,
            venta__fecha_venta__lt=fin,
            venta__vendedor__id__in=usuarios_ids
        )
    else:
        detalles = DetalleVenta.objects.filter(
            venta__fecha_venta__gte=inicio,
            venta__vendedor__id__in=usuarios_ids
        )

    # =========================
    # 💰 TOTAL VENTAS (BRUTO)
    # =========================
    total_ventas = detalles.aggregate(
        total=Sum(
            ExpressionWrapper(
                F("precio_unitario_final") * F("cantidad"),
                output_field=DecimalField()
            )
        )
    )["total"] or 0

    # =========================
    # 📦 COSTO DE PRODUCTOS
    # =========================
    costo_productos = detalles.aggregate(
        total=Sum(
            ExpressionWrapper(
                F("costo_compra") * F("cantidad"),
                output_field=DecimalField()
            )
        )
    )["total"] or 0

    # =========================
    # 📉 GASTOS OPERACIONALES
    # =========================
    if 'fin' in locals() and fin is not None:
        total_gastos = Gasto.objects.filter(
            usuario_id__in=usuarios_ids,
            fecha__gte=inicio.date(),
            fecha__lt=fin.date()
        ).aggregate(total=Sum("monto"))["total"] or 0
    else:
        total_gastos = Gasto.objects.filter(
            usuario_id__in=usuarios_ids,
            fecha__gte=inicio.date()
        ).aggregate(total=Sum("monto"))["total"] or 0

    # =========================
    # 🔥 COMPRAS DE ACTIVOS/MUEBLES
    # =========================
    from applications.compras.models import Compra
    
    if 'fin' in locals() and fin is not None:
        total_activos = Compra.objects.filter(
            usuario_id__in=usuarios_ids,
            fecha__gte=inicio,
            fecha__lt=fin,
            tipo='activos'
        ).aggregate(total=Sum("total"))["total"] or 0
    else:
        total_activos = Compra.objects.filter(
            usuario_id__in=usuarios_ids,
            fecha__gte=inicio,
            tipo='activos'
        ).aggregate(total=Sum("total"))["total"] or 0

    # =========================
    # 🔥 NUEVO: COMPARACIÓN MENSUAL (MES ACTUAL VS MES ANTERIOR)
    # =========================
    # Calcular mes anterior al período seleccionado
    mes_anterior_inicio = inicio - timedelta(days=1)
    mes_anterior_inicio = mes_anterior_inicio.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    
    # Calcular fin del mes anterior
    y_ant = mes_anterior_inicio.year
    m_ant = mes_anterior_inicio.month
    if m_ant == 12:
        mes_anterior_fin = timezone.make_aware(datetime.datetime(y_ant + 1, 1, 1), timezone.get_current_timezone())
    else:
        mes_anterior_fin = timezone.make_aware(datetime.datetime(y_ant, m_ant + 1, 1), timezone.get_current_timezone())
    
    # Ventas del mes anterior
    detalles_mes_anterior = DetalleVenta.objects.filter(
        venta__fecha_venta__gte=mes_anterior_inicio,
        venta__fecha_venta__lt=mes_anterior_fin,
        venta__vendedor__id__in=usuarios_ids
    )
    
    total_ventas_mes_anterior = detalles_mes_anterior.aggregate(
        total=Sum(
            ExpressionWrapper(
                F("precio_unitario_final") * F("cantidad"),
                output_field=DecimalField()
            )
        )
    )["total"] or 0

    # Etiquetas para la comparación
    etiqueta_mes_actual = inicio.strftime('%B %Y')
    etiqueta_mes_anterior = mes_anterior_inicio.strftime('%B %Y')

    # =========================
    # 🔥 NUEVO: TOTAL DE EGRESOS (Gastos + Costo productos + Activos)
    # =========================
    total_egresos = total_gastos + costo_productos + total_activos

    # =========================
    # 📈 GANANCIAS
    # =========================
    ganancia_bruta = total_ventas - costo_productos
    ganancia_neta = ganancia_bruta - total_gastos - total_activos

    # =========================
    # 🔢 FORMATO
    # =========================
    def formato(valor):
        return "{:,.2f}".format(float(valor)) \
            .replace(",", "#").replace(".", ",").replace("#", ".")

    # =========================
    # 📊 VENTAS POR DÍA
    # =========================
    if 'fin' in locals() and fin is not None:
        ventas_qs = Venta.objects.filter(
            fecha_venta__gte=inicio,
            fecha_venta__lt=fin,
            vendedor__id__in=usuarios_ids
        ).values("fecha_venta")
    else:
        ventas_qs = Venta.objects.filter(
            fecha_venta__gte=inicio,
            vendedor__id__in=usuarios_ids
        ).values("fecha_venta")

    df = pd.DataFrame(list(ventas_qs))
    dias_es = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
    mapa_dias = {
        "Monday": "Lun", "Tuesday": "Mar", "Wednesday": "Mié",
        "Thursday": "Jue", "Friday": "Vie",
        "Saturday": "Sáb", "Sunday": "Dom"
    }

    pedidos_data = dict.fromkeys(dias_es, 0)

    if not df.empty:
        df["fecha"] = pd.to_datetime(df["fecha_venta"])
        df["dia"] = df["fecha"].dt.day_name()
        conteo = df.groupby("dia").size()

        for dia_en, total in conteo.items():
            dia_es = mapa_dias.get(dia_en)
            if dia_es:
                pedidos_data[dia_es] = total

    # =========================
    # 🥇 PRODUCTOS MÁS VENDIDOS
    # =========================
    productos_top = (
        detalles
        .values("producto__nombre")
        .annotate(cantidad_total=Sum("cantidad"))
        .order_by("-cantidad_total")[:5]
    )

    # =========================
    # 🥧 GRÁFICAS DE TORTA
    # =========================
    grafica_categoria = ventas_por_categoria(
        inicio=inicio,
        usuarios_ids=usuarios_ids,
        fin=fin if ('fin' in locals() and fin is not None) else None,
    )

    grafica_producto = ingresos_por_producto(
        inicio=inicio,
        usuarios_ids=usuarios_ids,
        fin=fin if ('fin' in locals() and fin is not None) else None,
    )

    grafica_caducidad = productos_por_caducidad(
        inicio=inicio,
        usuarios_ids=usuarios_ids,
        fin=fin if ('fin' in locals() and fin is not None) else None,
    )

    # =========================
    # 🤖 IA
    # =========================
    ia_data = generar_insights_dashboard(usuarios_ids)

    # =========================
    # 📦 CONTEXTO
    # =========================
    context = {
        "total_ventas": formato(total_ventas),
        "ganancias": formato(ganancia_bruta),
        "ganancias_netas": formato(ganancia_neta),
        "pedidos_data": list(pedidos_data.values()),
        "productos_top": productos_top,
        "periodo": periodo,
        "etiqueta_periodo": etiqueta_periodo,
        # Gráficas torta
        "grafica_categoria": grafica_categoria,
        "grafica_producto": grafica_producto,
        "grafica_caducidad": grafica_caducidad,
        # IA
        "ia_recomendaciones": ia_data["recomendaciones"],
        "ia_predicciones": ia_data["predicciones"],
        "ia_alertas": ia_data["alertas"],
        # 🔥 NUEVOS DATOS PARA GRÁFICAS DE BARRAS
        "comparacion_mensual": {
            "labels": [etiqueta_mes_anterior, etiqueta_mes_actual],
            "data": [float(total_ventas_mes_anterior), float(total_ventas)]
        },
        "ventas_vs_egresos": {
            "ventas": float(total_ventas),
            "egresos": float(total_egresos),
            "ganancia": float(ganancia_neta)
        }
    }

    return render(request, "dashboard.html", context)




@require_POST
@csrf_exempt
def analizar_dashboard_ia(request):
    """
    Endpoint del botón 🤖 Analizar con IA
    """

    usuarios_ids = get_subordinate_ids(request.user)
    ia_data = generar_insights_dashboard(usuarios_ids)

    contexto = f"""
    Recomendaciones: {ia_data['recomendaciones']}
    Alertas: {ia_data['alertas']}
    Predicciones: {ia_data['predicciones']}
    """

    try:
        resumen = generar_resumen_ia(contexto)
        return JsonResponse({
            "ok": True,
            "resumen": resumen
        })
    except Exception as e:
        return JsonResponse({
            "ok": False,
            "error": "No se pudo generar el análisis IA"
        }, status=500)


@login_required
def perfil_usuario(request):
    return render(request, 'perfil_usuario.html', {'user': request.user})

@login_required
def actualizar_perfil(request):
    if request.method == "POST":
        user = request.user
        nuevo_username = request.POST.get("username", user.username)

        # VALIDACIÓN: Usuario existente
        if Usuario.objects.exclude(id=user.id).filter(username=nuevo_username).exists():
            # 1. Usar messages.error y redirección en lugar de JsonResponse
            messages.error(request, "El nombre de usuario ya está en uso.")
            return redirect('perfil_usuario') 

        # GUARDAR DATOS
        user.username = nuevo_username
        user.first_name = request.POST.get("first_name", user.first_name)
        user.last_name = request.POST.get("last_name", user.last_name)
        user.email = request.POST.get("email", user.email)
        user.save()

        # 2. ÉXITO: Usar messages.success y redirección
        messages.success(request, '🎉 ¡Tu perfil se ha actualizado correctamente!')
        
        # Redireccionar a la vista de perfil para que se recargue con los datos frescos
        return redirect('perfil_usuario') 

    # Manejo de la solicitud GET o si falla el método
    return redirect('perfil_usuario')

@login_required
def cambiar_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)

            user.debe_cambiar_password = False
            user.save()

            messages.success(request, 'Contraseña actualizada correctamente.')
            return redirect('perfil_usuario')  # Redirige a la lista de ventas u otra página relevante
    else:
        form = PasswordChangeForm(request.user)

    return render(request, 'cuentas/cambiar_password.html', {'form': form})



# ==========================================================
# VISTAS DE RECUPERACIÓN DE CONTRASEÑA PERSONALIZADA
# ==========================================================

User = get_user_model() # Obtiene tu modelo Usuario

# 1. VISTA: SOLICITAR CORREO Y ENVIAR CÓDIGO (Plantilla: solicitar_correo.html)
def password_reset_request(request):
    if request.method == 'POST':
        # Asume que ya creaste EmailForm en cuentas/forms.py
        form = EmailForm(request.POST) 
        if form.is_valid():
            email = form.cleaned_data['email']
            try:
                user = User.objects.get(email__iexact=email) # Búsqueda insensible a mayúsculas/minúsculas
            except User.DoesNotExist:
                messages.error(request, 'No existe un usuario con ese correo.')
                return render(request, 'cuentas/solicitar_correo.html', {'form': form})
            
            # --- Lógica de Generación y Envío ---
            # 1. Eliminar códigos viejos y generar uno nuevo
            PasswordResetCode.objects.filter(user=user).delete()
            reset_code = PasswordResetCode.objects.create(user=user)
            
            # 2. Enviar el correo con el código de 6 dígitos
            subject = 'Código de Recuperación de Contraseña'
            message = f'Tu código de recuperación es: {reset_code.code}. Este código expira en 10 minutos.'
            send_mail(subject, 
                      message, 
                      settings.DEFAULT_FROM_EMAIL, 
                      [user.email],
                      fail_silently=False)
            
            # 3. Guardar el ID del usuario en la sesión para el siguiente paso
            request.session['reset_user_id'] = user.id 
            
            messages.success(request, 'Se ha enviado un código de 6 dígitos a tu correo electrónico.')
            return redirect('verificar_codigo') # Redirige a la verificación del código
    else:
        # Asume que ya creaste EmailForm en cuentas/forms.py
        form = EmailForm() 
        
    return render(request, 'cuentas/solicitar_correo.html', {'form': form})


# 2. VISTA: VERIFICAR CÓDIGO (Plantilla: verificar_codigo.html)
def password_reset_verify(request):
    user_id = request.session.get('reset_user_id')
    if not user_id:
        messages.error(request, 'Debes iniciar el proceso de recuperación primero.')
        return redirect('password_reset_request')

    user = get_object_or_404(User, id=user_id)

    if request.method == 'POST':
        # Asume que ya creaste CodeVerificationForm en cuentas/forms.py
        form = CodeVerificationForm(request.POST) 
        if form.is_valid():
            code_input = form.cleaned_data['code']
            
            try:
                # Busca el código que sea válido y pertenezca al usuario
                reset_code = PasswordResetCode.objects.get(user=user, code=code_input)
                
                if reset_code.is_valid():
                    # ÉXITO: El código es correcto y no ha expirado
                    request.session['reset_code_id'] = reset_code.id
                    messages.success(request, 'Código verificado correctamente. Puedes establecer tu nueva contraseña.')
                    return redirect('establecer_contrasena') # Redirige al formulario de nueva contraseña
                else:
                    # CÓDIGO EXPIRADO
                    messages.error(request, 'El código ha expirado. Solicita uno nuevo.')
                    PasswordResetCode.objects.filter(id=reset_code.id).delete()
            
            except PasswordResetCode.DoesNotExist:
                # CÓDIGO INCORRECTO
                messages.error(request, 'El código ingresado no es correcto. Intenta de nuevo.')
                
    else:
        # Asume que ya creaste CodeVerificationForm en cuentas/forms.py
        form = CodeVerificationForm() 

    return render(request, 'cuentas/verificar_codigo.html', {'form': form, 'user_email': user.email})


# 3. VISTA: ESTABLECER CONTRASEÑA (Plantilla: establecer_contrasena.html)
def password_reset_set(request):
    code_id = request.session.get('reset_code_id')
    
    # 1. Verificar si tiene permiso (verificó el código previamente)
    if not code_id:
        messages.error(request, 'Acceso denegado. Debes verificar el código de seguridad primero.')
        return redirect('password_reset_request')
    
    try:
        reset_code = PasswordResetCode.objects.get(id=code_id)
        user = reset_code.user
    except PasswordResetCode.DoesNotExist:
        messages.error(request, 'El proceso de seguridad es inválido.')
        return redirect('password_reset_request')
        
    if request.method == 'POST':
        # Asume que ya creaste CustomSetPasswordForm en cuentas/forms.py
        form = CustomSetPasswordForm(user, request.POST) 
        if form.is_valid():
            form.save() # Guarda la nueva contraseña
            
            # Limpiar la sesión y el código de la DB
            del request.session['reset_user_id']
            del request.session['reset_code_id']
            reset_code.delete()
            
            messages.success(request, 'Tu contraseña ha sido restablecida con éxito. ¡Inicia sesión!')
            return redirect('login') # Redirige a tu vista de login_usuario
    else:
        # Asume que ya creaste CustomSetPasswordForm en cuentas/forms.py
        form = CustomSetPasswordForm(user)
        
    return render(request, 'cuentas/establecer_contrasena.html', {'form': form})


#def google_register_redirect(request):
    return redirect("/accounts/google/login/?process=connect")

#def google_login(request):
    return redirect("/accounts/google/login/?process=login")


def after_google_login(request):
    if not request.user.is_authenticated:
        # Obtener user desde socialaccount si no está autenticado
        try:
            social = SocialAccount.objects.filter(user__email=request.session.get("google_email")).first()
            if social:
                login(request, social.user)  # ← AQUÍ SE AUTENTICA DE VERDAD
        except:
            pass

    return redirect("dashboard")

# Adaptamos tu función para el nuevo flujo:
def email_verify(request, uidb64):
    try:
        # Recuperamos el email que se envió codificado
        email_provisional = force_str(urlsafe_base64_decode(uidb64))
        
        # 1. Verificar si los datos del registro están en la sesión
        datos_registro = request.session.get('registro_data')
        
        # 2. Verificar que los datos de la sesión coincidan con el email verificado
        if not datos_registro or datos_registro.get('email') != email_provisional:
            messages.error(request, 'Enlace de verificación no válido o la sesión ha expirado.')
            return redirect('registro') 
            
        # 3. Verificar si el usuario ya fue creado por si se hace doble clic en el enlace
        User = get_user_model()
        if User.objects.filter(email=email_provisional).exists():
            messages.warning(request, 'Esta cuenta ya ha sido verificada. Espera la activación manual.')
            return redirect('login') 
            
        # 4. 🚀 CREACIÓN FINAL DEL USUARIO EN LA BASE DE DATOS
        
        # Extraemos la contraseña (que está limpia en la sesión)
        password_limpia = datos_registro.pop('password') 
        
        # Creamos la instancia del usuario con los datos de la sesión
        usuario = User(**datos_registro) 
        usuario.set_password(password_limpia) # Hasheamos la contraseña
        
        # 🚩 Mantenemos la lógica de seguridad:
        usuario.is_active = False  # NO activado (espera activación manual del administrador)
        
        # Si tienes el campo email_verified, aquí lo marcas como True
        # usuario.email_verified = True 
        
        usuario.save()
        
        # Limpiamos los datos sensibles de la sesión
        del request.session['registro_data'] 
        
        messages.success(request, '🎉 ¡Correo verificado correctamente! Tu cuenta ha sido creada y está pendiente de activación por el administrador.')
        return redirect('login') 
    
    except Exception as e:
        print(f"Error en verificación de email: {e}")
        messages.error(request, 'Error en el proceso de verificación. Intenta registrarte de nuevo.')
        return redirect('registro')
