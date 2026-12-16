from django.apps import AppConfig


class AnalysesConfig(AppConfig):
    name = 'analyses'

    def ready(self):
        from config.metriques import enregistrer

        enregistrer()
