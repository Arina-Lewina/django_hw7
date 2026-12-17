"""Тесты API сотрудников и прав доступа."""

import datetime

from django.contrib.auth.models import Group, Permission, User
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from employees.models import Employee, Position, Skill, Workplace


class ApiBase(TestCase):
    """Общая подготовка: пользователи, столы, навыки, сотрудники."""

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(
            username="admin_api",
            password="admin12345",
            is_staff=True,
        )
        cls.watchman = User.objects.create_user(
            username="watchman_api",
            password="watchman12345",
        )
        cls.watchman_group = Group.objects.create(name="Смотритель")
        permission = Permission.objects.get(
            codename="move_employee",
            content_type=ContentType.objects.get_for_model(Employee),
        )
        cls.watchman_group.permissions.add(permission)
        cls.watchman.groups.add(cls.watchman_group)

        cls.sql_skill = Skill.objects.create(name="SQL")
        cls.html_skill = Skill.objects.create(name="HTML")

        # Раскладка согласована с валидатором: тестировщик не соседствует
        # с разработчиками. Столы 2 и 5 остаются свободными.
        for number in range(1, 6):
            Workplace.objects.create(
                number=number,
                description=f"Стол {number}",
            )
        Employee.objects.create(
            first_name="Анна",
            last_name="Иванова",
            gender="F",
            position=Position.TESTER,
            hire_date=datetime.date(2024, 1, 1),
            experience_days=500,
            workplace=Workplace.objects.get(number=1),
        )
        cls.senior = Employee.objects.create(
            first_name="Пётр",
            last_name="Смирнов",
            gender="M",
            position=Position.BACKEND,
            hire_date=datetime.date(2020, 1, 1),
            experience_days=1000,
            workplace=Workplace.objects.get(number=3),
        )
        cls.senior.skill_levels.create(skill=cls.sql_skill, level=5)
        cls.newcomer = Employee.objects.create(
            first_name="Сергей",
            last_name="Богданов",
            gender="M",
            position=Position.FRONTEND,
            hire_date=datetime.date.today(),
            experience_days=10,
            workplace=Workplace.objects.get(number=4),
        )

        cls.client_api = APIClient()

    def token(self, user, password):
        """Получает JWT-токен через эндпоинт Djoser."""
        response = self.client_api.post(
            "/api/v1/auth/jwt/create/",
            {"username": user.username, "password": password},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return response.data["access"]

    def auth(self, user, password):
        """Авторизует клиента JWT-токеном пользователя."""
        token = self.token(user, password)
        self.client_api.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")


class EmployeeListTests(ApiBase):
    """К2: список сотрудников с пагинацией, доступен посетителю."""

    def test_list_available_for_anonymous(self):
        response = self.client_api.get("/api/v1/employees/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_list_paginated_by_ten(self):
        response = self.client_api.get("/api/v1/employees/")
        self.assertEqual(response.data["count"], 3)
        self.assertIn("next", response.data)
        self.assertIn("previous", response.data)
        self.assertIn("results", response.data)
        self.assertEqual(len(response.data["results"]), 3)
        self.assertIsNone(response.data["next"])


class EmployeeFilterTests(ApiBase):
    """К3: фильтрация списка по навыкам и стажу."""

    def test_filter_by_skill(self):
        response = self.client_api.get("/api/v1/employees/?skills=SQL")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["last_name"],
            "Смирнов",
        )

    def test_filter_by_unknown_skill(self):
        response = self.client_api.get("/api/v1/employees/?skills=Кузнечное-дело")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 0)

    def test_filter_by_min_tenure(self):
        response = self.client_api.get("/api/v1/employees/?min_tenure=400")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        names = {row["last_name"] for row in response.data["results"]}
        self.assertIn("Смирнов", names)
        self.assertNotIn("Богданов", names)

    def test_filter_by_max_tenure(self):
        response = self.client_api.get("/api/v1/employees/?max_tenure=500")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        names = {row["last_name"] for row in response.data["results"]}
        self.assertNotIn("Смирнов", names)
        self.assertIn("Богданов", names)

    def test_invalid_tenure_param(self):
        response = self.client_api.get("/api/v1/employees/?min_tenure=abc")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class EmployeeCrudPermissionTests(ApiBase):
    """К4 и К6: CRUD и права посетителя, смотрителя, администратора."""

    payload = {
        "first_name": "Тест",
        "last_name": "Тестов",
        "gender": "M",
        "position": "designer",
        "hire_date": "2026-01-01",
        "experience_days": 1,
        "skills": [{"skill": "HTML", "level": 3}],
    }

    def test_detail_available_for_anonymous(self):
        response = self.client_api.get("/api/v1/employees/1/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_create_by_admin(self):
        self.auth(self.admin, "admin12345")
        response = self.client_api.post(
            "/api/v1/employees/", self.payload, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("skill_levels", response.data)
        self.assertEqual(
            response.data["skill_levels"][0]["skill"]["name"],
            "HTML",
        )
        employee = Employee.objects.get(pk=response.data["id"])
        self.assertTrue(
            employee.skill_levels.filter(skill=self.html_skill, level=3).exists()
        )

    def test_create_denied_for_watchman(self):
        self.auth(self.watchman, "watchman12345")
        response = self.client_api.post(
            "/api/v1/employees/", self.payload, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_create_requires_token(self):
        response = self.client_api.post(
            "/api/v1/employees/", self.payload, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_update_by_admin(self):
        self.auth(self.admin, "admin12345")
        response = self.client_api.patch(
            "/api/v1/employees/1/",
            {"first_name": "Анна-Мария"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["first_name"], "Анна-Мария")

    def test_update_denied_for_watchman(self):
        self.auth(self.watchman, "watchman12345")
        response = self.client_api.patch(
            "/api/v1/employees/1/",
            {"first_name": "Нельзя"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_destroy_by_admin(self):
        self.auth(self.admin, "admin12345")
        response = self.client_api.delete("/api/v1/employees/1/")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Employee.objects.filter(pk=1).exists())

    def test_destroy_denied_for_watchman(self):
        self.auth(self.watchman, "watchman12345")
        response = self.client_api.delete("/api/v1/employees/1/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_destroy_denied_for_anonymous(self):
        response = self.client_api.delete("/api/v1/employees/1/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_adjacent_desk_validation_on_create(self):
        """Валидатор соседних столов срабатывает и через API."""
        self.auth(self.admin, "admin12345")
        payload = dict(self.payload, position="backend", workplace=2)
        response = self.client_api.post("/api/v1/employees/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class MovePermissionTests(ApiBase):
    """К6: перемещение между столами доступно смотрителю и админу."""

    def test_move_by_watchman(self):
        self.auth(self.watchman, "watchman12345")
        response = self.client_api.patch(
            "/api/v1/employees/3/move/",
            {"desk_number": 5},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["workplace"]["number"], 5)

    def test_move_by_admin(self):
        self.auth(self.admin, "admin12345")
        response = self.client_api.patch(
            "/api/v1/employees/3/move/",
            {"desk_number": 5},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_move_requires_token(self):
        response = self.client_api.patch(
            "/api/v1/employees/1/move/",
            {"desk_number": 3},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_move_to_adjacent_desk_rejected(self):
        """Бекенд не может сесть за стол рядом с тестировщиком."""
        self.auth(self.admin, "admin12345")
        response = self.client_api.patch(
            "/api/v1/employees/2/move/",
            {"desk_number": 2},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Разработчик", str(response.data))

    def test_move_to_missing_desk(self):
        self.auth(self.admin, "admin12345")
        response = self.client_api.patch(
            "/api/v1/employees/1/move/",
            {"desk_number": 99},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class JwtTests(ApiBase):
    """К5: JWT-аутентификация."""

    def test_token_for_existing_user(self):
        token = self.token(self.admin, "admin12345")
        self.client_api.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        response = self.client_api.get("/api/v1/auth/users/me/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["username"], "admin_api")

    def test_token_with_wrong_password(self):
        response = self.client_api.post(
            "/api/v1/auth/jwt/create/",
            {"username": self.admin.username, "password": "нет"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_token(self):
        response = self.client_api.post(
            "/api/v1/auth/jwt/create/",
            {"username": self.admin.username, "password": "admin12345"},
            format="json",
        )
        refresh = response.data["refresh"]
        response = self.client_api.post(
            "/api/v1/auth/jwt/refresh/",
            {"refresh": refresh},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
