import os
import sys
import django

# Asegurar que el directorio padre que contiene el paquete `inventario` esté en sys.path
this_file = os.path.abspath(__file__)
proj_dir = os.path.dirname(this_file)  # .../inventario/scripts
inventario_dir = os.path.dirname(proj_dir)  # .../inventario
parent_dir = os.path.dirname(inventario_dir)  # .../env (directorio que contiene 'inventario')
sys.path.insert(0, parent_dir)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'inventario.settings')
try:
    django.setup()
except Exception as e:
    print('Error al inicializar Django:', e)
    raise

from applications.ventas.models import Venta

print('Total ventas:', Venta.objects.count())
print('Ventas con cliente_fk (no nulo):', Venta.objects.filter(cliente_fk__isnull=False).count())
print('\nPrimeras 50 ventas con cliente_fk:\n')
for v in Venta.objects.filter(cliente_fk__isnull=False).order_by('-fecha_venta')[:50]:
    print({
        'id': v.id,
        'cliente_text': v.cliente,
        'cliente_fk_id': v.cliente_fk_id,
        'cliente_fk_nombre': v.cliente_fk.nombre if v.cliente_fk else None,
        'usuario_id': v.usuario_id,
        'fecha_venta': v.fecha_venta.isoformat(),
    })

print('\nListado completo (primeras 50 ventas):\n')
for v in Venta.objects.all().order_by('-fecha_venta')[:50]:
    print({'id': v.id, 'cliente_fk_id': v.cliente_fk_id, 'usuario_id': v.usuario_id})
