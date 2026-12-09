# tests/test_phase6_sm2.py
import os
import sys
from datetime import datetime, timedelta
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'backend')))


@pytest.fixture
def phase6_client(monkeypatch, tmp_path):
    from config import Config
    monkeypatch.setattr(Config, 'DATABASE_URL', '')
    monkeypatch.setattr(Config, 'SQLITE_PATH', str(tmp_path / 'phase6_test.db'))
    monkeypatch.setattr(Config, 'GEMINI_API_KEY', '')

    from app import create_app
    app = create_app()
    app.config['TESTING'] = True
    with app.test_client() as c:
        yield c


def test_sm2_intervals_sequence():
    from ai_learner.memory_system import calculate_sm2

    # Quality >= 3 progression: 1 -> 6 -> 15 -> scaled
    i1, ef1 = calculate_sm2(1, 2.5, 5)
    assert i1 == 6 and ef1 >= 2.5

    i2, ef2 = calculate_sm2(i1, ef1, 4)
    assert i2 == 15

    i3, ef3 = calculate_sm2(i2, ef2, 4)
    assert i3 > 15

    # Quality < 3 resets interval to 1 and lowers ease factor (min 1.3)
    i_fail, ef_fail = calculate_sm2(15, 2.5, 1)
    assert i_fail == 1
    assert ef_fail == 2.3


def test_heatmap_returns_365_days(phase6_client):
    res = phase6_client.get('/api/heatmap')
    assert res.status_code == 200
    data = res.get_json()
    assert data['total_days'] == 365
    assert len(data['days']) == 365


def test_quiz_wrong_answer_feeds_due_next_day(phase6_client):
    # Submit a quiz with 1 wrong answer
    res = phase6_client.post('/api/submit_quiz', json={
        'quiz_type': 'grammar',
        'score': 4,
        'total': 5,
        'wrong_items': [{
            'concept': 'past_tense',
            'question': 'Past tense of குடி for நான்?',
            'wrong_answer': 'குடிக்கிறேன்',
            'correct_answer': 'குடித்தேன்',
        }],
    })
    assert res.status_code == 200

    # Verify it appears in /api/memory/due immediately
    due_now = phase6_client.get('/api/memory/due').get_json()
    assert len(due_now) >= 1
    mid = due_now[0]['id']

    # Process review with quality=1 (reset interval_days=1, next_review_at = +1 day)
    r_rev = phase6_client.post('/api/memory/review', json={'id': mid, 'quality': 1})
    assert r_rev.status_code == 200
    assert r_rev.get_json()['interval_days'] == 1

    # Not due right now, but due tomorrow (simulated date + 1 day + 1 minute)
    from ai_learner.memory_system import get_due_reviews
    from services.auth import get_current_user_id
    with phase6_client.application.test_request_context():
        uid = get_current_user_id()
    assert len(get_due_reviews(uid, as_of=datetime.now())) == 0
    assert len(get_due_reviews(uid, as_of=datetime.now() + timedelta(days=1, minutes=1))) == 1
