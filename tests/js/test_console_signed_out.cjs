const {test} = require('node:test');
const assert = require('node:assert/strict');
const {loadConsole} = require('./_console_loader.cjs');

global.localStorage = global.localStorage || {getItem: () => null, setItem() {}, removeItem() {}};

test('401 opens the PIN dialog, waits for sign-in and retries with the new PIN', async () => {
  const {S, hooks} = await loadConsole('state');
  const util = await loadConsole('util');
  let modalOpened = 0;
  hooks.showAuthModal = () => { modalOpened++; };
  const calls = [];
  global.fetch = async (url, opts) => {
    calls.push({url, pin: opts.headers['X-Admin-PIN'] || null});
    return {status: calls.length === 1 ? 401 : 200, ok: calls.length > 1};
  };
  const pending = util.authedFetch('/api/set-active/PK-1', {method: 'POST'});
  await new Promise(r => setTimeout(r, 5));
  assert.equal(modalOpened, 1);
  assert.equal(calls.length, 1);
  S.userAdminPin = '1234';
  util.signInCompleted();
  const res = await pending;
  assert.equal(res.status, 200);
  assert.deepEqual(calls.map(c => c.pin), [null, '1234']);
});

test('a second auth failure throws AuthError (never treated as offline)', async () => {
  const {hooks} = await loadConsole('state');
  const util = await loadConsole('util');
  hooks.showAuthModal = () => {};
  global.fetch = async () => ({status: 403, ok: false});
  const pending = util.authedFetch('/api/clear-active', {method: 'POST'});
  await new Promise(r => setTimeout(r, 5));
  util.signInCompleted();
  await assert.rejects(pending, err => err.isAuth === true && err.name === 'AuthError');
});

test('non-auth responses pass straight through', async () => {
  const util = await loadConsole('util');
  global.fetch = async () => ({status: 500, ok: false});
  const res = await util.authedFetch('/x');
  assert.equal(res.status, 500);
  assert.equal(util.isAuthFailure({status: 401}), true);
  assert.equal(util.isAuthFailure({status: 500}), false);
});

test('needs-track list names acts without a track and leaves out contact details', () => {
  const fs = require('node:fs');
  const path = require('node:path');
  const vm = require('node:vm');
  const sandbox = {console, setTimeout, clearTimeout, fetch: async () => ({}),
    document: {addEventListener() {}, getElementById: () => null, querySelectorAll: () => []},
    CustomEvent: class {}, history: {replaceState() {}}, location: {hash: ''}};
  sandbox.window = sandbox;
  vm.createContext(sandbox);
  vm.runInContext(fs.readFileSync(path.join(__dirname, '../../app/static/js/admin-dashboard.js'), 'utf8'), sandbox);
  const text = sandbox.AdminDash.needsTrackText([
    {sequence_order: 2, performer_name: 'Bea', song_title: 'Two', track_status: 'Pending', contact_info: '6105550100'},
    {sequence_order: 1, performer_name: 'Al', partner_name: 'Cy', song_title: 'One', track_status: 'Pending'},
    {sequence_order: 3, performer_name: 'Di', song_title: 'Three', track_status: 'Uploaded'},
  ]);
  assert.equal(text, 'Acts that still need a backing track (2):\n01  Al & Cy - One\n02  Bea - Two');
  assert.ok(!text.includes('6105550100'));
});

test('moveToEnd moves an act last, renumbers, and ignores last or missing acts', async () => {
  const {moveToEnd} = await loadConsole('reorder');
  const list = [{entry_id: 'A', sequence_order: 1}, {entry_id: 'B', sequence_order: 2}, {entry_id: 'C', sequence_order: 3}];
  const out = moveToEnd(list, 'A');
  assert.deepEqual(out.map(i => [i.entry_id, i.sequence_order]), [['B', 1], ['C', 2], ['A', 3]]);
  assert.equal(moveToEnd(list, 'C'), null);
  assert.equal(moveToEnd(list, 'Z'), null);
  assert.equal(list[0].sequence_order, 1);
});
