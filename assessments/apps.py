from django.apps import AppConfig


class AssessmentsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'assessments'

    def ready(self):
        # Register signal handlers for assessment lifecycle consistency.
        from . import signals  # noqa: F401
