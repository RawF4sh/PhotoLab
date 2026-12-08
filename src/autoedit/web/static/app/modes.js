// Automatic exports use the same local pipeline as Run AI Edit in the photo editor.
import { el, api, go, state, setBar, backButton, gearButton, baseName, joinPath, thumbUrl, toast } from './main.js';
import { runTool } from './tools.js';
import { noteScene, sceneLine, sceneOptions, isUnsure, unsureFirst } from './scenes.js';

const button = (label, action, cls = 'line', disabled = false, attrs = {}) =>
  el('button', { type: 'button', class: cls, disabled, ...attrs, on: { click: action } }, label);

export const home = {
  mount(root) {
    setBar(el('span', { class: 'title grow' }, 'AutoEdit'), button('Guided workspace', () => go('workspace'), 'link'));
    root.append(el('section', { class: 'mode-home' }, el('h1', null, 'How would you like to edit?'),
      el('nav', { class: 'mode-choices', 'aria-label': 'Editing mode' },
        el('a', { href: '#/automatic', class: 'mode-choice auto-choice' },
          el('span', { class: 'mode-glyph', 'aria-hidden': 'true' }, '✦'), 'Automatic edit'),
        el('a', { href: '#/editor', class: 'mode-choice' },
          el('span', { class: 'mode-glyph manual-glyph', 'aria-hidden': 'true' }, '◩'), 'Photo editor'))));
  },
};

const receiptKey = 'autoedit.automatic.job';
let jobId;
try { jobId = sessionStorage.getItem(receiptKey); } catch (_) { /* Storage is optional. */ }
let panel = null, selection = null, snapshot = null, pending = '', error = '', timer = 0, generation = 0;
let cancelling = false;
const SHOWN = 12;
let shown = SHOWN;
const before = new Set(), whyOf = new Map();   // whyOf: export path -> {open, lines, error}
const opened = new Set();   // the result screen's open <details>, by name: a tile's click repaints the screen
const keepOpen = key => ({ open: opened.has(key), on: { toggle: e => {
  if (e.currentTarget.isConnected) { if (e.currentTarget.open) opened.add(key); else opened.delete(key); } } } });
let unfinished = null;   // a batch of the chosen folder that an earlier run left unfinished (F74)
let styles = [], style = 'standard', styleRequest = null, styleError = '';
const finished = s => s && ['done', 'error', 'cancelled'].includes(s.status);
const photoCount = n => n + (n === 1 ? ' photo' : ' photos');

function remember(id) {
  jobId = id;
  try {
    if (id) sessionStorage.setItem(receiptKey, id);
    else sessionStorage.removeItem(receiptKey);
  } catch (_) { /* The current page can still track the export. */ }
}

function previewStrip(rows, original = false) {
  const single = original && rows.length === 1;
  return el('div', { class: 'automatic-thumbs' + (single ? ' single-original' : '') },
    ...rows.slice(0, 6).map(row => el('img', {
      src: thumbUrl(row.thumb || row.path, single ? 960 : 320),
      alt: (original ? 'Original ' : 'Edited ') + baseName(row.path), loading: 'lazy' })));
}

function referenceFor(entry) {
  return entry.reference ?? state.settings.reference;
}

async function chooseReference() {
  if (!selection || pending || jobId) return;
  const entry = selection, turn = generation;
  entry.referenceOpen = true;
  pending = 'Choosing reference…'; error = ''; paint();
  try {
    const { path } = await api('/pick?kind=file', {});
    if (path && entry === selection && generation === turn) entry.reference = path;
  } catch (err) { if (entry === selection && generation === turn) error = err.message; }
  finally { pending = ''; paint(); }
}

function referenceControl(entry) {
  const path = referenceFor(entry);
  const filename = el('span', { class: 'automatic-reference-name' }, path ? ' · ' + baseName(path) : '');
  const remove = button('Remove reference', () => {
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
    el('div', { class: 'automatic-actions' }, button('Choose reference', chooseReference, 'line', !!pending), remove));
}

async function choose(kind) {
  if (pending || jobId) return;
  pending = 'Opening…'; error = ''; paint();
  const turn = generation;
  try {
    const path = kind === 'sample' ? (await api('/sample', {})).dir : (await api('/pick?kind=' + kind, {})).path;
    if (!path) return;
    if (kind === 'file') {
      const slash = Math.max(path.lastIndexOf('/'), path.lastIndexOf('\\'));
      const dir = path.slice(0, slash + 1);
      selection = { label: baseName(path), dir, files: [{ path }] };
    } else {
      const groups = await api('/groups?dir=' + encodeURIComponent(path));
      const files = groups.map(g => ({ path: joinPath(path, g.raw || g.pixel), thumb: joinPath(path, g.pixel || g.raw) }));
      selection = files.length ? { label: baseName(path), dir: path, files } : null;
      if (!files.length) error = 'There are no supported photos in this folder.';
    }
    unfinished = null;
    loadStyles();
    if (selection) {
      const entry = selection;
      try {
        const { batches } = await api('/batches?dir=' + encodeURIComponent(entry.dir));
        if (entry === selection && generation === turn) unfinished = batches[0] || null;
      } catch (_) { /* no offer is no harm */ }
    }
  } catch (err) { error = err.message; }
  finally { pending = ''; paint(); }
}

async function finishJob() {
  if (!unfinished || pending || jobId) return;
  pending = 'Starting export…'; error = ''; paint();
  try {
    snapshot = await api('/batches/resume', { out_dir: unfinished.out_dir });
    unfinished = null;
    remember(snapshot.id);
  } catch (err) { error = err.message; }
  finally { pending = ''; paint(); }
  schedulePoll();
}

async function forgetJob() {
  if (!unfinished || pending) return;
  try { await api('/batches/forget', { out_dir: unfinished.out_dir }); unfinished = null; }
  catch (err) { error = err.message; }
  paint();
}

function unfinishedOffer() {
  return unfinished ? el('div', { class: 'automatic-unfinished' },
    el('p', null, 'An export of this folder stopped after ' + unfinished.done + ' of ' + photoCount(unfinished.total) + '.'),
    el('div', { class: 'automatic-actions' }, button('Finish it', finishJob, 'primary', !!pending),
      button('Forget it', forgetJob, 'line', !!pending))) : null;
}

async function startJob() {
  if (!selection || pending || jobId) return;
  pending = 'Starting export…'; error = ''; paint();
  try {
    const stamp = new Date().toISOString().replaceAll(':', '-');
    const out = joinPath(selection.dir, 'AutoEdit Exports/Automatic ' + stamp + ' ' + crypto.getRandomValues(new Uint32Array(1))[0].toString(16));
    const options = { consistent:style === 'auto', ...state.settings, backend: state.finder, input_dir: selection.dir,
      files: selection.files.map(f => f.path), out_dir: out, local_only: true, style,
      translator: 'off', decider: 'rules', allow_cloud: false };
    const reference = referenceFor(selection);
    if (reference) options.reference = reference;
    else delete options.reference;
    snapshot = await api('/jobs', options);
    remember(snapshot.id);
  } catch (err) { error = err.message; }
  finally { pending = ''; paint(); }
  schedulePoll();
}

function schedulePoll() {
  clearTimeout(timer);
  if (panel && jobId && !finished(snapshot)) timer = setTimeout(refresh, 1200);
}

async function refresh() {
  const id = jobId, turn = ++generation;
  if (!panel || !id) return;
  clearTimeout(timer);
  try {
    const next = await api('/jobs/' + encodeURIComponent(id));
    if (!panel || generation !== turn || jobId !== id) return;
    const changed = !snapshot || snapshot.status !== next.status || snapshot.processed !== next.processed || !!error;
    snapshot = next; error = '';
    if (changed) paint();
  } catch (err) {
    if (!panel || generation !== turn || jobId !== id) return;
    if (err.status === 404) {
      remember(null); snapshot = null; cancelling = false;
      error = 'AutoEdit closed after this export started. If it did not finish, choose the folder again to finish it.';
    } else error = 'Reconnecting to the export…';
    paint();
  }
  if (generation === turn) schedulePoll();
}

async function cancelJob() {
  if (!jobId || cancelling || finished(snapshot)) return;
  cancelling = true; paint();
  try {
    await api('/jobs/' + encodeURIComponent(jobId) + '/control', { action: 'cancel' });
    await refresh();
  } catch (err) { cancelling = false; error = err.message; paint(); }
}

function reset() {
  clearTimeout(timer); generation++; remember(null);
  snapshot = null; selection = null; unfinished = null; cancelling = false; error = ''; shown = SHOWN; before.clear(); whyOf.clear(); opened.clear(); paint();
  loadStyles();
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

function exportControls() {
  const count = selection?.files.length || 0;
  const select = el('select', { id: 'automatic-style', disabled: !!pending || !styles.length,
    on: { change: e => { style = e.target.value; } } },
    ...styles.map(entry => el('option', { value: entry.id }, entry.label)));
  select.value = style;
  return el('div', { class: 'automatic-controls' },
    styles.length ? el('label', { class: 'automatic-style', htmlFor: select.id }, 'Local style', select) :
      styleError ? el('div', { role: 'status' }, 'Simple is available. ', button('Reload styles', loadStyles, 'link')) :
        el('span', { role: 'status' }, 'Loading local styles…'),
    selection ? referenceControl(selection) : null,
    button('Run AI Edit & export', startJob, 'primary', !count || !!pending));
}

function aiReceipt(items) {
  const exported = items.filter(i => i.out && i.ai_status);
  if (!exported.length) return null;
  const counts = {};
  for (const item of exported) counts[item.ai_status] = (counts[item.ai_status] || 0) + 1;
  const labels = { applied: 'AI adjusted', unchanged: 'AI kept local edit', fallback: 'Used local fallback' };
  const summary = Object.entries(labels).filter(([key]) => counts[key]).map(([key, label]) => label + ' · ' + counts[key]);
  return el('details', { class: 'automatic-issues', ...keepOpen('ai') }, el('summary', null, summary.join(' / ')),
    el('ul', null, ...exported.map(i => el('li', null, el('strong', null, i.name + ' — '),
      labels[i.ai_status], i.ai_reason ? '. ' + i.ai_reason : ''))));
}

// Photos per scene, then the ones Auto was not sure of, each a way into Photo editor (F68).
function sceneReport(items) {
  const rows = items.filter(i => i.out && i.scene).map(i => noteScene({ item: i }, i));
  if (!rows.length) return [];
  const doubt = rows.filter(isUnsure).sort(unsureFirst);
  return [el('div', { class: 'automatic-scenes' }, el('h3', null, 'Scenes'),
    el('ul', null, ...sceneOptions(rows).filter(([value]) => value && value[0] !== '?').map(([value, label, count]) => {
      const own = rows.filter(r => r.sceneUsed === value), unsure = own.filter(isUnsure).length, simple = own.filter(r => r.autoSimple).length;
      return el('li', null, el('strong', null, label), ' · ' + [photoCount(count), unsure ? unsure + ' unsure' : '',
        simple ? (simple === count ? '' : simple + ' ') + 'edited with Simple' : ''].filter(Boolean).join(' · '));
    }))),
  doubt.length ? el('details', { class: 'automatic-issues', ...keepOpen('scenes') },
    el('summary', null, 'Check the scene of ' + photoCount(doubt.length)),
    el('ul', null, ...doubt.map(r => el('li', null, button(r.item.name, () => reopenGroup(r.item, 'ai'), 'link'), ' ' + sceneLine(r).text)))) : null];
}

async function reopenGroup(item, tool = '') {
  const {loadPhotoPath} = await import('./folder.js');
  const {getPhotoValues, updatePhoto, persistProject} = await import('./project.js');
  const previousMode = state.editorMode;
  state.editorMode = true; state.editorTool = tool;   // the section Photo editor opens on, read once by photo.js
  try {
    if (!await loadPhotoPath(item.src)) { state.editorMode = previousMode; state.editorTool = ''; return; }
    const current = getPhotoValues(item.src);
    // Reopening must never replace work the photographer has already saved by hand.
    if (Object.keys(current).length) { toast('Opened this photo with its saved edits.'); return; }
    const shoot = item.auto_shoot;
    // Without a shoot receipt only the style is known: the photo opens under it with the folder's settings.
    // `item.style` names a saved Style (F70); a shoot is Auto's, so a receipt always means Auto.
    updatePhoto(item.src, shoot ? {style:'auto', ai_enabled:true, look:'', reference:'', intensity:shoot.intensity,
      scene:shoot.scene_override || undefined, base:{auto_shoot:shoot}, ...(item.reopen || {})}
      : {style:item.style || 'auto', ai_enabled:true}, {history:false});
    await persistProject();
  } catch (err) { toast(err.message); }
}

async function openPhoto(item) {
  if (item.auto_shoot || item.style || 'auto_simple' in item) return reopenGroup(item);
  const previousMode = state.editorMode;
  try {
    const {loadPhotoPath} = await import('./folder.js');
    state.editorMode = true; state.editorTool = '';
    if (!await loadPhotoPath(item.src)) state.editorMode = previousMode;
  } catch (err) { state.editorMode = previousMode; toast(err.message); }
}

async function toggleWhy(item) {
  const entry = whyOf.get(item.out);
  if (entry) { entry.open = !entry.open; paint(); return; }
  const fresh = { open: true };
  whyOf.set(item.out, fresh); paint();
  const turn = generation;
  try { Object.assign(fresh, await api('/why?path=' + encodeURIComponent(item.out))); }
  catch (err) { fresh.error = err.message; }
  if (generation === turn) paint();
}

function compareTile(item) {
  const flipped = before.has(item.out), open = whyOf.get(item.out);
  const lines = !open || !open.open ? null : open.error ? [open.error] : !open.lines ? ['Loading…']
    : [...(open.review ? ['Marked for review: ' + (open.review_reason || 'see the sidecar')] : []), ...open.lines];
  return el('figure', { class: 'automatic-compare' },
    el('img', { src: thumbUrl(flipped ? item.src : item.out, 320),
      alt: (flipped ? 'Original ' : 'Edited ') + item.name, loading: 'lazy' }),
    el('figcaption', null,
      button(item.name, () => openPhoto(item), 'link', false, { data: { key: 'open ' + item.out } }),
      button('Before', () => { if (!before.delete(item.out)) before.add(item.out); paint(); }, 'line', false,
        { 'aria-pressed': String(flipped), 'aria-label': 'Before: ' + item.name, data: { key: 'before ' + item.out } }),
      button('Why', () => toggleWhy(item), 'line', false,
        { 'aria-expanded': String(!!(open && open.open)), 'aria-label': 'Why: ' + item.name, data: { key: 'why ' + item.out } })),
    lines ? el('ul', { class: 'automatic-why' }, ...(lines.length ? lines : ['No change was noted.']).map(t => el('li', null, t))) : null);
}

function compareList(items) {
  return el('div', { class: 'automatic-compares' }, ...items.slice(0, shown).map(compareTile),
    items.length > shown ? button('Show all ' + photoCount(items.length), () => { shown = items.length; paint(); }) : null);
}

function drawJob() {
  if (!snapshot) return el('p', { role: 'status' }, 'Loading export…');
  const s = snapshot, exported = s.done + s.review;
  if (!finished(s)) {
    return el('div', { class: 'automatic-result' },
      el('p', { role: 'status' }, 'Editing ' + s.processed + ' of ' + photoCount(s.total)),
      el('progress', { max: s.total, value: s.processed, 'aria-label': 'Export progress' }),
      button(cancelling ? 'Stopping…' : 'Stop export', cancelJob, 'line', cancelling));
  }
  const issues = s.items.filter(item => item.error || item.warn);
  return el('div', { class: 'automatic-result' },
    el('h2', { role: 'status' }, s.status === 'cancelled' ? 'Export stopped' : exported ? 'Export complete' : 'Export failed'),
    el('p', null, photoCount(exported) + ' exported' + (s.failed ? ' · ' + s.failed + ' failed' : '')),
    aiReceipt(s.items),
    ...sceneReport(s.items),
    exported ? el('p', { class: 'automatic-path' }, s.out_dir) : null,
    exported ? compareList(s.items.filter(i => i.out)) : null,
    issues.length ? el('details', { class: 'automatic-issues', ...keepOpen('issues') }, el('summary', null, 'Review ' + photoCount(issues.length)),
      el('ul', null, ...issues.map(i => el('li', null, el('strong', null, i.name + ' '), i.error || i.warn)))) : null,
    el('div', { class: 'automatic-actions' },
      exported ? button('Show exports', () => runTool('reveal', { path: s.out_dir }).catch(e => toast(e.message)), 'primary') : null,
      button('Choose more photos', reset)));
}

function paint() {
  if (!panel) return;
  // A click that repaints keeps its place: the button with the same data-key gets the focus back.
  const active = typeof document === 'undefined' ? null : document.activeElement;
  const key = active && panel.contains(active) ? active.getAttribute('data-key') : null;
  const pick = !jobId && el('div', { class: 'automatic-actions' },
    button('Choose photo', () => choose('file'), 'line', !!pending),
    button('Choose folder', () => choose('folder'), 'line', !!pending));
  const children = [el('h1', null, 'Automatic edit'), pick,
    !jobId && selection ? el('div', { class: 'automatic-selection' },
      el('h2', null, selection.label), el('p', null, photoCount(selection.files.length)),
      previewStrip(selection.files, true)) : null,
    !jobId && !selection ? button('Try a sample set', () => choose('sample'), 'link', !!pending) : null,
    !jobId && selection ? unfinishedOffer() : null,
    !jobId ? exportControls() : null,
    jobId ? drawJob() : null,
    pending ? el('p', { role: 'status' }, pending) : null,
    error ? el('p', { role: 'status', class: 'automatic-message' }, error) : null];
  panel.replaceChildren(...children.filter(Boolean));
  if (key) for (const node of panel.querySelectorAll('[data-key]')) if (node.getAttribute('data-key') === key) { node.focus(); break; }
}

export const automatic = {
  mount(root) {
    setBar(backButton('Start', 'start'), el('span', { class: 'title grow' }, 'AutoEdit'), gearButton());
    panel = el('section', { class: 'automatic-panel' });
    root.append(panel); paint();
    if (!jobId) loadStyles();
    if (jobId && !finished(snapshot)) refresh();
  },
  unmount() { panel = null; generation++; clearTimeout(timer); },
  openFolder() { choose('folder'); },
};
