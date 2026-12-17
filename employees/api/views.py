"""Представления API приложения employees."""

import datetime

from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from employees.api.permissions import EmployeePermission
from employees.api.serializers import (
    EmployeeDetailSerializer,
    EmployeeListSerializer,
    EmployeeWriteSerializer,
)
from employees.models import Employee
from workplaces.models import Workplace


class EmployeeViewSet(ModelViewSet):
    """CRUD сотрудников с пагинацией, фильтрацией и перемещением.

    Параметры фильтрации списка:
    - skills — названия навыков через запятую, например
      ?skills=Python,SQL: сотрудник владеет любым из перечисленных;
    - min_tenure / max_tenure — границы стажа в днях.
    """

    queryset = (
        Employee.objects.select_related("workplace")
        .prefetch_related("images", "skills", "skill_levels__skill")
        .order_by("last_name", "first_name")
    )
    permission_classes = (EmployeePermission,)

    def get_serializer_class(self):
        """Выбирает сериализатор в зависимости от действия."""
        if self.action in ("create", "update", "partial_update"):
            return EmployeeWriteSerializer
        if self.action == "retrieve":
            return EmployeeDetailSerializer
        return EmployeeListSerializer

    def get_queryset(self):
        """Применяет фильтрацию по навыкам и стажу."""
        queryset = super().get_queryset()
        params = self.request.query_params
        skills = params.get("skills")
        if skills:
            names = [name.strip() for name in skills.split(",") if name.strip()]
            if names:
                queryset = queryset.filter(skills__name__in=names).distinct()
        min_tenure = params.get("min_tenure")
        max_tenure = params.get("max_tenure")
        today = timezone.localdate()
        if min_tenure is not None:
            queryset = queryset.filter(
                hire_date__lte=self._tenure_date(min_tenure, "min_tenure", today),
            )
        if max_tenure is not None:
            queryset = queryset.filter(
                hire_date__gte=self._tenure_date(max_tenure, "max_tenure", today),
            )
        return queryset

    def _tenure_date(self, raw_days, param, today):
        """Преобразует стаж в днях в границу по дате приёма."""
        try:
            days = int(raw_days)
        except (TypeError, ValueError):
            raise serializers.ValidationError({param: ["Ожидается целое число дней."]})
        if days < 0:
            raise serializers.ValidationError(
                {param: ["Стаж не может быть отрицательным."]}
            )
        return today - datetime.timedelta(days=days)

    @action(detail=True, methods=["patch"], url_path="move")
    def move(self, request, pk=None):
        """Перемещает сотрудника за стол с указанным номером.

        Доступно смотрителю (право move_employee) и администратору.
        Валидация соседних столов выполняется на модели.
        """
        employee = self.get_object()
        try:
            desk_number = int(request.data.get("desk_number"))
        except (TypeError, ValueError):
            return Response(
                {"desk_number": ["Ожидается целое число номера стола."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            workplace = Workplace.objects.get(number=desk_number)
        except Workplace.DoesNotExist:
            return Response(
                {"desk_number": [f"Стола №{desk_number} не существует."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        employee.workplace = workplace
        try:
            employee.full_clean()
        except DjangoValidationError as error:
            return Response(
                error.message_dict,
                status=status.HTTP_400_BAD_REQUEST,
            )
        employee.save()
        serializer = EmployeeDetailSerializer(
            employee,
            context=self.get_serializer_context(),
        )
        return Response(serializer.data)
