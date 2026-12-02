from django.shortcuts import render, redirect, get_object_or_404
from shifts.models import Shift
from .models import Signup
from django.contrib import messages


def signup_shift(request, shift_id):

    shift = get_object_or_404(
        Shift,
        id=shift_id
    )

    # Check if volunteer already joined ANY shift
    existing_signup = Signup.objects.filter(
        volunteer=request.user
    ).exists()

    if existing_signup:

        messages.error(
            request,
            "You have already joined a shift. Only one shift is allowed."
        )

        return redirect('/shifts/')

    # Capacity check
    current_count = Signup.objects.filter(
        shift=shift
    ).count()

    if current_count >= shift.capacity:

        messages.error(
            request,
            "This shift is full."
        )

        return redirect('/shifts/')

    # Create signup
    Signup.objects.create(
        volunteer=request.user,
        shift=shift
    )

    messages.success(
        request,
        "Shift joined successfully."
    )

    return redirect('/my-signups/')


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