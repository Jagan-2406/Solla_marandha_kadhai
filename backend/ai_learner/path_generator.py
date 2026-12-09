# backend/ai_learner/path_generator.py
# Personalised learning path builder persisted in learning_paths.

import json
from services.db import query_one, query_all, execute


def generate_learning_path(user_id):
    weaknesses = query_all(
        'SELECT grammar_concept, error_count FROM grammar_weakness_log '
        'WHERE user_id = %s AND resolved = FALSE ORDER BY error_count DESC',
        (user_id,),
    )

    stages = [
        {
            'stage': 1,
            'title': 'Subject-Object-Verb (SOV) Order',
            'description': 'Master foundational Tamil word order and pronoun matching.',
            'status': 'completed',
            'focus': 'நான் பால் குடிக்கிறேன் (I milk drink)',
            'route': '/',
        }
    ]

    if weaknesses:
        for idx, w in enumerate(weaknesses[:2], start=2):
            stages.append({
                'stage': idx,
                'title': f"Target Review: {w['grammar_concept']}",
                'description': f"Prioritized from {w['error_count']} recent error(s).",
                'status': 'in_progress' if idx == 2 else 'pending',
                'focus': f"Review {w['grammar_concept']} via Grammar Check & Revision",
                'route': '/revision',
            })
    else:
        stages.append({
            'stage': 2,
            'title': 'Verb Conjugation Suffixes',
            'description': 'Match present, past, and future tense endings to pronoun gender.',
            'status': 'in_progress',
            'focus': 'Practice -கிறேன், -த்தேன், -ப்பேன் endings',
            'route': '/grammar',
        })

    next_num = len(stages) + 1
    stages.append({
        'stage': next_num,
        'title': 'Vocabulary & Dialogue Practice',
        'description': 'Expand everyday nouns/verbs and practice real-world scenarios.',
        'status': 'pending',
        'focus': 'Explore Vocabulary Browser and Conversation Simulator',
        'route': '/conversation',
    })
    stages.append({
        'stage': next_num + 1,
        'title': 'Tamil Literature & Debate',
        'description': 'Analyze Thirukkural couplets and debate in Tamil.',
        'status': 'locked',
        'focus': 'Classical Tamil & persuasive writing',
        'route': '/literature',
    })

    execute('UPDATE learning_paths SET is_active = FALSE WHERE user_id = %s', (user_id,))
    execute(
        'INSERT INTO learning_paths (user_id, path_json, completed_steps, total_steps, is_active) '
        'VALUES (%s, %s, %s, %s, TRUE)',
        (user_id, json.dumps(stages, ensure_ascii=False), 1, len(stages)),
    )
    return stages


def get_learning_path(user_id):
    row = query_one(
        'SELECT path_json FROM learning_paths WHERE user_id = %s AND is_active = TRUE ORDER BY id DESC LIMIT 1',
        (user_id,),
    )
    if row and row.get('path_json'):
        raw = row['path_json']
        return json.loads(raw) if isinstance(raw, str) else raw
    return generate_learning_path(user_id)
