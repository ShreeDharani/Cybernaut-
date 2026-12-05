from django.contrib import admin
from .models import Profile, Zone, Event, Shift, Signup, Attendance, Announcement, AuditLog
admin.site.register(Profile)
admin.site.register(Zone)
@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display=("title","event_date","location","status","created_by")
    list_filter=("status","event_date","zone")
    search_fields=("title","location")
@admin.register(Shift)
class ShiftAdmin(admin.ModelAdmin):
    list_display=("title","event","start_time","end_time","capacity")
    list_filter=("start_time",)
@admin.register(Signup)
class SignupAdmin(admin.ModelAdmin):
    list_display=("volunteer","shift","status","signed_up_at")
    list_filter=("status",)
admin.site.register(Attendance)
admin.site.register(Announcement)
@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display=("actor","action","object_type","result","created_at")
    readonly_fields=("actor","action","object_type","object_id","old_value","new_value","result","created_at")
