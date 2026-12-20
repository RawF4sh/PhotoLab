// Drive the real Photo screen, on both its routes, at its view and request boundaries.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

async function check() {
  const requests = [], timers = new Map(), nodes = [], stored = new Map();
  let activePhoto = {sliders:{exposure:0.4}}, timer = 0, projectEvent, onGo, undo, stylesFail = false, narrowChange, destination = '', pointerCapture, previewResult = {}, walkthrough, finds, stepsAnswer, rated = false;
  const toasts = [], writes = [], recipeTabs = [];
  let opened, saveSucceeded = true;
  let focused;
  const narrow = { matches: false, addEventListener: (_name, fn) => { narrowChange = fn; }, removeEventListener: () => { narrowChange = null; } };
  const folder = {};   // the Folder's settings, as runOptions merges them
  const files = [{ path: '/photos/first.raw', thumb: '/photos/first.jpg', name: 'first.raw' },
    { path: '/photos/next.jpg', thumb: '/photos/next.jpg', name: 'next.jpg' }];
  function el(tag, attrs, ...children) {
    const events = {};
    const node = { tag, children: children.flat().filter(Boolean), hidden: false, textContent: '', style: { setProperty() {} },
      dataset: {}, classList: { toggle() {}, remove() {} }, append(...kids) { this.children = [...this.children.filter(c => !kids.includes(c)), ...kids]; },
      prepend(...kids) { this.children = [...kids, ...this.children.filter(c => !kids.includes(c))]; },
      insertBefore(kid, next) { const rest = this.children.filter(c => c !== kid); rest.splice(rest.indexOf(next), 0, kid); this.children = rest; }, replaceChildren(...kids) { this.children = kids; },
      getAttribute(key) { return this[key] ?? null; }, setAttribute(key, value) { this[key] = String(value); }, removeAttribute(key) { delete this[key]; },
      get options() { return this.children; }, get lastChild() { return this.children.at(-1); }, addEventListener(name, fn) { (events[name] ||= []).push(fn); },
      removeEventListener(name, fn) { events[name] = (events[name] || []).filter(f => f !== fn); },
      async fire(name, props = {}) {
        const event = { target: this, preventDefault() {}, stopPropagation() {}, ...props };
        for (const fn of events[name] || []) await fn(event);
      }, querySelector() { return null; }, querySelectorAll() { return []; }, get childNodes() { return this.children; }, setPointerCapture(id) { pointerCapture = id; },
      getContext() { return null; }, scrollIntoView() {},
      focus() { focused = this; }, contains(target) { return target === this; }, getBoundingClientRect() { return { left: 12, top: 8, width: 200, height: 100 }; },
    };
    for (const [key, value] of Object.entries(attrs || {})) {
      if (key === 'on') for (const [name, fn] of Object.entries(value)) node.addEventListener(name, fn);
      else if (key === 'data') node.dataset = value;
      else node[key] = value;
    }
    nodes.push(node); return node;
  }
  const noop = () => {}, pending = new Promise(noop), sheet = el('dialog');
  let schema = pending;
  const doc = Object.assign(el('document'), { getElementById: () => sheet });
  const context = vm.createContext({ window: Object.assign(el('window'), { matchMedia: () => narrow }), document: doc, crypto: { randomUUID: () => 'tab' },
    ResizeObserver: class { observe() {} disconnect() {} }, AbortController,
    setTimeout(fn) { timers.set(++timer, fn); return timer; }, clearTimeout: id => timers.delete(id),
    setInterval: () => 0, clearInterval: noop, sessionStorage: { setItem: (k, val) => stored.set(k, val) },
    location: { assign: value => { destination = value; } },
  });
  const routes = {
    './main.js': { el, api: async (url, body) => { requests.push([url, body]); if (url === '/local-styles' && stylesFail) throw Error('no list'); return url === '/local-styles' ? {styles:[{id:'standard',label:'Simple'},{id:'auto',label:'Auto'},{id:'mine',label:'Mine',saved:true}]} : url === '/run-one' ? {image_out:'/out/next.jpg', result:{scene:'people'}, scene:'people', scene_how:'user'} : {result:{...previewResult}, walkthrough, finds, ...(body?.steps && stepsAnswer ? stepsAnswer : {})}; },
      state: { files, settings: {}, folderSliders: {} }, store: { get: (key, fallback) => key === 'labels' ? rated : fallback }, nice: String,
      thumbUrl: path => path, baseName: String, loadPhotoPath: noop, go: (screen,params) => { destination = [screen,params?.index].join('/'); onGo?.(); }, toast: text => toasts.push(text), getSchema: () => schema, setBar: noop, backButton: noop, gearButton: noop,
      openSheet: (title, build) => { const body = el('div'); opened = {title, body, closed: false}; build(body, () => { opened.closed = true; }); } },
    './settings.js': { runOptions: () => ({ ...folder, ...(routes['./main.js'].state.exportPreset ? { export: routes['./main.js'].state.exportPreset } : {}) }), openSettings: noop, row: () => el('div') }, './tools.js': { runTool: noop, looksNode: () => el('div') }, './share.js': { exportsDir: noop },
    './project.js': { getPhoto: () => activePhoto, updatePhoto: (_path, patch) => { writes.push(patch); for (const [key, value] of Object.entries(patch)) if (value === undefined) delete activePhoto[key]; else activePhoto[key] = value; }, undoPhoto: path => undo?.(path),
      redoPhoto: noop, canUndo: () => false, canRedo: () => false,
      recordManualSave: noop, folderSettingsChanged: () => files.forEach(f => { if (f.exported) f.dirty = true; }), subscribeProject: fn => { projectEvent = fn; return noop; }, persistProject: async () => saveSucceeded },
    './photo_tools.js': { createPhotoTools: ({ onMode }) => ({ panels: Array.from({length:4}, () => el('details')), mode: 'none', setMode(m) { this.mode = m; onMode(m, m !== 'none'); }, detailButton: () => el('button'),
      checkStepCapacity: noop, acceptPreview: noop, imageReady: noop, sync: noop, outlineRegions: noop, dispose: noop }) },
    './presets.js': { recipesContent: (_body, options) => { recipeTabs.push(options); } },
  };
  const module = new vm.SourceTextModule(fs.readFileSync(path.resolve(__dirname, '../../src/autoedit/web/static/app/photo.js'), 'utf8'), { context });
  for (const name of ['editor_sidebar','editor_manual','scenes','studio']) {
    const part = new vm.SourceTextModule(fs.readFileSync(path.resolve(__dirname,'../../src/autoedit/web/static/app/'+name+'.js'),'utf8'), {context});
    await part.link(() => {}); await part.evaluate();
    routes['./'+name+'.js'] = part.namespace;
  }
  const { rgbBins, historyText, defaultLetters, letterError } = routes['./studio.js'];
  assert.equal(letterError(defaultLetters), '');
  assert.match(letterError({...defaultLetters, zoom:'m'}), /Mark/);
  assert.match(letterError({...defaultLetters, zoom:'b'}), /already assigned/);
  assert.match(letterError({...defaultLetters, zoom:'?' }), /one letter/);
  assert.equal(letterError({...defaultLetters, zoom:'b', add:'z'}), '');
  const [red,green,blue] = rgbBins([1,2,255,255, 0,3,254,255, 44,55,66,0]);
  assert.equal(red[0], 2); assert.equal(green[1], 2); assert.equal(blue[127], 2);
  assert.equal(red.reduce((a,b)=>a+b), 2, 'transparent pixels do not add black');
  assert.equal(historyText({}, {history:[{}],edit_steps:[{on:true}]}), 'Adjustment layers');
  // A region can cover several separate objects, with its centroid in empty space.
  const pin = alpha => {
    const pixels = Uint8ClampedArray.from(alpha.flatMap(a => [0, 0, 0, a]));
    return routes['./scenes.js'].regionPin(pixels, alpha.length, 1);
  };
  assert.equal(pin([0, 0]), null);
  assert.equal(pin([255, 255, 255])[0], .5);
  const split = [255, 255, 0, 0, 0, 255, 255];
  const [x, y] = pin(split);
  assert.equal(split[Math.floor(x * split.length)], 255, 'the pin sits on one of the objects');
  assert.equal(y, .5);
  await module.link(name => new vm.SyntheticModule(Object.keys(routes[name]), function () {
    for (const [key, value] of Object.entries(routes[name])) this.setExport(key, value);
  }, { context }));
  await module.evaluate();
  const screen = module.namespace.screen, root = el('main');
  const find = predicate => nodes.findLast(predicate);
  const button = name => find(n => n.tag === 'button' && (n.children.includes(name) || n['aria-label'] === name));
  const settle = async () => { await new Promise(resolve => setImmediate(resolve)); };
  const flush = async () => { for (const fn of [...timers.values()]) fn(); timers.clear(); await settle(); };
  const inside = node => [node, ...(node.children || []).filter(c => typeof c === 'object').flatMap(inside)];
  const said = () => inside(opened.body).flatMap(n => [n.textContent, ...(n.children || []).filter(c => typeof c === 'string')]).join('|');
  const sheetExport = () => inside(opened.body).find(n => n.tag === 'button' && n.children.includes('Export'));
  // Export… only opens the sheet; the sheet's Export sends.
  const exportNow = async (ready) => {
    const exports = () => requests.filter(([route]) => route === '/run-one').length + (manual?.exported.count || 0), sent = exports();
    await button('Export…').fire('click'); await settle();
    assert.equal(opened.title, 'Export this photo'); assert.equal(exports(), sent, 'opening the sheet sends nothing');
    const sending = sheetExport().fire('click');
    if (ready) {
      await settle();
      assert.equal(opened.closed, false, 'a put-off export keeps the sheet open');
      assert(inside(opened.body).some(n => !n.hidden && String(n.children[0]).startsWith('Fine-tune is still opening')));
      await ready();
    }
    await sending;
    assert.equal(opened.closed, true, 'the sheet closes after the export');
  };
  const ctrlS = async () => {
    opened = null; screen.key({ key: 's', ctrlKey: true, preventDefault() {} }); await settle();
    assert.equal(opened, null, 'Ctrl/Cmd+S exports without the sheet');
  };
  const previews = () => requests.filter(([route]) => route === '/preview').map(([, body]) => body);
  const RAIL = ['AI Edit', 'Regions', 'Light', 'Crop', 'Looks', 'Fine-tune', 'Explain', '☁ Ask\u00a0Gemini'];
  const tabs = () => RAIL.map(button);
  const open = name => button(name)['aria-expanded'] === 'true';
  const manualPanel = () => {
    const native = find(n => n.tag === 'iframe'), opened = [], exported = {answer: {image_out:'/out/hand.jpg'}, count: 0};
    native.contentWindow = {autoeditManual:{open:async (...args) => { opened.push(args); return {manual:activePhoto.manual || null}; }, flush:noop,
      exportPhoto: async () => { exported.count++; await exported.gate; return exported.answer; }}};
    return {native, opened, exported, ready: () => native.fire('manual-ready')};
  };
  activePhoto = {};
  screen.mount(root, { index: 0 });
  const frame = find(n => n.class === 'pv-frame');
  assert.equal(frame.dataset.showing, 'before');
  assert.equal(frame.children[0].src, files[0].path, 'the main view should decode the actual original of a RAW/JPEG pair');
  projectEvent({ type: 'load' });
  await sheet.fire('close'); await flush();
  assert.equal(screen.key({ key: 'm' }), false);
  assert.equal(previews().length, 0, 'opening, restoring or browsing a photo should never request a render');
  assert(tabs().every(Boolean), 'the eight tools');
  assert.deepEqual(find(n => n['aria-label'] === 'Editing tools').children.map(n => n['aria-label'] || n.children.at(-1)),
    [...RAIL.slice(0,4), 'Brush', 'Erase', 'Hand', 'Zoom', ...RAIL.slice(4)]);
  assert(open('AI Edit'));
  assert(button('Compare').disabled && button('New adjustment layer').disabled);
  await button('Focus').fire('click');
  assert.equal(frame.dataset.inspect,'focus');
  assert(screen.key({key:'Escape',preventDefault:noop}));
  assert.equal(frame.dataset.inspect,undefined);
  assert.equal(previews().length,0,'inspecting an original is local');
  assert.equal(find(n => n['aria-label'] === 'View').hidden, true);
  assert.equal(screen.key({ key: 's', ctrlKey: true, preventDefault() {} }), true); await settle();
  assert.equal(toasts.at(-1), 'Run AI Edit or open Fine-tune first.');
  assert.equal(requests.filter(([route]) => route === '/run-one').length, 0);
  screen.unmount(); activePhoto = {sliders:{exposure:0.4}}; requests.length = 0;
  screen.mount(root, { index: 0 });
  assert(previews().length);
  assert.equal(previews()[0].photo_settings.exposure, .4);
  assert.equal(previews()[0].local_only, undefined, 'the guided route follows Settings');
  const latched = find(n => n['aria-label'] === 'View');
  assert.equal(latched.hidden, false);
  assert.deepEqual(latched.children.map(n => n.children[0]), ['Edited', 'Before / after', 'Original']);
  const view = find(n => n.class === 'pv-frame');
  await button('Original').fire('click'); assert.equal(view.dataset.showing, 'before');
  await view.fire('pointerleave'); assert.equal(view.dataset.showing, 'before', 'Original stays until another view is chosen');
  await button('Edited').fire('click'); assert.equal(view.dataset.showing, 'after');
  assert.equal(button('Run AI Edit').hidden, true);
  await settle();
  const beforeMode = [previews().length,writes.length];
  await button('Compare').fire('click');
  assert.equal(view.dataset.inspect,'compare');
  assert.equal(find(n => n.role === 'slider').hidden,false);
  await button('Focus').fire('click');
  assert.equal(view.dataset.inspect,'focus');
  await button('Studio').fire('click');
  assert.equal(view.dataset.inspect,undefined);
  await button('History').fire('click');
  assert.equal(find(n => n.class === 'studio-history').hidden,false);
  await button('Properties').fire('click');
  await settle(); assert.deepEqual([previews().length,writes.length],beforeMode,'view changes do not edit or render');
  await button('Before / after').fire('click');
  const divider = find(n => n.role === 'slider');
  assert.equal(divider.hidden, false);
  const pointer = { pointerId: 1, button: 0, clientY: 30, target: divider };
  const shown = find(n => n.class === 'pv-frame');
  await shown.fire('pointerdown', { ...pointer, clientX: 112 });
  assert.equal(pointerCapture, pointer.pointerId);
  await shown.fire('pointermove', { ...pointer, clientX: 162 });
  assert.equal(divider['aria-valuenow'], '75');
  await shown.fire('pointerup', { ...pointer, clientX: 162 });
  await divider.fire('keydown', { key: 'Home' });
  await divider.fire('keydown', { key: 'ArrowRight' });
  assert.equal(divider['aria-valuenow'], '1');
  assert.equal(find(n => n.children.includes('Full resolution…') || n.textContent === 'Full resolution…').tag, 'button');
  await button('Explain').fire('click');
  screen.unmount(); activePhoto = {};
  // Exercise the Studio sheet through the mounted screen. A layer must be present
  // in the normal preview and export requests, including the target and amount.
  {
    const previousFile = files[1]; files[1] = {...previousFile};
    const opts = [{op:'exposure', name:'Exposure', min:-1, max:1, step:.05}];
    stepsAnswer = {editor:{sliders:opts}, objects:[{name:'sky',label:'Sky',found:true,coverage:.4}]};
    activePhoto = {ai_enabled:true};
    screen.mount(root, {index:1}); await settle(); await flush();
    await button('Explain').fire('click'); await settle();
    assert(button('New adjustment layer').disabled, 'no layer edits while inspecting Explain');
    await button('AI Edit').fire('click'); await settle();
    assert(!button('New adjustment layer').disabled, 'returning from Explain restores the cached edit controls');
    await button('New adjustment layer').fire('click');
    assert.equal(opened.title, 'New adjustment layer');
    const field = id => inside(opened.body).find(n => n.id === 'layer-'+id);
    await button('Add layer').fire('click');
    assert.equal(opened.closed,false,'empty layers cannot be committed');
    field('name').value = 'Sky shade';
    field('target').value = 'sky';
    field('strength').value = .5;
    field('exposure').value = -.4;
    await button('Add layer').fire('click');
    assert.equal(opened.closed,true);
    assert.equal(activePhoto.edit_steps[0].origin,'manual');
    assert.equal(activePhoto.edit_steps[0].regions.sky.exposure,-.4);
    projectEvent({path:files[1].path,type:'change'}); await flush(); await settle();
    assert.equal(previews().at(-1).edit_steps[0].amount,.5);
    await ctrlS();
    assert.equal(requests.filter(([route])=>route==='/run-one').at(-1)[1].edit_steps[0].regions.sky.exposure,-.4);
    await button('Sky shade').fire('click');
    assert.equal(field('target').value,'sky');
    field('strength').value = .8;
    await button('Update layer').fire('click');
    assert.equal(activePhoto.edit_steps[0].amount,.8);
    await button('Sky shade').fire('click');
    await button('Delete layer').fire('click');
    assert.equal(activePhoto.edit_steps,undefined);
    screen.unmount(); stepsAnswer=undefined; activePhoto={}; files[1]=previousFile; requests.length=0;
  }
  // A photo that waits for a look opens on its edit: a review or failed mark, a missing recipe object, the Review queue.
  const shared = routes['./main.js'].state;
  for (const flag of [{ status: 'review' }, { status: 'failed' }, { recipeReview: 'Object not found: coat' }, { queue: true }]) {
    requests.length = 0;
    Object.assign(files[1], { status: flag.status || '', recipeReview: flag.recipeReview || '' }); shared.reviewQueue = !!flag.queue;
    screen.mount(root, { index: 1 });
    assert.equal(previews().length > 0, true, 'a flagged photo should open on its edit: ' + JSON.stringify(flag));
    assert.equal(find(n => n.class === 'pv-frame').dataset.showing, 'after');
    screen.unmount();
  }
  shared.reviewQueue = false; requests.length = 0;
  screen.mount(root, { index: 1 });
  assert.equal(previews().length, 0, 'an unflagged photo still opens on the original');
  screen.unmount();
  Object.assign(files[1], { status: '', recipeReview: '' });
  activePhoto = {}; requests.length = 0;
  screen.mount(root,{index:1,editor:true}); await settle();
  assert.equal(find(n=>n['aria-label']==='Editing tools').tag, 'nav');
  assert(tabs().every(Boolean)); assert(open('AI Edit'), 'a fresh photo arrives on AI Edit');
  assert.equal(find(n => n['aria-label'] === 'Photos in this folder').hidden, false);
  assert(requests.every(([route])=>route==='/local-styles'));
  let manual = manualPanel();
  await button('Fine-tune').fire('click'); await manual.ready();
  assert.equal(manual.native.src, '/editor/panel/');
  assert.equal(manual.opened[0][0],files[1].path);
  assert.equal(manual.opened[0][2],false, 'Fine-tune opens the original without an AI render');
  const space = find(n => n.class === 'pv unified-editor');
  assert.equal(space.dataset.bay, 'open');
  await manual.native.fire('manual-loading'); assert.equal(space.dataset.bay, 'opening');
  await manual.ready(); await settle(); assert.equal(space.dataset.bay, 'open');
  assert(!inside(root).some(n => n.tag === 'li' && n.children[0] === 'AutoEdit'), 'by hand alone: no AutoEdit stage');
  await button('Done, back to AutoEdit').fire('click'); await settle();
  assert.equal(space.dataset.bay, undefined); assert(open('AI Edit'));
  await button('Fine-tune').fire('click'); await settle();
  assert.equal(activePhoto.ai_enabled, undefined, 'a photo taken straight to Fine-tune is developed by hand alone');
  await button('AI Edit').fire('click');
  assert.equal(manual.native.inert,true);
  await button('Run AI Edit').fire('click');
  const preview = previews()[0];
  assert.equal(preview.local_only,undefined); assert.equal(preview.translator,undefined);
  assert.equal(activePhoto.style, undefined, 'the photo keeps following its folder'); assert.equal(activePhoto.ai_enabled,true);
  await button('Fine-tune').fire('click');
  assert(open('Fine-tune')); assert(!open('AI Edit'));
  assert.equal(manual.opened.at(-1)[2],true, 'Fine-tune receives the applied local stage on the same photo');
  assert.equal(manual.native.inert,false);
  await button('Explain').fire('click');
  assert(previews().some(b => b.steps),'Explain loads the per-photo steps directly');
  assert(!requests.some(([route])=>route==='/assist'));
  // F68: the Scene field is there under Simple too, and a scene set by hand goes with every style.
  await button('AI Edit').fire('click');
  const scene = find(n => n.id === 'photo-scene');
  assert.equal(find(n => n.children.includes(scene)).hidden, false);
  assert.deepEqual(scene.options.map(o => o.children[0]),
    ['Detect automatically', 'Sunset', 'Twilight', 'Daylight', 'Overcast or mist', 'Landscape', 'People', 'Other']);
  scene.value = 'people'; await scene.fire('change');
  assert.equal(activePhoto.scene, 'people');
  requests.length = 0;
  await button('Run AI Edit').fire('click');
  for (const fn of [...timers.values()]) fn();
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(requests.find(([route]) => route === '/preview')[1].scene, 'people', 'the preview gets the scene as Edit N photos sends it');
  assert.equal(activePhoto.scene, 'people', 'running under Simple keeps the scene');
  // A changed control is saved on the photo.
  const style = find(n => n.id === 'photo-local-style');
  style.value = 'auto'; await style.fire('change');
  assert.equal(activePhoto.style, 'auto');
  // An export from here says which scene it used, for the tile in the folder.
  requests.length = 0;
  await exportNow();
  assert(requests.some(([route]) => route === '/run-one'), 'rule D: the edit that is showing is saved');
  assert.deepEqual([files[1].sceneUsed, files[1].sceneHow, files[1].autoSimple], ['people', 'user', undefined]);
  // The manual stage's export says the scene of its AI stage. Developed by hand alone it says none, and the file forgets.
  await button('Fine-tune').fire('click');
  manual.exported.answer = {image_out:'/out/hand.jpg', scene:'mist', scene_how:'direct', auto_simple:false};
  requests.length = 0;
  await exportNow();
  assert.equal(manual.exported.count, 1, 'rule D: an open Fine-tune stage exports through LightCraft');
  assert(!requests.some(([route]) => route === '/run-one'));
  assert.deepEqual([files[1].exported, files[1].sceneUsed, files[1].sceneHow, files[1].autoSimple], ['/out/hand.jpg', 'mist', 'direct', false]);
  manual.exported.answer = {image_out:'/out/hand.jpg'};
  await exportNow();
  assert.deepEqual([files[1].sceneUsed, files[1].sceneHow, files[1].autoSimple], [undefined, undefined, undefined]);
  screen.unmount();
  // A photo of the automatic sheet's run opens as that run edited it; one with values of its own keeps them.
  const ran = {style:'auto', ai_enabled:true, intensity:.8, base:{auto_shoot:{intensity:.8}}};
  activePhoto = {}; writes.length = 0; files[1].dirty = false; files[1].opensAs = ran;
  screen.mount(root,{index:1}); await settle();
  assert.equal(JSON.stringify(writes[0]), JSON.stringify(ran)); assert.equal(activePhoto.style, 'auto');
  assert.equal(files[1].dirty, false, 'opening marks nothing changed'); assert.equal(files[1].opensAs, undefined);
  screen.unmount();
  activePhoto = {sliders:{exposure:.2}}; writes.length = 0; files[1].opensAs = ran;
  screen.mount(root,{index:1}); await settle();
  assert.equal(toasts.at(-1), 'Opened this photo with its saved edits.');
  assert.equal(activePhoto.style, undefined); assert(!writes.some(w => w.base));
  screen.unmount();
  // A photo with Fine-tune work arrives on Fine-tune.
  for (const editor of [false, true]) {
    activePhoto = {manual:{sha256:'abc'}}; requests.length = 0;
    screen.mount(root,{index:1,editor}); await settle();
    assert(open('Fine-tune'));
    // A saved Fine-tune stage exports through LightCraft from any tool.
    manual = manualPanel();
    await button('AI Edit').fire('click');
    await exportNow(manual.ready);
    assert(open('Fine-tune')); assert.equal(manual.exported.count, 1);
    // A Fine-tune export that writes nothing, at once or put off, says so and keeps the sheet.
    for (const event of ['manual-ready', 'manual-attention']) {
      await manual.native.fire('manual-loading');
      manual.exported.answer = undefined; toasts.length = 0;
      await button('Export…').fire('click'); await settle();
      const sending = sheetExport().fire('click'); await settle();
      await manual.native.fire(event); await sending;
      assert.equal(opened.closed, false, event); assert.match(toasts.at(-1), /^Not exported/);
    }
    assert(!requests.some(([route]) => route === '/run-one'));
    screen.unmount();
  }
  // Rule B on both routes: Run AI Edit follows the folder's style, and looking at an exported photo does not change it.
  for (const editor of [false, true]) {
    folder.style = 'auto'; activePhoto = {}; requests.length = 0; delete files[1].exported;
    screen.mount(root,{index:1,editor}); await settle();
    assert(tabs().every(Boolean)); assert(open('AI Edit'));
    await button('Export…').fire('click');
    assert(said().includes('Nothing to export yet. Run AI Edit or open Fine-tune first.'));
    assert(!inside(opened.body).some(n => n.tag === 'button'), 'nothing to export: no button');
    assert.equal(requests.filter(([route]) => route === '/run-one').length, 0);
    await button('Run AI Edit').fire('click'); await flush();
    assert.equal(previews()[0].style, 'auto'); assert.equal(activePhoto.style, undefined);
    assert.equal(activePhoto.ai_enabled, true);
    // The plain view returns only when the undo took the edit away.
    destination = ''; projectEvent({ type: 'undo', path: files[1].path });
    assert.equal(destination, '', "undoing another change leaves the edit on screen");
    const control = find(n => n.id === 'photo-local-style');
    control.value = 'standard'; await control.fire('change');
    assert.equal(activePhoto.style, 'standard', 'a changed control is saved');
    requests.length = 0;
    await exportNow();
    const sent = requests.find(([route]) => route === '/run-one')[1];
    await button('Export…').fire('click');
    assert(said().includes('Export is current')); assert(said().includes("AutoEdit's edit with your changes"));
    const as = inside(opened.body).find(n => n.id === 'photo-export-as');
    for (const [preset, line] of [['web', 'Changed since the last export'], ['', 'Export is current']]) {
      as.value = preset; await as.fire('change');
      assert(said().includes(line), 'Export as ' + (preset || 'default'));
    }
    requests.length = 0;
    await ctrlS();
    assert.deepEqual(requests.find(([route]) => route === '/run-one')[1], sent, 'both send the same request');
    files[1].dirty = true; await button('Export…').fire('click');
    assert(said().includes('Changed since the last export'));
    delete activePhoto.ai_enabled; projectEvent({ type: 'undo', path: files[1].path });
    assert.equal(destination, 'photo/1');
    screen.unmount();
    files[1].exported = '/out/next.jpg'; activePhoto = {}; writes.length = 0;
    screen.mount(root,{index:1,editor}); await settle();
    await button('Run AI Edit').fire('click'); await flush();
    assert.deepEqual(activePhoto, {}, 'an exported photo is not marked changed');
    // Rule C: Fine-tune entered from the showing edit starts from that edit.
    manual = manualPanel();
    await button('Fine-tune').fire('click'); await manual.ready(); await settle();
    assert.equal(activePhoto.ai_enabled, true); assert.equal(manual.opened[0][2], true);
    screen.unmount();
  }
  delete files[1].exported; folder.style = undefined;
  // Rule C's line: hidden under the default settings, shown for cloud refine or a sentence a model read.
  const line = () => find(n => n.tag === 'p' && String(n.children[0]).startsWith('Fine-tune and its export start'));
  for (const [editor, settings, result, hidden] of [
    [false, {}, {}, true], [true, {}, {}, true],
    [false, {decider:'llm', allow_cloud:true}, {}, false],
    [true, {decider:'llm', allow_cloud:true}, {}, false],
    [false, {}, {adjustments:[{via:'local', source:'x'}]}, false],
  ]) {
    delete folder.decider; delete folder.allow_cloud; Object.assign(folder, settings);
    previewResult = result; activePhoto = {};
    screen.mount(root,{index:1,editor}); await settle();
    await button('Run AI Edit').fire('click'); await flush();
    assert.equal(line().hidden, hidden, JSON.stringify([editor, settings, result]));
    screen.unmount();
  }
  delete folder.decider; delete folder.allow_cloud; previewResult = {};
  // Style shows the style the preview runs under: the photo's own, else the folder's.
  folder.style = 'auto'; activePhoto = {};
  screen.mount(root,{index:1,editor:true}); await settle();
  assert.equal(find(n => n.id === 'photo-local-style').value, 'auto');
  screen.unmount();
  activePhoto = {style:'standard'};
  screen.mount(root,{index:1,editor:true});
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(find(n => n.id === 'photo-local-style').value, 'standard', "the photo's own style wins");
  screen.unmount();
  folder.style = 'dramatic'; activePhoto = {};   // a folder style the list does not offer: Simple, as before
  screen.mount(root,{index:1,editor:true});
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(find(n => n.id === 'photo-local-style').value, 'standard');
  screen.unmount();
  // F70: a Style saved from your own edits stands in the list and takes Auto's strength, 150 % at most.
  // The scene note reads as sentences. Auto's reason is a fragment, and a scene set by hand ran into the next
  // sentence: "scene chosen by the user Mine has no goal of its own for twilight."
  previewResult = {scene:'landscape', audit:{auto:{scene:'twilight', reason:'scene chosen by the user',
    note:'Mine has no goal of its own for twilight.', fallback:'Auto is not ready for twilight. Used Simple.'}}};
  folder.style = 'mine'; activePhoto = {intensity:1.8}; requests.length = 0;
  screen.mount(root,{index:1,editor:true});
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(find(n => n.id === 'photo-local-style').value, 'mine');
  assert.equal(String(find(n => n.id === 'strength').max), '1.5');
  await button('AI Edit').fire('click');
  await button('Run AI Edit').fire('click');
  for (const fn of [...timers.values()]) fn();
  await new Promise(resolve => setImmediate(resolve));
  const mine = requests.find(([route]) => route === '/preview')[1];
  assert.equal(mine.style, 'mine'); assert.equal(mine.intensity, 1.5);
  assert.equal(activePhoto.style, undefined, 'the saved Style stays the folder\'s');
  assert.equal(find(n => n.children.includes(find(n => n.id === 'photo-scene'))).lastChild.textContent,
    'Scene chosen by the user. Mine has no goal of its own for twilight. Auto is not ready for twilight. Used Simple.');
  screen.unmount();
  previewResult = {}; folder.style = undefined;
  // Undo of the first Run AI Edit remounts the screen from inside the project listener.
  activePhoto = {}; delete files[1].exported; toasts.length = 0;
  screen.mount(root, { index: 1 });
  await button('Run AI Edit').fire('click');
  undo = path => { delete activePhoto.ai_enabled; projectEvent({ type: 'undo', path }); return true; };
  onGo = () => { screen.unmount(); screen.mount(root, { index: 1 }); };
  await button('Undo').fire('click'); await settle();
  assert.deepEqual(toasts, []);
  undo = onGo = undefined; screen.unmount();
  // Run AI Edit writes no style while the list is missing, failed, or older than the folder's setting.
  for (const [fail, wait, later] of [[false, false], [true, true], [false, true, 'auto']]) {
    for (const own of [{style:'mine'}, {}]) {   // neither is edit data, so Run shows on arrival
      stylesFail = fail; folder.style = later ? undefined : 'auto'; activePhoto = {...own};
      screen.mount(root, { index: 1 });
      if (wait) await settle();
      if (later) folder.style = later;
      await button('Run AI Edit').fire('click');
      assert.equal(activePhoto.style, own.style, JSON.stringify([fail, wait, later, own]));
      screen.unmount();
    }
  }
  stylesFail = false; folder.style = undefined;
  // A photo's scene survives a Run before the style list answers.
  activePhoto = {scene:'people'};
  screen.mount(root, { index: 1 });
  await button('Run AI Edit').fire('click');
  assert.equal(activePhoto.scene, 'people');
  screen.unmount();
  // With cloud refine on, arriving sends nothing; the click renders. Fine-tune still gets the photo's sentences.
  Object.assign(folder, {decider:'llm', allow_cloud:true});
  activePhoto = {entries:['warmer']}; requests.length = 0;
  screen.mount(root, { index: 1 }); await flush();
  assert.equal(previews().length, 0);
  assert.equal(button('Run AI Edit').hidden, false);
  manual = manualPanel();
  await button('Fine-tune').fire('click'); await manual.ready(); await settle();
  assert.equal(manual.opened[0][1].photo_edit, 'warmer');
  await button('AI Edit').fire('click');
  assert.equal(previews().length, 0);
  await button('Run AI Edit').fire('click'); await flush();
  assert.equal(previews().length, 1);
  screen.unmount(); delete folder.decider; delete folder.allow_cloud;
  // F78 ticket 16: both links follow Settings; only Run AI Edit starts a cloud edit, and a local photo stays local.
  // Link the real router to the Photo module above. Its API and runOptions still use our
  // recorded requests and settings. Return to Projects between links so no old mount can pass.
  const bar = el('header');
  doc.createElement = el;
  doc.querySelector = selector => ({ '#view': root, '#bar': bar, '#sheet': sheet })[selector];
  context.location.hash = '#/start';
  context.history = { replaceState: (_state, _title, hash) => { context.location.hash = hash; } };
  const pickers = [];
  const shell = {
    './studio.js': routes['./studio.js'],
    './folder.js': { openFolderDialog: () => pickers.push('folder'), openPhotoDialog: () => pickers.push('photo'),
      loadFolderPath: noop, loadPhotoPath: noop, dropped: noop,
      folder: { mount: noop }, noteSummary: noop, pendingReceipt: noop, followReceipt: noop },
    './modes.js': { home: { mount: noop } },
    './settings.js': { openSettings: noop, applySurround: noop, applyHelp: noop },
    './project.js': { rememberPhoto: noop }, './share.js': { openShare: noop },
  };
  const router = new vm.SourceTextModule(fs.readFileSync(path.resolve(__dirname, '../../src/autoedit/web/static/app/main.js'), 'utf8'), { context });
  await router.link(name => name === './photo.js' ? module : new vm.SyntheticModule(Object.keys(shell[name]), function () {
    for (const [key, value] of Object.entries(shell[name])) this.setExport(key, value);
  }, { context }));
  await router.evaluate();
  Object.assign(router.namespace.state, { dir: '/photos', files, settings: folder });
  const navigate = async hash => {
    context.location.hash = hash;
    await context.window.fire('hashchange'); await settle(); await flush();
  };
  const cloudy = b => b.decider === 'llm' || b.allow_cloud === true;
  const press = (key, props = {}) => doc.fire('keydown', { key, ...props });
  await press('o', { ctrlKey: true });
  router.namespace.state.photoKeys = true;
  await press('o', { metaKey: true });
  await press('O', { metaKey: true, shiftKey: true });
  sheet.open = true; await press('o', { ctrlKey: true }); sheet.open = false;
  await press('o', { ctrlKey: true, isComposing: true });
  assert.deepEqual(pickers, ['folder', 'photo', 'folder']);
  router.namespace.state.photoKeys = false;
  for (const hash of ['#/edit/1', '#/photo/1']) {
    const arrive = async (settings, own) => {
      delete folder.decider; delete folder.allow_cloud; Object.assign(folder, settings);
      activePhoto = own; requests.length = 0;
      assert.equal(root.children.length, 0);
      await navigate(hash);
      assert.equal(context.location.hash, '#/photo/1', hash);
      const frame = inside(root).find(n => n.class === 'pv-frame');
      assert.equal(frame?.children[0].src, files[1].path, hash + ' mounts the requested photo');
    };
    await arrive({}, {ai_enabled:true});
    assert(previews().length && !previews().some(cloudy), 'default settings stay local');
    await navigate('#/start');
    await arrive({decider:'llm', allow_cloud:true}, {ai_enabled:true, local_only:true});
    assert(previews().length && previews().every(b => b.decider === 'rules' && b.allow_cloud === false));
    await navigate('#/start');
    await arrive({decider:'llm', allow_cloud:true}, {ai_enabled:true,edit_steps:[
      {id:'layer-1',origin:'manual',label:'Saved offset',on:true,amount:.5,global:{exposure:.2},regions:{}}]});
    assert(find(n => n['aria-label'] === 'Enable Saved offset').disabled, 'a saved layer waits for the edit tools');
    assert(button('Saved offset').disabled, 'a saved layer cannot open an editor before a preview');
    shared.photoKeys = true;
    for (const key of ['b', 'c', 'e', 'w', 'q']) await press(key);
    await press('s', { metaKey: true }); await settle();
    assert.equal(toasts.at(-1), 'Project saved.');
    saveSucceeded = false;
    await press('s', { ctrlKey: true }); await settle();
    assert.match(toasts.at(-1), /could not be saved/);
    saveSucceeded = true;
    assert(!requests.some(([r]) => r === '/run-one'), 'saving the project never exports');
    await press('S', { ctrlKey: true, shiftKey: true });
    assert.equal(opened.title, 'Export this photo');
    assert(!requests.some(([r]) => r === '/run-one'));
    shared.photoKeys = false;
    for (const name of ['Regions', 'Explain', '☁ Ask\u00a0Gemini', 'Looks']) { await button(name).fire('click'); await flush(); }
    assert.equal(requests.filter(([r]) => r === '/preview' || r === '/variants').length, 0, 'no tool starts a cloud edit');
    await button('AI Edit').fire('click'); await button('Run AI Edit').fire('click'); await flush();
    assert.equal(previews().length, 1);
    assert(previews()[0].decider === 'llm' && previews()[0].allow_cloud === true);
    await button('Masks').fire('click'); await flush();
    assert.equal(previews().length, 1, 'masks come with the edit');
    await button('Masks').fire('click');
    shared.photoKeys = true;
    const canvas = inside(root).find(n => n.class === 'pv-frame');
    await press('z', { target: { matches: () => true, tagName: 'INPUT' } });
    await press('z', { target: { isContentEditable: true } });
    await press('z', { isComposing: true });
    sheet.open = true; await press('z'); sheet.open = false;
    assert.equal(button('100%')['aria-pressed'], 'false');
    const viewport = inside(root).find(n => n.class === 'pv-canvas'), after = canvas.children[1];
    Object.assign(viewport, { clientWidth: 1000, clientHeight: 600, scrollLeft: 0, scrollTop: 0 });
    Object.defineProperties(viewport, {
      scrollWidth: { get: () => Math.max(1000, parseInt(canvas.style.width) || 0) },
      scrollHeight: { get: () => Math.max(600, parseInt(canvas.style.height) || 0) },
    });
    const load = async width => {
      Object.assign(after, { naturalWidth: width, naturalHeight: width / 2 });
      await after.fire('load');
    };
    await load(640);
    await press('1', { ctrlKey: true }); await press('1', { ctrlKey: true });
    assert.equal(button('100%')['aria-pressed'], 'true');
    await load(2560);
    assert.equal(viewport.scrollLeft, 780, '100% stays centred when the quick preview sharpens');
    assert.equal(viewport.scrollTop, 340);
    viewport.scrollLeft = 500;
    await load(640); await load(2560);
    assert.equal(viewport.scrollLeft, 500, 'a small interim preview preserves where the user panned');
    await press('+',{ctrlKey:true,shiftKey:true});
    assert.equal(canvas.style.width,'3840px');
    assert.equal(viewport.scrollLeft,1000,'zoom around the same point of the source');
    await press('-', {metaKey:true, target:{matches:()=>true,tagName:'INPUT',type:'text'}});
    assert.equal(canvas.style.width,'3840px','typing does not zoom the image');
    await press('h');assert.equal(canvas.style.width,'3840px','the Hand keeps the current magnification');
    await press('-', {metaKey:true});
    assert.equal(canvas.style.width,'2560px');
    assert.equal(viewport.scrollLeft,500);
    await press('0', { metaKey: true });
    assert.equal(button('100%')['aria-pressed'], 'false');
    await press('h'); assert.equal(button('100%')['aria-pressed'], 'true');
    await press('z'); assert.equal(button('100%')['aria-pressed'], 'false');
    await press('\\'); assert.equal(canvas.dataset.showing, 'before');
    await press('\\'); assert.equal(canvas.dataset.showing, 'after');
    await press('q'); assert.equal(button('Masks')['aria-pressed'], 'true');
    await press('q', { repeat: true }); assert.equal(button('Masks')['aria-pressed'], 'true');
    shared.photoLetters = {...defaultLetters, crop:'r'};
    await sheet.fire('close'); await settle();
    assert.equal(button('Crop')['aria-keyshortcuts'], 'R');
    await press('c'); assert(!open('Crop'));
    await press('r'); assert(open('Crop'));
    shared.photoLetters = defaultLetters;
    await press('c'); assert(open('Crop'));
    await press('w'); assert(open('Regions'));
    shared.photoKeys = false;
    await navigate('#/start');
  }
  // Consent is the pair: LLM without "Allow cloud refine" says rules, so the server's own switch cannot send.
  delete folder.allow_cloud; folder.decider = 'llm'; activePhoto = {ai_enabled:true}; requests.length = 0;
  screen.mount(root, { index: 1 }); await settle(); await flush();
  assert(previews().length && previews().every(b => b.decider === 'rules' && b.allow_cloud === false));
  screen.unmount();
  // A change of view is not a cloud render: none with no crop, and one per framing with a crop.
  Object.assign(folder, {decider:'llm', allow_cloud:true});
  for (const [geometry, calls] of [[undefined, 1], [{crop:[0, 0, .5, .5]}, 2]]) {
    activePhoto = {}; previewResult = {geometry}; requests.length = 0;
    screen.mount(root, { index: 1 }); await settle();
    await button('Run AI Edit').fire('click'); await flush();
    for (let i = 0; i < 3; i++) for (const key of ['m', 'Escape']) { screen.key({ key, target: {} }); await flush(); await flush(); }
    assert.equal(previews().length, calls, 'framing ' + JSON.stringify(geometry));
    screen.unmount();
    // Pressed while the render is still out: it is waited for, not thrown away.
    activePhoto = {}; requests.length = 0;
    screen.mount(root, { index: 1 }); await settle();
    const first = button('Run AI Edit').fire('click');
    screen.key({ key: 'm', target: {} });
    for (const fn of [...timers.values()]) fn(); timers.clear();
    assert.equal(previews().length, 1);
    await first; await settle(); await flush(); await flush();
    assert.equal(previews().length, calls);
    screen.unmount();
  }
  previewResult = {};
  // Turned on in Settings while the photo is open: closing Settings sends nothing until Run AI Edit.
  delete folder.decider; delete folder.allow_cloud; activePhoto = {};
  screen.mount(root, { index: 1 }); await settle();
  await button('Run AI Edit').fire('click'); await flush();
  Object.assign(folder, {decider:'llm', allow_cloud:true}); requests.length = 0;
  await sheet.fire('close'); await flush();
  await button('Explain').fire('click'); await flush();
  await button('AI Edit').fire('click'); await flush();
  assert.equal(previews().length, 0);
  assert.equal(button('Run AI Edit').hidden, false);
  await button('Run AI Edit').fire('click'); await flush();
  assert.equal(previews().length, 1); assert.equal(previews()[0].decider, 'llm');
  assert.equal(button('Run AI Edit').hidden, true);
  screen.unmount();
  delete folder.decider; delete folder.allow_cloud;
  // Until Run AI Edit has run since cloud refine was turned on, Export runs on this computer, like the preview.
  const runOne = () => requests.filter(([route]) => route === '/run-one').at(-1)[1];
  activePhoto = {}; screen.mount(root, { index: 1 }); await settle();
  await button('Run AI Edit').fire('click'); await flush();
  Object.assign(folder, {decider:'llm', allow_cloud:true});
  await sheet.fire('close'); await flush();
  await exportNow();
  assert.deepEqual([runOne().decider, runOne().allow_cloud], ['rules', false], 'no thumbnail goes to the cloud before Run AI Edit');
  assert.equal(files[1].dirty, true, 'a file made on this computer is not current for the cloud decision');
  await button('Run AI Edit').fire('click'); await flush();
  await exportNow();
  assert.deepEqual([runOne().decider, runOne().allow_cloud], ['llm', true], 'after Run AI Edit it is the cloud decision');
  assert.equal(files[1].dirty, false, 'and that file is current');
  screen.unmount(); delete folder.decider; delete folder.allow_cloud;
  // Cloud refine off then on again, closing Settings each time, on a photo that is not yet edited: the Run AI Edit
  // clicked in between does not carry over to the cloud.
  Object.assign(folder, {decider:'llm', allow_cloud:true});
  activePhoto = {}; requests.length = 0; screen.mount(root, { index: 1 }); await settle();
  delete folder.decider; delete folder.allow_cloud;
  await sheet.fire('close'); await flush();
  await button('Run AI Edit').fire('click'); await flush();
  assert(previews().length && !previews().some(cloudy), 'the preview is local with cloud refine off');
  Object.assign(folder, {decider:'llm', allow_cloud:true}); requests.length = 0;
  await sheet.fire('close'); await flush();
  assert.equal(previews().length, 0, 'turning it on again sends nothing');
  assert.equal(button('Run AI Edit').hidden, false, 'it waits for a new Run AI Edit');
  await exportNow();
  assert.deepEqual([runOne().decider, runOne().allow_cloud], ['rules', false], 'and Export stays on this computer');
  screen.unmount(); delete folder.decider; delete folder.allow_cloud;
  Object.assign(files[1], { exported: undefined, dirty: undefined, exportedState: undefined });
  // Export as: every exported photo is judged again from its own saved state, and an export that rendered under
  // another choice is not current for the new one.
  schema = Promise.resolve({ settings: [{ key: 'export', choices: ['web', 'print'] }] });
  const asSelect = () => inside(opened.body).find(n => n.id === 'photo-export-as');
  const choosePreset = async value => { asSelect().value = value; await asSelect().fire('change'); };
  activePhoto = {}; screen.mount(root, { index: 1 }); await settle();
  await button('Run AI Edit').fire('click'); await flush();
  await exportNow();
  const kept = JSON.parse(files[1].exportedState);
  files[0].exported = '/out/first.jpg'; files[0].dirty = false;
  files[0].exportedState = JSON.stringify({ ...kept, photo: { sliders: { exposure: 0.9 } } });   // edited after its export
  await button('Export…').fire('click'); await settle();
  const artAction = () => inside(opened.body).find(n => n.tag === 'button' && /open artwork/i.test(n.textContent));
  assert.equal(artAction().textContent, 'Open Artwork');
  await choosePreset('web');
  assert.equal(artAction().textContent, 'Export and open Artwork');
  assert.deepEqual([files[0].dirty, files[1].dirty], [true, true], 'a new choice makes every export out of date');
  await choosePreset('');
  assert.deepEqual([files[0].dirty, files[1].dirty], [true, false], 'chosen back: each photo is current again, unless edited since');
  opened.closed = true;
  // A Fine-tune export that renders while Export as changes is recorded with what it was sent with.
  manual = manualPanel(); let release; manual.exported.gate = new Promise(resolve => { release = resolve; });
  await button('Fine-tune').fire('click'); await manual.ready(); await settle();
  await button('Export…').fire('click'); await settle();
  const rendering = sheetExport().fire('click'); await settle();
  assert.equal(manual.exported.count, 1);
  routes['./main.js'].state.exportPreset = 'print'; files.forEach(f => { if (f.exported) f.dirty = true; });
  release(); await rendering;
  assert.equal(files[1].dirty, true, 'the file written for the old choice is not current for the new one');
  assert.equal(files[1].exportedState.includes('"export":"print"'), false);
  // Repeat through the new combined action. A stale file must never become the artwork base.
  manual.exported.gate = new Promise(resolve => { release = resolve; });
  await button('Export…').fire('click'); await settle();
  const opening = artAction().fire('click'); await settle();
  assert.equal(manual.exported.count, 2);
  await choosePreset('web');
  release(); await opening;
  assert.equal(opened.closed,false);
  assert(files[1].dirty);
  assert.equal(artAction().textContent,'Export and open Artwork');
  assert.equal(requests.filter(([route]) => route.startsWith('/artwork/')).length,0);

  screen.unmount(); delete routes['./main.js'].state.exportPreset;
  Object.assign(files[0], { exported: undefined, dirty: undefined, exportedState: undefined });
  Object.assign(files[1], { exported: undefined, dirty: undefined, exportedState: undefined }); schema = pending;
  // A RAW whose source preview failed asks again the next time; a failed photo says so in the filmstrip.
  files[1].status = 'failed'; files[0].isRaw = true; activePhoto = {}; requests.length = 0;
  const decodes = () => requests.filter(([route]) => route === '/editor/source-preview').length;
  screen.mount(root, { index: 0 }); await settle();
  assert.equal(decodes(), 1);
  assert(button('Open next.jpg, failed'), 'the failed photo is named in the strip');
  await sheet.fire('close'); await settle();
  assert.equal(decodes(), 2, 'the failed request is made again');
  screen.unmount(); delete files[1].status; delete files[0].isRaw;
  // A recipe applied from Looks on a photo not yet edited starts its local preview.
  activePhoto = {}; requests.length = 0; recipeTabs.length = 0;
  screen.mount(root, { index: 1 }); await settle();
  await button('Looks').fire('click'); await settle();
  await find(n => n.id === 'looks-tab-recipes').fire('click'); await settle();
  assert.equal(previews().length, 0);
  recipeTabs.at(-1).repaint(); await flush();
  assert(previews().length > 0, 'the preview shows the recipe');
  screen.unmount();
  // F78 ticket 08: one Explain on both routes, the strip's data from the sharp pass, practice, free try and ratings.
  stepsAnswer = { editor: { sliders: [{op:'exposure', name:'Exposure', min:-1, max:1, step:0.05}] }, steps: [
    {kind:'tools', title:'Exposure', moved:4.21, tools:[{op:'exposure', value:0.3}]},
    {kind:'grain', title:'Grain', moved:null, tools:[], notes:['lut: applied', 'oversaturation gate: pulled back']}] };
  rated = true;
  const forms = [];
  const text = n => inside(n).flatMap(x => x.children.filter(c => typeof c === 'string')).join('|');
  for (const editor of [false, true]) {
    activePhoto = {ai_enabled:true, entries:['warmer'], sliders:{exposure:0.4, contrast:0}}; requests.length = 0;
    screen.mount(root, { index: 1, editor }); await settle(); await settle();
    const passes = previews();
    assert.equal(JSON.stringify(passes.map(b => [b.preview_edge, b.steps])), '[[640,null],[2560,{"px":256}]]');
    const strip = find(n => n['aria-label'] === 'Edit strip');
    const bar = button('Exposure: moved 4.2 levels of 255, medium');
    assert.equal(bar.dataset.size, 'medium');
    assert(button('Grain: not measured'));
    assert(text(strip).includes('AutoEdit · 2 steps') && text(strip).includes('Yours · 2') && text(strip).includes('Not exported yet'), text(strip));
    await bar.fire('click'); await settle(); await settle();
    assert(open('Explain'));
    const panel = find(n => n.id === 'editor-panel-learn');
    assert(text(panel).includes('Held back: nothing.'));
    assert(text(panel).includes('Moved 4.2 levels of 255 on average'));
    assert(text(panel).includes('Light · Exposure +0.40 EV'));
    forms.push(inside(panel).filter(n => ['h2', 'h3', 'button'].includes(n.tag)).map(n => n.textContent || text(n)));
    await button('Good').fire('click'); await button('Too dark').fire('click'); await button('Good').fire('click');
    assert.deepEqual(JSON.parse(JSON.stringify(requests.findLast(([r]) => r === '/review/labels')[1].labels[0].tags)), ['too_dark']);
    requests.length = 0;
    await button('Try this step yourself').fire('click'); await settle();
    const practice = previews().at(-1);
    assert.equal(practice.decider, undefined);
    assert.equal(practice.try, undefined); assert.equal(practice.steps, undefined);
    assert.equal(practice.photo_settings.exposure, .4, 'practice starts from the current edit');
    await button('Discard practice').fire('click'); await settle();
    const heading = () => assert(focused.tag === 'h2' && focused.tabIndex === -1 && text(focused) === 'AutoEdit', 'focus returns to Explain');
    heading();
    for (const exit of ['Apply practice edit', '← Back']) {
      await button('Try this step yourself').fire('click'); await settle();
      focused = null; await button(exit).fire('click'); await settle(); heading();
    }
    await button('Grain: not measured').fire('click'); await settle();
    assert(text(panel).includes('Held back:|oversaturation gate: pulled back|Also:|lut: applied'), text(panel));
    requests.length = 0;
    await button('Try it yourself').fire('click'); await settle();
    assert.deepEqual(JSON.parse(JSON.stringify(previews().at(-1).try)), {sliders:{}, compare:false});
    Object.assign(folder, {decider:'llm', allow_cloud:true}); requests.length = 0;
    await button('Discard practice')?.fire('click'); await button('Try this step yourself').fire('click'); await settle();
    const tries = previews().filter(b => !b.steps);
    assert(tries.length && tries.every(b => b.decider === 'rules' && b.allow_cloud === false), 'practice stays local');
    delete folder.decider; delete folder.allow_cloud;
    screen.unmount();
  }
  assert.deepEqual(forms[0], forms[1], 'both routes show the same Explain');
  stepsAnswer = undefined; rated = false;
  // F78 ticket 06: a typed sentence shows what it became; Light lists what the answer set.
  activePhoto = {entries:['brighten the sky', 'darken the water']};
  const change = (source, found, extra) => ({target:source.split(' ').at(-1), sources:[source], mask:{found, line: found ? 'The sky.' : 'No water was found in this photo.'}, ...extra});
  previewResult = {global_settings:{exposure:0.5, curve:0, hsl_blue_sat:0.03, temp:-0.001, grain:20, lut:100}, adjustments:[], audit:{neutral:{}}};
  folder.grain = 20;
  walkthrough = [change('brighten the sky', true, {tools:[{op:'exposure', name:'Exposure', asked:0.15, applied:[{part:'sky', value:0.15}]}]}),
    change('darken the water', false)];
  screen.mount(root, { index: 1 }); await settle(); await flush();
  const chip = name => text(find(n => n.class === 'pchip' && text(n).startsWith(name)));
  assert(chip('brighten the sky').includes('Exposure asked +0.15 EV: sky +0.15 EV'));
  assert(chip('darken the water').includes('not found · not applied'));
  assert(!chip('brighten the sky').includes('not applied'));
  assert.equal(text(find(n => n.class === 'editor-set num')),
    'Exposure +0.50 EV|Blue saturation +0.03|Temperature -<0.01 · yours|Grain +20 · yours|LUT +100 · yours');
  delete folder.grain;
  assert.equal(find(n => n.htmlFor === 'strength').textContent, 'Look strength');
  assert(inside(find(n => n.id === 'editor-panel-ai')).some(n => n.id === 'look'), 'Look is in AI Edit');
  screen.unmount();
  // Without SAM 3 a name outside the finder's few areas was not looked for, which is not "not found" (F151).
  activePhoto = {entries:['warm the car', 'darken the water']}; finds = ['sky', 'water'];
  previewResult = {scene:'landscape', audit:{run_config:{backend:'stub'}}};
  walkthrough = [['car', 'warm the car'], ['water', 'darken the water']].map(([target, source]) => ({target, label:'the ' + target, sources:[source],
    mask:{found:false, kind:'named', line:'No ' + target + ' was found in this photo.'}}));
  walkthrough.push({target:'sky', label:'the sky', sources:['dim the sky'], mask:{found:false, kind:'named', small:true, line:'The sky is too small in this photo.'}});
  activePhoto.entries.push('dim the sky');
  screen.mount(root, { index: 1 }); await settle(); await flush();
  const status = () => text(find(n => n.role === 'status' && n.class === 'pv-status'));
  assert.match(status(), /landscape · rough regions/); assert.match(status(), /not looked for: car$/);
  assert(chip('warm the car').includes('not looked for · not applied') && !chip('warm the car').includes('No car was found'));
  assert(chip('warm the car').includes('finds only rough areas: sky and water.') && chip('warm the car').includes('Set up object selection'));
  assert(chip('darken the water').includes('not found · not applied') && !chip('darken the water').includes('Set up'));
  assert(chip('dim the sky').includes('too small · not applied'));
  const offer = () => inside(find(n => n.class === 'pv-line')).find(n => n.tag === 'button' && text(n) === 'Set up object selection');
  assert.equal(offer().hidden, false);
  // SAM 3 arrives while the photo is open: the same request is asked again, and its answer replaces the words.
  requests.length = 0; finds = null; walkthrough = []; previewResult = {scene:'landscape', audit:{run_config:{backend:'sam3'}}};
  await doc.fire('regionfinder'); await settle(); await flush();
  assert(previews().length > 0, 'the preview is asked again');
  assert.match(status(), /landscape · regions by SAM 3/); assert.equal(offer().hidden, true);
  // A billed preview is never sent again by itself.
  Object.assign(folder, {decider:'llm', allow_cloud:true}); requests.length = 0;
  await button('Run AI Edit').fire('click'); await settle(); await flush();
  assert(previews().some(b => b.allow_cloud), 'Run AI Edit sends'); requests.length = 0;
  await doc.fire('regionfinder'); await settle();
  assert.equal(previews().length, 0);
  delete folder.decider; delete folder.allow_cloud;
  screen.unmount(); walkthrough = finds = undefined; previewResult = {};
  // Narrow, the Tab order is the visual order.
  const order = () => find(n => n.class === 'pv unified-editor').children.map(n => n.class);
  const wide = ['editor-rail', 'editor-compare', 'pv-stage', 'side editor-sidebar', 'pv-under', 'editor-edits', 'editor-filmstrip'];
  const small = ['editor-compare', 'pv-stage', 'pv-under', 'editor-edits', 'editor-filmstrip', 'side editor-sidebar', 'editor-rail'];
  narrow.matches = true;
  screen.mount(root, { index: 1 });
  assert.deepEqual(order(), small);
  await button('Panels').fire('click');
  assert.equal(button('Panels')['aria-expanded'],'true');
  await button('Close properties').fire('click');
  assert.equal(button('Panels')['aria-expanded'],'false');assert.equal(focused,button('Panels'));
  narrow.matches = false; narrowChange(); assert.deepEqual(order(), wide);
  screen.unmount(); assert.equal(narrowChange, null);
  // Looks: three tabs built when first shown, the gallery, the folder look and the second strength slider.
  Object.assign(folder, { style: 'standard' }); activePhoto = { sliders: { exposure: 0.4 } }; requests.length = 0; recipeTabs.length = 0;
  schema = Promise.resolve({ settings: [{ key: 'look', choices: ['warm'] }] });
  context.Option = function (text, value) { return el('option', { value }, text); };
  screen.mount(root, { index: 0 }); await settle();
  const looks = () => requests.filter(([route]) => route === '/variants').map(([, body]) => body);
  assert.equal(looks().length, 0, 'nothing renders before the tool is shown');
  const lookSelect = find(n => n.tag === 'select' && n.id === 'look');
  lookSelect.add = option => lookSelect.children.push(option); lookSelect.add({ value: 'warm' });
  await button('Looks').fire('click'); await settle();
  assert.equal(looks().length, 1); assert.equal(looks()[0].variants[0].look, 'warm');
  await button('Use warm').fire('click'); assert.equal(activePhoto.look, 'warm');
  await button('Surprise me').fire('click'); await settle(); assert.equal(looks().at(-1).surprise, true);
  assert.equal(looks().at(-1).look, 'warm', 'the current look is not offered again');
  assert.equal(button('Previous looks').disabled, true, 'there is nothing before page one');
  Object.assign(folder, {decider:'llm', allow_cloud:true});
  await button('Surprise me').fire('click'); await settle();
  assert(looks().at(-1).decider === 'rules' && looks().at(-1).allow_cloud === false, 'gallery tiles stay local');
  delete folder.decider; delete folder.allow_cloud;
  await button('Use for all 2 photos in ').fire('click'); assert.equal(routes['./main.js'].state.look, 'warm');
  const tab = id => find(n => n.id === 'looks-tab-' + id), bodyOf = id => find(n => n.id === 'looks-body-' + id);
  await tab('looks').fire('keydown', { key: 'ArrowRight' });
  assert.equal(tab('styles')['aria-selected'], 'true'); assert.equal(bodyOf('looks').hidden, true); assert.equal(focused, tab('styles'));
  assert.equal(recipeTabs.length, 0);
  await button('Auto').fire('click'); assert.equal(activePhoto.style, 'auto'); assert.equal(find(n => n.id === 'photo-local-style').value, 'auto');
  const second = find(n => n.id === 'looks-strength');
  second.value = 0.5; await second.fire('input'); assert.equal(find(n => n.id === 'strength').value, 0.5);
  await button('Save as recipe…').fire('click'); await settle();
  assert.equal(tab('recipes')['aria-selected'], 'true'); assert.equal(recipeTabs.length, 1); assert.equal(recipeTabs[0].file, files[0]);
  screen.unmount(); schema = pending; delete routes['./main.js'].state.look;
  // Ask Gemini says what is missing, names what is sent, and leaves a key being typed alone.
  const assistant = { api_key: '', allow_cloud: false };
  Object.assign(routes, {
    './generate.js': { generateSection: () => el('div') },
    './edit_steps.js': { changesPanel: () => ({ panel: el('div'), sync: noop }), checkStepCapacity: noop, selectedChanges: noop },
    './settings.js': { assistantOptions: () => ({ ...assistant }), openSettings: noop,
      setAssistantConsent: on => { assistant.allow_cloud = on; }, setAssistantKey: key => { assistant.api_key = key; } },
  });
  const tools = new vm.SourceTextModule(fs.readFileSync(path.resolve(__dirname, '../../src/autoedit/web/static/app/photo_tools.js'), 'utf8'), { context });
  await tools.link(name => new vm.SyntheticModule(Object.keys(routes[name]), function () {
      for (const [key, value] of Object.entries(routes[name])) this.setExport(key, value);
    }, { context }));
  await tools.evaluate();
  activePhoto = {};
  const made = tools.namespace.createPhotoTools({ path: '/p.jpg', frame: el('div'), displayImage: el('img'), request: () => ({}),
    alive: () => true, onMode: noop, refresh: noop, onMasks: noop });
  // A working region finder can return no matches for its default concepts.
  const emptyRegions = backend => {
    made.acceptPreview({ result: { audit: { run_config: { backend } } }, objects: [{ name: 'sky', found: false }] });
    return inside(made.panels[1]).find(n => n.role === 'status').textContent;
  };
  assert.match(emptyRegions('sam3'), /try another name/i);
  assert.match(emptyRegions('stub'), /no rough regions/i);
  made.acceptPreview({ finds: ['sky', 'water'], result: { audit: { run_config: { backend: 'stub' } } }, objects: [{ name: 'car', found: false }, { name: 'water', found: false, detection: {} }] });
  const missRows = inside(made.panels[1]).filter(n => n.class === 'editor-missed').map(n => inside(n).map(x => x.textContent || x.children).flat().filter(x => typeof x === 'string').join('|'));
  assert.match(missRows[0], /car · not looked for.*finds only rough areas: sky and water\./); assert(!missRows[0].includes('Try another name'));
  assert.match(missRows[1], /water · no mask/); assert(missRows[1].includes('Try another name'));
  made.startBrush('add');
  assert.equal(made.mode, 'select', 'a missing region cannot be painted');
  const {missedReason} = tools.namespace;
  const criteria = {score:.422, min_score:.45, coverage:.1, min_coverage:.02, accepted:false};
  assert.match(missedReason(criteria), /0.422 below 0.450/);
  assert.match(missedReason({...criteria,score:.7,coverage:.01}), /Area 1.000% below 2.000%/);
  assert.match(missedReason({...criteria,accepted:true}), /overlaps/);
  assert.match(missedReason({...criteria,coverage:0}), /no area/);
  assert.match(missedReason({...criteria,score:.44999}), /just below/);
  const regionTools = () => inside(made.panels[1]);
  made.acceptPreview({result:{audit:{run_config:{backend:'sam3'}}},objects:[
    {name:'trees',found:false,detection:criteria}, {name:'sky',found:true,coverage:.42}]});
  const noWrite = writes.length;
  const retry = regionTools().find(n=>n['aria-label']==='Try another name for trees');
  assert(retry);
  await retry.fire('click');
  const searchBox=regionTools().find(n=>n.id==='find_object');
  assert.equal(focused,searchBox);
  assert.equal(searchBox.value,'trees');
  const searchForm=regionTools().find(n=>n.class==='editor-find-object');
  await searchForm.fire('submit');
  searchBox.value=' SKY ';
  await searchForm.fire('submit');
  assert.equal(made.selected,'sky');
  assert.equal(writes.length,noWrite,'inspecting a miss or finding a known object should never change an edit');
  made.deselect();
  made.acceptPreview({ objects: [{ name: 'sky', found: true, coverage: .42 }] });
  const list = inside(made.panels[1]).find(n => n['aria-label'] === 'Detected objects');
  await list.children[0].fire('click');
  const radius = inside(made.panels[1]).find(n => n['aria-label'] === 'Brush size');
  const originalSize = +radius.value;
  const sizeLabel = inside(made.panels[1]).find(n => n.children?.includes(radius)).children[0].children[1];
  assert.equal(sizeLabel.textContent, (100 * originalSize).toFixed(1) + '%');
  made.resizeBrush(1); assert.equal(+radius.value, originalSize, 'only active brushes resize');
  made.startBrush('add'); assert.equal(made.mode, 'add');
  made.resizeBrush(1); assert(+radius.value > originalSize);
  made.resizeBrush(-1); assert.equal(+radius.value, originalSize);
  made.startBrush('subtract'); assert.equal(made.mode, 'subtract');
  for (let i = 0; i < 50; i++) made.resizeBrush(-1);
  assert.equal(+radius.value, +radius.min);
  for (let i = 0; i < 50; i++) made.resizeBrush(1);
  assert.equal(+radius.value, +radius.max);
  assert.equal(sizeLabel.textContent, '20.0%');
  const changesBefore = writes.length;
  made.swapBrush(); assert.equal(made.mode,'add');
  made.swapBrush(); assert.equal(made.mode,'subtract');
  made.deselect(); assert.equal(made.mode,'none'); assert.equal(made.selected,'');
  assert.equal(writes.length,changesBefore,'deselecting keeps all adjustments');
  made.choose('sky');
  const prior = { mode:'add', radius:.1, points:[[.2,.3]] };
  activePhoto.mask_refinements = {sky:[prior]};
  await inside(made.panels[1]).find(n => n.textContent === 'Ignore sky mask').fire('click');
  assert.equal(made.selected, ''); assert.equal(made.mode,'none');
  assert.equal(activePhoto.mask_refinements.sky.at(-1).mode,'ignore');
  made.ignore('sky',false);
  assert.equal(activePhoto.mask_refinements.sky.length,1);
  assert.equal(activePhoto.mask_refinements.sky[0],prior);
  const panel = made.panels[3], parts = () => inside(panel);
  const missing = () => parts().find(n => n.tag === 'p' && (String(n.textContent).startsWith('To ask') || String(n.children[0]).startsWith('To ask')));
  const key = parts().find(n => n.id === 'gemini-session-key'), tick = parts().find(n => n.type === 'checkbox');
  assert(parts().some(n => n.htmlFor === key.id && n.children[0] === 'Gemini API key'));
  const sent = parts().find(n => String(n.children[0]).startsWith('Sent:')).children[0];
  for (const word of ['preview', 'direction', 'brief', 'names of the objects', 'numbers about the edit']) assert(sent.includes(word), word);
  tick.checked = true; await tick.fire('change');
  assert.equal(missing().textContent, 'To ask, add a Gemini API key.');
  key.value = 'abc '; await key.fire('input'); assert.equal(missing().hidden, true);
  context.document.activeElement = key; made.sync();
  assert.equal(key.value, 'abc ');
}
check().then(() => console.log('Photo on both routes: rail, arrival, stage views and the four AutoEdit rules pass.')).catch(error => { console.error(error); process.exitCode = 1; });
