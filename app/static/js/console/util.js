import { S, hooks } from "./state.js";

export function getAuthHeaders() {
  const headers = {};
  if (S.userAdminPin) {
    headers['X-Admin-PIN'] = S.userAdminPin;
  }
  return headers;
}

// Sign-in handling. A 401/403 from any console action means the session is gone: ask for the PIN
// and retry once. It is never an "offline" condition, so it must never reach the offline queue.
export function isAuthFailure(res) {
  return Boolean(res) && (res.status === 401 || res.status === 403);
}

let signInWaiters = [];
export function waitForSignIn() {
  return new Promise(resolve => {
    signInWaiters.push(resolve);
    if (hooks.showAuthModal) hooks.showAuthModal();
  });
}
export function signInCompleted() {
  const waiting = signInWaiters;
  signInWaiters = [];
  waiting.forEach(resolve => resolve());
}

export class AuthError extends Error {
  constructor(message = 'Sign in again to continue') {
    super(message);
    this.name = 'AuthError';
    this.isAuth = true;
  }
}

// fetch() with fresh PIN headers on every attempt. On 401/403: open the PIN dialog, wait for a
// successful sign-in, retry once. A second auth failure throws AuthError (callers must not queue it).
export async function authedFetch(url, options = {}) {
  const attempt = () => fetch(url, {...options, headers: {...(options.headers || {}), ...getAuthHeaders()}});
  let res = await attempt();
  if (!isAuthFailure(res)) return res;
  await waitForSignIn();
  res = await attempt();
  if (isAuthFailure(res)) throw new AuthError();
  return res;
}

export function showToast(message, type = 'success') {
  const toast = document.getElementById('toast');
  const msgEl = document.getElementById('toast-message');
  const iconEl = document.getElementById('toast-icon');

  msgEl.textContent = message;
  if (type === 'error') {
    iconEl.innerHTML = '<i data-lucide="alert-triangle"></i>';
    toast.className = 'c-toast is-show is-error';
  } else {
    iconEl.innerHTML = '<i data-lucide="check-circle"></i>';
    toast.className = 'c-toast is-show';
  }

  if (window.lucide) lucide.createIcons();

  setTimeout(() => {
    toast.className = 'c-toast';
  }, 3500);
}

export function formatTimeAgo(isoString) {
  if (!isoString) return 'Just now';
  const date = new Date(isoString);
  const now = new Date();
  const diffSec = Math.floor((now - date) / 1000);
  if (diffSec < 15) return 'Just now';
  if (diffSec < 60) return `${diffSec}s ago`;
  const diffMin = Math.floor(diffSec / 60);
  if (diffMin < 60) return `${diffMin}m ago`;
  const diffHr = Math.floor(diffMin / 60);
  return `${diffHr}h ago`;
}

export function formatTime(seconds) {
  if (isNaN(seconds) || seconds === 0) return '0:00';
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}:${s < 10 ? '0' : ''}${s}`;
}

export function formatRemainingTime(currentTime, duration) {
  if (!Number.isFinite(duration) || duration <= 0) return '--:--';
  const current = Number.isFinite(currentTime) ? Math.max(0, currentTime) : 0;
  const seconds = Math.max(0, Math.ceil(duration - current));
  const minutesText = String(Math.floor(seconds / 60)).padStart(2, '0');
  const secondsText = String(seconds % 60).padStart(2, '0');
  return `-${minutesText}:${secondsText}`;
}

export function updatePlayerRemainingTime(currentTime, duration) {
  const readout = document.getElementById('player-remaining-time');
  if (readout) readout.textContent = formatRemainingTime(currentTime, duration);
}

export function updatePlayerTimeReadouts(currentTime, duration, item, includeDuration = false) {
  const acoustic = item && (item.track_status === 'Acoustic' || item.is_acoustic === true || /acoustic/i.test(item.performance_type || ''));
  if (!item || acoustic) return false;
  const current = document.getElementById('player-current-time');
  if (current) current.textContent = formatTime(currentTime);
  if (includeDuration) {
    const total = document.getElementById('player-duration');
    if (total) total.textContent = formatTime(duration);
  }
  updatePlayerRemainingTime(currentTime, duration);
  return true;
}

export function escapeHtml(str) {
  if (!str) return '';
  return String(str).replace(/[&<>"']/g, (m) => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;'
  })[m]);
}

