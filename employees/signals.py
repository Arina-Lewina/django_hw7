"""Сигналы приложения: удаление медиафайлов вместе с записями БД."""

from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import EmployeeImage


@receiver(post_delete, sender=EmployeeImage)
def delete_image_file(sender, instance, **kwargs):
    """Удаляет файл изображения с диска после удаления записи из БД."""
    if instance.image:
        instance.image.delete(save=False)
