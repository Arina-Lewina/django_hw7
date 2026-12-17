"""Модели приложения employees."""

from django.db import models
from django.utils import timezone

from workplaces.models import Workplace

from .validators import validate_adjacent_desks


class Position(models.TextChoices):
    """Должности сотрудников компании."""

    BACKEND = "backend", "Бэкенд-разработчик"
    FRONTEND = "frontend", "Фронтенд-разработчик"
    TESTER = "tester", "Тестировщик"
    DESIGNER = "designer", "Дизайнер"
    MANAGER = "manager", "Менеджер проектов"


class Skill(models.Model):
    """Навык, которым может владеть сотрудник."""

    name = models.CharField("Название", max_length=100, unique=True)

    class Meta:
        verbose_name = "навык"
        verbose_name_plural = "навыки"
        ordering = ("name",)

    def __str__(self):
        return self.name


class Employee(models.Model):
    """Сотрудник компании."""

    GENDER_CHOICES = [
        ("M", "Мужской"),
        ("F", "Женский"),
    ]

    first_name = models.CharField("Имя", max_length=100)
    last_name = models.CharField("Фамилия", max_length=100)
    gender = models.CharField("Пол", max_length=1, choices=GENDER_CHOICES)
    position = models.CharField(
        "Должность",
        max_length=20,
        choices=Position.choices,
        default=Position.BACKEND,
    )
    hire_date = models.DateField(
        "Дата приёма на работу",
        default=timezone.localdate,
    )
    experience_days = models.PositiveIntegerField("Стаж (дни)", default=0)
    skills = models.ManyToManyField(
        Skill,
        through="EmployeeSkill",
        related_name="employees",
        blank=True,
        verbose_name="Навыки",
    )
    workplace = models.ForeignKey(
        Workplace,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Рабочее место",
    )

    class Meta:
        verbose_name = "сотрудник"
        verbose_name_plural = "сотрудники"
        ordering = ("last_name", "first_name")
        permissions = [
            (
                "move_employee",
                "Может перемещать сотрудников между столами",
            ),
        ]

    def __str__(self):
        return f"{self.last_name} {self.first_name}"

    @property
    def tenure_days(self):
        """Стаж работы в компании в днях (от даты приёма)."""
        if self.hire_date is None:
            return None
        return (timezone.localdate() - self.hire_date).days

    def clean(self):
        """Проверяет валидатор соседних столов при сохранении."""
        super().clean()
        validate_adjacent_desks(self)


class EmployeeSkill(models.Model):
    """Связь сотрудника и навыка с уровнем освоения."""

    class Level(models.IntegerChoices):
        NOVICE = 1, "Новичок"
        BEGINNER = 2, "Начальный уровень"
        COMPETENT = 3, "Средний уровень"
        PROFICIENT = 4, "Продвинутый уровень"
        EXPERT = 5, "Эксперт"

    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name="skill_levels",
        verbose_name="Сотрудник",
    )
    skill = models.ForeignKey(
        Skill,
        on_delete=models.CASCADE,
        related_name="employee_skills",
        verbose_name="Навык",
    )
    level = models.PositiveSmallIntegerField(
        "Уровень освоения",
        choices=Level.choices,
        default=Level.NOVICE,
    )

    class Meta:
        verbose_name = "навык сотрудника"
        verbose_name_plural = "навыки сотрудников"
        ordering = ("skill__name",)
        constraints = [
            models.UniqueConstraint(
                fields=("employee", "skill"),
                name="unique_employee_skill",
            ),
        ]

    def __str__(self):
        return f"{self.employee} — {self.skill} ({self.get_level_display()})"


def employee_image_path(instance, filename):
    """Путь хранения изображения в MEDIA_ROOT."""
    return f"employees/{instance.employee_id}/{filename}"


class EmployeeImage(models.Model):
    """Изображение необязательной галереи сотрудника.

    Галерея не обязательна к заполнению: у сотрудника может не быть
    ни одного изображения. Поле order хранит порядковый номер
    изображения в последовательности для ранжирования в выборке.
    """

    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name="images",
        verbose_name="Сотрудник",
    )
    image = models.ImageField("Изображение", upload_to=employee_image_path)
    order = models.PositiveSmallIntegerField("Порядковый номер", default=0)

    class Meta:
        verbose_name = "изображение сотрудника"
        verbose_name_plural = "изображения сотрудников"
        ordering = ("order", "pk")
        constraints = [
            models.UniqueConstraint(
                fields=("employee", "order"),
                name="unique_employee_image_order",
            ),
        ]

    def __str__(self):
        return f"Изображение №{self.order} сотрудника {self.employee}"
