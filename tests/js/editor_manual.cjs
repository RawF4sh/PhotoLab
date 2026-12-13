// Photo's Fine-tune panel and its export: which stage is exported, when the export is refused, and what a failure shows.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

function el(tag, attrs, ...children) {
  const events = {};
  const node = { tag, children, hidden: false, textContent: '', classList: { toggle() {} }, attrs: {},
    append(...kids) { this.children.push(...kids); },
    getAttribute(key) { return this.attrs[key] ?? null; }, setAttribute(key, value) { this.attrs[key] = String(value); },
    addEventListener(name, fn) { (events[name] ||= []).push(fn); },
    async fire(name, detail) { for (const fn of events[name] || []) await fn({ detail }); } };
  for (const [key, value] of Object.entries(attrs || {})) {
    if (key === 'on') for (const [name, fn] of Object.entries(value)) node.addEventListener(name, fn); else node[key] = value;
  }
  return node;
}
const settle = () => new Promise(resolve => setImmediate(resolve));

async function panel(options = {}) {
  const context = vm.createContext({ Error, JSON, Promise });
  const file = path.resolve(__dirname, '../../src/autoedit/web/static/app/editor_manual.js');
  const module = new vm.SourceTextModule(fs.readFileSync(file, 'utf8'), { context });
  await module.link(() => {}); await module.evaluate();
  const log = { opens: [], exports: [], saved: [], displays: [] };
  let preset = '', releaseOpen = null;
  const host = { busy: false,
    open: (path, opts) => { const n = log.opens.length; log.opens.push(opts.export || ''); return (options.holdOpen || options.holdAt === n) && !releaseOpen
      ? new Promise(resolve => { releaseOpen = () => resolve({ manual: { sha256: 'm' } }); }) : Promise.resolve({ manual: { sha256: 'm' } }); },
    exportPhoto: async () => { log.exports.push(log.opens.at(-1)); if (options.exportFails) throw Error('The export failed'); return { image_out: '/out/a.jpg' }; },
    flush: async () => {} };
  const made = module.namespace.createManualPanel({ el, path: '/p/a.jpg',
    getStage: () => ({ options: { export: preset }, useAI: false, manual: null }),
    saveProject: async () => true, onSaved: () => {}, onDisplay: v => log.displays.push(v),
    snapshot: () => preset, onExport: async (result, sent) => { log.saved.push(sent); } });
  made.frame.contentWindow = { autoeditManual: host };
  return { made, log, host, setPreset: value => { preset = value; }, release: () => releaseOpen() };
}

(async () => {
  const edit = await panel();
  let saves = 0;
  edit.host.flush = async () => { saves++; };
  await edit.made.activate();
  await assert.rejects(edit.made.save(), /Open Fine-tune/);
  await edit.made.frame.fire('manual-ready');
  edit.host.busy = true;
  await assert.rejects(edit.made.save(), /finish/);
  edit.host.busy = false;
  await edit.made.save();
  assert.equal(saves, 1);
  assert(edit.made.active, 'saving keeps the editor open');
  assert.deepEqual(edit.log.exports, [], 'saving never exports pixels');
  edit.host.flush = async () => { throw Error('Disk full'); };
  await assert.rejects(edit.made.save(), /Disk full/);
  // 2: a pick made while Fine-tune is still opening is the stage that is exported.
  let t = await panel({ holdOpen: true });
  await t.made.activate().catch(() => {});
  t.made.frame.fire('manual-ready'); await settle();   // not awaited: its open is held
  assert.deepEqual(t.log.opens, ['']);
  t.setPreset('web');
  const exporting = t.made.exportPhoto();
  await settle();
  t.release(); await exporting;
  assert.deepEqual(t.log.opens, ['', 'web'], 'the stage asked for is opened after the old one settles');
  assert.deepEqual(t.log.exports, ['web'], 'and it is the one exported');
  assert.deepEqual(t.log.saved, ['web'], 'the export is recorded with what was sent');

  // 2b: a pick made while the stage reopens for an export is not what that export was rendered with.
  t = await panel({ holdAt: 1 });
  await t.made.activate(); await t.made.frame.fire('manual-ready');
  t.setPreset('web');
  const reopening = t.made.exportPhoto();
  await settle();
  t.setPreset('late');
  t.release(); await reopening;
  assert.deepEqual(t.log.exports, ['web'], 'the file is rendered with the preset the stage was opened with');
  assert.deepEqual(t.log.saved, ['web'], 'and recorded with that preset, not the later pick');

  // 3: once the editor needs attention an export is refused at once; while it loads it waits.
  t = await panel();
  const waiting = t.made.exportPhoto();
  let settled = false; waiting.then(() => { settled = true; }, () => { settled = true; });
  await settle(); assert.equal(settled, false, 'a loading editor puts the export off');
  await t.made.frame.fire('manual-attention');
  await assert.rejects(waiting, /needs your attention/);
  await assert.rejects(t.made.exportPhoto(), /needs your attention/, 'a later export does not wait for ever');
  await t.made.frame.fire('manual-loading');
  const again = t.made.exportPhoto(); settled = false; again.then(() => { settled = true; }, () => { settled = true; });
  await settle(); assert.equal(settled, false, 'loading queues again');
  await t.made.activate(); await t.made.frame.fire('manual-ready'); await again;
  assert.equal(t.log.exports.length, 1);

  // 4: an export that fails after the host took over rejects without hiding the host's recovery view.
  t = await panel({ exportFails: true });
  await t.made.activate();
  const queued = t.made.exportPhoto();
  await t.made.frame.fire('manual-ready');
  await assert.rejects(queued, /The export failed/);
  assert.equal(t.log.displays.at(-1), true, 'the host stays shown');
  assert.equal(t.made.status.hidden, true);
  assert.equal(t.made.status.children[1].hidden, true, 'no Try again for an export failure');
  console.log('Fine-tune export: stage, attention and failures pass.');
})().catch(error => { console.error(error); process.exitCode = 1; });
