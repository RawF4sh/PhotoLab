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

async function open(saved, job, listed = []) {
  const posts = [], events = {};
  const body = new Element('body');
  for (const id of ['bar', 'view', 'sheet', 'toast']) { const element = new Element('div'); element.id = id; body.append(element); }
  const document = { body, createElement: tag => new Element(tag), addEventListener() {},
    querySelector: selector => body.find(element => element.id === selector.slice(1)) };
  const answer = json => ({ ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(json)) });
  const context = vm.createContext({ document, window: { addEventListener: (event, fn) => { events[event] = fn; } },
    location: { hash: '#/start' }, localStorage: { getItem: () => null, setItem() {} },
    sessionStorage: { getItem: () => null, setItem() {}, removeItem() {} },
    setTimeout: () => 0, clearTimeout() {}, console,
    EventSource: class { addEventListener() {} close() {} },
    fetch: async (url, opts = {}) => {
      const route = new URL(url, 'http://localhost').pathname.replace('/api/v1', '');
      if (opts.method === 'POST') posts.push([route, JSON.parse(opts.body)]);
      if (route === '/groups') return answer(names.map(pixel => ({ pixel })));
      if (route === '/project') return answer(opts.method === 'POST' ? { saved: true } : { project: saved || null });
      if (route === '/jobs') return answer(job(JSON.parse(opts.body)));
      if (route === '/jobs/job/control') return answer(job.finish());
      if (route === '/settings/schema') return answer({ settings: [], groups: [] });
      return answer(route === '/list' ? listed : []);   // the exports folder; /genres
    },
  });
  const node = () => new Element('div');
  const stubs = {
    './settings.js': { openSettings() {}, applySurround() {}, runOptions: () => ({}), assistantOptions: () => ({}), setAssistantKey() {} },
    './photo.js': { screen: { mount() {} }, loadEntries: () => [], textOf: () => '', marksOf: () => [], hideRequest: () => null },
    './tools.js': { runTool: async () => ({}) }, './share.js': { openShare() {}, exportsDir: () => dir + '/AutoEdit Exports' },
    './presets.js': { openPhotoPresets() {} }, './workflow.js': { workflowSteps: node, readinessCard: node },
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
  return { state: main.namespace.state, folder, project, posts, view, sheet, button,
    tiles: () => view.find(e => e.tagName === 'UL').children.map(li => li.find(e => e.className === 'cell-file').textContent
      + '|' + li.find(e => e.className === 'cell-scene').textContent + '|' + (li.find(e => e.className === 'cell-scene').hidden ? 'hidden' : 'shown')),
    select: id => view.find(e => e.id === id), note: () => view.find(e => String(e.className).startsWith('statusline')).children[0].textContent };
}

(async () => {
  const told = { 'a.jpg': ['daylight', 'direct'], 'b.jpg': ['daylight', 'default'], 'c.jpg': ['landscape', 'broader'],
    'd.jpg': ['mist', 'neighbours'], 'e.jpg': ['landscape', 'broader'] };
  // The stand-in server answers a batch at once, with what jobs.py would say for each photo. The photo
  // named in `toLook` comes back to look at, exported all the same, as after a failed quality check.
  let toLook = '';
  const done = sent => {
    const items = sent.files.map(src => {
      const name = src.split('/').pop(), chosen = sent.photo_options?.[src]?.scene, look = name === toLook;
      return { src, name, status: look ? 'review' : 'finished', out: dir + '/AutoEdit Exports/' + name, scene: chosen || told[name][0],
        scene_how: chosen ? 'user' : told[name][1], auto_simple: true, ...(look ? { warn: 'highlight clipping', quality_warn: 'highlight clipping' } : {}) };
    });
    const review = items.filter(i => i.status === 'review').length;
    return { id: 'job', status: 'done', total: items.length, processed: items.length, done: items.length - review, review, failed: 0,
      out_dir: dir + '/AutoEdit Exports', items };
  };
  // With `hold` the batch stays running until a control call (Pause, here) brings its last snapshot.
  let hold = false, last = null;
  const job = sent => { last = sent; return hold ? { ...done(sent), status: 'running', processed: 0, done: 0,
    items: sent.files.map(src => ({ src, name: src.split('/').pop(), status: 'waiting' })) } : done(sent); };
  job.finish = () => done(last);
  const page = await open(null, job);
  const scene = page.select('scene-filter'), scenes = () => names.map(n => page.project.getPhoto(at(n)).scene);

  // Before any export: no scene on a tile, no filter, and Set scene is there for a choice alone.
  assert.deepEqual(page.tiles(), names.map(name => name + '||hidden'));
  assert.equal(scene.parentNode.hidden, true);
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
  assert.equal(page.note(), 'Done: 5 photos in AutoEdit Exports · 1 to look at · 4 with an unsure scene · Auto used Simple for 5 photos');
  assert.equal(scene.parentNode.hidden, false);
  assert.deepEqual(scene.options.map(o => o.textContent), ['All scenes · 5', 'Unsure · 4', 'Daylight · 2', 'Overcast or mist · 1', 'Landscape · 2']);
  assert(page.view.find(e => e.tagName === 'BUTTON' && e['aria-label'] === 'Open b.jpg').title.includes('Simple made the edit.'));

  // A scene: the photos Auto was not sure of first. Unsure: the most doubtful first, then the folder's order.
  scene.choose('daylight');
  assert.deepEqual(page.tiles().map(t => t.split('|')[0]), ['b.jpg', 'a.jpg']);
  scene.choose('?unsure');
  assert.deepEqual(page.tiles().map(t => t.split('|')[0]), ['c.jpg', 'e.jpg', 'b.jpg', 'd.jpg']);

  // A shift-click range follows the order shown, and Set scene needs a ticked photo in the view.
  const box = name => page.view.find(e => e['aria-label'] === 'Include ' + name);
  const tick = (name, checked, shiftKey = false) => { const b = box(name); b.checked = checked; b.events.click({ target: b, shiftKey }); };
  const ticked = () => page.state.files.map(f => f.checked);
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
  page.select('show').choose('all');             // any repaint, as coming back from a photo does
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
  assert.equal(again.view.find(e => e['aria-label'] === 'Open b.jpg').title, 'Scene: Sunset. You set this scene. Simple made the edit.');
  console.log('Folder scenes: tiles, filter and order, Set scene, Undo and the saved project pass.');
})().catch(error => { console.error(error); process.exitCode = 1; });
