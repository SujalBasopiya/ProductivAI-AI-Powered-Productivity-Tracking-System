"""
ProductivAI — ML Module
========================
Three simple models trained on the user's own DailyEntry data.

Model 1 — Linear Regression    : predict tomorrow's productivity score
Model 2 — Logistic Regression  : classify false-productivity risk (%)
Model 3 — Peak Hour lookup     : best start hour from history averages

Models saved per-user as pickle files: media/models/<user_id>/
"""

import os
import pickle
from pathlib import Path

from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline

BASE_DIR  = Path(__file__).resolve().parent.parent
MODEL_DIR = BASE_DIR / 'media' / 'models'


# ── helpers ───────────────────────────────────────────────────────────────────

def _path(user_id, name):
    d = MODEL_DIR / str(user_id)
    d.mkdir(parents=True, exist_ok=True)
    return d / f'{name}.pkl'

def _save(obj, p):
    with open(p, 'wb') as f: pickle.dump(obj, f)

def _load(p):
    if not Path(p).exists(): return None
    with open(p, 'rb') as f: return pickle.load(f)

def _rows(entries):
    X, y_score, y_false = [], [], []
    for e in entries:
        h = e.start_time.hour if e.start_time else 9
        X.append([e.focus, e.energy, e.distraction, e.hours, e.tasks_completed, h])
        y_score.append(e.prod_score)
        y_false.append(1 if (e.hours >= 6 and e.tasks_completed <= 1) else 0)
    return X, y_score, y_false


# ── train ─────────────────────────────────────────────────────────────────────

MIN_ENTRIES = 5


def train(user):
    from .models import DailyEntry
    entries = list(DailyEntry.objects.filter(user=user).order_by('date'))

    if len(entries) < MIN_ENTRIES:
        return {'trained': False,
                'reason': f'Need at least {MIN_ENTRIES} entries (you have {len(entries)}).'}

    X, y_score, y_false = _rows(entries)

    # Model 1 — Linear Regression (predict score)
    lr = Pipeline([('sc', StandardScaler()), ('m', LinearRegression())])
    lr.fit(X, y_score)
    _save(lr, _path(user.id, 'score_regressor'))
    r2 = lr.score(X, y_score)

    # Model 2 — Logistic Regression (false-productivity classifier)
    clf_result = {}
    if len(set(y_false)) >= 2:
        clf = Pipeline([('sc', StandardScaler()), ('m', LogisticRegression(max_iter=500))])
        clf.fit(X, y_false)
        _save(clf, _path(user.id, 'false_prod_classifier'))
        clf_result = {'trained': True, 'accuracy': round(clf.score(X, y_false) * 100, 1)}
    else:
        clf_result = {'trained': False,
                      'reason': 'No false-productivity sessions yet to learn from.'}

    # Model 3 — Peak hour average
    from collections import defaultdict
    hd = defaultdict(lambda: {'total': 0, 'count': 0})
    for e in entries:
        h = e.start_time.hour
        hd[h]['total'] += e.prod_score
        hd[h]['count'] += 1
    avgs     = {h: round(v['total'] / v['count'], 1) for h, v in hd.items()}
    best     = max(avgs, key=avgs.get)
    _save({'hour_avgs': avgs, 'best_hour': best}, _path(user.id, 'peak_hour'))
    _save({'n_entries': len(entries)},             _path(user.id, 'meta'))

    return {
        'trained':    True,
        'n_entries':  len(entries),
        'r2':         round(r2, 3),
        'r2_pct':     round(r2 * 100, 1),
        'classifier': clf_result,
        'best_hour':  best,
        'best_hour_avg': avgs[best],
    }


# ── predict ───────────────────────────────────────────────────────────────────

def predict_score(user, focus, energy, distraction, hours, tasks, start_hour):
    pipe = _load(_path(user.id, 'score_regressor'))
    if pipe is None: return None
    val = pipe.predict([[focus, energy, distraction, hours, tasks, start_hour]])[0]
    return max(0, round(float(val), 1))


def predict_false_prod(user, focus, energy, distraction, hours, tasks, start_hour):
    pipe = _load(_path(user.id, 'false_prod_classifier'))
    if pipe is None: return None
    proba = pipe.predict_proba([[focus, energy, distraction, hours, tasks, start_hour]])[0]
    return round(float(proba[1]) * 100, 1)


def get_peak_hour(user):
    return _load(_path(user.id, 'peak_hour'))

def get_meta(user):
    return _load(_path(user.id, 'meta'))

def is_trained(user):
    return _path(user.id, 'score_regressor').exists()
