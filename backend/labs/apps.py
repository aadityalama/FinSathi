from django.apps import AppConfig


class LabsConfig(AppConfig):
    """Learning experiments, kept apart from real user and financial data."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "labs"
    verbose_name = "Labs (learning demos)"
