from django.db import models
from django.contrib.auth.models import User
from django.contrib.auth.hashers import make_password, check_password as _check_password


class DailyEntry(models.Model):
    TASK_TYPES = [('Deep Work','Deep Work'),('Meeting','Meeting'),('Learning','Learning'),('Admin','Admin')]
    DIFFICULTIES = [('Easy','Easy'),('Medium','Medium'),('Hard','Hard')]

    user            = models.ForeignKey(User, on_delete=models.CASCADE)
    task_name       = models.CharField(max_length=255)
    task_type       = models.CharField(max_length=50, choices=TASK_TYPES)
    date            = models.DateField()
    start_time      = models.TimeField()
    end_time        = models.TimeField()
    hours           = models.FloatField()
    difficulty      = models.CharField(max_length=20, choices=DIFFICULTIES)
    tasks_completed = models.IntegerField(default=0)
    breaks          = models.IntegerField(default=0)
    focus           = models.IntegerField()       # 1-10
    distraction     = models.IntegerField()       # 1-10
    energy          = models.IntegerField()       # 1-10
    notes           = models.TextField(blank=True)
    prod_score      = models.FloatField(editable=False, default=0)
    created_at      = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        self.prod_score = (self.tasks_completed * 5) + (self.focus * 3) + (self.energy * 2) + (self.hours * 2) - (self.distraction * 2)
        super().save(*args, **kwargs)

    class Meta:
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f"{self.user.username} — {self.task_name} ({self.date})"


SECURITY_QUESTIONS = [
    ('pet',        "What was the name of your first pet?"),
    ('city',       "What city were you born in?"),
    ('school',     "What was the name of your elementary school?"),
    ('mother',     "What is your mother's maiden name?"),
    ('street',     "What street did you grow up on?"),
    ('car',        "What was the make of your first car?"),
]


class UserProfile(models.Model):
    user              = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile_ext')
    security_question = models.CharField(max_length=20, choices=SECURITY_QUESTIONS, blank=True)
    security_answer   = models.CharField(max_length=255, blank=True)   # stored hashed

    def set_answer(self, raw_answer):
        self.security_answer = make_password(raw_answer.strip().lower())

    def check_answer(self, raw_answer):
        return _check_password(raw_answer.strip().lower(), self.security_answer)

    def __str__(self):
        return f"Profile({self.user.username})"
