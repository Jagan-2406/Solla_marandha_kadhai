# backend/routes/advanced.py
# Phase 7: Advanced Tamil AI Feature Suite (10 modules + Flask-SocketIO multiplayer).

import json
import random
from flask import Blueprint, jsonify, request
from flask_socketio import emit, join_room

from config import Config
from services.auth import get_current_user_id
from services.gemini_service import ask_gemini
from services.db import execute, query_all, query_one
from services.gamification import award_points
from ai_learner.weakness_detector import log_activity_mistake

advanced_bp = Blueprint('advanced', __name__)

# In-memory active round questions for SocketIO multiplayer rooms
_ACTIVE_QUESTIONS = {}


# ─────────────────────────────────────────────────────────
# 7.1 AI Tamil Story Generator
# ─────────────────────────────────────────────────────────

@advanced_bp.route('/api/story/generate', methods=['POST'])
def api_story_generate():
    data = request.get_json() or {}
    age = (data.get('age') or 'child').strip()
    skill = (data.get('skill') or 'beginner').strip()
    genre = (data.get('genre') or 'moral').strip()
    uid = get_current_user_id()

    prompt = (
        f"Generate a Tamil story for a {age} learner at {skill} level, genre: {genre}, length: 8-10 sentences. "
        "Return JSON: {\"title\": str, \"sentences\": [str], \"grammar_notes\": [str]}"
    )
    res = ask_gemini(
        prompt,
        system_prompt='You are a Tamil teacher. Return strictly JSON.',
        max_tokens=900,
        user_id=uid,
        expect_json=True,
        required_keys=['title', 'sentences'],
    )
    if not res.get('ai_available'):
        return jsonify({'ai_available': False, 'message': res['message']})

    story = res['data']
    execute(
        'INSERT INTO generated_stories (user_id, title, content, genre, skill_level) VALUES (%s, %s, %s, %s, %s)',
        (uid, story['title'], '\n'.join(story.get('sentences', [])), genre, skill),
    )
    award_points(uid, 25, activity_type='story')
    return jsonify({'ai_available': True, **story})


@advanced_bp.route('/api/story/continue', methods=['POST'])
def api_story_continue():
    data = request.get_json() or {}
    so_far = (data.get('story_so_far') or '').strip()
    choice = (data.get('choice') or '').strip()
    if not so_far:
        return jsonify({'error': 'story_so_far is required.'}), 400
    if len(so_far) > Config.MAX_INPUT_LENGTH * 2:
        return jsonify({'error': 'Story text too long.'}), 400

    uid = get_current_user_id()
    res = ask_gemini(
        f"Continue this Tamil story: {so_far}. User choice: {choice}. Add 5 Tamil sentences.",
        max_tokens=500,
        user_id=uid,
    )
    if not res.get('ai_available'):
        return jsonify({'ai_available': False, 'message': res['message'], 'continuation': ''})
    award_points(uid, 15, activity_type='story_continue')
    return jsonify({'ai_available': True, 'continuation': res['text']})


# ─────────────────────────────────────────────────────────
# 7.2 Conversation Simulator
# ─────────────────────────────────────────────────────────

SCENARIO_PROMPTS = {
    'school': 'You are a Tamil school teacher. Speak only in Tamil.',
    'interview': 'You are an HR manager conducting an interview in Tamil.',
    'hospital': 'You are a Tamil doctor asking about symptoms in Tamil.',
    'travel': 'You are an auto driver in Chennai speaking in Tamil.',
    'office': 'You are a Tamil office manager discussing daily tasks.',
    'family': 'You are a Tamil parent chatting warmly at home.',
}


@advanced_bp.route('/api/conversation/start', methods=['POST'])
def api_conv_start():
    data = request.get_json() or {}
    scenario = (data.get('scenario') or 'school').strip()
    uid = get_current_user_id()

    sys_prompt = SCENARIO_PROMPTS.get(scenario, SCENARIO_PROMPTS['school'])
    res = ask_gemini(
        'Start the Tamil conversation with a 1-2 sentence greeting/question.',
        system_prompt=sys_prompt,
        max_tokens=180,
        user_id=uid,
    )
    if not res.get('ai_available'):
        return jsonify({'ai_available': False, 'message': res['message'], 'scenario': scenario, 'opening': ''})

    sid = execute(
        'INSERT INTO conversation_sessions (user_id, scenario, history) VALUES (%s, %s, %s)',
        (uid, scenario, json.dumps([{'role': 'assistant', 'content': res['text']}], ensure_ascii=False)),
        return_id=True,
    )
    return jsonify({'ai_available': True, 'session_id': sid, 'scenario': scenario, 'opening': res['text']})


@advanced_bp.route('/api/conversation/reply', methods=['POST'])
def api_conv_reply():
    data = request.get_json() or {}
    user_msg = (data.get('user_message') or '').strip()
    history = data.get('history') or []
    scenario = (data.get('scenario') or 'school').strip()
    if not user_msg:
        return jsonify({'error': 'user_message is required.'}), 400
    if len(user_msg) > Config.MAX_INPUT_LENGTH:
        return jsonify({'error': 'Message exceeds maximum length.'}), 400

    uid = get_current_user_id()
    eval_res = ask_gemini(
        f"Rate this Tamil reply's grammar (1-10) and give 1-line feedback: '{user_msg}'. "
        "Return JSON: {\"score\": int, \"feedback\": str, \"is_error\": bool, \"grammar_concept\": str}",
        system_prompt='Return strictly JSON.',
        max_tokens=180,
        user_id=uid,
        expect_json=True,
        required_keys=['score', 'feedback'],
    )
    if not eval_res.get('ai_available'):
        return jsonify({'ai_available': False, 'message': eval_res['message']})

    evaluation = eval_res['data']
    if evaluation.get('is_error') or int(evaluation.get('score', 10)) < 6:
        log_activity_mistake(
            uid,
            evaluation.get('grammar_concept', f'conversation_{scenario}'),
            user_msg[:80],
            wrong_answer=user_msg,
            correct_answer=evaluation.get('feedback', ''),
            item_type='conversation',
        )

    sys_prompt = SCENARIO_PROMPTS.get(scenario, SCENARIO_PROMPTS['school'])
    ctx = "\n".join(f"{m.get('role', 'user')}: {m.get('content', '')}" for m in history[-6:])
    turn_prompt = f"History:\n{ctx}\nUser: {user_msg}\nReply naturally in Tamil:" if ctx else user_msg
    reply_res = ask_gemini(turn_prompt, system_prompt=sys_prompt, max_tokens=200, user_id=uid)

    award_points(uid, 15, activity_type='conversation')
    return jsonify({
        'ai_available': True,
        'ai_reply': reply_res.get('text', ''),
        'evaluation': evaluation,
    })


# ─────────────────────────────────────────────────────────
# 7.3 Pronunciation Coach (Web Speech API ta-IN + Backend Alignment)
# ─────────────────────────────────────────────────────────

@advanced_bp.route('/api/pronunciation/evaluate', methods=['POST'])
def api_pronunciation_evaluate():
    if request.is_json:
        data = request.get_json() or {}
        target = (data.get('target_sentence') or '').strip()
        spoken = (data.get('spoken_transcript') or '').strip()
    else:
        target = (request.form.get('target_sentence') or '').strip()
        spoken = (request.form.get('spoken_transcript') or '').strip()

    if not target:
        return jsonify({'error': 'target_sentence is required.'}), 400
    if not spoken:
        return jsonify({'error': 'spoken_transcript is required (use browser microphone or text fallback).'}), 400

    uid = get_current_user_id()
    target_words = target.split()
    spoken_words = spoken.split()
    feedback = []
    matches = 0
    for idx, word in enumerate(target_words):
        said = spoken_words[idx] if idx < len(spoken_words) else ''
        ok = word == said
        if ok:
            matches += 1
        feedback.append({'syllable': word, 'correct': ok, 'user_said': said})

    score = round((matches / max(len(target_words), 1)) * 100)
    execute(
        'INSERT INTO pronunciation_sessions (user_id, target_sentence, transcribed, score, phoneme_feedback) '
        'VALUES (%s, %s, %s, %s, %s)',
        (uid, target, spoken, score, json.dumps(feedback, ensure_ascii=False)),
    )
    award_points(uid, 10, activity_type='pronunciation')
    return jsonify({'score': score, 'transcribed': spoken, 'feedback': feedback})


# ─────────────────────────────────────────────────────────
# 7.4 Tamil Writing Assistant
# ─────────────────────────────────────────────────────────

@advanced_bp.route('/api/writing/analyse', methods=['POST'])
def api_writing_analyse():
    data = request.get_json() or {}
    text = (data.get('text') or '').strip()
    if not text:
        return jsonify({'error': 'text is required.'}), 400
    if len(text) > Config.MAX_INPUT_LENGTH:
        return jsonify({'error': 'Text exceeds maximum length.'}), 400

    uid = get_current_user_id()
    prompt = (
        f"Analyse this Tamil paragraph across 5 dimensions (Grammar, Style, Vocabulary, Fluency, Complexity): '{text}'. "
        "Return JSON: {\"grammar\": {\"score\": int, \"explanation\": str, \"issues\": list}, "
        "\"style\": {\"score\": int, \"suggestions\": list}, \"vocabulary\": {\"score\": int, \"replacements\": list}, "
        "\"fluency\": {\"score\": int, \"comment\": str}, \"complexity\": {\"score\": int, \"grade_level\": str}, "
        "\"overall_score\": int, \"improved_version\": str}"
    )
    res = ask_gemini(
        prompt,
        system_prompt='You are a Tamil writing coach. Return strictly JSON.',
        max_tokens=900,
        user_id=uid,
        expect_json=True,
        required_keys=['grammar', 'overall_score', 'improved_version'],
    )
    if not res.get('ai_available'):
        return jsonify({'ai_available': False, 'message': res['message']})

    analysis = res['data']
    execute(
        'INSERT INTO writing_submissions (user_id, original_text, analysis_json, overall_score) VALUES (%s, %s, %s, %s)',
        (uid, text, json.dumps(analysis, ensure_ascii=False), int(analysis.get('overall_score', 0))),
    )
    if int(analysis.get('grammar', {}).get('score', 10)) < 7:
        log_activity_mistake(
            uid,
            'writing_grammar',
            text[:80],
            wrong_answer=text,
            correct_answer=analysis.get('improved_version', ''),
            item_type='writing',
        )
    award_points(uid, 20, activity_type='writing')
    return jsonify({'ai_available': True, **analysis})


# ─────────────────────────────────────────────────────────
# 7.5 AI Debate Mode
# ─────────────────────────────────────────────────────────

@advanced_bp.route('/api/debate/turn', methods=['POST'])
def api_debate_turn():
    data = request.get_json() or {}
    topic = (data.get('topic') or 'technology').strip()
    user_arg = (data.get('argument') or '').strip()
    if not user_arg:
        return jsonify({'error': 'argument is required.'}), 400
    if len(user_arg) > Config.MAX_INPUT_LENGTH:
        return jsonify({'error': 'Argument exceeds maximum length.'}), 400

    uid = get_current_user_id()
    score_res = ask_gemini(
        f"Score this Tamil debate argument on '{topic}': '{user_arg}'. "
        "Return JSON: {\"grammar\": int, \"logic\": int, \"vocabulary\": int, \"feedback\": str}",
        system_prompt='Return strictly JSON.',
        max_tokens=200,
        user_id=uid,
        expect_json=True,
        required_keys=['grammar', 'logic', 'vocabulary', 'feedback'],
    )
    if not score_res.get('ai_available'):
        return jsonify({'ai_available': False, 'message': score_res['message']})

    counter_res = ask_gemini(
        user_arg,
        system_prompt=f"You are debating in Tamil against the user on topic: {topic}. Reply with a 2-sentence counter-argument in Tamil.",
        max_tokens=250,
        user_id=uid,
    )
    award_points(uid, 15, activity_type='debate')
    return jsonify({
        'ai_available': True,
        'scores': score_res['data'],
        'ai_counter': counter_res.get('text', ''),
    })


# ─────────────────────────────────────────────────────────
# 7.6 Tamil Literature Explorer (Verified Corpus + Marked AI Notes)
# ─────────────────────────────────────────────────────────

@advanced_bp.route('/api/literature', methods=['GET'])
def api_literature_list():
    collection = (request.args.get('collection') or '').strip()
    if collection and collection != 'all':
        rows = query_all('SELECT * FROM literature_items WHERE collection = %s ORDER BY id', (collection,))
    else:
        rows = query_all('SELECT * FROM literature_items ORDER BY id')
    return jsonify(rows)


@advanced_bp.route('/api/literature/analyse', methods=['POST'])
def api_literature_analyse():
    data = request.get_json() or {}
    item_id = int(data.get('id', 1))
    item = query_one('SELECT * FROM literature_items WHERE id = %s', (item_id,))
    if not item:
        return jsonify({'error': 'Literature item not found.'}), 404

    if item.get('grammar_notes'):
        return jsonify({'ai_available': True, **item})

    uid = get_current_user_id()
    res = ask_gemini(
        f"Analyse this classical Tamil text grammatically: '{item['original']}'. "
        "Explain verb forms, poetic devices, and archaic words in 3 simple sentences.",
        max_tokens=300,
        user_id=uid,
    )
    if not res.get('ai_available'):
        return jsonify({
            'ai_available': False,
            'message': res['message'],
            **item,
            'grammar_notes': 'AI-generated grammar notes require GEMINI_API_KEY in .env.',
        })

    notes = f"[AI-generated] {res['text']}"
    execute('UPDATE literature_items SET grammar_notes = %s WHERE id = %s', (notes, item_id))
    item['grammar_notes'] = notes
    return jsonify({'ai_available': True, **item})


# ─────────────────────────────────────────────────────────
# 7.7 Emotion-Aware Tamil Generator
# ─────────────────────────────────────────────────────────

@advanced_bp.route('/api/emotion/transform', methods=['POST'])
def api_emotion_transform():
    data = request.get_json() or {}
    sentence = (data.get('sentence') or '').strip()
    register = (data.get('register') or 'friendly').strip()
    if not sentence:
        return jsonify({'error': 'sentence is required.'}), 400
    if len(sentence) > Config.MAX_INPUT_LENGTH:
        return jsonify({'error': 'Sentence exceeds maximum length.'}), 400

    register_map = {
        'formal': 'very formal, respectful Tamil (உயர்திணை)',
        'friendly': 'casual friendly spoken Tamil',
        'respectful': 'polite respectful Tamil',
        'angry': 'urgent/angry spoken Tamil',
        'village': 'rural Tamil Nadu village dialect',
        'slang': 'Chennai urban youth slang',
    }
    desc = register_map.get(register, 'standard Tamil')
    uid = get_current_user_id()
    res = ask_gemini(
        f"Rewrite this Tamil sentence in {desc} register: '{sentence}'. Return ONLY the rewritten sentence.",
        max_tokens=150,
        user_id=uid,
    )
    if not res.get('ai_available'):
        return jsonify({'ai_available': False, 'message': res['message'], 'original': sentence, 'register': register, 'transformed': ''})

    return jsonify({
        'ai_available': True,
        'original': sentence,
        'register': register,
        'transformed': res['text'].strip(),
    })


# ─────────────────────────────────────────────────────────
# 7.9 Multiplayer Battle (REST + Flask-SocketIO) + Challenges
# ─────────────────────────────────────────────────────────

@advanced_bp.route('/api/battle/join', methods=['POST'])
def api_battle_join():
    data = request.get_json() or {}
    username = (data.get('username') or 'Player').strip()
    room_code = (data.get('room_code') or '').strip()
    uid = get_current_user_id()

    if not room_code:
        room_code = str(random.randint(100000, 999999))
        execute(
            "INSERT INTO battle_rooms (room_code, host_id, status) VALUES (%s, %s, 'waiting')",
            (room_code, uid),
        )

    room = query_one('SELECT id, status FROM battle_rooms WHERE room_code = %s LIMIT 1', (room_code,))
    if not room:
        return jsonify({'error': 'Room not found.'}), 404

    existing = query_one(
        'SELECT id FROM battle_players WHERE room_id = %s AND username = %s LIMIT 1',
        (room['id'], username),
    )
    if not existing:
        execute(
            'INSERT INTO battle_players (room_id, user_id, username, score) VALUES (%s, %s, %s, 0)',
            (room['id'], uid, username),
        )

    return jsonify({'room_code': room_code, 'status': room['status'], 'username': username})


@advanced_bp.route('/api/battle/status', methods=['GET'])
def api_battle_status():
    room_code = (request.args.get('room_code') or '').strip()
    if not room_code:
        return jsonify({'error': 'room_code is required.'}), 400

    room = query_one('SELECT id, status, current_round FROM battle_rooms WHERE room_code = %s LIMIT 1', (room_code,))
    if not room:
        return jsonify({'error': 'Room not found.'}), 404

    players = query_all(
        'SELECT username, score FROM battle_players WHERE room_id = %s ORDER BY score DESC',
        (room['id'],),
    )
    return jsonify({
        'status': room['status'],
        'current_round': room['current_round'],
        'players': players,
    })


@advanced_bp.route('/api/battle/submit', methods=['POST'])
def api_battle_submit():
    data = request.get_json() or {}
    room_code = (data.get('room_code') or '').strip()
    username = (data.get('username') or '').strip()
    points = int(data.get('points', 0))

    room = query_one('SELECT id FROM battle_rooms WHERE room_code = %s LIMIT 1', (room_code,))
    if not room:
        return jsonify({'error': 'Room not found.'}), 404

    execute(
        'UPDATE battle_players SET score = score + %s WHERE room_id = %s AND username = %s',
        (points, room['id'], username),
    )
    execute('UPDATE battle_rooms SET current_round = current_round + 1 WHERE id = %s', (room['id'],))
    award_points(get_current_user_id(), 20, activity_type='battle')
    return jsonify({'status': 'points_recorded'})


@advanced_bp.route('/api/challenges', methods=['GET', 'POST'])
def api_challenges():
    uid = get_current_user_id()
    if request.method == 'POST':
        data = request.get_json() or {}
        opponent = (data.get('opponent_name') or '').strip()
        topic = (data.get('topic') or 'vocab').strip()
        score = int(data.get('score', 0))
        if not opponent:
            return jsonify({'error': 'opponent_name is required.'}), 400
        cid = execute(
            'INSERT INTO friend_challenges (challenger_id, opponent_name, topic, challenger_score) VALUES (%s, %s, %s, %s)',
            (uid, opponent, topic, score),
            return_id=True,
        )
        return jsonify({'id': cid, 'status': 'created'}), 201

    return jsonify(query_all('SELECT * FROM friend_challenges WHERE challenger_id = %s ORDER BY created_at DESC', (uid,)))


def register_socketio_events(socketio):
    @socketio.on('join_battle')
    def on_join_battle(data):
        room_code = (data or {}).get('room_code', '').strip()
        username = (data or {}).get('username', 'Player').strip()
        if not room_code:
            return
        join_room(room_code)
        room = query_one('SELECT id FROM battle_rooms WHERE room_code = %s', (room_code,))
        if room:
            if not query_one('SELECT id FROM battle_players WHERE room_id = %s AND username = %s', (room['id'], username)):
                execute('INSERT INTO battle_players (room_id, username, score) VALUES (%s, %s, 0)', (room['id'], username))
            players = query_all('SELECT username, score FROM battle_players WHERE room_id = %s ORDER BY score DESC', (room['id'],))
            if len(players) >= 2:
                execute("UPDATE battle_rooms SET status = 'active' WHERE id = %s", (room['id'],))
        else:
            players = [{'username': username, 'score': 0}]

        emit('player_joined', {'username': username, 'players': players, 'count': len(players)}, room=room_code)

    @socketio.on('start_battle')
    def on_start_battle(data):
        room_code = (data or {}).get('room_code', '').strip()
        question = (data or {}).get('question') or {
            'question': "What does 'பால்' (paal) mean?",
            'options': ['water', 'milk', 'rice', 'bread'],
            'answer': 'B',
        }
        _ACTIVE_QUESTIONS[room_code] = question
        execute("UPDATE battle_rooms SET status = 'active' WHERE room_code = %s", (room_code,))
        emit('battle_question', question, room=room_code)

    @socketio.on('submit_answer')
    def on_submit_answer(data):
        room_code = (data or {}).get('room_code', '').strip()
        username = (data or {}).get('username', 'Player').strip()
        answer = (data or {}).get('answer', '').strip()

        expected = _ACTIVE_QUESTIONS.get(room_code, {}).get('answer', 'B')
        correct = answer == expected
        points = 100 if correct else 0

        room = query_one('SELECT id FROM battle_rooms WHERE room_code = %s', (room_code,))
        leaderboard = []
        if room:
            if points:
                execute(
                    'UPDATE battle_players SET score = score + %s WHERE room_id = %s AND username = %s',
                    (points, room['id'], username),
                )
            execute('UPDATE battle_rooms SET current_round = current_round + 1 WHERE id = %s', (room['id'],))
            leaderboard = query_all(
                'SELECT username, score FROM battle_players WHERE room_id = %s ORDER BY score DESC',
                (room['id'],),
            )

        emit('answer_result', {
            'username': username,
            'correct': correct,
            'points': points,
            'leaderboard': leaderboard,
        }, room=room_code)


# ─────────────────────────────────────────────────────────
# 7.10 Offline Sync Queue & Bundle
# ─────────────────────────────────────────────────────────

@advanced_bp.route('/api/offline/bundle', methods=['GET'])
def api_offline_bundle():
    vocab = query_all('SELECT tamil_word, english_meaning, category, example_sentence FROM vocabulary ORDER BY id')
    phrases = query_all('SELECT scenario, title, speaker_a, speaker_b, english_a, english_b FROM dialogue_templates ORDER BY id')
    return jsonify({'vocabulary': vocab, 'phrases': phrases})


@advanced_bp.route('/api/offline/sync', methods=['POST'])
def api_offline_sync():
    data = request.get_json() or {}
    items = data.get('items') or []
    uid = get_current_user_id()
    synced_count = 0
    for item in items:
        action_type = item.get('action_type', 'offline_activity')
        payload = item.get('payload', {})
        execute(
            'INSERT INTO offline_sync_queue (user_id, action_type, payload_json, synced) VALUES (%s, %s, %s, TRUE)',
            (uid, action_type, json.dumps(payload, ensure_ascii=False)),
        )
        if action_type == 'save_sentence' and payload.get('sentence'):
            execute(
                'INSERT INTO saved_sentences (user_id, sentence, sentence_type, tense) VALUES (%s, %s, %s, %s)',
                (uid, payload['sentence'], payload.get('sentence_type', 'statement'), payload.get('tense', 'present')),
            )
        synced_count += 1
    return jsonify({'status': 'synced', 'count': synced_count})
