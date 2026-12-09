-- Portable schema for Solla Marantha Kadhai (PostgreSQL & SQLite compatible via backend/services/db.py)

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT DEFAULT 'learner',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS vocabulary (
    id SERIAL PRIMARY KEY,
    tamil_word TEXT NOT NULL UNIQUE,
    english_meaning TEXT NOT NULL,
    category TEXT NOT NULL,
    gender_class TEXT DEFAULT 'neutral',
    synonyms TEXT DEFAULT '',
    antonyms TEXT DEFAULT '',
    example_sentence TEXT DEFAULT '',
    difficulty TEXT DEFAULT 'beginner'
);

CREATE TABLE IF NOT EXISTS grammar_rules (
    id SERIAL PRIMARY KEY,
    tense TEXT NOT NULL,
    gender TEXT NOT NULL,
    suffix TEXT NOT NULL,
    subject TEXT NOT NULL,
    UNIQUE(tense, gender)
);

CREATE TABLE IF NOT EXISTS saved_sentences (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    sentence TEXT NOT NULL,
    sentence_type TEXT NOT NULL,
    tense TEXT NOT NULL,
    saved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS dialogue_templates (
    id SERIAL PRIMARY KEY,
    scenario TEXT NOT NULL,
    title TEXT NOT NULL,
    speaker_a TEXT NOT NULL,
    speaker_b TEXT NOT NULL,
    english_a TEXT NOT NULL,
    english_b TEXT NOT NULL,
    difficulty TEXT DEFAULT 'beginner',
    UNIQUE(scenario, title)
);

CREATE TABLE IF NOT EXISTS quiz_results (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    quiz_type TEXT NOT NULL,
    score INTEGER NOT NULL,
    total INTEGER NOT NULL,
    taken_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS user_points (
    id SERIAL PRIMARY KEY,
    user_id INTEGER UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    total_points INTEGER DEFAULT 0,
    streak_days INTEGER DEFAULT 0,
    last_active DATE
);

CREATE TABLE IF NOT EXISTS badges (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL,
    icon TEXT NOT NULL,
    threshold INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS user_badges (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    badge_id INTEGER NOT NULL REFERENCES badges(id) ON DELETE CASCADE,
    earned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, badge_id)
);

CREATE TABLE IF NOT EXISTS learning_sessions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    activity_type TEXT NOT NULL,
    xp_earned INTEGER DEFAULT 0,
    details TEXT DEFAULT '',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS teacher_assignments (
    id SERIAL PRIMARY KEY,
    teacher_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    prompt TEXT NOT NULL,
    target_level TEXT DEFAULT 'beginner',
    submission_text TEXT DEFAULT '',
    ai_feedback TEXT DEFAULT '',
    score INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Phase 6: Personalised Learning Engine (7 Tables)
CREATE TABLE IF NOT EXISTS learner_profiles (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    skill_level TEXT DEFAULT 'beginner',
    dominant_weakness TEXT DEFAULT '',
    total_sessions INTEGER DEFAULT 0,
    avg_accuracy FLOAT DEFAULT 0.0,
    learning_velocity FLOAT DEFAULT 0.0,
    preferred_topic TEXT DEFAULT '',
    last_profiled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    profile_vector JSONB DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS grammar_weakness_log (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    grammar_concept TEXT NOT NULL,
    error_count INTEGER DEFAULT 1,
    last_error_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    severity FLOAT DEFAULT 0.5,
    resolved BOOLEAN DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS learning_paths (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    path_json JSONB NOT NULL,
    generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_steps INTEGER DEFAULT 0,
    total_steps INTEGER DEFAULT 0,
    is_active BOOLEAN DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS mistake_memory (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    item_type TEXT DEFAULT 'grammar_rule',
    item_key TEXT NOT NULL,
    wrong_answer TEXT DEFAULT '',
    correct_answer TEXT DEFAULT '',
    times_wrong INTEGER DEFAULT 1,
    next_review_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    interval_days INTEGER DEFAULT 1,
    ease_factor FLOAT DEFAULT 2.5,
    last_reviewed TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS daily_goals (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    goal_date DATE DEFAULT CURRENT_DATE,
    target_xp INTEGER DEFAULT 50,
    earned_xp INTEGER DEFAULT 0,
    goal_type TEXT DEFAULT 'mixed',
    completed BOOLEAN DEFAULT FALSE,
    streak_bonus INTEGER DEFAULT 0,
    UNIQUE(user_id, goal_date)
);

CREATE TABLE IF NOT EXISTS learning_heatmap (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    activity_date DATE DEFAULT CURRENT_DATE,
    xp_earned INTEGER DEFAULT 0,
    sessions INTEGER DEFAULT 0,
    intensity INTEGER DEFAULT 0,
    UNIQUE(user_id, activity_date)
);

CREATE TABLE IF NOT EXISTS achievement_predictions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    predicted_badge TEXT NOT NULL,
    predicted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    eta_days INTEGER DEFAULT 1,
    confidence FLOAT DEFAULT 0.8
);

-- Phase 7: Advanced AI Feature Suite Tables
CREATE TABLE IF NOT EXISTS generated_stories (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    genre TEXT DEFAULT 'moral',
    skill_level TEXT DEFAULT 'beginner',
    grammar_highlights JSONB DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS conversation_sessions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    scenario TEXT NOT NULL,
    history JSONB DEFAULT '[]',
    overall_score FLOAT DEFAULT 0.0,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed BOOLEAN DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS pronunciation_sessions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    target_sentence TEXT NOT NULL,
    transcribed TEXT DEFAULT '',
    score INTEGER DEFAULT 0,
    phoneme_feedback JSONB DEFAULT '[]',
    recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS writing_submissions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    original_text TEXT NOT NULL,
    analysis_json JSONB DEFAULT '{}',
    overall_score INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS debate_sessions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    topic TEXT NOT NULL,
    user_side TEXT DEFAULT 'for',
    history JSONB DEFAULT '[]',
    avg_score FLOAT DEFAULT 0.0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS literature_items (
    id SERIAL PRIMARY KEY,
    collection TEXT NOT NULL,
    reference TEXT NOT NULL,
    original TEXT NOT NULL,
    meaning TEXT NOT NULL,
    grammar_notes TEXT DEFAULT '',
    source_attribution TEXT DEFAULT 'Verified Classical Tamil Corpus',
    audio_url TEXT DEFAULT '',
    tags TEXT DEFAULT '',
    UNIQUE(collection, reference)
);

CREATE TABLE IF NOT EXISTS battle_rooms (
    id SERIAL PRIMARY KEY,
    room_code TEXT NOT NULL UNIQUE,
    host_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    status TEXT DEFAULT 'waiting',
    current_round INTEGER DEFAULT 0,
    max_rounds INTEGER DEFAULT 5,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS battle_players (
    id SERIAL PRIMARY KEY,
    room_id INTEGER NOT NULL REFERENCES battle_rooms(id) ON DELETE CASCADE,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    username TEXT NOT NULL,
    score INTEGER DEFAULT 0,
    answers JSONB DEFAULT '[]'
);

CREATE TABLE IF NOT EXISTS friend_challenges (
    id SERIAL PRIMARY KEY,
    challenger_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    opponent_name TEXT NOT NULL,
    topic TEXT DEFAULT 'vocab',
    challenger_score INTEGER DEFAULT 0,
    status TEXT DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS offline_sync_queue (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    action_type TEXT NOT NULL,
    payload_json JSONB NOT NULL,
    synced BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_saved_user ON saved_sentences(user_id);
CREATE INDEX IF NOT EXISTS idx_quiz_user ON quiz_results(user_id);
CREATE INDEX IF NOT EXISTS idx_sessions_user ON learning_sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_weakness_user ON grammar_weakness_log(user_id);
CREATE INDEX IF NOT EXISTS idx_paths_user ON learning_paths(user_id);
CREATE INDEX IF NOT EXISTS idx_memory_user ON mistake_memory(user_id);
CREATE INDEX IF NOT EXISTS idx_memory_review ON mistake_memory(next_review_at);
CREATE INDEX IF NOT EXISTS idx_goals_user ON daily_goals(user_id);
CREATE INDEX IF NOT EXISTS idx_heatmap_user ON learning_heatmap(user_id);
CREATE INDEX IF NOT EXISTS idx_heatmap_date ON learning_heatmap(activity_date);
CREATE INDEX IF NOT EXISTS idx_pred_user ON achievement_predictions(user_id);
CREATE INDEX IF NOT EXISTS idx_stories_user ON generated_stories(user_id);
CREATE INDEX IF NOT EXISTS idx_conv_user ON conversation_sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_pron_user ON pronunciation_sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_writing_user ON writing_submissions(user_id);
CREATE INDEX IF NOT EXISTS idx_debate_user ON debate_sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_battle_code ON battle_rooms(room_code);
CREATE INDEX IF NOT EXISTS idx_battle_players_user ON battle_players(user_id);
CREATE INDEX IF NOT EXISTS idx_challenges_user ON friend_challenges(challenger_id);
CREATE INDEX IF NOT EXISTS idx_offline_user ON offline_sync_queue(user_id);
