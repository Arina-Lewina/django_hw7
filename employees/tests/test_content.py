"""Тесты контекста и содержимого страниц."""

import datetime
import shutil
import tempfile
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from employees.models import (
    Employee,
    EmployeeImage,
    EmployeeSkill,
    Position,
    Skill,
)
from workplaces.models import Workplace

User = get_user_model()

TEST_MEDIA_ROOT = tempfile.mkdtemp(prefix="employees_test_media_")


def make_image_file(name):
    """Генерирует небольшое PNG-изображение для тестов."""
    image = Image.new("RGB", (10, 10), color="red")
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue(), name=name)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class TestHomePageContext(TestCase):
    """Контекст главной страницы: счётчик и 4 последних сотрудника."""

    @classmethod
    def setUpTestData(cls):
        """Создаёт 12 сотрудников с последовательными датами приёма."""
        super().setUpTestData()
        for number in range(1, 13):
            Workplace.objects.create(number=number, description=f"Стол {number}")
        for index in range(1, 13):
            Employee.objects.create(
                first_name=f"Имя{index:02d}",
                last_name=f"Фамилия{index:02d}",
                gender="F" if index % 2 else "M",
                position=Position.BACKEND,
                hire_date=datetime.date.today() - datetime.timedelta(days=13 - index),
                workplace=Workplace.objects.get(number=index),
            )

    def test_total_employees_in_context(self):
        """В контексте главной общее количество сотрудников."""
        response = self.client.get(reverse("employees:home"))
        self.assertEqual(response.context["total_employees"], 12)

    def test_home_page_shows_4_latest(self):
        """На главной ровно 4 последних нанятых сотрудника."""
        response = self.client.get(reverse("employees:home"))
        latest = list(response.context["employees"])
        self.assertEqual(len(latest), 4)
        expected = [f"Фамилия{index:02d}" for index in (12, 11, 10, 9)]
        self.assertEqual(
            [employee.last_name for employee in latest],
            expected,
        )


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class TestEmployeeListContext(TestCase):
    """Контекст и карточки списка сотрудников с пагинацией."""

    @classmethod
    def setUpTestData(cls):
        """Создаёт 12 сотрудников с фото и навыком на карточках."""
        super().setUpTestData()
        skill = Skill.objects.create(name="Python")
        for number in range(1, 13):
            workplace = Workplace.objects.create(
                number=number,
                description=f"Стол {number}",
            )
            employee = Employee.objects.create(
                first_name=f"Имя{number:02d}",
                last_name=f"Фамилия{number:02d}",
                gender="F" if number % 2 else "M",
                position=Position.BACKEND,
                hire_date=datetime.date.today() - datetime.timedelta(days=13 - number),
                workplace=workplace,
            )
            EmployeeSkill.objects.create(
                employee=employee,
                skill=skill,
                level=3,
            )
            image = EmployeeImage(employee=employee, order=0)
            image.image.save(f"photo-{number}.png", make_image_file("p.png"))
        cls.employee_count = 12

    def test_list_shows_10_per_page(self):
        """На первой странице списка 10 карточек."""
        response = self.client.get(reverse("employees:employee_list"))
        self.assertEqual(len(response.context["employees"]), 10)
        self.assertTrue(response.context["is_paginated"])
        self.assertEqual(response.context["page_obj"].number, 1)

    def test_list_second_page(self):
        """На второй странице оставшиеся 2 карточки."""
        response = self.client.get(reverse("employees:employee_list") + "?page=2")
        self.assertEqual(len(response.context["employees"]), 2)
        self.assertEqual(response.context["page_obj"].number, 2)

    def test_card_contains_name_skill_and_photo(self):
        """Карточка содержит имя, фамилию, навык и первое изображение."""
        response = self.client.get(reverse("employees:employee_list"))
        html = response.content.decode()
        self.assertIn("Фамилия01 Имя01", html)
        self.assertIn("Python", html)
        self.assertIn("<img", html)
        first = response.context["employees"][0]
        self.assertEqual(first.tenure_days, 12)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class TestEmployeeDetailContent(TestCase):
    """Контекст подробной карточки сотрудника."""

    @classmethod
    def setUpTestData(cls):
        """Создаёт сотрудника с навыком уровня 5 и двумя изображениями."""
        super().setUpTestData()
        cls.user = User.objects.create_user(
            username="user",
            password="password123",
        )
        workplace = Workplace.objects.create(
            number=1,
            description="Стол у окна",
        )
        cls.employee = Employee.objects.create(
            first_name="Анна",
            last_name="Иванова",
            gender="F",
            position=Position.TESTER,
            hire_date=datetime.date.today() - datetime.timedelta(days=100),
            workplace=workplace,
        )
        python = Skill.objects.create(name="Python")
        EmployeeSkill.objects.create(
            employee=cls.employee,
            skill=python,
            level=5,
        )
        for order in range(2):
            image = EmployeeImage(employee=cls.employee, order=order)
            image.image.save(
                f"gallery-{order}.png",
                make_image_file("p.png"),
            )

    @classmethod
    def tearDownClass(cls):
        """Удаляет временную директорию с тестовыми изображениями."""
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def test_detail_context(self):
        """В контексте страницы указанный сотрудник."""
        self.client.force_login(self.user)
        response = self.client.get(
            reverse("employees:employee_detail", kwargs={"pk": self.employee.pk})
        )
        self.assertEqual(response.context["employee"], self.employee)

    def test_detail_shows_skills_and_level(self):
        """На странице выводятся навык и уровень освоения."""
        self.client.force_login(self.user)
        response = self.client.get(
            reverse("employees:employee_detail", kwargs={"pk": self.employee.pk})
        )
        html = response.content.decode()
        self.assertIn("Python", html)
        self.assertIn("Эксперт", html)

    def test_detail_shows_desk_and_tenure(self):
        """На странице выводятся номер стола и стаж в днях."""
        self.client.force_login(self.user)
        response = self.client.get(
            reverse("employees:employee_detail", kwargs={"pk": self.employee.pk})
        )
        html = response.content.decode()
        self.assertIn("Стол №1", html)
        self.assertIn("100 дн.", html)
        employee = response.context["employee"]
        self.assertEqual(employee.tenure_days, 100)

    def test_detail_gallery_excludes_first_image(self):
        """Заглавное фото отдельно, в галерее — остальные изображения."""
        self.client.force_login(self.user)
        response = self.client.get(
            reverse("employees:employee_detail", kwargs={"pk": self.employee.pk})
        )
        html = response.content.decode()
        # Заглавное фото + 1 изображение галереи без первого.
        self.assertEqual(html.count("<img"), 2)
        employee = response.context["employee"]
        self.assertEqual(employee.images.count(), 2)
