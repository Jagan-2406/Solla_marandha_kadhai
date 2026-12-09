# tests/test_db_and_auth.py
import os
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'backend')))


@pytest.fixture
def sqlite_env(monkeypatch, tmp_path):
    db_file = str(tmp_path / 'test_tamil.db')
    from config import Config
    monkeypatch.setattr(Config, 'DATABASE_URL', '')
    monkeypatch.setattr(Config, 'SQLITE_PATH', db_file)
    from seed import seed_database
    seed_database()
    return db_file


def test_idempotent_seed_counts(sqlite_env):
    from seed import seed_database
    from services.db import query_one

    # Run seed a second time — counts must not duplicate
    nouns_1 = query_one("SELECT COUNT(*) AS c FROM vocabulary WHERE category = 'noun'")['c']
    verbs_1 = query_one("SELECT COUNT(*) AS c FROM vocabulary WHERE category = 'verb'")['c']

    seed_database()

    nouns_2 = query_one("SELECT COUNT(*) AS c FROM vocabulary WHERE category = 'noun'")['c']
    verbs_2 = query_one("SELECT COUNT(*) AS c FROM vocabulary WHERE category = 'verb'")['c']

    assert nouns_1 >= 60
    assert verbs_1 >= 40
    assert nouns_1 == nouns_2
    assert verbs_1 == verbs_2


def test_crud_and_auth(sqlite_env):
    from services.auth import register_user, authenticate_user, get_guest_user
    from services.db import execute, query_all, query_one

    user, err = register_user('arun_test', 'arun@example.com', 'secret123')
    assert err is None
    assert user['username'] == 'arun_test'

    # Duplicate rejected
    dup, err2 = register_user('arun_test', 'arun@example.com', 'secret123')
    assert dup is None and err2 is not None

    # Auth works
    authed = authenticate_user('arun_test', 'secret123')
    assert authed is not None and authed['id'] == user['id']
    assert authenticate_user('arun_test', 'wrong') is None
    assert get_guest_user() is not None

    # Saved sentence CRUD
    sid = execute(
        'INSERT INTO saved_sentences (user_id, sentence, sentence_type, tense) VALUES (%s, %s, %s, %s)',
        (user['id'], 'நான் பால் குடிக்கிறேன்', 'statement', 'present'),
        return_id=True,
    )
    assert sid is not None
    rows = query_all('SELECT * FROM saved_sentences WHERE user_id = %s', (user['id'],))
    assert len(rows) == 1
    assert rows[0]['sentence'] == 'நான் பால் குடிக்கிறேன்'

    execute('DELETE FROM saved_sentences WHERE id = %s', (sid,))
    assert query_one('SELECT * FROM saved_sentences WHERE id = %s', (sid,)) is None
