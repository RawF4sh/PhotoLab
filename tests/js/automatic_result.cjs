// Automatic's result: a tile per export, Before swaps in the original, Why asks the sidecar once, names open Photo editor.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

(async () => {
  const calls = [], opened = [];
  let nextJob;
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
  function findAll(node, matches, out = []) {
    if (!node || typeof node !== 'object') return out;
    if (matches(node)) out.push(node);
    for (const child of node.children || []) findAll(child, matches, out);
    return out;
  }
  const state = { finder: 'stub', settings: {}, look: 'punchy', strength: 1, runText: '', exportPreset: 'web' };
  async function api(url, body) {
    calls.push([url, body]);
    if (url === '/local-styles') return { styles: [{ id: 'standard', label: 'Simple' }] };
    if (url === '/sample') return { dir: '/photos' };
    if (url.startsWith('/groups')) return [{ pixel: 'a.jpg' }];
    if (url === '/jobs') return nextJob;
    if (url.startsWith('/why?path=')) {
      const out = decodeURIComponent(url.slice('/why?path='.length));
      return out === '/out/p0.jpg'
        ? { lines: ['sky: luma 0.56 → 0.69'], review: true, review_reason: 'sky unsure', scene: 'landscape' }
        : { lines: [], review: false, review_reason: '', scene: '' };
    }
    throw new Error('Unexpected request ' + url);
  }
  const exports = { el, api, state, go() {}, toast() {}, setBar() {}, backButton: () => 'back', gearButton: () => 'settings',
    baseName: p => p.split('/').pop(), joinPath: (a, b) => a.replace(/\/$/, '') + '/' + b, thumbUrl: p => p };
  const folder = { loadPhotoPath: async p => { opened.push(p); return true; } };
  const project = { getPhotoValues: () => ({}), updatePhoto: (...a) => { opened.push(['update', ...a]); }, persistProject: async () => {} };
  const context = vm.createContext({ setTimeout: () => 0, clearTimeout() {},
    crypto: { getRandomValues: values => values }, sessionStorage: { getItem: () => null, setItem() {}, removeItem() {} } });
  const read = f => fs.readFileSync(path.resolve(__dirname, '../../src/autoedit/web/static/app/' + f), 'utf8');
  const module = new vm.SourceTextModule(read('modes.js'), { context, importModuleDynamically: async name => {
    const given = name === './folder.js' ? folder : project;
    const m = new vm.SyntheticModule(Object.keys(given), function () {
      for (const [key, value] of Object.entries(given)) this.setExport(key, value);
    }, { context });
    await m.link(() => {}); await m.evaluate(); return m;
  } });
  await module.link(name => {
    if (name === './scenes.js') return new vm.SourceTextModule(read('scenes.js'), { context });
    const given = name === './main.js' ? exports : { runTool() {} };
    return new vm.SyntheticModule(Object.keys(given), function () {
      for (const [key, value] of Object.entries(given)) this.setExport(key, value);
    }, { context });
  });
  await module.evaluate();

  const root = el('main');
  module.namespace.automatic.mount(root);
  await new Promise(resolve => setImmediate(resolve));
  await find(root, 'Try a sample set').click();
  const items = Array.from({ length: 14 }, (_, i) => ({ name: `p${i}.jpg`, src: `/photos/p${i}.jpg`, out: `/out/p${i}.jpg` }));
  items[1].auto_shoot = { intensity: 1, scene_override: '' };
  nextJob = { id: 'job1', status: 'done', processed: 14, done: 14, review: 0, total: 14, out_dir: '/out', items };
  await find(root, 'Run AI Edit & export').click();
  const tiles = () => findAll(root, n => n.class === 'automatic-compare');
  const whys = () => calls.filter(([url]) => url.startsWith('/why?path='));
  const text = node => typeof node === 'string' ? node : (node.children || []).map(text).join('');

  // 1. Twelve tiles, then all.
  assert.equal(tiles().length, 12);
  await find(root, 'Show all 14 photos').click();
  assert.equal(tiles().length, 14);
  assert(!find(root, 'Show all 14 photos'));

  // 2. Before shows the original and back.
  const img = () => find(tiles()[0], n => n.tag === 'img');
  assert.equal(img().src, '/out/p0.jpg');
  await find(tiles()[0], 'Before').click();
  assert.equal(img().src, '/photos/p0.jpg');
  assert.equal(find(tiles()[0], 'Before')['aria-pressed'], 'true');
  await find(tiles()[0], 'Before').click();
  assert.equal(img().src, '/out/p0.jpg');

  // 3. Why asks once; review reason first.
  const open = find(tiles()[0], 'Why').click();
  assert(find(tiles()[0], n => n.class === 'automatic-why'), 'a list shows while it loads');
  await open;
  const lis = () => findAll(tiles()[0], n => n.tag === 'li').map(text);
  assert.deepEqual(lis(), ['Marked for review: sky unsure', 'sky: luma 0.56 → 0.69']);
  assert.equal(whys().length, 1);
  await find(tiles()[0], 'Why').click();
  assert(!find(tiles()[0], n => n.class === 'automatic-why'));
  await find(tiles()[0], 'Why').click();
  assert.equal(whys().length, 1, 'a second open does not ask again');
  await find(tiles()[2], 'Why').click();
  assert.deepEqual(findAll(tiles()[2], n => n.tag === 'li').map(text), ['No change was noted.']);

  // 4. A Simple item opens as it is; an Auto item goes through reopenGroup.
  await find(tiles()[0], 'p0.jpg').click();
  assert.deepEqual(opened, ['/photos/p0.jpg']);
  assert(!opened.some(o => Array.isArray(o)), 'a Simple photo keeps its saved values');
  await find(tiles()[1], 'p1.jpg').click();
  assert(opened.some(o => Array.isArray(o) && o[1] === '/photos/p1.jpg' && o[2].style === 'auto'));
  console.log('Automatic result tiles, Before, Why and opening pass.');
})().catch(error => { console.error(error); process.exitCode = 1; });
