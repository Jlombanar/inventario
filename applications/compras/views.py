# compras/views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from applications.cuentas.decorators import admin_required
from django.http import JsonResponse
from .models import Compra, CompraDetalle, Activo
from .forms import CompraForm, CompraDetalleFormSet
from applications.productos.models import Producto
from applications.compras.models import Gasto
from .forms import GastoForm
from decimal import Decimal
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from applications.cuentas.models import Usuario
from django.db import models
# 💡 AÑADIR LA TASA DE IVA AQUÍ (o en un settings file)
IVA_RATE = Decimal('0.19') # 💡 AHORA ES UN OBJETO DECIMAL

@admin_required
@login_required
def compras_list(request):
    """
    Lista las compras con control por usuario y paginación.
    - Admin: ve sus compras y las de sus vendedores
    - Vendedor: solo ve sus compras
    """

    # 🔹 1. FILTRO POR USUARIO (MISMA LÓGICA QUE VENTAS)
    if request.user.rol == 'admin':
        usuarios_relacionados = Usuario.objects.filter(
            models.Q(id=request.user.id) |
            models.Q(creado_por=request.user)
        )
        compras_queryset = Compra.objects.filter(
            usuario__in=usuarios_relacionados
        )
    else:
        compras_queryset = Compra.objects.filter(
            usuario=request.user
        )

    # 🔹 2. ORDENAR POR FECHA
    compras_queryset = compras_queryset.order_by('-fecha')

    # 🔹 3. PAGINACIÓN
    paginator = Paginator(compras_queryset, 7)  # 7 compras por página
    page = request.GET.get('page')

    try:
        compras = paginator.page(page)
    except PageNotAnInteger:
        compras = paginator.page(1)
    except EmptyPage:
        compras = paginator.page(paginator.num_pages)

    # 🔹 4. RENDER
    return render(request, 'compras/lista.html', {
        'compras': compras
    })


@login_required
def compras_create(request):
    
    # 💡 CORRECCIÓN CLAVE: Inicializar form y formset para el caso GET y como fallback
    form = CompraForm(user=request.user)
    formset = CompraDetalleFormSet(user=request.user) # Inicializado para el caso de GET y como default
    
    if request.method == 'POST':
        # 1. Determinar el Tipo de Compra y obtener datos comunes
        
        # El campo 'tipo' viene del formulario y debe ser 'productos' o 'activos'
        tipo_compra = request.POST.get('tipo', 'productos') 
        
        # Re-inicializar 'form' con los datos del POST
        form = CompraForm(request.POST, user=request.user)
        
        # --- Lógica para Compra de Activos ---
        if tipo_compra == 'activos':
            
            if form.is_valid():
                try:
                    # 1. Obtener campos específicos del activo
                    nombre_activo = request.POST.get('nombre_activo')
                    descripcion_activo = request.POST.get('descripcion')
                    valor_activo_str = request.POST.get('valor')
                    fecha_activo_str = request.POST.get('fecha_adquisicion')
                    
                    # 🚨 CORRECCIÓN 1: Validar si el valor es None o vacío 🚨
                    if not valor_activo_str or valor_activo_str.strip() == '':
                        messages.error(request, 'El campo Valor del activo no puede estar vacío.')
                        return render(request, 'compras/crear.html', {'form': form, 'formset': None}) 
                        
                    # Conversión y Asignación de Total
                    # 🚨 CORRECCIÓN 2: Capturar ValueError si no es un número 🚨
                    try:
                        valor_activo_sin_iva = Decimal(valor_activo_str.replace(',', '.')) 
                        # 💡 Aplicar IVA al valor del activo para el total de la Compra
                        valor_activo_con_iva = valor_activo_sin_iva * (1 + IVA_RATE)
                    except ValueError:
                        messages.error(request, 'El campo Valor debe ser un número válido.')
                        return render(request, 'compras/crear.html', {'form': form, 'formset': None}) 
                    
                    # 2. Guardar la Compra principal
                    compra = form.save(commit=False)
                    compra.usuario = request.user
                    compra.tipo = 'activos' # Asegurar que el modelo tenga el tipo correcto
                    # Guardar el total CON IVA para la compra
                    compra.total = round(valor_activo_con_iva, 2) 
                    compra.save()

                    # 3. Guardar el Detalle del Activo
                    # Importación de seguridad, idealmente arriba
                    from .models import Activo 
                    Activo.objects.create(
                        compra=compra, 
                        nombre=nombre_activo,
                        descripcion=descripcion_activo,
                        valor=valor_activo_sin_iva, # <-- Guardamos el valor SIN IVA en el modelo Activo
                        fecha_adquisicion=fecha_activo_str 
                    )
                    
                    messages.success(request, 'Compra de activo y muebles registrada correctamente.')
                    return redirect('compras:lista') 

                except Exception as e:
                    # Captura cualquier otro error de base de datos o modelo
                    messages.error(request, f'Error al guardar el activo. Detalle: {e}')
            
            # Si el formulario principal es inválido, vuelve a renderizar (sin formset)
            # form ya tiene los datos del POST y los errores. formset se deja en None.
            pass # El flujo cae al return final.

        # --- Lógica para Compra de Productos (ACTUALIZADA) ---
        else: # tipo_compra == 'productos'
            # Re-inicializar formset con datos del POST
            formset = CompraDetalleFormSet(request.POST, user=request.user) 

            if form.is_valid() and formset.is_valid():
                
                # 1️⃣ Crear la compra pero sin guardar total aún
                compra = form.save(commit=False)
                compra.usuario = request.user
                compra.tipo = 'productos' 
                compra.total = 0 
                compra.save()

                formset.instance = compra
                # Los detalles se guardan sin commit, los modificaremos antes del save final
                detalles = formset.save(commit=False) 

                # 🔥 OBTENER DATOS DE CADUCIDAD DEL FORMULARIO
                tiene_caducidad_str = request.POST.get('id_tiene_caducidad', '')
                fecha_caducidad_str = request.POST.get('id_fecha_caducidad', '')
                
                tiene_caducidad = tiene_caducidad_str == 'True'
                fecha_caducidad = None
                
                if tiene_caducidad and fecha_caducidad_str:
                    try:
                        from datetime import datetime
                        fecha_caducidad = datetime.strptime(fecha_caducidad_str, '%Y-%m-%d').date()
                    except:
                        fecha_caducidad = None

                total_general_con_iva = 0 # Nuevo acumulador

                # 2️⃣ Procesar cada detalle: stock, precios con IVA, y subtotal
                for det in detalles:
                    
                    # El precio que viene del formulario es el Precio SIN IVA (det.precio)
                    precio_sin_iva = det.precio
                    
                    # 💡 CÁLCULO 1: Precio unitario CON IVA
                    precio_con_iva = precio_sin_iva * (1 + IVA_RATE)
                    
                    # 💡 CÁLCULO 2: Subtotal CON IVA
                    subtotal_con_iva = precio_con_iva * det.cantidad
                    
                    # 💡 ASIGNACIÓN 1: Almacenar los nuevos valores en el modelo CompraDetalle
                    det.precio_con_iva = round(precio_con_iva, 2)
                    det.subtotal_con_iva = round(subtotal_con_iva, 2)
                    
                    # 🔥 ASIGNAR DATOS DE CADUCIDAD
                    det.tiene_caducidad = tiene_caducidad
                    det.fecha_caducidad = fecha_caducidad


                    producto = det.producto
                    # Actualización de stock y precio de compra (se mantiene SIN IVA)
                    producto.stock += det.cantidad
                    producto.precio_compra = det.precio_con_iva # Precio de compra ahora es con IVA
                    
                    # Actualizar el precio de venta con el precio_venta del detalle
                    if det.precio_venta:
                        producto.precio = det.precio_venta
                    
                    producto.save()
                    det.save() # Guarda el detalle modificado con los campos de IVA

                    # Sumar al total general de la Compra
                    total_general_con_iva += subtotal_con_iva

                # 3️⃣ Guardar total de compra (Total CON IVA)
                compra.total = round(total_general_con_iva, 2)
                compra.save()

                messages.success(request, 'Compra de productos registrada correctamente.')
                return redirect('compras:lista')
            
            # Si el formulario de Productos es inválido, form y formset ya contienen errores del POST
            # y el flujo caerá al return final.

    # RETORNO FINAL (Llega aquí si la solicitud fue GET o si POST falló la validación)
    return render(request, 'compras/crear.html', {
        'form': form,
        'formset': formset
    })

@login_required
def compras_detalle(request, pk):
    compra = get_object_or_404(Compra, pk=pk)
    
    # Preparar datos básicos
    data = {
        'id': compra.id,
        'proveedor': str(compra.proveedor) if compra.proveedor else 'N/A',
        'fecha': compra.fecha.strftime('%d de %B de %Y a las %H:%M'),
        'total': f"$ {compra.total:,.0f}",
        'tipo': compra.tipo,
        'items': []
    }

    if compra.tipo == 'activos':
        # Obtener detalles del activo
        try:
            activo = compra.activo_detalle 
            data['items'] = [{
                'activo': activo.nombre,
                'descripcion': activo.descripcion or 'N/A',
                'cantidad': 1,  # Los activos normalmente son 1 unidad
                'precio': f"$ {activo.valor:,.0f}"
            }]
        except Activo.DoesNotExist:
            data['items'] = []

    elif compra.tipo == 'productos': 
        # Obtener detalles de productos
        detalles = compra.detalles.all()
        data['items'] = [{
            'producto': detalle.producto.nombre,
            'cantidad': detalle.cantidad,
            'precio_unitario': f"$ {detalle.precio_con_iva:,.0f}",
            'subtotal': f"$ {detalle.subtotal_con_iva:,.0f}"
        } for detalle in detalles]

    return JsonResponse(data)

@login_required
def compras_delete(request, pk):
  compra = get_object_or_404(Compra, pk=pk)

  if request.method == "POST":
    compra.delete()
    messages.success(request, "Compra eliminada correctamente.")
    return redirect('compras:lista')

  return render(request, 'compras/eliminar_confirmacion.html', {
    'compra': compra
  })


def obtener_datos_producto(request):
  """
  Vista AJAX que devuelve solo la categoría de un producto.
  """
  producto_id = request.GET.get('producto_id')
  
  if not producto_id:
    return JsonResponse({'error': 'ID de producto no proporcionado'}, status=400)

  try:
    producto = get_object_or_404(Producto, pk=producto_id)
    
    data = {
      'categoria_nombre': producto.categoria or 'N/A',
    }
    return JsonResponse(data)
    
  except Producto.DoesNotExist:
    return JsonResponse({'error': 'Producto no encontrado'}, status=404)
  except Exception as e:
    return JsonResponse({'error': f'Error interno: {str(e)}'}, status=500)

def form_valid(self, form):
    context = self.get_context_data()
    detalles = context['detalles']

    self.object = form.save()

    if detalles.is_valid():
        detalles.instance = self.object
        detalles.save()

        # 🔥 ACTUALIZAR PRODUCTOS
        for detalle in detalles:
            producto = detalle.producto
            producto.precio = detalle.precio_venta
            producto.save()

    return super().form_valid(form)


@login_required
def lista_gastos(request):
    gastos = Gasto.objects.filter(usuario=request.user).order_by('-fecha')
    return render(request, 'compras/gastos/lista.html', {'gastos': gastos})


@login_required
def crear_gasto(request):
    if request.method == 'POST':
        form = GastoForm(request.POST)
        if form.is_valid():
            gasto = form.save(commit=False)
            gasto.usuario = request.user
            gasto.save()
            return redirect('compras:lista_gastos')
    else:
        form = GastoForm()

    return render(request, 'compras/gastos/form.html', {'form': form})


@login_required
def editar_gasto(request, pk):
    gasto = get_object_or_404(Gasto, pk=pk, usuario=request.user)

    if request.method == 'POST':
        form = GastoForm(request.POST, instance=gasto)
        if form.is_valid():
            form.save()
            return redirect('compras:lista_gastos')
    else:
        form = GastoForm(instance=gasto)

    return render(request, 'compras/gastos/form.html', {'form': form})


@login_required
def eliminar_gasto(request, pk):
    gasto = get_object_or_404(Gasto, pk=pk, usuario=request.user)

    if request.method == 'POST':
        gasto.delete()
        return redirect('compras:lista_gastos')

    return render(request, 'compras/gastos/eliminar.html', {'gasto': gasto})