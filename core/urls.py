from django.contrib import admin
from django.urls import path, include
from tracker import views

urlpatterns = [
    path('admin/',                   admin.site.urls),
    path('',                         views.landing_view,                name='index'),
    path('signup/',                  views.signup_view,                 name='signup'),
    path('login/',                   views.login_view,                  name='login'),
    path('logout/',                  views.logout_view,                 name='logout'),
    path('check-email/',             views.check_email_view,             name='check_email'),
    path('forgot-password/',         views.forgot_password_view,         name='forgot_password'),
    path('verify-security-answer/',  views.verify_security_answer_view,  name='verify_security_answer'),
    path('reset-password/',          views.reset_password_view,          name='reset_password'),
    path('dashboard/',               views.dashboard,                   name='dashboard'),
    path('daily-entry/',             views.daily_entry,                 name='daily_entry'),
    path('entry-history/',           views.entry_history,               name='entry_history'),
    path('entry/<int:pk>/delete/',   views.delete_entry,                name='delete_entry'),
    path('ai-manager/',              views.ai_manager,                  name='ai_manager'),
    path('false-productivity/',      views.false_productivity,           name='false_productivity'),
    path('ml-trainer/',              views.ml_trainer,                  name='ml_trainer'),
    path('profile/',                 views.profile,                     name='profile'),
    path('delete-account/',          views.delete_account,              name='delete_account'),
    path('ml/train/',                views.train_model,                 name='train_model'),
    path('ml/predict/',              views.predict,                     name='predict'),
    path('chat/',                    include('chatbot.urls')),
]
