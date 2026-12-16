// The "Edit a folder automatically" sheet lists the originals, uses the local catalog, and sends only local work.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

(async () => {
  const calls = [];
  let failCatalog = false, nextJob, sheet, closed = 0;
  const followed = [], loaded = [];
  let dialogs = 0, recent = [];
  let referencePicker = async () => ({ path: null });
  function el(tag, attrs, ...kids) {
    const node = { tag, children: kids.flat().filter(Boolean),
      append(...next) { this.children.push(...next); }, setAttribute(key, value) { this[key] = value; }, replaceChildren(...next) { this.children = next; } };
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
  const reference = '/library/standard-grade.jpg', custom = '/library/blue-hour.jpg';
  const state = { finder: 'stub', settings: { out_format: 'png', metadata: 'none', reference, reference_strength: 0.7 },
    look: 'punchy', strength: 1.4, runText: 'darken the sky', exportPreset: 'web', dir: '', files: [] };
  async function api(url, body) {
    calls.push([url, body]);
    if (url === '/local-styles') {
      if (failCatalog) throw new Error('offline');
      return { styles: [{ id: 'standard', label: 'Simple' }, { id: 'auto', label: 'Auto' }] };
    }
    if (url === '/sample') return { dir: '/photos' };
    if (url === '/pick?kind=folder') return { path: '/photos' };
    if (url === '/pick?kind=file') return referencePicker();
    if (url.startsWith('/groups')) return [{ pixel: 'a.jpg' }, { raw: 'b.cr2', pixel: 'b.jpg' }];
    if (url === '/jobs') return nextJob;
    if (url.startsWith('/batches')) return { batches: [] };
    throw new Error('Unexpected request ' + url);
  }
  const exports = { el, api, state, go() {}, toast() {}, setBar() {}, closeSheet: () => { closed++; },
    openSheet: (title, build) => { assert.equal(title, 'Edit a folder automatically'); sheet = el('div'); build(sheet, exports.closeSheet); },
    baseName: p => p.split('/').pop(),
    joinPath: (a, b) => a.replace(/\/$/, '') + '/' + b, thumbUrl: p => p };
  const context = vm.createContext({ setTimeout: () => 0, clearTimeout() {}, document: { querySelector: () => ({ addEventListener() {} }) },
    crypto: { getRandomValues: values => values }, sessionStorage: { getItem: () => null, setItem() {}, removeItem() {} } });
  const source = fs.readFileSync(path.resolve(__dirname, '../../src/autoedit/web/static/app/modes.js'), 'utf8');
  const module = new vm.SourceTextModule(source, { context });
  await module.link(name => {
    if (name === './scenes.js') return new vm.SourceTextModule(fs.readFileSync(path.resolve(__dirname, '../../src/autoedit/web/static/app/scenes.js'), 'utf8'), { context });
    // The sheet opens the chosen folder before it runs, then hands the job to Folder.
    const given = name === './main.js' ? exports : { runTool() {}, openSettings() {}, readinessCard() {}, openFolderDialog() { dialogs++; }, openPhotoDialog() {}, openSample() {}, recents: () => recent, running: () => false, onBatchChange() {}, forgetResume() {},
      loadFolderPath: async dir => { loaded.push(dir); state.dir = dir; return true; }, folderOpening: () => false, followJob: snapshot => followed.push(snapshot.id) };
    return new vm.SyntheticModule(Object.keys(given), function () {
      for (const [key, value] of Object.entries(given)) this.setExport(key, value);
    }, { context });
  });
  await module.evaluate();

  // A fresh sheet each time, as the Projects button gives. With a folder open it would start on that folder.
  let root;
  const openSheetAgain = async () => {
    state.dir = ''; module.namespace.openAutomatic(); root = sheet;
    await new Promise(resolve => setImmediate(resolve));
  };
  failCatalog = true;
  await openSheetAgain();
  assert(find(root, 'Run AI Edit & export').disabled, 'AI must be visible and idle before choosing originals');
  assert(find(root, n => n.children.some(c => typeof c === 'string' && c.includes('Originals are never changed.'))));
  failCatalog = false;
  await find(root, 'Reload styles').click();
  await find(root, 'Try a sample set').click();
  assert.equal(find(root, n => n.tag === 'select').value, 'standard');
  const contains = text => find(root, n => n.children.some(c => typeof c === 'string' && c.includes(text)));
  assert(!find(root, n => n.type === 'password'), 'Automatic has no cloud credential fields');
  assert(find(root, n => n.tag === 'img').alt.startsWith('Original '));
  assert.deepEqual(find(root, n => n['aria-label'] === 'Originals').children.map(li => li.children.join('')), ['a.jpg', 'b.cr2'], 'every name, before anything runs');
  assert(!find(root, 'Run AI Edit & export').disabled);
  assert(!calls.some(([url]) => url === '/jobs'), 'viewing originals does not start an edit');
  nextJob = { id: 'job1', status: 'done', processed: 2, done: 2, review: 0, total: 2, items: [] };
  await find(root, 'Run AI Edit & export').click();
  assert.deepEqual([followed, closed, state.dir], [['job1'], 1, '/photos'], 'the folder is opened, the sheet closed and Folder follows');
  const [, job] = calls.find(([url]) => url === '/jobs');
  assert.equal(job.consistent, false, 'independent automatic exports match individual Photo saves');
  assert.equal(job.backend, 'stub', 'the region finder chosen in Settings applies');
  assert.equal(job.out_format, 'png');
  assert.equal(job.metadata, 'none');
  assert.equal(job.local_only, true);
  assert.equal(job.reference, reference, 'the existing Settings reference is inherited');
  assert.equal(job.reference_strength, 0.7);
  assert(!job.ai_edit && !JSON.stringify(job).includes('session-only'));
  assert.equal(job.translator, 'off');
  assert.deepEqual(Array.from(job.files), ['/photos/a.jpg', '/photos/b.cr2']);
  assert(job.out_dir.startsWith('/photos/AutoEdit Exports/Automatic '));
  for (const key of ['look', 'intensity', 'edit', 'export']) {
    assert(!(key in job), 'a folder choice must not reach the sheet run: ' + key);
  }
  await openSheetAgain();
  await find(root, 'Try a sample set').click();
  await new Promise(resolve => setImmediate(resolve));
  find(root, n => n.id === 'automatic-style').change({ target: { value: 'auto' } });
  assert(contains('standard-grade.jpg'));
  let resolvePicker;
  referencePicker = () => new Promise(resolve => { resolvePicker = resolve; });
  const picking = find(root, 'Choose reference').click();
  assert(find(root, 'Run AI Edit & export').disabled);
  await find(root, 'Run AI Edit & export').click();
  assert.equal(calls.filter(([url]) => url === '/jobs').length, 1, 'exports wait for reference selection');
  resolvePicker({ path: custom }); await picking;
  assert(contains('blue-hour.jpg'));
  referencePicker = async () => ({ path: null });
  await find(root, 'Choose reference').click();
  referencePicker = async () => { throw new Error('Picker unavailable'); };
  await find(root, 'Choose reference').click();
  assert(contains('Picker unavailable') && contains('blue-hour.jpg'), 'failure and cancellation retain the reference');
  const ai = find(root, 'Run AI Edit & export');
  assert.equal(ai.disabled, false);
  nextJob = { ...nextJob, id: 'job2' };
  await Promise.all([ai.click(), ai.click()]);
  const jobs = calls.filter(([url]) => url === '/jobs');
  assert.equal(jobs.length, 2, 'a double click starts one AI export');
  assert.equal(jobs[1][1].style, 'auto');
  assert.equal(jobs[1][1].consistent, true, 'Auto groups neighbouring frames');
  assert.equal(jobs[1][1].local_only, true);
  assert.equal(jobs[1][1].decider, 'rules');
  assert.equal(jobs[1][1].allow_cloud, false);
  assert(!('ai_edit' in jobs[1][1]));
  assert.equal(jobs[1][1].reference, custom);
  assert.equal(jobs[1][1].reference_strength, 0.7);
  await openSheetAgain();
  await find(root, 'Try a sample set').click();
  await new Promise(resolve => setImmediate(resolve));
  assert(contains('standard-grade.jpg') && !contains('blue-hour.jpg'), 'new selections clear their reference override');
  assert(!find(root, 'Run AI Edit & export').disabled);
  failCatalog = true;
  await find(root, 'Choose folder').click();
  await new Promise(resolve => setImmediate(resolve));
  assert(find(root, 'Reload styles') && !find(root, 'Run AI Edit & export').disabled);
  failCatalog = false;
  await find(root, 'Reload styles').click();
  assert(!find(root, 'Run AI Edit & export').disabled);
  await find(root, 'Remove reference').click();
  assert(!contains('standard-grade.jpg'));
  await find(root, 'Run AI Edit & export').click();
  assert(!('reference' in calls.filter(([url]) => url === '/jobs').at(-1)[1]));
  assert.equal(state.settings.reference, reference, 'removing a reference leaves the Settings default intact');
  // With a folder open the sheet starts on it, with no dialog; a JPEG opened beside its RAW is not listed twice.
  const picks = calls.filter(([url]) => url.startsWith('/pick')).length;
  Object.assign(state, { dir: '/open', files: [{ path: '/open/c.jpg', thumb: '/open/c.jpg' }, { path: '/open/c2.jpg', thumb: '/open/c2.jpg', companion: true }] });
  module.namespace.openAutomatic(); root = sheet;
  await new Promise(resolve => setImmediate(resolve));
  assert.deepEqual(find(root, n => n['aria-label'] === 'Originals').children.map(li => li.children.join('')), ['c.jpg']);
  assert.equal(calls.filter(([url]) => url.startsWith('/pick')).length, picks);
  // A request that /jobs has not answered keeps the folder, also when the sheet is closed and opened again: a second
  // export cannot start under it, and the answer reaches Folder when it comes.
  await openSheetAgain();
  await find(root, 'Try a sample set').click();
  let answerJob; nextJob = new Promise(resolve => { answerJob = resolve; });
  const before = calls.filter(([url]) => url === '/jobs').length, followedBefore = followed.length;
  const starting = find(root, 'Run AI Edit & export').click();
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(state.starting && typeof state.starting, 'object', 'the folder is reserved');
  module.namespace.openAutomatic(); root = sheet;   // closed and opened again: the sheet's own flag is clear
  await new Promise(resolve => setImmediate(resolve));
  await find(root, 'Try a sample set').click();
  assert(find(root, 'Run AI Edit & export').disabled, 'no second export while the first is unanswered');
  await find(root, 'Run AI Edit & export').click();
  assert.equal(calls.filter(([url]) => url === '/jobs').length, before + 1);
  answerJob({ id: 'late', status: 'running', processed: 0, done: 0, review: 0, total: 2, items: [] }); await starting;
  assert.deepEqual(followed.slice(followedBefore), ['late'], 'the accepted job is followed after the sheet was closed');
  assert.equal(state.starting, null, 'the answer frees the folder');
  nextJob = { id: 'job9', status: 'done', processed: 2, done: 2, review: 0, total: 2, items: [] };
  await find(root, 'Run AI Edit & export').click();
  assert.equal(followed.at(-1), 'job9', 'the next export starts');

  // Projects: a card whose folder cannot be read now asks for it again through the folder picker.
  recent = [{ name: 'lost', path: '/lost', count: 3, summary: { thumbs: ['/lost/a.jpg'] } }, { name: 'fine', path: '/fine', count: 1 }];
  const start = el('div');
  module.namespace.home.mount(start);
  const cards = [];
  (function collect(node) { if (node && node.tag === 'li' && node.class === 'project-card') cards.push(node); (node?.children || []).forEach(collect); })(start);
  const loadedBefore = loaded.length;
  await find(cards[1], n => n.tag === 'button' && n.children.includes('Open project')).click();
  assert.deepEqual(loaded.slice(loadedBefore), ['/fine'], 'a normal card opens its folder');
  find(cards[0], n => n.tag === 'img').error();
  const again = find(cards[0], n => n.tag === 'button' && n.textContent === 'Choose folder again');
  assert(again, 'the card says so');
  await again.click();
  assert.deepEqual([dialogs, loaded.length], [1, loadedBefore + 1], 'the picker opens and no folder is read');
  console.log('The automatic sheet: local styles, originals, references and the local-only job pass.');
})().catch(error => { console.error(error); process.exitCode = 1; });
