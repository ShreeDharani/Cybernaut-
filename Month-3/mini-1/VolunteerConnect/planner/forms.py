from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Profile, Event, Shift, Announcement, Zone

class RegisterForm(UserCreationForm):
    email = forms.EmailField()
    first_name = forms.CharField(max_length=80)
    phone = forms.CharField(max_length=20, required=False)
    skills = forms.CharField(max_length=255, required=False, help_text="Example: First aid, teaching, logistics")
    class Meta:
        model = User
        fields = ["username","first_name","email","phone","skills","password1","password2"]

class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ["title","description","event_date","location","zone","status"]
        widgets = {"event_date": forms.DateInput(attrs={"type":"date"})}

class ShiftForm(forms.ModelForm):
    class Meta:
        model = Shift
        fields = ["event","title","start_time","end_time","capacity","notes"]
        widgets = {
            "start_time": forms.DateTimeInput(attrs={"type":"datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "end_time": forms.DateTimeInput(attrs={"type":"datetime-local"}, format="%Y-%m-%dT%H:%M"),
        }
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        for name in ("start_time","end_time"):
            self.fields[name].input_formats = ["%Y-%m-%dT%H:%M"]
    def clean(self):
        data = super().clean()
        if data.get("start_time") and data.get("end_time") and data["end_time"] <= data["start_time"]:
            self.add_error("end_time","End time must be after start time.")
        if data.get("capacity",0) < 1:
            self.add_error("capacity","Capacity must be at least 1.")
        return data

class AnnouncementForm(forms.ModelForm):
    class Meta:
        model = Announcement
        fields = ["title","message","is_active"]
