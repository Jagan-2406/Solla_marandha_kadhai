# tests/test_routes.py
import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'backend')))


@pytest.fixture
def client(monkeypatch, tmp_path):
    from config import Config
    monkeypatch.setattr(Config, 'DATABASE_URL', '')
    monkeypatch.setattr(Config, 'SQLITE_PATH', str(tmp_path / 'routes_test.db'))
    monkeypatch.setattr(Config, 'GEMINI_API_KEY', '')
    monkeypatch.setattr(Config, 'AUDIO_CACHE_DIR', str(tmp_path / 'audio_cache'))

    from app import create_app
    app = create_app()
    app.config['TESTING'] = True
    with app.test_client() as c:
        yield c


def test_all_pages_return_200(client):
    pages = [
        '/', '/vocabulary', '/dialogues', '/quiz', '/grammar', '/saved',
        '/chatbot', '/story', '/conversation', '/pronunciation', '/debate',
        '/writing', '/literature', '/emotion', '/avatar', '/battle',
        '/revision', '/dashboard', '/profile_dashboard', '/learning_path',
        '/heatmap', '/daily_goals', '/teacher', '/login', '/register'
    ]
    for p in pages:
        res = client.get(p)
        assert res.status_code == 200, f'Page {p} failed with {res.status_code}'


def test_phase1_to_3_routes(client, monkeypatch):
    # Unsupported verb returns 400 with clear message
    r_bad = client.post('/generate', json={'noun': 'பால்', 'verb': 'தெரியாதவினை'})
    assert r_bad.status_code == 400
    assert 'not supported yet' in r_bad.get_json()['error']

    # Valid statement
    r_ok = client.post('/generate', json={'noun': 'பால்', 'verb': 'குடி', 'tense': 'present', 'gender': 'first'})
    assert r_ok.status_code == 200
    assert r_ok.get_json()['output'] == 'நான் பால் குடிக்கிறேன்'

    # Vocabulary & Saved CRUD
    assert len(client.get('/api/vocabulary?category=noun').get_json()) >= 60
    r_save = client.post('/save', json={'sentence': 'நான் பால் குடிக்கிறேன்', 'sentence_type': 'statement', 'tense': 'present'})
    assert r_save.status_code == 200
    sid = r_save.get_json()['id']
    assert client.delete(f'/api/saved/{sid}').status_code == 200

    # TTS validation (empty & oversize)
    assert client.post('/tts', json={'text': ''}).status_code == 400
    assert client.post('/tts', json={'text': 'அ' * 600}).status_code == 400


def test_phase4_ai_degradation_and_json_parser(client):
    from services.gemini_service import parse_ai_json

    # Graceful degradation without GEMINI_API_KEY (HTTP 200, ai_available: False)
    for endpoint, payload in [
        ('/variations', {'sentence': 'நான் பால் குடிக்கிறேன்'}),
        ('/chat', {'message': 'What is வணக்கம்?'}),
        ('/check_grammar', {'text': 'நான் பால் குடிக்கிறேன்'}),
        ('/generate_quiz', {'type': 'vocab'}),
    ]:
        res = client.post(endpoint, json=payload)
        assert res.status_code == 200
        assert res.get_json()['ai_available'] is False

    # parse_ai_json strips fences & validates keys
    fenced = 'Sure! Here is JSON:\n```json\n{"corrected": "நான்", "explanation": "ok"}\n```'
    parsed, err = parse_ai_json(fenced, required_keys=['corrected', 'explanation'])
    assert err is None
    assert parsed['corrected'] == 'நான்'
