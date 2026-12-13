from django.db import models
from django.contrib.auth.models import User
from django.db.models import Q
from django.utils import timezone

class Profile(models.Model):
    ROLE_CHOICES = [("volunteer","Volunteer"),("organizer","Organizer"),("zone_lead","Zone Lead"),("admin","Admin")]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="volunteer")
    phone = models.CharField(max_length=20, blank=True)
    skills = models.CharField(max_length=255, blank=True)
    zone = models.ForeignKey("Zone", null=True, blank=True, on_delete=models.SET_NULL, related_name="members")
    def __str__(self): return f"{self.user.username} ({self.role})"

class Zone(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    def __str__(self): return self.name

class Event(models.Model):
    STATUS = [("upcoming","Upcoming"),("active","Active"),("completed","Completed"),("cancelled","Cancelled")]
    title = models.CharField(max_length=160)
    description = models.TextField()
    event_date = models.DateField()
    location = models.CharField(max_length=180)
    zone = models.ForeignKey(Zone, null=True, blank=True, on_delete=models.SET_NULL)
    status = models.CharField(max_length=20, choices=STATUS, default="upcoming")
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="created_events")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta: ordering = ["event_date", "title"]
    def __str__(self): return self.title

class Shift(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="shifts")
    title = models.CharField(max_length=120)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    capacity = models.PositiveIntegerField(default=1)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["start_time"]
        constraints = [models.CheckConstraint(condition=Q(end_time__gt=models.F("start_time")), name="shift_end_after_start")]
    def __str__(self): return f"{self.event.title} — {self.title}"
    @property
    def confirmed_count(self):
        return self.signups.filter(status="confirmed").count()
    @property
    def vacancies(self):
        return max(0, self.capacity - self.confirmed_count)

class Signup(models.Model):
    STATUS = [("confirmed","Confirmed"),("withdrawn","Withdrawn"),("waitlisted","Waitlisted")]
    volunteer = models.ForeignKey(User, on_delete=models.CASCADE, related_name="shift_signups")
    shift = models.ForeignKey(Shift, on_delete=models.CASCADE, related_name="signups")
    status = models.CharField(max_length=20, choices=STATUS, default="confirmed")
    signed_up_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["volunteer","shift"], name="unique_volunteer_shift")]
        ordering = ["-signed_up_at"]
    def __str__(self): return f"{self.volunteer.username} - {self.shift}"

class Attendance(models.Model):
    signup = models.OneToOneField(Signup, on_delete=models.CASCADE, related_name="attendance")
    status = models.CharField(max_length=12, choices=[("present","Present"),("absent","Absent")], default="present")
    marked_by = models.ForeignKey(User, on_delete=models.PROTECT)
    marked_at = models.DateTimeField(auto_now=True)

class Announcement(models.Model):
    title = models.CharField(max_length=160)
    message = models.TextField()
    created_by = models.ForeignKey(User, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    class Meta: ordering = ["-created_at"]

class AuditLog(models.Model):
    actor = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=100)
    object_type = models.CharField(max_length=80)
    object_id = models.CharField(max_length=40, blank=True)
    old_value = models.TextField(blank=True)
    new_value = models.TextField(blank=True)
    result = models.CharField(max_length=30, default="success")
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ["-created_at"]
