// Folder shows the automatic sheet's run: no photo gets values of its own, each row keeps how to open it,
// and the AI counts and reasons show. Same stand-in page as folder_scenes.cjs.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const app = path.resolve(__dirname, '../../src/autoedit/web/static/app');

class Element {
  constructor(tag) {
    this.tagName = tag.toUpperCase(); this.children = []; this.events = {}; this.dataset = {};
    this.style = {}; this.classList = { add() {}, remove() {}, toggle() {} }; this.open = false;
  }
  append(...children) {
    for (const child of children) {
      if (typeof child === 'object') {
        if (child.parentNode) child.parentNode.children = child.parentNode.children.filter(x => x !== child);
        child.parentNode = this;
      }
      this.children.push(child);
    }
  }
  replaceChildren(...children) {
    for (const child of this.children) if (typeof child === 'object') child.parentNode = null;
    this.children = []; this.append(...children);
  }
  get textContent() { return this.children.map(c => typeof c === 'object' ? c.textContent : String(c)).join(''); }
  set textContent(value) { this.replaceChildren(value); }
  get options() { return this.children.filter(c => c.tagName === 'OPTION'); }
  get isConnected() { return this.tagName === 'BODY' || !!this.parentNode?.isConnected; }
  addEventListener(event, fn) { this.events[event] = fn; }
  setAttribute(key, value) { this[key] = value; }
  showModal() { this.open = true; }
  close() { this.open = false; }
  focus() { Element.focused = this; }
  scrollIntoView() {}
  async click() { if (!this.disabled) return this.events.click?.({ currentTarget: this, target: this }); }
  choose(value) { this.value = value; return this.events.change?.({ currentTarget: this, target: this }); }
  find(fn) {
    if (fn(this)) return this;
    for (const child of this.children) {
      const hit = typeof child === 'object' && child.find(fn);
      if (hit) return hit;
    }
  }
}

const dir = '/photos/shoot', names = ['a.jpg', 'b.jpg', 'c.jpg', 'd.jpg', 'e.jpg'];
const at = name => dir + '/' + name;

function storage() {
  const kept = new Map();
  return { getItem: key => kept.get(key) ?? null, setItem: (key, value) => kept.set(key, value), removeItem: key => kept.delete(key), kept };
}

// `listed`: the files of the exports folder, or a function of the folder asked for.
async function open(saved, job, listed = [], presets = './presets.js', session = storage()) {
  const posts = [], events = {};
  const body = new Element('body');
  for (const id of ['bar', 'view', 'sheet', 'toast']) { const element = new Element('div'); element.id = id; body.append(element); }
  const document = { body, documentElement: new Element('html'), createElement: tag => new Element(tag), addEventListener() {},
    querySelector: selector => body.find(element => element.id === selector.slice(1)) };
  const answer = json => ({ ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(json)) });
  const context = vm.createContext({ document, window: { addEventListener: (event, fn) => { events[event] = fn; } },
    location: { hash: '#/start' }, localStorage: { getItem: () => null, setItem() {} },
    sessionStorage: session,
    setTimeout: () => 0, clearTimeout() {}, console,
    EventSource: class { addEventListener() {} close() {} },
    fetch: async (url, opts = {}) => {
      const route = new URL(url, 'http://localhost').pathname.replace('/api/v1', '');
      if (opts.method === 'POST') posts.push([route, JSON.parse(opts.body)]);
      if (route === '/groups') return answer(names.map(pixel => ({ pixel })));
      if (route === '/project') return answer(opts.method === 'POST' ? { saved: true } : { project: saved || null });
      if (route === '/jobs') return answer(job(JSON.parse(opts.body)));
      if (route === '/batches') return answer({ batches: [] });
      if (route === '/edit-presets') return answer({ presets: [{ id: 'r', name: 'Warm', settings: {} }], measures: {} });
      if (route === '/settings/schema') return answer({ settings: [], groups: [] });
      if (route === '/local-styles') return answer({ styles: [{ id: 'standard', label: 'Simple' }, { id: 'auto', label: 'Auto' }] });
      if (route === '/why') return answer({ lines: ['sky: luma 0.56 → 0.69'], confidence: 0.82, review_reason: '',
        regions: [{ name: 'sky', coverage: 0.4, lum: 0.56, lum_after: 0.69 }], missing: ['skin'] });
      if (route.startsWith('/jobs/')) return answer(job());
      if (route !== '/list') return answer([]);   // /genres
      return answer(typeof listed === 'function' ? listed(new URL(url, 'http://localhost').searchParams.get('dir')) : listed);
    },
  });
  const node = () => new Element('div');
  const stubs = {
    './recipe_application.js': { recipePatch: () => null },
    './photo.js': { screen: { mount() {} }, loadEntries: () => [], textOf: () => '', marksOf: () => [], hideRequest: () => null },
    './tools.js': { runTool: async () => ({}) }, './share.js': { openShare() {}, exportsDir: () => dir + '/AutoEdit Exports' },
    ...(presets ? { './presets.js': { openPhotoPresets() {} } } : {}), './workflow.js': { readinessCard: node, setupSteps: node },
  };
  const modules = new Map();
  function moduleFor(name) {
    if (!modules.has(name)) {
      const stub = stubs[name];
      modules.set(name, stub ? new vm.SyntheticModule(Object.keys(stub), function () {
        for (const [key, value] of Object.entries(stub)) this.setExport(key, value);
      }, { context }) : new vm.SourceTextModule(fs.readFileSync(path.join(app, name), 'utf8'), { context, identifier: name }));
    }
    return modules.get(name);
  }
  const main = moduleFor('./main.js'); await main.link(moduleFor); await main.evaluate();
  const folder = moduleFor('./folder.js').namespace, project = moduleFor('./project.js').namespace;
  await folder.loadFolderPath(dir);
  events.hashchange();                         // the stand-in location fires no event of its own
  await new Promise(resolve => setImmediate(resolve));
  const view = document.querySelector('#view'), sheet = document.querySelector('#sheet');
  const button = (label, root = view) => root.find(e => e.tagName === 'BUTTON' && e.textContent === label);
  const grid = () => view.find(e => e.tagName === 'UL' && e.className === 'grid').children;
  const esc = () => folder.folder.key({ key: 'Escape', target: { tagName: 'BODY' } });
  return { state: main.namespace.state, folder, project, posts, view, sheet, button, esc, context,
    // The scene sentence is in the inspector: select each tile, read it, then Esc.
    tiles: () => grid().map(li => {
      const name = li.find(e => e.className === 'cell-file').textContent;
      li.find(e => e.tagName === 'BUTTON').click();
      const line = view.find(e => e.className === 'inspect-scene').textContent;
      esc();
      return name + '|' + line + '|' + (line ? 'shown' : 'hidden');
    }),
    tile: name => grid().map(li => li.find(e => e.tagName === 'BUTTON')).find(b => b.textContent.startsWith(name)),
    select: id => view.find(e => e.id === id), note: () => view.find(e => String(e.className).startsWith('statusline')).children[0].textContent };
}

(async () => {
  const outDir = dir + '/AutoEdit Exports/Automatic 2026 ab';
  const shoot = { scene: 'landscape', median: {}, intensity: .8, scene_override: null };
  const item = (name, more) => ({ src: at(name), name, status: 'finished', out: outDir + '/' + name, scene: 'landscape', scene_how: 'direct', ...more });
  const snapshot = { id: 'auto1', status: 'done', total: 5, processed: 5, done: 5, review: 0, failed: 0, out_dir: outDir, items: [
    item('a.jpg', { auto_simple: false, auto_shoot: shoot, reopen: { reference: '' }, ai_status: 'applied' }),
    item('b.jpg', { auto_simple: false, auto_shoot: shoot, ai_status: 'applied' }),
    item('c.jpg', { style: 'mine', ai_status: 'fallback', ai_reason: 'Session budget reached.' }),
    item('d.jpg', {}),
    { src: dir + '/a2.jpg', name: 'a2.jpg', status: 'finished', out: outDir + '/a2.jpg' },
  ] };
  const own = { sliders: { exposure: .25 } };
  const folderRun = sent => ({ id: 'job', status: 'done', total: sent.files.length, processed: sent.files.length, done: sent.files.length, review: 0, failed: 0,
    out_dir: dir + '/AutoEdit Exports', items: sent.files.map(src => ({ src, name: src.split('/').pop(), status: 'finished', out: dir + '/AutoEdit Exports/x.jpg' })) });
  const page = await open({ version: 1, folder: {}, photos: { [at('b.jpg')]: own }, files: {}, last_index: 0 }, folderRun);
  page.folder.followJob(snapshot);
  const row = name => page.state.files.find(f => f.name === name);
  const values = name => JSON.stringify(page.project.getPhotoValues(at(name)));
  assert.equal(values('a.jpg'), '{}', 'no photo gets values of its own from the run');
  assert.equal(values('b.jpg'), JSON.stringify(own), 'a photo with its own values keeps them');
  assert.equal(JSON.stringify(row('a.jpg').opensAs), JSON.stringify({ style: 'auto', ai_enabled: true, look: '', reference: '', intensity: .8, base: { auto_shoot: shoot } }));
  assert.equal(JSON.stringify(row('c.jpg').opensAs), JSON.stringify({ style: 'mine', ai_enabled: true }));
  assert.equal(row('d.jpg').opensAs, undefined);
  assert.equal(row('a.jpg').dirty, false); assert.equal(row('b.jpg').dirty, true, 'its own values are not in that export');
  assert.equal(row('a2.jpg').companion, true, 'a source that is no tile of the folder gets a row');
  assert.equal(page.note(), 'Done: 5 photos in AutoEdit Exports › Automatic 2026 ab · AI adjusted · 2 / Used local fallback · 1');
  await page.tile('c.jpg').click();
  assert.equal(page.view.find(e => e.className === 'inspect-ai').textContent, 'Used local fallback. Session budget reached.');
  page.esc();
  // The same run read again changes nothing that was done since.
  row('a.jpg').dirty = true; delete row('a.jpg').opensAs;
  page.folder.followJob(snapshot);
  assert.deepEqual([row('a.jpg').dirty, row('a.jpg').opensAs], [true, undefined]);
  // After a reload the saved project and the finished run's record bring the run back; the newer export wins
  // over the older one of the same name at the top of AutoEdit Exports.
  const session = storage(), top = dir + '/AutoEdit Exports';
  // Photo and Fine-tune can save another format after a JPEG. On reopen the grid, Show export
  // and the next project save must all refer to that exact file, even on Windows.
  {
    const webp = top + '/webp', out = (webp + '/a.webp').replaceAll('/', '\\');
    const project = { version: 1, folder: { exportPreset: 'webp' }, photos: {}, files: {
      [at('a.jpg')]: { out, dirty: false, status: 'finished', sceneUsed: 'landscape' },
      [at('b.jpg')]: { out: webp + '/b.webp', dirty: false, status: 'finished' },
      [at('c.jpg')]: { out: webp + '/c.webp', dirty: false, status: 'finished' },
      [at('d.jpg')]: { out: top + '/web/large/d_web.jpg', status: 'finished' },
      [at('e.jpg')]: { out: top + '/../other/e.jpg', status: 'finished' },
    } };
    const root = ['a.jpg', 'b.jpg', 'd.jpg'], folders = [];
    const preset = await open(project, folderRun, asked => {
      folders.push(asked);
      return asked === top ? root : asked === webp ? ['a.webp'] : ['d_web.jpg'];
    });
    assert.deepEqual(folders.sort(), [top, top + '/web/large', webp], 'read each export folder once and stay in the export tree');
    assert.equal(preset.state.files[3].exported, top + '/web/large/d_web.jpg');
    const [a, b, c] = preset.state.files;
    assert.deepEqual([a.exported, a.dirty, a.sceneUsed], [out, false, 'landscape']);
    assert.deepEqual([b.exported, b.dirty], [top + '/b.jpg', true], 'an older JPEG is not the missing WebP');
    assert.deepEqual([c.exported, c.status], [undefined, ''], 'no file left to show');
    await preset.project.persistProject();
    const files = preset.posts.filter(([route]) => route === '/project').at(-1)[1].project.files;
    assert.equal(files[at('a.jpg')].out, out);
    assert.equal(files[at('c.jpg')].out, undefined);
    const offline = await open(project, folderRun, asked => {
      if (asked === webp) throw Error('Could not read the folder');
      return root;
    });
    assert.equal(offline.state.files[0].exported, out, 'a failed listing is not a missing export');
  }
  const first = await open(null, folderRun, [], './presets.js', session);
  first.folder.followJob(snapshot);
  await first.project.persistProject();
  const saved = first.posts.filter(p => p[0] === '/project').at(-1)[1].project;
  assert.doesNotMatch([...session.kept.values()].join(), /key|consent|ai_edit/, 'the record is a folder and a job id');
  const listed = asked => asked === top || asked === outDir ? names : [];
  const again = await open(saved, sent => sent ? folderRun(sent) : snapshot, listed, './presets.js', session);
  await new Promise(resolve => setImmediate(resolve));
  const kept = name => again.state.files.find(f => f.name === name);
  assert.equal(kept('a.jpg').exported, outDir + '/a.jpg');
  assert.equal(kept('a.jpg').sceneUsed, 'landscape');
  assert.equal(kept('a.jpg').aiStatus, 'applied');
  assert.equal(kept('a.jpg').opensAs.style, 'auto');
  assert.equal(again.note(), 'Done: 5 photos in AutoEdit Exports › Automatic 2026 ab · AI adjusted · 2 / Used local fallback · 1');
  assert.equal(again.view.find(e => String(e.className).startsWith('statusline')).title ?? '', outDir);
  // A regular run replaces the automatic receipt. Reopening restores its own counts
  // and Show exports without applying the automatic run's style to these exports.
  await again.button('Edit 5 photos').click();
  await again.project.persistProject();
  const latest = again.posts.filter(p => p[0] === '/project').at(-1)[1].project;
  const regular = folderRun({ files: names.map(at) });
  const reopened = await open(latest, () => regular, ['x.jpg'], './presets.js', session);
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(reopened.note(), 'Done: 5 photos in AutoEdit Exports');
  assert.equal(reopened.view.find(e => String(e.className).startsWith('statusline')).title, top);
  assert(reopened.state.files.every(f => !f.opensAs));
  // A job can finish even if a photo failed. Only a run without failures gets a success message.
  const line = () => reopened.view.find(e => String(e.className).startsWith('statusline'));
  assert.equal(line().className, 'statusline ok');
  const failed = { src: at('a.jpg'), name: 'a.jpg', status: 'failed', error: 'Could not write the file' };
  reopened.folder.followJob({ ...regular, id: 'none', total: 1, processed: 1, done: 0, failed: 1, items: [failed] });
  assert.equal(reopened.note(), 'No photos exported · 1 failed');
  assert.equal(line().className, 'statusline bad');
  reopened.folder.followJob({ ...regular, id: 'some', total: 2, processed: 2, done: 0, review: 1, failed: 1,
    items: [failed, { ...regular.items[1], status: 'review', quality_warn: 'Check shadows' }] });
  assert.equal(reopened.note(), '1 photo in AutoEdit Exports · 1 to look at · 1 failed');
  assert.equal(line().className, 'statusline bad');
  // A folder run afterwards drops what was kept.
  await page.button('Edit 5 photos').click();
  assert.deepEqual(page.state.files.filter(f => !f.companion).map(f => [f.opensAs, f.aiStatus]), names.map(() => [undefined, undefined]));
  console.log('Folder follows the automatic run: values, rows, AI counts and reasons pass.');
})().catch(error => { console.error(error); process.exitCode = 1; });
