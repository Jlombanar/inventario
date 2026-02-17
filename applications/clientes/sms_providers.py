from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException
from django.conf import settings


def enviar_sms_twilio(to, message):
    """
    Envía SMS usando Twilio
    Returns: (success: bool, detail: str)
    """
    # Obtener configuración
    account_sid = settings.TWILIO_ACCOUNT_SID
    auth_token = settings.TWILIO_AUTH_TOKEN
    phone_number = settings.TWILIO_PHONE_NUMBER
    
    # Validar configuración
    if not account_sid or not auth_token or not phone_number:
        return False, "Twilio no está configurado. Verifica las credenciales en .env"
    
    try:
        # Crear cliente de Twilio
        client = Client(account_sid, auth_token)
        
        # Enviar SMS
        msg = client.messages.create(
            body=message,
            from_=phone_number,
            to=to
        )
        
        return True, msg.sid
        
    except TwilioRestException as e:
        return False, f"Error Twilio: {str(e)}"
    except Exception as e:
        return False, f"Error: {str(e)}"