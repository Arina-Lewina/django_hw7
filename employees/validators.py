"""Валидаторы приложения employees."""

from django.core.exceptions import ValidationError


def validate_adjacent_desks(employee):
    """Запрещает тестировщикам и разработчикам соседние столы.

    Если сотрудник — тестировщик, то за соседними столами
    (номер на 1 меньше и на 1 больше) не должно быть разработчиков
    (бэкенд- и фронтенд-разработчиков). И наоборот: разработчик
    не может сидеть рядом с тестировщиком.
    """
    from .models import Employee, Position

    developer_positions = (Position.BACKEND, Position.FRONTEND)

    if not employee.workplace_id:
        return

    desk = employee.workplace.number
    if employee.position == Position.TESTER:
        neighbours = Employee.objects.filter(
            workplace__number__in=(desk - 1, desk + 1),
            position__in=developer_positions,
        ).exclude(pk=employee.pk)
        role, other = "Тестировщик", "разработчик"
    elif employee.position in developer_positions:
        neighbours = Employee.objects.filter(
            workplace__number__in=(desk - 1, desk + 1),
            position=Position.TESTER,
        ).exclude(pk=employee.pk)
        role, other = "Разработчик", "тестировщик"
    else:
        return

    for neighbour in neighbours:
        desk_number = neighbour.workplace.number
        raise ValidationError(
            f"{role} не может работать за соседним со столом №{desk} "
            f"местом: за столом №{desk_number} уже сидит {other} "
            f"{neighbour.last_name} {neighbour.first_name}."
        )
