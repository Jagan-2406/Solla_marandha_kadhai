# backend/routes/core.py
# Phases 1–5 routes: pages, auth, grammar engine, DB CRUD, gTTS voice, Claude AI, gamification, teacher.

from datetime import date
from flask import Blueprint, jsonify, render_template, request, send_file, session

from config import Config
from grammar.engine import TamilGrammarEngine, UnsupportedVerbError
from services.auth import authenticate_user, get_current_user, get_current_user_id, register_user
from services.gemini_service import ask_gemini
from services.db import execute, query_all, query_one
from services.gamification import award_action_points, award_points, get_dashboard_stats, get_leaderboard
from services.gtts_service import synthesize_tamil
from ai_learner.weakness_detector import log_activity_mistake

core_bp = Blueprint('core', __name__)
engine = TamilGrammarEngine()


# ─────────────────────────────────────────────────────────
# Page Routes (shared Jinja2 templates)
# ─────────────────────────────────────────────────────────

PAGE_TEMPLATES = {
    '': 'index.html',
    'vocabulary': 'vocabulary.html',
    'dialogues': 'dialogues.html',
    'quiz': 'quiz.html',
    'grammar': 'grammar.html',
    'saved': 'saved.html',
    'chatbot': 'chatbot.html',
    'story': 'story.html',
    'conversation': 'conversation.html',
    'pronunciation': 'pronunciation.html',
    'debate': 'debate.html',
    'writing': 'writing.html',
    'literature': 'literature.html',
    'emotion': 'emotion.html',
    'avatar': 'avatar.html',
    'battle': 'battle.html',
    'revision': 'revision.html',
    'dashboard': 'dashboard.html',
    'profile_dashboard': 'profile_dashboard.html',
    'learning_path': 'learning_path.html',
    'heatmap': 'heatmap.html',
    'daily_goals': 'daily_goals.html',
    'teacher': 'teacher.html',
    'login': 'login.html',
    'register': 'register.html',
}


@core_bp.route('/')
def home():
    return render_template('index.html', current_user=get_current_user())


@core_bp.route('/<page>')
def render_page(page):
    clean = page.replace('.html', '')
    tpl = PAGE_TEMPLATES.get(clean)
    if tpl:
        return render_template(tpl, current_user=get_current_user())
    return jsonify({'error': 'Page not found'}), 404


# ─────────────────────────────────────────────────────────
# Auth Routes
# ─────────────────────────────────────────────────────────

@core_bp.route('/api/auth/register', methods=['POST'])
def api_register():
    data = request.get_json() or {}
    user, err = register_user(
        data.get('username'),
        data.get('email'),
        data.get('password'),
        data.get('role', 'learner'),
    )
    if err:
        return jsonify({'error': err}), 400
    session['user_id'] = user['id']
    return jsonify({'user': user}), 201


@core_bp.route('/api/auth/login', methods=['POST'])
def api_login():
    data = request.get_json() or {}
    user = authenticate_user(data.get('username'), data.get('password'))
    if not user:
        return jsonify({'error': 'Invalid username/email or password.'}), 401
    session['user_id'] = user['id']
    return jsonify({'user': user})


@core_bp.route('/api/auth/logout', methods=['POST'])
def api_logout():
    session.pop('user_id', None)
    return jsonify({'status': 'logged_out'})


@core_bp.route('/api/me', methods=['GET'])
def api_me():
    return jsonify({'user': get_current_user()})


# ─────────────────────────────────────────────────────────
# Phase 1: Grammar Engine
# ─────────────────────────────────────────────────────────

@core_bp.route('/generate', methods=['POST'])
def generate():
    data = request.get_json() or {}
    noun = (data.get('noun') or '').strip()
    verb = (data.get('verb') or '').strip()
    tense = data.get('tense', 'present')
    gender = data.get('gender', 'first')
    sent_type = data.get('sentence_type', 'statement')

    if not noun or not verb:
        return jsonify({'error': 'Both noun and verb are required.'}), 400
    if len(noun) > 100 or len(verb) > 100:
        return jsonify({'error': 'Noun or verb exceeds maximum length.'}), 400

    try:
        uid = get_current_user_id()
        if sent_type == 'statement':
            out = engine.generate_statement(noun, verb, tense, gender)
        elif sent_type == 'question':
            out = engine.generate_question(noun, verb, tense, gender)
        elif sent_type == 'dialogue':
            out = engine.generate_dialogue(noun, verb, tense, gender)
        else:
            return jsonify({'error': 'Invalid sentence_type.'}), 400

        award_action_points(uid, 'generate')
        return jsonify({'type': sent_type, 'output': out})
    except UnsupportedVerbError as exc:
        return jsonify({'error': str(exc)}), 400
    except ValueError as exc:
        return jsonify({'error': str(exc)}), 400


# ─────────────────────────────────────────────────────────
# Phase 2: Vocabulary & Saved Sentences
# ─────────────────────────────────────────────────────────

@core_bp.route('/api/vocabulary', methods=['GET'])
def api_vocabulary():
    q = (request.args.get('search') or '').strip()
    cat = (request.args.get('category') or '').strip()
    if q and cat and cat != 'all':
        like = f'%{q}%'
        rows = query_all(
            'SELECT * FROM vocabulary WHERE category = %s AND (tamil_word LIKE %s OR english_meaning LIKE %s) ORDER BY tamil_word',
            (cat, like, like),
        )
    elif q:
        like = f'%{q}%'
        rows = query_all(
            'SELECT * FROM vocabulary WHERE tamil_word LIKE %s OR english_meaning LIKE %s ORDER BY category, tamil_word',
            (like, like),
        )
    elif cat and cat != 'all':
        rows = query_all('SELECT * FROM vocabulary WHERE category = %s ORDER BY tamil_word', (cat,))
    else:
        rows = query_all('SELECT * FROM vocabulary ORDER BY category, tamil_word')
    return jsonify(rows)


@core_bp.route('/save', methods=['POST'])
def save_sentence():
    data = request.get_json() or {}
    sentence = (data.get('sentence') or '').strip()
    stype = (data.get('sentence_type') or 'statement').strip()
    tense = (data.get('tense') or 'present').strip()
    if not sentence:
        return jsonify({'error': 'Sentence content is required.'}), 400
    if len(sentence) > Config.MAX_INPUT_LENGTH:
        return jsonify({'error': 'Sentence exceeds maximum length.'}), 400

    uid = get_current_user_id()
    sid = execute(
        'INSERT INTO saved_sentences (user_id, sentence, sentence_type, tense) VALUES (%s, %s, %s, %s)',
        (uid, sentence, stype, tense),
        return_id=True,
    )
    award_action_points(uid, 'save')
    return jsonify({'status': 'saved', 'id': sid})


@core_bp.route('/api/saved', methods=['GET'])
def api_saved():
    uid = get_current_user_id()
    rows = query_all('SELECT * FROM saved_sentences WHERE user_id = %s ORDER BY saved_at DESC', (uid,))
    return jsonify(rows)


@core_bp.route('/api/saved/<int:sid>', methods=['DELETE'])
def delete_saved(sid):
    uid = get_current_user_id()
    execute('DELETE FROM saved_sentences WHERE id = %s AND user_id = %s', (sid, uid))
    return jsonify({'status': 'deleted'})


# ─────────────────────────────────────────────────────────
# Phase 3: Voice (gTTS Cache)
# ─────────────────────────────────────────────────────────

@core_bp.route('/tts', methods=['POST'])
def tts():
    data = request.get_json() or {}
    text = (data.get('text') or '').strip()
    try:
        audio_path = synthesize_tamil(text)
        return send_file(audio_path, mimetype='audio/mp3', as_attachment=False, download_name='tamil_audio.mp3')
    except ValueError as exc:
        return jsonify({'error': str(exc)}), 400
    except RuntimeError as exc:
        return jsonify({'error': str(exc), 'tts_available': False}), 503


# ─────────────────────────────────────────────────────────
# Phase 4: Claude AI Layer (with graceful degradation)
# ─────────────────────────────────────────────────────────

@core_bp.route('/variations', methods=['POST'])
def variations():
    data = request.get_json() or {}
    sentence = (data.get('sentence') or '').strip()
    if not sentence:
        return jsonify({'error': 'Sentence is required.'}), 400
    if len(sentence) > Config.MAX_INPUT_LENGTH:
        return jsonify({'error': 'Sentence exceeds maximum length.'}), 400

    uid = get_current_user_id()
    res = ask_gemini(
        f"Give 3 alternative Tamil ways to say: '{sentence}'. Format as a numbered list with Tamil and English translation.",
        max_tokens=400,
        user_id=uid,
    )
    if not res.get('ai_available'):
        return jsonify({'ai_available': False, 'message': res['message'], 'variations': ''})
    return jsonify({'ai_available': True, 'variations': res['text']})


@core_bp.route('/chat', methods=['POST'])
def chat():
    data = request.get_json() or {}
    message = (data.get('message') or '').strip()
    if not message:
        return jsonify({'error': 'Message is required.'}), 400
    if len(message) > Config.MAX_INPUT_LENGTH:
        return jsonify({'error': 'Message exceeds maximum length.'}), 400

    uid = get_current_user_id()
    res = ask_gemini(
        message,
        system_prompt='You are Amma, a friendly Tamil language tutor. Reply in simple English with clear Tamil examples.',
        max_tokens=400,
        user_id=uid,
    )
    if not res.get('ai_available'):
        return jsonify({'ai_available': False, 'message': res['message'], 'reply': ''})

    award_action_points(uid, 'dialogue_practice')
    return jsonify({'ai_available': True, 'reply': res['text']})


@core_bp.route('/check_grammar', methods=['POST'])
def check_grammar():
    data = request.get_json() or {}
    text = (data.get('text') or '').strip()
    if not text:
        return jsonify({'error': 'Text is required.'}), 400
    if len(text) > Config.MAX_INPUT_LENGTH:
        return jsonify({'error': 'Text exceeds maximum length.'}), 400

    uid = get_current_user_id()
    prompt = (
        f"Analyse this Tamil text: '{text}'. "
        "Return JSON: {\"is_correct\": bool, \"corrected\": str, \"grammar_concept\": str, \"explanation\": str}"
    )
    res = ask_gemini(
        prompt,
        system_prompt='You are an expert Tamil grammar teacher. Return strictly JSON.',
        max_tokens=500,
        user_id=uid,
        expect_json=True,
        required_keys=['corrected', 'explanation'],
    )
    if not res.get('ai_available'):
        return jsonify({'ai_available': False, 'message': res['message'], 'result': ''})

    parsed = res['data']
    if parsed.get('is_correct') is False:
        log_activity_mistake(
            uid,
            parsed.get('grammar_concept', 'grammar_check'),
            text[:80],
            wrong_answer=text,
            correct_answer=parsed.get('corrected', text),
            item_type='grammar_rule',
        )
    award_action_points(uid, 'grammar_check')
    formatted = (
        f"ORIGINAL: {text}\n"
        f"CORRECTED: {parsed.get('corrected', text)}\n"
        f"EXPLANATION: {parsed.get('explanation', '')}"
    )
    return jsonify({'ai_available': True, 'result': formatted, 'analysis': parsed})


@core_bp.route('/generate_quiz', methods=['POST'])
def generate_quiz():
    data = request.get_json() or {}
    qtype = (data.get('type') or 'vocab').strip()
    uid = get_current_user_id()

    prompt = (
        f"Generate a Tamil {qtype} quiz with 5 multiple-choice questions for beginners. "
        "Return ONLY a JSON array of objects with keys: question, options (4 strings), answer (A/B/C/D), explanation."
    )
    res = ask_gemini(prompt, max_tokens=900, user_id=uid, expect_json=True)
    if res.get('ai_available') and isinstance(res.get('data'), list):
        return jsonify({'ai_available': True, 'quiz': res['data']})

    return jsonify({
        'ai_available': False,
        'message': res.get('message', 'Using built-in offline quiz bank.'),
        'quiz': _fallback_quiz(qtype),
    })


def _fallback_quiz(qtype):
    if qtype == 'grammar':
        return [
            {'question': 'Tamil uses which word order?', 'options': ['SVO', 'SOV', 'VSO', 'OVS'], 'answer': 'B', 'explanation': 'Tamil uses Subject-Object-Verb (SOV) order.', 'concept': 'SOV_order'},
            {'question': "What is 'நான்' (naan)?", 'options': ['He', 'She', 'I', 'They'], 'answer': 'C', 'explanation': 'நான் means I.', 'concept': 'pronouns'},
            {'question': 'Present tense suffix for first person (நான்)?', 'options': ['கிறான்', 'கிறேன்', 'கிறாள்', 'கிறது'], 'answer': 'B', 'explanation': 'கிறேன் is the first-person present suffix.', 'concept': 'present_tense'},
            {'question': "What does 'அவள்' mean?", 'options': ['He', 'She', 'It', 'They'], 'answer': 'B', 'explanation': 'அவள் means She.', 'concept': 'pronouns'},
            {'question': "Past tense of 'குடி' for நான்?", 'options': ['குடிக்கிறேன்', 'குடித்தேன்', 'குடிப்பேன்', 'குடித்தான்'], 'answer': 'B', 'explanation': 'குடித்தேன் is the first-person past form.', 'concept': 'past_tense'},
        ]
    return [
        {'question': "What does 'பால்' mean?", 'options': ['water', 'milk', 'rice', 'bread'], 'answer': 'B', 'explanation': 'பால் (paal) means milk.', 'concept': 'vocabulary_nouns'},
        {'question': "What does 'வீடு' mean?", 'options': ['school', 'market', 'house', 'road'], 'answer': 'C', 'explanation': 'வீடு (veedu) means house.', 'concept': 'vocabulary_nouns'},
        {'question': "What does 'புத்தகம்' mean?", 'options': ['pen', 'book', 'bag', 'table'], 'answer': 'B', 'explanation': 'புத்தகம் means book.', 'concept': 'vocabulary_nouns'},
        {'question': "What does 'தண்ணீர்' mean?", 'options': ['fire', 'air', 'earth', 'water'], 'answer': 'D', 'explanation': 'தண்ணீர் means water.', 'concept': 'vocabulary_nouns'},
        {'question': "What does 'பள்ளி' mean?", 'options': ['school', 'temple', 'shop', 'office'], 'answer': 'A', 'explanation': 'பள்ளி means school.', 'concept': 'vocabulary_nouns'},
    ]


# ─────────────────────────────────────────────────────────
# Phase 5: Dialogues, Daily Word, Quiz Submit, Gamification, Teacher
# ─────────────────────────────────────────────────────────

@core_bp.route('/api/dialogues', methods=['GET'])
def api_dialogues():
    scenario = (request.args.get('scenario') or '').strip()
    if scenario and scenario != 'all':
        rows = query_all(
            'SELECT * FROM dialogue_templates WHERE scenario = %s ORDER BY difficulty, id',
            (scenario,),
        )
    else:
        rows = query_all('SELECT * FROM dialogue_templates ORDER BY scenario, difficulty, id')
    return jsonify(rows)


@core_bp.route('/api/daily_word', methods=['GET'])
def api_daily_word():
    rows = query_all('SELECT * FROM vocabulary ORDER BY id')
    if not rows:
        return jsonify({})
    seed_idx = int(date.today().strftime('%j')) % len(rows)
    return jsonify(rows[seed_idx])


@core_bp.route('/api/submit_quiz', methods=['POST'])
def api_submit_quiz():
    data = request.get_json() or {}
    quiz_type = (data.get('quiz_type') or 'vocab').strip()
    score = int(data.get('score', 0))
    total = int(data.get('total', 0))
    wrong_items = data.get('wrong_items') or []

    uid = get_current_user_id()
    execute(
        'INSERT INTO quiz_results (user_id, quiz_type, score, total) VALUES (%s, %s, %s, %s)',
        (uid, quiz_type, score, total),
    )

    for w in wrong_items:
        log_activity_mistake(
            uid,
            w.get('concept') or f'quiz_{quiz_type}',
            w.get('question') or w.get('item_key') or 'quiz_question',
            wrong_answer=str(w.get('wrong_answer', '')),
            correct_answer=str(w.get('correct_answer', '')),
            item_type='quiz',
        )

    pts = score * 20 + (50 if total > 0 and score == total else 0)
    award_points(uid, max(10, pts), activity_type='quiz_complete')
    return jsonify({'status': 'saved', 'points_awarded': max(10, pts)})


@core_bp.route('/api/dashboard', methods=['GET'])
def api_dashboard():
    return jsonify(get_dashboard_stats(get_current_user_id()))


@core_bp.route('/api/leaderboard', methods=['GET'])
def api_leaderboard():
    return jsonify(get_leaderboard())


@core_bp.route('/api/award_points', methods=['POST'])
def api_award_points():
    data = request.get_json() or {}
    action = data.get('action', 'generate')
    uid = get_current_user_id()
    total = award_action_points(uid, action)
    return jsonify({'status': 'ok', 'total_points': total})


@core_bp.route('/api/teacher/assignments', methods=['GET', 'POST'])
def api_teacher_assignments():
    uid = get_current_user_id()
    if request.method == 'POST':
        data = request.get_json() or {}
        title = (data.get('title') or '').strip()
        prompt = (data.get('prompt') or '').strip()
        level = (data.get('target_level') or 'beginner').strip()
        if not title or not prompt:
            return jsonify({'error': 'Title and prompt are required.'}), 400
        aid = execute(
            'INSERT INTO teacher_assignments (teacher_id, title, prompt, target_level) VALUES (%s, %s, %s, %s)',
            (uid, title, prompt, level),
            return_id=True,
        )
        return jsonify({'id': aid, 'status': 'created'}), 201

    rows = query_all('SELECT * FROM teacher_assignments ORDER BY created_at DESC')
    return jsonify(rows)


@core_bp.route('/api/teacher/evaluate', methods=['POST'])
def api_teacher_evaluate():
    data = request.get_json() or {}
    aid = int(data.get('assignment_id', 0))
    submission = (data.get('submission_text') or '').strip()
    if not submission:
        return jsonify({'error': 'Submission text is required.'}), 400

    uid = get_current_user_id()
    res = ask_gemini(
        f"Evaluate this Tamil student assignment submission: '{submission}'. "
        "Return JSON: {\"score\": int (0-100), \"feedback\": str}",
        system_prompt='You are a Tamil teacher grading homework. Return strictly JSON.',
        max_tokens=300,
        user_id=uid,
        expect_json=True,
        required_keys=['score', 'feedback'],
    )
    if not res.get('ai_available'):
        return jsonify({'ai_available': False, 'message': res['message']})

    score = int(res['data']['score'])
    feedback = res['data']['feedback']
    if aid:
        execute(
            'UPDATE teacher_assignments SET submission_text = %s, ai_feedback = %s, score = %s WHERE id = %s',
            (submission, feedback, score, aid),
        )
    return jsonify({'ai_available': True, 'score': score, 'feedback': feedback})
