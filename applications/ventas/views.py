from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import models
from applications.cuentas.models import Usuario
from .models import Venta
from .forms import VentaForm, DetalleVenta
from django.urls import reverse
from applications.productos.models import Producto
from applications.cuentas.decorators import admin_required
import json
from decimal import Decimal
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods # 👈 Nuevo import
from django.db import transaction
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from applications.cuentas.decorators import no_cache
from django.utils.timezone import localtime
from django.utils.timezone import now
from django.db.models import Sum
from applications.clientes.models import Cliente
from django.http import HttpResponse
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from io import BytesIO


@login_required
@no_cache
def lista_ventas(request):
    """Muestra las ventas del admin o de sus vendedores con paginación."""
    
    if request.user.rol == 'admin':
        usuarios_relacionados = Usuario.objects.filter(
            models.Q(id=request.user.id) | 
            models.Q(creado_por=request.user)
        )
        # La lista completa de ventas antes de la paginación
        ventas_list = Venta.objects.filter(usuario__in=usuarios_relacionados).order_by('-fecha_venta')
    else:
        # Si es vendedor, solo ve sus propias ventas
        ventas_list = Venta.objects.filter(usuario=request.user).order_by('-fecha_venta')

    # 🎯 INICIO LÓGICA DE PAGINACIÓN 🎯
    
    # 1. Crear el objeto Paginator (10 ventas por página)
    paginator = Paginator(ventas_list, 7) 
    
    # 2. Obtener el número de página de la URL (GET parameter 'page')
    page = request.GET.get('page')
    
    try:
        # 3. Obtener la página solicitada
        ventas = paginator.page(page)
    except PageNotAnInteger:
        # Si la página no es un número, entregar la primera página.
        ventas = paginator.page(1)
    except EmptyPage:
        # Si la página está fuera de rango, entregar la última página.
        ventas = paginator.page(paginator.num_pages)
        
    # 🎯 FIN LÓGICA DE PAGINACIÓN 🎯
    
    # Ahora enviamos al template el objeto 'ventas' paginado (un Page object)
    return render(request, 'lista_ventas.html', {'ventas': ventas})



@login_required
@transaction.atomic  # 👈 CRÍTICO: Asegura que si algo falla, todo se revierte
def nueva_venta(request):
    admin_owner = request.user.creado_por if request.user.rol == 'vendedor' else request.user

    if request.method == 'POST':
        try:
            data = json.loads(request.body.decode('utf-8'))
            items_data = data.get('items', [])

            productos_a_vender = {}
            advertencias_stock_cero = []

            # =======================================================
            # 🔑 FASE 1: VALIDACIÓN Y BLOQUEO DE STOCK
            # =======================================================
            for item in items_data:
                producto_id = item.get('producto_id')
                cantidad = int(item.get('cantidad'))

                try:
                    producto = Producto.objects.select_for_update().get(id=producto_id)
                except Producto.DoesNotExist:
                    return JsonResponse(
                        {'error': f'El producto ID {producto_id} no existe.'},
                        status=400
                    )

                if cantidad > producto.stock:
                    return JsonResponse(
                        {'error': f"No hay suficiente stock para {producto.nombre}. Stock disponible: {producto.stock}"},
                        status=400
                    )

                productos_a_vender[producto_id] = {
                    'producto_obj': producto,
                    'cantidad': cantidad,
                    'precio': Decimal(str(item.get('precio')))
                }

            # =======================================================
            # 🔑 FASE 2: CREAR VENTA
            # =======================================================
            form = VentaForm(data['venta'])
            if not form.is_valid():
                return JsonResponse({'error': form.errors}, status=400)

            # 🔥 GUARDADO CORRECTO (CLAVE)
            venta = form.save(commit=False)
            venta.usuario = request.user
            venta.vendedor = request.user

            # 🔥 ASIGNAR CLIENTE_FK AQUÍ
            cliente_id = data['venta'].get('cliente_fk')

            # Caso 1: se envió explicitamente un cliente_fk desde el frontend
            if cliente_id:
                try:
                    venta.cliente_fk = Cliente.objects.get(id=cliente_id)
                except Cliente.DoesNotExist:
                    venta.cliente_fk = None
            else:
                # Caso 2: No se envió cliente_fk. Intentamos resolver automáticamente
                # a partir del texto `venta.cliente` si coincide exactamente con un Cliente único.
                nombre_texto = data['venta'].get('cliente') or venta.cliente
                if nombre_texto:
                    matches = Cliente.objects.filter(nombre__iexact=nombre_texto)
                    if matches.count() == 1:
                        venta.cliente_fk = matches.first()
                    else:
                        venta.cliente_fk = None
                else:
                    venta.cliente_fk = None

            # 👉 GUARDAR BANCO Y REFERENCIA (SI EXISTEN)
            venta.banco = data['venta'].get('banco')
            venta.referencia = data['venta'].get('referencia')

            venta.save()

            # =======================================================
            # 🔑 FASE 3: CREAR DETALLES
            # =======================================================
            for producto_id, p_data in productos_a_vender.items():
                producto = p_data['producto_obj']
                cantidad = p_data['cantidad']

                DetalleVenta.objects.create(
                    venta=venta,
                    producto=producto,
                    cantidad=cantidad,
                    precio_unitario=p_data['precio'],
                )

                if producto.stock - cantidad == 0:
                    advertencias_stock_cero.append(producto.nombre)

            return JsonResponse({
                'success': True,
                'venta_id': venta.id,  # 👈 CLAVE
                'redirect': reverse('ventas:lista_ventas'),
                'stock_cero_warnings': advertencias_stock_cero
            })

        except Exception as e:
            print(f"Error fatal en nueva_venta: {str(e)}")
            return JsonResponse(
                {'error': 'Ocurrió un error inesperado al procesar la venta.'},
                status=500
            )

    # =======================================================
    # 🔑 GET
    # =======================================================
    form = VentaForm()
    productos = Producto.objects.filter(usuario=admin_owner)

    # ===============================
    # 🔢 TOTAL VENDIDO HOY (USUARIO LOGUEADO)
    # ===============================
    hoy = now().date()

    total_vendido_hoy = (
        Venta.objects
        .filter(
            usuario=request.user,
            fecha_venta__date=hoy
        )
        .aggregate(total=Sum('total_venta'))
        .get('total') or Decimal('0.00')
    )

    return render(request, 'nueva_venta.html', {
        'form': form,
        'productos': productos,
        'total_vendido_hoy': total_vendido_hoy,
    })

@login_required
@admin_required
@transaction.atomic
def editar_venta(request, venta_id):

    # 1) Obtener la venta
    if request.user.rol == 'admin':
        usuarios_relacionados = Usuario.objects.filter(
            models.Q(id=request.user.id) | models.Q(creado_por=request.user)
        )
        venta = get_object_or_404(Venta, id=venta_id, usuario__in=usuarios_relacionados)
        admin_owner = request.user
    else:
        venta = get_object_or_404(Venta, id=venta_id, usuario=request.user)
        admin_owner = request.user.creado_por

    # 2) Obtener detalles actuales
    detalles_previos = list(venta.detalles.all())

    # Si es POST, procesamos JSON
    if request.method == "POST":
        data = json.loads(request.body.decode('utf-8'))

        form = VentaForm(data["venta"], instance=venta)
        if form.is_valid():

            # Reintegrar stock de los productos anteriores
            for det in detalles_previos:
                det.delete()

            # Guardar datos generales de venta
            venta = form.save()
            venta.usuario = venta.usuario  # no cambia el dueño
            venta.vendedor = venta.vendedor
            venta.save()

            # Crear nuevos detalles
            for item in data["items"]:
                try:
                    producto = Producto.objects.select_for_update().get(id=item["producto_id"])
                except Producto.DoesNotExist:
                    raise Exception(f"Producto ID {item['producto_id']} no encontrado durante la edición.")
                
                cantidad = int(item["cantidad"])
                precio = Decimal(str(item["precio"]))
                
                # Validar stock
                if cantidad > producto.stock:
                    return JsonResponse({
                        "error": f"No hay stock suficiente para {producto.nombre}"
                    }, status=400)

                # Crear el detalle
                DetalleVenta.objects.create(
                    venta=venta,
                    producto=producto,
                    cantidad=cantidad,
                    precio_unitario=precio,
                )

            return JsonResponse({"success": True})

        return JsonResponse({"error": form.errors}, status=400)

    # Si es GET, cargamos formulario
    form = VentaForm(instance=venta)
    productos = Producto.objects.filter(usuario=admin_owner)
    detalles = venta.detalles.all()

    return render(request, "editar_venta.html", {
        "form": form,
        "venta": venta,
        "productos": productos,
        "detalles": detalles
    })



@login_required
@admin_required
def eliminar_venta(request, venta_id):

    if request.user.rol == "admin":
        usuarios_relacionados = Usuario.objects.filter(
            models.Q(id=request.user.id) | models.Q(creado_por=request.user)
        )
        venta = get_object_or_404(Venta, id=venta_id, usuario__in=usuarios_relacionados)
    else:
        venta = get_object_or_404(Venta, id=venta_id, usuario=request.user)

    if request.method == "POST":

        # Reintegrar stock de cada detalle
        for det in venta.detalles.all():
            det.producto.stock += det.cantidad
            det.producto.save()

        # Eliminar venta y detalles
        venta.delete()

        messages.success(request, "🗑️ Venta eliminada correctamente y stock restaurado.")
        return redirect("ventas:lista_ventas")

    return render(request, "confirmar_eliminar_venta.html", {"venta": venta})

@login_required
def obtener_detalle_venta(request, venta_id):
    """Devuelve en JSON los detalles completos de una venta para el modal."""
    venta = get_object_or_404(Venta, id=venta_id)

    detalles = venta.detalles.all()

    data = {
        "id": venta.id,
        "cliente": venta.cliente,
        "forma_pago": venta.forma_pago,
        "fecha": localtime(venta.fecha_venta).strftime("%d/%m/%Y %H:%M"),
        "vendedor": venta.vendedor.username,
        'banco': venta.banco,
        'referencia': venta.referencia,
        "total": float(venta.total_venta),
        "items": [
            {
                "producto": det.producto.nombre,
                "cantidad": det.cantidad,
                "precio_base": float(det.precio_unitario), # Precio BASE (sin IVA)
                "monto_iva_unitario": float(det.monto_iva), # IVA por unidad
                "precio_unitario_final": float(det.precio_unitario_final), # Precio final (con IVA)
                "subtotal": float(det.subtotal)
            }
            for det in detalles
        ]
    }

    return JsonResponse(data)

def detalle_venta_json(request , venta_id):
    venta = get_object_or_404(Venta, id=venta_id)

    # 🎯 NUEVAS VARIABLES PARA EL DESGLOSE FINAL 🎯
    subtotal_base_total = 0 
    monto_iva_total = 0
    
    items_list = []
    
    for det in venta.detalles.all():
        
        # El Subtotal Base de la línea es: Precio Base * Cantidad
        subtotal_base_linea = det.precio_unitario * det.cantidad
        
        # Sumar a los totales de la venta
        subtotal_base_total += subtotal_base_linea
        monto_iva_total += det.monto_iva # Este ya es el monto total del IVA de la línea
        
        items_list.append({
            "producto": det.producto.nombre,
            "cantidad": det.cantidad,
            "precio_base": float(det.precio_unitario),
            "monto_iva_linea": float(det.monto_iva),
            "precio_unitario_final": float(det.precio_unitario_final),
            "subtotal": float(det.subtotal) 
        })
        
    data = {
        "cliente": venta.cliente,
        "forma_pago": venta.forma_pago,
        "fecha": localtime(venta.fecha_venta).strftime("%d/%m/%Y %H:%M"),
        "vendedor": venta.vendedor.username,
        'banco': venta.banco,
        'referencia': venta.referencia,
        "total": float(venta.total_venta),
        # 🎯 ENVIAR LOS NUEVOS TOTALES DESGLOSADOS 🎯
        "subtotal_base_final": float(subtotal_base_total),
        "monto_iva_final": float(monto_iva_total),
        "items": items_list
    }

    return JsonResponse(data)


# 🎯 NUEVA VISTA PARA LA LECTURA DE CÓDIGO DE BARRAS 🎯
@login_required
@require_http_methods(["POST"]) # Solo permitimos peticiones POST
def buscar_producto_por_codigo(request):
    """
    Busca un producto por su código de barras y devuelve sus datos en JSON.
    Esta vista será llamada por AJAX desde el formulario de venta.
    """
    # Obtener el código enviado desde el frontend
    try:
        data = json.loads(request.body.decode('utf-8'))
        codigo = data.get('codigo_de_barras', '').strip()
    except json.JSONDecodeError:
        # Si la petición no es JSON (como en el ejemplo de AJAX simple)
        codigo = request.POST.get('codigo_de_barras', '').strip()

    if not codigo:
        return JsonResponse({'success': False, 'error': 'No se proporcionó código de barras.'}, status=400)

    # Lógica de propiedad: El producto debe pertenecer al admin owner del usuario actual
    admin_owner = request.user.creado_por if request.user.rol == 'vendedor' else request.user
    
    try:
        # Buscar el producto por código de barras y que pertenezca al usuario/admin_owner
        producto = Producto.objects.get(
            codigo_de_barras=codigo, 
            usuario=admin_owner
        )

        # Devolver los datos del producto en JSON
        return JsonResponse({
            'success': True,
            'id': producto.id,
            'nombre': producto.nombre,
            # Convertir Decimal a string para el transporte JSON
            'precio': str(producto.precio), 
            'stock': producto.stock,
            'codigo_de_barras': producto.codigo_de_barras,
        })
    except Producto.DoesNotExist:
        return JsonResponse({
            'success': False, 
            'error': f'Producto con código "{codigo}" no encontrado o no pertenece a tu inventario.'
        }, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': f'Error interno: {str(e)}'}, status=500)


@login_required
def productos_por_venta(request, venta_id):
    try:
        venta = get_object_or_404(Venta, id=venta_id)
        
        detalles = (
            DetalleVenta.objects
            .filter(venta_id=venta_id)
            .select_related('producto')
        )

        productos = []

        for d in detalles:
            productos.append({
                'producto_id': d.producto.id,
                'producto_nombre': d.producto.nombre,
                'cantidad': d.cantidad,
                'precio_unitario': str(d.precio_unitario)
            })

        return JsonResponse({
            'detalles': productos
        })

    except Exception as e:
        return JsonResponse({
            'error': 'No se pudieron obtener los productos'
        }, status=400)


@login_required
def factura_venta_pdf(request, venta_id):
    venta = get_object_or_404(Venta, id=venta_id)
    detalles = venta.detalles.all()

    cliente_nombre = (
        venta.cliente_fk.nombre
        if venta.cliente_fk else
        venta.cliente or "Consumidor Final"
    )

    subtotal_base = sum(
        d.precio_unitario * d.cantidad for d in detalles
    )

    total_iva = sum(
        d.monto_iva * d.cantidad for d in detalles
    )

    context = {
        'venta': venta,
        'detalles': detalles,
        'cliente_nombre': cliente_nombre,
        'subtotal': subtotal_base,
        'iva': total_iva,
        'total': venta.total_venta,
    }

    return render(request, 'ventas/factura_venta_pdf.html', context)
