# backend/ai_learner/weakness_detector.py
# Grammar weakness tracking and automatic mistake-feeding bridge.

from datetime import datetime
from services.db import query_one, query_all, execute
from ai_learner.memory_system import record_mistake


def record_weakness(user_id, concept):
    clean = (concept or '').strip()
    if not clean:
        return
    row = query_one(
        'SELECT id, error_count FROM grammar_weakness_log WHERE user_id = %s AND grammar_concept = %s AND resolved = FALSE LIMIT 1',
        (user_id, clean),
    )
    now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    if row:
        new_count = row['error_count'] + 1
        severity = min(1.0, round(0.2 * new_count, 2))
        execute(
            'UPDATE grammar_weakness_log SET error_count = %s, severity = %s, last_error_at = %s WHERE id = %s',
            (new_count, severity, now_str, row['id']),
        )
    else:
        execute(
            'INSERT INTO grammar_weakness_log (user_id, grammar_concept, error_count, severity, resolved, last_error_at) '
            'VALUES (%s, %s, 1, 0.2, FALSE, %s)',
            (user_id, clean, now_str),
        )


def get_ranked_weaknesses(user_id):
    return query_all(
        'SELECT id, grammar_concept, error_count, severity, last_error_at '
        'FROM grammar_weakness_log WHERE user_id = %s AND resolved = FALSE '
        'ORDER BY error_count DESC, severity DESC',
        (user_id,),
    )


def resolve_weakness(user_id, concept):
    execute(
        'UPDATE grammar_weakness_log SET resolved = TRUE WHERE user_id = %s AND grammar_concept = %s',
        (user_id, concept),
    )


def log_activity_mistake(user_id, concept, item_key, wrong_answer='', correct_answer='', item_type='grammar_rule'):
    """Feeds mistakes from quizzes, grammar checker, conversation, and writing into both Phase 6 tables."""
    record_weakness(user_id, concept)
    return record_mistake(user_id, item_key, wrong_answer, correct_answer, item_type=item_type)
