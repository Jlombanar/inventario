from django.db.models import Sum, F, Count
from django.db.models.functions import Coalesce
from applications.ventas.models import DetalleVenta
from applications.compras.models import CompraDetalle
from applications.productos.models import Producto
from django.db.models import Sum, F

def ventas_por_categoria(inicio, usuarios_ids, fin=None):
    qs_base = DetalleVenta.objects
    if fin is not None:
        qs = (
            qs_base
            .filter(
                venta__fecha_venta__gte=inicio,
                venta__fecha_venta__lt=fin,
                venta__vendedor__id__in=usuarios_ids
            )
            .values(nombre=F('producto__categoria'))
            .annotate(
                total=Sum(F('cantidad') * F('precio_unitario_final'))
            )
            .order_by('-total')
        )
    else:
        qs = (
            qs_base
            .filter(
                venta__fecha_venta__gte=inicio,
                venta__vendedor__id__in=usuarios_ids
            )
            .values(nombre=F('producto__categoria'))
            .annotate(
                total=Sum(F('cantidad') * F('precio_unitario_final'))
            )
            .order_by('-total')
        )

    return {
        "labels": [x["nombre"] or "Sin categoría" for x in qs],
        "data": [float(x["total"]) for x in qs],
    }



def ingresos_por_producto(inicio, usuarios_ids, fin=None):
    qs_base = DetalleVenta.objects
    if fin is not None:
        qs = (
            qs_base
            .filter(
                venta__fecha_venta__gte=inicio,
                venta__fecha_venta__lt=fin,
                venta__vendedor__id__in=usuarios_ids
            )
            .values(nombre=F('producto__nombre'))
            .annotate(
                total=Sum(F('cantidad') * F('precio_unitario_final'))
            )
            .order_by('-total')[:5]
        )
    else:
        qs = (
            qs_base
            .filter(
                venta__fecha_venta__gte=inicio,
                venta__vendedor__id__in=usuarios_ids
            )
            .values(nombre=F('producto__nombre'))
            .annotate(
                total=Sum(F('cantidad') * F('precio_unitario_final'))
            )
            .order_by('-total')[:5]
        )

    return {
        "labels": [x["nombre"] for x in qs],
        "data": [float(x["total"]) for x in qs],
    }

def productos_por_caducidad(inicio, usuarios_ids, fin=None):
    # Contamos los detalles de compra con/sin caducidad dentro del periodo
    qs_base = CompraDetalle.objects
    if fin is not None:
        qs = (
            qs_base
            .filter(
                compra__fecha__gte=inicio,
                compra__fecha__lt=fin,
                compra__usuario__id__in=usuarios_ids
            )
            .values('tiene_caducidad')
            .annotate(total=Count('id'))
        )
    else:
        qs = (
            qs_base
            .filter(
                compra__fecha__gte=inicio,
                compra__usuario__id__in=usuarios_ids
            )
            .values('tiene_caducidad')
            .annotate(total=Count('id'))
        )

    labels = []
    data = []

    for item in qs:
        if item['tiene_caducidad']:
            labels.append('Con caducidad')
        else:
            labels.append('Sin caducidad')
        data.append(item['total'])

    return {
        "labels": labels,
        "data": data,
    }
