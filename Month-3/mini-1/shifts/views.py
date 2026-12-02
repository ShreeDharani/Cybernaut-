from django.shortcuts import render
from .models import Shift
from signups.models import Signup


def shift_list(request):

    shifts = Shift.objects.all()

    for shift in shifts:

        joined_count = Signup.objects.filter(
            shift=shift
        ).count()

        shift.remaining = (
            shift.capacity -
            joined_count
        )

    return render(
        request,
        'shift_list.html',
        {
            'shifts': shifts
        }
    )