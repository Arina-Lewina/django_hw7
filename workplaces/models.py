from django.db import models


class Workplace(models.Model):
    number = models.PositiveIntegerField("Номер стола", unique=True)
    description = models.TextField("Описание", blank=True)

    def __str__(self):
        return f"Стол {self.number}"
