// Photo screen: preview, hold to compare, marks, chips, Masks, Explain, the edit strip, Export….
// Ported from the Lab (lab.html, F38); request bodies are the Lab's. Text is never parsed as markup.
import { el, api, state, store, nice, thumbUrl, loadPhotoPath, go, toast, getSchema, setBar, openSheet, baseName } from './main.js';
import { createManualPanel } from './editor_manual.js';
import { createStudio, letterTools, defaultLetters } from './studio.js';
import { createEditorSidebar } from './editor_sidebar.js';
import { runOptions, openSettings, row } from './settings.js';
import { runTool, looksNode } from './tools.js';
import { exportsDir } from './share.js';
import { getPhoto, updatePhoto, undoPhoto, redoPhoto, canUndo, canRedo, subscribeProject, persistProject, recordManualSave, folderSettingsChanged } from './project.js';
import { createPhotoTools } from './photo_tools.js';
import { recipesContent } from './presets.js';
import { SCENES, noteScene, opName, regionColors, unlooked, roughOnly } from './scenes.js';

const MAX_TEXT = 2000, MAX_MARKS = 20, MIN_SIDE = 0.01;
const DATA = /^data:image\/(webp|jpeg|png);base64,[A-Za-z0-9+/=]+$/, PNG = /^data:image\/png;base64,[A-Za-z0-9+/=]+$/;
const SAY = 'Say what to change, e.g. warm the grass a little';
const SAY_OVAL = 'What should change in the oval? e.g. brighten this a little';
const LOCAL_LINE = 'Fine-tune and its export start from the edit this computer\'s rules make. Cloud refine and sentences only a model understood are not in them.';
const HELD_NOTES = ['skin-safe guard:', 'highlight hold:', 'oversaturation gate:', 'banding gate:', 'post-reference gate:',
  'lut: this run has no LUT file', 'reference match skipped'];
const STATUS_WORD = { applied: 'applied', clamped: 'held back in part', blocked: 'held back' };

let v = null;                       // the open screen, null when away
const previewSession = crypto.randomUUID();
let previewRevision = 0;             // one tab's later photo invalidates queued earlier work

/* ---- small helpers --------------------------------------------------------------------------- */
const isMark = e => e !== null && typeof e === 'object';
export const textOf = l => l.filter(e => !isMark(e)).map(s => s.trim().replace(/[.\s]+$/, '')).filter(Boolean).join('. ');
export const marksOf = l => l.filter(isMark).map(m => ({ box: m.box, kind: m.kind, edit: m.edit }));
const pic = s => (typeof s === 'string' && DATA.test(s) ? s : '');   // '' keeps the old picture
const norm = s => String(s).trim().toLowerCase().replace(/\s+/g, ' ');
const isTyping = t => t?.isContentEditable || (t?.matches?.('input, select, textarea, [contenteditable]') && t.type !== 'checkbox');
const button = (text, on, attrs) => el('button', { type: 'button', ...attrs, on: { click: on } }, text);

function fmtVal(op, x) {
  if (typeof x !== 'number' || !isFinite(x)) return x == null ? '' : String(x);
  const sign = x < 0 ? '-' : '+', a = Math.abs(x), unit = ['exposure','shadows_ev','burn_ev'].includes(op) ? ' EV' : '';
  if (a && a < 0.005) return sign + '<0.01' + unit;   // a change never reads as +0
  if (unit || (a && a < 0.05)) return sign + a.toFixed(2) + unit;
  return sign + a.toFixed(1).replace(/\.0$/, '');
}
const pct = x => { const n = (+x || 0) * 100; return (n < 10 && n !== 0 ? n.toFixed(1).replace(/\.0$/, '') : Math.round(n)) + ' %'; };
const MARK_NAME = /mark:(thing|area):(?:\d(?:\.\d+)?,){3}\d(?:\.\d+)?(?::([^/@]*))?(?:\/([^@]*))?(?:@(.*))?$/;
function niceName(n) {
  const s = String(n), p = /^pos:(left|right|top|bottom):(.+)$/.exec(s); if (p) return `the ${p[1]} ${p[2]}`;  // F76
  const m = MARK_NAME.exec(s); if (!m) return s;
  const bits = ['marked ' + (m[1] === 'thing' && m[2] ? m[2] : 'area')];
  if (m[3]) bits.push(m[3] === 'guarded' ? 'protected part' : m[3]);
  if (m[4]) bits.push(m[4]);
  return bits.join(' · ');
}
const toolText = t => typeof t === 'string' ? t : ((t.name || t.op || '') + ' ' + fmtVal(t.op, t.value)).trim();
const whereName = w => w === 'global' ? 'Whole photo' : String(w).startsWith('instruction:') ? 'the ' + String(w).slice(12) : niceName(w);

/* ---- this photo's sentences and marks (the Lab's entry format) ------------------------------- */
const okMark = x => isMark(x) && Array.isArray(x.box) && x.box.length === 4
  && x.box.every(n => typeof n === 'number' && isFinite(n) && n >= 0 && n <= 1)
  && x.box[2] - x.box[0] >= MIN_SIDE && x.box[3] - x.box[1] >= MIN_SIDE && (x.kind === 'auto' || x.kind === 'area')
  && typeof x.edit === 'string' && x.edit.trim() !== '' && x.edit.length <= 300;
export function loadEntries(path) {   // only what the server would accept: 20 marks, 2000 characters of text
  const photo = getPhoto(path), legacy = store.get('entries', {})[path];
  const l = photo.entries === undefined ? legacy : photo.entries; if (!Array.isArray(l)) return [];
  const ok = []; let marks = 0;
  for (const e of l) {
    const s = typeof e === 'string' && e.trim() !== '' && e.length <= MAX_TEXT;
    if (!s && !okMark(e)) continue;
    const c = s ? e : { box: e.box, kind: e.kind, edit: e.edit };
    if (s ? textOf([...ok, c]).length > MAX_TEXT : ++marks > MAX_MARKS) continue;
    ok.push(c);
  }
  if (photo.entries === undefined && ok.length) updatePhoto(path, { entries: ok }, { history: false });
  return ok;
}
function saveEntries() { updatePhoto(v.file.path, { entries: v.list }); }

/* ---- the request ----------------------------------------------------------------------------- */
function hasLocalStage(photo) {
  return !!photo.ai_enabled || ['look','intensity','base','edit_steps','sliders','region_settings','mask_refinements','mask_layers','control_locks','entries','photo_geometry','hide'].some(k =>
    photo[k] !== undefined && (typeof photo[k] !== 'object' || Object.keys(photo[k] || {}).length));
}
// A Style saved from the user's edits (F70) takes Auto's strength: 0 to 1.5, and 1 when none is chosen.
let savedStyles = new Set();
const likeAuto = style => style === 'auto' || savedStyles.has(style);

function options(p = getPhoto(v.file.path)) {   // the Folder's merge, then this photo's own look and strength
  const o = runOptions();
  if (p.style) o.style = p.style;
  if (p.scene) o.scene = p.scene;   // under every style, as Edit N photos sends it (F68)
  if (p.look !== undefined) { if (p.look) o.look = p.look; else delete o.look; }
  if (p.intensity !== undefined) o.intensity = p.intensity;
  if (likeAuto(o.style) && o.intensity !== undefined) o.intensity = Math.min(o.intensity, 1.5);
  if (p.reference !== undefined) { if (p.reference) o.reference = p.reference; else delete o.reference; }
  if (p.reference_strength !== undefined) o.reference_strength = p.reference_strength;
  if (p.local_only) o.local_only = true;
  // Consent is the Settings pair. Unticked, say so: the server's AUTOEDIT_ALLOW_CLOUD would otherwise send.
  if (p.local_only || (o.decider === 'llm' && !o.allow_cloud)) { o.decider = 'rules'; o.allow_cloud = false; }
  if (p.neutral) o.neutral = p.neutral;   // F34: X,Y as shares of the frame
  Object.assign(o, hideRequest(v.file.path,p) || {});
  return o;
}
// F22: what the Hide control asked for on one photo: the whole list (the Settings kinds and this photo's) and the method.
// null when nothing was asked on this photo, so the run's own options apply. The Folder's batch sends it too.
export function hideRequest(path, p=getPhoto(path)) {
  if (!(p.hide || []).length && !p.hideMethod) return null;
  const r = {}, kinds = [...new Set([...settingKinds(runOptions()), ...(p.hide || [])])];
  if (kinds.length) r.hide = kinds;
  if (p.hideMethod) r.hide_method = p.hideMethod;
  return r;
}
const settingKinds = o => String(Array.isArray(o.hide) ? o.hide.join(',') : o.hide || '').split(/[,\s]+/).filter(Boolean);
function previewBody() { return requestFor(getPhoto(v.file.path), v.list, v.draftSliders); }
function requestFor(own, entries=own.entries||[], draft=null) {
  const b = { file: v.file.path, ...options(own) }, t = textOf(entries), m = marksOf(entries);
  if (t) b.photo_edit = t;
  if (m.length) b.photo_marks = m;
  const sliders = draft || (own.sliders === undefined ? state.folderSliders : own.sliders);
  for (const key of ['region_settings', 'mask_refinements', 'mask_layers', 'control_locks', 'photo_geometry', 'edit_steps']) if (own[key] !== undefined) b[key] = own[key];
  if (own.base) b.photo_base = own.base;
  if (sliders && Object.keys(sliders).length) b.photo_settings = { ...sliders };
  return b;
}
const sends = o => o.decider === 'llm' && !!o.allow_cloud;
// Looks tiles and practice never use the cloud: neither is a click on Run AI Edit, and each would bill again.
const onComputer = b => b.decider === 'llm' ? { ...b, decider: 'rules', allow_cloud: false } : b;
const BODIES = {
  edit: () => ({ ...previewBody(), ...(v.unframed ? { preview_unframed: true } : {}) }),
  how: () => ({ ...previewBody(), steps: true }),
  try: () => onComputer(v.practice ? practiceRequest() : { ...previewBody(), try: { sliders: { ...v.sliders }, compare: v.compare } }),
};
const SHOW = {
  edit: j => { v.answer = j; if (j.steps) v.moves = j.steps; if (v.view === 'edit') paintEdit(); paintStrip(); },
  how: j => { v.how = j; if (j.steps) v.moves = j.steps; paintStrip(); if (v.view === 'how') paintHow(); paintMasks(); },
  try: j => { v.tried = j; if (v.view === 'try') paintTry(); },
};
async function once(kind) {   // cancel obsolete client work; never paint a response for an old edit/photo
  if (!v || !v.editing) return;
  const me = v, f = me.flights[kind] ||= {}, body = BODIES[kind](), key = JSON.stringify(body), cloud = sends(body);
  if ((key === f.shown && key === f.painted && !f.busy) || (f.busy && key === f.key)) return;
  // Cloud refine sends only after Run AI Edit on this photo, also when Settings turned it on while the photo was open.
  if (cloud && !me.ran) { me.u.run.hidden = false; say('Cloud refine is on. Run AI Edit to update this preview.'); return; }
  // `same` is the request without its framing: M, the grey picker and Crop change only the view.
  const same = kind === 'edit' ? JSON.stringify(previewBody()) : key;
  const got = j => {
    if(kind==='edit')me.answerKey=same;
    SHOW[kind](j); f.painted = key;
    me.u.localLine.hidden = !(cloud || (j.result?.adjustments || []).some(a => a.via));
    if (kind === 'edit') manualControls(j.editor && j.editor.sliders);
  };
  if (kind === 'edit') {
    // A billed render is not thrown away for a change of view: wait, then see what the answer covers.
    if (f.busy && f.cloud && f.same === same) return;
    // One answer is kept per framing. With no crop or rotation in it, it serves both.
    const mine = !!me.unframed;
    const kept = [mine, !mine].map(u => me.framings[u]).find((k, i) => k?.same === same && (!i || !k.j.result?.geometry));
    if (kept) { f.controller?.abort(); f.controller = null; f.busy = false; got(kept.j); f.shown = key; return; }
  }
  if (f.controller) f.controller.abort();
  const controller = new AbortController();
  Object.assign(f, { controller, key, same, cloud, busy: true }); setBusy(1);
  const current = () => v === me && f.controller === controller && !controller.signal.aborted
    && (cloud && kind === 'edit' ? JSON.stringify(previewBody()) === same : JSON.stringify(BODIES[kind]()) === key);
  // Fine-tune starts from this computer's rules (working_picture): say so when the preview may hold more.
  if (cloud) me.u.localLine.hidden = false;
  try {
    // A cloud edit gets one render: the quick pass must not double its model calls or cost.
    const edges = kind === 'edit' && body.decider !== 'llm' ? [640, 2560] : [2560];
    for (const edge of edges) {
      // The sharp pass also records the steps, for the edit strip: the same render, no second request.
      const steps = kind === 'edit' && edge === 2560 ? { steps: { px: 256 } } : {};
      const j = await api('/preview', { ...body, ...steps, preview_edge: edge, preview_session: previewSession + '_' + kind, preview_revision: ++previewRevision }, { signal: controller.signal });
      if (!current()) return;
      if (kind === 'edit' && edge === 2560) me.framings[!!body.preview_unframed] = { same, j };
      got(j);
      if (edge === 640 && v.view === kind) say('Quick preview ready · refining detail…');
    }
    f.shown = key;
    if (cloud && kind === 'edit' && JSON.stringify(BODIES.edit()) !== key) schedulePreview();   // the view moved meanwhile
  } catch (e) { if (e.name !== 'AbortError' && current()) say(e.message, 'bad'); }
  finally {
    if (f.controller === controller) f.busy = false;
    if (v === me) setBusy(-1);
  }
}
function refresh() { if (!v?.editing || v.u.sidebar.active() === 'adjust') return; once(v.view); }
function schedulePreview() { clearTimeout(v.previewTimer); v.previewTimer = setTimeout(refresh, 160); }
const curAnswer = () => v[{ edit: 'answer', how: 'how', try: 'tried' }[v.view]];

/* ---- status and busy ------------------------------------------------------------------------- */
function say(text, kind) { v.u.status.className = 'pv-status' + (kind ? ' ' + kind : ''); v.u.status.textContent = text || ''; }
function setBusy(d) {
  const was = v.busy > 0; v.busy = Math.max(0, v.busy + d);
  v.u.busy.hidden = v.busy === 0;
  if (v.busy > 0 && !was) {
    say('Working…'); v.busyFrom = Date.now();
    v.u.secs.textContent = ''; v.u.status.append(v.u.secs);   // aria-hidden: a ticking counter is not announced
    v.busyTimer = setInterval(() => {
      const s = Math.floor((Date.now() - v.busyFrom) / 1000);
      if (v.u.secs.isConnected) v.u.secs.textContent = s >= 3 ? ' ' + s + ' s' : '';
    }, 500);
  }
  if (v.busy === 0) {
    clearInterval(v.busyTimer);
    if (v.u.status.textContent.startsWith('Working…')) { const j = curAnswer(); if (j) metaLine(j); else say(''); }
  }
}
function metaLine(j) {
  const r = j.result || {}, rc = (r.audit || {}).run_config || {};
  const finder = rc.backend || state.finder, missed = (j.walkthrough || []).filter(w => notLooked(w, j)).map(w => w.label.replace(/^the /, ''));
  const n = (j.instruction_problems || []).length + (j.marks || []).reduce((a, m) => a + ((m.problems || []).length ? 1 : 0), 0);
  const u = v.u; u.status.className = 'pv-status'; u.status.replaceChildren(...[   // replaceChildren writes null as text
    (r.scene || 'photo') + ' · ' + (finder === 'stub' ? 'rough regions' : 'regions by ' + (finder === 'sam3' ? 'SAM 3' : finder)),
    missed.length ? el('span', { class: 'warn' }, ' · not looked for: ' + missed.join(', ')) : null,
    r.needs_review ? el('span', { class: 'warn' }, ' · worth a look: ' + (r.review_reason || 'see the report')) : null,
    n ? el('span', { class: 'warn' }, ' · ' + n + ' not understood') : null].filter(Boolean));
  u.setup.hidden = finder !== 'stub';
  v.scene = r.scene || ''; title();
  const info = r.audit?.auto, why = info?.reason;   // a fragment, as the sidecar puts it in brackets: a sentence here
  u.sceneNote.textContent = info ? [why && why[0].toUpperCase() + why.slice(1) + '.', info.note, info.fallback].filter(Boolean).join(' ') :'Only Auto uses the finer scenes. Here the scene tells people, landscape and other photos apart.';
}
function title() {
  v.u.title.textContent = [v.file.name.replace(/\.[^.]+$/, ''), v.scene, (v.index + 1) + ' of ' + state.files.length].filter(Boolean).join(' · ');
}

/* ---- the frame: fit, compare, ovals, tints --------------------------------------------------- */
function fit() {
  if (!v) return;
  const { after, canvas, frame } = v.u, w = after.naturalWidth, h = after.naturalHeight; if (!w || !h) return;
  // Remember the centre of the visible part of the preview. A quick pass that fits
  // the viewport has no scroll position, so keep the last one until detail arrives.
  const anchor = v.zoomAnchor;
  if (anchor) {
    if (canvas.scrollWidth > canvas.clientWidth) anchor.x = (canvas.scrollLeft + canvas.clientWidth / 2) / canvas.scrollWidth;
    if (canvas.scrollHeight > canvas.clientHeight) anchor.y = (canvas.scrollTop + canvas.clientHeight / 2) / canvas.scrollHeight;
  }
  const s = v.zoom ? v.previewScale : Math.min((canvas.clientWidth - 32) / w, (canvas.clientHeight - 32) / h);
  canvas.classList.toggle('zoomed', v.zoom);
  frame.style.width = Math.max(1, Math.floor(w * s)) + 'px'; frame.style.height = Math.max(1, Math.floor(h * s)) + 'px';
  if (anchor) {
    canvas.scrollLeft = canvas.scrollWidth * anchor.x - canvas.clientWidth / 2;
    canvas.scrollTop = canvas.scrollHeight * anchor.y - canvas.clientHeight / 2;
  }
}
function setZoom(on,scale=1) {
  if (v.zoom === on && (!on || v.previewScale===scale)) return;
  if(v.zoom!==on)v.zoomAnchor = on ? { x: .5, y: .5 } : null;
  v.zoom = on; v.previewScale=scale;
  v.u.zoom.setAttribute('aria-pressed', String(on && scale===1)); fit(); v.studio?.display();
}
function stepZoom(direction){
  const {after,canvas}=v.u;
  if(!after.naturalWidth || !after.naturalHeight)return;
  const ratio=v.zoom?v.previewScale:Math.min((canvas.clientWidth-32)/after.naturalWidth,(canvas.clientHeight-32)/after.naturalHeight);
  const stops=[.03125,.0625,.125,.167,.25,.333,.5,.667,1,1.5,2,3,4,6,8,12,16];
  const next=direction>0?stops.find(s=>s>ratio):stops.reverse().find(s=>s<ratio);
  if(next)setZoom(true,next);
}
function setPan(on) {
  v.space = on;
  v.u.frame.classList.toggle('temporary-pan', on);
}
function setImg(img, s) { const p = pic(s); if (p) img.src = p; }
function setThumbs() {
  const me = v, {before, after, opening} = me.u;
  if (!me.file.isRaw) {
    const t = thumbUrl(me.file.path,1600); before.src = t; after.src = t; return;
  }
  const decode = Object.fromEntries(Object.entries(runOptions()).filter(([key]) => key.startsWith('raw_')));
  const key = JSON.stringify(decode);
  if (me.originalKey === key) {
    if (me.original) before.src = after.src = me.original;
    return;
  }
  me.originalAbort?.abort();
  const controller = me.originalAbort = new AbortController();
  me.originalKey = key; me.original = null; opening.hidden = false; opening.textContent = 'Opening RAW…';
  api('/editor/source-preview', {path:me.file.path,options:decode}, {signal:controller.signal}).then(result => {
    if (v !== me || controller.signal.aborted) return;
    if (!pic(result.before)) throw Error('The source decoder did not return an image.');
    me.original = result.before; opening.hidden = true;
    if (result.working_copy) me.u.title.title = me.file.name + ' · decoded working preview' +
      (result.source_bits ? ' · ' + result.source_bits + '-bit source' : '');
    if (!me.editing || !curAnswer()) before.src = after.src = me.original;
  }).catch(error => {
    if (controller.signal.aborted) return;
    if (me.originalAbort === controller) me.originalKey = '';   // the current request failed: the next look tries again
    if (v !== me || (me.editing && curAnswer())) return;
    opening.hidden = false; opening.textContent = error.message;
  });
}
function showing() {
  const engine = v.view === 'try' && v.compare && v.which === 'engine' && v.tried && v.tried.compare;
  const original = v.hold || v.latch;
  const s = !v.editing || original ? 'before' : engine ? 'engine' : 'after', u = v.u;
  const split = v.split && s === 'after' && !!curAnswer();
  u.frame.dataset.showing = s;
  u.frame.classList.toggle('split', split);
  u.frame.style.setProperty('--split', v.splitAt + '%');
  u.splitControl.hidden = !split;
  u.splitControl.setAttribute('aria-valuenow', v.splitAt);
  u.splitControl.setAttribute('aria-valuetext', v.splitAt + '% before, ' + (100 - v.splitAt) + '% after');
  u.edited.setAttribute('aria-pressed', String(!v.split && !original));
  u.split.setAttribute('aria-pressed', String(v.split && !original));
  u.split.disabled = !curAnswer() || !!engine;
  u.splitBefore.textContent = v.view === 'how' ? 'Before this step' : 'Original';
  u.splitAfter.textContent = v.view === 'how' ? 'After this step' : v.view === 'try' ? 'Practice edit' : 'Current edit';
  u.tag.hidden = !v.editing || s === 'after';
  u.tag.textContent = s === 'before' ? (v.view === 'how' ? 'Before this step' : 'Original') : "AutoEdit's edit";
  u.orig.setAttribute('aria-pressed', String(original));
  v.studio?.display();
}
function setHold(on) { if (!v?.editing || v.hold === on) return; v.hold = on; showing(); }
const markYours = (on, ...nodes) => { for (const n of nodes) n.classList.toggle('yours', on); };
// With no colour each layer takes its region's; `all` keeps that colour the same when only some layers show.
function tint(list, color, all = list) {
  const colors = color ? null : regionColors((all || []).map(o => o.name));
  const t = v.u.tint; t.replaceChildren();
  (list || []).forEach(o => {
    const a = o && o.alpha; if (typeof a !== 'string' || !PNG.test(a)) return;
    const d = el('div', { class: 'tl' }), u = 'url("' + a + '")';
    d.style.backgroundColor = color || colors[o.name]; d.style.maskImage = u; d.style.webkitMaskImage = u; t.append(d);
  });
}
function paintMasks() { const masks = v.view === 'how' && !v.unframed ? v.how : v.answer; if (v.masks && masks) tint(masks.mask_overlays); else tint([]); }
// Masks on the stage and Show all in Regions are one state.
function tellMasks() { v.tools?.showMasks?.(v.masks, v.u.sidebar.active() === 'isolate'); }
function toggleMasks() {
  v.masks = !v.masks; v.u.masks.setAttribute('aria-pressed', String(v.masks)); paintMasks(); tellMasks();
}
function placeOval(n, box) {
  n.style.left = box[0] * 100 + '%'; n.style.top = box[1] * 100 + '%';
  n.style.width = (box[2] - box[0]) * 100 + '%'; n.style.height = (box[3] - box[1]) * 100 + '%';
}
function ghost(box) {
  if (Array.isArray(box) && box.length === 4 && box.every(Number.isFinite)) { placeOval(v.u.ghost, box); v.u.ghost.hidden = false; }
  else v.u.ghost.hidden = true;
}
function unghost() { v.u.ghost.hidden = true; paintMasks(); }
const hover = (node, on) => {
  node.addEventListener('pointerenter', on); node.addEventListener('focusin', on);
  node.addEventListener('pointerleave', unghost); node.addEventListener('focusout', unghost);
};

/* ---- marking --------------------------------------------------------------------------------- */
function clearPending() {
  v.pending = null; v.u.pend.hidden = true; v.u.markTag.hidden = true; v.u.say.placeholder = SAY;
}
function setPending(box, stay) {   // stay: the keyboard is still moving the oval, so the focus stays on the photo
  v.pending = box; placeOval(v.u.pend, box); v.u.pend.hidden = false; v.u.markTag.hidden = false;
  v.u.say.placeholder = SAY_OVAL; if (!stay) v.u.say.focus();
}
function setMarking(on) {
  if (on && v.view !== 'edit') v.select('ai');   // a mark is placed on the edit, not on a step or a try
  if (v.tools && (on || v.tools.mode === 'mark')) v.tools.setMode(on ? 'mark' : 'none');
  v.marking = on; v.u.mark.setAttribute('aria-pressed', String(on));
  if (on && v.picking) setPicking(false);
  v.u.frame.classList.toggle('marking', v.marking || v.picking);
  if (!on) clearPending();
}
/* ---- the grey point (F34) -------------------------------------------------------------------- */
function paintNeutral() {
  const p = getPhoto(v.file.path).neutral, u = v.u;
  u.greyChip.hidden = !p; u.greyDot.hidden = !p || !v.unframed || (v.tools && !v.tools.ready);
  if (p) { u.greyDot.style.left = p[0] * 100 + '%'; u.greyDot.style.top = p[1] * 100 + '%'; }
}
function setNeutral(p) {
  const base = getPhoto(v.file.path).base;
  updatePhoto(v.file.path, { neutral: p || undefined, ...(p && base ? { base: { ...base, wb: null, wb_bias: [0, 0] } } : {}) });
}
function setPicking(on) {
  if (v.tools && (on || v.tools.mode === 'neutral')) v.tools.setMode(on ? 'neutral' : 'none');
  v.picking = on; v.u.grey.setAttribute('aria-pressed', String(on));
  if (on && v.marking) setMarking(false);
  v.u.frame.classList.toggle('marking', v.marking || v.picking);
}
function wireFrame() {   // drag draws an oval while marking; otherwise holding the photo shows the original
  const f = v.u.frame, handle = v.u.splitControl; let a = null, pan = null, splitPointer = null;
  const pt = e => {
    const r = f.getBoundingClientRect(); if (!(r.width > 0 && r.height > 0)) return null;
    return [Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)), Math.min(1, Math.max(0, (e.clientY - r.top) / r.height))];
  };
  const boxOf = (p, q) => [Math.min(p[0], q[0]), Math.min(p[1], q[1]), Math.max(p[0], q[0]), Math.max(p[1], q[1])];
  const moveSplit = e => { const p = pt(e); if (p) { v.splitAt = Math.round(p[0] * 100); showing(); } };
  handle.addEventListener('keydown', e => {
    const step = e.shiftKey ? 10 : 1;
    const value = { ArrowLeft: v.splitAt - step, ArrowRight: v.splitAt + step,
      ArrowDown: v.splitAt - step, ArrowUp: v.splitAt + step, PageDown: v.splitAt - 10,
      PageUp: v.splitAt + 10, Home: 0, End: 100 }[e.key];
    if (value === undefined) return;
    e.preventDefault(); e.stopPropagation(); v.splitAt = Math.max(0, Math.min(100, value)); showing();
  });
  const startPan = e => {
    pan = { x: e.clientX, y: e.clientY, left: v.u.canvas.scrollLeft, top: v.u.canvas.scrollTop };
    f.setPointerCapture(e.pointerId); e.preventDefault();
  };
  // Run before the crop and mask listeners. A temporary pan never starts a stroke.
  f.addEventListener('pointerdown', e => {
    if (v.space && v.zoom && e.button === 0 && e.isPrimary !== false) {
      e.stopImmediatePropagation(); startPan(e);
    }
  }, true);
  f.addEventListener('pointerdown', e => {
    if (e.button !== 0 || e.isPrimary === false) return;
    if (!handle.hidden && (!v.zoom || handle.contains(e.target))) {
      splitPointer = e.pointerId; f.setPointerCapture(e.pointerId); handle.focus({ preventScroll: true });
      e.preventDefault(); moveSplit(e); return;
    }
    if (v.studio?.inspecting) { if (v.zoom) startPan(e); return; }
    if ((v.marking || v.picking) && v.tools && !v.tools.ready) { e.preventDefault(); say('Opening the uncropped photo. Place your mark when it is ready.'); return; }
    if (v.picking) {
      const p = pt(e); if (p) { e.preventDefault(); setNeutral(p.map(n => Math.round(n * 1e4) / 1e4)); setPicking(false); }
      return;
    }
    if (!v.marking) {
      if (v.zoom) startPan(e);
      else if (!v.split) setHold(true);
      return;
    }
    const p = pt(e); if (!p) return;
    e.preventDefault(); clearPending(); a = p;
    try { f.setPointerCapture(e.pointerId); } catch (_) { /* a synthetic pointer */ }
  });
  f.addEventListener('pointermove', e => {
    if (splitPointer === e.pointerId) { moveSplit(e); return; }
    if (pan) { v.u.canvas.scrollLeft = pan.left + pan.x - e.clientX; v.u.canvas.scrollTop = pan.top + pan.y - e.clientY; return; }
    if (!a) return; const q = pt(e); if (!q) return;
    placeOval(v.u.pend, boxOf(a, q)); v.u.pend.hidden = false;
  });
  f.addEventListener('pointerup', e => {
    if (splitPointer === e.pointerId) { moveSplit(e); splitPointer = null; return; }
    pan = null; setHold(false); if (!a) return;
    const q = pt(e) || a, box = boxOf(a, q).map(n => Math.round(n * 1e4) / 1e4); a = null;
    if (box[2] - box[0] < MIN_SIDE || box[3] - box[1] < MIN_SIDE) clearPending(); else setPending(box);
  });
  f.addEventListener('lostpointercapture', e => { pan = null; if (splitPointer === e.pointerId) splitPointer = null; });
  f.addEventListener('pointercancel', () => { splitPointer = null; pan = null; setHold(false); if (a) { a = null; clearPending(); } });
  f.addEventListener('pointerleave', () => { if (!a) setHold(false); });
  f.addEventListener('keydown', e => {   // with Mark on: Enter places an oval, arrows move it, Shift + arrows resize it, Enter confirms
    if (!v.marking || e.metaKey || e.ctrlKey || e.altKey) return;
    if (v.tools && !v.tools.ready) { e.preventDefault(); say('Opening the uncropped photo…'); return; }
    const d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    if (e.key !== 'Enter' && !(d && v.pending)) return;
    e.preventDefault(); e.stopPropagation();   // not the Photo's own arrow keys, which change photo
    if (e.key === 'Enter') {
      if (v.pending) v.u.say.focus();
      else { setPending([0.3, 0.3, 0.7, 0.7], true); say('Oval placed. Arrow keys move it, Shift and arrow keys resize it, Enter to say what changes.'); }
      return;
    }
    const [x0, y0, x1, y1] = v.pending, s = 0.02, r = n => Math.round(n * 1e4) / 1e4;
    if (e.shiftKey) setPending([x0, y0, r(Math.min(1, Math.max(x0 + MIN_SIDE, x1 + d[0] * s))), r(Math.min(1, Math.max(y0 + MIN_SIDE, y1 + d[1] * s)))], true);
    else {
      const dx = Math.max(-x0, Math.min(1 - x1, d[0] * s)), dy = Math.max(-y0, Math.min(1 - y1, d[1] * s));
      setPending([r(x0 + dx), r(y0 + dy), r(x1 + dx), r(y1 + dy)], true);
    }
  });
}
function submitSay(ev) {
  ev.preventDefault();
  const t = v.u.say.value.trim(); if (!t) return;
  const l = v.list;
  if (v.pending) {
    if (l.filter(isMark).length >= MAX_MARKS) return say('This photo has 20 marks; remove one first.', 'bad');
    if (t.length > 300) return say('Keep what the oval should change under 300 characters.', 'bad');
    l.push({ box: v.pending, kind: 'auto', edit: t }); setMarking(false);
  } else {
    if (textOf([...l, t]).length > MAX_TEXT) return say('Too many changes on this photo; remove one first.', 'bad');
    l.push(t);
  }
  v.u.say.value = ''; saveEntries(); drawChips(); refresh();
}

/* ---- chips ----------------------------------------------------------------------------------- */
function markState(c, info, finder) {   // the one quiet line under a mark chip (F37)
  if (!info) return {};
  const pr = info.problems || [];
  if (pr.length) { const m = /^not understood \((.*?)\): "/.exec(pr[0]); return { text: m ? m[1] : 'not understood', bad: true }; }
  const w = info.word || 'thing', held = { clamped: ' · held back in part', blocked: ' · held back' }[info.status] || '';
  if (info.kind === 'thing') {
    if (info.found) return { text: 'the ' + w + held };
    return { text: info.why === 'bigger' ? 'That is part of something bigger' : info.why === 'small' ? 'The ' + w + ' is too small here' : 'No ' + w + ' found in the oval', useOval: true };
  }
  if (info.kind === 'area') return { text: 'the oval' + held + (finder === 'sam3' && c.kind === 'auto' ? '. Name the thing to follow its outline: this jacket' : '') };
  return {};
}
// A named thing that the rough finder cannot look for is not "not found" (F151).
const notLooked = (w, j) => w.mask?.found === false && w.mask.kind === 'named' && unlooked(j.finds, w.target);
const setupButton = cls => button('Set up object selection', () => openSettings('setup'), { class: cls });
// What one change became: what was found, the parts, the control and value, anything held back. Chips and Explain.
function walkLines(w, j) {
  const out = [], line = text => out.push(el('p', null, text));
  if (notLooked(w, j)) { line(roughOnly(j.finds)); out.push(setupButton('link')); }
  else if (w.mask?.line) line(w.mask.line);
  if ((w.parts || []).length) line(w.parts.map(q => q.label + ' ' + pct(q.share)).join(' · '));
  (w.tools || []).forEach(t => (t.applied || []).forEach(a => line(
    (t.name || t.op) + ' asked ' + fmtVal(t.op, t.asked) + ': ' + a.part + ' ' + fmtVal(t.op, a.value) + (a.state === 'held' || a.state === 'blocked' ? ' (' + a.state + ')' : ''))));
  (w.held || []).forEach(line);
  return out;
}
function drawChips() {
  const ul = v.u.chips, probs = v.u.probs; ul.replaceChildren(); probs.replaceChildren();
  v.u.noChanges.hidden = !!(v.list.length || (getPhoto(v.file.path).edit_steps || []).length);
  const l = v.list, a = curAnswer() || {}, pl = a.instruction_problems || [];
  const finder = (((a.result || {}).audit || {}).run_config || {}).backend;
  let k = 0;
  const done = () => { saveEntries(); drawChips(); refresh(); };
  l.forEach((e, i) => {
    const li = el('li', { class: 'pchip' }), row = el('div', { class: 'row' });
    const x = button('×', () => { l.splice(i, 1); done(); }, { class: 'x', 'aria-label': 'Remove: ' + (isMark(e) ? e.edit : e) });
    if (!isMark(e)) {
      const t = norm(e), bad = pl.find(line => { const s = line.indexOf('"'), z = line.lastIndexOf('"'); return s >= 0 && z > s && t.includes(norm(line.slice(s + 1, z))); });
      row.append(el('span', { class: 'txt' }, e));
      if (bad) { li.classList.add('flag'); li.title = bad; }
      if ((a.result && a.result.adjustments || []).some(j => j.via === 'local' && j.source && t.includes(j.source))) row.append(el('small', null, 'local model'));
      row.append(x); li.append(row);
      for (const w of a.walkthrough || []) {
        if (String(w.target).startsWith('mark:') || !(w.sources || []).some(s => t.includes(norm(s)))) continue;
        li.append(el('div', { class: 'st' }, w.mask?.found === false ? el('p', { class: 'warn' }, (notLooked(w, a) ? 'not looked for' : w.mask.small ? 'too small' : 'not found') + ' · not applied') : null, ...walkLines(w, a)));
      }
    } else {
      const info = (a.marks || [])[k++], st = markState(e, info, finder);
      row.append(el('span', { class: 'glyph', 'aria-hidden': 'true' }), el('span', { class: 'txt' }, e.edit), x); li.append(row);
      if (st.bad) li.classList.add('flag');
      if (st.text) {
        li.append(el('div', { class: 'st' + (st.bad ? ' warn' : '') }, st.text,
          st.useOval ? button('Use the oval', () => { e.kind = 'area'; done(); }, { class: 'link' }) : null));
      }
      hover(li, () => {
        ghost(e.box);
        tint((a.mark_overlays || []).filter(o => info && (info.targets || []).includes(o.target)), 'var(--mark)');
      });
    }
    ul.append(li);
  });
  pl.forEach(line => probs.append(el('p', { class: 'warn' }, line)));
}

/* ---- views ----------------------------------------------------------------------------------- */
function setView(name) {
  if (name !== 'edit' && v.tools) v.tools.setMode('none');
  const prev = v.view; v.view = name; v.latch = false; setHold(false);
  if (prev === 'try' && name !== 'try') endPractice();
  if (name !== 'how') v.tools?.outlineRegions([]);
  const u = v.u;
  u.which.hidden = name !== 'try' || !(v.tried && v.tried.compare);
  u.panels.how.hidden = name !== 'how'; u.panels.try.hidden = name !== 'try';
  if (name === 'edit') paintEdit(); else if (name === 'how') paintHow(); else paintTry();
  showing(); v.studio?.sync(); refresh();  // a cached preview may not trigger another paint
}
function paintEdit() {
  const j = v.answer, u = v.u;
  if (!j) setThumbs(); else { setImg(u.before, j.before); setImg(u.after, j.after); metaLine(j); }
  u.before.alt = 'Original'; u.after.alt = 'Edited photo'; u.engine.removeAttribute('src');
  paintMasks(); drawChips(); paintCheck(); paintSet(j); showing(); if (j && v.tools) { v.tools.acceptPreview(j); paintNeutral(); }
}

// Light: the whole-photo values of the answer on screen, read only. They hold the user's own offsets too.
function paintSet(j) {
  const set = Object.entries(j?.result?.global_settings || {}).filter(([, x]) => typeof x === 'number' && x !== 0);
  const names = Object.fromEntries((j?.editor?.sliders || []).map(s => [s.op, s.op === 'saturation' ? 'Color' : s.name]));
  // A picked or copied white balance, a LUT file and a grain amount from Settings are the user's, not AutoEdit's.
  const mine = new Set(['lut']);
  if (j?.result?.audit?.neutral || (getPhoto(v.file.path).base?.wb_bias || []).some(Boolean)) mine.add('temp').add('tint');
  if (runOptions().grain !== undefined) mine.add('grain');
  v.u.autoSet.hidden = !set.length;
  v.u.autoSetList.replaceChildren(...set.map(([op, x]) => el('li', null, (names[op] || opName(op)) + ' ' + fmtVal(op, x) + (mine.has(op) ? ' · yours' : ''))));
  v.u.autoSetMine.hidden = !(j?.result?.adjustments || []).some(a => a.target === 'global');
}

/* ---- the edit strip and what is yours --------------------------------------------------------- */
// How far a recorded step moved the picture: the mean change in levels of 255.
const sizeWord = n => n == null ? 'not measured' : n < 0.05 ? 'none' : n < 1 ? 'slight' : n < 3 ? 'small' : n < 8 ? 'medium' : 'large';
const levels = n => Math.round(n * 10) / 10;
const controlName = op => op === 'saturation' ? 'Color' : opName(op);
function yours() {
  const p = getPhoto(v.file.path), g = p.photo_geometry, set = o => Object.entries(o || {}).filter(([, x]) => x);
  const sliders = set(p.sliders === undefined ? state.folderSliders : p.sliders);
  const regions = Object.entries(p.region_settings || {}).map(([name, ops]) => [name, set(ops)]).filter(([, ops]) => ops.length);
  const parts = [['Sentences and marks', v.list.length], ['Layers, recipes and suggestions', (p.edit_steps || []).filter(s => s.on).length],
    ['Whole-photo sliders', sliders.length], ['Regions with sliders', regions.length], ['Framing', g && (g.crop || g.angle) ? 1 : 0]].filter(([, n]) => n);
  return { count: parts.reduce((a, [, n]) => a + n, 0), title: parts.map(([name, n]) => name + ': ' + n).join(', ') || 'Nothing of yours yet', sliders, regions };
}
const exportWord = file => !file.exported ? 'Not exported yet' : file.dirty ? 'Changed since the last export' : 'Export is current';
function paintStrip() {
  v.studio?.sync();
  const u = v.u, steps = v.editing ? v.moves : [], mine = v.editing ? yours() : null, fine = v.editing && !!getPhoto(v.file.path).manual;
  const word = exportWord(v.file);
  const key = JSON.stringify([steps.map(s => [s.title || s.kind, s.moved]), mine?.count, mine?.title, fine, word]);
  if (key === u.editsKey) return;   // a repaint would drop the focus from a bar
  u.editsKey = key;
  u.edits.replaceChildren(...[
    steps.length ? el('div', { class: 'editor-edits-auto', role: 'group', 'aria-label': 'AutoEdit steps' }, el('span', null, 'AutoEdit · ' + steps.length + ' steps'),
      ...steps.map((s, i) => {
        const name = (s.title || s.kind) + ': ' + (s.moved == null ? '' : 'moved ' + levels(s.moved) + ' levels of 255, ') + sizeWord(s.moved);
        return button('', () => { v.step = i; v.select('learn'); }, { 'aria-label': name, title: name, data: { size: sizeWord(s.moved).replace(' ', '-') } });
      })) : null,
    mine ? button('Yours · ' + mine.count, () => v.select('ai'), { class: mine.count ? 'line yours' : 'line', title: mine.title }) : null,
    fine ? button('Fine-tune', () => v.select('adjust'), { class: 'line' }) : null,
    el('span', { role: 'status' }, word),
    u.drop].filter(Boolean));
}

/* ---- before you share: what the check found, and Hide (F21, F22) ------------------------------ */
const TRACE_NOTE = 'Mosaic and blur keep a trace of what was there: a plate or text can sometimes be read back. Cover copies nothing from under the region.';
function setHide(kind, on) {
  const o = getPhoto(v.file.path), l = new Set(o.hide || []);
  if (on) l.add(kind); else l.delete(kind);
  updatePhoto(v.file.path, { hide: [...l] });
}
function paintCheck() {
  const r = (v.answer || {}).reveal, box = v.u.check; box.replaceChildren(); box.hidden = !r;
  if (!r) return;
  box.append(el('h3', null, 'Before you share'));
  if (r.picture !== 'checked') {
    box.append(el('p', { class: 'fine' }, 'The picture was not checked: it needs SAM 3. File information was.'));
    if ((r.hide_note || '').length) box.append(el('p', { class: 'warn' }, r.hide_note));
    return;
  }
  const o = getPhoto(v.file.path), fromSettings = new Set(settingKinds(runOptions())), mine = new Set(o.hide || []);
  const kinds = [...new Set(r.findings.map(f => f.kind))];
  if (!kinds.length) box.append(el('p', { class: 'fine' }, 'Nothing on the list was found. That is not a statement that the photo is safe to share.'));
  const ul = el('ul', { class: 'pchips' });
  kinds.forEach(k => {
    const fs = r.findings.filter(f => f.kind === k), label = fs[0].label || k, on = fromSettings.has(k) || mine.has(k);
    const b = button(on ? 'Show again' : 'Hide', () => setHide(k, !on), { class: 'line', 'aria-pressed': String(on), disabled: fromSettings.has(k),
      title: fromSettings.has(k) ? 'Hidden by your Settings' : '' });
    ul.append(el('li', { class: 'pchip' }, el('div', { class: 'row' },
      el('span', { class: 'txt' }, label + (fs.length > 1 ? ' (' + fs.length + ')' : '') + (fs[0].weak ? ' · may miss' : '')), b)));
  });
  if (kinds.length) box.append(ul);
  if (r.more) box.append(el('p', { class: 'fine' }, 'and ' + r.more + ' more not listed; Hide covers them too.'));
  (r.hidden || []).forEach(h => box.append(el('p', { class: 'fine' }, 'Hidden in the saved picture: ' + (h.label || h.kind) + ' · ' + h.method + (h.trace ? ' · keeps a trace' : ''))));
  if (r.hide_note) box.append(el('p', { class: 'warn' }, r.hide_note));
  if (kinds.length) {
    const sel = el('select', { id: 'hidemethod', on: { change: e => { updatePhoto(v.file.path, { hideMethod: e.target.value }); } } },
      ...['cover', 'mosaic', 'blur'].map(m => el('option', { value: m }, nice(m))));
    sel.value = o.hideMethod || state.settings.hide_method || 'cover';
    box.append(el('div', { class: 'field' }, el('label', { htmlFor: 'hidemethod' }, 'How to hide'), sel), el('p', { class: 'fine' }, TRACE_NOTE));
  }
}

/* ---- how it was done ------------------------------------------------------------------------- */
function lines(box, o) {
  [['does', ''], ['when', 'When: '], ['watch', 'Watch: ']].forEach(([k, pre]) => { if (o && o[k]) box.append(el('p', null, pre + o[k])); });
}
function paintHow() {
  const j = v.how, ch = v.u.hChanges, st = v.u.hSteps; ch.replaceChildren(); st.replaceChildren(); v.u.hDetail.replaceChildren();
  if (!j) { setThumbs(); drawChips(); showing(); return; }
  const walk = j.walkthrough || [], mine = yours(), steps = j.steps || [];
  v.u.stepsTitle.textContent = 'AutoEdit · ' + steps.length + ' steps';
  v.u.yoursTitle.textContent = 'Yours · ' + mine.count;
  walk.forEach(w => {
    const li = el('li', { tabIndex: 0 }), lab = el('p', { class: 'lab' }, w.label || niceName(w.target)), m = w.mask || {};
    (w.sources || []).forEach(s => lab.append(' ', el('q', null, s)));
    const word = notLooked(w, j) ? 'not looked for' : m.found === false ? (m.small ? 'too small' : 'not found') : STATUS_WORD[w.status] || w.status || '';
    if (word) lab.append(' · ' + word);
    li.append(lab);
    li.append(...walkLines(w, j));
    hover(li, () => {
      ghost(m.box); const marks = (j.mark_overlays || []).filter(o => o.target === w.target);
      if (marks.length) tint(marks, 'var(--mark)'); else tint((j.mask_overlays || []).filter(o => m.name && o.name === m.name), undefined, j.mask_overlays);
    });
    ch.append(li);
  });
  const p = getPhoto(v.file.path);
  for (const step of p.edit_steps || []) {
    ch.append(el('li', null, (step.origin === 'manual' ? 'Adjustment layer' : step.origin === 'recipe' ? 'Recipe' : 'Gemini') + ' · ' + step.label +
      (step.on ? ' · ' + pct(step.amount) : ' · Off'), step.reason ? el('p',null, step.reason) : null));
  }
  for (const [target, values] of [['Light', mine.sliders], ...mine.regions.map(([name, ops]) => [nice(name), ops])]) {
    for (const [op, value] of values) ch.append(el('li',null, target + ' · ' + controlName(op) + ' ' + fmtVal(op, value)));
  }
  if (p.manual) {
    const row = el('li', null, 'Fine-tune · LightCraft'); ch.append(row);
    api('/editor/manual?path=' + encodeURIComponent(v.file.path)).then(stage => {
      if (stage.manual?.sha256 !== p.manual.sha256) return;
      const changes = (stage.changed || []).map(key => {
        const parts = key.split('.');
        const label = parts.map(nice).join(' › ');
        const value = parts.reduce((settings, name) => settings?.[name], stage.settings);
        if (key === 'light.exposure' && Number.isFinite(value)) return label + ' ' + fmtVal('exposure', value);
        return Number.isFinite(value) ? label + ' ' + Number(value.toFixed(3)) : label;
      });
      row.textContent = 'Fine-tune · ' + (changes.join(', ') || 'LightCraft');
    }).catch(() => {});
  }
  steps.forEach((s, i) => st.append(el('li', null, button(s.title || s.kind, () => chooseStep(i)), el('small', null, ' ' + sizeWord(s.moved)))));
  chooseStep(Math.min(v.step, Math.max(0, steps.length - 1)));
}
function chooseStep(i) {
  const j = v.how, steps = (j && j.steps) || []; if (!steps.length) return;
  v.step = Math.max(0, Math.min(steps.length - 1, i)); const s = steps[v.step], u = v.u;
  setImg(u.after, s.after); setImg(u.before, steps[v.step - 1]?.after || j.before);
  u.after.alt = 'Step ' + (v.step + 1); u.before.alt = 'Before step ' + (v.step + 1);
  [...u.hSteps.querySelectorAll('button')].forEach((b, k) => { if (k === v.step) b.setAttribute('aria-current', 'step'); else b.removeAttribute('aria-current'); });
  say('Step ' + (v.step + 1) + ' of ' + steps.length + ' · ' + (s.title || s.kind));
  u.lessonTitle.textContent = s.title || s.kind;
  u.previousStep.disabled = v.step === 0;
  u.nextStep.disabled = v.step === steps.length - 1;
  v.tools?.outlineRegions((s.where || []).map(w => w.target), j.mask_overlays);
  const d = u.hDetail; d.replaceChildren();
  if ((s.kind === 'tools' || s.kind === 'grain') && (s.tools || []).length) {
    s.tools.forEach(t => { const b = el('div', null, el('strong', null, toolText(t))); lines(b, t); d.append(b); });
  } else { const b = el('div'); lines(b, s); if (b.childNodes?.length) d.append(b); }
  d.append(el('p', null, s.moved == null ? 'How far it moved the picture is not measured.' : 'Moved ' + levels(s.moved) + ' levels of 255 on average'));
  (s.where || []).forEach(w => {
    const r = el('p', { class: 'where', tabIndex: 0 }, w.target + ' ' + pct(w.coverage) + ((w.tools || []).length ? ' · ' + w.tools.map(toolText).join(', ') : ''));
    hover(r, () => tint((j.mask_overlays || []).filter(o => o.name === w.target || o.name === w.name), undefined, j.mask_overlays));
    d.append(r);
  });
  if (s.kind === 'regions') {
    const idle = (j.objects || []).filter(o => o.found && !(s.where || []).some(w => w.target === o.name));
    if (idle.length) d.append(el('p', null, 'Found, with no adjustment: ' + idle.map(o => nice(o.label || o.name)).join(', ')));
  }
  const typed = (s.typed || []).map(k => (j.walkthrough || [])[k]).filter(Boolean);
  if (typed.length) d.append(el('p', null, 'Your changes here: ' + typed.map(w => w.label || niceName(w.target)).join(', ')));
  // A step's notes also say what the edit did (teach.NOTES); only guards and limits held something back.
  const limit = n => HELD_NOTES.some(p => n.startsWith(p)), notes = s.notes || [], also = notes.filter(n => !limit(n));
  const held = [...notes.filter(limit), ...typed.flatMap(w => w.held || [])];
  d.append(el('p', null, held.length ? 'Held back:' : 'Held back: nothing.'), ...held.map(line => el('p', null, line)));
  if (also.length) d.append(el('p', null, 'Also:'), ...also.map(line => el('p', null, line)));
  const areas = (s.where || []).filter(w => w.tools?.length && s.kind === 'regions');
  for (const area of areas) d.append(button('Try it yourself · ' + nice(area.target),
    () => beginPractice(s, area.target, area.tools), {class:'line'}));
  if (!areas.length && (s.tools || []).length) d.append(button('Try this step yourself', () => beginPractice(s, '', s.tools), {class:'line'}));
  showing();
}

/* ---- try it yourself ------------------------------------------------------------------------- */
function beginPractice(step, target, tools) {
  const body = previewBody(), defs = v.how?.editor?.sliders || [];
  const supported = tools.filter(t => defs.some(d => d.op === t.op));
  if (!supported.length) { say('This step uses a tool outside the practice sliders.'); return; }
  const offsets = target ? body.region_settings?.[target] || {} : body.photo_settings || {};
  v.practice = {target, offsets, tools:supported, signature:JSON.stringify(body)};
  v.sliders = Object.fromEntries(supported.map(t => [t.op,t.value]));
  v.u.practiceTitle.textContent = (target ? nice(target) + ' · ' : '') + (step.title || step.kind);
  v.u.tSliders.replaceChildren(); v.u.tLesson.replaceChildren(); v.tried = null;
  setView('try'); v.u.tryTitle.focus();
}
function practiceOffsets() {
  const {offsets, tools} = v.practice, values = {...offsets}, defs = v.how.editor.sliders;
  for (const {op,value} of tools) {
    const d = defs.find(x => x.op === op), offset = (offsets[op] || 0) + (v.sliders[op] ?? value) - value;
    values[op] = Number(Math.max(d.min, Math.min(d.max, offset)).toFixed(4));
    if (!values[op]) delete values[op];
  }
  return values;
}
function practiceRequest() {
  const body = previewBody(), {target} = v.practice, values = practiceOffsets();
  if (target) body.region_settings = {...body.region_settings, [target]:values};
  else body.photo_settings = values;
  return body;
}
function applyPractice() {
  const p = v.practice;
  if (!p || p.signature !== JSON.stringify(previewBody())) { say('Your photo changed. Reopen this step to practice on the current edit.'); return; }
  const values = practiceOffsets(), patch = p.target ? {region_settings:{...getPhoto(v.file.path).region_settings,[p.target]:values}} : {sliders:values};
  leavePractice(); updatePhoto(v.file.path, patch);
}
// The button that had the focus hides with the practice panel.
function leavePractice() { setView('how'); v.u.stepsTitle.focus(); }
function endPractice() {
  v.u.tSliders.replaceChildren(); v.u.tLesson.replaceChildren(); v.sliders = {}; v.practice = null; v.tried = null;
  v.compare = false; v.u.compare.setAttribute('aria-pressed', 'false'); paintCompare(null);
  const flight = v.flights.try;
  if (flight) { flight.controller?.abort(); delete v.flights.try; }
}
function paintTry() {
  const j = v.tried, u = v.u;
  u.practiceBits.hidden = u.practiceTitle.hidden = !v.practice; u.freeBits.hidden = !!v.practice;
  if (!j) { setThumbs(); drawChips(); showing(); return; }
  setImg(u.before, j.before); setImg(u.after, j.after); u.after.alt = 'Edited photo'; u.before.alt = 'Original'; tint([]);
  const box = u.tSliders;
  const sliders = v.practice ? (j.editor?.sliders || []).filter(d => v.practice.tools.some(t => t.op === d.op)) : (j.try || {}).sliders || [];
  if (!box.childNodes.length) sliders.forEach(s => {
    const id = 'sl_' + s.op, val = el('span', { class: 'num' }), r = el('input', { type: 'range', id, min: s.min, max: s.max, step: s.step });
    r.dataset.op = s.op;
    const set = x => { const t = fmtVal(s.op, +x); val.textContent = t; r.setAttribute('aria-valuetext', t); };
    r.value = v.sliders[s.op] || 0; set(r.value);
    const teach = () => { const L = u.tLesson; L.replaceChildren(el('strong', null, s.name || s.op)); lines(L, s); };
    r.addEventListener('input', () => set(r.value)); r.addEventListener('focus', teach); r.addEventListener('pointerdown', teach);
    r.addEventListener('change', () => { const n = +r.value; if (v.practice || n) v.sliders[s.op] = n; else delete v.sliders[s.op]; set(r.value); refresh(); });
    box.append(el('div', { class: 'sl' }, el('div', { class: 'row' }, el('label', { htmlFor: id }, s.name || s.op), val), r));
  });
  const c = j.compare;
  u.which.hidden = !c; if (!c) v.which = 'yours';
  if (c) setImg(u.engine, c.engine);
  paintCompare(c); syncWhich(); showing();
}
function syncWhich() {
  v.u.whichYours.setAttribute('aria-pressed', String(v.which === 'yours')); v.u.whichEngine.setAttribute('aria-pressed', String(v.which === 'engine'));
}
function paintCompare(c) {
  const u = v.u, f = u.tFacts, tb = u.tBody; f.replaceChildren(); tb.replaceChildren(); u.tSaid.textContent = '';
  u.tTable.hidden = !c; if (!c) return;
  [...(c.checks || [])].sort((a, b) => (b.flag ? 1 : 0) - (a.flag ? 1 : 0)).forEach(k => {
    f.append(el('li', { class: k.flag ? 'warn' : '' }, (k.name || k.key) + ': ' + k.line));
  });
  const groups = new Map();
  (c.tools || []).forEach(t => { if (!groups.has(t.where)) groups.set(t.where, []); groups.get(t.where).push(t); });
  [...groups.keys()].sort((a, b) => (a === 'global' ? 0 : 1) - (b === 'global' ? 0 : 1)).forEach(w => {
    tb.append(el('tr', { class: 'grp' }, el('th', { colSpan: 3, scope: 'colgroup' }, whereName(w))));
    groups.get(w).forEach(t => tb.append(el('tr', null, el('td', null, t.name || t.op),
      el('td', { class: 'n' }, fmtVal(t.op, t.yours) + (t.set != null && t.set !== t.yours ? ' (set ' + fmtVal(t.op, t.set) + ')' : '')),
      el('td', { class: 'n' }, fmtVal(t.op, t.engine)))));
  });
  const s = c.said || {}, q = x => x ? 'quality ' + x.quality + (x.needs_review ? ', worth a look' : '') : '';
  u.tSaid.textContent = 'Your version: ' + q(s.yours) + '. AutoEdit: ' + q(s.engine) + '.';
}

/* ---- save ------------------------------------------------------------------------------------ */
function linkBrowserDrop(me, drop) {
  openSheet('Link original photo', (body, close) => {
    const status = el('p', {role:'status'});
    const pick = button('Choose original', async () => {
      pick.disabled = true;
      try {
        const {path} = await api('/pick?kind=file', {});
        if (!path || v !== me) return;
        await api('/editor/import', {path, expected_drop:drop.sha256});
        if (v !== me) return;
        const edits = getPhoto(me.file.path);
        if (edits.manual) { status.textContent = 'Export this manual version in Fine-tune before opening another original.'; return; }
        const {history, future, manual, ...local} = edits;
        const opened = await loadPhotoPath(path);
        if (!opened) return;
        const prior = getPhoto(path);
        const hasPrior = Object.keys(prior).some(k => !['history','future'].includes(k));
        if (Object.keys(local).length && !hasPrior) updatePhoto(path, local);
        close();
        toast(hasPrior && Object.keys(local).length ? 'Opened the original with its saved edit. The browser copy keeps its own changes.' :
          'Original linked. Exports go beside this photo.');
      } catch (error) { status.textContent = error.message; }
      finally { pick.disabled = false; }
    }, {class:'primary'});
    body.append(el('p', null, 'Choose the same file on disk to keep the project and its exports beside the original.'), pick, status);
  });
}
async function openSaved() {
  const me = v, path = me.file.exported;
  if (!path || me.file.dirty) return;
  try {
    if (await persistProject() === false || v !== me || me.file.dirty) return;
    await loadPhotoPath(path);
  } catch (error) { toast('Could not open the saved copy. ' + error.message); }
}
// What an export was made from: the photo's edit and the run options. The same again means it is current.
// `preset` is the Export as choice an export was sent with, which may no longer be the current one.
const exportState = (path, preset = state.exportPreset, local = false) => {
  const run = local ? onComputer(runOptions()) : runOptions();
  if (preset !== state.exportPreset) { if (preset) run.export = preset; else delete run.export; }
  return JSON.stringify({ photo: getPhoto(path), run });
};
async function save() {   // only through u.exportCurrent, which holds the button while this runs
  if (!v?.editing) return;
  if (v.draftSliders) { const sliders = Object.fromEntries(Object.entries(v.draftSliders).filter(([, value]) => value)); v.draftSliders = null; updatePhoto(v.file.path, { sliders }); }
  const me = v, u = me.u;
  // Cloud refine switched on for this open photo waits for Run AI Edit, as its preview does: until then Export is local too.
  // The saved state records what was sent: rules, so the file is not current once the cloud decides.
  let b = previewBody(), local = false;
  if (sends(b) && !me.ran) { b = onComputer(b); local = true; }
  const savedState = exportState(v.file.path, state.exportPreset, local);
  u.saved.className = 'fine'; u.saved.textContent = 'Saving…'; u.saved.removeAttribute('title');
  try {
    const j = await api('/run-one', b), out = String(j.image_out || ''), name = out.split(/[\\/]/).pop() || 'the photo';
    toast('Saved ' + name + ' in AutoEdit Exports');
    me.file.exported = out; me.file.status = (j.result || {}).needs_review ? 'review' : 'finished';
    noteScene(me.file, j);
    me.file.exportedState = savedState; me.file.dirty = savedState !== exportState(me.file.path);
    await persistProject(); if (v === me) { copyState(); paintStrip(); }
    if (v === me) { u.saved.textContent = me.file.dirty ? 'Saved the earlier version. New changes still need saving.' : 'Saved to ' + (out || 'AutoEdit Exports'); u.saved.title = out;
      if (out) u.saved.append(button('Show export', () => runTool('reveal', {path:out}).catch(e => toast(e.message)), {class:'link'})); }
    return true;
  } catch (e) {
    if (v === me) { u.saved.className = 'bad'; u.saved.textContent = e.message; }
    if (v !== me || u.sidebar.active() !== 'ai' || document.getElementById('sheet').open) toast(e.message);   // the note is in AI Edit, under a sheet
  }
}

/* ---- copy to similar ------------------------------------------------------------------------- */
// The sync tool reads the exported file's sidecar, so it needs this photo saved first. It holds the server's slow-job lock,
// so nothing runs until the button is pressed: the first press counts the similar photos, the Copy it offers does the copy.
function copyState() {
  const ready = !!v.file.exported && !v.file.dirty;
  for (const button of [v.u.copy, v.u.openEdited]) {
    if (!button) continue;
    button.disabled = !ready; button.title = ready ? '' : 'Export this photo’s current changes first';
  }
}
async function copyAsk() {
  const me = v, u = me.u, target = me.file.exported; if (!target || me.file.dirty) return;
  u.copy.disabled = true; u.copyRes.textContent = 'Looking for similar photos…';
  try {
    const report = await runTool('sync', { target, dry_run: true }), candidates = report.targets || [];
    if (v !== me) return;
    u.copyRes.textContent = candidates.length ? '' : 'No similar photos found.';
    if (candidates.length) openSheet('Copy to similar photos', (body, close) => {
      const selected = new Set(candidates.map(t => t.sidecar)), categories = new Set(['tone', 'color', 'white_balance', 'detail']);
      const list = el('div', { class: 'editor-copy-list' }), count = el('p', { class: 'fine', role: 'status' });
      const match = el('input', { type: 'checkbox', checked: true });
      const apply = button('Copy changes', () => {
        const opts = { targets: [...selected], categories: [...categories], match_exposure: match.checked };
        close(); copyNow(target, opts);
      }, { class: 'primary' });
      const paint = () => { count.textContent = selected.size + ' of ' + candidates.length + ' photos selected'; apply.disabled = !selected.size || (!categories.size && !match.checked); };
      const checks = [];
      for (const t of candidates) {
        const input = el('input', { type: 'checkbox', checked: true, on: { change: e => { if (e.target.checked) selected.add(t.sidecar); else selected.delete(t.sidecar); paint(); } } });
        checks.push([input, t.sidecar]); list.append(el('label', null, input, ' ' + (t.image || t.sidecar).split(/[\\/]/).pop()));
      }
      const types = el('fieldset', { class: 'editor-copy-types' }, el('legend', null, 'What to copy'));
      for (const [key, label] of [['tone', 'Light and tone'], ['color', 'Color'], ['white_balance', 'White balance'], ['detail', 'Detail']]) {
        types.append(el('label', null, el('input', { type: 'checkbox', checked: true, on: { change: e => { if (e.target.checked) categories.add(key); else categories.delete(key); paint(); } } }), ' ' + label));
      }
      match.addEventListener('change', paint);
      body.append(el('p', { class: 'fine' }, 'Copy selected adjustments from the saved photo. Each photo keeps its own automatic edit. Marks stay on their original photo.'),
        types, el('label', { class: 'editor-copy-match' }, match, ' Match exposure to this photo'),
        el('div', { class: 'editor-history' }, button('Select all', () => { checks.forEach(([c, p]) => { c.checked = true; selected.add(p); }); paint(); }, { class: 'link' }),
          button('Clear selection', () => { selected.clear(); checks.forEach(([c]) => { c.checked = false; }); paint(); }, { class: 'link' })),
        count, list, apply); paint();
    });
  } catch (e) { if (v === me) u.copyRes.textContent = e.message; }
  if (v === me) copyState();
}
const photoValues = value => Object.fromEntries(Object.entries(value || {}).filter(([key]) => !['history', 'future'].includes(key)));
const photoSignature = value => JSON.stringify(photoValues(value));
const exportSidecar = path => String(path || '').replace(/\.[^./\\]+$/, '.autoedit.json');
function copiedPatch(result, previous) {
  return { base: { adjustments: (result.adjustments || []).filter(a => a.scope === 'photo' && !String(a.target).startsWith('mark:')),
    selected_regions: result.selected_regions || [], wb: result.wb || null,
    ...(result.auto_shoot ? {auto_shoot:result.auto_shoot} : {exposure_bias:result.exposure_bias || 0, wb_bias:result.wb_bias || [0, 0]}) }, sliders: {}, region_settings: {}, edit_steps: undefined,
    entries: (previous.entries || []).filter(okMark), neutral: undefined };
}
const copiedFile = result => ({ dirty: false, status: result.needs_review ? 'review' : 'finished', ...(result.image ? { out: result.image } : {}) });
async function rememberCopied(results, dir, recipients) {
  const changes = [], summary = { kept: 0, changed: 0, outside: 0 };
  for (const result of results || []) {
    if (result.status !== 'synced') continue;
    const known = recipients.find(({ file }) => file.exported && (file.exported === result.image || exportSidecar(file.exported) === result.sidecar));
    if (!known) { summary.outside++; continue; }
    changes.push({ ...known, result, patch: copiedPatch(result, known.photo) });
  }
  if (!changes.length) return summary;
  const applyOpen = async () => {
    for (const item of changes) {
      const file = state.files.find(f => f.path === item.file.path); if (!file) { summary.outside++; continue; }
      if (photoSignature(getPhoto(file.path)) !== photoSignature(item.photo)) { file.dirty = true; summary.changed++; continue; }
      updatePhoto(file.path, item.patch);
      const saved = copiedFile(item.result); file.dirty = false; file.status = saved.status; if (saved.out) file.exported = saved.out;
      summary.kept++;
    }
    await persistProject();
  };
  if (state.dir === dir) { await applyOpen(); return summary; }
  // A copy can outlive its screen. Update the original saved project without touching a
  // different folder's in-memory work, then reflect it if that folder reopened meanwhile.
  const saved = (await api('/project?dir=' + encodeURIComponent(dir))).project;
  if (state.dir === dir) { await applyOpen(); return summary; }
  if (!saved) throw new Error('Copied files were saved, but their project could not be reopened.');
  saved.photos ||= {}; saved.files ||= {};
  for (const item of changes) {
    const previous = saved.photos[item.file.path] || {};
    if (photoSignature(previous) !== photoSignature(item.photo)) { summary.changed++; continue; }
    const after = { ...photoValues(previous), ...item.patch };
    for (const key of Object.keys(after)) if (after[key] === undefined) delete after[key];
    saved.photos[item.file.path] = { ...after, history: [...(previous.history || []), photoValues(previous)].slice(-30), future: [] };
    saved.files[item.file.path] = { ...(saved.files[item.file.path] || {}), ...copiedFile(item.result) };
    summary.kept++;
  }
  await api('/project', { dir, project: saved });
  if (state.dir === dir) { summary.kept = 0; summary.changed = 0; await applyOpen(); }
  return summary;
}
async function copyNow(target, selection = {}) {
  const me = v, u = me.u, dir = state.dir;
  const recipients = state.files.map(file => { loadEntries(file.path); return { file: { path: file.path, exported: file.exported }, photo: getPhoto(file.path) }; });
  u.copy.disabled = true; u.copyRes.textContent = 'Working…';
  try {
    await persistProject();
    const r = await runTool('sync', { target, dry_run: false, ...selection }, m => { if (v === me) u.copyRes.textContent = m; });
    const imported = await rememberCopied(r.targets, dir, recipients), lines = r.lines || ['Done.'];
    if (imported.kept) lines.push('Copied adjustments kept in the project for ' + imported.kept + ' photos.');
    if (imported.changed) lines.push(imported.changed + ' newer photo drafts were kept. Their copied exports are saved separately.');
    if (imported.outside) lines.push(imported.outside + ' copied files are outside this open project.');
    if (v === me) u.copyRes.replaceChildren(...lines.map(l => el('div', null, String(l))));
    else toast(lines[lines.length - 1]);
  } catch (e) { if (v === me) u.copyRes.textContent = e.message; else toast(e.message); }
  if (v === me) copyState();
}

/* ---- editable controls and project history ------------------------------------------------- */
function syncEditControls() {
  if (!v) return;
  const p = getPhoto(v.file.path), u = v.u;
  // The style the preview runs under: the photo's own, else the folder's.
  const style = options().style;
  u.style.value = [...u.style.options].some(o => o.value === style) ? style : 'standard';
  u.sceneOverride.value = p.scene || '';
  if (u.look) u.look.value = p.look === undefined ? state.look : p.look;
  if (u.strength) {
    const auto = likeAuto(options().style);
    u.strengthLabel.textContent = auto ? 'Auto strength' : 'Look strength';
    u.strength.max = auto ? 1.5 : (u.strengthMax ?? 2);
    u.strength.value = options().intensity ?? (auto ? 1 : u.defaultStrength);
    u.paintStrength();
  }
  for (const [op, c] of Object.entries(u.manualInputs || {})) { c.input.value = (p.sliders === undefined ? state.folderSliders || {} : p.sliders)[op] || 0; c.paint(); }
  if (u.copiedChip) u.copiedChip.hidden = !p.base;
  u.undo.disabled = !canUndo(v.file.path);
  u.redo.disabled = !canRedo(v.file.path);
  const ref = options().reference;
  if (u.referenceCaption) u.referenceCaption.textContent = ref ? String(ref).split(/[\\/]/).pop() : 'No reference selected';
  if (u.referenceThumb) { u.referenceThumb.hidden = !ref; if (ref) u.referenceThumb.src = thumbUrl(ref, 320); }
  if (u.referenceRemove) u.referenceRemove.disabled = !ref;
  for (const [name, tile] of u.lookTiles || []) tile.setAttribute('aria-pressed', String(lookNow() === name));
  u.paintStyles?.();
  if (u.referenceStrength) { u.referenceStrength.hidden = !ref; u.referenceStrength.value = p.reference_strength === undefined ? (state.settings.reference_strength === undefined ? u.defaultReferenceStrength : state.settings.reference_strength) : p.reference_strength; }
}
function manualControls(defs) {
  if (!v || !Array.isArray(defs) || !defs.length || v.u.manualInputs) return;
  const me = v, u = me.u; u.manualInputs = {}; u.manual.replaceChildren();
  for (const s of defs) {
    const id = 'edit_' + s.op, val = el('output', { class: 'num', htmlFor: id });
    const input = el('input', { type: 'range', id, min: s.min, max: s.max, step: s.step, title: s.does || '' });
    const paint = () => { const t = +input.value ? fmtVal(s.op, +input.value) : getPhoto(v.file.path).base ? 'No added change' : 'Auto'; val.textContent = t; input.setAttribute('aria-valuetext', t); markYours(+input.value !== 0, input, val); };
    input.addEventListener('input', () => {
      paint(); v.draftSliders = { ...(getPhoto(v.file.path).sliders === undefined ? state.folderSliders || {} : getPhoto(v.file.path).sliders), [s.op]: +input.value }; schedulePreview();
    });
    input.addEventListener('change', () => {
      const sliders = { ...(getPhoto(v.file.path).sliders === undefined ? state.folderSliders || {} : getPhoto(v.file.path).sliders) }, amount = +input.value;
      if (amount) sliders[s.op] = amount; else delete sliders[s.op];
      v.draftSliders = null; updatePhoto(v.file.path, { sliders });
    });
    u.manualInputs[s.op] = { input, paint };
    u.manual.append(el('div', { class: 'sl' }, el('div', { class: 'row' },
      el('label', { htmlFor: id }, s.op === 'saturation' ? 'Color' : s.name || nice(s.op)), val), input));
  }
  syncEditControls();
}
// The bar's Undo and Redo, also Ctrl/Cmd+Z. Fine-tune saves first and reopens on the restored stage.
async function travel(redo = false) {
  const me = v, u = me.u, fine = u.native.active;
  try {
    if (fine) await u.native.leave();
    if (v !== me) return;
    // While editing, the project listener repaints, and may remount the screen: write nothing to it here.
    if ((redo ? redoPhoto : undoPhoto)(me.file.path) && !me.editing) {
      if (fine) arriveOn = 'adjust';
      go('photo', { index: me.index }); return;
    }
    if (fine && v === me) await u.native.activate();
  } catch (error) { toast(error.message); }
}
function resetPhoto() {
  updatePhoto(v.file.path, { look: undefined, intensity: undefined, neutral: undefined, reference: undefined,
    reference_strength: undefined, base: undefined, sliders: undefined, entries: [], hide: undefined, hideMethod: undefined,
    edit_steps: undefined, region_settings: undefined, mask_refinements: undefined, mask_layers: undefined, control_locks: undefined, photo_geometry: undefined, local_only: undefined });
}
/* ---- Looks: three tabs, each built the first time it is shown --------------------------------- */
const FOLDER_ROWS = ['prompt', 'palette', 'palette_strength', 'grain', 'grain_size', 'lut', 'lut_amount'];
const lookNow = () => getPhoto(v.file.path).look ?? state.look;
function looksTab() {
  const me = v, u = me.u;
  let page = 0, controller, shown;
  const note = el('p', { class: 'fine', role: 'status' }), grid = el('div', { class: 'editor-looks' });
  const prev = button('Previous looks', () => { page--; render(); }, { class: 'line', disabled: true });
  const next = button('More looks', () => { page++; render(); }, { class: 'line', disabled: true });
  // What the pictures were rendered from; the look itself is what each tile changes.
  const from = () => { const b = onComputer(previewBody()); delete b.export; delete b.look; return b; };
  const tile = name => {
    const img = el('img', { alt: '', src: thumbUrl(me.file.thumb, 320) });
    const b = button('', () => {
      if (![...u.look.options].some(o => o.value === name)) u.look.add(new Option(nice(name), name));
      updatePhoto(me.file.path, { look: name });
    }, { 'aria-label': 'Use ' + nice(name), 'aria-pressed': String(lookNow() === name) });
    b.append(img, el('span', null, nice(name))); grid.append(b); u.lookTiles.set(name, b);
    return img;
  };
  const render = async (surprise, again) => {
    controller?.abort(); const current = controller = me.lookController = new AbortController();
    const names = [...u.look.options].map(o => o.value).filter(Boolean);
    const picks = surprise ? [] : again?.length ? again : names.slice(page * 6, page * 6 + 6);
    prev.disabled = page === 0; next.disabled = !surprise && (page + 1) * 6 >= names.length;
    note.textContent = surprise ? 'Rendering six looks…' : 'Rendering these looks on your photo…';
    grid.replaceChildren(); u.lookTiles = new Map();
    const images = new Map(picks.map(name => [name, tile(name)]));
    try {
      const request = from(); shown = JSON.stringify(request);
      const result = await api('/variants', { ...request, ...(surprise ? { surprise: true, look: previewBody().look } : { variants: picks.map(name => ({ name, look: name })) }) }, { signal: current.signal });
      if (v !== me || current !== controller) return;
      for (const name of surprise ? result.looks || [] : []) images.set(name, tile(name));
      for (const item of result.variants || []) { const img = images.get(item.name); if (img && pic(item.after)) img.src = item.after; }
      note.textContent = surprise ? 'Seed ' + result.seed + '. The same seed gives the same six. Click one to use it.'
        : 'Looks on this photo with your adjustments. Choose one to see the full preview.';
    } catch (e) { if (e.name !== 'AbortError' && v === me && current === controller) { shown = ''; note.textContent = e.message; } }
  };
  // The names come with the settings schema, which fills the Look control first.
  getSchema().then(() => { if (v === me) render(); }).catch(e => { note.textContent = e.message; });
  u.freshLooks = () => { if (shown !== undefined && shown !== JSON.stringify(from())) render(false, [...u.lookTiles.keys()]); };

  const group = el('div', { class: 'field', on: { change: e => me.sheetClose(e) } });
  u.paintFolderRows = () => getSchema().then(sc => {
    if (v !== me) return;
    const by = Object.fromEntries((sc.settings || []).map(s => [s.key, s]));
    group.replaceChildren(el('h3', null, 'For every photo in this folder'),
      ...FOLDER_ROWS.filter(k => by[k]).map(k => row(k === 'prompt' ? { ...by[k], label: 'Intent' } : by[k], 'looks_')));
  }).catch(() => {});
  u.paintFolderRows();
  return [note, grid, el('div', { class: 'editor-history' }, prev, next, button('Surprise me', () => render(true), { class: 'line' })),
    button((state.files.length === 1 ? 'Use for 1 photo in ' : 'Use for all ' + state.files.length + ' photos in ') + baseName(state.dir || ''), () => {
      state.look = lookNow(); folderSettingsChanged(); me.sheetClose();
      toast('Every photo in this folder without a look of its own now uses this one.');
    }, { class: 'line' }),
    group, el('h3', null, 'Look files'), looksNode()];
}
function stylesTab() {
  const me = v, u = me.u;
  const list = el('div', { class: 'editor-styles', role: 'group', 'aria-label': 'Style' }), saved = el('ul', { class: 'plist' });
  const simple = [{ id: 'standard', label: 'Simple' }];
  let listed, buttons = [];
  u.paintStyles = () => {
    const styles = me.styles || simple;
    if (listed !== styles) {   // rebuilt only for a new list: a repaint would drop the focus
      listed = styles;
      buttons = styles.map(s => [s.id, button(s.label, () => { u.style.value = s.id; me.stylePicked = true; u.applyStyle(); }, { class: 'line' })]);
      list.replaceChildren(...buttons.map(([, b]) => b));
      saved.replaceChildren(...styles.filter(s => s.saved).map(s => el('li', null, s.label)));
    }
    for (const [id, b] of buttons) b.setAttribute('aria-pressed', String(u.style.value === id));
  };
  u.strengthLabel2 = el('label', { htmlFor: 'looks-strength' });
  u.strengthOut2 = el('span', { class: 'value num' });
  u.strength2 = el('input', { type: 'range', id: 'looks-strength', min: 0, max: 2, step: 0.05, on: {
    input: () => { u.strength.value = u.strength2.value; u.paintStrength(); },
    change: () => updatePhoto(me.file.path, { intensity: +u.strength2.value }) } });
  const reference = referencePanel(); reference.open = true;
  return [list, el('div', { class: 'field' }, el('div', { class: 'row' }, u.strengthLabel2, u.strengthOut2), u.strength2),
    reference, el('h3', null, 'Your style'), saved,
    el('p', { class: 'fine' }, 'Save a Style from your finished photos in Tools › Your style. ',
      button('Open Tools', () => go('tools'), { class: 'link' }))];
}
function recipesTab() {
  const me = v, u = me.u, path = me.file.path, box = el('div');
  recipesContent(box, {
    file: me.file,
    getOptions: () => ({ look: options().look || '', intensity: options().intensity ?? u.defaultStrength }),
    getOffsets: () => {
      const own = getPhoto(path);
      return { photo_settings: own.sliders ?? state.folderSliders ?? {}, region_settings: own.region_settings || {},
        edit_steps: own.edit_steps || [] };
    },
    // A photo not yet edited starts its local preview, so it shows the recipe. A cloud preview still waits for Run AI Edit.
    repaint: () => { if (v === me && !me.editing) u.startEditing(); },
  });
  return [box, el('p', { class: 'fine' }, 'Recipe order and Plan a mixed folder are in Folder. ',
    button('Go to Folder', () => go('folder'), { class: 'link' }))];
}
function looksTabs() {
  const u = v.u, made = new Set(), parts = {};
  const build = { looks: looksTab, styles: stylesTab, recipes: recipesTab }, ids = Object.keys(build);
  u.lookTab = 'looks';
  u.showTab = id => {
    u.lookTab = id;
    for (const [key, { tab, body }] of Object.entries(parts)) {
      tab.setAttribute('aria-selected', String(key === id)); tab.tabIndex = key === id ? 0 : -1; body.hidden = key !== id;
    }
    if (!made.has(id)) { made.add(id); parts[id].body.replaceChildren(...build[id]()); syncEditControls(); }
    else if (id === 'looks') u.freshLooks();
  };
  u.openLooks = async id => { u.lookTab = id; await v.select('looks'); parts[id].tab.focus(); };
  const move = (e, id) => {
    const i = ids.indexOf(id), to = { ArrowLeft: i + ids.length - 1, ArrowRight: i + 1, Home: 0, End: ids.length - 1 }[e.key];
    if (to === undefined) return;
    e.preventDefault(); e.stopPropagation();   // not the Photo's own arrow keys, which change photo
    const next = ids[to % ids.length]; u.showTab(next); parts[next].tab.focus();
  };
  for (const id of ids) {
    parts[id] = {
      tab: el('button', { type: 'button', role: 'tab', id: 'looks-tab-' + id, 'aria-controls': 'looks-body-' + id, 'aria-selected': String(id === 'looks'),
        tabIndex: id === 'looks' ? 0 : -1, on: { click: () => u.showTab(id), keydown: e => move(e, id) } }, nice(id)),
      body: el('div', { class: 'editor-tabpanel', role: 'tabpanel', id: 'looks-body-' + id, 'aria-labelledby': 'looks-tab-' + id, hidden: id !== 'looks' }),
    };
  }
  return [el('div', { class: 'editor-tabs', role: 'tablist', 'aria-label': 'Looks, Styles and Recipes' }, ids.map(id => parts[id].tab)),
    ...ids.map(id => parts[id].body)];
}
function referencePanel() {
  const me = v, u = me.u;
  u.referenceCaption = el('span', { class: 'fine' }); u.referenceThumb = el('img', { class: 'editor-reference', alt: 'Reference photo', hidden: true });
  const choose = button('Choose reference…', async () => {
    choose.disabled = true;
    try { const r = await api('/pick?kind=file', {}); if (r.path && v === me) updatePhoto(me.file.path, { reference: r.path }); }
    catch (e) { toast(e.message); }
    finally { choose.disabled = false; }
  }, { class: 'line' });
  u.referenceRemove = button('Remove', () => updatePhoto(v.file.path, { reference: '' }), { class: 'link' });
  u.defaultReferenceStrength = 0.5;
  u.referenceStrength = el('input', { type: 'range', min: 0, max: 1, step: 0.05, 'aria-label': 'Reference strength', hidden: true,
    on: { change: e => updatePhoto(v.file.path, { reference_strength: +e.target.value }) } });
  getSchema().then(sc => { if (v !== me) return; const s = (sc.settings || []).find(s => s.key === 'reference_strength');
    if (s) { u.defaultReferenceStrength = s.default; u.referenceStrength.min = s.min; u.referenceStrength.max = s.max; } syncEditControls(); }).catch(() => {});
  return el('details', { class: 'field editor-reference-box' }, el('summary', null, 'Match a reference'),
    u.referenceThumb, u.referenceCaption, el('div', { class: 'editor-history' }, choose, u.referenceRemove), u.referenceStrength);
}

/* ---- the panel ------------------------------------------------------------------------------- */
function editPanel() {
  const path = v.file.path, u = v.u;
  const lookSel = u.look = el('select', { id: 'look', on: { change: e => updatePhoto(path, { look: e.target.value }) } }, el('option', { value: '' }, 'Default'));
  const range = u.strength = el('input', { type: 'range', id: 'strength', min: 0, max: 2, step: 0.05 });
  const out = el('span', { class: 'value num' }), reset = button('Use folder strength', () => updatePhoto(path, { intensity: undefined }), { class: 'link', hidden: true });
  u.defaultStrength = 0.8;
  u.paintStrength = () => { out.textContent = pct(range.value); range.setAttribute('aria-valuetext', out.textContent); reset.hidden = getPhoto(path).intensity === undefined; markYours(!reset.hidden, range, out);
    if (!u.strength2) return;   // the Styles tab's slider is the same value
    u.strengthLabel2.textContent = u.strengthLabel.textContent; u.strengthOut2.textContent = out.textContent;
    Object.assign(u.strength2, { min: range.min, max: range.max, value: range.value });
    u.strength2.setAttribute('aria-valuetext', out.textContent); markYours(!reset.hidden, u.strength2, u.strengthOut2);
  };
  range.addEventListener('input', u.paintStrength);
  range.addEventListener('change', () => updatePhoto(path, { intensity: +range.value }));
  getSchema().then(sc => {
    if (v !== u.owner) return;
    const by = Object.fromEntries((sc.settings || []).map(s => [s.key, s]));
    (by.look && by.look.choices || []).forEach(n => lookSel.add(new Option(nice(n), n)));
    const want = getPhoto(path).look === undefined ? state.look : getPhoto(path).look;
    if (want && ![...lookSel.options].some(o => o.value === want)) lookSel.add(new Option(nice(want), want));
    if (by.intensity) { range.min = by.intensity.min; u.strengthMax = by.intensity.max; u.defaultStrength = by.intensity.default; }
    syncEditControls();
  }).catch(e => toast('Settings could not be read: ' + e.message));
  u.copiedChip = el('div', { class: 'pchip', hidden: true }, el('div', { class: 'row' }, el('span', { class: 'txt' }, 'Copied adjustments'),
    button('Reset copied', () => updatePhoto(path, { base: undefined }), { class: 'link', title: 'Remove the copied adjustments. Undo restores them.' })));
  u.manual = el('div', { class: 'sliders' }, el('p', { class: 'fine' }, 'Adjustments appear when the preview is ready.'));

  u.chips = el('ul', { class: 'pchips' }); u.probs = el('div', { class: 'probs' });
  const [changes, objects, framing, assist] = v.tools.panels;
  u.noChanges = el('p', { class: 'fine' }, 'Type a sentence under the photo to add one. One sentence, one bounded change: at most 0.75 stop on one thing.');
  const yours = el('div', { class: 'field' }, el('h3', null, 'Your changes'), u.chips, changes, u.probs, u.noChanges);
  u.check = el('div', { class: 'field', hidden: true });
  u.saved = el('p', { class: 'fine', role: 'status' });
  u.copy = el('button', { type: 'button', class: 'line', disabled: true, title: 'Export this photo first', on: { click: copyAsk } }, 'Copy to similar…');
  u.copyRes = el('div', { class: 'fine', role: 'status' });
  u.grey = button('Pick something grey', () => setPicking(!v.picking), { class: 'line', 'aria-pressed': 'false', title: 'Then click a spot in the photo that should be grey or white' });
  u.greyChip = el('div', { class: 'pchip', hidden: true }, el('div', { class: 'row' }, el('span', { class: 'txt' }, 'Grey point'),
    button('×', () => setNeutral(null), { class: 'x', 'aria-label': 'Remove the grey point' })));
  const fill = (id, ...nodes) => u.sidebar.panel(id).replaceChildren(...nodes);
  fill('isolate', objects);
  u.autoSetList = el('ul', { class: 'editor-set num' });
  u.autoSetMine = el('p', { class: 'fine', hidden: true }, 'Includes your whole-photo changes.');
  u.autoSet = el('div', { class: 'field', hidden: true }, el('h3', null, 'What AutoEdit set'), u.autoSetList, u.autoSetMine);
  fill('light', el('div', { class: 'field' }, el('h3', null, 'Whole photo'), u.manual), u.autoSet, u.grey, u.greyChip, u.copiedChip,
    button('Reset photo', resetPhoto, { class: 'link', title: 'Use folder settings and remove this photo’s adjustments. Undo restores them.' }));
  fill('crop', framing);
  fill('looks', ...looksTabs());
  fill('gemini', assist);
  u.strengthLabel = el('label', { htmlFor: 'strength' }, 'Look strength');
  u.strengthSlot.replaceChildren(el('div', { class: 'field' }, el('div', { class: 'row' }, u.strengthLabel, out, reset), range));
  return el('div', { class: 'panel' },
    el('div', { class: 'field' }, el('label', { htmlFor: 'look' }, 'Look'), lookSel, button('All looks…', () => u.openLooks('looks'), { class: 'link' })),
    yours, u.copy, button('Save as recipe…', () => u.openLooks('recipes'), { class: 'line' }), u.copyRes, u.check, u.saved,
    u.openEdited = button('Open the saved copy', openSaved, { class: 'line', disabled: true }));
}
// Settings › "Save photo ratings for training". The server drops a tag it does not know.
const TAGS = ['too_dark', 'too_blue', 'too_warm', 'fake_looking', 'changed_content', 'halos', 'banding', 'good_style', 'good_preservation'];
function ratings() {
  const path = v.file.path, chosen = new Set();
  const tags = TAGS.map(tag => {
    const b = button(opName(tag), () => {
      if (!chosen.delete(tag)) chosen.add(tag);
      b.setAttribute('aria-pressed', String(chosen.has(tag)));
    }, { class: 'line', 'aria-pressed': 'false' });
    return b;
  });
  const rate = (text, decision) => {
    const b = button(text, async () => {
      try {
        await api('/review/labels', { out_dir: exportsDir(), labels: [{ image: path, decision, source: 'edit', tags: [...chosen] }] });
        both.forEach(x => x.setAttribute('aria-pressed', String(x === b))); toast('Noted');
      } catch (e) { toast(e.message); }
    }, { class: 'line', 'aria-pressed': 'false' });
    return b;
  };
  const both = [rate('Good', 'keep'), rate('Not good', 'reject')];
  return el('div', { class: 'field', hidden: !store.get('labels', false) }, el('h3', null, 'Is this edit good?'),
    el('div', { class: 'editor-ratings' }, ...both, ...tags));
}
function howPanel() {
  const u = v.u;
  u.hChanges = el('ul', { class: 'plist' }); u.hSteps = el('ol', { class: 'plist' }); u.hDetail = el('div', { class: 'detail' });
  return el('div', { class: 'panel', hidden: true },
    u.stepsTitle = el('h2', { tabIndex: -1 }, 'AutoEdit'), u.hSteps, u.lessonTitle = el('h3'), u.hDetail,
    el('div', { class: 'editor-history' },
      button('Compare with the step before', () => { v.latch = false; v.split = !v.split; showing(); }, { class: 'line' }),
      u.previousStep = button('Previous step', () => chooseStep(v.step - 1), { class: 'line', disabled: true }),
      u.nextStep = button('Next step', () => chooseStep(v.step + 1), { class: 'line', disabled: true })),
    u.yoursTitle = el('h3', null, 'Yours'), u.hChanges,
    button('Try it yourself', () => { setView('try'); u.tryTitle.focus(); }, { class: 'line' }),
    u.ratings = ratings());
}
function tryPanel() {
  const u = v.u;
  u.tSliders = el('div', { class: 'sliders' }); u.tLesson = el('div', { class: 'detail' });
  u.tFacts = el('ul', { class: 'plist' }); u.tBody = el('tbody'); u.tSaid = el('p');
  u.tTable = el('table', { hidden: true }, el('thead', null, el('tr', null, el('th', { scope: 'col' }, 'Tool'),
    el('th', { scope: 'col', class: 'n' }, 'Yours'), el('th', { scope: 'col', class: 'n' }, 'AutoEdit'))), u.tBody);
  u.compare = button('Compare with AutoEdit', () => {
    v.compare = !v.compare; u.compare.setAttribute('aria-pressed', String(v.compare)); refresh(); }, { 'aria-pressed': 'false' });
  u.practiceBits = el('div', { class: 'field' },
    button('Apply practice edit', applyPractice, { class: 'primary' }), button('Discard practice', leavePractice, { class: 'line' }),
    el('p', { class: 'fine' }, "Practice sits beside AutoEdit's version. It is saved only if you choose Apply practice edit."));
  u.freeBits = el('div', { class: 'field' },
    el('div', { class: 'btnrow' }, u.compare, button('Reset', () => {
      v.sliders = {}; u.tSliders.querySelectorAll('input').forEach(r => { r.value = 0; r.dispatchEvent(new Event('input')); }); refresh(); })),
    u.tFacts, u.tTable, u.tSaid,
    el('p', { class: 'fine' }, "Saving keeps AutoEdit's edit with your sentences and marks, not these sliders."),
    button('← Back', leavePractice, { class: 'link back' }));
  return el('div', { class: 'panel', hidden: true },
    u.tryTitle = el('h2', { tabIndex: -1 }, 'Try it yourself'), u.practiceTitle = el('p'), u.tSliders, u.tLesson,
    u.practiceBits, u.freeBits);
}

/* ---- browsing and comparison ---------------------------------------------------------------- */
function filmstrip() {
  const strip = el('nav', { class: 'editor-filmstrip', 'aria-label': 'Photos in this folder' });
  const start = Math.max(0, v.index - 12), end = Math.min(state.files.length, v.index + 13);
  for (let i = start; i < end; i++) {
    const f = state.files[i], active = i === v.index;
    strip.append(button('', () => { state.reviewQueue = false; go('photo', { index: i }); }, { title: f.name + (f.recipeReview ? ' · ' + f.recipeReview : f.status === 'review' ? ' · needs review' : ''),
      'aria-label': 'Open ' + f.name + (f.status === 'failed' ? ', failed' : ''), 'aria-current': active ? 'true' : undefined, data: { status: f.status || '' } }));
    strip.lastChild.append(el('img', { src: thumbUrl(f.thumb, 160), alt: '', loading: 'lazy' }), el('span', null, f.name));
  }
  return strip;
}
function toggleOriginal() { v.split = false; v.latch = !v.latch; showing(); }
function keyHints() {
  const { exportButton, orig, frame } = v.u;
  v.studio.keyHints(state.photoKeys ? state.photoLetters || defaultLetters : null);
  exportButton.title = state.photoKeys ? 'Open Export… (Ctrl/Cmd + Shift + S)' : 'Export this photo (Ctrl/Cmd + S)';
  orig.title = state.photoKeys ? 'Toggle original (\\)' : 'Hold B to see the original';
  if (v.editing) frame.setAttribute('aria-label', 'Photo preview. ' +
    (state.photoKeys ? 'Press backslash to toggle the original.' : 'Hold B for the original.') + ' With Mark on, Enter places an oval.');
}
function compareTools() {
  const u = v.u;
  u.edited = button('Edited', () => { v.split = v.latch = v.hold = false; showing(); }, { 'aria-pressed': 'true' });
  u.split = button('Before / after', () => {
    if (!v.split && v.tools.mode !== 'none') v.tools.setMode('none');
    v.latch = false; setHold(false); v.split = !v.split; showing();
    if (v.split) u.splitControl.focus({ preventScroll: true });
  }, { disabled: true, 'aria-pressed': 'false' });
  u.orig = button('Original', toggleOriginal, { 'aria-pressed': 'false' });
  u.views = el('div', { class: 'editor-views', role: 'group', 'aria-label': 'View', hidden: true }, u.edited, u.split, u.orig);
  u.masks = button('Masks', toggleMasks, { class: 'line', hidden: true, 'aria-pressed': 'false' });
  u.zoom = button('100%', () => setZoom(!v.zoom || v.previewScale!==1),
    { class: 'line', 'aria-pressed': 'false', title: 'Inspect preview pixels. Drag to pan, or use the scrollbars.' });
  return u.toolbar = el('div', { class: 'editor-compare' }, u.views, u.masks, u.zoom);
}

/* ---- the screen ------------------------------------------------------------------------------ */
const neighbourIndex = d => {
  for (let i = v.index + d; i >= 0 && i < state.files.length; i += d) if (!state.reviewQueue || state.files[i].recipeReview || ['review', 'failed'].includes(state.files[i].status)) return i;
  return -1;
};
const neighbour = d => { const i = neighbourIndex(d); if (i >= 0) go('photo', { index: i }); };

async function saveWorkspace(me) {
  try {
    if (me.u.native.active) await me.u.native.save();
    if (v !== me) return;
    const saved = await persistProject();
    if (v === me) toast(saved ? 'Project saved.' : 'Project could not be saved. Your changes are still open.');
  } catch (error) { if (v === me) toast(error.message); }
}

// The optional preset uses the same controls and source coordinates as pointer editing.
function photoKey(e) {
  const key = e.key.toLowerCase(), mod = e.metaKey || e.ctrlKey;
  if (e.altKey) return false;
  if (mod && key === 's') {
    e.preventDefault();
    if (!e.repeat) {
      if (e.shiftKey) v.u.exportSheet();
      else saveWorkspace(v);
    }
    return true;
  }
  if (isTyping(e.target) || v.u.native.active || v.leavingManual || v.tools?.drawing) return false;
  if(mod && ['+','=','-'].includes(key)){
    e.preventDefault();stepZoom(key==='-'?-1:1);return true;
  }
  if(mod && e.shiftKey && key==='r' && !v.studio.inspecting){
    e.preventDefault();
    if(!e.repeat){
      if(v.tools)v.tools.editMask();
      else toast('Run AI Edit first to select a mask.');
    }
    return true;
  }
  if(!mod && !e.shiftKey && key==='f7' && v.studio.workspace && !v.studio.inspecting){
    e.preventDefault();if(!e.repeat)v.studio.workspace.toggleStack();return true;
  }
  if (mod && e.shiftKey && key === 'n') {
    e.preventDefault();
    if (!e.repeat && !v.studio.inspecting) v.studio.layer();
    return true;
  }
  if (e.shiftKey) return false;
  const letters = state.photoLetters || defaultLetters;
  const tool = !mod && letterTools.find(([id]) => letters[id] === key)?.[0];
  if (tool === 'focus') {
    e.preventDefault();
    if (!e.repeat) v.studio.mode(v.studio.inspecting ? 'studio' : 'focus');
    return true;
  }
  if (v.studio.inspecting && tool !== 'zoom' && !['0','1',' '].includes(key)) return false;
  if (mod) {
    if (key === 'd' && v.tools?.selected) {
      e.preventDefault(); v.tools.deselect(); return true;
    }
    if (key !== '0' && key !== '1') return false;
    e.preventDefault(); setZoom(key === '1'); return true;
  }
  if (key === ' ') {
    if (e.target !== v.u.frame || !v.zoom) return false;
    e.preventDefault(); setPan(true); return true;
  }
  if (!tool && !['[', ']', '\\'].includes(key)) return false;
  e.preventDefault();
  if (e.repeat && key !== '[' && key !== ']') return true;
  if (tool === 'zoom') setZoom(!v.zoom);
  else if (tool === 'pan') {
    v.tools?.setMode('none'); if(!v.zoom)setZoom(true); v.u.frame.focus({ preventScroll: true });
  } else if (!v.editing) {
    toast('Run AI Edit first to use this tool.');
  } else if (key === '\\') toggleOriginal();
  else if (tool === 'masks') toggleMasks();
  else if (key === '[' || key === ']') v.tools.resizeBrush(key === '[' ? -1 : 1);
  else if (tool === 'crop') v.select('crop', 'crop');
  else if (tool === 'swap') v.tools.swapBrush();
  else v.select('isolate', tool === 'isolate' ? 'select' : tool);
  return true;
}

let arriveOn = '';   // the tool the next mount opens on, after Undo left Fine-tune

export const screen = {
  mount(root, { index }) {
    const tool = arriveOn; arriveOn = '';   // one use, also when the photo is gone
    const file = state.files[index];
    if (!file) {
      setBar();
      root.append(el('p', { class: 'fine pv-gone' }, 'That photo is not in this folder.')); return;
    }
    // The "Edit a folder automatically" run used its own style: a photo with no values of its own opens as it was edited.
    if (file.opensAs) {
      if (Object.keys(getPhoto(file.path)).some(key => key !== 'history' && key !== 'future')) toast('Opened this photo with its saved edits.');
      else {
        const dirty = file.dirty;
        updatePhoto(file.path, file.opensAs, { history: false });
        file.dirty = dirty;
      }
      delete file.opensAs;
    }
    const u = {}, me = v = { index, file, u, moves: [], editing: false, view: 'edit', list: [], flights: {}, answer: null, how: null, tried: null,
      step: 0, framings: {}, ran: false, looksTimer: 0, sliders: {}, compare: false, which: 'yours', hold: false, marking: false, picking: false, pending: null, masks: false,
      busy: 0, scene: '', busyTimer: 0, busyFrom: 0, previewTimer: 0, draftSliders: null, unframed: false, split: false, splitAt: 50, zoom: false, latch: false, ai: false };
    u.owner = me;
    u.title = el('span', { class: 'title mono' });
    // A narrow bar shows the glyph in place of the words, as setBar's own buttons do.
    const bar = (label, glyph, on, attrs) => button([el('span', { class: 'wide' }, label), el('span', { class: 'tight', 'aria-hidden': 'true' }, glyph)],
      on, { 'aria-label': label, ...attrs });
    u.undo = bar('Undo', '↶', () => travel(), { disabled: !canUndo(file.path), title: 'Undo photo change (Ctrl/Cmd + Z)' });
    u.redo = bar('Redo', '↷', () => travel(true), { disabled: !canRedo(file.path), title: 'Redo photo change (Ctrl/Cmd + Shift + Z)' });
    u.exportButton = bar('Export…', '⤓', () => exportSheet(), { class: 'primary' });
    setBar(u.title,
      el('button', { type: 'button', 'aria-label': state.reviewQueue ? 'Previous photo to review' : 'Previous photo', disabled: neighbourIndex(-1) < 0, on: { click: () => neighbour(-1) } }, '‹'),
      el('button', { type: 'button', 'aria-label': state.reviewQueue ? 'Next photo to review' : 'Next photo', disabled: neighbourIndex(1) < 0, on: { click: () => neighbour(1) } }, '›'),
      state.reviewQueue ? bar('Review queue', '▲', () => { state.reviewQueue = false; go('photo', { index }); }, { class: 'line', title: 'Leave the review queue and browse every photo' }) : null,
      u.undo, u.redo, u.exportButton);
    title();

    u.opening = el('div', {class:'editor-opening',role:'status'}, file.isRaw ? 'Opening RAW…' : 'Opening photo…');
    u.busy = el('div', { class: 'pv-busy', hidden: true });
    u.before = el('img', { alt: 'Original' }); u.after = el('img', { alt: 'Edited photo' }); u.engine = el('img', { alt: "AutoEdit's edit" });
    u.tint = el('div', { class: 'pv-tint' });
    u.ghost = el('div', { class: 'oval', hidden: true }); u.pend = el('div', { class: 'oval pend', hidden: true });
    u.greyDot = el('div', { class: 'pv-grey', hidden: true }); u.secs = el('span', { 'aria-hidden': 'true' });
    u.tag = el('div', { class: 'pv-tag', hidden: true });
    u.splitControl = el('div', { class: 'editor-split-line', role: 'slider', tabIndex: 0, hidden: true,
      'aria-label': 'Before and after divider', 'aria-orientation': 'horizontal', 'aria-valuemin': 0, 'aria-valuemax': 100,
      title: 'Drag to compare, or use the arrow keys' }, el('span', { 'aria-hidden': 'true' }, '‹ ›'));
    u.frame = el('div', { class: 'pv-frame', role: 'group', tabIndex: 0, 'aria-label': 'Original photo', data: { showing: 'before' } },
      u.before, u.after, u.engine, u.tint, el('div', { class: 'pv-ovals' }, u.ghost, u.pend, u.greyDot), u.tag,
      u.splitControl, el('div', { class: 'editor-split-labels', 'aria-hidden': 'true' }, u.splitBefore = el('span', null, 'Original'), u.splitAfter = el('span', null, 'Current edit')));
    u.canvas = el('div', { class: 'pv-canvas' }, u.frame);
    u.status = el('div', { class: 'pv-status', role: 'status' });
    u.setup = setupButton('link'); u.setup.hidden = true;
    u.mark = el('button', { type: 'button', class: 'line', 'aria-pressed': 'false', title: 'Draw an oval, then say what changes in it (M)',
      on: { click: () => setMarking(!v.marking) } }, 'Mark');
    u.markTag = el('small', { class: 'mark-tag', hidden: true }, 'for the oval');
    u.say = el('input', { type: 'text', id: 'say', placeholder: SAY, autocomplete: 'off', 'aria-label': 'Say what to change' });
    u.which = el('span', { class: 'pv-which', hidden: true },
      u.whichYours = button('Yours', () => { v.which = 'yours'; syncWhich(); showing(); }, { 'aria-pressed': 'true' }),
      u.whichEngine = button("AutoEdit's", () => { v.which = 'engine'; syncWhich(); showing(); }, { 'aria-pressed': 'false' }));
    const form = el('form', { class: 'pv-say', on: { submit: submitSay } }, u.mark, u.markTag, u.say);
    const under = el('div', { class: 'pv-under', hidden: true }, el('div', { class: 'pv-line' }, u.status, u.setup, u.which), form);
    u.sidebar = createEditorSidebar(el, selectSection);
    u.style = el('select', {id:'photo-local-style'}, el('option', {value:'standard'}, 'Simple'));
    u.sceneOverride = el('select', {id:'photo-scene', on:{change:e => {
      if (me.editing) updatePhoto(file.path, {scene:e.target.value || undefined});
    }}}, ...SCENES.map(([value,label]) => el('option',{value},label)));
    u.sceneOverride.value = getPhoto(file.path).scene || '';   // before /local-styles answers, Run keeps it
    u.sceneNote = el('span', {role:'status'});
    u.sceneField = el('div', {class:'field'},
      el('label',{htmlFor:'photo-scene'},'Scene'), u.sceneOverride, u.sceneNote);
    api('/local-styles').then(({styles}) => {
      if (v !== me) return;
      savedStyles = new Set(styles.filter(s => s.saved).map(s => s.id));
      me.styles = styles;
      u.style.replaceChildren(...styles.map(s => el('option', {value:s.id}, s.label)));
      syncEditControls();
    }).catch(() => {});
    function applyStyle() {
      const style = u.style.value || 'standard', patch = {scene:u.sceneOverride.value || undefined};
      // An exported photo is not marked changed by looking at its edit, and a photo follows its folder's style.
      if (!file.exported) patch.ai_enabled = true;
      // Only a style picked by hand is written: an unloaded, stale or fallback value in the select is not one.
      if (me.stylePicked && (getPhoto(file.path).style !== undefined || style !== (runOptions().style || 'standard'))) patch.style = style;
      updatePhoto(file.path, patch);
      if (me.editing) { refresh(); return; }
      startEditing(); u.frame.focus({ preventScroll: true });   // the button that had the focus is gone
    }
    u.applyStyle = applyStyle;
    u.style.addEventListener('change', () => { me.stylePicked = true; if (me.editing) applyStyle(); });
    u.run = button('Run AI Edit', () => { me.ran = true; u.run.hidden = me.editing; applyStyle(); }, {class:'primary studio-run'});
    u.strengthSlot = el('div');   // filled with the rest of the edit
    u.aiActions = el('div', {class:'panel'}, el('div', {class:'field'}, el('label',{htmlFor:'photo-local-style'},'Style'), u.style),
      u.strengthSlot, u.sceneField, u.run);
    u.editSlot = el('div');
    const drops = store.get('browserDrops', []), drop = Array.isArray(drops) && drops.find(x => x.path === file.path);
    u.review = button('Review and versions…', async () => {
      try {
        const {review} = await import('./review.js');
        if(v===me) review({el,api,openSheet,me,request:previewBody,versionBody:own=>requestFor(own),
          alive:()=>v===me,getPhotoValues:p=>photoValues(getPhoto(p)),updatePhoto,state,persistProject,store});
      } catch(e){toast(e.message);}
    },{class:'line'});
    u.sidebar.panel('ai').append(u.aiActions, u.review, u.editSlot);
    u.drop = drop ? el('div', {class:'drop-source'}, el('span',null,'Browser copy ·'),
      button('Link original', () => linkBrowserDrop(me, drop), {class:'link'})) : null;
    u.edits = el('div', { class: 'editor-edits', role: 'group', 'aria-label': 'Edit strip' });
    u.native = createManualPanel({
      el, path:file.path, saveProject:persistProject,
      onDisplay(visible) { if (v === me && u.native.active) workspace.dataset.bay = visible ? 'open' : 'opening'; },
      getStage() {
        const photo = getPhoto(file.path);
        const useAI = hasLocalStage(photo);
        if (!me.editing) me.list = loadEntries(file.path);   // a cloud arrival has not started the edit
        return {options:useAI ? previewBody() : options(), useAI, manual:photo.manual?.sha256 || null};
      },
      onSaved(manual) { if (v === me) recordManualSave(file.path,manual); },
      snapshot: () => state.exportPreset,   // what the export is sent with
      async onExport(result, sent = state.exportPreset) {
        file.exported = result.image_out; file.status = result.result?.needs_review ? 'review' : 'finished';
        noteScene(file, result);   // the AI stage's scene; none when the photo was developed by hand alone
        // Export as may have changed while the file rendered: then it is not current for the new choice.
        file.exportedState = exportState(file.path, sent); file.dirty = file.exportedState !== exportState(file.path); await persistProject(); toast('Saved ' + file.exported.split(/[/\\]/).pop());
        if (v === me) { if (me.editing) copyState(); paintStrip(); }
      },
    });
    u.manualNotice = el('div', {class:'field', hidden:true}, el('span',null,'This preview is without the Fine-tune work.'),
      button('View with Fine-tune', () => selectSection('adjust'), {class:'link'}));
    u.localLine = el('p', {class:'fine', hidden:true}, LOCAL_LINE);
    u.sidebar.panel('ai').append(u.manualNotice, u.localLine);
    u.exportCurrent = async putOff => {
      if (u.exportButton.disabled) return;
      u.exportButton.disabled = true;
      try {   // answers true when it went through, for the sheet
        if (u.native.active || getPhoto(file.path).manual) {
          if (!u.native.active) await selectSection('adjust');
          await u.native.exportPhoto(putOff);   // answers once the file is written, else throws
          return true;
        } else if (me.editing) return await save();
        else toast('Run AI Edit or open Fine-tune first.');
      } catch (error) { toast(error.message); }
      finally { u.exportButton.disabled = false; }
    };
    u.exportSheet = exportSheet;
    const artworkReady = () => !!file.exported && !file.dirty && !u.exportButton.disabled;
    u.photoArtwork = async () => {
      if (me.art || me.openingArt) return;
      if (getPhoto(file.path).manual || u.native.active) { u.artwork(); return; }
      if (!me.editing || !me.answer) {toast('Run AI Edit first, or use Artwork on a finished export.');return;}
      me.openingArt=true;
      try {
        const { switchBackground } = await import('./backgrounds.js');
        if(v!==me)return;
        await switchBackground({el,api,openSheet,path:file.path,options:onComputer(previewBody()),
          alive:()=>v===me,reveal:p=>runTool('reveal',{path:p}),
          close:()=>{me.art=null;}, mount:art=>{me.art=art;}});
      } catch(e) { if(v===me) toast(e.message); }
      finally {me.openingArt=false;}
    };
    u.artwork = async () => {
      if (me.art || me.openingArt) return;
      if (!artworkReady()) { exportSheet(true); return; }
      const path = file.exported;
      me.openingArt = true;
      try {
        const [{openArtwork}, doc] = await Promise.all([import('./artwork.js'), api('/artwork/open', {path})]);
        if (v !== me) return;
        if (!artworkReady() || path !== file.exported) { toast('The photo changed. Export it again first.'); return; }
        me.art = openArtwork({el, api, path, doc, reveal:p => runTool('reveal', {path:p}),
          onClose:() => { me.art = null; }});
      } catch (e) { if (v === me) toast(e.message); }
      finally { me.openingArt = false; }
    };
    // The AutoEdit preset exports directly. The alternative saves the project separately.
    function exportSheet(forArtwork = false) {
      openSheet('Export this photo', (body, close) => {
        const photo = getPhoto(file.path), fine = u.native.active || !!photo.manual;
        if (!fine && !me.editing) { body.append(el('p', null, 'Nothing to export yet. Run AI Edit or open Fine-tune first.')); return; }
        // A photo developed by hand alone has no AutoEdit edit under its Fine-tune stage.
        const what = fine && !hasLocalStage(photo) ? 'The Fine-tune stage'
          : "AutoEdit's edit with your changes" + (fine ? ' and the Fine-tune stage' : '');
        const current = el('p', { role: 'status' });
        const paint = () => {
          current.textContent = exportWord(file);
          next.textContent = artworkReady() ? 'Open Artwork' : 'Export and open Artwork';
        };
        // Both exports read the preset: /run-one in its body, Fine-tune's in the options of its full-size ticket.
        const as = el('select', { id: 'photo-export-as', on: { change: () => { state.exportPreset = as.value; folderSettingsChanged();
          // Every photo went out of date with the choice: each is current again when its own export matches. Other edits stay.
          for (const f of state.files) if (f.exported && f.exportedState) f.dirty = f.exportedState !== exportState(f.path);
          persistProject();
          paint(); paintStrip(); } } },
          el('option', { value: '' }, 'Default'));
        const asField = el('div', { class: 'field', hidden: true }, el('label', { htmlFor: 'photo-export-as' }, 'Export as'), as);
        getSchema().then(sc => {
          const choices = (sc.settings || []).find(s => s.key === 'export')?.choices;
          if (!choices) return;
          as.append(...choices.map(n => el('option', { value: n }, nice(n))));
          as.value = state.exportPreset; asField.hidden = false;
        }).catch(e => toast('Settings could not be read: ' + e.message));
        const waiting = el('p', { class: 'fine', role: 'status', hidden: true }, 'Fine-tune is still opening. The export follows when it is ready.');
        const send = button('Export', () => submit(false), { class: forArtwork ? 'line' : 'primary' });
        const next = button('Open Artwork', () => submit(true), { class: forArtwork ? 'primary' : 'line' });
        async function submit(art) {
          if (art && artworkReady()) { close(); u.artwork(); return; }
          send.disabled = next.disabled = true;
          const done = await u.exportCurrent(() => { waiting.hidden = false; });
          send.disabled = next.disabled = false; waiting.hidden = true;
          if (!done || v !== me || body.isConnected === false) return;
          if (art && !artworkReady()) { paint(); return; }
          close();
          const note = document.getElementById('toast'); if (note) document.body?.append(note);   // "Saved …" went into the sheet
          if (art) u.artwork();
        }
        paint();
        body.append(el('p', null, what), asField,
          el('p', { class: 'fine' }, 'Format, size and metadata are in Settings › Output. ',
            button('Open Settings', () => openSettings(), { class: 'link' })),
          el('p', { class: 'fine' }, 'Goes to AutoEdit Exports in this folder. ',
            file.exported ? button('Show export', () => runTool('reveal', { path: file.exported }).catch(e => toast(e.message)), { class: 'link' }) : null),
          current,
          photo.manual ? el('p', { class: 'fine' }, 'This photo has Fine-tune work, so it exports from here and not in a folder run.') : '',
          el('p', {class:'fine'}, 'Artwork uses a finished export for text, paint, placed images and layered PSD.'),
          el('div', {class:'art-actions'}, send, next), waiting);
      });
    }
    // Light, Crop and Looks are filled when the edit shows.
    // With cloud refine on, only Run AI Edit starts the edit, so these three wait for it too.
    for (const id of ['light', 'crop', 'looks', ...(sends(options()) ? ['isolate', 'learn', 'gemini'] : [])]) u.sidebar.panel(id).append(el('p', { class: 'fine' }, 'Run AI Edit first to use these.'));
    // The Fine-tune bay: LightCraft is a separate editor, with its own edge and one way out.
    const own = ' · its own editor, with its own panels and colours';
    u.bayName = el('span', null, 'LightCraft' + own);
    u.bayFirst = el('li', { hidden: true });
    const bay = el('div', { class: 'editor-bay' },
      el('div', { class: 'editor-bay-head' }, u.bayName, button('Done, back to AutoEdit', async () => {
        await selectSection('ai'); if (v === me && u.sidebar.active() === 'ai') u.sidebar.button('ai').focus();
      }, { class: 'line' })),
      el('div', { class: 'editor-bay-body' }, u.native.frame, u.native.status,
        el('div', { class: 'editor-bay-wait' }, el('h3', null, 'While it opens'), el('ul', null,
          el('li', null, 'LightCraft keeps its own panels and colours. They cannot be restyled or closed.'),
          el('li', null, 'Its brushes and spot tools need a mouse or trackpad.'),
          el('li', null, 'Undo works across AutoEdit and Fine-tune.'),
          el('li', null, 'It has its own crop, the crop in Fine-tune. The Crop tool is separate.'),
          el('li', null, 'A photo with Fine-tune work exports only from Photo.'),
          u.bayFirst))));
    // The inspector while the bay opens. Filled on each visit, after rule C has had its say.
    function paintBay() {
      const photo = getPhoto(file.path), o = options();
      const local = !u.localLine.hidden || sends(o);
      u.sidebar.panel('adjust').replaceChildren(el('h3', null, "This photo's stages"),
        el('ol', { class: 'editor-stages' }, el('li', null, 'Original'),
          hasLocalStage(photo) ? el('li', null, 'AutoEdit', local ? el('small', { class: 'fine' }, LOCAL_LINE) : null) : null,
          el('li', null, 'Fine-tune · ' + (photo.manual ? 'saved' : 'new'))),
        el('p', { class: 'fine' }, 'Opens in about 9 to 12 seconds.'),
        el('p', { class: 'fine' }, "AutoEdit's safety checks do not cover this stage."));
      api('/editor/status').then(s => {
        if (v !== me || !s.version) return;
        u.bayName.textContent = 'LightCraft ' + s.version + own;
        u.bayFirst.hidden = s.ready !== false;
        u.bayFirst.textContent = 'The first time, AutoEdit offers a verified download of the editor' +
          (s.download_mb ? ', about ' + s.download_mb + ' MB' : '') + '. After that it works offline.';
      }).catch(() => {});
    }
    // The DOM order is the Tab order, in a wide window: rail, stage toolbar, photo, inspector, Say bar, filmstrip. editor.css places them.
    const workspace = el('div', { class: 'pv unified-editor' }, u.sidebar.rail, compareTools(),
      el('div', { class: 'pv-stage' }, u.busy, u.canvas, u.opening, bay),
      u.sidebar.aside, under, u.edits, u.strip = filmstrip());
    me.studio = createStudio({el, store, me, space:workspace, getPhoto, updatePhoto, openSheet, nice, toast,
      zoom:setZoom, show:showing, travel, alive:() => v === me});
    root.append(workspace);
    keyHints();
    // Narrow, the inspector and the rail show last (editor.css), so they come last in the Tab order too.
    me.narrow = window.matchMedia('(max-width: 719px)');
    me.place = () => {
      if (me.narrow.matches) workspace.append(u.sidebar.aside, u.sidebar.rail);
      else { workspace.prepend(u.sidebar.rail); workspace.insertBefore(u.sidebar.aside, under); }
    };
    if (me.narrow.matches) me.place();
    me.narrow.addEventListener('change', me.place);
    let sectionRequest = 0;
    me.select = selectSection;
    async function selectSection(id, tool) {
      const request = ++sectionRequest;
      try {
        if (id !== 'adjust' && u.native.active && !me.leavingManual) {
          me.leavingManual = u.native.leave().finally(() => { me.leavingManual = null; });
        }
        if (me.leavingManual) await me.leavingManual;
        if (v !== me || request !== sectionRequest) return;
        u.sidebar.show(id);
        if (id !== 'adjust') delete workspace.dataset.bay;
        tellMasks();
        u.manualNotice.hidden = !getPhoto(file.path).manual;
        workspace.dataset.tool = id;
        if (request > 1) me.studio.selected(id);
        if (id === 'adjust') {
          if (me.tools?.mode && me.tools.mode !== 'none') me.tools.setMode('none');
          const photo = getPhoto(file.path);
          // From a showing edit, Fine-tune starts from that edit and not from the original.
          if (me.editing && !photo.manual && !hasLocalStage(photo)) updatePhoto(file.path, {ai_enabled:true}, {history:false});
          paintBay();
          await u.native.activate();
          return;
        }
        if (!me.editing && !sends(options()) && ['isolate', 'learn', 'gemini'].includes(id)) startEditing();
        if (!me.editing) return;
        tellMasks();   // the tools may only just have been made
        if (id !== 'isolate' && me.tools.mode !== 'none') me.tools.setMode('none');
        const view = id === 'learn' ? 'how' : 'edit';
        if (me.view !== view) setView(view); else refresh();
        if (tool === 'add' || tool === 'subtract') me.tools.startBrush(tool);
        else if (tool) me.tools.setMode(tool);
        else if (id === 'isolate') me.tools.openObjects();
        if (id === 'looks') u.showTab(u.lookTab);
        if (view === 'how') { if (me.how) paintHow(); once('how'); }
      } catch (error) { if (v === me) toast(error.message); }
    }
    function startEditing() {
      if (v !== me || me.editing) return;
      me.editing = true; me.list = loadEntries(file.path); me.ai = !!getPhoto(file.path).ai_enabled;
      me.tools = createPhotoTools({ onSelection:() => me.studio.sync(), path: file.path, frame: u.frame, displayImage: u.after, request: previewBody, alive: () => v === me, refresh: schedulePreview, onMasks: toggleMasks, exportDir: exportsDir,
        onMode: (mode, unframed) => {
          me.studio.display();
          me.marking = mode === 'mark'; me.picking = mode === 'neutral';
          if (mode !== 'none' && (me.split || me.latch)) { me.split = me.latch = false; showing(); }
          u.mark.setAttribute('aria-pressed', String(me.marking)); if (u.grey) u.grey.setAttribute('aria-pressed', String(me.picking));
          u.frame.classList.toggle('marking', me.marking || me.picking);
          if (!me.marking) clearPending();
          if (me.unframed !== unframed) { me.unframed = unframed; schedulePreview(); }
        },
      });
      u.panels = { edit: editPanel(), how: howPanel(), try: tryPanel() };
      u.sidebar.panel('learn').replaceChildren(u.panels.how, u.panels.try,
        el('p', { class: 'fine' }, 'Models only choose slider values. The same safety checks apply to what they choose.'));
      u.editSlot.append(u.panels.edit);
      under.prepend(me.tools.sourceNote);
      u.full = me.tools.detailButton(); u.full.textContent = 'Full resolution…';
      u.toolbar.append(u.full);
      u.run.hidden = true; u.views.hidden = u.masks.hidden = under.hidden = false;
      keyHints();
      drawChips(); showing(); paintNeutral(); copyState(); syncEditControls(); me.tools.sync(); paintStrip();
      refresh();
    }
    u.startEditing = startEditing;
    u.before.addEventListener('load', () => { u.opening.hidden = true; if (v === me) me.studio.display(); });
    u.before.addEventListener('error', () => {
      if (v !== me) return;
      u.opening.hidden = false; u.opening.textContent = 'Could not open this preview.';
      api('/editor/import', {path:file.path}).catch(error => { if (v === me) u.opening.textContent = error.message; });
    });
    wireFrame(); setThumbs(); showing(); paintStrip();
    const active = u.strip.querySelector('[aria-current=true]'); if (active) u.strip.scrollLeft = active.offsetLeft - u.strip.offsetLeft - u.strip.clientWidth / 2 + active.clientWidth / 2;
    me.unsubscribe = subscribeProject(event => {
      if (v !== me || (event.path && event.path !== me.file.path)) return;
      u.undo.disabled = !canUndo(file.path); u.redo.disabled = !canRedo(file.path);
      if (!me.editing || !me.tools || !['change', 'undo', 'redo', 'load'].includes(event.type)) { paintStrip(); return; }
      const ai = !!getPhoto(file.path).ai_enabled, removed = me.ai && !ai; me.ai = ai;
      if (event.type === 'undo' && removed) { go('photo', {index}); return; }   // back to the plain view
      me.draftSliders = null; me.list = loadEntries(me.file.path); if (event.type !== 'load') me.file.dirty = true;
      syncEditControls(); drawChips(); paintNeutral(); copyState(); me.tools.sync(); paintStrip();
      u.saved.textContent = 'Changes ready. Export again to update the saved copy.'; schedulePreview();
    });
    u.after.addEventListener('load', () => { if (v === me) { fit(); me.studio.display(); if (me.tools) { me.tools.imageReady(); paintNeutral(); } } });
    me.ro = new ResizeObserver(fit); me.ro.observe(u.canvas);
    me.settingsKey = JSON.stringify(runOptions());
    me.sheetClose = e => {   // also a change in the Looks tab's folder rows
      if (v !== me) return;
      keyHints();
      paintStrip();
      if (e?.type !== 'change') u.paintFolderRows?.();   // Settings may have changed them
      // Every close keeps the key, also while the photo is not edited: a later close compares with what Settings said last.
      // Cloud refine turned on is an arrival: it waits for Run AI Edit. Turned off, there is nothing to wait for.
      const key = JSON.stringify(runOptions()), was = sends(JSON.parse(me.settingsKey)), now = sends(runOptions());
      if (was !== now) { me.ran = false; if (me.editing) u.run.hidden = true; }
      const same = key === me.settingsKey; me.settingsKey = key;
      if (!me.editing) { setThumbs(); return; }
      u.ratings.hidden = !store.get('labels', false);
      me.tools.sync();
      if (same) return;
      syncEditControls(); paintNeutral(); copyState(); schedulePreview();
      if (u.sidebar.active() === 'looks' && u.lookTab === 'looks') {   // the gallery says "with your adjustments"
        clearTimeout(me.looksTimer); me.looksTimer = setTimeout(() => { if (v === me) u.freshLooks(); }, 400);
      }
    };
    document.getElementById('sheet').addEventListener('close', me.sheetClose);
    me.up = e => { if (e.key === ' ') setPan(false); if (e.key.toLowerCase() === 'b') setHold(false); };
    me.blur = () => { setPan(false); setHold(false); };
    // SAM 3 was added or removed: the same request now has another answer. A billed one is not sent again.
    me.finder = () => {
      if (sends(previewBody())) return;
      me.framings = {}; for (const f of Object.values(me.flights)) f.key = f.shown = '';
      refresh();
    };
    document.addEventListener('keyup', me.up); window.addEventListener('blur', me.blur);
    document.addEventListener('regionfinder', me.finder);
    // A photo that waits for a look opens on its edit and the reason, as the Review queue steps through them.
    const existing = getPhoto(file.path);
    const arrival = tool || (existing.manual ? 'adjust' : 'ai');
    u.sidebar.show(arrival); workspace.dataset.tool = arrival;   // before the edit starts: Fine-tune renders no preview
    // Browsing must not send or bill: a preview that would use the cloud waits for the click.
    if (!sends(options()) && (hasLocalStage(existing) || state.reviewQueue || file.recipeReview || ['review', 'failed'].includes(file.status))) startEditing();
    selectSection(arrival); me.studio.sync();
  },
  beforeLeave() {
    if (v?.art && !v.art.leave()) return Promise.reject(new Error('Finish or close Artwork first.'));
    return v?.leavingManual || (v?.u.native?.active ? v.u.native.leave() : null);
  },
  focus() { if (v && v.u.sidebar.active() !== 'adjust') v.u.frame.focus({ preventScroll: true }); },
  unmount() {
    if (!v) return;
    v.art?.dispose();
    v.studio?.workspace?.dispose();
    clearTimeout(v.previewTimer); clearTimeout(v.looksTimer); clearInterval(v.busyTimer);
    for (const f of Object.values(v.flights)) if (f.controller) f.controller.abort();
    v.originalAbort?.abort();
    if (v.lookController) v.lookController.abort();
    if (v.unsubscribe) v.unsubscribe();
    if (v.tools) v.tools.dispose();
    document.getElementById('sheet').removeEventListener('close', v.sheetClose);
    if (v.ro) v.ro.disconnect();
    v.narrow?.removeEventListener('change', v.place);
    document.removeEventListener('keyup', v.up); document.removeEventListener('regionfinder', v.finder); window.removeEventListener('blur', v.blur);
    v = null;
  },
  key(e) {
    if (!v || !v.u.say || e.isComposing || e.defaultPrevented) return false;
    if ((e.ctrlKey || e.metaKey) && !e.altKey && !e.shiftKey && !isTyping(e.target) && !v.u.native.active &&
        !v.leavingManual && !v.tools?.drawing && e.key.toLowerCase()==='k' && v.studio.workspace) {
      e.preventDefault(); if (!e.repeat) v.studio.workspace.commands(); return true;
    }
    if (e.key === 'Escape' && v.studio.escape()) { e.preventDefault(); return true; }
    if (state.photoKeys && photoKey(e)) return true;
    if (v.studio.inspecting && !['ArrowLeft','ArrowRight'].includes(e.key)) return false;
    if (!state.photoKeys && (e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 's') {
      e.preventDefault(); v.u.exportCurrent(); return true;
    }
    if (!v.editing) {
      if (isTyping(e.target) || e.metaKey || e.ctrlKey || e.altKey || !['ArrowLeft', 'ArrowRight'].includes(e.key)) return false;
      neighbour(e.key === 'ArrowRight' ? 1 : -1); return true;
    }
    if ((e.metaKey || e.ctrlKey) && !e.altKey && e.key.toLowerCase() === 'z'
        && (!isTyping(e.target) || e.target.type === 'range')) {
      e.preventDefault(); travel(e.shiftKey); return true;
    }
    if (e.metaKey || e.ctrlKey || e.altKey) return false;
    if (e.key === 'Escape') {
      if (v.pending) { clearPending(); v.u.ghost.hidden = true; }
      else if (v.marking) setMarking(false);
      else if (v.picking) setPicking(false);
      else if (v.tools && v.tools.mode !== 'none') v.tools.setMode('none');
      else if (v.view === 'try') leavePractice();
      else if (v.view === 'how') v.select('ai');
      else return false;
      return true;
    }
    const k = e.key.length === 1 ? e.key.toLowerCase() : e.key;
    // the sentence box has the focus on arrival: while it is empty, the arrows still change photo
    if (isTyping(e.target) && !(e.target === v.u.say && !e.target.value && (k === 'ArrowLeft' || k === 'ArrowRight'))) return false;
    if (k === 'ArrowLeft' || k === 'ArrowRight') { neighbour(k === 'ArrowRight' ? 1 : -1); return true; }
    if (k === 'b' && !state.photoKeys) { if (!e.repeat) setHold(true); return true; }
    if (k === 'm') { setMarking(!v.marking); return true; }
    return false;
  },
};
