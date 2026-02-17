import time
from .sms_providers import enviar_sms_twilio


def formatear_telefono_colombia(telefono):
    """Convierte teléfono de 10 dígitos a formato internacional +57"""
    if not telefono:
        return None
    
    # Limpiar el teléfono
    telefono = str(telefono).strip().replace(' ', '').replace('-', '').replace('(', '').replace(')', '')
    
    # Si ya tiene +57, devolverlo tal cual
    if telefono.startswith('+57'):
        if len(telefono) == 13 and telefono[1:].isdigit():
            return telefono
        else:
            return None
    
    # Si empieza con 57 pero sin el +
    if telefono.startswith('57') and len(telefono) == 12 and telefono.isdigit():
        return f'+{telefono}'
    
    # Si tiene 10 dígitos, agregar +57
    if len(telefono) == 10 and telefono.isdigit():
        return f'+57{telefono}'
    
    return None


def enviar_sms_individual(cliente, mensaje):
    """
    Envía un SMS a un cliente específico usando Twilio
    Retorna: (exito: bool, detalle: str)
    """
    # Formatear teléfono
    telefono_formateado = formatear_telefono_colombia(cliente.telefono)
    
    if not telefono_formateado:
        return False, f"Teléfono inválido: {cliente.telefono}"
    
    # Personalizar mensaje
    mensaje_personalizado = mensaje.replace('{nombre}', cliente.nombre)
    
    # Enviar SMS usando Twilio
    return enviar_sms_twilio(telefono_formateado, mensaje_personalizado)


def enviar_sms_masivo(clientes, mensaje, campana, delay_ms=1000):
    """
    Envía SMS a múltiples clientes usando Twilio
    Retorna: diccionario con resultados
    """
    resultados = {
        'exitosos': 0,
        'fallidos': 0,
        'detalles': []
    }
    
    for cliente in clientes:
        exito, detalle = enviar_sms_individual(cliente, mensaje)
        
        # Crear log del SMS
        from .models import SMSLog
        SMSLog.objects.create(
            campana=campana,
            cliente=cliente,
            mensaje=mensaje.replace('{nombre}', cliente.nombre),
            estado='enviado' if exito else 'fallido',
            twilio_sid=detalle if exito else None,
            error_mensaje=None if exito else detalle
        )
        
        if exito:
            resultados['exitosos'] += 1
        else:
            resultados['fallidos'] += 1
        
        resultados['detalles'].append({
            'cliente': cliente.nombre,
            'telefono': cliente.telefono,
            'exito': exito,
            'mensaje': detalle
        })
        
        # Delay entre mensajes
        time.sleep(delay_ms / 1000)
    
    return resultados