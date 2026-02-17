from django.db.models.signals import pre_save
from django.dispatch import receiver
from django.contrib.sessions.models import Session
from django.contrib.auth import get_user_model

User = get_user_model()


@receiver(pre_save, sender=User)
def limpiar_sesion_al_activar(sender, instance, **kwargs):
    if not instance.pk:
        return

    try:
        usuario_anterior = User.objects.get(pk=instance.pk)
    except User.DoesNotExist:
        return

    # 🔥 SOLO cuando pasa de False → True
    if not usuario_anterior.is_active and instance.is_active:
        for session in Session.objects.all():
            data = session.get_decoded()
            if data.get('_auth_user_id') == str(instance.id):
                session.delete()
