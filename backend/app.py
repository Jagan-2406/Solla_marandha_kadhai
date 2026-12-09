# backend/app.py
# Monolith Flask + Flask-SocketIO entrypoint for Solla Marantha Kadhai (Phases 1–7).

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from flask import Flask
from flask_cors import CORS
from flask_socketio import SocketIO

from config import Config
from services.db import init_schema, query_one
from seed import seed_database
from routes.core import core_bp
from routes.learner import learner_bp
from routes.advanced import advanced_bp, register_socketio_events

FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'frontend'))

socketio = SocketIO()


def create_app():
    app = Flask(
        __name__,
        template_folder=os.path.join(FRONTEND_DIR, 'templates'),
        static_folder=os.path.join(FRONTEND_DIR, 'static'),
        static_url_path='/static',
    )
    app.config['SECRET_KEY'] = Config.SECRET_KEY

    CORS(app, resources={r'/*': {'origins': Config.ALLOWED_ORIGINS}}, supports_credentials=True)

    # Ensure schema and idempotent starter seed exist (zero-config SQLite or Supabase Postgres)
    init_schema()
    if not query_one('SELECT id FROM users LIMIT 1'):
        seed_database()

    app.register_blueprint(core_bp)
    app.register_blueprint(learner_bp)
    app.register_blueprint(advanced_bp)

    socketio.init_app(app, cors_allowed_origins=Config.ALLOWED_ORIGINS, async_mode='threading')
    register_socketio_events(socketio)

    return app


app = create_app()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    socketio.run(app, host='0.0.0.0', port=port, debug=Config.DEBUG, allow_unsafe_werkzeug=True)
