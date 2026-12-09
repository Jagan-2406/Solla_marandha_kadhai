# backend/ai_learner/scheduler.py
# 7-day spaced-repetition revision calendar.

from datetime import date, timedelta
from services.db import query_all


def get_weekly_schedule(user_id):
    rows = query_all(
        'SELECT item_key, next_review_at, interval_days FROM mistake_memory '
        'WHERE user_id = %s ORDER BY next_review_at ASC',
        (user_id,),
    )
    today = date.today()
    calendar = {
        str(today + timedelta(days=i)): {'date': str(today + timedelta(days=i)), 'due_items': [], 'count': 0}
        for i in range(7)
    }

    for r in rows:
        raw_dt = str(r.get('next_review_at') or '')[:10]
        target_day = str(today) if (not raw_dt or raw_dt <= str(today)) else raw_dt
        if target_day in calendar:
            calendar[target_day]['due_items'].append({
                'item_key': r['item_key'],
                'interval_days': r['interval_days'],
            })
            calendar[target_day]['count'] += 1

    return list(calendar.values())
