# backend/services/gemini_service.py
# Shared Google Gemini AI service with JSON extraction, rate limiting, and graceful degradation.

import json
import re
import time
import urllib.request
from collections import defaultdict, deque

from config import Config

_USER_CALL_HISTORY = defaultdict(deque)
_PLACEHOLDER_KEYS = {'', 'your_gemini_api_key_here', 'your-gemini-api-key', 'replace_me'}


def is_ai_available():
    key = (Config.GEMINI_API_KEY or '').strip()
    return bool(key) and key.lower() not in _PLACEHOLDER_KEYS


def check_rate_limit(user_id):
    now = time.time()
    window = 3600.0
    q = _USER_CALL_HISTORY[user_id]
    while q and now - q[0] > window:
        q.popleft()
    if len(q) >= Config.AI_RATE_LIMIT_PER_HOUR:
        return False
    q.append(now)
    return True


def parse_ai_json(raw_text, required_keys=None):
    """Strips markdown fences, extracts JSON object or array, and validates required keys."""
    if not raw_text or not isinstance(raw_text, str):
        return None, 'Empty AI response.'

    cleaned = raw_text.strip()
    fence_match = re.search(r'```(?:json)?\s*([\s\S]*?)```', cleaned, re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    parsed = None
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        obj_match = re.search(r'(\{[\s\S]*\}|\[[\s\S]*\])', cleaned)
        if obj_match:
            try:
                parsed = json.loads(obj_match.group(1))
            except json.JSONDecodeError as exc:
                return None, f'Invalid JSON from AI: {exc}'
        else:
            return None, 'No JSON structure found in AI response.'

    if required_keys and isinstance(parsed, dict):
        missing = [k for k in required_keys if k not in parsed]
        if missing:
            return None, f'AI JSON missing required keys: {missing}'

    return parsed, None


def ask_gemini(prompt, system_prompt=None, max_tokens=600, user_id=1, expect_json=False, required_keys=None):
    """
    Calls Google Gemini REST API when GEMINI_API_KEY is configured.
    Returns a structured dict with 'ai_available': True/False for graceful degradation.
    """
    if not is_ai_available():
        return {
            'ai_available': False,
            'message': 'AI features require a valid GEMINI_API_KEY in .env. Non-AI features remain fully available.',
        }

    if not check_rate_limit(user_id):
        return {
            'ai_available': False,
            'rate_limited': True,
            'message': f'Rate limit exceeded ({Config.AI_RATE_LIMIT_PER_HOUR} AI requests/hour). Please try again later.',
        }

    try:
        url = (
            f'https://generativelanguage.googleapis.com/v1beta/models/'
            f'{Config.GEMINI_MODEL}:generateContent?key={Config.GEMINI_API_KEY}'
        )
        payload = {
            'contents': [{'parts': [{'text': prompt}]}],
            'generationConfig': {'maxOutputTokens': max_tokens},
        }
        if system_prompt:
            payload['systemInstruction'] = {'parts': [{'text': system_prompt}]}

        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json'},
            method='POST',
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = json.loads(resp.read().decode('utf-8'))

        candidates = body.get('candidates') or []
        parts = (candidates[0].get('content') or {}).get('parts') or [] if candidates else []
        text = parts[0].get('text', '') if parts else ''

        if expect_json:
            data, err = parse_ai_json(text, required_keys=required_keys)
            if err:
                return {'ai_available': False, 'message': err, 'raw': text}
            return {'ai_available': True, 'data': data}

        return {'ai_available': True, 'text': text}
    except Exception as exc:
        return {
            'ai_available': False,
            'message': f'Gemini API unavailable: {exc}',
        }
