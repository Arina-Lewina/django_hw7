"""Тесты бизнес-логики: валидатор соседних столов."""

import datetime

from django.core.exceptions import ValidationError
from django.test import TestCase

from employees.models import Employee, Position
from workplaces.models import Workplace


class TestAdjacentDesksValidator(TestCase):
    """Тестировщики и разработчики не могут занимать соседние столы."""

    @classmethod
    def setUpTestData(cls):
        """Создаёт рабочие места с номерами от 1 до 12."""
        super().setUpTestData()
        for number in range(1, 13):
            Workplace.objects.create(number=number, description=f"Стол {number}")

    def _build(self, position, desk_number, last_name):
        """Возвращает несохранённого сотрудника за указанным столом."""
        return Employee(
            first_name="Тест",
            last_name=last_name,
            gender="M",
            position=position,
            hire_date=datetime.date.today(),
            workplace=Workplace.objects.get(number=desk_number),
        )

    def test_tester_next_to_backend_forbidden(self):
        """Тестировщик не может сидеть рядом с бэкенд-разработчиком."""
        backend = self._build(Position.BACKEND, 1, "Разработчик")
        backend.full_clean()
        backend.save()
        tester = self._build(Position.TESTER, 2, "Тестировщик")
        with self.assertRaises(ValidationError):
            tester.full_clean()

    def test_tester_next_to_frontend_forbidden(self):
        """Тестировщик не может сидеть рядом с фронтенд-разработчиком."""
        frontend = self._build(Position.FRONTEND, 3, "Разработчик")
        frontend.full_clean()
        frontend.save()
        tester = self._build(Position.TESTER, 2, "Тестировщик")
        with self.assertRaises(ValidationError):
            tester.full_clean()

    def test_backend_next_to_tester_forbidden(self):
        """Разработчик не может занять стол рядом с тестировщиком."""
        tester = self._build(Position.TESTER, 2, "Тестировщик")
        tester.full_clean()
        tester.save()
        backend = self._build(Position.BACKEND, 1, "Разработчик")
        with self.assertRaises(ValidationError):
            backend.full_clean()
        frontend = self._build(Position.FRONTEND, 3, "Разработчик")
        with self.assertRaises(ValidationError):
            frontend.full_clean()

    def test_designer_can_sit_next_to_tester(self):
        """Дизайнер — нейтральная должность, может сидеть рядом."""
        tester = self._build(Position.TESTER, 2, "Тестировщик")
        tester.full_clean()
        tester.save()
        designer = self._build(Position.DESIGNER, 3, "Дизайнер")
        designer.full_clean()
        designer.save()

    def test_manager_can_sit_next_to_tester(self):
        """Менеджер может сидеть рядом с тестировщиком."""
        tester = self._build(Position.TESTER, 2, "Тестировщик")
        tester.full_clean()
        tester.save()
        manager = self._build(Position.MANAGER, 1, "Менеджер")
        manager.full_clean()
        manager.save()

    def test_two_developers_can_be_neighbors(self):
        """Разработчики разных направлений могут сидеть рядом."""
        backend = self._build(Position.BACKEND, 4, "Первый")
        backend.full_clean()
        backend.save()
        frontend = self._build(Position.FRONTEND, 5, "Второй")
        frontend.full_clean()
        frontend.save()

    def test_employee_without_workplace_is_valid(self):
        """Сотрудник без рабочего места проходит валидацию."""
        employee = Employee(
            first_name="Без",
            last_name="Стола",
            gender="M",
            position=Position.BACKEND,
            hire_date=datetime.date.today(),
            workplace=None,
        )
        employee.full_clean()
        employee.save()

    def test_error_message_mentions_position(self):
        """Сообщение об ошибке объясняет причину запрета."""
        tester = self._build(Position.TESTER, 2, "Тестировщик")
        tester.full_clean()
        tester.save()
        backend = self._build(Position.BACKEND, 1, "Разработчик")
        with self.assertRaises(ValidationError) as raised:
            backend.full_clean()
        self.assertIn("Разработчик", raised.exception.messages[0])
        self.assertIn("Тестировщик", raised.exception.messages[0])
