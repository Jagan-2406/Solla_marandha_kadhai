// frontend/static/js/app_common.js
// Shared utilities: XSS escaping, theme toggle, TTS playback, AI graceful notice, offline sync queue.

function escapeHtml(str) {
  if (str === null || str === undefined) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function showAiBanner(containerId, message) {
  const el = document.getElementById(containerId);
  if (!el) return;
  el.textContent = message || 'AI features require GEMINI_API_KEY in .env. Non-AI features remain available.';
  el.classList.remove('hidden');
}

async function speakTamil(text, btn) {
  const clean = (text || '').trim();
  if (!clean) return;
  if (btn) btn.disabled = true;
  try {
    const res = await fetch('/tts', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text: clean }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      if (res.status === 503 && btn) {
        btn.title = err.error || 'TTS unavailable offline';
      }
      throw new Error(err.error || 'TTS unavailable');
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const audio = new Audio(url);
    audio.onended = () => URL.revokeObjectURL(url);
    await audio.play();
  } catch (e) {
    console.warn('TTS notice:', e.message);
  } finally {
    if (btn) btn.disabled = false;
  }
}

function setupThemeToggle() {
  const btn = document.getElementById('theme-toggle');
  const saved = localStorage.getItem('theme') || 'dark';
  document.body.classList.remove('dark-mode', 'light-mode');
  document.body.classList.add(saved === 'light' ? 'light-mode' : 'dark-mode');
  if (!btn) return;
  btn.addEventListener('click', () => {
    const isDark = document.body.classList.contains('dark-mode');
    document.body.classList.toggle('dark-mode', !isDark);
    document.body.classList.toggle('light-mode', isDark);
    localStorage.setItem('theme', isDark ? 'light' : 'dark');
  });
}

async function logoutUser() {
  await fetch('/api/auth/logout', { method: 'POST' });
  window.location.href = '/login';
}

document.addEventListener('DOMContentLoaded', () => {
  setupThemeToggle();
  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('/static/sw.js').catch(() => {});
  }
  const badge = document.getElementById('offline-status-badge');
  const updateNet = () => {
    if (!badge) return;
    if (navigator.onLine) {
      badge.textContent = 'Online';
      badge.style.color = '#10b981';
      if (window.OfflineTamilAI && typeof window.OfflineTamilAI.flushSyncQueue === 'function') {
        window.OfflineTamilAI.flushSyncQueue();
      }
    } else {
      badge.textContent = 'Offline Mode';
      badge.style.color = '#f59e0b';
    }
  };
  window.addEventListener('online', updateNet);
  window.addEventListener('offline', updateNet);
  updateNet();
});
