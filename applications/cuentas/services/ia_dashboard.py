from datetime import timedelta
from django.utils import timezone
from django.db.models import Sum, F
from applications.ventas.models import Venta, DetalleVenta
from applications.productos.models import Producto
from applications.compras.models import CompraDetalle


def generar_insights_dashboard(usuarios_ids):
    """
    Motor de IA del Dashboard (optimizado y jerárquico)
    Devuelve recomendaciones, predicciones y alertas accionables
    """

    hoy = timezone.now()
    inicio_7 = hoy - timedelta(days=7)
    inicio_14 = hoy - timedelta(days=14)
    inicio_30 = hoy - timedelta(days=30)

    recomendaciones = []
    predicciones = []
    alertas = []

    # =========================
    # 📊 VENTAS (comparativa)
    # =========================

    ventas_7 = Venta.objects.filter(
        fecha_venta__gte=inicio_7,
        vendedor_id__in=usuarios_ids
    ).aggregate(total=Sum("total_venta"))["total"] or 0

    ventas_14_prev = Venta.objects.filter(
        fecha_venta__gte=inicio_14,
        fecha_venta__lt=inicio_7,
        vendedor_id__in=usuarios_ids
    ).aggregate(total=Sum("total_venta"))["total"] or 0

    if ventas_14_prev > 0:
        variacion = ((ventas_7 - ventas_14_prev) / ventas_14_prev) * 100

        if variacion < -10:
            alertas.append(
                f"📉 Las ventas cayeron un {abs(variacion):.1f}% respecto a la semana anterior."
            )
        elif variacion > 15:
            recomendaciones.append(
                f"📈 Buen desempeño: las ventas crecieron un {variacion:.1f}% esta semana."
            )

    # =========================
    # 💰 GANANCIAS (30 días)
    # =========================

    ganancia_30 = DetalleVenta.objects.filter(
        venta__fecha_venta__gte=inicio_30,
        venta__vendedor_id__in=usuarios_ids
    ).aggregate(
        ganancia=Sum(
            (F("precio_unitario_final") - F("costo_compra")) * F("cantidad")
        )
    )["ganancia"] or 0

    if ganancia_30 < 0:
        alertas.append("🚨 Estás operando con pérdidas este mes.")
    elif ganancia_30 < 100000:
        recomendaciones.append(
            "💰 Las ganancias del mes son bajas. Revisa márgenes y precios."
        )

    # =========================
    # 📦 STOCK, ROTACIÓN Y MARGEN
    # =========================

    sin_movimiento = []
    margen_bajo = []
    riesgo_quiebre = []

    # 🔧 CORRECCIÓN: Filtrar productos solo de los usuarios especificados
    productos = Producto.objects.filter(usuario_id__in=usuarios_ids)

    for producto in productos:
        ventas_30 = DetalleVenta.objects.filter(
            producto=producto,
            venta__fecha_venta__gte=inicio_30,
            venta__vendedor_id__in=usuarios_ids
        ).aggregate(total=Sum("cantidad"))["total"] or 0

        # Sin movimiento
        if ventas_30 == 0 and producto.stock > 0:
            sin_movimiento.append(producto.nombre)

        # Riesgo de quiebre
        if ventas_30 > 0:
            promedio_diario = ventas_30 / 30
            dias_restantes = producto.stock / promedio_diario if promedio_diario > 0 else 999

            if dias_restantes < 5:
                riesgo_quiebre.append(producto.nombre)

        # Margen bajo
        if producto.precio_compra and producto.precio:
            margen = ((producto.precio - producto.precio_compra) / producto.precio_compra) * 100
            if margen < 15:
                margen_bajo.append(producto.nombre)

    # =========================
    # 🧠 RECOMENDACIONES AGRUPADAS
    # =========================

    if sin_movimiento:
        recomendaciones.append(
            f"🧊 {len(sin_movimiento)} productos sin ventas en 30 días "
            f"( {', '.join(sin_movimiento[:3])}). Considera promociones."
        )

    if margen_bajo:
        recomendaciones.append(
            f"💸 {len(margen_bajo)} productos con margen bajo "
            f"( {', '.join(margen_bajo[:3])}). Evalúa subir precios."
        )

    if riesgo_quiebre:
        alertas.append(
            f"📦 Riesgo de quiebre en {len(riesgo_quiebre)} productos "
            f"( {', '.join(riesgo_quiebre[:3])})."
        )

    # =========================
    # 🚨 STOCK CRÍTICO
    # =========================
    
    sin_stock = []
    bajo_stock = []
    
    for producto in productos:
        if producto.stock == 0:
            sin_stock.append(producto.nombre)
        elif producto.stock <= 5:
            bajo_stock.append(producto.nombre)
    
    if sin_stock:
        alertas.append(
            f"❌ {len(sin_stock)} productos SIN STOCK "
            f"( {', '.join(sin_stock[:3])}). ¡Repón inventario!"
        )
    
    if bajo_stock and not sin_stock:  # Solo mostrar si no hay sin_stock
        alertas.append(
            f"⚠️ {len(bajo_stock)} productos con stock bajo (≤5 unidades) "
            f"( {', '.join(bajo_stock[:3])}). Considera hacer pedidos."
        )

    # =========================
    # 🔮 PREDICCIONES
    # =========================

    if ventas_7 > 0:
        prediccion_mes = ventas_7 * 4
        predicciones.append(
            f"🔮 Manteniendo el ritmo actual, podrías facturar "
            f"${prediccion_mes:,.0f} este mes."
        )

    if ventas_7 < ventas_14_prev:
        predicciones.append(
            "📉 Tendencia a la baja detectada. Se recomienda acción comercial inmediata."
        )

    # =========================
    # 🚨 PRODUCTOS PRÓXIMOS A VENCER
    # =========================
    
    fecha_alerta = hoy + timedelta(days=7)  # Productos que vencen en los próximos 7 días
    
    productos_por_vencer = CompraDetalle.objects.filter(
        tiene_caducidad=True,
        fecha_caducidad__isnull=False,
        fecha_caducidad__lte=fecha_alerta,
        fecha_caducidad__gte=hoy,
        compra__usuario_id__in=usuarios_ids
    ).values_list('producto__nombre', flat=True).distinct()
    
    if productos_por_vencer:
        alertas.append(
            f"⏰ {len(productos_por_vencer)} productos próximos a vencer "
            f"( {', '.join(list(productos_por_vencer)[:3])}). ¡Revísalos!"
        )
    
    # Productos ya vencidos
    productos_vencidos = CompraDetalle.objects.filter(
        tiene_caducidad=True,
        fecha_caducidad__isnull=False,
        fecha_caducidad__lt=hoy,
        compra__usuario_id__in=usuarios_ids
    ).values_list('producto__nombre', flat=True).distinct()
    
    if productos_vencidos:
        alertas.append(
            f"🚨 {len(productos_vencidos)} productos ya vencidos "
            f"( {', '.join(list(productos_vencidos)[:3])}). ¡Retíralos inmediatamente!"
        )

    # =========================
    # ✅ RESPUESTA FINAL
    # =========================

    return {
        "recomendaciones": recomendaciones[:3],
        "predicciones": predicciones[:2],
        "alertas": alertas[:4],
    }
