# backend/ai_learner/predictor.py
# Badge & milestone prediction engine.

from services.db import query_one, query_all, execute


def predict_next_milestone(user_id):
    pts = query_one('SELECT total_points, streak_days FROM user_points WHERE user_id = %s LIMIT 1', (user_id,))
    total_points = pts['total_points'] if pts else 0
    streak_days = pts['streak_days'] if pts else 0

    earned_rows = query_all('SELECT badge_id FROM user_badges WHERE user_id = %s', (user_id,))
    earned_ids = {r['badge_id'] for r in earned_rows}

    badges = query_all('SELECT id, name, description, icon, threshold FROM badges ORDER BY threshold ASC')
    hm = query_one('SELECT AVG(xp_earned) AS avg_xp FROM learning_heatmap WHERE user_id = %s', (user_id,))
    avg_daily_xp = max(10.0, float(hm['avg_xp']) if hm and hm['avg_xp'] else 25.0)

    next_badge = None
    for b in badges:
        if b['id'] in earned_ids:
            continue
        if b['name'] == 'Daily Learner':
            eta = max(1, b['threshold'] - streak_days)
            next_badge = {
                'name': b['name'],
                'icon': b['icon'],
                'description': b['description'],
                'metric': 'streak_days',
                'current': streak_days,
                'target': b['threshold'],
                'estimated_days': eta,
            }
        else:
            rem = max(0, b['threshold'] - total_points)
            eta = max(1, round(rem / avg_daily_xp)) if rem > 0 else 0
            next_badge = {
                'name': b['name'],
                'icon': b['icon'],
                'description': b['description'],
                'metric': 'points',
                'current': total_points,
                'target': b['threshold'],
                'estimated_days': eta,
            }
        break

    if next_badge:
        execute(
            'INSERT INTO achievement_predictions (user_id, predicted_badge, eta_days, confidence) '
            'VALUES (%s, %s, %s, %s)',
            (user_id, next_badge['name'], next_badge['estimated_days'], 0.85),
        )
        return {
            'all_badges_earned': False,
            'next_badge': next_badge,
            'avg_daily_xp': round(avg_daily_xp, 1),
        }

    return {
        'all_badges_earned': True,
        'message': 'All badges unlocked!',
        'avg_daily_xp': round(avg_daily_xp, 1),
    }
