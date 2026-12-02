from django.db import models
from accounts.models import CustomUser
from shifts.models import Shift


class Signup(models.Model):

    volunteer = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE
    )

    shift = models.ForeignKey(
        Shift,
        on_delete=models.CASCADE
    )

    signup_time = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.volunteer.username} - {self.shift.title}"