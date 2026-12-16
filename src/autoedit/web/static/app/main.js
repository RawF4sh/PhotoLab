// The shell: helpers, shared state, hash router, sheets, toast, keys. No framework; text is never parsed as markup.
import { openFolderDialog, openPhotoDialog, loadFolderPath, loadPhotoPath, dropped, folder, noteSummary, pendingReceipt, followReceipt } from './folder.js';
import { home } from './modes.js';
import { screen as photo } from './photo.js';
import { letterTools, defaultLetters, letterError } from './studio.js';
import { openSettings, applySurround, applyHelp } from './settings.js';
import { rememberPhoto } from './project.js';
import { openShare } from './share.js';

export { loadPhotoPath };

const KEY = 'autoedit.app.v1';
export const store = {
  get(k, d) { try { const v = JSON.parse(localStorage.getItem(KEY) || '{}')[k]; return v === undefined ? d : v; } catch (_) { return d; } },
  set(k, v) { try { const o = JSON.parse(localStorage.getItem(KEY) || '{}'); o[k] = v; localStorage.setItem(KEY, JSON.stringify(o)); } catch (_) { /* storage blocked */ } },
};

const storedLetters = store.get('photoLetters', null);
export const state = {
  dir: '', files: [], look: '', genre: '', strength: null, runText: '', exportPreset: '', folderSliders: {}, lastPhoto: 0,
  finder: store.get('finder', 'auto'), settings: store.get('settings', {}), job: null,
  photoKeys: store.get('photoKeys', false) === true,
  photoLetters: letterError(storedLetters) ? defaultLetters : storedLetters,
};

// Older settings sheets could store a manually entered key. Keys are session-only now;
// remove any legacy credential fields instead of carrying them into another workspace.
state.settings = Object.fromEntries(Object.entries(state.settings || {}).filter(([key]) => !/key|secret|token|password|credential/i.test(key)));
store.set('settings', state.settings);

// The photos to act on (F78): the ticked ones, or every photo when none is ticked. A companion JPEG
// opened beside its RAW is no second photo of the folder.
export const actOn = () => {
  const ticked = state.files.filter(f => f.checked);
  return ticked.length ? ticked : state.files.filter(f => !f.companion);
};

export const $ = (sel, root = document) => root.querySelector(sel);

// el('button', {class: 'primary', on: {click: fn}}, 'Text', child). Strings become text nodes.
export function el(tag, attrs, ...kids) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k === 'class') n.className = v;
    else if (k === 'on') for (const [ev, fn] of Object.entries(v)) n.addEventListener(ev, fn);
    else if (k === 'style') Object.assign(n.style, v);
    else if (k === 'data') Object.assign(n.dataset, v);
    else if (k === 'role' || k.startsWith('aria-')) n.setAttribute(k, v);
    else n[k] = v;
  }
  n.append(...kids.flat().filter(c => c !== undefined && c !== null && c !== false));
  return n;
}

export async function api(path, body, { signal } = {}) {
  let r;
  try {
    r = await fetch('/api/v1' + path, body === undefined ? { signal } :
      { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body), signal });
  } catch (error) {
    if (error.name === 'AbortError') throw error;
    throw new Error('The AutoEdit server is not reachable.');
  }
  const j = await r.json().catch(() => ({}));
  if (!r.ok || j.error) {
    const error = new Error(j.error || 'The server answered ' + r.status);
    error.status = r.status; error.code = j.code;
    throw error;
  }
  return j;
}

export const nice = s => { const t = String(s).replaceAll('_', ' ').replace(/^bw\b/, 'B&W'); return t.charAt(0).toUpperCase() + t.slice(1); };
export const thumbUrl = (path, px) => '/api/v1/thumb?px=' + px + '&path=' + encodeURIComponent(path);
export const joinPath = (dir, name) => dir.replace(/\/+$/, '') + '/' + name;
export const baseName = p => p.replace(/[\\/]+$/, '').split(/[\\/]/).pop() || p;

let schema = null;   // fetched once; a failure is not cached
export function getSchema() {
  if (!schema) schema = api('/settings/schema').catch(e => { schema = null; throw e; });
  return schema;
}

/* ---- toast and sheet ------------------------------------------------------------------------- */
let toastTimer = 0;
export function toast(msg) {   // inside the open sheet when there is one: the modal backdrop would hide it
  const t = $('#toast'), host = $('#sheet').open ? $('#sheet') : document.body;
  if (t.parentNode !== host) host.append(t);
  t.textContent = ''; t.classList.add('show');
  setTimeout(() => { t.textContent = msg; }, 50);   // text after the move, so the alert is announced
  clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.remove('show'), 4000);
}

export function closeSheet() { const d = $('#sheet'); if (d.open) d.close(); }
export function openSheet(title, build) {
  const d = $('#sheet'), body = el('div', { class: 'sheet-body' });
  document.body.append($('#toast'));   // out of the dialog before it is rebuilt
  d.replaceChildren(
    el('div', { class: 'sheet-head' }, el('h2', { id: 'sheetTitle' }, title),
      el('button', { type: 'button', 'aria-label': 'Close', on: { click: closeSheet } }, '×')),
    body);
  build(body, closeSheet);
  if (!d.open) d.showModal();
  return body;
}

/* ---- router ---------------------------------------------------------------------------------- */
const screens = {};
let current = null;
export function register(name, s) { screens[name] = s; }

// The whole bar, in reading order: where you are, Folder | Photo, the screen's own nodes, the pill, Share, Tools, Settings.
export function setBar(...nodes) {
  const own = nodes.flat().filter(Boolean), title = own.find(n => /\btitle\b/.test(n.className));
  title?.setAttribute('aria-current', 'page');
  const parent = current === photo || (current && current === screens.tools) ? ['Folder', 'folder'] : current === home ? null : ['Projects', 'start'];   // where Esc goes
  const back = parent && backButton(...parent);
  if (back) back.className = 'back';
  const crumb = (label, target, cls) => el('button', { type: 'button', class: cls, on: { click: () => go(target) } }, label);
  const level = (label, glyph, screen, action) => el('button', { type: 'button', 'aria-label': label, 'aria-pressed': String(current === screen), on: { click: action } }, ...short(label, glyph));
  paintPill();
  $('#bar').replaceChildren(...[
    el('nav', { 'aria-label': 'Where you are' },
      current === home ? null : crumb('Projects', 'start', 'crumb'),   // on the start screen the title is the root
      current !== home && current !== folder && state.dir ? crumb(baseName(state.dir), 'folder', 'crumb folder-name mono') : null,
      back, title),
    state.dir ? el('div', { class: 'levels', role: 'group', 'aria-label': 'Level' },
      level('Folder', '▦', folder, () => go('folder')),
      level('Photo', '▣', photo, () => go('photo', { index: state.lastPhoto || 0 }))) : null,
    el('span', { class: 'grow' }),
    ...own.filter(n => n !== title),
    pill,
    state.dir ? el('button', { type: 'button', 'aria-label': 'Share', on: { click: openShare } }, ...short('Share', '↗')) : null,
    state.dir ? el('button', { type: 'button', 'aria-label': 'Tools', on: { click: () => go('tools') } }, ...short('Tools', '⚒')) : null,
    gearButton(),
  ].filter(Boolean));
}
// A narrow bar shows the glyph in place of the words, to save room.
const short = (label, glyph) => [el('span', { class: 'wide' }, label), el('span', { class: 'tight', 'aria-hidden': 'true' }, glyph)];
const pill = el('span');
function paintPill() {
  const cloud = state.settings.decider === 'llm' && state.settings.allow_cloud;
  const here = /Mac/.test(globalThis.navigator?.platform || '') ? 'On this Mac' : 'On this computer';
  pill.replaceChildren(cloud
    ? el('button', { type: 'button', class: 'pill', title: 'Cloud refine is on. Open Settings.', 'aria-label': 'Cloud refine on', on: { click: () => openSettings() } }, ...short('☁ Cloud refine on', '☁'))
    : el('span', { class: 'pill', role: 'img', 'aria-label': here, title: 'Edits run on this computer.' }, ...short(here, '⌂')));
}
$('#sheet').addEventListener('close', paintPill);
export const backButton = (label, target) =>
  el('button', { type: 'button', 'aria-label': 'Back to ' + label, on: { click: () => go(target) } }, '‹ ' + label);
export const gearButton = () =>
  el('button', { type: 'button', title: 'Settings', 'aria-label': 'Settings', on: { click: openSettings } }, '⚙');

export function go(name, params) {
  const h = '#/' + name + (params && params.index !== undefined ? '/' + params.index : '');
  if (location.hash === h) render(); else location.hash = h;
}

let navigation = 0, mountedHash = '';
async function render() {
  const request = ++navigation;
  // Links from before F78 still land somewhere.
  const now = location.hash.replace(/^#\/edit\//, '#/photo/').replace(/^#\/automatic$/, '#/start');
  if (now !== location.hash) history.replaceState(null, '', now);
  const flush = current?.beforeLeave?.();
  if (flush) {
    try { await flush; }
    catch (error) {
      if (navigation === request) { history.replaceState(null, '', mountedHash || '#/start'); toast(error.message); }
      return;
    }
    if (navigation !== request) return;
  }
  mountedHash = location.hash;
  const [, name = 'start', idx] = location.hash.split('/');
  let target = screens[name] ? name : 'start';
  if (target !== 'start' && !state.dir) target = 'start';
  if (current && current.unmount) current.unmount();
  const root = $('#view'); root.replaceChildren(); setBar();
  current = screens[target];
  if (target === 'folder') {
    try { sessionStorage.setItem('autoedit.folder.last', state.dir); } catch (_) { /* storage is optional */ }
  }
  if (target === 'photo') {
    const index = Number(idx) || 0;
    rememberPhoto(index);
    if (state.files[index]) {
      state.lastPhoto = index;
      noteSummary(true);
      try { sessionStorage.setItem('autoedit.editor.last', JSON.stringify({index,path:state.files[index].path})); } catch (_) {}
    }
  }
  if (target === 'start') noteSummary();   // Photo may have exported, and the last photo moved
  current.mount(root, { index: idx === undefined ? 0 : Number(idx) || 0 });
  if (current.focus) current.focus();
  document.title = 'AutoEdit';
}

/* ---- keys ------------------------------------------------------------------------------------ */
export function showKeys() {
  openSheet('Keyboard shortcuts', body => {
    const preset = el('select', { id: 'shortcut-preset' },
      el('option', { value: 'autoedit' }, 'AutoEdit'), el('option', { value: 'photo' }, 'Photoshop-style'));
    preset.value = state.photoKeys ? 'photo' : 'autoedit';
    const list = el('div', { class: 'keys' });
    body.append(el('p',{class:'fine'},'From Photo, press Ctrl/Cmd + K to find a command.'));
    const search = el('input', {type:'search', placeholder:'Search keys or actions', 'aria-label':'Search shortcuts'});
    // Announce a single key or a count, so typing never reads the whole list aloud.
    const matches = el('span', {class:'sr-only', role:'status', 'aria-atomic':'true'});
    const fields = new Map();
    const note = el('small', {role:'status'});
    function apply(next) {
      const error = letterError(next);
      if (error) { note.textContent = error; return; }
      state.photoLetters = next;
      store.set('photoLetters',next);
      for (const [id,input] of fields) input.value = next[id].toUpperCase();
      note.textContent = next === defaultLetters ? 'Default tool keys restored.' : 'Tool keys updated.';
      paint();
    }
    const importFile = el('input',{type:'file',accept:'.json,application/json',hidden:true});
    importFile.onchange = async () => {
      const file=importFile.files[0]; importFile.value='';
      if(!file)return;
      try {
        if(file.size>4096) throw Error('Choose a shortcuts file under 4 KB.');
        const data=JSON.parse(await file.text());
        if (data?.version!==1 || !data.tools || Object.keys(data.tools).length!==letterTools.length)
          throw Error('Choose an AutoEdit tool mapping.');
        apply(data.tools);
      } catch(e) {note.textContent=e instanceof SyntaxError?'Choose valid JSON.':e.message;}
    };
    const exportKeys = () => {
      const blob=new Blob([JSON.stringify({version:1,tools:state.photoLetters},null,2)],{type:'application/json'});
      const href=URL.createObjectURL(blob);
      el('a',{href,download:'AutoEdit-shortcuts.json'}).click(); setTimeout(()=>URL.revokeObjectURL(href),1000);
    };
    const customize = el('details', {class:'tool-letters'}, el('summary', null, 'Customize tool keys'),
      el('small', null, 'Use a different letter for each action. M is reserved for Mark.'),
      el('div', {class:'letter-grid'}, ...letterTools.map(([id,,title]) => {
        const input = el('input', {type:'text', maxLength:1, spellcheck:false, autocomplete:'off',
          value:state.photoLetters[id].toUpperCase(), 'aria-label':'Key for ' + title});
        input.addEventListener('focus', () => input.select());
        input.addEventListener('input', () => { note.textContent = ''; });
        fields.set(id,input);
        return el('label',null,input,title);
      })),
      el('div', {class:'letter-actions'},
        el('button', {type:'button', class:'primary', on:{click:() =>
          apply(Object.fromEntries([...fields].map(([id,input])=>[id,input.value.toLowerCase()]))) }}, 'Apply keys'),
        el('button', {type:'button', class:'line', on:{click:()=>apply(defaultLetters)}}, 'Reset tool keys')),
      el('div',{class:'letter-actions'},importFile,
        el('button',{type:'button',class:'line',on:{click:()=>importFile.click()}},'Import keys'),
        el('button',{type:'button',class:'line',on:{click:exportKeys}},'Export keys')),note);
    search.addEventListener('input', paint);
    search.addEventListener('keydown', e => {
      if (e.key !== 'Escape' || e.isComposing) return;
      e.preventDefault();
      if (!search.value) { closeSheet(); return; }
      search.value = '';
      paint();
    });
    function paint() {
      customize.hidden = !state.photoKeys;
      const keys = state.photoKeys
        ? [['Ctrl/Cmd + O', 'Open a photo'], ['Ctrl/Cmd + Shift + O', 'Open a folder'],
          ['Ctrl/Cmd + S', 'Save the project'], ['Ctrl/Cmd + Shift + S', 'Open Export…'],
          ['Ctrl/Cmd + Shift + N', 'New adjustment layer'], ['Ctrl/Cmd + D', 'Deselect the active region'],
          ['Ctrl/Cmd + Shift + R', 'Select and mask'], ['F7', 'Show or hide the edit stack'],
          ['Ctrl/Cmd + plus / minus', 'Zoom in / out on the photo'],
          ['Ctrl/Cmd + 0 / 1', 'Fit / 100% of the preview'], ['Space + drag', 'Pan temporarily on the zoomed photo'],
          ['\\', 'Switch between original and edited'], ['[ / ]', 'Shrink / enlarge the brush'],
          ...letterTools.map(([id,,title]) => [state.photoLetters[id].toUpperCase(),title])]
        : [['Ctrl/Cmd + O', 'Open a folder'], ['Ctrl/Cmd + S', 'Export this photo'], ['B (hold)', 'Show the original']];
      keys.push(['Ctrl/Cmd + K', 'Search photo commands'], ['Ctrl/Cmd + Z', 'Undo a photo change'], ['Ctrl/Cmd + Shift + Z', 'Redo a photo change'],
        ['M', 'Mark an oval'], ['Enter on the photo', 'Place an oval with Mark on. Move it with the arrows, resize with Shift + arrows.'],
        ['Arrows in Crop', 'Move the crop. Hold Shift to resize.'], ['← →', 'Previous or next photo'],
        ['Enter', 'Open the photo or send what you typed'], ['Shift + click', 'Select a range of checkboxes'],
        ['Ctrl/Cmd + Enter', 'In Folder, edit the ticked photos or all when none are ticked'],
        ['Esc', 'Cancel the current tool or go back'], ['?', 'Keyboard shortcuts']);
      const term = search.value.trim().toLowerCase();
      const found = keys.filter(([k, v]) => !term || (k + ' ' + v).toLowerCase().includes(term));
      matches.textContent = !term ? '' : !found.length ? 'No matching shortcuts.'
        : found.length===1 ? '1 match. '+found[0][1]+'. '+found[0][0]+'.'
        : found.length+' matching shortcuts.';
      matches.classList.toggle('sr-only', !!found.length);
      list.hidden = !found.length;
      list.replaceChildren(...found.flatMap(([k, v]) => [el('kbd', null, k), el('span', null, v)]));
    }
    preset.addEventListener('change', () => {
      state.photoKeys = preset.value === 'photo';
      store.set('photoKeys', state.photoKeys);
      paint();
    });
    paint();
    body.append(el('section', null, el('label', { htmlFor: preset.id }, 'Shortcut preset'), preset,
      el('small', null, 'Photo tools work after the edit opens. Fine-tune uses its own keys inside the editor.')), customize, search, matches, list);
  });
}
const typing = e => e.target.isContentEditable || (/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName) && e.target.type !== 'checkbox');

document.addEventListener('keydown', e => {
  if ($('#sheet').open || e.defaultPrevented || e.isComposing) return;
  const mod = e.metaKey || e.ctrlKey;
  if (mod && !e.altKey && e.key.toLowerCase() === 'o') {
    e.preventDefault();
    if (!e.repeat) (state.photoKeys && !e.shiftKey ? openPhotoDialog : openFolderDialog)();
    return;
  }
  if (current && current.key && current.key(e)) return;
  if (typing(e)) { if (e.key === 'Escape') e.target.blur(); return; }
  if (e.key === '?') showKeys();
  else if (e.key === 'Escape') {
    if (location.hash.startsWith('#/photo') || location.hash === '#/tools') go('folder');
    else if (location.hash === '#/folder') go('start');
  }
});

/* ---- start ----------------------------------------------------------------------------------- */
register('start', home);
register('folder', folder);
register('photo', photo);
window.addEventListener('hashchange', render);
const editorFileDrop = event => !event.defaultPrevented &&
  Array.from(event.dataTransfer?.types || []).includes('Files');
window.addEventListener('dragover', event => { if (editorFileDrop(event)) event.preventDefault(); });
window.addEventListener('drop', event => { if (editorFileDrop(event)) dropped(event); });
window.autoedit = { loadFolderPath, go, state };
applySurround();
applyHelp();
render();
// Read before anything moves: what this page was loaded on.
const arrived = location.hash.split('/')[1] || 'start', arrivedAt = Number(location.hash.split('/')[2]);

// The photo this page was on, which may be a JPEG beside its RAW that the folder lists as one tile.
function lastPhoto() {
  if (arrived !== 'photo') return undefined;
  try {
    const last = JSON.parse(sessionStorage.getItem('autoedit.editor.last') || 'null');
    return last?.index === arrivedAt && typeof last.path === 'string' ? last.path : undefined;
  } catch (_) { return undefined; }
}

function handoffs(followed) {
  if (arrived === 'folder' && !followed && !state.dir) {
    let dir;
    try { dir = sessionStorage.getItem('autoedit.folder.last'); } catch (_) { return; }
    // Restore through the ordinary permission check. A fresh server stays on Projects.
    if (dir) loadFolderPath(dir, { restoring:true }).catch(error => toast(error.message));
    return;
  }
  // The old start hashes, workspace and editor, lead to Projects as any unknown name does.
  if (['start', 'workspace', 'editor'].includes(arrived)) {
    try {
      const path = sessionStorage.getItem('autoedit.guided.open');
      sessionStorage.removeItem('autoedit.guided.open');
      if (path) loadPhotoPath(path).catch(error => toast(error.message));
    } catch (_) { /* The ordinary folder and file pickers are also available. */ }
  }
  if (arrived === 'photo') {
    try {
      const last = JSON.parse(sessionStorage.getItem('autoedit.editor.last') || 'null');
      if (last?.index !== arrivedAt || typeof last.path !== 'string') return;
      const index = followed ? state.files.findIndex(f => f.path === last.path) : -1;
      if (index >= 0) go('photo', { index });
      else if (!state.dir) loadPhotoPath(last.path).catch(error => toast(error.message));
    } catch (_) { /* The picker remains available in a new browser session. */ }
  }
}
const receipt = pendingReceipt();
if (receipt) followReceipt(receipt, { photo: lastPhoto() }).then(handoffs, error => toast(error.message));
else handoffs(false);
