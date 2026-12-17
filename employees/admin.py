"""Административные модели приложения employees."""

from django.contrib import admin

from .models import Employee, EmployeeImage, EmployeeSkill


class EmployeeSkillInline(admin.TabularInline):
    """Навыки с уровнями освоения на странице сотрудника."""

    model = EmployeeSkill
    extra = 0


class EmployeeImageInline(admin.TabularInline):
    """Галерея изображений на странице сотрудника."""

    model = EmployeeImage
    extra = 1


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    """Админка сотрудников."""

    list_display = (
        "last_name",
        "first_name",
        "gender",
        "position",
        "hire_date",
        "workplace",
    )
    search_fields = ("first_name", "last_name")
    list_filter = ("position", "gender")
    inlines = (EmployeeSkillInline, EmployeeImageInline)
