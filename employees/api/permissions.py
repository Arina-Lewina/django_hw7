"""Права доступа API приложения employees."""

from rest_framework.permissions import BasePermission


class EmployeePermission(BasePermission):
    """Права в духе ролевой модели из тестового задания.

    Посетитель (в том числе анонимный) — чтение списка и карточки.
    Смотритель — перемещение сотрудников между столами (действие move).
    Администратор (is_staff) — добавление, изменение, удаление,
    а также перемещение сотрудников между столами.
    """

    MANAGE_ACTIONS = ("create", "update", "partial_update", "destroy")

    def has_permission(self, request, view):
        """Проверяет права на уровне запроса и действия."""
        user = request.user
        if view.action in ("list", "retrieve"):
            return True
        if not user.is_authenticated:
            return False
        if view.action == "move":
            return user.is_staff or user.has_perm("employees.move_employee")
        if view.action in self.MANAGE_ACTIONS:
            return user.is_staff
        return False

    def has_object_permission(self, request, view, obj):
        """Проверяет права на уровне конкретного сотрудника."""
        user = request.user
        if view.action == "move":
            return user.is_staff or user.has_perm("employees.move_employee")
        if view.action in self.MANAGE_ACTIONS:
            return user.is_staff
        return True
