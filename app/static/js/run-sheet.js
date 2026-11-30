// Read-only run sheet. Data comes from the admin-only /api/admin/run-sheet; a 401 shows the PIN form.
(function () {
  'use strict';
  const list = document.getElementById('acts');
  const form = document.getElementById('signin');
  const updated = document.getElementById('updated');
  const err = document.getElementById('err');

  function render(acts) {
    list.textContent = '';
    acts.forEach((a) => {
      const li = document.createElement('li');
      if (a.current) li.className = 'current';
      if (a.status === 'Performed' || a.status === 'Done') li.classList.add('done');
      const num = document.createElement('span');
      num.className = 'num';
      num.textContent = a.number == null ? '-' : String(a.number).padStart(2, '0');
      const who = document.createElement('span');
      who.className = 'who';
      who.textContent = a.performer;
      if (a.current) {
        const now = document.createElement('div');
        now.className = 'now';
        now.textContent = 'On stage now';
        who.prepend(now);
      }
      const song = document.createElement('span');
      song.className = 'song';
      song.textContent = a.song || 'No song title yet';
      const pill = document.createElement('span');
      pill.className = 'pill ' + (a.track === 'Needs track' ? 'need' : 'ok');
      pill.textContent = a.track;
      li.append(num, who, pill, song);
      list.append(li);
    });
  }

  async function load() {
    try {
      const res = await fetch('/api/admin/run-sheet', { credentials: 'same-origin' });
      if (res.status === 401 || res.status === 403) {
        form.style.display = 'block';
        list.textContent = '';
        updated.textContent = 'Signed out';
        return;
      }
      if (!res.ok) throw new Error(String(res.status));
      const data = await res.json();
      form.style.display = 'none';
      const acts = data.acts || [];
      render(acts);
      updated.textContent = acts.length
        ? 'Updated ' + new Date().toLocaleTimeString() + ' (refreshes every 20 s)'
        : 'No acts yet.';
    } catch (e) {
      updated.textContent = 'Could not load. Retrying...';
    }
  }

  form.addEventListener('submit', async (ev) => {
    ev.preventDefault();
    err.textContent = '';
    try {
      const res = await fetch('/api/auth/login', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ pin: document.getElementById('pin').value.trim() }),
      });
      if (!res.ok) { err.textContent = res.status === 429 ? 'Too many attempts, try again later.' : 'Incorrect PIN.'; return; }
      document.getElementById('pin').value = '';
      load();
    } catch (e) {
      err.textContent = 'Could not sign in. Check the connection.';
    }
  });

  load();
  setInterval(load, 20000);
})();
