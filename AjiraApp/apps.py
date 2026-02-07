
    # AjiraApp/apps.py
from django.apps import AppConfig

class AjiraAppConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'AjiraApp'

    def ready(self):
        import AjiraApp.signals
