/**
 * Admin event switcher: pick the active event, create a new one, see every past event, free disk space by
 * clearing an event's audio/video. Loaded after admin-settings.js.
 */
(function () {
  'use strict';

  const esc = (v) => (window.escapeHtml ? window.escapeHtml(v) : String(v));
  const nice = (v) => (window.cleanEventName ? window.cleanEventName(v) : String(v));
  const toast = (m, err) => (typeof showToast === 'function' ? showToast(m, err) : console.log(m));
  const api = async (path, opts) => {
    const res = await fetch(path, opts);
    let data = null;
    try { data = await res.json(); } catch (e) { /* no body */ }
    if (!res.ok) throw new Error((data && data.detail) || `Request failed (${res.status})`);
    return data;
  };
  const post = (path, body) => api(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body || {}) });
  const fmtBytes = (b) => (b >= 1073741824 ? `${(b / 1073741824).toFixed(1)} GB` : b >= 1048576 ? `${(b / 1048576).toFixed(1)} MB` : b >= 1024 ? `${Math.round(b / 1024)} KB` : `${b} B`);
  const show = (id) => document.getElementById(id)?.classList.remove('hidden');
  const hide = (id) => document.getElementById(id)?.classList.add('hidden');

  let state = null;

  async function load() {
    try { state = await api('/api/admin/events'); } catch (e) { return; }
    const bar = document.getElementById('event-bar');
    if (!bar) return;
    bar.classList.remove('hidden');
    const sel = document.getElementById('event-select');
    sel.innerHTML = state.events.map((e) => `<option value="${esc(e.id)}" ${e.active ? 'selected' : ''}>${esc(nice(e.name))}${e.start_time ? ' · ' + esc(e.start_time) : ''}</option>`).join('');
    sel.disabled = !state.switching_enabled;
    document.getElementById('new-event-btn').disabled = !state.switching_enabled;
    document.getElementById('new-event-btn').title = state.switching_enabled ? '' : 'Multiple events are off: EVENT_DIR pins a single folder.';
    renderManage();
    if (window.lucide) lucide.createIcons();
  }

  function renderManage() {
    const body = document.getElementById('events-table-body');
    if (!body || !state) return;
    body.innerHTML = state.events.map((e) => `
      <tr class="${e.active ? 'active' : ''}">
        <th scope="row" class="as-row-head"><div class="name">${esc(nice(e.name))}${e.active ? '<span class="as-badge ok">Active</span>' : ''}</div>
          <div class="id">${esc(e.id)}${e.start_time ? ' &middot; ' + esc(e.start_time) : ''}</div></th>
        <td>${e.performances}<span class="muted"> &middot; ${e.participants} people</span></td>
        <td class="num">${e.potluck_taken}/${e.potluck_total}</td>
        <td class="num">${e.paid || 0}</td>
        <td>${e.media_files ? `${e.media_files} files &middot; ${fmtBytes(e.media_bytes)}` : '<span class="muted">none</span>'}</td>
        <td>${esc(e.last_activity || '')}</td>
        <td class="acts">
          <button type="button" class="ev-activate as-btn as-btn-sm" data-id="${esc(e.id)}" ${e.active || !state.switching_enabled ? 'disabled' : ''}>Make active</button>
          <button type="button" class="ev-clear as-btn as-btn-sm as-btn-danger" data-id="${esc(e.id)}" ${e.media_files ? '' : 'disabled'}>Clear media</button>
          <button type="button" class="ev-delete as-btn as-btn-sm as-btn-danger" data-id="${esc(e.id)}" ${e.active || !state.switching_enabled ? 'disabled title="The active event cannot be deleted. Switch to another event first."' : ''}>Delete event</button>
        </td></tr>`).join('') || '<tr><td colspan="7" class="empty">No events yet.</td></tr>';
    body.querySelectorAll('.ev-activate').forEach((b) => b.addEventListener('click', () => switchTo(b.dataset.id)));
    body.querySelectorAll('.ev-clear').forEach((b) => b.addEventListener('click', () => askClear(b.dataset.id)));
    body.querySelectorAll('.ev-delete').forEach((b) => b.addEventListener('click', () => openDeleteDialog(b.dataset.id)));
  }

  /** Delete event: typed confirmation of the event name; the server refuses the active event and saves a database backup first. */
  async function openDeleteDialog(id) {
    if (!state) { try { state = await api('/api/admin/events'); } catch (e) { return; } }
    const ev = state.events.find((e) => e.id === id);
    if (!ev) return;
    let wrap = document.getElementById('delete-event-dialog');
    if (!wrap) {
      wrap = document.createElement('div');
      wrap.id = 'delete-event-dialog';
      wrap.className = 'ad-dialog-wrap';
      document.body.appendChild(wrap);
    }
    const name = ev.name;
    wrap.innerHTML = `<div class="ad-dialog" role="alertdialog" aria-modal="true" aria-labelledby="de-title" aria-describedby="de-desc">
      <div class="ad-dialog-h"><div><h2 id="de-title" tabindex="-1">Delete ${esc(nice(name))}?</h2>
        <p id="de-desc">This removes the whole event: ${esc(ev.performances)} act(s), ${esc(ev.potluck_taken)} dish claim(s), payments, settings and ${esc(ev.media_files ? `${ev.media_files} audio/video file(s) (${fmtBytes(ev.media_bytes)})` : 'no audio/video')}. A copy of its database is saved first (media files are not kept). This cannot be undone from here.</p></div></div>
      <label class="ad-field"><span>Type the event name <strong>${esc(name)}</strong> to confirm</span>
        <input type="text" id="de-confirm" class="ad-input" placeholder="${esc(name)}" autocomplete="off" autocapitalize="off" spellcheck="false"></label>
      <p id="de-err" class="ad-err hidden" role="alert"></p>
      <div class="ad-dialog-foot"><button type="button" id="de-cancel" class="admin-btn admin-btn-secondary">Cancel</button>
        <button type="button" id="de-go" class="admin-btn admin-btn-solid-danger" disabled>Delete event</button></div></div>`;
    wrap.classList.remove('hidden');
    const input = document.getElementById('de-confirm');
    const go = document.getElementById('de-go');
    const close = () => { wrap.classList.add('hidden'); wrap.innerHTML = ''; };
    input.addEventListener('input', () => { go.disabled = input.value.trim() !== name.trim(); });
    document.getElementById('de-cancel').onclick = close;
    wrap.onclick = (e) => { if (e.target === wrap) close(); };
    wrap.onkeydown = (e) => { if (e.key === 'Escape') { e.preventDefault(); close(); } };
    go.onclick = async () => {
      go.disabled = true;
      try {
        const res = await api(`/api/admin/events/${encodeURIComponent(id)}`, { method: 'DELETE', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ confirm: input.value.trim() }) });
        toast(`Deleted "${nice(name)}". Database copy saved as ${res.backup}`);
        close();
        setTimeout(() => location.reload(), 600);
      } catch (e) {
        const m = document.getElementById('de-err');
        m.textContent = e.message;
        m.classList.remove('hidden');
        go.disabled = false;
      }
    };
    input.focus();
  }
  window.adOpenDeleteEventDialog = openDeleteDialog;

  async function switchTo(id) {
    const ev = state.events.find((e) => e.id === id);
    if (!window.confirm(`Switch to "${ev ? nice(ev.name) : id}"?\n\nSign-up, the live screen, the console and every other page will show that event right away.`)) { await load(); return; }
    try {
      await post(`/api/admin/events/${encodeURIComponent(id)}/activate`);
      toast('Switched event');
      setTimeout(() => location.reload(), 400);
    } catch (e) { toast(e.message, true); load(); }
  }

  function askClear(id) {
    // One clear-media confirmation: use the board-style dialog when the System data is loaded.
    if (typeof window.adOpenClearDialog === 'function') {
      window.adOpenClearDialog(id, document.activeElement);
      const dlg = document.getElementById('clear-media-dialog');
      if (dlg && !dlg.classList.contains('hidden')) return;
    }
    const ev = state.events.find((e) => e.id === id);
    const box = document.getElementById('clear-media-box');
    box.classList.remove('hidden');
    box.innerHTML = `
      <strong class="t">Clear media for "${esc(nice(ev.name))}"?</strong>
      <p>This permanently deletes <strong>${ev.media_files} audio/video file(s) (${fmtBytes(ev.media_bytes)})</strong> from this event's <code>tracks/</code>, <code>tracks/_archive/</code> and <code>incoming/</code> folders.
      Sign-ups, potluck, payments and settings are <strong>kept</strong>. Acts will show "no track" again.${ev.active ? ' <strong>This is the active event.</strong>' : ''}</p>
      <p>Copies in a browser's offline vault or in a cloud sync target are not touched.</p>
      <div class="as-confirm-row">
        <label for="clear-confirm" class="as-hidden-label">Type ${esc(id)} to confirm</label>
        <input id="clear-confirm" placeholder="Type ${esc(id)} to confirm" autocomplete="off" class="as-input as-mono">
        <button type="button" id="clear-cancel" class="as-btn">Cancel</button>
        <button type="button" id="clear-go" class="as-btn as-btn-danger" disabled>Delete media</button>
      </div>`;
    const input = document.getElementById('clear-confirm');
    const go = document.getElementById('clear-go');
    input.addEventListener('input', () => { go.disabled = input.value.trim() !== id; });
    document.getElementById('clear-cancel').onclick = () => box.classList.add('hidden');
    go.onclick = async () => {
      go.disabled = true;
      try {
        const res = await post(`/api/admin/events/${encodeURIComponent(id)}/clear-media`, { confirm: input.value.trim() });
        toast(`Deleted ${res.files_deleted} file(s), freed ${fmtBytes(res.bytes_freed)}`);
        box.classList.add('hidden');
        await load();
      } catch (e) { toast(e.message, true); go.disabled = false; }
    };
    box.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }

  function openNew() {
    const copy = document.getElementById('ne-copy');
    copy.innerHTML = `<option value="current">The current event (rules, switches, potluck menu)</option><option value="none">Blank (defaults, no potluck menu)</option>` +
      state.events.filter((e) => !e.active).map((e) => `<option value="${esc(e.id)}">${esc(nice(e.name))}</option>`).join('');
    ['ne-name', 'ne-start', 'ne-venue'].forEach((i) => { document.getElementById(i).value = ''; });
    hide('ne-error');
    show('new-event-modal');
    document.getElementById('ne-name').focus();
  }

  async function create() {
    const err = document.getElementById('ne-error');
    err.classList.add('hidden');
    const btn = document.getElementById('ne-create');
    btn.disabled = true;
    try {
      await post('/api/admin/events', {
        name: document.getElementById('ne-name').value,
        start_time: document.getElementById('ne-start').value.trim(),
        venue: document.getElementById('ne-venue').value.trim(),
        copy_from: document.getElementById('ne-copy').value,
        activate: document.getElementById('ne-activate').checked,
      });
      toast('Event created');
      try { sessionStorage.removeItem('wizard_dismissed'); } catch (e) { /* ignore */ }
      setTimeout(() => location.reload(), 400);
    } catch (e) {
      err.textContent = e.message;
      err.classList.remove('hidden');
      btn.disabled = false;
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    document.getElementById('event-select')?.addEventListener('change', (e) => switchTo(e.target.value));
    document.getElementById('new-event-btn')?.addEventListener('click', openNew);
    document.getElementById('ne-create')?.addEventListener('click', create);
    document.getElementById('manage-events-btn')?.addEventListener('click', async () => { await load(); show('manage-events-modal'); document.getElementById('me-title')?.focus(); if (window.lucide) lucide.createIcons(); });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape') { hide('new-event-modal'); hide('manage-events-modal'); } });
    document.querySelectorAll('[data-close-modal]').forEach((b) => b.addEventListener('click', () => { hide('new-event-modal'); hide('manage-events-modal'); }));
    if (typeof window.loadAllAdminData === 'function') {
      const original = window.loadAllAdminData;
      window.loadAllAdminData = async function () {
        await original.apply(this, arguments);
        load();
      };
    }
  });
})();
