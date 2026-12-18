// Opening, recent folders and the Folder screen: grid, side panel, the batch job and its event stream.
// Note: main.js and this file import each other; nothing here may use main.js at load time, only inside functions.
import { el, api, state, store, nice, thumbUrl, joinPath, baseName, getSchema, go, toast, openSheet, setBar, actOn } from './main.js';
import { runOptions, row, keep, openSettings } from './settings.js';
import { loadEntries, textOf, marksOf, hideRequest } from './photo.js';
import { runTool } from './tools.js';
import { exportsDir } from './share.js';
import { getPhoto, getPhotoValues, updatePhoto, undoPhoto, loadProject, persistProject, scheduleProjectSave, folderSettingsChanged, syncRecipeReview } from './project.js';
import { SCENES, sceneName, sceneLine, sceneOptions, sceneMatch, unsureFirst, isUnsure, noteScene, regionColors } from './scenes.js';
import { openPhotoPresets } from './presets.js';

const stemOf = n => n.replace(/\.[^./\\]+$/, '').toLowerCase();
const folderAndName = p => p.split(/[\\/]/).slice(-2).join('/');   // the page and the server spell the rest of a path differently
const MAX_RECENT = 8;
const DATA_IMG = /^data:image\//;
const PAGE_SIZE = 100;

const view = { note: '', kind: '', filter: 'all', out: '', hits: null, findNote: '', ui: null, last: -1, page: 0, anchor: -1, burst: '', scene: '', undo: null, resume: null, edited: false, stamp: 0, started: 0, took: '', sel: null, form: 'folder', why: new Map(), styles: [], watching: false };   // sel: the selected photo. form: the inspector form reached last. resume: a batch an earlier run left unfinished (F74). ui: the live elements, null when the screen is away
let stream = null;
let opening = false;
export const folderOpening = () => opening;
const OPENING = 'A folder is opening. Try again in a moment.';   // a job started now would be dropped when the open lands
let batchSettings = new Map();

function stopStream() { if (stream) { stream.close(); stream = null; } }
export const running = () => !!state.job && (state.job.status === 'running' || state.job.status === 'paused');
// Projects can open its automatic sheet while Folder is still waiting for /jobs.
let refreshAutomatic;
export function onBatchChange(refresh) { refreshAutomatic = refresh; }
// A batch asked for and not yet answered by /jobs keeps its folder open (state.starting), so its answer lands in the
// folder it started in. Each request frees only its own mark: an older one never frees a newer one.
function reserve(dir) {
  const mine = state.starting = { dir };
  return () => {
    if (state.starting !== mine) return;
    state.starting = null;
    refreshAutomatic?.();
  };
}
// Consent is the Settings pair, as the "On this computer" mark reads it: unticked, the rules decide
// and the request says so, since the server's AUTOEDIT_ALLOW_CLOUD would otherwise send.
const consented = o => o.decider === 'llm' && !o.allow_cloud ? { ...o, decider: 'rules', allow_cloud: false } : o;
// The "Edit a folder automatically" sheet's runs: told apart by where they write, so Finish it and a reload agree.
const sheetRun = out => /AutoEdit Exports[\\/]Automatic [^\\/]*$/.test(out || '');
const RECEIPT = 'autoedit.automatic.job';   // so a reload finds the sheet's run again
const LOST = 'AutoEdit closed after this export started. If it did not finish, choose the folder again to finish it.';
const AI_WORDS = { applied: 'AI adjusted', unchanged: 'AI kept local edit', fallback: 'Used local fallback' };
function keepReceipt(receipt) {
  try {
    if (receipt) sessionStorage.setItem(RECEIPT, JSON.stringify(receipt));
    else sessionStorage.removeItem(RECEIPT);
  } catch (_) { /* The current page can still track the export. */ }
}
// Each folder's latest finished run, by job id only: its counts, export folder and how photos open
// come back from the server's job. ponytail: lasts as long as that job and this window; into the project if not enough.
const FINISHED = 'autoedit.automatic.finished';
function finishedRuns() {
  try { return JSON.parse(sessionStorage.getItem(FINISHED)) || {}; } catch (_) { return {}; }
}
function keepFinished(dir, id) {
  const runs = finishedRuns();
  if (runs[dir] === id) return;
  if (id) runs[dir] = id; else delete runs[dir];
  try { sessionStorage.setItem(FINISHED, JSON.stringify(runs)); } catch (_) { /* The current page still shows the run. */ }
}
export function pendingReceipt() {
  try { const r = JSON.parse(sessionStorage.getItem(RECEIPT)); return r?.id && r.dir ? r : null; }
  catch (_) { return null; }
}

/* ---- opening a folder ------------------------------------------------------------------------ */
// The project can use a different spelling of the source folder. Rebuild only the part
// under this folder's AutoEdit Exports, including preset subfolders and automatic runs.
function exportFolder(output, path) {
  if (!path) return output;
  const parts = path.split(/[\\/]/).slice(0, -1);
  const root = parts.lastIndexOf('AutoEdit Exports'), sub = parts.slice(root + 1);
  if (root < 0 || sub.some(p => !p || p === '.' || p === '..')) return null;
  return sub.length ? joinPath(output, sub.join('/')) : output;
}

async function findExports(files, output) {
  const dirs = new Set([output, ...files.map(f => exportFolder(output, f.exported)).filter(Boolean)]);
  const listed = new Map();
  await Promise.all([...dirs].map(async dir => {
    try { listed.set(dir, new Set(await api('/list?dir=' + encodeURIComponent(dir)))); }
    catch (_) { /* An unreadable folder tells us nothing about its saved exports. */ }
  }));
  const done = new Map(Array.from(listed.get(output) || [], name => [stemOf(name), joinPath(output, name)]));
  for (const f of files) {
    if (f.rev || f.exportedState) continue;   // a batch or Photo exported while we were looking
    const names = listed.get(exportFolder(output, f.exported));
    if (!names) continue;
    if (f.exported && names.has(baseName(f.exported))) {
      if (!f.status) f.status = 'finished';
      continue;
    }
    // A pair shares a stem. Only the source-specific record can say which one made an export.
    const paired = f.companion || (f.isRaw && f.thumb !== f.path);
    const other = paired ? undefined : done.get(stemOf(f.name));
    if (!f.exported && !other) continue;
    if (f.exported) {
      noteScene(f); keepRun(f, {}, false);
      if (f.status !== 'failed') { f.status = ''; delete f.error; }
      f.dirty = !!other;   // the older file cannot stand in for the missing edit
    }
    f.exported = other;
    if (other && !f.status) f.status = 'finished';
  }
}

export async function loadFolderPath(path, { photo, restoring = false } = {}) {
  if (running() || state.starting) {   // a started batch keeps its folder; ponytail: no background handle, so refuse instead of losing Pause and Cancel
    if (path === state.dir) go('folder');
    else toast(running() ? 'A batch is running. Cancel or finish it before opening another folder.' : 'A batch is starting. Try again in a moment.');
    return;
  }
  if (opening) return;
  opening = true;
  try {
    if (await persistProject() === false) { toast('Your changes could not be saved. Keep this folder open and try again.'); return; }
    const g = await api('/groups?dir=' + encodeURIComponent(path)).catch(e => {
      if (e.status === 403 && e.code === 'forbidden') {
        if (!restoring) reopenFolder(path, photo);
      }
      else toast(e.message);
      return null;
    });
    if (!g) return;
    if (!Array.isArray(g) || !g.length) { toast('No photos in this folder.'); return; }
    let saved;
    try { saved = await loadProject(path, { initialize: () => {
      stopStream();
      Object.assign(state, { dir: path, job: null, reviewQueue: false, look: '', genre: '', strength: null, runText: '', exportPreset: '', folderSliders: {}, recipes: [] });
      state.files = g.map(x => ({ name: x.raw || x.pixel, path: joinPath(path, x.raw || x.pixel),
        thumb: joinPath(path, x.pixel || x.raw), isRaw: Boolean(x.raw), checked: false, status: '', captureTime: x.capture_time }));
      // A library tile represents the RAW pair. An explicitly picked companion JPEG has its own pixels and project.
      if (photo) {
        const pair = state.files.find(f => f.thumb === photo && f.path !== photo);
        if (pair) state.files.push({name:baseName(photo), path:photo, thumb:photo, isRaw:false, checked:false, companion:true, status:'', captureTime:pair.captureTime});
      }
    } }); }
    catch (error) { toast('This project could not be opened: ' + error.message); return; }
    const last = Number.isInteger(saved.last_index) ? Math.min(saved.last_index, state.files.length - 1) : -1;
    state.lastPhoto = Math.max(0, last);
    Object.assign(view, { collection:null, note: '', kind: '', filter: 'all', out: '', hits: null, findNote: '', last, page: Math.max(0, Math.floor(last / PAGE_SIZE)), anchor: -1, burst: '', scene: '', undo: null, resume: null, edited: false, started: 0, took: '', sel: null, form: 'folder', listed: false, opened: last >= 0 });
    assignBursts();
    const files = state.files;
    findExports(files, exportsDir()).then(() => {   // let the workspace open while the folders are read
      if (state.files !== files) return;
      scheduleProjectSave(); paintAll();
    }).catch(() => { /* the grid keeps what the project knows */ })
      .then(() => { if (state.files === files) { view.listed = true; noteSummary(); } });
    store.set('recent', [{ ...recents().find(r => r.path === path), path, name: baseName(path), count: g.length, at: Date.now() },
      ...recents().filter(r => r.path !== path)].slice(0, MAX_RECENT));
    scheduleProjectSave();
    restoreRun(path);
    api('/batches?dir=' + encodeURIComponent(path)).then(r => {
      if (state.dir === path && !running() && r.batches.length) { view.resume = r.batches[0]; paintAll(); }
    }).catch(() => { /* no offer is no harm */ });
    if (photo) {
      const exact = state.files.findIndex(f => f.path === photo);
      const index = exact >= 0 ? exact : state.files.findIndex(f => f.thumb === photo);
      if (index >= 0) { view.last = index; go('photo', { index }); return true; }
    }
    go('folder');
    return true;
  } finally { opening = false; }
}

export async function loadPhotoPath(path) {
  const slash = Math.max(path.lastIndexOf('/'), path.lastIndexOf('\\'));
  if (slash < 0) { toast('Choose a photo using Open photo.'); return; }
  return loadFolderPath(path.slice(0, slash) || '/', { photo: path });
}

function reopenFolder(path, photo) {
  openSheet('Reopen ' + baseName(path), (body, close) => {
    const choose = el('button', { type: 'button', class: 'primary', on: { click: async () => {
      choose.disabled = true;
      try { if (await openFolderDialog({ photo })) close(); }
      finally { if (choose.isConnected) choose.disabled = false; }
    } } }, 'Choose folder');
    body.append(el('p', null, 'Choose this folder again to reopen it with your saved edits.'),
      el('p', { class: 'reopen-folder-path' }, path),
      el('p', { class: 'fine' }, 'Your edits stay saved if you cancel.'),
      choose, el('button', { type: 'button', class: 'line', on: { click: close } }, 'Not now'));
  });
}

let picking = false;   // one dialog at a time
export async function openFolderDialog({ photo } = {}) {
  if (picking) return;
  picking = true;
  try { const r = await api('/pick?kind=folder', {}); if (r.path) return await loadFolderPath(r.path, { photo }); }
  catch (e) { toast(e.message); }
  finally { picking = false; }
}

export async function openPhotoDialog() {
  if (picking) return;
  picking = true;
  try { const r = await api('/pick?kind=file', {}); if (r.path) await loadPhotoPath(r.path); }
  catch (e) { toast(e.message); }
  finally { picking = false; }
}

export async function openSample(event) {
  const button = event.currentTarget; button.disabled = true;
  try {
    const sample = await api('/sample', {});
    await loadFolderPath(sample.dir);
    if (state.dir === sample.dir) { state.finder = 'stub'; scheduleProjectSave(); }
  } catch (error) { toast(error.message); }
  finally { button.disabled = false; }
}

export async function dropped(event) {
  event.preventDefault(); event.currentTarget.classList?.remove('dragging');
  const file = event.dataTransfer?.files?.[0];
  // Some desktop hosts expose an actual local path; browsers deliberately do not.
  if (file?.path) {
    try { await api('/editor/import', {path:file.path}); await loadPhotoPath(file.path); return; }
    catch (error) { if (error.status !== 403) { toast(error.message); return; } }
  }
  if (!file) return;
  if (picking) return;
  picking = true;
  try {
    const r = await fetch('/api/v1/editor/drop?name=' + encodeURIComponent(file.name), { method: 'POST', body: file });
    const data = await r.json();
    if (!r.ok) throw new Error(data.error || 'Could not open the dropped photo.');
    const drops = store.get('browserDrops', []);
    store.set('browserDrops', [...(Array.isArray(drops) ? drops.filter(x => x.path !== data.path) : []),
      {path:data.path, sha256:data.sha256}].slice(-64));
    await loadPhotoPath(data.path);
  } catch (error) { toast(error.message); }
  finally { picking = false; }
}

export const recents = () => {   // whatever is stored, only well-formed rows
  const r = store.get('recent', []);
  return Array.isArray(r) ? r.filter(x => x && typeof x.path === 'string' && typeof x.name === 'string' && Number.isFinite(x.count) && Number.isFinite(x.at)) : [];
};
// What a Projects card knows about the open folder, kept in its row of `recent`. Not before the exports
// are listed: until then an edited folder would read as untouched.
export function noteSummary(opened) {
  if (opened) view.opened = true;
  if (!state.dir || !view.listed) return;
  const files = state.files.filter(f => !f.companion), scenes = {};
  for (const f of files) if (f.sceneUsed) scenes[f.sceneUsed] = (scenes[f.sceneUsed] || 0) + 1;
  const summary = { raw: files.filter(f => f.isRaw).length, scenes,
    edited: files.filter(f => f.exported).length,
    review: files.filter(f => visibleStatus(f) === 'review').length,
    failed: files.filter(f => visibleStatus(f) === 'failed').length,
    unsure: files.filter(isUnsure).length,
    last: (view.opened && state.files[state.lastPhoto]?.path) || '',
    thumbs: files.slice(0, 3).map(f => f.thumb) };
  store.set('recent', recents().map(r => r.path === state.dir ? { ...r, summary } : r));
}

/* ---- the batch job --------------------------------------------------------------------------- */
function etaText(s) {
  if (s.eta_s == null || s.status !== 'running') return '';
  return s.eta_s >= 90 ? 'about ' + Math.round(s.eta_s / 60) + ' min' : 'about ' + Math.max(1, s.eta_s) + ' s';
}

function photoSignature(path) {
  const own = getPhotoValues(path);
  return JSON.stringify({ folder: runOptions(), photo: own,
    sliders: own.sliders === undefined ? state.folderSliders : own.sliders });
}

// What Photo writes first on a photo with no values of its own, so it opens as the sheet's run edited it.
function asRun(item) {
  const shoot = item.auto_shoot;
  // Without a shoot receipt only the style is known: the photo opens under it with the folder's settings.
  // `item.style` names a saved Style (F70); a shoot is Auto's, so a receipt always means Auto.
  return shoot ? { style: 'auto', ai_enabled: true, look: '', reference: '', intensity: shoot.intensity,
    scene: shoot.scene_override || undefined, base: { auto_shoot: shoot }, ...(item.reopen || {}) }
    : { style: item.style || 'auto', ai_enabled: true };
}

function keepRun(file, item, sheet) {
  file.aiStatus = item.ai_status; file.aiReason = item.ai_reason;
  delete file.opensAs;
  if (sheet && (item.auto_shoot || item.style || 'auto_simple' in item)) file.opensAs = asRun(item);
}

// A completed export can refer to an older edit while the photographer is still working.
// `sheet`: the sheet's run used its own style and none of the folder's or the photo's values.
export function applyBatchItem(file, item, submitted, currentSignature, sheet) {
  if (item.out) {
    file.exported = item.out; delete file.exportedState;   // Photo has not written this file: it never reads as current from Photo
    noteScene(file, item);   // the scene belongs to the export, also when the photo changed since
    keepRun(file, item, sheet);
  }
  if (!sheet && ((!submitted && file.dirty && item.auto_shoot) || (submitted && submitted.signature !== currentSignature))) {
    if (submitted && ['waiting', 'editing'].includes(file.status)) {
      file.status = submitted.status;
      file.error = submitted.error;
    }
    file.dirty = true;
    return;
  }
  file.status = item.status;
  file.error = item.error || item.warn || '';
  if (!item.out) return;
  const own = getPhotoValues(file.path), prior = own.base || {};
  if (!sheet && (item.auto_shoot || prior.auto_shoot)) {
    const base = { ...prior };
    if (item.auto_shoot) base.auto_shoot = item.auto_shoot;
    else delete base.auto_shoot;
    updatePhoto(file.path, {base:Object.keys(base).length ? base : undefined}, {history:false});
  }
  // The sheet's export holds none of the photo's own values, so a photo that has some is not in it.
  // (Values that Photo wrote from this run, before a reload, are in it.)
  file.dirty = !!sheet && Object.keys(own).length > 0
    && Object.keys({ ...own, ...file.opensAs }).some(k => JSON.stringify(own[k]) !== JSON.stringify(file.opensAs?.[k]));
  if (item.object_checks) {
    // The quality verdict belongs to the export. A missing object applies only while
    // its adjustment is active and must disappear when that step is removed or disabled.
    file.status = item.quality_warn ? 'review' : 'finished';
    file.error = item.quality_warn || '';
    file.objectChecks = item.object_checks;
    syncRecipeReview(file, getPhotoValues(file.path));
  }
}

const duration = ms => ms >= 90000 ? Math.round(ms / 60000) + ' min' : Math.max(1, Math.round(ms / 1000)) + ' s';
const startClock = () => { view.started = Date.now(); view.took = ''; };

// The status line and export folder a snapshot stands for.
function summarize(s, sheet) {
  const bits = [];
  if (s.review) bits.push(s.review + ' to look at');
  if (s.failed) bits.push(s.failed + ' failed');
  const ai = {};
  for (const i of s.items || []) if (i.out && i.ai_status) ai[i.ai_status] = (ai[i.ai_status] || 0) + 1;
  const receipt = Object.entries(AI_WORDS).filter(([key]) => ai[key]).map(([key, words]) => words + ' · ' + ai[key]).join(' / ');
  view.kind = '';
  if (s.status === 'done') {
    view.kind = s.failed ? 'bad' : 'ok';
    if (view.started) view.took ||= duration(Date.now() - view.started);   // not known after a reload
    const told = (s.items || []).filter(i => i.out).map(i => noteScene({}, i));
    const doubt = told.filter(isUnsure).length, simple = told.filter(t => t.autoSimple).length;
    if (doubt) bits.push(doubt + ' with an unsure scene');
    if (simple) bits.push('Auto used Simple for ' + photos(simple));
    const missing = {};
    for (const i of s.items || []) for (const t of i.not_found || []) missing[t] = (missing[t] || 0) + 1;
    const blind = s.not_looked_for || [];   // without SAM 3: names the rough finder cannot look for (F151)
    for (const [t, n] of Object.entries(missing)) if (!blind.includes(t)) bits.push(t + ' not found in ' + photos(n));
    if (blind.length) bits.push('not looked for, as that needs SAM 3: ' + blind.join(', '));
    if (receipt) bits.push(receipt);
    if (view.took) bits.push('took ' + view.took);
    // A photo to look at is exported too (jobs.py counts it under review, not done), as Automatic counts it.
    const exported = s.done + s.review;
    const destination = 'AutoEdit Exports' + (sheet ? ' › ' + baseName(s.out_dir) : '');
    const result = exported ? photos(exported) + ' in ' + destination : 'No photos exported';
    view.note = (s.failed ? '' : 'Done: ') + [result, ...bits].join(' · ');
    view.setup = blind.length ? view.note : '';   // the button goes with this note, not with the next one
  } else if (s.status === 'cancelled') view.note = 'Stopped after ' + s.processed + ' of ' + s.total + '.' + (receipt ? ' ' + receipt : '');
  else if (s.status === 'error' || s.status === 'failed') {
    const bad = (s.items || []).find(i => i.error); view.kind = 'bad';
    view.note = 'The batch stopped: ' + ((bad && bad.error) || s.status);
  } else {
    const head = (s.status === 'paused' ? 'Paused at ' : 'Editing ') + s.processed + ' of ' + s.total;
    view.note = [head, etaText(s), ...bits].filter(Boolean).join(' · ');
  }
  view.out = s.out_dir || '';
}

function applySnap(s) {
  const wasRunning = running();
  state.job = { id: s.id, status: s.status };
  const byPath = new Map(state.files.map(file => [file.path, file])), sheet = sheetRun(s.out_dir);
  for (const item of s.items || []) {
    let file = byPath.get(item.src);
    if (!file) {   // a JPEG picked beside its RAW
      if (!item.src) continue;
      file = { name: baseName(item.src), path: item.src, thumb: item.src, isRaw: false, checked: false, companion: true, status: '' };
      state.files.push(file); byPath.set(item.src, file);
    }
    if (sheet && item.out && file.rev === s.id) continue;   // applied once: a later frame must not undo what was done since
    const submitted = batchSettings.get(file.path);
    const receipt = JSON.stringify([item.status, item.out, item.warn, item.error, item.quality_warn, item.object_checks, item.auto_shoot]);
    if (submitted && submitted.receipt === receipt) continue;
    if (submitted) submitted.receipt = receipt;
    if (item.out) file.rev = s.id;   // the same path may hold a new export: ask for its thumbnail again
    const completed = item.out || item.status === 'failed';
    const signature = completed && submitted ? photoSignature(file.path) : submitted?.signature;
    applyBatchItem(file, item, submitted, signature, sheet);
  }
  summarize(s, sheet);
  keepFinished(state.dir, !running() ? s.id : null);
  if (!running()) { stopStream(); noteSummary(); if (pendingReceipt()?.id === s.id) keepReceipt(null); }
  if (wasRunning !== running()) refreshAutomatic?.();
  scheduleProjectSave();
  paintAll();
}

function startStream(id) {
  const es = stream = new EventSource('/api/v1/jobs/' + encodeURIComponent(id) + '/events');
  const take = ev => { try { applySnap(JSON.parse(ev.data)); } catch (_) { /* a broken frame */ } };
  es.addEventListener('snapshot', take);
  es.addEventListener('done', ev => { take(ev); es.close(); });
  es.onerror = () => {   // stream lost: ask every two seconds until the job ends
    es.close();
    const poll = () => {
      if (!running() || state.job.id !== id) return;
      api('/jobs/' + encodeURIComponent(id)).then(applySnap).catch(error => {
        if (!running() || state.job.id !== id) return;
        if (error.status === 404) { state.job = null; keepReceipt(null); view.note = LOST; view.kind = 'bad'; refreshAutomatic?.(); }
        else view.note = 'Reconnecting to the export…';
        paintAll();
      }).finally(() => setTimeout(poll, 2000));
    };
    setTimeout(poll, 2000);
  };
}

// Folder shows a run from here on: progress, Pause, Cancel and the summary. `started` is 0 when not known.
export function followJob(snapshot, started = 0) {
  stopStream();
  batchSettings = new Map(); Object.assign(view, { started, took: '', undo: null, resume: null });
  if (sheetRun(snapshot.out_dir)) keepReceipt({ id: snapshot.id, dir: state.dir });
  applySnap(snapshot);
  if (running()) startStream(snapshot.id);
}

// A folder opened again shows its finished run. The project already holds exports, statuses and
// scenes, so only what it does not hold is put back, and only on the photos whose export is still the run's.
async function restoreRun(dir) {
  const id = finishedRuns()[dir];
  if (!id) return;
  let s;
  try { s = await api('/jobs/' + encodeURIComponent(id)); }
  catch (error) { if (error.status === 404) keepFinished(dir, null); return; }
  if (state.dir !== dir || state.job || view.note || finishedRuns()[dir] !== id) return;
  const byPath = new Map(state.files.map(file => [file.path, file])), sheet = sheetRun(s.out_dir);
  for (const item of s.items || []) {
    const file = byPath.get(item.src);
    if (file && item.out && folderAndName(file.exported || '') === folderAndName(item.out)) keepRun(file, item, sheet);
  }
  if (s.status === 'done') summarize(s, sheet); else view.out = s.out_dir || '';   // a stopped run leaves the line to Finish it
  paintAll();
}

// After a reload: the folder of the sheet's run is opened again and the run followed, also when it has ended.
export async function followReceipt({ id, dir }, { photo } = {}) {
  let snapshot;
  try { snapshot = await api('/jobs/' + encodeURIComponent(id)); }
  catch (error) {
    if (error.status === 404) { keepReceipt(null); toast(LOST); } else toast(error.message);
    return false;
  }
  if (!await loadFolderPath(dir, { photo })) return false;   // photo: a JPEG beside its RAW has its row before the run is followed
  followJob(snapshot);
  return true;
}

export function forgetResume(out) {
  if (view.resume?.out_dir === out) { view.resume = null; paintAll(); }
}

async function finishBatch() {
  const out = view.resume && view.resume.out_dir;
  if (!out || running() || state.starting) return;
  if (opening) { toast(OPENING); return; }
  view.note = 'Starting…'; view.kind = ''; view.undo = null; paintAll();
  const dir = state.dir, release = reserve(dir);
  try {
    const started = Date.now(), snapshot = await api('/batches/resume', { out_dir: out });
    if (state.dir === dir) followJob(snapshot, started);   // another folder's photos never go into this one
  } catch (e) { if (state.dir === dir) { state.job = null; view.note = e.message; view.kind = 'bad'; paintAll(); } }
  finally { release(); }
}

async function forgetBatch() {
  const out = view.resume && view.resume.out_dir;
  if (!out) return;
  try { await api('/batches/forget', { out_dir: out }); view.resume = null; }
  catch (e) { view.note = e.message; view.kind = 'bad'; }
  paintAll();
}

async function editPhotos() {
  const files = actOn();
  if (!files.length || running() || state.starting) return;
  if (opening) { toast(OPENING); return; }
  startClock();
  view.note = 'Starting…'; view.kind = ''; view.undo = null; view.resume = null; paintAll();   // a new batch replaces an unfinished one's record
  const dir = state.dir, release = reserve(dir);
  try {
    batchSettings = new Map(files.map(f => [f.path, {
      signature: photoSignature(f.path), status: f.status, error: f.error || '',
    }]));
    const photo_edits = {}, photo_marks = {}, photo_hide = {}, photo_options = {};   // exactly the same per-photo settings as Preview and Save
    files.forEach(f => {
      const l = loadEntries(f.path), t = textOf(l), m = marksOf(l), h = hideRequest(f.path);
      if (t) photo_edits[f.path] = t;
      if (m.length) photo_marks[f.path] = m;
      if (h) photo_hide[f.path] = h;
      const own = getPhoto(f.path), options = {};
      ['style', 'scene', 'look', 'intensity', 'neutral', 'reference', 'reference_strength'].forEach(k => { if (own[k] !== undefined) options[k] = own[k]; });
      const sliders = own.sliders === undefined ? state.folderSliders : own.sliders;
      if (sliders && Object.keys(sliders).length) options.photo_settings = sliders;
      if (own.base !== undefined) options.photo_base = own.base;
      ['region_settings', 'mask_refinements', 'mask_layers', 'control_locks', 'photo_geometry', 'local_only', 'edit_steps'].forEach(key => { if (own[key] !== undefined) options[key] = own[key]; });
      if (Object.keys(options).length) photo_options[f.path] = options;
    });
    const s = await api('/jobs', { input_dir: dir, files: files.map(f => f.path), ...consented(runOptions()),
      ...(Object.keys(photo_edits).length ? { photo_edits } : {}), ...(Object.keys(photo_marks).length ? { photo_marks } : {}),
      ...(Object.keys(photo_hide).length ? { photo_hide } : {}), ...(Object.keys(photo_options).length ? { photo_options } : {}) });
    if (state.dir === dir) { applySnap(s); startStream(s.id); }   // another folder's photos never go into this one
  } catch (e) { if (state.dir === dir) { state.job = null; view.note = e.message; view.kind = 'bad'; paintAll(); } }
  finally { release(); }
}

const control = action => state.job && api('/jobs/' + encodeURIComponent(state.job.id) + '/control', { action })
  .then(applySnap).catch(e => { view.note = e.message; view.kind = 'bad'; paintAll(); });

/* ---- painting -------------------------------------------------------------------------------- */
function assignBursts() {
  let group = [], id = 0;
  const time = value => typeof value === 'number' ? value * (value < 1e11 ? 1000 : 1) : Date.parse(value || '');
  const finish = () => { if (group.length > 1) { const key = 'burst' + ++id; group.forEach(f => { f.burst = key; }); } group = []; };
  for (const f of [...state.files].sort((a, b) => time(a.captureTime) - time(b.captureTime))) {
    const t = time(f.captureTime);
    if (!Number.isFinite(t)) { finish(); continue; }
    if (group.length && (t - time(group[group.length - 1].captureTime) > 2000)) finish();
    group.push(f);
  }
  finish();
}

function visibleStatus(file) {
  return file.recipeReview && !['failed', 'editing', 'waiting'].includes(file.status) ? 'review' : file.status;
}

function visibleFiles() {
  const shown = state.files.filter(f => (view.filter === 'all' || visibleStatus(f) === view.filter || (view.filter === 'attention' && ['review', 'failed'].includes(visibleStatus(f))))
    && (!view.collection || view.collection.matches(f,view.collection.filter))
    && (!view.hits || view.hits.has(f.path)) && (!view.burst || f.burst === view.burst) && sceneMatch(f, view.scene));
  return view.scene ? shown.sort(unsureFirst) : shown;   // inside a scene, the photos Auto was not sure of come first
}

function paintGrid() {
  const u = view.ui; if (!u) return;
  const shown = visibleFiles(), pages = Math.max(1, Math.ceil(shown.length / PAGE_SIZE));
  view.page = Math.min(Math.max(0, view.page), pages - 1);
  const page = shown.slice(view.page * PAGE_SIZE, (view.page + 1) * PAGE_SIZE);
  const sig = page.map(f => f.path).join('\n');
  if (sig !== u.grid.dataset.signature) {
    state.files.forEach(f => { f.dot = f.cell = f.box = f.btn = f.img = null; });
    u.grid.replaceChildren(...page.map(f => tile(f, state.files.indexOf(f))));
    u.grid.dataset.signature = sig;
  }
  u.empty.hidden = !!shown.length;
  u.pageText.textContent = shown.length ? `${view.page * PAGE_SIZE + 1}–${Math.min((view.page + 1) * PAGE_SIZE, shown.length)} of ${shown.length}` : 'No photos';
  u.prev.disabled = view.page === 0; u.next.disabled = view.page === pages - 1;
  u.pager.hidden = shown.length <= PAGE_SIZE;
}

function paintAll() {
  const u = view.ui; if (!u) return;
  paintGrid();
  const ticked = state.files.filter(f => f.checked).length, n = actOn().length, total = state.files.length;
  const exported = state.files.some(f => f.exported);
  state.files.forEach(f => {
    if (!f.dot) return;
    const status = visibleStatus(f);   // a mark for an exception or a run in progress only
    if (['review', 'failed'].includes(status) || (running() && ['waiting', 'editing'].includes(status))) f.dot.dataset.status = status;
    else delete f.dot.dataset.status;
    const src = view.edited && f.exported ? thumbUrl(f.exported, 320) + '&v=' + view.stamp + (f.rev ? '-' + f.rev : '') : thumbUrl(f.thumb, 320);
    if (f.img.dataset.src !== src) f.img.src = f.img.dataset.src = src;
    f.box.checked = f.checked;
    f.flag.textContent=[f.rating?'★'.repeat(f.rating):'',f.pick,f.color].filter(Boolean).join(' · ');
    f.flag.hidden=!f.flag.textContent;
    f.btn.setAttribute('aria-pressed', String(view.sel === f));
    f.btn.setAttribute('aria-label', view.sel === f ? f.name + ', selected. Press again to open' : 'Select ' + f.name);
    const photo = getPhoto(f.path), names = (photo.edit_steps || []).filter(step => step.origin === 'recipe' && step.on).map(step => step.label);
    if (photo.manual) names.unshift('Finish in Photo');
    f.recipeLabel.textContent = names.join(', '); f.recipeLabel.hidden = !names.length;
    const line = sceneLine(f, photo.scene);
    f.btn.title = [f.recipeReview, f.error, line && line.title].filter(Boolean).join(' · ');
  });
  paintInspector();
  u.undo.hidden = !view.undo;
  const entries = sceneOptions(state.files, view.scene), signature = entries.map(entry => entry[0]).join('\n');
  if (signature !== u.scene.dataset.signature) {   // the scenes in the folder change only as exports land
    u.scene.replaceChildren(...entries.map(([value]) => el('option', { value })));
    u.scene.dataset.signature = signature;
  }
  entries.forEach(([, label, count], at) => { u.scene.options[at].textContent = label + ' · ' + count; });
  u.scene.value = view.scene;
  u.sceneField.hidden = !view.scene && !state.files.some(f => f.sceneUsed);
  u.ticked.textContent = ticked + ' ticked'; u.ticked.hidden = u.untick.hidden = !ticked;
  u.original.disabled = u.edit.disabled = !exported;
  u.original.setAttribute('aria-pressed', String(!view.edited)); u.edit.setAttribute('aria-pressed', String(view.edited));
  u.show.hidden = u.outName.hidden = !exported;
  u.outName.textContent = baseName(view.out || exportsDir());
  u.run.textContent = 'Edit ' + n + (n === 1 ? ' photo' : ' photos');
  u.run.disabled = !n || running();
  const offer = view.resume && !running() && !view.note;
  u.finish.hidden = u.forget.hidden = !offer;
  u.note.textContent = offer ? 'A batch stopped after ' + view.resume.done + ' of ' + photos(view.resume.total) + '.' : view.note;
  u.setup.hidden = !view.setup || view.setup !== view.note;
  u.line.className = 'statusline' + (view.kind ? ' ' + view.kind : '');
  u.line.title = view.out;
  u.findNote.textContent = view.findNote; u.clear.hidden = !view.hits;
  u.pause.hidden = u.cancel.hidden = !running();
  u.pause.textContent = state.job && state.job.status === 'paused' ? 'Resume' : 'Pause';
  const attention = state.files.filter(f => ['review', 'failed'].includes(visibleStatus(f))).length;
  u.review.textContent = 'Review next · ' + attention; u.review.disabled = !attention;
  for (const [value, label, chip] of u.chips) {
    chip.textContent = label + ' · ' + (value === 'all' ? total : state.files.filter(f => visibleStatus(f) === value).length);
    chip.setAttribute('aria-pressed', String(view.filter === value));
  }
  u.queue.hidden = view.filter !== 'attention';
}

function tile(f, i) {
  f.btn = el('button', { type: 'button', on: { click: () => { if (view.sel === f) openPhoto(f); else selectPhoto(f); } } },   // a double click is the two
    f.img = el('img', { alt: '', loading: 'lazy' }),
    el('span', { class: 'cell-name' },
      el('span', { class: 'cell-file' }, f.name),
      f.burst ? el('span', { class: 'burst-label', title: 'Photos taken within two seconds of the next frame' }, 'Sequence') : null));
  f.box = el('input', { type: 'checkbox', checked: f.checked, 'aria-label': 'Include ' + f.name,
    on: { click: e => {
      const checked = e.target.checked, visible = visibleFiles();
      const a = visible.indexOf(state.files[view.anchor]), b = visible.indexOf(f);
      if (e.shiftKey && a >= 0) visible.slice(Math.min(a, b), Math.max(a, b) + 1).forEach(x => { x.checked = checked; });
      else f.checked = checked;
      view.anchor = i; view.form = 'ticked'; scheduleProjectSave(); paintAll();
    } } });
  f.dot = el('span', { class: 'dot' });
  f.recipeLabel = el('small', { class: 'recipe-tile-label' });
  f.flag = el('small',{class:'library-flag'});
  f.cell = el('li', { class: 'cell' }, f.btn, f.box, f.dot, f.recipeLabel, f.flag);
  return f.cell;
}

/* ---- scenes (F68) ---------------------------------------------------------------------------- */
// "Set scene" takes the ticked photos of the view, on every page of it. Edit N photos and Recipes
// take every ticked photo of the folder; here a filter must not reach photos nobody is looking at.
const sceneTargets = () => visibleFiles().filter(f => f.checked);
const photos = n => n + (n === 1 ? ' photo' : ' photos');

// One step in each photo's own history. Returns what Undo needs: the photos that changed.
// ponytail: one updatePhoto per photo, each a search through state.files. Batch it if a folder of
// tens of thousands is slow.
export function setScene(files, scene) {
  const rows = [];
  for (const file of files) {
    const before = JSON.stringify(getPhotoValues(file.path));
    updatePhoto(file.path, { scene: scene || undefined });
    const after = JSON.stringify(getPhotoValues(file.path));
    if (after !== before) rows.push({ path: file.path, before, after });
  }
  return rows;
}

// Steps a photo back only where the bulk change is still its last step: its values are what the
// change left, and the step before them is what the change found. Returns how many went back.
export function undoScene(rows) {
  let count = 0;
  for (const row of rows) {
    if (JSON.stringify(getPhotoValues(row.path)) !== row.after
      || JSON.stringify(getPhoto(row.path).history?.at(-1)) !== row.before) continue;
    undoPhoto(row.path); count++;
  }
  return count;
}

function openSetScene(targets, one) {
  const outside = one ? 0 : state.files.filter(f => f.checked).length - targets.length;
  if (!targets.length || running()) return;
  openSheet('Set scene for ' + photos(targets.length), (body, close) => {
    let choice = null;
    const apply = el('button', { type: 'button', class: 'primary', disabled: true, on: { click: () => {
      const rows = setScene(targets, choice);
      view.undo = rows.length ? rows : null; view.kind = '';
      view.note = !rows.length ? 'Nothing changed: these photos already had that choice.'
        : choice ? 'Scene set to ' + sceneName(choice) + ' for ' + photos(rows.length) + '. The next edit uses it.'
          : 'The scene is detected again for ' + photos(rows.length) + ', from the next edit on.';
      close(); paintAll();
    } } }, 'Apply');
    // No null may reach append(): the page would show it as the word.
    body.append(...[
      el('p', null, (one ? 'For this photo.' : 'For the ticked photos in this view.') + ' The next edit uses the scene; the exports stay as they are until then.'),
      outside ? el('p', { class: 'fine' }, outside + ' more ticked ' + (outside === 1 ? 'photo is' : 'photos are') + ' outside this view and will not change.') : null,
      el('fieldset', { class: 'scene-choices' }, el('legend', null, 'Scene'),
        ...SCENES.map(([value, label]) => el('label', null,
          el('input', { type: 'radio', name: 'set-scene', value, on: { change: () => { choice = value; apply.disabled = false; } } }), ' ' + label))),
      el('p', { class: 'fine hint' }, 'Under Auto the scene chooses the goal. Other styles only tell people, landscape and other photos apart.'),
      apply, el('button', { type: 'button', class: 'line', on: { click: close } }, 'Cancel')].filter(Boolean));
  });
}

function undoSetScene() {
  const rows = view.undo || []; view.undo = null;
  const count = undoScene(rows);
  view.kind = ''; view.note = 'Undone for ' + (count === rows.length ? photos(count) + '.'
    : count + ' of ' + photos(rows.length) + '. The others were changed since and keep their scene.');
  paintAll();
  // The Undo button is hidden now: keep the keyboard where the work is. Set scene is off when no ticked photo is shown, and not on screen in Folder settings.
  (view.ui.setScene.disabled || view.ui.form === 'folder' ? view.ui.tickAll : view.ui.setScene).focus();
}

/* ---- find ------------------------------------------------------------------------------------ */
// A hit is an exported photo or its sidecar; it belongs to the source whose stem it starts with.
const baseOf = p => baseName(p).toLowerCase();

async function runFind(input) {
  const words = input.value.trim().split(/\s+/).filter(Boolean);
  if (!words.length) { clearFind(input); return; }
  view.findNote = 'Looking…'; paintAll();
  try {
    const { hits } = await runTool('find', { folder: exportsDir(), words });
    const names = hits.map(h => baseOf(h.image || h.sidecar));
    const mine = state.files.filter(f => { const s = stemOf(f.name); return names.some(b => b.startsWith(s) && !/[a-z0-9]/.test(b.charAt(s.length))); });
    view.hits = new Set(mine.map(f => f.path));
    view.findNote = mine.length ? mine.length + ' of ' + state.files.length + ' photos' : 'No photo shows all of: ' + words.join(', ');
  } catch (e) { view.hits = null; view.findNote = e.message; }
  paintAll();
}

function clearFind(input) { view.hits = null; view.findNote = ''; if (input) input.value = ''; paintAll(); }

/* ---- the inspector ---------------------------------------------------------------------------- */
function select(options, value, onChange, id) {
  const s = el('select', { id, on: { change: e => onChange(e.target.value) } }, ...options.map(([v, t]) => el('option', { value: v }, t)));
  s.value = value; return s;
}
const field = (label, id, ...kids) => el('div', { class: 'field' }, el('label', { htmlFor: id }, label), ...kids);

function surprise(lookSelect) {
  const first = state.files.find(f => f.checked) || state.files[0];
  openSheet('Surprise me', (body, close) => {
    const note = el('small', null, 'Rendering six looks…'), grid = el('div', { class: 'looks' });
    const more = el('button', { type: 'button', class: 'line', disabled: true }, 'Six more');
    body.append(note, grid, more);
    const run = async () => {
      more.disabled = true; grid.replaceChildren(); note.textContent = 'Rendering six looks…';
      try {
        const o = consented(runOptions()); delete o.edit; delete o.export;
        const j = await api('/variants', { file: first.path, surprise: true, ...o });
        note.textContent = 'Seed ' + j.seed + '. The same seed gives the same six. Click one to use it.';
        (j.looks || []).forEach(name => {
          const v = (j.variants || []).find(x => x.name === name) || {};
          grid.append(el('button', { type: 'button', on: { click: () => {
            if (![...lookSelect.options].some(o => o.value === name)) lookSelect.add(new Option(nice(name), name));
            lookSelect.value = state.look = name; folderSettingsChanged(); close();
          } } }, el('img', { alt: nice(name), src: DATA_IMG.test(v.after) ? v.after : '' }), el('span', null, nice(name)),
          v.needs_review ? el('small', null, 'may need a look on this photo') : null));
        });
      } catch (e) { note.textContent = e.message; }
      more.disabled = false;
    };
    more.addEventListener('click', run); run();
  });
}

function openPhoto(f) {
  const index = state.files.indexOf(f);
  view.last = index; state.reviewQueue = false;
  go('photo', { index });
}

function selectPhoto(f) {
  view.sel = f; view.form = 'photo'; paintAll();
  if (globalThis.matchMedia?.('(max-width: 719px)').matches) view.ui.side.scrollIntoView({ block: 'start' });   // the inspector is under the grid
}

const SHAPE = { waiting: 'Waiting', editing: 'Editing', review: 'Needs review', failed: 'Failed', finished: 'Exported' };
const percent = v => typeof v === 'number' ? Math.round(v * 100) + ' %' : '–';
const light = v => typeof v === 'number' ? v.toFixed(2) : '–';

// What the sidecar beside this export says: undefined while it is read, null when there is no answer.
function whyOf(f) {
  const key = f.exported + '|' + (f.rev || '');
  if (!view.why.has(key)) {
    const cache = view.why; cache.set(key, undefined);
    api('/why?path=' + encodeURIComponent(f.exported)).catch(() => null).then(answer => { cache.set(key, answer); if (cache === view.why) paintAll(); });
  }
  return view.why.get(key);
}

function paintPhoto(f, p) {
  const own = getPhoto(f.path), status = visibleStatus(f);
  const shape = ['review', 'failed'].includes(status) || (running() && ['waiting', 'editing'].includes(status)) ? status : f.exported ? 'finished' : '';
  p.name.textContent = f.name;
  p.ai.textContent = f.exported && AI_WORDS[f.aiStatus] ? AI_WORDS[f.aiStatus] + (f.aiReason ? '. ' + f.aiReason : '') : '';
  p.status.replaceChildren(...(shape ? [el('span', { class: 'dot', data: { status: shape }, 'aria-hidden': 'true' }), SHAPE[shape]] : ['Not edited yet']));
  const line = sceneLine(f, own.scene), why = f.exported ? whyOf(f) : null;
  p.scene.textContent = line ? line.text : '';
  p.confidence.textContent = !line?.pending && typeof why?.confidence === 'number' ? 'Confidence ' + percent(why.confidence) : '';
  // A failure's own error comes first; what an earlier export noted stays apart from it.
  const failedNow = status === 'failed' && f.error;
  const reasons = [...new Set([f.recipeReview, failedNow || why?.review_reason || (['review', 'failed'].includes(status) ? f.error : ''),
    failedNow && why?.review_reason ? 'Earlier export: ' + why.review_reason : ''].filter(Boolean))];
  p.reason.textContent = reasons.join(' · ');
  p.note.textContent = !f.exported ? 'Not exported yet.' : why === undefined ? 'Reading…' : !why ? 'No notes beside this export.'
    : why.lines?.length ? '' : 'No change was noted.';
  p.lines.replaceChildren(...(why?.lines || []).map(t => el('li', null, t)));
  const regions = why?.regions || [], missing = why?.missing || [], colors = regionColors(regions.map(r => r.name));
  p.regions.replaceChildren(...regions.map(r => el('li', null,
    el('span', { class: 'region-dot', style: { background: colors[r.name] }, 'aria-hidden': 'true' }),
    el('span', { class: 'region-name' }, r.name),
    el('span', { class: 'num' }, percent(r.coverage) + ' · brightness ' + light(r.lum) + ' → ' + light(r.lum_after)))));
  p.missing.textContent = missing.length ? 'Looked for and not in this photo: ' + missing.join(', ') : '';
  p.regionBox.hidden = !regions.length && !missing.length;
  const choices = [
    own.style !== undefined && 'Style: ' + (view.styles.find(s => s.id === own.style)?.label || own.style),
    own.scene !== undefined && 'Scene: ' + sceneName(own.scene),
    own.look !== undefined && 'Look: ' + (own.look ? nice(own.look) : 'Default'),
    own.intensity !== undefined && 'Strength: ' + Number(own.intensity).toFixed(2),
    own.reference && 'Reference: ' + baseName(own.reference),
  ].filter(Boolean);
  p.choices.replaceChildren(...choices.map(t => el('li', null, t)));
  p.choiceBox.hidden = !choices.length;
  p.manual.hidden = !own.manual;
}

function paintInspector() {
  const u = view.ui, ticked = state.files.filter(f => f.checked).length;
  const form = view.form === 'photo' && view.sel ? 'photo' : view.form === 'ticked' && ticked ? 'ticked' : 'folder';
  u.form = form;
  u.tabs.ticked.hidden = !ticked; u.tabs.ticked.textContent = ticked + ' ticked';
  u.tabs.photo.hidden = !view.sel; u.tabs.photo.textContent = view.sel ? view.sel.name : '';
  for (const key of ['folder', 'ticked', 'photo']) { u.tabs[key].setAttribute('aria-pressed', String(form === key)); u.forms[key].hidden = form !== key; }
  u.tickedHead.textContent = ticked + ' ticked';
  const host = form === 'photo' ? u.photo.slot : u.tickedSlot;   // one Set scene, in the form that shows
  if (u.sceneRow.parentNode !== host) host.append(u.sceneRow);
  u.setScene.disabled = (form !== 'photo' && !sceneTargets().length) || running();
  u.foot.hidden = form === 'photo'; u.clearTicks.hidden = form !== 'ticked';
  const manual = actOn().filter(f => getPhoto(f.path).manual).length;
  u.manual.hidden = !manual;
  u.manual.textContent = manual + (manual === 1 ? ' of these has Fine-tune work and exports' : ' of these have Fine-tune work and export') + ' only from Photo.';
  u.syncSettings();
  if (form === 'photo') paintPhoto(view.sel, u.photo);
}

function sidePanel(setSceneButton) {
  const side = el('aside', { class: 'side', 'aria-label': 'Inspector' });
  const lookSel = select([['', 'Default']], '', v => { state.look = v; folderSettingsChanged(); }, 'look');
  const genreSel = select([['', 'None']], state.genre, v => { state.genre = v; folderSettingsChanged(); }, 'genre');
  const genreField = field('Kind of photo', 'genre', genreSel); genreField.hidden = true;
  const range = el('input', { type: 'range', id: 'strength', min: 0, max: 2, step: 0.05, value: 0.8 });
  const out = el('span', { class: 'value num' }), reset = el('button', { type: 'button', class: 'link', hidden: true }, 'Reset');
  let dflt = 0.8;
  const paintStrength = () => { out.textContent = Number(range.value).toFixed(2); reset.hidden = state.strength === null;
    for (const n of [range, out]) n.classList.toggle('yours', state.strength !== null); };
  range.addEventListener('input', () => { state.strength = Number(range.value); paintStrength(); folderSettingsChanged(); });
  reset.addEventListener('click', () => { state.strength = null; range.value = dflt; paintStrength(); folderSettingsChanged(); });
  const text = el('textarea', { id: 'runText', rows: 3, value: state.runText, placeholder: 'e.g. darken the sky',
    on: { input: e => { state.runText = e.target.value; folderSettingsChanged(); } } });
  const exportSel = select([['', 'Default']], state.exportPreset, v => { state.exportPreset = v; folderSettingsChanged(); }, 'export');
  const exportField = field('Export as', 'export', exportSel); exportField.hidden = true;

  // Style, read and written as Settings does it: Simple removes the key, and "standard" is never sent.
  const styleSel = select([['standard', 'Simple']], 'standard', v => keep({ key: 'style', default: 'standard' }, v), 'folder-style');
  const consistency = el('div', { class: 'field' });
  const syncSettings = () => {   // Settings can change these over this screen
    const style = state.settings.style || 'standard';
    if (![...styleSel.options].some(o => o.value === style)) styleSel.append(el('option', { value: style }, style));
    styleSel.value = style;
    for (const [key, input] of Object.entries(inputs)) {
      if (input.type === 'checkbox') input.checked = !!(state.settings[key] ?? input.dflt);
      else input.value = state.settings[key] ?? '';
    }
  };
  const inputs = {};
  api('/local-styles').then(({ styles }) => {
    view.styles = styles;
    styleSel.replaceChildren(...styles.map(s => el('option', { value: s.id }, s.label)));
    paintAll();
  }).catch(() => {});

  getSchema().then(sc => {
    const by = Object.fromEntries((sc.settings || []).map(s => [s.key, s]));
    (by.look && by.look.choices || []).forEach(n => lookSel.add(new Option(nice(n), n)));
    lookSel.value = state.look;
    if (by.intensity) { range.min = by.intensity.min; range.max = by.intensity.max; dflt = by.intensity.default; }
    range.value = state.strength === null ? dflt : state.strength; paintStrength();
    if (by.export && by.export.choices) {
      by.export.choices.forEach(n => exportSel.add(new Option(nice(n), n)));
      exportSel.value = state.exportPreset; exportField.hidden = false;
    }
    for (const key of ['consistency', 'consistency_wb']) {
      const s = by[key]; if (!s) continue;
      const node = row(key === 'consistency' ? { ...s, help: '' } : s, 'folder_');
      inputs[key] = node.children[1]; inputs[key].dflt = s.default;
      consistency.append(node);
      if (key === 'consistency' && s.help) consistency.append(el('p', { class: 'fine' }, s.help));
    }
    paintAll();
  }).catch(e => toast('Settings could not be read: ' + e.message));
  api('/genres').then(list => {
    list.filter(g => g.offered).forEach(g => genreSel.add(new Option(nice(g.name), g.name)));
    genreSel.value = state.genre; genreField.hidden = genreSel.options.length < 2;
  }).catch(() => {});

  const recipes = focusPlan => openPhotoPresets({
    getOptions: () => ({ look: state.look, intensity: state.strength === null ? dflt : state.strength, sliders: state.folderSliders || {} }),
    folder: true, focusPlan, repaint: paintAll,
  });
  const button = (label, click, cls = 'line') => el('button', { type: 'button', class: cls, on: { click } }, label);
  const recipeRow = plan => el('div', { class: 'btnrow' }, button('Choose a recipe…', () => recipes(false)), button(plan, () => recipes(true)));
  const show = key => button(key === 'folder' ? 'Folder' : '', () => { view.form = key; paintAll(); });
  const tabs = { folder: show('folder'), ticked: show('ticked'), photo: show('photo') };
  const tickedHead = el('h3'), tickedSlot = el('div');
  const sceneRow = el('div', { class: 'btnrow' }, setSceneButton);
  const heading = text => el('h4', null, text);
  const p = { name: el('h3', { class: 'mono' }), status: el('p', { class: 'inspect-status' }), scene: el('p', { class: 'inspect-scene' }),
    confidence: el('p', { class: 'fine num' }), slot: el('div'), reason: el('p', { class: 'inspect-reason' }), note: el('p', { class: 'fine' }),
    ai: el('p', { class: 'inspect-ai' }), lines: el('ul', { class: 'inspect-lines' }), regions: el('ul', { class: 'inspect-regions' }), missing: el('p', { class: 'fine' }),
    choices: el('ul', { class: 'inspect-lines' }), manual: el('p', { hidden: true }, 'This photo has Fine-tune work. It exports only from Photo.') };
  p.regionBox = el('section', null, heading('Regions found'), p.regions, p.missing);
  p.choiceBox = el('section', null, heading('This photo’s own choices'), p.choices);
  const forms = {
    folder: el('div', { class: 'inspect-form' }, el('h3', null, 'Folder settings'),
      field('Style', 'folder-style', styleSel),
      genreField,
      field('Look', 'look', lookSel),
      el('div', { class: 'field' }, el('div', { class: 'row' }, el('label', { htmlFor: 'strength' }, 'Strength'), out, reset), range),
      button('Surprise me', () => surprise(lookSel), 'link'),
      field('Changes for every photo', 'runText', text),
      el('div', { class: 'field' }, el('span', { class: 'label' }, 'Recipes'), recipeRow('Plan a mixed folder')),
      consistency,
      exportField,
      el('small', null, 'to AutoEdit Exports')),
    ticked: el('div', { class: 'inspect-form' }, tickedHead, tickedSlot, recipeRow('Plan')),
    photo: el('div', { class: 'inspect-form' }, p.name, p.status, button('Open as a photo', () => openPhoto(view.sel)),
      el('section', null, heading('Scene'), p.scene, p.confidence, p.slot),
      el('section', null, heading('Why it looks like this'), p.reason, p.ai, p.note, p.lines),
      p.regionBox, p.choiceBox, p.manual),
  };
  const run = button('Edit photos', editPhotos, 'primary');
  const manual = el('p', { class: 'fine', hidden: true });
  const clearTicks = button('Clear', () => { state.files.forEach(f => { f.checked = false; }); scheduleProjectSave(); paintAll(); tabs.folder.focus(); }, 'link');
  const foot = el('div', { class: 'inspect-form' }, manual, run, clearTicks);
  side.append(el('div', { class: 'chips inspect-tabs', role: 'group', 'aria-label': 'Inspector shows' }, tabs.folder, tabs.ticked, tabs.photo),
    forms.folder, forms.ticked, forms.photo, foot);
  return { side, run, tabs, forms, foot, manual, clearTicks, tickedHead, tickedSlot, sceneRow, photo: p, syncSettings };
}

/* ---- the screen ------------------------------------------------------------------------------ */
export const folder = {
  mount(root) {
    view.stamp = Date.now();   // thumbnails of exports are cached for an hour, and Photo may have exported since
    const findBox = el('input', { type: 'search', placeholder: 'Find by what is in the photos', title: 'Words from what the photos show, then Enter', 'aria-label': 'Find',
      on: { keydown: e => { if (e.key === 'Enter') runFind(e.target); } } });
    setBar(el('span', { class: 'title mono' }, baseName(state.dir) + ' · ' + photos(state.files.length)));
    const button = (label, click, attrs) => el('button', { type: 'button', class: 'line', ...attrs, on: { click } }, label);
    const tick = (files, checked) => { files.forEach(f => { f.checked = checked; }); scheduleProjectSave(); paintAll(); };
    const tickAll = button('Tick all in view', () => { view.form = 'ticked'; tick(visibleFiles().filter(f => !f.companion), true); });
    const organize=button('Organize…',async()=>{
      try{
        const {library,matches}=await import('./library.js');
        if(!view.ui)return;
        function paint(filter){
          if(filter!==undefined){view.collection=filter?{matches,filter}:null;view.page=0;}
          organize.textContent=view.collection?'Collection…':'Organize…';paintAll();
        }
        library({el,api,openSheet,store,state,filter:view.collection?.filter,paint,thumbUrl,baseName,joinPath,
          scheduleProjectSave,getPhoto,updatePhoto,runTool,selected:view.sel,request:f=>{
            const own=getPhoto(f.path), list=loadEntries(f.path);
            const opts={...runOptions(),file:f.path,photo_edit:textOf(list),photo_marks:marksOf(list),
              photo_settings:own.sliders??state.folderSliders,photo_base:own.base,...(hideRequest(f.path)||{}),
              decider:'rules',allow_cloud:false,local_only:true,translator:'off'};
            for(const key of ['style','scene','look','intensity','neutral','reference','reference_strength',
              'region_settings','mask_refinements','mask_layers','control_locks','photo_geometry','edit_steps'])
              if(own[key]!==undefined)opts[key]=own[key];
            return opts;
          }});
      }catch(e){toast(e.message);}
    });
    const ticked = el('span', { class: 'num', role: 'status' });
    const untick = button('Clear', () => { tick(state.files, false); tickAll.focus(); }, { class: 'link', 'aria-label': 'Clear ticks' });
    const show = value => { view.filter = value; view.page = 0; paintAll(); };
    const chips = [['all', 'All'], ['review', 'Needs review'], ['failed', 'Failed']]
      .map(([value, label]) => [value, label, button(label, () => show(value))]);
    const queue = button('Review queue ×', () => { show('all'); chips[0][2].focus(); });
    const edited = value => { view.edited = value; paintAll(); };
    const original = button('Original', () => edited(false)), edit = button('Edited', () => edited(true));
    const review = el('button', { type: 'button', class: 'line', on: { click: () => {
      const index = state.files.findIndex(f => ['review', 'failed'].includes(visibleStatus(f)));
      if (index >= 0) { view.filter = 'attention'; view.last = index; state.reviewQueue = true; go('photo', { index }); }
    } } }, 'Review next');
    const groups = new Map();
    state.files.filter(f => f.burst).forEach(f => groups.set(f.burst, (groups.get(f.burst) || 0) + 1));
    const burst = select([['', 'All photos'], ...[...groups].map(([key, n], index) => [key, 'Time group ' + (index + 1) + ' · ' + n + ' photos'])],
      view.burst, value => { view.burst = value; view.page = 0; paintAll(); }, 'burst');
    const burstControl = el('div', { class: 'burst-control', hidden: !groups.size }, el('label', { htmlFor: 'burst' }, 'Sequence'), burst);
    const note = el('span', { class: 'grow', role: 'status' });
    const findNote = el('span', { class: 'findnote', role: 'status' });
    const clear = el('button', { type: 'button', class: 'link', hidden: true, 'aria-label': 'Clear find', on: { click: () => clearFind(findBox) } }, 'Clear');
    const pause = el('button', { type: 'button', hidden: true, on: { click: () => control(state.job.status === 'paused' ? 'resume' : 'pause') } }, 'Pause');
    const cancel = el('button', { type: 'button', hidden: true, on: { click: () => control('cancel') } }, 'Cancel');
    const setup = el('button', { type: 'button', hidden: true, on: { click: () => openSettings('setup') } }, 'Set up object selection');
    const undo = el('button', { type: 'button', hidden: true, 'aria-label': 'Undo set scene', on: { click: undoSetScene } }, 'Undo');
    const finish = el('button', { type: 'button', hidden: true, on: { click: finishBatch } }, 'Finish it');
    const forget = el('button', { type: 'button', hidden: true, on: { click: forgetBatch } }, 'Forget it');
    const showExports = button('Show exports', () => runTool('reveal', { path: view.out || exportsDir() }).catch(e => toast(e.message)), { hidden: true });
    const outName = el('span', { class: 'mono', hidden: true });
    const line = el('div', { class: 'statusline' }, note, setup, undo, finish, forget, pause, cancel, showExports, outName);
    const setSceneButton = el('button', { type: 'button', class: 'line', on: { click: () => {
      const one = view.ui.form === 'photo';
      openSetScene(one ? [view.sel] : sceneTargets(), one);
    } } }, 'Set scene');
    const scene = el('select', { id: 'scene-filter' });
    scene.addEventListener('change', () => { view.scene = scene.value; view.page = 0; paintAll(); });
    const sceneField = el('span', { class: 'scene-filter', hidden: true }, el('label', { htmlFor: 'scene-filter' }, 'Scene'), scene);
    const grid = el('ul', { class: 'grid', 'aria-label': 'Photos' });
    const empty = el('p', { class: 'grid-empty', hidden: true }, 'No photos match this view. Choose All and All scenes to see your folder.');
    const pageText = el('span', { class: 'num', 'aria-live': 'polite' });
    const changePage = delta => { view.page += delta; paintAll(); grid.scrollIntoView({ block: 'start' }); };
    const prev = el('button', { type: 'button', class: 'line', on: { click: () => changePage(-1) } }, 'Previous page');
    const next = el('button', { type: 'button', class: 'line', on: { click: () => changePage(1) } }, 'Next page');
    const pager = el('nav', { class: 'grid-pages', 'aria-label': 'Photo pages' }, prev, pageText, next);
    const inspector = sidePanel(setSceneButton), { side } = inspector;
    root.append(el('div', { class: 'folder' },
      el('div', { class: 'main' },
        el('div', { class: 'tools' }, tickAll, ticked, untick, organize,
          el('span', { class: 'chips', role: 'group', 'aria-label': 'Show' }, ...chips.map(c => c[2]), queue),
          sceneField, burstControl, el('span', { class: 'find' }, findBox, findNote, clear),
          el('span', { class: 'chips', role: 'group', 'aria-label': 'Pictures' }, original, edit),
          review),
        grid, empty, pager),
      side, line));
    view.ui = { ...inspector, tickAll, ticked, untick, chips, queue, original, edit, show: showExports, outName, note, line, pause, cancel, findNote, clear, review, grid, empty, pageText, prev, next, pager,
      setScene: setSceneButton, setup, undo, scene, sceneField, finish, forget };
    view.why = new Map();   // Photo may have exported since
    if (!view.watching) { view.watching = true; document.querySelector('#sheet').addEventListener('close', () => paintAll()); }
    paintAll();
  },
  focus() {   // back from a photo: the tile it came from; else the first one shown
    const previous = state.files[view.last];
    const shown = visibleFiles(), position = shown.indexOf(previous);
    if (position >= 0 && Math.floor(position / PAGE_SIZE) !== view.page) { view.page = Math.floor(position / PAGE_SIZE); paintAll(); }
    const f = previous?.btn ? previous : shown.find(x => x.btn);   // in the order shown: a Scene view sorts
    if (f) f.btn.focus();
  },
  unmount() { scheduleProjectSave(); view.ui = null; },
  key(e) {
    if (view.sel && !e.metaKey && !e.ctrlKey && !e.altKey && !e.isComposing &&
        !/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName) && /^[0-5pxu]$/i.test(e.key)) {
      if (/^[0-5]$/.test(e.key)) view.sel.rating=+e.key;
      else view.sel.pick=({p:'Pick',x:'Reject',u:''})[e.key.toLowerCase()];
      e.preventDefault();scheduleProjectSave();paintAll();return true;
    }
    if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') { e.preventDefault(); if (view.ui?.form !== 'photo') editPhotos(); return true; }   // no run button in the photo form
    // Esc clears the selection before it goes up a level; in a field it only leaves the field.
    if (e.key === 'Escape' && view.ui?.form === 'photo' && (e.target.type === 'checkbox' || !/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName))) {
      const f = view.sel; view.sel = null; view.form = state.files.some(x => x.checked) ? 'ticked' : 'folder';
      paintAll(); f.btn?.focus(); return true;
    }
    return false;
  },
};
