// Scenes across a folder (F68): the real folder screen, project and scene modules on a stand-in page.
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

let groupsGate = null;   // a promise holds /groups unanswered
let jobGate = null;   // a promise holds /jobs unanswered
const dir = '/photos/shoot', names = ['a.jpg', 'b.jpg', 'c.jpg', 'd.jpg', 'e.jpg'];
const at = name => dir + '/' + name;

async function open(saved, job, listed = [], presets = './presets.js') {
  const posts = [], events = {}, mounts = [];
  const body = new Element('body');
  for (const id of ['bar', 'view', 'sheet', 'toast']) { const element = new Element('div'); element.id = id; body.append(element); }
  const document = { body, documentElement: new Element('html'), createElement: tag => new Element(tag), addEventListener() {},
    querySelector: selector => body.find(element => element.id === selector.slice(1)) };
  const answer = json => ({ ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(json)) });
  const context = vm.createContext({ document, window: { addEventListener: (event, fn) => { events[event] = fn; } },
    location: { hash: '#/start' }, history: { replaceState: (_state, _title, hash) => { context.location.hash = hash; } }, localStorage: { getItem: () => null, setItem() {} },
    sessionStorage: { getItem: () => null, setItem() {}, removeItem() {} },
    setTimeout: () => 0, clearTimeout() {}, console,
    EventSource: class { addEventListener() {} close() {} },
    fetch: async (url, opts = {}) => {
      const request = new URL(url, 'http://localhost');
      const route = request.pathname.replace('/api/v1', '');
      if (opts.method === 'POST') posts.push([route, JSON.parse(opts.body)]);
      if (route === '/groups') { if (groupsGate) await groupsGate; return answer(names.map(pixel => ({ pixel }))); }
      if (route === '/project') return answer(opts.method === 'POST' ? { saved: true } : { project: saved || null });
      if (route === '/jobs') { if (jobGate) await jobGate; return answer(job(JSON.parse(opts.body))); }
      if (route === '/jobs/job/control') return answer(job.finish());
      if (route === '/edit-presets') return answer({ presets: [{ id: 'r', name: 'Warm', settings: {} }], measures: {} });
      if (route === '/settings/schema') return answer({ settings: [], groups: [] });
      if (route === '/local-styles') return answer({ styles: [{ id: 'standard', label: 'Simple' }, { id: 'auto', label: 'Auto' }] });
      if (route === '/why') return answer({ lines: ['sky: luma 0.56 → 0.69'], confidence: 0.82, review_reason: '',
        regions: [{ name: 'sky', coverage: 0.4, lum: 0.56, lum_after: 0.69 }], missing: ['skin'] });
      if (route === '/list' && request.searchParams.get('dir') === dir + '/AutoEdit Exports') return answer(listed);
      return answer([]);   // empty export subfolders and /genres
    },
  });
  const node = () => new Element('div');
  const stubs = {
    './recipe_application.js': { recipePatch: () => null },
    './photo.js': { screen: { mount: (_root, params) => mounts.push(params) }, loadEntries: () => [], textOf: () => '', marksOf: () => [], hideRequest: () => null },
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
  return { state: main.namespace.state, folder, project, posts, mounts, events, view, sheet, button, esc, context,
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
  const told = { 'a.jpg': ['daylight', 'direct'], 'b.jpg': ['daylight', 'default'], 'c.jpg': ['landscape', 'broader'],
    'd.jpg': ['mist', 'neighbours'], 'e.jpg': ['landscape', 'broader'] };
  // The stand-in server answers a batch at once, with what jobs.py would say for each photo. The photo
  // named in `toLook` comes back to look at, exported all the same, as after a failed quality check.
  let toLook = '', blind = false;   // blind: the run had no SAM 3
  const done = sent => {
    const items = sent.files.map(src => {
      const name = src.split('/').pop(), chosen = sent.photo_options?.[src]?.scene, look = name === toLook;
      return { src, name, status: look ? 'review' : 'finished', out: dir + '/AutoEdit Exports/' + name, scene: chosen || told[name][0],
        scene_how: chosen ? 'user' : told[name][1], auto_simple: true, ...(look ? { warn: 'highlight clipping', quality_warn: 'highlight clipping' } : {}) };
    });
    const review = items.filter(i => i.status === 'review').length;
    return { id: 'job', status: 'done', total: items.length, processed: items.length, done: items.length - review, review, failed: 0,
      out_dir: dir + '/AutoEdit Exports', items: blind ? items.map(i => ({ ...i, not_found: ['car', 'water'] })) : items,
      ...(blind ? { not_looked_for: ['car'] } : {}) };
  };
  // With `hold` the batch stays running until a control call (Pause, here) brings its last snapshot.
  let hold = false, last = null;
  const job = sent => { last = sent; return hold ? { ...done(sent), status: 'running', processed: 0, done: 0,
    items: sent.files.map(src => ({ src, name: src.split('/').pop(), status: 'waiting' })) } : done(sent); };
  job.finish = () => done(last);
  let page = await open(null, job);
  let scene = page.select('scene-filter'), scenes = () => names.map(n => page.project.getPhoto(at(n)).scene);

  // Before any export: no scene on a tile, no filter, and Set scene is there for a choice alone.
  assert.deepEqual(page.tiles(), names.map(name => name + '||hidden'));
  assert.equal(scene.parentNode.hidden, true);
  // F78: a new folder has no tick. The run button takes the whole folder; Set scene still needs ticks.
  const box = name => page.view.find(e => e['aria-label'] === 'Include ' + name);
  const tick = (name, checked, shiftKey = false) => { const b = box(name); b.checked = checked; b.events.click({ target: b, shiftKey }); };
  const ticked = () => page.state.files.map(f => f.checked);
  assert.deepEqual(ticked(), [false, false, false, false, false]);
  assert.equal(page.button('Edit 5 photos').disabled, false);
  assert.equal(page.button('Set scene').disabled, true);
  tick('a.jpg', true); tick('b.jpg', true);
  hold = true;
  await page.button('Edit 2 photos').click();
  assert.deepEqual(last.files, [at('a.jpg'), at('b.jpg')]);
  hold = false;
  // A run in progress marks its photos; a finished one has no mark.
  const marks = () => page.view.find(e => e.tagName === 'UL' && e.className === 'grid').children.map(li => li.find(e => e.className === 'dot').dataset.status || '');
  assert.deepEqual(marks(), ['waiting', 'waiting', '', '', '']);
  await page.button('Pause').click();
  await new Promise(resolve => setImmediate(resolve));
  assert.deepEqual(marks(), ['', '', '', '', '']);
  assert.match(page.note(), /^Done: 2 photos in AutoEdit Exports .* · took \d+ s$/);
  await page.button('Clear').click();
  assert.deepEqual(ticked(), [false, false, false, false, false]);
  // Without SAM 3: a name the finder cannot look for is told apart from one it did not see, with the way to the setup (F151).
  blind = true;
  await page.button('Edit 5 photos').click();
  blind = false;
  assert.match(page.note(), / · water not found in 5 photos · not looked for, as that needs SAM 3: car · /);
  assert.equal(page.button('Set up object selection').hidden, false);
  await page.button('Edit 5 photos').click();
  assert.equal(page.button('Set up object selection').hidden, true, 'the button goes with its note');
  // Start again from an untouched folder for what follows.
  page = await open(null, job);
  scene = page.select('scene-filter');
  await page.button('Tick all in view').click();
  assert.equal(page.button('Set scene').disabled, false);
  await page.button('Set scene').click();
  assert(page.sheet.open && page.sheet.textContent.includes('Set scene for 5 photos'));
  assert(!/outside this view|null|undefined|false/.test(page.sheet.textContent), page.sheet.textContent);
  await page.button('Cancel', page.sheet).click();
  assert(!page.sheet.open); assert.equal(page.note(), '');
  // A choice the photos already have changes nothing: no step in a history and nothing to undo.
  await page.button('Set scene').click();
  page.sheet.find(e => e.type === 'radio' && e.value === '').choose('');
  await page.button('Apply', page.sheet).click();
  assert.equal(page.note(), 'Nothing changed: these photos already had that choice.');
  assert.equal(page.view.find(e => e['aria-label'] === 'Undo set scene').hidden, true);
  assert.equal(page.project.getPhoto(at('a.jpg')).history, undefined);

  // A batch lands: each tile says the scene its export used and how sure Auto was. A photo to look at
  // is exported too, so the line counts it with the photos in AutoEdit Exports.
  toLook = 'e.jpg';
  await page.button('Edit 5 photos').click();
  toLook = '';
  assert.deepEqual(page.tiles(), ['a.jpg|Daylight|shown', 'b.jpg|Daylight · a guess|shown', 'c.jpg|Landscape · unsure|shown',
    'd.jpg|Overcast or mist · from neighbours|shown', 'e.jpg|Landscape · unsure|shown']);
  // The real clock measures the run: the completion text and the duration's format are told apart.
  assert.match(page.note(), / · took \d+ s$/);
  assert.equal(page.note().replace(/ · took \d+ s$/, ''), 'Done: 5 photos in AutoEdit Exports · 1 to look at · 4 with an unsure scene · Auto used Simple for 5 photos');
  assert.equal(scene.parentNode.hidden, false);
  assert.deepEqual(scene.options.map(o => o.textContent), ['All scenes · 5', 'Unsure · 4', 'Daylight · 2', 'Overcast or mist · 1', 'Landscape · 2']);
  assert(page.view.find(e => e.tagName === 'BUTTON' && e['aria-label'] === 'Select b.jpg').title.includes('Simple made the edit.'));

  // A scene: the photos Auto was not sure of first. Unsure: the most doubtful first, then the folder's order.
  scene.choose('daylight');
  assert.deepEqual(page.tiles().map(t => t.split('|')[0]), ['b.jpg', 'a.jpg']);
  scene.choose('?unsure');
  assert.deepEqual(page.tiles().map(t => t.split('|')[0]), ['c.jpg', 'e.jpg', 'b.jpg', 'd.jpg']);

  // A shift-click range follows the order shown, and Set scene needs a ticked photo in the view.
  tick('c.jpg', false); tick('b.jpg', false, true);
  assert.deepEqual(ticked(), [true, false, false, true, false], 'c, e and b lie between the two clicks in this view');
  assert.equal(page.button('Set scene').disabled, false);
  tick('d.jpg', false);
  assert.equal(page.button('Set scene').disabled, true, 'a.jpg is ticked, but it is outside this view');
  assert.equal(page.button('Edit 1 photo').disabled, false);
  tick('d.jpg', true); tick('c.jpg', true, true);
  assert.deepEqual(ticked(), [true, true, true, true, true]);

  // Set scene takes the ticked photos of the view and says how many stay outside it.
  await page.button('Set scene').click();
  assert(page.sheet.open && page.sheet.textContent.includes('Set scene for 4 photos'));
  assert(page.sheet.textContent.includes('1 more ticked photo is outside this view and will not change.'), page.sheet.textContent);
  const apply = page.button('Apply', page.sheet);
  assert.equal(apply.disabled, true, 'nothing is chosen for the user');
  assert.deepEqual(page.sheet.find(e => e.tagName === 'FIELDSET').children.slice(1).map(l => l.textContent.trim()),
    ['Detect automatically', 'Sunset', 'Twilight', 'Daylight', 'Overcast or mist', 'Landscape', 'People', 'Other']);
  page.sheet.find(e => e.type === 'radio' && e.value === 'sunset').choose('sunset');
  await apply.click();
  assert(!page.sheet.open);
  assert.deepEqual(scenes(), [undefined, 'sunset', 'sunset', 'sunset', 'sunset']);
  assert.equal(page.note(), 'Scene set to Sunset for 4 photos. The next edit uses it.');
  // The view keeps its photos: it shows what the exports used, and the tiles say what waits.
  assert.deepEqual(page.tiles(), ['c.jpg', 'e.jpg', 'b.jpg', 'd.jpg'].map(n => n + '|Sunset · not exported yet|shown'));
  const undo = page.view.find(e => e['aria-label'] === 'Undo set scene');
  assert.equal(undo.hidden, false);

  // Undo steps back only the photos whose last change is still this one.
  page.project.updatePhoto(at('c.jpg'), { look: 'warm' });                               // edited since
  page.project.updatePhoto(at('d.jpg'), { look: 'warm' });
  page.project.updatePhoto(at('d.jpg'), { look: undefined });                            // edited and put back by hand: two steps later
  page.project.updatePhoto(at('e.jpg'), { neutral: [0.5, 0.5] }, { history: false });   // changed without a step
  await undo.click();
  assert.deepEqual(scenes(), [undefined, undefined, 'sunset', 'sunset', 'sunset']);
  assert.equal(page.note(), 'Undone for 1 of 4 photos. The others were changed since and keep their scene.');
  assert.equal(undo.hidden, true);
  assert.equal(Element.focused, page.button('Set scene'), 'the hidden Undo button does not keep the focus');
  assert.equal(page.project.getPhoto(at('b.jpg')).future.length, 1, 'Photo editor can redo it');
  assert.equal(page.project.getPhoto(at('b.jpg')).history.length, 0);

  // A second change, undone whole. Then one more, and a batch ends its offer.
  await page.button('Set scene').click();
  page.sheet.find(e => e.type === 'radio' && e.value === '').choose('');
  await page.button('Apply', page.sheet).click();
  assert.deepEqual(scenes(), [undefined, undefined, undefined, undefined, undefined]);
  assert.equal(page.note(), 'The scene is detected again for 3 photos, from the next edit on.');
  await undo.click();
  assert.equal(page.note(), 'Undone for 3 photos.');
  assert.deepEqual(scenes(), [undefined, undefined, 'sunset', 'sunset', 'sunset']);
  await page.button('Set scene').click();
  page.sheet.find(e => e.type === 'radio' && e.value === 'sunset').choose('sunset');
  await page.button('Apply', page.sheet).click();
  assert.equal(page.note(), 'Scene set to Sunset for 1 photo. The next edit uses it.');
  assert.equal(undo.hidden, false);
  scene.choose('landscape');
  assert.deepEqual(page.tiles(), ['c.jpg', 'e.jpg'].map(n => n + '|Sunset · not exported yet|shown'));
  hold = true;
  await page.button('Edit 5 photos').click();
  assert.equal(undo.hidden, true, 'a batch ends the offer');
  assert.equal(page.button('Set scene').disabled, true, 'no scene is set while a batch runs');
  hold = false;
  await page.button('Pause').click();            // the stand-in server answers with the finished batch
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(page.button('Set scene').disabled, true, 'the view is empty now');
  // The chosen scene stays in the list at 0, and the empty view names both ways out.
  assert.deepEqual(scene.options.map(o => o.textContent), ['All scenes · 5', 'Unsure · 0', 'Sunset · 4', 'Daylight · 1', 'Landscape · 0']);
  assert.equal(scene.value, 'landscape'); assert.deepEqual(page.tiles(), []);
  const empty = page.view.find(e => e.className === 'grid-empty');
  assert.equal(empty.hidden, false); assert.equal(empty.textContent, 'No photos match this view. Choose All and All scenes to see your folder.');
  scene.choose('');
  assert.equal(page.button('Set scene').disabled, false);

  // The export of a scene set by hand reads as set by you; a choice changed afterwards waits again.
  assert.deepEqual(page.tiles(), ['a.jpg|Daylight|shown', ...['b.jpg', 'c.jpg', 'd.jpg', 'e.jpg'].map(n => n + '|Sunset · set by you|shown')]);
  assert.deepEqual(scene.options.map(o => o.textContent), ['All scenes · 5', 'Unsure · 0', 'Sunset · 4', 'Daylight · 1']);
  page.project.updatePhoto(at('c.jpg'), { scene: undefined });
  page.project.updatePhoto(at('d.jpg'), { scene: 'mist' });
  await page.button('All · 5').click();           // any repaint, as coming back from a photo does
  assert.equal(page.tiles()[2], 'c.jpg|Detect automatically · not exported yet|shown');
  assert.equal(page.tiles()[3], 'd.jpg|Overcast or mist · not exported yet|shown');

  // An export that lands after the photo changed again still says what it used.
  const late = page.state.files[0];
  page.folder.applyBatchItem(late, { status: 'finished', out: late.exported, scene: 'twilight', scene_how: 'direct', auto_simple: false },
    { signature: 'as sent', status: 'finished', error: '' }, 'changed since');
  assert.deepEqual([late.dirty, late.sceneUsed, late.sceneHow, late.autoSimple], [true, 'twilight', 'direct', false]);
  await page.project.persistProject();
  assert.deepEqual(page.posts.filter(([route]) => route === '/project').at(-1)[1].project.files[at('a.jpg')],
    { checked: true, dirty: true, status: 'finished', out: dir + '/AutoEdit Exports/a.jpg', sceneUsed: 'twilight', sceneHow: 'direct', autoSimple: false });
  // A Folder export is not Photo's: what Photo recorded for the photo's earlier export can no longer read as current.
  late.exportedState = 'Photo made this';
  page.folder.applyBatchItem(late, { status: 'finished', out: late.exported, scene: 'landscape', scene_how: '' });
  assert.equal(late.exportedState, undefined, 'a Folder run drops the recorded export state');
  // The next export of that photo, under Simple, names a scene and nothing about Auto: what the one before said is gone.
  page.folder.applyBatchItem(late, { status: 'finished', out: late.exported, scene: 'landscape', scene_how: '' });
  assert.deepEqual([late.dirty, late.sceneUsed, late.sceneHow, late.autoSimple], [false, 'landscape', undefined, undefined]);

  // The project keeps what each export used, and a reopened folder shows it again.
  await page.project.persistProject();
  const saved = page.posts.filter(([route]) => route === '/project').at(-1)[1].project;
  assert.deepEqual(saved.files[at('a.jpg')], { checked: true, dirty: false, status: 'finished', out: dir + '/AutoEdit Exports/a.jpg', sceneUsed: 'landscape' });
  // The exports folder holds the exports of a.jpg and b.jpg, an older TIFF of a.jpg that sorts after its export,
  // another file for e.jpg, and a c.jpg beside the subfolder that held c's export. a.jpg keeps the export the project
  // knows (it took the TIFF and forgot its scene); c.jpg and e.jpg point at those other files, their scenes not known.
  saved.files[at('c.jpg')].out = dir + '/AutoEdit Exports/sub/c.jpg';
  const again = await open(saved, job, ['a.jpg', 'a.tif', 'b.jpg', 'c.jpg', 'e.tif']);
  assert.deepEqual(again.tiles(), ['a.jpg|Landscape|shown', 'b.jpg|Sunset · set by you|shown', 'c.jpg||hidden',
    'd.jpg|Overcast or mist · not exported yet|shown', 'e.jpg|Sunset · not exported yet|shown']);
  assert.equal(again.state.files[0].exported, dir + '/AutoEdit Exports/a.jpg');
  assert.equal(again.state.files[2].exported, dir + '/AutoEdit Exports/c.jpg');
  assert.equal(again.state.files[4].exported, dir + '/AutoEdit Exports/e.tif');
  assert.equal(again.view.find(e => e['aria-label'] === 'Select b.jpg').title, 'Scene: Sunset. You set this scene. Simple made the edit.');
  // F78: a project saved with every photo ticked opens with none, and the Recipes sheet then offers no apply.
  assert(Object.values(saved.files).every(f => f.checked));
  assert.deepEqual(again.state.files.map(f => f.checked), [false, false, false, false, false]);
  const recipes = await open(null, job, [], null);
  const sheetOf = async () => {
    await recipes.button('Choose a recipe…').click();
    await new Promise(resolve => setImmediate(resolve));
    return recipes.button('Apply to ticked photos', recipes.sheet);
  };
  assert.equal((await sheetOf()).disabled, true);
  assert.equal(recipes.button('Plan', recipes.sheet).disabled, true);
  assert(recipes.sheet.textContent.includes('Tick the photos first.'));
  recipes.sheet.close();
  await recipes.button('Tick all in view').click();
  assert.equal((await sheetOf()).disabled, false);

  // F78: a click selects, a second click opens. Set scene in the photo form acts on that photo alone.
  const one = await open(null, job);
  const first = one.tile('b.jpg');
  await first.click();
  assert.equal(first['aria-pressed'], 'true');
  assert.equal(first['aria-label'], 'b.jpg, selected. Press again to open');
  assert.equal(one.context.location.hash, '#/folder');
  assert(one.view.textContent.includes('Not exported yet.'));
  await first.click();
  assert.equal(one.context.location.hash, '#/photo/1');
  assert.equal(one.esc(), true, 'Esc clears the selection first');
  assert.equal(one.esc(), false);
  await one.tile('b.jpg').click();
  await one.button('Set scene').click();
  assert(one.sheet.textContent.includes('Set scene for 1 photo'));
  one.sheet.find(e => e.type === 'radio' && e.value === 'sunset').choose('sunset');
  await one.button('Apply', one.sheet).click();
  assert.deepEqual(names.map(n => one.project.getPhoto(at(n)).scene), [undefined, 'sunset', undefined, undefined, undefined]);
  // Undo is in the status line, whatever the inspector shows; Esc and Ctrl+Enter follow the form shown.
  const undoOne = one.view.find(e => e['aria-label'] === 'Undo set scene');
  assert.equal(undoOne.parentNode.className, 'statusline');
  const jobs = () => one.posts.filter(([route]) => route === '/jobs').length;
  assert.equal(one.folder.folder.key({ key: 'Enter', ctrlKey: true, preventDefault() {}, target: { tagName: 'BODY' } }), true);
  assert.equal(jobs(), 0, 'no run while the photo is shown');
  await one.button('Folder').click();
  assert.equal(one.esc(), false, 'the selected photo is not shown: Esc goes up');
  await undoOne.click();
  assert.equal(Element.focused, one.button('Tick all in view'));
  assert.equal(one.project.getPhoto(at('b.jpg')).scene, undefined);
  // The export's notes: confidence, lines, regions and what was not found.
  await one.button('Folder').click();
  await one.button('Edit 5 photos').click();
  await one.tile('a.jpg').click();
  await new Promise(resolve => setImmediate(resolve));
  for (const text of ['Confidence 82 %', 'sky: luma 0.56 → 0.69', '40 % · brightness 0.56 → 0.69', 'Looked for and not in this photo: skin']) {
    assert(one.view.textContent.includes(text), text);
  }
  one.project.updatePhoto(at('a.jpg'), { scene: 'mist' });
  await one.button('All · 5').click();
  assert(!one.view.textContent.includes('Confidence'), 'the old export does not speak for a scene not exported yet');
  one.project.updatePhoto(at('a.jpg'), { scene: undefined });
  // A JPEG opened beside its RAW is ticked by hand only.
  const pair = await open(null, job);
  pair.state.files.push({ ...pair.state.files[0], name: 'x.jpg', path: at('x.jpg'), companion: true });
  await pair.button('Tick all in view').click();
  assert.deepEqual(pair.state.files.map(f => f.checked), [true, true, true, true, true, false]);
  // The Style select writes what Settings writes; Simple removes the key from what a job is sent.
  const style = one.select('folder-style');
  const sent = async () => { await one.button('Folder').click(); await one.button('Edit 5 photos').click(); return one.posts.filter(([route]) => route === '/jobs').at(-1)[1]; };
  style.choose('auto');
  assert.equal((await sent()).style, 'auto');
  style.choose('standard');
  assert(!('style' in await sent()));
  assert(!('style' in one.state.settings));
  // A batch asked for keeps its folder until /jobs answers: another folder cannot be opened under it, so its photos
  // are never put into that one.
  const held = await open(null, job);
  let release; jobGate = new Promise(resolve => { release = resolve; });
  const starting = held.button('Edit 5 photos').click();
  await new Promise(resolve => setImmediate(resolve));
  await held.folder.loadFolderPath('/photos/other');
  assert.equal(held.state.dir, dir, 'the folder stays while /jobs is unanswered');
  release(); jobGate = null; await starting;
  assert.equal(held.state.job.id, 'job');
  assert.deepEqual(held.state.files.map(f => f.path), names.map(at), 'no row from elsewhere');
  await held.folder.loadFolderPath('/photos/other');
  assert.equal(held.state.dir, '/photos/other', 'once answered, another folder opens');
  // A folder open still in flight refuses a batch at once, instead of accepting a job that its answer would drop.
  const opening = await open(null, job);
  let letGo; groupsGate = new Promise(resolve => { letGo = resolve; });
  const otherOpen = opening.folder.loadFolderPath('/photos/other');
  await new Promise(resolve => setImmediate(resolve));
  await opening.button('Edit 5 photos').click();
  assert.equal(opening.posts.filter(([route]) => route === '/jobs').length, 0, 'no job starts while a folder opens');
  assert.ok(!opening.state.starting, 'and none is reserved');
  letGo(); groupsGate = null; await otherOpen;
  assert.ok(!opening.state.job, 'nothing runs unwatched');
  // Links from before F78 (#/edit/N) and the current ones (#/photo/N) both reach Photo, on the same photo.
  const route = async hash => {
    held.mounts.length = 0;
    held.context.location.hash = hash; held.events.hashchange(); await new Promise(resolve => setImmediate(resolve));
    assert.equal(held.mounts.length, 1, hash + ' must mount Photo once');
    return [held.context.location.hash, held.mounts.at(-1).index];
  };
  await held.folder.loadFolderPath(dir);
  assert.deepEqual(await route('#/edit/1'), ['#/photo/1', 1], 'the old hash is rewritten and mounts Photo');
  assert.deepEqual(await route('#/photo/1'), ['#/photo/1', 1]);
  // Open Automatic while Folder still awaits /jobs. A refusal must release the
  // open sheet too, even when its style and unfinished-run queries already settled.
  const refused = await open(null, job);
  let rejectStart;
  jobGate = new Promise((_, reject) => { rejectStart = reject; });
  const failedStart = refused.button('Edit 5 photos').click();
  await new Promise(resolve => setImmediate(resolve));
  refused.context.location.hash = '#/start'; await refused.events.hashchange();
  await refused.button('Edit a folder automatically…').click();
  await new Promise(resolve => setImmediate(resolve));
  const run = () => refused.button('Run AI Edit & export', refused.sheet);
  assert.equal(run().disabled, true);
  rejectStart(Error('cannot start')); jobGate = null; await failedStart;
  assert.ok(!refused.state.starting);
  assert.ok(!run().disabled, 'the sheet recovers without closing and reopening it');
  // Cloud refine needs both settings: Edit method LLM alone, with the server's environment allowing it, stays on this computer.
  const cloud = await open(null, job);
  cloud.state.settings.decider = 'llm';
  await cloud.button('Edit 5 photos').click();
  assert.deepEqual([last.decider, last.allow_cloud], ['rules', false]);
  const consented = await open(null, job);
  Object.assign(consented.state.settings, { decider: 'llm', allow_cloud: true });
  await consented.button('Edit 5 photos').click();
  assert.deepEqual([last.decider, last.allow_cloud], ['llm', true]);
  console.log('Folder scenes: tiles, filter and order, Set scene, Undo and the saved project pass.');
})().catch(error => { console.error(error); process.exitCode = 1; });
