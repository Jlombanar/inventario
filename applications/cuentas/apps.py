from django.apps import AppConfig



class CuentasConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'applications.cuentas'

    def ready(self):
        import applications.cuentas.signals  # Importar las señales