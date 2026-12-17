"""
URL configuration for config project.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_yasg import openapi
from drf_yasg.views import get_schema_view
from rest_framework import permissions

# Автодокументация API в формате OpenAPI (Swagger и ReDoc)
schema_view = get_schema_view(
    openapi.Info(
        title="Учёт сотрудников компании",
        default_version="v1",
        description="API учёта сотрудников: список с пагинацией и "
        "фильтрацией, CRUD, перемещение между столами. "
        "Авторизация по JWT.",
    ),
    public=True,
    permission_classes=(permissions.AllowAny,),
)

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("employees.urls")),
    path("api/v1/", include("employees.api.urls")),
    # Регистрация, вход, выход и профиль пользователя (Djoser)
    path("api/v1/auth/", include("djoser.urls")),
    # Получение и обновление JWT-токенов (Simple JWT)
    path("api/v1/auth/", include("djoser.urls.jwt")),
    # Документация API
    path(
        "swagger/",
        schema_view.with_ui("swagger", cache_timeout=0),
        name="schema-swagger-ui",
    ),
    path(
        "redoc/",
        schema_view.with_ui("redoc", cache_timeout=0),
        name="schema-redoc",
    ),
]

# Раздача медиафайлов в dev-режиме (DEBUG=True).
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
