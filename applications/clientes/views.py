from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from applications.cuentas.decorators import admin_required
from django.db.models import Q
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
import json
import re
from .models import Cliente
from .forms import ClienteForm
from applications.cuentas.models import Usuario
from django.contrib import messages
from django.utils import timezone
from .models import PlantillaSMS, CampanaSMS, SMSLog
from .utils import enviar_sms_masivo


@login_required
@require_POST
def crear_cliente_ajax(request):
    try:
        data = json.loads(request.body)
        nombre = data.get('nombre', '').strip()
        telefono = data.get('telefono', '').strip()
        documento = data.get('documento', '').strip()

        # ==================== VALIDACIONES ====================
        
        # 1. VALIDAR NOMBRE
        if not nombre:
            return JsonResponse({'error': 'El nombre es requerido.'}, status=400)
        
        # Solo letras y espacios
        if not re.match(r'^[a-zA-ZáéíóúÁÉÍÓÚñÑ\s]+$', nombre):
            return JsonResponse({'error': 'El nombre solo puede contener letras y espacios.'}, status=400)
        
        # Mínimo 2 palabras
        palabras = nombre.split()
        if len(palabras) < 2:
            return JsonResponse({'error': 'Debe ingresar al menos nombre y apellido.'}, status=400)
        
        # No letras repetidas más de 3 veces
        if re.search(r'(.)\1{3,}', nombre):
            return JsonResponse({'error': 'El nombre contiene letras repetidas de forma no válida.'}, status=400)
        
        # Palabras muy cortas
        palabras_cortas = [p for p in palabras if len(p) <= 2]
        if palabras_cortas and len(palabras) < 3:
            return JsonResponse({'error': 'Ingrese el nombre completo (nombre y apellidos).'}, status=400)

        # 2. VALIDAR TELÉFONO (MODIFICADO PARA ACEPTAR +57)
        if telefono:
            # Limpiar el teléfono (quitar espacios, guiones, paréntesis)
            telefono_limpio = telefono.replace(' ', '').replace('-', '').replace('(', '').replace(')', '')
            
            # Aceptar formato con +57 (13 caracteres) o sin +57 (10 dígitos)
            if telefono_limpio.startswith('+57'):
                # Formato: +573001234567 (debe tener 13 caracteres)
                if len(telefono_limpio) != 13 or not telefono_limpio[1:].isdigit():
                    return JsonResponse({'error': 'El teléfono con +57 debe tener 13 caracteres (+57 + 10 dígitos).'}, status=400)
            elif telefono_limpio.startswith('57') and len(telefono_limpio) == 12:
                # Formato: 573001234567 (12 caracteres sin el +)
                if not telefono_limpio.isdigit():
                    return JsonResponse({'error': 'El teléfono solo puede contener números.'}, status=400)
                # Agregar el + al inicio
                telefono_limpio = f'+{telefono_limpio}'
            elif len(telefono_limpio) == 10:
                # Formato: 3001234567 (10 dígitos sin código de país)
                if not telefono_limpio.isdigit():
                    return JsonResponse({'error': 'El teléfono solo puede contener números.'}, status=400)
                # Agregar +57 al inicio
                telefono_limpio = f'+57{telefono_limpio}'
            else:
                return JsonResponse({'error': 'El teléfono debe tener 10 dígitos o formato +573001234567.'}, status=400)
            
            # Cliente duplicado por teléfono
            if Cliente.objects.filter(telefono=telefono_limpio, activo=True).exists():
                return JsonResponse({'error': 'Ya existe un cliente con este teléfono.'}, status=400)
            
            # Guardar el teléfono ya formateado
            telefono = telefono_limpio

        # 3. VALIDAR DOCUMENTO
        if documento:
            # Solo números
            if not re.match(r'^\d+$', documento):
                return JsonResponse({'error': 'El documento solo puede contener números.'}, status=400)
            
            # Longitud válida
            if len(documento) < 6 or len(documento) > 11:
                return JsonResponse({'error': 'El documento debe tener entre 6 y 11 dígitos.'}, status=400)
            
            # Cliente duplicado por documento
            if Cliente.objects.filter(documento=documento, activo=True).exists():
                return JsonResponse({'error': 'Ya existe un cliente con este documento.'}, status=400)

        # ==================== CREAR CLIENTE ====================
        cliente = Cliente.objects.create(
            nombre=nombre,
            telefono=telefono if telefono else None,
            documento=documento if documento else None,
            usuario=request.user
        )

        return JsonResponse({
            'id': cliente.id,
            'nombre': cliente.nombre
        })

    except json.JSONDecodeError:
        return JsonResponse({'error': 'Datos JSON inválidos.'}, status=400)
    except Exception as e:
        return JsonResponse({'error': f'Error al crear cliente: {str(e)}'}, status=500)


@login_required
def cliente_list(request):
    """Muestra clientes según el rol, aplicando paginación."""
    
    # 1. Base del QuerySet (Filtrado por Rol)
    if hasattr(request.user, 'rol') and request.user.rol == 'admin':
        usuarios_relacionados = Usuario.objects.filter(
            Q(id=request.user.id) | Q(creado_por=request.user)
        )
        clientes_list = Cliente.objects.filter(activo=True, usuario__in=usuarios_relacionados)
    else:
        clientes_list = Cliente.objects.filter(activo=True, usuario=request.user)

    # 2. Capturar parámetros de la URL (orden)
    # Aseguramos que 'orden' siempre sea un valor válido. Si viene vacío, usamos 'nombre'.
    orden = request.GET.get('orden')
    if not orden or orden == '':  # Si no hay orden o es vacío
        orden = 'nombre'  # Usar 'nombre' como valor por defecto

    # 3. Aplicar ORDENAMIENTO
    clientes_list = clientes_list.order_by(orden)

    # 4. Aplicar PAGINACIÓN al QuerySet resultante
    paginator = Paginator(clientes_list, 7)  # 7 clientes por página
    page_number = request.GET.get('page')

    try:
        clientes = paginator.page(page_number)
    except PageNotAnInteger:
        clientes = paginator.page(1)
    except EmptyPage:
        clientes = paginator.page(paginator.num_pages)

    # 5. Renderizar
    return render(request, 'clientes/lista.html', {
        'clientes': clientes,
        'orden_actual': orden,  # Envía el orden actual al template
    })


@login_required
def cliente_create(request):
    if request.method == 'POST':
        form = ClienteForm(request.POST)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.usuario = request.user
            obj.save()
            messages.success(request, "✅ Cliente agregado correctamente.")
            return redirect('clientes:lista')
    else:
        form = ClienteForm()

    return render(request, 'clientes/form.html', {'form': form})


@login_required
def cliente_update(request, pk):
    # Asegurar que el usuario puede editar este cliente
    if hasattr(request.user, 'rol') and request.user.rol == 'admin':
        usuarios_relacionados = Usuario.objects.filter(
            Q(id=request.user.id) | Q(creado_por=request.user)
        )
        cliente = get_object_or_404(Cliente, pk=pk, usuario__in=usuarios_relacionados)
    else:
        cliente = get_object_or_404(Cliente, pk=pk, usuario=request.user)

    if request.method == 'POST':
        form = ClienteForm(request.POST, instance=cliente)
        if form.is_valid():
            form.save()
            messages.success(request, "✏️ Cliente actualizado correctamente.")
            return redirect('clientes:lista')
    else:
        form = ClienteForm(instance=cliente)

    return render(request, 'clientes/form.html', {'form': form})


@login_required
def cliente_delete(request, pk):
    # Asegurar que el usuario puede eliminar este cliente
    if hasattr(request.user, 'rol') and request.user.rol == 'admin':
        usuarios_relacionados = Usuario.objects.filter(
            Q(id=request.user.id) | Q(creado_por=request.user)
        )
        cliente = get_object_or_404(Cliente, pk=pk, usuario__in=usuarios_relacionados)
    else:
        cliente = get_object_or_404(Cliente, pk=pk, usuario=request.user)

    if request.method == 'POST':
        cliente.activo = False  # borrado lógico
        cliente.save()
        messages.success(request, f'🗑️ Cliente {cliente.nombre} eliminado correctamente.')
        return redirect('clientes:lista')
    
    return render(request, 'clientes/confirmar_eliminar.html', {'cliente': cliente})

@login_required
def obtener_plantillas_sms(request):
    """Devuelve las plantillas de SMS en formato JSON"""
    if hasattr(request.user, 'rol') and request.user.rol == 'admin':
        plantillas = PlantillaSMS.objects.filter(activo=True)
    else:
        plantillas = PlantillaSMS.objects.filter(activo=True, usuario=request.user)
    
    data = [
        {
            'id': p.id,
            'nombre': p.nombre,
            'mensaje': p.mensaje
        }
        for p in plantillas
    ]
    
    return JsonResponse({'plantillas': data})


@login_required
@require_POST
def enviar_sms_clientes(request):
    """Envía SMS a los clientes seleccionados"""
    try:
        data = json.loads(request.body)
        cliente_ids = data.get('clientes', [])
        mensaje = data.get('mensaje', '').strip()
        nombre_campana = data.get('nombre_campana', f'Campaña {timezone.now().strftime("%Y-%m-%d %H:%M")}')
        
        # Validaciones
        if not cliente_ids:
            return JsonResponse({'error': 'Debes seleccionar al menos un cliente'}, status=400)
        
        if not mensaje:
            return JsonResponse({'error': 'El mensaje no puede estar vacío'}, status=400)
        
        # Obtener clientes según permisos del usuario
        if hasattr(request.user, 'rol') and request.user.rol == 'admin':
            from applications.cuentas.models import Usuario
            usuarios_relacionados = Usuario.objects.filter(
                Q(id=request.user.id) | Q(creado_por=request.user)
            )
            clientes = Cliente.objects.filter(
                id__in=cliente_ids,
                activo=True,
                usuario__in=usuarios_relacionados
            )
        else:
            clientes = Cliente.objects.filter(
                id__in=cliente_ids,
                activo=True,
                usuario=request.user
            )
        
        # Filtrar solo clientes con teléfono
        clientes_con_telefono = [c for c in clientes if c.telefono]
        
        if not clientes_con_telefono:
            return JsonResponse({'error': 'Ningún cliente seleccionado tiene teléfono'}, status=400)
        
        # Crear campaña
        campana = CampanaSMS.objects.create(
            nombre=nombre_campana,
            mensaje=mensaje,
            total_clientes=len(clientes_con_telefono),
            estado='procesando',
            usuario=request.user
        )
        
        # Enviar SMS
        resultados = enviar_sms_masivo(clientes_con_telefono, mensaje, campana)
        
        # Actualizar campaña
        campana.enviados_exitosos = resultados['exitosos']
        campana.enviados_fallidos = resultados['fallidos']
        campana.estado = 'completado'
        campana.completado = timezone.now()
        campana.save()
        
        return JsonResponse({
            'success': True,
            'total': len(clientes_con_telefono),
            'exitosos': resultados['exitosos'],
            'fallidos': resultados['fallidos'],
            'campana_id': campana.id
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Datos JSON inválidos'}, status=400)
    except Exception as e:
        return JsonResponse({'error': f'Error al enviar SMS: {str(e)}'}, status=500)