import csv
from datetime import timedelta
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import transaction, IntegrityError
from django.db.models import Count, Q
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST
from .models import Profile, Event, Shift, Signup, Attendance, Announcement, AuditLog
from .forms import RegisterForm, EventForm, ShiftForm, AnnouncementForm
from .decorators import roles_required

def register(request):
    if request.user.is_authenticated: return redirect("dashboard")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        user.email = form.cleaned_data["email"]
        user.first_name = form.cleaned_data["first_name"]
        user.save()
        Profile.objects.create(user=user, phone=form.cleaned_data["phone"], skills=form.cleaned_data["skills"])
        login(request,user)
        messages.success(request,"Welcome to VolunteerConnect!")
        return redirect("dashboard")
    return render(request,"registration/register.html",{"form":form})

@login_required
def dashboard(request):
    role = getattr(getattr(request.user,"profile",None),"role","volunteer")
    events = Event.objects.exclude(status="cancelled").select_related("zone")
    shifts = Shift.objects.select_related("event").filter(end_time__gte=timezone.now())
    if role == "volunteer":
        my_signups = Signup.objects.filter(volunteer=request.user).select_related("shift__event")
        shifts = shifts.exclude(signups__volunteer=request.user, signups__status="confirmed")
    else:
        my_signups = Signup.objects.none()
    context = {
        "role":role, "events":events[:6], "shifts":shifts[:8],
        "my_signups":my_signups[:8], "volunteer_count":Profile.objects.filter(role="volunteer").count(),
        "event_count":events.count(), "shift_count":Shift.objects.filter(end_time__gte=timezone.now()).count(),
        "signup_count":Signup.objects.filter(status="confirmed").count(),
        "announcements":Announcement.objects.filter(is_active=True)[:4],
        "recent_logs":AuditLog.objects.select_related("actor")[:6],
    }
    return render(request,"planner/dashboard.html",context)

@login_required
def event_list(request):
    qs = Event.objects.select_related("zone","created_by")
    q = request.GET.get("q","").strip()
    if q: qs = qs.filter(Q(title__icontains=q)|Q(location__icontains=q)|Q(description__icontains=q))
    status = request.GET.get("status","")
    if status: qs = qs.filter(status=status)
    return render(request,"planner/events.html",{"events":qs,"q":q,"status":status})

@login_required
@roles_required("admin","organizer")
def event_create(request,pk=None):
    instance = get_object_or_404(Event,pk=pk) if pk else None
    form = EventForm(request.POST or None,instance=instance)
    if request.method=="POST" and form.is_valid():
        obj=form.save(commit=False)
        if not instance: obj.created_by=request.user
        obj.save()
        AuditLog.objects.create(actor=request.user,action="Event saved",object_type="Event",object_id=obj.pk,new_value=obj.title)
        messages.success(request,"Event saved successfully.")
        return redirect("events")
    return render(request,"planner/form.html",{"form":form,"heading":"Edit event" if instance else "Create event"})

@login_required
@roles_required("admin","organizer")
@require_POST
def event_delete(request,pk):
    obj=get_object_or_404(Event,pk=pk)
    title=obj.title
    obj.status="cancelled"; obj.save()
    AuditLog.objects.create(actor=request.user,action="Event cancelled",object_type="Event",object_id=obj.pk,old_value=title)
    messages.success(request,"Event cancelled.")
    return redirect("events")

@login_required
def shift_list(request):
    qs=Shift.objects.select_related("event").annotate(confirmed=Count("signups",filter=Q(signups__status="confirmed")))
    q=request.GET.get("q","").strip()
    if q: qs=qs.filter(Q(title__icontains=q)|Q(event__title__icontains=q))
    return render(request,"planner/shifts.html",{"shifts":qs,"q":q})

@login_required
@roles_required("admin","organizer","zone_lead")
def shift_create(request,pk=None):
    instance=get_object_or_404(Shift,pk=pk) if pk else None
    form=ShiftForm(request.POST or None,instance=instance)
    if request.method=="POST" and form.is_valid():
        obj=form.save()
        AuditLog.objects.create(actor=request.user,action="Shift saved",object_type="Shift",object_id=obj.pk,new_value=obj.title)
        messages.success(request,"Shift saved successfully.")
        return redirect("shifts")
    return render(request,"planner/form.html",{"form":form,"heading":"Edit shift" if instance else "Create shift"})

@login_required
@require_POST
def signup_shift(request,pk):
    if getattr(getattr(request.user,"profile",None),"role","volunteer")!="volunteer":
        messages.error(request,"Only volunteers can sign up for shifts."); return redirect("shifts")
    try:
        with transaction.atomic():
            shift=Shift.objects.select_for_update().select_related("event").get(pk=pk)
            now=timezone.now()
            if shift.end_time <= now: raise ValueError("This shift has already ended.")
            existing=Signup.objects.filter(volunteer=request.user,shift=shift).first()
            if existing and existing.status=="confirmed": raise ValueError("You are already registered for this shift.")
            overlap=Signup.objects.filter(volunteer=request.user,status="confirmed",shift__start_time__lt=shift.end_time,shift__end_time__gt=shift.start_time).exclude(shift=shift).exists()
            if overlap: raise ValueError("This shift overlaps with another confirmed assignment.")
            count=Signup.objects.filter(shift=shift,status="confirmed").count()
            if count>=shift.capacity: raise ValueError("Sorry, this shift is full.")
            if existing:
                existing.status="confirmed"; existing.save(update_fields=["status"])
            else:
                Signup.objects.create(volunteer=request.user,shift=shift)
            AuditLog.objects.create(actor=request.user,action="Shift signup",object_type="Shift",object_id=shift.pk,new_value=request.user.username)
        messages.success(request,"You are registered for this shift.")
    except (Shift.DoesNotExist,ValueError,IntegrityError) as exc:
        messages.error(request,str(exc) or "Unable to register. Please try again.")
    return redirect("shifts")

@login_required
@require_POST
def withdraw_signup(request,pk):
    signup=get_object_or_404(Signup,pk=pk,volunteer=request.user)
    signup.status="withdrawn"; signup.save(update_fields=["status"])
    AuditLog.objects.create(actor=request.user,action="Withdrew from shift",object_type="Signup",object_id=signup.pk)
    messages.success(request,"You have withdrawn from the shift.")
    return redirect("dashboard")

@login_required
@roles_required("admin","organizer","zone_lead")
def attendance(request):
    signups=Signup.objects.filter(status="confirmed").select_related("volunteer","shift__event").order_by("shift__start_time")
    if request.method=="POST":
        signup=get_object_or_404(Signup,pk=request.POST.get("signup_id"),status="confirmed")
        status=request.POST.get("status")
        if status in ("present","absent"):
            Attendance.objects.update_or_create(signup=signup,defaults={"status":status,"marked_by":request.user})
            AuditLog.objects.create(actor=request.user,action="Attendance marked",object_type="Attendance",object_id=signup.pk,new_value=status)
            messages.success(request,"Attendance updated.")
        return redirect("attendance")
    return render(request,"planner/attendance.html",{"signups":signups})

@login_required
@roles_required("admin","organizer","zone_lead")
def announcement_create(request):
    form=AnnouncementForm(request.POST or None)
    if request.method=="POST" and form.is_valid():
        obj=form.save(commit=False); obj.created_by=request.user; obj.save()
        AuditLog.objects.create(actor=request.user,action="Announcement published",object_type="Announcement",object_id=obj.pk,new_value=obj.title)
        messages.success(request,"Announcement published."); return redirect("dashboard")
    return render(request,"planner/form.html",{"form":form,"heading":"New announcement"})

@login_required
@roles_required("admin","organizer","zone_lead")
def audit_logs(request):
    return render(request,"planner/audit.html",{"logs":AuditLog.objects.select_related("actor")[:200]})

@login_required
def live_summary(request):
    return JsonResponse({
        "volunteers":Profile.objects.filter(role="volunteer").count(),
        "events":Event.objects.exclude(status="cancelled").count(),
        "shifts":Shift.objects.filter(end_time__gte=timezone.now()).count(),
        "signups":Signup.objects.filter(status="confirmed").count(),
        "updated":timezone.now().strftime("%H:%M:%S"),
    })

@login_required
@roles_required("admin","organizer","zone_lead")
def export_attendance(request):
    response=HttpResponse(content_type="text/csv")
    response["Content-Disposition"]='attachment; filename="volunteer-attendance.csv"'
    writer=csv.writer(response)
    writer.writerow(["Volunteer","Email","Event","Shift","Start","Attendance"])
    for s in Signup.objects.filter(status="confirmed").select_related("volunteer","shift__event").prefetch_related("attendance"):
        attendance=getattr(s,"attendance",None)
        writer.writerow([s.volunteer.username,s.volunteer.email,s.shift.event.title,s.shift.title,s.shift.start_time,attendance.status if attendance else "Not marked"])
    return response

@login_required
def profile(request):
    p=request.user.profile
    if request.method=="POST":
        request.user.first_name=request.POST.get("first_name","").strip()
        request.user.email=request.POST.get("email","").strip()
        request.user.save()
        p.phone=request.POST.get("phone","").strip()
        p.skills=request.POST.get("skills","").strip()
        p.save()
        messages.success(request,"Profile updated.")
        return redirect("profile")
    return render(request,"planner/profile.html",{"profile":p})
