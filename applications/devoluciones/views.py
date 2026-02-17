from django.shortcuts import render
import json
from decimal import Decimal

from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.db import transaction
from django.contrib.auth.decorators import login_required
from django.utils.timezone import now

from .models import Devolucion, DetalleDevolucion
from .forms import DevolucionForm
from applications.ventas.models import Venta, DetalleVenta
from applications.productos.models import Producto
from applications.clientes.models import Cliente
from applications.cuentas.models import Usuario
from django.db import models

# Create your views here.

@login_required
def lista_devoluciones(request):
    # Mostrar solo las devoluciones del alcance del usuario
    if hasattr(request.user, 'rol') and request.user.rol == 'admin':
        usuarios_relacionados = Usuario.objects.filter(
            models.Q(id=request.user.id) | models.Q(creado_por=request.user)
        )
        devoluciones = Devolucion.objects.select_related(
            'venta', 'cliente', 'usuario'
        ).filter(usuario__in=usuarios_relacionados).order_by('-fecha')
    else:
        devoluciones = Devolucion.objects.select_related(
            'venta', 'cliente', 'usuario'
        ).filter(usuario=request.user).order_by('-fecha')

    return render(request, 'devoluciones/lista.html', {
        'devoluciones': devoluciones
    })

@login_required
@transaction.atomic
def crear_devolucion(request):

    if request.method == 'POST':
        try:
            data = json.loads(request.body.decode('utf-8'))

            venta_id = data.get('venta_id')
            items = data.get('items', [])
            motivo = data.get('motivo', '').strip()

            venta = get_object_or_404(Venta, id=venta_id)

            # 🚫 VALIDACIÓN: No permitir devoluciones duplicadas
            if Devolucion.objects.filter(venta=venta).exists():
                return JsonResponse(
                    {'error': f'❌ Ya existe una devolución registrada para la venta #{venta.id}. Solo se permite una devolución por venta.'},
                    status=400
                )

            # 🚫 VALIDACIÓN: Validar motivo
            if motivo:
                import re
                # No permitir solo números
                if re.match(r'^\d+$', motivo):
                    return JsonResponse(
                        {'error': '❌ El motivo no puede contener solo números.'},
                        status=400
                    )
                # Validar que tenga al menos un carácter alfabético
                if not re.search(r'[a-zA-ZáéíóúÁÉÍÓÚñÑ]', motivo):
                    return JsonResponse(
                        {'error': '❌ El motivo debe contener texto válido.'},
                        status=400
                    )

            # Resolver Cliente relacionado: Venta.cliente es nombre (CharField).
            if not venta.cliente:
                raise ValueError("La venta seleccionada no tiene un cliente registrado.")

            cliente_obj = Cliente.objects.filter(nombre=venta.cliente).first()
            if not cliente_obj:
                raise ValueError("No se encontró un cliente asociado a la venta (nombre).")

            # 🔐 Validar productos vendidos
            productos_vendidos = {
                d.producto_id: d
                for d in DetalleVenta.objects.filter(venta=venta)
            }

            total_devuelto = Decimal('0.00')

            # 🧾 Crear devolución
            devolucion = Devolucion.objects.create(
                venta=venta,
                cliente=cliente_obj,
                usuario=request.user,
                motivo=motivo,
                fecha=now()
            )

            for item in items:
                # Asegurarse que producto_id sea entero (el frontend puede enviar strings)
                try:
                    producto_id = int(item.get('producto_id'))
                except (TypeError, ValueError):
                    raise ValueError("Producto inválido para esta venta.")

                cantidad = int(item.get('cantidad'))

                if producto_id not in productos_vendidos:
                    raise ValueError("Producto inválido para esta venta.")

                detalle_venta = productos_vendidos[producto_id]

                if cantidad > detalle_venta.cantidad:
                    raise ValueError("Cantidad mayor a la vendida.")

                producto = Producto.objects.select_for_update().get(id=producto_id)

                subtotal = detalle_venta.precio_unitario * cantidad
                total_devuelto += subtotal

                # 📦 Detalle devolución
                DetalleDevolucion.objects.create(
                    devolucion=devolucion,
                    producto=producto,
                    cantidad=cantidad,
                    precio_unitario=detalle_venta.precio_unitario
                )

                # ➕ Reponer stock
                #producto.stock += cantidad
                #producto.save()
                
                # 🔄 Actualizar DetalleVenta: reducir cantidad o eliminar si es devolución total
                if cantidad == detalle_venta.cantidad:
                    # Devolución total del producto: eliminar el detalle
                    detalle_venta.delete()
                else:
                    # Devolución parcial: restar la cantidad y recalcular subtotal
                    detalle_venta.cantidad -= cantidad
                    # Recalcular el subtotal del detalle
                    base = Decimal(detalle_venta.precio_unitario)
                    iva_rate = Decimal('0.19')
                    monto_iva = (base * iva_rate).quantize(Decimal('0.01'))
                    precio_unitario_final = (base + monto_iva).quantize(Decimal('0.01'))
                    detalle_venta.subtotal = detalle_venta.cantidad * precio_unitario_final
                    detalle_venta.save()

            # 💰 Actualizar total de la venta (restar lo devuelto)
            devolucion.total_devuelto = total_devuelto
            devolucion.save()
            
            # ✅ Recalcular el total_venta de la Venta (resta automáticamente lo devuelto)
            venta.actualizar_total()

            # 🗑️ Si la venta quedó sin productos, eliminarla
            if not venta.detalles.exists():
                venta_id = venta.id
                venta.delete()
                mensaje_extra = f" La venta #{venta_id} fue eliminada porque no quedaron productos."
            else:
                mensaje_extra = ""

            return JsonResponse({
                'success': True,
                'redirect': '/devoluciones/',
                'message': f'Devolución creada. Monto devuelto: ${total_devuelto:,.2f}{mensaje_extra}'
            })

        except Exception as e:
            print("Error devolución:", str(e))
            return JsonResponse({'error': str(e)}, status=400)

    # 🔵 GET → Solo ventas con cliente y dentro del alcance del usuario (admin/vendedor)
    if request.user.rol == 'admin':
        usuarios_relacionados = Usuario.objects.filter(
            models.Q(id=request.user.id) | models.Q(creado_por=request.user)
        )
        ventas = Venta.objects.filter(usuario__in=usuarios_relacionados, cliente_fk__isnull=False).order_by('-fecha_venta')
    else:
        ventas = Venta.objects.filter(usuario=request.user, cliente_fk__isnull=False).order_by('-fecha_venta')

    return render(request, 'devoluciones/crear.html', {
        'ventas': ventas
    })

# devoluciones/views.py
@login_required
def detalle_devolucion(request, id):
    # Asegurar que el usuario pueda ver solo devoluciones en su alcance
    if hasattr(request.user, 'rol') and request.user.rol == 'admin':
        usuarios_relacionados = Usuario.objects.filter(
            models.Q(id=request.user.id) | models.Q(creado_por=request.user)
        )
        devolucion = get_object_or_404(Devolucion, id=id, usuario__in=usuarios_relacionados)
    else:
        devolucion = get_object_or_404(Devolucion, id=id, usuario=request.user)

    return render(request, 'devoluciones/detalle.html', {
        'devolucion': devolucion
    })

@login_required
def buscar_ventas(request):
    """Buscar ventas por nombre de cliente, teléfono o documento"""
    query = request.GET.get('q', '').strip()
    
    if not query or len(query) < 2:
        return JsonResponse({'ventas': []})
    
    # Filtrar ventas según el alcance del usuario
    if request.user.rol == 'admin':
        usuarios_relacionados = Usuario.objects.filter(
            models.Q(id=request.user.id) | models.Q(creado_por=request.user)
        )
        ventas_base = Venta.objects.filter(
            usuario__in=usuarios_relacionados, 
            cliente_fk__isnull=False
        )
    else:
        ventas_base = Venta.objects.filter(
            usuario=request.user, 
            cliente_fk__isnull=False
        )
    
    # Buscar por nombre, teléfono o documento del cliente
    ventas = ventas_base.filter(
        models.Q(cliente_fk__nombre__icontains=query) |
        models.Q(cliente_fk__telefono__icontains=query) |
        models.Q(cliente_fk__documento__icontains=query)
    ).select_related('cliente_fk').order_by('-fecha_venta')[:10]  # Limitar a 10 resultados
    
    # Serializar resultados
    resultados = []
    for venta in ventas:
        resultados.append({
            'id': venta.id,
            'cliente': venta.cliente,
            'telefono': venta.cliente_fk.telefono or 'N/A',
            'documento': venta.cliente_fk.documento or 'N/A',
            'fecha': venta.fecha_venta.strftime('%d/%m/%Y %H:%M'),
            'total': f"${venta.total_venta:,.2f}"
        })
    
    return JsonResponse({'ventas': resultados})