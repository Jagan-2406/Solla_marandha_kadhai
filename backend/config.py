# backend/config.py
import os
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(BASE_DIR, '..'))

load_dotenv(os.path.join(BASE_DIR, '.env'))
load_dotenv(os.path.join(PROJECT_ROOT, '.env'))


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-only-change-in-production-solla-marantha-kadhai'
    DATABASE_URL = os.environ.get('DATABASE_URL', '').strip()
    if DATABASE_URL.startswith('postgres://'):
        DATABASE_URL = DATABASE_URL.replace('postgres://', 'postgresql://', 1)

    SQLITE_PATH = os.environ.get('SQLITE_PATH') or os.path.join(BASE_DIR, 'tamil_nlp.db')

    GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY', '').strip()
    GEMINI_MODEL = os.environ.get('GEMINI_MODEL', 'gemini-2.5-flash').strip()

    AI_RATE_LIMIT_PER_HOUR = int(os.environ.get('AI_RATE_LIMIT_PER_HOUR', '30'))
    MAX_INPUT_LENGTH = int(os.environ.get('MAX_INPUT_LENGTH', '2000'))
    MAX_TTS_LENGTH = int(os.environ.get('MAX_TTS_LENGTH', '500'))

    AUDIO_CACHE_DIR = os.path.join(BASE_DIR, 'audio_cache')
    AUDIO_CACHE_MAX_FILES = int(os.environ.get('AUDIO_CACHE_MAX_FILES', '200'))

    DEBUG = os.environ.get('FLASK_DEBUG', 'false').lower() == 'true'
    ALLOWED_ORIGINS = [
        o.strip() for o in os.environ.get(
            'ALLOWED_ORIGINS',
            'http://localhost:5000,http://127.0.0.1:5000'
        ).split(',') if o.strip()
    ]
