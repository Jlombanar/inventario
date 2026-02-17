from django.shortcuts import render, redirect, get_object_or_404
from applications.cuentas.models import Usuario
from .forms import UsuarioForm
from applications.cuentas.decorators import admin_required
from django.contrib.auth.decorators import login_required
from django.contrib import messages

@login_required
@admin_required
def lista_usuarios(request):
    # 🔹 Mostrar solo los usuarios creados por el admin actual
    usuarios = Usuario.objects.filter(creado_por=request.user)
    return render(request, 'lista.html', {'usuarios': usuarios})


@login_required
@admin_required
def crear_usuario(request):
    if request.method == 'POST':
        form = UsuarioForm(request.POST)
        if form.is_valid():
            nuevo_usuario = form.save(commit=False)
            nuevo_usuario.creado_por = request.user  # 🔹 Asignar el admin que lo crea

            # Cifrar la contraseña antes de guardar
            password = form.cleaned_data.get('password')
            nuevo_usuario.set_password(password)

            nuevo_usuario.save()
            messages.success(request, "✅ Usuario creado correctamente.")
            return redirect('lista_usuarios')
    else:
        form = UsuarioForm()
    return render(request, 'formulario.html', {'form': form})

@login_required
@admin_required
def editar_usuario(request, id):
  usuario = get_object_or_404(Usuario, id=id, creado_por=request.user)
  if request.method == 'POST':
    form = UsuarioForm(request.POST, instance=usuario)
    if form.is_valid():
      # 🎯 CLAVE: Obtener la contraseña del formulario
      password = form.cleaned_data.get('password')
      
            # Guardamos la instancia antes de la contraseña para evitar que se pierdan
            # otros campos del form.save(commit=False)
      usuario_editado = form.save(commit=False)
      
      # Si se proporcionó una contraseña, la ciframos
      if password:
        usuario_editado.set_password(password)
      
      # Guardamos la instancia (con la contraseña cifrada o la anterior sin tocar)
      usuario_editado.save()
            
    messages.success(request, "✅ Usuario actualizado correctamente.")
    return redirect('lista_usuarios')
  else:
    # Al crear la instancia para edición, la contraseña no debe ser mostrada
    form = UsuarioForm(instance=usuario) 
    
  return render(request, 'formulario.html', {'form': form})

@login_required
@admin_required
def eliminar_usuario(request, id):
    usuario = get_object_or_404(Usuario, id=id, creado_por=request.user)
    if request.method == 'POST':
        usuario.delete()
        return redirect('lista_usuarios')
    return render(request, 'confirmar_eliminacion.html', {'usuario': usuario})
