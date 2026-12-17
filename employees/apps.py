from django.apps import AppConfig


class EmployeesConfig(AppConfig):
    """Настройки приложения employees."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "employees"
    verbose_name = "Сотрудники"

    def ready(self):
        """Подключает сигналы удаления медиафайлов."""
        from . import signals  # noqa: F401
