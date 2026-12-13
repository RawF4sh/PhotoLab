// Exercise the real shell, folder opener and saved-project code without a browser or packages.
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
  get options() { return this.children; }
  get isConnected() { return this.tagName === 'BODY' || !!this.parentNode?.isConnected; }
  addEventListener(event, fn) { this.events[event] = fn; }
  setAttribute(key, value) { this[key] = value; }
  showModal() { this.open = true; }
  close() { this.open = false; }
  focus() {}
  async click() { if (!this.disabled) return this.events.click?.({ currentTarget: this, target: this }); }
  find(fn) {
    if (fn(this)) return this;
    for (const child of this.children) {
      const hit = typeof child === 'object' && child.find(fn);
      if (hit) return hit;
    }
  }
}

async function fixture({ hash = '#/start', session = {}, gone = false, ended = false, listed = [], access = false } = {}) {
  const events = {};
  let lastJob;
  const folderPath = '/photos/saved-shoot', photoPath = folderPath + '/second.jpg';
  const saved = { version: 1, folder: { look: 'natural_clean' }, photos: {
    [photoPath]: { sliders: { exposure: .25 }, region_settings: { sky: { highlights: -8 } },
      history: [{ sliders: {} }], future: [] },
  }, files: {}, last_index: 1 };
  const before = JSON.stringify(saved), requests = [], timers = new Map();
  let timer = 0, approved = access || !!session['autoedit.automatic.job'], picked = null, failure = null, scenes = null;
  const body = new Element('body');
  for (const id of ['bar', 'view', 'sheet', 'toast']) { const element = new Element('div'); element.id = id; body.append(element); }
  const document = { body, createElement: tag => new Element(tag), addEventListener() {},
    querySelector: selector => body.find(element => element.id === selector.slice(1)) };
  const store = {};
  const answer = (status, json) => ({ ok: status < 400, status, json: async () => JSON.parse(JSON.stringify(json)) });
  const context = vm.createContext({ document, window: { addEventListener: (event, fn) => { events[event] = fn; } }, crypto: require('node:crypto').webcrypto,
    sessionStorage: { getItem: k => session[k], setItem: (k,v) => { session[k] = v; }, removeItem: k => { delete session[k]; } }, location: { hash },
    history: { replaceState: (_state, _title, url) => { context.location.hash = url; } },
    EventSource: class { addEventListener() {} close() {} },
    localStorage: { getItem: key => store[key] || null, setItem: (key, value) => { store[key] = value; } },
    setTimeout: (fn, ms) => { if (ms === 50) fn(); else timers.set(++timer, fn); return timer; },
    clearTimeout: id => timers.delete(id), console,
    fetch: async (url, opts = {}) => {
      const route = new URL(url, 'http://localhost'); requests.push({ route: route.pathname, opts });
      if (route.pathname.endsWith('/groups')) {
        if (failure === 'offline') throw new Error('offline');
        if (failure) return answer(500, { error: 'Could not read photos', code: 'internal' });
        if (!approved) return answer(403, { error: 'technical path error', code: 'forbidden' });
        return answer(200, [{ raw: 'first.dng', pixel: 'first.jpg' }, { pixel: 'second.jpg' }]);
      }
      if (route.pathname.endsWith('/pick')) { if (picked) approved = true; return answer(200, { path: picked }); }
      if (route.pathname.endsWith('/genres')) return answer(200, []);
      if (route.pathname.endsWith('/schema')) return answer(200, { settings: [] });
      if (route.pathname.endsWith('/local-styles')) return answer(200, { styles: [{ id: 'standard', label: 'Simple' }] });
      if (route.pathname.endsWith('/project')) {
        assert(approved, 'reading/writing a saved project must wait for the picker');
        if (opts.method === 'POST') return answer(200, { saved: true });
        return answer(200, { project: saved });
      }
      if (route.pathname.endsWith('/jobs')) {
        const body = JSON.parse(opts.body);
        lastJob = { id: 'auto-job', status: 'running', total: body.files.length, processed: 0, done: 0,
          failed: 0, review: 0, out_dir: body.out_dir, items: body.files.map(src => ({ src, name: 'photo' })) };
        return answer(200, lastJob);
      }
      if (route.pathname.endsWith('/jobs/auto-job')) {
        if (gone) return answer(404, { error: 'unknown job' });
        if (ended) lastJob = { id: 'auto-job', total: 1, out_dir: folderPath + '/AutoEdit Exports/Automatic 1', items: [{ src: photoPath, name: 'second.jpg' }] };
        return answer(200, { ...lastJob, status: 'done', processed: lastJob.total, done: lastJob.total, review: 0, failed: 0,
          items: lastJob.items.map((i, n) => ({ ...i, status: 'finished', out: lastJob.out_dir + '/' + n + '.jpg', ...scenes })) });
      }
      if (route.pathname.endsWith('/list')) return answer(200, listed);
      if (route.pathname.endsWith('/editor/status')) return answer(200, { ready: false, version: '1', download_mb: 40 });
      if (route.pathname.endsWith('/batches')) return answer(200, { batches: [] });
      throw new Error('Unexpected request: ' + url);
    },
  });
  const node = () => new Element('div');
  const stubs = {
    './settings.js': { openSettings() {}, applySurround() {}, applyHelp() {}, runOptions: () => ({}), assistantOptions: () => ({}), setAssistantKey() {}, row() {}, keep() {} },
    './photo.js': { screen: { mount() {} }, loadEntries: () => [], textOf: () => '', marksOf: () => [], hideRequest: () => null },
    './tools.js': { runTool: async () => ({}) }, './share.js': { openShare() {}, exportsDir: () => folderPath + '/AutoEdit Exports' },
    './presets.js': { openPhotoPresets() {} }, './workflow.js': { readinessCard: node },
  };
  const modules = new Map();
  function moduleFor(name) {
    if (!modules.has(name)) {
      const stub = stubs[name];
      modules.set(name, stub ? new vm.SyntheticModule(Object.keys(stub), function () {
        for (const [key, value] of Object.entries(stub)) this.setExport(key, value);
      }, { context }) : new vm.SourceTextModule(fs.readFileSync(path.join(app, name), 'utf8'),
        { context, identifier: name }));
    }
    return modules.get(name);
  }
  const main = moduleFor('./main.js'); await main.link(moduleFor); await main.evaluate();
  return { main: main.namespace, folder: moduleFor('./folder.js').namespace, project: moduleFor('./project.js').namespace,
    folderPath, photoPath, requests, saved, before, context,
    navigate: name => { context.location.hash = '#/' + name; events.hashchange(); },
    view: document.querySelector('#view'), session,
    get sheet() { return document.querySelector('#sheet'); }, get toast() { return document.querySelector('#toast').textContent; },
    button: label => document.querySelector('#sheet').find(e => e.tagName === 'BUTTON' && e.textContent === label),
    pick: value => { picked = value; }, fail: value => { failure = value; }, tell: value => { scenes = value; },
  };
}

(async () => {
  const settle = () => new Promise(resolve => setImmediate(resolve));
  for (const single of [true, false]) {
    const mode = await fixture();
    for (const label of ['Open folder…', 'Open photo…', 'Edit a folder automatically…', 'Try a sample set'])
      assert(mode.view.find(e => e.tagName === 'BUTTON' && e.textContent === label), label);
    await mode.view.find(e => e.tagName === 'BUTTON' && e.textContent === 'Edit a folder automatically…').click();
    assert(mode.sheet.open);
    await mode.button(single ? 'Choose photo' : 'Choose folder').click();
    assert(mode.button('Run AI Edit & export').disabled, 'cancelling the picker keeps the job idle');
    mode.pick(single ? mode.photoPath : mode.folderPath);
    await mode.button(single ? 'Choose photo' : 'Choose folder').click();
    await settle();
    assert(!mode.requests.some(r => r.route.endsWith('/jobs')), 'choosing only shows the originals');
    const start = mode.button('Run AI Edit & export');
    await Promise.all([start.click(), start.click()]);
    const posts = mode.requests.filter(r => r.route.endsWith('/jobs'));
    assert.equal(posts.length, 1);
    const submitted = JSON.parse(posts[0].opts.body);
    assert.deepEqual(submitted.files, single ? [mode.photoPath] : [mode.folderPath + '/first.dng', mode.photoPath]);
    assert(submitted.local_only && submitted.out_dir.startsWith(mode.folderPath + '/AutoEdit Exports/Automatic '));
    assert(!mode.sheet.open);
    assert.deepEqual([mode.main.state.dir, mode.context.location.hash, mode.main.state.job.status], [mode.folderPath, '#/folder', 'running']);
    assert.equal(JSON.parse(mode.session['autoedit.automatic.job']).id, 'auto-job', 'a reload can find the run');
  }

  // F78: a reload with a receipt opens the folder and follows the job; one that ended meanwhile is applied once.
  const receipt = () => ({ 'autoedit.automatic.job': JSON.stringify({ id: 'auto-job', dir: '/photos/saved-shoot' }) });
  const back = await fixture({ session: receipt(), ended: true });
  await settle(); await settle();
  assert.equal(back.main.state.dir, back.folderPath);
  assert.equal(back.main.state.files[1].exported, back.folderPath + '/AutoEdit Exports/Automatic 1/0.jpg');
  assert.equal(back.main.state.job.status, 'done');
  assert.equal(back.requests.filter(r => r.route.endsWith('/jobs/auto-job')).length, 1);
  assert.equal(back.session['autoedit.automatic.job'], undefined, 'dropped when the run has ended');
  const lost = await fixture({ session: receipt(), gone: true });
  await settle();
  assert(lost.toast.includes('AutoEdit closed after this export started.'));
  assert.equal(lost.session['autoedit.automatic.job'], undefined);
  assert.equal(lost.main.state.dir, '');
  // Reload a completed job on Folder. The tab remembers the path but cannot grant access.
  {
    const dir = '/photos/saved-shoot';
    const session = { 'autoedit.folder.last': dir, 'autoedit.automatic.finished': JSON.stringify({[dir]:'auto-job'}) };
    const reopened = await fixture({ hash:'#/folder', session:{...session}, access:true, ended:true, listed:['second.jpg'] });
    await settle();
    assert.equal(reopened.main.state.dir,dir,'a Folder reload stays in the completed project');
    assert.equal(reopened.view.find(n => n.textContent === 'Show exports').hidden,false);
    assert.match(reopened.view.textContent,/1 photo in AutoEdit Exports/);
    assert(!reopened.requests.some(r => r.route.endsWith('/jobs') && r.opts.method === 'POST'));
    const restarted = await fixture({ hash:'#/folder', session:{...session} });
    await settle();
    assert(!restarted.main.state.dir && !restarted.sheet.open);
    assert(!restarted.requests.some(r => /\/(project|pick|jobs)/.test(r.route)));
  }
  // Old links still land somewhere.
  assert.equal((await fixture({ hash: '#/automatic' })).context.location.hash, '#/start');
  assert.equal((await fixture({ hash: '#/edit/0' })).context.location.hash, '#/photo/0');

  // F78: one bar, built by the shell. Share, Tools and Folder | Photo need an open folder; Settings is always there.
  const barred = await fixture();
  const inBar = label => barred.context.document.querySelector('#bar').find(e => e['aria-label'] === label);
  assert(inBar('Settings') && !inBar('Share') && !inBar('Tools') && !inBar('Photo'));
  barred.pick(barred.folderPath); await barred.folder.loadFolderPath(barred.folderPath);
  await barred.button('Choose folder').click();
  barred.navigate('start');   // this stand-in cannot mount the Folder screen
  assert(inBar('Share') && inBar('Tools') && inBar('Settings'));
  assert.equal(barred.main.state.lastPhoto, 1, 'the saved last photo');
  assert.equal(inBar('Folder')['aria-pressed'], 'false');
  await inBar('Photo').click();
  assert.equal(barred.context.location.hash, '#/photo/1');
  Object.assign(barred.main.state.settings, { decider: 'llm', allow_cloud: true });
  barred.navigate('start');   // this stand-in cannot mount the Folder screen
  assert(inBar('Cloud refine on'));

  // F78: an explicitly opened companion JPEG has its own row; a finished run writes the folder's summary.
  for (const fromRaw of [true, false]) {
    const pair = await fixture({ listed: ['first.jpg'] });
    const raw = pair.folderPath + '/first.dng', jpeg = pair.folderPath + '/first.jpg';
    const out = pair.folderPath + '/AutoEdit Exports/first.jpg';
    pair.saved.files[fromRaw ? raw : jpeg] = { out, status: 'finished' };
    pair.pick(pair.folderPath);
    await pair.folder.loadFolderPath(pair.folderPath, { photo: jpeg });
    await pair.button('Choose folder').click(); await settle();
    const outputOf = path => pair.main.state.files.find(f => f.path === path).exported;
    assert.equal(outputOf(raw), fromRaw ? out : undefined, 'the RAW has only its own export');
    assert.equal(outputOf(jpeg), fromRaw ? undefined : out, 'the JPEG has only its own export');
    await pair.folder.loadFolderPath(pair.folderPath); await settle();
    await pair.folder.loadFolderPath(pair.folderPath, { photo: jpeg }); await settle();
    assert.equal(outputOf(jpeg), fromRaw ? undefined : out, 'opening the folder keeps the companion export separate');
  }

  // A missing export of the companion cannot fall back to the RAW's same-stem JPEG.
  {
    const pair = await fixture({ listed: ['first.jpg'] });
    const jpeg = pair.folderPath + '/first.jpg', top = pair.folderPath + '/AutoEdit Exports';
    pair.saved.files[pair.folderPath + '/first.dng'] = { out: top + '/first.jpg', status: 'finished' };
    pair.saved.files[jpeg] = { out: top + '/webp/first.webp', status: 'finished' };
    pair.pick(pair.folderPath);
    await pair.folder.loadFolderPath(pair.folderPath, { photo: jpeg });
    await pair.button('Choose folder').click(); await settle();
    assert.equal(pair.main.state.files[0].exported, top + '/first.jpg');
    assert.equal(pair.main.state.files.find(f => f.path === jpeg).exported, undefined);
  }

  // A folder preset applies to the companion even when only its RAW has a tile.
  {
    const pair = await fixture({ listed: ['first.jpg'] });
    const jpeg = pair.folderPath + '/first.jpg', out = pair.folderPath + '/AutoEdit Exports/first.jpg';
    pair.saved.files[jpeg] = { out, status: 'finished', dirty: false };
    pair.pick(pair.folderPath);
    await pair.folder.loadFolderPath(pair.folderPath);
    await pair.button('Choose folder').click(); await settle();
    assert(!pair.main.state.files.some(f => f.path === jpeg));
    pair.main.state.exportPreset = 'webp';
    pair.project.folderSettingsChanged();
    await pair.project.persistProject();
    const post = pair.requests.filter(r => r.route.endsWith('/project') && r.opts.method === 'POST').at(-1);
    const saved = JSON.parse(post.opts.body).project;
    assert.equal(saved.folder.exportPreset, 'webp');
    assert.equal(saved.files[jpeg].dirty, true, 'a hidden JPEG export is stale under the new preset');
    await pair.folder.loadFolderPath(pair.folderPath, { photo: jpeg }); await settle();
    const companion = pair.main.state.files.find(f => f.path === jpeg);
    assert.equal(companion.exported, out);
    assert.equal(companion.dirty, true);
  }

  const own = await fixture();
  let finish;
  own.context.EventSource = class { addEventListener(name, fn) { if (name === 'done') finish = fn; } close() {} };
  own.pick(own.folderPath); await own.folder.loadFolderPath(own.folderPath);
  await own.button('Choose folder').click();
  await own.folder.loadFolderPath(own.folderPath, { photo: own.folderPath + '/first.jpg' });
  assert.equal(own.main.state.files.length, 3);
  assert.equal(own.context.location.hash, '#/photo/2');
  await new Promise(resolve => setImmediate(resolve));
  const row = () => JSON.parse(own.context.localStorage.getItem('autoedit.app.v1')).recent[0];
  assert.equal(row().summary.edited, 0);
  own.folder.folder.key({ ctrlKey: true, key: 'Enter', preventDefault() {} });
  await new Promise(resolve => setImmediate(resolve));
  finish({ data: JSON.stringify({ id: 'auto-job', status: 'done', total: 2, processed: 2, done: 2, review: 0, failed: 0,
    items: [{ src: own.photoPath, status: 'finished', out: own.folderPath + '/AutoEdit Exports/second.jpg', scene: 'mist' }] }) });
  assert.equal(JSON.stringify(row().summary), JSON.stringify({ raw: 1, scenes: { mist: 1 }, edited: 1, review: 0, failed: 0, unsure: 0,
    last: own.photoPath, thumbs: [own.folderPath + '/first.jpg', own.photoPath] }));
  own.navigate('start');
  assert(own.view.textContent.includes('2 photos · 1 raw · 1 not edited yet'));
  assert(own.view.textContent.includes('Open project'));
  assert(own.view.find(e => e['aria-label'] === 'Open project: saved-shoot') && own.view.find(e => e['aria-label'] === 'Show folder: saved-shoot'));
  assert(!own.view.textContent.includes('undefined'));
  own.view.find(e => e.tagName === 'IMG').events.error();
  assert(own.view.textContent.includes('Choose folder again'));

  own.context.localStorage.setItem('autoedit.app.v1', JSON.stringify({ recent: [{ path: '/old', name: 'old', count: 3, at: 1 }] }));
  own.navigate('start');
  assert(own.view.find(e => e.tagName === 'BUTTON' && e.textContent === 'Open project'));
  assert(!own.view.find(e => e.tagName === 'BUTTON' && e.textContent === 'Show folder'));

  const f = await fixture();
  await assert.rejects(f.main.api('/groups?dir=locked'), error => error.status === 403 && error.code === 'forbidden');
  await f.folder.loadFolderPath(f.folderPath);
  assert(f.sheet.open); assert(f.sheet.textContent.includes(f.folderPath));
  assert(!f.sheet.textContent.includes('technical path error'));
  assert.equal(f.main.state.dir, '');
  assert(!f.requests.some(r => r.route.endsWith('/pick') || r.route.endsWith('/project')));
  await f.button('Choose folder').click(); // cancelled native dialog
  assert(f.sheet.open); assert(!f.button('Choose folder').disabled);
  assert.equal(JSON.stringify(f.saved), f.before); assert.equal(f.main.state.dir, '');
  await f.button('Not now').click(); assert(!f.sheet.open);
  await f.folder.loadFolderPath(f.folderPath);
  f.pick(f.folderPath); await f.button('Choose folder').click();
  assert(!f.sheet.open); assert.equal(f.main.state.dir, f.folderPath);
  assert.equal(f.main.state.look, 'natural_clean');
  const restored = f.project.getPhoto(f.photoPath);
  assert.equal(restored.sliders.exposure, .25); assert.equal(restored.region_settings.sky.highlights, -8);
  assert.equal(restored.history.length, 1);
  assert.equal(JSON.stringify(f.saved), f.before);
  assert.equal(f.requests.filter(r => r.route.endsWith('/pick')).length, 2);

  const photo = await fixture();
  await photo.folder.loadPhotoPath(photo.photoPath);
  photo.pick(photo.folderPath); await photo.button('Choose folder').click();
  assert.equal(photo.context.location.hash, '#/photo/1');

  for (const failure of ['server', 'offline']) {
    const failed = await fixture(); failed.fail(failure);
    await failed.folder.loadFolderPath(failed.folderPath);
    assert(!failed.sheet.open); assert(failed.toast.includes(failure === 'offline' ? 'not reachable' : 'Could not read photos'));
    assert(!failed.requests.some(r => r.route.endsWith('/pick') || r.route.endsWith('/project')));
    assert.equal(failed.main.state.dir, '');
  }
  console.log('Folder reopen: access recovery, cancel, saved edits/history, photo target and unrelated errors pass.');
})().catch(error => { console.error(error); process.exitCode = 1; });
