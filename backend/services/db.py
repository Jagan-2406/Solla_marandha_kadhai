# backend/services/db.py
# Unified database wrapper supporting PostgreSQL (pg8000 via DATABASE_URL) and automatic local SQLite fallback.

import os
import re
import sqlite3
import ssl
from urllib.parse import urlparse, unquote

import pg8000
from config import Config


def is_postgres():
    return bool(Config.DATABASE_URL)


def _parse_pg_url(url):
    p = urlparse(url)
    return {
        'host': p.hostname,
        'port': p.port or 5432,
        'database': p.path.lstrip('/'),
        'user': unquote(p.username or ''),
        'password': unquote(p.password or ''),
        'ssl_context': True,
    }


def _get_connection():
    if is_postgres():
        return pg8000.connect(**_parse_pg_url(Config.DATABASE_URL))
    db_dir = os.path.dirname(Config.SQLITE_PATH)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
    conn = sqlite3.connect(Config.SQLITE_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn


def _translate_sql_for_sqlite(sql):
    """Converts %s placeholders and PostgreSQL-isms to SQLite-compatible SQL."""
    translated = sql.replace('%s', '?')
    translated = re.sub(r'\bNOW\(\)', 'CURRENT_TIMESTAMP', translated, flags=re.IGNORECASE)
    translated = re.sub(r'\bCURRENT_DATE\b', "DATE('now')", translated, flags=re.IGNORECASE)
    return translated


def _translate_ddl_for_sqlite(ddl):
    s = ddl
    s = re.sub(r'\bSERIAL\s+PRIMARY\s+KEY\b', 'INTEGER PRIMARY KEY AUTOINCREMENT', s, flags=re.IGNORECASE)
    s = re.sub(r'\bJSONB\b', 'TEXT', s, flags=re.IGNORECASE)
    s = re.sub(r'\bTEXT\[\]', 'TEXT', s, flags=re.IGNORECASE)
    s = re.sub(r'\bNOW\(\)', 'CURRENT_TIMESTAMP', s, flags=re.IGNORECASE)
    s = re.sub(r'\bTRUE\b', '1', s, flags=re.IGNORECASE)
    s = re.sub(r'\bFALSE\b', '0', s, flags=re.IGNORECASE)
    return s


def init_schema(schema_path=None):
    if schema_path is None:
        schema_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'schema.sql')
    with open(schema_path, 'r', encoding='utf-8') as f:
        raw_sql = f.read()

    if not is_postgres():
        raw_sql = _translate_ddl_for_sqlite(raw_sql)

    statements = []
    for raw_stmt in raw_sql.split(';'):
        lines = [ln for ln in raw_stmt.splitlines() if not ln.strip().startswith('--')]
        cleaned = '\n'.join(lines).strip()
        if cleaned:
            statements.append(cleaned)

    conn = _get_connection()
    try:
        cur = conn.cursor()
        migrated_pg = False
        for stmt in statements:
            if not migrated_pg and stmt.upper().startswith('CREATE INDEX') and is_postgres():
                _ensure_legacy_columns_pg(cur)
                conn.commit()
                migrated_pg = True
            cur.execute(stmt)
        conn.commit()
    finally:
        conn.close()


def _ensure_legacy_columns_pg(cur):
    """Adds missing columns to pre-existing Phase 1-5 Supabase tables before creating indexes."""
    alter_stmts = [
        "ALTER TABLE saved_sentences ADD COLUMN IF NOT EXISTS user_id INTEGER DEFAULT 1",
        "ALTER TABLE quiz_results ADD COLUMN IF NOT EXISTS user_id INTEGER DEFAULT 1",
        "ALTER TABLE user_points ADD COLUMN IF NOT EXISTS user_id INTEGER DEFAULT 1",
        "ALTER TABLE user_badges ADD COLUMN IF NOT EXISTS user_id INTEGER DEFAULT 1",
        "ALTER TABLE literature_items ADD COLUMN IF NOT EXISTS source_attribution TEXT DEFAULT 'Verified Classical Tamil Corpus'",
        "ALTER TABLE learning_heatmap ADD COLUMN IF NOT EXISTS sessions INTEGER DEFAULT 0",
        "ALTER TABLE learner_profiles ADD COLUMN IF NOT EXISTS total_sessions INTEGER DEFAULT 0",
        "ALTER TABLE learner_profiles ADD COLUMN IF NOT EXISTS preferred_topic TEXT DEFAULT ''",
        "ALTER TABLE daily_goals ADD COLUMN IF NOT EXISTS goal_type TEXT DEFAULT 'mixed'",
        "ALTER TABLE daily_goals ADD COLUMN IF NOT EXISTS streak_bonus INTEGER DEFAULT 0",
    ]
    for s in alter_stmts:
        try:
            cur.execute(s)
        except Exception:
            pass


def _rows_to_dicts(cur, rows):
    if not rows:
        return []
    if isinstance(rows[0], sqlite3.Row):
        return [dict(r) for r in rows]
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in rows]


def query_all(sql, params=None):
    params = tuple(params) if params is not None else ()
    conn = _get_connection()
    try:
        cur = conn.cursor()
        stmt = sql if is_postgres() else _translate_sql_for_sqlite(sql)
        cur.execute(stmt, params)
        rows = cur.fetchall()
        return _rows_to_dicts(cur, rows)
    finally:
        conn.close()


def query_one(sql, params=None):
    rows = query_all(sql, params)
    return rows[0] if rows else None


def execute(sql, params=None, return_id=False):
    params = tuple(params) if params is not None else ()
    conn = _get_connection()
    try:
        cur = conn.cursor()
        stmt = sql if is_postgres() else _translate_sql_for_sqlite(sql)
        if return_id and is_postgres() and 'returning' not in stmt.lower():
            stmt = stmt.rstrip().rstrip(';') + ' RETURNING id'
        cur.execute(stmt, params)
        new_id = None
        if return_id:
            if is_postgres():
                row = cur.fetchone()
                new_id = row[0] if row else None
            else:
                new_id = cur.lastrowid
        conn.commit()
        return new_id if return_id else cur.rowcount
    finally:
        conn.close()


def executemany(sql, seq_of_params):
    conn = _get_connection()
    try:
        cur = conn.cursor()
        stmt = sql if is_postgres() else _translate_sql_for_sqlite(sql)
        cur.executemany(stmt, seq_of_params)
        conn.commit()
        return cur.rowcount
    finally:
        conn.close()
