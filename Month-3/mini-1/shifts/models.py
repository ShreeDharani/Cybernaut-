from django.db import models
from events.models import Event


class Shift(models.Model):

    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE
    )

    title = models.CharField(max_length=100)

    start_time = models.DateTimeField()

    end_time = models.DateTimeField()

    capacity = models.PositiveIntegerField()

    def __str__(self):
        return self.title