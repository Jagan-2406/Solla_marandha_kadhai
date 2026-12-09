# backend/ai_learner/recommender.py
# Next-activity recommendation engine.

from ai_learner.daily_goals import get_today_goal
from ai_learner.memory_system import get_due_reviews
from ai_learner.weakness_detector import get_ranked_weaknesses


def recommend_next_activity(user_id):
    due = get_due_reviews(user_id)
    if due:
        return {
            'activity': 'revision',
            'title': f'Review {len(due)} Due Mistake Card(s)',
            'reason': 'Spaced repetition items are due now for maximum retention.',
            'route': '/revision',
            'estimated_xp': len(due) * 15,
        }

    weaknesses = get_ranked_weaknesses(user_id)
    if weaknesses:
        top = weaknesses[0]
        return {
            'activity': 'grammar',
            'title': f"Practice: {top['grammar_concept']}",
            'reason': f"Detected {top['error_count']} recent mistake(s) in this concept.",
            'route': '/grammar',
            'estimated_xp': 20,
        }

    goal = get_today_goal(user_id)
    remaining = max(0, goal['target_xp'] - goal['earned_xp'])
    if remaining > 0:
        return {
            'activity': 'conversation',
            'title': 'Conversation Simulator Practice',
            'reason': f'Earn {remaining} more XP to complete today\'s daily goal.',
            'route': '/conversation',
            'estimated_xp': 15,
        }

    return {
        'activity': 'story',
        'title': 'Read an AI Tamil Story',
        'reason': 'Daily goal complete! Reinforce vocabulary with level-calibrated reading.',
        'route': '/story',
        'estimated_xp': 25,
    }
