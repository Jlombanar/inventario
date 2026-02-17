from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django import forms
from .models import Proveedor
from applications.cuentas.decorators import admin_required
from .forms import ProveedorForm
from django.db import IntegrityError


# ---------- VISTAS CRUD ----------
@login_required
@admin_required
def lista_proveedores(request):
    """Muestra solo los proveedores del usuario actual."""
    proveedores = Proveedor.objects.filter(usuario=request.user).order_by('nombre')
    return render(request, 'lista_proveedores.html', {'proveedores': proveedores})


@login_required
def crear_proveedor(request):
    """Permite crear un nuevo proveedor asociado al usuario logueado."""
    if request.method == 'POST':
        # 1. PASAR EL USUARIO AL FORMULARIO
        form = ProveedorForm(request.POST, user=request.user) 
        if form.is_valid():
            try:
                proveedor = form.save(commit=False)
                proveedor.usuario = request.user
                proveedor.save()
                messages.success(request, "✅ Proveedor agregado correctamente.")
                return redirect('lista_proveedores')
            
            except IntegrityError:
                # 2. MANEJO DE ERROR DE INTEGRIDAD (Ejem: Correo Único)
                # Este error ocurre cuando intentas duplicar un campo con unique=True (como 'correo')
                messages.error(request, "❌ Error: El correo electrónico ya está registrado en el sistema. Asegúrate de que sea único.")
                # El formulario conserva los datos POST, por lo que se vuelve a renderizar con los datos ingresados
                
            except Exception as e:
                # Manejo genérico de otros errores inesperados
                messages.error(request, f"❌ Ocurrió un error inesperado: {e}")
                
        else:
            # 3. MANEJO DE ERRORES DE VALIDACIÓN DEL FORMULARIO
            # Si is_valid() es False (ej: campos vacíos, longitud, validación clean personalizada)
            messages.error(request, "⚠️ Por favor, revisa los datos ingresados. Hay errores en el formulario.")
            
    else:
        # En el GET, también pasamos el usuario, aunque no es estrictamente necesario para el GET
        form = ProveedorForm(user=request.user) 
        
    return render(request, 'form_proveedor.html', {'form': form})


@login_required
def editar_proveedor(request, id):
    """Permite editar un proveedor existente del usuario."""
    proveedor = get_object_or_404(Proveedor, id=id, usuario=request.user)
    if request.method == 'POST':
        # 1. PASAR EL USUARIO Y LA INSTANCIA AL FORMULARIO
        form = ProveedorForm(request.POST, instance=proveedor, user=request.user) 
        if form.is_valid():
            try:
                form.save()
                messages.success(request, "✏️ Proveedor actualizado correctamente.")
                return redirect('lista_proveedores')

            except IntegrityError:
                 # 2. MANEJO DE ERROR DE INTEGRIDAD (Ejem: Correo Único)
                messages.error(request, "❌ Error: El correo electrónico ya está registrado en el sistema. Asegúrate de que sea único.")
                
            except Exception as e:
                messages.error(request, f"❌ Ocurrió un error inesperado: {e}")
        else:
            # MANEJO DE ERRORES DE VALIDACIÓN
             messages.error(request, "⚠️ Por favor, revisa los datos ingresados. Hay errores en el formulario.")
    else:
        # En el GET, pasamos la instancia y el usuario
        form = ProveedorForm(instance=proveedor, user=request.user)
        
    return render(request, 'form_proveedor.html', {'form': form, 'proveedor': proveedor})


@login_required
def eliminar_proveedor(request, id):
    """Confirma y elimina un proveedor del usuario actual."""
    proveedor = get_object_or_404(Proveedor, id=id, usuario=request.user)
    if request.method == 'POST':
        proveedor.delete()
        messages.success(request, "🗑️ Proveedor eliminado correctamente.")
        return redirect('lista_proveedores')
    return render(request, 'eliminar_proveedor.html', {'proveedor': proveedor})
