# backend/routes/learner.py
# Phase 6: Intelligent Personalised Learning Engine (15 API routes).

from flask import Blueprint, jsonify, request

from services.auth import get_current_user_id
from ai_learner.profiler import build_profile, build_profile_async, get_profile
from ai_learner.difficulty import adjust_difficulty
from ai_learner.weakness_detector import get_ranked_weaknesses, log_activity_mistake, resolve_weakness
from ai_learner.path_generator import generate_learning_path, get_learning_path
from ai_learner.memory_system import get_due_reviews, process_review, record_mistake
from ai_learner.recommender import recommend_next_activity
from ai_learner.scheduler import get_weekly_schedule
from ai_learner.heatmap import get_heatmap_data
from ai_learner.daily_goals import get_today_goal, update_goal_xp
from ai_learner.predictor import predict_next_milestone

learner_bp = Blueprint('learner', __name__)


@learner_bp.route('/api/profile/build', methods=['POST'])
def api_build_profile():
    data = request.get_json(silent=True) or {}
    uid = int(data.get('user_id') or get_current_user_id())
    if data.get('sync'):
        return jsonify(build_profile(uid))
    return jsonify(build_profile_async(uid)), 202


@learner_bp.route('/api/profile', methods=['GET'])
@learner_bp.route('/api/profile/<int:uid>', methods=['GET'])
def api_get_profile(uid=None):
    target_uid = uid if uid is not None else get_current_user_id()
    return jsonify(get_profile(target_uid))


@learner_bp.route('/api/profile/weaknesses', methods=['GET'])
@learner_bp.route('/api/profile/<int:uid>/weaknesses', methods=['GET'])
def api_get_weaknesses(uid=None):
    target_uid = uid if uid is not None else get_current_user_id()
    return jsonify(get_ranked_weaknesses(target_uid))


@learner_bp.route('/api/profile/weaknesses/resolve', methods=['POST'])
def api_resolve_weakness():
    data = request.get_json() or {}
    concept = (data.get('concept') or '').strip()
    if not concept:
        return jsonify({'error': 'concept is required.'}), 400
    resolve_weakness(get_current_user_id(), concept)
    return jsonify({'status': 'resolved'})


@learner_bp.route('/api/difficulty/adjust', methods=['POST'])
def api_adjust_difficulty():
    data = request.get_json(silent=True) or {}
    uid = int(data.get('user_id') or get_current_user_id())
    accuracy = data.get('recent_accuracy')
    return jsonify(adjust_difficulty(uid, recent_accuracy=accuracy))


@learner_bp.route('/api/path', methods=['GET'])
@learner_bp.route('/api/path/<int:uid>', methods=['GET'])
def api_get_path(uid=None):
    target_uid = uid if uid is not None else get_current_user_id()
    return jsonify(get_learning_path(target_uid))


@learner_bp.route('/api/path/generate', methods=['POST'])
def api_generate_path():
    data = request.get_json(silent=True) or {}
    uid = int(data.get('user_id') or get_current_user_id())
    return jsonify(generate_learning_path(uid))


@learner_bp.route('/api/memory/due', methods=['GET'])
@learner_bp.route('/api/memory/<int:uid>/due', methods=['GET'])
def api_memory_due(uid=None):
    target_uid = uid if uid is not None else get_current_user_id()
    return jsonify(get_due_reviews(target_uid))


@learner_bp.route('/api/memory/record', methods=['POST'])
def api_memory_record():
    data = request.get_json() or {}
    concept = (data.get('concept') or '').strip()
    phrase = (data.get('phrase') or '').strip()
    wrong = (data.get('wrong') or '').strip()
    correct = (data.get('correct') or '').strip()
    if not concept or not phrase:
        return jsonify({'error': 'concept and phrase are required.'}), 400
    uid = int(data.get('user_id') or get_current_user_id())
    mid = log_activity_mistake(uid, concept, phrase, wrong_answer=wrong, correct_answer=correct)
    return jsonify({'status': 'recorded', 'id': mid})


@learner_bp.route('/api/memory/review', methods=['POST'])
def api_memory_review():
    data = request.get_json() or {}
    mid = int(data.get('id', 0))
    quality = int(data.get('quality', 3))
    if not mid:
        return jsonify({'error': 'id is required.'}), 400
    uid = get_current_user_id()
    res = process_review(mid, quality, user_id=uid)
    if not res:
        return jsonify({'error': 'Memory item not found.'}), 404
    return jsonify({'status': 'processed', **res})


@learner_bp.route('/api/recommend', methods=['GET'])
@learner_bp.route('/api/recommend/<int:uid>', methods=['GET'])
def api_recommend(uid=None):
    target_uid = uid if uid is not None else get_current_user_id()
    return jsonify(recommend_next_activity(target_uid))


@learner_bp.route('/api/schedule', methods=['GET'])
@learner_bp.route('/api/schedule/<int:uid>', methods=['GET'])
@learner_bp.route('/api/revision/schedule', methods=['GET'])
def api_schedule(uid=None):
    target_uid = uid if uid is not None else get_current_user_id()
    return jsonify(get_weekly_schedule(target_uid))


@learner_bp.route('/api/heatmap', methods=['GET'])
@learner_bp.route('/api/heatmap/<int:uid>', methods=['GET'])
def api_heatmap(uid=None):
    target_uid = uid if uid is not None else get_current_user_id()
    return jsonify(get_heatmap_data(target_uid, days=365))


@learner_bp.route('/api/goals/today', methods=['GET'])
@learner_bp.route('/api/goals/<int:uid>/today', methods=['GET'])
def api_goals_today(uid=None):
    target_uid = uid if uid is not None else get_current_user_id()
    return jsonify(get_today_goal(target_uid))


@learner_bp.route('/api/goals/update', methods=['POST'])
def api_goals_update():
    data = request.get_json() or {}
    uid = int(data.get('user_id') or get_current_user_id())
    xp_delta = int(data.get('xp_delta', 0))
    target_xp = data.get('target_xp')
    goal_type = data.get('goal_type')
    return jsonify(update_goal_xp(uid, xp_delta=xp_delta, target_xp=target_xp, goal_type=goal_type))


@learner_bp.route('/api/predict', methods=['GET'])
@learner_bp.route('/api/predict/<int:uid>', methods=['GET'])
def api_predict(uid=None):
    target_uid = uid if uid is not None else get_current_user_id()
    return jsonify(predict_next_milestone(target_uid))
