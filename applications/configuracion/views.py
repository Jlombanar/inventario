from django.http import HttpResponse
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.graphics.shapes import Drawing 
from reportlab.graphics.barcode import code128 # Asumo code128
from reportlab.graphics.barcode import createBarcodeDrawing
from reportlab.graphics import renderPM, renderSVG
from io import BytesIO
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from reportlab.lib import colors # Necesario para TableStyle (aunque se usarÃ¡ poco)
from PIL import Image, ImageDraw, ImageFont
from applications.cuentas.decorators import admin_required


# IMPORTACIONES NECESARIAS
import io # Para manejar el buffer del PDF en memoria
from reportlab.lib.units import mm # Para usar unidades de milÃ­metros para el tamaÃ±o del cÃ³digo de barras
# FIN DE IMPORTACIONES NECESARIAS

@admin_required
@login_required
def vista_generar_codigos(request):
    """
    Muestra la interfaz para iniciar la generaciÃ³n de cÃ³digos de barras.
    """
    return render(request, "configuracion/generar_codigos.html")


@login_required
def generar_codigos_barras_pdf(request):
    # 1. Obtener la cadena de cÃ³digos del query string
    codigos_str = request.GET.get('codigo', '')
    
    # 2. Manejar el caso de que no se proporcione ningÃºn cÃ³digo
    if not codigos_str:
        return HttpResponse("No se proporcionÃ³ cÃ³digo(s) para generar.", status=400)

    # 3. Convertir la cadena separada por comas en una lista de cÃ³digos
    # .strip() elimina espacios en blanco y filter(None) elimina cadenas vacÃ­as si las hay
    codigos_a_imprimir = [c.strip() for c in codigos_str.split(',') if c.strip()]
    
    if not codigos_a_imprimir:
        return HttpResponse("CÃ³digos invÃ¡lidos o vacÃ­os despuÃ©s de la separaciÃ³n.", status=400)

    # 4. ConfiguraciÃ³n inicial de Reportlab
    buffer = io.BytesIO() # Se utiliza 'io' aquÃ­
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []
    
    styles = getSampleStyleSheet()
    
    # --- Definir Estilos ---
    
    # Estilo para el tÃ­tulo principal "Codigos Generados" (alineado a la izquierda)
    style_title = ParagraphStyle(
        name='TitleStyle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=16,
        alignment=TA_LEFT,
        spaceAfter=15, # Espacio despuÃ©s del tÃ­tulo
    )
    
    # Estilo para el cÃ³digo (el nÃºmero), centrado
    style_code = ParagraphStyle(
        name='CodeStyle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        alignment=TA_CENTER, # Alinear el texto al centro
    )

    # Definir el estilo de la tabla para centrar su contenido
    table_style = TableStyle([
        # Centra el contenido horizontalmente en ambas filas y Ãºnica columna
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        # Centra el contenido verticalmente
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), 
        # Se elimina el borde para que parezca un elemento Ãºnico
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
    ])
    
    # --- 5. AÃ±adir TÃ­tulo Principal ---
    elements.append(Paragraph("Codigos Generados:", style_title))

    # 6. Bucle para generar los elementos de CADA cÃ³digo
    for codigo in codigos_a_imprimir:
        # ValidaciÃ³n bÃ¡sica (opcional, pero recomendada)
        # Aseguramos que sea numÃ©rico y no estÃ© vacÃ­o.
        # CORRECCIÃ“N: Se elimina la restricciÃ³n de longitud (> 20) para evitar que los cÃ³digos vÃ¡lidos de 12 o mÃ¡s dÃ­gitos sean rechazados.
        if not codigo.isdigit() or len(codigo) == 0:
            # Puedes registrar un error o simplemente saltar este cÃ³digo invÃ¡lido
            continue 

        # Crear el cÃ³digo de barras (Asumiendo Code128 de reportlab)
        barcode = code128.Code128(
            codigo, 
            barHeight=15 * mm, # Se utiliza 'mm' aquÃ­
            barWidth=0.5 * mm, 
            quiet=True,
        )
        
        # Desactivar la impresiÃ³n de texto dentro del objeto barcode para usar nuestro Paragraph centrado.
        barcode.humanReadable = False
        
        # El nÃºmero de cÃ³digo usarÃ¡ el estilo centrado
        numero_parrafo = Paragraph(codigo, style_code)
        
        # 7. Agrupar el cÃ³digo de barras y el nÃºmero en una tabla para centrado robusto
        # La tabla se define como 2 filas, 1 columna: [[barcode], [numero_parrafo]]
        data = [
            [barcode], 
            [numero_parrafo]
        ]
        
        # Crear la tabla y aplicarle el estilo
        # ColWidths: Se establece un ancho grande para que la tabla use todo el espacio disponible y se centre a sÃ­ misma.
        codigo_table = Table(data, colWidths=[150*mm]) 
        codigo_table.setStyle(table_style)

        # AÃ±adir la tabla (que contiene el cÃ³digo y el nÃºmero agrupados)
        elements.append(codigo_table)
        
        # Espacio grande para separar el cÃ³digo actual del siguiente
        elements.append(Spacer(1, 15)) 

    # 8. Construir el documento y devolver la respuesta
    doc.build(elements)
    buffer.seek(0)
    
    response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = 'inline; filename="codigos_generados.pdf"'
    return response


@login_required
def generar_imagen_codigo(request):
    codigo = request.GET.get('codigo', '').strip()

    if not codigo:
        return HttpResponse("Codigo invalido", status=400)

    try:
        drawing = createBarcodeDrawing(
            "Code128",
            value=codigo,
            barHeight=15 * mm,
            barWidth=0.5 * mm,
            humanReadable=False,
        )

        # Prefer PNG, but fallback to SVG when renderPM backend is missing.
        try:
            png_data = renderPM.drawToString(drawing, fmt="PNG")
            return HttpResponse(png_data, content_type="image/png")
        except Exception:
            svg_data = renderSVG.drawToString(drawing)
            return HttpResponse(svg_data, content_type="image/svg+xml")

    except Exception as e:
        return HttpResponse(f"Error interno: {e}", status=500)
