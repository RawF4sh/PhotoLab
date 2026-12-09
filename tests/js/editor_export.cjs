// Photo editor's Export of a manual edit: the export is reported even when LightCraft will not
// remove the temporary full-size copy, and the working photo stays selected for the next Export.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

// LightCraft 0.21.1 as Export uses it. Its text filter hides photos by file name, deleting a photo
// drops the hidden ones from the selection, and photo.deletePermanently refuses an empty selection
// even when it is given ids (seen in the browser on 2026-12-04).
function lightcraft(deliver) {
  const photos = new Map();
  let next = 25, text = '', selection = [], refuse = false;
  const visible = id => photos.has(id) && !photos.get(id).deleted && photos.get(id).file_name.includes(text);
  const prune = () => { selection = selection.filter(visible); };
  const handlers = {
    'library.state': () => ({selection: {active: selection[0] ?? null, ids: [...selection]}, filter: {text}}),
    'library.select': ({ids}) => { selection = ids.filter(id => photos.has(id)); return {selected: selection.length}; },
    'library.filter': ({text: value}) => { text = value; return {count: [...photos.keys()].filter(visible).length}; },
    'view.detail': () => null,
    'catalog.query': ({filter}) => ({photos: [...photos.values()].filter(p => !p.deleted && p.file_name.includes(filter?.text ?? text))
      .map(p => ({id: p.id, fileName: p.file_name}))}),
    'photo.inspect': ({id}) => {
      if (!photos.has(id)) throw new Error('invalid parameters for `photo.inspect`: no such photo ' + id);
      return {...photos.get(id), source: {path: '/lightcraft/' + photos.get(id).file_name}};
    },
    'develop.get': ({id}) => photos.get(id).develop,
    'develop.merge': ({settings}) => { photos.get(selection[0]).develop = settings; return null; },
    'app.export': ({path: name}) => { setImmediate(() => deliver({type: 'lightcraft:save', name, bytes: new ArrayBuffer(8)})); return {files: [{path: name}]}; },
    'photo.delete': ({ids}) => { for (const id of ids) photos.get(id).deleted = true; prune(); return {changed: ids.length}; },
    'photo.deletePermanently': ({ids}) => {
      if (refuse) throw new Error('command `photo.deletePermanently` failed');
      if (!selection.length) throw new Error('command `photo.deletePermanently` is not available right now: no photos selected');
      for (const id of ids) photos.delete(id);
      prune();
      return {deleted: ids.length};
    },
    'web.stats': () => ({storage: 'memory'}),
  };
  return {
    photos, refuse(value) { refuse = value; },
    state: () => handlers['library.state'](),
    window: {
      lightcraft: { async command(id, params) { return JSON.stringify(handlers[id](JSON.parse(params))); } },
      postMessage({type, name, bytes}) {   // lightcraft:open imports the picture and selects it
        assert.equal(type, 'lightcraft:open');
        const id = next++;
        photos.set(id, {id, file_name: name, file_size: bytes.byteLength, content_hash: 'hash-' + id,
          deleted: false, develop: {light: {exposure: 0}}});
        selection = [id];
      },
    },
  };
}

(async () => {
  let listener, exports = 0;
  const lc = lightcraft(data => listener({source: lc.window, origin: 'http://localhost', data}));
  const pictures = {'/pictures/original': 100, '/pictures/full': 400};
  const answers = {
    '/api/v1/editor/status': {ready: true, native: false, version: '0.21.1'},
    '/api/v1/editor/import': {path: '/photos/01-lake.jpg', name: '01-lake.jpg', url: '/pictures/original', working_copy: false, id: 'source'},
    '/api/v1/editor/manual?': {manual: null, baseline: null, settings: null},
    '/api/v1/editor/manual': {manual: {sha256: 'manual'}},
    '/api/v1/editor/working': {path: '/photos/01-lake.jpg', name: '01-lake.jpg.tif', url: '/pictures/full', working_copy: true, id: 'full', ticket: 'ticket'},
    '/api/v1/editor/export?': {image_out: '/photos/AutoEdit Exports/01-lake.jpg', result: {}},
  };
  async function fetch(url) {
    if (url in pictures) return {ok: true, arrayBuffer: async () => new ArrayBuffer(pictures[url])};
    const route = url in answers ? url : url.slice(0, url.indexOf('?') + 1);
    if (route === '/api/v1/editor/export?') exports += 1;
    assert(route in answers, 'unexpected request ' + url);
    return {ok: true, statusText: 'OK', json: async () => answers[route]};
  }
  const nodes = new Map();
  const node = id => nodes.get(id) || nodes.set(id, {id, hidden: false, disabled: false, textContent: '', src: '',
    contentWindow: id === 'editor' ? lc.window : undefined, addEventListener() {}, focus() {}}).get(id);
  const memory = () => { const m = new Map(); return {getItem: k => m.get(k) ?? null, setItem: (k, v) => m.set(k, String(v)), removeItem: k => m.delete(k)}; };
  const window = {parent: {}, frameElement: {inert: false, dispatchEvent() {}},
    addEventListener(type, fn) { if (type === 'message') listener = fn; }};
  const context = vm.createContext({fetch, window, crypto, CustomEvent, URLSearchParams,
    document: {getElementById: node, querySelector: node, body: {classList: {add() {}}}},
    location: {origin: 'http://localhost', pathname: '/editor/panel/'},
    localStorage: memory(), sessionStorage: memory(),
    setInterval: () => 0, clearInterval() {}, setTimeout: (fn, ms) => ms > 1000 ? 0 : setImmediate(fn), clearTimeout() {}});
  const app = path.resolve(__dirname, '../../src/autoedit/web/static/app');
  const load = name => new vm.SourceTextModule(fs.readFileSync(path.join(app, name), 'utf8'), {context, identifier: name});
  const native = load('editor_native.js'), host = load('editor_host.js');
  await host.link(name => {
    if (name === './editor_native.js') return native;
    const names = name === './editor_assist.js' ? ['setupEditorAssist'] : ['comparePhoto', 'thumbnail'];
    return new vm.SyntheticModule(names, function () { for (const key of names) this.setExport(key, () => {}); }, {context});
  });
  await host.evaluate();
  await new Promise(resolve => setImmediate(resolve));
  await listener({source: lc.window, origin: 'http://localhost', data: {type: 'lightcraft:ready'}});
  const manual = window.autoeditManual;

  const working = (await manual.open('/photos/01-lake.jpg', {}, false)).id;
  assert.equal(lc.photos.get(working).file_name, '01-lake.jpg');
  lc.photos.get(working).develop = {light: {exposure: 0.5}};   // the photographer moves Exposure
  const result = await manual.exportPhoto();
  assert.equal(result?.image_out, '/photos/AutoEdit Exports/01-lake.jpg', 'the written export is reported');
  assert.deepEqual(lc.state(), {selection: {active: working, ids: [working]}, filter: {text: ''}},
    'the working photo is selected and shown again');
  assert.deepEqual([...lc.photos.keys()], [working], 'the full-size copy is removed from the library');

  lc.photos.get(working).develop = {light: {exposure: 0.7}};
  assert.equal((await manual.exportPhoto())?.image_out, '/photos/AutoEdit Exports/01-lake.jpg', 'the next Export works');

  lc.refuse(true);   // LightCraft will not remove the copy, for whatever reason
  lc.photos.get(working).develop = {light: {exposure: 0.9}};
  assert.equal((await manual.exportPhoto())?.image_out, '/photos/AutoEdit Exports/01-lake.jpg', 'a failed clean-up does not fail the export');
  assert.equal(lc.state().selection.active, working);
  assert.equal([...lc.photos.values()].filter(p => p.deleted).length, 1, 'the copy stays in Recently Deleted');
  assert.equal(exports, 3);
  console.log('A manual export is reported and the working photo stays selected, even when the clean-up fails.');
})().catch(error => { console.error(error); process.exitCode = 1; });
