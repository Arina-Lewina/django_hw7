"""Наполняет базу демонстрационными данными."""

import datetime
import os
from io import BytesIO

from django.contrib.auth.models import Group, Permission, User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from PIL import Image, ImageDraw

from employees.models import (
    Employee,
    EmployeeImage,
    EmployeeSkill,
    Position,
    Skill,
)
from workplaces.models import Workplace

WORKPLACES = [
    (1, "Стол у окна, два монитора"),
    (2, "Стандартное рабочее место"),
    (3, "Тихий угол"),
    (4, "Место у окна"),
    (5, "Стол с двумя мониторами"),
    (6, "Креативная зона"),
    (7, "Рабочее место бэкенд-разработчика"),
    (8, "Рабочее место бэкенд-разработчика"),
    (9, "Переговорная зона"),
    (10, "Место фронтенд-разработчика"),
    (11, "Место фронтенд-разработчика"),
    (12, "Место фронтенд-разработчика"),
]

EMPLOYEES = [
    {
        "first_name": "Анна",
        "last_name": "Иванова",
        "gender": "F",
        "position": Position.TESTER,
        "hire_date": datetime.date(2024, 3, 4),
        "experience_days": 1000,
        "skills": {"Тестирование": 5, "SQL": 3, "Git": 3},
        "workplace": 1,
    },
    {
        "first_name": "Игорь",
        "last_name": "Волков",
        "gender": "M",
        "position": Position.TESTER,
        "hire_date": datetime.date(2024, 4, 15),
        "experience_days": 900,
        "skills": {"Тестирование": 4, "Git": 2},
        "workplace": 2,
    },
    {
        "first_name": "Ольга",
        "last_name": "Кузнецова",
        "gender": "F",
        "position": Position.TESTER,
        "hire_date": datetime.date(2024, 6, 1),
        "experience_days": 850,
        "skills": {"Тестирование": 5, "SQL": 4},
        "workplace": 3,
    },
    {
        "first_name": "Дмитрий",
        "last_name": "Соколов",
        "gender": "M",
        "position": Position.TESTER,
        "hire_date": datetime.date(2024, 8, 12),
        "experience_days": 700,
        "skills": {"Тестирование": 3, "Git": 3},
        "workplace": 4,
    },
    {
        "first_name": "Полина",
        "last_name": "Фёдорова",
        "gender": "F",
        "position": Position.TESTER,
        "hire_date": datetime.date(2024, 9, 30),
        "experience_days": 650,
        "skills": {"Тестирование": 4, "SQL": 2},
        "workplace": 5,
    },
    {
        "first_name": "Светлана",
        "last_name": "Морозова",
        "gender": "F",
        "position": Position.DESIGNER,
        "hire_date": datetime.date(2024, 11, 11),
        "experience_days": 500,
        "skills": {"HTML": 3, "UI/UX": 5},
        "workplace": 6,
    },
    {
        "first_name": "Пётр",
        "last_name": "Смирнов",
        "gender": "M",
        "position": Position.BACKEND,
        "hire_date": datetime.date(2025, 1, 20),
        "experience_days": 400,
        "skills": {"Python": 5, "Django": 4, "SQL": 3},
        "workplace": 7,
    },
    {
        "first_name": "Артём",
        "last_name": "Лебедев",
        "gender": "M",
        "position": Position.BACKEND,
        "hire_date": datetime.date(2025, 3, 17),
        "experience_days": 350,
        "skills": {"Python": 4, "Django": 5},
        "workplace": 8,
    },
    {
        "first_name": "Николай",
        "last_name": "Орлов",
        "gender": "M",
        "position": Position.MANAGER,
        "hire_date": datetime.date(2025, 5, 6),
        "experience_days": 300,
        "skills": {"Git": 4, "SQL": 2},
        "workplace": 9,
    },
    {
        "first_name": "Мария",
        "last_name": "Петрова",
        "gender": "F",
        "position": Position.FRONTEND,
        "hire_date": datetime.date(2025, 7, 22),
        "experience_days": 200,
        "skills": {"HTML": 4, "JavaScript": 5, "Git": 4},
        "workplace": 10,
    },
    {
        "first_name": "Екатерина",
        "last_name": "Зайцева",
        "gender": "F",
        "position": Position.BACKEND,
        "hire_date": datetime.date(2025, 9, 9),
        "experience_days": 150,
        "skills": {"Python": 4, "SQL": 5},
        "workplace": 11,
    },
    {
        "first_name": "Сергей",
        "last_name": "Богданов",
        "gender": "M",
        "position": Position.FRONTEND,
        "hire_date": datetime.date(2025, 12, 1),
        "experience_days": 50,
        "skills": {"HTML": 5, "JavaScript": 4},
        "workplace": 12,
    },
]

IMAGE_COLORS = [
    (94, 114, 228),
    (240, 150, 90),
    (86, 172, 141),
    (220, 100, 120),
    (100, 170, 200),
    (180, 140, 220),
]


def make_image(color):
    """Генерирует простую PNG-картинку для галереи."""
    image = Image.new("RGB", (600, 400), color)
    draw = ImageDraw.Draw(image)
    draw.ellipse((200, 100, 400, 300), fill="white")
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue())


class Command(BaseCommand):
    """python manage.py seed_demo — тестовые данные для проверки."""

    help = "Создаёт демонстрационных сотрудников с галереями."

    def handle(self, *args, **options):
        """Создаёт рабочие места, сотрудников, навыки и галереи."""
        skills = {
            name: Skill.objects.get_or_create(name=name)[0]
            for name in (
                "Тестирование",
                "SQL",
                "Git",
                "Python",
                "Django",
                "HTML",
                "JavaScript",
                "UI/UX",
            )
        }
        workplaces = {
            number: Workplace.objects.get_or_create(
                number=number, defaults={"description": desc}
            )[0]
            for number, desc in WORKPLACES
        }
        for number, data in enumerate(EMPLOYEES):
            employee = Employee.objects.filter(
                first_name=data["first_name"],
                last_name=data["last_name"],
            ).first()
            if employee is None:
                employee = Employee(
                    first_name=data["first_name"],
                    last_name=data["last_name"],
                    gender=data["gender"],
                    position=data["position"],
                    hire_date=data["hire_date"],
                    experience_days=data["experience_days"],
                    workplace=workplaces[data["workplace"]],
                )
                # Валидация обязательна и при программном добавлении.
                employee.full_clean()
                employee.save()
            for skill_name, level in data["skills"].items():
                EmployeeSkill.objects.update_or_create(
                    employee=employee,
                    skill=skills[skill_name],
                    defaults={"level": level},
                )
            for order in range(2):
                image, image_created = EmployeeImage.objects.get_or_create(
                    employee=employee, order=order
                )
                if image_created:
                    image.image.save(
                        f"gallery-{number}-{order}.png",
                        make_image(IMAGE_COLORS[number % len(IMAGE_COLORS)]),
                        save=True,
                    )
        self._seed_admin()
        self._seed_watchman()
        self.stdout.write(self.style.SUCCESS("Демо-данные созданы."))

    def _seed_admin(self):
        """Создаёт суперпользователя из переменных окружения.

        Используется при запуске в Docker: данные берутся из .env файла.
        Локально по умолчанию: admin / admin12345.
        """
        username = os.environ.get("DJANGO_SUPERUSER_USERNAME", "admin")
        email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "admin@example.com")
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "admin12345")
        user, created = User.objects.get_or_create(
            username=username,
            defaults={"email": email, "is_staff": True, "is_superuser": True},
        )
        user.email = email
        user.is_staff = True
        user.is_superuser = True
        user.set_password(password)
        user.save()
        if created:
            self.stdout.write(
                self.style.SUCCESS(f"Создан суперпользователь {username}.")
            )

    def _seed_watchman(self):
        """Создаёт группу «Смотритель» и пользователя для API."""
        permission = Permission.objects.get(
            codename="move_employee",
            content_type__app_label="employees",
        )
        group, _ = Group.objects.get_or_create(name="Смотритель")
        group.permissions.add(permission)
        watchman, created = User.objects.get_or_create(
            username="watchman",
            defaults={"first_name": "Смотритель"},
        )
        if created:
            watchman.set_password("watchman12345")
            watchman.save()
        watchman.groups.add(group)
