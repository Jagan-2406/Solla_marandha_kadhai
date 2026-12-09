# backend/ai_learner/profiler.py
# AI Learner Profiling engine (runs on background thread or on demand).

import json
import threading
from datetime import datetime

from services.db import query_one, query_all, execute
from services.gemini_service import ask_gemini


def get_profile(user_id):
    row = query_one(
        'SELECT user_id, skill_level, dominant_weakness, total_sessions, avg_accuracy, '
        'learning_velocity, preferred_topic, last_profiled_at '
        'FROM learner_profiles WHERE user_id = %s LIMIT 1',
        (user_id,),
    )
    if row:
        return row
    return {
        'user_id': user_id,
        'skill_level': 'beginner',
        'dominant_weakness': 'No weaknesses logged yet.',
        'total_sessions': 0,
        'avg_accuracy': 0.0,
        'learning_velocity': 1.0,
        'preferred_topic': 'Basic SOV Sentences',
    }


def build_profile(user_id):
    pts = query_one('SELECT total_points, streak_days FROM user_points WHERE user_id = %s LIMIT 1', (user_id,))
    points = pts['total_points'] if pts else 0
    streak = pts['streak_days'] if pts else 0

    quizzes = query_all('SELECT score, total FROM quiz_results WHERE user_id = %s', (user_id,))
    sessions = query_all('SELECT id FROM learning_sessions WHERE user_id = %s', (user_id,))
    weaknesses = query_all(
        'SELECT grammar_concept, error_count FROM grammar_weakness_log '
        'WHERE user_id = %s AND resolved = FALSE ORDER BY error_count DESC LIMIT 5',
        (user_id,),
    )
    mistakes = query_all(
        'SELECT item_key, times_wrong FROM mistake_memory WHERE user_id = %s ORDER BY times_wrong DESC LIMIT 5',
        (user_id,),
    )

    avg_score = 0.0
    if quizzes:
        avg_score = round(sum(float(q['score']) / max(q['total'], 1) * 100 for q in quizzes) / len(quizzes), 1)

    summary = {
        'total_points': points,
        'streak_days': streak,
        'total_sessions': len(sessions),
        'quiz_count': len(quizzes),
        'avg_quiz_accuracy_percent': avg_score,
        'top_mistakes': [{'item': m['item_key'], 'errors': m['times_wrong']} for m in mistakes],
        'active_weaknesses': [w['grammar_concept'] for w in weaknesses],
    }

    prompt = (
        f"Analyze this Tamil learner summary: {json.dumps(summary, ensure_ascii=False)}. "
        "Return JSON with keys: skill_level ('beginner'|'intermediate'|'advanced'), "
        "dominant_weakness (1 sentence), learning_velocity (0.0-10.0), recommended_next_topic."
    )
    ai_res = ask_gemini(
        prompt,
        system_prompt='You are an expert Tamil teacher. Respond strictly in JSON.',
        max_tokens=300,
        user_id=user_id,
        expect_json=True,
        required_keys=['skill_level', 'dominant_weakness', 'learning_velocity', 'recommended_next_topic'],
    )

    if ai_res.get('ai_available'):
        profile = ai_res['data']
    else:
        top_w = weaknesses[0]['grammar_concept'] if weaknesses else 'Present & past tense verb suffixes'
        profile = {
            'skill_level': 'beginner' if avg_score < 60 else ('intermediate' if avg_score < 85 else 'advanced'),
            'dominant_weakness': f'Focus area: {top_w}',
            'learning_velocity': round(float(min(10.0, max(1.0, streak * 1.5 + len(quizzes) * 0.5))), 1),
            'recommended_next_topic': top_w,
        }

    now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    existing = query_one('SELECT user_id FROM learner_profiles WHERE user_id = %s', (user_id,))
    if existing:
        execute(
            'UPDATE learner_profiles SET skill_level = %s, dominant_weakness = %s, total_sessions = %s, '
            'avg_accuracy = %s, learning_velocity = %s, preferred_topic = %s, last_profiled_at = %s '
            'WHERE user_id = %s',
            (
                profile['skill_level'],
                profile['dominant_weakness'],
                len(sessions),
                avg_score,
                float(profile['learning_velocity']),
                profile.get('recommended_next_topic', 'SOV Order'),
                now_str,
                user_id,
            ),
        )
    else:
        execute(
            'INSERT INTO learner_profiles (user_id, skill_level, dominant_weakness, total_sessions, '
            'avg_accuracy, learning_velocity, preferred_topic, last_profiled_at) '
            'VALUES (%s, %s, %s, %s, %s, %s, %s, %s)',
            (
                user_id,
                profile['skill_level'],
                profile['dominant_weakness'],
                len(sessions),
                avg_score,
                float(profile['learning_velocity']),
                profile.get('recommended_next_topic', 'SOV Order'),
                now_str,
            ),
        )
    return {**profile, 'avg_accuracy': avg_score, 'ai_available': ai_res.get('ai_available', False)}


def build_profile_async(user_id):
    """Spawns a background thread to rebuild the learner profile off the request thread."""
    t = threading.Thread(target=build_profile, args=(user_id,), daemon=True)
    t.start()
    return {'status': 'building_in_background', 'user_id': user_id}
