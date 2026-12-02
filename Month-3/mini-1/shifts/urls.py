from django.urls import path
from .views import shift_list

urlpatterns = [
    path('shifts/', shift_list, name='shift_list'),
]