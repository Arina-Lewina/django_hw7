"""Административные модели приложения workplaces."""

from django.contrib import admin

from .models import Workplace


@admin.register(Workplace)
class WorkplaceAdmin(admin.ModelAdmin):
    """Админка рабочих мест."""

    list_display = ("number",)
