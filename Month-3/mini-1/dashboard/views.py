from django.shortcuts import render

from events.models import Event
from shifts.models import Shift
from signups.models import Signup
from accounts.models import CustomUser


def home(request):
    return render(request, 'home.html')


def dashboard(request):

    total_events = Event.objects.count()

    total_shifts = Shift.objects.count()

    total_signups = Signup.objects.count()

    total_users = CustomUser.objects.count()

    context = {
        'total_events': total_events,
        'total_shifts': total_shifts,
        'total_signups': total_signups,
        'total_users': total_users,
    }

    return render(
        request,
        'dashboard.html',
        context
    )