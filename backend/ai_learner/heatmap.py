# backend/ai_learner/heatmap.py
# 365-day activity heatmap logger and query helper.

from datetime import date, timedelta
from services.db import query_one, query_all, execute
from ai_learner.daily_goals import update_goal_xp


def _compute_intensity(xp):
    if xp <= 0:
        return 0
    if xp < 20:
        return 1
    if xp < 50:
        return 2
    if xp < 100:
        return 3
    return 4


def log_xp(user_id, amount, sessions=1):
    today = str(date.today())
    existing = query_one(
        'SELECT id, xp_earned, sessions FROM learning_heatmap WHERE user_id = %s AND activity_date = %s LIMIT 1',
        (user_id, today),
    )
    if existing:
        new_xp = existing['xp_earned'] + int(amount)
        new_sessions = (existing['sessions'] or 0) + int(sessions)
        intensity = _compute_intensity(new_xp)
        execute(
            'UPDATE learning_heatmap SET xp_earned = %s, sessions = %s, intensity = %s WHERE id = %s',
            (new_xp, new_sessions, intensity, existing['id']),
        )
    else:
        intensity = _compute_intensity(int(amount))
        execute(
            'INSERT INTO learning_heatmap (user_id, activity_date, xp_earned, sessions, intensity) '
            'VALUES (%s, %s, %s, %s, %s)',
            (user_id, today, int(amount), int(sessions), intensity),
        )
    update_goal_xp(user_id, xp_delta=int(amount))


def get_heatmap_data(user_id, days=365):
    """Returns 365 days of activity data (days list + date-keyed lookup)."""
    rows = query_all(
        'SELECT activity_date, xp_earned, sessions, intensity FROM learning_heatmap '
        'WHERE user_id = %s ORDER BY activity_date ASC',
        (user_id,),
    )
    by_date = {
        str(r['activity_date'])[:10]: {
            'xp': r['xp_earned'],
            'sessions': r['sessions'] or 0,
            'intensity': r['intensity'],
        }
        for r in rows
    }

    today = date.today()
    series = []
    for offset in range(days - 1, -1, -1):
        d_str = str(today - timedelta(days=offset))
        entry = by_date.get(d_str, {'xp': 0, 'sessions': 0, 'intensity': 0})
        series.append({'date': d_str, **entry})

    return {'days': series, 'by_date': by_date, 'total_days': len(series)}
