// The "Generate a new version" section, alone: fake DOM, fake tools helper, no network.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

function el(tag, attrs, ...kids) {
  const events = {};
  const node = { tag, hidden: false, disabled: false, checked: false, value: '', textContent: '', children: kids.flat().filter(Boolean), dataset: {},
    replaceChildren(...k) { this.children = k.map(c => c === null ? 'null' : c); },    // as the browser: null becomes the text "null"
    setAttribute(k, v) { this[k] = v; },
    addEventListener(name, fn) { (events[name] ||= []).push(fn); },
    async fire(name) { for (const fn of events[name] || []) await fn({ target: this }); } };
  for (const [k, v] of Object.entries(attrs || {})) {
    if (k === 'on') for (const [n, fn] of Object.entries(v)) node.addEventListener(n, fn);
    else if (k === 'data') node.dataset = v; else node[k] = v;
  }
  return node;
}
const all = n => [n, ...(n.children || []).filter(c => typeof c === 'object').flatMap(all)];
const said = n => [n.textContent, ...(n.children || []).filter(c => typeof c === 'string')].join('');
const settle = () => new Promise(r => setImmediate(r));

async function load() {
  const context = vm.createContext({});
  const m = new vm.SourceTextModule(fs.readFileSync(path.resolve(__dirname, '../../src/autoedit/web/static/app/generate.js'), 'utf8'), { context });
  await m.link(() => {}); await m.evaluate();
  return m.namespace.generateSection;
}

async function main() {
  const generateSection = await load();
  const calls = [], shown = [];
  let status = { available: true, count: { remaining_calls: 10, max_calls: 10 } }, answers = [];
  const tools = async (name, body, onLog) => {
    calls.push(JSON.parse(JSON.stringify([name, body]))); onLog?.('working');
    if (name === 'generate_status') return status;
    if (name === 'generate_save') return { path: '/exports/AutoEdit Exports/a-gemini.jpg' };
    return answers.shift();
  };
  const ok = (extra = {}) => ({ status: 'ok', id: 'r1', pictures: ['source', 'generated', 'transferred'], generated_details: true,
    transfer: { status: 'ok', message: 'done' }, count: { remaining_calls: 9, max_calls: 10 }, ...extra });
  let key = 'test-key', keyTyped = () => {};
  const make = async p => {
    const s = generateSection({ el, tools, path: p, getOptions: () => ({ file: p, photo_settings: { exposure: 0.4 } }), getKey: () => key, onKey: fn => { keyTyped = fn; },
      exportDir: () => '/exports/AutoEdit Exports', show: (...a) => shown.push(a) });
    await settle(); return s;
  };
  const find = (s, pred) => all(s).find(pred);
  const btn = (s, label) => all(s).find(n => n.tag === 'button' && n.children.includes(label));
  const fill = async (s, text = 'Make the sky stormy', tick = true) => {
    const t = find(s, n => n.tag === 'textarea'), c = find(s, n => n.id === 'generate-consent');
    t.value = text; await t.fire('input'); c.checked = tick; await c.fire('change'); return { t, c };
  };
  const sent = () => calls.filter(c => c[0] === 'generate');

  // Nothing is sent while the tick, the key, the prompt or a generation is missing.
  let s = await make('/a.jpg');
  const go = btn(s, 'Generate');
  assert(go.disabled);
  assert.match(said(find(s, n => n.tag === 'p' && /^To generate/.test(said(n)))), /tick the box and write what Gemini should change/);
  await fill(s, '', true); assert(go.disabled);
  await fill(s, 'x', false); assert(go.disabled);
  key = ''; await fill(s); assert(go.disabled);
  assert.match(said(find(s, n => /^To generate/.test(said(n)))), /type your Gemini API key above/);
  await go.fire('click'); assert.equal(sent().length, 0, 'nothing sent');
  key = 'test-key'; keyTyped(); assert(!go.disabled, 'typing the key last enables the button');   // no other control is touched

  // The body: the photo's options, the prompt exactly as typed, the typed key, the consent.
  answers.push(ok());
  await fill(s, '  Make the sky stormy\n');
  await go.fire('click'); await settle();
  assert.deepEqual(sent()[0][1], { file: '/a.jpg', photo_settings: { exposure: 0.4 }, prompt: '  Make the sky stormy\n', gemini_api_key: 'test-key', allow_generate: true });
  assert.equal(find(s, n => n.id === 'generate-consent').checked, false, 'the tick is cleared after a sent request');
  assert(go.disabled);
  assert(all(s).some(n => /9 of 10 generations left/.test(said(n))));

  // The three views; Gemini's picture and the transfer are shown over the stage, "Your edit" removes it.
  assert(btn(s, 'Your edit') && btn(s, "Gemini's picture") && btn(s, 'Full-size transfer'));
  await btn(s, "Gemini's picture").fire('click');
  assert.match(shown.at(-1)[0], /^\/api\/v1\/generate\/r1\/generated/);
  await btn(s, 'Full-size transfer').fire('click');
  assert.match(shown.at(-1)[0], /^\/api\/v1\/generate\/r1\/transferred/);
  await btn(s, 'Your edit').fire('click'); assert.equal(shown.at(-1)[0], null);

  // Save: the export folder, then the saved name.
  await btn(s, 'Save full-size copy').fire('click'); await settle();
  assert.deepEqual(calls.at(-1), ['generate_save', { id: 'r1', kind: 'transferred', out_dir: '/exports/AutoEdit Exports' }]);
  assert(all(s).some(n => said(n) === 'Saved as a-gemini.jpg in AutoEdit Exports'));
  await btn(s, "Save Gemini's picture").fire('click'); await settle();
  assert.equal(calls.at(-1)[1].kind, 'generated');

  // Update the transfer: local only, never `generate`.
  const before = sent().length;
  answers.push(ok({ generated_details: false }));
  find(s, n => n.id === 'generate-details').checked = false;
  await btn(s, 'Update the transfer').fire('click'); await settle();
  assert.deepEqual(calls.at(-1), ['generate_transfer', { id: 'r1', generated_details: false }]);
  assert.equal(sent().length, before);
  assert.equal(find(s, n => n.id === 'generate-details').checked, false);

  // A result belongs to its photo; it comes back on that photo.
  const other = await make('/b.jpg');
  assert(!btn(other, 'Your edit'), 'no result on another photo');
  const again = await make('/a.jpg');
  assert(btn(again, 'Your edit'), 'the last result of the photo is back');

  // A refused transfer: its message, no full-size view, no full-size save.
  answers.push(ok({ transfer: { status: 'refused', message: 'Pair refused.' } }));
  const r = await make('/c.jpg'); await fill(r);
  await btn(r, 'Generate').fire('click'); await settle();
  assert(all(r).some(n => said(n) === 'Pair refused.'));
  assert(btn(r, "Gemini's picture") && !btn(r, 'Full-size transfer') && !btn(r, 'Save full-size copy'));
  assert(!all(r).some(n => (n.children || []).includes('null')) && !all(again).some(n => (n.children || []).includes('null')), 'no stray text');

  // Unavailable answer: its message, nothing else changes, the tick stays. A failed job: its error.
  answers.push({ status: 'unavailable', reason: 'missing_key', message: 'No key. Nothing was sent.', count: { remaining_calls: 8, max_calls: 10 } });
  const u = await make('/d.jpg'); await fill(u);
  await btn(u, 'Generate').fire('click'); await settle();
  assert(all(u).some(n => said(n) === 'No key. Nothing was sent.'));
  assert.equal(find(u, n => n.id === 'generate-consent').checked, true);
  assert(!btn(u, 'Your edit'));
  // A request that may have reached Google (a timeout) clears the tick, like a sent one.
  answers.push({ status: 'unavailable', reason: 'timeout', message: 'Gemini did not respond.', count: { remaining_calls: 7, max_calls: 10 } });
  await btn(u, 'Generate').fire('click'); await settle();
  assert.equal(find(u, n => n.id === 'generate-consent').checked, false);
  await fill(u);
  answers.push(Promise.reject(new Error('The job failed.')));
  await btn(u, 'Generate').fire('click'); await settle();
  assert(all(u).some(n => said(n) === 'The job failed.'));

  // A page that lost the answer gets the photo's last run back from the server, without a new request.
  const sentBefore = sent().length;
  status = { available: true, count: { remaining_calls: 6, max_calls: 10 }, last: ok({ id: 'lost' }) };
  const back = await make('/lost.jpg');
  assert(btn(back, 'Full-size transfer') && sent().length === sentBefore);
  assert.deepEqual(calls.filter(c => c[0] === 'generate_status').at(-1)[1], { file: '/lost.jpg' });
  status = { available: true, count: { remaining_calls: 6, max_calls: 10 }, last: ok({ id: 'older' }) };
  const kept = await make('/a.jpg'); await btn(kept, "Gemini's picture").fire('click');
  assert.match(shown.at(-1)[0], /\/generate\/r1\//, 'a run the page already has is not replaced');

  // None left: nothing is sent.
  answers.length = 0; const n0 = sent().length;
  status = { available: true, count: { remaining_calls: 0, max_calls: 10 } };
  const z = await make('/e.jpg'); await fill(z);
  assert(btn(z, 'Generate').disabled && all(z).some(n => /no generations are left/.test(said(n))));
  await btn(z, 'Generate').fire('click'); assert.equal(sent().length, n0);

  // Not available (no OpenCV): the line, and every control disabled.
  status = { available: false, count: { remaining_calls: 10, max_calls: 10 } };
  const x = await make('/f.jpg');
  const line = find(x, n => /^Not available in this copy/.test(said(n)));
  assert.equal(said(line), 'Not available in this copy of AutoEdit: the full-size transfer needs OpenCV.'); assert(!line.hidden);
  assert(find(x, n => n.tag === 'textarea').disabled && find(x, n => n.id === 'generate-consent').disabled && btn(x, 'Generate').disabled);
  console.log('generate.cjs ok');
}
main().catch(e => { console.error(e); process.exit(1); });
