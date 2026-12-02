from django.urls import path
from .views import signup_shift, my_signups

urlpatterns = [

    path(
        'signup/<int:shift_id>/',
        signup_shift,
        name='signup_shift'
    ),

    path(
        'my-signups/',
        my_signups,
        name='my_signups'
    ),

]