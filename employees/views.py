"""Представления приложения employees."""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count, Prefetch
from django.views.generic import DetailView, ListView, TemplateView

from .models import Employee, EmployeeSkill


class HomeView(TemplateView):
    """Главная страница: описание проекта и карточки сотрудников."""

    template_name = "employees/home.html"

    def get_context_data(self, **kwargs):
        """Добавляет в контекст количество сотрудников и 4 последних."""
        context = super().get_context_data(**kwargs)
        context["total_employees"] = Employee.objects.aggregate(total=Count("id"))[
            "total"
        ]
        context["employees"] = (
            Employee.objects.select_related("workplace")
            .prefetch_related("images", "skills")
            .order_by("-hire_date", "-pk")[:4]
        )
        return context


class EmployeeListView(ListView):
    """Список всех сотрудников с пагинацией по 10 на странице."""

    model = Employee
    context_object_name = "employees"
    template_name = "employees/employee_list.html"
    paginate_by = 10
    queryset = (
        Employee.objects.select_related("workplace")
        .prefetch_related("images", "skills")
        .order_by("last_name", "first_name")
    )


class EmployeeDetailView(LoginRequiredMixin, DetailView):
    """Подробная карточка сотрудника.

    Доступна только авторизованным пользователям: неавторизованных
    LoginRequiredMixin перенаправляет на страницу входа.
    """

    model = Employee
    context_object_name = "employee"
    template_name = "employees/employee_detail.html"

    def get_queryset(self):
        """Подгружает связанные данные одним набором запросов."""
        skill_levels = EmployeeSkill.objects.select_related("skill")
        return Employee.objects.select_related("workplace").prefetch_related(
            "images",
            Prefetch("skill_levels", queryset=skill_levels),
        )
