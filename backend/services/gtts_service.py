# backend/services/gtts_service.py
# Cached Tamil Text-to-Speech via gTTS with hashed filenames and periodic cleanup.

import hashlib
import os
import uuid
from gtts import gTTS
from config import Config


def _cleanup_cache(cache_dir, max_files):
    try:
        files = [
            os.path.join(cache_dir, f)
            for f in os.listdir(cache_dir)
            if f.endswith('.mp3')
        ]
        if len(files) <= max_files:
            return
        files.sort(key=lambda p: os.path.getmtime(p))
        for old_file in files[:len(files) - max_files]:
            try:
                os.remove(old_file)
            except OSError:
                pass
    except OSError:
        pass


def synthesize_tamil(text):
    clean = (text or '').strip()
    if not clean:
        raise ValueError('Text is required for TTS.')
    if len(clean) > Config.MAX_TTS_LENGTH:
        raise ValueError(f'Text exceeds maximum TTS length of {Config.MAX_TTS_LENGTH} characters.')

    os.makedirs(Config.AUDIO_CACHE_DIR, exist_ok=True)
    digest = hashlib.sha256(clean.encode('utf-8')).hexdigest()[:24]
    target_path = os.path.join(Config.AUDIO_CACHE_DIR, f'{digest}.mp3')

    if os.path.isfile(target_path) and os.path.getsize(target_path) > 0:
        return target_path

    tmp_path = os.path.join(Config.AUDIO_CACHE_DIR, f'{digest}_{uuid.uuid4().hex[:8]}.tmp')
    try:
        tts_obj = gTTS(text=clean, lang='ta')
        tts_obj.save(tmp_path)
        os.replace(tmp_path, target_path)
        _cleanup_cache(Config.AUDIO_CACHE_DIR, Config.AUDIO_CACHE_MAX_FILES)
        return target_path
    except Exception as exc:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        raise RuntimeError(f'Tamil TTS unavailable: {exc}') from exc
