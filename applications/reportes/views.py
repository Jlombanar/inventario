import locale

# 🔹 Configurar idioma español para fechas
try:
    locale.setlocale(locale.LC_TIME, 'es_ES.UTF-8')
except locale.Error:
    # 🔹 Fallback para Windows
    locale.setlocale(locale.LC_TIME, 'Spanish_Spain')

from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from django.db import models
from applications.ventas.models import Venta
from applications.productos.models import Producto
from applications.cuentas.models import Usuario
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from io import BytesIO
from applications.cuentas.decorators import admin_required
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
# 🎯 NUEVAS IMPORTACIONES CLAVE para Reportes de Compras 🎯
from applications.compras.models import Compra, CompraDetalle 
from django.db.models import Sum, F, ExpressionWrapper, DecimalField, Count, Q
from django.db.models.functions import TruncMonth, ExtractMonth, TruncDate # Para agrupar por mes
from datetime import date
from django.utils.timezone import now
from calendar import month_name
from django.template.loader import render_to_string
from applications.ventas.models import DetalleVenta
from applications.compras.models import Gasto



@login_required
@admin_required
def dashboard_reportes(request):
    return render(request, "reportes.html")


@login_required
def reporte_ventas(request):
    year = now().year
    objetivo_mensual = 100  # 🎯 meta mensual
    usuario = request.user

    # 🔐 FILTRO CORRECTO POR USUARIO LOGUEADO
    if usuario.rol == 'admin':
        ventas_qs = Venta.objects.filter(
            Q(usuario=usuario) | Q(vendedor__creado_por=usuario),
            fecha_venta__year=year
        )
    else:
        ventas_qs = Venta.objects.filter(
            vendedor=usuario,
            fecha_venta__year=year
        )

    # ✅ AGRUPACIÓN COMPATIBLE CON SQLITE
    ventas_por_mes = (
        ventas_qs
        .annotate(mes=ExtractMonth('fecha_venta'))
        .values('mes')
        .annotate(
            total_ventas=Count('id'),
            total_dinero=Sum('total_venta')
        )
        .order_by('mes')
    )

    # 🗓 Inicializar meses vacíos (en español si ya configuraste locale)
    meses = {
        i: {
            "mes": month_name[i].capitalize(),
            "ventas": 0,
            "total": 0
        } for i in range(1, 13)
    }

    # 🧮 Rellenar con datos reales
    for v in ventas_por_mes:
        mes = v['mes']
        if mes:
            meses[mes]['ventas'] = v['total_ventas']
            meses[mes]['total'] = float(v['total_dinero'] or 0)

    # 📈 Construir reporte final
    reporte = []
    for i in range(1, 13):
        ventas_mes = meses[i]['ventas']
        cumplimiento = round((ventas_mes / objetivo_mensual) * 100) if objetivo_mensual else 0
        cumplimiento = min(cumplimiento, 100)

        reporte.append({
            "mes": meses[i]['mes'],
            "ventas": ventas_mes,
            "cumplimiento": cumplimiento
        })

    # 💰 Total general SOLO del admin logueado
    total_general = ventas_qs.aggregate(
        total=Sum('total_venta')
    )['total'] or 0

    return render(request, "reporte_ventas.html", {
        "reporte": reporte,
        "total_general": total_general,
        "objetivo": objetivo_mensual
    })
@login_required
def reporte_ventas_pdf(request):
    """
    Genera un PDF filtrado por usuario seleccionado en el modal (admin o vendedor).
    """
    usuario_id = request.GET.get("usuario_id")

    # 🔹 Si el usuario es admin
    if request.user.rol == "admin":
        if usuario_id and usuario_id != "todos":
            usuario_filtrado = get_object_or_404(Usuario, id=usuario_id)
            ventas = Venta.objects.filter(vendedor=usuario_filtrado).order_by("-fecha_venta")
            titulo_usuario = f"Usuario seleccionado: {usuario_filtrado.username}"
        else:
            # Admin + sus vendedores
            usuarios_relacionados = Usuario.objects.filter(
                models.Q(id=request.user.id) | models.Q(creado_por=request.user)
            )
            ventas = Venta.objects.filter(vendedor__in=usuarios_relacionados).order_by("-fecha_venta")
            titulo_usuario = "Todos los usuarios (Admin y Vendedores)"
    else:
        # 🔹 Si es vendedor, solo sus propias ventas
        ventas = Venta.objects.filter(vendedor=request.user).order_by("-fecha_venta")
        titulo_usuario = f"Usuario: {request.user.username}"

    # Crear PDF con reportlab
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    pdf.setTitle("Reporte de Ventas")

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(200, 750, "Reporte de Ventas")
    pdf.setFont("Helvetica", 12)
    pdf.drawString(50, 730, titulo_usuario)
    pdf.drawString(50, 715, "--------------------------------------------")

    y = 690
    total_general = 0

    for venta in ventas:
        # Asegúrate de que los campos 'cliente' y los detalles de la venta se manejen correctamente
        pdf.drawString(50, y, f"Cliente: {venta.cliente}")
        # Obtener los nombres de los productos desde los detalles relacionados
        productos_nombres = ", ".join(det.producto.nombre for det in venta.detalles.all())
        pdf.drawString(200, y, f"Productos: {productos_nombres}")
        pdf.drawString(380, y, f"Total: S/ {venta.total_venta:.2f}")
        y -= 20
        # Usar el método total() definido en el modelo Venta
        total_general += venta.total_venta

        if y < 100:
            pdf.showPage()
            pdf.setFont("Helvetica", 12)
            y = 750

    pdf.drawString(50, y - 20, "--------------------------------------------")
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(50, y - 40, f"Total General: S/ {total_general:.2f}")

    pdf.save()
    buffer.seek(0)

    response = HttpResponse(buffer, content_type="application/pdf")
    response["Content-Disposition"] = "inline; filename=reporte_ventas.pdf"
    return response


# 📦 REPORTE DE INVENTARIO HTML
@login_required
def reporte_inventario(request):
    productos = Producto.objects.filter(usuario=request.user).order_by("nombre")
    productos_bajos = productos.filter(stock__lte=5)
    
    # 1. Obtener categorías únicas para el modal
    # NOTA: Esto asume que el campo de categoría se llama 'categoria'
    # Si la categoría es un ForeignKey a otro modelo, usa 'categoria__nombre' o el campo que necesites.
    categorias_raw = productos.values_list('categoria', flat=True)
    # Normalizar y deduplicar preservando orden (ignorar None/empty)
    categorias_unicas = []
    seen = set()
    for c in categorias_raw:
        if c is None:
            continue
        key = c.strip().lower()
        if key == '':
            continue
        if key not in seen:
            seen.add(key)
            categorias_unicas.append(c.strip())

    return render(request, "reporte_inventario.html", {
        "productos": productos,
        "productos_bajos": productos_bajos,
        # Lista de categorías única, limpia y preservando capitalización original (recortada)
        "categorias_unicas": categorias_unicas
    })


# 📄 REPORTE DE INVENTARIO PDF
@login_required
def reporte_inventario_pdf(request):
    # 2. Leer el parámetro de categoría de la URL
    categoria_filtrar = request.GET.get('categoria')
    
    productos = Producto.objects.filter(usuario=request.user).order_by("nombre")
    
    # Aplicar el filtro si se selecciona una categoría específica
    if categoria_filtrar and categoria_filtrar != 'all':
        # NOTA: Ajusta 'categoria' si el campo es un ForeignKey, por ejemplo: .filter(categoria__nombre=categoria_filtrar)
        productos = productos.filter(categoria=categoria_filtrar)
        
    # Usar Platypus para un layout de tabla más robusto
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter,
                            rightMargin=40, leftMargin=40,
                            topMargin=60, bottomMargin=40)

    styles = getSampleStyleSheet()
    style_title = ParagraphStyle('title', parent=styles['Heading1'], alignment=1, fontSize=16)
    style_normal = styles['Normal']

    # Título
    title = "Reporte de Inventario"
    if categoria_filtrar and categoria_filtrar != 'all':
        title += f" (Categoría: {categoria_filtrar.capitalize()})"

    elements = []
    elements.append(Paragraph(title, style_title))
    elements.append(Spacer(1, 12))
    elements.append(Paragraph(f"Usuario: {request.user.username}", style_normal))
    elements.append(Spacer(1, 8))

    # Tabla: cabecera + filas
    data = [["Nombre", "Categoría", "Precio (S/)", "Stock", "Estado"]]
    for producto in productos:
        categoria_nombre = getattr(producto, 'categoria', 'N/A') or 'Sin categoría'
        estado = "Bajo stock" if producto.stock <= 5 else "Disponible"
        precio_text = f"S/ {producto.precio:.2f}"
        data.append([producto.nombre, categoria_nombre, precio_text, str(producto.stock), estado])

    # Definir anchos de columna aproximados (ajustables)
    col_widths = [160, 120, 80, 60, 80]
    table = Table(data, colWidths=col_widths, hAlign='LEFT')
    table_style = TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#5C6BC0')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('ALIGN', (2,1), (2,-1), 'RIGHT'),
        ('ALIGN', (3,1), (3,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.25, colors.grey),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,0), (-1,-1), 10),
        ('BOTTOMPADDING', (0,0), (-1,0), 8),
    ])
    table.setStyle(table_style)

    elements.append(table)

    doc.build(elements)
    buffer.seek(0)

    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = 'inline; filename=reporte_inventario.pdf'
    return response

# 🧾 REPORTE DE COMPRAS - TOTAL GASTADO MENSUAL
@login_required
def reporte_total_gastado_mensual(request):
    """
    Reporte: Total Gastado por Mes.
    Agrupa las compras por mes y suma el total gastado.
    """
    # Filtra por las compras del usuario actual (si aplica la misma lógica de inventario)
    compras = Compra.objects.filter(usuario=request.user) 
    
    gastos_mensuales = compras.annotate(
        # Agrupa por el mes y año de la fecha
        mes_anio=TruncMonth('fecha') 
    ).values('mes_anio').annotate(
        # Suma el total de todas las compras en ese mes
        total_gastado=Sum('total') 
    ).order_by('mes_anio')
    
    # Formatea los resultados para el template (solo mes y total)
    data = [
        {
            'mes': item['mes_anio'].strftime('%B de %Y'),
            'total': item['total_gastado']
        }
        for item in gastos_mensuales
    ]

    context = {
        'titulo': 'Total Gastado Mensual',
        'data': data
    }
    return render(request, 'gastos_mensuales.html', context)


# 🧾 REPORTE DE COMPRAS - TOTAL POR PROVEEDOR
@login_required
def reporte_total_por_proveedor(request):
    """
    Reporte: Total Comprado a Cada Proveedor.
    Agrupa las compras por proveedor y suma el total.
    """
    compras = Compra.objects.filter(usuario=request.user)

    compras_por_proveedor = compras.values(
        'proveedor__nombre' # Asume que tu FK se llama 'proveedor' y tiene un campo 'nombre'
    ).annotate(
        total_comprado=Sum('total')
    ).order_by('-total_comprado')
    
    context = {
        'titulo': 'Compras por Proveedor',
        'data': compras_por_proveedor
    }
    return render(request, 'compras_por_proveedor.html', context)


# 🧾 REPORTE DE COMPRAS - POR CATEGORÍA DE PRODUCTO
@login_required
def reporte_compras_por_categoria(request):
    """
    Reporte: Historial de Compras por Categoría.
    Agrupa los detalles de compra por categoría de producto y suma el costo total.
    """
    # Filtramos los detalles de compra asociados a las compras del usuario actual
    compras_del_usuario = Compra.objects.filter(usuario=request.user)
    
    detalles_por_categoria = CompraDetalle.objects.filter(
        compra__in=compras_del_usuario # Filtra detalles que pertenezcan a las compras del usuario
    ).annotate(
        # 1. Calcular el costo total del detalle: precio * cantidad
        costo_total_detalle=ExpressionWrapper(
            F('precio') * F('cantidad'),
            output_field=DecimalField()
        )
    ).values(
        'producto__categoria' 
    ).annotate(
        # 2. Sumar los costos totales por categoría
        total_gastado=Sum('costo_total_detalle'),
        # 3. Sumar las unidades compradas
        total_unidades=Sum('cantidad')
    ).order_by('-total_gastado')
    
    # Limpiar resultados si hay categorías nulas
    data = [
        item for item in detalles_por_categoria if item['producto__categoria']
    ]

    context = {
        'titulo': 'Compras por Categoría de Producto',
        'data': data
    }
    return render(request, 'compras_por_categoria.html', context)

@login_required
def submenu_compras(request):
    """
    Renderiza la plantilla del sub-menú de reportes de Compras.
    """
    return render(request, "submenu_compras.html")


# 🧾 DESCARGA PDF - TOTAL GASTADO MENSUAL
@login_required
def descargar_gastos_mensuales_pdf(request):
    """
    Genera el PDF del Reporte: Total Gastado por Mes.
    """
    compras = Compra.objects.filter(usuario=request.user) 
    
    gastos_mensuales = compras.annotate(
        mes_anio=TruncMonth('fecha') 
    ).values('mes_anio').annotate(
        total_gastado=Sum('total') 
    ).order_by('mes_anio')
    
    # ------------------
    # --- Generación PDF ---
    # ------------------
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter,
                            rightMargin=40, leftMargin=40,
                            topMargin=60, bottomMargin=40)

    styles = getSampleStyleSheet()
    style_title = ParagraphStyle('title', parent=styles['Heading1'], alignment=1, fontSize=16)
    style_normal = styles['Normal']

    elements = []
    
    # Título
    elements.append(Paragraph("Reporte: Total Gastado Mensual", style_title))
    elements.append(Spacer(1, 12))
    elements.append(Paragraph(f"Generado por: {request.user.username} | Fecha: {date.today().strftime('%d/%m/%Y')}", style_normal))
    elements.append(Spacer(1, 12))

    # Tabla: cabecera + filas
    data = [["Mes y Año", "Total Gastado (S/)"]]
    total_general = 0
    
    for item in gastos_mensuales:
        mes_anio_str = item['mes_anio'].strftime('%B de %Y')
        total = item['total_gastado']
        data.append([mes_anio_str, f"S/ {total:.2f}"])
        total_general += total

    # Definir anchos de columna aproximados
    col_widths = [200, 150]
    table = Table(data, colWidths=col_widths, hAlign='CENTER')
    table_style = TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#5C6BC0')), # Color Azul Morado
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('ALIGN', (1,1), (1,-1), 'RIGHT'), # Alineación de totales a la derecha
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,0), (-1,-1), 10),
        ('BOTTOMPADDING', (0,0), (-1,0), 8),
    ])
    table.setStyle(table_style)
    elements.append(table)
    elements.append(Spacer(1, 12))
    
    # Total General
    elements.append(Paragraph(f"TOTAL GENERAL: S/ {total_general:.2f}", 
                              ParagraphStyle('Total', parent=styles['Heading2'], alignment=2, fontSize=14)))

    doc.build(elements)
    buffer.seek(0)

    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = 'inline; filename=reporte_gastos_mensuales.pdf'
    return response


# 🧾 DESCARGA PDF - TOTAL POR PROVEEDOR
@login_required
def descargar_compras_proveedor_pdf(request):
    """
    Genera el PDF del Reporte: Total Comprado a Cada Proveedor.
    """
    compras = Compra.objects.filter(usuario=request.user)

    compras_por_proveedor = compras.values(
        'proveedor__nombre'
    ).annotate(
        total_comprado=Sum('total')
    ).order_by('-total_comprado')
    
    # ------------------
    # --- Generación PDF ---
    # ------------------
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter,
                            rightMargin=40, leftMargin=40,
                            topMargin=60, bottomMargin=40)

    styles = getSampleStyleSheet()
    style_title = ParagraphStyle('title', parent=styles['Heading1'], alignment=1, fontSize=16)
    style_normal = styles['Normal']

    elements = []
    
    # Título
    elements.append(Paragraph("Reporte: Compras Agrupadas por Proveedor", style_title))
    elements.append(Spacer(1, 12))
    elements.append(Paragraph(f"Generado por: {request.user.username} | Fecha: {date.today().strftime('%d/%m/%Y')}", style_normal))
    elements.append(Spacer(1, 12))

    # Tabla: cabecera + filas
    data = [["Proveedor", "Total Comprado (S/)"]]
    total_general = 0
    
    for item in compras_por_proveedor:
        proveedor_nombre = item['proveedor__nombre'] or 'Sin Proveedor'
        total = item['total_comprado']
        data.append([proveedor_nombre, f"S/ {total:.2f}"])
        total_general += total

    # Definir anchos de columna aproximados
    col_widths = [200, 150]
    table = Table(data, colWidths=col_widths, hAlign='CENTER')
    table_style = TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#5C6BC0')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('ALIGN', (1,1), (1,-1), 'RIGHT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,0), (-1,-1), 10),
        ('BOTTOMPADDING', (0,0), (-1,0), 8),
    ])
    table.setStyle(table_style)
    elements.append(table)
    elements.append(Spacer(1, 12))

    # Total General
    elements.append(Paragraph(f"TOTAL GENERAL: S/ {total_general:.2f}", 
                              ParagraphStyle('Total', parent=styles['Heading2'], alignment=2, fontSize=14)))
    
    doc.build(elements)
    buffer.seek(0)

    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = 'inline; filename=reporte_compras_proveedor.pdf'
    return response


# 🧾 DESCARGA PDF - POR CATEGORÍA DE PRODUCTO
@login_required
def descargar_compras_categoria_pdf(request):
    """
    Genera el PDF del Reporte: Historial de Compras por Categoría.
    """
    compras_del_usuario = Compra.objects.filter(usuario=request.user)
    
    detalles_por_categoria = CompraDetalle.objects.filter(
        compra__in=compras_del_usuario 
    ).annotate(
        costo_total_detalle=ExpressionWrapper(
            F('precio') * F('cantidad'),
            output_field=DecimalField()
        )
    ).values(
        'producto__categoria' 
    ).annotate(
        total_gastado=Sum('costo_total_detalle'),
        total_unidades=Sum('cantidad')
    ).order_by('-total_gastado')
    
    # Limpiar resultados si hay categorías nulas
    data_reporte = [
        item for item in detalles_por_categoria if item['producto__categoria']
    ]
    
    # ------------------
    # --- Generación PDF ---
    # ------------------
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter,
                            rightMargin=40, leftMargin=40,
                            topMargin=60, bottomMargin=40)

    styles = getSampleStyleSheet()
    style_title = ParagraphStyle('title', parent=styles['Heading1'], alignment=1, fontSize=16)
    style_normal = styles['Normal']

    elements = []
    
    # Título
    elements.append(Paragraph("Reporte: Inversión por Categoría de Producto", style_title))
    elements.append(Spacer(1, 12))
    elements.append(Paragraph(f"Generado por: {request.user.username} | Fecha: {date.today().strftime('%d/%m/%Y')}", style_normal))
    elements.append(Spacer(1, 12))

    # Tabla: cabecera + filas
    data = [["Categoría", "Unidades Compradas", "Total Gastado (S/)"]]
    total_general = 0
    
    for item in data_reporte:
        categoria_nombre = item['producto__categoria'] or 'Sin Categoría'
        unidades = item['total_unidades']
        total = item['total_gastado']
        data.append([categoria_nombre, str(unidades), f"S/ {total:.2f}"])
        total_general += total

    # Definir anchos de columna aproximados
    col_widths = [180, 100, 100]
    table = Table(data, colWidths=col_widths, hAlign='CENTER')
    table_style = TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#5C6BC0')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('ALIGN', (1,1), (-1,-1), 'RIGHT'), # Alinea unidades y totales
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,0), (-1,-1), 10),
        ('BOTTOMPADDING', (0,0), (-1,0), 8),
    ])
    table.setStyle(table_style)
    elements.append(table)
    elements.append(Spacer(1, 12))

    # Total General
    elements.append(Paragraph(f"TOTAL GENERAL: S/ {total_general:.2f}", 
                              ParagraphStyle('Total', parent=styles['Heading2'], alignment=2, fontSize=14)))
    
    doc.build(elements)
    buffer.seek(0)

    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = 'inline; filename=reporte_compras_categoria.pdf'
    return response

@login_required
def reporte_ganancias(request):
    inicio = request.GET.get('inicio')
    fin = request.GET.get('fin')

    # Obtener IDs del usuario y sus subordinados
    usuarios_ids = [request.user.id]
    if hasattr(request.user, 'vendedores_creados'):
        usuarios_ids.extend(list(request.user.vendedores_creados.values_list('id', flat=True)))

    queryset = DetalleVenta.objects.filter(
        venta__vendedor__id__in=usuarios_ids
    )

    if inicio and fin:
        queryset = queryset.filter(
            venta__fecha_venta__date__range=[inicio, fin]
        )

    # Cálculo de ganancias
    resumen = queryset.annotate(
        ganancia=ExpressionWrapper(
            (F('precio_unitario') - F('costo_compra')) * F('cantidad'),
            output_field=DecimalField(max_digits=12, decimal_places=2)
        )
    ).aggregate(
        total_ventas=Sum('subtotal'),
        total_costo=Sum(F('costo_compra') * F('cantidad')),
        total_ganancia=Sum('ganancia')
    )

    # Ganancias por día (para gráfica)
    ganancias_diarias = queryset.annotate(
        fecha=TruncDate('venta__fecha_venta'),
        ganancia=ExpressionWrapper(
            (F('precio_unitario') - F('costo_compra')) * F('cantidad'),
            output_field=DecimalField()
        )
    ).values('fecha').annotate(
        total=Sum('ganancia')
    ).order_by('fecha')

    return render(request, 'reportes/ganancias.html', {
        'resumen': resumen,
        'ganancias_diarias': ganancias_diarias,
        'inicio': inicio,
        'fin': fin
    })

@login_required
def reporte_ganancias_pdf(request):
    inicio = request.GET.get('inicio')
    fin = request.GET.get('fin')

    # Obtener IDs del usuario y sus subordinados
    usuarios_ids = [request.user.id]
    if hasattr(request.user, 'vendedores_creados'):
        usuarios_ids.extend(list(request.user.vendedores_creados.values_list('id', flat=True)))

    # Normalizar parámetros de fecha: ignorar valores 'None' o vacíos
    def _parse_date_param(val):
        if not val:
            return None
        if isinstance(val, str) and val.lower() == 'none':
            return None
        try:
            return date.fromisoformat(val)
        except Exception:
            try:
                from datetime import datetime
                return datetime.strptime(val, '%Y-%m-%d').date()
            except Exception:
                return None

    inicio_d = _parse_date_param(inicio)
    fin_d = _parse_date_param(fin)

    queryset = DetalleVenta.objects.filter(
        venta__vendedor__id__in=usuarios_ids
    )

    if inicio_d and fin_d:
        queryset = queryset.filter(
            venta__fecha_venta__date__range=[inicio_d, fin_d]
        )

    resumen = queryset.annotate(
        ganancia=ExpressionWrapper(
            (F('precio_unitario') - F('costo_compra')) * F('cantidad'),
            output_field=DecimalField(max_digits=12, decimal_places=2)
        )
    ).aggregate(
        total_ventas=Sum('subtotal'),
        total_costo=Sum(F('costo_compra') * F('cantidad')),
        total_ganancia=Sum('ganancia')
    )

    # Crear PDF con reportlab
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    pdf.setTitle("Reporte de Ganancias")

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(200, 750, "Reporte de Ganancias")
    pdf.setFont("Helvetica", 12)
    if inicio and fin:
        pdf.drawString(50, 730, f"Período: {inicio} a {fin}")
    else:
        pdf.drawString(50, 730, "Período: Todos los períodos")
    pdf.drawString(50, 715, "--------------------------------------------")

    y = 690
    total_ventas = resumen.get('total_ventas') or 0
    total_costo = resumen.get('total_costo') or 0
    total_ganancia = resumen.get('total_ganancia') or 0

    pdf.drawString(50, y, f"Total Ventas: S/ {total_ventas:.2f}")
    y -= 20
    pdf.drawString(50, y, f"Total Costo: S/ {total_costo:.2f}")
    y -= 20
    pdf.drawString(50, y, "--------------------------------------------")
    y -= 20
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(50, y, f"Ganancia Neta: S/ {total_ganancia:.2f}")

    pdf.save()
    buffer.seek(0)

    response = HttpResponse(buffer, content_type="application/pdf")
    response["Content-Disposition"] = "inline; filename=reporte_ganancias.pdf"
    return response

@login_required
def reporte_gastos(request):

    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')

    # Normalizar parámetros de fecha: ignorar valores 'None' o vacíos
    def _parse_date_param(val):
        if not val:
            return None
        if isinstance(val, str) and val.lower() == 'none':
            return None
        try:
            return date.fromisoformat(val)
        except Exception:
            try:
                from datetime import datetime
                return datetime.strptime(val, '%Y-%m-%d').date()
            except Exception:
                return None

    fecha_inicio_d = _parse_date_param(fecha_inicio)
    fecha_fin_d = _parse_date_param(fecha_fin)

    gastos = Gasto.objects.filter(usuario=request.user)

    if fecha_inicio_d and fecha_fin_d:
        gastos = gastos.filter(fecha__range=[fecha_inicio_d, fecha_fin_d])

    total_gastos = gastos.aggregate(
        total=Sum('monto')
    )['total'] or 0

    return render(request, 'reportes/reporte_gastos.html', {
        'gastos': gastos.order_by('-fecha'),
        'total_gastos': total_gastos,
        'fecha_inicio': fecha_inicio,
        'fecha_fin': fecha_fin
    })

@login_required
def reporte_gastos_pdf(request):
    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')

    # Normalizar parámetros de fecha (ignorar 'None'/'')
    def _parse_date_param(val):
        if not val:
            return None
        if isinstance(val, str) and val.lower() == 'none':
            return None
        try:
            return date.fromisoformat(val)
        except Exception:
            try:
                from datetime import datetime
                return datetime.strptime(val, '%Y-%m-%d').date()
            except Exception:
                return None

    fecha_inicio_d = _parse_date_param(fecha_inicio)
    fecha_fin_d = _parse_date_param(fecha_fin)

    gastos = Gasto.objects.filter(usuario=request.user)

    if fecha_inicio_d and fecha_fin_d:
        gastos = gastos.filter(fecha__range=[fecha_inicio_d, fecha_fin_d])

    total_gastos = gastos.aggregate(total=Sum('monto'))['total'] or 0

    # Crear PDF con reportlab
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    pdf.setTitle("Reporte de Gastos")

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(200, 750, "Reporte de Gastos")
    pdf.setFont("Helvetica", 12)
    if fecha_inicio and fecha_fin:
        pdf.drawString(50, 730, f"Período: {fecha_inicio} a {fecha_fin}")
    else:
        pdf.drawString(50, 730, "Período: Todos los períodos")
    pdf.drawString(50, 715, "--------------------------------------------")

    y = 690
    contador = 0
    for gasto in gastos.order_by('-fecha'):
        pdf.drawString(50, y, f"Fecha: {gasto.fecha}")
        pdf.drawString(150, y, f"Concepto: {gasto.concepto}")
        pdf.drawString(350, y, f"S/ {gasto.monto:.2f}")
        y -= 15
        contador += 1

        if y < 100:
            pdf.showPage()
            pdf.setFont("Helvetica", 12)
            y = 750
            contador = 0

    pdf.drawString(50, y - 20, "--------------------------------------------")
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(50, y - 40, f"Total Gastos: S/ {total_gastos:.2f}")

    pdf.save()
    buffer.seek(0)

    response = HttpResponse(buffer, content_type="application/pdf")
    response["Content-Disposition"] = "inline; filename=reporte_gastos.pdf"
    return response