# backend/ai_learner/difficulty.py
# Dynamic difficulty adjustment based on recent accuracy.

from datetime import datetime
from services.db import query_one, query_all, execute


def adjust_difficulty(user_id, recent_accuracy=None):
    if recent_accuracy is None:
        rows = query_all(
            'SELECT score, total FROM quiz_results WHERE user_id = %s ORDER BY taken_at DESC LIMIT 5',
            (user_id,),
        )
        if rows:
            recent_accuracy = sum(float(r['score']) / max(r['total'], 1) * 100 for r in rows) / len(rows)
        else:
            recent_accuracy = 50.0
    else:
        recent_accuracy = float(recent_accuracy)

    if recent_accuracy >= 85.0:
        skill_level = 'advanced'
        quiz_difficulty = 'hard'
    elif recent_accuracy >= 60.0:
        skill_level = 'intermediate'
        quiz_difficulty = 'medium'
    else:
        skill_level = 'beginner'
        quiz_difficulty = 'easy'

    now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    existing = query_one('SELECT user_id FROM learner_profiles WHERE user_id = %s', (user_id,))
    if existing:
        execute(
            'UPDATE learner_profiles SET skill_level = %s, avg_accuracy = %s, last_profiled_at = %s WHERE user_id = %s',
            (skill_level, round(recent_accuracy, 1), now_str, user_id),
        )
    else:
        execute(
            'INSERT INTO learner_profiles (user_id, skill_level, dominant_weakness, avg_accuracy, learning_velocity, last_profiled_at) '
            'VALUES (%s, %s, %s, %s, 1.0, %s)',
            (user_id, skill_level, 'None detected yet.', round(recent_accuracy, 1), now_str),
        )

    return {
        'user_id': user_id,
        'skill_level': skill_level,
        'recommended_difficulty': quiz_difficulty,
        'recent_accuracy': round(recent_accuracy, 1),
    }
