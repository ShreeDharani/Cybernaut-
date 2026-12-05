from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
urlpatterns = [
    path("",views.dashboard,name="dashboard"),
    path("register/",views.register,name="register"),
    path("login/",auth_views.LoginView.as_view(template_name="registration/login.html"),name="login"),
    path("logout/",auth_views.LogoutView.as_view(),name="logout"),
    path("events/",views.event_list,name="events"),
    path("events/new/",views.event_create,name="event_create"),
    path("events/<int:pk>/edit/",views.event_create,name="event_edit"),
    path("events/<int:pk>/cancel/",views.event_delete,name="event_delete"),
    path("shifts/",views.shift_list,name="shifts"),
    path("shifts/new/",views.shift_create,name="shift_create"),
    path("shifts/<int:pk>/edit/",views.shift_create,name="shift_edit"),
    path("shifts/<int:pk>/signup/",views.signup_shift,name="signup_shift"),
    path("signups/<int:pk>/withdraw/",views.withdraw_signup,name="withdraw_signup"),
    path("attendance/",views.attendance,name="attendance"),
    path("announcements/new/",views.announcement_create,name="announcement_create"),
    path("audit/",views.audit_logs,name="audit_logs"),
    path("api/live-summary/",views.live_summary,name="live_summary"),
    path("reports/attendance.csv",views.export_attendance,name="export_attendance"),
    path("profile/",views.profile,name="profile"),
]
