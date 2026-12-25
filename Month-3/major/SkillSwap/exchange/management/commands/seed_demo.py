from datetime import timedelta
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from exchange.models import *
from exchange.services import issue
class Command(BaseCommand):
    help='Create local demo accounts and sample data. Do not run on public deployments.'
    def handle(self,*args,**kwargs):
        skills={}
        for name,cat in [('Python','Programming'),('UI/UX Design','Design'),('Java','Programming'),('Public Speaking','Communication'),('Data Analysis','Data'),('Web Development','Programming')]:
            skills[name]=Skill.objects.get_or_create(name=name,defaults={'category':cat})[0]
        users=[]
        for name,skill in [('demo_arya','Python'),('demo_kavin','UI/UX Design'),('demo_meera','Java'),('demo_rahul','Data Analysis')]:
            u,created=User.objects.get_or_create(username=name,defaults={'email':name+'@example.com'})
            if created: u.set_password('SkillSwapDemo2026!'); u.save()
            Profile.objects.update_or_create(user=u,defaults={'verified':True,'bio':'Peer mentor in '+skill})
            issue(u); UserSkill.objects.get_or_create(user=u,skill=skills[skill],teaching=True,defaults={'level':2})
            if not Availability.objects.filter(user=u,start__gt=timezone.now()).exists():
                start=timezone.now().replace(minute=0,second=0,microsecond=0)+timedelta(days=2)
                Availability.objects.create(user=u,start=start,end=start+timedelta(hours=5))
            users.append(u)
        if not Session.objects.filter(learner__in=users).exists():
            # Historical example records for analytics; no credits are moved by these demo records.
            for i in range(4):
                learner=users[i]; mentor=users[(i+1)%4]
                sk=UserSkill.objects.filter(user=mentor,teaching=True).first().skill
                s=Session.objects.create(learner=learner,mentor=mentor,skill=sk,start=timezone.now()-timedelta(days=7+i),hours=1,status='Completed',learner_confirmed=True,mentor_confirmed=True)
                Feedback.objects.create(session=s,rating=5,comment='Helpful peer session.')
        self.stdout.write('Demo users: demo_arya, demo_kavin, demo_meera, demo_rahul')
        self.stdout.write('Password for newly created demo users: SkillSwapDemo2026!')
