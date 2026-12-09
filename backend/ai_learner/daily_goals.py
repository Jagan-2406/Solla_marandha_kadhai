# backend/ai_learner/daily_goals.py
# Daily XP goals management.

from datetime import date
from services.db import query_one, execute


def get_today_goal(user_id):
    today = str(date.today())
    row = query_one(
        'SELECT target_xp, earned_xp, goal_type, completed, streak_bonus FROM daily_goals WHERE user_id = %s AND goal_date = %s LIMIT 1',
        (user_id, today),
    )
    if row:
        row['completed'] = bool(row['completed'])
        return row
    return {
        'target_xp': 50,
        'earned_xp': 0,
        'goal_type': 'mixed',
        'completed': False,
        'streak_bonus': 0,
    }


def update_goal_xp(user_id, xp_delta=0, target_xp=None, goal_type=None):
    today = str(date.today())
    existing = query_one(
        'SELECT id, target_xp, earned_xp, goal_type FROM daily_goals WHERE user_id = %s AND goal_date = %s LIMIT 1',
        (user_id, today),
    )
    if existing:
        new_target = int(target_xp) if target_xp is not None else existing['target_xp']
        new_earned = existing['earned_xp'] + int(xp_delta)
        new_type = goal_type or existing['goal_type']
        completed = new_earned >= new_target
        execute(
            'UPDATE daily_goals SET target_xp = %s, earned_xp = %s, goal_type = %s, completed = %s WHERE id = %s',
            (new_target, new_earned, new_type, completed, existing['id']),
        )
    else:
        new_target = int(target_xp) if target_xp is not None else 50
        new_earned = int(xp_delta)
        new_type = goal_type or 'mixed'
        completed = new_earned >= new_target
        execute(
            'INSERT INTO daily_goals (user_id, goal_date, target_xp, earned_xp, goal_type, completed) '
            'VALUES (%s, %s, %s, %s, %s, %s)',
            (user_id, today, new_target, new_earned, new_type, completed),
        )
    return get_today_goal(user_id)
