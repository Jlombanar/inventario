from django.shortcuts import redirect
from django.contrib import messages

def admin_required(view_func):
    """🔒 Permite acceso solo a administradores"""
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, 'Debes iniciar sesión para continuar.')
            return redirect('login')

        if request.user.rol == 'admin':
            return view_func(request, *args, **kwargs)
        else:
            messages.warning(request, 'Acceso restringido a administradores.')
            return redirect('ventas:lista_ventas')
    return wrapper


def vendedor_required(view_func):
    """🛒 Permite acceso solo a vendedores"""
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, 'Debes iniciar sesión para continuar.')
            return redirect('login')

        if request.user.rol == 'vendedor':
            return view_func(request, *args, **kwargs)
        else:
            messages.warning(request, 'Acceso restringido a vendedores.')
            return redirect('dashboard')
    return wrapper

def no_cache(view_func):
    """
    Decorador para agregar encabezados de control de caché a la respuesta HTTP, 
    forzando al navegador a no guardar la página.
    """
    @wraps(view_func)
    def wrapper_func(request, *args, **kwargs):
        response = view_func(request, *args, **kwargs)
        
        # Encabezados para deshabilitar la caché en la mayoría de los navegadores
        response['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0'
        response['Pragma'] = 'no-cache'
        response['Expires'] = '0'
        
        return response
    return wrapper_func



from functools import wraps