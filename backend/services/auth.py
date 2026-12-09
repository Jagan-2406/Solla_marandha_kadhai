# backend/services/auth.py
# Authentication & user session helpers (register, login, logout, demo user, guest mode).

from flask import session
from werkzeug.security import generate_password_hash, check_password_hash
from services.db import query_one, execute


def register_user(username, email, password, role='learner'):
    username = (username or '').strip()
    email = (email or '').strip().lower()
    if not username or not email or not password or len(password) < 4:
        return None, 'Username, valid email, and password (min 4 chars) are required.'

    existing = query_one('SELECT id FROM users WHERE username = %s OR email = %s', (username, email))
    if existing:
        return None, 'Username or email already exists.'

    pw_hash = generate_password_hash(password)
    uid = execute(
        'INSERT INTO users (username, email, password_hash, role) VALUES (%s, %s, %s, %s)',
        (username, email, pw_hash, role if role in ('learner', 'teacher') else 'learner'),
        return_id=True,
    )
    execute(
        'INSERT INTO user_points (user_id, total_points, streak_days) VALUES (%s, 0, 1)',
        (uid,),
    )
    return query_one('SELECT id, username, email, role FROM users WHERE id = %s', (uid,)), None


def authenticate_user(username_or_email, password):
    ident = (username_or_email or '').strip()
    if not ident or not password:
        return None
    user = query_one(
        'SELECT id, username, email, password_hash, role FROM users WHERE username = %s OR email = %s',
        (ident, ident.lower()),
    )
    if user and check_password_hash(user['password_hash'], password):
        return {'id': user['id'], 'username': user['username'], 'email': user['email'], 'role': user['role']}
    return None


def get_guest_user():
    guest = query_one('SELECT id, username, email, role FROM users WHERE username = %s', ('guest_user',))
    if not guest:
        guest = query_one('SELECT id, username, email, role FROM users ORDER BY id ASC LIMIT 1')
    return guest


def get_current_user():
    uid = session.get('user_id')
    if uid:
        user = query_one('SELECT id, username, email, role FROM users WHERE id = %s', (uid,))
        if user:
            return user
    return get_guest_user()


def get_current_user_id():
    user = get_current_user()
    return user['id'] if user else 1
