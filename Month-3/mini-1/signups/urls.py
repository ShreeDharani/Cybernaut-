from django.shortcuts import (
    render,
    redirect,
    get_object_or_404
)

from django.contrib import messages
from django.contrib.auth.decorators import login_required

from shifts.models import Shift
from .models import Signup


@login_required(login_url='/login/')
def signup_shift(request, shift_id):

    shift = get_object_or_404(
        Shift,
        id=shift_id
    )

    existing_signup = Signup.objects.filter(
        volunteer=request.user
    ).exists()

    if existing_signup:

        messages.error(
            request,
            "You have already joined a shift. Only one shift is allowed."
        )

        return redirect('/shifts/')

    current_count = Signup.objects.filter(
        shift=shift
    ).count()

    if current_count >= shift.capacity:

        messages.error(
            request,
            "This shift is full."
        )

        return redirect('/shifts/')

    Signup.objects.create(
        volunteer=request.user,
        shift=shift
    )

    messages.success(
        request,
        "Shift joined successfully."
    )

    return redirect('/my-signups/')


@login_required(login_url='/login/')
def my_signups(request):

    signups = Signup.objects.filter(
        volunteer=request.user
    )

    return render(
        request,
        'my_signups.html',
        {
            'signups': signups
        }
    )