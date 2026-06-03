# ProductivAI — Django Backend

Simple Django app. No REST API, no tokens — just Django views, templates, and a SQLite database.

## Setup (3 commands)

```bash
pip install django
python manage.py migrate
python manage.py runserver
```

Visit **http://127.0.0.1:8000** — sign up and start logging entries.

## Seed demo data

```bash
python manage.py seed_demo
```
Creates user **alex@demo.com / demo123** with 14 days of realistic entries so all charts load immediately.

## Run tests

```bash
python manage.py test tracker
# Ran 30 tests … OK
```

## Project structure

```
productivai/
├── manage.py
├── db.sqlite3            ← created after migrate
├── core/                 ← project settings & urls
│   ├── settings.py
│   └── urls.py
├── tracker/              ← main app
│   ├── models.py         ← DailyEntry model
│   ├── views.py          ← all page views
│   ├── forms.py          ← signup, login, entry, profile forms
│   ├── urls.py           ← (handled in core/urls.py)
│   ├── tests.py          ← 30 tests
│   └── management/commands/seed_demo.py
├── templates/            ← HTML templates (same design as original)
│   ├── base.html
│   ├── login.html
│   ├── signup.html
│   ├── dashboard.html
│   ├── daily_entry.html
│   ├── ai_manager.html
│   └── profile.html
└── static/
    ├── style.css
    └── auth.css
```

## URL map

| URL | Page |
|-----|------|
| `/` | Login |
| `/signup/` | Sign up |
| `/login/` | Login |
| `/dashboard/` | Dashboard + charts |
| `/daily-entry/` | Log a work session |
| `/ai-manager/` | AI analysis & advice |
| `/profile/` | Edit profile |
| `/admin/` | Django admin |

## Productivity score formula

```
prod_score = (tasks_completed × 5) + (focus × 3) + (energy × 2) + (hours × 2) - (distraction × 2)
```
Computed automatically on every save — no manual input needed.
