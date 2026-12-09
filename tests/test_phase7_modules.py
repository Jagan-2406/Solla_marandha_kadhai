# tests/test_phase7_modules.py
import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'backend')))


@pytest.fixture
def app_and_client(monkeypatch, tmp_path):
    from config import Config
    monkeypatch.setattr(Config, 'DATABASE_URL', '')
    monkeypatch.setattr(Config, 'SQLITE_PATH', str(tmp_path / 'phase7_test.db'))
    monkeypatch.setattr(Config, 'GEMINI_API_KEY', '')

    from app import create_app, socketio
    app = create_app()
    app.config['TESTING'] = True
    return app, socketio, app.test_client()


def test_phase7_smoke_routes(app_and_client):
    _, _, client = app_and_client

    # Pronunciation (no Google Cloud creds needed)
    r_pron = client.post('/api/pronunciation/evaluate', json={
        'target_sentence': 'நான் தமிழ் படிக்கிறேன்',
        'spoken_transcript': 'நான் தமிழ் படிக்கிறேன்',
    })
    assert r_pron.status_code == 200
    assert r_pron.get_json()['score'] == 100

    # Literature verified items
    lit = client.get('/api/literature').get_json()
    assert len(lit) >= 5
    r_lit = client.post('/api/literature/analyse', json={'id': lit[0]['id']})
    assert r_lit.status_code == 200

    # AI routes degrade gracefully without key
    for ep, body in [
        ('/api/story/generate', {'age': 'child', 'skill': 'beginner', 'genre': 'moral'}),
        ('/api/conversation/start', {'scenario': 'school'}),
        ('/api/writing/analyse', {'text': 'நான் பள்ளிக்குச் சென்றேன்.'}),
        ('/api/debate/turn', {'topic': 'Tamil', 'argument': 'தமிழ் செம்மொழி.'}),
        ('/api/emotion/transform', {'sentence': 'இங்கே வா', 'register': 'formal'}),
    ]:
        r = client.post(ep, json=body)
        assert r.status_code == 200
        assert r.get_json()['ai_available'] is False

    # Offline bundle + sync
    assert 'vocabulary' in client.get('/api/offline/bundle').get_json()
    r_sync = client.post('/api/offline/sync', json={
        'items': [{'action_type': 'save_sentence', 'payload': {'sentence': 'நான் பால் குடிக்கிறேன்'}}]
    })
    assert r_sync.status_code == 200
    assert r_sync.get_json()['count'] == 1


def test_two_concurrent_socketio_players_battle(app_and_client):
    app, socketio, http_client = app_and_client

    # Host creates room via REST
    r_join = http_client.post('/api/battle/join', json={'username': 'Arun'})
    assert r_join.status_code == 200
    room_code = r_join.get_json()['room_code']

    sio1 = socketio.test_client(app)
    sio2 = socketio.test_client(app)
    assert sio1.is_connected() and sio2.is_connected()

    sio1.emit('join_battle', {'room_code': room_code, 'username': 'Arun'})
    sio2.emit('join_battle', {'room_code': room_code, 'username': 'Priya'})

    sio1.emit('start_battle', {'room_code': room_code})
    sio1.emit('submit_answer', {'room_code': room_code, 'username': 'Arun', 'answer': 'B'})
    sio2.emit('submit_answer', {'room_code': room_code, 'username': 'Priya', 'answer': 'A'})

    received1 = sio1.get_received()
    event_names = [e['name'] for e in received1]
    assert 'player_joined' in event_names
    assert 'battle_question' in event_names
    assert 'answer_result' in event_names

    status = http_client.get(f'/api/battle/status?room_code={room_code}').get_json()
    scores = {p['username']: p['score'] for p in status['players']}
    assert scores['Arun'] == 100
    assert scores['Priya'] == 0

    sio1.disconnect()
    sio2.disconnect()
