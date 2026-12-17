"""Сериализаторы API приложения employees."""

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from employees.models import Employee, EmployeeImage, EmployeeSkill, Skill
from workplaces.models import Workplace


class SkillSerializer(serializers.ModelSerializer):
    """Навык: идентификатор и название."""

    class Meta:
        model = Skill
        fields = ("id", "name")


class EmployeeSkillSerializer(serializers.ModelSerializer):
    """Связь сотрудника и навыка с уровнем освоения."""

    skill = SkillSerializer(read_only=True)

    class Meta:
        model = EmployeeSkill
        fields = ("id", "skill", "level")


class WorkplaceSerializer(serializers.ModelSerializer):
    """Рабочее место сотрудника."""

    class Meta:
        model = Workplace
        fields = ("id", "number", "description")


class EmployeeImageSerializer(serializers.ModelSerializer):
    """Изображение галереи сотрудника."""

    class Meta:
        model = EmployeeImage
        fields = ("id", "order", "image")


class EmployeeListSerializer(serializers.ModelSerializer):
    """Карточка сотрудника для списков и главной страницы."""

    workplace = WorkplaceSerializer(read_only=True)
    skills = serializers.SerializerMethodField()
    first_image = serializers.SerializerMethodField()
    tenure_days = serializers.IntegerField(read_only=True)

    class Meta:
        model = Employee
        fields = (
            "id",
            "first_name",
            "last_name",
            "gender",
            "position",
            "skills",
            "first_image",
            "hire_date",
            "tenure_days",
            "workplace",
        )

    def get_skills(self, obj):
        """Список навыков сотрудника с уровнями освоения."""
        return [
            {"name": link.skill.name, "level": link.level}
            for link in obj.skill_levels.all()
        ]

    def get_first_image(self, obj):
        """Абсолютная ссылка на заглавное (первое) фото сотрудника."""
        image = obj.images.first()
        if not image:
            return None
        request = self.context.get("request")
        url = image.image.url
        return request.build_absolute_uri(url) if request else url


class EmployeeDetailSerializer(EmployeeListSerializer):
    """Подробное личное дело: полная галерея и навыки с уровнями."""

    images = EmployeeImageSerializer(many=True, read_only=True)
    skill_levels = EmployeeSkillSerializer(many=True, read_only=True)

    class Meta(EmployeeListSerializer.Meta):
        fields = EmployeeListSerializer.Meta.fields + (
            "experience_days",
            "images",
            "skill_levels",
        )


class EmployeeSkillWriteSerializer(serializers.Serializer):
    """Навык для записи: название навыка и уровень от 1 до 5."""

    skill = serializers.SlugRelatedField(
        slug_field="name",
        queryset=Skill.objects.all(),
    )
    level = serializers.IntegerField(min_value=1, max_value=5)


class EmployeeWriteSerializer(serializers.ModelSerializer):
    """Создание и изменение сотрудника через API."""

    workplace = serializers.PrimaryKeyRelatedField(
        queryset=Workplace.objects.all(),
        allow_null=True,
        required=False,
    )
    skills = EmployeeSkillWriteSerializer(many=True, required=False)

    class Meta:
        model = Employee
        fields = (
            "first_name",
            "last_name",
            "gender",
            "position",
            "hire_date",
            "experience_days",
            "workplace",
            "skills",
        )

    def to_representation(self, instance):
        """Отдаёт созданный/изменённый объект в подробном виде."""
        return EmployeeDetailSerializer(instance, context=self.context).data

    def _run_model_validation(self, employee):
        """Прогоняет валидацию модели, включая соседние столы."""
        try:
            employee.full_clean()
        except DjangoValidationError as error:
            raise serializers.ValidationError(error.message_dict)

    def create(self, validated_data):
        """Создаёт сотрудника и его навыки с уровнями."""
        skills_data = validated_data.pop("skills", [])
        employee = Employee(**validated_data)
        self._run_model_validation(employee)
        employee.save()
        for item in skills_data:
            EmployeeSkill.objects.create(employee=employee, **item)
        return employee

    def update(self, instance, validated_data):
        """Обновляет сотрудника, при замене навыков пересоздаёт их."""
        skills_data = validated_data.pop("skills", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        self._run_model_validation(instance)
        instance.save()
        if skills_data is not None:
            instance.skill_levels.all().delete()
            for item in skills_data:
                EmployeeSkill.objects.create(employee=instance, **item)
        return instance
