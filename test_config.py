import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'inventario.settings')
django.setup()

from applications.clientes.sms_providers import enviar_sms_sinch

print("🚀 Probando SINCH - Envío Simple\n")
print("="*60)

# ⚠️ CAMBIA ESTE NÚMERO POR EL TUYO
to_number = '+573105823105'
message = '¡Hola! Prueba desde SINCH - Sistema funcionando 🚀'

print(f"📱 Enviando a: {to_number}")
print(f"📝 Mensaje: {message}")
print()

# Enviar SMS
exito, detalle = enviar_sms_sinch(to_number, message)

print("="*60)
if exito:
    print("✅ ¡SMS ENVIADO EXITOSAMENTE!")
    print(f"📱 Batch ID: {detalle}")
    print()
    print("🎉 ¡Revisa tu teléfono!")
    print()
    print("💰 NOTA: Si no llega, puede ser por falta de crédito.")
    print("   Ve a Billing en Sinch y agrega $10 USD")
else:
    print("❌ ERROR AL ENVIAR SMS")
    print(f"Detalle: {detalle}")
    print()
    if "401" in detalle:
        print("🔑 Error de autenticación - Verifica el API Token")
    elif "402" in detalle:
        print("💰 Sin crédito - Recarga en Sinch Billing")
    else:
        print("Verifica las credenciales en .env")

print("="*60)