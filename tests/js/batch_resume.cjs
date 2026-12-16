// The automatic sheet offers to finish an export an earlier run left unfinished: Finish it hands the run to Folder, Forget it forgets.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

(async () => {
  const calls = [];
  const followed = [], forgotten = [];
  let sheet, closed = 0;
  function el(tag, attrs, ...kids) {
    const node = { tag, children: kids.flat().filter(Boolean),
      append(...next) { this.children.push(...next); }, replaceChildren(...next) { this.children = next; } };
    for (const [key, value] of Object.entries(attrs || {})) {
      if (key === 'on') Object.assign(node, value); else node[key] = value;
    }
    return node;
  }
  function find(node, matches) {
    if (!node || typeof node !== 'object') return null;
    if (typeof matches === 'string' ? node.tag === 'button' && node.children.includes(matches) : matches(node)) return node;
    for (const child of node.children || []) { const hit = find(child, matches); if (hit) return hit; }
    return null;
  }
  const text = node => typeof node === 'string' ? node : (node.children || []).map(text).join('');
  const batch = { out_dir: '/photos/AutoEdit Exports/Automatic 1', created: 1, total: 5, done: 2 };
  const running = { id: 'job9', status: 'running', processed: 2, done: 2, review: 0, failed: 0, total: 5, out_dir: batch.out_dir, items: [] };
  async function api(url, body) {
    calls.push([url, body]);
    if (url === '/local-styles') return { styles: [{ id: 'standard', label: 'Simple' }] };
    if (url === '/pick?kind=folder') return { path: '/photos' };
    if (url === '/sample') return { dir: '/photos' };
    if (url.startsWith('/groups')) return [{ pixel: 'a.jpg' }];
    if (url.startsWith('/batches?dir=')) return { batches: [batch] };
    if (url === '/batches/resume') return running;
    if (url === '/batches/forget') return { ok: true };
    throw new Error('Unexpected request ' + url);
  }
  const state = { finder: 'stub', settings: {}, dir: '', files: [] };
  const exports = { el, api, state, go() {}, toast() {}, setBar() {}, closeSheet: () => { closed++; },
    openSheet: (title, build) => { sheet = el('div'); build(sheet); },
    baseName: p => p.split('/').pop(), joinPath: (a, b) => a.replace(/\/$/, '') + '/' + b, thumbUrl: p => p };
  const context = vm.createContext({ crypto: { getRandomValues: values => values } });
  const read = f => fs.readFileSync(path.resolve(__dirname, '../../src/autoedit/web/static/app/' + f), 'utf8');
  const module = new vm.SourceTextModule(read('modes.js'), { context });
  await module.link(name => {
    if (name === './scenes.js') return new vm.SourceTextModule(read('scenes.js'), { context });
    const given = name === './main.js' ? exports : { runTool() {}, openSettings() {}, readinessCard() {}, openFolderDialog() {}, openPhotoDialog() {}, openSample() {}, recents: () => [], running: () => false, onBatchChange() {},
      loadFolderPath: async dir => { state.dir = dir; return true; }, folderOpening: () => false, followJob: s => followed.push(s), forgetResume: out => forgotten.push(out) };
    return new vm.SyntheticModule(Object.keys(given), function () {
      for (const [key, value] of Object.entries(given)) this.setExport(key, value);
    }, { context });
  });
  await module.evaluate();

  module.namespace.openAutomatic();
  const root = sheet;
  await new Promise(resolve => setImmediate(resolve));
  const offer = () => find(root, n => n.class === 'automatic-unfinished');
  assert(!offer(), 'nothing is offered before a folder is chosen');

  // 1. Choosing a folder that has an unfinished batch shows the offer.
  await find(root, 'Try a sample set').click();
  assert(calls.some(([url]) => url === '/batches?dir=' + encodeURIComponent('/photos')));
  assert(offer());
  assert.equal(text(offer().children[0]), 'An export of this folder stopped after 2 of 5 photos.');

  // 2. Forget it posts, hides the offer and tells Folder.
  await find(root, 'Forget it').click();
  assert.equal(JSON.stringify(calls.filter(([url]) => url === '/batches/forget')), JSON.stringify([['/batches/forget', { out_dir: batch.out_dir }]]));
  assert(!offer());
  assert.deepEqual(forgotten, [batch.out_dir]);

  // 3. Choosing it again offers it again; Finish it opens the folder, resumes, closes the sheet and Folder follows.
  await find(root, 'Choose folder').click();
  assert(offer(), 'the offer returns when the folder is chosen again');
  await find(root, 'Finish it').click();
  assert.equal(JSON.stringify(calls.filter(([url]) => url === '/batches/resume')), JSON.stringify([['/batches/resume', { out_dir: batch.out_dir }]]));
  assert.deepEqual([state.dir, closed, followed.map(s => s.id)], ['/photos', 1, ['job9']]);
  console.log('The automatic sheet offers to finish an export, and finishes or forgets it.');
})().catch(error => { console.error(error); process.exitCode = 1; });
