# compras/apps.py
from django.apps import AppConfig


class ComprasConfig(AppConfig):
    name = 'applications.compras'

def ready(self):
    import applications.compras.signals

