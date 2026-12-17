"""Тесты доступности адресов и прав доступа."""

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from employees.models import Employee, Position
from workplaces.models import Workplace

User = get_user_model()


class TestStaticRoutes(TestCase):
    """Главная страница и список сотрудников доступны анонимно."""

    def test_home_page_available(self):
        """Главная страница отдаётся с кодом 200."""
        response = self.client.get(reverse("employees:home"))
        self.assertEqual(response.status_code, 200)

    def test_employee_list_available(self):
        """Список сотрудников отдаётся с кодом 200."""
        response = self.client.get(reverse("employees:employee_list"))
        self.assertEqual(response.status_code, 200)


class TestDetailAccessRights(TestCase):
    """Подробная карточка доступна только авторизованным пользователям."""

    @classmethod
    def setUpTestData(cls):
        """Создаёт сотрудника и пользователя для проверки доступа."""
        super().setUpTestData()
        workplace = Workplace.objects.create(number=1, description="Стол")
        cls.employee = Employee.objects.create(
            first_name="Пётр",
            last_name="Тестов",
            gender="M",
            position=Position.BACKEND,
            workplace=workplace,
        )
        cls.user = User.objects.create_user(
            username="user",
            password="password123",
        )

    def test_detail_redirects_anonymous(self):
        """Аноним перенаправляется на страницу входа с параметром next."""
        url = reverse("employees:employee_detail", kwargs={"pk": self.employee.pk})
        response = Client().get(url)
        self.assertRedirects(
            response,
            f"{reverse('login')}?next={url}",
        )

    def test_detail_available_for_authorized(self):
        """Авторизованный пользователь получает страницу 200."""
        self.client.force_login(self.user)
        url = reverse("employees:employee_detail", kwargs={"pk": self.employee.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

    def test_detail_404_for_missing_object(self):
        """Запрос несуществующего сотрудника возвращает 404."""
        self.client.force_login(self.user)
        url = reverse("employees:employee_detail", kwargs={"pk": 99999})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)
