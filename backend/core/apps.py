from django.apps import AppConfig


class CoreConfig(AppConfig):
    """Project-wide operations: health checks, backups and shared helpers.

    This app has no models. It only holds management commands and the small
    helpers they share with commands in other apps.
    """

    default_auto_field = "django.db.models.BigAutoField"
    name = "core"
    verbose_name = "Core"
