// frontend/static/js/offline_ai.js
// Phase 7.10: Offline Mode using IndexedDB cache + rule-based Tamil fallback + sync queue.

const OfflineTamilAI = {
  DB_NAME: 'tamil_nlp_offline',
  DB_VERSION: 1,

  openDB() {
    return new Promise((resolve, reject) => {
      if (!window.indexedDB) return reject(new Error('IndexedDB not supported'));
      const req = indexedDB.open(this.DB_NAME, this.DB_VERSION);
      req.onupgradeneeded = (e) => {
        const db = e.target.result;
        if (!db.objectStoreNames.contains('cache')) db.createObjectStore('cache', { keyPath: 'key' });
        if (!db.objectStoreNames.contains('sync_queue')) db.createObjectStore('sync_queue', { keyPath: 'id', autoIncrement: true });
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error);
    });
  },

  async cacheBundle() {
    if (!navigator.onLine) return;
    try {
      const res = await fetch('/api/offline/bundle');
      if (!res.ok) return;
      const data = await res.json();
      const db = await this.openDB();
      const tx = db.transaction('cache', 'readwrite');
      tx.objectStore('cache').put({ key: 'bundle', value: data, updatedAt: Date.now() });
    } catch (e) {
      console.warn('Offline bundle cache skipped:', e.message);
    }
  },

  async getCachedBundle() {
    try {
      const db = await this.openDB();
      return await new Promise((resolve) => {
        const tx = db.transaction('cache', 'readonly');
        const req = tx.objectStore('cache').get('bundle');
        req.onsuccess = () => resolve(req.result ? req.result.value : null);
        req.onerror = () => resolve(null);
      });
    } catch {
      return null;
    }
  },

  async queueOfflineAction(actionType, payload) {
    try {
      const db = await this.openDB();
      const tx = db.transaction('sync_queue', 'readwrite');
      tx.objectStore('sync_queue').add({ action_type: actionType, payload, createdAt: Date.now() });
    } catch (e) {
      console.warn('Queue failed:', e.message);
    }
  },

  async flushSyncQueue() {
    if (!navigator.onLine) return;
    try {
      const db = await this.openDB();
      const items = await new Promise((resolve) => {
        const tx = db.transaction('sync_queue', 'readonly');
        const req = tx.objectStore('sync_queue').getAll();
        req.onsuccess = () => resolve(req.result || []);
        req.onerror = () => resolve([]);
      });
      if (!items.length) return;
      const res = await fetch('/api/offline/sync', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ items }),
      });
      if (res.ok) {
        const tx = db.transaction('sync_queue', 'readwrite');
        tx.objectStore('sync_queue').clear();
      }
    } catch (e) {
      console.warn('Offline sync failed:', e.message);
    }
  },

  offlineRuleCheck(text) {
    const clean = (text || '').trim();
    const hasTamil = /[\u0B80-\u0BFF]/.test(clean);
    return {
      original: clean,
      corrected: clean,
      explanation: hasTamil
        ? 'Offline Rule Check: Tamil script verified. Ensure Subject-Object-Verb (SOV) order.'
        : 'Offline Rule Check: Please enter Tamil script characters.',
    };
  },
};

window.OfflineTamilAI = OfflineTamilAI;
document.addEventListener('DOMContentLoaded', () => {
  OfflineTamilAI.cacheBundle();
});
