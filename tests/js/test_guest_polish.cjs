const { test } = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const path = require('node:path');

const read = (f) => fs.readFileSync(path.join(__dirname, '../../app/static/js', f), 'utf8');

test('age group labels change wording only', () => {
  const ctx = vm.createContext({});
  vm.runInContext(read('signup/sections.js'), ctx);
  assert.equal(vm.runInContext('ageGroupLabel("Junior")', ctx), 'Junior (under 15)');
  assert.equal(vm.runInContext('ageGroupLabel("Senior")', ctx), 'Adult (15 & above)');
  assert.equal(vm.runInContext('ageGroupLabel("Adult")', ctx), 'Adult (15 & above)');
  assert.equal(vm.runInContext('ageGroupLabel("Teen")', ctx), 'Teen');
});

test('showInlineMessage shows, focuses and clears without any dialog', () => {
  const box = { className: '', attrs: {}, hidden: true, textContent: '', setAttribute(k, v) { this.attrs[k] = v; }, scrollIntoView() {} };
  const actions = {};
  const host = {
    inserted: null,
    querySelector(sel) { return sel.includes('.me-inline-msg') ? this.inserted : actions; },
    insertBefore(node, ref) { this.inserted = node; assert.equal(ref, actions); },
  };
  const ctx = vm.createContext({ document: { createElement: () => box, getElementById: () => null }, showToast() { throw new Error('toast'); } });
  vm.runInContext(read('intake/ui.js'), ctx);
  let focused = false;
  ctx.showInlineMessage(host, 'Please enter a song title.', { focus() { focused = true; } });
  assert.equal(box.textContent, 'Please enter a song title.');
  assert.equal(box.hidden, false);
  assert.equal(box.attrs.role, 'alert');
  assert.ok(focused);
  ctx.showInlineMessage(host, '');
  assert.equal(box.hidden, true);
});
