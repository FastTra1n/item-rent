from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    name = models.CharField("Имя для отображения", max_length=100)
    phone = models.CharField("Контактный номер", max_length=25)
    rating = models.FloatField("Рейтинг", default=0.0)

    REQUIRED_FIELDS = ["email", "name", "phone"]

    def __str__(self):
        return f"{self.name or self.username} ({self.phone}) | Рейтинг: {self.rating}"

    class Meta:
        ordering = ["name", "pk"]
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"
