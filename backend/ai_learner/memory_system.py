# backend/ai_learner/memory_system.py
# SM-2 Spaced Repetition algorithm for persistent mistake memory.

from datetime import datetime, timedelta
from services.db import query_one, query_all, execute


def calculate_sm2(interval_days, ease_factor, quality):
    """Pure SM-2 step calculation. Returns (new_interval_days, new_ease_factor)."""
    q = max(0, min(5, int(quality)))
    ef = float(ease_factor or 2.5)
    interval = int(interval_days or 1)

    if q < 3:
        new_interval = 1
        new_ef = max(1.3, ef - 0.2)
    else:
        if interval <= 1:
            new_interval = 6
        elif interval == 6:
            new_interval = 15
        else:
            new_interval = max(1, round(interval * ef))
        new_ef = max(1.3, ef + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02)))

    return new_interval, round(new_ef, 4)


def record_mistake(user_id, item_key, wrong_answer='', correct_answer='', item_type='grammar_rule'):
    """Logs or updates a mistake in mistake_memory, due immediately for review."""
    existing = query_one(
        'SELECT id, times_wrong FROM mistake_memory WHERE user_id = %s AND item_key = %s LIMIT 1',
        (user_id, item_key),
    )
    now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    if existing:
        execute(
            'UPDATE mistake_memory SET times_wrong = %s, wrong_answer = %s, correct_answer = %s, '
            'next_review_at = %s, interval_days = 1 WHERE id = %s',
            (existing['times_wrong'] + 1, wrong_answer, correct_answer, now_str, existing['id']),
        )
        return existing['id']

    return execute(
        'INSERT INTO mistake_memory (user_id, item_type, item_key, wrong_answer, correct_answer, '
        'times_wrong, next_review_at, interval_days, ease_factor, last_reviewed) '
        'VALUES (%s, %s, %s, %s, %s, 1, %s, 1, 2.5, %s)',
        (user_id, item_type, item_key, wrong_answer, correct_answer, now_str, now_str),
        return_id=True,
    )


def get_due_reviews(user_id, as_of=None):
    """Returns all items due on or before as_of (defaults to now)."""
    cutoff = (as_of or datetime.now()).strftime('%Y-%m-%d %H:%M:%S')
    return query_all(
        'SELECT id, item_type, item_key, wrong_answer, correct_answer, times_wrong, '
        'interval_days, ease_factor, next_review_at '
        'FROM mistake_memory WHERE user_id = %s AND next_review_at <= %s '
        'ORDER BY times_wrong DESC, next_review_at ASC',
        (user_id, cutoff),
    )


def process_review(memory_id, quality, user_id=None, now=None):
    """Updates SM-2 interval_days, ease_factor, and next_review_at."""
    if user_id is not None:
        row = query_one(
            'SELECT id, interval_days, ease_factor FROM mistake_memory WHERE id = %s AND user_id = %s',
            (memory_id, user_id),
        )
    else:
        row = query_one(
            'SELECT id, interval_days, ease_factor FROM mistake_memory WHERE id = %s',
            (memory_id,),
        )
    if not row:
        return None

    new_interval, new_ef = calculate_sm2(row['interval_days'], row['ease_factor'], quality)
    base_time = now or datetime.now()
    next_review = (base_time + timedelta(days=new_interval)).strftime('%Y-%m-%d %H:%M:%S')
    reviewed_at = base_time.strftime('%Y-%m-%d %H:%M:%S')

    execute(
        'UPDATE mistake_memory SET interval_days = %s, ease_factor = %s, next_review_at = %s, last_reviewed = %s WHERE id = %s',
        (new_interval, new_ef, next_review, reviewed_at, memory_id),
    )
    return {
        'id': memory_id,
        'interval_days': new_interval,
        'ease_factor': new_ef,
        'next_review_at': next_review,
    }
