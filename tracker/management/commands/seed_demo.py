from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from tracker.models import DailyEntry
from datetime import date, timedelta, time


class Command(BaseCommand):
    help = 'Seed demo user (alex@demo.com / demo123) with 14 days of entries'

    def handle(self, *args, **kwargs):
        email = 'alex@demo.com'
        user, created = User.objects.get_or_create(
            username=email,
            defaults={'email': email, 'first_name': 'Alex', 'last_name': 'Rivera'}
        )
        if created:
            user.set_password('demo123')
            user.save()
            self.stdout.write(self.style.SUCCESS(f'Created user {email}'))
        else:
            self.stdout.write(f'User {email} already exists')

        if DailyEntry.objects.filter(user=user).exists():
            self.stdout.write('Entries already seeded.')
            return

        today = date.today()
        rows = [
            (13,"Project Kickoff","Meeting",10,0,11,30,1.5,"Easy",2,0,6,4,7,"Kickoff with stakeholders."),
            (12,"Architecture Planning","Deep Work",9,0,13,0,4,"Hard",3,1,8,2,8,"Designed system architecture."),
            (11,"Team Stand-up + Slack","Admin",9,0,15,0,6,"Easy",1,3,3,8,4,"Lots of interruptions."),
            (10,"Database Schema Design","Deep Work",8,0,12,0,4,"Hard",5,1,9,1,9,"Peak performance."),
            (9,"API Development","Deep Work",9,0,14,0,5,"Hard",7,2,8,2,8,"Built all CRUD endpoints."),
            (8,"Code Review","Admin",13,0,16,0,3,"Medium",4,1,7,3,6,"Reviewed 3 PRs."),
            (7,"Client Demo Prep","Deep Work",8,0,10,30,2.5,"Medium",3,0,9,1,8,"Polished demo flow."),
            (6,"Client Demo","Meeting",14,0,16,30,2.5,"Medium",2,0,6,4,7,"Client had positive feedback."),
            (5,"Frontend Setup","Deep Work",9,0,13,0,4,"Medium",5,1,8,2,7,"Set up React project."),
            (4,"UI Implementation","Deep Work",8,0,14,0,6,"Hard",8,2,9,1,8,"Crushed dashboard UI."),
            (3,"Testing & QA","Deep Work",10,0,16,0,6,"Medium",1,4,3,7,3,"Couldn't concentrate."),
            (2,"Documentation","Admin",15,0,17,0,2,"Easy",4,1,7,3,6,"Wrote API docs."),
            (1,"Performance Optimization","Deep Work",9,0,12,0,3,"Hard",5,1,9,1,9,"Reduced load time 40%."),
            (0,"Bug Fixing & Deployment","Deep Work",8,0,11,30,3.5,"Hard",6,1,9,1,9,"Deployed v1.2."),
        ]
        for r in rows:
            days,name,ttype,sh,sm,eh,em,hrs,diff,tasks,brk,foc,dis,en,notes = r
            DailyEntry.objects.create(
                user=user, task_name=name, task_type=ttype,
                date=today - timedelta(days=days),
                start_time=time(sh,sm), end_time=time(eh,em),
                hours=hrs, difficulty=diff, tasks_completed=tasks,
                breaks=brk, focus=foc, distraction=dis, energy=en, notes=notes
            )
        self.stdout.write(self.style.SUCCESS('Seeded 14 demo entries.'))
