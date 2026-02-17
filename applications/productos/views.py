from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Producto
from .forms import ProductoForm
from applications.cuentas.decorators import admin_required
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger

@login_required
def lista_productos(request):
    """Muestra productos según el rol, aplicando filtrado y paginación."""
    
    # 1. Base del QuerySet (Filtrado por Rol)
    if request.user.rol == 'admin':
        productos_list = Producto.objects.filter(usuario=request.user)
    else:
        # Asumiendo que 'creado_por' es el administrador para usuarios no admin
        productos_list = Producto.objects.filter(usuario=request.user.creado_por)

    
   # 2. Capturar parámetros de la URL
    categoria_filtro = request.GET.get('categoria', '')
    
    # Aseguramos que 'orden' siempre sea un valor válido. Si viene vacío, usamos 'nombre'.
    orden = request.GET.get('orden')
    if not orden or orden == '': # Si no hay orden o es vacío
        orden = 'nombre' # Usar 'nombre' como valor por defecto


    # 3. Aplicar FILTRADO por Categoría (ANTES de Paginación)
    if categoria_filtro:
        # Filtra el QuerySet base si se seleccionó una categoría
        productos_list = productos_list.filter(categoria__iexact=categoria_filtro)
    
    
   # 4. Aplicar ORDENAMIENTO (Ahora 'orden' siempre tendrá un valor válido)
    productos_list = productos_list.order_by(orden)


    # 5. Aplicar PAGINACIÓN al QuerySet resultante
    paginator = Paginator(productos_list, 7) # Usando tu valor de 7 productos por página
    page_number = request.GET.get('page')

    try:
        productos = paginator.page(page_number)
    except PageNotAnInteger:
        productos = paginator.page(1)
    except EmptyPage:
        productos = paginator.page(paginator.num_pages)


    # 6. Obtener categorías SOLO de los productos visibles (misma lógica de rol)
    categorias_raw = productos_list.values_list(
        'categoria', flat=True
    ).distinct().exclude(categoria__isnull=True).exclude(categoria__exact='')

    categorias_limpias = set()
    for c in categorias_raw:
        if c:
            categorias_limpias.add(c.strip())

    categorias = sorted(categorias_limpias)



    # 7. Renderizar
    return render(request, 'productos_lista.html', {
        'productos': productos,  
        'categorias': categorias,
        'categoria_seleccionada': categoria_filtro, # 👈 CLAVE: Envía el filtro actual al template
        'orden_actual': orden,                      # Envía el orden actual al template
    })


@login_required
@admin_required
def crear_producto(request):
    """Permite a los administradores crear productos."""
    
    if request.method == 'POST':
        # 1. Instanciar el formulario con los datos POST, EL USUARIO e is_edit=False
        # Pasamos el usuario para que el método clean() del formulario lo use.
        form = ProductoForm(request.POST, user=request.user, is_edit=False) 
        
        if form.is_valid():
            producto = form.save(commit=False)
            producto.usuario = request.user
            producto.save()
            
            messages.success(request, "✅ Producto agregado correctamente.")
            return redirect('productos_lista')
            
        else:
            # 2. Manejo de Errores de Validación (incluyendo el código duplicado)
            # Iteramos sobre los errores de los campos (items) y los errores no relacionados con campos (non_field_errors)
            
            # Recorrer los errores específicos de los campos
            for field, error_list in form.errors.items():
                # Nota: El mensaje de código duplicado estará en los errores de 'codigo_de_barras'
                for error in error_list:
                    # Usamos messages.warning() para la notificación flotante de advertencia
                    messages.warning(request, f"{error}") 
            
            # También puedes recorrer los errores no relacionados con campos si existen (aunque para el código de barras es un error de campo)
            for error in form.non_field_errors():
                 messages.warning(request, f"{error}")
                 
            # ¡IMPORTANTE! Si form.is_valid() es False, DEBE renderizar de nuevo la plantilla.
            # El código continuará a la parte final del render con el formulario que contiene los errores.

    else:
        # 1. Instanciar el formulario en GET, también pasando EL USUARIO e is_edit=False
        form = ProductoForm(user=request.user, is_edit=False)
        
    # La vista renderiza la plantilla, y los mensajes se muestran aquí si existen.
    return render(request, 'producto_form.html', {
        'form': form,
        'titulo': 'Agregar Producto'
    })


@login_required
@admin_required
def editar_producto(request, id):
    """Editar un producto existente."""
    producto = get_object_or_404(Producto, id=id, usuario=request.user)
    if request.method == 'POST':
        form = ProductoForm(request.POST, instance=producto, user=request.user, is_edit=True)
        if form.is_valid():
            form.save()
            messages.success(request, "✏️ Producto actualizado correctamente.")
            return redirect('productos_lista')
    else:
        form = ProductoForm(instance=producto, user=request.user, is_edit=True)
    return render(request, 'producto_form.html', {
        'form': form,
        'titulo': 'Editar Producto'
    })


@login_required
@admin_required
def eliminar_producto(request, id):
    """Eliminar un producto con confirmación."""
    producto = get_object_or_404(Producto, id=id, usuario=request.user)
    if request.method == 'POST':
        producto.delete()
        messages.success(request, "🗑️ Producto eliminado correctamente.")
        return redirect('productos_lista')
    return render(request, 'producto_confirmar_eliminar.html', {
        'producto': producto
    })