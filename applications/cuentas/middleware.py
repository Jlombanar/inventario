from django.urls import reverse, NoReverseMatch


class ForzarCambioPasswordMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):

        # 🚫 NO afectar admin ni allauth ni login
        if (
            request.path.startswith('/admin/') or
            request.path.startswith('/accounts/') or
            request.path.startswith('/login/')
        ):
            return self.get_response(request)

        if request.user.is_authenticated:
            if request.user.rol == 'vendedor' and request.user.debe_cambiar_password:

                try:
                    cambiar_password_url = reverse('cambiar_password')
                    logout_url = reverse('logout')
                except NoReverseMatch:
                    return self.get_response(request)

                if request.path not in [cambiar_password_url, logout_url]:
                    request.session['mostrar_alerta_password'] = True

        return self.get_response(request)
