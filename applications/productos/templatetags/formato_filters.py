from django import template
import locale
import platform

# Es crucial que esta variable se llame 'register'
register = template.Library()

@register.filter
def formato_cop(valor):
    """
    Formatea un número o DecimalField a estilo colombiano (punto como miles).
    Ejemplo: 15000 -> 15.000
    """
    if valor is None or valor == '':
        return valor
        
    try:
        # 1. Convertir a float para manejar DecimalField y luego a entero para quitar decimales.
        # Si tienes decimales (ej. 1500.50), usa float(valor) sin int() y ajusta el formato.
        # Si tus modelos son DecimalField(decimal_places=0), int() está bien.
        num_entero = int(float(valor))

        # 2. Usar formato de miles nativo de Python ({:,})
        # Esto genera '15,000' para el número 15000.
        formato_con_coma = f"{num_entero:,}"
        
        # 3. Reemplazar la coma por punto (estilo COP)
        return formato_con_coma.replace(",", ".")
    
    except (ValueError, TypeError):
        # En caso de que el valor no sea un número válido, devolver el valor original
        return valor

@register.filter
def simbolo_moneda(valor, simbolo="COP"):
    """Combina el filtro de formato con el símbolo de moneda."""
    valor_formateado = formato_cop(valor)
    return f"{simbolo} {valor_formateado}"