const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const root = path.join(__dirname, '../../app/static');

function load(file, extra = {}) {
  const context = {
    document: {addEventListener() {}, getElementById: () => null},
    window: null, escapeHtml: v => String(v ?? ''), fetch: async () => ({ok: true, json: async () => ({})}),
    showToast() {}, sessionStorage: {getItem: () => null, setItem() {}}, setTimeout, clearTimeout, ...extra,
  };
  context.window = context;
  vm.createContext(context);
  vm.runInContext(fs.readFileSync(path.join(root, file), 'utf8'), context, {filename: file});
  return context;
}

const rows = list => JSON.parse(JSON.stringify(list.map(c => [c.label, c.from, c.to])));

test('wizard review lists each change as "from -> to", including the silent solo-limit drop', () => {
  const {wizardChanges} = load('js/admin-setup.js');
  const preset = {changes: [
    {key: 'max_solo_per_participant', label: 'Solo songs per person', from: '2', to: '1'},
    {key: 'food_signup_enabled', label: 'Potluck sign-up', from: 'Off', to: 'On'},
  ]};
  const current = {max_solo_per_participant: 2, max_performances_per_participant: 3, event_name: 'Old', event_start_time: ''};
  // organiser never visited the rules step: the preset's own change is shown
  let out = wizardChanges(preset, {}, {}, current);
  assert.deepEqual(rows(out), [['Solo songs per person', '2', '1'], ['Potluck sign-up', 'Off', 'On']]);
  // organiser set rules: the preset row for that key is replaced by their value, and unchanged values are not listed
  out = wizardChanges(preset, {event_name: 'New', event_start_time: '06-14-2027 06:00PM'},
    {max_solo_per_participant: 2, max_performances_per_participant: 4}, current);
  assert.deepEqual(rows(out), [
    ['Potluck sign-up', 'Off', 'On'], ['Songs per person', '3', '4'],
    ['Event name', 'Old', 'New'], ['Start', '(empty)', '06-14-2027 06:00PM']]);
  assert.deepEqual(rows(wizardChanges({changes: []}, {event_name: ''}, {}, current)), []);
});

test('review step renders the change list and Finish still goes through the existing flow', () => {
  const src = fs.readFileSync(path.join(root, 'js/admin-setup.js'), 'utf8');
  assert.match(src, /What will change from your current settings/);
  assert.match(src, /wizardChangesHtml\(wizardChanges\(p, wiz\.basics, wiz\.rules, s\)\)/);
});

test('New event dialog does not switch to the new event by default', () => {
  const html = fs.readFileSync(path.join(root, 'admin-settings.html'), 'utf8');
  const box = html.match(/<input[^>]*id="ne-activate"[^>]*>/)[0];
  assert.doesNotMatch(box, /checked/);
});

test('stale saves: settings and participant edits send their stamp and show the reload banner on 409', () => {
  const settings = fs.readFileSync(path.join(root, 'js/admin-settings.js'), 'utf8');
  assert.match(settings, /expected_settings_version: adminSettingsVersion/);
  assert.match(settings, /res\.status === 409/);
  assert.match(settings, /showStaleBanner/);
  const edit = fs.readFileSync(path.join(root, 'js/settings/participant-edit.js'), 'utf8');
  assert.match(edit, /expected_last_updated=/);
  assert.match(edit, /res\.status === 409/);
});

test('Delete event is offered in both events lists and disabled for the active event', () => {
  for (const [file, cls] of [['js/admin-events.js', 'ev-delete'], ['js/admin-dashboard.js', 'ev-delete-sys']]) {
    const src = fs.readFileSync(path.join(root, file), 'utf8');
    assert.match(src, new RegExp(cls));
    assert.match(src, /e\.active \|\| !(state\.switching_enabled|canSwitch)/);
  }
  const ev = fs.readFileSync(path.join(root, 'js/admin-events.js'), 'utf8');
  assert.match(ev, /method: 'DELETE'/);
  assert.match(ev, /input\.value\.trim\(\) !== name\.trim\(\)/);
});
