"""Адреса API приложения employees."""

from rest_framework.routers import DefaultRouter

from employees.api.views import EmployeeViewSet

app_name = "api"

router = DefaultRouter()
router.register("employees", EmployeeViewSet, basename="employees")

urlpatterns = router.urls
