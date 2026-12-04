from django.urls import path
from .views import (
    register,
    user_login,
    user_logout,
    make_admin
)

urlpatterns = [

    path(
        'register/',
        register,
        name='register'
    ),

    path(
        'login/',
        user_login,
        name='login'
    ),

    path(
        'logout/',
        user_logout,
        name='logout'
    ),

    path(
        'make-admin/',
        make_admin,
        name='make_admin'
    ),

]