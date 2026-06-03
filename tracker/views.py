import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from collections import defaultdict
from .models import DailyEntry, UserProfile
from .forms import (
    SignupForm, LoginForm, DailyEntryForm, ProfileForm,
    ForgotPasswordEmailForm, VerifyAnswerForm, ResetPasswordForm,
)


# ── Auth ──────────────────────────────────────────────────────────────────────

def signup_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = SignupForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        # Create / update UserProfile with security question & answer
        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile.security_question = form.cleaned_data['security_question']
        profile.set_answer(form.cleaned_data['security_answer'])
        profile.save()
        login(request, user)
        return redirect('dashboard')
    return render(request, 'signup.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = LoginForm(request, request.POST or None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.get_user())
        return redirect('dashboard')
    return render(request, 'login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('index')


def check_email_view(request):
    """AJAX: returns {exists, valid} so signup page can give real-time feedback."""
    from django.contrib.auth.models import User as _User
    from django.http import JsonResponse
    import re
    email = request.GET.get('email', '').strip()
    # Basic email format check
    valid = bool(re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email))
    exists = _User.objects.filter(username=email).exists() if valid else False
    return JsonResponse({'valid': valid, 'exists': exists})


def landing_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'landing.html')


# ── Forgot Password (Security Question) ─────────────────────────────────────

def forgot_password_view(request):
    """Step 1 – enter email address."""
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = ForgotPasswordEmailForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        email = form.cleaned_data['email']
        request.session['fp_email'] = email
        return redirect('verify_security_answer')
    return render(request, 'forgot_password.html', {'form': form})


def verify_security_answer_view(request):
    """Step 2 – answer the security question."""
    if request.user.is_authenticated:
        return redirect('dashboard')
    email = request.session.get('fp_email')
    if not email:
        return redirect('forgot_password')
    from django.contrib.auth.models import User as _User
    try:
        user    = _User.objects.get(username=email)
        profile = UserProfile.objects.get(user=user)
    except (_User.DoesNotExist, UserProfile.DoesNotExist):
        messages.error(request, 'Account not found or no security question set.')
        return redirect('forgot_password')

    question_text = dict(profile._meta.get_field('security_question').choices).get(
        profile.security_question, 'Security Question'
    )
    form  = VerifyAnswerForm(request.POST or None)
    error = None
    if request.method == 'POST' and form.is_valid():
        if profile.check_answer(form.cleaned_data['answer']):
            request.session['fp_verified'] = True
            return redirect('reset_password')
        else:
            error = 'Incorrect answer. Please try again.'
    return render(request, 'verify_answer.html', {
        'form':          form,
        'question_text': question_text,
        'error':         error,
    })


def reset_password_view(request):
    """Step 3 – set a new password."""
    if request.user.is_authenticated:
        return redirect('dashboard')
    email    = request.session.get('fp_email')
    verified = request.session.get('fp_verified')
    if not email or not verified:
        return redirect('forgot_password')
    from django.contrib.auth.models import User as _User
    try:
        user = _User.objects.get(username=email)
    except _User.DoesNotExist:
        return redirect('forgot_password')

    form = ResetPasswordForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user.set_password(form.cleaned_data['new_password1'])
        user.save()
        # Clean up session
        request.session.pop('fp_email', None)
        request.session.pop('fp_verified', None)
        messages.success(request, 'Password reset successfully! Please log in.')
        return redirect('login')
    return render(request, 'reset_password.html', {'form': form})


# ── Dashboard ─────────────────────────────────────────────────────────────────

@login_required
def dashboard(request):
    entries = list(DailyEntry.objects.filter(user=request.user))

    date_scores = defaultdict(float)
    for e in entries:
        date_scores[str(e.date)] += e.prod_score
    trend = [{'date': d, 'score': round(s, 1)} for d, s in sorted(date_scores.items())]

    hour_data = defaultdict(lambda: {'total': 0, 'count': 0})
    for e in entries:
        h = str(e.start_time.hour)
        hour_data[h]['total'] += e.prod_score
        hour_data[h]['count'] += 1
    hour_buckets = sorted(
        [{'hour': h, 'avg': round(v['total']/v['count'], 1)} for h, v in hour_data.items()],
        key=lambda x: int(x['hour'])
    )

    n = len(entries) or 1
    avg_focus  = round(sum(e.focus for e in entries) / n, 1)
    avg_distr  = round(sum(e.distraction for e in entries) / n, 1)
    avg_energy = round(sum(e.energy for e in entries) / n, 1)
    avg_score  = round(sum(e.prod_score for e in entries) / n, 1)
    total_hours = round(sum(e.hours for e in entries), 1)
    total_tasks = sum(e.tasks_completed for e in entries)

    # Count FP alerts using the same thresholds as the FP page
    fp_alert_count = 0
    for e in entries:
        low_score = e.prod_score <= 33
        distraction_threshold = 5 if low_score else 7
        focus_threshold = 4 if low_score else 3
        energy_threshold = 4 if low_score else 3
        flagged = (
            e.distraction >= distraction_threshold
            or (low_score and e.tasks_completed <= 1)
            or (e.hours >= 4 and e.tasks_completed <= 1)
            or (e.focus <= focus_threshold and e.hours >= 2)
            or (e.energy <= energy_threshold and e.hours >= 2)
            or low_score  # catch-all for low score sessions
        )
        if flagged:
            fp_alert_count += 1
    alerts = [e for e in entries if (e.hours >= 4 and e.tasks_completed <= 1) or e.distraction >= 7 or (e.focus <= 3 and e.hours >= 2)]

    best_hour, max_avg = '', 0
    for b in hour_buckets:
        if b['avg'] > max_avg:
            max_avg, best_hour = b['avg'], b['hour']
    # Build multiple insights
    insights = []
    if best_hour:
        insights.append(f"🕐 You perform best at {best_hour}:00 — schedule deep work then.")
    if entries:
        if avg_focus >= 7:
            insights.append(f"🎯 Your average focus is strong at {avg_focus}/10. Keep limiting distractions.")
        elif avg_focus < 5:
            insights.append(f"🎯 Your average focus is low ({avg_focus}/10). Try time-blocking to improve concentration.")
        if avg_energy >= 7:
            insights.append(f"⚡ High average energy ({avg_energy}/10) — great physical and mental condition!")
        elif avg_energy < 5:
            insights.append(f"⚡ Energy is averaging {avg_energy}/10. Consider rest, hydration, or shorter sessions.")
        completed_rate = round(total_tasks / n, 1)
        if completed_rate >= 3:
            insights.append(f"✅ You complete {completed_rate} tasks per session on average — excellent output!")
        elif completed_rate < 1.5:
            insights.append(f"✅ Only {completed_rate} tasks per session on average — break big tasks into smaller ones.")
        if avg_distr >= 6:
            insights.append(f"⚠️ Distraction score is high ({avg_distr}/10). Use focus modes or block distracting sites.")
    if not insights:
        insights.append("📊 Log more entries to unlock personalised AI insights.")

    return render(request, 'dashboard.html', {
        'entries':      entries,
        'trend':        trend,
        'hour_buckets': hour_buckets,
        'avg_focus':    avg_focus,
        'avg_distr':    avg_distr,
        'avg_energy':   avg_energy,
        'avg_score':    avg_score,
        'total_hours':  total_hours,
        'total_tasks':  total_tasks,
        'alerts':         alerts,
        'fp_alert_count': fp_alert_count,
        'insight':      insights[0],   # keep for backward compat
        'insights':     insights[:4],  # up to 4
    })


# ── Daily Entry ───────────────────────────────────────────────────────────────

@login_required
def daily_entry(request):
    form = DailyEntryForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        entry = form.save(commit=False)
        entry.user = request.user
        entry.save()
        messages.success(request, 'Entry saved!')
        return redirect('daily_entry')
    recent_entries = DailyEntry.objects.filter(user=request.user)[:8]
    return render(request, 'daily_entry.html', {'form': form, 'recent_entries': recent_entries})


# ── Delete Entry ──────────────────────────────────────────────────────────────

@login_required
def delete_entry(request, pk):
    entry = get_object_or_404(DailyEntry, pk=pk, user=request.user)
    if request.method == 'POST':
        entry.delete()
        messages.success(request, 'Entry deleted.')
    return redirect(request.POST.get('next', 'entry_history'))


# ── Entry History ─────────────────────────────────────────────────────────────

@login_required
def entry_history(request):
    entries = list(DailyEntry.objects.filter(user=request.user))
    n = len(entries) or 1
    total_hours = round(sum(e.hours for e in entries), 1)
    total_tasks = sum(e.tasks_completed for e in entries)
    avg_score   = round(sum(e.prod_score for e in entries) / n, 1)
    return render(request, 'entry_history.html', {
        'entries':     entries,
        'total_hours': total_hours,
        'total_tasks': total_tasks,
        'avg_score':   avg_score,
    })


# ── AI Manager ────────────────────────────────────────────────────────────────

@login_required
def ai_manager(request):
    entries = list(DailyEntry.objects.filter(user=request.user))

    if not entries:
        return render(request, 'ai_manager.html', {'no_data': True})

    n = len(entries)
    avg_score  = round(sum(e.prod_score for e in entries) / n, 1)
    avg_focus  = round(sum(e.focus for e in entries) / n, 1)
    avg_distr  = round(sum(e.distraction for e in entries) / n, 1)
    avg_energy = round(sum(e.energy for e in entries) / n, 1)
    avg_hours  = round(sum(e.hours for e in entries) / n, 1)
    total_tasks = sum(e.tasks_completed for e in entries)
    best_entry = max(entries, key=lambda e: e.prod_score)

    sorted_e  = sorted(entries, key=lambda e: e.date)
    first_avg = sum(e.prod_score for e in sorted_e[:3]) / min(3, n)
    last_avg  = sum(e.prod_score for e in sorted_e[-3:]) / min(3, n)
    trend_up  = last_avg > first_avg

    hour_data = defaultdict(lambda: {'total': 0, 'count': 0})
    for e in entries:
        h = str(e.start_time.hour)
        hour_data[h]['total'] += e.prod_score
        hour_data[h]['count'] += 1
    hour_buckets = sorted(
        [{'hour': h, 'avg': round(v['total']/v['count'], 1), 'count': v['count']}
         for h, v in hour_data.items()],
        key=lambda x: int(x['hour'])
    )
    peak_hour  = max(hour_buckets, key=lambda x: x['avg']) if hour_buckets else None
    worst_hour = min(hour_buckets, key=lambda x: x['avg']) if len(hour_buckets) > 1 else None

    type_data = defaultdict(lambda: {'total': 0, 'count': 0})
    for e in entries:
        type_data[e.task_type]['total'] += e.prod_score
        type_data[e.task_type]['count'] += 1
    type_buckets = sorted(
        [{'type': t, 'avg': round(v['total']/v['count'], 1)} for t, v in type_data.items()],
        key=lambda x: x['avg'], reverse=True
    )

    false_days  = [e for e in entries if e.hours >= 6 and e.tasks_completed <= 1]
    low_energy  = [e for e in entries if e.energy <= 4]

    date_scores = defaultdict(float)
    for e in entries:
        date_scores[str(e.date)] += e.prod_score
    prod_trend = [{'date': d, 'score': round(s, 1)} for d, s in sorted(date_scores.items())]

    entries_json = json.dumps([{
        'energy': e.energy, 'focus': e.focus, 'prod_score': e.prod_score
    } for e in entries])

    return render(request, 'ai_manager.html', {
        'entries': entries, 'entries_json': entries_json, 'n': n,
        'avg_score': avg_score, 'avg_focus': avg_focus,
        'avg_distr': avg_distr, 'avg_energy': avg_energy,
        'avg_hours': avg_hours, 'total_tasks': total_tasks,
        'best_entry': best_entry, 'trend_up': trend_up,
        'first_avg': round(first_avg, 1), 'last_avg': round(last_avg, 1),
        'peak_hour': peak_hour, 'worst_hour': worst_hour,
        'hour_buckets': hour_buckets, 'type_buckets': type_buckets,
        'false_days': false_days, 'low_energy': low_energy,
        'prod_trend': prod_trend,
    })


# ── False Productivity ────────────────────────────────────────────────────────

@login_required
def false_productivity(request):
    entries = list(DailyEntry.objects.filter(user=request.user))

    fp_alerts = []
    clean_count = 0
    total_issue_count = 0

    for e in entries:
        issues = []
        types  = []

        # Use relaxed thresholds for low-score sessions (≤33 pts)
        low_score = e.prod_score <= 33

        # Distraction: strict ≥7 normally, relaxed ≥5 for low-score sessions
        distraction_threshold = 5 if low_score else 7
        if e.distraction >= distraction_threshold:
            issues.append(f"Distraction score was {e.distraction}/10{' (high for a low-score session)' if low_score and e.distraction < 7 else ' — very high'} — distractions likely killed real progress.")
            types.append('distraction')

        # Low output: hours ≥4 + tasks ≤1 normally; for low-score just tasks ≤1
        if low_score and e.tasks_completed <= 1:
            if 'output' not in types:
                issues.append(f"Only {e.tasks_completed} task(s) completed{' in ' + str(e.hours) + 'h' if e.hours > 0 else ''} — very low output contributed to a {round(e.prod_score, 1)} pt score.")
                types.append('output')
        elif e.hours >= 4 and e.tasks_completed <= 1:
            issues.append(f"Logged {e.hours}h but only completed {e.tasks_completed} task(s) — low output for time spent.")
            types.append('output')

        # Low focus: ≤3 + hours ≥2 normally; relaxed to ≤4 for low-score sessions
        focus_threshold = 4 if low_score else 3
        if e.focus <= focus_threshold and e.hours >= 2 and 'focus' not in types:
            issues.append(f"Focus was only {e.focus}/10 during a {e.hours}h session — hours logged ≠ hours worked.")
            types.append('focus')

        # Low energy: ≤3 + hours ≥3 normally; relaxed to ≤4 for low-score sessions
        energy_threshold = 4 if low_score else 3
        if e.energy <= energy_threshold and e.hours >= 2 and 'energy' not in types:
            issues.append(f"Energy was only {e.energy}/10 during a {e.hours}h session — fatigue reduces real productivity.")
            types.append('energy')

        # If low score entry still has no specific reason found, flag the most likely culprit
        if low_score and not issues:
            # Find the worst metric and flag it
            if e.distraction >= 4:
                issues.append(f"Distraction at {e.distraction}/10 — even moderate distraction can sink your score when other metrics are weak.")
                types.append('distraction')
            elif e.focus <= 5:
                issues.append(f"Focus was {e.focus}/10 — below average focus leads directly to lower productivity scores.")
                types.append('focus')
            elif e.energy <= 5:
                issues.append(f"Energy was {e.energy}/10 — low energy is a key driver of poor output and low scores.")
                types.append('energy')
            else:
                issues.append(f"Only {e.tasks_completed} task(s) completed — increase output per session to improve your score.")
                types.append('output')

        if issues:
            dominant = types[0]
            card_class  = {'output': '', 'distraction': 'orange', 'focus': 'purple', 'energy': 'orange'}.get(dominant, '')
            badge_class = {'output': 'badge-red', 'distraction': 'badge-orange', 'focus': 'badge-purple', 'energy': 'badge-orange'}.get(dominant, 'badge-red')
            badge_label = {'output': 'Low Output', 'distraction': 'High Distraction', 'focus': 'Low Focus', 'energy': 'Low Energy'}.get(dominant, 'Alert')
            fp_alerts.append({
                'entry': e,
                'issues': issues,
                'types_str': ' '.join(types),
                'dominant': dominant,
                'card_class': card_class,
                'badge_class': badge_class,
                'badge_label': badge_label,
            })
            total_issue_count += len(issues)
        else:
            clean_count += 1

    # Sort newest first
    fp_alerts.sort(key=lambda a: a['entry'].date, reverse=True)

    # Count summary tiles by dominant issue type only
    high_distraction_count = sum(1 for a in fp_alerts if a['dominant'] == 'distraction')
    low_output_count       = sum(1 for a in fp_alerts if a['dominant'] == 'output')

    total_alert_count = len(fp_alerts)
    total = len(entries) or 1

    if total_alert_count == 0:
        hero_desc = "Great work! No false productivity sessions detected. Keep logging consistently."
    else:
        pct = round((total_alert_count / total) * 100)
        hero_desc = f"{pct}% of your sessions had false productivity signals. High distraction, low output, and low focus are the biggest patterns to fix."

    # Trend data for flagged days (sorted oldest → newest for chart)
    fp_trend = sorted(
        [{'date': str(a['entry'].date), 'score': round(a['entry'].prod_score, 1)} for a in fp_alerts],
        key=lambda x: x['date']
    )

    return render(request, 'false_productivity.html', {
        'fp_alerts':              fp_alerts,
        'total_alert_count':      total_alert_count,
        'total_issue_count':      total_issue_count,
        'high_distraction_count': high_distraction_count,
        'low_output_count':       low_output_count,
        'clean_count':            clean_count,
        'hero_desc':              hero_desc,
        'fp_trend':               json.dumps(fp_trend),
    })


# ── Profile ───────────────────────────────────────────────────────────────────

@login_required
def profile(request):
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Profile updated!')
        return redirect('profile')
    entries = DailyEntry.objects.filter(user=request.user)
    total_hours = round(sum(e.hours for e in entries), 1)
    return render(request, 'profile.html', {
        'form': form,
        'entry_count': entries.count(),
        'total_hours': total_hours,
    })


# ── Delete Account ────────────────────────────────────────────────────────────

@login_required
def delete_account(request):
    if request.method == 'POST':
        user = request.user
        logout(request)
        user.delete()
        messages.success(request, 'Your account has been deleted.')
        return redirect('login')
    return redirect('profile')


# ═══════════════════════════════════════════════════════════════════════════════
#  ML VIEWS
# ═══════════════════════════════════════════════════════════════════════════════
from django.http import JsonResponse
from . import ml


@login_required
def ml_trainer(request):
    from .models import DailyEntry
    return render(request, 'ml_trainer.html', {
        'ml_trained': ml.is_trained(request.user),
        'ml_meta':    ml.get_meta(request.user),
        'n_entries':  DailyEntry.objects.filter(user=request.user).count(),
    })


@login_required
def train_model(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'POST only'}, status=405)
    return JsonResponse(ml.train(request.user))


@login_required
def predict(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'POST only'}, status=405)
    try:
        data = json.loads(request.body)
    except Exception:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)

    f  = int(data.get('focus', 7))
    en = int(data.get('energy', 7))
    d  = int(data.get('distraction', 3))
    h  = float(data.get('hours', 3))
    t  = int(data.get('tasks', 4))
    sh = int(data.get('start_hour', 9))

    peak = ml.get_peak_hour(request.user)
    return JsonResponse({
        'score':         ml.predict_score(request.user, f, en, d, h, t, sh),
        'false_risk':    ml.predict_false_prod(request.user, f, en, d, h, t, sh),
        'peak_hour':     peak['best_hour'] if peak else None,
        'best_hour_avg': peak['hour_avgs'].get(peak['best_hour']) if peak else None,
        'trained':       ml.is_trained(request.user),
    })
