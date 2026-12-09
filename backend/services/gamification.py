# backend/services/gamification.py
# Points, streak, badge awarding, and leaderboard helpers.

from datetime import date, datetime
from services.db import query_one, query_all, execute
from ai_learner.heatmap import log_xp


def _ensure_user_points(user_id):
    row = query_one('SELECT id FROM user_points WHERE user_id = %s LIMIT 1', (user_id,))
    if not row:
        execute(
            'INSERT INTO user_points (user_id, total_points, streak_days, last_active) VALUES (%s, 0, 1, %s)',
            (user_id, str(date.today())),
        )


def award_points(user_id, amount, activity_type='activity'):
    _ensure_user_points(user_id)
    row = query_one('SELECT * FROM user_points WHERE user_id = %s LIMIT 1', (user_id,))
    if not row:
        return 0

    today = str(date.today())
    last = str(row.get('last_active') or '')[:10]
    streak = row.get('streak_days') or 0
    new_points = (row.get('total_points') or 0) + int(amount)

    if last == today:
        new_streak = streak
    else:
        try:
            last_date = datetime.strptime(last, '%Y-%m-%d').date() if last else None
            delta = (date.today() - last_date).days if last_date else 999
            new_streak = streak + 1 if delta == 1 else 1
        except ValueError:
            new_streak = 1

    execute(
        'UPDATE user_points SET total_points = %s, streak_days = %s, last_active = %s WHERE user_id = %s',
        (new_points, new_streak, today, user_id),
    )
    execute(
        'INSERT INTO learning_sessions (user_id, activity_type, xp_earned) VALUES (%s, %s, %s)',
        (user_id, activity_type, int(amount)),
    )
    log_xp(user_id, int(amount))
    _check_badges(user_id, new_points, new_streak)
    return new_points


def _check_badges(user_id, points, streak):
    earned_rows = query_all('SELECT badge_id FROM user_badges WHERE user_id = %s', (user_id,))
    earned_ids = {r['badge_id'] for r in earned_rows}
    badges = query_all('SELECT * FROM badges')

    for b in badges:
        if b['id'] in earned_ids:
            continue
        if b['name'] == 'Daily Learner' and streak >= b['threshold']:
            execute('INSERT INTO user_badges (user_id, badge_id) VALUES (%s, %s)', (user_id, b['id']))
        elif b['name'] != 'Daily Learner' and points >= b['threshold']:
            execute('INSERT INTO user_badges (user_id, badge_id) VALUES (%s, %s)', (user_id, b['id']))


def award_action_points(user_id, action):
    point_map = {
        'generate': 5,
        'save': 10,
        'grammar_check': 15,
        'dialogue_practice': 10,
        'quiz_complete': 20,
    }
    return award_points(user_id, point_map.get(action, 5), activity_type=action)


def get_dashboard_stats(user_id):
    _ensure_user_points(user_id)
    pts = query_one('SELECT total_points, streak_days FROM user_points WHERE user_id = %s LIMIT 1', (user_id,)) or {}
    saved_cnt = (query_one('SELECT COUNT(*) AS c FROM saved_sentences WHERE user_id = %s', (user_id,)) or {}).get('c', 0)
    quiz_cnt = (query_one('SELECT COUNT(*) AS c FROM quiz_results WHERE user_id = %s', (user_id,)) or {}).get('c', 0)
    quizzes = query_all('SELECT score, total FROM quiz_results WHERE user_id = %s AND total > 0', (user_id,))
    avg_score = round(sum(q['score'] / q['total'] * 100 for q in quizzes) / len(quizzes), 1) if quizzes else 0.0

    earned_badges = query_all(
        'SELECT b.name, b.description, b.icon, ub.earned_at '
        'FROM user_badges ub JOIN badges b ON ub.badge_id = b.id '
        'WHERE ub.user_id = %s ORDER BY ub.earned_at DESC',
        (user_id,),
    )
    quiz_history = query_all(
        'SELECT quiz_type, score, total, taken_at FROM quiz_results WHERE user_id = %s ORDER BY taken_at DESC LIMIT 5',
        (user_id,),
    )

    return {
        'total_points': pts.get('total_points', 0),
        'streak_days': pts.get('streak_days', 0),
        'saved_count': saved_cnt,
        'quiz_count': quiz_cnt,
        'avg_score': avg_score,
        'badges': earned_badges,
        'quiz_history': quiz_history,
    }


def get_leaderboard(limit=10):
    return query_all(
        'SELECT u.username, up.total_points, up.streak_days '
        'FROM user_points up JOIN users u ON up.user_id = u.id '
        'ORDER BY up.total_points DESC LIMIT %s',
        (limit,),
    )
