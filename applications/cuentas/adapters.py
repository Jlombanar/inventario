from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from allauth.exceptions import ImmediateHttpResponse
from django.shortcuts import redirect
from django.contrib import messages
from django.contrib.auth import get_user_model, login as django_login


class CustomSocialAccountAdapter(DefaultSocialAccountAdapter):

    def pre_social_login(self, request, sociallogin):
        user = sociallogin.user

        # Si ya está autenticado, no hacemos nada
        if request.user.is_authenticated:
            return

        email = user.email

        if not email:
            messages.error(request, "Google no proporcionó un correo válido.")
            raise ImmediateHttpResponse(redirect("login"))

        User = get_user_model()

        try:
            existing_user = User.objects.get(email=email)
        except User.DoesNotExist:
            existing_user = None

        # ================================
        # LOGIN CON GOOGLE
        # ================================
        if existing_user:
            print(f"🔍 1. Usuario encontrado: {existing_user.email}")
            
            # 🔥 CRÍTICO: Refrescar desde DB para obtener is_active actualizado
            existing_user.refresh_from_db()
            print(f"🔍 2. is_active después de refresh: {existing_user.is_active}")

            # 🚫 Bloquear inactivos
            if not existing_user.is_active:
                print("❌ 3. Usuario INACTIVO - bloqueando")
                messages.error(
                    request,
                    "Tu cuenta está inactiva. Espera la activación del administrador."
                )
                # Limpiar sesión vieja
                if request.session.session_key:
                    request.session.flush()
                raise ImmediateHttpResponse(redirect("login"))

            print("✅ 3. Usuario ACTIVO - procediendo con login")
            
            # 🔥 Conectar el SocialAccount ANTES de hacer login
            sociallogin.connect(request, existing_user)
            print("✅ 4. SocialAccount conectado")

            # 🔥 Usar Django login directo (más confiable que perform_login)
            django_login(
                request,
                existing_user,
                backend='django.contrib.auth.backends.ModelBackend'
            )
            print(f"✅ 5. django_login ejecutado. Autenticado: {request.user.is_authenticated}")
            print(f"✅ 6. Usuario en request: {request.user.username if request.user.is_authenticated else 'No autenticado'}")

            messages.success(request, f'Bienvenido {existing_user.username}')
            
            print("✅ 7. Lanzando redirect a dashboard")
            raise ImmediateHttpResponse(redirect("dashboard"))

        # ================================
        # REGISTRO CON GOOGLE
        # ================================
        # Si no existe, dejamos que allauth siga
        return

    def save_user(self, request, sociallogin, form=None):
        user = sociallogin.user

        if not user.username:
            user.username = user.email.split("@")[0]

        if not getattr(user, 'rol', None):
            user.rol = "admin"

        # 👇 sigue siendo inactivo
        user.is_active = False
        user.save()
        
        # 🔥 CRÍTICO: Guardar el SocialAccount ANTES del redirect
        # Sin esto, allauth no reconoce que el usuario ya tiene cuenta de Google
        sociallogin.save(request)

        messages.success(
            request,
            "Cuenta creada exitosamente. Espera la activación del administrador."
        )

        raise ImmediateHttpResponse(redirect("login"))
    
    def authentication_error(self, request, provider_id, error=None, 
                            exception=None, extra_context=None):
        """
        Se ejecuta cuando el usuario cancela el OAuth
        """
        messages.warning(
            request, 
            'Has cancelado el inicio de sesión con Google. Para acceder a tu cuenta, '
            'debes hacer clic en "Continuar" cuando Google te solicite permisos.'
        )
        return redirect('/login/')