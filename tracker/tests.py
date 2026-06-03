from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from tracker.models import DailyEntry
from datetime import date, time


def make_user(email='test@test.com', password='pass123'):
    return User.objects.create_user(username=email, email=email,
        first_name='Test', last_name='User', password=password)

def make_entry(user, **kwargs):
    defaults = dict(task_name='Task', task_type='Deep Work',
        date=date(2026,3,1), start_time=time(9,0), end_time=time(12,0),
        hours=3, difficulty='Hard', tasks_completed=4,
        breaks=1, focus=8, distraction=2, energy=8, notes='')
    defaults.update(kwargs)
    return DailyEntry.objects.create(user=user, **defaults)


class AuthTests(TestCase):
    def setUp(self): self.c = Client()

    def test_signup(self):
        r = self.c.post(reverse('signup'), {
            'first_name':'Jane','last_name':'Doe',
            'email':'jane@x.com','password1':'strongpass1!','password2':'strongpass1!'})
        self.assertEqual(r.status_code, 302)
        self.assertTrue(User.objects.filter(username='jane@x.com').exists())

    def test_signup_duplicate_email(self):
        make_user('dup@x.com')
        r = self.c.post(reverse('signup'), {
            'first_name':'A','last_name':'B',
            'email':'dup@x.com','password1':'strongpass1!','password2':'strongpass1!'})
        self.assertNotEqual(r.status_code, 302)

    def test_login(self):
        make_user()
        r = self.c.post(reverse('login'), {'username':'test@test.com','password':'pass123'})
        self.assertEqual(r.status_code, 302)

    def test_login_wrong_password(self):
        make_user()
        r = self.c.post(reverse('login'), {'username':'test@test.com','password':'wrong'})
        self.assertEqual(r.status_code, 200)  # re-renders form

    def test_logout(self):
        make_user()
        self.c.login(username='test@test.com', password='pass123')
        r = self.c.get(reverse('logout'))
        self.assertEqual(r.status_code, 302)

    def test_dashboard_redirects_if_not_logged_in(self):
        r = self.c.get(reverse('dashboard'))
        self.assertRedirects(r, '/login/?next=/dashboard/')

    def test_daily_entry_redirects_if_not_logged_in(self):
        r = self.c.get(reverse('daily_entry'))
        self.assertRedirects(r, '/login/?next=/daily-entry/')

    def test_ai_manager_redirects_if_not_logged_in(self):
        r = self.c.get(reverse('ai_manager'))
        self.assertRedirects(r, '/login/?next=/ai-manager/')


class DailyEntryTests(TestCase):
    def setUp(self):
        self.c = Client()
        self.user = make_user()
        self.c.login(username='test@test.com', password='pass123')

    def test_get_daily_entry_page(self):
        r = self.c.get(reverse('daily_entry'))
        self.assertEqual(r.status_code, 200)

    def test_submit_entry(self):
        r = self.c.post(reverse('daily_entry'), {
            'task_name':'Build API','task_type':'Deep Work',
            'date':'2026-03-10','start_time':'09:00','end_time':'12:00',
            'hours':3,'difficulty':'Hard','tasks_completed':4,
            'breaks':1,'focus':8,'distraction':2,'energy':8,'notes':'test'
        })
        self.assertEqual(r.status_code, 302)
        self.assertEqual(DailyEntry.objects.filter(user=self.user).count(), 1)

    def test_prod_score_computed_correctly(self):
        # score = (4×5) + (8×3) + (8×2) + (3×2) - (2×2) = 62
        self.c.post(reverse('daily_entry'), {
            'task_name':'T','task_type':'Deep Work',
            'date':'2026-03-10','start_time':'09:00','end_time':'12:00',
            'hours':3,'difficulty':'Hard','tasks_completed':4,
            'breaks':1,'focus':8,'distraction':2,'energy':8,'notes':''
        })
        entry = DailyEntry.objects.get(user=self.user)
        self.assertEqual(entry.prod_score, 62.0)

    def test_entries_isolated_per_user(self):
        make_entry(self.user)
        other = make_user('other@x.com')
        self.c.login(username='other@x.com', password='pass123')
        r = self.c.get(reverse('dashboard'))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.context['entries']), 0)

    def test_incomplete_form_does_not_save(self):
        r = self.c.post(reverse('daily_entry'), {'task_name': 'Only name'})
        self.assertEqual(DailyEntry.objects.count(), 0)


class DashboardTests(TestCase):
    def setUp(self):
        self.c = Client()
        self.user = make_user()
        self.c.login(username='test@test.com', password='pass123')

    def test_dashboard_loads(self):
        r = self.c.get(reverse('dashboard'))
        self.assertEqual(r.status_code, 200)

    def test_dashboard_with_entries(self):
        make_entry(self.user, hours=3, focus=8, tasks_completed=4)
        make_entry(self.user, date=date(2026,3,2), hours=2, focus=6, tasks_completed=2)
        r = self.c.get(reverse('dashboard'))
        self.assertEqual(len(r.context['entries']), 2)
        self.assertTrue(len(r.context['trend']) > 0)

    def test_false_productivity_alert(self):
        make_entry(self.user, hours=7, tasks_completed=1, focus=3, energy=3, distraction=7)
        r = self.c.get(reverse('dashboard'))
        self.assertEqual(len(r.context['alerts']), 1)

    def test_no_false_alert_for_productive_day(self):
        make_entry(self.user, hours=4, tasks_completed=6)
        r = self.c.get(reverse('dashboard'))
        self.assertEqual(len(r.context['alerts']), 0)

    def test_hour_buckets_computed(self):
        make_entry(self.user, start_time=time(9,0))
        make_entry(self.user, date=date(2026,3,2), start_time=time(14,0))
        r = self.c.get(reverse('dashboard'))
        hours = [b['hour'] for b in r.context['hour_buckets']]
        self.assertIn('9', hours)
        self.assertIn('14', hours)


class AIManagerTests(TestCase):
    def setUp(self):
        self.c = Client()
        self.user = make_user()
        self.c.login(username='test@test.com', password='pass123')

    def test_no_data_shows_placeholder(self):
        r = self.c.get(reverse('ai_manager'))
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.context['no_data'])

    def test_with_entries_shows_analytics(self):
        for i in range(5):
            make_entry(self.user, date=date(2026,3,i+1),
                       start_time=time(9,0), hours=3, focus=8,
                       tasks_completed=4, energy=8)
        r = self.c.get(reverse('ai_manager'))
        self.assertFalse(r.context.get('no_data'))
        self.assertEqual(r.context['n'], 5)
        self.assertAlmostEqual(r.context['avg_focus'], 8.0)

    def test_peak_hour_detection(self):
        # Two entries at 9:00 with high scores, one at 14:00 with low score
        make_entry(self.user, start_time=time(9,0), focus=9, tasks_completed=6, hours=4)
        make_entry(self.user, date=date(2026,3,2), start_time=time(9,0), focus=8, tasks_completed=5, hours=3)
        make_entry(self.user, date=date(2026,3,3), start_time=time(14,0), focus=4, tasks_completed=1, hours=2)
        r = self.c.get(reverse('ai_manager'))
        self.assertEqual(r.context['peak_hour']['hour'], '9')

    def test_false_days_detection(self):
        make_entry(self.user, hours=7, tasks_completed=1)
        make_entry(self.user, date=date(2026,3,2), hours=2, tasks_completed=5)
        r = self.c.get(reverse('ai_manager'))
        self.assertEqual(len(r.context['false_days']), 1)

    def test_low_energy_detection(self):
        make_entry(self.user, energy=3)
        make_entry(self.user, date=date(2026,3,2), energy=9)
        r = self.c.get(reverse('ai_manager'))
        self.assertEqual(len(r.context['low_energy']), 1)

    def test_trend_up(self):
        # Scores go from low to high
        make_entry(self.user, date=date(2026,3,1), focus=3, tasks_completed=1, hours=1)
        make_entry(self.user, date=date(2026,3,2), focus=4, tasks_completed=2, hours=2)
        make_entry(self.user, date=date(2026,3,3), focus=5, tasks_completed=3, hours=3)
        make_entry(self.user, date=date(2026,3,4), focus=8, tasks_completed=6, hours=4)
        make_entry(self.user, date=date(2026,3,5), focus=9, tasks_completed=7, hours=5)
        make_entry(self.user, date=date(2026,3,6), focus=9, tasks_completed=8, hours=5)
        r = self.c.get(reverse('ai_manager'))
        self.assertTrue(r.context['trend_up'])

    def test_type_buckets_sorted_by_avg(self):
        make_entry(self.user, task_type='Deep Work', focus=9, tasks_completed=7, hours=4)
        make_entry(self.user, date=date(2026,3,2), task_type='Meeting', focus=4, tasks_completed=1, hours=1)
        r = self.c.get(reverse('ai_manager'))
        self.assertEqual(r.context['type_buckets'][0]['type'], 'Deep Work')


class ProfileTests(TestCase):
    def setUp(self):
        self.c = Client()
        self.user = make_user()
        self.c.login(username='test@test.com', password='pass123')

    def test_profile_page_loads(self):
        r = self.c.get(reverse('profile'))
        self.assertEqual(r.status_code, 200)

    def test_update_profile(self):
        r = self.c.post(reverse('profile'), {
            'first_name': 'Updated', 'last_name': 'Name', 'email': 'test@test.com'
        })
        self.assertEqual(r.status_code, 302)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Updated')


class ModelTests(TestCase):
    def setUp(self):
        self.user = make_user()

    def test_prod_score_formula(self):
        e = make_entry(self.user, tasks_completed=5, focus=9, hours=4)
        # (5×5) + (9×3) + (8×2) + (4×2) - (2×2) = 72
        self.assertEqual(e.prod_score, 72.0)

    def test_prod_score_recalculated_on_save(self):
        e = make_entry(self.user, tasks_completed=1, focus=1, hours=1)
        # (1×5) + (1×3) + (8×2) + (1×2) - (2×2) = 22
        self.assertEqual(e.prod_score, 22.0)
        e.tasks_completed = 10
        e.save()
        # (10×5) + (1×3) + (8×2) + (1×2) - (2×2) = 67
        self.assertEqual(e.prod_score, 67.0)

    def test_str_representation(self):
        e = make_entry(self.user)
        self.assertIn('test@test.com', str(e))
        self.assertIn('Task', str(e))
