from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from .forms import RegisterForm


def register(request):

    if request.method == 'POST':

        form = RegisterForm(request.POST)

        if form.is_valid():

            user = form.save()

            login(request, user)

            return redirect('/dashboard/')

    else:

        form = RegisterForm()

    return render(
        request,
        'register.html',
        {'form': form}
    )


def user_login(request):

    if request.method == 'POST':

        form = AuthenticationForm(
            request,
            data=request.POST
        )

        if form.is_valid():

            user = form.get_user()

            login(request, user)

            return redirect('/dashboard/')

    else:

        form = AuthenticationForm()

    return render(
        request,
        'login.html',
        {'form': form}
    )


def user_logout(request):

    logout(request)

    return redirect('/')
from django.http import HttpResponse
from django.contrib.auth import get_user_model


def make_admin(request):

    User = get_user_model()

    try:

        user = User.objects.get(
            username="shreedharani"
        )

        user.is_staff = True
        user.is_superuser = True

        user.save()

        return HttpResponse(
            "Admin permissions granted successfully."
        )

    except User.DoesNotExist:

        return HttpResponse(
            "User not found. Please register first."
        )