// Projects, and the "Edit a folder automatically" sheet. Its run uses the same local pipeline as Run AI Edit on Photo.
import { el, api, go, state, setBar, baseName, joinPath, thumbUrl, toast, openSheet, closeSheet } from './main.js';
import { openFolderDialog, openPhotoDialog, openSample, loadFolderPath, folderOpening, recents, running, followJob, forgetResume, onBatchChange } from './folder.js';
import { openSettings } from './settings.js';
import { readinessCard } from './workflow.js';
import { runTool } from './tools.js';
import { sceneName } from './scenes.js';

const button = (label, action, cls = 'line', disabled = false, attrs = {}) =>
  el('button', { type: 'button', class: cls, disabled, ...attrs, on: { click: action } }, label);

/* ---- Projects: the start screen ---------------------------------------------------------------- */
const UNREADABLE = 'AutoEdit cannot read this folder now. After a restart it needs the folder chosen again.';
// A thumbnail is cached for an hour: a card must ask again after a restart, when the folder is not approved.
const SESSION = Date.now();
const picture = (path, px, onError) =>
  el('img', { alt: '', loading: 'lazy', src: thumbUrl(path, px) + '&s=' + SESSION, on: { error: onError } });

function projectCard(r) {
  const s = r.summary && typeof r.summary === 'object' ? r.summary : null;
  const thumbs = Array.isArray(s?.thumbs) ? s.thumbs.slice(0, 3) : [];
  const counts = [r.count + (r.count === 1 ? ' photo' : ' photos'), s?.raw && s.raw + ' raw', s?.review && s.review + ' to review',
    s?.failed && s.failed + ' failed', s && r.count > s.edited && (r.count - s.edited) + ' not edited yet'];
  const scenes = [...Object.entries(s?.scenes || {}).map(([scene, n]) => sceneName(scene) + ' ' + n), s?.unsure && s.unsure + ' unsure'];
  // Every card has the same buttons, so each one's name says which folder.
  const named = (label, action) => button(label, action, 'line', false, { 'aria-label': label + ': ' + r.name });
  let missing = false;   // the folder cannot be read now: the button asks for it again
  const open = named('Open project', () => missing ? openFolderDialog() : loadFolderPath(r.path));
  const more = s ? [
    typeof s.last === 'string' && s.last ? named('Continue with ' + baseName(s.last), () => loadFolderPath(r.path, { photo: s.last })) : null,
    named('Show folder', () => runTool('reveal', { path: r.path }).catch(e => toast(e.message))),
  ].filter(Boolean) : [];
  // A 403 after a restart and a folder that has moved look the same from here.
  const mosaic = thumbs.length ? el('div', { class: 'mosaic' }, ...thumbs.map((path, i) => picture(path, 320, i ? undefined : () => {
    mosaic.replaceChildren(el('p', { class: 'fine' }, UNREADABLE)); mosaic.className = '';
    missing = true; open.textContent = 'Choose folder again';
    open.setAttribute('aria-label', 'Choose folder again: ' + r.name);
    for (const b of more) b.hidden = true;
  }))) : null;
  return el('li', { class: 'project-card' }, mosaic, el('h3', null, r.name),
    el('p', { class: 'num' }, counts.filter(Boolean).join(' · ')),
    scenes.some(Boolean) ? el('p', { class: 'fine' }, scenes.filter(Boolean).join(' · ')) : null,
    el('div', { class: 'btnrow' }, open, ...more));
}

const cloudLine = el('p', { class: 'fine' });
function paintCloud() {   // the pill's condition
  cloudLine.textContent = 'Cloud: ' + (state.settings.decider === 'llm' && state.settings.allow_cloud
    ? 'Cloud refine is on in Settings.' : 'Off. Nothing leaves this computer.') + ' Ask Gemini sends only when you ask.';
}
let watching = false;

export const home = {
  mount(root) {
    setBar(el('span', { class: 'title' }, 'Projects'));
    const recent = recents();
    const editor = el('p', { class: 'fine' }, 'Fine-tune editor: checking…');
    api('/editor/status').then(s => {
      editor.textContent = 'Fine-tune editor: ' + (s.ready ? 'LightCraft ' + s.version + ', ready'
        : 'Not on this computer yet. Fine-tune offers the download' + (s.download_mb ? ', about ' + s.download_mb + ' MB,' : '') + ' the first time.');
    }).catch(() => { editor.textContent = 'Fine-tune editor: status unavailable'; });
    paintCloud();
    if (!watching) { watching = true; document.querySelector('#sheet').addEventListener('close', paintCloud); }
    const last = recent.filter(r => typeof r.summary?.last === 'string' && r.summary.last);
    const main = el('div', { class: 'projects-main', on: {
      dragover: e => { if (Array.from(e.dataTransfer?.types || []).includes('Files')) e.currentTarget.classList.add('dragging'); },
      dragleave: e => { if (!e.currentTarget.contains(e.relatedTarget)) e.currentTarget.classList.remove('dragging'); },
      drop: e => e.currentTarget.classList.remove('dragging'),   // the window opens it
    } },
    el('h1', null, 'Projects'),
    recent.length ? el('ul', { class: 'project-list' }, ...recent.map(projectCard))
      : el('p', null, 'Folders you open show here.'),
    last.length ? el('section', null, el('h2', null, 'Recent photos'), el('div', { class: 'recent-photos' },
      ...last.map(r => {
        const path = r.summary.last, tile = button([picture(path, 160, () => tile.children[0].remove()), el('span', null, baseName(path))],
          () => loadFolderPath(r.path, { photo: path }), 'line');
        return tile;
      }))) : null,
    el('div', { class: 'sample-card' }, button('Try a sample set', openSample)));
    root.append(el('div', { class: 'projects' },
      el('aside', { class: 'projects-side', 'aria-label': 'Open, and this computer' },
        button('Open folder…', () => openFolderDialog(), 'primary'),
        button('Open photo…', openPhotoDialog),
        button('Edit a folder automatically…', openAutomatic),
        el('h2', null, 'This computer'),
        readinessCard(() => openSettings('setup')), editor, cloudLine),
      main));
  },
};

/* ---- "Edit a folder automatically…": a sheet. Folder follows its run. -------------------------- */
const WHERE = 'Exports go to AutoEdit Exports › Automatic, with the date and time, in this folder. Originals are never changed.';
let panel = null, selection = null, pending = '', error = '';
let unfinished = null;   // a batch of the chosen folder that an earlier run left unfinished (F74)
let styles = [], style = 'standard', styleRequest = null, styleError = '';
const photoCount = n => n + (n === 1 ? ' photo' : ' photos');
const keyed = (label, action, cls = 'line', disabled = false) => button(label, action, cls, disabled, { data: { key: label } });
// Closed, or opened again, since `mine` was made: nothing may start from it.
const gone = mine => panel !== mine || mine.parentNode?.parentNode?.open === false;
// The chosen folder is opened before anything runs in it, so the run uses its saved Settings.
const opened = async entry => entry.dir === state.dir || !!await loadFolderPath(entry.dir);

function previewStrip(rows) {
  const single = rows.length === 1;
  return el('div', { class: 'automatic-thumbs' + (single ? ' single-original' : '') },
    ...rows.slice(0, 6).map(row => el('img', {
      src: thumbUrl(row.thumb || row.path, single ? 960 : 320), alt: 'Original ' + baseName(row.path), loading: 'lazy' })));
}

function referenceFor(entry) {
  return entry.reference ?? state.settings.reference;
}

async function chooseReference() {
  if (!selection || pending) return;
  const entry = selection;
  entry.referenceOpen = true;
  pending = 'Choosing reference…'; error = ''; paint();
  try {
    const { path } = await api('/pick?kind=file', {});
    if (path && entry === selection) entry.reference = path;
  } catch (err) { if (entry === selection) error = err.message; }
  finally { pending = ''; paint(); }
}

function referenceControl(entry) {
  const path = referenceFor(entry);
  const filename = el('span', null, path ? ' · ' + baseName(path) : '');
  const remove = keyed('Remove reference', () => {
    entry.reference = ''; entry.referenceOpen = true; paint();
  }, 'link', !!pending);
  remove.hidden = !path;
  return el('details', { class: 'automatic-reference', open: entry.referenceOpen,
    on: { toggle: e => {
      if (!e.currentTarget.isConnected) return;
      entry.referenceOpen = e.currentTarget.open;
      const current = referenceFor(entry);
      filename.textContent = current ? ' · ' + baseName(current) : '';
      remove.hidden = !current;
    } } },
    el('summary', null, 'Match a reference photo', filename),
    el('div', { class: 'automatic-actions' }, keyed('Choose reference', chooseReference, 'line', !!pending), remove));
}

// What the sheet would edit. A stopped run of that folder is offered beside it.
async function pickSelection(next) {
  selection = next; unfinished = null; paint();
  if (!next) return;
  try {
    const { batches } = await api('/batches?dir=' + encodeURIComponent(next.dir));
    if (next === selection) { unfinished = batches[0] || null; paint(); }
  } catch (_) { /* no offer is no harm */ }
}

async function choose(kind) {
  if (pending) return;
  const mine = panel;
  pending = 'Opening…'; error = ''; paint();
  let next;
  try {
    const path = kind === 'sample' ? (await api('/sample', {})).dir : (await api('/pick?kind=' + kind, {})).path;
    if (!path) return;
    if (kind === 'file') {
      const slash = Math.max(path.lastIndexOf('/'), path.lastIndexOf('\\'));
      next = { label: baseName(path), dir: path.slice(0, slash) || '/', files: [{ path }] };
    } else {
      const groups = await api('/groups?dir=' + encodeURIComponent(path));
      const files = groups.map(g => ({ path: joinPath(path, g.raw || g.pixel), thumb: joinPath(path, g.pixel || g.raw) }));
      next = files.length ? { label: baseName(path), dir: path, files } : null;
      if (!files.length) error = 'There are no supported photos in this folder.';
    }
    if (panel === mine) await pickSelection(next);
    loadStyles();
  } catch (err) { error = err.message; }
  finally { pending = ''; paint(); }
}

const OPENING = 'A folder is opening. Try again in a moment.';
// Starts or resumes a run in the chosen folder and hands it to Folder.
async function run(request) {
  if (!selection || pending || running() || state.starting) return;
  if (folderOpening()) { toast(OPENING); return; }
  const mine = panel, entry = selection, alreadyOpen = entry.dir === state.dir;
  pending = 'Starting export…'; error = ''; paint();
  const mark = {};
  try {
    if (!await opened(entry) || gone(mine)) return;
    // Folder stays this folder until /jobs answers, also when the sheet is closed, or closed and opened again.
    if (folderOpening()) { error = OPENING; return; }   // another open began meanwhile: its answer would drop this job
    state.starting = mark;
    const started = Date.now(), snapshot = await request(entry);
    if (state.dir !== entry.dir) return;
    if (!gone(mine)) closeSheet();
    followJob(snapshot, started);
    if (alreadyOpen) go('folder');   // opening a folder goes there by itself
  } catch (err) { error = err.message; }
  finally { if (state.starting === mark) state.starting = null; pending = ''; paint(); }
}

const startJob = () => run(entry => {
  const stamp = new Date().toISOString().replaceAll(':', '-');
  const out = joinPath(entry.dir, 'AutoEdit Exports/Automatic ' + stamp + ' ' + crypto.getRandomValues(new Uint32Array(1))[0].toString(16));
  const options = { consistent:style === 'auto', ...state.settings, backend: state.finder, input_dir: entry.dir,
    files: entry.files.map(f => f.path), out_dir: out, local_only: true, style,
    translator: 'off', decider: 'rules', allow_cloud: false };
  const reference = referenceFor(entry);
  if (reference) options.reference = reference;
  else delete options.reference;
  return api('/jobs', options);
});

function finishJob() {
  const out = unfinished?.out_dir;
  if (out) return run(() => api('/batches/resume', { out_dir: out }));
}

async function forgetJob() {
  if (!unfinished || pending) return;
  const out = unfinished.out_dir;
  try { await api('/batches/forget', { out_dir: out }); unfinished = null; forgetResume(out); }
  catch (err) { error = err.message; }
  paint();
}

function unfinishedOffer() {
  return unfinished ? el('div', { class: 'automatic-unfinished' },
    el('p', null, 'An export of this folder stopped after ' + unfinished.done + ' of ' + photoCount(unfinished.total) + '.'),
    el('div', { class: 'automatic-actions' }, keyed('Finish it', finishJob, 'line', !!pending || running() || !!state.starting),
      keyed('Forget it', forgetJob, 'line', !!pending))) : null;
}

async function loadStyles() {
  if (styleRequest) return;
  styleError = '';
  try {
    styleRequest = api('/local-styles');
    const catalog = await styleRequest;
    if (!catalog.styles?.some(entry => entry.id === 'standard')) throw new Error();
    styles = catalog.styles;
    if (!styles.some(entry => entry.id === style)) style = 'standard';
  } catch (_) { styles = []; style = 'standard'; styleError = 'AI edit styles could not be loaded.'; }
  finally { styleRequest = null; paint(); }
}

function styleControl() {
  const select = el('select', { id: 'automatic-style', disabled: !!pending || !styles.length, data: { key: 'style' },
    on: { change: e => { style = e.target.value; } } },
    ...styles.map(entry => el('option', { value: entry.id }, entry.label)));
  select.value = style;
  return styles.length ? el('label', { class: 'automatic-style', htmlFor: select.id }, 'Style', select) :
    styleError ? el('div', { role: 'status' }, 'Simple is available. ', keyed('Reload styles', loadStyles, 'link')) :
      el('span', { role: 'status' }, 'Loading local styles…');
}

function paint() {
  if (!panel || panel.isConnected === false) return;
  // A repaint keeps the keyboard's place: the control with the same data-key gets the focus back.
  const active = typeof document === 'undefined' ? null : document.activeElement;
  const key = active && panel.contains?.(active) ? active.getAttribute('data-key') : null;
  const busy = running(), count = selection?.files.length || 0;
  panel.replaceChildren(...[
    el('div', { class: 'automatic-actions' },
      keyed('Choose folder', () => choose('folder'), 'line', !!pending),
      keyed('Choose photo', () => choose('file'), 'line', !!pending),
      keyed('Try a sample set', () => choose('sample'), 'line', !!pending)),
    selection ? el('div', { class: 'automatic-selection' },
      el('h3', null, selection.label), el('p', null, photoCount(count)), previewStrip(selection.files),
      el('ul', { class: 'automatic-names mono', tabIndex: 0, 'aria-label': 'Originals' },
        ...selection.files.map(f => el('li', null, baseName(f.path))))) : null,
    styleControl(),
    selection ? referenceControl(selection) : null,
    el('p', { class: 'fine' }, WHERE),
    unfinishedOffer(),
    busy ? el('p', { role: 'status' }, 'A batch is running. Cancel or finish it first.') : null,
    pending ? el('p', { role: 'status' }, pending) : null,
    error ? el('p', { role: 'status', class: 'automatic-message' }, error) : null,
    el('div', { class: 'automatic-actions' }, keyed('Cancel', closeSheet),
      keyed('Run AI Edit & export', startJob, 'primary', !count || !!pending || busy || !!state.starting))].filter(Boolean));
  if (key) for (const node of panel.querySelectorAll('[data-key]')) if (node.getAttribute('data-key') === key) { node.focus(); break; }
}

export function openAutomatic() {
  onBatchChange(paint);
  pending = ''; error = '';
  openSheet('Edit a folder automatically', body => { panel = el('div', { class: 'automatic-sheet' }); body.append(panel); });
  const files = state.files.filter(f => !f.companion).map(({ path, thumb }) => ({ path, thumb }));
  pickSelection(state.dir && files.length ? { label: baseName(state.dir), dir: state.dir, files } : null);
  loadStyles();
}
