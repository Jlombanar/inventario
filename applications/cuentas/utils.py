# applications/cuentas/utils.py

from django.contrib.auth import get_user_model

# Obtener el modelo de usuario personalizado de forma segura
Usuario = get_user_model() 

def get_subordinate_ids(user):
    """
    Devuelve una lista de IDs del usuario actual + todos los IDs de los 
    usuarios que él creó (vendedores_creados).
    """
    
    # 1. El ID del usuario actual siempre está incluido
    user_ids = [user.id] 
    
    # 2. Obtenemos todos los usuarios creados por el usuario actual
    # Usamos el related_name='vendedores_creados'
    # 'vendedores_creados' es el nombre que definiste en tu modelo Usuario para la FK 'creado_por'
    subordinates = user.vendedores_creados.values_list('id', flat=True)
    
    # 3. Añadir los IDs de los subordinados a la lista
    user_ids.extend(list(subordinates))
    
    return user_ids